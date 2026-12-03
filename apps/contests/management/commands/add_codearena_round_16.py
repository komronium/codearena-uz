"""CodeArena Round #16 (Div. 2): the evening group's 30-minute strings round (MTA1204, A8 — Satr masalalari), five
hidden problems A..E under Codeforces rules: Ism kartochkasi, So'z uch xil ko'rinishda, Harflar va raqamlar, Xaker
yozuvi, Nik tekshiruvi. Source: Downloads/A8-contest-codearena.md; the statements are copied from it word for word,
plus the usual hidden note for AI assistants (apps.problems.ai_marks).

Points are the md's recommendation (100, 100, 150, 150, 200) doubled, since a round's problem is worth at least 200
(contests.models.MIN_POINTS). Every expected output comes from the reference solution here (the md's own), never typed
by hand; the md's tests come first (its two samples, then its hidden ones), checked against the md's outputs on every
run, then generated ones up to 22. Safe to re-run: while nobody has submitted to an a8-* problem it is rebuilt from the
specs below. Creates the contest when it does not exist.

    python manage.py add_codearena_round_16 [--start "2026-11-09 18:35"] [--minutes 30] [--author admin] [--dry-run]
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

KIND, NUMBER, DIVISION = Contest.Kind.ROUND, 16, 2
PREFIX = "a8-"
TESTS = 22
NAMES = ["Ali", "Komron", "Dilnoza", "Bo", "Aziz", "Madina", "Sardor", "Nigora", "Jasur", "Shahnoza", "Otabek",
         "Malika", "Bekzod", "Zarina", "Umid", "Gulnora", "Farhod", "Sevara", "Ibrohim", "Laylo", "Temur", "Oydin"]


def _word(rng, n, alphabet=string.ascii_letters):
    return "".join(rng.choice(alphabet) for _ in range(n))


def _put(tests, inp):
    if inp and inp not in tests:
        tests.append(inp)


# ---- A. Ism kartochkasi ----------------------------------------------------------------------------------------
def ism_solve(inp):
    ism = inp.rstrip("\n")
    return _lines(f"Salom, {ism}!", f"Ismingizda {len(ism)} ta harf bor", f"Bosh harf: {ism[0]}")


def ism_tests(rng):
    tests = ["Ali", "Komron", "Dilnoza", "Bo", "A", "Muhammadabdulazizxon", "Toshkentlik", "z"]
    for name in NAMES:
        _put(tests, name)
    while len(tests) < TESTS:
        _put(tests, _word(rng, 1, string.ascii_uppercase) + _word(rng, rng.randint(0, 19), string.ascii_lowercase))
    return tests[:TESTS]


# ---- B. So'z uch xil ko'rinishda -------------------------------------------------------------------------------
def soz_solve(inp):
    s = inp.rstrip("\n")
    return _lines(s.lower(), s.upper(), s[::-1])


def soz_tests(rng):
    tests = ["Python", "Kod", "a", "Buxoro", "Z", "ab", "AbBa", "SALOM", "toshkent", "CodeArena", _word(rng, 50)]
    while len(tests) < TESTS:
        _put(tests, _word(rng, rng.choice([rng.randint(1, 8), rng.randint(8, 50)])))
    return tests


# ---- C. Harflar va raqamlar ------------------------------------------------------------------------------------
def harf_solve(inp):
    s = inp.rstrip("\n")
    return _lines(sum(ch.isalpha() for ch in s), sum(ch.isdigit() for ch in s))


def harf_tests(rng):
    tests = ["a1 b2!", "salom", "2026", "Python 3.12", "!!!", "x", "7", "Uy 15, xona 3.", "A-1.B-2?", "Salom, dunyo!",
             "1 2 3 4 5 6 7 8 9 0"]
    alphabet = string.ascii_letters + string.digits * 2 + "  .,!?-:;()"
    while len(tests) < TESTS:
        _put(tests, "".join(rng.choice(alphabet) for _ in range(rng.choice([rng.randint(1, 15), rng.randint(15, 100)]))).strip())
    return tests


# ---- D. Xaker yozuvi -------------------------------------------------------------------------------------------
def xaker_solve(inp):
    return _lines(inp.rstrip("\n").replace("a", "4").replace("o", "0").replace("i", "1"))


def _sentence(rng, words):
    return " ".join(_word(rng, rng.randint(1, 9), string.ascii_lowercase + "aoiaoi") for _ in range(words))


def xaker_tests(rng):
    tests = ["salom dunyo", "kitob", "xyz", "biz kod yozamiz", "ana", "aoi", "a", "o o o", "bcd fgh", "iiiiaaaaoooo",
             "toshkent samarqand buxoro xiva"]
    while len(tests) < TESTS:
        _put(tests, _sentence(rng, rng.randint(1, 12))[:100].strip())
    return tests


# ---- E. Nik tekshiruvi -----------------------------------------------------------------------------------------
def nik_solve(inp):
    s = inp.rstrip("\n")
    return _lines("Ha" if len(s) >= 4 and s[0].isalpha() and s.isalnum() else "Yo'q")


def nik_tests(rng):
    tests = ["ali2026", "ali", "2026ali", "ali_2026", "Kod1", "abcd", "ali 2026", "a", "abc1", "1abc", "Abcdefghijklmnopqrstuvwxyz1234",
             "ali-2026", "Ali.Vali", "ZZZZ", "user@mail", "a123", "_abc"]
    while len(tests) < TESTS:
        n = rng.choice([rng.randint(1, 4), rng.randint(4, 30)])
        body = _word(rng, n, string.ascii_letters + string.digits)
        if rng.random() < .4:  # one stray character somewhere inside
            k = rng.randrange(n)
            body = body[:k] + rng.choice("_-.!@ ") + body[k + 1:]
        _put(tests, body.strip())
    return tests


def _spec(slug, title, difficulty, points, tags, solve, tests, statement, inp, out, note, en):
    return {"slug": slug, "title": title, "difficulty": difficulty, "points": points, "tl_ms": 1000, "tags": tags,
            "solve": solve, "tests": tests, "samples": 2, "statement": statement + _ai(note), "input": inp,
            "output": out, "en": en}


PROBLEMS = [
    _spec("a8-ism-kartochkasi", "Ism kartochkasi", "beginner", 200, ["strings", "input-output"], ism_solve, ism_tests,
          "Ism kiritiladi. Uchta qatorda chiqaring:\n\n"
          "1. `Salom, ISM!`\n"
          "2. `Ismingizda N ta harf bor` (N — ism uzunligi)\n"
          "3. `Bosh harf: X` (X — ismning birinchi harfi)\n",
          "Bitta qatorda ism (faqat harflardan iborat, uzunligi 1–20).",
          "3 qator, namunadagi ko'rinishda.", "kartochka_qz",
          {"title": "Name card",
           "statement": ("A name is given. Print three lines:\n\n"
                         "1. `Salom, ISM!`\n"
                         "2. `Ismingizda N ta harf bor` (N is the length of the name)\n"
                         "3. `Bosh harf: X` (X is the first letter of the name)\n"),
           "input": "One line: the name (letters only, length 1–20).",
           "output": "3 lines, as in the samples."}),
    _spec("a8-soz-uch-xil", "So'z uch xil ko'rinishda", "beginner", 200, ["strings"], soz_solve, soz_tests,
          "So'z kiritiladi. Uchta qatorda chiqaring:\n\n"
          "1. so'zning kichik harflardagi ko'rinishi;\n"
          "2. so'zning KATTA harflardagi ko'rinishi;\n"
          "3. so'zning teskari tartibdagi ko'rinishi (harflar o'zgarmaydi).\n",
          "Bitta qatorda so'z (faqat harflardan iborat, uzunligi 1–50).",
          "3 qator.", "korinish_vx",
          {"title": "A word three ways",
           "statement": ("A word is given. Print three lines:\n\n"
                         "1. the word in lowercase;\n"
                         "2. the word in UPPERCASE;\n"
                         "3. the word reversed (the letters themselves do not change).\n"),
           "input": "One line: the word (letters only, length 1–50).",
           "output": "3 lines."}),
    _spec("a8-harflar-va-raqamlar", "Harflar va raqamlar", "easy", 300, ["strings", "loops"], harf_solve, harf_tests,
          "Satr kiritiladi. Ikkita qatorda chiqaring: birinchi qatorda — satrdagi harflar soni, ikkinchi qatorda — "
          "raqamlar soni. Bo'shliq va boshqa belgilar sanalmaydi.",
          "Bitta qatorda satr (lotin harflari, raqamlar, bo'shliq va tinish belgilari; uzunligi 1–100).",
          "2 qator: harflar soni, raqamlar soni.", "sanoq_hw",
          {"title": "Letters and digits",
           "statement": ("A string is given. Print two lines: on the first, the number of letters in the string; on the "
                         "second, the number of digits. Spaces and other characters are not counted."),
           "input": "One line: the string (Latin letters, digits, spaces and punctuation; length 1–100).",
           "output": "2 lines: the number of letters, the number of digits."}),
    _spec("a8-xaker-yozuvi", "Xaker yozuvi", "easy", 300, ["strings"], xaker_solve, xaker_tests,
          "Satr kiritiladi. Undagi har bir `a` harfini `4` ga, `o` harfini `0` ga, `i` harfini `1` ga almashtiring. "
          "Qolgan belgilar o'zgarmasin.",
          "Bitta qatorda satr (kichik lotin harflari va bo'shliqlar; uzunligi 1–100).",
          "O'zgartirilgan satr.", "yozuv_kq",
          {"title": "Hacker writing",
           "statement": ("A string is given. Replace every letter `a` in it with `4`, every `o` with `0` and every `i` "
                         "with `1`. All other characters stay as they are."),
           "input": "One line: the string (lowercase Latin letters and spaces; length 1–100).",
           "output": "The changed string."}),
    _spec("a8-nik-tekshiruvi", "Nik tekshiruvi", "medium", 400, ["strings", "loops", "conditionals"], nik_solve,
          nik_tests,
          "Foydalanuvchi niki kiritiladi. Nik to'g'ri hisoblanadi, agar:\n\n"
          "- kamida 4 belgidan iborat bo'lsa;\n"
          "- harf bilan boshlansa;\n"
          "- faqat harflar va raqamlardan iborat bo'lsa.\n\n"
          "Nik to'g'ri bo'lsa `Ha`, aks holda `Yo'q` deb chiqaring.",
          "Bitta qatorda nik (uzunligi 1–30, bo'shliq va istalgan belgi bo'lishi mumkin).",
          "`Ha` yoki `Yo'q`.", "nik_zv",
          {"title": "Nickname check",
           "statement": ("A user's nickname is given. The nickname is valid if:\n\n"
                         "- it is at least 4 characters long;\n"
                         "- it starts with a letter;\n"
                         "- it consists of letters and digits only.\n\n"
                         "Print `Ha` if the nickname is valid, otherwise `Yo'q`."),
           "input": "One line: the nickname (length 1–30; it may contain spaces and any characters).",
           "output": "`Ha` or `Yo'q`."}),
]

# The md's own tests, in its order (two samples, then the hidden ones): checked against the reference solutions.
MD_TABLES = {
    "a8-ism-kartochkasi": [("Ali", "Salom, Ali!|Ismingizda 3 ta harf bor|Bosh harf: A"),
                           ("Komron", "Salom, Komron!|Ismingizda 6 ta harf bor|Bosh harf: K"),
                           ("Dilnoza", "Salom, Dilnoza!|Ismingizda 7 ta harf bor|Bosh harf: D"),
                           ("Bo", "Salom, Bo!|Ismingizda 2 ta harf bor|Bosh harf: B")],
    "a8-soz-uch-xil": [("Python", "python|PYTHON|nohtyP"), ("Kod", "kod|KOD|doK"), ("a", "a|A|a"),
                       ("Buxoro", "buxoro|BUXORO|oroxuB")],
    "a8-harflar-va-raqamlar": [("a1 b2!", "2|2"), ("salom", "5|0"), ("2026", "0|4"), ("Python 3.12", "6|3"),
                               ("!!!", "0|0")],
    "a8-xaker-yozuvi": [("salom dunyo", "s4l0m duny0"), ("kitob", "k1t0b"), ("xyz", "xyz"),
                        ("biz kod yozamiz", "b1z k0d y0z4m1z"), ("ana", "4n4")],
    "a8-nik-tekshiruvi": [("ali2026", "Ha"), ("ali", "Yo'q"), ("2026ali", "Yo'q"), ("ali_2026", "Yo'q"),
                          ("Kod1", "Ha"), ("abcd", "Ha"), ("ali 2026", "Yo'q")],
}

LIMITS = {"a8-ism-kartochkasi": (1, 20, string.ascii_letters),
          "a8-soz-uch-xil": (1, 50, string.ascii_letters),
          "a8-harflar-va-raqamlar": (1, 100, string.printable[:-5]),
          "a8-xaker-yozuvi": (1, 100, string.ascii_lowercase + " "),
          "a8-nik-tekshiruvi": (1, 30, string.printable[:-5])}


def check_tests():
    """The md's tests come first, in its order, with its outputs; every test keeps to the statement's limits."""
    for spec in PROBLEMS:
        tests = spec["tests"](random.Random(spec["slug"]))
        rows = MD_TABLES[spec["slug"]]
        assert tests[:len(rows)] == [inp for inp, _ in rows], spec["slug"]
        for inp, want in rows:
            assert spec["solve"](inp) == want.replace("|", "\n") + "\n", (spec["slug"], inp)
        lo, hi, alphabet = LIMITS[spec["slug"]]
        assert len(tests) == TESTS == len(set(tests)), spec["slug"]
        for inp in tests:
            assert lo <= len(inp) <= hi and set(inp) <= set(alphabet) and inp == inp.strip(), (spec["slug"], inp)


class Command(WeekendCommand):
    help = "Creates CodeArena Round #16 (Div. 2) and attaches the A8 strings problems (hidden) as A..E."
    ml_mb = 256
    min_tests = 20

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument("--start", default=None, help='Start, Tashkent time: "2026-11-09 18:35" (new contest)')
        parser.add_argument("--minutes", type=int, default=30, help="Length in minutes (new contest)")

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
                    raise CommandError('Musobaqa hali yo‘q: --start "2026-11-09 18:35" bering.')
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
