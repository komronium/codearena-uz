"""Who is let in. The site is closed to people the owner does not know: an account can read problems and try them on
the samples, but submitting, joining a contest, dueling and joining a club wait until staff approve the person's
application (their name and group). Staff are always in. Turned off with VERIFICATION_REQUIRED=0 (the test settings
do, so other apps' tests need no approval)."""

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import User, VerificationRequest


class VerificationError(Exception):
    pass


class AlreadyVerified(VerificationError):
    pass


class AlreadyPending(VerificationError):
    pass


def required() -> bool:
    return bool(getattr(settings, "VERIFICATION_REQUIRED", True))


def _approved(user) -> bool:
    return bool(user.is_staff or user.verified_at)


def is_verified(user) -> bool:
    """May this person submit, join contests, duel and join clubs? Anonymous never; everybody when the feature is off."""
    if not user.is_authenticated:
        return False
    return not required() or _approved(user)


def pending_request(user) -> VerificationRequest | None:
    return user.verification_requests.filter(status=VerificationRequest.Status.PENDING).first()


def apply(user, *, first_name: str, last_name: str, group: str, note: str = "") -> VerificationRequest:
    """Record an application. Never creates a second pending one, and never one for somebody already in."""
    if _approved(user):
        raise AlreadyVerified
    try:
        with transaction.atomic():  # the savepoint keeps a lost race from poisoning the caller's transaction
            return VerificationRequest.objects.create(
                user=user, first_name=first_name.strip(), last_name=last_name.strip(),
                group=group.strip(), note=note.strip())
    except IntegrityError:
        raise AlreadyPending from None


def _decide(req: VerificationRequest, by, status: str, reason: str = "") -> bool:
    """Close a pending application once. False, and nothing changed, if it was already decided (two staff clicking)."""
    with transaction.atomic():
        row = VerificationRequest.objects.select_for_update().select_related("user").get(pk=req.pk)
        if row.status != VerificationRequest.Status.PENDING:
            req.status = row.status  # the caller's object learns what happened
            return False
        row.status, row.decided_by, row.decided_at = status, by, timezone.now()
        row.reject_reason = reason.strip()[:200]
        row.save(update_fields=["status", "decided_by", "decided_at", "reject_reason"])
        if status == VerificationRequest.Status.APPROVED:
            User.objects.filter(pk=row.user_id).update(
                verified_at=row.decided_at, first_name=row.first_name, last_name=row.last_name)
    req.status, req.decided_by, req.decided_at, req.reject_reason = row.status, row.decided_by, row.decided_at, row.reject_reason
    return True


def approve(req: VerificationRequest, by) -> bool:
    return _decide(req, by, VerificationRequest.Status.APPROVED)


def reject(req: VerificationRequest, by, reason: str = "") -> bool:
    return _decide(req, by, VerificationRequest.Status.REJECTED, reason)
