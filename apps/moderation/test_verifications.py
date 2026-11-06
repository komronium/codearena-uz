import pytest
from django.urls import reverse, set_script_prefix
from django.utils import timezone, translation

from apps.accounts import verification
from apps.accounts.models import User, VerificationRequest


@pytest.fixture(autouse=True)
def feature_on(settings):
    settings.VERIFICATION_REQUIRED = True


@pytest.fixture(autouse=True)
def default_language(settings):
    translation.activate(settings.LANGUAGE_CODE)
    set_script_prefix("/")
    yield
    translation.activate(settings.LANGUAGE_CODE)
    set_script_prefix("/")


@pytest.fixture
def staff(db):
    return User.objects.create_user("teacher", password="x", is_staff=True)


@pytest.fixture
def applicant(db):
    return User.objects.create_user("ali", password="x")


@pytest.fixture
def pending(applicant):
    return verification.apply(applicant, first_name="Ali", last_name="Valiyev", school="Osiyo xalqaro universiteti", group="CS-21", note="Dilshod ustozning talabasi")


@pytest.mark.django_db
def test_the_list_is_for_staff_only(client, applicant):
    assert client.get(reverse("moderation:verifications")).status_code == 302
    client.force_login(applicant)
    assert client.get(reverse("moderation:verifications")).status_code == 403


@pytest.mark.django_db
def test_staff_sees_who_applied(client, staff, pending):
    client.force_login(staff)
    page = client.get(reverse("moderation:verifications")).content.decode()
    assert "Valiyev" in page and "CS-21" in page and "Dilshod ustozning talabasi" in page
    assert reverse("moderation:verification_approve", args=[pending.pk]) in page
    assert reverse("moderation:verification_reject", args=[pending.pk]) in page


@pytest.mark.django_db
def test_staff_approves(client, staff, applicant, pending):
    client.force_login(staff)
    r = client.post(reverse("moderation:verification_approve", args=[pending.pk]))
    assert r.status_code == 302 and r.url == reverse("moderation:verifications")
    applicant.refresh_from_db()
    assert applicant.verified_at is not None
    pending.refresh_from_db()
    assert pending.decided_by == staff


@pytest.mark.django_db
def test_staff_rejects_with_a_reason(client, staff, applicant, pending):
    client.force_login(staff)
    client.post(reverse("moderation:verification_reject", args=[pending.pk]), {"reason": "Guruhingiz royxatda yoq"})
    pending.refresh_from_db()
    assert (pending.status, pending.reject_reason) == ("rejected", "Guruhingiz royxatda yoq")
    applicant.refresh_from_db()
    assert applicant.verified_at is None


@pytest.mark.django_db
def test_deciding_twice_changes_nothing_and_says_so(client, staff, applicant, pending):
    client.force_login(staff)
    client.post(reverse("moderation:verification_reject", args=[pending.pk]), {"reason": "x"})
    r = client.post(reverse("moderation:verification_approve", args=[pending.pk]), follow=True)
    assert "allaqachon hal qilingan" in r.content.decode()
    applicant.refresh_from_db()
    assert applicant.verified_at is None


@pytest.mark.django_db
def test_the_decision_urls_take_post_only_and_known_ids(client, staff, pending):
    client.force_login(staff)
    assert client.get(reverse("moderation:verification_approve", args=[pending.pk])).status_code == 405
    assert client.get(reverse("moderation:verification_reject", args=[pending.pk])).status_code == 405
    assert client.post(reverse("moderation:verification_approve", args=[pending.pk + 99])).status_code == 404


@pytest.mark.django_db
def test_a_student_cannot_decide(client, applicant, pending):
    client.force_login(applicant)
    assert client.post(reverse("moderation:verification_approve", args=[pending.pk])).status_code == 403
    applicant.refresh_from_db()
    assert applicant.verified_at is None


@pytest.mark.django_db
def test_history_names_who_decided(client, staff, pending):
    client.force_login(staff)
    client.post(reverse("moderation:verification_approve", args=[pending.pk]))
    page = client.get(reverse("moderation:verifications")).content.decode()
    assert "teacher" in page and reverse("moderation:verification_approve", args=[pending.pk]) not in page


@pytest.mark.django_db
def test_the_pending_count_reaches_the_staff_menu_and_clears_on_decision(client, staff, pending):
    from apps.home.context_processors import _staff_todo
    from django.core.cache import cache

    cache.delete("nav-staff-todo")
    assert _staff_todo()["verifications"] == 1
    client.force_login(staff)
    client.post(reverse("moderation:verification_approve", args=[pending.pk]))
    assert _staff_todo()["verifications"] == 0
    assert VerificationRequest.objects.filter(status="pending").count() == 0
