"""CodeArena Round #18 (Div. 2), added while it runs: problem I (500), "Eng katta son va o'rni", on the same
split()/loop topic as A..H with a short, plain statement. Hidden, with the note for AI assistants (two names).

    python manage.py add_codearena_round_18_i [--author admin] [--dry-run]
"""
import random

from django.contrib.auth import get_user_model
from django.core.management.base import CommandError
from django.db import transaction

from apps.contests.management.commands.add_codearena_mini_2 import _ai_names
from apps.contests.management.commands.add_codearena_round_18 import KIND, NUMBER, TESTS, _numline, _put, _randnums
from apps.contests.management.commands.add_codearena_round_18_fgh import Command as FGH
from apps.contests.management.commands.add_weekend_contest_1 import _lines
from apps.contests.models import Contest


def eng_katta_solve(inp):
    r = []
    for x in inp.split():
        r.append(int(x))
    eng = r[0]
    orni = 1
    for i in range(len(r)):
        if r[i] > eng:
            eng = r[i]
            orni = i + 1
    return _lines(eng, orni)


def eng_katta_tests(rng):
    tests = ["3 9 4 9 2", "5", "-4 -1 -7", "8 8 8", "1 2 3 4 5", "5 4 3 2 1", "0 0 0", "-1000 1000",
             _numline(*[1000] * 50), _numline(*[-1000] * 50), _numline(*([0] * 49 + [1])), _numline(*([7] + [0] * 49))]
    while len(tests) < TESTS:
        _put(tests, _randnums(rng, rng.choice([2, 3, 4, 6, 10, 20, 35, 50])))
    return tests[:TESTS]


SPEC = {"slug": "a9-eng-katta-son", "title": "Eng katta son va o'rni", "difficulty": "medium", "points": 500,
        "tl_ms": 1000, "tags": ["loops", "lists", "conditionals"], "solve": eng_katta_solve, "tests": eng_katta_tests,
        "samples": 2,
        "statement": "Bitta qatorda sonlar kiritiladi. Ikkita qatorda chiqaring: eng katta son va u nechanchi o'rinda "
                     "turgani (birinchi son 1-o'rinda). Eng katta son bir necha marta uchrasa, birinchisining o'rnini "
                     "chiqaring." + _ai_names("katta_jm", "tartib_wq"),
        "input": "Bitta qatorda 1 tadan 50 tagacha butun son (−1000 … 1000), bo'shliq bilan.",
        "output": "2 qator: eng katta son; uning o'rni."}

SAMPLES = [("3 9 4 9 2", "9\n2"), ("5", "5\n1"), ("-4 -1 -7", "-1\n2"), ("8 8 8", "8\n1"), ("5 4 3 2 1", "5\n1")]


def check_tests():
    tests = SPEC["tests"](random.Random(SPEC["slug"]))
    assert len(tests) == TESTS == len(set(tests))
    for inp in tests:
        v = inp.split(" ")
        assert "\n" not in inp and 1 <= len(v) <= 50 and all(x and -1000 <= int(x) <= 1000 for x in v), inp
    for inp, want in SAMPLES:
        assert SPEC["solve"](inp) == want + "\n", inp


class Command(FGH):
    help = "Adds I (Eng katta son va o'rni, 500) to the running CodeArena Round #18."

    def handle(self, *args, **opts):
        check_tests()
        User = get_user_model()
        author = (User.objects.filter(username=opts["author"]).first() if opts["author"]
                  else User.objects.filter(is_superuser=True).order_by("pk").first())
        if author is None:
            raise CommandError("Muallif topilmadi — --author bilan mavjud login bering.")
        with transaction.atomic():
            contest = Contest.objects.get(kind=KIND, number=NUMBER)
            taken = set(contest.contest_problems.values_list("label", flat=True))
            self._add(contest, SPEC, "I", contest.contest_problems.count(), author, taken)
            if opts["dry_run"]:
                transaction.set_rollback(True)
                self.stdout.write(self.style.WARNING("Dry run — hech narsa saqlanmadi."))
                return
        self.stdout.write(self.style.SUCCESS(
            f"Tayyor: «{contest.title}» da {contest.contest_problems.count()} ta masala (jami "
            f"{sum(cp.points for cp in contest.contest_problems.all())} ball)."))
