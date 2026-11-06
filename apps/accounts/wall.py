"""The wall around a closed site (apps.accounts.verification): somebody who is not signed in sees the login page and
nothing else, except the few addresses sign-in itself, the Telegram bot, the health check and the public read-only API
need. Signed-in people are never held here (what an unverified one may do is decided per action, by
`verified_required`). Off with VERIFICATION_REQUIRED=0."""

from django.conf import settings
from django.contrib.auth.views import redirect_to_login

from . import verification

# a request path (the language prefix is already gone: LanguagePathMiddleware runs earlier) starting with one of these
# is open to everybody
OPEN_PREFIXES = (
    "/accounts/login/", "/accounts/register/", "/accounts/google/", "/accounts/password-reset/", "/accounts/reset/",
    "/accounts/verify-email/", "/accounts/telegram/",
    "/i18n/", "/api/v1/", "/healthz", "/robots.txt", "/sitemap", "/favicon", "/manifest.webmanifest",
)


class VerificationWallMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if verification.required() and user is not None and not user.is_authenticated and not self._open(request):
            return redirect_to_login(request.get_full_path())
        return self.get_response(request)

    @staticmethod
    def _open(request) -> bool:
        path = request.path_info
        return path.startswith(OPEN_PREFIXES) or path.startswith((settings.STATIC_URL, settings.MEDIA_URL))
