from django import template

from apps.accounts.tiers import level as _level
from apps.accounts.tiers import level_label as _level_label
from apps.accounts.tiers import rating_tier, tier_label
from apps.accounts.tiers import LIGHT_FILLS as _LIGHT_FILLS
from apps.accounts.tiers import tier_color as _tier_color

register = template.Library()


@register.filter
def tier_name(rating: int) -> str:
    """The tier key of a rating (the old Codeforces name: a key, never shown; show level_label)."""
    return rating_tier(rating)


@register.filter
def tier_color(rating: int) -> str:
    return _tier_color(rating)


@register.filter
def tier_uz(name: str) -> str:
    """A tier key as the page shows it: "Candidate Master" is "Level 5"."""
    return tier_label(name)


@register.filter
def level(rating: int) -> int:
    """The level of a rating, 1 at the bottom … 8 at the top."""
    return _level(rating)


@register.filter
def level_label(rating: int) -> str:
    return _level_label(rating)


@register.inclusion_tag("accounts/_pogona.html")
def pogona_badge(rating: int, size: str = "", glow: bool = False, label: bool = True):
    """The step badge: a hexagon with the step number, in the step's colour. `size` is a CSS length (default: the text
    size, for next to a name); `glow` lights it (the profile's big one); `label` names it for screen readers. The upper
    level of each colour pair (2, 4, 6, 8) is filled, the lower one outlined."""
    n, color = _level(rating), _tier_color(rating)
    return {"n": n, "label": _level_label(rating), "color": color, "size": size,
            "glow": glow, "aria": label, "solid": n % 2 == 0, "light_fill": n % 2 == 0 and color in _LIGHT_FILLS}
