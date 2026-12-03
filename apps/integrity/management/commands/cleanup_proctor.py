"""Delete old webcam proctoring snapshots and empty directories after retention expires."""
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.integrity.models import ProctorFrame


class Command(BaseCommand):
    help = "Delete ProctorFrame files and rows older than --days (default 14)."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=14, help="Retention period in days (default 14)")

    def handle(self, *args, **opts):
        cutoff = timezone.now() - timedelta(days=opts["days"])
        root = (Path(settings.MEDIA_ROOT) / "proctor").resolve()
        old = ProctorFrame.objects.filter(at__lt=cutoff)
        paths = list(old.values_list("image", flat=True))
        deleted, _ = old.delete()
        files_removed = 0
        for rel in paths:
            try:
                target = (Path(settings.MEDIA_ROOT) / rel).resolve()
                if target.is_relative_to(root) and target.is_file():
                    target.unlink()
                    files_removed += 1
            except OSError:
                pass
        if root.is_dir():
            for d in sorted((p for p in root.rglob("*") if p.is_dir()), reverse=True):
                try:
                    d.rmdir()
                except OSError:
                    pass
        if opts.get("verbosity", 1) > 0:
            self.stdout.write(f"cleanup_proctor: {deleted} row(s), {files_removed} file(s) removed")
