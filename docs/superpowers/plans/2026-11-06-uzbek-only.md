# Uzbek only (faqat o'zbekcha) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans (inline) to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax.

**Goal:** The site speaks one language, Uzbek, at the plain address. English, the `/uz/` and `/en/` prefixes, the language switch, hreflang, and the content-translation machinery are gone.

**Architecture:** Today the main language is English (`LANGUAGE_CODE="en"`) and Uzbek lives under `/uz/` with the new-spelling catalog `locale_uz`. After: `LANGUAGE_CODE="uz"`, `LANGUAGES=[("uz", ...)]`, `LOCALE_PATHS=[locale_uz]`, so the plain address serves the same Uzbek as `/uz/` did. Old `/uz/...` and `/en/...` addresses answer 301 to the plain one (indexed links keep working). Stored data is NOT deleted: the `ContentTranslation` table, `User.language` and the `source_lang` columns stay (no destructive migration); only the code that read or wrote them goes.

**Tech Stack:** Django i18n (`gettext`, `locale_uz/uz/LC_MESSAGES/django.mo`, tracked), pytest (`config.settings.test`, run in Docker).

**Spec:** the owner's instruction in chat on 2026-11-06 ("no translations, only uzbek"; "no need translations"). Recon summary is above.

## Global Constraints

- No data is dropped: no migration removes a table or column in this plan.
- Old addresses: `/uz/<path>` and `/en/<path>` (and bare `/uz`, `/en`) redirect 301 to `/<path>` with the query string kept.
- The page language is always Uzbek: `<html lang="uz">`, `Content-Language: uz`, whatever the browser's `Accept-Language`, the old `ca_lang` cookie or `User.language` say.
- The test settings keep running against the Uzbek source strings (old spelling, `LOCALE_PATHS=[]`); tests that need the production catalog set `settings.LOCALE_PATHS = [BASE_DIR / "locale_uz"]` themselves.
- Every user-visible string stays Uzbek and inside `{% trans %}` / `gettext` (the codebase's convention); nothing new is added to any `.po` file.
- The 39-40 failures present at `7e876d6` are the baseline; compare by name and report any new one.

## Review Focus

- A visitor with an old `/en/problems/?page=2` or `/uz/problems/?page=2` bookmark lands on `/problems/?page=2`.
- A browser sending `Accept-Language: en` or a stale `ca_lang=en` cookie still gets Uzbek, with no redirect loop.
- Staff pages that listed translations (menu, dashboard counter, command palette) lose every link to the removed pages: no template reverses a URL that no longer exists (a 500 on every page).
- Saving a problem, course or contest in the staff editor still works without the "mark translations stale" hook.
- The public API still serves cities and schools (as stored) without a `lang` parameter.

---

### Task 1: Uzbek is the only language

**Files:**
- Modify: `config/settings/base.py` (`LANGUAGE_CODE`, `LANGUAGES`, `LOCALE_PATHS`, MIDDLEWARE entries), `config/settings/test.py` (`LANGUAGES`, `LOCALE_PATHS`)
- Modify: `apps/accounts/language.py` (rewrite: legacy-prefix redirect + Uzbek activation; remove `set_language`, cookie, `localize`, `split_path`, `path_codes`, `codes`, `preferred`, `pick`), `config/urls.py` (drop `set_language`), `apps/home/templatetags/seo.py` (`language_links`, `og_locales`), `apps/home/sitemaps.py` (no alternates), `templates/base.html` (`<html lang>`), `templates/_navbar.html` (drop the switch include), delete `templates/_lang_switch.html`
- Modify: `apps/accounts/tests.py` (language tests: delete or turn into the new behaviour), `apps/translations/test_english_main.py` (replace by the new test file)
- Test: `apps/accounts/test_uzbek_only.py`

**Interfaces:**
- Produces: `apps.accounts.language.UzbekOnlyMiddleware` (one middleware replacing `LanguagePathMiddleware` and `LanguageMiddleware`): a path equal to `/uz`, `/en`, or starting `/uz/`, `/en/` → `HttpResponsePermanentRedirect(rest + "?" + query)`; otherwise `translation.activate("uz")`, `request.LANGUAGE_CODE = "uz"`, response `Content-Language: uz`, `translation.deactivate()` after. `seo.language_links(context, robots="") -> ""` and `og_locales() -> '<meta property="og:locale" content="uz_UZ">'`.

- [ ] **Step 1: Write failing tests** in `apps/accounts/test_uzbek_only.py` (an autouse fixture sets the production values: `LANGUAGE_CODE="uz"`, `LANGUAGES=[("uz", "O‘zbekcha")]`, `LOCALE_PATHS=[BASE_DIR / "locale_uz"]`, and resets `set_script_prefix("/")` and the active language after each test):
  - `test_the_plain_address_is_uzbek`: GET `/accounts/login/` → 200, `Content-Language == "uz"`, `<html lang="uz"` in the body.
  - `test_old_prefixes_redirect_to_the_plain_address` (parametrised `/uz/problems/?page=2`, `/en/problems/?page=2`, `/uz`, `/en`, `/en/accounts/login/`): 301 and `Location` is the plain path with its query (`/` for the bare ones).
  - `test_accept_language_and_an_old_cookie_do_not_change_the_language`: client with `HTTP_ACCEPT_LANGUAGE="en"` and cookie `ca_lang=en` → 200, `Content-Language == "uz"`, no redirect.
  - `test_there_is_no_language_switch_or_hreflang`: the login page body has no `class="ca-lang"`, no `hreflang`, and exactly one `og:locale` (`uz_UZ`) with no `og:locale:alternate`; `reverse("set_language")` raises `NoReverseMatch`; POST `/i18n/language/` is 404.
  - `test_the_production_catalog_serves_the_new_spelling`: pick one msgid from `locale_uz/uz/LC_MESSAGES/django.po` whose msgstr differs from its msgid and assert `gettext(msgid) == msgstr` with the language activated (the implementer picks the entry).
- [ ] **Step 2: Run** `pytest apps/accounts/test_uzbek_only.py -v` → FAIL.
- [ ] **Step 3: Implement** as listed. Replace the two MIDDLEWARE entries by `apps.accounts.language.UzbekOnlyMiddleware` in the same slot (first language slot, before `SessionMiddleware`... keep the original order position of `LanguagePathMiddleware`). Fix every import of the removed helpers (`grep -rn "accounts.language"`). `<html lang="{{ LANGUAGE_CODE|default:'uz' }}">`.
- [ ] **Step 4: Run** `pytest apps/accounts/test_uzbek_only.py -v` → PASS; then update/delete the language tests in `apps/accounts/tests.py` and delete `apps/translations/test_english_main.py`; run `pytest -q -n auto` and compare failures with the baseline (none new).
- [ ] **Step 5: Commit** `git add -A config apps templates && git commit -m "feat(i18n): Uzbek is the only language; /uz/ and /en/ redirect to the plain address"`

### Task 2: Remove the content-translation machinery

**Files:**
- Delete: `apps/moderation/translations.py`, `templates/moderation/translations.html`, `templates/moderation/translation_edit.html`, `apps/translations/service.py`, `apps/translations/jobs.py`, `apps/translations/management/commands/{translate_content,export_translations,import_translations}.py`, `apps/translations/tests.py`
- Modify: `apps/moderation/urls.py` (6 translation routes), `apps/moderation/views.py` (3 `translations.stale(...)` hooks), `templates/_mod_tabs.html`, `templates/_nav.html`, `templates/base.html` (command-palette entry), `templates/moderation/dashboard.html`, `apps/home/context_processors.py` (`translations` todo), `apps/translations/mixin.py` + `apps/translations/apps.py` (no `Template.render` patch, no cache signals; `Translatable` stays as a plain abstract base so model inheritance and migrations are untouched), `apps/problems/views.py`, `apps/contests/views.py`, `apps/learn/views.py`, `apps/accounts/management/commands/telegram_notifications.py` (`localized`), `apps/api/serializers.py` (`confirmed_text`), `apps/home/sitemaps.py` (`ready_ids`), `apps/home/templatetags/seo.py` (`_untranslated`), `templates/problems/detail.html` (`translation_pending` note)
- Test: `apps/moderation/test_no_translations.py`

**Interfaces:**
- Consumes: Task 1.
- Produces: no `moderation:translations*` URL names; `Translatable` (abstract, no behaviour); `localized(obj, field)` and `confirmed_text(...)` no longer exist (callers read the field).

- [ ] **Step 1: Write failing tests**: (a) `test_no_translation_urls_remain`: `reverse("moderation:translations")` raises `NoReverseMatch`, and GET `/moderation/translations/` as staff is 404; (b) `test_staff_pages_render_without_the_translation_links`: staff GET of `moderation:dashboard`, `moderation:queue`, `moderation:problems`, `moderation:contests` and `moderation:plans` → 200 and no `translations` in the response body's links; (c) `test_saving_a_problem_course_and_contest_still_works`: staff edits an existing problem (POST `moderation:problem_edit`), a plan (`plan_edit`) and a contest (`contest_edit`) with a changed title → 302 and the new title is stored (reuse the helpers in `apps/moderation/tests.py`); (d) `test_a_page_shows_the_authors_text_even_if_a_translation_row_exists`: create a `ContentTranslation` for a problem title (the table stays) and GET the problem page → it shows the original title, not the stored translation; (e) `test_the_api_serves_stored_text`: `/api/v1/problems/<slug>/` returns the original title.
- [ ] **Step 2: Run** them → FAIL.
- [ ] **Step 3: Implement** the deletions and edits above; `apps.translations` stays in `INSTALLED_APPS` (model + migrations). Read each call site before editing; replace `localized(obj, "title")` by `obj.title` style access.
- [ ] **Step 4: Run** the new tests → PASS; `pytest -q -n auto` against the baseline.
- [ ] **Step 5: Commit** `git add -A apps templates config && git commit -m "refactor(i18n): remove the content-translation machinery (data stays)"`

### Task 3: English leftovers

**Files:**
- Delete: `locale/en/` (catalog), `apps/api/english.py`, the English-only dev tooling under `tools/` after reading it (`i18n_en.json`, and the scripts that only build the English catalog; keep `uz_alphabet.py` and anything that builds `locale_uz`)
- Modify: `apps/api/serializers.py` and `apps/api/views.py` (no `lang` parameter: city and school as stored), `apps/api/tests.py`, `config/settings/test.py` (`LOCALE_PATHS = []`), `README.md` (remove the English / translations sections, add "Uzbek only" with the `/uz/` and `/en/` redirects), `docs/api.md` (drop `lang`)
- Test: `apps/api/test_uzbek_only.py`

**Interfaces:** Consumes Tasks 1-2.

- [ ] **Step 1: Write failing tests**: `test_api_user_has_city_and_school_as_stored` (a user with `location="Toshkent"` and `school="X"` → the API returns them unchanged, with and without `?lang=en`); `test_no_english_catalog_or_module_remains` (`locale/en` does not exist; `import apps.api.english` raises `ImportError`).
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** Before deleting a tool, grep for its use in README/Dockerfile/scripts and keep what `locale_uz` still needs.
- [ ] **Step 4: Run** the new tests → PASS; full suite against the baseline.
- [ ] **Step 5: Commit** `git add -A && git commit -m "chore(i18n): drop the English catalog, API English spellings and tooling"` (check `git status` first: stage only this task's files).

## Final check

Start the app from this worktree in Docker (`config.settings.dev` with Redis), open `/`, `/problems/`, `/uz/problems/?page=2` (expect 301 to `/problems/?page=2`) and `/en/` (301 to `/`) in the browser, confirm there is no language switch and all text is Uzbek, and open a staff page to confirm the menu has no "Tarjimalar".
