**Far fewer false alarms on real projects.**

PARADOX was run on three well-known Python projects (requests, Flask, httpie), and every finding of medium severity or higher was reviewed by hand. The rules behind the false positives were fixed:

| Repo | Medium+ before | Medium+ after |
|---|---:|---:|
| psf/requests | 57 | 10 |
| pallets/flask | 206 | 9 |
| httpie/cli | 160 | 23 |
| **Total** | **423** | **42** |

**What changed:**
- Optional imports (`try/except ImportError`, `if TYPE_CHECKING:`) and `src/` layouts are no longer reported as missing dependencies. Each missing package now gets one finding instead of one per file. Dependencies in `setup.cfg`, optional extras and dependency groups are recognised.
- Abstract `NotImplementedError` methods, `except ImportError: pass` and similar idioms, and tests that assert through helper functions are no longer flagged as fake.
- Examples inside docstrings no longer trigger security findings. Separate example apps sharing a route path no longer count as a collision. English like "update the …" or "Select a …" is no longer treated as SQL.
- Growth predictions, library-fallback notes and test-only imports are now low severity.
- Fixed: parsing third-party code printed `SyntaxWarning`s that could corrupt `--json` output.

Detection on the planted demo is unchanged (25/25 static, 4/4 with `--execute`).

Reproduce it: `python benchmarks/scripts/real_repos.py . <folder-with-clones>`. Raw data: `benchmarks/raw-results/real-repos.json`.

Upgrade: `npx skills add syedaadil2006/paradox -a claude-code codex cursor`, `git pull` in your skill folder, or re-run the installer.
