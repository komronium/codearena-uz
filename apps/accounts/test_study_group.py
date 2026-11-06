"""A study place and a group: stated in the application, corrected by staff while approving, kept on the user."""
from unittest.mock import patch

import pytest
from django.urls import reverse, set_script_prefix
from django.utils import translation

from apps.accounts.models import User, VerificationRequest
from apps.accounts.verification import apply, approve

GOOD = {"first_name": "Ali", "last_name": "Valiyev", "school": "Osiyo xalqaro universiteti", "group": "CS-21"}


@pytest.fixture(autouse=True)
def feature_on(settings):
    settings.VERIFICATION_REQUIRED = True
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
    return apply(user, **{**GOOD, **kw})


@pytest.mark.django_db
@pytest.mark.parametrize("missing", ["school", "group", "first_name"])
def test_the_application_needs_a_study_place_and_a_group(client, student, missing):
    client.force_login(student)
    response = client.post(reverse("verify_apply"), {**GOOD, missing: ""})
    assert response.status_code == 200 and VerificationRequest.objects.count() == 0


@pytest.mark.django_db
def test_a_listed_university_is_stored_in_the_lists_spelling(client, student):
    client.force_login(student)
    client.post(reverse("verify_apply"), {**GOOD, "school": "__other__", "school_other": "oxu 2-att-25"})
    assert VerificationRequest.objects.get(user=student).school == "Osiyo xalqaro universiteti"


@pytest.mark.django_db
def test_a_written_unlisted_place_is_kept(client, student):
    client.force_login(student)
    client.post(reverse("verify_apply"), {**GOOD, "school": "__other__", "school_other": "12-maktab"})
    assert VerificationRequest.objects.get(user=student).school == "12-maktab"


@pytest.mark.django_db
def test_other_with_nothing_written_is_refused(client, student):
    client.force_login(student)
    response = client.post(reverse("verify_apply"), {**GOOD, "school": "__other__", "school_other": "  "})
    assert response.status_code == 200 and "O‘quv joyini yozing" in response.content.decode()
    assert VerificationRequest.objects.count() == 0


@pytest.mark.django_db
def test_the_application_page_offers_the_school_picker_and_no_city(client, student):
    client.force_login(student)
    page = client.get(reverse("verify_apply")).content.decode()
    assert 'id="id_school"' in page and 'id="id_school_other"' in page and 'id="id_location"' not in page
    assert 'id="places-data"' in page and "js/places.js" in page


@pytest.mark.django_db
def test_approving_copies_school_and_group_to_the_user(student, staff):
    req = _apply(student, school="Buxoro davlat universiteti", group="BDU-2")
    assert approve(req, staff) is True
    student.refresh_from_db()
    assert (student.school, student.group, student.first_name, student.last_name) == ("Buxoro davlat universiteti", "BDU-2", "Ali", "Valiyev")


@pytest.mark.django_db
def test_approve_with_corrections_stores_the_corrected_values(student, staff):
    req = _apply(student, group="CS-2")
    assert approve(req, staff, {"first_name": " Alisher ", "last_name": "Valiyev", "school": "Buxoro davlat universiteti", "group": "CS-21"}) is True
    student.refresh_from_db()
    req.refresh_from_db()
    for holder in (student, req):
        assert (holder.first_name, holder.school, holder.group) == ("Alisher", "Buxoro davlat universiteti", "CS-21")


@pytest.mark.django_db
def test_a_second_decision_keeps_the_first_corrections(student, staff):
    req = _apply(student)
    assert approve(req, staff, {"first_name": "Alisher", "last_name": "V", "school": "TATU", "group": "G-1"}) is True
    assert approve(req, staff, {"first_name": "Other", "last_name": "X", "school": "Y", "group": "G-9"}) is False
    student.refresh_from_db()
    assert (student.first_name, student.group) == ("Alisher", "G-1")


@pytest.mark.django_db
def test_the_staff_message_names_the_study_place(student, staff, django_capture_on_commit_callbacks):
    with patch("apps.accounts.verification.queue_notification") as queued:
        with django_capture_on_commit_callbacks(execute=True):
            _apply(student)
    assert "Osiyo xalqaro universiteti" in queued.call_args.args[3]
