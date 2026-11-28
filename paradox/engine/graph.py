"""File-level dependency graph shared by all capabilities (no external graph library needed)."""
import posixpath
import re
from collections import deque

JS_EXT = ["", ".js", ".ts", ".tsx", ".jsx", ".mjs", "/index.js", "/index.ts", "/index.tsx"]


class Graph:
    def __init__(self, rows, aliases=None):
        self.aliases = aliases or {}  # tsconfig/jsconfig paths: {'@/': 'src/'}
        self.files = {r["path"] for r in rows}
        markers = ("pyproject.toml", "setup.py", "setup.cfg", "package.json", "requirements.txt")
        # Nested projects (monorepos, samples): imports resolve against their own root too.
        self.roots = sorted({posixpath.dirname(f) for f in self.files if f.rsplit("/", 1)[-1] in markers}, key=len, reverse=True)
        self.fwd = {r["path"]: set() for r in rows}
        self.rev = {r["path"]: set() for r in rows}
        self.external = {}  # file -> set(top-level external modules)
        for r in rows:
            for imp in r["imports"]:
                targets = self._resolve(r, imp)
                if targets:
                    for t in targets:
                        if t != r["path"]:
                            self.fwd[r["path"]].add(t)
                            self.rev[t].add(r["path"])
                elif imp["level"] == 0 and imp["module"] and not imp["module"].startswith("."):
                    top = imp["module"].split("/")[0] if r["lang"] != "python" else imp["module"].split(".")[0]
                    if r["lang"] != "python" and top.startswith("@"):
                        top = "/".join(imp["module"].split("/")[:2])
                    self.external.setdefault(r["path"], set()).add(top)

    def _py_candidates(self, base, mod):
        p = posixpath.join(base, *mod.split(".")) if mod else base
        return [p + ".py", posixpath.join(p, "__init__.py")]

    def _resolve(self, row, imp):
        path, mod = row["path"], imp["module"]
        if row["lang"] == "python":
            if imp["level"]:
                base = posixpath.dirname(path)
                for _ in range(imp["level"] - 1):
                    base = posixpath.dirname(base)
                bases = [base]
            else:
                # project root, the importing file's top dir (src layouts), and its own dir
                parts = path.split("/")
                own = next((r for r in self.roots if r and path.startswith(r + "/")), "")
                bases = [own, posixpath.join(own, "src").lstrip("/"), "", "src", parts[0] if len(parts) > 1 else "", posixpath.dirname(path)]
            mods = [mod] if mod else []
            mods += [f"{mod}.{n}" if mod else n for n in imp["names"]]  # `from pkg import submodule`
            for b in dict.fromkeys(bases):
                found = [c.lstrip("/") for m in mods for c in self._py_candidates(b, m) if c.lstrip("/") in self.files]
                if found:
                    return list(dict.fromkeys(found))
            return []
        if row["lang"] in ("javascript", "typescript"):
            if mod.startswith("."):
                base = posixpath.normpath(posixpath.join(posixpath.dirname(path), mod))
            else:
                pre = next((p for p in self.aliases if mod.startswith(p)), None)
                if pre is None:
                    return []
                base = posixpath.normpath(self.aliases[pre] + mod[len(pre):])
            stem = re.sub(r"\.(c|m)?js$", "", base)  # ESM style: './x.js' may be the compiled name of './x.ts'
            for b in dict.fromkeys((base, stem)):
                for e in JS_EXT:
                    if b + e in self.files:
                        return [b + e]
        return []

    def _bfs(self, start, adj, transitive):
        seen = {s: [s] for s in start}
        dq = deque(start)
        while dq:
            cur = dq.popleft()
            for nxt in adj.get(cur, ()):
                if nxt not in seen:
                    seen[nxt] = seen[cur] + [nxt]
                    if transitive:
                        dq.append(nxt)
        return {k: v for k, v in seen.items() if k not in start}

    def dependents(self, files, transitive=True):
        """Files that (transitively) import any of `files`, with one dependency path each."""
        return self._bfs([f for f in files if f in self.files], self.rev, transitive)

    def dependencies(self, files, transitive=True):
        return self._bfs([f for f in files if f in self.files], self.fwd, transitive)

    def edges(self):
        return [(a, b) for a, bs in self.fwd.items() for b in sorted(bs)]
