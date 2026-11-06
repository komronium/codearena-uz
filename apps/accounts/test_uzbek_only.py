"""The site speaks one language, Uzbek, at the plain address. The settings below are the production ones; the rest of the
suite runs on the Uzbek source strings (config/settings/test.py)."""
from pathlib import Path

import pytest
from django.conf import settings as django_settings
from django.test import Client
from django.urls import NoReverseMatch, reverse, set_script_prefix
from django.utils import translation

BASE = Path(django_settings.BASE_DIR)
HTML = {"HTTP_ACCEPT": "text/html"}


@pytest.fixture(autouse=True)
def production_uzbek(settings):
    settings.LANGUAGE_CODE = "uz"
    settings.LANGUAGES = [("uz", "O‘zbekcha")]
    settings.LOCALE_PATHS = [BASE / "locale_uz"]
    translation.activate("uz")
    set_script_prefix("/")
    yield
    translation.activate("uz")
    set_script_prefix("/")


@pytest.mark.django_db
def test_the_plain_address_is_uzbek():
    page = Client().get("/accounts/login/", **HTML)
    assert page.status_code == 200 and page["Content-Language"] == "uz"
    assert '<html lang="uz"' in page.content.decode()


@pytest.mark.django_db
@pytest.mark.parametrize("old, plain", [
    ("/uz/problems/?page=2", "/problems/?page=2"), ("/en/problems/?page=2", "/problems/?page=2"),
    ("/uz", "/"), ("/en", "/"), ("/uz/", "/"), ("/en/accounts/login/", "/accounts/login/"),
])
def test_old_prefixes_redirect_to_the_plain_address(old, plain):
    response = Client().get(old, **HTML)
    assert response.status_code == 301 and response["Location"] == plain


@pytest.mark.django_db
def test_accept_language_and_an_old_cookie_do_not_change_the_language():
    client = Client()
    client.cookies["ca_lang"] = "en"
    page = client.get("/accounts/login/", HTTP_ACCEPT="text/html", HTTP_ACCEPT_LANGUAGE="en")
    assert page.status_code == 200 and page["Content-Language"] == "uz"


@pytest.mark.django_db
def test_there_is_no_language_switch_or_hreflang():
    body = Client().get("/accounts/login/", **HTML).content.decode()
    assert 'class="ca-lang"' not in body and "hreflang" not in body
    assert body.count('property="og:locale"') == 1 and 'content="uz_UZ"' in body and "og:locale:alternate" not in body
    with pytest.raises(NoReverseMatch):
        reverse("set_language")
    assert Client().post("/i18n/language/", {"language": "en"}).status_code == 404


def test_the_production_catalog_serves_the_new_spelling():
    """The source strings are in the old spelling; locale_uz converts them (O‘ -> Ö, Sh -> Ş, Ch -> Ç)."""
    assert translation.gettext("Masalalarga o‘tish") == "Masalalarga ötiş"


@pytest.mark.django_db
def test_notifications_ignore_a_saved_english_language():
    """Somebody who once chose English (User.language == "en") is told in Uzbek, in the production spelling."""
    from apps.accounts.models import Notification, User
    from django.utils.translation import gettext_lazy

    from apps.accounts.notifications import notify_t

    user = User.objects.create_user("ali", password="x", language="en")
    notify_t(user.pk, "badge", "k1", gettext_lazy("Masalalarga o‘tish"), "/")
    assert Notification.objects.get(user=user).text == "Masalalarga ötiş"
