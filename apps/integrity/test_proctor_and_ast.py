"""Tests for AST untaught-constructs check, single-device session lock, fullscreen/rules, CSV export, and camera proctoring."""
from datetime import timedelta
from io import BytesIO
from pathlib import Path
import shutil

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from apps.accounts.models import User
from apps.contests.management.commands.add_codearena_round_21 import DATA as ROUND21_DATA
from apps.contests.models import Contest, ContestProblem, Participation
from apps.integrity.ast_check import untaught_constructs
from apps.integrity.evidence import contest_evidence
from apps.integrity.models import FocusEvent, ProctorFrame
from apps.problems.models import Language, Problem
from apps.submissions.models import Submission


@pytest.fixture
def python_lang(db):
    return Language.objects.get_or_create(code="python", defaults={"name": "Python 3", "is_active": True})[0]


@pytest.fixture
def live_contest(db):
    now = timezone.now()
    return Contest.objects.create(
        title="Live Test",
        start=now - timedelta(minutes=10),
        end=now + timedelta(minutes=50),
        type=Contest.Type.CF,
        beginner_python_check=True,
        camera_proctor=True,
    )


@pytest.fixture
def student(db):
    return User.objects.create_user("student1", password="x")


@pytest.fixture
def staff(db):
    return User.objects.create_user("staff1", password="x", is_staff=True)


def _jpeg_bytes(color=(120, 140, 160), size=(640, 480)):
    buf = BytesIO()
    Image.new("RGB", size, color).save(buf, format="JPEG")
    return buf.getvalue()


def test_ast_check_catches_ai_idioms_and_passes_all_round21_solutions():
    assert "generator ifoda" in untaught_constructs("print(sum(int(input()) for _ in range(int(input()))))")
    assert "f-string" in untaught_constructs('print(f"{1}")')
    assert "import re" in untaught_constructs("import re\nprint(1)")
    assert "sorted(key=...)" in untaught_constructs("sorted(['a'], key=len)")
    assert "map()" in untaught_constructs("list(map(int, input().split()))")
    assert "ternary" in untaught_constructs("print(1 if True else 2)")
    assert "lambda" in untaught_constructs("f = lambda x: x + 1")
    assert untaught_constructs("import math\nprint(math.sqrt(4))") == []
    assert untaught_constructs("def broken(:") == []
    for md in ROUND21_DATA:
        assert untaught_constructs(md["solution"]) == [], md["slug"]


@pytest.mark.django_db
def test_beginner_python_check_flags_untaught_and_fast_solve_only_when_enabled(client, live_contest, student, staff, python_lang):
    p = Problem.objects.create(
        slug="beg-fast", title="Beg", statement_md="x", difficulty=Problem.Difficulty.BEGINNER, author=staff
    )
    ContestProblem.objects.create(contest=live_contest, problem=p, label="A", order=0, points=400)
    Participation.objects.create(user=student, contest=live_contest)
    FocusEvent.objects.create(user=student, contest=live_contest, kind=FocusEvent.Kind.VIEW, problem=p)
    Submission.objects.create(
        user=student,
        problem=p,
        contest=live_contest,
        language=python_lang,
        source="print(sum(int(input()) for _ in range(2)))",
        verdict="AC",
    )

    ev = contest_evidence(live_contest)
    assert any(e.kind == "untaught" for e in ev[student.pk])

    client.force_login(staff)
    resp = client.get(reverse("integrity:contest_report", args=[live_contest.pk]))
    assert resp.status_code == 200
    assert len(resp.context["suspicious"]) == 1
    assert resp.context["suspicious"][0]["too_fast"] is True

    # When beginner_python_check is False, neither untaught nor beginner fast-solve fires.
    live_contest.beginner_python_check = False
    live_contest.save(update_fields=["beginner_python_check"])
    ev_off = contest_evidence(live_contest)
    assert not any(e.kind == "untaught" for e in ev_off.get(student.pk, []))
    resp_off = client.get(reverse("integrity:contest_report", args=[live_contest.pk]))
    assert len(resp_off.context["suspicious"]) == 0


@pytest.mark.django_db
def test_single_device_lock_displacement_claim_and_submit_block(client, live_contest, student, staff, python_lang):
    p = Problem.objects.create(
        slug="dev-lock", title="Lock", statement_md="x", difficulty=Problem.Difficulty.BEGINNER, author=staff
    )
    ContestProblem.objects.create(contest=live_contest, problem=p, label="A", order=0, points=200)
    Participation.objects.create(user=student, contest=live_contest)
    client.force_login(student)

    # First device claims session automatically.
    r1 = client.post(reverse("integrity:beat"), {"contest_id": live_contest.pk, "device": "dev-1"})
    assert r1.status_code == 200 and r1.json() == {"ok": True, "displaced": False}

    # Second device without claim=1 is displaced.
    r2 = client.post(reverse("integrity:beat"), {"contest_id": live_contest.pk, "device": "dev-2"})
    assert r2.status_code == 200 and r2.json() == {"ok": True, "displaced": True}

    # Stale/other device trying to submit gets 409.
    sub_url = reverse("submissions:submit", args=[p.slug])
    r_block = client.post(
        sub_url,
        {"language": python_lang.code, "source": "print(1)", "device": "dev-2"},
        HTTP_X_FETCH="1",
    )
    assert r_block.status_code == 409

    # Second device claims session explicitly -> logs SWITCH and updates active_device.
    r3 = client.post(reverse("integrity:beat"), {"contest_id": live_contest.pk, "device": "dev-2", "claim": "1"})
    assert r3.status_code == 200 and r3.json() == {"ok": True, "displaced": False}
    assert FocusEvent.objects.filter(user=student, contest=live_contest, kind=FocusEvent.Kind.SWITCH).exists()
    assert Participation.objects.get(user=student, contest=live_contest).active_device == "dev-2"


@pytest.mark.django_db
def test_camera_proctor_upload_security_evidence_csv_and_cleanup(client, settings, tmp_path, live_contest, student, staff, python_lang):
    settings.MEDIA_ROOT = str(tmp_path)
    p = Problem.objects.create(
        slug="cam-p", title="Cam", statement_md="x", difficulty=Problem.Difficulty.BEGINNER, author=staff
    )
    ContestProblem.objects.create(contest=live_contest, problem=p, label="A", order=0, points=200)
    Participation.objects.create(user=student, contest=live_contest)
    other = User.objects.create_user("nocam", password="x")
    Participation.objects.create(user=other, contest=live_contest)
    Submission.objects.create(user=other, problem=p, contest=live_contest, language=python_lang, source="print(1)", verdict="AC")
    Submission.objects.create(user=student, problem=p, contest=live_contest, language=python_lang, source="print(1)", verdict="AC")

    client.force_login(student)
    # Upload 1 normal frame + 3 black (covered) frames.
    r_ok = client.post(
        reverse("integrity:proctor_snap"),
        {"contest_id": live_contest.pk, "problem_id": p.pk, "frame": SimpleUploadedFile("s.jpg", _jpeg_bytes((150, 150, 150)), "image/jpeg")},
    )
    assert r_ok.status_code == 200 and r_ok.json()["covered"] is False

    for i in range(3):
        r_blk = client.post(
            reverse("integrity:proctor_snap"),
            {"contest_id": live_contest.pk, "frame": SimpleUploadedFile(f"b{i}.jpg", _jpeg_bytes((0, 0, 0)), "image/jpeg")},
        )
        assert r_blk.status_code == 200 and r_blk.json()["covered"] is True

    frame = ProctorFrame.objects.filter(contest=live_contest, user=student).first()
    assert frame is not None
    saved = Path(settings.MEDIA_ROOT) / frame.image
    assert saved.is_file()
    with Image.open(saved) as im:
        assert im.size[0] <= 320 and im.size[1] <= 240

    # Public /media/proctor/... MUST return 404.
    assert client.get(f"/media/{frame.image}").status_code == 404
    # Private staff endpoint returns 302/403 for student.
    img_url = reverse("integrity:proctor_image", args=[frame.pk])
    assert client.get(img_url).status_code in (302, 403)

    # Evidence checks: other -> no_camera, student -> cam_covered.
    ev = contest_evidence(live_contest)
    assert any(e.kind == "no_camera" for e in ev[other.pk])
    assert any(e.kind == "cam_covered" for e in ev[student.pk])

    # Staff can view image, filmstrip page, and CSV export.
    client.force_login(staff)
    r_img = client.get(img_url)
    assert r_img.status_code == 200 and r_img["Content-Type"] == "image/jpeg"
    assert client.get(reverse("integrity:proctor_user", args=[live_contest.pk, student.pk])).status_code == 200
    r_csv = client.get(reverse("integrity:contest_report_csv", args=[live_contest.pk]))
    assert r_csv.status_code == 200 and "text/csv" in r_csv["Content-Type"]
    body = r_csv.content.decode("utf-8")
    assert "student1" in body and "nocam" in body

    # Cleanup removes aged frames + files.
    ProctorFrame.objects.filter(pk=frame.pk).update(at=timezone.now() - timedelta(days=20))
    call_command("cleanup_proctor", days=14, verbosity=0)
    assert not ProctorFrame.objects.filter(pk=frame.pk).exists()
    assert not saved.exists()
    shutil.rmtree(tmp_path, ignore_errors=True)
