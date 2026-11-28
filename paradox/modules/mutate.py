"""Feature Mutation: classic AST mutation testing in a disposable copy. Mutants are never merged."""
import ast
import copy

from ..engine.core import finding, result
from ..engine.safety import parse_cmd, run as srun, sandbox_env
from ..engine.sandbox import copy_of

CAP = "mutate"
SWAP = {ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.GtE, ast.GtE: ast.Lt, ast.Gt: ast.LtE, ast.LtE: ast.Gt,
        ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.FloorDiv, ast.And: ast.Or, ast.Or: ast.And, ast.In: ast.NotIn, ast.NotIn: ast.In}


def sites(tree):
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Compare):
            out += [(n, "cmp", i) for i, op in enumerate(n.ops) if type(op) in SWAP]
        elif isinstance(n, (ast.BinOp, ast.BoolOp)) and type(n.op) in SWAP:
            out.append((n, "op", 0))
        elif isinstance(n, ast.Constant) and isinstance(n.value, bool):
            out.append((n, "bool", 0))
        elif isinstance(n, ast.Constant) and type(n.value) is int:
            out.append((n, "int", 0))
        elif isinstance(n, ast.Return) and n.value is not None and not (isinstance(n.value, ast.Constant) and n.value.value is None):
            out.append((n, "ret", 0))
    return out


def mutants(src, limit):
    base = ast.parse(src)
    for k in range(len(sites(base))):
        tree = copy.deepcopy(base)
        n, kind, i = sites(tree)[k]
        if kind == "cmp":
            old = type(n.ops[i]).__name__; n.ops[i] = SWAP[type(n.ops[i])](); desc = f"{old} -> {type(n.ops[i]).__name__}"
        elif kind == "op":
            old = type(n.op).__name__; n.op = SWAP[type(n.op)](); desc = f"{old} -> {type(n.op).__name__}"
        elif kind == "bool":
            desc = f"{n.value} -> {not n.value}"; n.value = not n.value
        elif kind == "int":
            desc = f"{n.value} -> {n.value + 1}"; n.value += 1
        else:
            desc = "return value -> None"; n.value = ast.Constant(None)
        yield n.lineno, desc, ast.unparse(tree)
        if k + 1 >= limit:
            return


def run(ctx, target=None, **_):
    if not target or not target.endswith(".py"):
        raise ValueError("give --target <file.py>")
    if not ctx.execute:
        return result(CAP, "requires_approval", "Mutation testing runs your test suite many times. Re-run with --execute.")
    cmd = ctx.cmd or "python -m pytest -q -x -p no:cacheprovider"
    parse_cmd(cmd)
    src = ctx.read(target)
    out, killed, survived, rows = [], 0, 0, []
    with copy_of(ctx.root) as d:
        env, to = sandbox_env(), ctx.limits["timeout"]
        base = srun(cmd, d, timeout=to, env=env, log_dir=ctx.dir / "logs")
        if not base["ok"]:
            return result(CAP, "inconclusive", f"Baseline tests fail (exit {base['code']}); mutation score would be meaningless.", baseline=base["tail"][-800:])
        per = max(10, int(base["duration"] * 4) + 5)
        f = d / target
        for line, desc, code in mutants(src, ctx.limits["mutations"]):
            f.write_text(code, encoding="utf-8")
            r = srun(cmd, d, timeout=per, env=env)
            dead = not r["ok"]
            killed += dead
            survived += not dead
            rows.append({"line": line, "mutation": desc, "killed": dead, "timeout": r["timeout"]})
            if not dead:
                out.append(finding(CAP, "medium", f"Surviving mutant: {desc}", target, line, f"tests still pass with `{desc}` at line {line}", "verified",
                                   "Add a test asserting the behaviour at this line"))
        f.write_text(src, encoding="utf-8")
    total = killed + survived
    score = round(100 * killed / total, 1) if total else None
    return result(CAP, "verified", f"Mutation score {score}% ({killed}/{total} killed) for {target}.", out, mutants=rows, score=score, command=cmd)
