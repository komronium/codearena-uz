"""The boards' place filters: city and school, each offering only what people on the board have (with how many)."""

from collections import Counter

KEEP = ("q", "sort", "tier")  # the board's other filters that a place filter must not drop


def board_geo(request, rows):
    """rows: (city, school) of everyone on the board. Returns (conditions for a User queryset, context for
    _geo_filters.html). A value in the URL that nobody on the board has is ignored (so is an old ?country=)."""
    city = request.GET.get("city", "")
    city = city if any(r[0] == city for r in rows) else ""
    school = request.GET.get("school", "")
    school = school if any(r[1] == school for r in rows) else ""
    # city and school are separate questions (where one lives, where one studies); each list counts the people the
    # other one's choice leaves, so no pick leads to an empty table
    cities = Counter(c for c, s in rows if c and (not school or s == school))
    schools = Counter(s for c, s in rows if s and (not city or c == city))
    if city:
        cities.setdefault(city, 0)
    if school:
        schools.setdefault(school, 0)

    def ranked(counter):
        return sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))

    cond = {k: v for k, v in (("location", city), ("school", school)) if v}
    return cond, {
        "geo": {"cities": ranked(cities), "schools": ranked(schools), "city": city, "school": school, "active": bool(cond)},
        "geo_keep": [(k, request.GET[k]) for k in KEEP if request.GET.get(k)],
    }
