from django.utils.functional import SimpleLazyObject

from .models import User
from .tiers import TIER_ORDER, pogona_of, rating_tier, tier_label


def _claim_tier_up(user) -> dict | None:
    """Record the user's current step; a congratulation when it is higher than the one last shown. The UPDATE is
    conditional on the old value, so two tabs loading at once can't both congratulate; the first visit only records,
    a drop is recorded silently. seen_tier holds the step's key (the old Codeforces name), never what is shown."""
    now, seen = rating_tier(user.rating), user.seen_tier
    if seen == now:
        return None
    claimed = User.objects.filter(pk=user.pk, seen_tier=seen).update(seen_tier=now)
    user.seen_tier = now
    if claimed and seen and TIER_ORDER.get(now, 0) > TIER_ORDER.get(seen, 0):
        return {"name": now, "label": tier_label(now), "pogona": pogona_of(now), "was": seen, "was_label": tier_label(seen)}
    return None


def tier_up(request):
    """{"tier_up": ...}: lazy, so the tier is only claimed by a page that actually draws the
    dialog (base.html asks for it); django-rq's admin pages and htmx fragments never do."""
    user = getattr(request, "user", None)
    if not (user and user.is_authenticated) or request.headers.get("HX-Request"):
        return {}
    return {"tier_up": SimpleLazyObject(lambda: _claim_tier_up(user))}


CONTEST_HOLD = {"detail", "submissions", "begin", "virtual", "clarifications"}


def new_badges(request):
    """{"new_badges": [...]}: badge levels the user reached and hasn't been shown, for the award window in
    base.html; lazy, so only a page that draws it pays. The events that lift a badge store it at once
    (badges.award); a full recount here, at most every SYNC_EVERY seconds, catches anything else. A duel
    question's page never shows it: the award waits for the result page; nor do the pages a contest is solved on."""
    user = getattr(request, "user", None)
    if not (user and user.is_authenticated) or request.headers.get("HX-Request"):
        return {}
    match = getattr(request, "resolver_match", None)
    if match is not None and (match.url_name == "duel_play" or (match.namespace == "contests" and match.url_name in CONTEST_HOLD)):
        return {}  # (the award waits for a calm page: not in a duel question, not while a contest is being solved)

    def claim():
        from django.core.cache import cache

        from . import badges
        if cache.add(f"badges-sync:{user.pk}", 1, SYNC_EVERY):
            badges.sync(user)
        return badges.unseen(user)
    return {"new_badges": SimpleLazyObject(claim)}


SYNC_EVERY = 300


def gate_nudge(request):
    """{"gate_nudge": ...}: what a signed-in user still owes the account gate, for the slim banner."""
    user = getattr(request, "user", None)
    if not (user and user.is_authenticated) or request.headers.get("HX-Request"):
        return {}
    from . import onboarding
    return {"gate_nudge": onboarding.nudge(user)}


def verify_nudge(request):
    """{"verify_nudge": {"state": "apply" | "pending" | "rejected"}}: what a signed-in person who staff have not let in
    yet should be told in the slim banner (apps.accounts.verification); nothing for the approved and for staff."""
    user = getattr(request, "user", None)
    if not (user and user.is_authenticated) or request.headers.get("HX-Request"):
        return {}
    from . import verification
    if verification.is_verified(user):
        return {}
    last = user.verification_requests.values_list("status", flat=True).first()  # the newest: Meta.ordering is -created_at
    return {"verify_nudge": {"state": last if last in ("pending", "rejected") else "apply"}}
