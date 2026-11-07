# Go joins the judge's languages. Its image: judge/images/go (see the README's build loop). The compile command copies the
# image's warm build cache into the sandbox's tmpfs first: the sandbox is read-only, and a cold build would recompile the
# standard library for every submission.

from django.db import migrations

GO = dict(name="Go", docker_image="codearena-judge-go", compile_cmd="cp -r /opt/gocache /tmp/gocache && go build -o main main.go",
          run_cmd="./main", tl_multiplier=1.5)


def add(apps, schema_editor):
    apps.get_model("problems", "Language").objects.update_or_create(code="go", defaults=GO)


def remove(apps, schema_editor):
    apps.get_model("problems", "Language").objects.filter(code="go").delete()


class Migration(migrations.Migration):

    dependencies = [
        ("problems", "0021_pypy"),
    ]

    operations = [migrations.RunPython(add, remove)]
