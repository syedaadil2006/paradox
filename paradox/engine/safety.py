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


HOST_ONLY_ENV = {"PATH", "SYSTEMROOT", "SYSTEMDRIVE", "TEMP", "TMP", "HOME", "USERPROFILE", "COMSPEC", "PATHEXT"}
DEFAULT_IMAGE = "python:3.12-slim"


def docker_ready(image):
    """None if `image` can run, else an actionable message. Never pulls images (that needs approval)."""
    try:
        p = subprocess.run(["docker", "image", "inspect", image], capture_output=True, text=True, timeout=30)
    except FileNotFoundError:
        return "docker is not installed"
    except subprocess.TimeoutExpired:
        return "docker did not respond within 30s"
    if p.returncode == 0:
        return None
    err = p.stderr.strip()
    if "No such image" in err or "No such object" in err:
        return f"image {image} is not available locally; run `docker pull {image}` first (PARADOX never pulls)"
    return f"docker daemon unavailable: {err[:200]}"


def docker_cmd(cmd, cwd, env, image):
    """Wrap a command for a locked-down container. Only the disposable copy is mounted (at /work):
    no network, no capabilities, read-only root, resource limits, no host env or Docker socket."""
    host = str(Path(cwd).resolve())

    def inside(s):
        if s == sys.executable:
            return "python"
        if s.startswith(host):
            return "/work" + s[len(host):].replace("\\", "/")
        return s
    out = ["docker", "run", "--rm", "--pull", "never", "--network", "none", "--cap-drop", "ALL",
           "--security-opt", "no-new-privileges", "--read-only", "--tmpfs", "/tmp", "--memory", "1g",
           "--cpus", "1", "--pids-limit", "256", "-v", f"{host}:/work", "-w", "/work"]
    if hasattr(os, "getuid"):  # keep files in the copy owned by us so cleanup works
        out += ["--user", f"{os.getuid()}:{os.getgid()}"]
    for k, v in (env or {}).items():
        if k not in HOST_ONLY_ENV:
            out += ["-e", f"{k}={inside(v)}"]
    return out + [image] + [inside(c) for c in cmd]


def run(cmd, cwd, timeout=120, env=None, log_dir: Path = None, tail=3000, docker=None):
    """Run without a shell. Returns dict; full log stored locally, only a redacted tail returned.
    docker=<image> runs it in a container (see docker_cmd) instead of on the host."""
    cmd = parse_cmd(cmd)
    if docker:
        cmd = docker_cmd(cmd, cwd, env if env is not None else sandbox_env(), docker)
        env = dict(os.environ)  # the docker client needs the normal env (DOCKER_HOST etc.); the container does not get it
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
