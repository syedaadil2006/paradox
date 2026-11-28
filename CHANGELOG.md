# Changelog

## Unreleased
- RealityCheck runtime mode: `--url http://localhost:PORT --execute` checks GET routes over HTTP and, with Playwright, clicks every button in Chromium to verify it does something. Localhost only; risky buttons skipped; never cached.
- Installable from GitHub into Claude Code, Codex, Cursor and `~/.agents/skills`; skill runs from its folder with no pip install (`scripts/paradox.py`).
- `--docker [IMAGE]`: run `--execute` workloads in a locked-down container (no network, no capabilities, read-only root, limits), with a preflight that fails loudly.

## 0.1.0 — 2026-11-28
- First release: shared engine (incremental index, dependency graph, SQLite store, cache, budgeted compression, router, reports) and all 16 capabilities. 32 tests pass.
