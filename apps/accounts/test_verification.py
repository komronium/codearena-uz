from unittest.mock import patch

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts import verification
from apps.accounts.models import Notification, User, VerificationRequest
from apps.accounts.verification import AlreadyPending, AlreadyVerified, apply, approve, is_verified, reject


@pytest.fixture(autouse=True)
def feature_on(settings):
    settings.VERIFICATION_REQUIRED = True


@pytest.fixture
def student(db):
    return User.objects.create_user("ali", password="x")


@pytest.fixture
def staff(db):
    return User.objects.create_user("teacher", password="x", is_staff=True)


def _apply(user, **kw):
    data = {"first_name": " Ali ", "last_name": "Valiyev", "group": "CS-21"}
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

GOOD = {"first_name": "Ali", "last_name": "Valiyev", "group": "CS-21"}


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
