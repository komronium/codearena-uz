# No countries (davlatlarsiz) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans (inline). Steps use checkbox (`- [ ]`) syntax.

**Goal:** The site has no notion of a person's country: nobody is asked for one, no page filters or labels by it, no flags, and the API no longer serves it. City and school stay, with Uzbekistan's lists.

**Architecture:** Stop using, don't delete data. `User.country` (the column) and stored values stay; every form, gate, filter, template, flag, API field and staff page that read or wrote it goes. The city and school pickers keep their lists for Uzbekistan only (the one list the site needs); the picker script and the forms use the constant `"UZ"` where they used the chosen country, so `canon_city(country, text)` and `canon_school(country, text)` keep their signatures (migrations 0024 and 0026 call them). A person whose stored city is not on the list shows under the picker's "Boshqa…" text box, as an unlisted value already did.

**Tech Stack:** Django forms and templates, `static/js/places.js` (plain JS, no build step), pytest in Docker.

**Spec:** the owner's instruction in chat on 2026-11-06 ("no need countries", "no countries"). Based on `feature/combined`.

## Global Constraints

- No migration, no dropped column or table, no data rewritten. `User.country` stays in the model (comment: unused, kept as stored).
- `apps.accounts.places` keeps `canon_city(country, text)` and `canon_school(country, text)` with these signatures; `CITIES`/`SCHOOLS`/`ALIASES`/`_SCHOOL_HINTS` keep only the `"UZ"` key.
- The account gate (`apps/accounts/onboarding.py`) asks for first name, city and email only (no `country`, no "Davlat").
- The public API drops `country`, `country_name` and `?country=`; `docs/api.md` says so. (An external consumer filtering by country gets everyone: say so in the final report.)
- No flag image or `{% flag %}` anywhere; `static/flags/` is removed.
- The user's own data export (`accounts:export_data`) keeps what is stored, country included.
- Every user-visible string stays Uzbek inside `{% trans %}`/`gettext`; the catalog is rebuilt at the end with `tools/i18n_build.py` (polib in a scratch dir).
- The 39 failures present at `7e876d6` are the baseline.

## Review Focus

- A user who has a name, a city and a confirmed email but no country is not held by the gate, and one whose old country is "US" is not either.
- Saving the profile without any `country` field works and tidies the city spelling ("bukhara" → "Buxoro").
- `?country=UZ` (an old bookmark) on the rating, top, duel, badge and club pages changes nothing and shows no error.
- No template reverses or reads a removed thing (`flag` tag, `geo.countries`, `form.fields.country`): every board and profile page renders.
- A stored foreign city ("Moskva") still shows on the profile and in the picker's text box and is not wiped on save.

---

### Task 1: Nobody is asked for a country

**Files:**
- Modify: `apps/accounts/onboarding.py`, `apps/accounts/forms.py`, `apps/accounts/views.py` (welcome and profile pieces only), `apps/accounts/places.py` (UZ only), `static/js/places.js`, `templates/accounts/_place_fields.html`, `templates/accounts/welcome.html` and `profile_edit.html` if they mention a country, `apps/moderation/forms.py` (`UserForm`), `apps/moderation/views.py` (users list filter), `templates/moderation/users.html`, `templates/moderation/user_form.html`, `apps/accounts/models.py` (comment only)
- Test: `apps/accounts/test_no_countries.py`

**Interfaces:**
- Produces: `onboarding.REQUIRED = [("first_name", "Ism"), ("location", "Shahar"), ("email", "Email")]`; `_ProfileFields`, `WelcomeForm`, `ProfileEditForm` without a `country` field; `places.payload()` returns `{"cities": {"UZ": ...}, "schools": {"UZ": ...}, "other": OTHER}`; the picker script reads `data.cities.UZ` and `data.schools.UZ`.

- [ ] **Step 1: Write failing tests** (feature settings: `settings.ACCOUNT_GATE = True`, `LANGUAGE_CODE` etc. as in the suite):
  - `test_the_gate_asks_no_country`: a user with `first_name`, `location`, `email`, `email_verified_at`, `country=""` → `onboarding.missing(user) == []` and `needs_gate(user)` False; the same with `country="US"`; `"Davlat"` not in `onboarding.missing(User(username="x"))`.
  - `test_profile_forms_have_no_country_field`: `"country" not in ProfileEditForm().fields` and not in `WelcomeForm(instance=user).fields`.
  - `test_the_profile_saves_without_a_country_and_tidies_the_city`: logged-in user POST `profile_edit` with username, first name, email, `location="bukhara"` and no country → 302 and `location == "Buxoro"`, the old `country` value unchanged.
  - `test_a_foreign_city_survives_a_save`: user with `location="Moskva"`, POST the profile with `location="__other__"` and `location_other="Moskva"` → stays "Moskva".
  - `test_the_profile_and_welcome_pages_show_no_country_picker`: GET `profile_edit` and `welcome` → no `id_country`, no `name="country"`.
  - `test_places_are_uzbekistan_only`: `places.CITIES` and `places.SCHOOLS` have exactly the key `"UZ"`; `payload()["cities"]` too; `static/js/places.js` has no `id_country` and no `country.value`.
  - `test_staff_user_pages_have_no_country`: staff GET of `moderation:users` and a user's edit form → no `name="country"`, no "Davlat"; `?country=UZ` on the list changes nothing (same rows as without it).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.** In the forms, wherever `data.get("country", "")` fed `canon_city`/`canon_school`, pass `"UZ"`. In `places.js` delete the country select handle and its change listener and read `data.cities.UZ` / `data.schools.UZ`. `_place_fields.html` loses the country `<div>`; the `side` layout becomes a single city field (keep the `side` argument working: callers pass it).
- [ ] **Step 4: Run** the new tests → PASS; fix or delete the old tests that required a country (list them in the commit message); full suite against the baseline.
- [ ] **Step 5: Commit** `git add -A apps static templates docs && git commit -m "feat(profile): nobody is asked for a country; pickers list Uzbekistan only"`

### Task 2: No country on the boards, no flags

**Files:**
- Modify: `apps/accounts/geo.py` (filters: city and school), `apps/accounts/views.py` (the four board views that pass `country`), `templates/accounts/_geo_filters.html`, `_board_tools.html`, `rating.html`, `top.html`, `duel_board.html`, `badge_board.html`, `club.html`, `_u7.html`, `profile.html`, `templates/contests/_standings_live.html`, `templates/integrity/contest_report.html`, `apps/accounts/templatetags/places.py` (delete `flag`)
- Test: `apps/accounts/test_no_countries.py`

**Interfaces:**
- Consumes: Task 1.
- Produces: `geo.board_geo(request, rows)` where `rows` are `(city, school)` pairs; it returns `(cond, ctx)` with `cond` keys `location` and `school` only and `ctx["geo"]` keys `cities`, `schools`, `city`, `school`, `active`.

- [ ] **Step 1: Write failing tests**: `test_board_geo_filters_by_city_and_school_only` (rows of `(city, school)`; request `?city=Buxoro&country=UZ` → `cond == {"location": "Buxoro"}`, no `countries` key in the context); `test_old_country_links_change_nothing` (GET `accounts:rating`, `top`, `duel_board`, `badge_board` with `?country=UZ` → 200 and the same player rows as without it); `test_no_page_draws_a_flag_or_a_country_word` (render those pages plus a profile and a contest's standings: no `ca-flag`, no "Davlat", no `flags/`); `test_templates_never_mention_country_or_flag_tag` (scan `templates/**/*.html` for `{% flag`, `geo.countries`, `.country`; none).
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement** (the four views pass `(location, school)` pairs and drop `country` from the conditions). **Step 4:** tests PASS, full suite against the baseline. **Step 5: Commit** `git commit -m "feat(boards): no country filter or flags on the boards and profiles"`

### Task 3: The API, the country list and the flags are gone

**Files:**
- Delete: `apps/accounts/countries.py`, `static/flags/`
- Modify: `apps/api/serializers.py`, `apps/api/views.py`, `docs/api.md`, `apps/accounts/models.py` (`country_name` property removed), `apps/problems/management/commands/seed_demo.py` (no `country=`), `README.md` (one line), `locale_uz` (rebuild)
- Test: `apps/api/test_no_countries.py`

**Interfaces:** Consumes Tasks 1-2. Produces: `user_item` without `country`/`country_name`; `/api/v1/users/?country=` ignored.

- [ ] **Step 1: Write failing tests**: `test_the_api_serves_no_country` (a user stored with `country="UZ"`: `/api/v1/users/<name>/` and the list rows have neither key, `/api/v1/users/?country=US` returns the same people as without); `test_no_country_module_or_flags_remain` (`apps.accounts.countries` import raises `ModuleNotFoundError`; `static/flags` does not exist); `test_the_docs_do_not_promise_a_country` (`docs/api.md` has no `country`).
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement**; grep for every remaining import of `countries` and `country_name` first. Update API tests that read `country`. **Step 4:** PASS and the full suite. Rebuild `locale_uz` (`python tools/i18n_build.py`). **Step 5: Commit** `git commit -m "chore: remove the country list, flags and the API's country fields"`

## Final check

Run the app in Docker from this worktree; sign in as a student and as admin; open the profile editor (city and school pickers, no country), `/accounts/rating/?country=UZ`, a profile and a standings page; confirm there is no flag or country word anywhere.
