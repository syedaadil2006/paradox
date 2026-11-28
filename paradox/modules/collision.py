"""Feature Collision Detector: shared routes, tables, config keys and mutable globals across features.
Features = top-level modules/directories. Pairs are ranked by shared-resource count (risk-based)."""
import ast
import re
from itertools import combinations

from ..engine.core import call_name, decorators, finding, is_test, result, route_of

CAP = "collision"
# UPDATE must be followed by SET, so English prose like "update the cache" isn't read as SQL
SQL_WRITE = re.compile(r"(?i)\b(?:insert\s+into\s+[`\"]?(\w+)|update\s+[`\"]?(\w+)[`\"]?\s+set\b|delete\s+from\s+[`\"]?(\w+))")
JS_ROUTE = re.compile(r"""\b(?:app|router)\.(get|post|put|delete|patch)\(\s*['"]([^'"]+)['"]""")


def feature_of(rel):
    parts = rel.split("/")
    return parts[-1].rsplit(".", 1)[0] if len(parts) <= 2 else "/".join(parts[:2])


def run(ctx, **_):
    routes, tables, envs, out = {}, {}, {}, []
    for rel, tree, src in ctx.py(tests=False):
        for n in ast.walk(tree):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and (r := route_of(n)):
                for m in r[1]:
                    # same router object within the same (nested) project: separate example apps don't collide
                    owner = next((x for x in ctx.graph.roots if x and rel.startswith(x + "/")), "")
                    recv = ".".join(d for d in decorators(n) if d.endswith(("route", "get", "post", "put", "delete", "patch")))
                    routes.setdefault((m, r[0], owner, recv.rsplit(".", 1)[0]), []).append((rel, n.lineno, n.name))
            if isinstance(n, ast.Call) and call_name(n) in ("os.environ.get", "os.getenv", "getenv") and n.args and isinstance(n.args[0], ast.Constant):
                default = ast.get_source_segment(src, n.args[1]) if len(n.args) > 1 else None
                envs.setdefault(n.args[0].value, []).append((rel, n.lineno, default))
    for rel, src in ctx.text_files():
        if is_test(rel):
            continue
        for m in SQL_WRITE.finditer(src):
            tables.setdefault(next(g for g in m.groups() if g).lower(), set()).add(rel)
        for m in JS_ROUTE.finditer(src):
            routes.setdefault((m.group(1).upper(), m.group(2), next((x for x in ctx.graph.roots if x and rel.startswith(x + "/")), ""), "js"), []).append((rel, src.count("\n", 0, m.start()) + 1, "handler"))
    shared = {}
    for (method, path, *_), defs in routes.items():
        if len(defs) > 1:
            out.append(finding(CAP, "high", f"Route {method} {path} registered {len(defs)} times: one handler shadows the other",
                               defs[1][0], defs[1][1], "; ".join(f"{f}:{l} {fn}" for f, l, fn in defs), "verified",
                               "Give each feature a distinct route or merge handlers deliberately"))
            for a, b in combinations(sorted({feature_of(d[0]) for d in defs}), 2):
                shared.setdefault((a, b), []).append(f"route {path}")
    for t, files in tables.items():
        feats = sorted({feature_of(f) for f in files})
        if len(feats) > 1:
            out.append(finding(CAP, "medium", f"Table '{t}' written by {len(feats)} features ({', '.join(feats)})", sorted(files)[0], None,
                               ", ".join(sorted(files)), "inferred", "Single owner for writes, or enforce invariants (constraints/transactions)"))
            for a, b in combinations(feats, 2):
                shared.setdefault((a, b), []).append(f"table {t}")
    for k, uses in envs.items():
        defaults = {d for _, _, d in uses}
        if len(defaults) > 1:
            out.append(finding(CAP, "medium", f"Config '{k}' read with conflicting defaults {sorted(map(str, defaults))}", uses[0][0], uses[0][1],
                               "; ".join(f"{f}:{l}={d}" for f, l, d in uses), "verified", "Centralize config defaults"))
    g = ctx.graph
    for rel, tree, src in ctx.py(tests=False):  # module-level mutable globals mutated from other modules
        for n in tree.body:
            if isinstance(n, ast.Assign) and isinstance(n.value, (ast.Dict, ast.List, ast.Set)) and isinstance(n.targets[0], ast.Name):
                name = n.targets[0].id
                users = [d for d in g.rev.get(rel, ()) if not is_test(d) and re.search(rf"\b{name}\s*(\[|\.(append|update|add|pop|clear|setdefault)\b)", ctx.read(d))]
                if users:
                    out.append(finding(CAP, "medium", f"Shared mutable global '{name}' mutated by {len(users)} other module(s)", rel, n.lineno,
                                       ", ".join(users), "inferred", "Encapsulate state; guard with locks if concurrent"))
                    for u in users:
                        a, b = sorted((feature_of(rel), feature_of(u)))
                        if a != b:
                            shared.setdefault((a, b), []).append(f"global {name}")
    pairs = sorted(({"pair": list(k), "shared": v, "risk": len(v)} for k, v in shared.items()), key=lambda x: -x["risk"])
    return result(CAP, "verified", f"{len(out)} collision findings; {len(pairs)} risky feature pairs (pairwise, risk-ranked).", out, pairs=pairs)
