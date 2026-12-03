from django import template

from apps.integrity.screen import workspace_open

register = template.Library()


@register.filter
def screen_required(contest, user) -> bool:
    """Whether `user` must be recording their screen on `contest`'s pages right now (integrity/screen.py)."""
    return bool(contest) and workspace_open(user, contest)
