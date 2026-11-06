# Study place and group Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans (inline). Steps use checkbox (`- [ ]`) syntax.

**Goal:** Every approved person has a study place (a university from the list, or one they write) and a group. They state both in the application; staff can correct them while approving; the boards can be filtered by group.

**Architecture:** `User.group` (new, free text, max 80) next to the existing `User.school`. `VerificationRequest` gains `school`. The application form reuses the school picker (`static/js/places.js`, list or "Boshqa…" text box) in a school-only layout. `verification.approve(req, by, corrections=None)` applies the (possibly corrected) name, school and group to the request and the user in one transaction. Staff review one application on its own page. `geo.board_geo` rows become `(city, school, group)` and a group filter joins city and school.

**Tech Stack:** Django, migration `accounts/0037_study_group.py` (two additive columns, no data change), pytest in Docker.

**Spec:** the owner's message in chat on 2026-11-06 (university chosen or written, group written, staff corrects while approving, every user has a group, filter by group, ratings too).

## Global Constraints

- Additive migration only: `User.group CharField(max_length=80, blank=True, default="")` and `VerificationRequest.school CharField(max_length=150, blank=True, default="")`.
- The application requires first name, last name, study place and group; the note stays optional. A listed university is stored in its list spelling; a written one goes through `places.canon_school("UZ", text)`.
- Staff correct first name, last name, study place and group on the review page; what staff submit is what is stored on the application and the user. A plain approve (no corrections) stores what the applicant wrote.
- The user cannot edit their group in the profile (staff set it: on approval or in the staff user form); the profile and the staff user form show it. The study place stays editable in the profile as before.
- The group filter shows only groups of people on the board, with counts, and, like city and school, narrows by the other choices; an unknown `?group=` is ignored.
- Every user-visible string is Uzbek in `{% trans %}`/`gettext`; the catalog is rebuilt at the end (`tools/i18n_build.py`, polib in a scratch dir).
- The 38 failures present at the start of this branch are the baseline (compare by name).

## Review Focus

- A person who picks "Boshqa…" and writes nothing is refused ("O‘quv joyini yozing"), and one who writes a known university in free text gets the list's spelling.
- Two staff approve the same application, one with corrections: the second does nothing and the first's corrections stand.
- Corrections that blank a required field (empty group) are refused on the review page and nothing changes.
- A user with no group (everyone before this change) appears on the boards unfiltered and in no group list, and the group dropdown is hidden while nobody has a group.
- Approving copies the school and group onto the user, and the profile and the rating filter show them at once.

---

### Task 1: The application asks for a study place; the group lands on the user

**Files:**
- Modify: `apps/accounts/models.py` (`User.group`, `VerificationRequest.school`), `apps/accounts/migrations/0037_study_group.py` (generated), `apps/accounts/forms.py` (`VerificationForm`), `apps/accounts/verification.py` (`apply`, `approve`, `_decide`, `notify_staff`), `apps/accounts/views.py` (`verify_apply`), `templates/accounts/verify_apply.html`, `templates/accounts/_place_fields.html` (a `school_only` mode), `static/js/places.js` (works without a city box)
- Test: `apps/accounts/test_study_group.py`

**Interfaces:**
- Produces: `apply(user, *, first_name, last_name, school, group, note="")`; `approve(req, by, corrections: dict | None = None) -> bool` where `corrections` may hold `first_name`, `last_name`, `school`, `group`; `VerificationForm` fields `first_name last_name school school_other group note` with `clean()` leaving `cleaned_data["school"]` as the final text; `_place_fields.html` accepts `school_only=True`.

- [ ] **Step 1: Write failing tests:** `test_the_application_needs_a_study_place_and_a_group` (POST without school or without group → 200 form with errors, no request); `test_a_listed_university_is_stored_in_the_lists_spelling` (POST school "Osiyo xalqaro universiteti" → request.school equal; POST `school="__other__"`, `school_other="oxu 2-att-25"` → "Osiyo xalqaro universiteti"; POST `school="__other__"` with an empty text → refused); `test_a_written_unlisted_place_is_kept` ("12-maktab" stays); `test_approving_copies_school_and_group_to_the_user` (user.school, user.group, names; the profile page shows the group); `test_approve_with_corrections_stores_the_corrected_values` (corrections change group "CS-2" → "CS-21", names, school; request and user both hold the corrected values); `test_a_second_decision_keeps_the_first_corrections` (approve with corrections, then approve with others → False, the first stand); `test_the_application_page_offers_the_school_picker_and_no_city` (GET has `id="id_school"`, no `id_location`); update the existing verification tests' `GOOD` payload with `school`.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement** the interfaces above; `notify_staff` text gains the study place; `_place_fields.html` with `school_only` renders only the school block, and `places.js` guards every use of the city elements.
- [ ] **Step 4: Run** the new and existing verification tests → PASS; full suite against the baseline.
- [ ] **Step 5: Commit** `git add -A apps templates static docs && git commit -m "feat(verification): the application asks for a study place; approval stores school and group"`

### Task 2: Staff correct the application while approving; the group shows

**Files:**
- Modify: `apps/moderation/views.py`, `apps/moderation/urls.py`, `templates/moderation/verifications.html`, `apps/moderation/forms.py` (`UserForm` gets `group`), `templates/moderation/user_form.html`, `templates/moderation/users.html` (group beside the study place), `templates/accounts/profile.html` (group beside the study place), `apps/problems/management/commands/seed_demo.py` (demo groups)
- Create: `templates/moderation/verification_review.html`
- Test: `apps/accounts/test_study_group.py`

**Interfaces:**
- Consumes: Task 1 `approve(req, by, corrections)`.
- Produces: `moderation:verification_review` at `/moderation/verifications/<pk>/` (staff only): GET shows the application and a form (first name, last name, study place picker or text, group, rejection reason); POST `action=approve` validates the four fields (all required) and calls `approve(req, request.user, corrections)`; POST `action=reject` calls `reject(...)` with the reason. The list's rows show the study place and group and link "Ko‘rish / to‘g‘rilash" to the page; the quick "Tasdiqlash" button stays.

- [ ] **Step 1: Write failing tests:** `test_staff_review_page_shows_the_application_and_its_fields`; `test_staff_approves_with_corrections` (POST action=approve with a corrected group → user and request hold it, redirect to the list); `test_a_blank_required_field_is_refused_and_nothing_changes`; `test_staff_reject_from_the_review_page_with_a_reason`; `test_review_page_is_staff_only` (403 for a student, 404 for an unknown pk); `test_the_staff_user_form_edits_the_group` and `test_the_profile_shows_the_group` (a user with `group="CS-21"` → the profile page and the staff list show it); `test_a_user_cannot_set_their_own_group` (profile POST with `group` leaves it unchanged).
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** The study-place picker on the review page reuses `_place_fields.html` (`school_only`) with the application's values as `data-value`.
- [ ] **Step 4/5:** PASS, full suite, commit `feat(moderation): staff correct the application while approving; the group shows on profiles`.

### Task 3: Filter the boards by group

**Files:**
- Modify: `apps/accounts/geo.py` (`board_geo` rows become `(city, school, group)`), `apps/accounts/views.py` (the four board views), `templates/accounts/_geo_filters.html`, `_board_tools.html`, `rating.html`
- Test: `apps/accounts/test_study_group.py`, `apps/accounts/tests.py` (old `board_geo` calls)

**Interfaces:**
- Produces: `board_geo(request, rows)` with rows `(city, school, group)`; `cond` may hold `group`; `ctx["geo"]` gains `groups` (ranked `(name, count)`) and `group`; `geo["active"]` is true for any of the three.

- [ ] **Step 1: Write failing tests:** `test_board_geo_filters_by_group_too` (rows with groups; `?group=CS-21` → `cond == {"group": "CS-21"}`; groups counted among the people the city and school choices leave; an unknown group is dropped; no groups → `geo["groups"] == []`); `test_the_rating_board_filters_by_group` (three rated users in two groups: `?group=A-1` lists only that group and ranks within it; the page offers "Barcha guruhlar"); `test_the_group_dropdown_is_hidden_while_nobody_has_a_group`; the same filter on `top`, `duel_board`, `badge_board` returns 200 and only that group's people.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement** (the three-value rows in the views: `(u.location, u.school, u.group)`). **Step 4/5:** PASS, full suite against the baseline, rebuild `locale_uz`, commit `feat(boards): filter the rating and other boards by group`.

## Final check

Run the app in Docker from this worktree: apply as a student (pick a university, write a group), approve with a correction as staff, see the group on the profile, filter `/accounts/rating/` by group.
