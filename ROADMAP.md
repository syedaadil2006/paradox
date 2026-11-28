# Roadmap

## Done (0.1)
- Shared engine: incremental index, dependency graph, SQLite cache/memory/baselines, budgeted output, router, reports
- All 16 capabilities, tested on the planted-defect demo plus false-positive checks on a clean project
- Docker isolation (`--docker`), suppression (`# paradox: ignore`, `.paradoxignore`), nested project roots
- An Agent Skills folder that runs without pip, and installers for Claude Code / Codex / Cursor / `~/.agents`
- CI on Windows, macOS and Linux (Python 3.11 + 3.13); a ground-truth benchmark

## Next (community priorities; 👍 the issues you care about)
1. **Host-token benchmark** with real agents (Claude Code / Codex / Cursor), with vs without PARADOX
2. ~~Codex loading and `npx skills add`~~ verified; still to do: verify loading inside Cursor
3. ~~RealityCheck runtime checks~~ done (HTTP routes + Playwright button clicks); next: form submission and API response checks
4. ~~Tree-sitter for JS/TS~~ done (optional extra); next: Go, Java and Rust adapters, and JS/TS for the other capabilities (assumptions, future, security AST checks)
5. A `paradox.yaml` config file, and per-limit flags (memory/CPU/disk)
6. Generated integration tests for collisions; symbol move tracking in restore
7. Framework packs (Django, FastAPI, Express, Next.js) for routes, auth and ORM
