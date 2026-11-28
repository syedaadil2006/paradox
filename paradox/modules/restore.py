"""Software Time Machine: selective reversal of one commit, previewed as a patch and verified in a
copy of HEAD. Never runs destructive git commands; never touches the working tree or history."""
import subprocess

from ..engine.core import finding, result
from ..engine.safety import run as srun, sandbox_env
from ..engine.sandbox import copy_of

CAP = "restore"


def git(ctx, *args):
    p = subprocess.run(["git", *args], cwd=ctx.root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    if p.returncode:
        raise ValueError(f"git {' '.join(args)}: {p.stderr.strip()}")
    return p.stdout


def run(ctx, commit=None, **_):
    if not commit:
        raise ValueError("give --commit <sha>")
    try:
        git(ctx, "rev-parse", "--git-dir")
    except (ValueError, FileNotFoundError):
        return result(CAP, "unsupported", "Not a git repository; selective restore needs history.")
    sha = git(ctx, "rev-parse", commit).strip()
    files = [f for f in git(ctx, "show", "--name-only", "--format=", sha).split("\n") if f]
    later = [l for l in git(ctx, "log", "--format=%h %s", f"{sha}..HEAD", "--", *files).splitlines() if l]
    patch = git(ctx, "diff", "--binary", sha, f"{sha}^") if git(ctx, "rev-list", "--parents", "-n1", sha).count(" ") else None
    if patch is None:
        return result(CAP, "unsupported", "Root commit: nothing to reverse against.")
    pdir = ctx.dir / "patches"
    pdir.mkdir(parents=True, exist_ok=True)
    pfile = pdir / f"revert-{sha[:10]}.patch"
    pfile.write_text(patch, encoding="utf-8")
    dirty = bool(git(ctx, "status", "--porcelain", "--untracked-files=no").strip())
    out = [finding(CAP, "medium", "Later commits touched the same files", None, None, l, "verified", "Review for semantic dependence on the reverted change")
           for l in later]
    for f in files:
        if "migration" in f.lower() or f.endswith(".sql"):
            out.append(finding(CAP, "high", "Reverting a schema/migration file", f, None, f, "inferred", "Write a forward migration instead of deleting it"))
    with copy_of(ctx.root, git_ref="HEAD") as d:
        chk = srun(["git", "apply", "--check", str(pfile)], d, timeout=60, env=sandbox_env(block_network=False))
        ok = chk["ok"]
        tests = None
        if ok:
            srun(["git", "apply", str(pfile)], d, timeout=60, env=sandbox_env(block_network=False))
            if ctx.cmd and ctx.execute:
                t = ctx.run(ctx.cmd, d, timeout=ctx.limits["timeout"], env=sandbox_env(), log_dir=ctx.dir / "logs")
                tests = {"passed": t["ok"], "exit": t["code"], "tail": t["tail"][-600:]}
    if not ok:
        out.append(finding(CAP, "high", "Reverse patch conflicts with HEAD", None, None, chk["tail"][-300:], "verified",
                           "Resolve conflicts manually; unrelated newer changes would otherwise be lost"))
    status = "verified" if ok and (tests is None or tests["passed"]) else "failed"
    return result(CAP, status, f"Reverse patch for {sha[:10]} {'applies cleanly to HEAD' if ok else 'CONFLICTS with HEAD'}; "
                  f"{len(later)} later commits touch the same files. Preview: {pfile}",
                  out, patch=str(pfile), files=files, later_commits=later, uncommitted_changes_present=dirty, tests_after_restore=tests or "not run",
                  apply_hint=f"After review: git apply {pfile}  (PARADOX never applies it for you)")
