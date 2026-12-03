from django.core.management.base import BaseCommand

from apps.integrity.screen import KEEP_DAYS, purge


class Command(BaseCommand):
    help = (f"Screen check housekeeping: {KEEP_DAYS} days after a round, delete its screenshots (except of "
            "participants staff disqualified or struck a problem of) and requeue frames stuck unread.")

    def handle(self, *args, **options):
        pictures, rows = purge()
        if pictures or rows:
            self.stdout.write(f"purge_screen: {pictures} pictures, {rows} rows deleted")
