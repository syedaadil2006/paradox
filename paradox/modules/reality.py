"""RealityCheck: detect fake, stubbed, hardcoded or disconnected functionality."""
import ast
import re

from ..engine import jsast
from ..engine.core import body_without_doc, call_name, finding, is_test, result, route_of, suppressed

CAP = "reality"
CRITICAL_NAMES = re.compile(r"pay|charge|refund|auth|login|verify|validate|permission|send|save|delete|upload|transfer", re.I)
JS_EXT = (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs")
CHECK_CALL = re.compile(r"assert|raises|warns|fail|check|expect|verify|validate", re.I)
IDIOMATIC_EXC = {"ImportError", "ModuleNotFoundError", "StopIteration", "StopAsyncIteration", "KeyboardInterrupt", "GeneratorExit"}
TODO = re.compile(r"(#|//|/\*)\s*(TODO|FIXME|XXX|HACK)\b[:\s]*(.*)")
JS_RULES = [
    (re.compile(r"on[A-Z]\w*=\{\s*\(\s*\)\s*=>\s*\{\s*\}\s*\}"), "high", "Empty UI event handler", "non-functional"),
    (re.compile(r"catch\s*(\([^)]*\))?\s*\{\s*\}"), "medium", "Silently swallowed exception", "partially functional"),
    (re.compile(r"(?:function\s+\w+|=>)\s*\([^)]*\)\s*\{\s*\}|function\s+\w+\s*\([^)]*\)\s*\{\s*\}"), "medium", "Empty function body", "non-functional"),
    (re.compile(r"(alert|toast\w*)\(\s*['\"][^'\"]*(success|saved|done|sent)", re.I), "low", "Success message shown; confirm an operation actually ran", "not verified"),
]


def _stub_kind(fn):
    b = body_without_doc(fn)
    if not b:
        return "empty"
    if all(isinstance(s, ast.Pass) or (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant) and s.value.value is Ellipsis) for s in b):
        return "pass"
    if len(b) == 1 and isinstance(b[0], ast.Raise) and "NotImplementedError" in ast.dump(b[0]):
        return "not-implemented"
    if len(b) == 1 and isinstance(b[0], ast.Return) and isinstance(b[0].value, (ast.Constant, ast.Dict, ast.List)):
        v = b[0].value
        if isinstance(v, ast.Dict) and not all(isinstance(x, ast.Constant) for x in v.values):
            return None
        return "constant"
    return None


def run(ctx, url=None, **_):
    out, cls = [], {}
    for rel, tree, src in ctx.py():
        test = is_test(rel)
        methods = {id(m) for c in ast.walk(tree) if isinstance(c, ast.ClassDef) for m in c.body}
        for fn in [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
            key = f"{rel}::{fn.name}"
            if test:
                if fn.name.startswith("test") and not any(
                        isinstance(n, ast.Assert) or (isinstance(n, ast.Call) and CHECK_CALL.search(call_name(n)))
                        for n in ast.walk(fn)):
                    out.append(finding(CAP, "low", "Test validates nothing (no assertion)", rel, fn.lineno,
                                       f"def {fn.name}(...) has no assert or assert-like helper call", "inferred",
                                       "Add assertions, unless it is an intentional smoke test"))
                continue  # mocks/stubs inside tests are intentional
            if fn.name.startswith("__") or any("abstract" in ast.dump(d) or "overload" in ast.dump(d) for d in fn.decorator_list):
                continue
            kind, route = _stub_kind(fn), route_of(fn)
            if kind == "not-implemented" and id(fn) in methods:
                cls[key] = "abstract method (intentional)"  # base-class contract, not a fake feature
            elif kind in ("empty", "pass") and id(fn) in methods and not route:
                cls[key] = "empty method (may be an intentional hook)"
                out.append(finding(CAP, "low", "Empty method (may be an intentional hook)", rel, fn.lineno,
                                   f"def {fn.name}: body is {kind}", "inferred", "Confirm it is meant to do nothing"))
            elif kind in ("empty", "pass", "not-implemented"):
                sev = "high" if route or CRITICAL_NAMES.search(fn.name) else "medium"
                cls[key] = "non-functional"
                out.append(finding(CAP, sev, f"Stub function does nothing ({kind})", rel, fn.lineno,
                                   f"def {fn.name}: body is {kind}", "verified", "Implement or remove; do not expose as working"))
            elif kind == "constant" and (route or CRITICAL_NAMES.search(fn.name) or re.search(r"stat|count|total|metric|dashboard", fn.name, re.I)):
                cls[key] = "mock implementation"
                line = ast.get_source_segment(src, fn.body[-1]) or ""
                out.append(finding(CAP, "high" if CRITICAL_NAMES.search(fn.name) else "medium",
                                   "Returns a hardcoded value" + (f" from route {route[0]}" if route else ""), rel, fn.lineno,
                                   line[:200], "verified", "Compute from real data/services; add a test proving it changes with input"))
            lines = src.splitlines()
            for h in [n for n in ast.walk(fn) if isinstance(n, ast.ExceptHandler) and not suppressed(lines[n.lineno - 1])
                      and not (n.type is not None and {call_name(e) for e in (n.type.elts if isinstance(n.type, ast.Tuple) else [n.type])} <= IDIOMATIC_EXC)]:
                if all(isinstance(s, (ast.Pass, ast.Continue)) or (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant)) for s in h.body):
                    cls.setdefault(key, "partially functional")
                    out.append(finding(CAP, "medium", "Exception silently swallowed", rel, h.lineno,
                                       ast.get_source_segment(src, h).splitlines()[0], "verified", "Log, re-raise, or handle explicitly"))
            cls.setdefault(key, "not verified")
    for rel, src in ctx.text_files(JS_EXT + (".py", ".php", ".java", ".go", ".rb", ".cs")):
        test = is_test(rel)
        if rel.endswith(JS_EXT) and jsast.available():  # real AST, incl. test files (assertion-less tests)
            tree = jsast.parse(src, "." + rel.rsplit(".", 1)[-1])
            lines = src.splitlines()
            for sev, title, ln, ev, c, status in jsast.reality(tree, test):
                if not suppressed(lines[ln - 1]):
                    cls[f"{rel}:{ln}"] = c
                    out.append(finding(CAP, sev, title, rel, ln, ev, status, "Wire to a real implementation"))
        if test:
            continue
        for i, line in enumerate(src.splitlines(), 1):
            m = TODO.search(line)
            if m:
                out.append(finding(CAP, "low", f"{m.group(2)} marker: incomplete work", rel, i, line.strip()[:200], "verified", "Resolve or track"))
        if rel.endswith(JS_EXT) and not jsast.available():  # regex fallback
            for rx, sev, title, c in JS_RULES:
                for m in rx.finditer(src):
                    ln = src.count("\n", 0, m.start()) + 1
                    cls[f"{rel}:{ln}"] = c
                    out.append(finding(CAP, sev, title, rel, ln, m.group(0)[:200], "verified" if c != "not verified" else "inferred",
                                       "Wire to a real implementation"))
    counts = {}
    for v in cls.values():
        counts[v] = counts.get(v, 0) + 1
    runtime = "not executed (pass --url http://localhost:PORT --execute against your running dev server)"
    if url:
        from . import reality_runtime as rt
        base = rt.check_url(url)
        if not ctx.execute:
            return result(CAP, "requires_approval", f"Runtime checks send requests and click buttons on {base}. Re-run with --execute.")
        hout, hv = rt.http_checks(ctx, base)
        bout, bv, browser = rt.browser_checks(ctx, base)
        out += hout + bout
        for k, v in hv.items():
            cls[k] = v if v == "non-functional" else cls.get(k, "not verified") + f"; {v}"
        counts = {}
        for v in cls.values():
            counts[v] = counts.get(v, 0) + 1
        runtime = {"base": base, "http_routes": hv, "buttons": bv, "browser": browser}
    return result(CAP, "verified", f"{len(out)} findings; classifications {counts}. "
                  + ("Static + runtime checks." if url else "Static analysis only: nothing is marked working without runtime evidence."),
                  out, classifications=cls, counts=counts, runtime=runtime)
