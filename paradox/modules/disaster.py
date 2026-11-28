"""Disaster Rehearsal: run the project's own smoke/test command under injected faults in a
disposable copy. Fault injection is env/file based (best-effort); use Docker for stronger isolation."""
import time

from ..engine.core import finding, result
from ..engine.safety import run as srun, sandbox_env
from ..engine.sandbox import copy_of

CAP = "disaster"
DB_EXT = (".db", ".sqlite", ".sqlite3")


def scenarios():
    yield "baseline", {}, None
    yield "network_down", {}, None  # sandbox_env already blocks proxy-respecting HTTP clients
    yield "dns_failure", {"HTTP_PROXY": "http://paradox-nonexistent.invalid:1", "HTTPS_PROXY": "http://paradox-nonexistent.invalid:1"}, None
    yield "db_unavailable", {"DATABASE_URL": "postgresql://paradox:paradox@127.0.0.1:9/none", "REDIS_URL": "redis://127.0.0.1:9/0"}, None

    def corrupt(dd):
        for p in dd.rglob("*"):
            if p.suffix in DB_EXT and p.is_file():
                p.write_bytes(b"PARADOX-CORRUPTED" * 8)
    yield "db_corruption", {}, corrupt

    def nofiles(dd):
        for p in dd.rglob("*"):
            if p.is_file() and p.suffix in (".json", ".csv", ".yaml", ".yml") and "test" not in p.as_posix().lower():
                p.unlink()
    yield "missing_data_files", {}, nofiles
    yield "restart_twice", {}, "twice"


def run(ctx, **_):
    if not ctx.cmd:
        return result(CAP, "skipped", "Give --cmd '<smoke or test command>' to rehearse disasters (e.g. --cmd \"python -m pytest -q\").")
    if not ctx.execute:
        return result(CAP, "requires_approval", "Disaster rehearsal executes project code under faults. Re-run with --execute.")
    rows, out, base_ok = [], [], None
    for name, env_extra, mutate in scenarios():
        with copy_of(ctx.root) as d:
            if callable(mutate):
                mutate(d)
            env = sandbox_env(block_network=True, extra=env_extra)
            t = time.time()
            r = srun(ctx.cmd, d, timeout=ctx.limits["timeout"], env=env, log_dir=ctx.dir / "logs")
            if mutate == "twice" and r["ok"]:
                r = srun(ctx.cmd, d, timeout=ctx.limits["timeout"], env=env, log_dir=ctx.dir / "logs")
            dur = round(time.time() - t, 2)
        traceback = "Traceback (most recent call last)" in r["tail"]
        row = {"scenario": name, "survived": r["ok"], "exit": r["code"], "duration_s": dur, "raw_traceback": traceback, "log": r["log"]}
        rows.append(row)
        if name == "baseline":
            base_ok = r["ok"]
            if not base_ok:
                return result(CAP, "inconclusive", "Command fails even without faults; fix that first.", scenarios=rows, tail=r["tail"][-800:])
            continue
        if not r["ok"]:
            out.append(finding(CAP, "high" if name in ("db_corruption", "restart_twice") else "medium", f"Does not survive {name}", None, None,
                               ("raw traceback shown to user; " if traceback else "") + r["tail"][-200:].replace("\n", " "), "verified",
                               "Add fallback/retry and a clear error message for this failure mode", log=r["log"]))
    survived = sum(r["survived"] for r in rows[1:])
    return result(CAP, "verified", f"Survived {survived}/{len(rows) - 1} disaster scenarios.", out, scenarios=rows,
                  limits="Network faults only affect proxy-respecting clients; no Docker isolation used.")
