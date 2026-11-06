"""The boards' place filters: city, school and study group, each offering only what people on the board have (with how many)."""

from collections import Counter

KEEP = ("q", "sort", "tier")  # the board's other filters that a place filter must not drop


def board_geo(request, rows):
    """rows: (city, school, group) of everyone on the board. Returns (conditions for a User queryset, context for
    _geo_filters.html). A value in the URL that nobody on the board has is ignored (so is an old ?country=)."""
    city = request.GET.get("city", "")
    city = city if any(r[0] == city for r in rows) else ""
    school = request.GET.get("school", "")
    school = school if any(r[1] == school for r in rows) else ""
    group = request.GET.get("group", "")
    group = group if any(r[2] == group for r in rows) else ""
    # city, school and group are separate questions (where one lives, where one studies, with whom); each list counts the
    # people the other choices leave, so no pick leads to an empty table
    cities = Counter(c for c, s, g in rows if c and (not school or s == school) and (not group or g == group))
    schools = Counter(s for c, s, g in rows if s and (not city or c == city) and (not group or g == group))
    groups = Counter(g for c, s, g in rows if g and (not city or c == city) and (not school or s == school))
    for counter, chosen in ((cities, city), (schools, school), (groups, group)):
        if chosen:
            counter.setdefault(chosen, 0)

    def ranked(counter):
        return sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))

    cond = {k: v for k, v in (("location", city), ("school", school), ("group", group)) if v}
    return cond, {
        "geo": {"cities": ranked(cities), "schools": ranked(schools), "groups": ranked(groups),
                "city": city, "school": school, "group": group, "active": bool(cond)},
        "geo_keep": [(k, request.GET[k]) for k in KEEP if request.GET.get(k)],
    }
