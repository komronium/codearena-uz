"""The content-translation tooling is gone (staff pages, AI translation, commands, the "mark stale" hooks); what is stored
stays, and the read side keeps showing it."""
import importlib

import pytest
from django.contrib.contenttypes.models import ContentType
from django.core.management import CommandError, call_command
from django.urls import NoReverseMatch, reverse, set_script_prefix
from django.utils import translation

from apps.accounts.models import User
from apps.problems.models import Problem
from apps.translations.models import ContentTranslation


@pytest.fixture(autouse=True)
def plain_prefix():
    set_script_prefix("/")
    translation.activate("uz")
    yield
    set_script_prefix("/")


@pytest.fixture
def staff(db):
    return User.objects.create_user("teacher", password="x", is_staff=True)


def _problem(author, **kw):
    data = {"slug": "sum", "title": "Yig‘indi", "statement_md": "Ikki sonni qo‘shing.", "is_public": True,
            "status": Problem.Status.APPROVED, "author": author}
    data.update(kw)
    return Problem.objects.create(**data)


def _translate(problem, lang, field, text):
    ContentTranslation.objects.create(content_type=ContentType.objects.get_for_model(Problem), object_id=problem.pk,
                                      lang=lang, field=field, text=text, confirmed=True)


@pytest.mark.django_db
def test_no_translation_pages_remain(client, staff):
    with pytest.raises(NoReverseMatch):
        reverse("moderation:translations")
    client.force_login(staff)
    assert client.get("/moderation/translations/").status_code == 404


def test_the_service_jobs_and_commands_are_gone():
    for module in ("apps.translations.service", "apps.translations.jobs", "apps.moderation.translations"):
        with pytest.raises(ModuleNotFoundError):
            importlib.import_module(module)
    for command in ("translate_content", "export_translations", "import_translations"):
        with pytest.raises(CommandError):
            call_command(command)


@pytest.mark.django_db
@pytest.mark.parametrize("name", ["moderation:dashboard", "moderation:queue", "moderation:problems", "moderation:contests", "moderation:plans"])
def test_staff_pages_render_without_translation_links(client, staff, name):
    client.force_login(staff)
    response = client.get(reverse(name))
    assert response.status_code == 200
    assert "/moderation/translations" not in response.content.decode()


@pytest.mark.django_db
def test_the_staff_menu_counts_no_translations(staff):
    from django.core.cache import cache

    from apps.home.context_processors import _staff_todo

    cache.delete("nav-staff-todo")
    assert "translations" not in _staff_todo()


@pytest.mark.django_db
def test_an_uzbek_problem_shows_its_own_text_even_if_an_english_row_exists(client, staff):
    problem = _problem(staff)
    _translate(problem, "en", "title", "Sum")
    page = client.get(reverse("problems:detail", args=[problem.slug])).content.decode()
    assert "Yig‘indi" in page and ">Sum<" not in page


@pytest.mark.django_db
def test_a_stored_uzbek_translation_of_an_english_problem_is_still_shown(client, staff):
    problem = _problem(staff, source_lang="en", title="Sum", statement_md="Add two numbers.")
    _translate(problem, "uz", "title", "Yig‘indi")
    _translate(problem, "uz", "statement_md", "Ikki sonni qo‘shing.")
    page = client.get(reverse("problems:detail", args=[problem.slug])).content.decode()
    assert "Yig‘indi" in page and "Ikki sonni qo‘shing." in page
