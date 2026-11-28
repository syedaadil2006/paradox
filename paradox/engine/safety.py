"""Security boundaries: secret redaction, path containment, safe subprocess execution."""
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

SECRET_RES = [
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"),
    re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"(?i)((?:password|passwd|secret|api[_-]?key|token)\s*[:=]\s*['\"])([^'\"]{4,})(['\"])"),
]


def redact(text: str) -> str:
    for r in SECRET_RES:
        text = r.sub(lambda m: (m.group(1) + "[REDACTED]" + m.group(3)) if m.lastindex == 3 else "[REDACTED]", text)
    return text


def safe_path(root: Path, rel: str) -> Path:
    p = (root / rel).resolve()
    root = root.resolve()
    if p != root and root not in p.parents:
        raise ValueError(f"path escapes project root: {rel}")
    return p


def sandbox_env(block_network=True, extra=None):
    """Minimal env: no inherited credentials. Network block is best-effort (proxy-respecting clients only)."""
    keep = ("PATH", "SYSTEMROOT", "SYSTEMDRIVE", "TEMP", "TMP", "HOME", "USERPROFILE", "COMSPEC", "PATHEXT", "LANG")
    env = {k: os.environ[k] for k in keep if k in os.environ}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    if block_network:
        for k in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY"):
            env[k] = "http://127.0.0.1:9"
        env["NO_PROXY"] = env["no_proxy"] = ""
    env.update(extra or {})
    return env


def parse_cmd(cmd):
    if isinstance(cmd, str):
        cmd = shlex.split(cmd, posix=(os.name != "nt"))
        cmd = [c.strip('"') for c in cmd]
    if not cmd or not all(isinstance(c, str) for c in cmd):
        raise ValueError("command must be a non-empty list of strings")
    if cmd[0] in ("python", "python3", "py"):
        cmd = [sys.executable] + cmd[1:]
    return cmd


def run(cmd, cwd, timeout=120, env=None, log_dir: Path = None, tail=3000):
    """Run without a shell. Returns dict; full log stored locally, only a redacted tail returned."""
    cmd = parse_cmd(cmd)
    t = time.time()
    try:
        p = subprocess.run(cmd, cwd=cwd, env=env if env is not None else sandbox_env(),
                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout, shell=False)
        code, out = p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired as e:
        code, out = None, f"TIMEOUT after {timeout}s\n" + str(e.stdout or "")
    except FileNotFoundError as e:
        code, out = 127, f"command not found: {e}"
    out = redact(out)
    log = None
    if log_dir:
        log_dir.mkdir(parents=True, exist_ok=True)
        log = log_dir / f"run-{int(t * 1000)}.log"
        log.write_text(" ".join(cmd) + "\n" + out, encoding="utf-8")
    return {"code": code, "ok": code == 0, "duration": round(time.time() - t, 3),
            "tail": out[-tail:], "log": str(log) if log else None, "timeout": code is None}
