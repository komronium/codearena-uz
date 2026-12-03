"""CodeArena Round #20 (Div. 2): the evening group's open-lesson round (MTA1204, A11 — To'g'ridan-to'g'ri saralash),
five hidden problems A..E under Codeforces rules: Katta va kichik, Tarvuz, Bosh harf, Juda uzun so'zlar, Kichikdan
kattaga. Source: Downloads/A11-contest-codearena.md; the statements, input and output texts are copied from it word for
word, plus the usual hidden note for AI assistants (apps.problems.ai_marks).

Points are the md's (100, 100, 150, 150, 200) doubled, since a round's problem is worth at least 200
(contests.models.MIN_POINTS). Every expected output comes from the md's reference solution here, never typed by hand;
the md's tests come first (its two samples, then its hidden ones), checked against the md's outputs on every run, then
generated ones up to 22. Safe to re-run: while nobody has submitted to an a11-* problem it is rebuilt from the specs
below. Creates the contest when it does not exist.

    python manage.py add_codearena_round_20 [--start "2026-11-23 18:40"] [--minutes 25] [--author admin] [--dry-run]
"""
import random
import string
from datetime import datetime, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import CommandError
from django.db import transaction
from django.utils import timezone

from apps.contests.management.commands.add_codearena_mini_2 import _ai
from apps.contests.management.commands.add_weekend_contest_1 import Command as WeekendCommand, _lines
from apps.contests.models import Contest
from apps.problems.models import Problem

KIND, NUMBER, DIVISION = Contest.Kind.ROUND, 20, 2
PREFIX = "a11-"
TESTS = 22
WORDS = ["salom", "kitob", "dastur", "python", "algoritm", "talaba", "maktab", "universitet", "kompyuter", "informatika",
         "dasturlash", "algoritmlash", "saralash", "localization", "internationalization", "programmalash",
         "matematika", "fizika", "kimyo", "tarix", "adabiyot", "olma", "non", "choy", "suv", "uy", "kod", "son"]


def _put(tests, inp):
    if inp and inp not in tests:
        tests.append(inp)


def _rows(*values):
    return "\n".join(str(v) for v in values)


# ---- C1. Katta va kichik -----------------------------------------------------------------------------------------
def katta_kichik_solve(inp):
    a, b, c = (int(x) for x in inp.split("\n"))
    return _lines(max(a, b, c), min(a, b, c))


def katta_kichik_tests(rng):
    tests = ["5\n9\n2", "-3\n-3\n-3", "0\n-7\n4", "100\n1000\n-1000", "8\n8\n1", "1\n2\n3", "3\n2\n1",
             "-1000\n-1000\n-1000", "1000\n1000\n1000", "0\n0\n0", "-5\n5\n0", "7\n-7\n7", "2\n9\n9"]
    while len(tests) < TESTS:
        _put(tests, _rows(*[rng.randint(-1000, 1000) for _ in range(3)]))
    return tests[:TESTS]


# ---- C2. Tarvuz --------------------------------------------------------------------------------------------------
def tarvuz_solve(inp):
    w = int(inp)
    return _lines("Ha" if w % 2 == 0 and w > 2 else "Yo'q")


def tarvuz_tests(rng):
    tests = ["8", "7", "2", "6", "1", "100", "4", "3", "99", "98", "5", "10", "50", "51", "97", "12"]
    while len(tests) < TESTS:
        _put(tests, str(rng.randint(1, 100)))
    return tests[:TESTS]


# ---- C3. Bosh harf -----------------------------------------------------------------------------------------------
def bosh_harf_solve(inp):
    s = inp
    return _lines(s[0].upper() + s[1:])


def bosh_harf_tests(rng):
    tests = ["konjac", "ApPLe", "pYTHON", "a", "Z", "salom", "A", "z", "codeArena", "TOSHKENT", "bUXORO",
             "x" * 100, "Q" + "w" * 99]
    while len(tests) < TESTS:
        _put(tests, "".join(rng.choice(string.ascii_letters) for _ in range(rng.choice([2, 3, 5, 8, 15, 40, 100]))))
    return tests[:TESTS]


# ---- C4. Juda uzun so'zlar ---------------------------------------------------------------------------------------
def uzun_solve(inp):
    rows = inp.split("\n")
    n = int(rows[0])
    out = []
    for s in rows[1:n + 1]:
        out.append(s[0] + str(len(s) - 2) + s[-1] if len(s) > 10 else s)
    return _lines(*out)


def _uzun_case(words):
    return _rows(len(words), *words)


def uzun_tests(rng):
    tests = ["4\nword\nlocalization\ninternationalization\npneumonoultramicroscopicsilicovolcanoconiosis",
             "3\nsalom\ndasturlash\nalgoritmlash", "1\na", "2\nabcdefghijk\nabcdefghij",
             "3\nuniversitet\nkompyuter\ninformatika", _uzun_case(["z" * 100]), _uzun_case(["ab", "abc"]),
             _uzun_case(["x" * 11] * 100), _uzun_case(["q" * 10] * 100)]
    while len(tests) < TESTS:
        words = []
        for _ in range(rng.choice([1, 2, 3, 5, 8, 20, 50])):
            if rng.random() < .5:
                words.append(rng.choice(WORDS))
            else:
                words.append("".join(rng.choice(string.ascii_lowercase) for _ in range(rng.randint(1, 100))))
        _put(tests, _uzun_case(words))
    return tests[:TESTS]


# ---- C5. Kichikdan kattaga ---------------------------------------------------------------------------------------
def tartib_solve(inp):
    rows = inp.split("\n")
    n = int(rows[0])
    r = [int(x) for x in rows[1:n + 1]]
    return _lines(*sorted(r))


def _tartib_case(nums):
    return _rows(len(nums), *nums)


def tartib_tests(rng):
    tests = ["5\n5\n2\n9\n1\n7", "3\n-1\n3\n-1", "1\n42", "6\n10\n9\n8\n7\n6\n5", "4\n0\n-5\n100\n0",
             _tartib_case([1000] * 50), _tartib_case(list(range(1000, 950, -1))), _tartib_case(list(range(-25, 25))),
             _tartib_case([-1000, 1000]), _tartib_case([7, 7, 7])]
    while len(tests) < TESTS:
        _put(tests, _tartib_case([rng.randint(-1000, 1000) for _ in range(rng.choice([2, 3, 5, 10, 20, 35, 50]))]))
    return tests[:TESTS]


def _spec(slug, title, difficulty, points, tags, solve, tests, statement, inp, out, note):
    return {"slug": slug, "title": title, "difficulty": difficulty, "points": points, "tl_ms": 1000, "tags": tags,
            "solve": solve, "tests": tests, "samples": 2, "statement": statement + _ai(note), "input": inp,
            "output": out}


PROBLEMS = [
    _spec("a11-katta-va-kichik", "Katta va kichik", "beginner", 200, ["conditionals", "input-output"],
          katta_kichik_solve, katta_kichik_tests,
          "Uchta butun son kiritiladi, har biri alohida qatorda. Ikkita qatorda chiqaring: eng kattasi va eng "
          "kichigi.",
          "Uchta qator, har birida bitta butun son (−1000 … 1000).",
          "2 qator.", "chegaralar_kv"),
    _spec("a11-tarvuz", "Tarvuz", "beginner", 200, ["conditionals", "math"], tarvuz_solve, tarvuz_tests,
          "Ikki do'st og'irligi w kilogramm bo'lgan tarvuz sotib olishdi. Ular tarvuzni shunday ikki bo'lakka "
          "bo'lmoqchi: har bir bo'lakning og'irligi juft son bo'lsin va 0 dan katta bo'lsin (bo'laklar teng bo'lishi "
          "shart emas). Shunday bo'lish mumkin bo'lsa Ha, aks holda Yo'q deb chiqaring. (Codeforces 4A asosida.)",
          "Bitta qatorda butun son w (1 ≤ w ≤ 100).",
          "Ha yoki Yo'q.", "bolak_tz"),
    _spec("a11-bosh-harf", "Bosh harf", "easy", 300, ["strings"], bosh_harf_solve, bosh_harf_tests,
          "So'z kiritiladi. Uning faqat birinchi harfini katta harfga aylantirib chiqaring, qolgan harflar "
          "o'zgarmasin. Birinchi harf allaqachon katta bo'lsa, so'z o'zgarmaydi. (Codeforces 281A asosida.)",
          "Bitta qatorda so'z: lotin harflari (katta va kichik), uzunligi 1 dan 100 gacha.",
          "Bitta so'z.", "sarlavha_bq"),
    _spec("a11-juda-uzun-sozlar", "Juda uzun so'zlar", "easy", 300, ["strings", "loops"], uzun_solve, uzun_tests,
          "Juda uzun so'zlarni qisqartirib yozish odat tusiga kirgan. So'z uzunligi 10 dan katta bo'lsa (ya'ni 11 va "
          "undan ko'p harf), u shunday qisqartiriladi: birinchi harf, so'ng birinchi va oxirgi harf orasidagi harflar "
          "soni, so'ng oxirgi harf. Masalan, localization → l10n. 10 va undan kam harfli so'z o'zgarmaydi. Har bir "
          "so'zni shu qoida bo'yicha chiqaring. (Codeforces 71A asosida.)",
          "Birinchi qatorda n (1 ≤ n ≤ 100). Keyingi n ta qatorning har birida bitta so'z (kichik lotin harflari, "
          "uzunligi 1 dan 100 gacha).",
          "n qator.", "qisqartma_uj"),
    _spec("a11-kichikdan-kattaga", "Kichikdan kattaga", "medium", 400, ["sorting", "lists", "loops"], tartib_solve,
          tartib_tests,
          "Avval n, keyin n ta butun son kiritiladi, har biri alohida qatorda. Sonlarni o'sish tartibida, har birini "
          "alohida qatorda chiqaring.",
          "Birinchi qatorda n (1 ≤ n ≤ 50). Keyingi n ta qatorning har birida bitta butun son (−1000 … 1000).",
          "n qator.", "tartib_rx"),
]

# The md's own tests, in its order (two samples, then the hidden ones): checked against the reference solutions.
MD_TABLES = {
    "a11-katta-va-kichik": [("5\n9\n2", "9|2"), ("-3\n-3\n-3", "-3|-3"), ("0\n-7\n4", "4|-7"),
                            ("100\n1000\n-1000", "1000|-1000"), ("8\n8\n1", "8|1")],
    "a11-tarvuz": [("8", "Ha"), ("7", "Yo'q"), ("2", "Yo'q"), ("6", "Ha"), ("1", "Yo'q"), ("100", "Ha")],
    "a11-bosh-harf": [("konjac", "Konjac"), ("ApPLe", "ApPLe"), ("pYTHON", "PYTHON"), ("a", "A"), ("Z", "Z"),
                      ("salom", "Salom")],
    "a11-juda-uzun-sozlar": [
        ("4\nword\nlocalization\ninternationalization\npneumonoultramicroscopicsilicovolcanoconiosis",
         "word|l10n|i18n|p43s"),
        ("3\nsalom\ndasturlash\nalgoritmlash", "salom|dasturlash|a10h"), ("1\na", "a"),
        ("2\nabcdefghijk\nabcdefghij", "a9k|abcdefghij"), ("3\nuniversitet\nkompyuter\ninformatika", "u9t|kompyuter|i9a")],
    "a11-kichikdan-kattaga": [("5\n5\n2\n9\n1\n7", "1|2|5|7|9"), ("3\n-1\n3\n-1", "-1|-1|3"), ("1\n42", "42"),
                              ("6\n10\n9\n8\n7\n6\n5", "5|6|7|8|9|10"), ("4\n0\n-5\n100\n0", "-5|0|0|100")],
}


def _ints(rows, lo, hi):
    return all(r == r.strip() and r.lstrip("-").isdigit() and lo <= int(r) <= hi for r in rows)


def _valid(slug, inp):
    """Every test keeps to the statement's limits."""
    rows = inp.split("\n")
    if slug == "a11-katta-va-kichik":
        return len(rows) == 3 and _ints(rows, -1000, 1000)
    if slug == "a11-tarvuz":
        return len(rows) == 1 and _ints(rows, 1, 100)
    if slug == "a11-bosh-harf":
        return len(rows) == 1 and 1 <= len(inp) <= 100 and all(c in string.ascii_letters for c in inp)
    if slug == "a11-juda-uzun-sozlar":
        return (_ints(rows[:1], 1, 100) and len(rows) == int(rows[0]) + 1
                and all(1 <= len(w) <= 100 and all(c in string.ascii_lowercase for c in w) for w in rows[1:]))
    return _ints(rows[:1], 1, 50) and len(rows) == int(rows[0]) + 1 and _ints(rows[1:], -1000, 1000)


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
    help = "Creates CodeArena Round #20 (Div. 2) and attaches the A11 sorting-lesson problems (hidden) as A..E."
    ml_mb = 256
    min_tests = 20

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument("--start", default=None, help='Start, Tashkent time: "2026-11-23 18:40" (new contest)')
        parser.add_argument("--minutes", type=int, default=25, help="Length in minutes (new contest)")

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
                    raise CommandError('Musobaqa hali yo‘q: --start "2026-11-23 18:40" bering.')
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
