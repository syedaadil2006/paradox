"""FutureBug Predictor: static growth/limit predictions + (with --execute) boundary fuzzing and
scaling experiments inside a disposable copy. Reproduced issues are 'verified', the rest 'inferred'."""
import ast
import json
import re
import sys

from ..engine.core import call_name, finding, result, suppressed
from ..engine.safety import run as srun, sandbox_env
from ..engine.sandbox import copy_of, parse_marker

CAP = "future"
FUZZ = r'''
import importlib, inspect, json, sys, threading, time, os
sys.path.insert(0, sys.argv[1]); sys.setrecursionlimit(3000)
POOL = [0, -1, 2**31, 2**63, -2**63, 1e308, float("nan"), "", " ", "名前ü", "a"*100000, None, [], [0], {}, "\x00"]
BENIGN = ("TypeError", "ValueError", "NotImplementedError")
SEV = {"ZeroDivisionError": "medium", "IndexError": "medium", "KeyError": "medium", "RecursionError": "high",
       "OverflowError": "medium", "UnicodeError": "medium", "MemoryError": "high", "AttributeError": "low"}
out, budget = [], int(sys.argv[2])
def call(fn, args, limit=2.0):
    box = {}
    def go():
        try: fn(*args); box["ok"] = 1
        except BaseException as e: box["exc"] = e
    t = threading.Thread(target=go, daemon=True); s = time.perf_counter(); t.start(); t.join(limit)
    if t.is_alive(): return "TIMEOUT", limit
    return box.get("exc"), time.perf_counter() - s
def emit():
    print("@@PARADOX@@" + json.dumps(out)); sys.stdout.flush(); os._exit(0)
n = 0
for rel in sys.argv[3:]:
    name = rel[:-3].replace("/", ".")
    try: mod = importlib.import_module(name)
    except BaseException as e: out.append({"file": rel, "func": None, "exc": "ImportError", "msg": str(e)[:200]}); continue
    for fname, fn in inspect.getmembers(mod, inspect.isfunction):
        if fname.startswith("_") or fn.__module__ != mod.__name__ or n >= budget: continue
        try: ps = [p for p in inspect.signature(fn).parameters.values()]
        except (TypeError, ValueError): continue
        if any(p.kind in (p.VAR_POSITIONAL, p.VAR_KEYWORD, p.KEYWORD_ONLY) for p in ps) or not 1 <= len(ps) <= 3: continue
        n += 1; seen = set(); k = len(ps)
        trials = [[v]*k for v in POOL] + [[1]*i + [v] + [1]*(k-i-1) for i in range(k) for v in POOL]
        for args in trials:
            e, dt = call(fn, args)
            if e is None: continue
            et = e if isinstance(e, str) else type(e).__name__
            if et in BENIGN or et in seen: continue
            seen.add(et)
            out.append({"file": rel, "func": fname, "line": fn.__code__.co_firstlineno, "exc": et, "sev": "high" if et == "TIMEOUT" else SEV.get(et, "low"),
                        "args": repr(args)[:150], "msg": "" if isinstance(e, str) else str(e)[:150]})
            if et == "TIMEOUT":
                hung = globals().get("hung", 0) + 1; globals()["hung"] = hung
                if hung >= 8: emit()  # too many stuck threads: stop safely
                break
        if k == 1 and "TIMEOUT" not in seen:  # scaling experiment: does runtime grow super-linearly?
            small, big = list(range(400)), list(range(4000))
            e1, t1 = call(fn, [small], 5); e2, t2 = call(fn, [big], 20)
            if e1 is None and e2 is None and t1 > 1e-4 and t2 / t1 > 40:
                out.append({"file": rel, "func": fname, "line": fn.__code__.co_firstlineno, "exc": "SUPERLINEAR", "sev": "medium",
                            "args": f"n=400: {t1:.4f}s, n=4000: {t2:.4f}s (x{t2/t1:.0f}; linear would be ~x10)", "msg": ""})
            elif e2 == "TIMEOUT":
                out.append({"file": rel, "func": fname, "line": fn.__code__.co_firstlineno, "exc": "TIMEOUT", "sev": "high", "args": "list of 4000 ints", "msg": ""})
emit()
'''


def static(ctx):
    for rel, tree, src in ctx.py(tests=False):
        for fn in [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
            loops = [n for n in ast.walk(fn) if isinstance(n, (ast.For, ast.While))]
            if any(isinstance(m, (ast.For, ast.While)) and m is not l for l in loops for m in ast.walk(l)):
                yield finding(CAP, "medium", "Nested loops: O(n^2) growth as data increases", rel, fn.lineno, f"def {fn.name}", "inferred",
                              "Use a set/dict index; verify with `--execute` scaling test")
            if any(isinstance(n, ast.Call) and call_name(n) == fn.name for n in ast.walk(fn)):
                yield finding(CAP, "medium", "Unbounded recursion: RecursionError on deep inputs", rel, fn.lineno, f"{fn.name} calls itself", "inferred",
                              "Convert to iteration or bound depth")
        lines = src.splitlines()
        for n in ast.walk(tree):
            if hasattr(n, "lineno") and suppressed(lines[n.lineno - 1]):
                continue
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and re.match(r"(?is)\s*select\b", n.value) and not re.search(r"(?i)\blimit\b|\bwhere\b", n.value):
                yield finding(CAP, "medium", "Unbounded SELECT (no WHERE/LIMIT): slows with table growth", rel, n.lineno, n.value[:120], "inferred", "Paginate / add index-backed filters")
            if isinstance(n, ast.Constant) and n.value in (2147483647, 4294967295, 0xFFFFFFFF):  # paradox: ignore (rule definition)
                yield finding(CAP, "low", "32-bit numeric limit hardcoded", rel, n.lineno, str(n.value), "inferred", "Confirm limit holds as volumes grow")
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and "%y" in n.value:  # paradox: ignore (rule definition)
                yield finding(CAP, "low", "Two-digit year format (%y)", rel, n.lineno, n.value, "inferred", "Use %Y")  # paradox: ignore (rule definition)
            if isinstance(n, ast.Call) and call_name(n) == "float" and n.args and re.search(r"price|amount|total|balance|cost", ast.dump(n.args[0]), re.I):
                yield finding(CAP, "medium", "Money stored as float: rounding errors accumulate", rel, n.lineno, ast.get_source_segment(src, n), "inferred", "Use Decimal / integer cents")


def run(ctx, **_):
    out = list(static(ctx))
    fuzz = "not executed (pass --execute to run boundary fuzzing in a disposable copy)"
    if ctx.execute:
        files = [r for r, _, _ in ctx.py(tests=False) if not r.endswith(("setup.py", "conftest.py", "__main__.py"))]
        with copy_of(ctx.root) as d:
            (d / "_paradox_fuzz.py").write_text(FUZZ, encoding="utf-8")
            r = srun([sys.executable, "_paradox_fuzz.py", str(d), str(ctx.limits["fuzz_funcs"])] + files, d,
                     timeout=ctx.limits["timeout"], env=sandbox_env(), log_dir=ctx.dir / "logs", tail=200000)
            data = parse_marker(r["tail"])
        if data is None:
            fuzz = f"fuzz runner failed (exit {r['code']}); log: {r['log']}"
        else:
            fuzz = f"executed; {len(data)} reproduced issues"
            for x in data:
                if x["exc"] == "ImportError":
                    out.append(finding(CAP, "low", "Module could not be imported for fuzzing", x["file"], None, x["msg"], "verified", "See `paradox recover`"))
                    continue
                title = ("Super-linear runtime growth" if x["exc"] == "SUPERLINEAR" else
                         f"{x['func']}() hangs >2s on boundary input (slow algorithm or blocked I/O)" if x["exc"] == "TIMEOUT" else
                         f"{x['func']}() raises {x['exc']} on boundary input")
                out.append(finding(CAP, x["sev"], title, x["file"], x["line"], f"input={x['args']} {x['msg']}", "verified",
                                   "Guard the input domain or handle the case explicitly",
                                   repro=f"python -c \"import {x['file'][:-3].replace('/', '.')} as m; m.{x['func']}(*{x['args'] if x['exc'] != 'SUPERLINEAR' else '[list(range(4000))]'})\""))
    return result(CAP, "verified", f"{len(out)} findings ({sum(f['status'] == 'verified' for f in out)} reproduced). Fuzzing: {fuzz}", out, fuzz=fuzz)
