"""JSON + standalone HTML reports. Every number shown comes from stored run results."""
import html
import json
import time

ALL_CAPS = ["afterlife", "parallel", "future", "reality", "impact", "collision", "restore", "disaster",
            "extinction", "intent", "security", "recover", "assumptions", "mutate", "memory", "tokens"]

CSS = """
:root{--bg:#fff;--fg:#1b1f24;--mut:#59636e;--card:#f6f8fa;--line:#d1d9e0;--crit:#b3261e;--high:#d1242f;--med:#9a6700;--low:#0969da;--ok:#1a7f37}
@media (prefers-color-scheme:dark){:root{--bg:#0d1117;--fg:#e6edf3;--mut:#9198a1;--card:#151b23;--line:#3d444d;--crit:#ff7b72;--high:#f85149;--med:#d29922;--low:#4493f8;--ok:#3fb950}}
body{font:14px/1.5 system-ui,sans-serif;background:var(--bg);color:var(--fg);max-width:1100px;margin:auto;padding:24px}
h1{margin:0}.mut{color:var(--mut)}section{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 16px;margin:14px 0}
table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:4px 6px;border-bottom:1px solid var(--line);vertical-align:top}
.critical{color:var(--crit)}.high{color:var(--high)}.medium{color:var(--med)}.low,.info{color:var(--low)}.verified{color:var(--ok)}
code{font-size:12px;word-break:break-all}
"""


def write(results, out_dir, tokens=None):
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {"generated": time.strftime("%Y-%m-%d %H:%M:%S"), "results": results, "tokens": tokens}
    (out_dir / "report.json").write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    e = lambda s: html.escape(str(s if s is not None else ""))
    by = {r["capability"]: r for r in results}
    rows = "".join(
        f"<tr><td>{c}</td><td>{e(by[c]['status']) if c in by else '<span class=mut>Not Executed</span>'}</td>"
        f"<td>{len(by[c]['findings']) if c in by else '—'}</td><td>{e(by[c]['summary']) if c in by else ''}</td></tr>"
        for c in ALL_CAPS)
    secs = []
    for r in results:
        if not r["findings"]:
            continue
        fr = "".join(
            f"<tr><td class='{e(f['severity'])}'>{e(f['severity'])}</td><td class='{e(f['status'])}'>{e(f['status'])}</td>"
            f"<td>{e(f['title'])}</td><td><code>{e(f['file'])}{':' + str(f['line']) if f.get('line') else ''}</code></td>"
            f"<td><code>{e(f['evidence'])}</code></td><td>{e(f['action'])}</td></tr>" for f in r["findings"])
        secs.append(f"<section><h3>{e(r['capability'])}</h3><table><tr><th>Severity</th><th>Status</th><th>Finding</th>"
                    f"<th>Location</th><th>Evidence</th><th>Action</th></tr>{fr}</table></section>")
    tk = "<p class=mut>Not Measured</p>" if not tokens else "<table>" + "".join(
        f"<tr><td>{e(k)}</td><td>{e(v)}</td></tr>" for k, v in tokens.items()) + "</table>"
    doc = (f"<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
           f"<title>PARADOX report</title><style>{CSS}</style><h1>PARADOX report</h1>"
           f"<p class=mut>Generated {payload['generated']}. Statuses: verified = reproduced/certain; inferred = static heuristic; "
           f"hypothetical = not executed. No aggregate score is computed.</p>"
           f"<section><h2>Capability status</h2><table><tr><th>Capability</th><th>Status</th><th>Findings shown</th><th>Summary</th></tr>{rows}</table></section>"
           + "".join(secs) + f"<section><h2>Token accounting (estimated)</h2>{tk}</section></html>")
    (out_dir / "report.html").write_text(doc, encoding="utf-8")
    return out_dir / "report.html"
