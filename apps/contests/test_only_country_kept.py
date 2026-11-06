"""Production already has Contest.only_country (migration 0029, set on one finished round). The site no longer has countries,
so nothing enforces or shows it; the column and its stored values stay."""
from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.contests.models import Contest, Participation


@pytest.mark.django_db
def test_the_stored_column_stays_and_the_migrations_match_the_models():
    field = Contest._meta.get_field("only_country")
    assert field.max_length == 2 and field.blank
    call_command("makemigrations", "--check", "--dry-run", stdout=StringIO())  # exits non-zero if a model change has no migration


@pytest.mark.django_db
def test_nothing_enforces_it(client):
    user = User.objects.create_user("ali", password="x")  # no country at all
    now = timezone.now()
    contest = Contest.objects.create(title="Old rule", start=now - timedelta(hours=1), end=now + timedelta(hours=1), only_country="UZ")
    client.force_login(user)
    assert client.post(reverse("contests:register", args=[contest.pk])).status_code == 302
    assert Participation.objects.filter(user=user, contest=contest).exists()
