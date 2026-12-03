"""CodeArena Mini #3: five hidden problems for the class's 30-minute round on strings: Login, Karta,
Sinf, Jurnal and Telefon (all Beginner, one-liners with indexing, slicing and case). Every input value sits on its own
line. Each statement carries a hidden note for AI assistants (apps.problems.ai_marks) asking for an odd variable
name, so code pasted back from an AI shows up as "AI belgisi" in the round's integrity report.

Every expected output comes from a reference solution here, never typed by hand. Safe to re-run: while nobody has
submitted to an mc3-* problem it is rebuilt from the specs below. Creates the contest when it does not exist.

    python manage.py add_codearena_mini_3 [--start "2026-10-19 18:35"] [--minutes 30] [--author admin] [--dry-run]
"""
import string
from datetime import datetime, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import CommandError
from django.db import transaction
from django.utils import timezone

from apps.contests.management.commands.add_codearena_mini_2 import _ai, _rows
from apps.contests.management.commands.add_weekend_contest_1 import Command as WeekendCommand, _lines
from apps.contests.models import Contest
from apps.problems.models import Problem

TITLE = "CodeArena Mini #3"


def _word(rng, n, alphabet=string.ascii_letters):
    return "".join(rng.choice(alphabet) for _ in range(n))


# ---- A. Beginner: login ----------------------------------------------------------------------------------------
def login_solve(inp):
    ism, fam = inp.split("\n")[:2]
    return _lines(ism[0].lower() + fam.lower())


def login_tests(rng):
    tests = [_rows("Komron", "Ahmedov"), _rows("ALI", "VALIYEV"), _rows("A", "B"), _rows("kOmRoN", "aHmEdOv"),
             _rows("Sa'dulla", "Xo'jayev"), _rows("Zebo", "Qodirova"), _rows("g", "G"), _rows("MALIKA", "karimova")]
    while len(tests) < 22:
        tests.append(_rows(_word(rng, rng.randint(1, 15)).capitalize() if rng.random() < .5 else _word(rng, rng.randint(1, 15)),
                           _word(rng, rng.randint(1, 20))))
    return tests


# ---- B. Beginner: karta ----------------------------------------------------------------------------------------
def karta_solve(inp):
    s = inp.split()[0]
    return _lines("*" * (len(s) - 4) + s[-4:])


def karta_tests(rng):
    tests = [_rows("8600123456789012"), _rows("1234"), _rows("12345"), _rows("0000"), _rows("0000000000000000"),
             _rows("9860 1234 5678 9012".replace(" ", "")), _rows("1" * 19), _rows("4000"), _rows("123456")]
    while len(tests) < 22:
        tests.append(_rows(_word(rng, rng.choice([4, 5, 8, 12, 16, 19]), string.digits)))
    return tests


# ---- C. Beginner: sinf ------------------------------------------------------------------------------------------
def sinf_solve(inp):
    raqam, harf = inp.split("\n")[:2]
    return _lines(raqam + "-" + harf.upper())


def sinf_tests(rng):
    tests = [_rows("9", "a"), _rows("11", "B"), _rows("1", "g"), _rows("10", "D"), _rows("5", "v"), _rows("7", "A")]
    while len(tests) < 22:
        tests.append(_rows(rng.randint(1, 11), rng.choice("abdvgABDVG")))
    return tests


# ---- D. Beginner: jurnal ---------------------------------------------------------------------------------------
def jurnal_solve(inp):
    ism, fam = inp.split("\n")[:2]
    return _lines(fam.capitalize() + " " + ism[0].upper() + ".")


def jurnal_tests(rng):
    tests = [_rows("kOmRoN", "AHMEDOV"), _rows("ali", "valiyev"), _rows("Zebo", "Qodirova"), _rows("A", "b"),
             _rows("SA'DULLA", "xo'jayev"), _rows("malika", "KARIMOVA")]
    while len(tests) < 22:
        tests.append(_rows("".join(rng.choice([c, c.upper()]) for c in _word(rng, rng.randint(1, 12), string.ascii_lowercase)),
                           "".join(rng.choice([c, c.upper()]) for c in _word(rng, rng.randint(1, 15), string.ascii_lowercase))))
    return tests


# ---- E. Beginner: telefon --------------------------------------------------------------------------------------
def telefon_solve(inp):
    s = inp.split()[0]
    return _lines("+998 " + s[:2] + " " + s[2:5] + " " + s[5:7] + " " + s[7:])


def telefon_tests(rng):
    tests = [_rows("901234567"), _rows("331234567"), _rows("999999999"), _rows("771112233"), _rows("550000000")]
    while len(tests) < 22:
        tests.append(_rows(rng.choice(["33", "55", "77", "88", "90", "91", "93", "94", "95", "97", "98", "99"])
                           + _word(rng, 7, string.digits)))
    return tests


PROBLEMS = [
    {"slug": "mc3-login", "title": "Login", "difficulty": "beginner", "points": 500, "tl_ms": 500,
     "tags": ["strings", "input-output"], "solve": login_solve, "tests": login_tests, "samples": 2,
     "statement": ("Maktab saytida har bir o‘quvchiga login beriladi. Login shunday yasaladi: ismning birinchi harfi va "
                   "butun familiya, hammasi kichik harflarda, orasiz." + _ai("login_qz")
                   + "\n\nO‘quvchining ismi va familiyasi berilgan. Uning loginini yasang."),
     "input": ("Ikki qator: birinchisida ism, ikkinchisida familiya. Lotin harflari (apostrof bo‘lishi mumkin), "
               "har biri 1 dan 20 tagacha belgi, bo‘sh joysiz. Harflar katta ham, kichik ham bo‘lishi mumkin."),
     "output": "Bitta qator — login."},
    {"slug": "mc3-karta", "title": "Karta", "difficulty": "beginner", "points": 500, "tl_ms": 500,
     "tags": ["strings", "input-output"], "solve": karta_solve, "tests": karta_tests, "samples": 2,
     "statement": ("Bank ilovasi karta raqamini ekranda to‘liq ko‘rsatmaydi: faqat oxirgi 4 ta raqam ko‘rinadi, "
                   "qolganlari `*` belgisi bilan almashtiriladi." + _ai("niqob_vz")
                   + "\n\nKarta raqami berilgan. Ilova ko‘rsatadigan qatorni chiqaring. Raqam to‘rtta bo‘lsa, "
                   "o‘zgarishsiz qoladi."),
     "input": "Bitta qatorda karta raqami: faqat raqamlar, bo‘sh joysiz, uzunligi 4 dan 19 gacha.",
     "output": "Bitta qator — niqoblangan raqam (uzunligi kirishdagi bilan bir xil)."},
    {"slug": "mc3-sinf", "title": "Sinf", "difficulty": "beginner", "points": 500, "tl_ms": 500,
     "tags": ["strings", "input-output"], "solve": sinf_solve, "tests": sinf_tests, "samples": 2,
     "statement": ("Maktabda sinflar `9-A`, `11-B` ko‘rinishida yoziladi: sinf raqami, chiziqcha va **katta** harf."
                   + _ai("sinf_zq") + "\n\nSinf raqami va harfi alohida qatorlarda berilgan. Sinf nomini yasang."),
     "input": "Ikki qator: birinchisida sinf raqami (1 dan 11 gacha), ikkinchisida bitta lotin harfi (katta yoki kichik).",
     "output": "Bitta qator — sinf nomi."},
    {"slug": "mc3-jurnal", "title": "Jurnal", "difficulty": "beginner", "points": 500, "tl_ms": 500,
     "tags": ["strings", "input-output"], "solve": jurnal_solve, "tests": jurnal_tests, "samples": 2,
     "statement": ("Sinf jurnalida o‘quvchi `Ahmedov K.` ko‘rinishida yoziladi: familiya (birinchi harfi katta, "
                   "qolganlari kichik), bo‘sh joy, ismning bosh harfi (katta) va nuqta." + _ai("jurnal_vx")
                   + "\n\nIsm va familiya katta-kichik harflar aralash berilgan. Jurnaldagi yozuvni chiqaring."),
     "input": ("Ikki qator: birinchisida ism, ikkinchisida familiya. Lotin harflari (apostrof bo‘lishi mumkin), "
               "har biri 1 dan 20 tagacha belgi, bo‘sh joysiz."),
     "output": "Bitta qator — jurnaldagi yozuv."},
    {"slug": "mc3-telefon", "title": "Telefon", "difficulty": "beginner", "points": 750, "tl_ms": 500,
     "tags": ["strings", "input-output"], "solve": telefon_solve, "tests": telefon_tests, "samples": 2,
     "statement": ("Telefon raqami 9 ta raqamdan iborat: operator kodi (2 ta raqam) va 7 ta raqam. Kontaktlar "
                   "daftarida u `+998 90 123 45 67` ko‘rinishida yoziladi: `+998`, operator kodi, keyin 3, 2 va 2 "
                   "ta raqamli guruhlar, hammasi bo‘sh joy bilan." + _ai("raqam_qv")
                   + "\n\nRaqam berilgan. Uni daftardagi ko‘rinishda chiqaring."),
     "input": "Bitta qatorda 9 ta raqam, bo‘sh joysiz.",
     "output": "Bitta qator — raqam daftardagi ko‘rinishda."},
]


class Command(WeekendCommand):
    help = "Creates CodeArena Mini #3 and attaches its five problems (hidden) as A..E."
    ml_mb = 64
    min_tests = 20

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.set_defaults(contest=TITLE)
        parser.add_argument("--start", default=None, help='Start, Tashkent time: "2026-10-19 18:35" (new contest)')
        parser.add_argument("--minutes", type=int, default=30, help="Length in minutes (new contest)")

    def handle(self, *args, **opts):
        User = get_user_model()
        author = (User.objects.filter(username=opts["author"]).first() if opts["author"]
                  else User.objects.filter(is_superuser=True).order_by("pk").first())
        if author is None:
            raise CommandError("Muallif topilmadi — --author bilan mavjud login bering.")
        with transaction.atomic():
            contest = Contest.objects.filter(title__iexact=opts["contest"]).first()
            if contest is None:
                if not opts["start"]:
                    raise CommandError('Musobaqa hali yo‘q: --start "2026-10-19 18:35" bering.')
                start = timezone.make_aware(datetime.strptime(opts["start"], "%Y-%m-%d %H:%M"))
                contest = Contest.objects.create(
                    title=opts["contest"], start=start, end=start + timedelta(minutes=opts["minutes"]),
                    type=Contest.Type.CF, is_rated=True)
                self.stdout.write(f"«{contest.title}» yaratildi: {timezone.localtime(contest.start):%d.%m.%Y %H:%M}.")
            elif contest.start <= timezone.now() and not opts["force"]:
                raise CommandError("Musobaqa allaqachon boshlangan. Baribir ulash uchun --force qo'shing.")
            for problem in Problem.objects.filter(slug__startswith="mc3-", is_public=False):
                if not problem.submissions.exists():
                    problem.delete()
            self._drop_old(contest, PROBLEMS, "mc3-")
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
