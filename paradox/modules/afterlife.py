"""FeatureAfterlife: can the app survive permanent removal of a feature? Removal is rehearsed
only in a disposable copy; the original project is never modified."""
import re
import sys

from ..engine.core import finding, is_test, result
from ..engine.safety import run as srun, sandbox_env
from ..engine.sandbox import IMPORT_CHECK, copy_of, parse_marker

CAP = "afterlife"


def feature_files(ctx, feature):
    rx = re.compile(re.escape(feature), re.I)
    return sorted(f for f in ctx.files() if rx.search(f.rsplit("/", 1)[-1]) and not is_test(f) and f.endswith((".py", ".js", ".ts", ".jsx", ".tsx")))


def run(ctx, feature=None, **_):
    if not feature:
        raise ValueError("give --feature <name>")
    files = feature_files(ctx, feature)
    if not files:
        return result(CAP, "inconclusive", f"No source files match feature '{feature}'. Name files after the feature or pass a file stem.")
    g, out = ctx.graph, []
    deps = {f: p for f, p in g.dependents(files).items() if f not in files}
    fsrc = "\n".join(ctx.read(f) for f in files)
    tables = set(re.findall(r"(?i)create\s+table\s+(?:if\s+not\s+exists\s+)?[`\"]?(\w+)", fsrc))
    symbols = {s["name"] for r in ctx.index.rows() if r["path"] in files for s in r["symbols"]}
    for f, p in deps.items():
        used = sorted(s for s in symbols if re.search(rf"\b{re.escape(s)}\b", ctx.read(f)))
        sec = [s for s in used if re.search(r"auth|perm|require|login|role|premium|access", s, re.I)]
        out.append(finding(CAP, "high" if sec else ("medium" if len(p) == 2 else "low"),
                           "Depends on feature; breaks on removal" + (" (uses access-control symbols)" if sec else ""), f, None,
                           f"path {' -> '.join(reversed(p))}; uses {used[:8]}", "inferred",
                           "Depend on an interface/feature flag instead of the feature module"))
        if sec:
            out.append(finding(CAP, "high", f"Removing '{feature}' changes access control: {sec}", f, None,
                               "Authorization decisions route through the feature", "inferred", "Make the default (feature absent) deny, not allow"))
    others = [f for f in ctx.files() if f not in files and f.endswith((".py", ".js", ".ts", ".sql"))]
    for t in tables:
        users = [f for f in others if re.search(rf"\b{t}\b", ctx.read(f))]
        fk = [f for f in users if re.search(rf"(?i)references\s+{t}\b", ctx.read(f))]
        if users:
            out.append(finding(CAP, "high" if fk else "medium", f"Data in table '{t}' is used outside the feature" + (" via foreign keys (orphaned records)" if fk else ""),
                               users[0], None, ", ".join(users), "inferred", "Plan migration/export of this data before removal"))
    sim = "not executed (pass --execute to rehearse removal in a disposable copy)"
    if ctx.execute:
        py = [f for f in ctx.files("python", tests=False) if f not in files]
        with copy_of(ctx.root) as d:
            for f in files:
                (d / f).unlink()
            (d / "_paradox_imp.py").write_text(IMPORT_CHECK, encoding="utf-8")
            r = srun([sys.executable, "_paradox_imp.py", str(d)] + py, d, timeout=ctx.limits["timeout"], env=sandbox_env(), log_dir=ctx.dir / "logs", tail=100000)
            res = parse_marker(r["tail"]) or {}
            broken = {k: v for k, v in res.items() if v != "ok"}
            for k, v in broken.items():
                out.append(finding(CAP, "high", "Module fails to import after removal", k, None, v, "verified", "Decouple before removing"))
            tests = None
            if ctx.cmd:
                t = srun(ctx.cmd, d, timeout=ctx.limits["timeout"], env=sandbox_env(), log_dir=ctx.dir / "logs")
                tests = {"passed": t["ok"], "exit": t["code"], "tail": t["tail"][-500:]}
        sim = {"removed_files": files, "modules_checked": len(res), "broken": len(broken), "tests_after_removal": tests or "no --cmd given"}
    hard = len([f for f in out if f["severity"] == "high"])
    score = max(0, 100 - 15 * len(deps) - 10 * len(tables) - 10 * hard)
    return result(CAP, "verified", f"Removability {score}/100: {len(files)} feature files, {len(deps)} dependents, {len(tables)} owned tables.",
                  out, feature_files=files, dependents=list(deps), tables=sorted(tables), removability=score, simulation=sim,
                  score_formula="max(0, 100 - 15*dependents - 10*tables - 10*high_findings)")
