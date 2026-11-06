from unittest.mock import patch

import pytest
from django.urls import reverse, set_script_prefix
from django.utils import timezone, translation

from apps.accounts import verification
from apps.accounts.models import Club, Notification, User, VerificationRequest
from apps.contests.models import Contest, Participation
from apps.problems.models import Language, Problem
from apps.problems.models import TestCase as SampleCase
from apps.submissions.models import Submission
from apps.accounts.verification import AlreadyPending, AlreadyVerified, apply, approve, is_verified, reject


@pytest.fixture(autouse=True)
def feature_on(settings):
    settings.VERIFICATION_REQUIRED = True


@pytest.fixture(autouse=True)
def default_language(settings):
    """Keep each test on the plain address and the site language (an earlier test may have left another prefix or language active)."""
    translation.activate(settings.LANGUAGE_CODE)
    set_script_prefix("/")
    yield
    translation.activate(settings.LANGUAGE_CODE)
    set_script_prefix("/")


@pytest.fixture
def student(db):
    return User.objects.create_user("ali", password="x")


@pytest.fixture
def staff(db):
    return User.objects.create_user("teacher", password="x", is_staff=True)


def _apply(user, **kw):
    data = {"first_name": " Ali ", "last_name": "Valiyev", "school": "Osiyo xalqaro universiteti", "group": "CS-21"}
    data.update(kw)
    return apply(user, **data)


@pytest.mark.django_db
def test_staff_and_flag_off_are_verified(student, staff, settings):
    assert is_verified(staff) is True
    assert is_verified(student) is False
    settings.VERIFICATION_REQUIRED = False
    assert is_verified(student) is True


@pytest.mark.django_db
def test_apply_creates_one_pending(student):
    req = _apply(student)
    assert req.status == VerificationRequest.Status.PENDING
    assert req.first_name == "Ali"
    assert verification.pending_request(student) == req
    with pytest.raises(AlreadyPending):
        _apply(student)
    assert VerificationRequest.objects.filter(user=student).count() == 1


@pytest.mark.django_db
def test_verified_user_cannot_apply(student):
    student.verified_at = timezone.now()
    student.save()
    with pytest.raises(AlreadyVerified):
        _apply(student)
    assert VerificationRequest.objects.count() == 0


@pytest.mark.django_db
def test_approve_marks_user_and_copies_name(student, staff):
    req = _apply(student)
    assert approve(req, staff) is True
    student.refresh_from_db()
    assert student.verified_at is not None
    assert (student.first_name, student.last_name) == ("Ali", "Valiyev")
    req.refresh_from_db()
    assert req.status == "approved"
    assert req.decided_by == staff
    assert req.decided_at is not None


@pytest.mark.django_db
def test_reject_then_apply_again(student, staff):
    req = _apply(student)
    assert reject(req, staff, "Guruh noto'g'ri") is True
    req.refresh_from_db()
    assert req.status == "rejected"
    assert req.reject_reason == "Guruh noto'g'ri"
    student.refresh_from_db()
    assert student.verified_at is None
    assert _apply(student, group="CS-22").status == "pending"


@pytest.mark.django_db
def test_second_decision_is_a_noop(student, staff):
    req = _apply(student)
    assert approve(req, staff) is True
    assert reject(req, staff, "kech") is False
    req.refresh_from_db()
    assert req.status == "approved"
    student.refresh_from_db()
    assert student.verified_at is not None


# --- who is told -------------------------------------------------------------------------------------------------------

@pytest.mark.django_db
def test_apply_tells_every_active_staff(student, staff, django_capture_on_commit_callbacks):
    other = User.objects.create_user("other-teacher", password="x", is_staff=True)
    User.objects.create_user("gone", password="x", is_staff=True, is_active=False)
    with patch("apps.accounts.verification.queue_notification") as queued:
        with django_capture_on_commit_callbacks(execute=True):
            _apply(student)
    assert {c.args[0] for c in queued.call_args_list} == {staff.pk, other.pk}
    for call in queued.call_args_list:
        assert call.args[1] == "notify_applications"
        assert "Ali Valiyev" in call.args[3] and "CS-21" in call.args[3]


@pytest.mark.django_db
def test_staff_message_escapes_what_the_applicant_typed(student, staff, django_capture_on_commit_callbacks):
    with patch("apps.accounts.verification.queue_notification") as queued:
        with django_capture_on_commit_callbacks(execute=True):
            _apply(student, first_name="<b>Ali", group="A&B")
    text = queued.call_args.args[3]
    assert "<b>" not in text and "&lt;b&gt;Ali" in text and "A&amp;B" in text


@pytest.mark.django_db
def test_approve_tells_the_applicant(student, staff, django_capture_on_commit_callbacks):
    req = _apply(student)
    with patch("apps.accounts.verification.queue_notification") as queued:
        with django_capture_on_commit_callbacks(execute=True):
            approve(req, staff)
    assert Notification.objects.filter(user=student, kind="verify").count() == 1
    assert student.pk in {c.args[0] for c in queued.call_args_list}


@pytest.mark.django_db
def test_reject_text_has_reason(student, staff, django_capture_on_commit_callbacks):
    req = _apply(student)
    with django_capture_on_commit_callbacks(execute=True):
        reject(req, staff, "Guruh noto'g'ri")
    assert "Guruh noto'g'ri" in Notification.objects.get(user=student, kind="verify").text


@pytest.mark.django_db
def test_noop_decision_sends_nothing(student, staff, django_capture_on_commit_callbacks):
    req = _apply(student)
    with django_capture_on_commit_callbacks(execute=True):
        approve(req, staff)
    with django_capture_on_commit_callbacks(execute=True):
        reject(req, staff, "kech")
    assert Notification.objects.filter(user=student).count() == 1


@pytest.mark.django_db
def test_unconfigured_bot_does_not_break_the_flow(student, staff, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        req = _apply(student)
        assert approve(req, staff) is True
    student.refresh_from_db()
    assert student.verified_at is not None


# --- the applicant's page and the banner ------------------------------------------------------------------------------

GOOD = {"first_name": "Ali", "last_name": "Valiyev", "school": "Osiyo xalqaro universiteti", "group": "CS-21"}


def test_apply_url_is_the_one_notifications_point_to():
    assert reverse("verify_apply") == verification.APPLY_URL


@pytest.mark.django_db
def test_apply_page_requires_login(client):
    r = client.get(reverse("verify_apply"))
    assert r.status_code == 302 and r.url.startswith(reverse("login"))


@pytest.mark.django_db
def test_apply_form_creates_request(client, student):
    client.force_login(student)
    r = client.post(reverse("verify_apply"), GOOD)
    assert r.status_code == 302 and r.url == reverse("verify_apply")
    req = VerificationRequest.objects.get(user=student)
    assert (req.status, req.group) == ("pending", "CS-21")


@pytest.mark.django_db
def test_double_post_makes_one_request(client, student):
    client.force_login(student)
    client.post(reverse("verify_apply"), GOOD)
    r = client.post(reverse("verify_apply"), GOOD)
    assert r.status_code == 302
    assert VerificationRequest.objects.filter(user=student).count() == 1


@pytest.mark.django_db
def test_missing_group_shows_an_error_and_creates_nothing(client, student):
    client.force_login(student)
    r = client.post(reverse("verify_apply"), {**GOOD, "group": " "})
    assert r.status_code == 200 and b'name="group"' in r.content
    assert VerificationRequest.objects.count() == 0


@pytest.mark.django_db
def test_verified_user_is_sent_home(client, student):
    student.verified_at = timezone.now()
    student.save()
    client.force_login(student)
    r = client.post(reverse("verify_apply"), GOOD)
    assert r.status_code == 302 and r.url == reverse("home")
    assert VerificationRequest.objects.count() == 0


@pytest.mark.django_db
def test_pending_state_is_shown_not_the_form(client, student):
    _apply(student)
    client.force_login(student)
    r = client.get(reverse("verify_apply"))
    assert b"chiqilmoqda" in r.content and b'name="group"' not in r.content


@pytest.mark.django_db
def test_rejected_reason_is_shown_and_reapply_works(client, student, staff):
    reject(_apply(student), staff, "Guruhingiz royxatda yoq")
    client.force_login(student)
    page = client.get(reverse("verify_apply"))
    assert "Guruhingiz royxatda yoq" in page.content.decode() and b'name="group"' in page.content
    client.post(reverse("verify_apply"), {**GOOD, "group": "CS-22"})
    assert verification.pending_request(student).group == "CS-22"


@pytest.mark.django_db
def test_banner_for_unverified_not_for_staff(client, student, staff):
    client.force_login(student)
    assert f'href="{verification.APPLY_URL}"'.encode() in client.get(reverse("home")).content
    client.force_login(staff)
    assert verification.APPLY_URL.encode() not in client.get(reverse("home")).content


# --- what an unverified person cannot do ------------------------------------------------------------------------------

@pytest.fixture
def python(db):
    return Language.objects.create(code="python", name="Python 3", docker_image="x", run_cmd="x")


@pytest.fixture
def problem(db, staff):
    p = Problem.objects.create(slug="a-plus-b", title="A + B", statement_md="x", author=staff, tl_ms=1000, points=10)
    SampleCase.objects.create(problem=p, input="1 2\n", expected="3\n", is_sample=True, order=0)
    return p


@pytest.fixture
def contest(db):
    now = timezone.now()
    return Contest.objects.create(title="Sprint", start=now - timezone.timedelta(hours=1), end=now + timezone.timedelta(hours=1))


@pytest.fixture
def verified(db):
    return User.objects.create_user("vali", password="x", verified_at=timezone.now())


def _sent_to_apply(response):
    return response.status_code == 302 and response.url == reverse("verify_apply")


@pytest.mark.django_db
@patch("apps.submissions.views.django_rq.enqueue")
def test_unverified_cannot_submit(enqueue, client, student, problem, python):
    client.force_login(student)
    r = client.post(reverse("submissions:submit", args=[problem.slug]), {"language": "python", "source": "print(1)"})
    assert _sent_to_apply(r)
    assert Submission.objects.count() == 0
    enqueue.assert_not_called()


@pytest.mark.django_db
def test_unverified_fetch_submit_gets_json_403(client, student, problem, python):
    client.force_login(student)
    r = client.post(reverse("submissions:submit", args=[problem.slug]), {"language": "python", "source": "print(1)"},
                    HTTP_X_FETCH="1")
    assert r.status_code == 403 and r.json()["error"]


@pytest.mark.django_db
@patch("apps.submissions.views.django_rq.get_queue")
def test_unverified_can_still_try_the_samples(get_queue, client, student, problem, python):
    get_queue.return_value.enqueue.return_value.id = "job1"
    client.force_login(student)
    r = client.post(reverse("submissions:trial", args=[problem.slug]), {"language": "python", "source": "x"})
    assert r.status_code == 200 and r.json() == {"id": "job1"}


@pytest.mark.django_db
def test_unverified_cannot_register_or_start_in_a_contest(client, student, contest):
    client.force_login(student)
    assert _sent_to_apply(client.post(reverse("contests:register", args=[contest.pk])))
    assert _sent_to_apply(client.post(reverse("contests:begin", args=[contest.pk])))
    assert _sent_to_apply(client.post(reverse("contests:virtual", args=[contest.pk])))
    assert _sent_to_apply(client.post(reverse("contests:ask_clarification", args=[contest.pk]), {"question": "?"}))
    assert Participation.objects.count() == 0


@pytest.mark.django_db
def test_unverified_can_read_contests_and_ratings(client, student, contest):
    client.force_login(student)
    for url in (reverse("contests:list"), reverse("contests:detail", args=[contest.pk]),
                reverse("contests:standings", args=[contest.pk]), reverse("rating")):
        assert client.get(url).status_code == 200, url


@pytest.mark.django_db
def test_unverified_blocked_from_duels_and_clubs(client, student, staff):
    club = Club.objects.create(name="Alpha", slug="alpha", join_code="code", owner=staff)
    client.force_login(student)
    assert _sent_to_apply(client.get(reverse("classroom:duels")))
    assert _sent_to_apply(client.get(reverse("classroom:duel_people")))
    assert _sent_to_apply(client.post(reverse("club_join", args=[club.slug]), {"code": "code"}))
    assert _sent_to_apply(client.post(reverse("club_create"), {"name": "Beta club"}))
    student.refresh_from_db()
    assert student.club_id is None and Club.objects.count() == 1


@pytest.mark.django_db
@patch("apps.submissions.views.django_rq.enqueue")
def test_verified_user_submits_normally(enqueue, client, verified, problem, python):
    client.force_login(verified)
    r = client.post(reverse("submissions:submit", args=[problem.slug]), {"language": "python", "source": "print(1)"})
    assert r.status_code == 302 and not _sent_to_apply(r)
    assert Submission.objects.filter(user=verified).count() == 1


@pytest.mark.django_db
def test_staff_registers_without_an_application(client, staff, contest):
    client.force_login(staff)
    r = client.post(reverse("contests:register", args=[contest.pk]))
    assert r.status_code == 302 and not _sent_to_apply(r)
    assert Participation.objects.filter(user=staff).exists()


# --- the wall for visitors who are not signed in ---------------------------------------------------------------------

def _to_login(response):
    return response.status_code == 302 and response.url.startswith(reverse("login"))


@pytest.mark.django_db
@pytest.mark.parametrize("path", ["/", "/problems/", "/contests/", "/accounts/rating/", "/accounts/top/"])
def test_a_visitor_who_is_not_signed_in_is_sent_to_login(client, path):
    assert _to_login(client.get(path))


@pytest.mark.django_db
def test_an_old_language_address_ends_at_the_login_page_for_a_visitor(client):
    response = client.get("/en/problems/", follow=True)
    assert [code for _, code in response.redirect_chain] == [301, 302]
    assert response.redirect_chain[-1][0].startswith(reverse("login"))


@pytest.mark.django_db
def test_the_login_page_keeps_the_original_address(client):
    r = client.get("/problems/")
    assert r.url == reverse("login") + "?next=/problems/"


@pytest.mark.django_db
@pytest.mark.parametrize("path", ["/accounts/login/", "/accounts/register/", "/accounts/password-reset/",
                                  "/healthz", "/robots.txt", "/api/v1/"])
def test_the_pages_a_visitor_needs_stay_open(client, path):
    assert client.get(path).status_code == 200


@pytest.mark.django_db
def test_the_telegram_webhook_is_not_walled(client):
    r = client.post("/accounts/telegram/webhook/", data="{}", content_type="application/json")
    assert not _to_login(r)


@pytest.mark.django_db
def test_an_unverified_signed_in_user_is_not_walled(client, student):
    client.force_login(student)
    assert client.get("/").status_code == 200
    assert client.get("/problems/").status_code == 200


@pytest.mark.django_db
def test_the_wall_is_off_with_the_flag(client, settings):
    settings.VERIFICATION_REQUIRED = False
    assert client.get("/").status_code == 200


# --- the whole story --------------------------------------------------------------------------------------------------

@pytest.mark.django_db
@patch("apps.submissions.views.django_rq.enqueue")
def test_full_flow(enqueue, client, student, staff, problem, python, django_capture_on_commit_callbacks):
    submit = reverse("submissions:submit", args=[problem.slug])
    code = {"language": "python", "source": "print(1)"}

    assert _to_login(client.get("/problems/"))  # a visitor sees the login page

    client.force_login(student)
    assert _sent_to_apply(client.post(submit, code))  # signed in, but not let in yet
    client.post(reverse("verify_apply"), GOOD)
    waiting = verification.pending_request(student)
    assert waiting is not None and Submission.objects.count() == 0

    client.force_login(staff)
    with django_capture_on_commit_callbacks(execute=True):
        client.post(reverse("moderation:verification_approve", args=[waiting.pk]))

    client.force_login(student)
    r = client.post(submit, code)  # now let in
    assert r.status_code == 302 and not _sent_to_apply(r)
    assert Submission.objects.filter(user=student).count() == 1
    assert Notification.objects.filter(user=student, kind="verify").count() == 1
    assert verification.APPLY_URL.encode() not in client.get(reverse("home")).content  # and the banner is gone
