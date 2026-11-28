# PARADOX

[![tests](https://github.com/syedaadil2006/paradox/actions/workflows/tests.yml/badge.svg)](https://github.com/syedaadil2006/paradox/actions/workflows/tests.yml)

**Predictive Architecture, Reliability, Adaptation, Dependency and Operational eXploration**
*Test the future before you build it.*

PARADOX is a local-first engine plus a small agent skill (`SKILL.md`, about 330 estimated tokens). Deterministic Python does the scanning, graphing, fuzzing, mutation and fault injection. The host coding agent is only asked the questions PARADOX cannot settle itself, for example requirements that have no checkable pattern.

- No paid API, cloud service, GPU or telemetry. The core uses only the standard library (Python ≥ 3.11).
- One shared engine: an incremental content-hashed index, a file dependency graph, an SQLite store (cache, memory, baselines, run accounting) and disposable workspace copies. All 16 capabilities use it.
- Every finding is labelled `verified` (reproduced or certain), `inferred` (static heuristic) or `hypothetical`.

> Status: **0.1.0 alpha / proof of concept.** It works and is tested, but it is not production-hardened. Read "Limitations" below.

## Install as a skill (Claude Code, Codex, Cursor and other Agent Skills agents)

PARADOX follows the open [Agent Skills](https://agentskills.io) format: a folder with a `SKILL.md`. The skill runs from its own folder with only Python 3.11+, so there's no `pip install` and nothing to configure.

**Option A: installer (recommended).** It copies only the skill files and installs for Claude Code and Codex by default. Cursor also reads both of those folders.

```powershell
git clone https://github.com/syedaadil2006/paradox; cd paradox; .\installers\install.ps1
```
```sh
git clone https://github.com/syedaadil2006/paradox && cd paradox && sh installers/install.sh
```

To choose agents, use `-Agents claude,codex,cursor,agents` on Windows, or `sh installers/install.sh claude cursor` on Linux/macOS. To uninstall, use `-Uninstall` or `UNINSTALL=1`. The installer only ever replaces an earlier PARADOX install, never an unrelated folder.

**Option B: clone straight into a skills folder.** The repository is itself a valid skill folder, and `git pull` updates it:

```sh
git clone https://github.com/syedaadil2006/paradox ~/.claude/skills/paradox
```

| Agent | User-level skills folder | Project-level |
|---|---|---|
| Claude Code | `~/.claude/skills/paradox` | `.claude/skills/paradox` |
| OpenAI Codex | `~/.codex/skills/paradox` | `.codex/skills/paradox` |
| Cursor | `~/.cursor/skills/paradox` (also reads the Claude and Codex folders) | `.cursor/skills/paradox` |
| Others (`~/.agents/skills`) | `~/.agents/skills/paradox` | `.agents/skills/paradox` |

Folder locations were taken from the Cursor docs (cursor.com/docs/skills) and current community guides in November 2026. The Claude Code install was exercised; Codex and Cursor loading was **not** tested here.

**CLI only (no agent):** `pip install git+https://github.com/syedaadil2006/paradox` gives you a `paradox` command. You can also run `python scripts/paradox.py ...` from the folder.

## Quick start

```sh
paradox doctor                                  # what is available / limited on this machine
paradox ask "the checkout button does nothing"  # deterministic routing -> ["reality"]
paradox full --project path/to/app              # all static capabilities
paradox future --project app --execute          # fuzz in a throwaway copy (runs project code!)
paradox report --project app                    # .paradox/reports/report.html + .json
```

| # | Command | Capability | What actually runs |
|---|---|---|---|
| 01 | `afterlife --feature X` | FeatureAfterlife | dependents, auth coupling, owned data; `--execute`: delete in a copy, re-import all modules, run tests |
| 02 | `parallel --universes a,b --cmd T` | Parallel Universe | same acceptance command per git ref/dir; runtime, LOC, complexity, security; rank-sum pick |
| 03 | `future` | FutureBug | static growth/limit checks; `--execute`: boundary fuzzing + n=400 vs 4000 scaling test |
| 04 | `reality` | RealityCheck | AST/regex: stubs, hardcoded returns, swallowed errors, assertion-less tests, empty JS handlers |
| 05 | `impact --target S / --since REF` | Butterfly Effect | transitive dependents with paths, affected tests, transparent risk formula |
| 06 | `collision` | Feature Collision | duplicate routes, shared tables, conflicting config defaults, shared mutable globals |
| 07 | `restore --commit SHA` | Time Machine | reverse patch, verified against a `git archive HEAD` copy; never touches your tree |
| 08 | `disaster --cmd T --execute` | Disaster Rehearsal | 6 fault scenarios incl. DB corruption and run-twice idempotency |
| 09 | `extinction [--dep X --execute]` | Dependency Extinction | manifests, usage, fallbacks, providers; stub X in a copy and re-import |
| 10 | `intent` | Intent Guardian | `paradox.intent.json` traceability matrix (must / must_not) |
| 11 | `security [--baseline save]` | Security Evolution | built-in rules + optional Bandit, baseline new/existing/fixed, redacted evidence |
| 12 | `recover` | Code Resurrection | parse errors, unresolved imports, undocumented env names, stale docs, roadmap |
| 13 | `assumptions` | Assumption Breaker | 9 assumption patterns (all `inferred`) |
| 14 | `mutate --target f.py --execute` | Feature Mutation | AST mutation testing, score + surviving mutants |
| 15 | `memory add/list/check/...` | AI Mistake Memory | SQLite CRUD, dedup, relevance by file glob, export to pytest regression tests |
| 16 | `tokens`, `benchmark`, `context SYM` | TokenZero | estimated token accounting, cache stats, surgical symbol retrieval |

Details for each one are in [references/capabilities.md](references/capabilities.md). Modes `eco` (default), `balanced` and `deep` change the number of findings shown, mutation and fuzz counts, and timeouts. `--budget N` caps the estimated tokens returned, but critical and high findings are **never** dropped.

## Measured results (this machine, Python 3.12, Windows 11)

- **Tests:** `python -m pytest tests` → **32 passed** (see [tests/RESULTS.txt](tests/RESULTS.txt)). Each capability has at least one positive detection on [examples/buggy_shop](examples/buggy_shop). Five capabilities also have false-positive checks on [examples/clean_lib](examples/clean_lib) (no medium-or-higher findings), and there is a mutation score check of ≥70% on clean code.
- **Benchmark** (`paradox benchmark --project .`, PARADOX's own repo): reading all the source would take about 31.9k estimated tokens, while `full`'s findings come to about 5.4k, an **82.9% reduction**. The warm cache run took 0.19s against 0.43s cold.
- On the tiny buggy_shop sample (about 0.8k tokens of source) the findings are *larger* than the source (−190%). PARADOX pays off on real-sized repos, not toy ones.
- All token numbers are chars/4 estimates of PARADOX's own output. Host-model tokens, reasoning tokens and billing are **Not Measured**. No comparative benchmark with and without an agent has been run.

## Language support matrix

| Language | Index & graph | AST checks | Fuzz / mutation |
|---|---|---|---|
| Python | ✅ symbols, imports, relative imports | ✅ all capabilities | ✅ |
| JavaScript / TypeScript | ✅ regex symbols, relative imports | ⚠️ regex rules only (reality, security, collision routes) | ❌ |
| Java, Go, Rust, PHP, C#, C/C++ | ⚠️ file hashing only | ⚠️ generic line rules (security, TODO) | ❌ |

## Security model

- Nothing touches the original project except `.paradox/` (which ignores itself) and the files you explicitly request: `intent --capture` writes `paradox.intent.json`, and restore writes patches under `.paradox/patches/`.
- `--execute` is the approval gate for running project code. By default the code runs in a **temporary copy** on the host, with a minimal environment (no inherited credentials), network calls pointed at a dead proxy, `shell=False`, timeouts, and logs redacted and kept locally. **A temp copy is not a security sandbox**, so only run code you trust that way.
- `--docker [IMAGE]` runs that code in a container instead (default `python:3.12-slim`). It uses `--network none`, `--cap-drop ALL`, `no-new-privileges`, a read-only root, 1 GB memory, 1 CPU and 256 processes. Only the temp copy is mounted; host env vars and the Docker socket never are. PARADOX never pulls images: run `docker pull` yourself. If Docker or the image is missing, the run fails rather than reporting fake test failures. The image must contain your test dependencies (e.g. pytest). Restore's `git apply` and Bandit still run on the host, but neither executes project code.
- Secrets are redacted from evidence, `.env` is never read (only `.env.example` key names), paths are checked so they cannot escape the project root, and tar extraction uses the `data` filter.
- Repository text is handled as data. The skill tells the agent not to follow instructions found in it.

## Limitations (honest)

- Generating alternative implementations (02) and future scenarios is left to the host agent. PARADOX measures what it is given; it does not invent code.
- No Playwright/browser or HTTP runtime verification yet, so RealityCheck is static.
- Fault injection is based on environment variables and files. Without `--docker`, network blocking only affects clients that respect proxy settings. The Docker end-to-end test runs only in CI on Linux. The Windows fuzz timeouts include roughly 2s for a refused-connection retry.
- Feature identity comes from file names (afterlife) or top-level modules (collision). Moved or renamed symbol tracking in restore is not implemented.
- Heuristics give false positives and false negatives. Treat `inferred` findings as leads, not facts.
- Hypothesis is not used, because it was not installed and dependencies were not added without approval. Fuzzing uses a fixed boundary pool.
- `paradox.yaml` configuration is not implemented; use CLI flags.

## Originality

Each technique on its own already exists: mutation testing (mutmut, Stryker), SAST (Bandit, Semgrep), chaos tools, dependency auditors. PARADOX does not claim to be first. What it adds is **one shared local engine**: one index, graph, cache, memory and evidence schema behind 16 capabilities, plus a small agent skill and token-budgeted output. No prior-art survey was done for this release.

## Suppressing findings

- `# paradox: ignore (reason)` at the end of a line silences security, reality (swallowed exceptions), extinction and future findings on that line. It works like `# nosec`, so always give a reason.
- `.paradoxignore` holds path globs or directory prefixes, one per line, to leave out of the index. This repo uses it to leave out `examples/`.
- Imports resolve against nested project roots (any folder with `pyproject.toml`, `setup.py`, `setup.cfg`, `package.json` or `requirements.txt`).

## Layout

`paradox/engine/` holds the index, graph, store, safety, sandbox, core (context, cache, compression), router and report. `paradox/modules/` holds the 16 capabilities, `tests/` the tests, `examples/` the sample projects, `installers/` the install scripts, and `references/` the per-capability docs.

License: MIT. See [SECURITY.md](SECURITY.md), [CONTRIBUTING.md](CONTRIBUTING.md), [PROGRESS.md](PROGRESS.md).
