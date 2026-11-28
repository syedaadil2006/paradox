# Launch-readiness report (2026-11-28)

Every claim below was checked in this repository on the date shown. ✅ = verified, ⚠️ = partly verified or a known limit, ❌ = not done.

## Functionality
| Check | Status | Evidence |
|---|---|---|
| 16 capabilities implemented (no placeholders) | ✅ | `paradox/modules/*.py`. Each one has a test in `tests/test_paradox.py` |
| Automated tests | ✅ | 37 tests; CI green on Windows, macOS and Linux × Python 3.11/3.13; the Docker e2e test runs on Linux CI |
| Detection on the planted demo | ✅ | 32/32 static (Python + TS), 4/4 `--execute` (BENCHMARKS.md) |
| False positives on clean code | ✅ | 0 findings of medium severity or higher on `examples/clean_lib` |
| TokenZero reduces model-visible context | ⚠️ | −95.5% (estimated) on a 61k-token repo; **larger** than the source on tiny projects; host tokens not measured |
| Reports contain only real results | ✅ | `engine/report.py` renders stored results, shows "Not Executed" for capabilities that didn't run, and computes no aggregate score |
| Hardcoded or dummy results in PARADOX itself | ✅ none | RealityCheck self-scan: 0 findings (`paradox full --project .`) |
| Security self-scan | ✅ | 0 security findings; rule definitions are suppressed with documented reasons |

## Installation and integrations
| Check | Status | Evidence |
|---|---|---|
| Fresh clone → first analysis | ✅ | 3.2 s measured (`git clone --depth 1` + `full` on the demo) |
| Installers (sh, ps1), overwrite guard, uninstall | ✅ | tested with a fake HOME and on the author's machine |
| Claude Code | ✅ | installed; shown in Claude Code's skill list |
| Codex loading | ✅ | Codex CLI 0.172.0 found and used the skill (`codex exec`, 12,967 tokens for the task) |
| Cursor loading | ⚠️ | not yet run inside Cursor |
| `npx skills add syedaadil2006/paradox` | ✅ | skills CLI 1.9.1: found the skill, installed for Claude Code/Codex/Cursor (project scope), and the skill ran from both install paths |
| `pip install git+…` | ⚠️ | the editable install works; the non-editable install from git was not run |

## Gaps that matter for a launch (be upfront about them)
1. There is no host-model token benchmark yet. Ask early users to submit one (issue template is ready).
2. RealityCheck runtime mode covers GET routes and button clicks only (no form or API-response checks yet).
3. JS/TS get full AST depth for RealityCheck and the dependency graph only (with the optional Tree-sitter packages); the other capabilities are still Python-first.
4. The project is 0.1 alpha, maintained by a single author.

## Requires your action (not done automatically)
- [ ] Repo description, topics, homepage and social preview: commands are in `marketing/github-settings.md`
- [ ] Create the v0.1.0 GitHub release (draft notes in `marketing/github-settings.md`)
- [ ] Enable Discussions (optional)
- [ ] Any posting or list submission (drafts are in `marketing/`)

**Verdict:** ready for a **soft launch / early-adopter release** framed honestly as 0.1 alpha. Not yet ready for "production-ready" or "saves X% of your agent's tokens" claims. Wait until the host-token benchmark exists.
