"""Rating tiers ("pog'ona") and everything that hangs off them: the step, its name and colour, and the progress
to the next one. Views, template tags and context processors all import from here.

Eight steps, counted down to mastery the way Codewars counts kyu: 8-pog'ona at the bottom, 1-pog'ona at the top.
A number is a distance, not a judgement, so nobody's step reads as an insult; "Usta" is kept for the steps above
these, added later. Colours go in pairs, as on Codewars: grey, yellow, blue, purple; the upper step of a pair has the
filled badge (odd numbers), so moving up shows even when the colour stays.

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
# Colours (study of 2026-11-08, measured as the page renders them, all pairs, both themes): grey, yellow, blue, then the
# ink, like belts (white, yellow, blue, black). Purple merged with blue for red-green colour-blind eyes (ΔE 5.1, the
# floor is 8) and red was the site's "bad" colour (ΔE 4.5 from --ca-bad); the ink differs from every hue by lightness
# (colour-blind ΔE 9.4 for all three kinds, normal 17.2). The top colour is a CSS variable, black on light and white on
# dark and on the always-dark bands (apple.css); TOP_HEX is the real colour where a page is not in play (the API).
TOP = "var(--ca-pg-top)"
TOP_HEX = "#1D1D1F"
RATING_TIERS = [
    (None, 600, "Newbie", "#86868B"),
    (600, 750, "Pupil", "#86868B"),
    (750, 900, "Specialist", "#E0A800"),
    (900, 1025, "Expert", "#E0A800"),
    (1025, 1150, "Candidate Master", "#007AFF"),
    (1150, 1250, "Master", "#007AFF"),
    (1250, 1350, "Grandmaster", TOP),
    (1350, None, "Legendary Grandmaster", TOP),
]
WARM = "#E0A800"  # light enough that a filled badge's number is dark on it (light theme), not cut out in white
AVATAR_TOP = "#3A3A3C"  # a letter avatar keeps a white letter: graphite for the top step in both themes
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
    """The step colour for a page (`--tier`): a hex, or for the top pair the theme's ink variable."""
    return _band(rating)[3]


def tier_hex(rating: int) -> str:
    """The step colour as a real hex, for places without the page's CSS (the API)."""
    color = tier_color(rating)
    return TOP_HEX if color == TOP else color


def tier_avatar(rating: int) -> str:
    """The background tint of a letter avatar (`--tier-av`): the step colour, graphite for the top pair."""
    color = tier_color(rating)
    return AVATAR_TOP if color == TOP else color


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
