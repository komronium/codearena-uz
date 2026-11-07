"""Go joins the judge's languages (Python, PyPy, C, C++, Java, JavaScript, Rust): its image, its Language row, the editor."""
import json
from pathlib import Path

import pytest
from django.conf import settings
from django.core.management import call_command

from apps.problems.models import Language
from judge.sandbox import SOURCE_FILENAME

ROOT = Path(settings.BASE_DIR)
GO = dict(name="Go", docker_image="codearena-judge-go", run_cmd="./main", tl_multiplier=1.5,
          compile_cmd="cp -r /opt/gocache /tmp/gocache && go build -o main main.go")


@pytest.mark.django_db
def test_the_migration_adds_the_go_language():
    row = Language.objects.get(code="go")
    assert {k: getattr(row, k) for k in GO} == GO and row.is_active


@pytest.mark.django_db
def test_seed_creates_the_same_row():
    Language.objects.filter(code="go").delete()
    call_command("seed")
    row = Language.objects.get(code="go")
    assert {k: getattr(row, k) for k in GO} == GO


def test_the_sandbox_writes_main_go():
    assert SOURCE_FILENAME["go"] == "main.go"


def test_the_image_warms_the_build_cache_for_the_packages_solutions_import():
    dockerfile = (ROOT / "judge" / "images" / "go" / "Dockerfile").read_text()
    warm = (ROOT / "judge" / "images" / "go" / "warm.go").read_text()
    assert "FROM alpine" in dockerfile and "apk add --no-cache go" in dockerfile and "/opt/gocache" in dockerfile
    for package in ("bufio", "fmt", "os", "sort", "strings", "strconv", "math", "container/heap", "slices"):
        assert f'"{package}"' in warm, package
    assert GO["compile_cmd"].split(" && ")[0] == "cp -r /opt/gocache /tmp/gocache"  # the compile command copies the warm cache


def test_the_editor_knows_go():
    page = (ROOT / "templates" / "problems" / "detail.html").read_text(encoding="utf-8")
    assert 'go: () => import("@codemirror/lang-go").then((m) => m.go())' in page
    assert "\n    go: \"package main" in page  # a starter that reads input with a buffered reader
    assert "\n    go: [" in page and "\n    go: {" in page  # snippets and members for the completions


def test_the_front_end_build_bundles_the_go_grammar():
    package = json.loads((ROOT / "frontend" / "package.json").read_text())["devDependencies"]
    assert "@codemirror/lang-go" in package and "@lezer/go" in package
    build = (ROOT / "frontend" / "build.mjs").read_text()
    assert '"@codemirror/lang-go"' in build and '"@lezer/go"' in build
    assert '"@codemirror/lang-go"' in (ROOT / "templates" / "_importmap.html").read_text()


def test_courses_highlight_go_code_and_the_readme_lists_it():
    from apps.learn.views import CODE_LANGS
    assert "go" in CODE_LANGS
    readme = (ROOT / "README.md").read_text()
    assert "for l in python pypy cpp c java node rust go;" in readme and "Go" in readme.split("Languages:")[1].split("\n")[0]
