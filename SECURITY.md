# Security policy

Report vulnerabilities privately through GitHub Security Advisories on this repository, not in public issues. We aim to acknowledge within 7 days.

In scope: path escapes, secret leakage in output or logs, PARADOX modifying files outside `.paradox/` without an explicit command, and execution of project code without `--execute`.

Known non-goal: the disposable copies used by `--execute` are **not** a security boundary. Untrusted code needs a container or VM.
