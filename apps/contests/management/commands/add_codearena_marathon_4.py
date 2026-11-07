"""CodeArena Marathon #4: Marathon #2's format (rated, 120-minute personal clock, Codeforces scoring) with a mixed set: the ten hidden
problems are about numbers, text and a few arrays: from the number of boxes for a pile of gifts to the deciding J (the best
consecutive stretch of profits). No hash tables and no two pointers anywhere; only three problems are about arrays, four are about
strings (counting capitals and words, a Caesar cipher, the longest palindrome) and three about numbers (boxes, perfect squares in a
range, the digital root of a number too long for any integer type). Easy throughout: every problem is a few lines, one small trap
each (an empty text, a shift past the alphabet, a float square root losing a digit, a sum past 32 bits). None repeats a problem
already on the portal.

Every expected output comes from a reference solution here, never typed by hand. Safe to re-run: problems that
already exist (by slug) are reused, not duplicated; an earlier version of this set (all arrays) is swapped out while nobody has
submitted to it.

    python manage.py add_codearena_marathon_4 --start "2026-11-07 08:00" --end "2026-11-09 08:00" [--minutes 120]
        [--author admin] [--dry-run] [--force]
"""
import math
import string

from apps.contests.management.commands.add_codearena_marathon_1 import _arr, _size, _uniq
from apps.contests.management.commands.add_codearena_marathon_2 import Command as MarathonCommand
from apps.contests.management.commands.add_weekend_contest_1 import _lines

TITLE = "CodeArena Marathon #4"
BADGE = "Marathon #4"
DESCRIPTION = """**Marafon #4: 10 ta masala, sizga 120 daqiqa.** Bu safar masalalar **aralash**: sonlar, satrlar (matn bilan ishlash, shifrlash, palindrom) va bir nechta jadval masalasi. Musobaqa bir necha kun ochiq, lekin vaqtingiz — **«Boshlash» tugmasini bosgan paytdan 120 daqiqa**. Qulay paytda boshlang, soat to‘xtamaydi va qayta boshlanmaydi.

- **Reytingli**: natija reytingingizga ta’sir qiladi. Reyting musobaqa tugagach hisoblanadi.
- Masalalar «Boshlash»dan keyin ochiladi. Natijalar jadvali musobaqa tugagach ochiladi: hamma o‘z vaqtida boshlaydi, shuning uchun boshqalarning natijasi oldindan ko‘rinmaydi.
- **Codeforces qoidasi**: masala bahosi sizning soatingiz o‘tishi bilan kamayadi (120 daqiqa oxirida taxminan yarmigacha), har bir noto‘g‘ri urinish **−50 ball**, lekin baho boshlang‘ich bahoning 30% idan pastga tushmaydi. Vaqt «Boshlash»dan hisoblanadi. Birinchi testda xato qilish jarima bermaydi.
- **Nishon**: kamida bitta masala yechgan har bir ishtirokchi profiliga «Marathon #4» nishoni qo‘shiladi, birinchi uchtalikka — medal.
- Halollik qoidalari amal qiladi: kod o‘zingizniki bo‘lsin; masalalarni va yechimlarni boshqalarga yubormang, AI yoki boshqa birovning yechimi taqiqlanadi. Shubhali yechimlar diskvalifikatsiyaga olinadi."""

LOWER = string.ascii_lowercase
PRINTABLE = "".join(chr(c) for c in range(32, 127))


def _ints(inp):
    return list(map(int, inp.split()))


def _first_line(inp):
    return inp.split("\n")[0]


def _array_case(a) -> str:
    return f"{len(a)}\n{_arr(a)}"


def _random_array(rng, n, lo, hi):
    return [rng.randint(lo, hi) for _ in range(n)]


def _random_text(rng, limit=100, longest_word=8, max_gap=3):
    """Words of lowercase letters with one to max_gap spaces between them (no space at either end), at most `limit` long."""
    parts = []
    for _ in range(rng.randint(1, 20)):
        parts.append("".join(rng.choice(LOWER) for _ in range(rng.randint(1, longest_word))))
        parts.append(" " * rng.randint(1, max_gap))
    return ("".join(parts)[:limit]).strip() or "a"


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


# ---- B. Juda oson: katta harflar ---------------------------------------------------------
def capitals_solve(inp):
    return _lines(sum(1 for c in _first_line(inp) if "A" <= c <= "Z"))


def capitals_tests(rng):
    tests = ["Hello World", "O'zbekiston 2026 YIL", "abc", "ABC", "a", "Z", "     ", "salom dunyo", "12345 !@#", "aBcDeFgHiJ",
             "X" * 100, "x" * 100, " A ", "Ab Cd Ef Gh", "CodeArena.uz 2026", "@AZ[", "`az{", "@[`{", "Python, C++ va Go"]
    alphabets = [string.ascii_letters, LOWER, string.ascii_uppercase, PRINTABLE, string.ascii_letters + "   ", "@[`{" + "AZaz"]
    for _ in range(14):
        n = rng.choice([1, 2, 5, 20, 60, 100])
        tests.append("".join(rng.choice(rng.choice(alphabets)) for _ in range(n)))
    tests.append("".join(rng.choice(PRINTABLE) for _ in range(100)))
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


# ---- D. Oson: so‘zlar soni ----------------------------------------------------------------
def words_solve(inp):
    return _lines(len(_first_line(inp).split()))


def words_tests(rng):
    tests = ["bu juda oson masala", "salom dunyo", "  salom   dunyo  ", "a", " ", "     ", " a", "a ", "a  b", " a b c ", "x" * 100,
             "a " * 50, " " * 100, "ab" + " " * 96 + "cd", "bir ikki uch", "a b c d e f g h i j k l m n o p q r s t u v w x y z"]
    for _ in range(14):
        tests.append(_random_text(rng, rng.choice([5, 20, 60, 100])) if rng.random() < 0.8
                     else " " * rng.randint(1, 3) + _random_text(rng, 90) + " " * rng.randint(1, 3))
    return _uniq(tests)


# ---- E. Oson: kvadrat sonlar --------------------------------------------------------------
def squares_solve(inp):
    l, r = _ints(inp)
    return _lines(math.isqrt(r) - math.isqrt(l - 1))


def _range_case(l, r) -> str:
    l = max(1, l)
    return f"{l} {min(10**18, max(l, r))}"


def squares_tests(rng):
    k = 10**9 - 1
    tests = ["1 10", "20 30", "1 1", "4 4", "5 8", "1 1000000000000000000", "999999999999999999 1000000000000000000",
             "1000000000000000000 1000000000000000000", "2 3", "9 9", "10 16", "16 16", "15 17", "1 2", "3 3",
             "999999999999999999 999999999999999999", f"{k * k} {k * k}", f"{k * k - 1} {k * k}",
             f"{k * k + 1} {(k + 1) ** 2 - 1}", f"{k * k + 1} {(k + 1) ** 2}"]
    for _ in range(12):
        if rng.random() < 0.5:  # at the edges of perfect squares, where a float square root gives a wrong digit
            m = rng.randint(1, 10**9)
            l = m * m + rng.choice([-1, 0, 1])
            tests.append(_range_case(l, l + rng.randint(0, 10 ** rng.randint(0, 12))))
        else:
            l, r = rng.randint(1, 10 ** rng.randint(1, 18)), rng.randint(1, 10 ** rng.randint(1, 18))
            tests.append(_range_case(min(l, r), max(l, r)))
    return _uniq(tests)


# ---- F. Oson: Sezar shifri ----------------------------------------------------------------
def caesar_solve(inp):
    lines = inp.split("\n")
    shift, text = int(lines[0]) % 26, lines[1]
    return _lines("".join(c if c == " " else chr((ord(c) - 97 + shift) % 26 + 97) for c in text))


def _caesar_case(shift, text) -> str:
    return f"{shift}\n{text}"


def caesar_tests(rng):
    tests = [_caesar_case(3, "abc xyz"), _caesar_case(13, "hello world"), _caesar_case(26, "hello"), _caesar_case(0, "abc"),
             _caesar_case(1, "z"), _caesar_case(25, "a b"), _caesar_case(27, "abc"), _caesar_case(10**9, "a"),
             _caesar_case(10**9, "xyz abc"), _caesar_case(52, "codearena"), _caesar_case(1, "a" * 100),
             _caesar_case(13, LOWER), _caesar_case(2, "a  b"), _caesar_case(999999999, "zebra"), _caesar_case(5, "z" * 100),
             _caesar_case(26 * 1000, "same"), _caesar_case(7, "a b c d e")]
    for _ in range(12):
        shift = rng.choice([rng.randint(0, 30), rng.randint(0, 10**9)])
        tests.append(_caesar_case(shift, _random_text(rng, rng.choice([5, 30, 100]))))
    return _uniq(tests)


# ---- G. Oson-o‘rta: raqamli ildiz ---------------------------------------------------------
def digital_root_solve(inp):
    total = sum(map(int, _first_line(inp).strip()))
    while total >= 10:
        total = sum(map(int, str(total)))
    return _lines(total)


def digital_root_tests(rng):
    tests = ["38", "1234567890123456789012345", "0", "9", "5", "10", "18", "19", "99999", "100", "12345678901234567890",
             "1" + "0" * 99999, "9" * 100000, "1" * 100000, "987654321" * 11, "4" + "9" * 998]
    for _ in range(12):
        n = _size(rng, 6, 300, 100000)
        tests.append(str(rng.randint(1, 9)) + "".join(rng.choice(string.digits) for _ in range(n - 1)))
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


# ---- I. O‘rta: eng uzun palindrom ---------------------------------------------------------
def palindrome_solve(inp):
    s = _first_line(inp).strip()
    best = 0
    for center in range(2 * len(s) - 1):
        l = center // 2
        r = l + center % 2
        while l >= 0 and r < len(s) and s[l] == s[r]:
            l -= 1
            r += 1
        best = max(best, r - l - 1)
    return _lines(best)


def _planted_palindrome(rng, alphabet, n):
    """Random letters around a longer palindrome, so the answer is not always a pair or a triple."""
    half = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, max(1, n // 4))))
    pal = half + rng.choice(["", rng.choice(alphabet)]) + half[::-1]
    pad = lambda: "".join(rng.choice(alphabet) for _ in range(rng.randint(0, max(0, n // 4))))
    return (pad() + pal + pad())[:2000]


def palindrome_tests(rng):
    half = "".join(rng.choice(LOWER) for _ in range(1000))
    tests = ["babad", "forgeeksskeegfor", "cbbd", "a", "abcd", "aaaa", "ab", "aa", "aba", "abba", "racecar", "abacdfgdcaba",
             "a" * 2000, "ab" * 1000, "a" * 1000 + "b" + "a" * 999, half + half[::-1], "abcdefghijklmnopqrstuvwxyz", "z" * 7 + "y"]
    for _ in range(12):
        n = _size(rng, 8, 300, 2000)
        alphabet = rng.choice(["ab", "abc", LOWER, "xy"])
        if rng.random() < 0.5:
            tests.append(_planted_palindrome(rng, alphabet, n))
        else:
            tests.append("".join(rng.choice(alphabet) for _ in range(n)))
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
        "slug": "cam4-katta-harflar", "title": "Katta harflar", "difficulty": "beginner", "points": 250,
        "tags": ["strings", "implementation"], "solve": capitals_solve, "tests": capitals_tests, "samples": 2,
        "statement": ("Muharrir matndagi **katta lotin harflari** (`A` dan `Z` gacha) sonini bilmoqchi. Kichik harflar, "
                      "raqamlar, bo‘shliqlar va tinish belgilari sanalmaydi.\n\n"
                      "Matnda nechta katta harf bor?"),
        "input": ("Bitta qatorda matn beriladi: uzunligi $1$ dan $100$ gacha, faqat ASCII belgilar (kodi $32$ dan $126$ gacha): "
                  "lotin harflari, raqamlar, bo‘shliq va tinish belgilari. Matn bo‘shliq bilan boshlanishi yoki "
                  "tugashi mumkin."),
        "output": "Bitta butun son: katta lotin harflari soni.",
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
        "slug": "cam4-sozlar-soni", "title": "So‘zlar soni", "difficulty": "easy", "points": 400,
        "tags": ["strings", "implementation"], "solve": words_solve, "tests": words_tests, "samples": 2,
        "statement": ("Kimdir matn terayotib so‘zlar orasiga ba’zan ikki-uch marta bo‘shliq bosib yuboribdi, matnning "
                      "boshida va oxirida ham ortiqcha bo‘shliqlar bor.\n\n"
                      "**So‘z** — ketma-ket kelgan harflar. Matnda nechta so‘z bor? Faqat bo‘shliqlardan iborat matnda "
                      "so‘z yo‘q."),
        "input": ("Bitta qatorda matn beriladi: uzunligi $1$ dan $100$ gacha, faqat kichik lotin harflari va bo‘shliqlardan "
                  "iborat."),
        "output": "Bitta butun son: so‘zlar soni.",
    },
    {
        "slug": "cam4-kvadrat-sonlar", "title": "Kvadrat sonlar", "difficulty": "easy", "points": 500,
        "tags": ["math", "number-theory"], "solve": squares_solve, "tests": squares_tests, "samples": 2,
        "statement": ("Butun sonning kvadrati — **to‘liq kvadrat** deyiladi: $1, 4, 9, 16, 25, \\ldots$\n\n"
                      "$L$ dan $R$ gacha (ikkala chegara ham kiradi) nechta to‘liq kvadrat son bor? "
                      "$R$ juda katta bo‘lishi mumkin, shuning uchun hamma sonlarni birma-bir tekshirib chiqish "
                      "vaqtga sig‘maydi."),
        "input": "Bitta qatorda ikkita butun son: $L$ va $R$ ($1 \\le L \\le R \\le 10^{18}$).",
        "output": "Bitta butun son: $[L, R]$ oraliqdagi to‘liq kvadratlar soni.",
    },
    {
        "slug": "cam4-sezar-shifri", "title": "Sezar shifri", "difficulty": "easy", "points": 600,
        "tags": ["strings", "implementation"], "solve": caesar_solve, "tests": caesar_tests, "samples": 2,
        "statement": ("Maxfiy xabar quyidagicha shifrlanadi: har bir kichik lotin harfi alifbo bo‘yicha **$k$ o‘rin oldinga** "
                      "suriladi, `z` dan keyin yana `a` keladi. Bo‘shliqlar o‘zgarmaydi.\n\n"
                      "Masalan, $k = 3$ bo‘lsa: `a` $\\to$ `d`, `x` $\\to$ `a`, shuning uchun `abc xyz` matni `def abc` "
                      "bo‘ladi.\n\n"
                      "Shifrlangan matnni chiqaring."),
        "input": ("* Birinchi qatorda butun son $k$ ($0 \\le k \\le 10^9$) beriladi.\n"
                  "* Ikkinchi qatorda matn: uzunligi $1$ dan $100$ gacha, faqat kichik lotin harflari va bo‘shliqlardan "
                  "iborat; matn bo‘shliq bilan boshlanmaydi va tugamaydi."),
        "output": "Bitta qator: shifrlangan matn.",
    },
    {
        "slug": "cam4-raqamli-ildiz", "title": "Raqamli ildiz", "difficulty": "easy", "points": 700,
        "tags": ["strings", "math"], "solve": digital_root_solve, "tests": digital_root_tests, "samples": 2,
        "statement": ("Sonning raqamlari yig‘indisini oling. Natija bir xonali bo‘lmasa, uning raqamlari yig‘indisini oling, "
                      "va hokazo — **bir xonali son qolguncha**. Masalan, $38 \\to 3 + 8 = 11 \\to 1 + 1 = 2$.\n\n"
                      "Berilgan son shunchalik kattaki, uni hech bir oddiy butun son turiga sig‘dirib bo‘lmaydi: u "
                      "matn ko‘rinishida beriladi. Qolgan bir xonali sonni toping."),
        "input": ("Bitta qatorda son $N$ beriladi: $1$ dan $10^5$ gacha raqamdan iborat, boshida ortiqcha nol yo‘q "
                  "($N = 0$ bo‘lsa, faqat `0` yoziladi)."),
        "output": "Bitta butun son: oxirida qolgan bir xonali son.",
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
        "slug": "cam4-uzun-palindrom", "title": "Uzun palindrom", "difficulty": "medium", "points": 850, "tl_ms": 2000,
        "tags": ["strings", "brute-force"], "solve": palindrome_solve, "tests": palindrome_tests, "samples": 2,
        "statement": ("Satrning ketma-ket kelgan qismi **palindrom** deyiladi, agar u boshidan ham, oxiridan ham bir xil "
                      "o‘qilsa. Masalan, `aba`, `abba`, `a` — palindromlar, `abc` esa palindrom emas.\n\n"
                      "Berilgan satrning **eng uzun palindrom qismi** necha harfdan iborat?"),
        "input": "Bitta qatorda satr $s$ beriladi: uzunligi $1 \\le |s| \\le 2000$, faqat kichik lotin harflaridan iborat.",
        "output": "Bitta butun son: eng uzun palindrom qismning uzunligi.",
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
    help = ("Creates CodeArena Marathon #4 (rated, 120-minute personal clock, ten mixed problems: numbers, text and a few arrays) "
            "if needed and attaches its 10 problems (hidden) as A..J.")
    title, badge, description, problems, prefix = TITLE, BADGE, DESCRIPTION, PROBLEMS, "cam4-"
