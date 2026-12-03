"""AST check for Python constructs not yet taught in beginner courses (AI solution signal)."""
import ast

FORBIDDEN_NODES = {
    ast.ListComp: "list comprehension",
    ast.SetComp: "set comprehension",
    ast.DictComp: "dict comprehension",
    ast.GeneratorExp: "generator ifoda",
    ast.Lambda: "lambda",
    ast.IfExp: "ternary",
    ast.JoinedStr: "f-string",
    ast.Try: "try/except",
    ast.With: "with",
    ast.ClassDef: "class",
}
FORBIDDEN_CALLS = {
    "map",
    "filter",
    "zip",
    "enumerate",
    "any",
    "all",
    "reversed",
    "ord",
    "chr",
    "divmod",
    "Counter",
    "deque",
    "eval",
}
ALLOWED_IMPORTS = {"math", "random"}


def untaught_constructs(code: str) -> list[str]:
    """Return sorted names of untaught Python constructs found in `code`, or [] on SyntaxError."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []
    found = set()
    for node in ast.walk(tree):
        for cls, name in FORBIDDEN_NODES.items():
            if isinstance(node, cls):
                found.add(name)
        if isinstance(node, ast.Call):
            f = node.func
            fname = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else None)
            if fname in FORBIDDEN_CALLS:
                found.add(f"{fname}()")
            if fname in ("sorted", "sort", "max", "min") and any(k.arg == "key" for k in node.keywords):
                found.add(f"{fname}(key=...)")
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            mods = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            for m in mods:
                root = m.split(".")[0]
                if root and root not in ALLOWED_IMPORTS:
                    found.add(f"import {m}")
    return sorted(found)
