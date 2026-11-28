"""End-to-end tests: every capability must detect planted defects in examples/buggy_shop and stay
quiet on examples/clean_lib (false-positive check)."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from paradox.cli import main
from paradox.engine.core import Context, finding, result, run_capability, compress
from paradox.engine.router import route
from paradox.engine.safety import redact, safe_path

EX = Path(__file__).resolve().parents[1] / "examples"


@pytest.fixture
def shop(tmp_path):
    d = tmp_path / "shop"
    shutil.copytree(EX / "buggy_shop", d, ignore=shutil.ignore_patterns(".paradox", "__pycache__"))
    return d


@pytest.fixture
def clean(tmp_path):
    d = tmp_path / "clean"
    shutil.copytree(EX / "clean_lib", d, ignore=shutil.ignore_patterns(".paradox", "__pycache__"))
    return d


def run(root, cap, execute=False, cmd=None, mode="eco", **kw):
    return run_capability(Context(root, mode=mode, execute=execute, cmd=cmd), cap, **kw)


def titles(res):
    return " | ".join(f["title"] for f in res["findings"])


# ---------- engine ----------
def test_incremental_index_and_rename(shop):
    ctx = Context(shop)
    s1 = ctx.index.refresh()
    assert s1["added"] == s1["total"] > 0
    assert ctx.index.refresh()["reparsed"] == 0
    (shop / "shop" / "reports.py").write_text("def f():\n    return 1\n")
    (shop / "shop" / "auth.py").rename(shop / "shop" / "auth2.py")
    s3 = ctx.index.refresh()
    assert s3["removed"] == 1 and s3["renamed"] == 1 and s3["reparsed"] == 2


def test_dependency_graph(shop):
    ctx = Context(shop)
    ctx.index.refresh()
    deps = ctx.graph.dependents(["shop/subscriptions.py"])
    assert "shop/auth.py" in deps and "shop/app.py" in deps


def test_cache_hit_and_invalidation(shop):
    assert run(shop, "reality")["meta"]["cache"] == "miss"
    assert run(shop, "reality")["meta"]["cache"] == "hit"
    (shop / "shop" / "utils.py").write_text("def x():\n    pass\n")
    r = run(shop, "reality")
    assert r["meta"]["cache"] == "miss" and "utils.py" in json.dumps(r["findings"])


def test_corrupted_db_recovers(shop):
    (shop / ".paradox").mkdir()
    (shop / ".paradox" / "paradox.db").write_bytes(b"not a database" * 100)
    ctx = Context(shop)
    assert ctx.store.recovered and ctx.index.refresh()["total"] > 0


def test_budget_never_drops_high():
    ctx = type("C", (), {"limits": {"max_findings": 1}, "budget": 5})()
    fs = [finding("security", "critical", "a" * 200)] + [finding("security", "low", f"l{i}") for i in range(5)]
    out = compress(result("security", "verified", "s", fs), ctx)
    assert out["findings"][0]["severity"] == "critical" and out["omitted_findings"] == 5 and "budget_note" in out


def test_redaction_and_path_guard(tmp_path):
    assert "sk-abc" not in redact("key sk-abcdefghijklmnopqrstuvwxyz")
    assert "hunter22" not in redact('password = "hunter22"')
    with pytest.raises(ValueError):
        safe_path(tmp_path, "../../etc/passwd")


def test_router():
    assert route("the save button doesn't work")["capabilities"][0] == "reality"
    assert "security" in route("is there SQL injection?")["capabilities"]
    assert route("zzz")["deterministic"] is False


def test_invalid_project():
    with pytest.raises(ValueError):
        Context("/definitely/not/here")


# ---------- capabilities: positive detections ----------
def test_01_afterlife(shop):
    r = run(shop, "afterlife", execute=True, feature="subscriptions")
    assert {"shop/auth.py", "shop/app.py"} <= set(r["data"]["dependents"])
    assert any(f["status"] == "verified" and "fails to import" in f["title"] for f in r["findings"])
    assert "access control" in titles(r)
    assert (shop / "shop" / "subscriptions.py").exists()  # original untouched


def _git(d, *a):
    subprocess.run(["git", *a], cwd=d, check=True, capture_output=True)


def _repo(d):
    _git(d, "init", "-q")
    _git(d, "config", "user.email", "t@t")
    _git(d, "config", "user.name", "t")
    _git(d, "add", "-A")
    _git(d, "commit", "-qm", "base")


def test_02_parallel(shop):
    a, b = shop / "uA", shop / "uB"
    for d, body in ((a, "def solve(xs):\n    return sorted(set(xs))\n"),
                    (b, "def solve(xs):\n    out=[]\n    for x in xs:\n        if x not in out:\n            out.append(x)\n    out.sort()\n    return out\n")):
        d.mkdir()
        (d / "impl.py").write_text(body)
        (d / "test_impl.py").write_text("from impl import solve\ndef test_s():\n    assert solve([3,1,3]) == [1,3]\n")
    r = run(shop, "parallel", execute=True, cmd="python -m pytest -q -p no:cacheprovider", universes="uA,uB", priority="simplicity")
    assert r["status"] == "verified" and r["data"]["recommended"] == "uA"
    assert all(u["passed"] for u in r["data"]["universes"])


def test_03_future_reproduces(shop):
    r = run(shop, "future", execute=True)
    t = titles(r)
    assert "average() raises ZeroDivisionError" in t and "first_word() raises IndexError" in t
    assert any(f["status"] == "inferred" for f in r["findings"])  # predictions kept distinct


def test_04_reality(shop):
    r = run(shop, "reality")
    t = titles(r)
    assert "Stub function" in t and "hardcoded" in t and "no assertion" in t and "swallowed" in t
    assert r["data"]["classifications"]["shop/auth.py::verify_token"] == "mock implementation"
    assert "verified functional" not in r["data"]["counts"]


def test_05_impact(shop):
    r = run(shop, "impact", target="is_premium")
    assert "shop/auth.py" in json.dumps(r["findings"]) and r["data"]["risk"] > 0


def test_06_collision(shop):
    t = titles(run(shop, "collision"))
    assert "POST /apply registered 2 times" in t and "Table 'orders'" in t and "conflicting defaults" in t


def test_07_restore(shop):
    _repo(shop)
    (shop / "shop" / "reports.py").write_text((shop / "shop" / "reports.py").read_text() + "\nAI_ADDED = 1\n")
    _git(shop, "commit", "-qam", "ai change")
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=shop, capture_output=True, text=True).stdout.strip()
    (shop / "shop" / "auth.py").write_text((shop / "shop" / "auth.py").read_text() + "\nNEWER = 2\n")
    _git(shop, "commit", "-qam", "newer feature")
    r = run(shop, "restore", commit=sha)
    assert r["status"] == "verified" and "applies cleanly" in r["summary"]
    assert "AI_ADDED" in (shop / "shop" / "reports.py").read_text()  # working tree untouched
    assert "-AI_ADDED = 1" in Path(r["data"]["patch"]).read_text()


def test_08_disaster(shop):
    (shop / "smoke.py").write_text("import sqlite3, pathlib\np = pathlib.Path('data.db')\nc = sqlite3.connect(p)\n"
                                   "c.execute('create table orders(id integer primary key)')\nc.commit()\n")
    r = run(shop, "disaster", execute=True, cmd="python smoke.py")
    names = {s["scenario"]: s["survived"] for s in r["data"]["scenarios"]}
    assert names["baseline"] and names["restart_twice"] is False
    assert "restart_twice" in titles(r)


def test_09_extinction(shop):
    r = run(shop, "extinction", execute=True, dep="sqlite3")
    assert "shop/subscriptions.py" in r["data"]["simulation"]["unusable"]
    assert "unused dependency 'stripe'" in titles(r)


def test_10_intent(shop):
    r = run(shop, "intent")
    st = {m["id"]: m["status"] for m in r["data"]["matrix"]}
    assert st == {"R1": "violated", "R2": "satisfied (evidence found)", "R3": "not verified"}  # R2 fooled by button text; see BENCHMARKS.md
    assert r["data"]["questions_for_host_ai"]


def test_11_security_and_baseline(shop):
    r = run(shop, "security", baseline="save")
    t = titles(r)
    assert "Hardcoded credential" in t and "SQL injection" in t and "authorization" in t and "Weak hash" in t
    assert "admin123" not in json.dumps(r)  # secrets redacted from evidence
    (shop / "shop" / "new.py").write_text("import os\nos.system('rm ' + x)\n")
    r2 = run(shop, "security")
    assert [f for f in r2["findings"] if f["baseline"] == "new"][0]["file"] == "shop/new.py"


def test_12_recover(shop):
    (shop / "shop" / "broken.py").write_text("def x(:\n")
    (shop / "shop" / "gw.py").write_text("import stripe\n")
    r = run(shop, "recover")
    t = titles(r)
    assert "does not parse" in t and "'stripe' cannot be resolved (declared, not installed)" in t
    assert "PAYMENT_URL" in t and "README references missing file shop/settings.py" in t
    assert r["data"]["roadmap"][0].startswith("P1")


def test_13_assumptions(shop):
    t = titles(run(shop, "assumptions"))
    assert "Transactions execute only once" in t and "Network is always available" in t and "correctly formatted" in t


def test_14_mutate(shop):
    r = run(shop, "mutate", execute=True, target="shop/reports.py", cmd="python -m pytest -q -x -p no:cacheprovider")
    assert r["status"] == "verified" and r["data"]["score"] < 50 and r["findings"]
    assert "def average" in (shop / "shop" / "reports.py").read_text()


def test_14_mutate_requires_approval(shop):
    assert run(shop, "mutate", target="shop/reports.py")["status"] == "requires_approval"


def test_15_memory(shop):
    a = run(shop, "memory", action="add", description="AI forgot server-side auth on admin routes", pattern=r"def delete_user",
            files="shop/*.py", status="verified", resolution="Add @require_admin")
    assert run(shop, "memory", action="add", description="AI forgot server-side auth on admin routes", pattern=r"def delete_user",
               files="shop/*.py")["data"]["duplicate"]
    assert run(shop, "memory", action="check")["findings"][0]["file"] == "shop/app.py"
    assert len(run(shop, "memory", action="list", files="docs/x.md")["data"]["memories"]) == 0
    p = Path(run(shop, "memory", action="export-tests")["data"]["path"])
    t = subprocess.run([sys.executable, "-m", "pytest", "-q", str(p), "-p", "no:cacheprovider"], cwd=shop, capture_output=True, text=True)
    assert t.returncode == 1  # generated regression test catches the recurrence
    mid = a["data"]["id"]
    run(shop, "memory", action="invalidate", id=mid)
    assert run(shop, "memory", action="check")["findings"] == []
    run(shop, "memory", action="delete", id=mid)
    assert run(shop, "memory", action="list")["data"]["memories"] == []


def test_16_tokens(shop):
    run(shop, "reality")
    run(shop, "reality")
    d = run(shop, "tokens")["data"]
    assert d["cache_hits"] >= 1 and d["host_model_tokens"].startswith("Not Measured")


def test_nested_root_ignore_and_suppression(tmp_path):
    root = tmp_path / "mono"
    shutil.copytree(EX / "buggy_shop", root / "apps" / "shop", ignore=shutil.ignore_patterns(".paradox", "__pycache__"))
    r = run(root, "recover")
    assert "'shop' cannot be resolved" not in titles(r)  # resolved via apps/shop/requirements.txt root
    (root / "x.py").write_text('import hashlib\nh = hashlib.md5(b"")  # paradox: ignore (cache key)\n')
    assert "x.py" not in json.dumps(run(root, "security")["findings"])
    (root / ".paradoxignore").write_text("apps/\n")
    assert run(root, "reality")["findings"] == []


# ---------- false positives ----------
@pytest.mark.parametrize("cap", ["reality", "security", "collision", "assumptions", "recover"])
def test_clean_project_has_no_significant_findings(clean, cap):
    r = run(clean, cap)
    assert [f for f in r["findings"] if f["severity"] in ("critical", "high", "medium")] == [], titles(r)


def test_clean_mutation_score_high(clean):
    r = run(clean, "mutate", execute=True, target="calc/stats.py", cmd="python -m pytest -q -x -p no:cacheprovider")
    assert r["data"]["score"] >= 70


# ---------- CLI + report ----------
def test_cli_full_and_report(shop, capsys):
    assert main(["full", "--project", str(shop), "--quiet"]) == 0
    assert main(["report", "--project", str(shop)]) == 0
    html = (shop / ".paradox" / "reports" / "report.html").read_text(encoding="utf-8")
    assert "Not Executed" in html and "Hardcoded credential" in html
    assert main(["cache", "clear", "--project", str(shop)]) == 0
    assert main(["impact", "--project", str(shop), "--json"]) == 1  # validation error -> failed status
    assert main(["scan", "--project", str(tmp := shop / "nope")]) == 2 or not tmp.exists()


# ---------- Docker isolation ----------
from paradox.engine.safety import DEFAULT_IMAGE, docker_cmd, docker_ready, sandbox_env  # noqa: E402


def test_docker_cmd_is_locked_down(tmp_path, monkeypatch):
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "leak-me")
    env = sandbox_env(extra={"PYTHONPATH": str(tmp_path / "stub")})
    c = docker_cmd([sys.executable, "run.py", str(tmp_path / "x")], tmp_path, env, "img:1")
    s = " ".join(c)
    for flag in ("--network none", "--cap-drop ALL", "--read-only", "--pull never", "--pids-limit", "--memory"):
        assert flag in s
    assert f"{tmp_path.resolve()}:/work" in c and c.count("-v") == 1  # only the copy is mounted
    assert "docker.sock" not in s and "leak-me" not in s and "PATH=" not in s.replace("PYTHONPATH=", "")
    assert c[c.index("img:1") + 1:] == ["python", "run.py", "/work/x"]
    assert "PYTHONPATH=/work/stub" in c


def test_docker_preflight_fails_loudly(shop):
    # A missing image/daemon must be a 'failed' run, never fake test failures or killed mutants.
    ctx = Context(shop, execute=True, docker="paradox-no-such-image:0")
    r = run_capability(ctx, "future")
    assert r["status"] == "failed" and ("docker" in r["summary"] or "image" in r["summary"])


needs_docker = pytest.mark.skipif(docker_ready(DEFAULT_IMAGE) is not None, reason=f"needs Docker and {DEFAULT_IMAGE}")


@needs_docker
def test_docker_fuzz_reproduces_and_blocks_network(shop):
    ctx = Context(shop, execute=True, docker=DEFAULT_IMAGE)
    r = run_capability(ctx, "future")
    assert "average() raises ZeroDivisionError" in titles(r)
    net = ctx.run([sys.executable, "-c", "import socket; socket.create_connection(('1.1.1.1', 53), 3)"], shop, timeout=60)
    assert not net["ok"] and "Traceback" in net["tail"]


def test_skill_folder_runs_without_install(tmp_path):
    # The skill must work from a plain copy of the folder (no pip), as agents load it.
    root = Path(__file__).resolve().parents[1]
    skill = tmp_path / "skills" / "paradox"
    for item in ("SKILL.md", "LICENSE", "references", "scripts", "paradox"):
        src = root / item
        (shutil.copytree(src, skill / item, ignore=shutil.ignore_patterns("__pycache__")) if src.is_dir()
         else (skill.mkdir(parents=True, exist_ok=True), shutil.copy(src, skill / item)))
    assert (skill / "SKILL.md").read_text(encoding="utf-8").startswith("---\nname: paradox\n")
    r = subprocess.run([sys.executable, "-I", str(skill / "scripts" / "paradox.py"), "ask", "sql injection"],
                       cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 0 and "security" in r.stdout


# ---------- RealityCheck runtime ----------
import threading  # noqa: E402
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer  # noqa: E402

PAGE = b"""<!doctype html><html><body><h1 id=t>Shop</h1>
<button id=dead onclick="">Export CSV</button>
<button id=live onclick="document.getElementById('t').textContent='Saved'">Save</button>
<button onclick="document.body.innerHTML=''">Delete account</button>
</body></html>"""


class _App(BaseHTTPRequestHandler):
    def do_GET(self):
        code, body = {"/": (200, PAGE), "/ok": (200, b"ok"), "/broken": (500, b"boom")}.get(self.path, (404, b""))
        self.send_response(code)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


@pytest.fixture
def live_app(tmp_path):
    (tmp_path / "app.py").write_text('@app.route("/ok")\ndef ok():\n    return load()\n\n'
                                    '@app.route("/broken")\ndef broken():\n    return load()\n')
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _App)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield tmp_path, f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


def test_runtime_refuses_remote_and_needs_approval(live_app):
    root, base = live_app
    assert run(root, "reality", url="https://example.com")["status"] == "failed"
    assert run(root, "reality", url=base)["status"] == "requires_approval"


def test_runtime_http_routes(live_app):
    root, base = live_app
    r = run(root, "reality", execute=True, url=base)
    hv = r["data"]["runtime"]["http_routes"]
    assert hv["app.py::broken"] == "non-functional" and hv["app.py::ok"].startswith("responds")
    assert "GET /broken fails at runtime (HTTP 500)" in titles(r)
    assert run(root, "reality", execute=True, url=base)["meta"]["cache"] == "miss"  # never cached


def test_runtime_buttons_in_browser(live_app):
    pytest.importorskip("playwright")
    root, base = live_app
    r = run(root, "reality", execute=True, url=base)
    bv = r["data"]["runtime"]["buttons"]
    assert bv["Export CSV"] == "non-functional" and bv["Save"].startswith("reacts")
    assert bv["Delete account"] == "skipped (risky action)"
    assert "Button 'Export CSV' does nothing when clicked" in titles(r)


# ---------- JS/TS via tree-sitter ----------
from paradox.engine import jsast  # noqa: E402

needs_ts = pytest.mark.skipif(not jsast.available(), reason="optional tree-sitter packages not installed")


@needs_ts
def test_js_ast_reality_finds_planted_ts_defects(shop):
    t = titles(run(shop, "reality"))
    for want in ("API responds with hardcoded data", "throws not implemented", ".catch with empty handler",
                 "Handler only logs", "Shows success without doing anything", "no expect/assert", "Empty UI event handler"):
        assert want in t, want


@needs_ts
def test_js_ast_graph_and_symbols(shop):
    ctx = Context(shop)
    ctx.index.refresh()
    assert "web/orders.test.ts" in ctx.graph.dependents(["web/orders.ts"])  # TS import resolved
    names = {s["name"] for r in ctx.index.rows("typescript") for s in r["symbols"]}
    assert {"refundOrder", "syncInventory", "getRevenueSummary"} <= names


def test_js_regex_fallback_without_tree_sitter(shop, monkeypatch):
    monkeypatch.setattr(jsast, "_LANGS", {})
    t = titles(run(shop, "reality", fresh=True))
    assert "Empty UI event handler" in t and "API responds with hardcoded data" not in t


def test_ts_esm_and_tsconfig_alias_imports(tmp_path):
    (tmp_path / "src" / "lib").mkdir(parents=True)
    (tmp_path / "tsconfig.json").write_text('{\n  // JSONC comment\n  "compilerOptions": {"baseUrl": ".", "paths": {"@/*": ["src/*"]},},\n}\n')
    (tmp_path / "src" / "lib" / "util.ts").write_text("export const x = 1;\n")
    (tmp_path / "src" / "a.ts").write_text('import { x } from "./lib/util.js";\n')       # ESM .js -> .ts
    (tmp_path / "src" / "b.tsx").write_text('import { x } from "@/lib/util";\n')          # tsconfig alias
    ctx = Context(tmp_path)
    ctx.index.refresh()
    assert {"src/a.ts", "src/b.tsx"} <= set(ctx.graph.dependents(["src/lib/util.ts"]))
