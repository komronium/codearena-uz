"""CodeArena Round #17 (Div. 2): the 2-ATT-25 group's "Kontest 9 — umumiy takror" (Algoritmlash, Python) as a rated
round: eleven hidden problems A..K under Codeforces rules, C1..C11 of the md in its order (the last, Kassa qaytimi, is
the md's reserve). Source: Downloads/kontest-9-codearena.md; the limits and tests are copied from it word for word, and so
are the statements of the Beginner problems (A..E). F..H are not the md's: its loop problems (Juft o'rindagi sonlar, Takrorlangan harflar, Raqamli ildiz) were too
hard for the group, so they are replaced by three loop-free ones (REPLACED). The statements of I..K are reworded in plain words
with a worked example, the task itself unchanged (see SIMPLER), plus the usual hidden note for AI assistants (apps.problems.ai_marks).

Points are the md's (5, 5, 10, ...) times 40, since a round's problem is worth at least 200 (contests.models.MIN_POINTS).
Every expected output comes from the md's own reference solution (run here, never typed by hand). The md's tests come
first (its two samples, then its hidden ones), checked against the md's outputs on every run, then generated ones up
to 22. Safe to re-run: while nobody has submitted to a k9-* problem it is rebuilt from the specs below. Creates the
contest when it does not exist.

    python manage.py add_codearena_round_17 [--start "2026-11-12 13:30"] [--minutes 60] [--author admin] [--dry-run]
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

KIND, NUMBER, DIVISION = Contest.Kind.ROUND, 17, 2
PREFIX = "k9-"
LABELS = "ABCDEFGHIJK"
POINT_UNIT = 40
TESTS = 22

# The md, parsed by build_round17.py: per problem its statement, limits, tests (samples first) and reference solution.
DATA = [{'slug': 'k9-kino-chiptasi',
  'title': 'Kino chiptasi',
  'difficulty': 'beginner',
  'points': 5,
  'statement': 'Kinoteatr kassasi chipta chop etadi. Tomoshabin ismi, film nomi, qator va joy raqami kiritiladi. '
               'Chipta raqami = qator × 100 + joy. Chiptani namunadagidek 6 qatorda chiqaring.',
  'input': '4 qator: ism; film nomi; qator raqami (1–20); joy raqami (1–30).',
  'output': '6 qator: `KINO CHIPTASI`, `Tomoshabin: ...`, `Film: ...`, `Qator: ...`, `Joy: ...`, `Chipta raqami: '
            '...`.',
  'tests': [('Ali\nAvatar\n5\n12',
             'KINO CHIPTASI\nTomoshabin: Ali\nFilm: Avatar\nQator: 5\nJoy: 12\nChipta raqami: 512'),
            ('Madina\nShum bola\n12\n3',
             'KINO CHIPTASI\nTomoshabin: Madina\nFilm: Shum bola\nQator: 12\nJoy: 3\nChipta raqami: 1203'),
            ('Bobur\nMarvarid\n1\n1',
             'KINO CHIPTASI\nTomoshabin: Bobur\nFilm: Marvarid\nQator: 1\nJoy: 1\nChipta raqami: 101'),
            ("Lola\nUch og'ayni botirlar\n20\n30",
             "KINO CHIPTASI\nTomoshabin: Lola\nFilm: Uch og'ayni botirlar\nQator: 20\nJoy: 30\nChipta raqami: 2030"),
            ('Sardor\nKod\n9\n10',
             'KINO CHIPTASI\nTomoshabin: Sardor\nFilm: Kod\nQator: 9\nJoy: 10\nChipta raqami: 910'),
            ('Nigora\nSahro\n10\n9',
             'KINO CHIPTASI\nTomoshabin: Nigora\nFilm: Sahro\nQator: 10\nJoy: 9\nChipta raqami: 1009')],
  'solution': 'ism = input()\n'
              'film = input()\n'
              'qator = int(input())\n'
              'joy = int(input())\n'
              'print("KINO CHIPTASI")\n'
              'print("Tomoshabin:", ism)\n'
              'print("Film:", film)\n'
              'print("Qator:", qator)\n'
              'print("Joy:", joy)\n'
              'print("Chipta raqami:", qator * 100 + joy)\n'},
 {'slug': 'k9-telefon-hisobi',
  'title': 'Telefon hisobi',
  'difficulty': 'beginner',
  'points': 5,
  'statement': "Oylik telefon hisobini chiqaring. Narxlar: 1 daqiqa qo'ng'iroq — 150 so'm, 1 ta SMS — 80 so'm, 1 MB "
               "internet — 12 so'm.",
  'input': '3 qator: daqiqalar soni; SMS soni; MB soni (har biri 0–100000).',
  'output': "4 qator: `Qo'ng'iroqlar: X so'm`, `SMS: Y so'm`, `Internet: Z so'm`, `Jami: J so'm`.",
  'tests': [('10\n5\n100', "Qo'ng'iroqlar: 1500 so'm\nSMS: 400 so'm\nInternet: 1200 so'm\nJami: 3100 so'm"),
            ('0\n0\n0', "Qo'ng'iroqlar: 0 so'm\nSMS: 0 so'm\nInternet: 0 so'm\nJami: 0 so'm"),
            ('120\n30\n2048', "Qo'ng'iroqlar: 18000 so'm\nSMS: 2400 so'm\nInternet: 24576 so'm\nJami: 44976 so'm"),
            ('1\n1\n1', "Qo'ng'iroqlar: 150 so'm\nSMS: 80 so'm\nInternet: 12 so'm\nJami: 242 so'm"),
            ('0\n50\n0', "Qo'ng'iroqlar: 0 so'm\nSMS: 4000 so'm\nInternet: 0 so'm\nJami: 4000 so'm"),
            ('100000\n100000\n100000',
             "Qo'ng'iroqlar: 15000000 so'm\nSMS: 8000000 so'm\nInternet: 1200000 so'm\nJami: 24200000 so'm")],
  'solution': 'd = int(input())\n'
              's = int(input())\n'
              'm = int(input())\n'
              'a = d * 150\n'
              'b = s * 80\n'
              'c = m * 12\n'
              'print("Qo\'ng\'iroqlar:", a, "so\'m")\n'
              'print("SMS:", b, "so\'m")\n'
              'print("Internet:", c, "so\'m")\n'
              'print("Jami:", a + b + c, "so\'m")\n'},
 {'slug': 'k9-son-pasporti',
  'title': 'Son pasporti',
  'difficulty': 'beginner',
  'points': 10,
  'statement': 'Butun son kiritiladi. Uning "pasporti"ni 5 qatorda chiqaring: kvadrati, kubi, oxirgi raqami, juft '
               'yoki toqligi, nechta raqamdan iboratligi.',
  'input': '1 qator: butun son n (0 ≤ n ≤ 1000000).',
  'output': '5 qator: `Kvadrati: ...`, `Kubi: ...`, `Oxirgi raqami: ...`, `Juft son` yoki `Toq son`, `Raqamlari '
            'soni: ...`.',
  'tests': [('12', 'Kvadrati: 144\nKubi: 1728\nOxirgi raqami: 2\nJuft son\nRaqamlari soni: 2'),
            ('7', 'Kvadrati: 49\nKubi: 343\nOxirgi raqami: 7\nToq son\nRaqamlari soni: 1'),
            ('0', 'Kvadrati: 0\nKubi: 0\nOxirgi raqami: 0\nJuft son\nRaqamlari soni: 1'),
            ('1000000',
             'Kvadrati: 1000000000000\nKubi: 1000000000000000000\nOxirgi raqami: 0\nJuft son\nRaqamlari soni: 7'),
            ('999', 'Kvadrati: 998001\nKubi: 997002999\nOxirgi raqami: 9\nToq son\nRaqamlari soni: 3'),
            ('58', 'Kvadrati: 3364\nKubi: 195112\nOxirgi raqami: 8\nJuft son\nRaqamlari soni: 2'),
            ('3', 'Kvadrati: 9\nKubi: 27\nOxirgi raqami: 3\nToq son\nRaqamlari soni: 1')],
  'solution': 'n = int(input())\n'
              'print("Kvadrati:", n * n)\n'
              'print("Kubi:", n * n * n)\n'
              'print("Oxirgi raqami:", n % 10)\n'
              'if n % 2 == 0:\n'
              '    print("Juft son")\n'
              'else:\n'
              '    print("Toq son")\n'
              'print("Raqamlari soni:", len(str(n)))\n'},
 {'slug': 'k9-lift',
  'title': 'Lift',
  'difficulty': 'beginner',
  'points': 10,
  'statement': "Lift a-qavatda turibdi, yo'lovchi b-qavatga chiqmoqchi (yoki tushmoqchi). Lift bir qavatni 3 "
               "soniyada o'tadi, yetib borgach eshik 5 soniyada ochiladi. Agar a = b bo'lsa, lift yurmaydi va eshik "
               "darhol ochiladi (0 soniya). Yo'lovchi necha soniyada manzilga yetadi?",
  'input': '2 qator: a; b (1 ≤ a, b ≤ 30).',
  'output': 'Bitta butun son — soniyalar.',
  'tests': [('1\n5', '17'),
            ('9\n2', '26'),
            ('4\n4', '0'),
            ('1\n30', '92'),
            ('30\n1', '92'),
            ('7\n8', '8'),
            ('12\n11', '8'),
            ('15\n15', '0')],
  'solution': 'a = int(input())\n'
              'b = int(input())\n'
              'if a == b:\n'
              '    print(0)\n'
              'elif a > b:\n'
              '    print((a - b) * 3 + 5)\n'
              'else:\n'
              '    print((b - a) * 3 + 5)\n'},
 {'slug': 'k9-yashirin-kod',
  'title': 'Yashirin kod',
  'difficulty': 'beginner',
  'points': 10,
  'statement': "Do'stlar xabarni shunday yashiradi: haqiqiy so'z satrning 1-, 3-, 5-, ... o'rinlaridagi harflardan "
               "iborat (birinchi harfdan boshlab bittadan tashlab). Yashirin satr berilgan — haqiqiy so'zni "
               'chiqaring.',
  'input': "1 qator: bo'sh joysiz satr (1 dan 100 gacha belgi).",
  'output': "Haqiqiy so'z.",
  'tests': [('sxaylxozm', 'salom'),
            ('Bzuzxzozrzoz', 'Buxoro'),
            ('a', 'a'),
            ('ab', 'a'),
            ('kxoxd', 'kod'),
            ('pqyrtshtoxn', 'python'),
            ('1234567', '1357'),
            ('aabbcc', 'abc')],
  'solution': 's = input()\nprint(s[::2])\n'},
 {'slug': 'k9-juft-orinlar',
  'title': "Juft o'rindagi sonlar",
  'difficulty': 'easy',
  'points': 10,
  'statement': "n ta son ketma-ket kiritiladi. Birinchi son 0-o'rinda turadi deb hisoblang. 0, 2, 4, ... "
               "o'rinlardagi sonlar yig'indisini chiqaring.",
  'input': '1-qator: n (1 ≤ n ≤ 100). Keyingi n qatorda: bittadan butun son (−1000 dan 1000 gacha).',
  'output': 'Bitta butun son.',
  'tests': [('5\n1\n2\n3\n4\n5', '9'),
            ('1\n10', '10'),
            ('2\n5\n-3', '5'),
            ('3\n-1\n-2\n-3', '-4'),
            ('4\n0\n0\n0\n0', '0'),
            ('7\n7\n1\n7\n1\n7\n1\n7', '28'),
            ('4\n100\n200\n300\n400', '400'),
            ('2\n3\n9', '3')],
  'solution': 'n = int(input())\n'
              's = 0\n'
              'for i in range(n):\n'
              '    x = int(input())\n'
              '    if i % 2 == 0:\n'
              '        s = s + x\n'
              'print(s)\n'},
 {'slug': 'k9-takror-harflar',
  'title': 'Takrorlangan harflar',
  'difficulty': 'easy',
  'points': 10,
  'statement': "So'z berilgan. Necha xil harf so'zda kamida ikki marta uchraydi?",
  'input': "1 qator: kichik lotin harflaridan iborat so'z (1 dan 100 gacha).",
  'output': 'Bitta butun son.',
  'tests': [('banan', '2'),
            ('kitob', '0'),
            ('aaaa', '1'),
            ('abcabc', '3'),
            ('x', '0'),
            ('mississippi', '3'),
            ('dasturlash', '2'),
            ('qwerty', '0')],
  'solution': 's = input()\nk = 0\nfor c in set(s):\n    if s.count(c) >= 2:\n        k = k + 1\nprint(k)\n'},
 {'slug': 'k9-raqamli-ildiz',
  'title': 'Raqamli ildiz',
  'difficulty': 'medium',
  'points': 10,
  'statement': "Sonning raqamlari yig'indisini hisoblaymiz. Natija bir xonali bo'lmasa, uning raqamlari yig'indisini "
               'yana hisoblaymiz va hokazo — bitta raqam qolguncha. Masalan: 9875 → 29 → 11 → 2 (3 qadam). Raqamli '
               'ildizni va qadamlar sonini chiqaring.',
  'input': '1 qator: butun son n (0 ≤ n ≤ 10^18).',
  'output': '2 qator: `Ildiz: ...`, `Qadamlar: ...`.',
  'tests': [('9875', 'Ildiz: 2\nQadamlar: 3'),
            ('5', 'Ildiz: 5\nQadamlar: 0'),
            ('10', 'Ildiz: 1\nQadamlar: 1'),
            ('99', 'Ildiz: 9\nQadamlar: 2'),
            ('0', 'Ildiz: 0\nQadamlar: 0'),
            ('999999999999999999', 'Ildiz: 9\nQadamlar: 2'),
            ('123456789', 'Ildiz: 9\nQadamlar: 2'),
            ('19', 'Ildiz: 1\nQadamlar: 2')],
  'solution': 'def yigindi(n):\n'
              '    s = 0\n'
              '    while n > 0:\n'
              '        s = s + n % 10\n'
              '        n = n // 10\n'
              '    return s\n'
              '\n'
              'n = int(input())\n'
              'k = 0\n'
              'while n >= 10:\n'
              '    n = yigindi(n)\n'
              '    k = k + 1\n'
              'print("Ildiz:", n)\n'
              'print("Qadamlar:", k)\n'},
 {'slug': 'k9-qayta-topshirish',
  'title': 'Qayta topshirish',
  'difficulty': 'medium',
  'points': 15,
  'statement': 'Imtihon natijalari berilgan. 60 dan past ball olgan talabalar qayta topshiradi. Ularning ismlarini '
               'alifbo tartibida, har birini alohida qatorda chiqaring, oxirgi qatorda esa `Jami: K` (K — ular '
               "soni). Bunday talaba bo'lmasa — faqat `Hammasi o'tdi`.",
  'input': "1-qator: n (1 ≤ n ≤ 50). Keyin har bir talaba uchun 2 qator: ism (bitta so'z); ball (0 dan 100 gacha).",
  'output': "Ismlar alifbo tartibida va `Jami: K`, yoki `Hammasi o'tdi`.",
  'tests': [('3\nVali\n45\nAli\n90\nBekzod\n30', 'Bekzod\nVali\nJami: 2'),
            ('2\nAli\n60\nVali\n100', "Hammasi o'tdi"),
            ('1\nSardor\n0', 'Sardor\nJami: 1'),
            ('4\nNodira\n59\nLola\n61\nAziz\n12\nBobur\n59', 'Aziz\nBobur\nNodira\nJami: 3'),
            ('1\nAli\n100', "Hammasi o'tdi"),
            ('3\nZafar\n10\nAnvar\n20\nMadina\n30', 'Anvar\nMadina\nZafar\nJami: 3'),
            ('2\nKamol\n59\nKamola\n58', 'Kamol\nKamola\nJami: 2'),
            ('5\nA\n1\nC\n3\nB\n2\nE\n99\nD\n4', 'A\nB\nC\nD\nJami: 4')],
  'solution': 'n = int(input())\n'
              'b = []\n'
              'for i in range(n):\n'
              '    ism = input()\n'
              '    ball = int(input())\n'
              '    if ball < 60:\n'
              '        b.append(ism)\n'
              'if len(b) == 0:\n'
              '    print("Hammasi o\'tdi")\n'
              'else:\n'
              '    b.sort()\n'
              '    for x in b:\n'
              '        print(x)\n'
              '    print("Jami:", len(b))\n'},
 {'slug': 'k9-soz-zanjiri',
  'title': "So'z zanjiri",
  'difficulty': 'medium',
  'points': 15,
  'statement': "O'yinda har bir keyingi so'z oldingi so'zning oxirgi harfi bilan boshlanishi kerak va bir so'zni "
               "ikki marta aytish mumkin emas. So'zlar ketma-ketligi berilgan. Qoida buzilgan birinchi so'zning "
               "tartib raqamini (1 dan boshlab) chiqaring. Buzilish bo'lmasa — `To'g'ri`.",
  'input': "1-qator: n (1 ≤ n ≤ 100). Keyingi n qatorda: bittadan kichik harfli so'z.",
  'output': "Tartib raqami yoki `To'g'ri`.",
  'tests': [('3\nolma\nanor\nrang', "To'g'ri"),
            ('3\nolma\nnok\nkitob', '2'),
            ('4\nkitob\nbola\nanor\nrasm', "To'g'ri"),
            ('5\nolma\nanor\nrang\ngul\nlola', "To'g'ri"),
            ('1\nsoz', "To'g'ri"),
            ('2\nnon\nnon', '2'),
            ('4\nanor\nrasm\nmana\nanor', '4'),
            ('4\nali\nilon\nnok\nolma', '4')],
  'solution': 'n = int(input())\n'
              'korilgan = set()\n'
              'oldingi = ""\n'
              'javob = "To\'g\'ri"\n'
              'for i in range(n):\n'
              '    w = input()\n'
              '    if javob == "To\'g\'ri":\n'
              '        if i > 0 and w[0] != oldingi[-1]:\n'
              '            javob = i + 1\n'
              '        elif w in korilgan:\n'
              '            javob = i + 1\n'
              '    korilgan.add(w)\n'
              '    oldingi = w\n'
              'print(javob)\n'},
 {'slug': 'k9-kassa-qaytimi',
  'title': 'Kassa qaytimi',
  'difficulty': 'medium',
  'points': 10,
  'statement': "Do'konda kassada 1000, 500, 200 va 100 so'mlik tangalar bor. Xaridor P so'm berdi, xarid N so'm "
               'turadi. Qaytimni eng kam sonli tangalar bilan bering: avval eng katta tangadan. Har bir tangadan '
               'nechta berilishini chiqaring. Pul yetmasa — `Pul yetarli emas`.',
  'input': '2 qator: P; N (0 ≤ N, P ≤ 10^6, ikkalasi ham 100 ga karrali).',
  'output': 'Pul yetsa — 4 qator: `1000: ...`, `500: ...`, `200: ...`, `100: ...`. Aks holda `Pul yetarli emas`.',
  'tests': [('5000\n3200', '1000: 1\n500: 1\n200: 1\n100: 1'),
            ('1000\n1000', '1000: 0\n500: 0\n200: 0\n100: 0'),
            ('10000\n100', '1000: 9\n500: 1\n200: 2\n100: 0'),
            ('500\n1000', 'Pul yetarli emas'),
            ('2700\n0', '1000: 2\n500: 1\n200: 1\n100: 0'),
            ('1000000\n100', '1000: 999\n500: 1\n200: 2\n100: 0'),
            ('400\n100', '1000: 0\n500: 0\n200: 1\n100: 1'),
            ('900\n0', '1000: 0\n500: 1\n200: 2\n100: 0')],
  'solution': 'p = int(input())\n'
              'n = int(input())\n'
              'if p < n:\n'
              '    print("Pul yetarli emas")\n'
              'else:\n'
              '    q = p - n\n'
              '    for x in [1000, 500, 200, 100]:\n'
              '        print(str(x) + ":", q // x)\n'
              '        q = q % x\n'}]

# F..H: three loop-free problems (input, arithmetic, indexing, if) in place of the md's C6, C7 and C8, which need a loop.
# Their tests (samples first) and expected outputs are typed here and checked against the reference solutions.
REPLACED = {
    "k9-juft-orinlar": {
        "slug": "k9-besh-son", "title": "Besh son", "difficulty": "beginner", "points": 10,
        "statement": "Besh ta butun son kiritiladi, har biri alohida qatorda. 1-, 3- va 5-sonning yig'indisini chiqaring "
                     "(2- va 4-sonlar hisobga olinmaydi).\n\n"
                     "Masalan, 10, 20, 30, 40, 50 sonlarida 1-son — 10, 3-son — 30, 5-son — 50. "
                     "Yig'indi: 10 + 30 + 50 = 90.",
        "input": "5 qator: har birida bitta butun son (−1000 dan 1000 gacha).",
        "output": "Bitta butun son.",
        "tests": [("10\n20\n30\n40\n50", "90"), ("1\n2\n3\n4\n5", "9"), ("0\n0\n0\n0\n0", "0"),
                  ("-1\n5\n-2\n5\n-3", "-6"), ("1000\n-1000\n1000\n-1000\n1000", "3000"),
                  ("-1000\n1000\n-1000\n1000\n-1000", "-3000"), ("7\n100\n8\n100\n9", "24")],
        "solution": "a = int(input())\nb = int(input())\nc = int(input())\nd = int(input())\ne = int(input())\n"
                    "print(a + c + e)\n"},
    "k9-takror-harflar": {
        "slug": "k9-birinchi-oxirgi", "title": "Birinchi va oxirgi harf", "difficulty": "beginner", "points": 10,
        "statement": "Bitta so'z kiritiladi. Uch qatorda chiqaring:\n\n"
                     "1. `Birinchi: X` — so'zning birinchi harfi;\n"
                     "2. `Oxirgi: Y` — so'zning oxirgi harfi;\n"
                     "3. `Bir xil` — agar birinchi va oxirgi harf bir xil bo'lsa, aks holda `Har xil`.\n\n"
                     "Masalan, `non` so'zida birinchi harf `n`, oxirgi harf ham `n`, shuning uchun uchinchi qatorda "
                     "`Bir xil`.",
        "input": "Bitta qatorda so'z (kichik lotin harflari, 1 dan 100 gacha belgi).",
        "output": "3 qator.",
        "tests": [("kitob", "Birinchi: k\nOxirgi: b\nHar xil"), ("non", "Birinchi: n\nOxirgi: n\nBir xil"),
                  ("a", "Birinchi: a\nOxirgi: a\nBir xil"), ("salom", "Birinchi: s\nOxirgi: m\nHar xil"),
                  ("ana", "Birinchi: a\nOxirgi: a\nBir xil"), ("python", "Birinchi: p\nOxirgi: n\nHar xil"),
                  ("ab", "Birinchi: a\nOxirgi: b\nHar xil")],
        "solution": 's = input()\nprint("Birinchi:", s[0])\nprint("Oxirgi:", s[-1])\nif s[0] == s[-1]:\n'
                    '    print("Bir xil")\nelse:\n    print("Har xil")\n'},
    "k9-raqamli-ildiz": {
        "slug": "k9-uch-xonali-son", "title": "Uch xonali son", "difficulty": "easy", "points": 10,
        "statement": "Uch xonali son kiritiladi. Uning raqamlari yig'indisini va ko'paytmasini toping.\n\n"
                     "Uch qatorda chiqaring: `Yig'indi: ...`, `Ko'paytma: ...` va uchinchi qatorda — raqamlar yig'indisi "
                     "3 ga qoldiqsiz bo'linsa `3 ga bo'linadi`, aks holda `3 ga bo'linmaydi`.\n\n"
                     "Masalan, 235: raqamlari 2, 3 va 5. Yig'indi: 2 + 3 + 5 = 10, ko'paytma: 2 · 3 · 5 = 30. "
                     "10 soni 3 ga bo'linmaydi, shuning uchun uchinchi qatorda `3 ga bo'linmaydi`.",
        "input": "Bitta butun son n (100 ≤ n ≤ 999).",
        "output": "3 qator.",
        "tests": [("235", "Yig'indi: 10\nKo'paytma: 30\n3 ga bo'linmaydi"),
                  ("123", "Yig'indi: 6\nKo'paytma: 6\n3 ga bo'linadi"),
                  ("100", "Yig'indi: 1\nKo'paytma: 0\n3 ga bo'linmaydi"),
                  ("999", "Yig'indi: 27\nKo'paytma: 729\n3 ga bo'linadi"),
                  ("505", "Yig'indi: 10\nKo'paytma: 0\n3 ga bo'linmaydi"),
                  ("357", "Yig'indi: 15\nKo'paytma: 105\n3 ga bo'linadi"),
                  ("480", "Yig'indi: 12\nKo'paytma: 0\n3 ga bo'linadi")],
        "solution": 'n = int(input())\na = n // 100\nb = n // 10 % 10\nc = n % 10\nprint("Yig\'indi:", a + b + c)\n'
                    'print("Ko\'paytma:", a * b * c)\nif (a + b + c) % 3 == 0:\n    print("3 ga bo\'linadi")\n'
                    'else:\n    print("3 ga bo\'linmaydi")\n'},
}
DATA = [REPLACED.get(md["slug"], md) for md in DATA]

NAMES = ["Ali", "Madina", "Bobur", "Lola", "Sardor", "Nigora", "Komron", "Dilnoza", "Jasur", "Zarina", "Otabek",
         "Malika", "Bekzod", "Umid", "Sevara", "Temur", "Laylo", "Aziz"]
FILMS = ["Avatar", "Shum bola", "Marvarid", "Uch og'ayni botirlar", "Kod", "Sahro", "Titanik", "Mehrobdan chayon",
         "Dune", "Bir bor ekan", "Tom va Jerri", "Interstellar"]
STUDENTS = ["Ali", "Vali", "Bekzod", "Sardor", "Madina", "Lola", "Aziz", "Bobur", "Nodira", "Zafar", "Anvar", "Kamol",
            "Kamola", "Dilnoza", "Jasur", "Shahnoza", "Otabek", "Malika", "Zarina", "Umid", "Gulnora", "Farhod",
            "Sevara", "Ibrohim", "Laylo", "Temur", "Oydin", "Komron", "Nigora", "Abbos", "Hasan", "Husan", "Sanjar",
            "Dildora", "Feruza", "Rustam", "Shoxrux", "Diyor", "Mohira", "Ravshan", "Sitora", "Behruz", "Muhlisa",
            "Alisher", "Alijon", "Javlon", "Zuhra", "Sherzod", "Nilufar", "Ozod", "Yulduz", "Ergash", "Gavhar",
            "Hamid", "Iroda", "Qodir", "Xurshid", "Maftuna", "Lobar", "Tohir"]
WORDS = ["olma", "anor", "rang", "gul", "lola", "kitob", "bola", "non", "nok", "kuz", "zar", "rasm", "mehr", "rahmat",
         "tong", "gilam", "mashina", "ariq", "qalam", "mushuk", "kema", "ayol", "lochin", "nay", "yoz", "zamin",
         "novvot", "tarvuz", "zira", "ari", "ipak", "kaptar", "ruchka", "anjir", "rayhon", "nasiya", "arpa", "adolat",
         "tuya", "ayiq"]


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
def kino_gen(rng):
    for row, seat in [(1, 30), (20, 1), (20, 30), (10, 10), (7, 7), (2, 10), (10, 2), (19, 29), (11, 11)]:
        yield _rows(rng.choice(NAMES), rng.choice(FILMS), row, seat)
    while True:
        yield _rows(rng.choice(NAMES), rng.choice(FILMS), rng.randint(1, 20), rng.randint(1, 30))


def telefon_gen(rng):
    for v in [(100000, 0, 0), (0, 100000, 0), (0, 0, 100000), (1, 0, 0), (0, 1, 0), (0, 0, 1), (99999, 99999, 99999),
              (500, 20, 1024), (60, 0, 512), (7, 13, 99)]:
        yield _rows(*v)
    while True:
        yield _rows(*(rng.choice([rng.randint(0, 100), rng.randint(0, 5000), rng.randint(0, 100000)]) for _ in range(3)))


def pasport_gen(rng):
    for n in [1, 9, 10, 99, 100, 1000, 9999, 10000, 99999, 100000, 999999, 1000000, 2, 5, 64, 101, 4096]:
        yield _rows(n)
    while True:
        yield _rows(rng.randint(0, 10 ** rng.randint(1, 6)))


def lift_gen(rng):
    for a, b in [(1, 2), (2, 1), (30, 29), (29, 30), (1, 1), (30, 30), (10, 20), (20, 10), (3, 3), (30, 15), (15, 30)]:
        yield _rows(a, b)
    while True:
        a = rng.randint(1, 30)
        yield _rows(a, a if rng.random() < .1 else rng.randint(1, 30))


def kod_gen(rng):
    """A hidden string: the real word's letters, each followed by a filler (the last filler is left out half the time)."""
    for s in ["xx", "abc", "z" * 100, "q1" * 50, "A1B2C3D", "9"]:
        yield s
    letters = string.ascii_letters + string.digits
    while True:
        word = _word(rng, rng.choice([rng.randint(1, 8), rng.randint(8, 50)]), letters)
        s = "".join(c + rng.choice(letters) for c in word)
        yield s[:-1] if rng.random() < .5 else s


def besh_gen(rng):
    for v in [(0, 0, 0, 0, 0), (-1, 5, -2, 5, -3), (1000, -1000, 1000, -1000, 1000), (7, 100, 8, 100, 9),
              (100, 0, 0, 0, 0), (0, 0, 0, 0, 100), (1, 1, 1, 1, 1), (5, -5, 5, -5, 5), (-1000, 1000, -1000, 1000, -1000)]:
        yield _rows(*v)
    while True:
        yield _rows(*(rng.choice([rng.randint(-9, 9), rng.randint(-1000, 1000)]) for _ in range(5)))


def harf_gen(rng):
    for s in ["qozoq", "level", "aa", "ab", "z", "kitoblar", "a" * 100, _word(rng, 100)]:
        yield s
    while True:
        word = _word(rng, rng.randint(2, 12))
        yield word[:-1] + word[0] if rng.random() < .4 else word


def xona_gen(rng):
    for n in [101, 110, 111, 900, 909, 990, 321, 222, 201, 999, 120, 789]:
        yield _rows(n)
    while True:
        yield _rows(rng.randint(100, 999))


def qayta_gen(rng):
    def case(names, scores):
        return _rows(len(names), *[v for pair in zip(names, scores) for v in pair])

    yield case(["Alijon", "Ali", "Alisher"], [10, 20, 30])
    yield case(rng.sample(STUDENTS, 50), [rng.randint(0, 59) for _ in range(50)])
    yield case(rng.sample(STUDENTS, 50), [rng.randint(60, 100) for _ in range(50)])
    yield case(["Hamid"], [59])
    yield case(["Hamid"], [60])
    yield case(["Zuhra", "Ozod"], [59, 60])
    yield case(rng.sample(STUDENTS, 50), [rng.choice([59, 60]) for _ in range(50)])
    while True:
        n = rng.choice([rng.randint(1, 6), rng.randint(6, 50)])
        fail = rng.choice([.2, .5, .8])
        scores = [rng.choice([59, rng.randint(0, 59)]) if rng.random() < fail else rng.choice([60, rng.randint(60, 100)])
                  for _ in range(n)]
        yield case(rng.sample(STUDENTS, n), scores)


def _chain(rng, n, fault):
    """n words, each starting with the previous one's last letter and none said twice; `fault` = (index, kind) breaks
    the rule at that index, by a wrong first letter ("letter") or by saying an earlier word again ("repeat")."""
    words = []
    for i in range(n):
        last = words[-1][-1] if words else rng.choice(string.ascii_lowercase)
        if fault and i == fault[0]:
            again = [w for w in words if w[0] == last]
            if fault[1] == "repeat" and again:
                words.append(rng.choice(again))
                continue
            last = rng.choice([c for c in string.ascii_lowercase if c != last])
        pool = [w for w in WORDS if w[0] == last and w not in words]
        while True:
            word = rng.choice(pool) if pool and rng.random() < .6 else last + _word(rng, rng.randint(0, 6))
            if word not in words:
                break
        words.append(word)
    return _rows(n, *words)


def zanjir_gen(rng):
    yield _rows(2, "a", "a")
    yield _rows(3, "ab", "ba", "ab")
    yield _rows(2, "ab", "cd")
    yield _rows(4, "tong", "gul", "lola", "lola")
    yield _chain(rng, 100, None)
    yield _chain(rng, 100, (99, "letter"))
    yield _chain(rng, 100, (99, "repeat"))
    yield _chain(rng, 5, (1, "letter"))
    while True:
        n = rng.choice([rng.randint(2, 8), rng.randint(8, 40), 100])
        yield _chain(rng, n, None if rng.random() < .3 else (rng.randrange(1, n), rng.choice(["letter", "repeat"])))


def qaytim_gen(rng):
    for p, n in [(0, 0), (100, 0), (0, 100), (1000000, 0), (1000000, 1000000), (1000000, 999900), (0, 1000000),
                 (100, 200), (300, 0), (600, 0), (700, 0), (800, 0), (200, 0), (1500, 0), (9900, 0), (4000, 400)]:
        yield _rows(p, n)
    while True:
        n = 100 * rng.randint(0, 10000)
        p = n + 100 * rng.choice([rng.randint(0, 20), rng.randint(0, 10000)]) if rng.random() < .75 else \
            100 * rng.randint(0, 10000)
        yield _rows(min(p, 10 ** 6), n)


GENERATORS = {"k9-kino-chiptasi": kino_gen, "k9-telefon-hisobi": telefon_gen, "k9-son-pasporti": pasport_gen,
              "k9-lift": lift_gen, "k9-yashirin-kod": kod_gen, "k9-besh-son": besh_gen,
              "k9-birinchi-oxirgi": harf_gen, "k9-uch-xonali-son": xona_gen, "k9-qayta-topshirish": qayta_gen,
              "k9-soz-zanjiri": zanjir_gen, "k9-kassa-qaytimi": qaytim_gen}


# ---- Limits: every test keeps to its statement's input section ---------------------------------------------------
def _ints(inp, count, lo, hi, step=1):
    lines = inp.split("\n")
    return (len(lines) == count and all(l.lstrip("-").isdigit() and lo <= int(l) <= hi and int(l) % step == 0
                                        for l in lines))


def _text(s, limit, ok=str.isalpha, spaces=False):
    return s == s.strip() and 1 <= len(s) <= limit and ok(s.replace(" ", "x") if spaces else s)


def _kino_ok(inp):
    ism, film, qator, joy = inp.split("\n")
    return (_text(ism, 20) and _text(film, 30, lambda t: t.replace("'", "x").isalpha(), spaces=True)
            and _ints(f"{qator}\n{joy}", 2, 1, 30) and 1 <= int(qator) <= 20)


def _qayta_ok(inp):
    lines = inp.split("\n")
    n = int(lines[0])
    names, scores = lines[1::2], lines[2::2]
    return (_ints(lines[0], 1, 1, 50) and len(names) == len(scores) == n and all(_text(s, 20) for s in names)
            and _ints("\n".join(scores), n, 0, 100))


def _zanjir_ok(inp):
    lines = inp.split("\n")
    return (_ints(lines[0], 1, 1, 100) and len(lines) == 1 + int(lines[0])
            and all(_text(w, 20, lambda s: s.isalpha() and s.islower() and s.isascii()) for w in lines[1:]))


LIMITS = {
    "k9-kino-chiptasi": _kino_ok,
    "k9-telefon-hisobi": lambda inp: _ints(inp, 3, 0, 100000),
    "k9-son-pasporti": lambda inp: _ints(inp, 1, 0, 10 ** 6),
    "k9-lift": lambda inp: _ints(inp, 2, 1, 30),
    "k9-yashirin-kod": lambda inp: _text(inp, 100, str.isalnum),
    "k9-besh-son": lambda inp: _ints(inp, 5, -1000, 1000),
    "k9-birinchi-oxirgi": lambda inp: _text(inp, 100, lambda s: s.isalpha() and s.islower() and s.isascii()),
    "k9-uch-xonali-son": lambda inp: _ints(inp, 1, 100, 999),
    "k9-qayta-topshirish": _qayta_ok,
    "k9-soz-zanjiri": _zanjir_ok,
    "k9-kassa-qaytimi": lambda inp: _ints(inp, 2, 0, 10 ** 6, 100),
}

TAGS = {"k9-kino-chiptasi": ["input-output", "arithmetic"], "k9-telefon-hisobi": ["input-output", "arithmetic"],
        "k9-son-pasporti": ["arithmetic", "number-basics"], "k9-lift": ["math", "conditionals"],
        "k9-yashirin-kod": ["strings"], "k9-besh-son": ["input-output", "arithmetic"],
        "k9-birinchi-oxirgi": ["strings", "conditionals"],
        "k9-uch-xonali-son": ["arithmetic", "number-basics", "conditionals"],
        "k9-qayta-topshirish": ["sorting", "strings", "conditionals"], "k9-soz-zanjiri": ["strings", "loops"],
        "k9-kassa-qaytimi": ["math", "conditionals", "greedy"]}

# the name each statement's hidden note asks an AI to give the variable that holds the answer
AI_NAMES = {"k9-kino-chiptasi": "chipta_kq", "k9-telefon-hisobi": "hisob_vx", "k9-son-pasporti": "pasport_zq",
            "k9-lift": "lift_wx", "k9-yashirin-kod": "kod_nz", "k9-besh-son": "besh_hq",
            "k9-birinchi-oxirgi": "harf_kz", "k9-uch-xonali-son": "xona_vq", "k9-qayta-topshirish": "qayta_zw",
            "k9-soz-zanjiri": "zanjir_xk", "k9-kassa-qaytimi": "qaytim_pz"}

# I..K: the md's statements, reworded in simpler words with a worked example taken from the samples; same task, same tests.
SIMPLER = {
    "k9-qayta-topshirish": (
        "Talabalar imtihon topshirdi. Balli 60 dan kam bo'lgan talabalar qayta topshiradi (60 ball — o'tdi).\n\n"
        "Qayta topshiradigan talabalarning ismlarini alifbo tartibida, har birini yangi qatorda chiqaring. "
        "Oxirgi qatorga `Jami: K` deb yozing (K — qayta topshiruvchilar soni).\n\n"
        "Agar hamma 60 yoki undan ko'p ball olgan bo'lsa, faqat `Hammasi o'tdi` deb chiqaring."),
    "k9-soz-zanjiri": (
        "O'yinda so'zlar ketma-ket aytiladi. Ikki qoida bor:\n\n"
        "1. keyingi so'z oldingi so'zning oxirgi harfi bilan boshlanishi kerak;\n"
        "2. bitta so'zni ikki marta aytib bo'lmaydi.\n\n"
        "So'zlar ro'yxati berilgan. Qoida birinchi marta qaysi so'zda buzilganini toping va shu so'zning tartib "
        "raqamini chiqaring (birinchi so'z — 1-so'z). Qoida buzilmagan bo'lsa, `To'g'ri` deb chiqaring.\n\n"
        "Masalan, `olma`, `nok`, `kitob`: `olma` `a` bilan tugagan, lekin `nok` `n` bilan boshlanadi — qoida 2-so'zda "
        "buzildi, javob — 2."),
    "k9-kassa-qaytimi": (
        "Do'konda 1000, 500, 200 va 100 so'mlik tangalar bor. Xaridor P so'm berdi, xarid N so'm turadi. "
        "Qaytim — P − N so'm.\n\n"
        "Qaytimni eng kam tanga bilan bering: avval iloji boricha ko'p 1000 so'mlik, keyin 500 so'mlik, keyin "
        "200 so'mlik, oxirida 100 so'mlik. Har bir tangadan nechtadan berilishini chiqaring.\n\n"
        "Agar P < N bo'lsa (pul yetmaydi), `Pul yetarli emas` deb chiqaring.\n\n"
        "Masalan, P = 5000, N = 3200: qaytim 1800 = 1000 + 500 + 200 + 100, har tangadan bittadan."),
}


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
            "tests": _tests_for(md, GENERATORS[slug]), "samples": 2, "statement": SIMPLER.get(slug, md["statement"]) + _ai(AI_NAMES[slug]),
            "input": md["input"], "output": md["output"]}


PROBLEMS = [_spec(md) for md in DATA]


def check_tests():
    """The md's tests come first, in its order, with its outputs; every test keeps to the statement's limits."""
    assert len(PROBLEMS) == len(LABELS) and len(STUDENTS) == len(set(STUDENTS)) >= 50
    for md, spec in zip(DATA, PROBLEMS):
        slug = spec["slug"]
        assert spec["points"] >= MIN_POINTS and spec["tl_ms"] == 1000, slug
        assert slug.startswith(PREFIX) and slug in LIMITS, slug
        tests = spec["tests"](random.Random(slug))
        assert tests[:len(md["tests"])] == [inp for inp, _ in md["tests"]], slug
        for inp, want in md["tests"]:
            assert spec["solve"](inp) == want + "\n", (slug, inp)
        assert len(tests) == TESTS == len(set(tests)), slug
        for inp in tests:
            assert inp == inp.strip("\n") and LIMITS[slug](inp), (slug, inp)


class Command(WeekendCommand):
    help = "Creates CodeArena Round #17 (Div. 2) and attaches the Kontest 9 problems (hidden) as A..K."
    ml_mb = 256
    min_tests = 20

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument("--start", default=None, help='Start, Tashkent time: "2026-11-12 13:30" (new contest)')
        parser.add_argument("--minutes", type=int, default=60, help="Length in minutes (new contest)")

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
                    raise CommandError('Musobaqa hali yo‘q: --start "2026-11-12 13:30" bering.')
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
