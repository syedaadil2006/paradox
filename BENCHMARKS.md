# PARADOX benchmarks

Reproduce: `python benchmarks/scripts/run_benchmarks.py`. That writes [benchmarks/raw-results/latest.json](benchmarks/raw-results/latest.json) and [assets/benchmarks/context.svg](assets/benchmarks/context.svg).

**Environment of the published run:** PARADOX 0.1.0, Python 3.12.10, Windows 11 (10.0.26200), 3 trials, median wall time, run on 2026-11-28.

## What is measured

| Metric | How |
|---|---|
| Raw source tokens | Every `.py .js .ts .jsx .tsx .json .md .txt .toml .example` file, chars ÷ 4. This is what an agent would ingest if it read the project. |
| PARADOX output tokens | Findings + summaries of the 8 static capabilities (`paradox full`), chars ÷ 4 |
| Cold / warm time | Fresh `.paradox/` vs a second run in the same copy |
| Cache / re-parse | Cache hits and files re-parsed on the warm run |
| Recall | Findings matched against the planted defects in [benchmarks/datasets/buggy_shop_truth.json](benchmarks/datasets/buggy_shop_truth.json) (capability + file + title must match) |
| False-positive proxy | Findings of medium severity or higher on `examples/clean_lib`, a correct library with good tests |

## Results

| Project | Files | Raw | PARADOX | Change | Cold | Warm | Warm cache hits | Warm re-parsed | Detection |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| PARADOX repo | 43 | 41,170 | 2,352 | −94.3% | 3.49 s | 1.60 s | 6/8 | 0 | n/a |
| buggy_shop demo | 14 | 987 | 2,342 | +137.3% | 0.12 s | 0.08 s | 6/8 | 0 | 25/25 static, 4/4 `--execute` |
| clean_lib | 4 | 221 | 252 | +14.0% | 0.43 s | 0.38 s | 6/8 | 0 | 0 medium+ findings |

Notes:
- Security and Intent are **never cached** by design, which is why warm runs show 6/8 hits.
- On buggy_shop, 3 findings fall outside the planted list. Example: `checkout()` also lacks an idempotency key, which is a true issue that wasn't planted.
- **Known miss, excluded from the truth set:** the CSV-export requirement in Intent Guardian counts as "evidence found" because the text `Export CSV` appears on a button. RealityCheck flags that same button as an empty handler. Pattern-based intent checks can be fooled by UI text, so cross-check them with RealityCheck.

## What is NOT measured (yet)

- **Host-model tokens, requests and task success with vs without PARADOX.** That needs an agent harness: run the same task with the same model and acceptance criteria, then read host-reported usage. A results template is at [benchmarks/reports/agent-comparison-template.md](benchmarks/reports/agent-comparison-template.md). Contributions are welcome via the *Benchmark submission* issue form.
- Large real-world repositories, and languages other than Python/JS.
- Precision on code written by other people. The demo's defects were planted by the author, so recall there is an upper bound, not a field result.

**Takeaway:** PARADOX shrinks model-visible context dramatically on real-sized code (−94% here). On toy projects it doesn't, and the detection numbers come from a small demo.
