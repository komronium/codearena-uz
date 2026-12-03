from typing import ClassVar

from django.conf import settings
from django.db import models

from apps.contests.models import Contest
from apps.problems.models import Language, Problem
from apps.submissions.models import Submission
from django.utils.translation import gettext_lazy as _tl


class FocusEvent(models.Model):
    class Kind(models.TextChoices):
        BLUR = "blur"
        FOCUS = "focus"
        PASTE = "paste"
        COPY = "copy"
        FAST = "fast"  # sustained abnormal typing speed (evades the single-bulk-insert threshold)
        VIEW = "view"  # a contest problem page was opened: start of that problem's clock
        FSCREEN = "fscreen"
        CAM_OFF = "cam_off"
        SWITCH = "switch"
        # the screen recorder (Contest.screen_record): sharing started, stopped, a window or tab was shared instead
        # of the whole screen, or the computer has a second monitor the recording does not show
        REC_ON = "rec_on"
        REC_OFF = "rec_off"
        REC_BAD = "rec_bad"
        REC_MULTI = "rec_multi"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="focus_events")
    contest = models.ForeignKey(Contest, on_delete=models.CASCADE, related_name="focus_events")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    # the contest problem page it happened on; None on the contest's own page
    problem = models.ForeignKey(Problem, null=True, blank=True, on_delete=models.CASCADE, related_name="+")
    # on FOCUS: how long the participant was away since the matching BLUR
    away_ms = models.PositiveIntegerField(null=True, blank=True)
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes: ClassVar[list[models.Index]] = [models.Index(fields=["contest", "user"])]


class SimilarityFlag(models.Model):
    submission_a = models.ForeignKey(Submission, on_delete=models.CASCADE, related_name="+")
    submission_b = models.ForeignKey(Submission, on_delete=models.CASCADE, related_name="+")
    score = models.FloatField()
    reviewed = models.BooleanField(default=False)
    note = models.TextField(blank=True)
    # from one participant's deep check (flag_similarity --user), which compares every attempt:
    # the round's own sweep, comparing ACs and last tries, doesn't drop it
    deep = models.BooleanField(default=False)

    class Meta:
        ordering = ["-score"]


class AiBaseline(models.Model):
    """What an AI answers when given a problem's statement: a reference set per problem and language.
    A contest submission that reads like one of these is a hint (AiMatch), even when nobody else
    submitted the same code. Made by `manage.py gen_ai_baselines`."""
    problem = models.ForeignKey(Problem, on_delete=models.CASCADE, related_name="+")
    language = models.ForeignKey(Language, on_delete=models.CASCADE, related_name="+")
    source = models.TextField()
    model = models.CharField(max_length=60, blank=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes: ClassVar[list[models.Index]] = [models.Index(fields=["problem", "language"])]


class AiMatch(models.Model):
    """A contest submission whose code is close to an AI baseline (the closest one, per submission).
    Rebuilt by the similarity sweep; a hint for staff, never a verdict."""
    submission = models.OneToOneField(Submission, on_delete=models.CASCADE, related_name="+")
    baseline = models.ForeignKey(AiBaseline, on_delete=models.CASCADE, related_name="+")
    score = models.FloatField()


class CodeSnapshot(models.Model):
    """Editor contents saved every few seconds during a contest, so staff can replay
    how a solution was written: typed and reworked, or transcribed top to bottom."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    contest = models.ForeignKey(Contest, on_delete=models.CASCADE, related_name="+")
    problem = models.ForeignKey(Problem, on_delete=models.CASCADE, related_name="+")
    language = models.ForeignKey(Language, null=True, on_delete=models.SET_NULL, related_name="+")
    source = models.TextField()
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes: ClassVar[list[models.Index]] = [models.Index(fields=["contest", "user", "problem", "at"])]


def screen_storage():
    """Screenshots stay on this server's disk (MEDIA_ROOT/private/screen/, random names) whatever the default storage
    is, and are served only to staff by integrity:screen_image. nginx should refuse /media/private/."""
    from django.core.files.storage import FileSystemStorage
    return FileSystemStorage()  # no fixed location: it follows MEDIA_ROOT, also when a test changes it


def _shot_path(instance, filename):
    import uuid
    return f"private/screen/{instance.contest_id}/{uuid.uuid4().hex}.jpg"


class ScreenShot(models.Model):
    """One picture of a participant's whole screen from the recorder window (integrity/screen.py). Every one leaves
    a row (the proof that recording ran, and when); only suspicious ones keep their picture."""
    class Verdict(models.TextChoices):
        PENDING = "pending", _tl("Tekshirilmoqda")
        CLEAN = "clean", _tl("Toza")
        SUSPECT = "suspect", _tl("Shubhali")   # the OCR found a forbidden name on screen (hits)
        AWAY = "away", _tl("Tashqarida")       # taken while the participant was outside the contest pages
        SAME = "same", _tl("O‘zgarmagan")      # the screen had not changed since the frame before: not read again

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    contest = models.ForeignKey(Contest, on_delete=models.CASCADE, related_name="+")
    # the contest problem the participant had open (the focused page, else the last one)
    problem = models.ForeignKey(Problem, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    away = models.BooleanField(default=False)
    image = models.FileField(storage=screen_storage, upload_to=_shot_path, blank=True)
    dhash = models.CharField(max_length=128, blank=True)
    verdict = models.CharField(max_length=10, choices=Verdict.choices, default=Verdict.PENDING)
    hits = models.CharField(max_length=300, blank=True)
    warned = models.BooleanField(default=False)  # the participant was shown the warning for it
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes: ClassVar[list[models.Index]] = [models.Index(fields=["contest", "user", "at"])]


class DeviceSeen(models.Model):
    """A browser (random id kept in its localStorage) a participant used during a contest,
    from the tracker heartbeat. Two users on one device, or one user on two devices at
    the same time, is evidence for staff."""
    contest = models.ForeignKey(Contest, on_delete=models.CASCADE, related_name="+")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    device = models.CharField(max_length=64)
    ip = models.GenericIPAddressField(null=True, blank=True)  # the last one seen
    first_at = models.DateTimeField(auto_now_add=True)
    last_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("contest", "user", "device")


class AuditEntry(models.Model):
    """Who did what to a result, and why. Links are SET_NULL so the record outlives them."""
    class Action(models.TextChoices):
        DISQUALIFY = "disqualify", _tl("Diskvalifikatsiya")
        REQUALIFY = "requalify", _tl("Diskvalifikatsiya bekor")
        VOID = "void", _tl("Masala natijasi bekor")
        UNVOID = "unvoid", _tl("Masala natijasi tiklandi")
        PENALTY = "penalty", _tl("AI jarimasi: xato urinish, masala bloklandi")
        REJUDGE = "rejudge", _tl("Qayta tekshiruv")
        PUBLISH = "publish", _tl("Masalalar ochildi")
        RATING_APPLY = "rating_apply", _tl("Reyting hisoblandi")
        RATING_RECOMPUTE = "rating_recompute", _tl("Reyting qayta hisoblandi")
        FLAG_REVIEW = "flag_review", _tl("O‘xshashlik ko‘rildi")
        PROBLEM_DELETE = "problem_delete", _tl("Masala o‘chirildi")
        DAILY_SELECT = "daily_select", _tl("Kun masalasi tanlandi")
        CONTEST_DELETE = "contest_delete", _tl("Musobaqa o‘chirildi")
        USER_DELETE = "user_delete", _tl("Foydalanuvchi o‘chirildi")
        VERIFY = "verify", _tl("Shaxsi tasdiqlandi")
        UNVERIFY = "unverify", _tl("Shaxs tasdig‘i bekor")
        OFFICIAL_REVIEW = "official_review", _tl("Kodini tushuntirdi")
        OFFICIAL_APPLY = "official_apply", _tl("Rasmiy reyting qo‘llandi")
        PROBLEM_TOGGLE = "problem_toggle", _tl("Masala ko‘rinishi o‘zgardi")
        TAG_DELETE = "tag_delete", _tl("Mavzu o‘chirildi")
        PLAN_DELETE = "plan_delete", _tl("Kurs o‘chirildi")
        USER_EDIT = "user_edit", _tl("Foydalanuvchi tahrirlandi")
        CONTEST_EDIT = "contest_edit", _tl("Musobaqa tahrirlandi")
        UNPUBLISH = "unpublish", _tl("Masalalar yopildi")
        DUEL_VOID = "duel_void", _tl("Duel bekor qilindi")
        DAILY_SWAP = "daily_swap", _tl("Kun masalasi almashtirildi")
        DRAFT_PUBLISH = "draft_publish", _tl("Qoralama raund e’lon qilindi")

    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    action = models.CharField(max_length=20, choices=Action.choices)
    contest = models.ForeignKey(Contest, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    subject = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="+")
    note = models.CharField(max_length=300, blank=True)
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-at", "-id"]


class PracticeEvent(models.Model):
    """What the practice editor saw, for spotting solves copied from an AI: a paste attempt, code
    that appeared at once, the page opened, time spent in another window. Practice is not
    policed like a contest; these only feed the teacher's report (practice_report)."""
    class Kind(models.TextChoices):
        VIEW = "view"    # the problem page was opened
        PASTE = "paste"  # a long paste or drop into the editor (blocked on Beginner/Easy)
        BULK = "bulk"    # a large block of code appeared in one go, or typing too fast to be typing
        AWAY = "away"    # back from another window or tab; away_ms says how long

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    problem = models.ForeignKey(Problem, on_delete=models.CASCADE, related_name="+")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    away_ms = models.PositiveIntegerField(null=True, blank=True)
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes: ClassVar[list[models.Index]] = [models.Index(fields=["user", "problem", "at"])]


class PracticeReview(models.Model):
    """A teacher's decision on a practice solve the report flagged. Confirmed: it was not the
    student's own work, so it earns no practice points (sync_practice_points leaves it out)."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    problem = models.ForeignKey(Problem, on_delete=models.CASCADE, related_name="+")
    confirmed = models.BooleanField()  # False: looked at, nothing wrong
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("user", "problem")


class PracticeSnapshot(models.Model):
    """The practice editor's contents every few seconds and at each submit (the last KEEP per
    student and problem), so the server can tell code written in the editor from code that
    arrived some other way — which blocking the browser script can't hide."""
    KEEP = 60

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    problem = models.ForeignKey(Problem, on_delete=models.CASCADE, related_name="+")
    source = models.TextField()
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes: ClassVar[list[models.Index]] = [models.Index(fields=["user", "problem", "at"])]


class Report(models.Model):
    """What a signed-in user tells staff: a report about another user (a profile, a duel) or an appeal against
    their own result in a contest. Staff read them at /integrity/reports/ and mark them done."""
    class Kind(models.TextChoices):
        USER = "user", _tl("Shikoyat")
        APPEAL = "appeal", _tl("Apellyatsiya")
        AUTO = "auto", _tl("Avtomatik")  # the screen check (integrity/screen.py) raised it; no reporter

    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE,
                                 related_name="+")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    target = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                               related_name="+")
    contest = models.ForeignKey(Contest, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    link = models.CharField(max_length=300, blank=True)  # the page it was sent from
    text = models.CharField(max_length=600)
    created = models.DateTimeField(auto_now_add=True)
    done_at = models.DateTimeField(null=True, blank=True)
    done_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="+")
    outcome = models.CharField(max_length=400, blank=True)  # what staff tell the reporter when they close it

    class Meta:
        ordering = ["done_at", "-created", "-id"]


class ProctorFrame(models.Model):
    """Periodic low-res webcam snapshot captured during camera-proctored contests.
    Stored outside public /media/ serving and auto-purged after retention."""
    contest = models.ForeignKey(Contest, on_delete=models.CASCADE, related_name="proctor_frames")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    problem = models.ForeignKey(Problem, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    image = models.CharField(max_length=200)
    covered = models.BooleanField(default=False)
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes: ClassVar[list[models.Index]] = [models.Index(fields=["contest", "user", "at"])]
