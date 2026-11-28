"""Security Evolution: local rule-based scan + optional Bandit, with baseline diffing (new/existing/fixed)."""
import ast
import json
import re
import shutil

from ..engine.core import call_name, decorators, finding, is_test, result, route_of, suppressed
from ..engine.safety import redact, run as srun

CAP = "security"
CACHEABLE = False  # baseline comparison depends on DB state; security results are always fresh
LINE_RULES = [
    (r"\b(eval|exec)\s*\(", "high", "Dynamic code execution (eval/exec)", "CWE-95"),  # paradox: ignore (rule definition)
    (r"shell\s*=\s*True", "high", "Subprocess with shell=True (command injection)", "CWE-78"),  # paradox: ignore (rule definition)
    (r"\bos\.system\s*\(", "high", "os.system call (command injection)", "CWE-78"),  # paradox: ignore (rule definition)
    (r"pickle\.loads?\s*\(", "high", "Unsafe deserialization (pickle)", "CWE-502"),  # paradox: ignore (rule definition)
    (r"yaml\.load\s*\((?!.*Loader\s*=\s*yaml\.SafeLoader)", "medium", "yaml.load without SafeLoader", "CWE-502"),  # paradox: ignore (rule definition)
    (r"verify\s*=\s*False", "high", "TLS verification disabled", "CWE-295"),  # paradox: ignore (rule definition)
    (r"hashlib\.(md5|sha1)\s*\(", "medium", "Weak hash (md5/sha1)", "CWE-328"),  # paradox: ignore (rule definition)
    (r"\bDEBUG\s*=\s*True\b", "medium", "Debug mode enabled", "CWE-489"),  # paradox: ignore (rule definition)
    (r"(?i)\w*(password|passwd|secret|api[_-]?key|token)\w*\s*=\s*['\"][^'\"]{4,}['\"]", "critical", "Hardcoded credential", "CWE-798"),  # paradox: ignore (rule definition)
    (r"AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY", "critical", "Secret/token in source", "CWE-798"),  # paradox: ignore (rule definition)
    (r"\.innerHTML\s*=|dangerouslySetInnerHTML|document\.write\s*\(", "high", "Possible XSS sink", "CWE-79"),  # paradox: ignore (rule definition)
    (r"(?i)Access-Control-Allow-Origin['\"]?\s*[:,]\s*['\"]\*", "medium", "Wildcard CORS", "CWE-942"),  # paradox: ignore (rule definition)
    (r"random\.(random|randint|choice)\(.*(token|password|secret|otp)", "medium", "Non-cryptographic RNG for secrets", "CWE-338"),  # paradox: ignore (rule definition)
]
LINE_RULES = [(re.compile(a), b, c, d) for a, b, c, d in LINE_RULES]
SENSITIVE_ROUTE = re.compile(r"admin|delete|remove|users?/|config|settings|refund|export", re.I)
AUTH_HINT = re.compile(r"login|auth|require|permission|admin_only|current_user|jwt|token|role", re.I)


def _sql_injection(rel, tree, src):
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and call_name(n).split(".")[-1] in ("execute", "executemany", "raw") and n.args:
            a = n.args[0]
            if isinstance(a, ast.JoinedStr) or (isinstance(a, ast.BinOp) and isinstance(a.op, (ast.Add, ast.Mod))) or \
                    (isinstance(a, ast.Call) and call_name(a).endswith("format")):
                yield finding(CAP, "high", "SQL built from string formatting (SQL injection)", rel, n.lineno,
                              ast.get_source_segment(src, n)[:200], "inferred", "Use parameterized queries", cwe="CWE-89")


def _access_control(rel, tree, src):
    for fn in [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
        r = route_of(fn)
        if r and SENSITIVE_ROUTE.search(r[0] + " " + fn.name):
            guarded = any(AUTH_HINT.search(d) for d in decorators(fn)) or AUTH_HINT.search(ast.get_source_segment(src, fn) or "")
            if not guarded:
                yield finding(CAP, "high", f"Sensitive route {r[0]} has no visible authorization check", rel, fn.lineno,
                              f"@route {r[0]} {r[1]} def {fn.name}", "inferred", "Enforce server-side authorization", cwe="CWE-862")


def scan(ctx):
    out = []
    docs = {}  # Python docstring line ranges: examples in docs are not code
    for rel, tree, _ in ctx.py(tests=False):
        docs[rel] = {ln for n in ast.walk(tree) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)
                     and isinstance(n.value.value, str) for ln in range(n.lineno, n.end_lineno + 1)}
    for rel, src in ctx.text_files():
        if is_test(rel):
            continue
        for i, line in enumerate(src.splitlines(), 1):
            if i in docs.get(rel, ()):
                continue
            for rx, sev, title, cwe in LINE_RULES:
                if rx.search(line) and not line.lstrip().startswith(("#", "//")) and not suppressed(line):
                    out.append(finding(CAP, sev, title, rel, i, redact(line.strip())[:200], "verified", "Remediate per " + cwe, cwe=cwe))
    for rel, tree, src in ctx.py(tests=False):
        out += list(_sql_injection(rel, tree, src)) + list(_access_control(rel, tree, src))
    return out


def run(ctx, baseline=None, **_):
    out, tools = scan(ctx), {"builtin_rules": len(LINE_RULES) + 2}
    if shutil.which("bandit"):
        r = srun(["bandit", "-q", "-f", "json", "-r", ".", "-x", "./.paradox,./tests,./node_modules"], ctx.root, timeout=ctx.limits["timeout"], tail=10**7)
        try:
            for b in json.loads(r["tail"][r["tail"].index("{"):])["results"]:
                out.append(finding(CAP, b["issue_severity"].lower(), "bandit: " + b["test_name"], b["filename"].lstrip("./\\").replace("\\", "/"),
                                   b["line_number"], redact(b["code"].strip())[:200], "inferred", b["issue_text"], cwe=f"bandit {b['test_id']}"))
            tools["bandit"] = "ran"
        except (ValueError, KeyError):
            tools["bandit"] = "failed to parse output"
    else:
        tools["bandit"] = "not installed"
    tools["gitleaks"] = "available (run separately)" if shutil.which("gitleaks") else "not installed"
    ids = {f["id"] for f in out}
    base = {r[0] for r in ctx.store.q("select fid from baseline where name='security'")}
    for f in out:
        f["baseline"] = "existing" if f["id"] in base else ("new" if base else "no-baseline")
    fixed = sorted(base - ids)
    if baseline == "save":
        ctx.store.q("delete from baseline where name='security'")
        for i in ids:
            ctx.store.q("insert or ignore into baseline values('security',?)", (i,))
    new = sum(f["baseline"] == "new" for f in out)
    return result(CAP, "verified", f"{len(out)} findings ({new} new vs baseline, {len(fixed)} fixed). Rule-based; not a penetration test.",
                  out, tools=tools, fixed=fixed, baseline_saved=baseline == "save")
