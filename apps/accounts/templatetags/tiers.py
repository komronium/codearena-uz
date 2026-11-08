from django import template

from apps.accounts.tiers import pogona as _pogona
from apps.accounts.tiers import pogona_label as _pogona_label
from apps.accounts.tiers import rating_tier, tier_label
from apps.accounts.tiers import WARM as _WARM
from apps.accounts.tiers import tier_avatar as _tier_avatar
from apps.accounts.tiers import tier_color as _tier_color

register = template.Library()


@register.filter
def tier_name(rating: int) -> str:
    """The tier key of a rating (the old Codeforces name: a key, never shown; show pogona_label)."""
    return rating_tier(rating)


@register.filter
def tier_color(rating: int) -> str:
    return _tier_color(rating)


@register.filter
def tier_avatar(rating: int) -> str:
    """A letter avatar's tint (`--tier-av`): graphite for the top pair, whose step colour flips with the theme."""
    return _tier_avatar(rating)


@register.filter
def tier_uz(name: str) -> str:
    """A tier key as the page shows it: "Candidate Master" is "4-pog‘ona"."""
    return tier_label(name)


@register.filter
def pogona(rating: int) -> int:
    """The step of a rating, 8 at the bottom … 1 at the top."""
    return _pogona(rating)


@register.filter
def pogona_label(rating: int) -> str:
    return _pogona_label(rating)


@register.inclusion_tag("accounts/_pogona.html")
def pogona_badge(rating: int, size: str = "", glow: bool = False, label: bool = True):
    """The step badge: a hexagon with the step number, in the step's colour. `size` is a CSS length (default: the text
    size, for next to a name); `glow` lights it (the profile's big one); `label` names it for screen readers. The upper
    step of each colour pair (7, 5, 3, 1) is filled, the lower one outlined."""
    n, color = _pogona(rating), _tier_color(rating)
    return {"n": n, "label": _pogona_label(rating), "color": color, "size": size,
            "glow": glow, "aria": label, "solid": n % 2 == 1, "warm": color == _WARM}
