"""Rating tiers ("Level") and everything that hangs off them: the step, its name and colour, and the progress
to the next one. Views, template tags and context processors all import from here.

Eight steps counted up, the way every game counts levels: Level 1 at the bottom, Level 8 at the top (the owner,
2026-11-08: first it was "pog'ona" counted down like Codewars kyu, then a name of our own; "Level 1" anywhere else
means the beginner, so the numbers turned around with the name). Higher levels can be added later. Colours go in
pairs: grey, mint, blue, orange (AtCoder's order: green < blue < orange); the upper level of a pair has the filled
badge (even numbers), so moving up shows even when the colour stays.

The lines fit the real pool (analysis of 2026-11-08, docs/superpowers/specs/2026-11-07-pogona-design.md): the maths
centres the rating on 1000 (apps.contests.rating.START) and the group spread is about 200, so a settled student sits
in Level 4 or 5 and Level 8 is the best handful (~5%). A settled player's rating moves about ±50 a round, so
the middle steps are 125 wide (one result in six drops a step, not one in five). Recheck at about 100 rated people:
the spread widens as the pool grows, and the lines may move up without renaming a step."""

# (floor, ceiling, key, color) — floor None = -inf, ceiling None = +inf. Shown ratings start at 0 and climb over the
# first six rated rounds (apps.contests.rating.RAMP), so Level 1 is where everyone starts. The keys are the old
# Codeforces names: users.seen_tier stores them and the API returns them, so they stay as keys; what a page shows is
# level_label() / tier_label(). Moving a line? Copy the table into a migration that re-records seen_tier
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
# Staff are not rated (a 0 would read "Level 1"), so next to their name they carry their own badge instead: the same
# hexagon with a shield in it, in the purple the levels no longer use. The shield, not the colour, tells it apart (the
# purple is close to the blue for red-green colour-blind eyes), and the label says "Admin".
ADMIN_COLOR = "#AF52DE"
ADMIN_LABEL = "Admin"
TIER_ORDER = {name: i for i, (_floor, _ceiling, name, _color) in enumerate(RATING_TIERS)}
STEPS = len(RATING_TIERS)


def level_of(name: str) -> int:
    """The level of a tier key: 1 for the bottom one, 8 for the top."""
    return TIER_ORDER[name] + 1


def tier_label(name: str) -> str:
    """A tier as every page shows it: "Level 3" (the same in every language)."""
    if name not in TIER_ORDER:
        return name
    return f"Level {level_of(name)}"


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


def level(rating: int) -> int:
    """The level of a rating: 1 … 8."""
    return level_of(rating_tier(rating))


def level_label(rating: int) -> str:
    return tier_label(rating_tier(rating))


def next_tier(rating: int) -> dict | None:
    """The step above `rating`: its key, label, number, colour, the points still needed and the percent of the way
    through the current step (the bottom one counts from 0). None at the top."""
    for i, (floor, ceiling, _name, _color) in enumerate(RATING_TIERS):
        if ceiling is not None and rating < ceiling and (floor is None or rating >= floor):
            _floor, _ceiling, name, color = RATING_TIERS[i + 1]
            floor = floor or 0
            pct = max(0, round(100 * (rating - floor) / (ceiling - floor)))
            return {"name": name, "label": tier_label(name), "level": level_of(name), "color": color,
                    "need": ceiling - rating, "pct": pct}
    return None
