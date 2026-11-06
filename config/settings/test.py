from .base import *  # noqa: F401,F403

DEBUG = True
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# Most tests post submissions directly; the editor rule has its own tests (override_settings).
PRACTICE_REQUIRE_EDITOR = False
# Most tests were written against the Uzbek source strings (the old spelling), so the suite runs without the catalog
# production serves (locale_uz, the new spelling). apps/accounts/test_uzbek_only.py turns the production setup on.
LANGUAGE_CODE = "uz"
LANGUAGES = [("uz", "O‘zbekcha")]
LOCALE_PATHS = []
RQ_ASYNC = False  # jobs run inline, so a test sees their result
GUEST_CACHE_SECONDS = 0

# The account gate has its own tests (override_settings); everyone else's test users go straight in.
ACCOUNT_GATE = False

# Likewise the approval wall has its own tests (the settings fixture); other apps' test users are already in.
VERIFICATION_REQUIRED = False

# Hundreds of tests create users with a password; the site's 300k-round hasher costs about a tenth of a second each time.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
