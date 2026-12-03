"""CodeArena Round #21 (Div. 2), added while it runs: five more famous beginner problems L..P
(Ayiq va katta akasi, Yig'indi bormi?, Anton va Danik, Magnitlar, Askar va bananlar).
Points: 400, 400, 600, 600, 600 (total +2600 -> 7000 with A..K). Hidden like A..K, with the
hidden AI marker and 22 unique tests (2 samples + 20 hidden). Safe to re-run: a problem already
attached to the contest is left untouched.

    python manage.py add_codearena_round_21_lmnop [--author admin] [--dry-run]
"""
import random

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management.base import CommandError
from django.db import transaction

from apps.contests.management.commands.add_codearena_mini_2 import _ai, _rows
from apps.contests.management.commands.add_codearena_round_21 import _is_int, _list_ok, _reference
from apps.contests.management.commands.add_weekend_contest_1 import Command as WeekendCommand
from apps.contests.models import MIN_POINTS, Contest
from apps.integrity.ast_check import untaught_constructs

KIND, NUMBER = Contest.Kind.ROUND, 21
PREFIX = "k11n-"
LABELS = "LMNOP"
START_ORDER = 11
TESTS = 22

DATA = [
    {
        "slug": "k11n-ayiq",
        "title": "Ayiq va katta akasi",
        "difficulty": "beginner",
        "points": 400,
        "statement": (
            "Limakning og'irligi `a`, katta akasi Bobning og'irligi `b` (`a ≤ b`). Har yili Limakning "
            "og'irligi 3 barobar, Bobning og'irligi esa 2 barobar oshadi. Necha yildan keyin Limakning "
            "og'irligi Bobnikidan qat'iy katta bo'ladi? Masalan: `4` va `7` → `2` (1-yilda 12 va 14, 2-yilda 36 va 28)."
        ),
        "input": "2 qator: a; b (1 ≤ a ≤ b ≤ 100).",
        "output": "Bitta son — yillar soni.",
        "tests": [
            ("4\n7", "2"),
            ("4\n9", "3"),
        ],
        "solution": (
            "a = int(input())\n"
            "b = int(input())\n"
            "y = 0\n"
            "while a <= b:\n"
            "    a = a * 3\n"
            "    b = b * 2\n"
            "    y = y + 1\n"
            "print(y)\n"
        ),
    },
    {
        "slug": "k11n-yigindi",
        "title": "Yig'indi bormi?",
        "difficulty": "beginner",
        "points": 400,
        "statement": (
            "Uchta son `a`, `b`, `c` kiritiladi. Ulardan biri qolgan ikkitasining yig'indisiga teng bo'lsa "
            "— `HA`, aks holda — `YO'Q` chiqaring. Masalan: `1`, `4`, `3` → `HA` (`1 + 3 = 4`)."
        ),
        "input": "3 qator: a; b; c (0 ≤ a, b, c ≤ 20).",
        "output": "`HA` yoki `YO'Q`.",
        "tests": [
            ("1\n4\n3", "HA"),
            ("2\n5\n8", "YO'Q"),
        ],
        "solution": (
            "a = int(input())\n"
            "b = int(input())\n"
            "c = int(input())\n"
            "if a + b == c or a + c == b or b + c == a:\n"
            "    print(\"HA\")\n"
            "else:\n"
            "    print(\"YO'Q\")\n"
        ),
    },
    {
        "slug": "k11n-shaxmat",
        "title": "Anton va Danik",
        "difficulty": "beginner",
        "points": 600,
        "statement": (
            "Anton va Danik ketma-ket shaxmat o'ynashdi. Har bir o'yinda g'olib harf bilan yozilgan: "
            "`A` — Anton yutdi, `D` — Danik yutdi. Kim ko'p o'yin yutgan bo'lsa — uning ismini (`Anton` "
            "yoki `Danik`), teng bo'lsa — `Do'stlik` chiqaring."
        ),
        "input": "1 qator: `A` va `D` harflaridan iborat satr (uzunligi 1–100).",
        "output": "`Anton`, `Danik` yoki `Do'stlik`.",
        "tests": [
            ("ADAAAA", "Anton"),
            ("DDDA", "Danik"),
        ],
        "solution": (
            "s = input()\n"
            "a = 0\n"
            "d = 0\n"
            "for c in s:\n"
            "    if c == \"A\":\n"
            "        a = a + 1\n"
            "    else:\n"
            "        d = d + 1\n"
            "if a > d:\n"
            "    print(\"Anton\")\n"
            "elif d > a:\n"
            "    print(\"Danik\")\n"
            "else:\n"
            "    print(\"Do'stlik\")\n"
        ),
    },
    {
        "slug": "k11n-magnit",
        "title": "Magnitlar",
        "difficulty": "beginner",
        "points": 600,
        "statement": (
            "Stolda `n` ta magnit ketma-ket qo'yilgan. Har bir magnit `01` yoki `10` ko'rinishida joylashgan. "
            "Yonma-yon turgan ikki magnit bir xil bo'lsa (`01` dan keyin `01`, yoki `10` dan keyin `10`), "
            "ular bitta guruhda qoladi; har xil bo'lsa, ular bir-birini itarib alohida guruh hosil qiladi. "
            "Jami nechta magnit guruhi hosil bo'ladi? Masalan: `10`, `10`, `10`, `01`, `10`, `10` → `3` guruh."
        ),
        "input": "1-qator: n (1 ≤ n ≤ 100). Keyingi n qatorda: `01` yoki `10`.",
        "output": "Bitta son — guruhlar soni.",
        "tests": [
            ("6\n10\n10\n10\n01\n10\n10", "3"),
            ("4\n01\n01\n10\n10", "2"),
        ],
        "solution": (
            "n = int(input())\n"
            "oldingi = input()\n"
            "guruh = 1\n"
            "for i in range(n - 1):\n"
            "    hozir = input()\n"
            "    if hozir != oldingi:\n"
            "        guruh = guruh + 1\n"
            "    oldingi = hozir\n"
            "print(guruh)\n"
        ),
    },
    {
        "slug": "k11n-banan",
        "title": "Askar va bananlar",
        "difficulty": "beginner",
        "points": 600,
        "statement": (
            "Askar do'kondan `w` ta banan sotib olmoqchi. Birinchi banan `k` so'm, ikkinchisi `2k` so'm, "
            "uchinchisi `3k` so'm, ..., `i`-banan `i × k` so'm turadi. Askarda hozir `n` so'm bor. Barcha "
            "`w` ta bananni olish uchun do'stidan necha so'm qarz olishi kerak? Agar o'zining puli yetsa "
            "— `0` chiqaring. Masalan: `k = 3`, `n = 17`, `w = 4` → jami `3 + 6 + 9 + 12 = 30`, qarz `30 - 17 = 13`."
        ),
        "input": "3 qator: k (1 ≤ k ≤ 1000); n (0 ≤ n ≤ 1 000 000); w (1 ≤ w ≤ 1000).",
        "output": "Bitta son — qarz miqdori (yoki 0).",
        "tests": [
            ("3\n17\n4", "13"),
            ("5\n100\n3", "0"),
        ],
        "solution": (
            "k = int(input())\n"
            "n = int(input())\n"
            "w = int(input())\n"
            "jami = 0\n"
            "for i in range(1, w + 1):\n"
            "    jami = jami + i * k\n"
            "if jami > n:\n"
            "    print(jami - n)\n"
            "else:\n"
            "    print(0)\n"
        ),
    },
]


def ayiq_gen(rng):
    for a, b in [(1, 1), (1, 100), (100, 100), (1, 2), (2, 3), (5, 5), (10, 100), (3, 10), (7, 20), (50, 51)]:
        yield _rows(a, b)
    while True:
        a = rng.randint(1, 100)
        b = rng.randint(a, 100)
        yield _rows(a, b)


def yigindi_gen(rng):
    for a, b, c in [
        (0, 0, 0), (0, 5, 5), (5, 0, 5), (5, 5, 0), (20, 10, 10),
        (10, 20, 10), (10, 10, 20), (9, 9, 9), (1, 2, 4), (20, 20, 20),
    ]:
        yield _rows(a, b, c)
    while True:
        if rng.random() < 0.5:
            x, y = rng.randint(0, 10), rng.randint(0, 10)
            vals = [x, y, x + y]
            rng.shuffle(vals)
            yield _rows(*vals)
        else:
            yield _rows(rng.randint(0, 20), rng.randint(0, 20), rng.randint(0, 20))


def shaxmat_gen(rng):
    for s in [
        "AD", "DA", "A", "D", "A" * 100, "D" * 100, "AD" * 50,
        "A" * 51 + "D" * 49, "D" * 51 + "A" * 49, "AAADDD",
    ]:
        yield s
    while True:
        n = rng.choice([rng.randint(1, 12), rng.randint(13, 100)])
        p = rng.choice([0.3, 0.5, 0.7])
        yield "".join("A" if rng.random() < p else "D" for _ in range(n))


def magnit_gen(rng):
    yield _rows(1, "01")
    yield _rows(1, "10")
    yield _rows(2, "01", "01")
    yield _rows(2, "01", "10")
    yield _rows(100, *(["01"] * 100))
    yield _rows(100, *(["01", "10"] * 50))
    yield _rows(10, *(["10"] * 4 + ["01"] * 3 + ["10"] * 3))
    while True:
        n = rng.choice([rng.randint(2, 12), rng.randint(13, 100)])
        yield _rows(n, *(rng.choice(["01", "10"]) for _ in range(n)))


def banan_gen(rng):
    for k, n, w in [
        (1, 0, 1), (1, 1, 1), (1000, 0, 1000), (1000, 1_000_000, 1000),
        (1, 1_000_000, 1000), (3, 30, 4), (3, 29, 4), (10, 550, 10), (10, 549, 10),
    ]:
        yield _rows(k, n, w)
    while True:
        k = rng.choice([rng.randint(1, 20), rng.randint(21, 1000)])
        w = rng.choice([rng.randint(1, 20), rng.randint(21, 1000)])
        total = k * w * (w + 1) // 2
        if rng.random() < 0.4 and total <= 1_000_000:
            n = rng.randint(total, 1_000_000)
        else:
            n = rng.randint(0, min(1_000_000, max(1, total)))
        yield _rows(k, n, w)


GENERATORS = {
    "k11n-ayiq": ayiq_gen,
    "k11n-yigindi": yigindi_gen,
    "k11n-shaxmat": shaxmat_gen,
    "k11n-magnit": magnit_gen,
    "k11n-banan": banan_gen,
}

LIMITS = {
    "k11n-ayiq": lambda inp: (
        len(inp.split("\n")) == 2
        and _is_int(inp.split("\n")[0], 1, 100)
        and _is_int(inp.split("\n")[1], int(inp.split("\n")[0]), 100)
    ),
    "k11n-yigindi": lambda inp: len(inp.split("\n")) == 3 and all(_is_int(x, 0, 20) for x in inp.split("\n")),
    "k11n-shaxmat": lambda inp: 1 <= len(inp) <= 100 and all(c in "AD" for c in inp),
    "k11n-magnit": lambda inp: _list_ok(inp, 1, 100, lambda x: x in ("01", "10")),
    "k11n-banan": lambda inp: (
        len(inp.split("\n")) == 3
        and _is_int(inp.split("\n")[0], 1, 1000)
        and _is_int(inp.split("\n")[1], 0, 1_000_000)
        and _is_int(inp.split("\n")[2], 1, 1000)
    ),
}

TAGS = {
    "k11n-ayiq": ["while-loop", "arithmetic", "simulation"],
    "k11n-yigindi": ["conditionals", "arithmetic"],
    "k11n-shaxmat": ["strings", "for-loop", "conditionals"],
    "k11n-magnit": ["for-loop", "strings", "implementation"],
    "k11n-banan": ["for-loop", "math", "arithmetic"],
}

AI_NAMES = {
    "k11n-ayiq": "yil_qz",
    "k11n-yigindi": "bor_vx",
    "k11n-shaxmat": "golib_zq",
    "k11n-magnit": "guruh_wx",
    "k11n-banan": "qarz_nz",
}


def _tests_for(md, gen):
    def tests(rng):
        found = [inp for inp, _ in md["tests"]]
        for inp in gen(rng):
            if len(found) >= TESTS:
                break
            if inp not in found:
                found.append(inp)
        return found

    return tests


def _spec(md):
    slug = md["slug"]
    return {
        "slug": slug,
        "title": md["title"],
        "difficulty": md["difficulty"],
        "points": md["points"],
        "tl_ms": 1000,
        "tags": TAGS[slug],
        "solve": _reference(md["solution"]),
        "tests": _tests_for(md, GENERATORS[slug]),
        "samples": 2,
        "statement": md["statement"] + _ai(AI_NAMES[slug]),
        "input": md["input"],
        "output": md["output"],
    }


PROBLEMS = [_spec(md) for md in DATA]


def check_tests():
    assert len(PROBLEMS) == len(LABELS)
    for md, spec in zip(DATA, PROBLEMS):
        slug = spec["slug"]
        assert spec["points"] >= MIN_POINTS and spec["tl_ms"] == 1000, slug
        assert slug.startswith(PREFIX) and slug in LIMITS, slug
        assert untaught_constructs(md["solution"]) == [], (slug, untaught_constructs(md["solution"]))
        tests = spec["tests"](random.Random(slug))
        assert tests[:len(md["tests"])] == [inp for inp, _ in md["tests"]], slug
        for inp, want in md["tests"]:
            assert spec["solve"](inp) == want + "\n", (slug, inp)
            assert LIMITS[slug](inp), slug
        assert len(tests) == TESTS == len(set(tests)), slug
        for inp in tests:
            assert inp == inp.strip("\n") and LIMITS[slug](inp), (slug, inp)


class Command(WeekendCommand):
    help = "Attaches 5 more beginner problems L..P to live CodeArena Round #21 (Div. 2)."
    ml_mb = 256
    min_tests = 20

    def handle(self, *args, **opts):
        check_tests()
        User = get_user_model()
        author = (
            User.objects.filter(username=opts["author"]).first()
            if opts["author"]
            else User.objects.filter(is_superuser=True).order_by("pk").first()
        )
        if author is None:
            raise CommandError("Muallif topilmadi — --author bilan mavjud login bering.")
        contest = Contest.objects.filter(kind=KIND, number=NUMBER).first()
        if contest is None:
            raise CommandError("CodeArena Round #21 topilmadi.")
        with transaction.atomic():
            taken = set(contest.contest_problems.values_list("label", flat=True))
            for i, spec in enumerate(PROBLEMS):
                self._add(contest, spec, LABELS[i], START_ORDER + i, author, taken)
            if opts["dry_run"]:
                transaction.set_rollback(True)
                self.stdout.write(self.style.WARNING("Dry run — hech narsa saqlanmadi."))
                return
        cache.delete(f"contest-standings-{contest.pk}")
        self.stdout.write(
            self.style.SUCCESS(
                f"Tayyor: «{contest.title}» da endi {contest.contest_problems.count()} ta masala "
                f"(jami {sum(cp.points for cp in contest.contest_problems.all())} ball)."
            )
        )
