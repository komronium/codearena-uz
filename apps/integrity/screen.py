"""Screen checks for rounds with Contest.screen_record.

The participant shares the whole screen in a small recorder window (integrity/recorder.html), which stays open while
they move between the contest pages. It sends a JPEG of the screen every 30 s while they are on the contest pages and
every 10 s while they are elsewhere. The server:
- keeps a row for every frame: the proof that recording ran, and a submit without a recent one is refused;
- skips a frame that looks like the one before (a perceptual hash), so a still screen costs nothing;
- reads the text on the rest with Tesseract OCR (free, local, in the low-priority "screen" queue) and looks for an AI
  assistant, a solution site, a messenger or a remote-desktop tool on screen;
- keeps the picture when something was found (SUSPECT), and one clean frame per participant every SAMPLE_EVERY as
  proof the recording ran; any other clean frame's picture is deleted at once, away from the contest or not (moving to the recorder window or the share bar also counts as away, so it is no reason to keep one).
A SUSPECT frame warns the participant (in the recorder's next answer and in the bell) and opens an automatic report
for staff naming the problem that was open. Staff decide; this never strikes a result by itself."""
import re
import subprocess
from datetime import timedelta
from io import BytesIO

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _t
from django.utils.translation import gettext_lazy as _tl
from PIL import Image

from apps.contests.models import Participation

from .models import Report, ScreenShot

FOCUS_EVERY_S = 30   # on the contest pages
AWAY_EVERY_S = 10    # anywhere else
FRESH_S = 90         # a submit needs a frame this recent (three missed beats at 30 s)
SAME_BITS = 16       # of the 512-bit hash: closer than this is the same screen
MAX_BYTES = 2 * 1024 * 1024
KEEP_DAYS = 30
SAMPLE_EVERY = timedelta(minutes=5)  # one clean frame per participant this often stays, as proof the recording ran
REPORT_GAP = timedelta(minutes=15)  # one automatic report per participant and problem in this long

# What the OCR text is searched for, case ignored: the name shown -> patterns. Browser tab titles count too: an open
# ChatGPT tab is on screen even when another tab is in front.
FORBIDDEN = {
    "ChatGPT": [r"chat\s?gpt", r"openai"],
    "Claude": [r"\bclaude\.ai\b", r"\bclaude\b", r"anthropic"],
    "Gemini": [r"\bgemini\b"],
    "Copilot": [r"\bcopilot\b"],
    "DeepSeek": [r"deep\s?seek"],
    "Perplexity": [r"perplexity"],
    "Grok": [r"\bgrok\b"],
    "Qwen": [r"\bqwen\b"],
    "Mistral": [r"\ble\s?chat\b", r"\bmistral\b"],
    "Meta AI": [r"\bmeta\s?ai\b"],
    "Poe": [r"\bpoe\.com\b"],
    "Blackbox AI": [r"blackbox\s?ai"],
    "Phind": [r"\bphind\b"],
    "AI chat": [r"ask anything", r"message chatgpt", r"what can i help with", r"how can i help you today",
                r"message claude", r"message deepseek"],
    "Stack Overflow": [r"stack\s?overflow"],
    "GeeksforGeeks": [r"geeks\s?for\s?geeks"],
    "GitHub": [r"github\.com"],
    "Telegram": [r"\btelegram\b"],
    "WhatsApp": [r"whats\s?app"],
    "AnyDesk": [r"anydesk"],
    "TeamViewer": [r"teamviewer"],
}
_COMPILED = [(name, re.compile("|".join(pats), re.I)) for name, pats in FORBIDDEN.items()]

# Chrome's own toolbar button ("Ask Gemini", "Спросить Gemini", read by the English OCR as "Cnpocuts Gemini"), on
# every Chrome screen whether used or not. With sparse-text OCR the button is a line of its own: such a line is dropped
# before the search. The Gemini page or side panel itself still has "Gemini" on lines of their own and is still found.
BROWSER_CHROME = [
    # one short word (Ask, Спросить, or the OCR's garbled reading of it: Cnpocuts, capocm) and Gemini, alone on the line
    re.compile(r"^\W{0,3}\s*(?!google\b)[^\W\d_]{2,10}\s+gemini\W{0,2}$", re.I),
    re.compile(r"^\W{0,3}\s*gemini\S*\s+(so\S*ra\S*|\S*rash)\W{0,2}$", re.I),
]


def _strip_browser_chrome(text: str) -> str:
    return "\n".join(line for line in text.splitlines() if not any(rx.match(line.strip()) for rx in BROWSER_CHROME))


def workspace_open(user, contest) -> bool:
    """Whether `user` is inside `contest`'s working time now: the round runs and, on a personal clock, theirs does."""
    if not (user.is_authenticated and contest.screen_record and contest.is_running):
        return False
    p = Participation.objects.filter(user=user, contest=contest).select_related("contest").first()
    return p is not None and p.can_submit_now()


def missing(user, contest) -> bool:
    """True when the round needs a recording and this participant has sent no frame lately."""
    if not contest.screen_record:
        return False
    since = timezone.now() - timedelta(seconds=FRESH_S)
    return not ScreenShot.objects.filter(user=user, contest=contest, at__gte=since).exists()


def dhash(img) -> str:
    """A 512-bit fingerprint: a 256-bit difference hash (edges: where text and windows are) followed by a 256-bit average
    hash (which cells are lighter than the picture's mean: big layout and light/dark changes the edges can't tell).
    The same screen with a caret blinking or a clock ticking stays within SAME_BITS."""
    small = img.convert("L").resize((17, 16), Image.Resampling.BILINEAR)
    px = small.load()
    bits = 0
    for y in range(16):
        for x in range(16):
            bits = (bits << 1) | (px[x, y] > px[x + 1, y])
    flat = [px[x, y] for y in range(16) for x in range(16)]
    mean = sum(flat) / len(flat)
    for v in flat:
        bits = (bits << 1) | (v > mean + 6)  # a tolerance: a blank screen must not flip every bit when its mean moves by a hair
    return f"{bits:0128x}"


def distance(a: str, b: str) -> int:
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def accept(user, contest, problem, away: bool, data: bytes) -> ScreenShot:
    """Store one frame from the recorder. Raises ValueError for something that is not a picture."""
    if not data or len(data) > MAX_BYTES:
        raise ValueError("size")
    try:
        img = Image.open(BytesIO(data))
        img.load()
    except Exception as exc:  # Pillow raises many kinds for a broken or foreign file
        raise ValueError("not an image") from exc
    if img.format not in ("JPEG", "PNG", "WEBP"):
        raise ValueError("format")
    h = dhash(img)
    prev = (ScreenShot.objects.filter(user=user, contest=contest).exclude(verdict=ScreenShot.Verdict.PENDING)
            .exclude(dhash="").order_by("-at").only("dhash").first())
    common = {"user": user, "contest": contest, "problem": problem, "away": away, "dhash": h}
    if prev is not None and distance(prev.dhash, h) < SAME_BITS:
        return ScreenShot.objects.create(verdict=ScreenShot.Verdict.SAME, **common)
    if img.format != "JPEG":
        buf = BytesIO()
        img.convert("RGB").save(buf, "JPEG", quality=70)
        data = buf.getvalue()
    shot = ScreenShot(verdict=ScreenShot.Verdict.PENDING, **common)
    shot.image.save("s.jpg", ContentFile(data), save=False)
    shot.save()
    if getattr(settings, "RQ_ASYNC", True):
        transaction.on_commit(lambda: _enqueue(shot.pk))
    else:  # no worker (tests, a dev box): read it now, so the answer already carries any warning
        analyze(shot.pk)
    return shot


def _enqueue(pk: int) -> None:
    if getattr(settings, "RQ_ASYNC", True):
        import django_rq
        django_rq.get_queue("screen").enqueue(analyze, pk, job_timeout=120)
    else:
        analyze(pk)


def ocr(field) -> str | None:
    """The text Tesseract reads on the picture, or None when it can't run (not installed on a dev box)."""
    try:
        with field.open("rb") as f:
            img = Image.open(f).convert("L")
            buf = BytesIO()
            img.save(buf, "PNG")
        out = subprocess.run(["tesseract", "stdin", "stdout", "-l", "eng", "--psm", "11", "tsv"],
                             input=buf.getvalue(), capture_output=True, timeout=90, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return text_from_tsv(out.stdout.decode("utf-8", "ignore")) if out.returncode == 0 else None


_URL = re.compile(r"[\w-]+\.(uz|com|org|net|ru|ai|io|dev|app|co)\b", re.I)


def text_from_tsv(tsv: str) -> str:
    """Tesseract's TSV as plain lines, without the browser's bookmarks bar: a bookmark named ChatGPT is on many
    screens and shows nothing. The bar is the strip right under the address bar (the topmost line with a web
    address in the top fifth of the screen), measured in that line's own height so any zoom fits. An open tab's
    title is above the address bar and stays."""
    lines, height = {}, 0
    for row in tsv.splitlines()[1:]:
        f = row.split("\t")
        if len(f) < 12:
            continue
        try:
            level, top, h = int(f[0]), int(f[7]), int(f[9])
        except ValueError:
            continue
        if level == 1:
            height = top + h
        if level != 5 or not f[11].strip():
            continue
        line = lines.setdefault((f[2], f[3], f[4]), {"words": [], "top": top, "bottom": top + h})
        line["words"].append(f[11].strip())
        line["top"], line["bottom"] = min(line["top"], top), max(line["bottom"], top + h)
    ordered = sorted(lines.values(), key=lambda ln: (ln["top"], ln["words"]))
    for ln in ordered:
        ln["text"], ln["mid"], ln["h"] = " ".join(ln["words"]), (ln["top"] + ln["bottom"]) / 2, ln["bottom"] - ln["top"]
    bar = next((ln for ln in ordered if height and ln["mid"] < height / 5 and _URL.search(ln["text"])), None)
    if bar:
        lo, hi = bar["mid"] + 1.6 * bar["h"], bar["mid"] + 4.2 * bar["h"]
        ordered = [ln for ln in ordered if not lo < ln["mid"] < hi]
    return "\n".join(ln["text"] for ln in ordered)


def find_hits(text: str, own: str = "") -> list[str]:
    """The forbidden names in `text`, leaving out any the round's own problem text names (a statement about
    messages may well say "Telegram")."""
    text = _strip_browser_chrome(text)
    return [name for name, rx in _COMPILED if rx.search(text) and not rx.search(own)]


def _round_text(contest) -> str:
    rows = contest.contest_problems.values_list("problem__title", "problem__statement_md")
    return " ".join(f"{t} {s}" for t, s in rows)


def analyze(pk: int) -> None:
    """The "screen" queue's job: read one PENDING frame and decide what stays."""
    shot = (ScreenShot.objects.select_related("contest", "problem", "user")
            .filter(pk=pk, verdict=ScreenShot.Verdict.PENDING).first())
    if shot is None:
        return
    hits = find_hits(ocr(shot.image) or "", _round_text(shot.contest)) if shot.image else []
    if hits:
        shot.verdict, shot.hits = ScreenShot.Verdict.SUSPECT, ", ".join(hits)[:300]
    else:
        shot.verdict = ScreenShot.Verdict.CLEAN
        sampled = ScreenShot.objects.filter(
            contest=shot.contest, user=shot.user, verdict=ScreenShot.Verdict.CLEAN,
            at__gt=shot.at - SAMPLE_EVERY, at__lte=shot.at).exclude(image="").exclude(pk=shot.pk).exists()
        if shot.image and sampled:
            shot.image.delete(save=False)
        # else it stays as this stretch's sample: a clean frame with a picture
    shot.save(update_fields=["verdict", "hits", "image"])
    if hits:
        _raise_report(shot)


def problem_label(shot) -> str:
    if shot.problem_id is None:
        return "—"
    return shot.contest.contest_problems.filter(problem_id=shot.problem_id).values_list("label", flat=True).first() or "—"


def gallery_url(shot) -> str:
    return reverse("integrity:screen", args=[shot.contest_id]) + f"?user={shot.user_id}#shot-{shot.pk}"


def _raise_report(shot) -> None:
    """An automatic report for staff (the reports page and the bell) and a bell message for the participant."""
    from apps.accounts.models import User
    from apps.accounts.notifications import notify, notify_t

    label = problem_label(shot)
    when = timezone.localtime(shot.at).strftime("%H:%M:%S")
    url = gallery_url(shot)
    # what the participant reads never names the program: their screen is being read, and the name would be found
    # again in the next frame
    notify_t(shot.user_id, "report", f"screen:{shot.pk}",
             _tl("Ekraningizda taqiqlangan dastur yoki sayt ko‘rindi ({label} masala, {when}). Bu hakamlarga yuborildi."),
             url="/", label=label, when=when)
    recent = Report.objects.filter(kind=Report.Kind.AUTO, target=shot.user, contest=shot.contest, done_at__isnull=True,
                                   created__gte=timezone.now() - REPORT_GAP, text__contains=f"[{label}]")
    if recent.exists():
        return  # the open report already points at this; the gallery has every frame
    text = _t("[{label}] {contest} — {label} masala ochiq paytda ({when}) ekranda {hits} ko‘rindi."
              ).format(label=label, contest=shot.contest.title, when=when, hits=shot.hits)
    Report.objects.create(kind=Report.Kind.AUTO, reporter=None, target=shot.user, contest=shot.contest,
                          link=url[:300], text=text[:600])
    staff = list(User.objects.filter(is_staff=True, is_active=True).values_list("pk", flat=True))
    notify(staff, "report", f"screen-staff:{shot.pk}", f"{shot.user.username}: {text}", url)


def report_event(user, contest, kind: str, problem=None) -> None:
    """A recorder event staff should hear about at once: a second monitor. Once per participant and round."""
    from apps.accounts.models import User
    from apps.accounts.notifications import notify

    key = f"[{kind}]"
    if Report.objects.filter(kind=Report.Kind.AUTO, target=user, contest=contest, text__startswith=key).exists():
        return
    text = key + " " + _t("{contest} — kompyuterda ikkinchi monitor bor: yozuv uni ko‘rsatmaydi.").format(
        contest=contest.title)
    url = reverse("integrity:screen", args=[contest.pk]) + f"?user={user.pk}"
    Report.objects.create(kind=Report.Kind.AUTO, reporter=None, target=user, contest=contest, link=url,
                          text=text[:600])
    staff = list(User.objects.filter(is_staff=True, is_active=True).values_list("pk", flat=True))
    notify(staff, "report", f"screen-{kind}:{contest.pk}:{user.pk}", f"{user.username}: {text}", url)


def pop_warning(user, contest) -> str | None:
    """The warning for SUSPECT frames the participant hasn't been shown yet, marking them shown. It doesn't name
    what was seen (see _raise_report)."""
    fresh = ScreenShot.objects.filter(user=user, contest=contest, verdict=ScreenShot.Verdict.SUSPECT, warned=False)
    if not fresh.exists():
        return None
    fresh.update(warned=True)
    return _t("Ekraningizda taqiqlangan dastur yoki sayt ko‘rindi (AI yordamchisi, yechimlar sayti yoki messenjer). "
              "Darhol yoping: bu vaqti va masalasi bilan hakamlarga yuborildi.")


def purge(now=None) -> tuple[int, int]:
    """KEEP_DAYS after a round ends: pictures go, except of participants staff disqualified or struck a problem
    of; rows without a picture go too. PENDING frames stuck for 10 minutes (a lost job) are queued again.
    Returns (pictures deleted, rows deleted)."""
    from apps.contests.models import VoidedProblem

    now = now or timezone.now()
    for pk in ScreenShot.objects.filter(verdict=ScreenShot.Verdict.PENDING,
                                        at__lt=now - timedelta(minutes=10)).values_list("pk", flat=True)[:500]:
        _enqueue(pk)
    old = ScreenShot.objects.filter(contest__end__lt=now - timedelta(days=KEEP_DAYS))
    keep = set(Participation.objects.filter(disqualified=True).values_list("contest_id", "user_id"))
    keep |= set(VoidedProblem.objects.values_list("participation__contest_id", "participation__user_id"))
    pictures = 0
    for shot in old.exclude(image="").only("pk", "image", "contest_id", "user_id").iterator():
        if (shot.contest_id, shot.user_id) in keep:
            continue
        shot.image.delete(save=False)
        ScreenShot.objects.filter(pk=shot.pk).update(image="")
        pictures += 1
    rows, _ = old.filter(image="").delete()
    return pictures, rows
