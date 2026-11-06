import pytest
from django.utils import timezone

from apps.accounts import verification
from apps.accounts.models import User, VerificationRequest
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
