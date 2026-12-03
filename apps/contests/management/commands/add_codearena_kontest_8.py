"""CodeArena Kontest 8 (functions and math) as the problems of Round #15: eight hidden problems A..H under Codeforces
rules, in ascending order of difficulty and of points on the usual ladder: 200, 250, 300, 400, 500, 600, 750, 1000
(the easiest is worth 200). Bog' to'sig'i (C) and Gulzor (E) replace the md's Saf and Duradgor va taxtalar, which read unclearly. Source:
Downloads/kontest-8.md. Every statement carries a hidden note for AI assistants (apps.problems.ai_marks), and every
problem gets an English draft (an admin confirms them at /moderation/translations/).

Every expected output comes from the reference solution here (the one in the md, run in Python; Bog' to'sig'i and Gulzor are ours, their few samples were worked out by hand), never typed by hand;
the md's own tests come first (the first two are the samples), then generated ones up to 22. The md's tables are
checked against the solutions on every run. Safe to re-run: while nobody has submitted to a k8-* problem it is rebuilt
from the specs below. It only attaches problems: the contest (--pk, or --contest by title) must exist already.

    python manage.py add_codearena_kontest_8 --pk 29 [--dry-run] [--force] [--author admin]
"""
import math
import random

from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import CommandError
from django.db import transaction
from django.utils import timezone

from apps.contests.management.commands.add_codearena_mini_2 import _ai, _rows
from apps.contests.management.commands.add_weekend_contest_1 import Command as WeekendCommand, _lines
from apps.contests.models import Contest, ContestProblem
from apps.problems.models import Problem
from apps.translations import service
from apps.translations.models import ContentTranslation

LABELS = "ABCDEFGH"
PREFIX = "k8-"
TESTS = 22


def _put(tests, inp):
    """Adds a generated input unless it is there already (the hand-picked ones come first)."""
    if inp not in tests:
        tests.append(inp)


# ---- Taksi ------------------------------------------------------------------------------------------------------
def taksi_solve(inp):
    km = int(inp.split()[0])
    s = 3700 + 1350 * km
    if km >= 10:
        s = s - 2000
    return _lines(s)


def taksi_tests(rng):
    tests = [_rows(1), _rows(2), _rows(9), _rows(10), _rows(11), _rows(20), _rows(100), _rows(3), _rows(1000)]
    while len(tests) < TESTS:
        _put(tests, _rows(rng.choice([rng.randint(1, 9), rng.randint(10, 60), rng.randint(60, 500)])))
    return tests


# ---- Olma qutilari ----------------------------------------------------------------------------------------------
def olma_solve(inp):
    return _lines(math.ceil(int(inp.split()[0]) / 12))


def olma_tests(rng):
    tests = [_rows(24), _rows(25), _rows(5), _rows(100), _rows(12), _rows(1), _rows(13), _rows(11), _rows(1200),
             _rows(1201), _rows(999999)]
    while len(tests) < TESTS:
        _put(tests, _rows(rng.choice([rng.randint(1, 100), rng.randint(100, 5000), 12 * rng.randint(1, 500)])))
    return tests


# ---- Bog' to'sig'i ---------------------------------------------------------------------------------------------
def tosiq_solve(inp):
    return _lines(int(math.sqrt(int(inp.split()[0]))) * 4)


def tosiq_tests(rng):
    tests = [_rows(49), _rows(100), _rows(1), _rows(144), _rows(1000000), _rows(4), _rows(2025), _rows(9), _rows(625),
             _rows(10000), _rows(999 * 999), _rows(16)]
    while len(tests) < TESTS:
        k = rng.choice([rng.randint(2, 30), rng.randint(30, 300), rng.randint(300, 1000)])
        _put(tests, _rows(k * k))
    return tests


# ---- Qisqa yo'l -------------------------------------------------------------------------------------------------
def yol_solve(inp):
    a, b = (int(x) for x in inp.split())
    return _lines(round(math.sqrt(a * a + b * b), 2))


def yol_tests(rng):
    tests = [_rows(3, 4), _rows(6, 8), _rows(5, 12), _rows(1, 1), _rows(10, 20), _rows(50, 120), _rows(1, 2),
             _rows(8, 15), _rows(100, 100), _rows(7, 24), _rows(1, 1000), _rows(1000, 1000)]
    while len(tests) < TESTS:
        _put(tests, _rows(rng.randint(1, 1000), rng.randint(1, 1000)))
    return tests


# ---- Bozor chegirmasi -------------------------------------------------------------------------------------------
def bozor_solve(inp):
    v = [int(x) for x in inp.split()]
    return _lines(sum(x - x * 10 // 100 for x in v[1:v[0] + 1]))


def bozor_tests(rng):
    tests = [_rows(2, 50000, 20000), _rows(3, 12345, 99999, 100000), _rows(1, 7), _rows(4, 10, 5, 15000, 999),
             _rows(1, 250000), _rows(5, 20000, 30000, 40000, 18500, 99), _rows(1, 9), _rows(1, 10), _rows(2, 1, 1)]
    while len(tests) < TESTS:
        n = rng.randint(1, 8)
        _put(tests, _rows(n, *[rng.choice([rng.randint(1, 99), rng.randint(100, 20000), rng.randint(20000, 500000)])
                                for _ in range(n)]))
    return tests


# ---- Qaysi pitsa arzon? -----------------------------------------------------------------------------------------
def _yuza(d):
    r = d / 2
    return math.pi * r * r


def pitsa_solve(inp):
    v = [int(x) for x in inp.split()]
    n1 = v[1] / _yuza(v[0])
    n2 = v[3] / _yuza(v[2])
    if n1 < n2:
        return _lines("Kichik", round(n1, 2))
    return _lines("Katta", round(n2, 2))


def pitsa_tests(rng):
    tests = [_rows(20, 40000, 30, 80000), _rows(25, 40000, 35, 95000), _rows(20, 30000, 30, 70000),
             _rows(30, 90000, 40, 150000), _rows(24, 36000, 32, 60000), _rows(18, 25000, 28, 70000)]
    while len(tests) < TESTS:
        d1 = rng.randint(15, 30)
        d2 = rng.randint(d1 + 1, 45)
        p1 = rng.randrange(20000, 70001, 1000)
        p2 = rng.randrange(40000, 160001, 1000)
        if abs(p1 / _yuza(d1) - p2 / _yuza(d2)) < 1e-6:
            continue  # the statement promises the two prices per cm² are never equal
        _put(tests, _rows(d1, p1, d2, p2))
    return tests


# ---- Bayroqli uylar ---------------------------------------------------------------------------------------------
def _kvadratmi(n):
    ildiz = int(math.sqrt(n))
    return ildiz * ildiz == n


def bayroq_solve(inp):
    a, b = (int(x) for x in inp.split())
    return _lines(sum(1 for i in range(a, b + 1) if _kvadratmi(i)))


def bayroq_tests(rng):
    tests = [_rows(1, 100), _rows(16, 16), _rows(15, 17), _rows(50, 200), _rows(999999, 1000000),
             _rows(1, 1000000), _rows(1, 1), _rows(2, 3), _rows(1000000, 1000000), _rows(17, 24),
             _rows(100, 10000), _rows(999000, 1000000)]
    while len(tests) < TESTS:
        a = rng.randint(1, 10 ** 6)
        b = min(10 ** 6, a + rng.choice([0, 5, 100, 5000, 400000, 10 ** 6]))
        _put(tests, _rows(a, b))
    return tests


# ---- Gulzor to'sig'i --------------------------------------------------------------------------------------------
def gulzor_solve(inp):
    r = int(inp.split()[0])
    return _lines(math.ceil(2 * math.pi * r))


def gulzor_tests(rng):
    tests = [_rows(1), _rows(10), _rows(5), _rows(100), _rows(2), _rows(50), _rows(3), _rows(7), _rows(1000), _rows(999),
             _rows(20), _rows(25)]
    while len(tests) < TESTS:
        _put(tests, _rows(rng.choice([rng.randint(1, 30), rng.randint(30, 300), rng.randint(300, 1000)])))
    return tests


def _spec(slug, title, difficulty, points, tags, solve, tests, statement, inp, out, note, en, tl_ms=500):
    return {"slug": slug, "title": title, "difficulty": difficulty, "points": points, "tl_ms": tl_ms, "tags": tags,
            "solve": solve, "tests": tests, "samples": 2, "statement": statement + _ai(note), "input": inp, "output": out,
            "en": en}


PROBLEMS = [
    _spec("k8-taksi", "Taksi", "beginner", 200, ["conditionals", "arithmetic"], taksi_solve, taksi_tests,
          "Toshkentda taksi narxi shunday: o'tirganda **3700 so'm** olinadi, keyin har bir kilometr uchun **1350 so'm**. "
          "Agar yo'l **10 km yoki undan uzun** bo'lsa, umumiy summadan **2000 so'm chegirma** qilinadi.\n\n"
          "Yo'lovchi necha so'm to'laydi?",
          "Bitta butun son: masofa (km).", "To'lov (butun son).", "tolov_qz",
          {"title": "Taxi",
           "statement": ("In Tashkent a taxi fare works like this: **3700 UZS** is charged for getting in, then **1350 UZS** "
                         "for every kilometre. If the trip is **10 km or longer**, a **2000 UZS discount** is taken off the "
                         "total.\n\nHow many UZS does the passenger pay?"),
           "input": "One integer: the distance (km).", "output": "The fare (an integer)."}),
    _spec("k8-olma", "Olma qutilari", "beginner", 250, ["math", "arithmetic"], olma_solve, olma_tests,
          "Bog'bon Anvar bu yil $n$ ta olma yig'di. U olmalarni qutilarga soladi: **bitta qutiga ko'pi bilan 12 ta** olma "
          "sig'adi. Anvar olmalarni imkon qadar kam qutiga joylamoqchi, oxirgi quti to'lmay qolishi mumkin.\n\n"
          "Nechta quti kerak?",
          "Bitta butun son: $n$.", "Qutilar soni.", "quti_vx",
          {"title": "Apple boxes",
           "statement": ("The gardener Anvar picked $n$ apples this year. He packs them into boxes: **a box holds at most 12** "
                         "apples. Anvar wants to use as few boxes as possible; the last box may be left partly empty.\n\n"
                         "How many boxes are needed?"),
           "input": "One integer: $n$.", "output": "The number of boxes."}),
    _spec("k8-tosiq", "Bog' to'sig'i", "beginner", 300, ["math", "number-basics"], tosiq_solve, tosiq_tests,
          "Bahrom kvadrat shaklidagi yer sotib oldi. Yerning maydoni $S$ kvadrat metr. U yerni to'liq to'siq bilan o'rab "
          "chiqmoqchi.\n\nNecha metr to'siq kerak bo'ladi?\n\n"
          "Maydon doim to'liq kvadrat son ($49$, $100$, $144$ va hokazo), ya'ni kvadratning tomoni butun son. "
          "Javobni butun son qilib chiqaring.",
          "Bitta butun son: $S$ ($1 \\le S \\le 10^6$).", "Bitta butun son: to'siq uzunligi (metr).", "tosiq_hz",
          {"title": "Garden fence",
           "statement": ("Bahrom bought a square plot of land. The area of the plot is $S$ square metres. He wants to fence "
                         "it all the way round.\n\nHow many metres of fence are needed?\n\n"
                         "The area is always a perfect square ($49$, $100$, $144$ and so on), so the side of the square is an "
                         "integer. Print the answer as an integer."),
           "input": "One integer: $S$ ($1 \\le S \\le 10^6$).", "output": "One integer: the length of the fence (metres)."}),
    _spec("k8-yol", "Qisqa yo'l", "easy", 400, ["math", "geometry"], yol_solve, yol_tests,
          "Dilnoza uzunligi $a$ metr, eni $b$ metr bo'lgan to'g'ri to'rtburchak shaklidagi bog'ning bir burchagida "
          "turibdi. U qarama-qarshi burchakka bog'ni **to'g'ri chiziq bo'ylab (diagonal)** kesib o'tdi.\n\n"
          "Dilnoza necha metr yo'l yurdi? Javobni `round(x, 2)` bilan 2 xonagacha yaxlitlab chiqaring (`round` natijasi "
          "qanday chiqsa, shundayligicha: `5.0` ni `5.00` qilish shart emas). To'g'ri burchakli uchburchakda gipotenuza: "
          "$c = \\sqrt{a^2 + b^2}$.",
          "1-qatorda $a$, 2-qatorda $b$ (butun sonlar).", "Diagonal uzunligi (`round` natijasi).", "diagonal_wx",
          {"title": "The short way",
           "statement": ("Dilnoza stands at one corner of a rectangular garden that is $a$ metres long and $b$ metres wide. "
                         "She crossed it to the opposite corner **in a straight line (the diagonal)**.\n\n"
                         "How many metres did Dilnoza walk? Round the answer to 2 digits with `round(x, 2)` and print what "
                         "`round` gives as it is (`5.0` need not be written as `5.00`). In a right triangle the hypotenuse is "
                         "$c = \\sqrt{a^2 + b^2}$."),
           "input": "Line 1: $a$; line 2: $b$ (integers).", "output": "The diagonal's length (the result of `round`)."}),
    _spec("k8-gulzor", "Gulzor", "easy", 500, ["math", "geometry"], gulzor_solve, gulzor_tests,
          "Bog'da radiusi $r$ metr bo'lgan dumaloq gulzor bor. Uning chetiga bir qator qilib uzunligi 1 metr bo'lgan "
          "taxtalar qo'yiladi. Taxtani qirqib bo'lmaydi: oxirgi taxta kerak bo'lganidan uzunroq bo'lsa ham butun qo'yiladi.\n\n"
          "Gulzorni to'liq o'rash uchun nechta taxta kerak? Aylana uzunligi: $2 \\pi r$.",
          "Bitta butun son: $r$ ($1 \\le r \\le 1000$).", "Bitta butun son: taxtalar soni.", "gulzor_mq",
          {"title": "Flower bed",
           "statement": ("In a garden there is a round flower bed with a radius of $r$ metres. Boards 1 metre long are laid "
                         "in one row along its edge. A board cannot be cut: the last board is laid whole even if it is longer "
                         "than needed.\n\nHow many boards are needed to go all the way round the flower bed? The length of "
                         "a circle is $2 \\pi r$."),
           "input": "One integer: $r$ ($1 \\le r \\le 1000$).", "output": "One integer: the number of boards."}),
    _spec("k8-bozor", "Bozor chegirmasi", "easy", 600, ["loops", "arithmetic"], bozor_solve, bozor_tests,
          "Navro'z bozorida Madina $n$ ta mahsulot sotib oldi. Do'kon hamma mahsulotga **10% chegirma** beradi. Chegirma "
          "summasi har bir mahsulot uchun alohida hisoblanadi; kasr chiqsa, kasr qismi tashlab yuboriladi (pastga "
          "yaxlitlanadi), masalan 12345 so'mning 10% i — 1234 so'm.\n\nMadina hammasi bo'lib necha so'm to'laydi?",
          "1-qatorda $n$; keyingi $n$ qatorda mahsulot narxlari (butun sonlar).", "Jami to'lov (butun son).", "chek_kz",
          {"title": "Market discount",
           "statement": ("At the Navruz market Madina bought $n$ items. The shop gives a **10% discount** on every item. The "
                         "discount is calculated for each item separately; a fractional part is dropped (rounded down), for "
                         "example 10% of 12345 UZS is 1234 UZS.\n\nHow many UZS does Madina pay in total?"),
           "input": "Line 1: $n$; the next $n$ lines: the prices of the items (integers).",
           "output": "The total payment (an integer)."}),
    _spec("k8-pitsa", "Qaysi pitsa arzon?", "medium", 750, ["math", "geometry", "conditionals"], pitsa_solve, pitsa_tests,
          "Sardor pitsaxonada ikki pitsadan birini tanlamoqchi: **kichik** va **katta**. Ikkalasi ham dumaloq. Menyuda har "
          "pitsaning **diametri (sm)** va **narxi (so'm)** yozilgan. Sardor hamyonbop bo'lishini xohlaydi: **1 kvadrat sm "
          "uchun narxi kamroq** pitsani oladi.\n\n"
          "Qaysi pitsa arzonroq (kichigi yoki kattasi) va uning 1 kv. sm narxi qancha? Narxni `round(x, 2)` bilan "
          "yaxlitlang (natija qanday chiqsa, shundayligicha: `74.6` ni `74.60` qilish shart emas). Doira yuzi: "
          "$\\pi \\cdot r^2$, bu yerda $r$ — radius (diametrning yarmi). Ikki pitsaning 1 kv. sm narxi hech qachon teng "
          "chiqmaydi; kichik pitsaning diametri har doim kattasinikidan kichik.",
          "4 ta qator, har birida bitta butun son: kichik pitsaning diametri va narxi, keyin katta pitsaning diametri va narxi.",
          "1-qatorda `Kichik` yoki `Katta`; 2-qatorda o'sha pitsaning 1 kv. sm narxi (`round` natijasi).", "pitsa_nz",
          {"title": "Which pizza is cheaper?",
           "statement": ("Sardor wants to choose one of two pizzas at the pizzeria: a **small** one and a **large** one. Both "
                         "are round. The menu gives each pizza's **diameter (cm)** and **price (UZS)**. Sardor wants good "
                         "value: he takes the pizza that costs **less per square cm**.\n\n"
                         "Which pizza is cheaper (the small or the large) and what is its price per sq. cm? Round the price "
                         "with `round(x, 2)` and print what it gives as it is (`74.6` need not be written as `74.60`). The "
                         "area of a circle is $\\pi \\cdot r^2$, where $r$ is the radius (half the diameter). The two prices "
                         "per sq. cm are never equal; the small pizza's diameter is always smaller than the large one's."),
           "input": "4 lines, one integer each: the small pizza's diameter and price, then the large pizza's diameter and price.",
           "output": "Line 1: `Kichik` (small) or `Katta` (large); line 2: that pizza's price per sq. cm (the result of "
                     "`round`)."}),
    _spec("k8-bayroq", "Bayroqli uylar", "medium", 1000, ["math", "loops", "number-basics"], bayroq_solve, bayroq_tests,
          "Mustaqillik ko'chasidagi uylar $a$ dan $b$ gacha raqamlangan ($a$ va $b$ ham kiradi). Bayram kuni **raqami to'liq "
          "kvadrat** bo'lgan uylarga bayroq osiladi: 1, 4, 9, 16, 25 va hokazo.\n\nNechta uyga bayroq osiladi?",
          "1-qatorda $a$, 2-qatorda $b$ ($1 \\le a \\le b \\le 10^6$).", "Bitta son.", "bayroq_vq",
          {"title": "Houses with flags",
           "statement": ("The houses on Independence Street are numbered from $a$ to $b$ (both included). On the holiday, "
                         "a flag is hung on every house whose **number is a perfect square**: 1, 4, 9, 16, 25 and so on.\n\n"
                         "How many houses get a flag?"),
           "input": "Line 1: $a$; line 2: $b$ ($1 \\le a \\le b \\le 10^6$).", "output": "One number."},
          tl_ms=2000),
]

# The md's own tests (inputs as the md prints them, "/" = a new line): every one is checked against the reference solution.
MD_TABLES = {
    "k8-taksi": [("1", "5050"), ("2", "6400"), ("9", "15850"), ("10", "15200"), ("11", "16550"), ("20", "28700")],
    "k8-olma": [("24", "2"), ("25", "3"), ("5", "1"), ("100", "9"), ("12", "1"), ("1", "1")],
    "k8-tosiq": [("49", "28"), ("100", "40"), ("1", "4"), ("144", "48"), ("1000000", "4000"), ("4", "8")],
    "k8-yol": [("3/4", "5.0"), ("6/8", "10.0"), ("5/12", "13.0"), ("1/1", "1.41"), ("10/20", "22.36"), ("50/120", "130.0")],
    "k8-bozor": [("2/50000/20000", "63000"), ("3/12345/99999/100000", "191111"), ("1/7", "7"), ("4/10/5/15000/999", "14414"),
                 ("1/250000", "225000"), ("5/20000/30000/40000/18500/99", "97740")],
    "k8-pitsa": [("20/40000/30/80000", "Katta/113.18"), ("25/40000/35/95000", "Kichik/81.49"),
                 ("20/30000/30/70000", "Kichik/95.49"), ("30/90000/40/150000", "Katta/119.37"),
                 ("24/36000/32/60000", "Katta/74.6"), ("18/25000/28/70000", "Kichik/98.24")],
    "k8-bayroq": [("1/100", "10"), ("16/16", "1"), ("15/17", "1"), ("50/200", "7"), ("999999/1000000", "1"),
                  ("1/1000000", "1000")],
    "k8-gulzor": [("1", "7"), ("10", "63"), ("5", "32"), ("100", "629"), ("2", "13"), ("50", "315")],
}


def check_md_tables():
    """The md's tests against the reference solutions: a typo in either shows up here, not in the contest."""
    by_slug = {spec["slug"]: spec for spec in PROBLEMS}
    for slug, rows in MD_TABLES.items():
        for inp, want in rows:
            got = by_slug[slug]["solve"](inp.replace("/", "\n") + "\n").split()
            assert got == want.replace("/", " ").split(), (slug, inp, got, want)
    for spec in PROBLEMS:  # one value per line, in every test
        for inp in spec["tests"](random.Random(spec["slug"])):
            assert all(len(line.split()) == 1 for line in inp.strip().split("\n")), (spec["slug"], inp)


class Command(WeekendCommand):
    help = "Attaches the Kontest 8 problems (hidden) to Round #15 (--pk) as A..H, with English drafts."
    ml_mb = 64
    min_tests = 20

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.set_defaults(contest="CodeArena Round #15 (Div. 2)")
        parser.add_argument("--pk", type=int, default=None, help="Attach to the contest with this id (titles can repeat)")

    def handle(self, *args, **opts):
        check_md_tables()
        assert [s["points"] for s in PROBLEMS] == sorted(s["points"] for s in PROBLEMS), "points must ascend"
        User = get_user_model()
        author = (User.objects.filter(username=opts["author"]).first() if opts["author"]
                  else User.objects.filter(is_superuser=True).order_by("pk").first())
        if author is None:
            raise CommandError("Muallif topilmadi — --author bilan mavjud login bering.")
        with transaction.atomic():
            contest = (Contest.objects.filter(pk=opts["pk"]).first() if opts["pk"]
                       else Contest.objects.filter(title__iexact=opts["contest"]).order_by("-start").first())
            if contest is None:
                raise CommandError("Musobaqa topilmadi — --pk bilan raqamini bering.")
            if contest.start <= timezone.now() and not opts["force"]:
                raise CommandError("Musobaqa allaqachon boshlangan. Baribir ulash uchun --force qo'shing.")
            for problem in Problem.objects.filter(slug__startswith=PREFIX, is_public=False):
                if not problem.submissions.exists():
                    problem.delete()
            self._drop_old(contest, PROBLEMS, PREFIX)
            # an earlier run may have attached them in another order: park the labels first (they are unique in a contest)
            for i, spec in enumerate(PROBLEMS):
                ContestProblem.objects.filter(contest=contest, problem__slug=spec["slug"]).update(label=f"~{i}")
            taken = set(contest.contest_problems.values_list("label", flat=True))
            for i, spec in enumerate(PROBLEMS):
                self._add(contest, spec, LABELS[i], i, author, taken)
                ContestProblem.objects.filter(contest=contest, problem__slug=spec["slug"]).update(
                    points=spec["points"], label=LABELS[i], order=i)
            if opts["dry_run"]:
                transaction.set_rollback(True)
                self.stdout.write(self.style.WARNING("Dry run — hech narsa saqlanmadi."))
                return
            self._english()
        self.stdout.write(self.style.SUCCESS(
            f"Tayyor: «{contest.title}» da {contest.contest_problems.count()} ta masala (jami "
            f"{sum(cp.points for cp in contest.contest_problems.all())} ball). "
            "Masalalar yashirin; musobaqa tugagach Boshqaruv → Musobaqalar → «Masalalarni ochish»."))

    def _draft(self, row, field, text):
        """An English draft (closed to readers until an admin confirms it); a text that has one already is left alone."""
        ct = ContentType.objects.get_for_model(row)
        if ContentTranslation.objects.filter(content_type=ct, object_id=row.pk, lang="en", field=field).exists():
            return 0
        service.save_draft(row, field, "en", text, by_ai=True)
        return 1

    def _english(self):
        saved = 0
        for spec in PROBLEMS:
            problem = Problem.objects.get(slug=spec["slug"])
            for field, key in (("title", "title"), ("statement_md", "statement"), ("input_md", "input"),
                               ("output_md", "output")):
                saved += self._draft(problem, field, spec["en"][key])
        self.stdout.write(f"English: {saved} ta qoralama saqlandi (Boshqaruv → Tarjimalar'da tasdiqlanadi).")
