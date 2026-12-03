"""CodeArena Round #19 (Div. 2): the 2-ATT-25 group's "Kontest 10 — satrlar va ro'yxatlar" (Algoritmlash, Python) as a
rated round: eleven hidden problems A..K under Codeforces rules, C1..C11 of the md in its order (the last, Karusel, is
the md's reserve). Source: Downloads/kontest-10-codearena.md; the statements, limits and tests are copied from it word for
word, plus the usual hidden note for AI assistants (apps.problems.ai_marks). The md's anti-cheat section is not part of
this command.

Points are the md's (5, 5, 10, ...) times 40, since a round's problem is worth at least 200 (contests.models.MIN_POINTS).
Every expected output comes from the md's own reference solution (run here, never typed by hand). The md's tests come
first (its two samples, then its hidden ones), checked against the md's outputs on every run, then generated ones up
to 22. Safe to re-run: while nobody has submitted to a k10-* problem it is rebuilt from the specs below. Creates the
contest when it does not exist.

    python manage.py add_codearena_round_19 [--start "2026-11-19 11:40"] [--minutes 125] [--author admin] [--dry-run]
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

KIND, NUMBER, DIVISION = Contest.Kind.ROUND, 19, 2
PREFIX = "k10-"
LABELS = "ABCDEFGHIJK"
POINT_UNIT = 40
TESTS = 22

# The md, parsed: per problem its statement, limits, tests (samples first) and reference solution.
DATA = [{'slug': 'k10-talaba-guvohnomasi',
  'title': 'Talaba guvohnomasi',
  'difficulty': 'beginner',
  'points': 5,
  'statement': "Universitet talabalarga guvohnoma chop etadi. Familiya, ism va o'qishga kirgan yil kiritiladi. "
               'Bakalavriat 4 yil davom etadi. Talaba ID si — familiya va ismning bosh harflari (katta) va kirgan '
               "yil, orasida bo'shliqsiz. Guvohnoma ma'lumotlarini 3 qatorda chiqaring.",
  'input': '3 qator: familiya; ism; kirgan yil (2000–2030). Familiya va ism lotin harflarida.',
  'output': '3 qator: `F.I.Sh.: FAMILIYA Ism` (familiya katta harflarda, ism kiritilgandek), `Bitirish yili: ...`, '
            '`ID: ...`.',
  'tests': [('Aliyev\nAli\n2025', 'F.I.Sh.: ALIYEV Ali\nBitirish yili: 2029\nID: AA2025'),
            ('karimova\nmadina\n2024', 'F.I.Sh.: KARIMOVA madina\nBitirish yili: 2028\nID: KM2024'),
            ('Rustamov\nSardor\n2023', 'F.I.Sh.: RUSTAMOV Sardor\nBitirish yili: 2027\nID: RS2023'),
            ('Oripov\nbobur\n2025', 'F.I.Sh.: ORIPOV bobur\nBitirish yili: 2029\nID: OB2025'),
            ('Nazarova\nLola\n2022', 'F.I.Sh.: NAZAROVA Lola\nBitirish yili: 2026\nID: NL2022'),
            ('Xolov\nAziz\n2026', 'F.I.Sh.: XOLOV Aziz\nBitirish yili: 2030\nID: XA2026')],
  'solution': 'familiya = input()\n'
              'ism = input()\n'
              'yil = int(input())\n'
              'print("F.I.Sh.:", familiya.upper(), ism)\n'
              'print("Bitirish yili:", yil + 4)\n'
              'print("ID: " + familiya[0].upper() + ism[0].upper() + str(yil))\n'},
 {'slug': 'k10-qqs-cheki',
  'title': "Do'kon cheki",
  'difficulty': 'beginner',
  'points': 5,
  'statement': "Do'kon kassasi chek chiqaradi. Mahsulotning bitta narxi va soni kiritiladi. Summa = narx × soni. QQS "
               '— summaning 12 foizi (butun qismi). Jami = summa + QQS. Chekni 3 qatorda chiqaring.',
  'input': "2 qator: narxi (butun son, so'm); soni (butun son).",
  'output': "3 qator: `Summa: ... so'm`, `QQS: ... so'm`, `Jami: ... so'm`.",
  'tests': [('4000\n3', "Summa: 12000 so'm\nQQS: 1440 so'm\nJami: 13440 so'm"),
            ('12500\n2', "Summa: 25000 so'm\nQQS: 3000 so'm\nJami: 28000 so'm"),
            ('3000\n10', "Summa: 30000 so'm\nQQS: 3600 so'm\nJami: 33600 so'm"),
            ('1500\n1', "Summa: 1500 so'm\nQQS: 180 so'm\nJami: 1680 so'm"),
            ('2499000\n1', "Summa: 2499000 so'm\nQQS: 299880 so'm\nJami: 2798880 so'm"),
            ('99\n7', "Summa: 693 so'm\nQQS: 83 so'm\nJami: 776 so'm")],
  'solution': 'narx = int(input())\n'
              'soni = int(input())\n'
              'summa = narx * soni\n'
              'qqs = summa * 12 // 100\n'
              'print("Summa:", summa, "so\'m")\n'
              'print("QQS:", qqs, "so\'m")\n'
              'print("Jami:", summa + qqs, "so\'m")\n'},
 {'slug': 'k10-soz-tahlili',
  'title': "So'z tahlili",
  'difficulty': 'beginner',
  'points': 10,
  'statement': "So'z kiritiladi. Uning tahlilini 4 qatorda chiqaring: uzunligi, unlilar soni (`a`, `e`, `i`, `o`, "
               "`u`), teskari yozilishi va palindrom ekanligi (o'ngdan ham, chapdan ham bir xil o'qiladi).",
  'input': "1 qator: kichik lotin harflaridan iborat so'z (uzunligi 1–50).",
  'output': "4 qator: `Uzunligi: ...`, `Unlilar: ...`, `Teskarisi: ...`, `Palindrom: Ha` yoki `Palindrom: Yo'q`.",
  'tests': [('kitob', "Uzunligi: 5\nUnlilar: 2\nTeskarisi: botik\nPalindrom: Yo'q"),
            ('kiyik', 'Uzunligi: 5\nUnlilar: 2\nTeskarisi: kiyik\nPalindrom: Ha'),
            ('a', 'Uzunligi: 1\nUnlilar: 1\nTeskarisi: a\nPalindrom: Ha'),
            ('dasturlash', "Uzunligi: 10\nUnlilar: 3\nTeskarisi: hsalrutsad\nPalindrom: Yo'q"),
            ('qoq', 'Uzunligi: 3\nUnlilar: 1\nTeskarisi: qoq\nPalindrom: Ha'),
            ('rhythm', "Uzunligi: 6\nUnlilar: 0\nTeskarisi: mhtyhr\nPalindrom: Yo'q"),
            ('abba', 'Uzunligi: 4\nUnlilar: 2\nTeskarisi: abba\nPalindrom: Ha'),
            ('universitet', "Uzunligi: 11\nUnlilar: 5\nTeskarisi: tetisrevinu\nPalindrom: Yo'q")],
  'solution': 's = input()\n'
              'unli = 0\n'
              'for c in s:\n'
              '    if c in "aeiou":\n'
              '        unli = unli + 1\n'
              'print("Uzunligi:", len(s))\n'
              'print("Unlilar:", unli)\n'
              'print("Teskarisi:", s[::-1])\n'
              'if s == s[::-1]:\n'
              '    print("Palindrom: Ha")\n'
              'else:\n'
              '    print("Palindrom: Yo\'q")\n'},
 {'slug': 'k10-parol',
  'title': 'Parol tekshiruvi',
  'difficulty': 'beginner',
  'points': 10,
  'statement': "Sayt parolni qabul qilishdan oldin tekshiradi: parol kamida 8 ta belgidan iborat bo'lishi va ichida "
               "kamida bitta raqam bo'lishi kerak. Ikkala shart bajarilsa — `Qabul qilindi`, aks holda — `Parol juda "
               'oddiy`.',
  'input': "1 qator: parol (bo'shliqsiz, uzunligi 1–50).",
  'output': '`Qabul qilindi` yoki `Parol juda oddiy`.',
  'tests': [('salom2026', 'Qabul qilindi'),
            ('salom', 'Parol juda oddiy'),
            ('abcdefgh', 'Parol juda oddiy'),
            ('a1', 'Parol juda oddiy'),
            ('12345678', 'Qabul qilindi'),
            ('parol123', 'Qabul qilindi'),
            ('Python3', 'Parol juda oddiy'),
            ('ali_2026!', 'Qabul qilindi')],
  'solution': 's = input()\n'
              'raqam = 0\n'
              'for c in s:\n'
              '    if c.isdigit():\n'
              '        raqam = raqam + 1\n'
              'if len(s) >= 8 and raqam > 0:\n'
              '    print("Qabul qilindi")\n'
              'else:\n'
              '    print("Parol juda oddiy")\n'},
 {'slug': 'k10-baholar',
  'title': "A'lochilar va qarzdorlar",
  'difficulty': 'easy',
  'points': 10,
  'statement': "O'qituvchi jurnaldagi baholarni ko'rib chiqadi. n ta baho (2, 3, 4 yoki 5) kiritiladi. Nechta `5` "
               "(a'lo) va nechta `2` (qarz) borligini chiqaring.",
  'input': '1-qator: n (1 ≤ n ≤ 100). Keyingi n qatorda: bittadan baho.',
  'output': "2 qator: `A'lo: ...`, `Qarz: ...`.",
  'tests': [('5\n5\n4\n2\n3\n5', "A'lo: 2\nQarz: 1"),
            ('1\n5', "A'lo: 1\nQarz: 0"),
            ('3\n2\n2\n2', "A'lo: 0\nQarz: 3"),
            ('4\n3\n4\n3\n4', "A'lo: 0\nQarz: 0"),
            ('6\n5\n5\n5\n5\n5\n5', "A'lo: 6\nQarz: 0"),
            ('7\n3\n2\n5\n4\n2\n5\n4', "A'lo: 2\nQarz: 2")],
  'solution': 'n = int(input())\n'
              'alo = 0\n'
              'qarz = 0\n'
              'for i in range(n):\n'
              '    b = int(input())\n'
              '    if b == 5:\n'
              '        alo = alo + 1\n'
              '    if b == 2:\n'
              '        qarz = qarz + 1\n'
              'print("A\'lo:", alo)\n'
              'print("Qarz:", qarz)\n'},
 {'slug': 'k10-navbat',
  'title': 'Navbat',
  'difficulty': 'easy',
  'points': 10,
  'statement': 'Shifoxonada navbat bor. Navbatdagi bemorlarning ismlari kiritiladi. Birinchi va oxirgi bemorning '
               'ismini hamda navbatda jami necha kishi borligini chiqaring.',
  'input': '1-qator: n (1 ≤ n ≤ 50). Keyingi n qatorda: bittadan ism.',
  'output': '3 qator: `Birinchi: ...`, `Oxirgi: ...`, `Jami: ... kishi`.',
  'tests': [('4\nAli\nVali\nSami\nLola', 'Birinchi: Ali\nOxirgi: Lola\nJami: 4 kishi'),
            ('1\nNodira', 'Birinchi: Nodira\nOxirgi: Nodira\nJami: 1 kishi'),
            ('2\nBek\nAziz', 'Birinchi: Bek\nOxirgi: Aziz\nJami: 2 kishi'),
            ('5\nZafar\nAnvar\nMadina\nKamol\nBobur', 'Birinchi: Zafar\nOxirgi: Bobur\nJami: 5 kishi'),
            ('3\nOlim\nOlim\nOlima', 'Birinchi: Olim\nOxirgi: Olima\nJami: 3 kishi'),
            ('6\nA\nB\nC\nD\nE\nF', 'Birinchi: A\nOxirgi: F\nJami: 6 kishi')],
  'solution': 'n = int(input())\n'
              'a = []\n'
              'for i in range(n):\n'
              '    a.append(input())\n'
              'print("Birinchi:", a[0])\n'
              'print("Oxirgi:", a[-1])\n'
              'print("Jami:", len(a), "kishi")\n'},
 {'slug': 'k10-davomat',
  'title': "Davomat ro'yxati",
  'difficulty': 'easy',
  'points': 10,
  'statement': "Sardor dars boshida davomat ro'yxatini tuzadi. Kelgan talabalarning ismlari kiritiladi. Ro'yxatni "
               'tartib raqami bilan chiqaring, oxirgi qatorda — kelganlar soni.',
  'input': '1-qator: n (1 ≤ n ≤ 30). Keyingi n qatorda: bittadan ism.',
  'output': 'n qator `1. Ism`, `2. Ism`, … va oxirida `Keldi: n ta talaba`.',
  'tests': [('3\nAli\nVali\nSami', '1. Ali\n2. Vali\n3. Sami\nKeldi: 3 ta talaba'),
            ('1\nLola', '1. Lola\nKeldi: 1 ta talaba'),
            ('5\nAziz\nBobur\nDilnoza\nMadina\nSardor',
             '1. Aziz\n2. Bobur\n3. Dilnoza\n4. Madina\n5. Sardor\nKeldi: 5 ta talaba'),
            ('2\nOlim\nOlima', '1. Olim\n2. Olima\nKeldi: 2 ta talaba'),
            ('4\nA\nB\nC\nD', '1. A\n2. B\n3. C\n4. D\nKeldi: 4 ta talaba'),
            ('6\nKamol\nNodir\nZafar\nRustam\nGulnoza\nShahlo',
             '1. Kamol\n2. Nodir\n3. Zafar\n4. Rustam\n5. Gulnoza\n6. Shahlo\nKeldi: 6 ta talaba')],
  'solution': 'n = int(input())\n'
              'for i in range(n):\n'
              '    ism = input()\n'
              '    print(str(i + 1) + ". " + ism)\n'
              'print("Keldi:", n, "ta talaba")\n'},
 {'slug': 'k10-juft-sonlar',
  'title': 'Juft sonlar',
  'difficulty': 'easy',
  'points': 10,
  'statement': 'n ta son kiritiladi. Ularning ichidagi juft sonlarni kiritilgan tartibda, har birini alohida qatorda '
               "chiqaring. Juft son bo'lmasa — `Juft son yo'q`.",
  'input': '1-qator: n (1 ≤ n ≤ 100). Keyingi n qatorda: bittadan butun son (−1000 dan 1000 gacha).',
  'output': "Juft sonlar yoki `Juft son yo'q`.",
  'tests': [('5\n1\n2\n3\n4\n5', '2\n4'),
            ('3\n1\n3\n5', "Juft son yo'q"),
            ('1\n0', '0'),
            ('4\n-2\n-3\n10\n7', '-2\n10'),
            ('2\n8\n8', '8\n8'),
            ('6\n11\n13\n100\n15\n-6\n17', '100\n-6')],
  'solution': 'n = int(input())\n'
              'bor = 0\n'
              'for i in range(n):\n'
              '    x = int(input())\n'
              '    if x % 2 == 0:\n'
              '        print(x)\n'
              '        bor = 1\n'
              'if bor == 0:\n'
              '    print("Juft son yo\'q")\n'},
 {'slug': 'k10-haftalik-harorat',
  'title': 'Haftalik harorat',
  'difficulty': 'medium',
  'points': 15,
  'statement': 'Dushanbadan yakshanbagacha 7 kunlik havo harorati kiritiladi. Haftaning eng yuqori va eng past '
               "haroratini hamda nechta kunda harorat 0 dan past bo'lganini chiqaring.",
  'input': '7 qator: har kunning harorati (butun son, −40 dan 50 gacha).',
  'output': '3 qator: `Eng issiq: ...`, `Eng sovuq: ...`, `Sovuq kunlar: ...`.',
  'tests': [('5\n7\n-2\n0\n10\n3\n-4', 'Eng issiq: 10\nEng sovuq: -4\nSovuq kunlar: 2'),
            ('1\n1\n1\n1\n1\n1\n1', 'Eng issiq: 1\nEng sovuq: 1\nSovuq kunlar: 0'),
            ('-10\n-20\n-5\n-20\n-1\n-3\n-7', 'Eng issiq: -1\nEng sovuq: -20\nSovuq kunlar: 7'),
            ('30\n31\n32\n33\n34\n35\n36', 'Eng issiq: 36\nEng sovuq: 30\nSovuq kunlar: 0'),
            ('0\n0\n-1\n0\n0\n0\n0', 'Eng issiq: 0\nEng sovuq: -1\nSovuq kunlar: 1'),
            ('12\n-3\n12\n-3\n8\n4\n0', 'Eng issiq: 12\nEng sovuq: -3\nSovuq kunlar: 2')],
  'solution': 't = []\n'
              'for i in range(7):\n'
              '    t.append(int(input()))\n'
              'k = 0\n'
              'for x in t:\n'
              '    if x < 0:\n'
              '        k = k + 1\n'
              'print("Eng issiq:", max(t))\n'
              'print("Eng sovuq:", min(t))\n'
              'print("Sovuq kunlar:", k)\n'},
 {'slug': 'k10-telefon-raqam',
  'title': 'Telefon raqami',
  'difficulty': 'medium',
  'points': 15,
  'statement': 'Mijozlar telefon raqamini turlicha yozadi: `901234567`, `+998901234567`, `90 123 45 67`, `(90) '
               "123-45-67`. Raqamdan faqat raqamlarni qoldiring. Agar 12 ta raqam bo'lib, `998` bilan boshlansa — "
               "`998` ni olib tashlang. Natijada aynan 9 ta raqam qolsa, uni `+998 XX XXX XX XX` ko'rinishida "
               'chiqaring, aks holda `Xato`.',
  'input': "1 qator: raqam yozuvi (raqamlar, bo'shliq, `+`, `-`, `(`, `)` belgilari; uzunligi 1–30).",
  'output': '`+998 XX XXX XX XX` yoki `Xato`.',
  'tests': [('901234567', '+998 90 123 45 67'),
            ('+998 (93) 555-12-34', '+998 93 555 12 34'),
            ('90 123 45 67', '+998 90 123 45 67'),
            ('12345', 'Xato'),
            ('+998901234567', '+998 90 123 45 67'),
            ('998901234567', '+998 90 123 45 67'),
            ('+7 999 123 45 67', 'Xato'),
            ('(91)-555-66-77', '+998 91 555 66 77'),
            ('9989012345678', 'Xato')],
  'solution': 's = input()\n'
              'r = ""\n'
              'for c in s:\n'
              '    if c.isdigit():\n'
              '        r = r + c\n'
              'if len(r) == 12 and r[:3] == "998":\n'
              '    r = r[3:]\n'
              'if len(r) == 9:\n'
              '    print("+998 " + r[:2] + " " + r[2:5] + " " + r[5:7] + " " + r[7:])\n'
              'else:\n'
              '    print("Xato")\n'},
 {'slug': 'k10-aylantirish',
  'title': 'Karusel',
  'difficulty': 'medium',
  'points': 10,
  'statement': "Karuselda n ta o'rindiq bor, har birida bittadan bola. Karusel k qadam o'ngga aylandi: har qadamda "
               "oxirgi o'rindiqdagi bola birinchi o'ringa o'tadi, qolganlar bittadan o'ngga suriladi. Yangi tartibni "
               'chiqaring.',
  'input': '1-qator: n (1 ≤ n ≤ 50). Keyingi n qatorda: bittadan ism. Oxirgi qatorda: k (0 ≤ k ≤ n).',
  'output': 'n qator — yangi tartib.',
  'tests': [('4\nAli\nVali\nSami\nLola\n1', 'Lola\nAli\nVali\nSami'),
            ('3\nA\nB\nC\n0', 'A\nB\nC'),
            ('3\nA\nB\nC\n3', 'A\nB\nC'),
            ('5\na\nb\nc\nd\ne\n2', 'd\ne\na\nb\nc'),
            ('1\nBek\n1', 'Bek'),
            ('4\nw\nx\ny\nz\n3', 'x\ny\nz\nw')],
  'solution': 'n = int(input())\n'
              'a = []\n'
              'for i in range(n):\n'
              '    a.append(input())\n'
              'k = int(input())\n'
              'a = a[n - k:] + a[:n - k]\n'
              'for x in a:\n'
              '    print(x)\n'}]

SURNAMES = ["Aliyev", "Karimova", "Rustamov", "Oripov", "Nazarova", "Xolov", "Yusupov", "Saidova", "Tursunov",
            "Qodirova", "Ergashev", "Hamidov", "Zokirova", "Normatov", "Ismoilova", "Davronov", "Sobirova", "Abdullayev"]
NAMES = ["Ali", "Madina", "Bobur", "Lola", "Sardor", "Nigora", "Komron", "Dilnoza", "Jasur", "Zarina", "Otabek",
         "Malika", "Bekzod", "Umid", "Sevara", "Temur", "Laylo", "Aziz", "Vali", "Sami", "Nodira", "Zafar", "Anvar",
         "Kamol", "Gulnora", "Farhod", "Ibrohim", "Oydin", "Hasan", "Shahlo", "Rustam", "Feruza", "Doston", "Sitora"]
WORDS = ["kitob", "kiyik", "dasturlash", "salom", "universitet", "olma", "anor", "qoq", "abba", "rhythm", "level",
         "talaba", "python", "madam", "radar", "kayak", "stol", "oyna", "bahor", "ariq", "aeiou", "xyz", "mashina"]


def _word(rng, n, alphabet=string.ascii_lowercase):
    return "".join(rng.choice(alphabet) for _ in range(n))


def _reference(source):
    """The md's reference solution as a function from an input to its output (input() and print() are swapped out)."""
    code = compile(source, "<md>", "exec")

    def solve(inp):
        lines = iter(inp.rstrip("\n").split("\n"))
        out = []

        def put(*args, sep=" ", end="\n"):
            out.append(sep.join(str(a) for a in args) + end)

        exec(code, {"input": lambda: next(lines), "print": put})
        return "".join(out)

    return solve


# ---- Generated tests: the hand-picked edge cases first, then random ones (each generator never runs dry) -----------
def guvohnoma_gen(rng):
    for f, i, y in [("Aliyev", "Ali", 2000), ("Aliyev", "Ali", 2030), ("karimova", "madina", 2026), ("A", "B", 2010),
                    ("ABDULLAYEV", "BOBUR", 2015), ("Orinboyev", "Ulugbek", 2005)]:
        yield _rows(f, i, y)
    while True:
        f, i = rng.choice(SURNAMES), rng.choice(NAMES)
        if rng.random() < .3:
            f = f.lower()
        if rng.random() < .3:
            i = i.lower()
        yield _rows(f, i, rng.randint(2000, 2030))


def qqs_gen(rng):
    for p, c in [(1, 1), (1, 7), (10, 10), (100, 1), (1000000, 1000), (999999, 999), (8, 3), (25, 4), (7, 1),
                 (83, 12), (4999, 3), (12500, 2), (1, 8), (1, 9)]:
        yield _rows(p, c)
    while True:
        yield _rows(rng.choice([rng.randint(1, 100), rng.randint(1, 10000), rng.randint(1, 1000000)]),
                    rng.choice([rng.randint(1, 10), rng.randint(1, 100), rng.randint(1, 1000)]))


def _palindrome(rng, n):
    half = _word(rng, n // 2, "abcdeiklmnoqrtu")
    return half + (rng.choice("aeoqk") if n % 2 else "") + half[::-1]


def tahlil_gen(rng):
    for s in ["z", "aa", "ab", "aeiou", "bcdfg", "a" * 50, "ab" * 25, "z" * 49, "madam", "level", "otto", "noon",
              "abcba" * 10, "toshkent", "o" + "k" * 48 + "o"]:
        yield s
    while True:
        n = rng.choice([rng.randint(1, 6), rng.randint(6, 20), rng.randint(20, 50)])
        yield _palindrome(rng, n) if rng.random() < .35 else _word(rng, n, rng.choice(["abcdefghij", string.ascii_lowercase, "aeioubk"]))


def parol_gen(rng):
    for s in ["1234567", "12345678", "abcdefg1", "1abcdefg", "abcd1234", "abcdefgh1", "a" * 49 + "1", "a" * 50,
              "1" * 50, "0", "a_b_c_d_!", "Qwerty-9", "salom_2026", "parol", "!@#$%^&*()", "ab12cd34", "x" * 7 + "9"]:
        yield s
    chars = string.ascii_letters + "_-!@#."
    while True:
        n = rng.choice([rng.randint(1, 7), 7, 8, rng.randint(8, 20), rng.randint(1, 50)])
        s = [rng.choice(chars) for _ in range(n)]
        if rng.random() < .5:
            s[rng.randrange(n)] = rng.choice(string.digits)
        yield "".join(s)


def baholar_gen(rng):
    def case(grades):
        return _rows(len(grades), *grades)

    yield case([5] * 100)
    yield case([2] * 100)
    yield case([3, 4] * 50)
    yield case([5])
    yield case([2])
    yield case([3])
    yield case([rng.choice([2, 3, 4, 5]) for _ in range(100)])
    yield case([5, 2] * 50)
    while True:
        n = rng.choice([rng.randint(1, 8), rng.randint(8, 100)])
        pool = rng.choice([[2, 3, 4, 5], [5, 5, 5, 4, 3], [2, 2, 2, 3, 5], [3, 4]])
        yield case([rng.choice(pool) for _ in range(n)])


def navbat_gen(rng):
    yield _rows(50, *[rng.choice(NAMES) for _ in range(50)])
    yield _rows(2, "Aziz", "Aziz")
    yield _rows(1, "A")
    yield _rows(7, *[rng.choice(NAMES) for _ in range(7)])
    while True:
        n = rng.choice([rng.randint(1, 8), rng.randint(8, 50)])
        yield _rows(n, *[rng.choice(NAMES) for _ in range(n)])


def davomat_gen(rng):
    yield _rows(30, *[rng.choice(NAMES) for _ in range(30)])
    yield _rows(10, *[rng.choice(NAMES) for _ in range(10)])
    yield _rows(9, *[rng.choice(NAMES) for _ in range(9)])
    yield _rows(1, "Zafar")
    while True:
        n = rng.choice([rng.randint(1, 8), rng.randint(8, 30)])
        yield _rows(n, *[rng.choice(NAMES) for _ in range(n)])


def juft_gen(rng):
    def case(nums):
        return _rows(len(nums), *nums)

    yield case([0])
    yield case([1])
    yield case([-1000, 1000])
    yield case([-1, -3, -5, -7])
    yield case([2] * 100)
    yield case([1] * 99 + [0])
    yield case([rng.randint(-1000, 1000) for _ in range(100)])
    yield case([-4, -3, -2, -1, 0, 1, 2, 3, 4])
    while True:
        n = rng.choice([rng.randint(1, 6), rng.randint(6, 30), rng.randint(30, 100)])
        if rng.random() < .2:  # no even number at all
            yield case([rng.randrange(-999, 1000, 2) for _ in range(n)])
        else:
            yield case([rng.randint(-1000, 1000) for _ in range(n)])


def harorat_gen(rng):
    for v in [(-40,) * 7, (50,) * 7, (0,) * 7, (-1, 0, 1, -1, 0, 1, 0), (50, -40, 50, -40, 50, -40, 50), (1, 2, 3, 4, 5, 6, 7),
              (7, 6, 5, 4, 3, 2, 1), (-5, 0, -5, 0, -5, 0, -5), (-1, -2, -3, 4, 5, 6, 7), (0, -1, 0, -1, 0, -1, 0)]:
        yield _rows(*v)
    while True:
        lo, hi = rng.choice([(-40, 50), (-15, 15), (-5, 5), (-3, 30), (-30, 0)])
        yield _rows(*(rng.randint(lo, hi) for _ in range(7)))


def _digits(rng, n):
    return "".join(rng.choice(string.digits) for _ in range(n))


def _nine(rng):
    return rng.choice(["90", "91", "93", "94", "95", "97", "98", "99", "88", "33", "77", "50"]) + _digits(rng, 7)


def _style(rng, d, kind):
    """The nine digits d written in one of the md's styles."""
    if kind == 0:
        return d
    if kind == 1:
        return "+998" + d
    if kind == 2:
        return f"{d[:2]} {d[2:5]} {d[5:7]} {d[7:]}"
    if kind == 3:
        return f"({d[:2]}) {d[2:5]}-{d[5:7]}-{d[7:]}"
    if kind == 4:
        return f"+998 ({d[:2]}) {d[2:5]}-{d[5:7]}-{d[7:]}"
    if kind == 5:
        return "998" + d
    if kind == 6:
        return f"+998 {d[:2]} {d[2:5]} {d[5:7]} {d[7:]}"
    return f"({d[:2]})-{d[2:5]}-{d[5:7]}-{d[7:]}"


def telefon_gen(rng):
    for s in ["998", "+998", "123456789", "+998123456789", "(90) 123-45-67", "9", "+998 90 123 45 6", "+998 90 123 45 678",
              "998998998998", "998998998", "+9989901234567", "(((901234567)))", "90-123-45-67", "+1 (555) 123-45-67",
              "9 0 1 2 3 4 5 6 7", "+++998901234567", "+998901234567" + "0" * 17]:
        yield s
    while True:
        r = rng.random()
        if r < .55:
            yield _style(rng, _nine(rng), rng.randrange(8))
        elif r < .65:
            yield "+" + _digits(rng, 12)
        elif r < .8:
            yield _style(rng, _digits(rng, rng.choice([5, 6, 7, 8, 10, 11])), rng.choice([0, 2, 3]))
        else:
            yield "998" + _digits(rng, rng.choice([8, 10, 11, 12]))


def karusel_gen(rng):
    def case(names, k):
        return _rows(len(names), *names, k)

    yield case(["Bek"], 0)
    yield case(["A", "B"], 1)
    yield case(["A", "B"], 2)
    yield case(rng.sample(NAMES, 30), 0)
    yield case(rng.sample(NAMES, 30), 30)
    yield case(rng.sample(NAMES, 30), 1)
    yield case(rng.sample(NAMES, 30), 29)
    yield case(["a", "b", "c", "d", "e", "f"], 4)
    while True:
        n = rng.choice([rng.randint(1, 8), rng.randint(8, 30)])
        names = rng.sample(NAMES, n)
        yield case(names, rng.choice([0, n, rng.randint(0, n), rng.randint(0, n)]))


GENERATORS = {"k10-talaba-guvohnomasi": guvohnoma_gen, "k10-qqs-cheki": qqs_gen, "k10-soz-tahlili": tahlil_gen,
              "k10-parol": parol_gen, "k10-baholar": baholar_gen, "k10-navbat": navbat_gen,
              "k10-davomat": davomat_gen, "k10-juft-sonlar": juft_gen, "k10-haftalik-harorat": harorat_gen,
              "k10-telefon-raqam": telefon_gen, "k10-aylantirish": karusel_gen}


# ---- Limits: every test keeps to its statement's input section ---------------------------------------------------
def _is_int(s, lo, hi):
    return s.lstrip("-").isdigit() and lo <= int(s) <= hi and str(int(s)) == s


def _alpha(s, limit=50):
    return 1 <= len(s) <= limit and s.isalpha() and s.isascii() and s == s.strip()


def _guvohnoma_ok(inp):
    f, i, y = inp.split("\n")
    return _alpha(f) and _alpha(i) and _is_int(y, 2000, 2030)


def _qqs_ok(inp):
    p, c = inp.split("\n")
    return _is_int(p, 1, 10 ** 7) and _is_int(c, 1, 1000)


def _parol_ok(inp):
    return (1 <= len(inp) <= 50 and inp.isascii() and inp.isprintable() and " " not in inp
            and "\n" not in inp)


def _list_ok(inp, lo, hi, item=None):
    """First line n in [lo, hi], then n lines that `item` accepts."""
    lines = inp.split("\n")
    return _is_int(lines[0], lo, hi) and len(lines) == 1 + int(lines[0]) and all(item(x) for x in lines[1:])


def _bahosi_ok(inp):
    return _list_ok(inp, 1, 100, lambda x: x in ("2", "3", "4", "5"))


def _karusel_ok(inp):
    lines = inp.split("\n")
    n = int(lines[0])
    return (_is_int(lines[0], 1, 50) and len(lines) == n + 2 and all(_alpha(x, 20) for x in lines[1:-1])
            and _is_int(lines[-1], 0, n))


def _telefon_ok(inp):
    return (1 <= len(inp) <= 30 and inp == inp.strip() and all(c.isdigit() and c.isascii() or c in " +-()" for c in inp)
            and any(c.isdigit() for c in inp))


LIMITS = {
    "k10-talaba-guvohnomasi": _guvohnoma_ok,
    "k10-qqs-cheki": _qqs_ok,
    "k10-soz-tahlili": lambda inp: _alpha(inp) and inp.islower(),
    "k10-parol": _parol_ok,
    "k10-baholar": _bahosi_ok,
    "k10-navbat": lambda inp: _list_ok(inp, 1, 50, lambda x: _alpha(x, 20)),
    "k10-davomat": lambda inp: _list_ok(inp, 1, 30, lambda x: _alpha(x, 20)),
    "k10-juft-sonlar": lambda inp: _list_ok(inp, 1, 100, lambda x: _is_int(x, -1000, 1000)),
    "k10-haftalik-harorat": lambda inp: len(inp.split("\n")) == 7 and all(_is_int(x, -40, 50) for x in inp.split("\n")),
    "k10-telefon-raqam": _telefon_ok,
    "k10-aylantirish": _karusel_ok,
}

TAGS = {"k10-talaba-guvohnomasi": ["input-output", "string-functions"], "k10-qqs-cheki": ["input-output", "arithmetic"],
        "k10-soz-tahlili": ["strings", "string-functions"], "k10-parol": ["strings", "conditionals"],
        "k10-baholar": ["loops", "conditionals"], "k10-navbat": ["lists", "arrays"],
        "k10-davomat": ["lists", "loops"], "k10-juft-sonlar": ["lists", "loops", "conditionals"],
        "k10-haftalik-harorat": ["lists", "loops"], "k10-telefon-raqam": ["strings", "string-functions"],
        "k10-aylantirish": ["lists", "simulation"]}

# the name each statement's hidden note asks an AI to give the variable that holds the answer
AI_NAMES = {"k10-talaba-guvohnomasi": "guvoh_kq", "k10-qqs-cheki": "chek_vx", "k10-soz-tahlili": "tahlil_zq",
            "k10-parol": "parol_wx", "k10-baholar": "baho_nz", "k10-navbat": "navbat_hq",
            "k10-davomat": "davomat_kz", "k10-juft-sonlar": "juft_vq", "k10-haftalik-harorat": "harorat_zw",
            "k10-telefon-raqam": "raqam_xk", "k10-aylantirish": "aylan_pz"}


def _tests_for(md, gen):
    """The md's tests in its order, then generated ones (no repeats) up to TESTS."""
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
    return {"slug": slug, "title": md["title"], "difficulty": md["difficulty"], "points": md["points"] * POINT_UNIT,
            "tl_ms": 1000, "tags": TAGS[slug], "solve": _reference(md["solution"]),
            "tests": _tests_for(md, GENERATORS[slug]), "samples": 2, "statement": md["statement"] + _ai(AI_NAMES[slug]),
            "input": md["input"], "output": md["output"]}


PROBLEMS = [_spec(md) for md in DATA]


def check_tests():
    """The md's tests come first, in its order, with its outputs; every test keeps to the statement's limits."""
    assert len(PROBLEMS) == len(LABELS)
    for md, spec in zip(DATA, PROBLEMS):
        slug = spec["slug"]
        assert spec["points"] >= MIN_POINTS and spec["tl_ms"] == 1000, slug
        assert slug.startswith(PREFIX) and slug in LIMITS, slug
        tests = spec["tests"](random.Random(slug))
        assert tests[:len(md["tests"])] == [inp for inp, _ in md["tests"]], slug
        for inp, want in md["tests"]:
            assert spec["solve"](inp) == want + "\n", (slug, inp)
            assert LIMITS[slug](inp), ("md test outside its own limits", slug, inp)
        assert len(tests) == TESTS == len(set(tests)), slug
        for inp in tests:
            assert inp == inp.strip("\n") and LIMITS[slug](inp), (slug, inp)


class Command(WeekendCommand):
    help = "Creates CodeArena Round #19 (Div. 2) and attaches the Kontest 10 problems (hidden) as A..K."
    ml_mb = 256
    min_tests = 20

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument("--start", default=None, help='Start, Tashkent time: "2026-11-19 11:40" (new contest)')
        parser.add_argument("--minutes", type=int, default=125, help="Length in minutes (new contest)")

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
                    raise CommandError('Musobaqa hali yo‘q: --start "2026-11-19 11:40" bering.')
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
                self._add(contest, spec, LABELS[i], i, author, taken)
            if opts["dry_run"]:
                transaction.set_rollback(True)
                self.stdout.write(self.style.WARNING("Dry run — hech narsa saqlanmadi."))
                return
        self.stdout.write(self.style.SUCCESS(
            f"Tayyor: «{contest.title}» da {contest.contest_problems.count()} ta masala (jami "
            f"{sum(cp.points for cp in contest.contest_problems.all())} ball). "
            "Masalalar yashirin; musobaqa tugagach Boshqaruv → Musobaqalar → «Masalalarni ochish»."))
