import random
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


def _out(slug, text):
    return SPECS[slug]["solve"](text)


@pytest.mark.django_db
def test_marathon_4_command_builds_a_rated_round_of_ten_numbers_and_arrays_problems():
    User.objects.create_user("boss", password="x", is_superuser=True, is_staff=True)
    start = (timezone.localtime() + timedelta(days=1)).strftime("%Y-%m-%d %H:%M")
    end = (timezone.localtime() + timedelta(days=4)).strftime("%Y-%m-%d %H:%M")
    call_command("add_codearena_marathon_4", start=start, end=end, stdout=StringIO())
    c = Contest.objects.get(title="CodeArena Marathon #4")
    assert c.is_rated and c.personal_minutes == 120 and c.badge == "Marathon #4" and c.type == Contest.Type.CF
    assert c.contest_problems.count() == 10 and "#3" not in c.description_md and "#4" in c.description_md
    assert [cp.label for cp in c.contest_problems.order_by("order")] == list("ABCDEFGHIJ")
    assert all(not cp.problem.is_public and cp.problem.testcases.count() >= 20 for cp in c.contest_problems.all())
    assert all(cp.problem.testcases.filter(is_sample=True).count() == 2 for cp in c.contest_problems.all())
    points = [cp.points for cp in c.contest_problems.order_by("order")]
    assert points == sorted(points) and points[0] >= 200 and points[-1] == 1000
    call_command("add_codearena_marathon_4", stdout=StringIO())  # a re-run keeps what exists
    assert c.contest_problems.count() == 10 and Problem.objects.filter(slug__startswith="cam4-").count() == 10


def test_ten_new_problems_with_new_slugs_and_titles():
    assert len(m4.PROBLEMS) == 10 and len(SPECS) == 10 and all(slug.startswith("cam4-") for slug in SPECS)
    before = {spec["title"].lower() for module in (add_codearena_marathon_1, add_codearena_marathon_2, add_codearena_marathon_3,
                                                  add_weekend_contest_1) for spec in module.PROBLEMS}
    assert not before & {spec["title"].lower() for spec in m4.PROBLEMS}
    for spec in m4.PROBLEMS:
        assert spec["statement"].strip() and spec["input"].strip() and spec["output"].strip(), spec["slug"]
        assert spec["difficulty"] in ("beginner", "easy", "medium") and spec["samples"] == 2 and spec["tags"]


@pytest.mark.parametrize("slug, text, expected", [
    ("cam4-sovga-qutilari", "10 3", "4"), ("cam4-sovga-qutilari", "7 7", "1"), ("cam4-sovga-qutilari", "1 5", "1"),
    ("cam4-sovga-qutilari", "1000000000 1", "1000000000"),
    ("cam4-eng-katta-farq", "5\n3 9 1 7 4", "8"), ("cam4-eng-katta-farq", "1\n5", "0"),
    ("cam4-juft-orinlar", "5\n1 2 3 4 5", "6"), ("cam4-juft-orinlar", "1\n9", "0"), ("cam4-juft-orinlar", "2\n7 8", "8"),
    ("cam4-noyob-sonlar", "6\n1 2 2 3 3 3", "3"), ("cam4-noyob-sonlar", "1\n4", "1"),
    ("cam4-juft-juftliklar", "4\n1 3 2 4", "2"), ("cam4-juft-juftliklar", "1\n7", "0"), ("cam4-juft-juftliklar", "3\n-1 1 -3", "2"),
    ("cam4-kotarilish", "6\n1 2 2 3 4 5", "4"), ("cam4-kotarilish", "3\n5 5 5", "1"), ("cam4-kotarilish", "1\n9", "1"),
    ("cam4-yetishmayotgan-son", "5\n0 1 2 4 5", "3"), ("cam4-yetishmayotgan-son", "3\n1 2 3", "0"),
    ("cam4-yetishmayotgan-son", "4\n0 0 0 0", "1"),
    ("cam4-qismlar-yigindisi", "5 3\n1 2 3 4 5\n1 5\n2 3\n4 4", "15\n5\n4"),
    ("cam4-qismlar-yigindisi", "3 1\n-1000000000 -1000000000 -1000000000\n1 3", "-3000000000"),
    ("cam4-juftliklar-soni", "5 6\n1 5 3 3 3", "4"), ("cam4-juftliklar-soni", "4 4\n2 2 2 2", "6"),
    ("cam4-juftliklar-soni", "3 10\n1 2 3", "0"),
    ("cam4-eng-katta-yigindi", "5\n-1 -2 -3 -4 -5", "-1"), ("cam4-eng-katta-yigindi", "9\n-2 1 -3 4 -1 2 1 -5 4", "6"),
    ("cam4-eng-katta-yigindi", "1\n-7", "-7"), ("cam4-eng-katta-yigindi", "3\n5 -10 4", "5"),
])
def test_the_reference_solutions_on_hand_worked_cases(slug, text, expected):
    assert _out(slug, text) == expected + "\n"


LIMITS = {  # slug -> a check that one generated input obeys the statement's limits
    "cam4-sovga-qutilari": lambda a: len(a) == 1 and all(1 <= v <= 10**9 for v in a[0]),
    "cam4-eng-katta-farq": lambda a: a[0][0] == len(a[1]) <= 100 and all(0 <= v <= 1000 for v in a[1]),
    "cam4-juft-orinlar": lambda a: a[0][0] == len(a[1]) <= 100 and all(1 <= v <= 1000 for v in a[1]),
    "cam4-noyob-sonlar": lambda a: a[0][0] == len(a[1]) <= 100 and all(1 <= v <= 10**9 for v in a[1]),
    "cam4-juft-juftliklar": lambda a: a[0][0] == len(a[1]) <= 10**5 and all(abs(v) <= 10**9 for v in a[1]),
    "cam4-kotarilish": lambda a: a[0][0] == len(a[1]) <= 10**5 and all(1 <= v <= 10**9 for v in a[1]),
    "cam4-yetishmayotgan-son": lambda a: a[0][0] == len(a[1]) <= 10**5 and all(0 <= v <= 10**9 for v in a[1]),
    "cam4-qismlar-yigindisi": lambda a: (a[0][0] == len(a[1]) <= 10**5 and a[0][1] == len(a) - 2 <= 10**5
                                         and all(abs(v) <= 10**9 for v in a[1]) and all(1 <= l <= r <= a[0][0] for l, r in a[2:])),
    "cam4-juftliklar-soni": lambda a: (a[0][0] == len(a[1]) <= 10**5 and 1 <= a[0][1] <= 2 * 10**9
                                       and all(1 <= v <= 10**9 for v in a[1])),
    "cam4-eng-katta-yigindi": lambda a: a[0][0] == len(a[1]) <= 2 * 10**5 and all(abs(v) <= 10**9 for v in a[1]),
}


@pytest.mark.parametrize("slug", list(SPECS))
def test_every_generator_gives_enough_distinct_valid_inputs(slug):
    inputs = SPECS[slug]["tests"](random.Random(slug))
    assert len(inputs) >= 20 and len(set(inputs)) == len(inputs)
    for text in inputs:
        rows = [list(map(int, line.split())) for line in text.strip().splitlines()]
        assert LIMITS[slug](rows), (slug, text[:80])
        assert SPECS[slug]["solve"](text).endswith("\n")  # the reference solution answers every one of them
