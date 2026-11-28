"""Code Resurrection: health of an abandoned project and a prioritized recovery roadmap.
Env var *names* only are reported; .env files are never read."""
import ast
import importlib.util
import json
import re
import sys

from ..engine.core import finding, is_test, result
from .extinction import DIST2MOD, manifest_deps

CAP = "recover"
FRAMEWORKS = {"flask": "Flask", "django": "Django", "fastapi": "FastAPI", "express": "Express", "react": "React",
              "next": "Next.js", "vue": "Vue", "pytest": "pytest", "sqlalchemy": "SQLAlchemy"}
ENV_RE = re.compile(r"""os\.environ\[\s*['"](\w+)|os\.(?:environ\.get|getenv)\(\s*['"](\w+)|process\.env\.(\w+)""")


def optional_imports(ctx):
    """Imports inside try/except ImportError or `if TYPE_CHECKING:` are optional by design."""
    out = {}
    for rel, tree, _ in ctx.py():
        for n in ast.walk(tree):
            body = []
            if isinstance(n, ast.Try) and any("ImportError" in ast.dump(h.type or ast.Name("BaseException")) or "ModuleNotFoundError" in ast.dump(h.type or ast.Name("x"))
                                              for h in n.handlers):
                body = n.body
            elif isinstance(n, ast.If) and "TYPE_CHECKING" in ast.dump(n.test):
                body = n.body
            for s in body:
                for i in ast.walk(s):
                    if isinstance(i, ast.Import):
                        out.setdefault(rel, set()).update(a.name.split(".")[0] for a in i.names)
                    elif isinstance(i, ast.ImportFrom) and i.module and not i.level:
                        out.setdefault(rel, set()).add(i.module.split(".")[0])
    return out


def run(ctx, **_):
    rows, g, out = ctx.index.rows(), ctx.graph, []
    langs = {}
    for r in rows:
        if r["lang"]:
            langs[r["lang"]] = langs.get(r["lang"], 0) + 1
    deps = manifest_deps(ctx)
    ext = {m for ms in g.external.values() for m in ms}
    frameworks = sorted({v for k, v in FRAMEWORKS.items() if k in ext or k in deps})
    entries = [r["path"] for r in rows if r["path"].rsplit("/", 1)[-1] in ("main.py", "app.py", "manage.py", "wsgi.py", "server.js", "index.js", "__main__.py")]
    entries += [f for f, s in ctx.text_files((".py",)) if "__main__" in s and f not in entries and not is_test(f)]
    for r in rows:  # 1. syntax errors block everything
        if r["error"]:
            out.append(finding(CAP, "critical", "Source file does not parse", r["path"], None, r["error"], "verified", "Fix syntax first", priority=1))
    stdlib = set(sys.stdlib_module_names)
    declared = {DIST2MOD.get(d, d.replace("-", "_")).lower() for d in deps}
    guarded = optional_imports(ctx)
    missing = {}
    for f, mods in sorted(g.external.items()):  # 2. missing python deps (one finding per package)
        if not f.endswith(".py"):
            continue
        for m in sorted(mods - guarded.get(f, set())):
            if m in stdlib or m == "__future__" or importlib.util.find_spec(m) is not None:
                continue
            if any(p.startswith(m + "/") or p == m + ".py" or f"/{m}/__init__.py" in "/" + p for p in g.files):
                continue  # the project's own package (src/ or nested layouts)
            missing.setdefault(m, []).append(f)
    for m, files in sorted(missing.items()):
        dec = m.lower() in declared
        test_only = all(is_test(f) or f.startswith(("docs/", "doc/", "examples/")) for f in files)
        out.append(finding(CAP, "low" if dec or test_only else "high", f"Import '{m}' cannot be resolved" + (" (declared, not installed)" if dec else " (undeclared)"),
                           files[0], None, f"imported in {len(files)} file(s): {', '.join(files[:4])}", "verified",
                           "Install the declared dependencies (e.g. in a virtualenv)" if dec else "Add to the manifest or remove the import",
                           priority=2))
    used_env = {}
    for f, s in ctx.text_files():
        for m in ENV_RE.finditer(s):
            used_env.setdefault(next(x for x in m.groups() if x), f)
    example = next((r["path"] for r in rows if r["path"].rsplit("/", 1)[-1] in (".env.example", ".env.sample", "env.example")), None)
    documented = set(re.findall(r"^\s*([A-Z_][A-Z0-9_]*)\s*=", ctx.read(example), re.M)) if example else set()
    undocumented = {k: f for k, f in sorted(used_env.items()) if k not in documented}  # 3. undocumented configuration
    if example:  # the project keeps an env template: each missing name is a real gap
        for k, f in undocumented.items():
            out.append(finding(CAP, "medium", f"Env var {k} used but not documented", f, None, f"no entry in {example}",
                               "verified", "Document it in .env.example (name only)", priority=3))
    elif undocumented:  # libraries often have no template: one low note, not a wall of findings
        out.append(finding(CAP, "low", f"{len(undocumented)} env vars read but no .env.example exists", None, None,
                           ", ".join(list(undocumented)[:10]), "verified", "Add .env.example if this is an application", priority=3))
    for r in rows:  # 4. docs referencing files that no longer exist
        if r["path"].lower().endswith("readme.md"):
            for ref in set(re.findall(r"`([\w./-]+\.(?:py|js|ts|json|toml|yaml|yml|sh))`", ctx.read(r["path"]))):
                if ref not in g.files and not any(p.endswith("/" + ref) for p in g.files):
                    out.append(finding(CAP, "low", f"README references missing file {ref}", r["path"], None, ref, "verified", "Update docs", priority=4))
    tests = [r["path"] for r in rows if is_test(r["path"]) and r["lang"]]
    if not tests:
        out.append(finding(CAP, "medium", "No automated tests found", None, None, "", "verified", "Add a smoke test for each entry point", priority=4))
    if not entries:
        out.append(finding(CAP, "low", "No entry point detected (expected for libraries)", None, None, "", "inferred", "Document how to start the app", priority=3))
    roadmap = [f"P{f['priority']}: {f['title']} ({f['file']})" for f in sorted(out, key=lambda x: x["priority"])][:20]
    blocking = sum(f["priority"] <= 2 for f in out)
    return result(CAP, "verified", f"{blocking} blocking issues; languages {langs}; frameworks {frameworks or 'none detected'}; {len(tests)} test files.",
                  out, languages=langs, frameworks=frameworks, entry_points=entries, manifests=sorted(set(deps.values())),
                  env_vars=sorted(used_env), tests=tests, roadmap=roadmap,
                  note="Repairs are never applied automatically; apply roadmap items after approval.")
