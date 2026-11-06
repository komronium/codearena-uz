from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [("contests", "0028_named_division_by_top_rating")]

    operations = [
        migrations.AddField(
            model_name="contest",
            name="only_country",
            field=models.CharField(blank=True, max_length=2),
        ),
    ]
