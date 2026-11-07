"""Work that moves many ratings runs in the worker (the "default" queue), so a staff click returns at once."""
import django_rq
from django.conf import settings

from . import rating
from .models import Contest


def apply_rating(contest_id: int) -> bool:
    """Apply a finished rated contest's rating (rating.apply_rating is idempotent)."""
    applied = rating.apply_rating(Contest.objects.get(pk=contest_id))
    if applied:  # only the first time: a replay of old rounds must not tell anyone again
        from apps.accounts.telegram import notify_rating_changes
        notify_rating_changes(contest_id)
    return applied


def rerate_user(user_id: int) -> int:
    """Staff approved somebody or took the approval back: redo the rated rounds they played (rating.rerate_user)."""
    return rating.rerate_user(user_id)


def run(func, *args):
    """Queue `func(*args)` for the worker; with RQ_ASYNC off (tests, a dev box without a worker) run it now."""
    if getattr(settings, "RQ_ASYNC", True):
        return django_rq.get_queue("default").enqueue(func, *args, job_timeout=600)
    return func(*args)
