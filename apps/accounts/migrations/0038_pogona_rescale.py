"""The pog'ona lines moved to fit the real pool (2026-11-08): 8 <600, 7 600, 6 750, 5 900, 4 1025, 3 1150, 2 1250,
1 1350+. Nobody went down, many went up: record everyone's new step in seen_tier, so a rescale is not congratulated as a
step-up. A copy of the table as it was then (apps.accounts.tiers may move again), so this migration never changes."""
from django.db import migrations

LINES = [(600, "Newbie"), (750, "Pupil"), (900, "Specialist"), (1025, "Expert"), (1150, "Candidate Master"),
         (1250, "Master"), (1350, "Grandmaster")]


def step_key(rating: int) -> str:
    for ceiling, key in LINES:
        if rating < ceiling:
            return key
    return "Legendary Grandmaster"


def record_steps(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    # someone never shown a step keeps "" (their first visit only records, apps.accounts.context_processors)
    for pk, rating in User.objects.exclude(seen_tier="").values_list("pk", "rating"):
        User.objects.filter(pk=pk).update(seen_tier=step_key(rating))


class Migration(migrations.Migration):
    dependencies = [("accounts", "0037_study_group")]
    operations = [migrations.RunPython(record_steps, migrations.RunPython.noop)]
