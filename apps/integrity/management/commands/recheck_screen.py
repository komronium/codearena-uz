"""Reads a round's kept screen frames again with today's rules (integrity/screen.py) and lets go of what no longer
holds: a SUSPECT frame with no forbidden name left and every AWAY frame become CLEAN, keeping the picture only as a
sample (one per participant every screen.SAMPLE_EVERY), and an
open automatic report on a participant with no suspicious frame left is closed. Safe to re-run.

    python manage.py recheck_screen <contest_pk> [--dry-run]
"""
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.integrity import screen
from apps.integrity.models import Report, ScreenShot


class Command(BaseCommand):
    help = "Re-reads a round's kept screen frames with the current rules; closes automatic reports left without one."

    def add_arguments(self, parser):
        parser.add_argument("contest", type=int)
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, contest, dry_run, **opts):
        kept = ScreenShot.objects.filter(contest_id=contest, verdict__in=[ScreenShot.Verdict.SUSPECT,
                                                                          ScreenShot.Verdict.AWAY]).select_related("contest")
        cleared = still = 0
        for shot in kept:
            hits = []
            if shot.verdict == ScreenShot.Verdict.SUSPECT and shot.image:
                hits = screen.find_hits(screen.ocr(shot.image) or "", screen._round_text(shot.contest))
            if hits:
                still += 1
                if not dry_run and ", ".join(hits) != shot.hits:
                    shot.hits = ", ".join(hits)[:300]
                    shot.save(update_fields=["hits"])
                continue
            cleared += 1
            if not dry_run:
                sampled = ScreenShot.objects.filter(
                    contest_id=contest, user_id=shot.user_id, verdict=ScreenShot.Verdict.CLEAN,
                    at__gt=shot.at - screen.SAMPLE_EVERY, at__lte=shot.at).exclude(image="").exists()
                if shot.image and sampled:
                    shot.image.delete(save=False)
                shot.verdict, shot.hits = ScreenShot.Verdict.CLEAN, ""
                shot.save(update_fields=["verdict", "hits", "image"])
        suspects = set(ScreenShot.objects.filter(contest_id=contest, verdict=ScreenShot.Verdict.SUSPECT)
                       .values_list("user_id", flat=True))
        stale = Report.objects.filter(kind=Report.Kind.AUTO, contest_id=contest, done_at__isnull=True).exclude(
            target_id__in=suspects)
        closed = stale.count()
        if not dry_run:
            stale.update(done_at=timezone.now())
        self.stdout.write(f"{cleared} ta rasm toza deb o'chirildi, {still} ta shubhali qoldi, {closed} ta avtomatik "
                          f"shikoyat yopildi." + (" (dry run)" if dry_run else ""))
