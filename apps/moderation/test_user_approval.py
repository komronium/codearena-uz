"""The staff users list shows each person's own approval (besides the email's), and staff can approve anybody without an application."""
import re

import pytest
from django.urls import reverse, set_script_prefix
from django.utils import timezone, translation

from apps.accounts import verification
from apps.accounts.models import Notification, User, VerificationRequest


@pytest.fixture(autouse=True)
def feature_on(settings):
    settings.VERIFICATION_REQUIRED = True
    translation.activate(settings.LANGUAGE_CODE)
    set_script_prefix("/")
    yield
    translation.activate(settings.LANGUAGE_CODE)
    set_script_prefix("/")


@pytest.fixture
def staff(db):
    return User.objects.create_user("teacher", password="x", is_staff=True)


def _user(name, **kw):
    return User.objects.create_user(name, password="x", email=f"{name}@example.uz", **kw)


def _row(page, username):
    """The table row of one user, as text."""
    match = re.search(r"<tr[^>]*>(?:(?!</tr>).)*/accounts/profile/%s/(?:(?!</tr>).)*</tr>" % username, page, flags=re.S)
    assert match, username
    return match.group(0)


@pytest.fixture
def people(db, staff):
    approved = _user("approved_u", verified_at=timezone.now())
    waiting = _user("waiting_u")
    verification.apply(waiting, first_name="Wa", last_name="It", school="TATU", group="G-1")
    rejected = _user("rejected_u")
    verification.reject(verification.apply(rejected, first_name="Re", last_name="Ject", school="TATU", group="G-2"), staff, "yoq")
    plain = _user("plain_u")
    return dict(approved=approved, waiting=waiting, rejected=rejected, plain=plain)


@pytest.mark.django_db
def test_the_list_shows_each_persons_own_approval(client, staff, people):
    client.force_login(staff)
    page = client.get(reverse("moderation:users")).content.decode()
    assert "Tasdiqlangan" in _row(page, "approved_u")
    assert "Ariza kutmoqda" in _row(page, "waiting_u")
    assert "Rad etilgan" in _row(page, "rejected_u")
    assert "Tasdiqlanmagan" in _row(page, "plain_u")
    assert "Tasdiqlanmagan" not in _row(page, "teacher") and "Admin" in _row(page, "teacher")  # staff are never asked


def _table(response):
    return response.content.decode().split("<tbody>")[1].split("</tbody>")[0]  # the rows only: the menus link the viewer's own profile


@pytest.mark.django_db
def test_the_list_filters_by_approval_and_counts(client, staff, people):
    client.force_login(staff)
    unapproved = _table(client.get(reverse("moderation:users"), {"role": "notapproved"}))
    for name in ("waiting_u", "rejected_u", "plain_u"):
        assert f"/accounts/profile/{name}/" in unapproved
    assert "/accounts/profile/approved_u/" not in unapproved and "/accounts/profile/teacher/" not in unapproved
    pending = _table(client.get(reverse("moderation:users"), {"role": "pending"}))
    assert "/accounts/profile/waiting_u/" in pending and "/accounts/profile/plain_u/" not in pending
    counts = client.get(reverse("moderation:users")).context["counts"]
    assert counts["notapproved"] == 3 and counts["pending"] == 1


@pytest.mark.django_db
def test_staff_approve_someone_who_never_applied(client, staff, people, django_capture_on_commit_callbacks):
    plain = people["plain"]
    client.force_login(staff)
    with django_capture_on_commit_callbacks(execute=True):
        r = client.post(reverse("moderation:user_approve", args=[plain.pk]))
    assert r.status_code == 302 and r.url == reverse("moderation:users")
    plain.refresh_from_db()
    assert plain.verified_at is not None and plain.first_name == ""  # nothing else on the profile is invented
    assert Notification.objects.filter(user=plain, kind="verify").count() == 1  # and they are told
    assert not VerificationRequest.objects.filter(user=plain).exists()


@pytest.mark.django_db
def test_approving_someone_with_a_waiting_application_closes_it(client, staff, people):
    waiting = people["waiting"]
    client.force_login(staff)
    client.post(reverse("moderation:user_approve", args=[waiting.pk]))
    waiting.refresh_from_db()
    request = VerificationRequest.objects.get(user=waiting)
    assert request.status == "approved" and request.decided_by == staff
    assert (waiting.verified_at, waiting.school, waiting.group, waiting.first_name) != (None, "", "", "") and waiting.group == "G-1"


@pytest.mark.django_db
def test_approving_twice_or_a_staff_member_changes_nothing(client, staff, people):
    client.force_login(staff)
    approved = people["approved"]
    before = User.objects.get(pk=approved.pk).verified_at
    r = client.post(reverse("moderation:user_approve", args=[approved.pk]), follow=True)
    assert "allaqachon" in r.content.decode()
    assert User.objects.get(pk=approved.pk).verified_at == before
    assert client.post(reverse("moderation:user_approve", args=[staff.pk]), follow=True).status_code == 200


@pytest.mark.django_db
def test_only_staff_can_approve_and_only_by_post(client, staff, people):
    plain = people["plain"]
    assert client.post(reverse("moderation:user_approve", args=[plain.pk])).status_code == 302  # a visitor: to login
    client.force_login(people["approved"])
    assert client.post(reverse("moderation:user_approve", args=[plain.pk])).status_code == 403
    client.force_login(staff)
    assert client.get(reverse("moderation:user_approve", args=[plain.pk])).status_code == 405
    assert client.post(reverse("moderation:user_approve", args=[plain.pk + 999])).status_code == 404
    plain.refresh_from_db()
    assert plain.verified_at is None


def _checked(html):
    box = re.search(r'<input[^>]*name="verified"[^>]*>', html)
    assert box, "no approval checkbox on the form"
    return " checked" in box.group(0)


@pytest.mark.django_db
def test_the_edit_form_shows_and_changes_the_approval(client, staff, people):
    plain = people["plain"]
    client.force_login(staff)
    url = reverse("moderation:user_edit", args=[plain.pk])
    assert _checked(client.get(url).content.decode()) is False
    data = {"username": "plain_u", "email": "plain_u@example.uz", "first_name": "", "last_name": "", "role": "student", "is_active": "on",
            "rating": "0", "school": "", "group": "", "location": ""}
    assert client.post(url, {**data, "verified": "on"}).status_code == 302
    plain.refresh_from_db()
    assert plain.verified_at is not None
    assert _checked(client.get(url).content.decode()) is True
    assert client.post(url, data).status_code == 302  # the box left empty takes the approval back
    plain.refresh_from_db()
    assert plain.verified_at is None
