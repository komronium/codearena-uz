"""Builds locale_uz/uz/LC_MESSAGES/django.po and .mo from the sources (no gettext binaries needed: polib): every Uzbek source
string in the new spelling (tools/uz_alphabet.py). Run it after adding or changing a string.
  python tools/i18n_build.py
msgids come from {% trans %}, {% blocktrans %}, {% jt %} in templates and _t()/_tl()/gettext() in Python."""
import ast
import re
from collections import OrderedDict
from pathlib import Path

import polib

ROOT = Path(__file__).resolve().parent.parent
SKIP = {".venv", "venv", "node_modules", "staticfiles"}
KINDS: dict = {}  # msgid -> where it is looked up from: "trans" (a template literal: % is doubled), "block", "plain"


def unq(s: str) -> str:
    return re.sub(r"\\(.)", r"\1", s)


def template_ids(path: Path, text: str):
    for m in re.finditer(r"\{%\s*(?:trans|translate)\s+(\"((?:[^\"\\]|\\.)*)\"|'((?:[^'\\]|\\.)*)')", text):
        yield unq(m.group(2) if m.group(2) is not None else m.group(3)), "trans"
    for m in re.finditer(r"[=\s(:]_\((\"((?:[^\"\\]|\\.)*)\"|'((?:[^'\\]|\\.)*)')\)", text):
        yield unq(m.group(2) if m.group(2) is not None else m.group(3)), "trans"
    for m in re.finditer(r"\{%\s*jt\s+(\"((?:[^\"\\]|\\.)*)\"|'((?:[^'\\]|\\.)*)')", text):
        yield unq(m.group(2) if m.group(2) is not None else m.group(3)), "plain"
    for m in re.finditer(r"\{%\s*(?:blocktrans|blocktranslate)\b[^%]*%\}(.*?)\{%\s*end(?:blocktrans|blocktranslate)\s*%\}", text, re.S):
        body = m.group(1)
        body = re.sub(r"\{\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*\}\}", lambda v: "%(" + v.group(1) + ")s", body.replace("%", "%%"))
        yield body, "block"


def python_ids(path: Path, text: str):
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str):
            f = n.func
            name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
            if name in ("_t", "_tl", "gettext", "gettext_lazy"):
                yield n.args[0].value, "plain"
    if path.name == "quiz_bank.py":  # the explanations of the duel questions: out(code, answer, options, explain), fill(code, expect, answer, options, explain)
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("out", "fill"):
                at = 3 if n.func.id == "out" else 4
                val = next((k.value for k in n.keywords if k.arg == "explain"), n.args[at] if len(n.args) > at else None)
                if isinstance(val, ast.Constant) and isinstance(val.value, str) and val.value.strip():
                    yield val.value, "plain"


def extract() -> "OrderedDict[str, list]":
    ids: "OrderedDict[str, list]" = OrderedDict()
    import os
    files = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP and d not in (".git", "static", "media", "work", "locale", "__pycache__")]
        files += [Path(dirpath) / f for f in filenames if f.endswith((".html", ".py", ".txt"))]
    for path in sorted(files):
        rel = str(path.relative_to(ROOT))
        if path.name == "tests.py" or "/migrations/" in rel or rel.startswith("tools/"):
            continue
        text = path.read_text(encoding="utf-8")
        gen = template_ids(path, text) if path.suffix in (".html", ".txt") else python_ids(path, text)
        for msgid, kind in gen:
            if msgid.strip():
                ids.setdefault(msgid, []).append(rel)
                KINDS.setdefault(msgid, set()).add(kind)
    return ids


def build_uzbek(ids):
    """locale_uz: every Uzbek source string in the new spelling (tools/uz_alphabet.py), plus Django's own Uzbek messages
    converted the same way. Take it out of LOCALE_PATHS to go back to the old spelling."""
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    from uz_alphabet import convert

    po = polib.POFile()
    po.metadata = {"Project-Id-Version": "CodeArena", "Language": "uz", "MIME-Version": "1.0",
                   "Content-Type": "text/plain; charset=UTF-8", "Content-Transfer-Encoding": "8bit"}
    seen = set()
    for msgid in ids:
        kinds = KINDS.get(msgid, {"plain"})
        forms = []
        if "trans" in kinds:
            forms.append(msgid.replace("%", "%%"))
        if kinds - {"trans"}:
            forms.append(msgid)
        for mid in dict.fromkeys(forms):
            new = convert(mid)
            if mid not in seen:  # every msgid, spelled or not, so a string with nothing to convert is listed too
                seen.add(mid)
                po.append(polib.POEntry(msgid=mid, msgstr=new))
    import django
    core = Path(django.__file__).parent / "conf" / "locale" / "uz" / "LC_MESSAGES" / "django.po"
    if core.exists():
        for e in polib.pofile(str(core)):
            if e.msgstr and e.msgid not in seen and not e.msgid_plural:
                new = convert(e.msgstr)
                if new != e.msgstr:
                    seen.add(e.msgid)
                    po.append(polib.POEntry(msgid=e.msgid, msgstr=new))
    out = ROOT / "locale_uz" / "uz" / "LC_MESSAGES"
    out.mkdir(parents=True, exist_ok=True)
    po.save(str(out / "django.po"))
    po.save_as_mofile(str(out / "django.mo"))
    print(f"uz: {len(po)} strings in the new spelling")


def main():
    ids = extract()
    build_uzbek(ids)
    print(f"{len(ids)} msgids")


if __name__ == "__main__":
    main()
