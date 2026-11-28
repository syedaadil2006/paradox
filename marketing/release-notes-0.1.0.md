First public alpha of PARADOX: an agent skill for Claude Code, Cursor, Codex and other Agent Skills–compatible AI agents.

**Highlights**
- 16 local, evidence-producing capabilities behind one skill, led by RealityCheck (fake/stub functionality), FeatureAfterlife (removal rehearsal) and TokenZero (incremental index, cache, compact output).
- Runs from the skill folder with Python 3.11+. No pip install, no API key, no telemetry.
- Optional `--docker` isolation for anything that executes your code.

**Measured** (see BENCHMARKS.md): −94.3% estimated model-visible context on a 41k-token repo; 25/25 planted defects found statically and 4/4 with `--execute`; 0 findings of medium severity or higher on a clean library. Host-model token savings have **not** been measured yet.

**Known limits:** static-only RealityCheck, regex-level JS/TS, loading verified in Claude Code and the Codex CLI but not yet inside Cursor.

Install: `git clone https://github.com/syedaadil2006/paradox && cd paradox && sh installers/install.sh` (Windows: `.\installers\install.ps1`).
