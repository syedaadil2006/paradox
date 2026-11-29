# Changelog

## 0.3.0 (2026-11-29)
- **JS/TS via Tree-sitter (optional: `pip install tree-sitter tree-sitter-javascript tree-sitter-typescript`, or the `js` extra).** RealityCheck now uses real ASTs for `.js/.jsx/.ts/.tsx/.mjs/.cjs`: empty and log-only handlers, "success" messages with no real work, `throw new Error('Not implemented')` stubs, hardcoded `res.json({...})` responses and stat getters, empty `catch {}` and `.catch(() => {})`, and `test()`/`it()` without `expect`/`assert`. The index uses Tree-sitter symbols and imports. Without the packages, the regex rules still run and `doctor` says so.
- Dependency graph resolves ESM `./x.js` imports to `./x.ts`, and `tsconfig`/`jsconfig` path aliases (`@/…`).
- Demo gained a TypeScript module with 7 planted defects (now 32/32 static) and the clean library a TypeScript file (still 0 medium+ findings). On express, ky and taxonomy (369 JS/TS files): 1 medium finding.

## 0.2.1 (2026-11-28)
- **Fewer false positives on real projects:** medium+ findings on requests, Flask and httpie dropped from 423 to 42 after a hand review. Optional/`TYPE_CHECKING` imports, `src/` layouts, setup.cfg/extras/dependency-group manifests, abstract methods, docstring examples, idiomatic `except ImportError`, separate example apps and SQL-like English are now handled. Lower severity for growth predictions, library fallbacks and test-only imports. No planted defect was lost (25/25, 4/4).
- Parsing third-party code no longer prints `SyntaxWarning`s that broke `--json` output.
- `benchmarks/scripts/real_repos.py` reproduces the real-repo review; `benchmarks/scripts/agent_ab.sh` runs a with/without-PARADOX Claude Code comparison (not yet run).

## 0.2.0 (2026-11-28)
- **RealityCheck runtime mode:** `paradox reality --url http://localhost:PORT --execute` runs against your dev server. It sends a GET to every GET route without parameters and reports HTTP 500/404/501 as non-functional (verified). With Playwright installed it also clicks every button in Chromium, each on a fresh page, and reports buttons that trigger no request, DOM change, dialog or navigation. It only targets localhost, skips risky buttons (delete/pay/logout…), and never caches results.
- `doctor` reports when button checks are unavailable because Playwright isn't installed.
- CI installs Playwright + Chromium on Linux, so the browser tests run there.
- README: latest-release badge; the "How it works" Mermaid diagram now renders on GitHub.

## 0.1.0 (2026-11-28)
- First release: shared engine (incremental index, dependency graph, SQLite store, cache, budgeted compression, router, reports) and all 16 capabilities.
- `--docker [IMAGE]` isolation for `--execute` workloads, with a preflight that fails loudly.
- Installable from GitHub into Claude Code, Codex, Cursor and `~/.agents/skills`. The skill runs from its own folder with no pip install (`scripts/paradox.py`).
- A benchmark scored against planted defects, the launch kit and community templates.
