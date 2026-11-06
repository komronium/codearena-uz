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


# --- the boards filter by group ---------------------------------------------------------------------------------------

ROWS = [("Buxoro", "BDU", "CS-21"), ("Buxoro", "BDU", "CS-22"), ("Toshkent", "TATU", "CS-21"), ("Toshkent", "TATU", "")]


def test_board_geo_filters_by_group_too(rf):
    from apps.accounts.geo import board_geo

    cond, ctx = board_geo(rf.get("/", {"group": "CS-21"}), ROWS)
    assert cond == {"group": "CS-21"} and ctx["geo"]["group"] == "CS-21" and ctx["geo"]["active"]
    assert dict(ctx["geo"]["groups"]) == {"CS-21": 2, "CS-22": 1}
    cond, ctx = board_geo(rf.get("/", {"city": "Buxoro"}), ROWS)
    assert dict(ctx["geo"]["groups"]) == {"CS-21": 1, "CS-22": 1}  # the groups of the people that choice leaves
    cond, ctx = board_geo(rf.get("/", {"school": "TATU", "group": "CS-21"}), ROWS)
    assert cond == {"school": "TATU", "group": "CS-21"} and dict(ctx["geo"]["cities"]) == {"Toshkent": 1}
    cond, ctx = board_geo(rf.get("/", {"group": "XX-9"}), ROWS)
    assert cond == {} and ctx["geo"]["group"] == "" and not ctx["geo"]["active"]  # a group nobody on the board has is dropped
    cond, ctx = board_geo(rf.get("/", {"group": "CS-21"}), [("Buxoro", "BDU", ""), ("Toshkent", "", "")])
    assert ctx["geo"]["groups"] == [] and cond == {}


def _rated(name, rating, group="", **kw):
    from datetime import timedelta

    from django.utils import timezone

    from apps.contests.models import Contest, Participation
    user = User.objects.create_user(name, password="x", rating=rating, group=group, **kw)
    contest = Contest.objects.create(title=f"c-{name}", start=timezone.now() - timedelta(days=2), end=timezone.now() - timedelta(days=1))
    Participation.objects.create(contest=contest, user=user, rating_before=1200, rating_after=rating)
    return user


@pytest.mark.django_db
def test_the_rating_board_filters_by_group(client, settings):
    settings.VERIFICATION_REQUIRED = False  # the boards are open to a visitor when the site is
    _rated("aaa_1", 1500, group="A-1")
    _rated("bbb_2", 1400, group="B-1")
    _rated("ccc_3", 1300, group="A-1")
    page = client.get(reverse("rating")).content.decode()
    assert "Barcha guruhlar" in page and "A-1" in page and "B-1" in page
    response = client.get(reverse("rating"), {"group": "A-1"})
    body = response.content.decode()
    assert "aaa_1" in body and "ccc_3" in body and "bbb_2" not in body
    assert [(u.username, u.rank) for u in response.context["users"]] == [("aaa_1", 1), ("ccc_3", 2)]  # ranked within the group


@pytest.mark.django_db
def test_the_group_dropdown_is_hidden_while_nobody_has_a_group(client, settings):
    settings.VERIFICATION_REQUIRED = False
    _rated("aaa_1", 1500)
    _rated("bbb_2", 1400, location="Buxoro")
    page = client.get(reverse("rating")).content.decode()
    assert "Barcha guruhlar" not in page and "Barcha shaharlar" in page
    assert client.get(reverse("rating"), {"group": "A-1"}).status_code == 200  # an unknown group is ignored


@pytest.mark.django_db
@pytest.mark.parametrize("name", ["top", "duel_board", "badge_board"])
def test_the_other_boards_filter_by_group(client, settings, name):
    settings.VERIFICATION_REQUIRED = False
    User.objects.create_user("aaa_1", password="x", practice_points=50, group="A-1")
    User.objects.create_user("bbb_2", password="x", practice_points=40, group="B-1")
    response = client.get(reverse(name), {"group": "A-1"})
    assert response.status_code == 200
    if name == "top":
        body = response.content.decode().split("<tbody>")[1]
        assert "aaa_1" in body and "bbb_2" not in body
