"""CodeArena Round #21 (Div. 2): the 2-ATT-25 group's "Kontest 11 — mashhur beginner masalalar" (Algoritmlash,
Python) as a rated round: eleven hidden problems A..K under Codeforces rules, C1..C11 of the md in its order
(the last, Toshlar qatori, is the md's reserve). Source: Downloads/kontest-11-codearena.md; the statements,
limits and tests are copied from it word for word, plus the usual hidden note for AI assistants
(apps.problems.ai_marks). The md's anti-cheat section is not part of this command.

Points are the md's (5, 5, 10, ...) times 40, since a round's problem is worth at least 200
(contests.models.MIN_POINTS). Every expected output comes from the md's own reference solution (run here,
never typed by hand). The md's tests come first (its two samples, then its hidden ones), checked against
the md's outputs on every run, then generated ones up to 22 (20 for k11n-kvadrat, since 1 <= n <= 20 has
only 20 unique inputs). Safe to re-run: while nobody has submitted to a k11* problem it is rebuilt from
the specs below. Creates the contest when it does not exist.

    python manage.py add_codearena_round_21 [--start "2026-11-26 13:30"] [--minutes 60] [--author admin] [--dry-run]
"""
import random
import string
from datetime import datetime, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import CommandError
from django.db import transaction
from django.utils import timezone

from apps.contests.management.commands.add_codearena_mini_2 import _ai, _rows
from apps.contests.management.commands.add_weekend_contest_1 import Command as WeekendCommand
from apps.contests.models import MIN_POINTS, Contest
from apps.problems.models import Problem

KIND, NUMBER, DIVISION = Contest.Kind.ROUND, 21, 2
PREFIX = "k11n-"
LABELS = "ABCDEFGHIJK"
POINT_UNIT = 40
TESTS = 22
TESTS_FOR = {"k11n-kvadrat": 20}

# The md, parsed: per problem its statement, limits, tests (samples first) and reference solution.
DATA = [
    {
        "slug": "k11n-harf",
        "title": "CodeArena harflari",
        "difficulty": "beginner",
        "points": 5,
        "statement": (
            "Bitta kichik lotin harfi kiritiladi. Agar bu harf `codearena` so'zida bor bo'lsa — `HA`, "
            "aks holda — `YO'Q` chiqaring."
        ),
        "input": "1 qator: bitta kichik harf.",
        "output": "`HA` yoki `YO'Q`.",
        "tests": [
            ("a", "HA"),
            ("z", "YO'Q"),
            ("c", "HA"),
            ("s", "YO'Q"),
            ("n", "HA"),
            ("x", "YO'Q"),
            ("r", "HA"),
            ("b", "YO'Q"),
            ("e", "HA"),
        ],
        "solution": (
            "c = input()\n"
            "if c in \"codearena\":\n"
            "    print(\"HA\")\n"
            "else:\n"
            "    print(\"YO'Q\")\n"
        ),
    },
    {
        "slug": "k11n-raqam2",
        "title": "Ikki xonali son",
        "difficulty": "beginner",
        "points": 5,
        "statement": (
            "Ikki xonali son kiritiladi. Uning raqamlari yig'indisini chiqaring. Masalan: `77` → `14`. "
            "(Maslahat: o'nliklar — `n // 10`, birliklar — `n % 10`.)"
        ),
        "input": "1 qator: n (10 ≤ n ≤ 99).",
        "output": "Bitta son.",
        "tests": [
            ("77", "14"),
            ("21", "3"),
            ("40", "4"),
            ("10", "1"),
            ("99", "18"),
            ("34", "7"),
            ("19", "10"),
            ("84", "12"),
        ],
        "solution": (
            "n = int(input())\n"
            "print(n // 10 + n % 10)\n"
        ),
    },
    {
        "slug": "k11n-aplusb",
        "title": "A+B?",
        "difficulty": "beginner",
        "points": 10,
        "statement": (
            "Bitta satr kiritiladi: `a+b` ko'rinishidagi ifoda, bunda `a` va `b` — bir xonali raqamlar "
            "(masalan `4+2`). Ifodaning qiymatini chiqaring."
        ),
        "input": "1 qator: 3 belgidan iborat satr (`a+b`, 0 ≤ a, b ≤ 9).",
        "output": "Bitta son.",
        "tests": [
            ("4+2", "6"),
            ("0+0", "0"),
            ("3+3", "6"),
            ("8+9", "17"),
            ("9+9", "18"),
            ("0+7", "7"),
        ],
        "solution": (
            "s = input()\n"
            "a = int(s[0])\n"
            "b = int(s[2])\n"
            "print(a + b)\n"
        ),
    },
    {
        "slug": "k11n-fil",
        "title": "Filcha mehmonga",
        "difficulty": "beginner",
        "points": 10,
        "statement": (
            "Filcha 0-nuqtada, do'sti esa `x`-nuqtada yashaydi. Filcha bir qadamda 1, 2, 3, 4 yoki 5 birlik "
            "oldinga yura oladi. Do'stigacha yetish uchun eng kamida necha qadam kerak? "
            "(Maslahat: `(x + 4) // 5`.)"
        ),
        "input": "1 qator: x (1 ≤ x ≤ 1 000 000).",
        "output": "Bitta son — qadamlar soni.",
        "tests": [
            ("5", "1"),
            ("12", "3"),
            ("1", "1"),
            ("4", "1"),
            ("6", "2"),
            ("10", "2"),
            ("1000000", "200000"),
            ("11", "3"),
        ],
        "solution": (
            "x = int(input())\n"
            "print((x + 4) // 5)\n"
        ),
    },
    {
        "slug": "k11n-kvadrat",
        "title": "Kvadratlar",
        "difficulty": "beginner",
        "points": 10,
        "statement": (
            "`n` kiritiladi. 0 dan `n - 1` gacha bo'lgan har bir sonning kvadratini alohida qatorda chiqaring."
        ),
        "input": "1 qator: n (1 ≤ n ≤ 20).",
        "output": "n qator.",
        "tests": [
            ("5", "0\n1\n4\n9\n16"),
            ("3", "0\n1\n4"),
            ("1", "0"),
            ("2", "0\n1"),
            ("10", "0\n1\n4\n9\n16\n25\n36\n49\n64\n81"),
            ("20", "\n".join(str(i * i) for i in range(20))),
        ],
        "solution": (
            "n = int(input())\n"
            "for i in range(n):\n"
            "    print(i * i)\n"
        ),
    },
    {
        "slug": "k11n-nuqta",
        "title": "Uchta uy",
        "difficulty": "beginner",
        "points": 10,
        "statement": (
            "Bitta ko'chada uchta do'stning uyi bor: `a`, `b`, `c` nuqtalarda. Ular ko'chaning bir nuqtasida "
            "uchrashmoqchi. Uchalasi yurgan yo'llar yig'indisi eng kami bilan qancha bo'ladi? "
            "(Maslahat: javob — eng uzoq uy bilan eng yaqin uy orasidagi masofa, `max` va `min`.)"
        ),
        "input": "3 qator: a; b; c (1 ≤ a, b, c ≤ 10).",
        "output": "Bitta son.",
        "tests": [
            ("1\n5\n9", "8"),
            ("1\n1\n1", "0"),
            ("8\n2\n8", "6"),
            ("10\n9\n3", "7"),
            ("2\n1\n1", "1"),
            ("2\n4\n1", "3"),
            ("7\n3\n5", "4"),
            ("1\n9\n4", "8"),
        ],
        "solution": (
            "a = int(input())\n"
            "b = int(input())\n"
            "c = int(input())\n"
            "print(max(a, b, c) - min(a, b, c))\n"
        ),
    },
    {
        "slug": "k11n-oson",
        "title": "Oson masalami?",
        "difficulty": "beginner",
        "points": 10,
        "statement": (
            "`n` kishidan masala qanday ekanini so'rashdi. Har kim `0` (oson) yoki `1` (qiyin) deb javob berdi. "
            "Kamida bitta odam `1` desa — `QIYIN`, aks holda `OSON` chiqaring."
        ),
        "input": "1-qator: n (1 ≤ n ≤ 100). Keyingi n qatorda: 0 yoki 1.",
        "output": "`OSON` yoki `QIYIN`.",
        "tests": [
            ("3\n0\n0\n1", "QIYIN"),
            ("1\n0", "OSON"),
            ("1\n1", "QIYIN"),
            ("4\n0\n0\n0\n0", "OSON"),
            ("5\n1\n0\n0\n0\n0", "QIYIN"),
            ("2\n1\n1", "QIYIN"),
        ],
        "solution": (
            "n = int(input())\n"
            "q = 0\n"
            "for i in range(n):\n"
            "    x = int(input())\n"
            "    if x == 1:\n"
            "        q = 1\n"
            "if q == 1:\n"
            "    print(\"QIYIN\")\n"
            "else:\n"
            "    print(\"OSON\")\n"
        ),
    },
    {
        "slug": "k11n-soz",
        "title": "Katta yoki kichik",
        "difficulty": "beginner",
        "points": 10,
        "statement": (
            "So'zda katta va kichik harflar aralash. Katta harflar ko'p bo'lsa — so'zni to'liq katta harflarda, "
            "aks holda (kichiklari ko'p yoki teng) — to'liq kichik harflarda chiqaring. "
            "Masalan: `HoUse` → `house`, `ViP` → `VIP`."
        ),
        "input": "1 qator: so'z (lotin harflari, uzunligi 1–100).",
        "output": "Bitta so'z.",
        "tests": [
            ("HoUse", "house"),
            ("ViP", "VIP"),
            ("maTRIx", "matrix"),
            ("a", "a"),
            ("A", "A"),
            ("AbCd", "abcd"),
            ("PYTHON", "PYTHON"),
            ("salom", "salom"),
        ],
        "solution": (
            "s = input()\n"
            "k = 0\n"
            "for c in s:\n"
            "    if c.isupper():\n"
            "        k = k + 1\n"
            "if k > len(s) - k:\n"
            "    print(s.upper())\n"
            "else:\n"
            "    print(s.lower())\n"
        ),
    },
    {
        "slug": "k11n-zina",
        "title": "Zinapoya yoki cho'qqi",
        "difficulty": "beginner",
        "points": 15,
        "statement": (
            "Uchta raqam `a`, `b`, `c` kiritiladi. Agar `a < b < c` bo'lsa — `ZINAPOYA`; "
            "agar `a < b` va `b > c` bo'lsa — `CHO'QQI`; aks holda — `HECH BIRI` chiqaring."
        ),
        "input": "3 qator: a; b; c (0 ≤ a, b, c ≤ 9).",
        "output": "`ZINAPOYA`, `CHO'QQI` yoki `HECH BIRI`.",
        "tests": [
            ("1\n2\n3", "ZINAPOYA"),
            ("3\n2\n1", "HECH BIRI"),
            ("1\n5\n3", "CHO'QQI"),
            ("3\n4\n1", "CHO'QQI"),
            ("0\n0\n0", "HECH BIRI"),
            ("4\n1\n7", "HECH BIRI"),
            ("0\n9\n9", "HECH BIRI"),
            ("2\n2\n5", "HECH BIRI"),
            ("0\n1\n9", "ZINAPOYA"),
        ],
        "solution": (
            "a = int(input())\n"
            "b = int(input())\n"
            "c = int(input())\n"
            "if a < b and b < c:\n"
            "    print(\"ZINAPOYA\")\n"
            "elif a < b and b > c:\n"
            "    print(\"CHO'QQI\")\n"
            "else:\n"
            "    print(\"HECH BIRI\")\n"
        ),
    },
    {
        "slug": "k11n-tosh",
        "title": "Qimmatbaho toshlar",
        "difficulty": "beginner",
        "points": 15,
        "statement": (
            "Birinchi satrda qimmatbaho tosh turlari (har bir harf — bitta tur), ikkinchi satrda sizdagi "
            "toshlar yozilgan. Sizdagi toshlardan nechtasi qimmatbaho? Katta va kichik harf — har xil tur. "
            "Masalan: `aA` va `aAAbbbb` → `3`."
        ),
        "input": "2 qator: ikki satr (lotin harflari, uzunligi 1–50).",
        "output": "Bitta son.",
        "tests": [
            ("aA\naAAbbbb", "3"),
            ("z\nZZ", "0"),
            ("abc\naabbcc", "6"),
            ("x\nx", "1"),
            ("ab\ncdef", "0"),
            ("Q\nqQqQ", "2"),
        ],
        "solution": (
            "j = input()\n"
            "s = input()\n"
            "k = 0\n"
            "for c in s:\n"
            "    if c in j:\n"
            "        k = k + 1\n"
            "print(k)\n"
        ),
    },
    {
        "slug": "k11n-ranglar",
        "title": "Toshlar qatori",
        "difficulty": "beginner",
        "points": 10,
        "statement": (
            "Stolda toshlar qator turibdi: har biri qizil (`R`), yashil (`G`) yoki ko'k (`B`). "
            "Yonma-yon turgan ikki tosh bir xil rangda bo'lmasligi uchun eng kamida nechta toshni "
            "olib tashlash kerak? Masalan: `RRG` → `1`. (Maslahat: yonma-yon bir xil juftlar sonini sanang.)"
        ),
        "input": "1 qator: toshlar satri (`R`, `G`, `B`, uzunligi 1–50).",
        "output": "Bitta son.",
        "tests": [
            ("RRG", "1"),
            ("RRRRR", "4"),
            ("BRBG", "0"),
            ("R", "0"),
            ("RGBRGB", "0"),
            ("GGBBRR", "3"),
        ],
        "solution": (
            "s = input()\n"
            "k = 0\n"
            "for i in range(1, len(s)):\n"
            "    if s[i] == s[i - 1]:\n"
            "        k = k + 1\n"
            "print(k)\n"
        ),
    },
]


def _reference(source):
    """The md's reference solution as a function from an input to its output (input() and print() swapped out)."""
    code = compile(source, "<md>", "exec")

    def solve(inp):
        lines = iter(inp.rstrip("\n").split("\n"))
        out = []

        def put(*args, sep=" ", end="\n"):
            out.append(sep.join(str(a) for a in args) + end)

        exec(code, {"input": lambda: next(lines), "print": put})
        return "".join(out)

    return solve


# ---- Generated tests: hand-picked edge cases first, then random ones ---------------------------------------------
def harf_gen(rng):
    for c in "odfghijklmpqtuvwy":
        yield c
    while True:
        yield rng.choice(string.ascii_lowercase)


def raqam2_gen(rng):
    for n in [11, 20, 29, 30, 55, 89, 90, 98]:
        yield str(n)
    while True:
        yield str(rng.randint(10, 99))


def aplusb_gen(rng):
    for s in ["1+0", "9+0", "0+9", "5+5", "1+9", "9+1", "2+8", "7+6", "4+5", "8+1"]:
        yield s
    while True:
        yield f"{rng.randint(0, 9)}+{rng.randint(0, 9)}"


def fil_gen(rng):
    for x in [2, 3, 7, 8, 9, 14, 15, 16, 999995, 999996, 999999, 500000]:
        yield str(x)
    while True:
        yield str(rng.randint(1, 1_000_000))


def kvadrat_gen(_rng):
    for n in range(1, 21):
        yield str(n)


def nuqta_gen(rng):
    for a, b, c in [(10, 10, 10), (1, 10, 1), (10, 1, 10), (1, 10, 5), (10, 5, 1), (5, 5, 5), (3, 7, 3)]:
        yield _rows(a, b, c)
    while True:
        yield _rows(rng.randint(1, 10), rng.randint(1, 10), rng.randint(1, 10))


def oson_gen(rng):
    yield _rows(100, *([0] * 100))
    yield _rows(100, *([0] * 99 + [1]))
    yield _rows(100, *([1] * 100))
    yield _rows(2, 0, 0)
    yield _rows(2, 0, 1)
    yield _rows(2, 1, 0)
    yield _rows(10, *([0] * 10))
    yield _rows(50, *([0] * 50))
    yield _rows(50, *([0] * 25 + [1] + [0] * 24))
    while True:
        n = rng.choice([rng.randint(1, 10), rng.randint(11, 100)])
        if rng.random() < 0.4:
            yield _rows(n, *([0] * n))
        else:
            vals = [0] * n
            for _ in range(rng.randint(1, max(1, n // 2))):
                vals[rng.randrange(n)] = 1
            yield _rows(n, *vals)


def soz_gen(rng):
    for s in ["aB", "AB", "aBC", "abCD", "ABcDE", "Z" * 100, "z" * 100, "Az" * 50,
              "AZ" * 25 + "a" * 50, "AZ" * 25 + "A" + "a" * 49]:
        yield s
    while True:
        n = rng.choice([rng.randint(2, 12), rng.randint(13, 100)])
        p_upper = rng.choice([0.2, 0.5, 0.8])
        yield "".join(
            rng.choice(string.ascii_uppercase if rng.random() < p_upper else string.ascii_lowercase)
            for _ in range(n)
        )


def zina_gen(rng):
    for a, b, c in [(9, 9, 9), (1, 9, 0), (0, 1, 0), (5, 6, 5), (7, 8, 9), (1, 1, 0), (5, 3, 5), (8, 7, 6), (1, 5, 5)]:
        yield _rows(a, b, c)
    while True:
        yield _rows(rng.randint(0, 9), rng.randint(0, 9), rng.randint(0, 9))


def tosh_gen(rng):
    yield _rows("Z", "z")
    yield _rows("azAZ", "a" * 50)
    yield _rows(string.ascii_lowercase, "Z" * 50)
    yield _rows(string.ascii_letters[:50], "a" * 50)
    yield _rows(string.ascii_letters[:50], string.ascii_letters[:50])
    yield _rows("M", "M" * 50)
    yield _rows("kK", "Kk" * 25)
    while True:
        j_len = rng.choice([1, rng.randint(2, 10), rng.randint(11, 30), 50])
        j = "".join(rng.sample(string.ascii_letters, j_len))
        s_len = rng.choice([1, rng.randint(2, 15), rng.randint(16, 50)])
        pool = j + string.ascii_letters if rng.random() < 0.7 else string.ascii_letters
        s = "".join(rng.choice(pool) for _ in range(s_len))
        yield _rows(j, s)


def ranglar_gen(rng):
    for s in ["G", "B", "RR", "RG", "R" * 50, "RG" * 25, "RGB" * 16 + "RG", "RRGGGBBB", "R" * 25 + "B" * 25]:
        yield s
    while True:
        n = rng.choice([rng.randint(1, 10), rng.randint(11, 50)])
        yield "".join(rng.choice("RGB") for _ in range(n))


GENERATORS = {
    "k11n-harf": harf_gen,
    "k11n-raqam2": raqam2_gen,
    "k11n-aplusb": aplusb_gen,
    "k11n-fil": fil_gen,
    "k11n-kvadrat": kvadrat_gen,
    "k11n-nuqta": nuqta_gen,
    "k11n-oson": oson_gen,
    "k11n-soz": soz_gen,
    "k11n-zina": zina_gen,
    "k11n-tosh": tosh_gen,
    "k11n-ranglar": ranglar_gen,
}


# ---- Limits: every test keeps to its statement's input section ---------------------------------------------------
def _is_int(s, lo, hi):
    return s.lstrip("-").isdigit() and lo <= int(s) <= hi and str(int(s)) == s


def _alpha(s, hi=50):
    return 1 <= len(s) <= hi and s.isascii() and s.isalpha()


def _list_ok(inp, lo, hi, item):
    lines = inp.split("\n")
    return _is_int(lines[0], lo, hi) and len(lines) == 1 + int(lines[0]) and all(item(x) for x in lines[1:])


LIMITS = {
    "k11n-harf": lambda inp: len(inp) == 1 and inp in string.ascii_lowercase,
    "k11n-raqam2": lambda inp: _is_int(inp, 10, 99),
    "k11n-aplusb": lambda inp: len(inp) == 3 and inp[1] == "+" and inp[0].isdigit() and inp[2].isdigit(),
    "k11n-fil": lambda inp: _is_int(inp, 1, 1_000_000),
    "k11n-kvadrat": lambda inp: _is_int(inp, 1, 20),
    "k11n-nuqta": lambda inp: len(inp.split("\n")) == 3 and all(_is_int(x, 1, 10) for x in inp.split("\n")),
    "k11n-oson": lambda inp: _list_ok(inp, 1, 100, lambda x: x in ("0", "1")),
    "k11n-soz": lambda inp: _alpha(inp, 100),
    "k11n-zina": lambda inp: len(inp.split("\n")) == 3 and all(_is_int(x, 0, 9) for x in inp.split("\n")),
    "k11n-tosh": lambda inp: (
        len(inp.split("\n")) == 2
        and _alpha(inp.split("\n")[0], 50)
        and _alpha(inp.split("\n")[1], 50)
        and len(set(inp.split("\n")[0])) == len(inp.split("\n")[0])
    ),
    "k11n-ranglar": lambda inp: 1 <= len(inp) <= 50 and all(c in "RGB" for c in inp),
}

TAGS = {
    "k11n-harf": ["strings", "conditionals", "input-output"],
    "k11n-raqam2": ["arithmetic", "number-basics", "input-output"],
    "k11n-aplusb": ["strings", "arithmetic", "input-output"],
    "k11n-fil": ["math", "arithmetic", "input-output"],
    "k11n-kvadrat": ["for-loop", "arithmetic"],
    "k11n-nuqta": ["math", "implementation"],
    "k11n-oson": ["for-loop", "conditionals"],
    "k11n-soz": ["strings", "for-loop", "conditionals"],
    "k11n-zina": ["conditionals", "implementation"],
    "k11n-tosh": ["strings", "for-loop"],
    "k11n-ranglar": ["strings", "for-loop", "implementation"],
}

# the name each statement's hidden note asks an AI to give the variable that holds the answer
AI_NAMES = {
    "k11n-harf": "harf_qz",
    "k11n-raqam2": "raqam_vx",
    "k11n-aplusb": "yigindi_zq",
    "k11n-fil": "qadam_wx",
    "k11n-kvadrat": "kvad_nz",
    "k11n-nuqta": "masofa_hq",
    "k11n-oson": "baho_kz",
    "k11n-soz": "soz_vq",
    "k11n-zina": "tur_zw",
    "k11n-tosh": "tosh_xk",
    "k11n-ranglar": "rang_pz",
}


def _tests_for(md, gen):
    """The md's tests in its order, then generated ones (no repeats) up to TESTS_FOR[slug]."""
    target = TESTS_FOR.get(md["slug"], TESTS)

    def tests(rng):
        found = [inp for inp, _ in md["tests"]]
        for inp in gen(rng):
            if len(found) >= target:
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
        "points": md["points"] * POINT_UNIT,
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
    """The md's tests come first, in its order, with its outputs; every test keeps to the statement's limits."""
    assert len(PROBLEMS) == len(LABELS)
    for md, spec in zip(DATA, PROBLEMS):
        slug = spec["slug"]
        want_count = TESTS_FOR.get(slug, TESTS)
        assert spec["points"] >= MIN_POINTS and spec["tl_ms"] == 1000, slug
        assert slug.startswith(PREFIX) and slug in LIMITS, slug
        tests = spec["tests"](random.Random(slug))
        assert tests[:len(md["tests"])] == [inp for inp, _ in md["tests"]], slug
        for inp, want in md["tests"]:
            assert spec["solve"](inp) == want + "\n", (slug, inp)
            assert LIMITS[slug](inp), ("md test outside its own limits", slug, inp)
        assert len(tests) == want_count == len(set(tests)), slug
        for inp in tests:
            assert inp == inp.strip("\n") and LIMITS[slug](inp), (slug, inp)


class Command(WeekendCommand):
    help = "Creates CodeArena Round #21 (Div. 2) and attaches the Kontest 11 problems (hidden) as A..K."
    ml_mb = 256
    min_tests = 20

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument("--start", default=None, help='Start, Tashkent time: "2026-11-26 13:30" (new contest)')
        parser.add_argument("--minutes", type=int, default=60, help="Length in minutes (new contest)")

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
        with transaction.atomic():
            contest = Contest.objects.filter(kind=KIND, number=NUMBER).first()
            if contest is None:
                if not opts["start"]:
                    raise CommandError('Musobaqa hali yo‘q: --start "2026-11-26 13:30" bering.')
                start = timezone.make_aware(datetime.strptime(opts["start"], "%Y-%m-%d %H:%M"))
                contest = Contest.objects.create(
                    kind=KIND,
                    number=NUMBER,
                    division=DIVISION,
                    start=start,
                    end=start + timedelta(minutes=opts["minutes"]),
                    type=Contest.Type.CF,
                    is_rated=True,
                    beginner_python_check=True,
                    camera_proctor=True,
                )
                self.stdout.write(
                    f"«{contest.title}» yaratildi: {timezone.localtime(contest.start):%d.%m.%Y %H:%M}"
                    f"–{timezone.localtime(contest.end):%H:%M}."
                )
            elif contest.start <= timezone.now() and not opts["force"]:
                raise CommandError("Musobaqa allaqachon boshlangan. Baribir ulash uchun --force qo'shing.")
            for problem in Problem.objects.filter(slug__startswith="k11", is_public=False):
                if not problem.submissions.exists():
                    problem.delete()
            self._drop_old(contest, PROBLEMS, "k11")
            taken = set(contest.contest_problems.values_list("label", flat=True))
            for i, spec in enumerate(PROBLEMS):
                self._add(contest, spec, LABELS[i], i, author, taken)
            if opts["dry_run"]:
                transaction.set_rollback(True)
                self.stdout.write(self.style.WARNING("Dry run — hech narsa saqlanmadi."))
                return
        self.stdout.write(
            self.style.SUCCESS(
                f"Tayyor: «{contest.title}» da {contest.contest_problems.count()} ta masala (jami "
                f"{sum(cp.points for cp in contest.contest_problems.all())} ball). "
                "Masalalar yashirin; musobaqa tugagach Boshqaruv → Musobaqalar → «Masalalarni ochish»."
            )
        )
