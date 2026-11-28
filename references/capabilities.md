# PARADOX capability reference

Load only the section you need. Every command takes `--docker [IMAGE]` (containerized execution), `--project`, `--mode eco|balanced|deep`, `--budget N`, `--json`, `--fresh`, `--execute`, `--cmd`.

## 01 afterlife: FeatureAfterlife
`paradox afterlife --feature subscriptions [--execute] [--cmd "python -m pytest -q"]`
Feature = source files whose name contains the feature. Reports dependents (with import paths), access-control symbols other code relies on, owned tables used elsewhere, and FK references. `--execute` deletes the feature in a throwaway copy, re-imports every module, and runs `--cmd`. Removability score: `max(0, 100 - 15*dependents - 10*tables - 10*high)`.

## 02 parallel: Parallel Universe Engine
`paradox parallel --universes refA,refB|dirA,dirB --cmd "<acceptance>" --priority speed|simplicity|security --execute`
**You (the host agent) write the 2 to 4 alternatives** on branches or in directories. PARADOX materializes each one (`git archive` or a copy), runs the same command, and compares pass/fail, runtime, LOC, complexity, security findings and external imports. Memory is reported as Not Measured. It never merges anything.

## 03 future: FutureBug Predictor
`paradox future [--execute]`. Static checks flag nested loops, recursion, unbounded SELECTs, 32-bit limits, `%y` and float money (status `inferred`). `--execute` fuzzes public functions that take 1 to 3 parameters with boundary values (0, ±2^63, NaN, "", Unicode, 100k strings, None, []), with a 2s per-call limit. It also runs a scaling test (n=400 vs n=4000). Reproduced issues are `verified` and come with a `repro` command.

## 04 reality: RealityCheck
`paradox reality`. Finds stub bodies (pass, `...`, NotImplementedError), hardcoded returns from routes and critical/stat functions, swallowed exceptions, TODO/FIXME, tests with no assertion, and empty JS handlers and catches. Test directories are excluded, because mocks there are intentional. **JS/TS:** with `pip install tree-sitter tree-sitter-javascript tree-sitter-typescript` the JS/TS rules use real ASTs: empty or log-only handlers, success messages that do no work, not-implemented stubs, hardcoded `res.json` responses, empty `catch`/`.catch`, and `test()`/`it()` without `expect`. Without those packages, regex rules are used instead. Statuses: non-functional, mock implementation, partially functional, not verified. Nothing is labelled "verified functional" without runtime evidence.
**Runtime mode:** `paradox reality --url http://localhost:PORT --execute`, run against your running dev server (localhost only). It sends a GET to every GET route without parameters (500/404/501 → non-functional, verified). With Playwright installed (`pip install playwright && python -m playwright install chromium`) it also loads the page in Chromium and clicks each button on a fresh page. If a click causes no request, DOM change, dialog or navigation, the button is reported as non-functional. Buttons labelled delete/pay/logout and similar are skipped. Runtime results are never cached.

## 05 impact: Butterfly Effect
`paradox impact --target <file|symbol> | --since <git-ref> [--execute]`. Reports direct and transitive dependents with paths, affected tests, and API/schema/config touch. Risk: `min(100, 10*direct + 3*indirect + 15*api + 15*schema + 5*config)`. `--execute` runs the affected tests in a copy.

## 06 collision: Feature Collision
`paradox collision`. Catches duplicate route registrations (verified), tables written by several features, env keys with conflicting defaults, and module globals that other modules mutate. Output: feature pairs ranked by shared resources (risk-based pairwise).

## 07 restore: Software Time Machine
`paradox restore --commit <sha> [--execute --cmd ...]`. Writes `.paradox/patches/revert-<sha>.patch` and checks that it applies to a `git archive HEAD` copy. Lists later commits that touched the same files, flags migration files, and optionally runs tests. It never touches your working tree or history. To apply: `git apply <patch>`, after review.

## 08 disaster: Disaster Rehearsal
`paradox disaster --cmd "<smoke/test>" --execute`. Scenarios: baseline, network_down, dns_failure, db_unavailable (bogus DATABASE_URL/REDIS_URL), db_corruption (overwrites *.db in the copy), missing_data_files, restart_twice (run twice in the same copy). Network faults only affect proxy-respecting clients.

## 09 extinction: Dependency Extinction
`paradox extinction [--execute --dep <module>]`. Reads requirements*.txt, pyproject and package.json, and maps usage, fallbacks (`except ImportError`) and known external services. `--execute --dep X` shadows X with an ImportError stub in a copy and re-imports all modules, so features that become unusable are `verified`.

## 10 intent: Intent Guardian
`paradox.intent.json`: `{"requirements":[{"id","text","type":"must|must_not","pattern":"<regex>"}], "allowed_dependencies":[...]}`. Use `paradox intent --capture "text"` to add a requirement. Requirements without a pattern come back as `questions_for_host_ai`: resolve those semantically, then add a pattern. Changes to the requirements are tracked between runs.

## 11 security: Security Evolution
`paradox security [--baseline save]`. Covers about 15 line rules (eval, shell=True, pickle, yaml.load, verify=False, weak hashes, hardcoded credentials and tokens, XSS sinks, wildcard CORS), plus AST checks for SQL string-building and sensitive routes with no auth check. Uses Bandit if it is installed. Findings are tagged new/existing against the saved baseline, and fixed IDs are listed. Evidence is redacted. Results are never cached.

## 12 recover: Code Resurrection
`paradox recover`. Reports languages, frameworks, entry points, parse errors, unresolvable imports (declared vs undeclared), env var names missing from .env.example (it never reads .env), README references to missing files, and test presence. Returns a prioritized roadmap (P1 syntax, P2 dependencies, P3 config, P4 docs/tests).

## 13 assumptions: Assumption Breaker
`paradox assumptions`. Flags network calls with no timeout, unguarded `open()`, unchecked numeric parsing, naive datetimes, ASCII-only checks, `.json()[k]`, `.split()[n]`, `[0]` on query results, and money operations with no idempotency key. Everything is `inferred`; reproduce with `future --execute`.

## 14 mutate: Feature Mutation
`paradox mutate --target file.py --execute [--cmd ...]`. AST mutants: comparison, arithmetic and boolean operator swaps, True↔False, n→n+1, return→None. Runs in a copy after a baseline that must pass. Reports the score and the surviving mutants, which point at test-suite gaps.

## 15 memory: AI Mistake Memory
`paradox memory add|list|check|edit|verify|invalidate|delete|export-tests` with `--description --pattern --files "glob,glob" --evidence --resolution --status --id`. Entries are deduplicated by content hash. `list --files a.py,b.py` returns only relevant memories. `check` scans for recurrences. `export-tests` writes pytest regression tests for verified memories into `.paradox/generated/`.

## 16 tokens: TokenZero
`paradox tokens`, `paradox benchmark`, `paradox context <symbol>`, `paradox cache clear`. Covers the incremental content-hashed index, and a cache keyed on project hashes, the PARADOX source hash, Python version, mode and options. Findings are compressed by severity and budget (critical/high are never dropped). All token numbers are chars/4 **estimates** of PARADOX output.
