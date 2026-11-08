from django import template

from apps.accounts.tiers import ADMIN_COLOR as _ADMIN_COLOR
from apps.accounts.tiers import ADMIN_LABEL as _ADMIN_LABEL
from apps.accounts.tiers import LIGHT_FILLS as _LIGHT_FILLS
from apps.accounts.tiers import level as _level
from apps.accounts.tiers import level_label as _level_label
from apps.accounts.tiers import rating_tier, tier_label
from apps.accounts.tiers import tier_color as _tier_color

register = template.Library()


def _is_admin(who) -> bool:
    """`who` is a user (staff carry the admin badge) or a plain rating (always a level)."""
    return bool(getattr(who, "is_staff", False))


def _rating(who) -> int:
    return getattr(who, "rating", who) or 0


@register.filter
def tier_name(rating: int) -> str:
    """The tier key of a rating (the old Codeforces name: a key, never shown; show level_label)."""
    return rating_tier(rating)


@register.filter
def tier_color(who) -> str:
    """The colour of a rating's level; given a user, an admin's is the admin purple."""
    return _ADMIN_COLOR if _is_admin(who) else _tier_color(_rating(who))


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


@register.filter
def user_label(who) -> str:
    """What sits next to a user's badge: "Admin" for staff, else their level ("Level 3")."""
    return _ADMIN_LABEL if _is_admin(who) else _level_label(_rating(who))


@register.inclusion_tag("accounts/_pogona.html")
def pogona_badge(who, size: str = "", glow: bool = False, label: bool = True):
    """The step badge: a hexagon with the step number, in the step's colour. `who` is a rating, or a user: staff are
    not rated, so they get the admin badge (the hexagon with a shield, in purple) instead. `size` is a CSS length
    (default: the text size, for next to a name); `glow` lights it (the profile's big one); `label` names it for
    screen readers. The upper level of each colour pair (2, 4, 6, 8) is filled, the lower one outlined."""
    if _is_admin(who):
        return {"admin": True, "label": _ADMIN_LABEL, "color": _ADMIN_COLOR, "size": size, "glow": glow, "aria": label,
                "solid": True, "light_fill": False}
    rating = _rating(who)
    n, color = _level(rating), _tier_color(rating)
    return {"n": n, "label": _level_label(rating), "color": color, "size": size,
            "glow": glow, "aria": label, "solid": n % 2 == 0, "light_fill": n % 2 == 0 and color in _LIGHT_FILLS}
