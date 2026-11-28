"""False-positive review on popular public repos (static `full`, deep mode).
python benchmarks/scripts/real_repos.py <paradox_dir> <repos_dir> [label]
Clones are expected in <repos_dir> (e.g. `git clone --depth 1 https://github.com/psf/requests`).
Prints finding counts by severity plus a per-title breakdown of medium-or-higher findings."""
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

paradox, repos = Path(sys.argv[1]), Path(sys.argv[2])
label = sys.argv[3] if len(sys.argv) > 3 else paradox.name
out = {"label": label, "repos": {}}
for d in sorted(p for p in repos.iterdir() if (p / ".git").exists()):
    sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=d, capture_output=True, text=True).stdout.strip()
    for c in (d / ".paradox",):
        if c.exists():
            import shutil
            shutil.rmtree(c)
    p = subprocess.run([sys.executable, "-I", str(paradox / "scripts" / "paradox.py"), "full", "--project", str(d), "--mode", "deep", "--json"],
                       capture_output=True, text=True, encoding="utf-8")
    dec, t, i, sev, titles = json.JSONDecoder(), p.stdout, 0, Counter(), Counter()
    while t[i:].strip():
        t2 = t[i:].lstrip()
        o, n = dec.raw_decode(t2)
        i = len(t) - len(t2) + n
        for f in o["findings"]:
            sev[f["severity"]] += 1
            if f["severity"] in ("critical", "high", "medium"):
                titles[f"{o['capability']}: {f['title'].split(':')[0][:60]}"] += 1
    out["repos"][d.name] = {"commit": sha, "by_severity": dict(sev), "medium_plus": sum(titles.values()),
                            "stderr_bytes": len(p.stderr), "medium_plus_titles": dict(titles.most_common())}
print(json.dumps(out, indent=2))
