from unittest.mock import patch

import pytest
from django.urls import reverse

from apps.problems.models import Language, Problem
from apps.submissions.models import Submission, UserProblemSolved

from .models import User


def _rated(*users):
    """A finished rated contest the given users took part in (rating_after set)."""
    from django.utils import timezone

    from apps.contests.models import Contest, Participation

    c = Contest.objects.create(title="R", is_rated=True, rating_applied=True,
                               start=timezone.now() - timezone.timedelta(hours=3),
                               end=timezone.now() - timezone.timedelta(hours=2))
    for u in users:
        Participation.objects.create(user=u, contest=c, rating_before=1200, rating_after=u.rating)


@pytest.mark.django_db
def test_register_creates_user_and_logs_in(client):
    r = client.post(reverse("register"), {
        "username": "ali", "email": "ali@example.com", "first_name": "Ali",
        "password1": "StrongPass123!", "password2": "StrongPass123!",
    })
    assert r.status_code == 302
    u = User.objects.get(username="ali")
    assert u.rating == 0 and u.practice_points == 0 and u.role == "student"  # shown rating starts at 0
    assert u.email == "ali@example.com" and u.first_name == "Ali"
    assert client.session["_auth_user_id"] == str(u.pk)


@pytest.mark.django_db
def test_register_rejects_duplicate_email(client):
    User.objects.create_user("existing", email="dup@example.com", password="x")
    r = client.post(reverse("register"), {
        "username": "ali", "email": "dup@example.com",
        "password1": "StrongPass123!", "password2": "StrongPass123!",
    })
    assert r.status_code == 200
    assert not User.objects.filter(username="ali").exists()


@pytest.mark.django_db
def test_login_page_renders(client):
    assert client.get(reverse("login")).status_code == 200


@pytest.mark.django_db
def test_top_lists_users_by_practice_points_desc(client):
    User.objects.create_user("low", password="x", practice_points=5)
    User.objects.create_user("high", password="x", practice_points=50)
    r = client.get(reverse("top"))
    assert r.status_code == 200
    users = list(r.context["users"])
    assert [u.username for u in users[:2]] == ["high", "low"]



@pytest.mark.django_db
def test_top_leaves_out_staff_and_users_without_points(client):
    User.objects.create_user("ali", password="x", practice_points=40)
    User.objects.create_user("yangi", password="x")
    User.objects.create_user("admin", password="x", is_staff=True, practice_points=90)
    r = client.get(reverse("top"))
    assert [u.username for u in r.context["users"]] == ["ali"] and r.context["total"] == 1
    # the profile's "Ballda o‘rni" counts the same board
    r = client.get(reverse("profile", args=["ali"]))
    assert r.context["points_rank"] == 1 and r.context["total_users"] == 1
    assert client.get(reverse("profile", args=["admin"])).context["points_rank"] is None

@pytest.mark.django_db
def test_profile_shows_stats_and_solved_problems(client):
    author = User.objects.create_user("teacher", password="x")
    user = User.objects.create_user("ali", password="x", practice_points=10, rating=1500)
    problem = Problem.objects.create(slug="a-plus-b", title="A + B", statement_md="x", author=author,
                                     tl_ms=1000, points=10)
    lang = Language.objects.create(code="python", name="Python 3", docker_image="x", run_cmd="x")
    sub = Submission.objects.create(user=user, problem=problem, language=lang, source="x", verdict="AC")
    UserProblemSolved.objects.create(user=user, problem=problem, first_ac_submission=sub)

    r = client.get(reverse("profile", args=["ali"]))
    assert r.status_code == 200
    assert r.context["profile_user"] == user
    assert list(r.context["solved"]) == [problem]


@pytest.mark.django_db
def test_profile_404_for_unknown_username(client):
    assert client.get(reverse("profile", args=["nobody"])).status_code == 404


def test_rating_chart_axis_labels_never_overlap():
    import datetime
    from types import SimpleNamespace

    from .views import _rating_chart

    end = datetime.datetime(2026, 9, 6)
    # 1224 pads the top to 1335, 15 px above the 1300 tier line: only one of the two may be labelled
    history = [SimpleNamespace(rating_after=r, contest=SimpleNamespace(end=end)) for r in (484, 689, 868, 1126, 1224)]
    ys = sorted(g["y"] for g in _rating_chart(history)["gridlines"])
    assert all(b - a >= 14 for a, b in zip(ys, ys[1:])), ys


@pytest.mark.django_db
def test_profile_shows_rating_history_graph(client):
    from django.utils import timezone

    from apps.contests.models import Contest, Participation

    user = User.objects.create_user("ali", password="x", rating=1550)
    contest = Contest.objects.create(
        title="Sprint 1", start=timezone.now() - timezone.timedelta(days=2),
        end=timezone.now() - timezone.timedelta(days=2, hours=-2), is_rated=True)
    Participation.objects.create(user=user, contest=contest, rank=1, rating_before=1500, rating_after=1550)

    r = client.get(reverse("profile", args=["ali"]))
    assert r.status_code == 200
    assert len(r.context["rating_history"]) == 1
    assert r.context["rating_chart"]["points"]
    assert b"Sprint 1" in r.content
    assert b"+50" in r.content


@pytest.mark.django_db
def test_profile_hides_rating_graph_without_rated_contests(client):
    User.objects.create_user("ali", password="x")
    r = client.get(reverse("profile", args=["ali"]))
    assert r.status_code == 200
    assert r.context["rating_history"] == []
    assert b"Rating tarixi" not in r.content


@pytest.mark.django_db
def test_rating_lists_users_by_rating_desc(client):
    low = User.objects.create_user("low", password="x", rating=1400)
    high = User.objects.create_user("high", password="x", rating=1800)
    User.objects.create_user("fresh", password="x", rating=2000)  # never rated: not on the board
    _rated(low, high)
    r = client.get(reverse("rating"))
    assert r.status_code == 200
    assert [u.username for u in r.context["users"]] == ["high", "low"] and r.context["total"] == 2


@pytest.mark.django_db
def test_rating_shows_your_place_the_next_tier_and_everyones_last_change(client):
    from .views import _next_tier

    low = User.objects.create_user("low", password="x", rating=1000)
    high = User.objects.create_user("high", password="x", rating=1650)
    _rated(low, high)  # both from 1200: -200 and +450
    client.force_login(low)
    r = client.get(reverse("rating"))
    assert r.context["me"] == {"rank": 2, "delta": -200, "page": 1, "contests": 1,
                               "next": {"name": "Candidate Master", "label": "Level 5", "level": 5, "color": "#007AFF",
                                        "need": 25, "pct": 80}}
    found = client.get(reverse("rating"), {"q": "hig"}).context["users"]
    assert [(u.username, u.rank) for u in found] == [("high", 1)]  # a search keeps the board place
    assert {t["name"]: t["count"] for t in r.context["tiers"] if t["count"]} == {"Expert": 1, "Legendary Grandmaster": 1}
    assert [u.last_delta for u in r.context["users"]] == [450, -200]
    assert _next_tier(1150)["name"] == "Grandmaster" and _next_tier(1150)["pct"] == 0
    assert _next_tier(0) == {"name": "Pupil", "label": "Level 2", "level": 2, "color": "#7C7C80", "need": 600, "pct": 0}
    assert _next_tier(2400) is None  # Legendary Grandmaster has nothing above it

    client.force_login(User.objects.create_user("fresh", password="x"))
    assert client.get(reverse("rating")).context["me"] is None  # no rated contest yet: no place


@pytest.mark.django_db
def test_blocked_users_get_no_place_on_boards(client):
    ok = User.objects.create_user("ok", password="x", rating=1400, practice_points=5)
    banned = User.objects.create_user("banned", password="x", rating=1800, practice_points=50, is_active=False)
    _rated(ok, banned)
    for name in ("top", "rating"):
        r = client.get(reverse(name))
        assert [u.username for u in r.context["users"]] == ["ok"] and r.context["total"] == 1

    r = client.get(reverse("profile", args=["ok"]))
    assert r.context["rating_rank"] == 1 and r.context["points_rank"] == 1
    assert r.context["total_users"] == 1 and r.context["total_rated"] == 1
    r = client.get(reverse("profile", args=["banned"]))
    assert r.context["rating_rank"] is None and r.context["points_rank"] is None


@pytest.mark.django_db
def test_password_reset_end_to_end(client, mailoutbox):
    User.objects.create_user("ali", email="ali@example.com", password="OldPass123!")

    r = client.post(reverse("password_reset"), {"email": "ali@example.com"})
    assert r.status_code == 302
    assert len(mailoutbox) == 1
    body = mailoutbox[0].body
    assert "/accounts/reset/" in body

    import re
    match = re.search(r"/accounts/reset/(?P<uidb64>[\w-]+)/(?P<token>[\w-]+)/", body)
    assert match

    # Django's PasswordResetConfirmView needs the raw token session-swapped
    # on first GET (it replaces it with "set-password" and stashes the real
    # one in session) before the form POST will accept new_password1/2.
    confirm_url = reverse("password_reset_confirm", kwargs=match.groupdict())
    r = client.get(confirm_url, follow=True)
    assert r.status_code == 200

    r = client.post(r.redirect_chain[-1][0], {
        "new_password1": "BrandNewPass456!", "new_password2": "BrandNewPass456!",
    })
    assert r.status_code == 302

    user = User.objects.get(username="ali")
    assert user.check_password("BrandNewPass456!")


@pytest.mark.django_db
def test_password_reset_unknown_email_does_not_leak(client, mailoutbox):
    r = client.post(reverse("password_reset"), {"email": "nobody@example.com"})
    assert r.status_code == 302  # same redirect whether or not the email exists
    assert len(mailoutbox) == 0


@pytest.mark.django_db
def test_recalc_practice_points_sums_current_points_of_solved_problems():
    from django.core.management import call_command

    author = User.objects.create_user("teacher", password="x")
    python = Language.objects.create(code="python", name="Python 3", docker_image="x", run_cmd="x")
    cheap = Problem.objects.create(slug="cheap", title="Cheap", statement_md="x", author=author, points=30)
    pricey = Problem.objects.create(slug="pricey", title="Pricey", statement_md="x", author=author, points=250)

    solver = User.objects.create_user("ali", password="x", practice_points=9999)  # stale, gets overwritten
    idle = User.objects.create_user("vosil", password="x", practice_points=42)  # never solved anything

    for problem in (cheap, pricey):
        sub = Submission.objects.create(user=solver, problem=problem, language=python, source="x", verdict="AC")
        UserProblemSolved.objects.create(user=solver, problem=problem, first_ac_submission=sub)

    call_command("recalc_practice_points")

    solver.refresh_from_db()
    idle.refresh_from_db()
    assert solver.practice_points == 30 + 250
    assert idle.practice_points == 0


@pytest.mark.django_db
def test_recalc_practice_points_drops_solves_the_rule_no_longer_allows():
    from django.core.management import call_command
    from django.utils import timezone

    from apps.contests.models import Contest, Participation

    author = User.objects.create_user("teacher", password="x")
    cheat = User.objects.create_user("cheat", password="x", practice_points=70)
    python = Language.objects.create(code="python", name="Python 3", docker_image="x", run_cmd="x")
    p = Problem.objects.create(slug="p", title="P", statement_md="x", author=author, points=70)
    c = Contest.objects.create(title="C", start=timezone.now() - timezone.timedelta(hours=3),
                               end=timezone.now() - timezone.timedelta(hours=2), published_at=timezone.now())
    Participation.objects.create(user=cheat, contest=c, disqualified=True)
    sub = Submission.objects.create(user=cheat, problem=p, contest=c, language=python, source="x", verdict="AC")
    UserProblemSolved.objects.create(user=cheat, problem=p, first_ac_submission=sub)  # left by the old publish

    call_command("recalc_practice_points")

    cheat.refresh_from_db()
    assert not UserProblemSolved.objects.filter(user=cheat).exists() and cheat.practice_points == 0


@pytest.mark.django_db
def test_register_rejects_email_as_username(client):
    r = client.post(reverse("register"), {
        "username": "ali@gmail.com", "email": "ali@gmail.com", "first_name": "Ali",
        "password1": "StrongPass123!", "password2": "StrongPass123!",
    })
    assert r.status_code == 200
    assert "bo‘lmasin" in r.content.decode()
    assert not User.objects.exists()


@pytest.mark.django_db
def test_login_accepts_email(client):
    User.objects.create_user("ozod", email="Ozod@Gmail.com", password="StrongPass123!")
    r = client.post(reverse("login"), {"username": "ozod@gmail.com", "password": "StrongPass123!"})
    assert r.status_code == 302 and "_auth_user_id" in client.session


@pytest.mark.django_db
def test_migration_strips_email_usernames_and_login_still_works(client):
    import importlib

    from django.apps import apps
    migration = importlib.import_module("apps.accounts.migrations.0005_usernames_without_email")
    User.objects.create_user("ozodbek", password="x")
    User.objects.create_user("ozodbek@gmail.com", email="ozodbek@gmail.com", password="StrongPass123!")
    User.objects.create_user("x.y@mail.uz", email="", password="x")
    migration.strip_email_usernames(apps, None)
    assert set(User.objects.values_list("username", flat=True)) == {"ozodbek", "ozodbek2", "x.y"}
    assert User.objects.get(username="x.y").email == "x.y@mail.uz"
    r = client.post(reverse("login"), {"username": "ozodbek@gmail.com", "password": "StrongPass123!"})
    assert r.status_code == 302


@pytest.mark.django_db
def test_unrated_profile_says_reytingsiz(client):
    vet = User.objects.create_user("vet", password="x", rating=1500)
    _rated(vet)
    User.objects.create_user("new", password="x", rating=1700)  # staff-set rating, no rated contest
    r = client.get(reverse("profile", args=["new"]))
    assert r.context["rating_rank"] is None and r.context["total_rated"] == 1
    assert "Reytingsiz" in r.content.decode()
    r = client.get(reverse("profile", args=["vet"]))
    assert r.context["rating_rank"] == 1 and "Reytingsiz" not in r.content.decode()


@pytest.mark.django_db
def test_profile_gauge_counts_solves_from_the_same_catalog_as_the_totals(client):
    """A public problem held by an upcoming contest is out of the catalog, so its old
    solve must not make "Easy" read 2/1."""
    from django.utils import timezone

    from apps.contests.models import Contest, ContestProblem

    author = User.objects.create_user("author", password="x")
    ali = User.objects.create_user("ali", password="x")
    lang = Language.objects.create(code="python", name="Python 3", docker_image="x", run_cmd="x")
    shown = Problem.objects.create(slug="a", title="A", statement_md="x", author=author, difficulty="easy")
    held = Problem.objects.create(slug="b", title="B", statement_md="x", author=author, difficulty="easy")
    c = Contest.objects.create(title="Soon", start=timezone.now() + timezone.timedelta(days=1),
                               end=timezone.now() + timezone.timedelta(days=2))
    ContestProblem.objects.create(contest=c, problem=held, label="A")
    for p in (shown, held):
        s = Submission.objects.create(user=ali, problem=p, language=lang, source="x", verdict="AC")
        UserProblemSolved.objects.create(user=ali, problem=p, first_ac_submission=s)

    r = client.get(reverse("profile", args=["ali"]))
    easy = next(d for d in r.context["by_diff"] if d["key"] == "easy")
    assert (easy["solved"], easy["total"]) == (1, 1)
    assert r.context["solved_shown"] == 1 and r.context["total_public_problems"] == 1


@pytest.mark.django_db
def test_activity_calendar_tells_june_from_july():
    from .views import _activity_calendar

    names = [m["name"] for m in _activity_calendar(User.objects.create_user("ali", password="x"))["month_labels"]]
    assert "Iyn" in names and "Iyl" in names and "Iyu" not in names


@pytest.mark.django_db
def test_tier_up_congratulates_once_and_first_visit_only_records(client):
    from apps.accounts.models import User as U
    u = U.objects.create_user("tiery", password="x", rating=500)
    client.force_login(u)
    assert "ca-tier-up" not in client.get("/").content.decode()  # first visit: just remembered
    assert U.objects.get(pk=u.pk).seen_tier == "Newbie"
    U.objects.filter(pk=u.pk).update(rating=650)
    page = client.get("/").content.decode()
    assert "Tabriklaymiz! Endi siz — Level 2" in page and "Level 1 → Level 2" in page
    assert "Pupil" not in page and "Bir chevron" not in page  # the old names and the old pictures are gone
    assert "ca-tier-up" not in client.get("/").content.decode()  # only once
    U.objects.filter(pk=u.pk).update(rating=550)
    assert "ca-tier-up" not in client.get("/").content.decode()  # a drop is silent


def test_next_streak_badge_counts_from_the_current_run():
    from apps.accounts.badges import next_streak
    assert next_streak(current=0, best=6) == {"name": "Olov II", "icon": "flame", "days": 7, "left": 7}
    assert next_streak(current=3, best=40)["name"] == "Olov IV" and next_streak(current=3, best=40)["left"] == 97
    assert next_streak(current=400, best=400) is None  # level V is the top


@pytest.mark.django_db
def test_tier_up_is_claimed_once_even_by_two_tabs():
    from apps.accounts.context_processors import _claim_tier_up
    from apps.accounts.models import User as U
    U.objects.create_user("twotabs", password="x", rating=650, seen_tier="Newbie")
    tab1, tab2 = U.objects.get(username="twotabs"), U.objects.get(username="twotabs")
    assert _claim_tier_up(tab1)["name"] == "Pupil"
    assert _claim_tier_up(tab2) is None  # the other tab read the old tier too, but lost the update


@pytest.mark.django_db
def test_the_board_shows_up_and_down_with_arrows_and_icons_its_filters_and_note(client):
    """Up and down read without colour; the place filters carry their icons; the note is a box with an info icon."""
    up = User.objects.create_user("upp", password="x", rating=1250, school="Osiyo xalqaro universiteti", group="2-ATT-25")
    down = User.objects.create_user("dwn", password="x", rating=1150, school="Osiyo xalqaro universiteti", group="2-ATT-25")
    _rated(up, down)  # both from 1200: +50 and -50
    page = client.get(reverse("rating")).content.decode()
    assert 'data-lucide="arrow-up"' in page and 'data-lucide="arrow-down"' in page
    # the arrow and the bare number ("↓ 50"); the sign is there for screen readers only (owner: not both)
    assert 'aria-hidden="true"></i><span class="sr-only">−</span>50</td>' in page
    assert 'aria-hidden="true"></i><span class="sr-only">+</span>50</td>' in page
    assert 'data-lucide="graduation-cap" class="lu ca7-ddi"' in page and 'data-lucide="users" class="lu ca7-ddi"' in page
    note = page.split('class="ca7-tier-note"', 1)[1].split("</p>", 1)[0]
    assert 'data-lucide="info"' in note and "Reyting Elo usulida qayta hisoblanadi." in note
    assert 'class="ca-box-tools ca7-chip' in page and "2 ishtirokchi · median" in page  # the participants chip
    assert '<b>1</b><span class="sr-only"> kishi</span><i aria-hidden="true"> · </i><small>50%</small>' in page  # "1 · 50%"


@pytest.mark.django_db
def test_rating_board_shows_handles_only_and_a_histogram_of_every_100_points(client):
    ann = User.objects.create_user("ann", password="x", first_name="Anna", last_name="Karimova", rating=1250)
    bek = User.objects.create_user("bek", password="x", rating=640)
    _rated(ann, bek)
    r = client.get(reverse("rating"))
    assert "Karimova" not in r.content.decode()  # the real name stays on the profile
    bars = r.context["spread"]["bars"]
    assert len(bars) == 20  # up to 2000 even when nobody is there: the tiers above everyone still show
    assert {b["lo"]: b["n"] for b in bars if b["n"]} == {600: 1, 1200: 1}
    assert not any(b["mine"] for b in bars)  # a guest has no bar of their own
    client.force_login(ann)
    assert [b["lo"] for b in client.get(reverse("rating")).context["spread"]["bars"] if b["mine"]] == [1200]


@pytest.mark.django_db
def test_profile_gives_no_points_place_without_points(client):
    User.objects.create_user("scorer", password="x", practice_points=10)
    User.objects.create_user("fresh", password="x")
    assert client.get(reverse("profile", args=["scorer"])).context["points_rank"] == 1
    # everyone at 0 would share the place after the last scorer: "2 / 34" with no points at all
    assert client.get(reverse("profile", args=["fresh"])).context["points_rank"] is None



# ---- badges ------------------------------------------------------------------

@pytest.mark.django_db
def test_a_badge_climbs_its_levels_and_keeps_them(client):
    from unittest.mock import patch

    from apps.accounts import badges
    from apps.accounts.models import User as U, UserBadge

    u = U.objects.create_user("ali", password="x")
    with patch.object(badges, "metrics", return_value={"wins": 12, "solved": 3}):
        board = {b["key"]: b for b in badges.board(u, {"duels", "problems"})}
    duelchi = board["duelchi"]
    assert (duelchi["tier"], duelchi["title"], duelchi["sub"], duelchi["pips"]) == (2, "Duelchi II", "10 ta g‘alaba",
                                                                                  [True, True, False, False, False])
    assert duelchi["next"] == {"roman": "III", "at": 50, "done": 2, "total": 40, "shown": "12 / 50"}
    assert board["yechuvchi"]["tier"] == 0 and board["yechuvchi"]["next"]["shown"] == "3 / 10"
    assert set(UserBadge.objects.filter(user=u).values_list("family", "tier")) == {("duelchi", 1), ("duelchi", 2)}
    # the count drops (say, a rejudge): the level stays
    with patch.object(badges, "metrics", return_value={"wins": 1}):
        assert {b["key"]: b for b in badges.board(u, {"duels"})}["duelchi"]["tier"] == 2
    toast = badges.unseen(u)
    assert [b["title"] for b in toast] == ["Duelchi II"] and badges.unseen(u) == []  # once


@pytest.mark.django_db
def test_new_level_toast_shows_once_and_the_profile_groups_badges(client):
    from unittest.mock import patch

    from apps.accounts import badges
    from apps.accounts.models import User as U

    from django.core.cache import cache

    cache.clear()  # the toast's sync throttle is a cache key
    u = U.objects.create_user("ali", password="x")
    other = U.objects.create_user("vali", password="x")
    client.force_login(u)
    with patch.object(badges, "metrics", side_effect=lambda user, only=None: {"wins": 5} if user == u else {}):
        page = client.get("/").content.decode()
        assert "Nishonni qo‘lga kiritdingiz!" in page and "Duelchi I" in page and 'id="ca-award"' in page
        assert 'id="ca-award"' not in client.get("/").content.decode()  # once
        mine = client.get(reverse("profile", args=["ali"]))
        groups = {g["label"]: [b["title"] for b in g["badges"]] for g in mine.context["badge_groups"]}
        assert "Duelchi I" in groups["Duellar"] and "Yechuvchi" in groups["Masalalar"]  # the owner sees locked ones too
        client.force_login(other)
        theirs = client.get(reverse("profile", args=["ali"])).context["badge_groups"]
        assert [(g["label"], [b["title"] for b in g["badges"]]) for g in theirs] == [("Duellar", ["Duelchi I"])]


@pytest.mark.django_db
def test_the_badges_page_and_the_badge_board_rank_by_levels(client):
    from apps.accounts.models import User as U, UserBadge

    a, b, c = (U.objects.create_user(n, password="x") for n in ("ali", "vali", "sami"))
    for user, rows in ((a, [("duelchi", 1), ("duelchi", 2), ("yechuvchi", 1)]), (b, [("olov", 1), ("olov", 2), ("olov", 3)]),
                       (c, [("choqqi", 1)])):
        for fam, tier in rows:
            UserBadge.objects.create(user=user, family=fam, tier=tier, seen=True)
    r = client.get(reverse("badge_board"))
    assert [(x["u"].username, x["rank"], x["levels"], x["families"]) for x in r.context["rows"]] == [
        ("ali", 1, 3, 2), ("vali", 2, 3, 1), ("sami", 3, 1, 1)]  # equal levels: more badges first
    assert [x["title"] for x in r.context["rows"][0]["badges"]] == ["Duelchi II", "Yechuvchi I"]
    client.force_login(c)
    page = client.get(reverse("badges"))
    assert page.context["me"]["rank"] == 3 and page.context["me"]["levels"] == 1
    duel = next(f for g in page.context["groups"] for f in g["families"] if f["key"] == "duelchi")
    assert [(l["at"], l["pct"]) for l in duel["levels"]][:3] == [(5, 33), (10, 33), (50, 0)]  # 1 of 3 players


@pytest.mark.django_db
def test_an_accept_awards_its_badge_on_the_submission_page_at_once(client):
    from apps.accounts.models import UserBadge
    from apps.problems.models import Language, Problem
    from apps.submissions.models import Submission, UserProblemSolved

    u = User.objects.create_user("ali", password="x")
    lang = Language.objects.create(code="python", name="Python 3", docker_image="x", run_cmd="x")
    problem = Problem.objects.create(slug="p", title="P", statement_md="x", author=u, difficulty="hard")
    s = Submission.objects.create(user=u, problem=problem, language=lang, source="x", verdict="AC")
    UserProblemSolved.objects.create(user=u, problem=problem, first_ac_submission=s)
    client.force_login(u)
    part = client.get(reverse("submissions:status", args=[s.pk])).content.decode()
    assert 'hx-swap-oob="beforeend:body"' in part and "Cho‘qqi I" in part  # the first Hard solve
    assert UserBadge.objects.filter(user=u, family="choqqi", tier=1, seen=True).exists()
    assert "ca-award" not in client.get(reverse("submissions:status", args=[s.pk])).content.decode()


# ---- the account gate (apps.accounts.onboarding) ----

def _gated(**kw):
    defaults = dict(email="ali@example.com", first_name="Ali", last_name="Valiyev", country="UZ", location="Toshkent")
    return User.objects.create_user("ali", password="x", **{**defaults, **kw})


@pytest.mark.django_db
def test_gate_sends_an_unconfirmed_user_to_the_welcome_page(client, settings):
    settings.ACCOUNT_GATE = True
    client.force_login(_gated(location=""))
    r = client.get(reverse("classroom:duels"))  # duels are behind the gate; practice and ratings are not
    assert r.status_code == 302 and r.url == reverse("welcome")
    page = client.get(reverse("welcome")).content.decode()
    assert "Hisobingizni yakunlang" in page and "shahar" in page


@pytest.mark.django_db
def test_gate_leaves_practice_open_with_a_reminder_and_walls_contest_writes(client, settings):
    settings.ACCOUNT_GATE = True
    client.force_login(_gated(location=""))
    r = client.get(reverse("problems:list"))
    assert r.status_code == 200 and "ca-nudge" in r.content.decode()
    assert client.post(reverse("contests:register", args=[1])).status_code == 302  # joining a round asks first
    # coming back from the gate leads to the page that was asked for
    client.get(reverse("classroom:duels"))
    assert client.session["gate_next"] == reverse("classroom:duels")


@pytest.mark.django_db
def test_gate_leaves_staff_and_confirmed_users_alone(client, settings):
    from django.utils import timezone
    settings.ACCOUNT_GATE = True
    client.force_login(_gated(email_verified_at=timezone.now()))
    assert client.get(reverse("problems:list")).status_code == 200
    assert client.get(reverse("welcome")).status_code == 302  # nothing owed: home
    client.force_login(User.objects.create_user("boss", password="x", is_staff=True))
    assert client.get(reverse("problems:list")).status_code == 200


@pytest.mark.django_db
def test_welcome_form_saves_fields_and_mails_the_link_that_confirms(client, settings, mailoutbox):
    settings.ACCOUNT_GATE = True
    u = User.objects.create_user("ali", password="x", email="")
    client.force_login(u)
    r = client.post(reverse("welcome"), {"first_name": "Ali", "last_name": "Valiyev",
                                         "location": "Samarqand", "email": "ali@example.com"})
    assert r.status_code == 302
    u.refresh_from_db()
    assert (u.location, u.email) == ("Samarqand", "ali@example.com") and u.email_verified_at is None
    assert len(mailoutbox) == 1 and mailoutbox[0].to == ["ali@example.com"]
    assert "Emailingizni tasdiqlang" in client.get(reverse("welcome")).content.decode()
    link = next(w for w in mailoutbox[0].body.split() if "/verify-email/" in w)
    assert client.get(link).status_code == 302
    u.refresh_from_db()
    assert u.email_verified_at is not None
    assert client.get(reverse("problems:list")).status_code == 200


@pytest.mark.django_db
def test_verify_link_is_void_once_the_email_changes(client):
    from . import onboarding
    u = _gated()
    token = onboarding.make_token(u)
    u.email = "other@example.com"
    u.save()
    client.get(reverse("verify_email", args=[token]))
    u.refresh_from_db()
    assert u.email_verified_at is None
    client.get(reverse("verify_email", args=["junk"]))  # a bad token is a message, not a 500


@pytest.mark.django_db
def test_resend_is_held_back_for_a_minute(client, settings, mailoutbox):
    settings.ACCOUNT_GATE = True
    client.force_login(_gated())
    client.post(reverse("welcome"), {"resend": "1"})
    client.post(reverse("welcome"), {"resend": "1"})
    assert len(mailoutbox) == 1


def _settings_post(u, **kw):
    data = {"username": u.username, "first_name": u.first_name, "last_name": u.last_name, "country": u.country,
            "location": u.location, "school": "", "email": u.email}
    return {**data, **kw}


@pytest.mark.django_db
def test_username_changes_once_in_90_days(client):
    from django.utils import timezone
    u = _gated(email_verified_at=timezone.now())
    client.force_login(u)
    assert client.post(reverse("profile_edit"), _settings_post(u, username="ali2")).status_code == 302
    u.refresh_from_db()
    assert u.username == "ali2" and u.username_changed_at is not None
    client.post(reverse("profile_edit"), _settings_post(u, username="ali3"))
    u.refresh_from_db()
    assert u.username == "ali2"  # the field is locked until the 90 days are up
    u.username_changed_at = timezone.now() - timezone.timedelta(days=91)
    u.save()
    client.post(reverse("profile_edit"), _settings_post(u, username="ali3"))
    u.refresh_from_db()
    assert u.username == "ali3"


@pytest.mark.django_db
def test_new_email_in_settings_must_be_confirmed_again(client, mailoutbox):
    from django.utils import timezone
    u = _gated(email_verified_at=timezone.now())
    User.objects.create_user("taken", password="x", email="taken@example.com")
    client.force_login(u)
    r = client.post(reverse("profile_edit"), _settings_post(u, email="TAKEN@example.com"))
    assert r.status_code == 200 and "boshqa hisobda" in r.content.decode()
    client.post(reverse("profile_edit"), _settings_post(u, email="new@example.com"))
    u.refresh_from_db()
    assert u.email == "new@example.com" and u.email_verified_at is None and mailoutbox[-1].to == ["new@example.com"]


@pytest.mark.django_db
def test_register_mails_the_confirmation_link(client, mailoutbox):
    client.post(reverse("register"), {"username": "vali", "email": "vali@example.com", "first_name": "Vali",
                                      "password1": "StrongPass123!"})
    assert [m.to for m in mailoutbox] == [["vali@example.com"]]


# ---- the bell (apps.accounts.notifications) ----

@pytest.mark.django_db
def test_bell_counts_unread_and_opening_one_reads_it(client):
    from .models import Notification
    from .notifications import notify
    u = User.objects.create_user("ali", password="x")
    notify(u.pk, "duel", "k1", "bob sizni duelga chaqirdi", "/classroom/duels/")
    notify(u.pk, "duel", "k1", "twice", "/x/")  # the same event is told once
    notify(u.pk, "badge", "k2", "Yangi nishon", "/accounts/badges/")
    client.force_login(u)
    page = client.get(reverse("problems:list")).content.decode()
    assert "Bildirishnomalar: 2 ta yangi" in page and "bob sizni duelga chaqirdi" in page and "twice" not in page
    n = Notification.objects.get(key="k1")
    r = client.get(reverse("notification_open", args=[n.pk]))
    assert r.status_code == 302 and r.url == "/classroom/duels/"
    n.refresh_from_db()
    assert n.read_at is not None
    client.post(reverse("notifications_read"))
    assert not Notification.objects.filter(user=u, read_at__isnull=True).exists()


@pytest.mark.django_db
def test_someone_elses_notification_is_a_404(client):
    from .models import Notification
    from .notifications import notify
    a, b = (User.objects.create_user(n, password="x") for n in ("a", "b"))
    notify(a.pk, "duel", "k", "t", "/")
    client.force_login(b)
    assert client.get(reverse("notification_open", args=[Notification.objects.get().pk])).status_code == 404


# ---- city -> school pickers (apps.accounts.places) ----

def test_places_tidy_spellings_and_keep_unknown_text():
    from .places import canon_city, canon_school
    assert canon_city("UZ", "BUKHARA") == "Buxoro" and canon_city("UZ", "buxoro") == "Buxoro"
    assert canon_city("UZ", "Qo'qon") == "Qo‘qon" and canon_city("UZ", " Tashkent ") == "Toshkent"
    assert canon_city("UZ", "Qishloqcha") == "Qishloqcha" and canon_city("FR", "Parij") == "Parij"
    assert canon_school("UZ", "OXU 2-ATT-25") == "Osiyo xalqaro universiteti"
    assert canon_school("UZ", "osiyo xalqaro unversituti 2-kurs") == "Osiyo xalqaro universiteti"
    assert canon_school("UZ", "buxoro davlat universiteti") == "Buxoro davlat universiteti"
    for typed in ("2-ATT", "2-ATT-25", "OXU_2-ATT-25", "att 2- kurs", "ATT", "K4 ATT25 99 KURS"):
        assert canon_school("UZ", typed) == "Osiyo xalqaro universiteti"
    assert canon_school("UZ", "Battery maktabi") == "Battery maktabi"  # ATT only as a word of its own
    assert canon_school("UZ", "2-sonli maktab") == "2-sonli maktab"


@pytest.mark.django_db
def test_welcome_takes_a_listed_city_or_a_typed_one(client, settings):
    settings.ACCOUNT_GATE = True
    u = User.objects.create_user("ali", password="x", email="")
    client.force_login(u)
    base = {"first_name": "Ali", "last_name": "Valiyev", "country": "UZ", "email": "ali@example.com"}
    client.post(reverse("welcome"), {**base, "location": "__other__", "location_other": "Bukhara"})
    u.refresh_from_db()
    assert u.location == "Buxoro"  # typed in "Boshqa…", tidied to the list's spelling
    client.post(reverse("welcome"), {**base, "email": "ali2@example.com", "location": "__other__", "location_other": "Qishloqcha"})
    u.refresh_from_db()
    assert u.location == "Qishloqcha"
    r = client.post(reverse("welcome"), {**base, "email": "ali3@example.com", "location": "__other__", "location_other": " "})
    assert r.status_code == 200 and "Shaharni yozing." in r.content.decode()


@pytest.mark.django_db
def test_settings_school_from_the_picker_or_typed(client):
    from django.utils import timezone
    u = _gated(email_verified_at=timezone.now(), location="Buxoro")
    client.force_login(u)
    client.post(reverse("profile_edit"), _settings_post(u, school="Buxoro davlat universiteti"))
    u.refresh_from_db()
    assert u.school == "Buxoro davlat universiteti"
    client.post(reverse("profile_edit"), _settings_post(u, school="__other__", school_other="OXU, 2-kurs"))
    u.refresh_from_db()
    assert u.school == "Osiyo xalqaro universiteti"
    client.post(reverse("profile_edit"), _settings_post(u, school="__other__", school_other="12-maktab"))
    u.refresh_from_db()
    assert u.school == "12-maktab"
    page = client.get(reverse("profile_edit")).content.decode()
    assert 'id="places-data"' in page and 'data-value="12-maktab"' in page


# ---- place filters on the boards (apps.accounts.geo) ----

def _rated_in(name, rating, **kw):
    """A user with one rated contest, so the rating board lists them."""
    from datetime import timedelta
    from django.utils import timezone
    from apps.contests.models import Contest, Participation
    u = User.objects.create_user(name, password="x", rating=rating, **kw)
    c = Contest.objects.create(title=f"c-{name}", start=timezone.now() - timedelta(days=2), end=timezone.now() - timedelta(days=1))
    Participation.objects.create(contest=c, user=u, rating_before=1200, rating_after=rating)
    return u


@pytest.mark.django_db
def test_rating_filters_by_city_and_school(client):
    _rated_in("bux_a", 1500, location="Buxoro", school="Osiyo xalqaro universiteti")
    _rated_in("tosh_b", 1400, location="Toshkent")
    _rated_in("qar_c", 1300, location="Qarshi")
    page = client.get(reverse("rating")).content.decode()
    assert "Buxoro" in page and "Toshkent" in page and "Barcha shaharlar" in page and "/static/flags/" not in page
    city = client.get(reverse("rating"), {"city": "Buxoro"}).content.decode()
    assert "bux_a" in city and "tosh_b" not in city and "qar_c" not in city and "Barcha o‘quv joylari" in city
    school = client.get(reverse("rating"), {"city": "Buxoro", "school": "Osiyo xalqaro universiteti"})
    assert school.status_code == 200 and "tosh_b" not in school.content.decode()


@pytest.mark.django_db
def test_place_filter_ranks_within_the_group_and_ignores_unknown_values(client):
    from .geo import board_geo
    _rated_in("top", 1900, location="Qarshi")
    _rated_in("ali", 1500, location="Buxoro")
    r = client.get(reverse("rating"), {"city": "Buxoro"})
    assert [u.rank for u in r.context["users"]] == [1]  # first in Buxoro, not second overall
    r = client.get(reverse("rating"), {"city": "Nowhere", "school": "?"})
    assert r.status_code == 200 and len(r.context["users"]) == 2 and not r.context["geo"]["active"]
    from django.test import RequestFactory
    cond, ctx = board_geo(RequestFactory().get("/", {"city": "Qarshi"}), [("Buxoro", "", "")])
    assert cond == {} and ctx["geo"]["city"] == ""  # a city nobody on the board has is dropped


@pytest.mark.django_db
def test_practice_board_filters_by_city(client):
    User.objects.create_user("ali", password="x", practice_points=50, location="Buxoro")
    User.objects.create_user("kair", password="x", practice_points=40, location="Qarshi")
    page = client.get(reverse("top"), {"city": "Qarshi"}).content.decode()
    assert "kair" in page and "ali" not in page.split("<tbody>")[1]


@pytest.mark.django_db
def test_backfill_gives_uzbek_cities_their_country():
    import importlib
    from django.apps import apps as django_apps
    a = User.objects.create_user("a", password="x", location="Buxoro")
    b = User.objects.create_user("b", password="x", location="Parij")
    importlib.import_module("apps.accounts.migrations.0025_backfill_country").backfill(django_apps, None)
    a.refresh_from_db(); b.refresh_from_db()
    assert (a.country, b.country) == ("UZ", "")


@pytest.mark.django_db
def test_school_filter_is_independent_of_the_home_city(client):
    _rated_in("ali", 1500, location="Qarshi", school="Osiyo xalqaro universiteti")
    _rated_in("vali", 1400, location="Buxoro", school="Osiyo xalqaro universiteti")
    page = client.get(reverse("rating"), {"school": "Osiyo xalqaro universiteti"}).content.decode()
    assert "Qarshi" in page and "Buxoro" in page  # both home cities are still offered
    r = client.get(reverse("rating"), {"city": "Qarshi", "school": "Osiyo xalqaro universiteti"})
    assert [u.username for u in r.context["users"]] == ["ali"]


# ---- throttles, invite link, data export, inactive board (audit 2026-10) ----

@pytest.mark.django_db
def test_login_is_throttled_per_account_name(client):
    User.objects.create_user("ali", password="right")
    for _ in range(10):
        client.post(reverse("login"), {"username": "ali", "password": "wrong"})
    r = client.post(reverse("login"), {"username": "ali", "password": "right"})
    assert r.status_code == 429 and "Juda ko‘p urinish" in r.content.decode()


@pytest.mark.django_db
def test_register_refuses_a_filled_honeypot_and_remembers_the_inviter(client):
    boss = User.objects.create_user("boss", password="x")
    r = client.post(reverse("register"), {"username": "bot", "email": "b@example.com", "first_name": "B",
                                          "password1": "StrongPass123!", "website": "http://spam"})
    assert r.status_code == 429 and not User.objects.filter(username="bot").exists()
    client.get(reverse("home") + "?ref=boss")
    client.post(reverse("register"), {"username": "vali", "email": "v@example.com", "first_name": "V",
                                      "password1": "StrongPass123!"})
    assert User.objects.get(username="vali").invited_by == boss


@pytest.mark.django_db
def test_export_gives_the_users_own_data_as_json(client):
    u = User.objects.create_user("ali", password="x", first_name="Ali")
    client.force_login(u)
    r = client.get(reverse("export_data"))
    assert r.status_code == 200 and "attachment" in r["Content-Disposition"]
    assert r.json()["profile"]["username"] == "ali" and r.json()["submissions"] == []
    client.logout()
    assert client.get(reverse("export_data")).status_code == 302


@pytest.mark.django_db
def test_rating_board_drops_those_inactive_for_90_days(client):
    from django.utils import timezone
    from apps.contests.models import Contest, Participation
    now = timezone.now()
    old = Contest.objects.create(title="old", start=now - timezone.timedelta(days=130), end=now - timezone.timedelta(days=129), is_rated=True)
    new = Contest.objects.create(title="new", start=now - timezone.timedelta(days=3), end=now - timezone.timedelta(days=2), is_rated=True)
    stale, fresh = (User.objects.create_user(n, password="x", rating=1300) for n in ("stale", "fresh"))
    Participation.objects.create(user=stale, contest=old, rating_before=0, rating_after=1300)
    Participation.objects.create(user=fresh, contest=new, rating_before=0, rating_after=1300)
    page = client.get(reverse("rating")).content.decode()
    assert "fresh" in page and "stale" not in page


def test_signed_filter_uses_a_real_minus():
    from apps.problems.templatetags.numbers import signed
    assert (signed(12), signed(-49), signed(0)) == ("+12", "\u221249", "0")


@pytest.mark.django_db
def test_healthz_answers_for_a_monitor(client):
    r = client.get("/healthz")
    assert r.status_code == 200 and r.json() == {"ok": True, "failed": []}


def test_a_unix_socket_peer_still_gets_the_clients_own_address():
    """gunicorn on a unix socket has an empty REMOTE_ADDR: the throttles must not put everybody in one bucket."""
    from django.test import RequestFactory
    from config.middleware import real_client_ip
    from .throttle import client_ip
    seen = {}
    real_client_ip(lambda r: seen.setdefault("ip", r.META["REMOTE_ADDR"]))(
        RequestFactory().get("/", REMOTE_ADDR="", HTTP_X_FORWARDED_FOR="203.0.113.7"))
    assert seen["ip"] == "203.0.113.7"
    assert client_ip(RequestFactory().get("/", REMOTE_ADDR="", HTTP_X_FORWARDED_FOR="203.0.113.9")) == "203.0.113.9"
    assert client_ip(RequestFactory().get("/", REMOTE_ADDR="198.51.100.4")) == "198.51.100.4"


# ---- audit round 2: security ----

@pytest.mark.django_db
def test_telegram_login_needs_the_code_the_browser_shows():
    from unittest.mock import patch
    from . import telegram, telegram_views
    from .models import TelegramLink
    u = User.objects.create_user("ali", password="x")
    TelegramLink.objects.create(user=u, chat_id="42", is_active=True)
    raw = telegram.issue_login_request()
    msg = lambda text: {"chat": {"type": "private", "id": 42}, "text": text}  # noqa: E731
    with patch.object(telegram_views, "send_chat_message") as send:
        telegram_views._handle_bot_message(msg(f"/start login_{raw}"))
        assert telegram.claim_login_request(raw) is None  # tapping the link is not enough
        telegram_views._handle_bot_message(msg("0000" if telegram.login_code(raw) != "0000" else "0001"))
        assert telegram.claim_login_request(raw) is None and "mos kelmadi" in send.call_args[0][1]
        telegram_views._handle_bot_message(msg(f"/start login_{raw}"))
        telegram_views._handle_bot_message(msg(telegram.login_code(raw)))
    assert telegram.claim_login_request(raw) == u


@pytest.mark.django_db
def test_an_unconfirmed_address_older_than_three_days_can_be_taken(client):
    from django.utils import timezone
    squatter = User.objects.create_user("squatter", password="x", email="vali@example.com")
    r = client.post(reverse("register"), {"username": "vali", "email": "vali@example.com", "first_name": "V",
                                          "password1": "StrongPass123!"})
    assert r.status_code == 200 and "allaqachon" in r.content.decode()  # fresh: still held
    User.objects.filter(pk=squatter.pk).update(date_joined=timezone.now() - timezone.timedelta(days=4))
    client.post(reverse("register"), {"username": "vali", "email": "vali@example.com", "first_name": "V",
                                      "password1": "StrongPass123!"})
    assert User.objects.get(username="vali").email == "vali@example.com"
    assert User.objects.get(pk=squatter.pk).email == ""


@pytest.mark.django_db
def test_deleting_an_account_removes_the_person_and_keeps_the_record(client):
    u = User.objects.create_user("ali", password="secret12", email="a@example.com", first_name="Ali")
    client.force_login(u)
    assert client.post(reverse("delete_account"), {"password": "wrong"}).status_code == 302
    u.refresh_from_db()
    assert u.is_active and u.email == "a@example.com"
    client.post(reverse("delete_account"), {"password": "secret12"})
    u.refresh_from_db()
    assert not u.is_active and u.username == f"deleted-{u.pk}" and u.email == "" and not u.has_usable_password()


def test_statement_images_must_come_from_this_site():
    from apps.problems.views import _render_statement
    page = _render_statement("![x](https://tracker.example/p.png) ![y](/media/problem/a.png)")
    assert "tracker.example" not in page and "/media/problem/a.png" in page


# ---- clubs (schools without classrooms) ----

@pytest.mark.django_db
def test_a_club_is_opened_joined_by_its_link_and_left(client):
    from .models import Club
    ali, bob, eve = (User.objects.create_user(n, password="x", rating=r) for n, r in (("ali", 1500), ("bob", 1200), ("eve", 0)))
    client.force_login(ali)
    assert client.post(reverse("club_create"), {"name": "12-maktab to‘garagi"}).status_code == 302
    club = Club.objects.get()
    ali.refresh_from_db()
    assert ali.club == club and club.owner == ali
    client.force_login(bob)
    assert "Klubga qo‘shilish" not in client.get(reverse("club", args=[club.slug])).content.decode()  # no code, no button
    page = client.get(reverse("club", args=[club.slug]) + f"?code={club.join_code}").content.decode()
    assert "Klubga qo‘shilish" in page
    client.post(reverse("club_join", args=[club.slug]), {"code": "wrong"})
    bob.refresh_from_db()
    assert bob.club is None
    client.post(reverse("club_join", args=[club.slug]), {"code": club.join_code})
    bob.refresh_from_db()
    assert bob.club == club
    assert "12-maktab" in client.get(reverse("clubs")).content.decode()
    client.force_login(ali)
    client.post(reverse("club_leave", args=[club.slug]))  # the owner leaves: the club goes to the longest-standing member
    club.refresh_from_db()
    assert club.owner == bob
    client.force_login(bob)
    client.post(reverse("club_leave", args=[club.slug]))
    assert not Club.objects.exists()  # empty: closed


@pytest.mark.django_db
def test_the_duel_and_badge_boards_have_search_and_place_filters(client):
    u = User.objects.create_user("ali", password="x", country="UZ", location="Toshkent")
    for name in ("duel_board", "badge_board", "top"):
        page = client.get(reverse(name) + "?q=zz").content.decode()
        assert 'name="q"' in page


# ---- Google sign-in ----

@pytest.fixture
def google_on(settings):
    settings.GOOGLE_CLIENT_ID, settings.GOOGLE_CLIENT_SECRET = "cid", "secret"


def _google_callback(client, monkeypatch, info, state="s1"):
    from . import google
    session = client.session
    session["g_state"] = state
    session.save()
    monkeypatch.setattr(google, "_post_form", lambda url, data: {"access_token": "tok"})
    monkeypatch.setattr(google, "_get_json", lambda url, token: info)
    return client.get(reverse("google_callback"), {"state": state, "code": "c"})


@pytest.mark.django_db
def test_google_buttons_show_only_when_configured(client, settings):
    settings.GOOGLE_CLIENT_ID = settings.GOOGLE_CLIENT_SECRET = ""  # the test container reads the real .env
    assert "Google bilan davom" not in client.get(reverse("login")).content.decode()
    settings.GOOGLE_CLIENT_ID, settings.GOOGLE_CLIENT_SECRET = "cid", "secret"
    assert "Google bilan davom" in client.get(reverse("login")).content.decode()
    assert "Google bilan davom" in client.get(reverse("register")).content.decode()
    r = client.get(reverse("google_login"))
    assert r.status_code == 302 and r.url.startswith("https://accounts.google.com/") and "state=" in r.url


@pytest.mark.django_db
def test_google_creates_an_account_signs_in_and_later_finds_it_again(client, google_on, monkeypatch):
    info = {"sub": "g-1", "email": "Vali.Aliyev@gmail.com", "email_verified": True, "given_name": "Vali", "family_name": "Aliyev"}
    r = _google_callback(client, monkeypatch, info)
    assert r.status_code == 302 and "_auth_user_id" in client.session
    u = User.objects.get(google_sub="g-1")
    assert u.username == "ValiAliyev" and u.email == "vali.aliyev@gmail.com" and u.email_verified_at is not None
    assert not u.has_usable_password() and u.first_name == "Vali"
    client.logout()
    _google_callback(client, monkeypatch, info)  # the same Google id: the same account
    assert User.objects.count() == 1 and "_auth_user_id" in client.session


@pytest.mark.django_db
def test_google_links_the_account_that_has_that_verified_email_and_lets_staff_in_too(client, google_on, monkeypatch):
    mine = User.objects.create_user("ali", password="x", email="ali@example.com")
    _google_callback(client, monkeypatch, {"sub": "g-2", "email": "ali@example.com", "email_verified": True})
    mine.refresh_from_db()
    assert mine.google_sub == "g-2" and mine.email_verified_at is not None and User.objects.count() == 1
    client.logout()
    boss = User.objects.create_user("boss", password="x", email="boss@example.com", is_staff=True)
    r = _google_callback(client, monkeypatch, {"sub": "g-3", "email": "boss@example.com", "email_verified": True}, state="s2")
    assert client.session["_auth_user_id"] == str(boss.pk)
    client.logout()
    # an address Google did not verify, or a wrong state, signs nobody in
    _google_callback(client, monkeypatch, {"sub": "g-4", "email": "x@example.com", "email_verified": False}, state="s3")
    assert "_auth_user_id" not in client.session and not User.objects.filter(google_sub="g-4").exists()
    from . import google
    monkeypatch.setattr(google, "_post_form", lambda url, data: pytest.fail("must not call Google"))
    client.get(reverse("google_callback"), {"state": "forged", "code": "c"})
    assert "_auth_user_id" not in client.session


@pytest.mark.django_db
def test_google_gives_a_new_account_its_picture_only_from_googles_own_host(client, google_on, monkeypatch, settings, tmp_path):
    from . import google
    settings.MEDIA_ROOT = tmp_path
    fetched = []
    from io import BytesIO
    from PIL import Image
    photo = BytesIO()
    Image.new("RGB", (400, 300), "navy").save(photo, "JPEG")
    monkeypatch.setattr(google, "_fetch_avatar", lambda url: fetched.append(url) or photo.getvalue())
    _google_callback(client, monkeypatch, {"sub": "g-9", "email": "pic@example.com", "email_verified": True,
                                           "picture": "https://lh3.googleusercontent.com/a/abc=s96-c"})
    u = User.objects.get(google_sub="g-9")
    assert u.avatar and fetched == ["https://lh3.googleusercontent.com/a/abc=s96-c"]
    assert u.avatar.name.endswith(".webp") and Image.open(u.avatar).size == (256, 256)  # stored small and square
    monkeypatch.undo()
    assert google._fetch_avatar("https://evil.example/x.png") is None and google._fetch_avatar("http://lh3.googleusercontent.com/a") is None


@pytest.mark.django_db
def test_usernames_are_plain_and_an_old_odd_one_is_fixed_at_the_start(client, settings):
    from .usernames import valid_username
    assert valid_username("ali_2") and valid_username("Ali") and not any(map(valid_username, ["1ali", "_ali", "al", "a" * 21, "ali.x", "ali-x", "ali@x", "алишер", "...../////", "a b"]))
    settings.ACCOUNT_GATE = True
    User.objects.create_user("Taken", password="x")
    assert client.post(reverse("register"), {"username": "taken", "email": "t@example.com", "first_name": "A", "password1": "Sup3r-secret-pw"}).status_code == 200
    assert User.objects.filter(username__iexact="taken").count() == 1
    r = client.post(reverse("register"), {"username": "9lives", "email": "a@example.com", "first_name": "A", "password1": "Sup3r-secret-pw"})
    assert r.status_code == 200 and not User.objects.filter(username="9lives").exists()
    # an account from before the rule: every page sends it to the welcome form, the field is asked with no waiting period
    u = User.objects.create_user("........", password="x", first_name="A", country="UZ", location="Toshkent", email="d@example.com")
    from django.utils import timezone
    User.objects.filter(pk=u.pk).update(email_verified_at=timezone.now(), username_changed_at=timezone.now())
    client.force_login(User.objects.get(pk=u.pk))
    r = client.get(reverse("home"), HTTP_ACCEPT="text/html")
    assert r.status_code == 302 and r.url == reverse("welcome")
    assert client.get(reverse("welcome")).status_code == 200
    assert client.post(reverse("welcome"), {"username": "no good", "first_name": "A", "country": "UZ", "location": "Toshkent", "email": "d@example.com"}).status_code == 200
    r = client.post(reverse("welcome"), {"username": "dilshod_7", "first_name": "A", "country": "UZ", "location": "Toshkent", "email": "d@example.com"})
    assert r.status_code == 302
    assert User.objects.get(pk=u.pk).username == "dilshod_7"
    assert client.get(reverse("home"), HTTP_ACCEPT="text/html").status_code == 200


@pytest.mark.django_db
def test_wiping_a_users_activity_takes_their_badges_and_bell_lines_too():
    from django.core.management import call_command
    from .models import Notification, UserBadge
    u = User.objects.create_user("wiped", password="x")
    other = User.objects.create_user("other", password="x")
    for who in (u, other):
        UserBadge.objects.create(user=who, family="solved", tier=1)
        Notification.objects.create(user=who, kind="badge", key="k", text="t", url="/")
    call_command("wipe_user_activity", "wiped", "--yes", verbosity=0)
    assert not UserBadge.objects.filter(user=u).exists() and not Notification.objects.filter(user=u).exists()
    assert UserBadge.objects.filter(user=other).count() == 1 and Notification.objects.filter(user=other).count() == 1


@pytest.mark.django_db
def test_telegram_daily_messages_speak_each_recipients_language(settings, django_capture_on_commit_callbacks):
    from django.core.management import call_command
    from .models import TelegramLink, TelegramOutbox
    settings.TELEGRAM_BOT_TOKEN = "t"
    uz = User.objects.create_user("uzu", password="x")
    en = User.objects.create_user("enu", password="x", language="en")
    for i, u in enumerate((uz, en)):
        TelegramLink.objects.create(user=u, chat_id=str(100 + i), notify_daily_tip=True)
    with django_capture_on_commit_callbacks(execute=False), patch(
            "apps.accounts.management.commands.telegram_notifications.MORNING_FROM", 0):
        call_command("telegram_notifications", verbosity=0)
    texts = {o.link.user.username: o.text for o in TelegramOutbox.objects.filter(event_key__startswith="morning:")}
    assert "Bugun CodeArena" in texts["uzu"] and "Today on CodeArena" in texts["enu"] and "Bugun" not in texts["enu"]


# ---- one address per language: /en/... is the same page in English ----

def test_the_english_prefix_leaves_the_path_and_comes_back_in_every_address(client):
    page = client.get("/en/problems/")
    assert page.status_code == 200 and page["Content-Language"] == "en"
    html = page.content.decode()
    assert '<html lang="en"' in html and 'href="/en/contests/"' in html
    assert '<link rel="canonical" href="http://testserver/en/problems/">' in html
    for lang, href in (("uz", "http://testserver/problems/"), ("en", "http://testserver/en/problems/"), ("x-default", "http://testserver/problems/")):
        assert f'<link rel="alternate" hreflang="{lang}" href="{href}">' in html
    assert client.cookies["ca_lang"].value == "en"  # following the link is a choice: scripts and plain links stay English
    assert client.get("/problems/", HTTP_ACCEPT="text/html").status_code == 302  # the plain address takes an English reader to /en/
    assert client.get("/problems/", HTTP_ACCEPT="text/html")["Location"] == "/en/problems/"


def test_a_visitor_without_a_cookie_stays_on_the_uzbek_address(client):
    page = client.get("/problems/", HTTP_ACCEPT="text/html")
    assert page.status_code == 200 and page["Content-Language"] == "uz"
    assert client.get("/en").status_code == 301 and client.get("/en")["Location"] == "/en/"


def test_robots_keeps_private_pages_out(client):
    robots = client.get("/robots.txt").content.decode()
    assert "Disallow: /moderation/" in robots and "Disallow: /api/" in robots and "/en/" not in robots and "/uz/" not in robots


@pytest.mark.django_db
def test_the_sitemap_lists_each_page_once_at_its_plain_address(client):
    xml = client.get("/sitemap-sections.xml").content.decode()
    assert xml.count("<loc>http://testserver/problems/</loc>") == 1
    assert "/en/" not in xml and "/uz/" not in xml and "hreflang" not in xml


def test_an_avatar_is_stored_as_a_small_square_webp():
    from io import BytesIO
    from PIL import Image
    from .avatars import is_small, shrink
    photo = BytesIO()
    Image.new("RGB", (1600, 900), "teal").save(photo, "PNG")
    photo.seek(0)
    small = shrink(photo, "avatar-7")
    assert small.name == "avatar-7.webp" and Image.open(small).size == (256, 256) and is_small(small.name, small.size)


@pytest.mark.django_db
def test_the_morning_message_is_one_message_with_what_each_person_asked_for(settings):
    from django.core.management import call_command
    from .models import TelegramLink, TelegramOutbox
    settings.TELEGRAM_BOT_TOKEN = "t"
    settings.TELEGRAM_BOT_USERNAME = "b"
    u = User.objects.create_user("morning", password="x")
    TelegramLink.objects.create(user=u, chat_id="9")  # every kind on
    with patch("apps.accounts.telegram.dispatch_outbox"), patch(
            "apps.accounts.management.commands.telegram_notifications.MORNING_FROM", 0):
        call_command("telegram_notifications", verbosity=0)
        call_command("telegram_notifications", verbosity=0)  # the next tick adds nothing
    assert TelegramOutbox.objects.filter(link__user=u, event_key__startswith="morning:").count() == 1


@pytest.mark.django_db
def test_reminders_stop_at_two_a_day_but_a_challenge_goes_through(settings):
    from .models import TelegramLink, TelegramOutbox
    from .telegram import queue_notification
    settings.TELEGRAM_BOT_TOKEN = "t"
    settings.TELEGRAM_BOT_USERNAME = "b"
    u = User.objects.create_user("capped", password="x")
    link = TelegramLink.objects.create(user=u, chat_id="9")
    with patch("apps.accounts.telegram.dispatch_outbox"):
        for i in range(3):
            queue_notification(u.pk, "notify_badges", f"badge{i}", "text")
        queue_notification(u.pk, "notify_duels", "duel:1:challenge", "text")
    assert TelegramOutbox.objects.filter(link=link, preference="notify_badges").count() == 2
    assert TelegramOutbox.objects.filter(link=link, preference="notify_duels").count() == 1


def test_a_night_message_waits_for_the_morning():
    from datetime import datetime
    from django.utils import timezone
    from .telegram import after_quiet
    at = lambda h: timezone.make_aware(datetime(2026, 10, 26, h, 30))  # noqa: E731
    late, early, day = at(23), at(3), at(12)
    assert timezone.localtime(after_quiet(late)).replace(tzinfo=None) == datetime(2026, 10, 27, 8, 0)
    assert timezone.localtime(after_quiet(early)).replace(tzinfo=None) == datetime(2026, 10, 26, 8, 0)
    assert after_quiet(day) == day


@pytest.mark.django_db
def test_duel_badges_do_not_rank_on_the_badge_board():
    from .models import UserBadge
    from .views import _badge_ranking
    duelist, solver = (User.objects.create_user(n, password="x") for n in ("duelonly", "solver"))
    UserBadge.objects.create(user=duelist, family="duelchi", tier=1)
    UserBadge.objects.create(user=duelist, family="yengilmas", tier=1)
    UserBadge.objects.create(user=solver, family="yechuvchi", tier=1)
    assert [r["user"] for r in _badge_ranking()] == [solver.pk]


# ---- pog'ona: the steps that replaced the Codeforces tiers (apps.accounts.tiers) ------------------------------------

CF_NAMES = ("Newbie", "Pupil", "Specialist", "Expert", "Candidate Master", "Grandmaster", "Legendary")


# The scale fits the real pool (2026-11-08 analysis: the maths centres the rating on 1000 with a spread near 200, and a
# rated result moves a settled player about ±50): 1-pog'ona is the best handful (~5%), the middle steps are 125 wide.
@pytest.mark.parametrize("rating, step", [(0, 1), (599, 1), (600, 2), (749, 2), (750, 3), (899, 3), (900, 4), (1024, 4),
                                          (1025, 5), (1149, 5), (1150, 6), (1249, 6), (1250, 7), (1349, 7), (1350, 8),
                                          (3000, 8)])
def test_a_rating_has_its_level_counted_up_to_the_top(rating, step):
    from .tiers import level, level_label
    assert level(rating) == step and level_label(rating) == f"Level {step}"


def test_the_steps_go_in_colour_pairs():
    from .tiers import tier_color
    pairs = [(0, 600), (750, 900), (1025, 1150), (1250, 1350)]
    assert [tier_color(a) == tier_color(b) for a, b in pairs] == [True] * 4
    assert len({tier_color(a) for a, _b in pairs}) == 4


def test_the_colours_are_the_ones_the_study_chose():
    """2026-11-08 colour study (docs/superpowers/specs/2026-11-07-pogona-design.md): grey, mint, blue, orange."""
    from .tiers import tier_color
    assert [tier_color(r) for r in (0, 750, 1025, 1250)] == ["#7C7C80", "#00C2A8", "#007AFF", "#E69F00"]


@pytest.mark.django_db
def test_staff_carry_the_admin_badge_instead_of_a_level(client):
    """Staff are not rated (0 would read "Level 1"): next to their name, in the menu and on their profile they carry
    the admin badge — the hexagon with a shield, in purple, labelled "Admin"."""
    from django.template import Context, Template
    from .tiers import ADMIN_COLOR
    boss = User.objects.create_user("bossman", password="x", is_staff=True)
    pupil = User.objects.create_user("pupil1", password="x", rating=640)
    who = Template("{% include 'accounts/_user.html' %}")
    staff_html = who.render(Context({"u": boss}))
    assert "is-admin" in staff_html and f"--tier: {ADMIN_COLOR}" in staff_html and "Admin</span>" in staff_html
    assert "Level" not in staff_html and "<path" in staff_html  # the shield, not a number
    pupil_html = who.render(Context({"u": pupil}))
    assert "is-admin" not in pupil_html and "Level 2" in pupil_html
    client.force_login(boss)
    page = client.get(reverse("profile", args=[boss.username])).content.decode()
    assert "Sayt jamoasi" in page and page.count("is-admin") >= 2  # the name's badge and the band's big one
    assert "Level 1" not in page.split('class="ca-hud ca7-pband"', 1)[1].split("</section>", 1)[0]


def test_a_light_filled_badge_has_a_dark_number():
    """A white number on filled mint or orange is only 3.2:1 (it is text: 4.5:1); grey and blue keep the cut-out one."""
    from django.template import Context, Template
    badge = Template("{% load tiers %}{% pogona_badge r %}")
    light = {s: "is-light" in badge.render(Context({"r": r})) for s, r in [(7, 600), (5, 900), (3, 1150), (1, 1350)]}
    assert light == {7: False, 5: True, 3: False, 1: True}


def test_the_upper_step_of_a_pair_has_the_filled_badge():
    from django.template import Context, Template
    badge = Template("{% load tiers %}{% pogona_badge r %}")
    solid = {s: "is-solid" in badge.render(Context({"r": r})) for s, r in
             [(8, 0), (7, 600), (6, 750), (5, 900), (4, 1025), (3, 1150), (2, 1250), (1, 1350)]}
    assert solid == {8: False, 7: True, 6: False, 5: True, 4: False, 3: True, 2: False, 1: True}


def test_the_top_step_has_nothing_above_it_and_says_so():
    from .tiers import next_tier
    assert next_tier(1350) is None
    assert next_tier(1349)["label"] == "Level 8" and next_tier(1349)["need"] == 1


def test_the_rescale_records_everyones_new_step_quietly():
    """The migration that moved the lines sets seen_tier to the new step, so nobody is congratulated for a rescale."""
    from importlib import import_module
    from .tiers import rating_tier
    mig = import_module("apps.accounts.migrations.0038_pogona_rescale")
    assert [mig.step_key(r) for r in (0, 650, 1349, 1350, 2000)] == [rating_tier(r) for r in (0, 650, 1349, 1350, 2000)]


@pytest.mark.django_db
def test_the_rescale_migration_sets_seen_tier():
    from importlib import import_module
    from django.apps import apps as django_apps
    mig = import_module("apps.accounts.migrations.0038_pogona_rescale")
    a = User.objects.create_user("was_pupil", password="x", rating=800, seen_tier="Pupil")
    b = User.objects.create_user("new_one", password="x", rating=1400, seen_tier="")
    mig.record_steps(django_apps, None)
    assert User.objects.get(pk=a.pk).seen_tier == "Specialist"  # 800 is 6-pog'ona now: recorded, no popup
    assert User.objects.get(pk=b.pk).seen_tier == ""  # never shown a step: the first visit still just records


@pytest.mark.django_db
def test_every_name_on_the_board_carries_its_step_badge_and_no_codeforces_name_is_left(client):
    _rated_in("topone", 1950)
    _rated_in("middle", 1100)
    page = client.get(reverse("rating")).content.decode()
    assert 'aria-label="Level 8"' in page and 'aria-label="Level 5"' in page  # the badge next to each name
    assert "Level 1" in page and "Level 8" in page  # the distribution card
    card = page.split('class="ca7-tiers"', 1)[1].split("</ol>", 1)[0]
    assert card.count('<svg class="ca-pg') == 8 and "ca7-ladder-dot" not in card  # each step shows its badge, not a dot
    assert not [n for n in CF_NAMES if n in page]
    one = client.get(reverse("rating"), {"tier": 5})  # the step filter, by its number
    assert [u.username for u in one.context["users"]] == ["middle"] and one.context["tier_sel"] == 5
    assert client.get(reverse("rating"), {"tier": "Candidate Master"}).context["tier_sel"] == 5  # an old link still works


@pytest.mark.django_db
def test_the_profile_band_is_the_badge_with_the_way_to_the_next_step(client):
    u = _rated_in("climber", 1295)
    page = client.get(reverse("profile", args=[u.username])).content.decode()
    assert "ca7-pband" in page and "ca7-ptier-band" not in page  # graphite band, not painted in the tier colour
    assert "ca7-pemb" in page and "ca-pg is-glow" in page  # the big lit badge
    assert "Level 8 gacha 55" in page and 'aria-valuenow="45"' in page  # how far the next step is
    assert not [n for n in CF_NAMES if n in page] and "ca-banner" not in page and "ca-art-" not in page
    top = _rated_in("summit", 1990)
    assert "Eng yuqori daraja" in client.get(reverse("profile", args=[top.username])).content.decode()


@pytest.mark.django_db
def test_the_api_keeps_the_old_key_and_adds_the_step(client):
    from apps.api.serializers import user_item
    from django.test import RequestFactory
    u = User.objects.create_user("api_u", password="x", rating=1200)
    item = user_item(RequestFactory().get("/"), u)
    assert item["tier"] == "Master" and item["tier_label"] == "Level 6" and item["level"] == 6 and item["pogona"] == 3  # pogona: the old countdown
