"""Incremental, content-hashed project index (symbols, imports) for Python, JS/TS, generic files."""
import ast
import fnmatch
import hashlib
import json
import re
from pathlib import Path

from . import jsast

LANGS = {".py": "python", ".js": "javascript", ".jsx": "javascript", ".mjs": "javascript", ".cjs": "javascript",
         ".ts": "typescript", ".tsx": "typescript", ".java": "java", ".go": "go", ".rs": "rust",
         ".php": "php", ".cs": "csharp", ".c": "c", ".h": "c", ".cpp": "cpp", ".hpp": "cpp"}
TEXT_EXT = {".json", ".toml", ".yaml", ".yml", ".txt", ".md", ".cfg", ".ini", ".sql", ".html", ".env.example"}
SKIP_DIRS = {".git", ".paradox", "node_modules", "__pycache__", ".venv", "venv", "env", "dist",
             "build", ".mypy_cache", ".pytest_cache", ".tox", "target", ".idea", ".vscode"}
MAX_BYTES = 1_000_000

JS_IMPORT = re.compile(r"""(?:import\s[^'"]*?from\s*|import\s*|require\s*\(\s*)['"]([^'"]+)['"]""")
JS_SYMS = re.compile(r"""^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:function\s+(\w+)|class\s+(\w+)|(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?(?:\([^)]*\)|\w+)\s*=>)""", re.M)


def parse_python(src):
    tree = ast.parse(src)
    syms, imps = [], []
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            syms.append({"name": n.name, "kind": "class" if isinstance(n, ast.ClassDef) else "function",
                         "line": n.lineno, "end": getattr(n, "end_lineno", n.lineno)})
        elif isinstance(n, ast.Import):
            imps += [{"module": a.name, "names": [], "level": 0} for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            imps.append({"module": n.module or "", "names": [a.name for a in n.names], "level": n.level})
    return syms, imps


def parse_js(src):
    syms = []
    for m in JS_SYMS.finditer(src):
        name = m.group(1) or m.group(2) or m.group(3)
        line = src.count("\n", 0, m.start()) + 1
        syms.append({"name": name, "kind": "class" if m.group(2) else "function", "line": line, "end": line})
    return syms, [{"module": m.group(1), "names": [], "level": 0} for m in JS_IMPORT.finditer(src)]


def lang_of(p: Path):
    return LANGS.get(p.suffix.lower())


class Index:
    def __init__(self, root: Path, store):
        self.root, self.store = root, store
        self.last = None

    def ignores(self):
        f = self.root / ".paradoxignore"
        lines = f.read_text(encoding="utf-8").splitlines() if f.is_file() else []
        return [l.strip().rstrip("/") for l in lines if l.strip() and not l.startswith("#")]

    def walk(self):
        ign = self.ignores()
        for p in self.root.rglob("*"):
            rel = p.relative_to(self.root)
            if any(part in SKIP_DIRS for part in rel.parts[:-1]) or not p.is_file():
                continue
            r = rel.as_posix()
            if any(fnmatch.fnmatch(r, g) or r.startswith(g + "/") for g in ign):
                continue
            if lang_of(p) or p.suffix.lower() in TEXT_EXT or p.name in ("Dockerfile", "Makefile", ".env.example"):
                yield rel.as_posix(), p

    def refresh(self):
        """Re-parse only files whose content hash changed. Detects additions, deletions, renames."""
        known = {r[0]: r[1] for r in self.store.q("select path, hash from files")}
        seen, stats = set(), {"total": 0, "reparsed": 0, "reused": 0, "added": 0, "removed": 0, "renamed": 0}
        removed_hashes = {}
        for rel, p in self.walk():
            seen.add(rel)
            stats["total"] += 1
            if p.stat().st_size > MAX_BYTES:
                continue
            data = p.read_bytes()
            h = hashlib.sha256(data).hexdigest()
            if known.get(rel) == h:
                stats["reused"] += 1
                continue
            stats["added" if rel not in known else "reparsed"] += 1
            if rel not in known and h in known.values():
                stats["renamed"] += 1
            lang, syms, imps, err = lang_of(p), [], [], None
            src = data.decode("utf-8", errors="replace")
            try:
                if lang == "python":
                    syms, imps = parse_python(src)
                elif lang in ("javascript", "typescript"):
                    # shortcut: files indexed before tree-sitter was installed keep regex symbols until they change
                    tree = jsast.parse(src, p.suffix.lower())
                    syms, imps = jsast.symbols_imports(tree) if tree else parse_js(src)
            except SyntaxError as e:
                err = f"SyntaxError line {e.lineno}: {e.msg}"
            self.store.db.execute("insert or replace into files values(?,?,?,?,?,?,?)",
                                  (rel, h, len(data), lang, json.dumps(syms), json.dumps(imps), err))
        for rel in set(known) - seen:
            self.store.db.execute("delete from files where path=?", (rel,))
            stats["removed"] += 1
        self.store.db.commit()
        stats["reparsed"] += stats["added"]
        self.last = stats
        return stats

    def rows(self, lang=None):
        sql = "select path, hash, lang, symbols, imports, error from files"
        rows = self.store.q(sql + (" where lang=?" if lang else "") + " order by path", (lang,) if lang else ())
        return [{"path": r[0], "hash": r[1], "lang": r[2], "symbols": json.loads(r[3]),
                 "imports": json.loads(r[4]), "error": r[5]} for r in rows]

    def fingerprint(self):
        h = hashlib.sha256()
        for r in self.store.q("select path, hash from files order by path"):
            h.update(f"{r[0]}:{r[1]};".encode())
        return h.hexdigest()

    def locate(self, symbol):
        out = []
        for r in self.rows():
            out += [dict(s, file=r["path"]) for s in r["symbols"] if s["name"] == symbol]
        return out
