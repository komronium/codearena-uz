"""Who is let in. The site is closed to people the owner does not know: an account can read problems and try them on
the samples, but submitting, joining a contest, dueling and joining a club wait until staff approve the person's
application (their name and group). Staff are always in. Turned off with VERIFICATION_REQUIRED=0 (the test settings
do, so other apps' tests need no approval)."""

import html

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone, translation
from django.utils.translation import gettext as _t

from .models import Notification, User, VerificationRequest
from .notifications import notify
from .telegram import queue_notification

APPLY_URL = "/accounts/verify/"  # accounts:verify_apply; spelled out so a notification never needs the URL conf
REVIEW_URL = "/moderation/verifications/"  # moderation:verifications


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
            req = VerificationRequest.objects.create(
                user=user, first_name=first_name.strip(), last_name=last_name.strip(),
                group=group.strip(), note=note.strip())
    except IntegrityError:
        raise AlreadyPending from None
    transaction.on_commit(lambda: notify_staff(req))
    return req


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
    transaction.on_commit(lambda: notify_decision(req))
    return True


def approve(req: VerificationRequest, by) -> bool:
    return _decide(req, by, VerificationRequest.Status.APPROVED)


def reject(req: VerificationRequest, by, reason: str = "") -> bool:
    return _decide(req, by, VerificationRequest.Status.REJECTED, reason)


def notify_staff(req: VerificationRequest) -> None:
    """Tell every active staff member on Telegram that someone applied (text only: the page decides)."""
    text = html.escape("{}: {} {} ({}) — @{}\n".format(
        _t("Yangi ariza"), req.first_name, req.last_name, req.group, req.user.username)) \
        + f"{settings.SITE_URL.rstrip('/')}{REVIEW_URL}"
    for staff_id in User.objects.filter(is_staff=True, is_active=True).values_list("pk", flat=True):
        queue_notification(staff_id, "notify_applications", f"verify-new-{req.pk}", text, quiet=False)


def notify_decision(req: VerificationRequest) -> None:
    """Tell the applicant, in their own language, in the bell and on Telegram, how it went."""
    approved = req.status == VerificationRequest.Status.APPROVED
    with translation.override(req.user.language or settings.LANGUAGE_CODE):
        if approved:
            text = _t("Arizangiz tasdiqlandi. Endi masala yuborishingiz va musobaqalarda qatnashishingiz mumkin.")
        else:
            text = _t("Arizangiz rad etildi.")
            if req.reject_reason:
                text += f" {req.reject_reason}."
            text += " " + _t("Ma’lumotlarni to‘g‘rilab qayta yuborishingiz mumkin.")
    key = f"verify-{req.status}-{req.pk}"
    notify(req.user_id, Notification.Kind.VERIFY, key, text, "/" if approved else APPLY_URL)
    queue_notification(req.user_id, "notify_applications", key, html.escape(text), quiet=False)
