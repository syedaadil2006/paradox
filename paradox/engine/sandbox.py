"""Disposable workspace copies. NOT a security sandbox: use Docker/VMs for untrusted code."""
import io
import shutil
import subprocess
import tarfile
import tempfile
from contextlib import contextmanager
from pathlib import Path

from .index import SKIP_DIRS


@contextmanager
def copy_of(root: Path, git_ref: str = None):
    """Yield a throwaway copy of the project (working tree, or a git ref via `git archive`).
    The original project and its git metadata are never modified."""
    tmp = Path(tempfile.mkdtemp(prefix="paradox-"))
    dst = tmp / "proj"
    try:
        if git_ref:
            p = subprocess.run(["git", "archive", "--format=tar", git_ref], cwd=root, capture_output=True, timeout=120)
            if p.returncode:
                raise RuntimeError(p.stderr.decode(errors="replace").strip())
            dst.mkdir()
            with tarfile.open(fileobj=io.BytesIO(p.stdout)) as t:
                t.extractall(dst, filter="data")  # 'data' filter blocks path traversal / links
        else:
            shutil.copytree(root, dst, ignore=shutil.ignore_patterns(*SKIP_DIRS))
        yield dst
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# Script executed inside a copy to import modules / call functions; prints JSON only.
IMPORT_CHECK = r'''
import importlib.util, json, sys, os, traceback
root = sys.argv[1]; sys.path.insert(0, root)
out = {}
for rel in sys.argv[2:]:
    name = rel[:-3].replace("/", ".")
    if name.endswith(".__init__"): name = name[:-9]
    try:
        importlib.import_module(name); out[rel] = "ok"
    except BaseException as e:
        out[rel] = f"{type(e).__name__}: {e}"[:300]
print("@@PARADOX@@" + json.dumps(out))
'''


def parse_marker(text):
    import json
    i = text.rfind("@@PARADOX@@")
    return json.loads(text[i + 11:].splitlines()[0]) if i >= 0 else None
