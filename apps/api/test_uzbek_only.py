"""The English leftovers are gone: the catalog, the API's English spellings of places, the English tooling."""
import importlib
from pathlib import Path

import pytest
from django.conf import settings

ROOT = Path(settings.BASE_DIR)


def test_no_english_catalog_or_tooling_remains():
    assert not (ROOT / "locale" / "en").exists()
    assert not (ROOT / "tools" / "i18n_en.json").exists()
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("apps.api.english")


def test_the_catalog_builder_makes_only_the_uzbek_catalog():
    source = (ROOT / "tools" / "i18n_build.py").read_text(encoding="utf-8")
    assert "def build_uzbek(" in source and "locale_uz" in source
    assert "locale/en" not in source and '"locale" / "en"' not in source and "--todo" not in source and "i18n_en.json" not in source


def test_the_production_catalog_list_is_only_locale_uz():
    from config.settings import base
    assert [Path(p).name for p in base.LOCALE_PATHS] == ["locale_uz"] and base.LANGUAGES == [("uz", "O‘zbekcha")]
