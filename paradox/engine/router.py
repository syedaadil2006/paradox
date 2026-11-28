"""Deterministic intent routing: pick the minimum capability set before any AI is involved."""
import re

ROUTES = [
    ("reality", r"fake|placeholder|stub|mock|dummy|button|doesn'?t work|not work|incomplete|todo|hardcoded"),
    ("security", r"secur|vuln|inject|xss|csrf|secret|credential|password|access control|exploit"),
    ("impact", r"impact|ripple|butterfly|what (breaks|happens) if (i|we) change|affected|blast radius"),
    ("afterlife", r"remov(e|al)|delete (the )?feature|sunset|deprecat|afterlife"),
    ("collision", r"collid|conflict|clash|together|interfer|duplicate route"),
    ("future", r"future bug|scale|million|growth|performance|edge case|boundary|overflow|y2038|fuzz"),
    ("assumptions", r"assum|what if .* (empty|fail|missing|offline)|idempot"),
    ("extinction", r"dependenc|library (disappear|dies|abandon)|provider|vendor|lock-?in|extinct"),
    ("disaster", r"disaster|outage|crash|resilien|recover(y)? from|downtime|chaos|fault"),
    ("intent", r"requirement|spec|intent|acceptance|scope creep|did (it|the ai) do what"),
    ("restore", r"revert|undo|restore|roll ?back|time machine"),
    ("recover", r"abandon|resurrect|won'?t start|doesn'?t start|old project|revive|broken project"),
    ("mutate", r"mutat|test (suite )?(quality|weak|strength)"),
    ("parallel", r"compare (implementations|approaches|strategies)|which approach|alternatives|parallel"),
    ("memory", r"mistake|lesson|remember|again"),
    ("tokens", r"token|cost|budget|usage"),
]


def route(text):
    t = text.lower()
    caps = [c for c, rx in ROUTES if re.search(rx, t)]
    return {"capabilities": caps[:3], "deterministic": bool(caps),
            "note": None if caps else "No deterministic match: ask the host agent to choose from `paradox --help`."}
