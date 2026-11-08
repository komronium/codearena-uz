"""Rating tiers ("pog'ona") and everything that hangs off them: the step, its name and colour, and the progress
to the next one. Views, template tags and context processors all import from here.

Eight steps, counted down to mastery the way Codewars counts kyu: 8-pog'ona at the bottom, 1-pog'ona at the top.
A number is a distance, not a judgement, so nobody's step reads as an insult; "Usta" is kept for the steps above
these, added later. Colours go in pairs, as on Codewars: grey, yellow, blue, purple."""

from django.utils.translation import gettext_lazy as _tl

# (floor, ceiling, key, color) — floor None = -inf, ceiling None = +inf. The freshman scale (shown ratings start at
# 0, see apps.contests.rating). The keys are the old Codeforces names: users.seen_tier stores them and the API
# returns them, so they stay as keys; what a page shows is pogona_label() / tier_label().
RATING_TIERS = [
    (None, 700, "Newbie", "#8E8E93"),
    (700, 900, "Pupil", "#8E8E93"),
    (900, 1100, "Specialist", "#D9A400"),
    (1100, 1300, "Expert", "#D9A400"),
    (1300, 1500, "Candidate Master", "#0A84FF"),
    (1500, 1700, "Master", "#0A84FF"),
    (1700, 1900, "Grandmaster", "#AF52DE"),
    (1900, None, "Legendary Grandmaster", "#AF52DE"),
]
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
