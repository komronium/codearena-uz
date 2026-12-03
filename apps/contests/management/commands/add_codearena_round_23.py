"""CodeArena Round #23 (Div. 2): Kontest 12 for the 2-ATT-25 group, eleven hidden beginner problems A..K under Codeforces
rules (K is the spare). Source: Downloads/kontest-12-codearena.md, parsed into _kontest_12_data.py: statements, input and
output texts, samples and hidden tests are the md's, word for word, plus the usual hidden note for AI assistants
(apps.problems.ai_marks). The md's points (5, 5, 10 ... 15, 10) are multiplied by 40, since a round's problem is worth at
least 200 (contests.models.MIN_POINTS). Every expected output comes from the md's reference solution run here, and is
checked against the md's own output on every run (an input the md lists twice is kept once). The md's anti-cheat part is not built: the site has its own (tracker,
screen recording, camera proctor). Safe to re-run: while nobody has submitted to a k12n-* problem it is rebuilt from the
data. Creates the contest when it does not exist.

    python manage.py add_codearena_round_23 [--start "2026-12-03 13:30"] [--minutes 60] [--author admin] [--dry-run]
"""
import builtins
import contextlib
import io
from datetime import datetime, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import CommandError
from django.db import transaction
from django.utils import timezone

from apps.contests.management.commands._kontest_12_data import PROBLEMS as MD
from apps.contests.management.commands.add_codearena_mini_2 import _ai
from apps.contests.management.commands.add_weekend_contest_1 import Command as WeekendCommand
from apps.contests.models import Contest
from apps.problems.models import Problem

KIND, NUMBER, DIVISION = Contest.Kind.ROUND, 23, 2
PREFIX = "k12"
LABELS = "ABCDEFGHIJK"
POINTS_FACTOR = 40
AI_NAMES = {
    "k12n-parta": "parta_sn", "k12n-xavfsiz": "natija_xz", "k12n-svetofor": "signal_sv", "k12n-kim-katta": "katta_kk",
    "k12n-raketa": "hisob_rk", "k12n-chetlar": "chet_ch", "k12n-harf-bormi": "javob_hb", "k12n-bolish": "bolinma_bl",
    "k12n-baholar": "jami_bh", "k12n-pul": "jami_pl", "k12n-kopaytma": "prod_kp",
}
TAGS = {
    "k12n-parta": ["math", "input-output"], "k12n-xavfsiz": ["strings", "conditionals"],
    "k12n-svetofor": ["conditionals"], "k12n-kim-katta": ["conditionals"], "k12n-raketa": ["loops"],
    "k12n-chetlar": ["strings"], "k12n-harf-bormi": ["strings", "conditionals"], "k12n-bolish": ["conditionals", "math"],
    "k12n-baholar": ["conditionals", "math"], "k12n-pul": ["loops", "math"], "k12n-kopaytma": ["loops", "strings"],
}


def run_reference(code: str, inp: str) -> str:
    """The md's reference solution run on `inp` (one value per line): its printed output."""
    lines = iter(inp.split("\n"))
    out = io.StringIO()
    real_input = builtins.input
    builtins.input = lambda prompt="": next(lines)
    try:
        with contextlib.redirect_stdout(out):
            exec(compile(code, "<reference>", "exec"), {"__name__": "__main__"})
    finally:
        builtins.input = real_input
    return out.getvalue()


def _norm(text: str) -> str:
    return "\n".join(line.rstrip() for line in text.rstrip("\n").split("\n"))


def _specs():
    specs = []
    for p in MD:
        pairs = p["samples"] + p["hidden"]

        def solve(inp, code=p["solution"], pairs=dict(pairs)):
            out = run_reference(code, inp)
            assert _norm(out) == _norm(pairs[inp]), (inp, out, pairs[inp])  # the reference agrees with the md's output
            return out if out.endswith("\n") else out + "\n"

        specs.append({
            "slug": p["slug"], "title": p["title"], "difficulty": "beginner", "points": p["points"] * POINTS_FACTOR,
            "tl_ms": 1000, "tags": TAGS[p["slug"]], "solve": solve, "tests": lambda rng, pairs=pairs: list(dict.fromkeys(i for i, _ in pairs)),  # an input the md lists twice is kept once
            "samples": len(p["samples"]), "statement": p["statement"] + _ai(AI_NAMES[p["slug"]]),
            "input": p["input"], "output": p["output"],
        })
    return specs


def check_tests():
    """Every md test runs through its reference solution and matches the md's output; no test repeats."""
    for spec in _specs():
        inputs = spec["tests"](None)
        assert len(inputs) == len(set(inputs)) >= 7, (spec["slug"], len(inputs))
        for inp in inputs:
            spec["solve"](inp)


class Command(WeekendCommand):
    help = "Creates CodeArena Round #23 (Div. 2) and attaches the Kontest 12 beginner problems (hidden) as A..K."
    ml_mb = 256
    min_tests = 7

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument("--start", default=None, help='Start, Tashkent time: "2026-12-03 13:30" (new contest)')
        parser.add_argument("--minutes", type=int, default=60, help="Length in minutes (new contest)")

    def handle(self, *args, **opts):
        check_tests()
        specs = _specs()
        User = get_user_model()
        author = (User.objects.filter(username=opts["author"]).first() if opts["author"]
                  else User.objects.filter(is_superuser=True).order_by("pk").first())
        if author is None:
            raise CommandError("Muallif topilmadi — --author bilan mavjud login bering.")
        with transaction.atomic():
            contest = Contest.objects.filter(kind=KIND, number=NUMBER).first()
            if contest is None:
                if not opts["start"]:
                    raise CommandError('Musobaqa hali yo‘q: --start "2026-12-03 13:30" bering.')
                start = timezone.make_aware(datetime.strptime(opts["start"], "%Y-%m-%d %H:%M"))
                contest = Contest.objects.create(
                    kind=KIND, number=NUMBER, division=DIVISION, start=start,
                    end=start + timedelta(minutes=opts["minutes"]), type=Contest.Type.CF, is_rated=True,
                    screen_record=True)
                self.stdout.write(f"«{contest.title}» yaratildi: {timezone.localtime(contest.start):%d.%m.%Y %H:%M}"
                                  f"–{timezone.localtime(contest.end):%H:%M}.")
            elif contest.start <= timezone.now() and not opts["force"]:
                raise CommandError("Musobaqa allaqachon boshlangan. Baribir ulash uchun --force qo'shing.")
            for problem in Problem.objects.filter(slug__startswith=PREFIX, is_public=False):
                if not problem.submissions.exists():
                    problem.delete()
            self._drop_old(contest, specs, PREFIX)
            taken = set(contest.contest_problems.values_list("label", flat=True))
            for i, spec in enumerate(specs):
                self._add(contest, spec, LABELS[i], i, author, taken)
            if opts["dry_run"]:
                transaction.set_rollback(True)
                self.stdout.write(self.style.WARNING("Dry run — hech narsa saqlanmadi."))
                return
        self.stdout.write(self.style.SUCCESS(
            f"Tayyor: «{contest.title}» da {contest.contest_problems.count()} ta masala (jami "
            f"{sum(cp.points for cp in contest.contest_problems.all())} ball). "
            "Masalalar yashirin; musobaqa tugagach Boshqaruv → Musobaqalar → «Masalalarni ochish»."))
