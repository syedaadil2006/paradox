"""Shared context, finding/result schema, AST helpers, budget-aware compression, orchestration."""
import ast
import hashlib
import json
import platform
import posixpath
import re
import time
from pathlib import Path

from .graph import Graph
from .index import Index
from .store import Store

VERSION = "0.3.0"
STATES = ("verified", "failed", "inconclusive", "skipped", "unsupported", "requires_approval")
SEV = {"critical": 4, "high": 3, "medium": 2, "low": 1, "info": 0}
MODES = {
    "eco": {"max_findings": 25, "mutations": 25, "fuzz_funcs": 25, "timeout": 60},
    "balanced": {"max_findings": 60, "mutations": 80, "fuzz_funcs": 60, "timeout": 180},
    "deep": {"max_findings": 300, "mutations": 400, "fuzz_funcs": 300, "timeout": 600},
}
TEST_RE = re.compile(r"(^|/)(tests?|__tests__|spec|fixtures|mocks?)/|(^|/)test_[^/]*\.py$|_test\.py$|\.(test|spec)\.[jt]sx?$")


def _tool_hash():
    """Hash of PARADOX's own source: cached results are invalidated when the tool changes."""
    h = hashlib.sha256()
    for p in sorted(Path(__file__).resolve().parents[1].rglob("*.py")):
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


TOOL_HASH = _tool_hash()


def suppressed(line):
    """Inline opt-out, like `# nosec`: `# paradox: ignore`. Suppressed lines are still listed in data."""
    return "paradox: ignore" in line


def is_test(rel):
    return bool(TEST_RE.search(rel))


def est_tokens(obj):
    """ESTIMATE only: ~4 chars per token. Not a host-model measurement."""
    s = obj if isinstance(obj, str) else json.dumps(obj, default=str)
    return (len(s) + 3) // 4


def finding(cap, severity, title, file=None, line=None, evidence="", status="inferred", action="", **extra):
    """status: verified (reproduced by execution or certain static fact) | inferred (static heuristic)
    | hypothetical (reasoned scenario, not executed)."""
    fid = hashlib.sha1(f"{cap}|{title}|{file}|{line}".encode()).hexdigest()[:10]  # paradox: ignore (ID, not security)
    d = {"id": f"{cap[:3].upper()}-{fid}", "capability": cap, "severity": severity, "title": title,
         "file": file, "line": line, "evidence": str(evidence)[:400], "status": status, "action": action}
    d.update(extra)
    return d


def result(cap, status, summary, findings=(), **data):
    assert status in STATES, status
    return {"capability": cap, "status": status, "summary": summary, "findings": list(findings), "data": data}


def call_name(node):
    """Dotted name of a Call's func (e.g. 'requests.get'), or ''."""
    f = node.func if isinstance(node, ast.Call) else node
    parts = []
    while isinstance(f, ast.Attribute):
        parts.append(f.attr)
        f = f.value
    if isinstance(f, ast.Name):
        parts.append(f.id)
    return ".".join(reversed(parts))


def body_without_doc(fn):
    b = fn.body
    if b and isinstance(b[0], ast.Expr) and isinstance(getattr(b[0], "value", None), ast.Constant) and isinstance(b[0].value.value, str):
        b = b[1:]
    return b


def decorators(fn):
    return [call_name(d) if isinstance(d, ast.Call) else call_name(d) for d in fn.decorator_list]


def route_of(fn):
    """(path, methods) if the function is decorated as an HTTP route (Flask/FastAPI-style)."""
    for d in fn.decorator_list:
        if isinstance(d, ast.Call) and d.args and isinstance(d.args[0], ast.Constant) and isinstance(d.args[0].value, str):
            name = call_name(d).split(".")[-1]
            if name in ("route", "get", "post", "put", "delete", "patch", "api_route"):
                methods = [name.upper()] if name not in ("route", "api_route") else ["GET"]
                for k in d.keywords:
                    if k.arg == "methods" and isinstance(k.value, (ast.List, ast.Tuple)):
                        methods = [e.value for e in k.value.elts if isinstance(e, ast.Constant)]
                return d.args[0].value, sorted(methods)
    return None


def js_aliases(ctx):
    """`compilerOptions.paths` from tsconfig/jsconfig files (JSON with comments), e.g. {'@/': 'src/'}."""
    out = {}
    for rel in ctx.files():
        if rel.rsplit("/", 1)[-1] not in ("tsconfig.json", "jsconfig.json"):
            continue
        txt = ctx.read(rel)
        try:
            cfg = json.loads(txt)
        except ValueError:  # JSONC: drop whole-line // comments and trailing commas (string-safe enough for configs)
            try:
                cfg = json.loads(re.sub(r",(\s*[}\]])", r"\1", re.sub(r"(?m)^\s*//.*$", "", txt)))
            except ValueError:  # paradox: ignore (unparseable config: no aliases)
                continue
        opts = cfg.get("compilerOptions", {}) if isinstance(cfg, dict) else {}
        root = rel.rsplit("/", 1)[0] + "/" if "/" in rel else ""
        base = root + opts.get("baseUrl", ".") + "/"
        for k, v in (opts.get("paths") or {}).items():
            if k.endswith("*") and v and v[0].endswith("*"):
                target = posixpath.normpath(base + v[0][:-1])
                out[k[:-1]] = "" if target == "." else target + "/"
    return out


class Context:
    def __init__(self, root, mode="eco", budget=None, execute=False, no_ai=False, cmd=None, quiet=False, docker=None):
        self.root = Path(root).resolve()
        if not self.root.is_dir():
            raise ValueError(f"project path does not exist or is not a directory: {root}")
        if mode not in MODES:
            raise ValueError(f"mode must be one of {list(MODES)}")
        self.mode, self.limits, self.budget = mode, MODES[mode], budget
        self.execute, self.no_ai, self.cmd, self.quiet, self.docker = execute, no_ai, cmd, quiet, docker
        self.dir = self.root / ".paradox"
        self.store = Store(self.dir / "paradox.db")
        self.index = Index(self.root, self.store)
        self._graph = None
        self._trees = {}

    @property
    def graph(self):
        if self._graph is None:
            self._graph = Graph(self.index.rows(), js_aliases(self))
        return self._graph

    def run(self, cmd, cwd, **kw):
        """Execute project code: in a container when --docker was given, else on the host (temp copy)."""
        from .safety import docker_ready, run
        if self.docker and not getattr(self, "_docker_ok", False):
            problem = docker_ready(self.docker)
            if problem:  # never let a broken Docker setup masquerade as failing tests
                raise RuntimeError(problem)
            self._docker_ok = True
        return run(cmd, cwd, docker=self.docker, **kw)

    def read(self, rel):
        return (self.root / rel).read_text(encoding="utf-8", errors="replace")

    def files(self, lang=None, tests=None):
        out = [r["path"] for r in self.index.rows(lang)]
        if tests is not None:
            out = [f for f in out if is_test(f) == tests]
        return out

    def py(self, tests=None):
        """Yield (rel, tree, src) for parseable Python files. Parses lazily, once per run."""
        for rel in self.files("python", tests):
            if rel not in self._trees:
                src = self.read(rel)
                try:
                    self._trees[rel] = (ast.parse(src), src)
                except SyntaxError:
                    self._trees[rel] = (None, src)
            tree, src = self._trees[rel]
            if tree is not None:
                yield rel, tree, src

    def text_files(self, exts=(".py", ".js", ".ts", ".jsx", ".tsx", ".mjs", ".php", ".java", ".go", ".rb", ".cs")):
        for rel in self.files():
            if rel.endswith(exts):
                yield rel, self.read(rel)

    def fingerprint(self, *parts):
        h = hashlib.sha256(self.index.fingerprint().encode())
        h.update(json.dumps([VERSION, TOOL_HASH, platform.python_version(), self.mode, *parts], sort_keys=True, default=str).encode())
        return h.hexdigest()


def compress(res, ctx):
    """Rank by severity, cap count by mode, then fit the token budget. Never drops critical/high."""
    f = sorted(res["findings"], key=lambda x: (-SEV.get(x["severity"], 0), x["status"] != "verified", str(x["file"])))
    must = [x for x in f if SEV.get(x["severity"], 0) >= 3]
    rest = [x for x in f if SEV.get(x["severity"], 0) < 3][: max(0, ctx.limits["max_findings"] - len(must))]
    if ctx.budget:
        while rest and est_tokens(must + rest) > ctx.budget:
            rest.pop()
    kept = must + rest
    res = dict(res, findings=kept)
    res["omitted_findings"] = len(f) - len(kept)
    if ctx.budget and est_tokens(kept) > ctx.budget:
        res["budget_note"] = "critical/high findings exceed budget; kept anyway (never silently discarded)"
    return res


def run_capability(ctx, name, fresh=False, **opts):
    from ..modules import REGISTRY
    mod = REGISTRY[name]
    t = time.time()
    stats = ctx.index.refresh()
    ctx._graph = None
    key = ctx.fingerprint(name, opts, ctx.execute, ctx.cmd, ctx.docker)
    cacheable = getattr(mod, "CACHEABLE", True) and not fresh and not opts.get("url")  # live servers change: never cache runtime checks
    hit = ctx.store.cache_get(key) if cacheable else None
    if hit:
        res = hit
    else:
        try:
            res = mod.run(ctx, **opts)
        except (ValueError, FileNotFoundError, RuntimeError) as e:
            res = result(name, "failed", f"{type(e).__name__}: {e}")
        if cacheable and res["status"] in ("verified", "inconclusive"):
            ctx.store.cache_put(key, res)
    raw = est_tokens(res)
    res = compress(res, ctx)
    res["meta"] = {"cache": "hit" if hit else "miss", "duration_s": round(time.time() - t, 3),
                   "index": stats, "est_output_tokens": est_tokens(res["findings"]) + est_tokens(res["summary"]),
                   "est_raw_tokens": raw, "mode": ctx.mode, "token_note": "estimated (chars/4)"}
    ctx.store.q("insert into runs(ts,capability,cache_hit,duration,est_tokens,raw_tokens,files_total,files_reparsed) values(?,?,?,?,?,?,?,?)",
                (time.time(), name, 1 if hit else 0, res["meta"]["duration_s"], res["meta"]["est_output_tokens"], raw,
                 stats["total"], stats["reparsed"]))
    return res
