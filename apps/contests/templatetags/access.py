from django import template

from apps.contests.services import country_refusal

register = template.Library()


@register.filter
def country_blocked(contest, user) -> str:
    """The reason a signed-in user cannot join a country-only contest; empty when they can."""
    return country_refusal(user, contest) if user.is_authenticated else ""
