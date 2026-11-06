"""The site has no notion of a person's country: nobody is asked for one, nothing filters or labels by it. The stored
value stays in the database."""
import re
from pathlib import Path

import pytest
from django.conf import settings as django_settings
from django.urls import reverse
from django.utils import timezone

from apps.accounts import onboarding, places
from apps.accounts.forms import ProfileEditForm, WelcomeForm
from apps.accounts.models import User

ROOT = Path(django_settings.BASE_DIR)


def _user(**kw):
    data = dict(email="ali@example.com", first_name="Ali", last_name="Valiyev", location="Toshkent",
                email_verified_at=timezone.now())
    return User.objects.create_user("ali", password="x", **{**data, **kw})


def _profile_post(user, **kw):
    data = {"username": user.username, "first_name": user.first_name, "last_name": user.last_name,
            "location": user.location, "school": "", "email": user.email}
    return {**data, **kw}


@pytest.mark.django_db
def test_the_gate_asks_no_country(settings):
    settings.ACCOUNT_GATE = True
    for country in ("", "US", "UZ"):
        user = _user(country=country)
        assert onboarding.missing(user) == [] and not onboarding.needs_gate(user), country
        user.delete()
    assert "Davlat" not in onboarding.missing(User(username="x"))


@pytest.mark.django_db
def test_profile_forms_have_no_country_field():
    assert "country" not in ProfileEditForm().fields
    assert "country" not in WelcomeForm(instance=_user()).fields


@pytest.mark.django_db
def test_the_profile_saves_without_a_country_and_tidies_the_city(client):
    user = _user(country="US")
    client.force_login(user)
    response = client.post(reverse("profile_edit"), _profile_post(user, location="bukhara"))
    assert response.status_code == 302
    user.refresh_from_db()
    assert user.location == "Buxoro" and user.country == "US"  # the stored value is left alone


@pytest.mark.django_db
def test_a_foreign_city_survives_a_save(client):
    user = _user(location="Moskva")
    client.force_login(user)
    client.post(reverse("profile_edit"), _profile_post(user, location="__other__", location_other="Moskva"))
    user.refresh_from_db()
    assert user.location == "Moskva"
    assert 'data-value="Moskva"' in client.get(reverse("profile_edit")).content.decode()


@pytest.mark.django_db
def test_the_profile_and_welcome_pages_show_no_country_picker(client, settings):
    settings.ACCOUNT_GATE = True
    user = _user(email_verified_at=None, location="")
    client.force_login(user)
    for name in ("profile_edit", "welcome"):
        page = client.get(reverse(name)).content.decode()
        assert "id_country" not in page and 'name="country"' not in page and not re.search(r"\bDavlat\b", page), name


def test_places_are_uzbekistan_only():
    assert set(places.CITIES) == {"UZ"} and set(places.SCHOOLS) == {"UZ"}
    assert set(places.payload()["cities"]) == {"UZ"} and set(places.payload()["schools"]) == {"UZ"}
    script = (ROOT / "static" / "js" / "places.js").read_text(encoding="utf-8")
    assert "id_country" not in script and "country.value" not in script


@pytest.mark.django_db
def test_staff_user_pages_have_no_country(client):
    staff = User.objects.create_user("teacher", password="x", is_staff=True)
    other = _user(country="US")
    client.force_login(staff)
    page = client.get(reverse("moderation:users")).content.decode()
    assert 'name="country"' not in page and "country-filter" not in page
    rows = lambda html: re.findall(r"/moderation/users/\d+/edit/", html)  # noqa: E731
    assert rows(page) and rows(page) == rows(client.get(reverse("moderation:users") + "?country=UZ").content.decode())  # ignored
    edit = client.get(reverse("moderation:user_edit", args=[other.pk])).content.decode()
    assert 'name="country"' not in edit and not re.search(r"\bDavlat\b", edit)
