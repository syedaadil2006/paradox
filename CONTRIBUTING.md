# Contributing to PARADOX

Thanks for helping! You don't need to understand the whole engine to contribute.

## Setup (about 1 minute)
```sh
git clone https://github.com/syedaadil2006/paradox && cd paradox
python -m pip install -e ".[dev]"   # pytest + optional tree-sitter JS/TS parsers
python -m pytest tests -q
```
There are no other dependencies: the core is standard-library Python 3.11+.

## Where things live
- `paradox/modules/<capability>.py`: one file per capability. Each exposes `run(ctx, **opts)` and returns `result(...)` containing `finding(...)` items.
- `paradox/engine/`: the shared index, graph, store, sandbox, safety and cache code. Change it with care.
- `examples/buggy_shop` has planted defects. `examples/clean_lib` must stay free of findings.

## Easiest contributions
1. **A new detection rule.** For example, add a regex to `LINE_RULES` in `security.py`, or an AST check in `reality.py` / `assumptions.py`. Plant a matching case in `examples/buggy_shop`, add a truth entry to `benchmarks/datasets/buggy_shop_truth.json`, and check that `clean_lib` still produces no findings.
2. **A language adapter.** Extend the parsing in `engine/index.py` (symbols and imports) to cover a new language.
3. **An agent integration.** Verify the install path for another agent, then add it to the installers and the README table.
4. **A benchmark.** Run `benchmarks/scripts/run_benchmarks.py` on a public repo, or do an agent comparison using the template, and submit it via the *Benchmark submission* issue form.

## Rules
- Label findings honestly: `verified` only when reproduced or certain, otherwise `inferred`.
- No new runtime dependencies in the core. Optional tools must degrade gracefully when missing.
- `python -m pytest tests` must pass. Include a positive test and a false-positive check.
