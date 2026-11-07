import random
import string
from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.accounts.models import User
from apps.contests.management.commands import (
    add_codearena_marathon_1, add_codearena_marathon_2, add_codearena_marathon_3, add_codearena_marathon_4 as m4,
    add_weekend_contest_1,
)
from apps.contests.models import Contest
from apps.problems.models import Problem

SPECS = {spec["slug"]: spec for spec in m4.PROBLEMS}
LOWER_AND_SPACE = set(string.ascii_lowercase + " ")


def _out(slug, text):
    return SPECS[slug]["solve"](text)


@pytest.mark.django_db
def test_marathon_4_command_builds_a_rated_round_of_ten_mixed_problems():
    User.objects.create_user("boss", password="x", is_superuser=True, is_staff=True)
    start = (timezone.localtime() + timedelta(days=1)).strftime("%Y-%m-%d %H:%M")
    end = (timezone.localtime() + timedelta(days=4)).strftime("%Y-%m-%d %H:%M")
    call_command("add_codearena_marathon_4", start=start, end=end, stdout=StringIO())
    c = Contest.objects.get(title="CodeArena Marathon #4")
    assert c.is_rated and c.personal_minutes == 120 and c.badge == "Marathon #4" and c.type == Contest.Type.CF
    assert c.contest_problems.count() == 10 and "#3" not in c.description_md and "#4" in c.description_md
    assert "satr" in c.description_md and "massiv" not in c.description_md.split("\n")[0]  # the theme is a mix now
    assert [cp.label for cp in c.contest_problems.order_by("order")] == list("ABCDEFGHIJ")
    assert all(not cp.problem.is_public and cp.problem.testcases.count() >= 20 for cp in c.contest_problems.all())
    assert all(cp.problem.testcases.filter(is_sample=True).count() == 2 for cp in c.contest_problems.all())
    points = [cp.points for cp in c.contest_problems.order_by("order")]
    assert points == sorted(points) and points[0] >= 200 and points[-1] == 1000
    call_command("add_codearena_marathon_4", stdout=StringIO())  # a re-run keeps what exists
    assert c.contest_problems.count() == 10 and Problem.objects.filter(slug__startswith="cam4-").count() == 10


@pytest.mark.django_db
def test_a_re_run_swaps_the_old_set_for_the_new_one_while_nobody_has_submitted():
    """The first version of this round (all arrays, with hash tables and two pointers) was already in the system."""
    User.objects.create_user("boss", password="x", is_superuser=True, is_staff=True)
    now = timezone.now()
    contest = Contest.objects.create(title="CodeArena Marathon #4", start=now - timedelta(hours=2), end=now + timedelta(days=2),
                                     type=Contest.Type.CF, is_rated=True, personal_minutes=120)
    author = User.objects.get(username="boss")
    from apps.contests.models import ContestProblem
    for i, slug in enumerate(["cam4-sovga-qutilari", "cam4-eng-katta-farq", "cam4-juft-orinlar", "cam4-noyob-sonlar",
                              "cam4-juft-juftliklar", "cam4-kotarilish", "cam4-yetishmayotgan-son", "cam4-qismlar-yigindisi",
                              "cam4-juftliklar-soni", "cam4-eng-katta-yigindi"]):
        problem = Problem.objects.create(slug=slug, title=slug, statement_md="x", author=author, is_public=False)
        ContestProblem.objects.create(contest=contest, problem=problem, label="ABCDEFGHIJ"[i], order=i, points=100)
    call_command("add_codearena_marathon_4", force=True, stdout=StringIO())  # it has started: --force
    slugs = [cp.problem.slug for cp in contest.contest_problems.order_by("order")]
    assert slugs == [spec["slug"] for spec in m4.PROBLEMS]
    assert not Problem.objects.filter(slug__in=["cam4-eng-katta-farq", "cam4-juftliklar-soni", "cam4-kotarilish"]).exists()


def test_ten_new_problems_with_new_slugs_and_titles():
    assert len(m4.PROBLEMS) == 10 and len(SPECS) == 10 and all(slug.startswith("cam4-") for slug in SPECS)
    before = {spec["title"].lower() for module in (add_codearena_marathon_1, add_codearena_marathon_2, add_codearena_marathon_3,
                                                  add_weekend_contest_1) for spec in module.PROBLEMS}
    assert not before & {spec["title"].lower() for spec in m4.PROBLEMS}
    for spec in m4.PROBLEMS:
        assert spec["statement"].strip() and spec["input"].strip() and spec["output"].strip(), spec["slug"]
        assert spec["difficulty"] in ("beginner", "easy", "medium") and spec["samples"] == 2 and spec["tags"]


def test_the_mix_has_no_hash_tables_or_two_pointers_and_few_arrays():
    tags = [set(spec["tags"]) for spec in m4.PROBLEMS]
    assert not any({"hash-table", "two-pointers", "sorting"} & t for t in tags)
    assert sum("arrays" in t for t in tags) <= 3
    assert sum("strings" in t for t in tags) >= 4 and sum("math" in t for t in tags) >= 2


@pytest.mark.parametrize("slug, text, expected", [
    ("cam4-sovga-qutilari", "10 3", "4"), ("cam4-sovga-qutilari", "7 7", "1"), ("cam4-sovga-qutilari", "1 5", "1"),
    ("cam4-sovga-qutilari", "1000000000 1", "1000000000"),
    ("cam4-katta-harflar", "Hello World", "2"), ("cam4-katta-harflar", "abc", "0"), ("cam4-katta-harflar", "ABC", "3"),
    ("cam4-katta-harflar", "O'zbekiston 2026 YIL", "4"), ("cam4-katta-harflar", "   ", "0"),
    ("cam4-juft-orinlar", "5\n1 2 3 4 5", "6"), ("cam4-juft-orinlar", "1\n9", "0"), ("cam4-juft-orinlar", "2\n7 8", "8"),
    ("cam4-sozlar-soni", "  salom   dunyo  ", "2"), ("cam4-sozlar-soni", "a", "1"), ("cam4-sozlar-soni", "bir ikki uch", "3"),
    ("cam4-sozlar-soni", "     ", "0"),
    ("cam4-kvadrat-sonlar", "1 10", "3"), ("cam4-kvadrat-sonlar", "4 4", "1"), ("cam4-kvadrat-sonlar", "5 8", "0"),
    ("cam4-kvadrat-sonlar", "1 1000000000000000000", "1000000000"),
    ("cam4-kvadrat-sonlar", "999999999999999999 1000000000000000000", "1"),
    ("cam4-sezar-shifri", "3\nabc xyz", "def abc"), ("cam4-sezar-shifri", "26\nhello", "hello"), ("cam4-sezar-shifri", "1\nz", "a"),
    ("cam4-sezar-shifri", "0\nabc", "abc"), ("cam4-sezar-shifri", "1000000000\na", "m"),
    ("cam4-raqamli-ildiz", "38", "2"), ("cam4-raqamli-ildiz", "9", "9"), ("cam4-raqamli-ildiz", "0", "0"),
    ("cam4-raqamli-ildiz", "99999", "9"), ("cam4-raqamli-ildiz", "12345678901234567890", "9"),
    ("cam4-qismlar-yigindisi", "5 3\n1 2 3 4 5\n1 5\n2 3\n4 4", "15\n5\n4"),
    ("cam4-qismlar-yigindisi", "3 1\n-1000000000 -1000000000 -1000000000\n1 3", "-3000000000"),
    ("cam4-uzun-palindrom", "babad", "3"), ("cam4-uzun-palindrom", "cbbd", "2"), ("cam4-uzun-palindrom", "a", "1"),
    ("cam4-uzun-palindrom", "abcd", "1"), ("cam4-uzun-palindrom", "aaaa", "4"), ("cam4-uzun-palindrom", "forgeeksskeegfor", "10"),
    ("cam4-eng-katta-yigindi", "5\n-1 -2 -3 -4 -5", "-1"), ("cam4-eng-katta-yigindi", "9\n-2 1 -3 4 -1 2 1 -5 4", "6"),
    ("cam4-eng-katta-yigindi", "1\n-7", "-7"), ("cam4-eng-katta-yigindi", "3\n5 -10 4", "5"),
])
def test_the_reference_solutions_on_hand_worked_cases(slug, text, expected):
    assert _out(slug, text) == expected + "\n"


def _rows(text):
    return [list(map(int, line.split())) for line in text.strip().splitlines()]


def _line(text):
    assert text.endswith("\n") and text.count("\n") == 1
    return text[:-1]


LIMITS = {  # slug -> a check that one generated input obeys the statement's limits (it gets the raw input text)
    "cam4-sovga-qutilari": lambda t: len(_rows(t)) == 1 and all(1 <= v <= 10**9 for v in _rows(t)[0]),
    "cam4-katta-harflar": lambda t: 1 <= len(_line(t)) <= 100 and t.isascii() and all(32 <= ord(c) < 127 for c in _line(t)),
    "cam4-juft-orinlar": lambda t: (lambda a: a[0][0] == len(a[1]) <= 100 and all(1 <= v <= 1000 for v in a[1]))(_rows(t)),
    "cam4-sozlar-soni": lambda t: 1 <= len(_line(t)) <= 100 and set(_line(t)) <= LOWER_AND_SPACE,
    "cam4-kvadrat-sonlar": lambda t: len(_rows(t)) == 1 and 1 <= _rows(t)[0][0] <= _rows(t)[0][1] <= 10**18,
    "cam4-sezar-shifri": lambda t: (lambda k, s: 0 <= int(k) <= 10**9 and 1 <= len(s) <= 100 and set(s) <= LOWER_AND_SPACE
                                    and s == s.strip())(*t[:-1].split("\n")),
    "cam4-raqamli-ildiz": lambda t: (lambda s: s.isdigit() and 1 <= len(s) <= 10**5 and (s == "0" or s[0] != "0"))(_line(t)),
    "cam4-qismlar-yigindisi": lambda t: (lambda a: (a[0][0] == len(a[1]) <= 10**5 and a[0][1] == len(a) - 2 <= 10**5
                                                    and all(abs(v) <= 10**9 for v in a[1])
                                                    and all(1 <= l <= r <= a[0][0] for l, r in a[2:])))(_rows(t)),
    "cam4-uzun-palindrom": lambda t: 1 <= len(_line(t)) <= 2000 and set(_line(t)) <= set(string.ascii_lowercase),
    "cam4-eng-katta-yigindi": lambda t: (lambda a: a[0][0] == len(a[1]) <= 2 * 10**5 and all(abs(v) <= 10**9 for v in a[1]))(_rows(t)),
}


@pytest.mark.parametrize("slug", list(SPECS))
def test_every_generator_gives_enough_distinct_valid_inputs(slug):
    inputs = SPECS[slug]["tests"](random.Random(slug))
    assert len(inputs) >= 20 and len(set(inputs)) == len(inputs)
    for text in inputs:
        full = text.rstrip("\n") + "\n"  # what the command stores
        assert LIMITS[slug](full), (slug, full[:80])
        assert SPECS[slug]["solve"](full).endswith("\n")  # the reference solution answers every one of them
