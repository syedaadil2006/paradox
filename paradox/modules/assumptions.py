"""Assumption Breaker: find hidden assumptions statically (inferred). FutureBug --execute reproduces them."""
import ast
import re

from ..engine.core import call_name, finding, result

CAP = "assumptions"
NET = re.compile(r"^(requests|httpx)\.(get|post|put|delete|patch|request)$|urlopen$")
MONEY_OP = re.compile(r"^(pay|charge|transfer|withdraw|deposit|refund|place_order|create_order|checkout|submit_payment)", re.I)
IDEM = re.compile(r"idempot|request_id|dedup|nonce|key", re.I)


def _in_try(node, parents):
    p = parents.get(node)
    while p is not None:
        if isinstance(p, ast.Try):
            return True
        p = parents.get(p)
    return False


def check(rel, tree, src):
    parents = {c: p for p in ast.walk(tree) for c in ast.iter_child_nodes(p)}
    seg = lambda n: (ast.get_source_segment(src, n) or "")[:160]
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            name = call_name(n)
            if NET.search(name) and not any(k.arg == "timeout" for k in n.keywords):
                yield ("Network is always available and fast", "medium", n, "No timeout on network call", "Add timeout + retry/fallback")
            if name == "open" and not _in_try(n, parents) and not (len(n.args) > 1 and isinstance(n.args[1], ast.Constant) and "w" in str(n.args[1].value)):
                yield ("Files always exist", "low", n, "open() for read outside try", "Handle FileNotFoundError")
            if name in ("int", "float") and n.args and isinstance(n.args[0], ast.Call) and call_name(n.args[0]) in ("input", "request.args.get", "request.form.get") and not _in_try(n, parents):
                yield ("Input is always well formatted", "medium", n, "Unchecked numeric conversion of user input", "Validate input")
            if name in ("datetime.now", "datetime.datetime.now", "datetime.utcnow", "datetime.datetime.utcnow") and not n.args and not n.keywords:
                yield ("System clock/timezone is correct and local", "low", n, "Naive datetime", "Use timezone-aware datetimes (UTC)")
            if name.endswith((".isalpha", ".isascii")):
                yield ("Names contain only ASCII/English characters", "low", n, "Character-class check on text", "Test with Unicode input")
        if isinstance(n, ast.Subscript):
            v = n.value
            if isinstance(v, ast.Call) and call_name(v).endswith(".json"):
                yield ("API responses never change shape", "medium", n, "Direct key access on JSON response", "Validate schema / use .get")
            if isinstance(v, ast.Call) and call_name(v).endswith(".split") and isinstance(n.slice, ast.Constant):
                yield ("Data is always correctly formatted", "medium", n, "Indexing result of split()", "Check length before indexing")
            if isinstance(v, ast.Call) and isinstance(n.slice, ast.Constant) and n.slice.value == 0 and re.search(r"fetchall|filter|find|search|all$", call_name(v)):
                yield ("Queries always return at least one row", "medium", n, "[0] on query result", "Handle empty results")
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and MONEY_OP.search(n.name):
            args = [a.arg for a in n.args.args + n.args.kwonlyargs]
            if not any(IDEM.search(a) for a in args) and not IDEM.search(seg(n) + (ast.get_source_segment(src, n) or "")):
                yield ("Transactions execute only once", "high", n, f"{n.name}() has no idempotency key/dedup", "Require an idempotency key and dedupe retries")


def run(ctx, **_):
    out = []
    for rel, tree, src in ctx.py(tests=False):
        for assumption, sev, node, ev, action in check(rel, tree, src):
            out.append(finding(CAP, sev, f"Assumes: {assumption}", rel, node.lineno,
                               f"{ev}: {(ast.get_source_segment(src, node) or '').splitlines()[0][:160]}", "inferred", action))
    by = {}
    for f in out:
        by[f["title"]] = by.get(f["title"], 0) + 1
    return result(CAP, "verified", f"{len(out)} inferred assumptions. These are NOT verified failures; run `paradox future --execute` to reproduce.",
                  out, by_assumption=by)
