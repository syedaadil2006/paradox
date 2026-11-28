"""Runtime half of RealityCheck: prove features work (or don't) against a running LOCAL app.
- HTTP: GET every parameter-free GET route found in the code (stdlib only).
- Browser (optional, needs `pip install playwright` + `playwright install chromium`): click each button
  on a fresh page load and observe whether anything happens (request, DOM change, dialog, navigation)."""
import ast
import urllib.error
import urllib.parse
import urllib.request

from ..engine.core import finding, route_of

CAP = "reality"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
RISKY = ("delete", "remove", "destroy", "pay", "purchase", "buy", "checkout", "logout", "log out", "sign out", "drop", "reset", "unsubscribe")
MAX_BUTTONS = 30


def check_url(url):
    u = urllib.parse.urlparse(url)
    if u.scheme not in ("http", "https") or u.hostname not in LOCAL_HOSTS:
        raise ValueError("runtime checks only target localhost / 127.0.0.1 (your own dev server)")
    return url.rstrip("/")


def http_checks(ctx, base):
    out, verdicts = [], {}
    for rel, tree, _ in ctx.py(tests=False):
        for fn in [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
            r = route_of(fn)
            if not r or "GET" not in r[1] or "<" in r[0] or "{" in r[0]:
                continue
            key = f"{rel}::{fn.name}"
            try:
                with urllib.request.urlopen(base + r[0], timeout=10) as resp:
                    code = resp.status
            except urllib.error.HTTPError as e:
                code = e.code
            except (urllib.error.URLError, OSError) as e:
                raise RuntimeError(f"app not reachable at {base}: {e}") from e
            if code >= 500 or code in (404, 501):
                verdicts[key] = "non-functional"
                out.append(finding(CAP, "high", f"GET {r[0]} fails at runtime (HTTP {code})", rel, fn.lineno,
                                   f"GET {base}{r[0]} -> {code}", "verified", "Fix the handler; it is declared but broken"))
            else:
                verdicts[key] = f"responds (HTTP {code})"  # responding is not proof of correct behaviour
    return out, verdicts


def browser_checks(ctx, base):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return [], {}, "skipped: Playwright not installed (pip install playwright && python -m playwright install chromium)"
    out, verdicts = [], {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        sel = "button, [role=button], input[type=submit], input[type=button]"
        page = b.new_page()
        page.goto(base, wait_until="networkidle", timeout=ctx.limits["timeout"] * 1000)
        loc = page.locator(sel)
        labels = [(loc.nth(i).inner_text() or loc.nth(i).get_attribute("value") or "").strip()
                  for i in range(min(loc.count(), MAX_BUTTONS))]
        page.close()
        for i, label in enumerate(labels):
            name = label or f"button #{i + 1}"
            if any(w in name.lower() for w in RISKY):
                verdicts[name] = "skipped (risky action)"
                continue
            page = b.new_page()  # fresh page per click: no state or listeners leak between buttons
            events = []
            page.on("dialog", lambda d: (events.append("dialog " + d.message), d.dismiss()))
            page.goto(base, wait_until="networkidle")
            page.on("request", lambda r: events.append("request " + r.url))
            before, url0 = page.content(), page.url
            try:
                page.locator(sel).nth(i).click(timeout=3000)
                page.wait_for_timeout(600)
            except Exception as e:  # paradox: ignore (record unclickable buttons as evidence)
                events.append(f"click failed: {type(e).__name__}")
            changed = page.url != url0 or page.content() != before
            page.close()
            if any(not e.startswith("click failed") for e in events) or changed:
                verdicts[name] = "reacts at runtime (request, DOM change, dialog or navigation)"
            elif events:
                verdicts[name] = f"not verified ({events[0]})"  # hidden/disabled: no claim either way
            else:
                verdicts[name] = "non-functional"
                out.append(finding(CAP, "high", f"Button '{name}' does nothing when clicked", None, None,
                                   f"clicked in Chromium at {base}: no request, DOM change, dialog or navigation", "verified",
                                   "Wire the handler to a real action"))
        b.close()
    return out, verdicts, "executed"
