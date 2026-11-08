"""Rating tiers ("pog'ona") and everything that hangs off them: the step, its name and colour, and the progress
to the next one. Views, template tags and context processors all import from here.

Eight steps, counted down to mastery the way Codewars counts kyu: 8-pog'ona at the bottom, 1-pog'ona at the top.
A number is a distance, not a judgement, so nobody's step reads as an insult; "Usta" is kept for the steps above
these, added later. Colours go in pairs: grey, mint, blue, orange (AtCoder's order: green < blue < orange); the upper
step of a pair has the filled badge (odd numbers), so moving up shows even when the colour stays.

The lines fit the real pool (analysis of 2026-11-08, docs/superpowers/specs/2026-11-07-pogona-design.md): the maths
centres the rating on 1000 (apps.contests.rating.START) and the group spread is about 200, so a settled student sits
in 5- or 4-pog'ona and 1-pog'ona is the best handful (~5%). A settled player's rating moves about ±50 a round, so
the middle steps are 125 wide (one result in six drops a step, not one in five). Recheck at about 100 rated people:
the spread widens as the pool grows, and the lines may move up without renaming a step."""

from django.utils.translation import gettext_lazy as _tl

# (floor, ceiling, key, color) — floor None = -inf, ceiling None = +inf. Shown ratings start at 0 and climb over the
# first six rated rounds (apps.contests.rating.RAMP), so 8-pog'ona is where everyone starts. The keys are the old
# Codeforces names: users.seen_tier stores them and the API returns them, so they stay as keys; what a page shows is
# pogona_label() / tier_label(). Moving a line? Copy the table into a migration that re-records seen_tier
# (accounts.0038_pogona_rescale), or everybody the line passes gets a step-up popup.
#
# Colours (study of 2026-11-08: measured as the page renders them, every pair, both themes, against the dataviz gates and
# WCAG). Purple merged with blue for red-green colour-blind eyes (ΔE 5.1, the floor is 8); red was the site's "bad"
# colour (ΔE 4.5 from --ca-bad); black at the top read too close to the grey at the bottom. This ladder, searched from
# Okabe-Ito, Paul Tol and Apple's system colours: normal ΔE 16.0, red-green colour-blind 11.4, blue-yellow 9.8,
# contrast 3.17:1, 16.6 from the bad red.
RATING_TIERS = [
    (None, 600, "Newbie", "#7C7C80"),
    (600, 750, "Pupil", "#7C7C80"),
    (750, 900, "Specialist", "#00C2A8"),
    (900, 1025, "Expert", "#00C2A8"),
    (1025, 1150, "Candidate Master", "#007AFF"),
    (1150, 1250, "Master", "#007AFF"),
    (1250, 1350, "Grandmaster", "#E69F00"),
    (1350, None, "Legendary Grandmaster", "#E69F00"),
]
# Light enough that a filled badge's number is dark on them (light theme): a white one would be only 3.2:1.
LIGHT_FILLS = {"#00C2A8", "#E69F00"}
TIER_ORDER = {name: i for i, (_floor, _ceiling, name, _color) in enumerate(RATING_TIERS)}
STEPS = len(RATING_TIERS)


def pogona_of(name: str) -> int:
    """The step number of a tier key: 8 for the bottom one, 1 for the top."""
    return STEPS - TIER_ORDER[name]


def tier_label(name: str) -> str:
    """A tier as every page shows it: "3-pog‘ona" (whatever the language code: the site is Uzbek)."""
    if name not in TIER_ORDER:
        return name
    return str(_tl("{n}-pog‘ona")).format(n=pogona_of(name))


def _band(rating: int) -> tuple:
    for band in RATING_TIERS:
        floor, ceiling = band[0], band[1]
        if (floor is None or rating >= floor) and (ceiling is None or rating < ceiling):
            return band
    return RATING_TIERS[-1]


def rating_tier(rating: int) -> str:
    return _band(rating)[2]


def tier_color(rating: int) -> str:
    return _band(rating)[3]


def pogona(rating: int) -> int:
    """The step of a rating: 8 … 1."""
    return pogona_of(rating_tier(rating))


def pogona_label(rating: int) -> str:
    return tier_label(rating_tier(rating))


def next_tier(rating: int) -> dict | None:
    """The step above `rating`: its key, label, number, colour, the points still needed and the percent of the way
    through the current step (the bottom one counts from 0). None at the top."""
    for i, (floor, ceiling, _name, _color) in enumerate(RATING_TIERS):
        if ceiling is not None and rating < ceiling and (floor is None or rating >= floor):
            _floor, _ceiling, name, color = RATING_TIERS[i + 1]
            floor = floor or 0
            pct = max(0, round(100 * (rating - floor) / (ceiling - floor)))
            return {"name": name, "label": tier_label(name), "pogona": pogona_of(name), "color": color,
                    "need": ceiling - rating, "pct": pct}
    return None
