"""The front end is self-hosted: frontend/build.mjs builds static/css, static/vendor,
static/fonts and templates/_importmap.html, and those outputs are committed."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from django.contrib.staticfiles import finders

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "frontend"
TEMPLATES = sorted((ROOT / "templates").rglob("*.html"))


def test_collectstatic_succeeds_with_the_production_storage(settings, tmp_path):
    """Production runs `collectstatic` on every start with the hashed manifest storage, and it stops at the first stylesheet that
    names a file that is not there (a stale critical-landing.css named a removed font); the site then never starts."""
    from django.core.management import call_command

    settings.STATIC_ROOT = tmp_path
    settings.STORAGES = {**settings.STORAGES, "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"}}
    call_command("collectstatic", interactive=False, verbosity=0)
    assert (tmp_path / "staticfiles.json").exists()


def test_templates_load_no_third_party_scripts_or_styles():
    """A CDN that is slow or blocked for a student must not leave the page unstyled."""
    offenders = [f"{t.relative_to(ROOT)}: {m.group(0)}" for t in TEMPLATES
                 for m in re.finditer(r'<(?:script|link)\b[^>]*\b(?:src|href)="https?://[^"]+"', t.read_text())]
    assert not offenders, "\n".join(offenders)


def test_every_static_path_in_templates_exists():
    missing = [f"{t.relative_to(ROOT)}: {path}" for t in TEMPLATES
               for path in re.findall(r"""\{% static ['"]([^'"]+)['"] %\}""", t.read_text())
               if finders.find(path) is None]
    assert not missing, "\n".join(missing)


@pytest.mark.skipif(shutil.which("node") is None or not (FRONTEND / "node_modules").is_dir(),
                    reason="needs Node and `npm ci` in frontend/")
def test_committed_build_matches_the_templates():
    """A class added to a template, or an icon, only exists once the CSS is rebuilt."""
    r = subprocess.run(["node", "build.mjs", "--check"], cwd=FRONTEND, capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr or r.stdout


def _public_sans_faces(css: str) -> list[str]:
    return re.findall(r'@font-face\s*\{[^}]*font-family:\s*"?Public Sans"?[^}]*\}', css, flags=re.I)


def test_the_app_font_is_public_sans_and_lato_is_gone():
    """One sans for the whole app (and the 500 page, which has to carry its own copy of the font)."""
    source = (FRONTEND / "src" / "app.css").read_text()
    built = (ROOT / "static" / "css" / "app.css").read_text()
    page_500 = (ROOT / "templates" / "500.html").read_text()
    assert re.search(r'--ca-sans:\s*"Public Sans"', source)
    assert _public_sans_faces(built), "static/css/app.css declares no Public Sans face"
    assert _public_sans_faces(page_500), "templates/500.html declares no Public Sans face"
    still_lato = [name for name, text in (("frontend/src/app.css", source), ("static/css/app.css", built),
                                         ("templates/500.html", page_500), ("templates/base.html", (ROOT / "templates" / "base.html").read_text()))
                  if re.search(r'font-family:\s*["\']?Lato|lato3-', text, flags=re.I)]
    assert not still_lato, f"still mention Lato: {still_lato}"
    assert not list((ROOT / "static" / "fonts").glob("lato3-*")) and not list((FRONTEND / "fonts").glob("lato3-*"))


def test_public_sans_covers_the_uzbek_apostrophes():
    """o‘ and g‘ are written with U+2018 or U+02BB/U+02BC; a face without them would fall back to another font mid-word."""
    ranges = " ".join(re.findall(r"unicode-range:\s*([^;}]+)", " ".join(_public_sans_faces((ROOT / "static" / "css" / "app.css").read_text())), flags=re.I)).lower()
    for point in ("02bb", "02bc", "2018", "2019"):
        assert any(_covers(ranges, int(point, 16))), point


def _covers(ranges: str, code: int):
    for part in re.findall(r"u\+([0-9a-f?]+)(?:-([0-9a-f]+))?", ranges):
        low = int(part[0].replace("?", "0"), 16)
        high = int(part[1], 16) if part[1] else (int(part[0].replace("?", "f"), 16) if "?" in part[0] else low)
        yield low <= code <= high


def test_the_editor_defaults_to_obel_mono_with_a_fallback_for_the_glyphs_it_lacks():
    """Obel Mono has no U+02BB (the o‘ g‘ apostrophe), so the stack falls through to JetBrains Mono for it."""
    page = (ROOT / "templates" / "problems" / "detail.html").read_text()
    picker = re.search(r'<select data-pref="font".*?</select>', page, flags=re.S).group(0)
    assert re.findall(r'<option value="(\w+)">', picker)[0] == "obel"
    assert re.search(r'obel: \'"Obel Mono", "JetBrains Mono", ui-monospace, monospace\'', page)
    assert re.search(r'let prefs = \{[^}]*font: "obel"', page)
    assert "FONTS[prefs.font] || FONTS.obel" in page


def test_the_editor_measures_again_when_its_font_or_size_changes():
    """CodeMirror measures its lines itself. A font or size set through CSS variables (or a font that has only just
    loaded) left the line numbers at the old height until the next click: the numbers and the code drifted apart."""
    page = (ROOT / "templates" / "problems" / "detail.html").read_text()
    apply_prefs = re.search(r"const applyPrefs = \(\) => \{(.*?)\n  \};", page, flags=re.S).group(1)
    assert "remeasure();" in apply_prefs
    # a theme change is what makes CodeMirror measure its text again, so the font and size go in as one (a CSS variable alone does not)
    body = re.search(r"(?<!let )remeasure = \(\) => \{(.*?)\n  \};", page, flags=re.S).group(1)
    assert "fontC.reconfigure(EditorView.theme(" in body and "fontSize" in body and "fontFamily" in body
    assert "document.fonts.load(" in body and "requestAnimationFrame(set)" in body  # again on the next frame and when the font has arrived
    assert "fontC.of([])" in page
    assert 'document.fonts.addEventListener?.("loadingdone"' in page


def test_a_saved_anthropic_mono_moves_to_obel_mono_once():
    """The editor saves its settings on every visit, so everybody who ever opened a problem has "anthropic" stored: that was
    the default, not a choice. It moves once (flag obelDefault); a choice made afterwards stays."""
    page = (ROOT / "templates" / "problems" / "detail.html").read_text()
    migration = re.search(r"if \(!saved\.obelDefault\) \{(.*?)\n", page).group(1)
    assert 'saved.font === "anthropic"' in migration and 'saved.font = "obel"' in migration and "saved.obelDefault = true" in migration


def test_obel_mono_is_self_hosted_with_its_licence():
    built = (ROOT / "static" / "css" / "app.css").read_text()
    for style, file in (("normal", "ObelMono-VF.woff2"), ("italic", "ObelMono-Italic-VF.woff2")):
        face = re.search(r'@font-face\s*\{[^}]*font-family:\s*"?Obel Mono"?[^}]*font-style:\s*%s[^}]*\}' % style, built)
        assert face and file in face.group(0) and "100 900" in face.group(0), style
        assert (ROOT / "static" / "fonts" / file).stat().st_size > 50_000
    licence = (ROOT / "static" / "fonts" / "OBEL-MONO-OFL.txt").read_text()
    assert "SIL OPEN FONT LICENSE Version 1.1" in licence and "Obel Mono Project Authors" in licence


def test_tier_colours_are_not_used_raw_as_text():
    """Several tier colours fail contrast as text (Ustoz orange is 2.3:1 on white); text goes
    through .ca-tier-ink, which mixes the tier toward the theme's ink."""
    raw = re.compile(r"(?<![-\w])color:\s*(?:\{\{[^}]*(?:tier_color|t\.color)[^}]*\}\}|var\(--tier\))")
    sources = [*TEMPLATES, FRONTEND / "src" / "app.css"]
    offenders = [f"{p.relative_to(ROOT)}: {m.group(0)}" for p in sources for m in raw.finditer(p.read_text())]
    assert not offenders, "\n".join(offenders)


def test_the_top_step_colour_is_the_ink_in_each_theme():
    """The top pog'ona pair is black on light and white on dark (apps.accounts.tiers.TOP): its variable is set for the
    light theme, both dark selectors and the always-dark profile band; the step number keeps 4.5:1 (it is text)."""
    css = (FRONTEND / "src" / "apple.css").read_text()
    assert css.count("--ca-pg-top:") >= 4, "light, dark (media), dark (data-theme), the dark band"
    assert "--tier-av" in css  # letter avatars take their own colour (graphite for the top step)
    assert "--ca-pg-num:" in css  # the outlined badge's number is pulled further toward the ink than its outline
