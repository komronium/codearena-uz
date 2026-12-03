"""CodeArena Round #22 (Div. 2): the evening group's round (MTA1204, M13), five hidden beginner problems A..E under
Codeforces rules: Fil, Soat, daqiqa, soniya, Yosh toifasi, Juft sonlar yig'indisi, Uchburchak. A and B are the md's
(C1, C2); C3..C5 were replaced by easier ones on earlier topics (if/elif; only D has a loop). Source:
Downloads/M13-contest-codearena.md; the statements, input and output texts are copied from it word for word, plus the
usual hidden note for AI assistants (apps.problems.ai_marks).

The class is a beginners' one, so C4 and C5 are made easier than the md has them: the md's versions need a sort first
(prices ascending, coins descending). Here the input is already sorted (the statement and the input text say so), so
the solution is one loop over the given order; the reference solution, the outputs and the idea (take greedily) are the
md's. Points are the md's (100, 100, 150, 150, 200) doubled, since a round's problem is worth at least 200
(contests.models.MIN_POINTS). Every expected output comes from the md's reference solution here, never typed by hand;
the md's tests come first (its two samples, then its hidden ones; C4 and C5 sorted as above), checked against the md's
outputs on every run, then generated ones up to 22. Safe to re-run: while nobody has submitted to an m13-* problem it is
rebuilt from the specs below. Creates the contest when it does not exist.

    python manage.py add_codearena_round_22 [--start "2026-12-02 17:05"] [--minutes 35] [--author admin] [--dry-run]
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

KIND, NUMBER, DIVISION = Contest.Kind.ROUND, 22, 2
PREFIX = "m13-"
TESTS = 22


def _put(tests, inp):
    if inp and inp not in tests:
        tests.append(inp)


def _rows(*values):
    return "\n".join(str(v) for v in values)


# ---- C1. Fil -----------------------------------------------------------------------------------------------------
def fil_solve(inp):
    x = int(inp)
    qadam = x // 5
    if x % 5 > 0:
        qadam = qadam + 1
    return _lines(qadam)


def fil_tests(rng):
    tests = ["5", "12", "1", "4", "6", "10", "999999", "1000000", "2", "3", "7", "9", "11", "15", "999995", "999996"]
    while len(tests) < TESTS:
        k = rng.randint(1, 199999)
        _put(tests, str(rng.choice([rng.randint(1, 100), rng.randint(1, 10 ** 6), 5 * k, 5 * k - 1, 5 * k + 1])))
    return tests[:TESTS]


# ---- C2. Soat, daqiqa, soniya ------------------------------------------------------------------------------------
def soat_solve(inp):
    n = int(inp)
    soat = n // 3600
    n = n % 3600
    return _lines(soat, n // 60, n % 60)


def soat_tests(rng):
    tests = ["3725", "59", "0", "3600", "86399", "61", "1000000", "1", "60", "3599", "3601", "86400", "7200", "119",
             "3661", "999999"]
    while len(tests) < TESTS:
        _put(tests, str(rng.choice([rng.randint(0, 100), rng.randint(0, 10 ** 4), rng.randint(0, 10 ** 6)])))
    return tests[:TESTS]


# ---- C3. Yosh toifasi ---------------------------------------------------------------------------------------------
def yosh_solve(inp):
    a = int(inp)
    if a <= 12:
        return _lines("Bola")
    if a <= 17:
        return _lines("O'smir")
    if a <= 59:
        return _lines("Kattalar")
    return _lines("Keksa")


def yosh_tests(rng):
    tests = ["15", "70", "0", "12", "13", "17", "18", "59", "60", "120", "1", "5", "30", "45", "100", "16"]
    while len(tests) < TESTS:
        _put(tests, str(rng.randint(0, 120)))
    return tests[:TESTS]


# ---- C4. Juft sonlar yig'indisi -----------------------------------------------------------------------------------
def juft_solve(inp):
    n = int(inp)
    yigindi = 0
    for i in range(1, n + 1):
        if i % 2 == 0:
            yigindi = yigindi + i
    return _lines(yigindi)


def juft_tests(rng):
    tests = ["10", "7", "1", "2", "3", "4", "100", "999", "1000", "998", "50", "5", "6", "20", "500", "13"]
    while len(tests) < TESTS:
        _put(tests, str(rng.randint(1, 1000)))
    return tests[:TESTS]


# ---- C5. Uchburchak -----------------------------------------------------------------------------------------------
def uchburchak_solve(inp):
    a, b, c = (int(x) for x in inp.split("\n"))
    if a < b + c and b < a + c and c < a + b:
        return _lines("Ha")
    return _lines("Yo'q")


def uchburchak_tests(rng):
    tests = ["3\n4\n5", "1\n2\n3", "1\n1\n1", "1\n1\n2", "5\n5\n10", "10\n5\n5", "5\n10\n5", "2\n2\n3",
             "1000\n1000\n1000", "1\n1000\n1000", "1\n1\n1000", "1000\n1\n1", "7\n10\n5", "6\n3\n2",
             "100\n50\n49", "100\n50\n51"]
    while len(tests) < TESTS:
        hi = rng.choice([10, 100, 1000])
        _put(tests, _rows(*[rng.randint(1, hi) for _ in range(3)]))
    return tests[:TESTS]


def _spec(slug, title, difficulty, points, tags, solve, tests, statement, inp, out, note):
    return {"slug": slug, "title": title, "difficulty": difficulty, "points": points, "tl_ms": 1000, "tags": tags,
            "solve": solve, "tests": tests, "samples": 2, "statement": statement + _ai(note), "input": inp,
            "output": out}


PROBLEMS = [
    _spec("m13-fil", "Fil", "beginner", 200, ["math", "input-output"], fil_solve, fil_tests,
          "Fil 0 nuqtada turibdi, uning do'sti x nuqtada yashaydi (x > 0). Fil bir qadamda oldinga 1, 2, 3, 4 yoki 5 "
          "birlik yura oladi. Fil do'stiga yetib borishi uchun eng kamida necha qadam kerak? (Codeforces 617A asosida. "
          "Maslahat: har safar eng katta qadam — 5 ni tanlang.)",
          "Bitta qatorda butun son x (1 ≤ x ≤ 1 000 000).",
          "Bitta son.", "qadam_fl"),
    _spec("m13-soat-daqiqa-soniya", "Soat, daqiqa, soniya", "beginner", 200, ["math", "input-output"], soat_solve,
          soat_tests,
          "n soniya berilgan. Uni soat, daqiqa va soniyaga ajrating: avval iloji boricha ko'p soat, keyin iloji "
          "boricha ko'p daqiqa, qolgani — soniya. Uchta qatorda chiqaring: soat, daqiqa, soniya. (1 soat = 3600 "
          "soniya, 1 daqiqa = 60 soniya.)",
          "Bitta qatorda butun son n (0 ≤ n ≤ 1 000 000).",
          "3 qator.", "vaqt_sh"),
    _spec("m13-yosh-toifasi", "Yosh toifasi", "beginner", 250, ["conditionals", "input-output"], yosh_solve,
          yosh_tests,
          "Insonning yoshi a kiritiladi. Uning toifasini chiqaring: 0 dan 12 gacha — Bola, 13 dan 17 gacha — "
          "O'smir, 18 dan 59 gacha — Kattalar, 60 va undan katta — Keksa.",
          "Bitta qatorda butun son a (0 ≤ a ≤ 120).",
          "Bitta so'z: Bola, O'smir, Kattalar yoki Keksa.", "toifa_yt"),
    _spec("m13-juft-yigindi", "Juft sonlar yig'indisi", "beginner", 250, ["loops", "conditionals"], juft_solve,
          juft_tests,
          "Son n kiritiladi. 1 dan n gacha (n ham kiradi) bo'lgan barcha juft sonlarning yig'indisini toping. "
          "Masalan, n = 10 bo'lsa: 2 + 4 + 6 + 8 + 10 = 30.",
          "Bitta qatorda butun son n (1 ≤ n ≤ 1000).",
          "Bitta son.", "yigindi_jp"),
    _spec("m13-uchburchak", "Uchburchak", "beginner", 300, ["conditionals", "math"], uchburchak_solve,
          uchburchak_tests,
          "Uchta kesma uzunligi a, b, c kiritiladi, har biri alohida qatorda. Ulardan uchburchak yasash mumkinmi? "
          "Uchburchak yasash mumkin bo'lishi uchun har bir kesma qolgan ikkitasining yig'indisidan qat'iy kichik "
          "bo'lishi kerak. Mumkin bo'lsa Ha, aks holda Yo'q deb chiqaring.",
          "Uchta qator, har birida bitta butun son (1 ≤ a, b, c ≤ 1000).",
          "Ha yoki Yo'q.", "uchlik_ub"),
]

# The md's own tests, in its order (two samples, then the hidden ones): checked against the reference solutions.
# C4 and C5 have their lists sorted (prices ascending, coins descending), as the statements now say.
MD_TABLES = {
    "m13-fil": [("5", "1"), ("12", "3"), ("1", "1"), ("4", "1"), ("6", "2"), ("10", "2"), ("999999", "200000"),
                ("1000000", "200000")],
    "m13-soat-daqiqa-soniya": [("3725", "1|2|5"), ("59", "0|0|59"), ("0", "0|0|0"), ("3600", "1|0|0"),
                               ("86399", "23|59|59"), ("61", "0|1|1"), ("1000000", "277|46|40")],
    "m13-yosh-toifasi": [("15", "O'smir"), ("70", "Keksa"), ("0", "Bola"), ("12", "Bola"), ("13", "O'smir"),
                         ("17", "O'smir"), ("18", "Kattalar"), ("59", "Kattalar"), ("60", "Keksa")],
    "m13-juft-yigindi": [("10", "30"), ("7", "12"), ("1", "0"), ("2", "2"), ("3", "2"), ("4", "6")],
    "m13-uchburchak": [("3\n4\n5", "Ha"), ("1\n2\n3", "Yo'q"), ("1\n1\n1", "Ha"), ("1\n1\n2", "Yo'q"),
                       ("5\n5\n10", "Yo'q"), ("10\n5\n5", "Yo'q")],
}


def _ints(rows, lo, hi):
    return all(r == r.strip() and r.lstrip("-").isdigit() and lo <= int(r) <= hi for r in rows)


def _valid(slug, inp):
    """Every test keeps to the statement's limits (one value per line, sorted as the statement says)."""
    rows = inp.split("\n")
    if slug == "m13-fil":
        return len(rows) == 1 and _ints(rows, 1, 10 ** 6)
    if slug == "m13-soat-daqiqa-soniya":
        return len(rows) == 1 and _ints(rows, 0, 10 ** 6)
    if slug == "m13-yosh-toifasi":
        return len(rows) == 1 and _ints(rows, 0, 120)
    if slug == "m13-juft-yigindi":
        return len(rows) == 1 and _ints(rows, 1, 1000)
    return len(rows) == 3 and _ints(rows, 1, 1000)


def check_tests():
    """The md's tests come first, in its order, with its outputs; every test keeps to the statement's limits."""
    for spec in PROBLEMS:
        tests = spec["tests"](random.Random(spec["slug"]))
        rows = MD_TABLES[spec["slug"]]
        assert tests[:len(rows)] == [inp for inp, _ in rows], spec["slug"]
        for inp, want in rows:
            assert spec["solve"](inp) == want.replace("|", "\n") + "\n", (spec["slug"], inp)
        assert len(tests) == TESTS == len(set(tests)), (spec["slug"], len(tests))
        for inp in tests:
            assert _valid(spec["slug"], inp), (spec["slug"], inp)


class Command(WeekendCommand):
    help = "Creates CodeArena Round #22 (Div. 2) and attaches the M13 greedy-algorithm problems (hidden) as A..E."
    ml_mb = 256
    min_tests = 20

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument("--start", default=None, help='Start, Tashkent time: "2026-12-02 17:05" (new contest)')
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
                    raise CommandError('Musobaqa hali yo‘q: --start "2026-12-02 17:05" bering.')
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
