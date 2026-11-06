"""The page language. The site speaks one language, Uzbek, at the plain address: what the browser's Accept-Language says, an
old language cookie or the language saved on an account (User.language, no longer used) change nothing. The addresses
the site once had per language (/uz/problems/ and, before that, /en/problems/) answer 301 to the plain address, so
old links and indexed pages keep working."""
from django.conf import settings
from django.http import HttpResponsePermanentRedirect
from django.utils import translation

# the prefixes the site once had, for the redirect
LEGACY_PREFIXES = ("uz", "en")


class UzbekOnlyMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path_info
        for code in LEGACY_PREFIXES:
            if path == f"/{code}" or path.startswith(f"/{code}/"):
                rest = path[len(code) + 1:] or "/"
                query = request.META.get("QUERY_STRING")
                return HttpResponsePermanentRedirect(rest + (f"?{query}" if query else ""))
        lang = settings.LANGUAGE_CODE
        translation.activate(lang)
        request.LANGUAGE_CODE = lang
        try:
            response = self.get_response(request)
        finally:
            translation.deactivate()
        response.headers.setdefault("Content-Language", lang)
        return response
