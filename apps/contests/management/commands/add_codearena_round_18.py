"""CodeArena Round #18 (Div. 2): the evening group's 30-minute split()/search round (MTA1204, A9 — split() va qidiruv),
five hidden problems A..E under Codeforces rules: Gap tahlili, Yig'indi va ko'paytma, Ism nechta, Sonlar yig'indisi,
Juft sonlar. Source: Downloads/A9-contest-codearena.md; the statements are copied from it word for word, plus the usual
hidden note for AI assistants (apps.problems.ai_marks).

Points are the md's (100, 100, 150, 150, 200) doubled, since a round's problem is worth at least 200
(contests.models.MIN_POINTS). Every expected output comes from the reference solution here (the md's own), never typed
by hand; the md's tests come first (its two samples, then its hidden ones), checked against the md's outputs on every
run, then generated ones up to 22. Safe to re-run: while nobody has submitted to an a9-* problem it is rebuilt from the
specs below. Creates the contest when it does not exist.

    python manage.py add_codearena_round_18 [--start "2026-11-16 16:30"] [--minutes 35] [--author admin] [--dry-run]
"""
import random
from datetime import datetime, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import CommandError
from django.db import transaction
from django.utils import timezone

from apps.contests.management.commands.add_codearena_mini_2 import _ai
from apps.contests.management.commands.add_weekend_contest_1 import Command as WeekendCommand, _lines
from apps.contests.models import Contest
from apps.problems.models import Problem

KIND, NUMBER, DIVISION = Contest.Kind.ROUND, 18, 2
PREFIX = "a9-"
TESTS = 22
WORDS = ["men", "kod", "yozaman", "salom", "dunyo", "bugun", "havo", "juda", "yaxshi", "kitob", "o'qiyman", "maktab",
         "universitet", "talaba", "dastur", "python", "algoritm", "son", "ro'yxat", "qidiruv", "tez", "sekin", "katta",
         "kichik", "uy", "daraxt", "suv", "non", "choy", "bahor", "yoz", "kuz", "qish", "shahar", "qishloq", "yo'l",
         "do'st", "oila", "ish", "dam"]
NAMES = ["Ali", "Vali", "Hasan", "Sardor", "Komron", "Dilnoza", "Aziz", "Madina", "Jasur", "Nigora", "Otabek",
         "Malika", "Bekzod", "Zarina", "Umid", "Gulnora", "Farhod", "Sevara", "Ibrohim", "Laylo", "Temur", "Oydin",
         "Shahnoza", "Javohir", "Nodira", "Rustam", "Feruza", "Doston", "Sitora", "Akmal", "Dilshod", "Lola"]


def _put(tests, inp):
    if inp and inp not in tests:
        tests.append(inp)


def _numline(*values):
    return " ".join(str(v) for v in values)


def _randnums(rng, n):
    return _numline(*[rng.randint(-1000, 1000) for _ in range(n)])


# ---- C1. Gap tahlili ---------------------------------------------------------------------------------------------
def gap_solve(inp):
    gap = inp.split()
    return _lines(len(gap), gap[0])


def gap_tests(rng):
    tests = ["men kod yozaman", "salom", "bugun havo juda yaxshi", "a b", "x", " ".join(WORDS[:30]),
             " ".join(["ha"] * 30), "bir ikki uch to'rt besh", "men men men", "a b c d e f g h i j"]
    while len(tests) < TESTS:
        _put(tests, " ".join(rng.choice(WORDS) for _ in range(rng.choice([1, 2, 3, 5, 8, 12, 20, 30]))))
    return tests[:TESTS]


# ---- C2. Yig'indi va ko'paytma -----------------------------------------------------------------------------------
def yig_kop_solve(inp):
    x = inp.split()
    a = int(x[0])
    b = int(x[1])
    return _lines(a + b, a * b)


def yig_kop_tests(rng):
    tests = ["7 3", "2 5", "4 4", "-6 2", "0 9", "-1000 -1000", "1000 1000", "-1000 1000", "0 0", "1 -1", "-5 -5",
             "999 -999", "0 -7", "1000 0", "-1 1000", "13 -17"]
    while len(tests) < TESTS:
        _put(tests, _randnums(rng, 2))
    return tests[:TESTS]


# ---- C3. Ism nechta ----------------------------------------------------------------------------------------------
def ism_nechta_solve(inp):
    first, second = inp.split("\n")
    ismlar = first.split()
    ism = second
    return _lines(ismlar.count(ism))


def ism_nechta_tests(rng):
    tests = ["Ali Vali Ali\nAli", "Ali Vali\nSardor", "Hasan\nHasan", "Ali ali Ali ALI\nAli", "Vali Vali Vali\nVali",
             " ".join(["Ali"] * 30) + "\nAli", " ".join(NAMES[:30]) + "\n" + NAMES[29],
             "Ali Vali\nali", "Ali Vali\nALI", "Sardor Ali Sardor Vali Sardor\nSardor", "Ali\nVali",
             " ".join(NAMES[:30]) + "\n" + NAMES[0]]
    while len(tests) < TESTS:
        pool = rng.sample(NAMES, rng.randint(1, 4))
        names = [rng.choice(pool) for _ in range(rng.choice([2, 3, 5, 8, 15, 30]))]
        if rng.random() < .3:  # same name in other letter case: not the same name
            names[rng.randrange(len(names))] = rng.choice(pool).lower()
        _put(tests, " ".join(names) + "\n" + rng.choice(pool + [rng.choice(NAMES)]))
    return tests[:TESTS]


# ---- C4. Sonlar yig'indisi ---------------------------------------------------------------------------------------
def sonlar_yig_solve(inp):
    r = []
    for x in inp.split():
        r.append(int(x))
    yig = 0
    for a in r:
        yig = yig + a
    return _lines(yig)


def sonlar_yig_tests(rng):
    tests = ["4 9 2 7", "5", "10 -3 0", "1 1 1 1 1", "-2 -8", "1000", "-1000", "0", _numline(*[1000] * 50),
             _numline(*[-1000] * 50), _numline(*[0] * 50), "1000 -1000", "-1 1"]
    while len(tests) < TESTS:
        _put(tests, _randnums(rng, rng.choice([2, 3, 4, 6, 10, 20, 35, 50])))
    return tests[:TESTS]


# ---- C5. Juft sonlar ---------------------------------------------------------------------------------------------
def juft_solve(inp):
    r = []
    for x in inp.split():
        r.append(int(x))
    soni = 0
    for a in r:
        if a % 2 == 0:
            soni = soni + 1
    return _lines(soni)


def juft_tests(rng):
    tests = ["3 4 7 8 10", "1 3 5", "2", "0 -4 7", "6 6 6 1", "1", "0", "-1", "-2", _numline(*[2] * 50),
             _numline(*[1] * 50), _numline(*[-1000] * 50), "-3 -2 -1 0 1 2 3", "1000 -1000 999 -999"]
    while len(tests) < TESTS:
        _put(tests, _randnums(rng, rng.choice([2, 3, 4, 6, 10, 20, 35, 50])))
    return tests[:TESTS]


def _spec(slug, title, difficulty, points, tags, solve, tests, statement, inp, out, note):
    return {"slug": slug, "title": title, "difficulty": difficulty, "points": points, "tl_ms": 1000, "tags": tags,
            "solve": solve, "tests": tests, "samples": 2, "statement": statement + _ai(note), "input": inp,
            "output": out}


PROBLEMS = [
    _spec("a9-gap-tahlili", "Gap tahlili", "beginner", 200, ["strings", "input-output"], gap_solve, gap_tests,
          "Gap kiritiladi (so'zlar bitta bo'shliq bilan ajratilgan). Ikkita qatorda chiqaring: so'zlar soni va "
          "birinchi so'z.",
          "Bitta qatorda gap: 1 tadan 30 tagacha so'z.",
          "2 qator.", "gaplar_tq"),
    _spec("a9-yigindi-va-kopaytma", "Yig'indi va ko'paytma", "beginner", 200, ["arithmetic", "input-output"],
          yig_kop_solve, yig_kop_tests,
          "Bitta qatorda ikkita butun son a va b kiritiladi. Ikkita qatorda chiqaring: a + b va a · b.",
          "Bitta qatorda ikkita butun son (−1000 … 1000), bo'shliq bilan.",
          "2 qator.", "ikkilik_mv"),
    _spec("a9-ism-nechta", "Ism nechta", "easy", 300, ["strings", "lists"], ism_nechta_solve, ism_nechta_tests,
          "Birinchi qatorda ismlar (bo'shliq bilan), ikkinchi qatorda bitta ism kiritiladi. Shu ism ro'yxatda necha "
          "marta uchrashini chiqaring. Katta va kichik harflar farq qiladi.",
          "Birinchi qatorda 1 tadan 30 tagacha ism, ikkinchi qatorda bitta ism.",
          "Bitta son.", "uchrash_pj"),
    _spec("a9-sonlar-yigindisi", "Sonlar yig'indisi", "easy", 300, ["loops", "lists"], sonlar_yig_solve,
          sonlar_yig_tests,
          "Bitta qatorda sonlar kiritiladi. Ularning yig'indisini chiqaring.",
          "Bitta qatorda 1 tadan 50 tagacha butun son (−1000 … 1000), bo'shliq bilan.",
          "Bitta son.", "jami_hk"),
    _spec("a9-juft-sonlar", "Juft sonlar", "medium", 400, ["loops", "lists", "conditionals"], juft_solve, juft_tests,
          "Bitta qatorda sonlar kiritiladi. Ulardan nechtasi juft ekanini chiqaring.",
          "Bitta qatorda 1 tadan 50 tagacha butun son (−1000 … 1000), bo'shliq bilan.",
          "Bitta son.", "juftlar_dz"),
]

# The md's own tests, in its order (two samples, then the hidden ones): checked against the reference solutions.
MD_TABLES = {
    "a9-gap-tahlili": [("men kod yozaman", "3|men"), ("salom", "1|salom"), ("bugun havo juda yaxshi", "4|bugun"),
                       ("a b", "2|a")],
    "a9-yigindi-va-kopaytma": [("7 3", "10|21"), ("2 5", "7|10"), ("4 4", "8|16"), ("-6 2", "-4|-12"),
                               ("0 9", "9|0")],
    "a9-ism-nechta": [("Ali Vali Ali\nAli", "2"), ("Ali Vali\nSardor", "0"), ("Hasan\nHasan", "1"),
                      ("Ali ali Ali ALI\nAli", "2"), ("Vali Vali Vali\nVali", "3")],
    "a9-sonlar-yigindisi": [("4 9 2 7", "22"), ("5", "5"), ("10 -3 0", "7"), ("1 1 1 1 1", "5"), ("-2 -8", "-10")],
    "a9-juft-sonlar": [("3 4 7 8 10", "3"), ("1 3 5", "0"), ("2", "1"), ("0 -4 7", "2"), ("6 6 6 1", "3")],
}


def _valid_words(line, lo, hi):
    words = line.split(" ")
    return lo <= len(words) <= hi and all(w and w == w.strip() for w in words)


def _valid(slug, inp):
    """Every test keeps to the statement's limits."""
    if slug == "a9-gap-tahlili":
        return "\n" not in inp and _valid_words(inp, 1, 30)
    if slug == "a9-yigindi-va-kopaytma":
        v = inp.split(" ")
        return "\n" not in inp and len(v) == 2 and all(-1000 <= int(x) <= 1000 for x in v)
    if slug == "a9-ism-nechta":
        rows = inp.split("\n")
        return (len(rows) == 2 and _valid_words(rows[0], 1, 30) and rows[1].isalpha() and rows[1] == rows[1].strip()
                and all(w.isalpha() for w in rows[0].split(" ")))
    v = inp.split(" ")  # a9-sonlar-yigindisi, a9-juft-sonlar
    return "\n" not in inp and 1 <= len(v) <= 50 and all(x and -1000 <= int(x) <= 1000 for x in v)


def check_tests():
    """The md's tests come first, in its order, with its outputs; every test keeps to the statement's limits."""
    for spec in PROBLEMS:
        tests = spec["tests"](random.Random(spec["slug"]))
        rows = MD_TABLES[spec["slug"]]
        assert tests[:len(rows)] == [inp for inp, _ in rows], spec["slug"]
        for inp, want in rows:
            assert spec["solve"](inp) == want.replace("|", "\n") + "\n", (spec["slug"], inp)
        assert len(tests) == TESTS == len(set(tests)), spec["slug"]
        for inp in tests:
            assert _valid(spec["slug"], inp), (spec["slug"], inp)


class Command(WeekendCommand):
    help = "Creates CodeArena Round #18 (Div. 2) and attaches the A9 split()/search problems (hidden) as A..E."
    ml_mb = 256
    min_tests = 20

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument("--start", default=None, help='Start, Tashkent time: "2026-11-16 16:30" (new contest)')
        parser.add_argument("--minutes", type=int, default=35, help="Length in minutes (new contest)")

    def handle(self, *args, **opts):
        check_tests()
        User = get_user_model()
        author = (User.objects.filter(username=opts["author"]).first() if opts["author"]
                  else User.objects.filter(is_superuser=True).order_by("pk").first())
        if author is None:
            raise CommandError("Muallif topilmadi — --author bilan mavjud login bering.")
        with transaction.atomic():
            contest = Contest.objects.filter(kind=KIND, number=NUMBER).first()
            if contest is None:
                if not opts["start"]:
                    raise CommandError('Musobaqa hali yo‘q: --start "2026-11-16 16:30" bering.')
                start = timezone.make_aware(datetime.strptime(opts["start"], "%Y-%m-%d %H:%M"))
                contest = Contest.objects.create(
                    kind=KIND, number=NUMBER, division=DIVISION, start=start,
                    end=start + timedelta(minutes=opts["minutes"]), type=Contest.Type.CF, is_rated=True)
                self.stdout.write(f"«{contest.title}» yaratildi: {timezone.localtime(contest.start):%d.%m.%Y %H:%M}"
                                  f"–{timezone.localtime(contest.end):%H:%M}.")
            elif contest.start <= timezone.now() and not opts["force"]:
                raise CommandError("Musobaqa allaqachon boshlangan. Baribir ulash uchun --force qo'shing.")
            for problem in Problem.objects.filter(slug__startswith=PREFIX, is_public=False):
                if not problem.submissions.exists():
                    problem.delete()
            self._drop_old(contest, PROBLEMS, PREFIX)
            taken = set(contest.contest_problems.values_list("label", flat=True))
            for i, spec in enumerate(PROBLEMS):
                self._add(contest, spec, "ABCDE"[i], i, author, taken)
            if opts["dry_run"]:
                transaction.set_rollback(True)
                self.stdout.write(self.style.WARNING("Dry run — hech narsa saqlanmadi."))
                return
        self.stdout.write(self.style.SUCCESS(
            f"Tayyor: «{contest.title}» da {contest.contest_problems.count()} ta masala (jami "
            f"{sum(cp.points for cp in contest.contest_problems.all())} ball). "
            "Masalalar yashirin; musobaqa tugagach Boshqaruv → Musobaqalar → «Masalalarni ochish»."))
