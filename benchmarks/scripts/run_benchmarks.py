"""Reproducible PARADOX benchmark. Run from the repo root:  python benchmarks/scripts/run_benchmarks.py

Measures, per project: PARADOX's model-visible output vs. the raw source an agent would otherwise read
(both chars/4 ESTIMATES), cold vs warm wall time (median of N trials), cache hits, files re-parsed,
recall against planted ground truth, and medium+ findings on a clean project (false-positive proxy).
It does NOT measure host-model tokens: that needs an agent harness (see BENCHMARKS.md)."""
import json
import platform
import shutil
import statistics
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from paradox.engine.core import VERSION, Context, est_tokens, run_capability  # noqa: E402
from paradox.modules import FULL  # noqa: E402

TRIALS = 3
SRC_EXT = (".py", ".js", ".ts", ".jsx", ".tsx", ".json", ".md", ".txt", ".toml", ".example")


def copy(src):
    d = Path(tempfile.mkdtemp(prefix="pdx-bench-")) / src.name
    shutil.copytree(src, d, ignore=shutil.ignore_patterns(".paradox", "__pycache__", ".git", "examples"
                                                          if src == ROOT else "__none__"))
    return d


def naive_tokens(d):
    return sum(est_tokens(p.read_text(encoding="utf-8", errors="replace")) for p in d.rglob("*")
               if p.is_file() and p.suffix in SRC_EXT and ".paradox" not in p.parts)


def run_full(d, execute=False):
    ctx = Context(d, execute=execute)
    t = time.perf_counter()
    res = [run_capability(ctx, c) for c in FULL]
    return res, time.perf_counter() - t, ctx


def match(results, truth):
    found = [(f["capability"], f["file"], f["title"]) for r in results for f in r["findings"]]
    hit = [t for t in truth if any(c == t[0] and fl == t[1] and t[2] in ti for c, fl, ti in found)]
    return hit, [t for t in truth if t not in hit], len(found)


def bench_project(name, src, truth=None):
    cold, warm, out = [], [], {}
    for _ in range(TRIALS):
        d = copy(src)
        res, tc, _ = run_full(d)
        res2, tw, ctx = run_full(d)
        cold.append(tc)
        warm.append(tw)
        shutil.rmtree(d.parent, ignore_errors=True)
    row = {"project": name, "est_tokens_raw_source": None, "est_tokens_paradox_output": sum(
        est_tokens(r["findings"]) + est_tokens(r["summary"]) for r in res),
        "cold_s_median": round(statistics.median(cold), 3), "warm_s_median": round(statistics.median(warm), 3),
        "warm_cache_hits": sum(r["meta"]["cache"] == "hit" for r in res2), "capabilities": len(FULL),
        "warm_files_reparsed": res2[0]["meta"]["index"]["reparsed"], "files_indexed": res2[0]["meta"]["index"]["total"],
        "findings": sum(len(r["findings"]) for r in res),
        "medium_plus_findings": sum(f["severity"] in ("critical", "high", "medium") for r in res for f in r["findings"])}
    d = copy(src)
    row["est_tokens_raw_source"] = naive_tokens(d)
    row["context_reduction_pct"] = round(100 * (1 - row["est_tokens_paradox_output"] / row["est_tokens_raw_source"]), 1)
    if truth:
        hit, miss, n = match(res, truth["static"])
        row.update(recall_static=f"{len(hit)}/{len(truth['static'])}", missed_static=miss,
                   findings_outside_planted_list=n - len(hit))
        ex, _, _ = run_full(d, execute=True)
        ex.append(run_capability(Context(d, execute=True), "afterlife", feature="subscriptions"))
        hit2, miss2, _ = match(ex, truth["execute"])
        row.update(recall_execute=f"{len(hit2)}/{len(truth['execute'])}", missed_execute=miss2)
    shutil.rmtree(d.parent, ignore_errors=True)
    return row


def chart(rows, path):
    """Plain SVG bar chart (no dependencies). Values come straight from `rows`."""
    w, bh, gap, left = 760, 22, 34, 170
    mx = max(r["est_tokens_raw_source"] for r in rows)
    h = 70 + len(rows) * (2 * bh + gap)
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="13">',
         f'<rect width="{w}" height="{h}" rx="14" fill="#080D18"/>',
         '<text x="24" y="34" fill="#F8FAFC" font-size="16" font-weight="700">Model-visible context: raw source vs PARADOX output (est. tokens)</text>']
    y = 60
    for r in rows:
        a, b = r["est_tokens_raw_source"], r["est_tokens_paradox_output"]
        s.append(f'<text x="24" y="{y + bh + 4}" fill="#F8FAFC">{r["project"]}</text>')
        for v, col, lab in ((a, "#475569", "raw"), (b, "#22D3EE", "PARADOX")):
            bw = max(2, (w - left - 140) * v / mx)
            s.append(f'<rect x="{left}" y="{y}" width="{bw:.0f}" height="{bh}" rx="4" fill="{col}"/>')
            s.append(f'<text x="{left + bw + 8:.0f}" y="{y + 16}" fill="#94A3B8">{lab} {v:,}</text>')
            y += bh + 4
        y += gap - 8
    s.append(f'<text x="24" y="{h - 12}" fill="#94A3B8" font-size="11">chars/4 estimates · paradox {VERSION} · reproduce: python benchmarks/scripts/run_benchmarks.py</text></svg>')
    path.write_text("\n".join(s), encoding="utf-8")


def main():
    truth = json.loads((ROOT / "benchmarks/datasets/buggy_shop_truth.json").read_text())
    rows = [bench_project("demo: buggy_shop", ROOT / "examples/buggy_shop", truth),
            bench_project("clean_lib (FP check)", ROOT / "examples/clean_lib"),
            bench_project("paradox repo itself", ROOT)]
    out = {"paradox_version": VERSION, "python": platform.python_version(), "os": platform.platform(),
           "date": time.strftime("%Y-%m-%d"), "trials": TRIALS, "host_model_tokens": "Not Measured", "rows": rows}
    (ROOT / "benchmarks/raw-results").mkdir(parents=True, exist_ok=True)
    (ROOT / "benchmarks/raw-results/latest.json").write_text(json.dumps(out, indent=2))
    (ROOT / "assets/benchmarks").mkdir(parents=True, exist_ok=True)
    chart(rows, ROOT / "assets/benchmarks/context.svg")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
