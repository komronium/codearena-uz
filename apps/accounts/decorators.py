from functools import wraps

from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.shortcuts import redirect
from django.utils.translation import gettext as _t


def verified_required(view):
    """Staff-approved people only (apps.accounts.verification): put it under @login_required. Everybody else is sent to
    the application page; a fetch or htmx call (the editor's submit, say) gets the message as JSON with a 403, since
    it cannot follow a redirect to a page."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        from . import verification
        if verification.is_verified(request.user):
            return view(request, *args, **kwargs)
        message = _t("Avval tasdiqlanishingiz kerak: ariza yuboring.")
        h = request.headers
        if h.get("X-Fetch") == "1" or h.get("HX-Request") or "application/json" in h.get("Accept", ""):
            return JsonResponse({"error": message}, status=403)
        messages.info(request, message)
        return redirect("verify_apply")
    return wrapper


def setter_required(view):
    """Staff and the trusted writers (User.is_setter): the problem editor. Guests go to the login page, anybody else
    signed in gets a 403."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        user = request.user
        if not user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not (user.is_active and (user.is_staff or user.is_setter)):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper


def staff_required(view):
    """The site has no Django admin; staff pages use this instead of staff_member_required
    (which would redirect to the removed admin login). Guests go to LOGIN_URL; a signed-in user
    who isn't staff gets 403, since a login form would only puzzle someone already signed in."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        user = request.user
        if not user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not (user.is_active and user.is_staff):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper
