<p align="center">
  <img src="assets/banners/banner.png" alt="PARADOX: More intelligence. Fewer tokens. Agent skill for Claude Code, Cursor and Codex." width="100%">
</p>

<p align="center">
  <b>An agent skill for Claude Code, Cursor, Codex and any Agent Skills–compatible AI.</b><br>
  It finds fake features, maps change impact and rehearses deleting a feature, and does all of it locally.<br>
  Your agent reads compact evidence instead of your whole repository.
</p>

<p align="center">
  <a href="https://github.com/syedaadil2006/paradox/actions/workflows/tests.yml"><img alt="tests" src="https://github.com/syedaadil2006/paradox/actions/workflows/tests.yml/badge.svg"></a>
  <a href="https://github.com/syedaadil2006/paradox/releases/latest"><img alt="latest release" src="https://img.shields.io/github/v/release/syedaadil2006/paradox?include_prereleases"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/github/license/syedaadil2006/paradox"></a>
  <a href="https://github.com/syedaadil2006/paradox/stargazers"><img alt="GitHub stars" src="https://img.shields.io/github/stars/syedaadil2006/paradox?style=flat"></a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-22D3EE">
  <img alt="Agent Skills" src="https://img.shields.io/badge/Agent%20Skills-Claude%20Code%20%7C%20Cursor%20%7C%20Codex-8B5CF6">
</p>

<p align="center"><i>Investigate the past. Verify the present. Test the future.</i></p>

---

## See it work

<p align="center"><img src="assets/gifs/demo.gif" alt="PARADOX finding fake functionality, rehearsing a feature removal and serving a cached re-run on the demo project" width="860"></p>

<sub>Rendered from real captured output by [`assets/gifs/make_demo.py`](assets/gifs/make_demo.py). Re-run it to reproduce.</sub>

## Install (about 60 seconds)

PARADOX is a standard [Agent Skills](https://agentskills.io) folder (`SKILL.md` + scripts). It runs from its own folder with **Python 3.11+ only**: no pip, no API key, no cloud.

**One command** (needs Node.js; uses the [skills.sh](https://skills.sh) CLI):

```sh
npx skills add syedaadil2006/paradox -a claude-code codex cursor
```

Add `-g` to install for your user instead of the current project. Tested with skills CLI 1.9.1 on 2026-11-28: it installs to `.agents/skills/paradox` (read by Codex and Cursor), links it into `.claude/skills` for Claude Code, and the skill ran from both paths.

**No Node.js?** Use the bundled installer:

```sh
# macOS / Linux: installs for Claude Code + Codex (Cursor reads both folders)
git clone https://github.com/syedaadil2006/paradox && cd paradox && sh installers/install.sh
```
```powershell
# Windows PowerShell
git clone https://github.com/syedaadil2006/paradox; cd paradox; .\installers\install.ps1
```

Then ask your agent something like *"use paradox to check this project for fake functionality"*. Or try it without an agent:

```sh
python scripts/paradox.py full --project examples/buggy_shop
```

A fresh `git clone` plus the first full analysis of the demo took **3.2 s** on the author's Windows 11 machine. Other install options are under [Platform compatibility](#platform-compatibility).

## Why PARADOX?

AI coding agents are fast, but they leave gaps that cost tokens and trust:

| Problem | What PARADOX does |
|---|---|
| Agents re-read the same files every session and burn context | **TokenZero**: a local incremental index, cache and compact findings, so the agent reads evidence instead of source |
| AI-generated apps *look* finished but aren't | **RealityCheck** flags stub handlers, hardcoded "stats", swallowed errors, empty buttons and tests that assert nothing |
| Nobody knows what breaks when a feature is removed | **FeatureAfterlife** deletes it in a throwaway copy and re-imports everything |
| Small edits cause distant regressions | **Butterfly Effect** traces transitive dependents and affected tests |
| The same AI mistake keeps coming back | **Mistake Memory** stores verified mistakes and exports them as regression tests |
| Fragile dependencies and hidden assumptions | **Dependency Extinction** and **Assumption Breaker** |

Deterministic code does the work. The model only gets questions code can't settle, for example requirements that have no checkable pattern.

## Benchmarks (measured, reproducible)

<p align="center"><img src="assets/benchmarks/context.svg" alt="Bar chart: raw source vs PARADOX output in estimated tokens" width="760"></p>

| Project | Raw source | PARADOX output | Context change | Cold / warm run | Detection |
|---|---:|---:|---:|---:|---|
| PARADOX repo (71 files) | ~61,790 tok | ~2,794 tok | **−95.5%** | 0.722 s / 0.309 s | n/a |
| Demo `buggy_shop`, Python + TS (16 files) | ~1,214 tok | ~2,769 tok | **+128%** (bigger) | 0.144 s / 0.088 s | **32/32** planted defects (static), **4/4** (with `--execute`) |
| Clean library, Python + TS (FP check) | ~454 tok | ~254 tok | −44.1% | 0.101 s / 0.063 s | **0** medium-or-higher findings |

**Real repos:** on requests, Flask and httpie, medium-or-higher findings went from 423 to 42 after a false-positive review ([details](BENCHMARKS.md#false-positives-on-popular-real-repos)).

Token figures are **estimates** (chars ÷ 4) of what a model would see. Host-model token usage has **not** been measured yet; that needs an agent harness and is on the roadmap. For tiny projects PARADOX's report is larger than the source, so the savings only show up on real-sized codebases. Method, raw JSON and limitations: **[BENCHMARKS.md](BENCHMARKS.md)**.

## Flagship features

### ⚡ TokenZero: less context, same evidence
- **Incremental index:** each file is content-hashed and only changed files are re-parsed. The warm run above re-parsed 0 of 43 files.
- **Cache:** results are cached by project hash + PARADOX version + options. Security results are never cached.
- **Compact findings:** output is trimmed by severity to a `--budget`, and critical/high findings are never dropped.
- **Surgical retrieval:** `paradox context <symbol>` returns just that function, not the whole file.
- **Local routing:** `paradox ask "..."` picks capabilities with regex rules, without asking the model.

### 🔍 RealityCheck: is it real, or does it just look real?
From the demo's AI-generated shop:
```text
HIGH veri Returns a hardcoded value      @ shop/auth.py:16          # verify_token() always returns True
HIGH veri Empty UI event handler         @ static/dashboard.js:6    # "Export CSV" button does nothing
MEDI veri Exception silently swallowed   @ shop/app.py:24           # checkout hides payment failures
MEDI veri Test validates nothing         @ tests/test_reports.py:8
```
Nothing is ever labelled "verified functional" without runtime evidence. To get that evidence, point it at your running dev server: `paradox reality --url http://localhost:3000 --execute`. It calls every GET route without parameters and, if [Playwright](https://playwright.dev/python/) is installed, clicks each button in Chromium to see whether anything happens. It only targets localhost and skips delete/pay/logout buttons.

### 🪦 FeatureAfterlife: test the deletion before you ship the feature
```text
$ paradox afterlife --feature subscriptions --execute
[afterlife] VERIFIED  Removability 20/100: 1 feature files, 2 dependents, 1 owned tables.
  HIGH veri Module fails to import after removal  @ shop/app.py
  HIGH veri Module fails to import after removal  @ shop/auth.py
  HIGH infe Removing 'subscriptions' changes access control: ['is_premium']  @ shop/auth.py
```
The deletion happens only in a disposable copy (or a Docker container with `--docker`). Your project is never modified.

## All 16 capabilities

Status legend: ✅ works and is tested on the demo; ⚙️ needs `--execute` (runs your code in a copy); 🤖 you or your agent supply part of the input. Everything is **0.3 alpha**.

| # | Capability | Command | Status | What it really does |
|---|---|---|---|---|
| 01 | FeatureAfterlife | `afterlife --feature X` | ✅ ⚙️ | dependents, auth coupling, shared data; removal rehearsal |
| 02 | Parallel Universe | `parallel --universes a,b --cmd T` | ✅ ⚙️ 🤖 | runs the same acceptance test on 2–4 implementations your agent writes |
| 03 | FutureBug Predictor | `future` | ✅ ⚙️ | growth/limit heuristics; boundary fuzzing + scaling test |
| 04 | **RealityCheck** | `reality [--url …]` | ✅ ⚙️ | stubs, hardcoded returns, empty handlers, assertion-less tests |
| 05 | Butterfly Effect | `impact --target S` | ✅ | transitive dependents, affected tests, transparent risk formula |
| 06 | Feature Collision | `collision` | ✅ | duplicate routes, shared tables, conflicting config defaults |
| 07 | Software Time Machine | `restore --commit SHA` | ✅ | reverse patch verified on a copy of HEAD; never touches your tree |
| 08 | Disaster Rehearsal | `disaster --cmd T` | ✅ ⚙️ | 6 fault scenarios incl. DB corruption and run-twice idempotency |
| 09 | Dependency Extinction | `extinction --dep X` | ✅ ⚙️ | stubs a dependency and re-imports every module |
| 10 | Intent Guardian | `intent` | ✅ 🤖 | requirement traceability from `paradox.intent.json` |
| 11 | Security Evolution | `security` | ✅ | built-in rules (+ Bandit if installed), baseline diff, redacted evidence |
| 12 | Code Resurrection | `recover` | ✅ | parse errors, missing deps/env, stale docs, recovery roadmap |
| 13 | Assumption Breaker | `assumptions` | ✅ | 9 hidden-assumption patterns (reported as `inferred`) |
| 14 | Feature Mutation | `mutate --target f.py` | ✅ ⚙️ | AST mutation testing, surviving mutants |
| 15 | AI Mistake Memory | `memory add/check/export-tests` | ✅ | SQLite memory, dedupe, export to pytest regression tests |
| 16 | **TokenZero** | `tokens`, `context`, `benchmark` | ✅ | index, cache, compression, accounting |

Language depth: **Python** gets full AST analysis. **JS/TS** get full AST analysis (stub and not-implemented functions, empty and log-only handlers, fake success messages, hardcoded API responses, swallowed `catch`/`.catch`, assertion-less tests, ESM and `tsconfig`-alias import graphs) when the optional Tree-sitter packages are installed (`pip install tree-sitter tree-sitter-javascript tree-sitter-typescript`); otherwise regex rules. Other languages get hashing and generic rules only.

## How it works

```mermaid
flowchart LR
  A[Developer request] --> B[SKILL.md<br/>~330 tokens]
  B --> C[TokenZero router<br/>regex, no model]
  C --> D[Incremental index<br/>+ cache lookup]
  D --> E[Local analysis<br/>AST · graph · rules]
  E --> F{needs execution?}
  F -->|"yes (with --execute)"| G[Disposable copy<br/>or Docker sandbox]
  F -->|no| H
  G --> H[Evidence: verified / inferred]
  H --> I[Budgeted compact report]
  I --> J[Agent reasons only on<br/>unresolved questions]
```

All 16 capabilities share one engine: an index, a dependency graph, a SQLite store (cache, memory, baselines) and the sandbox. For example, the graph that Butterfly Effect builds is the same one FeatureAfterlife and Dependency Extinction use.

## Platform compatibility

| Agent | Install location | Tested here |
|---|---|---|
| Claude Code | `~/.claude/skills/paradox` (installer default) | ✅ installed; listed as an available skill |
| OpenAI Codex | `~/.codex/skills/paradox` (installer default) | ✅ Codex CLI 0.172.0 discovered the skill unprompted and ran `scripts/paradox.py reality` (2026-11-28) |
| Cursor | reads `~/.claude/skills` and `~/.codex/skills`, or `.cursor/skills/paradox` ([docs](https://cursor.com/docs/skills)) | not run inside Cursor |
| Other Agent Skills agents | `~/.agents/skills/paradox` (`install.sh agents`) | not tested |
| Standalone CLI | `python scripts/paradox.py …`, or `pip install git+https://github.com/syedaadil2006/paradox` → `paradox` | ✅ CI on Windows, macOS, Linux |

Installer options: `-Agents claude,codex,cursor,agents` / `sh installers/install.sh claude cursor`. Uninstall with `-Uninstall` / `UNINSTALL=1`. The installer refuses to overwrite any folder that isn't a previous PARADOX install. You can also simply `git clone` the repo **into** a skills folder; the repository root is a valid skill.

`npx skills add syedaadil2006/paradox -a <agents>` is tested; see [Install](#install-about-60-seconds). Pass agents space-separated, e.g. `-a claude-code codex cursor`.

## Usage examples

```sh
paradox ask "the save button doesn't work"          # -> reality
paradox reality --project .                          # fake / stub functionality
paradox impact --project . --target is_premium       # what does changing this touch?
paradox afterlife --project . --feature billing --execute --docker   # rehearse deletion in a container
paradox security --project . --baseline save         # later runs show new vs fixed issues
paradox memory add --description "AI forgot auth on admin routes" --pattern "def delete_" --status verified
paradox report --project .                           # .paradox/reports/report.html
```
(`paradox` = `python <skill folder>/scripts/paradox.py` if you didn't pip-install.)

## Security and privacy

- **Local only.** No telemetry, no network calls by PARADOX, no cloud service.
- **Read-only by default.** It writes only to `.paradox/` (which ignores itself in git). It never applies patches, deletes features or changes dependencies for you.
- **Explicit execution.** Your code runs only with `--execute`, in a temporary copy. With `--docker` it runs in a container with no network, no capabilities, a read-only root and resource limits. A temp copy without Docker is *not* a security sandbox.
- **Secrets.** Evidence and logs are redacted, `.env` is never read, and paths can't escape the project.
- **Prompt injection.** Repository text is treated as data, and the skill tells the agent so.

Report vulnerabilities privately: [SECURITY.md](SECURITY.md).

## How it compares (honestly)

| Tool category | Examples | Overlap with PARADOX | Difference |
|---|---|---|---|
| Static security scanners | Bandit, Semgrep | security rules | PARADOX's rules are fewer and simpler. It uses Bandit when present, and adds baseline diffs plus the other 15 capabilities. |
| Mutation testing | mutmut, Stryker | `mutate` | Those are more mature. PARADOX's mutation is basic AST mutation, sharing PARADOX's engine and output format. |
| Chaos / fault injection | Toxiproxy, Chaos Mesh | `disaster` | Those inject real infrastructure faults. PARADOX's are env/file-level, aimed at local rehearsal. |
| Prompt-based agent skills | many skill libraries | agent workflows | Those are mostly instructions. PARADOX ships an executable local engine and returns evidence. |

PARADOX doesn't replace these tools. What it adds is **one local engine and one skill**, giving coding agents 16 evidence-producing checks with a small context footprint. It does not claim to be the first or the best at any single technique.

## Roadmap

✅ Done: the 16 capabilities, the shared engine, Docker isolation, multi-agent installers, CI on 3 OSes, a ground-truth benchmark.
Next ([ROADMAP.md](ROADMAP.md)): host-token benchmarks with real agents, form/API checks for RealityCheck runtime mode, Tree-sitter for JS/TS, `paradox.yaml` config, more language adapters.

## Community

- 🐛 [Report a bug](https://github.com/syedaadil2006/paradox/issues/new?template=bug_report.yml) · 💡 [Request a feature](https://github.com/syedaadil2006/paradox/issues/new?template=feature_request.yml) · 📊 [Submit a benchmark](https://github.com/syedaadil2006/paradox/issues/new?template=benchmark.yml)
- 🧩 Good first contributions: new detection rules, language adapters and agent integrations. See [CONTRIBUTING.md](CONTRIBUTING.md).
- 🔒 Security issues: [SECURITY.md](SECURITY.md) · 🤝 [Code of Conduct](CODE_OF_CONDUCT.md) · ❓ [Support](SUPPORT.md)

If PARADOX saves you time or tokens, a ⭐ helps other developers find it. Thank you!

<sub>MIT licensed · <code># paradox: ignore (reason)</code> silences a line · <code>.paradoxignore</code> excludes paths · status: 0.3 alpha, see <a href="marketing/launch-readiness.md">launch readiness</a></sub>
