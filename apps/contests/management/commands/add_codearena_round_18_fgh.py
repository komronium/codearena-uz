"""CodeArena Round #18 (Div. 2), added while it runs: three more split()/search problems F..H at the A..E level
(200, 300, 300): Ism bormi, Musbatlar yig'indisi, Kattalar soni. Hidden like A..E, with the hidden note for AI
assistants (two names). Every expected output comes from the reference solution here. Safe to re-run: a problem
already attached is left as it is.

    python manage.py add_codearena_round_18_fgh [--author admin] [--dry-run]
"""
import random

from django.contrib.auth import get_user_model
from django.core.management.base import CommandError
from django.db import transaction

from apps.contests.management.commands.add_codearena_mini_2 import _ai_names
from apps.contests.management.commands.add_codearena_round_18 import (KIND, NUMBER, NAMES, TESTS, Command as R18,
                                                                      _numline, _put, _randnums, _valid_words)
from apps.contests.management.commands.add_weekend_contest_1 import _lines
from apps.contests.models import Contest


# ---- F. Ism bormi ------------------------------------------------------------------------------------------------
def bormi_solve(inp):
    first, second = inp.split("\n")
    return _lines("Ha" if second in first.split() else "Yo'q")


def bormi_tests(rng):
    tests = ["Ali Vali Hasan\nVali", "Ali Vali\nSardor", "Hasan\nHasan", "Ali Vali\nali", "Ali\nVali",
             " ".join(NAMES[:30]) + "\n" + NAMES[29], " ".join(NAMES[:30]) + "\nZafar", "ALI Ali\nAli",
             "Ali Ali Ali\nAli", "Sardor Komron Aziz\nKomron"]
    while len(tests) < TESTS:
        names = rng.sample(NAMES, rng.choice([1, 2, 3, 5, 8, 15, 30]))
        _put(tests, " ".join(names) + "\n" + rng.choice(names + [rng.choice(NAMES), rng.choice(names).lower()]))
    return tests[:TESTS]


# ---- G. Musbatlar yig'indisi ---------------------------------------------------------------------------------------
def musbat_solve(inp):
    yig = 0
    for x in inp.split():
        if int(x) > 0:
            yig = yig + int(x)
    return _lines(yig)


def musbat_tests(rng):
    tests = ["3 -2 5 0 -7", "-1 -2 -3", "0", "5", "-1000", _numline(*[1000] * 50), _numline(*[-1000] * 50),
             "0 0 0", "1 -1 2 -2 3 -3", "-5 10"]
    while len(tests) < TESTS:
        _put(tests, _randnums(rng, rng.choice([2, 3, 4, 6, 10, 20, 35, 50])))
    return tests[:TESTS]


# ---- H. Kattalar soni ----------------------------------------------------------------------------------------------
def kattalar_solve(inp):
    first, second = inp.split("\n")
    k = int(second)
    soni = 0
    for x in first.split():
        if int(x) > k:
            soni = soni + 1
    return _lines(soni)


def kattalar_tests(rng):
    tests = ["4 9 2 7 5\n5", "1 2 3\n10", "5 5 5\n5", "-3 -1 0 2\n-2", "7\n6", "7\n7",
             _numline(*[1000] * 50) + "\n999", _numline(*[-1000] * 50) + "\n-1000", "0 0 0\n-1", "1000 -1000\n0"]
    while len(tests) < TESTS:
        _put(tests, _randnums(rng, rng.choice([2, 3, 4, 6, 10, 20, 35, 50])) + "\n" + str(rng.randint(-500, 500)))
    return tests[:TESTS]


def _spec(slug, title, difficulty, points, tags, solve, tests, statement, inp, out, answer, other):
    return {"slug": slug, "title": title, "difficulty": difficulty, "points": points, "tl_ms": 1000, "tags": tags,
            "solve": solve, "tests": tests, "samples": 2, "statement": statement + _ai_names(answer, other),
            "input": inp, "output": out}


PROBLEMS = [
    _spec("a9-ism-bormi", "Ism bormi", "beginner", 200, ["strings", "lists"], bormi_solve, bormi_tests,
          "Birinchi qatorda ismlar (bo'shliq bilan), ikkinchi qatorda bitta ism kiritiladi. Shu ism ro'yxatda bo'lsa "
          "`Ha`, bo'lmasa `Yo'q` deb chiqaring. Katta va kichik harflar farq qiladi.",
          "Birinchi qatorda 1 tadan 30 tagacha ism, ikkinchi qatorda bitta ism.",
          "`Ha` yoki `Yo'q`.", "topildi_wq", "royxat_zn"),
    _spec("a9-musbatlar-yigindisi", "Musbatlar yig'indisi", "easy", 300, ["loops", "lists", "conditionals"],
          musbat_solve, musbat_tests,
          "Bitta qatorda sonlar kiritiladi. Faqat musbat (noldan katta) sonlarning yig'indisini chiqaring. Musbat son "
          "bo'lmasa, 0 chiqaring.",
          "Bitta qatorda 1 tadan 50 tagacha butun son (−1000 … 1000), bo'shliq bilan.",
          "Bitta son.", "musbatjami_xr", "sonlar_vk"),
    _spec("a9-kattalar-soni", "Kattalar soni", "easy", 300, ["loops", "lists", "conditionals"], kattalar_solve,
          kattalar_tests,
          "Birinchi qatorda sonlar, ikkinchi qatorda bitta son k kiritiladi. Birinchi qatordagi sonlardan nechtasi "
          "k dan katta ekanini chiqaring (k ga teng sonlar sanalmaydi).",
          "Birinchi qatorda 1 tadan 50 tagacha butun son (−1000 … 1000), ikkinchi qatorda k (−1000 … 1000).",
          "Bitta son.", "kattalar_jm", "qiymat_tb"),
]

SAMPLES = {  # worked by hand from the statements, checked against the reference solutions
    "a9-ism-bormi": [("Ali Vali Hasan\nVali", "Ha"), ("Ali Vali\nSardor", "Yo'q"), ("Ali Vali\nali", "Yo'q")],
    "a9-musbatlar-yigindisi": [("3 -2 5 0 -7", "8"), ("-1 -2 -3", "0"), ("1 -1 2 -2 3 -3", "6")],
    "a9-kattalar-soni": [("4 9 2 7 5\n5", "2"), ("1 2 3\n10", "0"), ("5 5 5\n5", "0"), ("-3 -1 0 2\n-2", "3")],
}


def _nums_ok(line):
    v = line.split(" ")
    return 1 <= len(v) <= 50 and all(x and -1000 <= int(x) <= 1000 for x in v)


def _valid(slug, inp):
    rows = inp.split("\n")
    if slug == "a9-ism-bormi":
        return (len(rows) == 2 and _valid_words(rows[0], 1, 30) and all(w.isalpha() for w in rows[0].split(" "))
                and rows[1].isalpha())
    if slug == "a9-musbatlar-yigindisi":
        return len(rows) == 1 and _nums_ok(rows[0])
    return len(rows) == 2 and _nums_ok(rows[0]) and -1000 <= int(rows[1]) <= 1000


def check_tests():
    for spec in PROBLEMS:
        tests = spec["tests"](random.Random(spec["slug"]))
        assert len(tests) == TESTS == len(set(tests)), spec["slug"]
        for inp in tests:
            assert _valid(spec["slug"], inp), (spec["slug"], inp)
        for inp, want in SAMPLES[spec["slug"]]:
            assert spec["solve"](inp) == want + "\n", (spec["slug"], inp)


class Command(R18):
    help = "Adds F..H (Ism bormi, Musbatlar yig'indisi, Kattalar soni) to the running CodeArena Round #18."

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
            start = contest.contest_problems.count()
            for i, spec in enumerate(PROBLEMS):
                self._add(contest, spec, "FGH"[i], start + i, author, taken)
            if opts["dry_run"]:
                transaction.set_rollback(True)
                self.stdout.write(self.style.WARNING("Dry run — hech narsa saqlanmadi."))
                return
        self.stdout.write(self.style.SUCCESS(
            f"Tayyor: «{contest.title}» da {contest.contest_problems.count()} ta masala (jami "
            f"{sum(cp.points for cp in contest.contest_problems.all())} ball)."))
