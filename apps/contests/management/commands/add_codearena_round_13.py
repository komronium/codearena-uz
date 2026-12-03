"""CodeArena Round #13 (Div. 2): the class's 30-minute round after lecture 7 (strings): Satr haqida, Gap bilan ikki
ish, Unlilar soni, Palindrom and Harf va raqam. Only the lecture's tools are needed: for, in, replace, [::-1], upper,
lower, isdigit, isalpha, len. Each statement carries a hidden note for AI assistants (apps.problems.ai_marks).

Every expected output comes from a reference solution here, never typed by hand. The first tests are the lecture
file's own (its samples first). Safe to re-run: while nobody has submitted to an r13-* problem it is rebuilt from the
specs below. Creates the contest when it does not exist.

    python manage.py add_codearena_round_13 [--start "2026-10-28 17:05"] [--minutes 30] [--author admin] [--dry-run]
"""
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

KIND, NUMBER, DIVISION = Contest.Kind.ROUND, 13, 2


def _word(rng, n, alphabet=string.ascii_lowercase):
    return "".join(rng.choice(alphabet) for _ in range(n))


def _mixed(rng, n):
    return "".join(rng.choice([c, c.upper()]) for c in _word(rng, n))


def _sentence(rng, words, mixed=False):
    return " ".join(_mixed(rng, rng.randint(1, 8)) if mixed else _word(rng, rng.randint(1, 8)) for _ in range(words))


# ---- A. Beginner: satr haqida ----------------------------------------------------------------------------------
def satr_solve(inp):
    s = inp.rstrip("\n")
    return _lines(len(s), s[0], s[-1], s.upper())


def satr_tests(rng):
    tests = ["kitob", "Buxoro", "a", "salom dunyo", "Z", "ab", "CodeArena", "toshkent shahri", "Olma"]
    while len(tests) < 22:
        tests.append(_sentence(rng, rng.randint(1, 3), mixed=True))
    return tests


# ---- B. Beginner: gap bilan ikki ish ----------------------------------------------------------------------------
def gap_solve(inp):
    s = inp.rstrip("\n")
    return _lines(s.upper(), s.replace(" ", "_"))


def gap_tests(rng):
    tests = ["men kod yozaman", "salom", "a b c d", "Python dasturlash tili", "Bugun Chorshanba",
             "biz satrlarni organamiz", "X"]
    while len(tests) < 22:
        tests.append(_sentence(rng, rng.randint(1, 7), mixed=rng.random() < .5))
    return tests


# ---- C. Easy: unlilar soni -------------------------------------------------------------------------------------
def unli_solve(inp):
    return _lines(sum(ch in "aeiou" for ch in inp.rstrip("\n")))


def unli_tests(rng):
    tests = ["buxoro", "python", "xyz", "aeiou", "olma anor", "a", "samarqand va buxoro", "bcd fgh", "eeee uu"]
    while len(tests) < 22:
        tests.append(_sentence(rng, rng.randint(1, 5)))
    return tests


# ---- D. Easy: palindrom (tozalab) ------------------------------------------------------------------------------
def palindrom_solve(inp):
    s = inp.rstrip("\n").lower().replace(" ", "")
    return _lines(s, "Ha" if s == s[::-1] else "Yo'q")


def _noisy(rng, core):
    """`core` with capitals and spaces scattered in it (never at the start or the end)."""
    out = core[0].upper() if rng.random() < .5 else core[0]
    for ch in core[1:]:
        out += rng.choice(["", "", " "]) + (ch.upper() if rng.random() < .3 else ch)
    return out


def palindrom_tests(rng):
    tests = ["A ba", "Ol lo", "olma", "Kazak", "No on", "Salom", "a", "ab", "Aa", "Abba abba", "Ana ona"]
    while len(tests) < 22:
        half = _word(rng, rng.randint(1, 5))
        core = half + rng.choice(["", _word(rng, 1)]) + half[::-1] if rng.random() < .6 else _word(rng, rng.randint(2, 9))
        tests.append(_noisy(rng, core))
    return tests


# ---- E. Easy: harf va raqam ------------------------------------------------------------------------------------
def harf_solve(inp):
    s = inp.rstrip("\n")
    return _lines(sum(ch.isalpha() for ch in s), sum(ch.isdigit() for ch in s))


def harf_tests(rng):
    tests = ["salom123", "Toshkent-2026", "a1 b2 c3", "abc", "2026", "x", "7", "Uy 15, xona 3.", "A-1.B-2",
             "90 123 45 67", "Kod 2 Py 3", "...---"]
    while len(tests) < 22:
        n = rng.randint(1, 20)
        t = "".join(rng.choice(string.ascii_letters + string.digits * 2 + " -.,") for _ in range(n)).strip()
        tests.append(t or _word(rng, 3))
    return tests


PROBLEMS = [
    {"slug": "r13-satr", "title": "Satr haqida", "difficulty": "beginner", "points": 500, "tl_ms": 500,
     "tags": ["strings", "input-output"], "solve": satr_solve, "tests": satr_tests, "samples": 3,
     "statement": ("Satr kiritiladi. To‘rt qatorda chiqaring: satr uzunligi, birinchi belgisi, oxirgi belgisi va "
                   "satrning KATTA harflardagi ko‘rinishi." + _ai("satr_qz")),
     "input": "Bitta satr: lotin harflari va bo‘sh joylar, uzunligi 1 dan 30 gacha. Bo‘sh joy bilan boshlanmaydi va tugamaydi.",
     "output": "To‘rt qator: uzunlik, birinchi belgi, oxirgi belgi, KATTA harflardagi satr."},
    {"slug": "r13-gap", "title": "Gap bilan ikki ish", "difficulty": "beginner", "points": 500, "tl_ms": 500,
     "tags": ["strings", "input-output"], "solve": gap_solve, "tests": gap_tests, "samples": 3,
     "statement": ("Gap kiritiladi. Ikki qatorda chiqaring: gapning KATTA harflardagi ko‘rinishi; bo‘sh joylari `_` "
                   "bilan almashtirilgan gap." + _ai("gap_vz")),
     "input": ("Bitta qatorda gap: lotin harflaridan iborat 1 dan 7 tagacha so‘z, so‘zlar orasida bittadan bo‘sh joy, "
               "boshida va oxirida bo‘sh joy yo‘q."),
     "output": "Ikki qator: KATTA harflardagi gap, `_` bilan yozilgan gap."},
    {"slug": "r13-unli", "title": "Unlilar soni", "difficulty": "easy", "points": 750, "tl_ms": 500,
     "tags": ["strings", "loops"], "solve": unli_solve, "tests": unli_tests, "samples": 3,
     "statement": ("Satrdagi unli harflar sonini toping. Unlilar: `a`, `e`, `i`, `o`, `u`." + _ai("unli_qv")),
     "input": "Bitta satr: kichik lotin harflari va bo‘sh joylar, uzunligi 1 dan 50 gacha.",
     "output": "Bitta son — unlilar soni."},
    {"slug": "r13-palindrom", "title": "Palindrom", "difficulty": "easy", "points": 1000, "tl_ms": 500,
     "tags": ["strings"], "solve": palindrom_solve, "tests": palindrom_tests, "samples": 3,
     "statement": ("Satrni kichik harflarga o‘tkazing va undagi bo‘sh joylarni olib tashlang. "
                   "Tozalangan satrni chiqaring. Keyingi qatorda, agar tozalangan satr palindrom bo‘lsa "
                   "(chapdan ham, o‘ngdan ham bir xil o‘qilsa), `Ha`, aks holda `Yo'q` deb chiqaring." + _ai("toza_xq")),
     "input": ("Bitta satr: lotin harflari va bo‘sh joylar, uzunligi 1 dan 30 gacha. "
               "Bo‘sh joy bilan boshlanmaydi va tugamaydi."),
     "output": "Ikki qator: tozalangan satr, keyin `Ha` yoki `Yo'q`."},
    {"slug": "r13-harf", "title": "Harf va raqam", "difficulty": "easy", "points": 1250, "tl_ms": 500,
     "tags": ["strings", "loops"], "solve": harf_solve, "tests": harf_tests, "samples": 3,
     "statement": ("Satr berilgan. Unda harflar, raqamlar, bo‘sh joylar va boshqa belgilar (`-`, `.`, `,`) bo‘lishi "
                   "mumkin. Satrda nechta harf va nechta raqam borligini toping. Bo‘sh joy va boshqa belgilar harf "
                   "ham, raqam ham emas." + _ai("sanoq_zv")),
     "input": "Bitta satr, uzunligi 1 dan 20 gacha. Bo‘sh joy bilan boshlanmaydi va tugamaydi.",
     "output": "Ikki qator: harflar soni, keyin raqamlar soni."},
]


class Command(WeekendCommand):
    help = "Creates CodeArena Round #13 (Div. 2) and attaches its five problems (hidden) as A..E."
    ml_mb = 64
    min_tests = 20

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument("--start", default=None, help='Start, Tashkent time: "2026-10-28 17:05" (new contest)')
        parser.add_argument("--minutes", type=int, default=30, help="Length in minutes (new contest)")

    def handle(self, *args, **opts):
        User = get_user_model()
        author = (User.objects.filter(username=opts["author"]).first() if opts["author"]
                  else User.objects.filter(is_superuser=True).order_by("pk").first())
        if author is None:
            raise CommandError("Muallif topilmadi — --author bilan mavjud login bering.")
        with transaction.atomic():
            contest = Contest.objects.filter(kind=KIND, number=NUMBER).first()
            if contest is None:
                if not opts["start"]:
                    raise CommandError('Musobaqa hali yo‘q: --start "2026-10-28 17:05" bering.')
                start = timezone.make_aware(datetime.strptime(opts["start"], "%Y-%m-%d %H:%M"))
                contest = Contest.objects.create(
                    kind=KIND, number=NUMBER, division=DIVISION, start=start,
                    end=start + timedelta(minutes=opts["minutes"]), type=Contest.Type.CF, is_rated=True)
                self.stdout.write(f"«{contest.title}» yaratildi: {timezone.localtime(contest.start):%d.%m.%Y %H:%M}.")
            elif contest.start <= timezone.now() and not opts["force"]:
                raise CommandError("Musobaqa allaqachon boshlangan. Baribir ulash uchun --force qo'shing.")
            for problem in Problem.objects.filter(slug__startswith="r13-", is_public=False):
                if not problem.submissions.exists():
                    problem.delete()
            self._drop_old(contest, PROBLEMS, "r13-")
            taken = set(contest.contest_problems.values_list("label", flat=True))
            for i, spec in enumerate(PROBLEMS):
                self._add(contest, spec, "ABCDE"[i], i, author, taken)
            if opts["dry_run"]:
                transaction.set_rollback(True)
                self.stdout.write(self.style.WARNING("Dry run — hech narsa saqlanmadi."))
                return
        self.stdout.write(self.style.SUCCESS(
            f"Tayyor: «{contest.title}» da {contest.contest_problems.count()} ta masala. "
            "Masalalar yashirin; musobaqa tugagach Boshqaruv → Musobaqalar → «Masalalarni ochish»."))
