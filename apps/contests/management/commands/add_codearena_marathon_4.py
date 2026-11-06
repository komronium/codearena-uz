"""CodeArena Marathon #4: Marathon #2's format (rated, 120-minute personal clock, Codeforces scoring) with a theme: all ten hidden
problems are about numbers and arrays, from the number of boxes for a pile of gifts to the deciding J (the best consecutive
stretch of profits). Easy throughout: every problem is a few lines, one small trap each (n = 1, equal values, negative numbers,
sums past 32 bits, a pair counted twice). None repeats a problem already on the portal.

Every expected output comes from a reference solution here, never typed by hand. Safe to re-run: problems that
already exist (by slug) are reused, not duplicated.

    python manage.py add_codearena_marathon_4 --start "2026-11-07 08:00" --end "2026-11-09 08:00" [--minutes 120]
        [--author admin] [--dry-run]
"""
from collections import Counter

from apps.contests.management.commands.add_codearena_marathon_1 import _arr, _size, _uniq
from apps.contests.management.commands.add_codearena_marathon_2 import Command as MarathonCommand
from apps.contests.management.commands.add_weekend_contest_1 import _lines

TITLE = "CodeArena Marathon #4"
BADGE = "Marathon #4"
DESCRIPTION = """**Marafon #4: 10 ta masala, sizga 120 daqiqa.** Bu safar masalalarning hammasi **sonlar va massivlar** ustida. Musobaqa bir necha kun ochiq, lekin vaqtingiz — **«Boshlash» tugmasini bosgan paytdan 120 daqiqa**. Qulay paytda boshlang, soat to‘xtamaydi va qayta boshlanmaydi.

- **Reytingli**: natija reytingingizga ta’sir qiladi. Reyting musobaqa tugagach hisoblanadi.
- Masalalar «Boshlash»dan keyin ochiladi. Natijalar jadvali musobaqa tugagach ochiladi: hamma o‘z vaqtida boshlaydi, shuning uchun boshqalarning natijasi oldindan ko‘rinmaydi.
- **Codeforces qoidasi**: masala bahosi sizning soatingiz o‘tishi bilan kamayadi (120 daqiqa oxirida taxminan yarmigacha), har bir noto‘g‘ri urinish **−50 ball**, lekin baho boshlang‘ich bahoning 30% idan pastga tushmaydi. Vaqt «Boshlash»dan hisoblanadi. Birinchi testda xato qilish jarima bermaydi.
- **Nishon**: kamida bitta masala yechgan har bir ishtirokchi profiliga «Marathon #4» nishoni qo‘shiladi, birinchi uchtalikka — medal.
- Halollik qoidalari amal qiladi: kod o‘zingizniki bo‘lsin; masalalarni va yechimlarni boshqalarga yubormang, AI yoki boshqa birovning yechimi taqiqlanadi. Shubhali yechimlar diskvalifikatsiyaga olinadi."""


def _ints(inp):
    return list(map(int, inp.split()))


def _array_case(a) -> str:
    return f"{len(a)}\n{_arr(a)}"


def _random_array(rng, n, lo, hi):
    return [rng.randint(lo, hi) for _ in range(n)]


# ---- A. Juda oson: sovg‘a qutilari -------------------------------------------------------
def gift_solve(inp):
    n, k = _ints(inp)
    return _lines((n + k - 1) // k)


def gift_tests(rng):
    tests = ["10 3", "7 7", "1 1", "1 5", "1000000000 1", "1000000000 1000000000", "1000000000 999999999", "999999999 2",
             "6 3", "9 4", "100 100", "100 99", "2 1", "3 2", "5 10", "1000000000 3"]
    for _ in range(14):
        tests.append(f"{rng.choice([rng.randint(1, 50), rng.randint(1, 10**9)])} {rng.choice([rng.randint(1, 20), rng.randint(1, 10**9)])}")
    return _uniq(tests)


# ---- B. Juda oson: eng katta farq --------------------------------------------------------
def spread_solve(inp):
    _, *a = _ints(inp)
    return _lines(max(a) - min(a))


def spread_tests(rng):
    tests = [_array_case(a) for a in ([3, 9, 1, 7, 4], [5], [7, 7, 7], [0, 1000], [1000, 0], [0] * 5, [1000] * 100,
                                      list(range(100)), [5, 4, 3, 2, 1], [10, 500, 10])]
    for _ in range(14):
        tests.append(_array_case(_random_array(rng, rng.choice([2, 3, 5, 10, 30, 100]), 0, rng.choice([5, 1000]))))
    tests.append(_array_case(_random_array(rng, 100, 0, 1000)))
    return _uniq(tests)


# ---- C. Oson: juft o‘rinlar ---------------------------------------------------------------
def even_seats_solve(inp):
    _, *a = _ints(inp)
    return _lines(sum(a[1::2]))


def even_seats_tests(rng):
    tests = [_array_case(a) for a in ([1, 2, 3, 4, 5], [9], [7, 8], [1000] * 100, [1] * 100, [1, 1000, 1, 1000], [5, 5, 5],
                                      list(range(1, 101)), [3, 1], [1000, 1, 1000])]
    for _ in range(14):
        tests.append(_array_case(_random_array(rng, rng.choice([1, 2, 3, 4, 7, 20, 99, 100]), 1, rng.choice([9, 1000]))))
    return _uniq(tests)


# ---- D. Oson: noyob sonlar ----------------------------------------------------------------
def distinct_solve(inp):
    _, *a = _ints(inp)
    return _lines(len(set(a)))


def distinct_tests(rng):
    tests = [_array_case(a) for a in ([1, 2, 2, 3, 3, 3], [4], [5, 5, 5, 5], [1, 2, 3, 4, 5], [10**9, 10**9, 1],
                                      [1, 1000000000], list(range(1, 101)), [7] * 100, [1, 2, 1, 2, 1, 2])]
    for _ in range(15):
        n = rng.choice([2, 3, 5, 10, 40, 100])
        pool = [rng.randint(1, 10**9) for _ in range(rng.randint(1, n))]
        tests.append(_array_case([rng.choice(pool) for _ in range(n)]))
    tests.append(_array_case(_random_array(rng, 100, 1, 10**9)))
    return _uniq(tests)


# ---- E. Oson: juft juftliklar -------------------------------------------------------------
def even_pairs_solve(inp):
    _, *a = _ints(inp)
    return _lines(sum(1 for x, y in zip(a, a[1:]) if (x + y) % 2 == 0))


def even_pairs_tests(rng):
    tests = [_array_case(a) for a in ([1, 3, 2, 4], [7], [-1, 1, -3], [2, 4, 6, 8], [1, 2, 3, 4, 5], [1, 1], [1, 2],
                                      [-10**9, 10**9], [10**9, -10**9 + 1], [0, 0, 0], [-7, -8, -9])]
    tests.append(_array_case([1] * 100000))
    tests.append(_array_case([i % 2 for i in range(100000)]))
    for _ in range(12):
        n = _size(rng, 6, 300, 3000)
        tests.append(_array_case(_random_array(rng, n, -rng.choice([5, 10**9]), rng.choice([5, 10**9]))))
    return _uniq(tests)


# ---- F. Oson: ko‘tarilish -----------------------------------------------------------------
def climb_solve(inp):
    _, *a = _ints(inp)
    best = run = 1
    for x, y in zip(a, a[1:]):
        run = run + 1 if y > x else 1
        best = max(best, run)
    return _lines(best)


def climb_tests(rng):
    tests = [_array_case(a) for a in ([1, 2, 2, 3, 4, 5], [5, 5, 5], [9], [1, 2, 3, 4, 5], [5, 4, 3, 2, 1], [1, 3, 2, 4, 6, 8],
                                      [10**9 - 1, 10**9], [1, 1000000000], [2, 1, 2, 1, 2, 3], [4, 5, 5, 6, 7, 8, 1])]
    tests.append(_array_case(list(range(1, 100001))))
    tests.append(_array_case([10**9] * 100000))
    for _ in range(12):
        n = _size(rng, 8, 300, 3000)
        a = []
        while len(a) < n:  # runs of rising values, broken by a fall or a tie
            start = rng.randint(1, 10**8)
            a += [start + 7 * i for i in range(rng.randint(1, 12))]
            if rng.random() < 0.5 and a:
                a.append(a[-1])
        tests.append(_array_case(a[:n]))
    return _uniq(tests)


# ---- G. Oson-o‘rta: yetishmayotgan son ----------------------------------------------------
def mex_solve(inp):
    _, *a = _ints(inp)
    seen, m = set(a), 0
    while m in seen:
        m += 1
    return _lines(m)


def mex_tests(rng):
    tests = [_array_case(a) for a in ([0, 1, 2, 4, 5], [1, 2, 3], [0, 0, 0, 0], [0], [5], [1], [0, 1, 2, 3], [3, 2, 1, 0, 0],
                                      [10**9, 0, 1], [10**9], [2, 0, 1, 1, 4, 3])]
    perm = list(range(100000))
    rng.shuffle(perm)
    tests.append(_array_case(perm))  # answer 100000: a count past the numbers listed
    tests.append(_array_case(list(range(1, 100001))))  # answer 0
    for _ in range(12):
        n = _size(rng, 8, 300, 3000)
        top = rng.choice([n, n + 3, 2 * n])
        a = [rng.randint(0, top) for _ in range(n)]
        if rng.random() < 0.4:
            a = list(range(n)); rng.shuffle(a)
            a[rng.randrange(n)] = rng.randint(n, 10**9)
        tests.append(_array_case(a))
    return _uniq(tests)


# ---- H. O‘rta: qismlar yig‘indisi ---------------------------------------------------------
def range_sums_solve(inp):
    lines = inp.strip().splitlines()
    n, q = map(int, lines[0].split())
    a = list(map(int, lines[1].split()))
    prefix = [0]
    for x in a:
        prefix.append(prefix[-1] + x)
    out = []
    for line in lines[2:2 + q]:
        l, r = map(int, line.split())
        out.append(prefix[r] - prefix[l - 1])
    return _lines(*out)


def _sums_case(a, queries) -> str:
    return f"{len(a)} {len(queries)}\n{_arr(a)}\n" + "\n".join(f"{l} {r}" for l, r in queries)


def range_sums_tests(rng):
    tests = [
        _sums_case([1, 2, 3, 4, 5], [(1, 5), (2, 3), (4, 4)]),
        _sums_case([-10**9] * 3, [(1, 3)]),
        _sums_case([7], [(1, 1)]),
        _sums_case([5, -5, 5, -5], [(1, 2), (1, 4), (2, 4), (3, 3)]),
        _sums_case([10**9] * 10, [(1, 10), (5, 6), (1, 1)]),
        _sums_case([0, 0, 0], [(1, 3), (2, 2)]),
    ]
    big = [rng.choice([-10**9, 10**9]) for _ in range(100000)]
    tests.append(_sums_case(big, [(1, 100000)] * 50 + [(rng.randint(1, 50000), rng.randint(50000, 100000)) for _ in range(99950)]))
    for _ in range(14):
        n = _size(rng, 6, 300, 3000)
        q = _size(rng, 4, 200, 3000)
        a = _random_array(rng, n, -rng.choice([10, 10**9]), rng.choice([10, 10**9]))
        queries = []
        for _ in range(q):
            l = rng.randint(1, n)
            queries.append((l, rng.randint(l, n)))
        tests.append(_sums_case(a, queries))
    return _uniq(tests)


# ---- I. O‘rta: juftliklar soni ------------------------------------------------------------
def pairs_solve(inp):
    first, second = inp.strip().splitlines()[:2]
    _, k = map(int, first.split())
    counts = Counter(map(int, second.split()))
    total = 0
    for v, c in counts.items():
        w = k - v
        if w < v:
            continue
        total += c * (c - 1) // 2 if w == v else c * counts.get(w, 0)
    return _lines(total)


def _pairs_case(k, a) -> str:
    return f"{len(a)} {k}\n{_arr(a)}"


def pairs_tests(rng):
    tests = [_pairs_case(6, [1, 5, 3, 3, 3]), _pairs_case(4, [2, 2, 2, 2]), _pairs_case(10, [1, 2, 3]), _pairs_case(2, [1, 1]),
             _pairs_case(3, [1, 2]), _pairs_case(2 * 10**9, [10**9, 10**9]), _pairs_case(10**9, [10**9]),
             _pairs_case(5, [1, 4, 2, 3, 1, 4]), _pairs_case(7, [3, 4, 3, 4, 3, 4])]
    tests.append(_pairs_case(2, [1] * 100000))  # 4 999 950 000 pairs: past 32 bits
    tests.append(_pairs_case(2 * 10**9, [10**9] * 100000))
    tests.append(_pairs_case(100001, list(range(1, 100001))))
    for _ in range(12):
        n = _size(rng, 6, 300, 3000)
        pool = [rng.randint(1, rng.choice([6, 50, 10**9])) for _ in range(rng.randint(1, 8))]
        a = [rng.choice(pool) if rng.random() < 0.7 else rng.randint(1, 10**9) for _ in range(n)]
        k = rng.choice([a[0] + a[-1], 2 * a[0], rng.randint(2, 2 * 10**9), a[rng.randrange(n)] + rng.choice(pool)])
        tests.append(_pairs_case(min(max(k, 1), 2 * 10**9), a))
    return _uniq(tests)


# ---- J. O‘rta, hal qiluvchi: eng katta yig‘indi -------------------------------------------
def best_stretch_solve(inp):
    _, *a = _ints(inp)
    best = cur = a[0]
    for x in a[1:]:
        cur = max(x, cur + x)
        best = max(best, cur)
    return _lines(best)


def best_stretch_tests(rng):
    tests = [_array_case(a) for a in ([-1, -2, -3, -4, -5], [-2, 1, -3, 4, -1, 2, 1, -5, 4], [-7], [5, -10, 4], [3], [1, 2, 3],
                                      [-5, 8], [8, -5], [-3, -1, -2], [0, 0, 0], [0, -1, 0], [10**9, -10**9, 10**9],
                                      [-10**9] * 5)]
    tests.append(_array_case([10**9] * 200000))  # 2 * 10^14: past 32 bits
    tests.append(_array_case([-10**9] * 200000))
    tests.append(_array_case([(-1) ** i * 10**9 for i in range(200000)]))
    for _ in range(12):
        n = _size(rng, 8, 400, 5000)
        tests.append(_array_case(_random_array(rng, n, -rng.choice([5, 10**9]), rng.choice([-1, 3, 10**9]) if rng.random() < 0.5 else 10**9)))
    return _uniq(tests)


PROBLEMS = [
    {
        "slug": "cam4-sovga-qutilari", "title": "Sovg‘a qutilari", "difficulty": "beginner", "points": 250,
        "tags": ["arithmetic", "math"], "solve": gift_solve, "tests": gift_tests, "samples": 2,
        "statement": ("Bayram arafasida do‘konda $n$ ta sovg‘a bor. Ularni qutilarga joylashadi: har bir qutiga "
                      "**ko‘pi bilan $k$ ta** sovg‘a sig‘adi. Birorta sovg‘a ham qutidan tashqarida qolmasligi kerak.\n\n"
                      "Kamida nechta quti kerak bo‘ladi?"),
        "input": "Bitta qatorda ikkita butun son: $n$ va $k$ ($1 \\le n, k \\le 10^9$).",
        "output": "Bitta butun son: kerakli qutilarning eng kam soni.",
    },
    {
        "slug": "cam4-eng-katta-farq", "title": "Eng katta farq", "difficulty": "beginner", "points": 250,
        "tags": ["arrays", "for-loop"], "solve": spread_solve, "tests": spread_tests, "samples": 2,
        "statement": ("Do‘konda $n$ ta mahsulotning narxi (so‘mda) yozib olindi. Savdo bo‘limi boshlig‘i eng qimmat va eng "
                      "arzon mahsulot narxlari **orasidagi farqni** bilmoqchi.\n\n"
                      "Bu farqni toping. Agar mahsulot bitta bo‘lsa, farq $0$."),
        "input": ("* Birinchi qatorda mahsulotlar soni $n$ ($1 \\le n \\le 100$) beriladi.\n"
                  "* Ikkinchi qatorda $n$ ta butun son $p_1, \\ldots, p_n$ ($0 \\le p_i \\le 1000$) bo‘shliq bilan "
                  "ajratilgan holda beriladi (bepul mahsulotlar ham bor)."),
        "output": "Bitta butun son: eng katta va eng kichik narx farqi.",
    },
    {
        "slug": "cam4-juft-orinlar", "title": "Juft o‘rinlar", "difficulty": "beginner", "points": 350,
        "tags": ["arrays", "for-loop"], "solve": even_seats_solve, "tests": even_seats_tests, "samples": 2,
        "statement": ("Kinoteatr qatorida $n$ ta o‘rindiq bor, ular $1$ dan $n$ gacha raqamlangan. $i$-o‘rindiqdagi "
                      "tomoshabin $a_i$ so‘m to‘laydi.\n\n"
                      "Nazoratchi faqat **juft raqamli** o‘rindiqlardagi ($2$-, $4$-, $6$-, $\\ldots$) tomoshabinlarning "
                      "to‘lovini yig‘adi. U jami necha so‘m yig‘adi?"),
        "input": ("* Birinchi qatorda o‘rindiqlar soni $n$ ($1 \\le n \\le 100$) beriladi.\n"
                  "* Ikkinchi qatorda $n$ ta butun son $a_1, \\ldots, a_n$ ($1 \\le a_i \\le 1000$) bo‘shliq bilan "
                  "ajratilgan holda beriladi."),
        "output": "Bitta butun son: juft raqamli o‘rindiqlardan yig‘ilgan jami summa. Bitta o‘rindiq bo‘lsa, $0$.",
    },
    {
        "slug": "cam4-noyob-sonlar", "title": "Noyob sonlar", "difficulty": "easy", "points": 400,
        "tags": ["arrays", "sorting"], "solve": distinct_solve, "tests": distinct_tests, "samples": 2,
        "statement": ("Kutubxonachi $n$ ta kitobning inventar raqamini yozib oldi, lekin ba’zi kitoblar ikki-uch marta "
                      "sanalib qolgan.\n\n"
                      "Ro‘yxatda nechta **har xil** raqam bor?"),
        "input": ("* Birinchi qatorda yozuvlar soni $n$ ($1 \\le n \\le 100$) beriladi.\n"
                  "* Ikkinchi qatorda $n$ ta butun son $a_1, \\ldots, a_n$ ($1 \\le a_i \\le 10^9$) bo‘shliq bilan "
                  "ajratilgan holda beriladi."),
        "output": "Bitta butun son: turli raqamlar soni.",
    },
    {
        "slug": "cam4-juft-juftliklar", "title": "Juft juftliklar", "difficulty": "easy", "points": 500,
        "tags": ["arrays", "math"], "solve": even_pairs_solve, "tests": even_pairs_tests, "samples": 2,
        "statement": ("Qatorda $n$ ta son yozilgan. Yonma-yon turgan ikkita son (ya’ni $i$-son va $(i+1)$-son) "
                      "**yig‘indisi juft** bo‘lsa, bunday juftlikni *chiroyli* deymiz.\n\n"
                      "Qatorda nechta chiroyli juftlik bor? Sonlar manfiy ham bo‘lishi mumkin."),
        "input": ("* Birinchi qatorda sonlar soni $n$ ($1 \\le n \\le 10^5$) beriladi.\n"
                  "* Ikkinchi qatorda $n$ ta butun son $a_1, \\ldots, a_n$ ($|a_i| \\le 10^9$) bo‘shliq bilan "
                  "ajratilgan holda beriladi."),
        "output": "Bitta butun son: chiroyli juftliklar soni. Bitta son bo‘lsa, javob $0$.",
    },
    {
        "slug": "cam4-kotarilish", "title": "Ko‘tarilish", "difficulty": "easy", "points": 600,
        "tags": ["arrays", "two-pointers"], "solve": climb_solve, "tests": climb_tests, "samples": 2,
        "statement": ("Alpinist marshrut bo‘ylab $n$ ta nuqtaning dengiz sathidan balandligini yozib bordi.\n\n"
                      "U **ketma-ket qat’iy ko‘tarilib** boradigan eng uzun uchastkada nechta nuqta borligini bilmoqchi. "
                      "Uchastkada har keyingi nuqta avvalgisidan **qat’iy baland** bo‘lishi kerak: balandlik teng bo‘lsa "
                      "ham uchastka uziladi. Bitta nuqtaning o‘zi ham uchastka hisoblanadi."),
        "input": ("* Birinchi qatorda nuqtalar soni $n$ ($1 \\le n \\le 10^5$) beriladi.\n"
                  "* Ikkinchi qatorda $n$ ta butun son $h_1, \\ldots, h_n$ ($1 \\le h_i \\le 10^9$) bo‘shliq bilan "
                  "ajratilgan holda beriladi."),
        "output": "Bitta butun son: eng uzun qat’iy ko‘tarilish uchastkasidagi nuqtalar soni.",
    },
    {
        "slug": "cam4-yetishmayotgan-son", "title": "Yetishmayotgan son", "difficulty": "easy", "points": 700,
        "tags": ["arrays", "hash-table"], "solve": mex_solve, "tests": mex_tests, "samples": 2,
        "statement": ("Sinfdagi o‘quvchilarga $0$ dan boshlab raqam berilgan edi, lekin ro‘yxat buzilib ketdi: ba’zi "
                      "raqamlar takrorlangan, ba’zilari yo‘qolgan, hatto juda katta raqamlar ham yozilib qolgan.\n\n"
                      "Ro‘yxatda **uchramaydigan eng kichik manfiy bo‘lmagan butun son**ni toping. Masalan, "
                      "$0, 1, 2, 4, 5$ ro‘yxatida u $3$, $1, 2, 3$ ro‘yxatida esa $0$."),
        "input": ("* Birinchi qatorda ro‘yxat uzunligi $n$ ($1 \\le n \\le 10^5$) beriladi.\n"
                  "* Ikkinchi qatorda $n$ ta butun son $a_1, \\ldots, a_n$ ($0 \\le a_i \\le 10^9$) bo‘shliq bilan "
                  "ajratilgan holda beriladi."),
        "output": "Bitta butun son: ro‘yxatda yo‘q eng kichik manfiy bo‘lmagan butun son.",
    },
    {
        "slug": "cam4-qismlar-yigindisi", "title": "Qismlar yig‘indisi", "difficulty": "medium", "points": 750,
        "tags": ["arrays", "prefix-sums"], "solve": range_sums_solve, "tests": range_sums_tests, "samples": 2,
        "statement": ("Do‘konning $n$ kunlik daromadi ma’lum: $a_i$ — $i$-kundagi natija (zarar bo‘lsa manfiy son).\n\n"
                      "Buxgalter $q$ ta savol beradi: «$l$-kundan $r$-kungacha (ikkala chegara ham kiradi) jami natija "
                      "qancha?» Har bir savolga javob bering."),
        "input": ("* Birinchi qatorda ikkita butun son: kunlar soni $n$ va savollar soni $q$ "
                  "($1 \\le n, q \\le 10^5$).\n"
                  "* Ikkinchi qatorda $n$ ta butun son $a_1, \\ldots, a_n$ ($|a_i| \\le 10^9$) bo‘shliq bilan "
                  "ajratilgan holda beriladi.\n"
                  "* Keyingi $q$ ta qatorning har birida ikkita butun son $l$ va $r$ ($1 \\le l \\le r \\le n$) beriladi."),
        "output": "$q$ ta qator: $i$-qatorda $i$-savolning javobi.",
    },
    {
        "slug": "cam4-juftliklar-soni", "title": "Juftliklar soni", "difficulty": "medium", "points": 850,
        "tags": ["arrays", "hash-table"], "solve": pairs_solve, "tests": pairs_tests, "samples": 2,
        "statement": ("Do‘konda $n$ ta mahsulot bor, $i$-mahsulotning narxi $a_i$ so‘m. Mijozda $K$ so‘m bor va u "
                      "**ikkita turli mahsulot** sotib olib, **aynan $K$ so‘m** sarflamoqchi.\n\n"
                      "Buni necha xil usulda qilish mumkin? Ikki usul tanlangan mahsulotlar to‘plami bo‘yicha farq "
                      "qilsa, ular farqli hisoblanadi: $i$-va $j$-mahsulotni olish $j$-va $i$-mahsulotni olish bilan bir "
                      "xil usul. Narxi bir xil bo‘lgan turli mahsulotlar farqli mahsulot hisoblanadi."),
        "input": ("* Birinchi qatorda ikkita butun son: $n$ va $K$ ($1 \\le n \\le 10^5$, $1 \\le K \\le 2 \\cdot 10^9$).\n"
                  "* Ikkinchi qatorda $n$ ta butun son $a_1, \\ldots, a_n$ ($1 \\le a_i \\le 10^9$) bo‘shliq bilan "
                  "ajratilgan holda beriladi."),
        "output": "Bitta butun son: usullar soni (u $32$ bitli butun songa sig‘masligi mumkin).",
    },
    {
        "slug": "cam4-eng-katta-yigindi", "title": "Eng katta yig‘indi", "difficulty": "medium", "points": 1000,
        "tags": ["arrays", "dp"], "solve": best_stretch_solve, "tests": best_stretch_tests, "samples": 2,
        "statement": ("Tadbirkor $n$ oy davomida natijalarini yozib bordi: $a_i$ — $i$-oydagi foyda (zarar bo‘lsa manfiy "
                      "son).\n\n"
                      "U **ketma-ket kelgan** kamida bitta oyni tanlab, ularning natijalari yig‘indisini eng katta "
                      "qilmoqchi. Shu eng katta yig‘indini toping. Hamma oy zarar bilan tugagan bo‘lsa ham, kamida bitta "
                      "oyni tanlash shart."),
        "input": ("* Birinchi qatorda oylar soni $n$ ($1 \\le n \\le 2 \\cdot 10^5$) beriladi.\n"
                  "* Ikkinchi qatorda $n$ ta butun son $a_1, \\ldots, a_n$ ($|a_i| \\le 10^9$) bo‘shliq bilan "
                  "ajratilgan holda beriladi."),
        "output": "Bitta butun son: ketma-ket oylar natijalarining eng katta yig‘indisi.",
    },
]


class Command(MarathonCommand):
    help = ("Creates CodeArena Marathon #4 (rated, 120-minute personal clock, ten problems on numbers and arrays) "
            "if needed and attaches its 10 problems (hidden) as A..J.")
    title, badge, description, problems, prefix = TITLE, BADGE, DESCRIPTION, PROBLEMS, "cam4-"
