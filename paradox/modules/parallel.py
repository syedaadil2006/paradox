"""Parallel Universe Engine: compare 2+ implementations (git refs or directories) under the same
acceptance command. The host agent writes the alternatives; PARADOX measures them identically."""
import ast
from contextlib import contextmanager
from pathlib import Path

from ..engine.core import Context, result
from ..engine.safety import run as srun, sandbox_env
from ..engine.sandbox import copy_of

CAP = "parallel"
CACHEABLE = False
BRANCHES = (ast.If, ast.For, ast.While, ast.Try, ast.BoolOp, ast.IfExp, ast.ExceptHandler, ast.comprehension)


def metrics(d):
    loc, funcs, branches = 0, 0, 0
    for p in d.rglob("*.py"):
        if any(s in p.parts for s in (".paradox", "__pycache__", "node_modules")):
            continue
        src = p.read_text(encoding="utf-8", errors="replace")
        loc += sum(1 for l in src.splitlines() if l.strip() and not l.strip().startswith("#"))
        try:
            t = ast.parse(src)
        except SyntaxError:  # paradox: ignore (skip unparseable file)
            continue
        funcs += sum(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) for n in ast.walk(t))
        branches += sum(isinstance(n, BRANCHES) for n in ast.walk(t))
    return {"loc": loc, "functions": funcs, "avg_complexity": round(1 + branches / funcs, 2) if funcs else None}


@contextmanager
def materialize(root, u):
    p = Path(u)
    p = p if p.is_absolute() else (root / u)
    if p.is_dir():
        with copy_of(p) as d:
            yield d
    else:
        with copy_of(root, git_ref=u) as d:
            yield d


def run(ctx, universes=None, priority="balanced", **_):
    us = [u.strip() for u in (universes or "").split(",") if u.strip()]
    if len(us) < 2:
        raise ValueError("give --universes a,b[,c] (git refs or directories), max 4")
    if len(us) > 4:
        raise ValueError("at most 4 universes: generate only meaningful alternatives")
    if not ctx.cmd:
        raise ValueError("give --cmd '<acceptance test command>' run identically in every universe")
    if not ctx.execute:
        return result(CAP, "requires_approval", "Comparing universes executes their code. Re-run with --execute.")
    from .security import scan
    rows = []
    reps = 3 if ctx.mode == "deep" else 1
    for u in us:
        with materialize(ctx.root, u) as d:
            times, r = [], None
            for _ in range(reps):
                r = srun(ctx.cmd, d, timeout=ctx.limits["timeout"], env=sandbox_env(), log_dir=ctx.dir / "logs")
                times.append(r["duration"])
            sub = Context(d, mode="eco", quiet=True)
            sub.index.refresh()
            sec = scan(sub)
            ext = {m for ms in sub.graph.external.values() for m in ms}
            sub.store.db.close()
            rows.append({"universe": u, "passed": r["ok"], "exit": r["code"], "runtime_s": round(min(times), 3), **metrics(d),
                         "security_findings": len(sec), "security_high": sum(f["severity"] in ("high", "critical") for f in sec),
                         "imports_external": len(ext), "memory": "Not Measured", "log": r["log"]})
    weights = {"speed": (3, 1, 1), "simplicity": (1, 3, 1), "security": (1, 1, 3)}.get(priority, (1, 1, 1))
    ok = [r for r in rows if r["passed"]]

    def rank(key, r):
        vals = sorted({x[key] or 0 for x in ok})
        return vals.index(r[key] or 0)
    for r in ok:
        r["score"] = weights[0] * rank("runtime_s", r) + weights[1] * rank("avg_complexity", r) + weights[2] * rank("security_high", r)
    best = min(ok, key=lambda r: r["score"])["universe"] if ok else None
    return result(CAP, "verified" if ok else "failed",
                  f"Recommended: {best} (priority={priority}; lower rank-sum wins)" if best else "No universe passed the acceptance command.",
                  universes=rows, recommended=best,
                  method="Rank-sum over passing universes: weights (runtime, complexity, high-sev security) by priority. Nothing is applied automatically.")
