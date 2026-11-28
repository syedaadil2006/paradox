# Progress checkpoint (read this instead of re-exploring)

Done (M1–M4, plus part of M5): engine, 16 capabilities, CLI, SKILL.md, installers, samples, 32 passing tests, local benchmark.

Next, in priority order:
1. ~~Docker isolation~~ done: `--docker [IMAGE]`. Possible follow-up: per-project image build from requirements.
2. Playwright/HTTP runtime checks for RealityCheck (mark endpoints "verified functional").
3. Tree-sitter adapters for JS/TS so they get full AST parity with Python.
4. `paradox.yaml` config file, and per-limit flags (memory, CPU, disk).
5. Generated integration tests for collisions; symbol move tracking in restore.
6. Comparative agent benchmark (same task with and without PARADOX, using host-reported tokens).
7. Verify Cursor/Codex skill paths against current docs and add installer presets.
