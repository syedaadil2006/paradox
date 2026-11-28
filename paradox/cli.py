"""PARADOX command-line interface. Compact terminal output by default; --json for machines."""
import argparse
import json
import shutil
import sys
import time

from .engine import report
from .engine.core import VERSION, Context, est_tokens, run_capability
from .engine.router import route
from .engine.safety import DEFAULT_IMAGE, docker_ready
from .modules import FULL, REGISTRY
from .modules.tokens import stats

HELP = {
    "afterlife": "01 FeatureAfterlife: rehearse permanent removal of --feature",
    "parallel": "02 Parallel Universe: compare --universes a,b under --cmd",
    "future": "03 FutureBug: growth/limit predictions; --execute fuzzes in a copy",
    "reality": "04 RealityCheck: fake/stub/hardcoded functionality",
    "impact": "05 Butterfly Effect: impact of --target or --since <ref>",
    "collision": "06 Feature Collision: shared routes/tables/config/globals",
    "restore": "07 Time Machine: selective reverse patch for --commit",
    "disaster": "08 Disaster Rehearsal: --cmd under injected faults (--execute)",
    "extinction": "09 Dependency Extinction: what if a dependency disappears (--dep)",
    "intent": "10 Intent Guardian: requirements traceability (paradox.intent.json)",
    "security": "11 Security Evolution: rules + baseline diff (--baseline save)",
    "recover": "12 Code Resurrection: health + recovery roadmap",
    "assumptions": "13 Assumption Breaker: hidden assumptions (inferred)",
    "mutate": "14 Feature Mutation: mutation testing of --target (--execute)",
    "memory": "15 AI Mistake Memory: add|list|check|edit|verify|invalidate|delete|export-tests",
    "tokens": "16 TokenZero: token/cache accounting (estimated)",
}
OPTS = ["url", "feature", "target", "since", "commit", "dep", "universes", "priority", "spec", "capture", "baseline",
        "description", "files", "pattern", "evidence", "resolution", "status", "applies", "id"]


def emit(args, res):
    if args.json:
        print(json.dumps(res, indent=2, default=str))
        return
    if args.quiet:
        print(f"{res['capability']}: {res['status']}")
        return
    m = res.get("meta", {})
    print(f"[{res['capability']}] {res['status'].upper()}  {res['summary']}")
    for f in res["findings"]:
        loc = f"{f['file']}:{f['line']}" if f.get("line") else (f["file"] or "-")
        print(f"  {f['severity'][:4].upper():4} {f['status'][:4]:4} {f['title']}  @ {loc}")
        if args.verbose:
            print(f"       evidence: {f['evidence']}\n       action: {f['action']}")
    if res.get("omitted_findings"):
        print(f"  … {res['omitted_findings']} lower-severity findings omitted by mode/budget (use --mode deep or --json)")
    if m:
        print(f"  cache {m['cache']} | {m['duration_s']}s | index reparsed {m['index']['reparsed']}/{m['index']['total']} | ~{m['est_output_tokens']} est. tokens")
    if args.verbose:
        print(json.dumps(res.get("data", {}), indent=2, default=str)[:4000])


def save_last(ctx, res):
    p = ctx.dir / "last_results.json"
    data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    data[res["capability"]] = res
    p.write_text(json.dumps(data, default=str), encoding="utf-8")


def doctor():
    tools = {t: bool(shutil.which(t)) for t in ("git", "docker", "bandit", "semgrep", "gitleaks", "node")}
    py = {}
    for m in ("pytest", "hypothesis", "playwright", "tree_sitter_typescript"):
        try:
            __import__(m)
            py[m] = True
        except ImportError:
            py[m] = False
    limits = []
    if not tools["git"]:
        limits.append("restore/parallel(git refs)/impact --since unavailable")
    if not py["pytest"]:
        limits.append("default test commands for impact/mutate need pytest (or pass --cmd)")
    if not tools["bandit"]:
        limits.append("security uses built-in rules only")
    d = docker_ready(DEFAULT_IMAGE) if tools["docker"] else "docker is not installed"
    if d:
        limits.append(f"--docker unavailable ({d}); without it, disposable copies are NOT a security sandbox")
    if not py["tree_sitter_typescript"]:
        limits.append("JS/TS analysis uses regex rules (pip install tree-sitter tree-sitter-javascript tree-sitter-typescript for full AST checks)")
    if not py["playwright"]:
        limits.append("reality --url clicks no buttons (Playwright not installed); HTTP route checks still run")
    return {"paradox": VERSION, "python": sys.version.split()[0], "tools": tools, "python_packages": py, "limitations": limits}


def main(argv=None):
    p = argparse.ArgumentParser(prog="paradox", description="PARADOX: test the future before you build it (local-first).")
    p.add_argument("--version", action="version", version=f"paradox {VERSION}")
    sub = p.add_subparsers(dest="command", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--project", default=".", help="project root (default: .)")
    common.add_argument("--mode", default="eco", choices=["eco", "balanced", "deep"])
    common.add_argument("--budget", type=int, help="max estimated tokens of findings PARADOX returns (critical/high are never dropped)")
    common.add_argument("--execute", action="store_true", help="approve running project code inside disposable copies")
    common.add_argument("--cmd", help="test/smoke command used by execution capabilities")
    common.add_argument("--docker", nargs="?", const=DEFAULT_IMAGE, metavar="IMAGE",
                        help=f"run project code in a locked-down container (default image {DEFAULT_IMAGE}; must contain your test deps)")
    common.add_argument("--max-runtime", type=int, help="per-command timeout in seconds")
    common.add_argument("--fresh", action="store_true", help="ignore cached results")
    common.add_argument("--dry-run", action="store_true", help="show what would run, do nothing")
    common.add_argument("--no-ai", action="store_true", help="never emit questions for the host AI")
    common.add_argument("--json", action="store_true")
    common.add_argument("--quiet", action="store_true")
    common.add_argument("--verbose", action="store_true")
    for o in OPTS:
        common.add_argument(f"--{o}")
    for name in ("init", "doctor", "scan", "status", "full", "report", "benchmark"):
        sub.add_parser(name, parents=[common])
    for name, h in HELP.items():
        sp = sub.add_parser(name, parents=[common], help=h, description=h)
        if name == "memory":
            sp.add_argument("action", nargs="?", default="list")
    c = sub.add_parser("cache", parents=[common], help="cache clear")
    c.add_argument("action", choices=["clear"])
    a = sub.add_parser("ask", parents=[common], help="route a natural-language request to capabilities")
    a.add_argument("text")
    x = sub.add_parser("context", parents=[common], help="print only the source range of a symbol (surgical retrieval)")
    x.add_argument("symbol")
    args = p.parse_args(argv)

    if args.command == "doctor":
        d = doctor()
        print(json.dumps(d, indent=2))
        return 0
    try:
        ctx = Context(args.project, mode=args.mode, budget=args.budget, execute=args.execute, no_ai=args.no_ai, cmd=args.cmd, quiet=args.quiet, docker=args.docker)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if args.max_runtime:
        ctx.limits = dict(ctx.limits, timeout=args.max_runtime)
    if args.dry_run:
        print(f"dry-run: would run '{args.command}' on {ctx.root} (mode={args.mode}, execute={args.execute})")
        return 0
    cmd = args.command
    if cmd in ("init", "scan", "status"):
        s = ctx.index.refresh()
        if cmd == "status":
            s = {"index": s, "files": len(ctx.files()), "edges": len(ctx.graph.edges()), "tokens": stats(ctx),
                 "db_recovered_from_corruption": ctx.store.recovered}
        print(json.dumps(s, indent=2) if (args.json or cmd == "status") else f"indexed {s['total']} files ({s['reparsed']} parsed, {s['reused']} reused, "
              f"{s['removed']} removed) -> {ctx.dir}")
        return 0
    if cmd == "cache":
        print(f"cleared {ctx.store.cache_clear()} cached results")
        return 0
    if cmd == "ask":
        r = route(args.text)
        if args.no_ai:
            r["note"] = None
        print(json.dumps(r, indent=2))
        return 0
    if cmd == "context":
        ctx.index.refresh()
        locs = ctx.index.locate(args.symbol)
        if not locs:
            print(f"symbol '{args.symbol}' not found", file=sys.stderr)
            return 1
        for l in locs[:5]:
            lines = ctx.read(l["file"]).splitlines()[l["line"] - 1:l["end"]]
            print(f"# {l['file']}:{l['line']}-{l['end']}\n" + "\n".join(lines))
        return 0
    if cmd == "report":
        p_ = ctx.dir / "last_results.json"
        results = list(json.loads(p_.read_text(encoding="utf-8")).values()) if p_.exists() else []
        out = report.write(results, ctx.dir / "reports", stats(ctx))
        print(f"report: {out}\njson:   {out.with_suffix('.json')}")
        return 0
    if cmd == "benchmark":
        return benchmark(ctx, args)
    caps = FULL if cmd == "full" else [cmd]
    opts = {o: getattr(args, o) for o in OPTS if getattr(args, o) is not None}
    if cmd == "memory":
        opts["action"] = args.action
    worst = 0
    for c_ in caps:
        res = run_capability(ctx, c_, fresh=args.fresh, **({k: v for k, v in opts.items()} if cmd != "full" else {}))
        if args.no_ai and "questions_for_host_ai" in res["data"]:
            res["data"]["questions_for_host_ai"] = []
        save_last(ctx, res)
        emit(args, res)
        worst = max(worst, 1 if res["status"] == "failed" else 0)
    return worst


def benchmark(ctx, args):
    """Reproducible, honest local benchmark: context PARADOX returns vs. reading the whole project.
    Measures PARADOX's own output only; host-model tokens are Not Measured."""
    ctx.store.cache_clear()
    ctx.index.refresh()
    src = sum(len(ctx.read(f)) for f in ctx.files() if f.endswith((".py", ".js", ".ts", ".tsx", ".jsx")))
    rows = []
    for phase in ("cold", "warm"):
        t = time.time()
        out_tokens = 0
        for c_ in FULL:
            res = run_capability(ctx, c_)
            out_tokens += est_tokens(res["findings"]) + est_tokens(res["summary"])
        rows.append({"phase": phase, "seconds": round(time.time() - t, 3), "est_tokens_paradox_output": out_tokens,
                     "est_tokens_naive_read_all_source": src // 4,
                     "context_reduction_pct": round(100 * (1 - out_tokens / max(1, src // 4)), 1),
                     "index_reparsed": ctx.index.last["reparsed"]})
    res = {"benchmark": rows, "notes": ["Token values are chars/4 estimates.",
                                        "Quality is measured by the test suite (tests/), not by this benchmark.",
                                        "Host-model input/output/reasoning tokens: Not Measured."]}
    (ctx.dir / "benchmark.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
