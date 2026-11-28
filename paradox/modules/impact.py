"""Butterfly Effect Analyzer: direct/transitive impact of changing a file, symbol, or git diff."""
import re
import subprocess
import sys

from ..engine.core import finding, is_test, result
from ..engine.safety import run as srun, sandbox_env
from ..engine.sandbox import copy_of

CAP = "impact"


def targets_for(ctx, target=None, since=None):
    if since:
        p = subprocess.run(["git", "diff", "--name-only", since], cwd=ctx.root, capture_output=True, text=True)
        if p.returncode:
            raise ValueError(f"git diff failed: {p.stderr.strip()}")
        return [f for f in p.stdout.split() if f in ctx.graph.files], None
    if not target:
        raise ValueError("give --target <file|symbol> or --since <git-ref>")
    t = target.replace("\\", "/")
    if t in ctx.graph.files:
        return [t], None
    locs = ctx.index.locate(t)
    if not locs:
        raise ValueError(f"no file or symbol named '{target}' in the index")
    return sorted({l["file"] for l in locs}), t


def run(ctx, target=None, since=None, **_):
    files, symbol = targets_for(ctx, target, since)
    g = ctx.graph
    direct = g.dependents(files, transitive=False)
    allp = g.dependents(files, transitive=True)
    if symbol:  # narrow importers to those that actually reference the symbol name
        rx = re.compile(rf"\b{re.escape(symbol)}\b")
        direct = {f: p for f, p in direct.items() if rx.search(ctx.read(f))}
        allp = {f: p for f, p in allp.items() if f in direct or any(x in direct for x in p)}
    indirect = {f: p for f, p in allp.items() if f not in direct}
    tests = sorted(f for f in allp if is_test(f)) + [f for f in files if is_test(f)]
    src = "\n".join(ctx.read(f) for f in files)
    api = bool(re.search(r"@\w+\.(route|get|post|put|delete|patch)\(|app\.(get|post)\(", src))
    schema = bool(re.search(r"(?i)create\s+table|alter\s+table|class\s+\w+\(.*(Model|Base)\)", src))
    cfg = bool(re.search(r"os\.environ|getenv|process\.env", src))
    score = min(100, 10 * len(direct) + 3 * len(indirect) + 15 * api + 15 * schema + 5 * cfg)
    out = [finding(CAP, "medium" if not is_test(f) else "info", "Directly affected", f, None, " -> ".join(reversed(p)), "verified",
                   "Review and run tests") for f, p in direct.items()]
    out += [finding(CAP, "low", "Transitively affected", f, None, " -> ".join(reversed(p)), "verified", "Regression-test") for f, p in indirect.items()]
    if api:
        out.append(finding(CAP, "high", "Change touches an HTTP API contract", files[0], None, "route decorators present", "inferred", "Version the API or keep compatibility"))
    if schema:
        out.append(finding(CAP, "high", "Change touches a database schema", files[0], None, "DDL/ORM model present", "inferred", "Ship a migration + backfill plan"))
    tests_run = "not executed (pass --execute)"
    if ctx.execute and tests:
        with copy_of(ctx.root) as d:
            r = srun([sys.executable, "-m", "pytest", "-q", *tests], d, timeout=ctx.limits["timeout"], env=sandbox_env(), log_dir=ctx.dir / "logs")
        tests_run = {"passed": r["ok"], "exit": r["code"], "tail": r["tail"][-600:], "log": r["log"]}
    return result(CAP, "verified", f"Risk {score}/100: {len(direct)} direct, {len(indirect)} indirect dependents, {len(tests)} affected tests.",
                  out, targets=files, risk=score, affected_tests=tests, tests_run=tests_run,
                  risk_formula="min(100, 10*direct + 3*indirect + 15*api + 15*schema + 5*config)")
