import csv
import io
from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.management import call_command
from django.core.paginator import Paginator
from django.db.models import Count
from django.http import FileResponse, Http404, HttpResponse, HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from apps.accounts.decorators import staff_required
from apps.accounts.models import User
from apps.contests.models import Contest, Participation, VoidedProblem
from apps.problems.models import Language, Problem
from apps.submissions.models import Submission
from apps.submissions.ratelimit import rate_limited

from . import audit, screen
from .evidence import JUMP_CHARS, LABELS, WEIGHTS, contest_evidence, history
from PIL import Image, ImageStat

from .models import (AiBaseline, AuditEntry, CodeSnapshot, DeviceSeen, FocusEvent, PracticeEvent, PracticeReview,
                     PracticeSnapshot, ProctorFrame, ScreenShot, SimilarityFlag)
from .practice import suspicious_solves
from .similarity import MIN_LINES, THRESHOLD, matched_lines
from django.utils.translation import gettext as _t
from django.utils.translation import gettext as _t

# First-open-to-AC time no genuine read-think-type pass beats, per difficulty (beginner: none).
_SPEED_LIMITS_S = {Problem.Difficulty.EASY: 90, Problem.Difficulty.MEDIUM: 240, Problem.Difficulty.HARD: 420}
# An absence this long, followed by AC this soon after coming back, is the PrtSc -> AI -> retype shape.
_MIN_AWAY_S = 20
_QUICK_AFTER_RETURN_S = 180


_MAX_AWAY_MS = 6 * 3600 * 1000
_MAX_SNAPSHOT_CHARS = 64_000
# Per user per minute. The client sends a snapshot every 10 s plus one per submit or page
# exit; a flood of events leaves a visible trail before it hits the limit.
EVENT_RATE_MAX = 60
SNAPSHOT_RATE_MAX = 20
BEAT_RATE_MAX = 6  # the tracker beats every 30 s
SCREEN_RATE_MAX = 15  # the recorder sends a frame every 10 s at most, plus one at each leave
DEVICE_MAX = 64


def _participant_contest(request):
    """(contest, contest problem or None) for a POST from a participant, or an error response."""
    contest = get_object_or_404(Contest, pk=request.POST.get("contest_id"))
    if not Participation.objects.filter(user=request.user, contest=contest).exists():
        return None, None, HttpResponseBadRequest("not a participant")
    problem = None
    if request.POST.get("problem_id"):
        problem = Problem.objects.filter(pk=request.POST["problem_id"], contests=contest).first()
        if problem is None:
            return None, None, HttpResponseBadRequest("problem not in contest")
    return contest, problem, None


@login_required
@require_POST
def event(request):
    if rate_limited(request.user.id, "event", EVENT_RATE_MAX):
        return JsonResponse({"error": "too many requests"}, status=429)
    kind = request.POST.get("kind")
    if kind not in FocusEvent.Kind.values:
        return HttpResponseBadRequest("bad kind")
    contest, problem, error = _participant_contest(request)
    if error:
        return error
    away = request.POST.get("away_ms", "")
    away_ms = min(int(away), _MAX_AWAY_MS) if kind == FocusEvent.Kind.FOCUS and away.isdigit() else None
    FocusEvent.objects.create(user=request.user, contest=contest, kind=kind, problem=problem, away_ms=away_ms)
    if kind == FocusEvent.Kind.REC_MULTI and contest.screen_record:
        screen.report_event(request.user, contest, kind)
    return JsonResponse({"ok": True})


@login_required
def recorder(request, pk):
    """The small window that shares the participant's screen for the round (Contest.screen_record)."""
    contest = get_object_or_404(Contest, pk=pk)
    if not contest.screen_record or not Participation.objects.filter(user=request.user, contest=contest).exists():
        return HttpResponseBadRequest("not a participant of a recorded round")
    return render(request, "integrity/recorder.html", {
        "contest": contest, "focus_ms": screen.FOCUS_EVERY_S * 1000, "away_ms": screen.AWAY_EVERY_S * 1000,
        "keep_days": screen.KEEP_DAYS,
    })


@login_required
@require_POST
def screen_shot(request):
    """One frame from the recorder; the answer carries a warning when an earlier frame was found suspicious."""
    if rate_limited(request.user.id, "screen", SCREEN_RATE_MAX):
        return JsonResponse({"error": "too many requests"}, status=429)
    contest, problem, error = _participant_contest(request)
    if error:
        return error
    if not screen.workspace_open(request.user, contest):
        return JsonResponse({"error": "closed", "closed": True}, status=400)
    upload = request.FILES.get("image")
    try:
        screen.accept(request.user, contest, problem, request.POST.get("away") == "1", upload.read() if upload else b"")
    except ValueError:
        return HttpResponseBadRequest("bad image")
    return JsonResponse({"ok": True, "warn": screen.pop_warning(request.user, contest)})


@staff_required
def screen_gallery(request, pk):
    """What the screen check kept for a round: per participant, the suspicious and away frames, how long recording
    ran, its breaks, and the recorder's events."""
    contest = get_object_or_404(Contest, pk=pk)
    shots = ScreenShot.objects.filter(contest=contest).select_related("user").order_by("at")
    only = request.GET.get("user", "")
    if only.isdigit():
        shots = shots.filter(user_id=only)
    labels = dict(contest.contest_problems.values_list("problem_id", "label"))
    events = {}
    for fe in FocusEvent.objects.filter(contest=contest, kind__startswith="rec_").order_by("at"):
        events.setdefault(fe.user_id, []).append(fe)
    people = {}
    for s in shots:
        row = people.setdefault(s.user_id, {"user": s.user, "kept": [], "n": 0, "first": s.at, "last": s.at,
                                            "gaps": 0, "gap_s": 0, "suspect": 0, "samples": []})
        gap = (s.at - row["last"]).total_seconds()
        if gap > screen.FRESH_S:
            row["gaps"] += 1
            row["gap_s"] += int(gap)
        row["last"] = s.at
        row["n"] += 1
        if s.verdict == ScreenShot.Verdict.SUSPECT:
            row["suspect"] += 1
        if s.image and s.verdict == ScreenShot.Verdict.SUSPECT:
            s.label = labels.get(s.problem_id, "—")
            row["kept"].append(s)
        elif s.image and s.verdict == ScreenShot.Verdict.CLEAN:
            s.label = labels.get(s.problem_id, "—")
            row["samples"].append(s)
    rows, clean = [], []
    for r in sorted(people.values(), key=lambda r: (-r["suspect"], -r["gaps"], r["user"].username)):
        r["events"] = _rec_events(events.get(r["user"].pk, []))
        r["minutes"] = int((r["last"] - r["first"]).total_seconds() // 60)
        # nothing to look at: no suspicious frame, no break, never stopped, no second monitor (a wrong pick that was
        # put right is only confusion)
        if r["kept"] or r["gaps"] or any(e["kind"] == "rec_multi" or (e["kind"] == "rec_off" and not e["resumed"])
                                         for e in r["events"]) or only:
            rows.append(r)
        else:
            clean.append(r)
    return render(request, "integrity/screen.html", {"contest": contest, "rows": rows, "clean": clean, "only": only})


def _rec_events(evs):
    """The recorder's events for one participant, with a run of wrong picks ("not the entire screen") as one item."""
    out = []
    for fe in evs:
        if out and fe.kind == FocusEvent.Kind.REC_BAD and out[-1]["kind"] == FocusEvent.Kind.REC_BAD:
            out[-1]["n"] += 1
        else:
            out.append({"kind": fe.kind, "at": fe.at, "n": 1, "resumed": False})
    # a stop with a new start within FRESH_S is a short stop (a reloaded or re-shared recorder), nothing to look at
    for i, e in enumerate(out):
        if e["kind"] == FocusEvent.Kind.REC_OFF:
            e["resumed"] = any(x["kind"] == FocusEvent.Kind.REC_ON and 0 <= (x["at"] - e["at"]).total_seconds()
                               <= screen.FRESH_S for x in out[i + 1:])
    return out


@staff_required
def screen_image(request, pk):
    shot = get_object_or_404(ScreenShot, pk=pk)
    if not shot.image:
        raise Http404
    return FileResponse(shot.image.open("rb"), content_type="image/jpeg")


@login_required
@require_POST
def beat(request):
    """Tracker heartbeat: proves the tracker was running, records which device,
    and enforces single-active-device session during a running contest."""
    if rate_limited(request.user.id, "beat", BEAT_RATE_MAX):
        return JsonResponse({"error": "too many requests"}, status=429)
    contest, _, error = _participant_contest(request)
    if error:
        return error
    now = timezone.now()
    device = request.POST.get("device", "")[:DEVICE_MAX]
    claim = request.POST.get("claim") == "1"
    displaced = False
    part_qs = Participation.objects.filter(user=request.user, contest=contest)
    if device:
        DeviceSeen.objects.update_or_create(contest=contest, user=request.user, device=device,
                                            defaults={"ip": request.META.get("REMOTE_ADDR") or None})
        if contest.is_running:
            part = part_qs.first()
            if part is not None:
                if not part.active_device:
                    part_qs.update(last_seen_at=now, active_device=device)
                elif part.active_device == device:
                    part_qs.update(last_seen_at=now)
                elif claim:
                    part_qs.update(last_seen_at=now, active_device=device)
                    FocusEvent.objects.create(user=request.user, contest=contest, kind=FocusEvent.Kind.SWITCH)
                else:
                    displaced = True
            else:
                part_qs.update(last_seen_at=now)
        else:
            part_qs.update(last_seen_at=now)
    else:
        part_qs.update(last_seen_at=now)
    return JsonResponse({"ok": True, "displaced": displaced})


@login_required
@require_POST
def snapshot(request):
    if rate_limited(request.user.id, "snapshot", SNAPSHOT_RATE_MAX):
        return JsonResponse({"error": "too many requests"}, status=429)
    contest, problem, error = _participant_contest(request)
    if error:
        return error
    if problem is None or not contest.is_running:
        return HttpResponseBadRequest("no running contest problem")
    source = request.POST.get("source", "")[:_MAX_SNAPSHOT_CHARS]
    last = (CodeSnapshot.objects.filter(user=request.user, contest=contest, problem=problem)
            .order_by("-at").values_list("source", flat=True).first())
    if source != last:
        CodeSnapshot.objects.create(user=request.user, contest=contest, problem=problem, source=source,
                                    language=Language.objects.filter(code=request.POST.get("language")).first())
    return JsonResponse({"ok": True})


def _contest_report_data(contest):
    events = list(FocusEvent.objects.filter(contest=contest).select_related("user").order_by("at"))
    counts = {}
    for fe in events:
        row = counts.setdefault(fe.user, _empty_counts())
        row[fe.kind] += 1
        row["away_ms"] += fe.away_ms or 0
        row["last"] = fe.at

    suspicious = _suspicious_solves(contest, events)
    n_suspicious = {}
    for r in suspicious:
        n_suspicious[r["user"]] = n_suspicious.get(r["user"], 0) + 1
        counts.setdefault(r["user"], _empty_counts())

    evidence = contest_evidence(contest)
    proctor_counts = dict(ProctorFrame.objects.filter(contest=contest)
                          .values_list("user_id").annotate(n=Count("pk")))
    by_id = {u.pk: u for u in counts}
    extra_ids = (evidence.keys() | proctor_counts.keys()) - by_id.keys()
    for user in User.objects.filter(pk__in=extra_ids):
        counts[user] = _empty_counts()

    screen_suspect = dict(ScreenShot.objects.filter(contest=contest, verdict=ScreenShot.Verdict.SUSPECT)
                          .values_list("user_id").annotate(n=Count("pk")))
    for user in User.objects.filter(pk__in=screen_suspect.keys() - {u.pk for u in counts}):
        counts[user] = _empty_counts()

    # ponytail: risk = weighted event count; tune weights once real contests give data
    def _risk(user, c):
        return (c["paste"] * 5 + c["copy"] * 2 + c["blur"] + c["fast"] * 3
                + c["fscreen"] + c["switch"] * 3 + c["cam_off"] * 3
                + c["screen"] * 6 + (c["rec_off"] + c["rec_bad"]) * 2 + c["rec_multi"] * 4
                + c["away_ms"] // 60_000 + n_suspicious.get(user, 0) * 4
                + sum(e.weight for e in c["evidence"])
                + min(c["history"]["dq"] * 6 + c["history"]["voided"] * 3, 12))  # repeat: staff acted before
    parts = {p.user_id: p for p in Participation.objects.filter(contest=contest)}
    labels = dict(contest.contest_problems.values_list("problem_id", "label"))
    voided = set(VoidedProblem.objects.filter(participation__contest=contest)
                 .values_list("participation__user_id", "contest_problem__label"))
    past = history(contest, [u.pk for u in counts])
    for user, c in counts.items():
        c["history"] = past[user.pk]
        c["evidence"] = evidence.get(user.pk, [])
        c["proctor_frames"] = proctor_counts.get(user.pk, 0)
        c["screen"] = screen_suspect.get(user.pk, 0)
        c["risk"] = _risk(user, c)
        c["suspicious"] = n_suspicious.get(user, 0)
        c["participation"] = parts.get(user.pk)
        c.update(_advice(c, {labels.get(r["problem"].pk, "?") for r in suspicious if r["user"] == user},
                         {label for user_id, label in voided if user_id == user.pk}, labels))
    rows = sorted(counts.items(), key=lambda kv: -kv[1]["risk"])
    flags = _flag_cards(contest, counts, parts, voided)
    return rows, flags, suspicious


@staff_required
def contest_report(request, pk):
    contest = get_object_or_404(Contest, pk=pk)
    rows, flags, suspicious = _contest_report_data(contest)
    return render(request, "integrity/contest_report.html", {
        "contest": contest, "rows": rows, "flags": flags,
        "evidence_weights": [(LABELS[k], w) for k, w in WEIGHTS.items()],
        "baselines": _baseline_counts(contest),
        "open_flags": sum(1 for f in flags if not f.reviewed),
        "suspicious": suspicious, "min_lines": MIN_LINES, "threshold": round(THRESHOLD * 100),
        "quick_after_return_s": _QUICK_AFTER_RETURN_S, "min_away_s": _MIN_AWAY_S,
        "speed_limits": _SPEED_LIMITS_S, "contest_problems": contest.contest_problems.select_related("problem"),
        "audit": AuditEntry.objects.filter(contest=contest).select_related("actor", "subject")[:20],
    })


@staff_required
def contest_report_csv(request, pk):
    contest = get_object_or_404(Contest, pk=pk)
    rows, _, _ = _contest_report_data(contest)
    buf = io.StringIO()
    buf.write("\ufeff")
    writer = csv.writer(buf)
    writer.writerow([
        "username", "full_name", "risk", "blur", "away_minutes", "paste", "fast", "copy",
        "fscreen", "switch", "cam_off", "proctor_frames", "suspicious", "evidence",
        "disqualified", "last_event",
    ])
    for user, c in rows:
        ev_text = "; ".join(f"{e.label}: {e.text}" for e in c["evidence"])
        dq = bool(c["participation"] and c["participation"].disqualified)
        last_ev = timezone.localtime(c["last"]).strftime("%Y-%m-%d %H:%M:%S") if c["last"] else ""
        writer.writerow([
            user.username, user.get_full_name(), c["risk"], c["blur"], c["away_ms"] // 60_000,
            c["paste"], c["fast"], c["copy"], c["fscreen"], c["switch"], c["cam_off"],
            c["proctor_frames"], c["suspicious"], ev_text, int(dq), last_ev,
        ])
    resp = HttpResponse(buf.getvalue(), content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="contest-{contest.pk}-integrity.csv"'
    return resp


def _baseline_counts(contest):
    """(label, how many AI baselines) per problem of the round: what the similarity sweep compares with."""
    made = dict(AiBaseline.objects.filter(problem__in=contest.contest_problems.values("problem"))
                .values_list("problem_id").annotate(n=Count("pk")))
    return [(cp.label, made.get(cp.problem_id, 0)) for cp in contest.contest_problems.all()]


def _advice(c, suspicious_labels, voided_labels, labels) -> dict:
    """What a participant's evidence points to, by the honor rules' ladder: evidence on one problem,
    void that problem; on two or more, or about the account itself (one device for two people, two
    devices at once), disqualify. Staff decide; this only says which buttons fit. Gives the problems
    with evidence, the advice ("void", "dq" or "") and each problem's void button state."""
    problems = {labels.get(e.problem_id, "?") for e in c["evidence"] if e.problem_id} | suspicious_labels
    still_open = sorted(problems - voided_labels)  # struck ones are decided already
    p = c["participation"]
    advice = ""
    if p is not None and not p.disqualified:
        if any(e.problem_id is None for e in c["evidence"]) or len(problems) >= 2 and still_open:
            advice = "dq"
        elif still_open:
            advice = "void"
    return {"problems": sorted(problems), "open_problems": still_open, "advice": advice,
            "void_choices": [(label, label in voided_labels) for label in sorted(problems | voided_labels)]}


def _empty_counts():
    return {kind: 0 for kind in FocusEvent.Kind.values} | {"away_ms": 0, "last": None}


def _flag_cards(contest, counts, parts, voided=frozenset()):
    """Similarity flags ready for side-by-side review: earlier submission on the left,
    each line marked if it is part of a shared block. Unreviewed first, then by score.
    `voided`: the (user id, label) pairs whose result staff struck."""
    labels = dict(contest.contest_problems.values_list("problem_id", "label"))
    flags = sorted(
        SimilarityFlag.objects.filter(submission_a__contest=contest).select_related(
            "submission_a__user", "submission_b__user", "submission_a__problem", "submission_a__language",
            "submission_b__language"),
        key=lambda f: (f.reviewed, -f.score))
    for f in flags:
        first, second = sorted((f.submission_a, f.submission_b), key=lambda s: s.created)
        hit_first, hit_second = matched_lines(first.source, second.source)
        f.label = labels.get(first.problem_id, "")
        f.problem = f.submission_a.problem
        f.gap_min = int((second.created - first.created).total_seconds() // 60)
        f.prior = f.submission_b.contest_id != contest.pk  # a copy of a pre-contest solution
        f.sides = [_side(first, hit_first, counts, parts), _side(second, hit_second, counts, parts)]
        for side in f.sides:
            side["prior"] = side["sub"].contest_id != contest.pk
            side["voided"] = (side["user"].pk, f.label) in voided
            if side["prior"]:
                side["participation"] = None  # the source of a copy isn't on trial here
    return flags


def _side(sub, hits, counts, parts):
    lines = [(i + 1, text, i in hits) for i, text in enumerate(sub.source.splitlines())]
    code = sum(1 for _, text, _ in lines if text.strip())
    events = counts.get(sub.user, {})
    return {
        "sub": sub, "user": sub.user, "lines": lines, "n_hit": len(hits), "n_code": code,
        "paste": events.get("paste", 0), "blur": events.get("blur", 0),
        "participation": parts.get(sub.user_id),
    }


def _suspicious_solves(contest, events):
    """First AC per (user, problem) that looks copied rather than written:
    - too fast: solved within the difficulty's limit of first opening the problem, or
    - back-and-solve: AC shortly after returning from a real absence (the PrtSc -> AI -> retype pattern).
    """
    views, returns = {}, {}
    for fe in events:
        if fe.kind == FocusEvent.Kind.VIEW and fe.problem_id:
            views.setdefault((fe.user_id, fe.problem_id), fe.at)
        elif fe.kind == FocusEvent.Kind.FOCUS and (fe.away_ms or 0) >= _MIN_AWAY_S * 1000:
            returns.setdefault(fe.user_id, []).append(fe)
    starts = {p.user_id: p.started_at or max(p.registered_at, contest.start)
              for p in Participation.objects.filter(contest=contest)}
    cp_points = dict(contest.contest_problems.values_list("problem_id", "points"))
    subs = (Submission.objects.filter(contest=contest, verdict="AC")
            .select_related("user", "problem").order_by("created"))
    seen, out = set(), []
    for sub in subs:
        key = (sub.user_id, sub.problem_id)
        if key in seen:
            continue
        seen.add(key)
        t0 = views.get(key) or starts.get(sub.user_id) or contest.start
        elapsed = int((sub.created - t0).total_seconds())
        limit = _SPEED_LIMITS_S.get(sub.problem.difficulty)
        if (limit is None and sub.problem.difficulty == Problem.Difficulty.BEGINNER
                and contest.beginner_python_check and cp_points.get(sub.problem_id, 0) >= 400 and key in views):
            limit = 75
        ret = next((r for r in reversed(returns.get(sub.user_id, [])) if r.at <= sub.created), None)
        after_return = int((sub.created - ret.at).total_seconds()) if ret else None
        too_fast = limit is not None and 0 <= elapsed < limit
        back_and_solve = after_return is not None and after_return <= _QUICK_AFTER_RETURN_S
        if too_fast or back_and_solve:
            out.append({
                "user": sub.user, "problem": sub.problem, "submission": sub, "elapsed": elapsed,
                "too_fast": too_fast, "back_and_solve": back_and_solve,
                "away_s": ret.away_ms // 1000 if back_and_solve else None, "after_return": after_return,
                "has_view": key in views,
            })
    return out


@staff_required
def replay(request, pk, user_id, problem_id):
    """Step through a participant's editor snapshots for one problem, with their
    leaves/returns and submissions on the same timeline."""
    contest = get_object_or_404(Contest, pk=pk)
    cp = get_object_or_404(contest.contest_problems.select_related("problem"), problem_id=problem_id)
    participant = get_object_or_404(User, pk=user_id)
    snaps = list(CodeSnapshot.objects.filter(contest=contest, user=participant, problem_id=problem_id)
                 .select_related("language").order_by("at"))
    frames, jumps = [], []
    prev_len, prev_at = 0, contest.start
    for snap in snaps:
        grew = len(snap.source) - prev_len
        secs = max(1, int((snap.at - prev_at).total_seconds()))
        frames.append({"t": snap.at.isoformat(), "src": snap.source,
                       "lang": snap.language.name if snap.language else ""})
        # a big chunk appearing between two 10-second snapshots is text that wasn't typed here
        if grew >= JUMP_CHARS:
            jumps.append({"at": snap.at, "chars": grew, "secs": secs, "frame": len(frames) - 1})
        prev_len, prev_at = len(snap.source), snap.at
    timeline = [
        {"at": fe.at, "kind": fe.kind, "away_s": (fe.away_ms or 0) // 1000,
         "here": fe.problem_id == cp.problem_id}
        for fe in FocusEvent.objects.filter(contest=contest, user=participant,
                                            kind__in=["blur", "focus", "paste", "fast", "view", "fscreen", "cam_off", "switch"]).order_by("at")
    ]
    timeline += [{"at": sub.created, "kind": "submit", "sub": sub, "here": True}
                 for sub in Submission.objects.filter(contest=contest, user=participant, problem_id=problem_id)]
    timeline += [{"at": j["at"], "kind": "jump", "chars": j["chars"], "secs": j["secs"], "here": True} for j in jumps]
    timeline.sort(key=lambda item: item["at"])
    return render(request, "integrity/replay.html", {
        "contest": contest, "cp": cp, "participant": participant, "frames": frames, "jumps": jumps,
        "timeline": timeline,
        "others": contest.contest_problems.select_related("problem"),
    })


@staff_required
def audit_log(request):
    entries = AuditEntry.objects.select_related("actor", "subject", "contest")
    contest = None
    if request.GET.get("contest", "").isdigit():
        contest = Contest.objects.filter(pk=request.GET["contest"]).first()
        entries = entries.filter(contest=contest)
    page = Paginator(entries, 50).get_page(request.GET.get("page"))
    return render(request, "integrity/audit.html", {"entries": page, "contest": contest})


@staff_required
@require_POST
def flag_review(request, pk):
    flag = get_object_or_404(SimilarityFlag, pk=pk)
    flag.reviewed = not flag.reviewed
    flag.note = request.POST.get("note", flag.note).strip()
    flag.save(update_fields=["reviewed", "note"])
    if flag.reviewed:
        audit.record(request, audit.Action.FLAG_REVIEW, contest=flag.submission_a.contest, note=flag.note)
    return redirect(reverse("integrity:contest_report", args=[flag.submission_a.contest_id]) + f"#flag-{flag.pk}")


@staff_required
@require_POST
def flag_user(request, pk, user_id):
    """The deep check of one suspect: their every attempt against everyone's (flag_similarity --user)."""
    from .management.commands.flag_similarity import flag_user as deep_check

    contest = get_object_or_404(Contest, pk=pk)
    user = get_object_or_404(User, pk=user_id)
    created = deep_check(contest, user)
    if created:
        messages.success(request, _t("{user_username}: {created} ta yangi o‘xshashlik topildi — pastda, «O‘xshash kodlar»da.").format(user_username=user.username, created=created))
    else:
        messages.info(request, _t("{user_username}: barcha urinishlari tekshirildi, yangi o‘xshashlik topilmadi.").format(user_username=user.username))
    return redirect(reverse("integrity:contest_report", args=[pk]) + "#flags")


@staff_required
@require_POST
def flag_run(request, pk):
    contest = get_object_or_404(Contest, pk=pk)
    labels = request.POST.getlist("problems")
    if not labels:
        messages.error(request, _t("Tekshirish uchun kamida bitta masalani tanlang."))
        return redirect("integrity:contest_report", contest.pk)
    call_command("flag_similarity", contest.pk, problems=",".join(labels))
    messages.success(request, _t("O‘xshashlik tekshirildi: {join_labels}.").format(join_labels=', '.join(labels)))
    return redirect("integrity:contest_report", contest.pk)


@login_required
@require_POST
def practice_event(request):
    """From the practice editor (problems/detail.html): feeds practice_report, nothing else."""
    if rate_limited(request.user.id, "practice-event", EVENT_RATE_MAX):
        return JsonResponse({"error": "too many requests"}, status=429)
    kind = request.POST.get("kind")
    if kind not in PracticeEvent.Kind.values:
        return HttpResponseBadRequest("bad kind")
    problem = Problem.objects.filter(pk=request.POST.get("problem_id", "") or 0).first()
    if problem is None:
        return HttpResponseBadRequest("no such problem")
    away = request.POST.get("away_ms", "")
    away_ms = min(int(away), _MAX_AWAY_MS) if kind == PracticeEvent.Kind.AWAY and away.isdigit() else None
    PracticeEvent.objects.create(user=request.user, problem=problem, kind=kind, away_ms=away_ms)
    return JsonResponse({"ok": True})


@login_required
@require_POST
def practice_snapshot(request):
    """The practice editor's code: every 10 s when it changed, and at each submit."""
    if rate_limited(request.user.id, "practice-snapshot", SNAPSHOT_RATE_MAX):
        return JsonResponse({"error": "too many requests"}, status=429)
    problem = Problem.objects.filter(pk=request.POST.get("problem_id", "") or 0).first()
    if problem is None:
        return HttpResponseBadRequest("no such problem")
    source = request.POST.get("source", "")[:_MAX_SNAPSHOT_CHARS]
    mine = PracticeSnapshot.objects.filter(user=request.user, problem=problem).order_by("-at")
    if source != mine.values_list("source", flat=True).first():
        PracticeSnapshot.objects.create(user=request.user, problem=problem, source=source)
        old = mine.values_list("pk", flat=True)[PracticeSnapshot.KEEP:]
        PracticeSnapshot.objects.filter(pk__in=list(old)).delete()
    return JsonResponse({"ok": True})


def _practice_students(user):
    """Whose practice this user may review: staff everyone, nobody else."""
    if user.is_staff:
        return User.objects.filter(is_staff=False, is_active=True)
    return None


@login_required
def practice_report(request):
    students = _practice_students(request.user)
    if students is None:
        return HttpResponseBadRequest("staff only")
    days = int(request.GET.get("days", "30")) if request.GET.get("days", "30") in {"7", "30", "90"} else 30
    rows = suspicious_solves(students, days)
    return render(request, "integrity/practice_report.html", {
        "rows": rows, "days": days,
        "open": sum(r["waiting"] for r in rows),
    })


@login_required
@require_POST
def practice_decide(request, user_id, problem_id):
    students = _practice_students(request.user)
    if students is None or not students.filter(pk=user_id).exists():
        return HttpResponseBadRequest("staff only")
    problem = get_object_or_404(Problem, pk=problem_id)
    decision = request.POST.get("decision")
    if decision == "undo":
        PracticeReview.objects.filter(user_id=user_id, problem=problem).delete()
    elif decision in ("confirm", "clear"):
        PracticeReview.objects.update_or_create(user_id=user_id, problem=problem, defaults={
            "confirmed": decision == "confirm", "reviewer": request.user})
    else:
        return HttpResponseBadRequest("bad decision")
    from apps.submissions.solves import sync_practice_points

    sync_practice_points([user_id])
    messages.success(request, {"confirm": _t("Tasdiqlandi — bu yechim uchun ball berilmaydi."),
                               "clear": _t("Belgilandi: shubha yo‘q."), "undo": _t("Qaror bekor qilindi.")}[decision])
    back = request.POST.get("back", "")
    if not url_has_allowed_host_and_scheme(back, allowed_hosts={request.get_host()}):
        back = reverse("integrity:practice_report")
    return redirect(back)


@login_required
@require_POST
def report_create(request):
    """A report about a user, or an appeal against the signed-in user's own contest result."""
    from .models import Report

    kind = request.POST.get("kind", "")
    text = request.POST.get("text", "").strip()[:600]
    back = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(back, allowed_hosts={request.get_host()}):
        back = "/"
    if kind not in (Report.Kind.USER, Report.Kind.APPEAL) or len(text) < 5:  # AUTO is the screen check's
        messages.error(request, _t("Xabarni kamida bir necha so‘z bilan yozing."))
        return redirect(back)
    if rate_limited(request.user.id, "report", 5):  # a minute; the page is for real problems, not floods
        messages.error(request, _t("Juda tez-tez. Bir daqiqadan keyin qayta urinib ko‘ring."))
        return redirect(back)
    report = Report(reporter=request.user, kind=kind, text=text, link=back[:300])
    if kind == Report.Kind.USER:
        report.target = User.objects.filter(username=request.POST.get("target", "")).first()
    else:  # an appeal is about your own result, and only if you have one
        contest = Contest.objects.filter(pk=request.POST.get("contest") or 0).first()
        if contest is None or not Participation.objects.filter(user=request.user, contest=contest).exists():
            messages.error(request, _t("Bu musobaqada qatnashmagansiz."))
            return redirect(back)
        report.contest = contest
    report.save()
    messages.success(request, _t("Xabaringiz adminlarga yuborildi. Rahmat.") if kind == Report.Kind.USER
                     else _t("Apellyatsiyangiz adminlarga yuborildi. Javob kutilmoqda."))
    return redirect(back)


@staff_required
def reports(request):
    from .models import Report

    page = Paginator(Report.objects.select_related("reporter", "target", "contest", "done_by"), 50).get_page(
        request.GET.get("page"))
    return render(request, "integrity/reports.html", {"reports": page, "open_count": Report.objects.filter(done_at__isnull=True).count()})


@staff_required
@require_POST
def report_done(request, pk):
    from .models import Report

    report = get_object_or_404(Report, pk=pk)
    report.done_at = None if report.done_at else timezone.now()
    report.done_by = request.user if report.done_at else None
    report.outcome = request.POST.get("outcome", "").strip()[:400] if report.done_at else ""
    report.save(update_fields=["done_at", "done_by", "outcome"])
    if report.done_at and report.reporter_id:  # the person who wrote hears the outcome, in the bell (not the screen check)
        from apps.accounts.notifications import notify
        what = _t("Apellyatsiyangiz") if report.kind == Report.Kind.APPEAL else _t("Shikoyatingiz")
        notify(report.reporter_id, "report", f"report:{report.pk}:done",
               _t("{what} ko‘rib chiqildi").format(what=what) + (f": {report.outcome}" if report.outcome else ""), "/")
    return redirect("integrity:reports")


PROCTOR_RATE_MAX = 6
PROCTOR_MAX_FRAMES = 300
PROCTOR_MAX_BYTES = 250_000


@login_required
@require_POST
def proctor_snap(request):
    """Store a low-res 320x240 webcam snapshot during a camera-proctored contest."""
    if rate_limited(request.user.id, "proctor", PROCTOR_RATE_MAX):
        return JsonResponse({"error": "too many requests"}, status=429)
    contest, problem, error = _participant_contest(request)
    if error:
        return error
    if not contest.is_running or not contest.camera_proctor:
        return HttpResponseBadRequest("proctoring not active")
    if ProctorFrame.objects.filter(contest=contest, user=request.user).count() >= PROCTOR_MAX_FRAMES:
        return JsonResponse({"ok": True, "capped": True})
    upload = request.FILES.get("frame")
    if upload is None or upload.size > PROCTOR_MAX_BYTES:
        return HttpResponseBadRequest("bad frame")
    try:
        img = Image.open(upload)
        img.load()
        img = img.convert("RGB")
        img.thumbnail((320, 240))
        covered = ImageStat.Stat(img.convert("L")).mean[0] < 10.0
    except Exception:
        return HttpResponseBadRequest("invalid image")
    rel_path = f"proctor/{contest.pk}/{request.user.pk}/{int(timezone.now().timestamp())}_{uuid4().hex[:8]}.jpg"
    dest = Path(settings.MEDIA_ROOT) / rel_path
    dest.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest, format="JPEG", quality=62, optimize=True)
    ProctorFrame.objects.create(contest=contest, user=request.user, problem=problem, image=rel_path, covered=covered)
    return JsonResponse({"ok": True, "covered": covered})


@staff_required
def proctor_image(request, frame_id):
    frame = get_object_or_404(ProctorFrame, pk=frame_id)
    root = (Path(settings.MEDIA_ROOT) / "proctor").resolve()
    target = (Path(settings.MEDIA_ROOT) / frame.image).resolve()
    if not target.is_relative_to(root) or not target.is_file():
        raise Http404
    resp = FileResponse(target.open("rb"), content_type="image/jpeg")
    resp["Content-Security-Policy"] = "sandbox; default-src 'none'; img-src 'self'"
    resp["X-Content-Type-Options"] = "nosniff"
    resp["Cache-Control"] = "private, max-age=3600"
    return resp


@staff_required
def proctor_user(request, pk, user_id):
    contest = get_object_or_404(Contest, pk=pk)
    participant = get_object_or_404(User, pk=user_id)
    labels = dict(contest.contest_problems.values_list("problem_id", "label"))
    frames = list(ProctorFrame.objects.filter(contest=contest, user=participant).order_by("at", "id"))
    for f in frames:
        f.label = labels.get(f.problem_id, "")
    ev = {k: 0 for k in ("cam_off", "fscreen", "switch")}
    for kind in FocusEvent.objects.filter(contest=contest, user=participant, kind__in=ev.keys()).values_list("kind", flat=True):
        ev[kind] += 1
    stats = {"total": len(frames), "covered": sum(1 for f in frames if f.covered), **ev}
    return render(request, "integrity/proctor_user.html", {
        "contest": contest, "participant": participant, "frames": frames, "stats": stats,
    })
