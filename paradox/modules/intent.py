"""Intent Guardian: requirements -> traceability matrix. Deterministic checks use regex evidence;
requirements without a check are reported 'Not verified' with an exact question for the host agent."""
import hashlib
import json
import re

from ..engine.core import finding, is_test, result

CAP = "intent"
CACHEABLE = False  # tracks requirement changes across runs
SPEC_NAMES = ("paradox.intent.json", ".paradox/intent.json")
TEMPLATE = {"requirements": [
    {"id": "R1", "text": "App works offline", "type": "must_not", "pattern": r"requests\.|urlopen|fetch\(|axios"},
    {"id": "R2", "text": "Users can export data as CSV", "type": "must", "pattern": r"\bcsv\b"},
    {"id": "R3", "text": "UI is pleasant", "type": "must"}],
    "allowed_dependencies": None}


def load(ctx, spec=None):
    for name in ([spec] if spec else SPEC_NAMES):
        p = ctx.root / name
        if p.is_file():
            return json.loads(p.read_text(encoding="utf-8")), name
    return None, None


def run(ctx, spec=None, capture=None, **_):
    if capture:  # append a plain-language requirement; pattern can be added later by the host agent
        p = ctx.root / (spec or SPEC_NAMES[0])
        data = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {"requirements": []}
        rid = f"R{len(data['requirements']) + 1}"
        data["requirements"].append({"id": rid, "text": capture, "type": "must"})
        p.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return result(CAP, "verified", f"Captured {rid} in {p.name}. Add a 'pattern' for deterministic checking.", spec_file=str(p))
    data, name = load(ctx, spec)
    if not data:
        return result(CAP, "skipped", f"No requirements file. Create {SPEC_NAMES[0]} (template in data.template) or use --capture.", template=TEMPLATE)
    code = {f: s for f, s in ctx.text_files() if not is_test(f)}
    matrix, out, questions = [], [], []
    for r in data.get("requirements", []):
        row = {"id": r["id"], "text": r["text"], "type": r.get("type", "must"), "evidence": []}
        if not r.get("pattern"):
            row["status"] = "not verified"
            questions.append(f"{r['id']}: Is '{r['text']}' satisfied? Define a checkable pattern or acceptance test.")
        else:
            rx = re.compile(r["pattern"], re.I)
            for f, s in code.items():
                for i, line in enumerate(s.splitlines(), 1):
                    if rx.search(line):
                        row["evidence"].append(f"{f}:{i}")
            hit = bool(row["evidence"])
            if row["type"] == "must_not":
                row["status"] = "violated" if hit else "satisfied"
                if hit:
                    f, l = row["evidence"][0].rsplit(":", 1)
                    out.append(finding(CAP, "high", f"Constraint violated: {r['text']}", f, int(l), ", ".join(row["evidence"][:5]), "verified", "Remove or get explicit approval"))
            else:
                row["status"] = "satisfied (evidence found)" if hit else "missing"
                if not hit:
                    out.append(finding(CAP, "medium", f"Requirement not implemented: {r['text']}", None, None, f"no match for /{r['pattern']}/", "verified", "Implement it"))
        row["evidence"] = row["evidence"][:10]
        matrix.append(row)
    allowed = data.get("allowed_dependencies")
    if allowed is not None:
        ext = {m for ms in ctx.graph.external.values() for m in ms}
        import sys
        extra = sorted(m for m in ext - set(allowed) - set(sys.stdlib_module_names))
        for m in extra:
            out.append(finding(CAP, "medium", f"Unrequested dependency '{m}'", None, None, "not in allowed_dependencies", "verified", "Confirm with the developer"))
    h = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    changed = ctx.store.kv_get("intent_hash") not in (None, h)
    ctx.store.kv_put("intent_hash", h)
    return result(CAP, "verified", f"{sum(m['status'].startswith('satisfied') for m in matrix)}/{len(matrix)} satisfied; "
                  f"{len(questions)} need semantic review." + (" Requirements changed since last run." if changed else ""),
                  out, matrix=matrix, questions_for_host_ai=questions, spec_file=name, requirements_changed=changed,
                  note="'satisfied (evidence found)' means matching code exists, not that it is functionally verified.")
