"""Dependency Extinction: what if a library or external service disappeared? With --execute, the
library is shadowed by an ImportError stub in a disposable copy and every module is re-imported."""
import configparser
import json
import re
import sys
import tomllib

from ..engine.core import finding, is_test, result, suppressed
from ..engine.safety import sandbox_env
from ..engine.sandbox import IMPORT_CHECK, copy_of, parse_marker

CAP = "extinction"
DIST2MOD = {"beautifulsoup4": "bs4", "pyyaml": "yaml", "pillow": "PIL", "scikit-learn": "sklearn", "python-dotenv": "dotenv",
            "opencv-python": "cv2", "pyjwt": "jwt", "psycopg2-binary": "psycopg2", "google-generativeai": "google"}
SERVICES = {"OpenAI": r"openai|api\.openai\.com", "Anthropic": r"anthropic|api\.anthropic\.com", "Stripe": r"\bstripe\b|api\.stripe\.com",  # paradox: ignore (provider catalogue)
            "PayPal": r"paypal", "Twilio": r"twilio", "SendGrid": r"sendgrid", "Firebase": r"firebase", "Auth0": r"auth0",  # paradox: ignore (provider catalogue)
            "AWS": r"\bboto3\b|amazonaws\.com", "Supabase": r"supabase", "CDN": r"cdn\.jsdelivr|unpkg\.com|cdnjs\.cloudflare",  # paradox: ignore (provider catalogue)
            "Google APIs": r"googleapis\.com", "PyPI/npm registry": r"registry\.npmjs\.org|pypi\.org/simple"}  # paradox: ignore (provider catalogue)


def manifest_deps(ctx):
    deps = {}
    for rel in ctx.files():
        name = rel.rsplit("/", 1)[-1]
        try:
            if re.match(r"requirements.*\.txt$", name):
                for line in ctx.read(rel).splitlines():
                    m = re.match(r"\s*([A-Za-z0-9_.\-]+)", line)
                    if m and not line.lstrip().startswith(("#", "-")):
                        deps[m.group(1).lower()] = rel
            elif name == "pyproject.toml":
                t = tomllib.loads(ctx.read(rel))
                p = t.get("project", {})
                specs = list(p.get("dependencies", []))
                specs += [d for g in p.get("optional-dependencies", {}).values() for d in g]
                specs += [d for g in t.get("dependency-groups", {}).values() for d in g if isinstance(d, str)]
                specs += list(t.get("tool", {}).get("poetry", {}).get("dependencies", {}))
                for d in specs:
                    m = re.match(r"[A-Za-z0-9_.\-]+", d)
                    if m:
                        deps.setdefault(m.group(0).lower(), rel)
            elif name == "setup.cfg":
                cfg = configparser.ConfigParser(interpolation=None)
                cfg.read_string(ctx.read(rel))
                blocks = [cfg.get("options", k, fallback="") for k in ("install_requires", "tests_require", "setup_requires")]
                blocks += [v for _, v in cfg.items("options.extras_require")] if cfg.has_section("options.extras_require") else []
                for blk in blocks:
                    for line in blk.splitlines():
                        m = re.match(r"\s*([A-Za-z][A-Za-z0-9_.\-]*)\s*(?:[<>=!~;\[]|$)", line)
                        if m:
                            deps.setdefault(m.group(1).lower(), rel)
            elif name == "package.json":
                j = json.loads(ctx.read(rel))
                for k in ("dependencies", "devDependencies"):
                    deps.update({d: rel for d in j.get(k, {})})
        except (ValueError, tomllib.TOMLDecodeError, configparser.Error):  # paradox: ignore (skip unparseable manifest)
            continue
    return deps


def run(ctx, dep=None, **_):
    g, out = ctx.graph, []
    deps = manifest_deps(ctx)
    users = {}
    for f, mods in g.external.items():
        for m in mods:
            users.setdefault(m.lower(), set()).add(f)
    report = []
    for d, src in sorted(deps.items()):
        mod = DIST2MOD.get(d, d.replace("-", "_")).lower()
        fs = sorted(users.get(mod, set()) | users.get(d, set()))
        prod = [f for f in fs if not is_test(f)]
        guarded = [f for f in prod if re.search(rf"except\s+(ModuleNotFoundError|ImportError)", ctx.read(f))]
        crit = "critical" if len(prod) >= 3 else "high" if prod else "low"
        report.append({"dependency": d, "manifest": src, "files": len(prod), "fallback": bool(guarded), "criticality": crit})
        if prod and not guarded:
            out.append(finding(CAP, "low", f"No fallback if '{d}' disappears ({len(prod)} files)", prod[0], None,
                               ", ".join(prod[:6]), "inferred", "Wrap behind an adapter interface; make import optional with graceful degradation"))
        if not fs and not is_test(src):
            out.append(finding(CAP, "low", f"Declared but unused dependency '{d}'", src, None, "no imports found", "inferred", "Remove if truly unused"))
    for svc, rx in SERVICES.items():
        hits = [f for f, s in ctx.text_files() if not is_test(f)
                and any(re.search(rx, l, re.I) and not suppressed(l) for l in s.splitlines())]
        if hits:
            report.append({"dependency": svc, "kind": "external service", "files": len(hits)})
            out.append(finding(CAP, "medium", f"Single external provider: {svc} (used in {len(hits)} files)", hits[0], None, ", ".join(hits[:6]),
                               "inferred", "Add a provider interface, timeouts and an offline/fallback path"))
    sim = "not executed (pass --execute --dep <name>)"
    if ctx.execute and dep:
        mod = DIST2MOD.get(dep.lower(), dep.replace("-", "_"))
        py = ctx.files("python", tests=False)
        with copy_of(ctx.root) as d:
            stub = d / "_paradox_extinct" / mod
            stub.mkdir(parents=True)
            (stub / "__init__.py").write_text(f"raise ImportError('PARADOX: {mod} is extinct')\n")
            (d / "_paradox_imp.py").write_text(IMPORT_CHECK, encoding="utf-8")
            r = ctx.run([sys.executable, "_paradox_imp.py", str(d)] + py, d, timeout=ctx.limits["timeout"],
                     env=sandbox_env(extra={"PYTHONPATH": str(d / "_paradox_extinct")}), log_dir=ctx.dir / "logs", tail=100000)
        res = parse_marker(r["tail"]) or {}
        dead = {k: v for k, v in res.items() if "extinct" in v}
        for k, v in dead.items():
            out.append(finding(CAP, "high", f"Unusable without '{dep}'", k, None, v, "verified", "Isolate behind an adapter with a fallback"))
        sim = {"dependency": dep, "modules_checked": len(res), "unusable": sorted(dead)}
    return result(CAP, "verified", f"{len(deps)} declared deps, {sum(1 for r in report if r.get('kind'))} external services, {len(out)} findings.",
                  out, dependencies=report, simulation=sim,
                  note="Replacement providers are never claimed automatically; substitution needs human review.")
