"""Growth tracker: snapshots PUBLIC GitHub metrics for this repo into marketing/metrics/.
Uses the GitHub CLI's existing login (`gh auth status`). Traffic (views/clones/referrers) needs push access;
it is reported as Not Available otherwise. No personal data is stored: star history keeps dates only.
python scripts/growth_tracker.py [owner/repo]"""
import csv
import json
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

REPO = sys.argv[1] if len(sys.argv) > 1 else "syedaadil2006/paradox"
OUT = Path(__file__).resolve().parents[1] / "marketing" / "metrics"


def gh(path, paginate=False, accept=None):
    cmd = ["gh", "api", path] + (["--paginate"] if paginate else []) + (["-H", f"Accept: {accept}"] if accept else [])
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if p.returncode:
        return None
    text = p.stdout.strip().replace("][", ",")  # --paginate concatenates JSON arrays
    return json.loads(text) if text else None


def main():
    r = gh(f"repos/{REPO}")
    if r is None:
        sys.exit("could not read repo (is `gh` installed and logged in?)")
    snap = {"date": time.strftime("%Y-%m-%d"), "stars": r["stargazers_count"], "forks": r["forks_count"],
            "watchers": r["subscribers_count"], "open_issues_and_prs": r["open_issues_count"]}
    contrib = gh(f"repos/{REPO}/contributors", paginate=True)
    snap["contributors"] = len(contrib) if contrib is not None else "Not Available"
    rel = gh(f"repos/{REPO}/releases", paginate=True) or []
    snap["release_downloads"] = sum(a["download_count"] for x in rel for a in x.get("assets", []))
    for k in ("views", "clones"):
        t = gh(f"repos/{REPO}/traffic/{k}")
        snap[f"{k}_14d"] = t["count"] if t else "Not Available (needs push access)"
    refs = gh(f"repos/{REPO}/traffic/popular/referrers")
    snap["top_referrers_14d"] = [x["referrer"] for x in refs][:5] if refs else "Not Available"
    stars = gh(f"repos/{REPO}/stargazers", paginate=True, accept="application/vnd.github.star+json") or []
    days = Counter(s["starred_at"][:10] for s in stars)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "snapshots.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(snap) + "\n")
    total = 0
    with open(OUT / "star_history.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "new_stars", "total_stars"])
        for d in sorted(days):
            total += days[d]
            w.writerow([d, days[d], total])
    print(json.dumps(snap, indent=2))


if __name__ == "__main__":
    main()
