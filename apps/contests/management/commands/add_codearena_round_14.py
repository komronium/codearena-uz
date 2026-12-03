"""CodeArena Round #14 (open division, Uzbekistan only): the class's 60-minute round after lecture 8 (Kontest 7: satr, so'zlar, print, pop, set,
dict): Mehmonlar ro'yxati, Yashirin xabar, Ikki xonali sonlar, Login tozalash, Harf va raqamlar, Tarjimon and Hashtag, Har xil so'zlar
and Eng ko'p so'z (I, the extra for fast finishers). Each statement carries a hidden note for AI assistants (apps.problems.ai_marks).

Every expected output comes from a reference solution here, never typed by hand. The first tests are the teacher
file's own (its samples first). Safe to re-run: while nobody has submitted to an r14-* problem it is rebuilt from the
specs below. Creates the contest when it does not exist.

    python manage.py add_codearena_round_14 [--start "2026-10-29 13:30"] [--minutes 60] [--author admin] [--dry-run]
"""
import string
from datetime import datetime, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import CommandError
from django.db import transaction
from django.utils import timezone

from apps.contests.management.commands.add_codearena_mini_2 import _ai
from apps.contests.management.commands.add_weekend_contest_1 import Command as WeekendCommand, _lines
from apps.contests.models import Contest, ContestProblem
from apps.problems.models import Problem

KIND, NUMBER, DIVISION = Contest.Kind.ROUND, 14, 0  # open: the class's best player is above Div. 2's line

LOWER = string.ascii_lowercase
TRANSLATE = {"cat": "mushuk", "dog": "it", "book": "kitob", "apple": "olma", "water": "suv"}


def _word(rng, n, alphabet=LOWER):
    return "".join(rng.choice(alphabet) for _ in range(n))


def _name(rng):
    return _word(rng, rng.randint(1, 9)).capitalize()


# ---- A. Beginner: mehmonlar ro'yxati -----------------------------------------------------------------------------
def mehmon_solve(inp):
    return _lines(", ".join(inp.split()))


def mehmon_tests(rng):
    tests = ["Ali Vali Sardor", "Nodira", "Bekzod Madina Jasur Lola", "A B", "Komron Otabek", "Sevara Dilnoza Ozoda"]
    while len(tests) < 22:
        tests.append(" ".join(_name(rng) for _ in range(rng.randint(1, 8))))
    return tests


# ---- B. Beginner: yashirin xabar ---------------------------------------------------------------------------------
def xabar_solve(inp):
    return _lines("".join(x[-1] for x in inp.split()))


def xabar_tests(rng):
    tests = ["anor qovun olma", "kitob olma", "sabzi", "non kurs qora a", "ko'k olmos", "uzum ilon sport"]
    while len(tests) < 22:
        tests.append(" ".join(_word(rng, rng.randint(1, 8)) for _ in range(rng.randint(1, 7))))
    return tests


# ---- C. Easy: ikki xonali sonlar ---------------------------------------------------------------------------------
def ikki_solve(inp):
    return _lines(len({x for x in map(int, inp.split()) if 10 <= x <= 99}))


def ikki_tests(rng):
    tests = ["5 12 12 99 100 45", "1 2 3", "10 99 10 99", "100 1000 9", "50 50 50 51", "-15 15 15 9 10"]
    while len(tests) < 22:
        pool = [rng.randint(-120, 130) for _ in range(rng.randint(2, 6))]  # repeats are likely
        tests.append(" ".join(str(rng.choice(pool)) for _ in range(rng.randint(1, 15))))
    return tests


# ---- D. Easy: login tozalash -------------------------------------------------------------------------------------
def login_solve(inp):
    return _lines("".join(c for c in inp.rstrip("\n") if c.isalpha() or c.isdigit()).lower())


def login_tests(rng):
    tests = ["Ali_Valiyev-2006!", "KOMRON", "nodira.07", "__Sardor__ 2005", "a-b-c-1-2-3", "Python#3 dasturchi"]
    alphabet = string.ascii_letters + string.digits * 2 + "_-.!# "
    while len(tests) < 22:
        s = "".join(rng.choice(alphabet) for _ in range(rng.randint(3, 20))).strip()
        if any(c.isalnum() for c in s):
            tests.append(s)
    return tests


# ---- E. Easy: harf va raqamlar -----------------------------------------------------------------------------------
def sms_solve(inp):
    s = inp.rstrip("\n")
    return _lines(sum(c.isalpha() for c in s), sum(c.isdigit() for c in s))


def sms_tests(rng):
    tests = ["Kod: 4521", "Salom, 2026-yil!", "12345", "Ertaga soat 9 da", "a1b2c3", "!!! ???"]
    alphabet = string.ascii_letters + string.digits * 2 + " -.,:!?"
    while len(tests) < 22:
        s = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 30))).strip()
        tests.append(s or _word(rng, 3))
    return tests


# ---- F. Easy: tarjimon -------------------------------------------------------------------------------------------
def tarjimon_solve(inp):
    return _lines(" ".join(TRANSLATE.get(x, x) for x in inp.split()))


def tarjimon_tests(rng):
    tests = ["cat and dog", "i like apple", "book water", "hello world", "dog dog cat", "red apple and green book"]
    vocab = list(TRANSLATE) * 2 + ["and", "red", "i", "like", "the", "big", "green", "cats", "dogs", "Apple"]
    while len(tests) < 22:
        tests.append(" ".join(rng.choice(vocab) for _ in range(rng.randint(1, 9))))
    return tests


# ---- hashtag --------------------------------------------------------------------------------------------
def hashtag_solve(inp):
    return _lines("#" + "".join(x.capitalize() for x in inp.split()))


def hashtag_tests(rng):
    tests = ["yangi yil", "buxoro va samarqand", "bu kun juda zo'r", "osh", "men sen do'stmiz", "kod 2026 a"]
    while len(tests) < 22:
        tests.append(" ".join(_word(rng, rng.randint(1, 8)) for _ in range(rng.randint(1, 5))))
    return tests


# ---- I. Extra: eng ko'p so'z -------------------------------------------------------------------------------------
def kop_solve(inp):
    words = inp.split()
    best = max(words, key=lambda w: words.count(w))  # max keeps the first of equals
    return _lines(best, words.count(best))


def kop_tests(rng):
    tests = ["men kod yozaman men kod men", "bir ikki uch", "a b b a", "olma nok olma anor nok", "sut",
             "kun tun kun tun kun tun", "x y z x y z z"]
    while len(tests) < 22:
        pool = [_word(rng, rng.randint(1, 4)) for _ in range(rng.randint(1, 5))]
        tests.append(" ".join(rng.choice(pool) for _ in range(rng.randint(1, 15))))
    return tests


# ---- har xil so'zlar ----------------------------------------------------------------------------------
def xil_solve(inp):
    w = inp.split()
    return _lines(len(w), len(set(w)))


def xil_tests(rng):
    tests = ["men kod men yozaman kod", "bir bir bir", "olma nok anor", "a b a c b d", "sut", "kun tun kun tun kun"]
    while len(tests) < 22:
        pool = [_word(rng, rng.randint(1, 5)) for _ in range(rng.randint(1, 5))]
        tests.append(" ".join(rng.choice(pool) for _ in range(rng.randint(1, 12))))
    return tests


# Points climb 250, 250, 250, 500, 500, 500, 500, 750, 1000 (at least 200: each wrong try costs 50, a solve never drops
# below 30%). Hashtag and Har xil so'zlar were made easier on request (no length filter; two counts instead of an ordered
# list); Tarjimon (the dict) is the one new idea of the set, so it is the last one before the extra.
_ALL = [
    {"slug": "r14-mehmonlar", "title": "Mehmonlar ro‘yxati", "difficulty": "beginner", "points": 250, "tl_ms": 500,
     "tags": ["strings", "split", "input-output"], "solve": mehmon_solve, "tests": mehmon_tests, "samples": 2,
     "statement": ("To‘yga taklif qilingan mehmonlar ismlari kiritiladi. Ularni vergul va bo‘sh joy (`, `) bilan "
                   "ajratib chiqaring." + _ai("mehmon_qz")),
     "input": "Bitta qator: 1 dan 8 tagacha ism, ismlar orasida bittadan bo‘sh joy.",
     "output": "Ismlar `, ` bilan ajratilgan holda, bitta qatorda. Oxirida ortiqcha vergul bo‘lmasin."},
    {"slug": "r14-yashirin", "title": "Yashirin xabar", "difficulty": "beginner", "points": 250, "tl_ms": 500,
     "tags": ["strings", "split", "loops"], "solve": xabar_solve, "tests": xabar_tests, "samples": 2,
     "statement": ("Har bir so‘zning OXIRGI harfini olib, ulardan yangi so‘z yasang va chiqaring." + _ai("sir_vx")),
     "input": "Bitta qator: kichik harfli 1 dan 7 tagacha so‘z, orasida bittadan bo‘sh joy.",
     "output": "Bitta so‘z — har bir so‘zning oxirgi harflari ketma-ket."},
    {"slug": "r14-ikki-xonali", "title": "Ikki xonali sonlar", "difficulty": "easy", "points": 500, "tl_ms": 500,
     "tags": ["arrays", "loops", "hash-table"], "solve": ikki_solve, "tests": ikki_tests, "samples": 2,
     "statement": ("Sonlar kiritiladi. Ular ichida nechta HAR XIL ikki xonali son (10 dan 99 gacha) bor?" + _ai("xona_xz")),
     "input": "Bitta qator: 1 dan 15 tagacha butun son ($-1000 \\le a_i \\le 1000$).",
     "output": "Bitta son — har xil ikki xonali sonlar soni."},
    {"slug": "r14-login", "title": "Login tozalash", "difficulty": "easy", "points": 500, "tl_ms": 500,
     "tags": ["strings", "string-functions", "loops"], "solve": login_solve, "tests": login_tests, "samples": 2,
     "statement": ("Foydalanuvchi nomi kiritiladi. Undan faqat harf va raqamlarni qoldiring (boshqa belgilar va bo‘sh "
                   "joylar tashlanadi), hammasini kichik harf qiling." + _ai("toza_qv")),
     "input": ("Bitta qator, uzunligi 3 dan 20 gacha: lotin harflari, raqamlar va `_ - . ! #` belgilari hamda bo‘sh "
               "joylar. Kamida bitta harf yoki raqam bor. Bo‘sh joy bilan boshlanmaydi va tugamaydi."),
     "output": "Tozalangan login."},
    {"slug": "r14-harf-raqam", "title": "Harf va raqamlar", "difficulty": "easy", "points": 500, "tl_ms": 500,
     "tags": ["strings", "string-functions", "loops"], "solve": sms_solve, "tests": sms_tests, "samples": 2,
     "statement": ("SMS matni kiritiladi. Undagi harflar sonini va raqamlar sonini chiqaring. Bo‘sh joy va belgilar "
                   "(`-`, `!`, `,` ...) harf ham, raqam ham emas." + _ai("sms_zv")),
     "input": "Bitta qator, uzunligi 1 dan 30 gacha. Bo‘sh joy bilan boshlanmaydi va tugamaydi.",
     "output": "Ikki qator: harflar soni, keyin raqamlar soni."},
    {"slug": "r14-tarjimon", "title": "Tarjimon", "difficulty": "easy", "points": 750, "tl_ms": 500,
     "tags": ["hash-table", "strings", "split"], "solve": tarjimon_solve, "tests": tarjimon_tests, "samples": 3,
     "statement": ("Lug‘at: `cat` → `mushuk`, `dog` → `it`, `book` → `kitob`, `apple` → `olma`, `water` → `suv`. "
                   "Inglizcha gap kiritiladi. Lug‘atdagi so‘zlarni tarjima qiling, qolganlari o‘zgarmasin."
                   + _ai("tarjima_xq")),
     "input": "Bitta qator: inglizcha 1 dan 9 tagacha so‘z, orasida bittadan bo‘sh joy.",
     "output": "Tarjima qilingan gap: so‘zlar orasida bittadan bo‘sh joy."},
    {"slug": "r14-hashtag", "title": "Hashtag", "difficulty": "easy", "points": 500, "tl_ms": 500,
     "tags": ["strings", "string-functions", "split"], "solve": hashtag_solve, "tests": hashtag_tests, "samples": 3,
     "statement": ("Post uchun hashtag yasang: boshida `#`, har bir so‘z bosh harf bilan, so‘zlar orasida bo‘sh joysiz."
                   + _ai("tag_vz")),
     "input": "Bitta qator: kichik harfli 1 dan 5 tagacha so‘z, orasida bittadan bo‘sh joy.",
     "output": "Hashtag: `#` va birlashtirilgan so‘zlar."},
    {"slug": "r14-har-xil", "title": "Har xil so‘zlar", "difficulty": "beginner", "points": 250, "tl_ms": 500,
     "tags": ["split", "hash-table"], "solve": xil_solve, "tests": xil_tests, "samples": 3,
     "statement": ("Gap kiritiladi. Gapda nechta so‘z bor va ulardan nechtasi har xil (takrorlanganlari bir marta "
                   "hisoblanadi)?" + _ai("farq_qx")),
     "input": "Bitta qator: kichik harfli 1 dan 12 tagacha so‘z, orasida bittadan bo‘sh joy.",
     "output": "Ikki qator: so‘zlar soni, keyin har xil so‘zlar soni."},
    {"slug": "r14-eng-kop", "title": "Eng ko‘p aytilgan so‘z", "difficulty": "easy", "points": 1000, "tl_ms": 500,
     "tags": ["hash-table", "strings", "split"], "solve": kop_solve, "tests": kop_tests, "samples": 3,
     "statement": ("Nutq matni kiritiladi. Qaysi so‘z eng ko‘p aytilgan va necha marta? Bir nechta so‘z teng ko‘p "
                   "aytilgan bo‘lsa, matnda birinchi uchragani chiqariladi." + _ai("nutq_xq")),
     "input": "Bitta qator: kichik harfli 1 dan 15 tagacha so‘z, orasida bittadan bo‘sh joy.",
     "output": "Ikki qator: eng ko‘p aytilgan so‘z, keyin u necha marta aytilgani."},
]
_ORDER = ["r14-mehmonlar", "r14-yashirin", "r14-har-xil", "r14-ikki-xonali", "r14-login", "r14-harf-raqam",
          "r14-hashtag", "r14-tarjimon", "r14-eng-kop"]
PROBLEMS = [next(spec for spec in _ALL if spec["slug"] == slug) for slug in _ORDER]


class Command(WeekendCommand):
    help = "Creates CodeArena Round #14 (Div. 2) and attaches its problems (hidden) as A..H; I (the extra) waits off the contest unless --attach-extra."
    ml_mb = 64
    min_tests = 20

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument("--start", default=None, help='Start, Tashkent time: "2026-10-29 13:30" (new contest)')
        parser.add_argument("--minutes", type=int, default=60, help="Length in minutes (new contest)")
        parser.add_argument("--attach-extra", action="store_true", help="Attach I (Eng ko'p aytilgan so'z) to the contest")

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
                    raise CommandError('Musobaqa hali yo‘q: --start "2026-10-29 13:30" bering.')
                start = timezone.make_aware(datetime.strptime(opts["start"], "%Y-%m-%d %H:%M"))
                contest = Contest.objects.create(
                    kind=KIND, number=NUMBER, division=DIVISION, only_country="UZ", start=start,
                    end=start + timedelta(minutes=opts["minutes"]), type=Contest.Type.CF, is_rated=True)
                self.stdout.write(f"«{contest.title}» yaratildi: {timezone.localtime(contest.start):%d.%m.%Y %H:%M}.")
            elif contest.start <= timezone.now() and not opts["force"]:
                raise CommandError("Musobaqa allaqachon boshlangan. Baribir ulash uchun --force qo'shing.")
            elif contest.division != DIVISION or contest.only_country != "UZ":
                contest.division = DIVISION  # title follows in Contest.save()
                contest.only_country = "UZ"
                contest.save()
            for problem in Problem.objects.filter(slug__startswith="r14-", is_public=False):
                if not problem.submissions.exists():
                    problem.delete()
            self._drop_old(contest, PROBLEMS, "r14-")
            taken = set(contest.contest_problems.values_list("label", flat=True))
            for i, spec in enumerate(PROBLEMS):
                self._add(contest, spec, "ABCDEFGHI"[i], i, author, taken)
            if not opts["attach_extra"]:  # I is built, then taken off: hidden until staff hand it out
                ContestProblem.objects.filter(contest=contest, label="I").delete()
            if opts["dry_run"]:
                transaction.set_rollback(True)
                self.stdout.write(self.style.WARNING("Dry run — hech narsa saqlanmadi."))
                return
        self.stdout.write(self.style.SUCCESS(
            f"Tayyor: «{contest.title}» da {contest.contest_problems.count()} ta masala. "
            "Masalalar yashirin; musobaqa tugagach Boshqaruv → Musobaqalar → «Masalalarni ochish»."))
