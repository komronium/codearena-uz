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


# --- the review page: staff correct the application while approving --------------------------------------------------

def _review_url(req):
    return reverse("moderation:verification_review", args=[req.pk])


def _review_post(**kw):
    return {"action": "approve", "first_name": "Ali", "last_name": "Valiyev", "school": "Osiyo xalqaro universiteti", "group": "CS-21", **kw}


@pytest.mark.django_db
def test_staff_review_page_shows_the_application_and_its_fields(client, staff, pending):
    client.force_login(staff)
    page = client.get(_review_url(pending)).content.decode()
    for needle in ('value="Ali"', 'value="Valiyev"', 'value="CS-21"', 'id="id_school"', "Dilshod ustozning talabasi", 'name="reason"'):
        assert needle in page, needle
    assert 'data-value="Osiyo xalqaro universiteti"' in page


@pytest.mark.django_db
def test_staff_approves_with_corrections(client, staff, applicant, pending):
    client.force_login(staff)
    r = client.post(_review_url(pending), _review_post(first_name="Alisher", group="CS-22", school="__other__", school_other="12-maktab"))
    assert r.status_code == 302 and r.url == reverse("moderation:verifications")
    applicant.refresh_from_db()
    pending.refresh_from_db()
    assert applicant.verified_at is not None and pending.status == "approved"
    for holder in (applicant, pending):
        assert (holder.first_name, holder.group, holder.school) == ("Alisher", "CS-22", "12-maktab")


@pytest.mark.django_db
def test_a_blank_required_field_is_refused_and_nothing_changes(client, staff, applicant, pending):
    client.force_login(staff)
    for blank in ("group", "first_name", "school"):
        r = client.post(_review_url(pending), _review_post(**{blank: ""}))
        assert r.status_code == 200, blank
    applicant.refresh_from_db()
    pending.refresh_from_db()
    assert applicant.verified_at is None and pending.status == "pending" and pending.group == "CS-21"


@pytest.mark.django_db
def test_staff_reject_from_the_review_page_with_a_reason(client, staff, applicant, pending):
    client.force_login(staff)
    r = client.post(_review_url(pending), {"action": "reject", "reason": "Guruhingiz royxatda yoq"})
    assert r.status_code == 302
    pending.refresh_from_db()
    assert (pending.status, pending.reject_reason) == ("rejected", "Guruhingiz royxatda yoq")


@pytest.mark.django_db
def test_the_review_page_is_staff_only_and_knows_its_ids(client, applicant, staff, pending):
    client.force_login(applicant)
    assert client.get(_review_url(pending)).status_code == 403
    assert client.post(_review_url(pending), _review_post()).status_code == 403
    client.force_login(staff)
    assert client.get(reverse("moderation:verification_review", args=[pending.pk + 99])).status_code == 404


@pytest.mark.django_db
def test_a_decided_application_shows_its_result_and_no_form(client, staff, pending):
    client.force_login(staff)
    client.post(_review_url(pending), _review_post())
    page = client.get(_review_url(pending)).content.decode()
    assert 'name="action"' not in page and "Tasdiqlandi" in page
    r = client.post(_review_url(pending), _review_post(group="OTHER"), follow=True)
    assert "allaqachon hal qilingan" in r.content.decode()
    pending.refresh_from_db()
    assert pending.group == "CS-21"


@pytest.mark.django_db
def test_the_list_shows_school_and_group_and_links_the_review(client, staff, pending):
    client.force_login(staff)
    page = client.get(reverse("moderation:verifications")).content.decode()
    assert "Osiyo xalqaro universiteti" in page and "CS-21" in page and _review_url(pending) in page


@pytest.mark.django_db
def test_the_staff_user_form_edits_the_group_and_the_list_shows_it(client, staff, applicant):
    client.force_login(staff)
    assert 'name="group"' in client.get(reverse("moderation:user_edit", args=[applicant.pk])).content.decode()
    data = {"username": "ali", "email": "a@b.uz", "first_name": "Ali", "last_name": "V", "role": "student", "is_active": "on",
            "rating": "0", "school": "TATU", "location": "Toshkent", "group": "SE-1"}
    assert client.post(reverse("moderation:user_edit", args=[applicant.pk]), data).status_code == 302
    applicant.refresh_from_db()
    assert applicant.group == "SE-1"
    assert "SE-1" in client.get(reverse("moderation:users")).content.decode()


@pytest.mark.django_db
def test_the_profile_shows_the_group_and_a_user_cannot_set_it(client, applicant):
    User.objects.filter(pk=applicant.pk).update(group="CS-21", school="TATU", email="a@b.uz", first_name="Ali", location="Toshkent")
    client.force_login(applicant)
    assert "CS-21" in client.get(reverse("profile", args=[applicant.username])).content.decode()
    client.post(reverse("profile_edit"), {"username": "ali", "first_name": "Ali", "last_name": "", "location": "Toshkent",
                                          "school": "TATU", "email": "a@b.uz", "group": "HACKED"})
    applicant.refresh_from_db()
    assert applicant.group == "CS-21"
