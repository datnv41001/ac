"""Inventory of test functions that are candidates for the eight mandatory negative tests.
Usage: r20_inventory.py <repo> <out json> [show]"""
import json
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
SHOW = int(sys.argv[3]) if len(sys.argv) > 3 else 0
DEF = re.compile(r"^\s*(?:async\s+)?def\s+(test_\w+)", re.M)
tests = {}
for path in sorted(repo.rglob("*.py")):
    rel = path.relative_to(repo).as_posix()
    if not (rel.startswith("tests/") or "/tests/" in rel) or ".dev-mailbox" in rel or "/node_modules/" in rel:
        continue
    names = DEF.findall(path.read_text(encoding="utf-8", errors="replace"))
    if names:
        tests[rel] = names
GROUPS = {
    1: r"tenant|brand|rls|isolat|cross|foreign|other",
    2: r"client|reviewer|customer|agency",
    3: r"tenant|brand|session|scope|idor|forg|override|body|mismatch|spoof",
    4: r"tool|agent|writer|worker|prompt|instruction|policy|role|scope|budget|approv|grant|permission|read_only|readonly|forbid|refus",
    5: r"webhook|replay|idempot|duplicat|dedup|receipt|side_effect|external|egress|outbound",
    6: r"revok|suspend|budget|quota|expired|fail|closed|disabled|forbid|denied|401|403|409|410|419",
    7: r"inject|untrusted|malicious|research|page|content|instruction|prompt",
    8: r"secret|redact|leak|log|trace|error|pii|password|token|response",
}
result = {"files": len(tests), "functions": sum(len(v) for v in tests.values()), "groups": {}}
print("test files", result["files"], "test functions", result["functions"])
for number, pattern in GROUPS.items():
    rx = re.compile(pattern, re.I)
    hits = [(f, n) for f, names in tests.items() for n in names if rx.search(n) or rx.search(f.rsplit("/", 1)[-1])]
    result["groups"][number] = hits
    print(f"== group {number}: {len(hits)} candidates in {len({f for f, _ in hits})} files")
    if SHOW:
        for f, n in hits[:SHOW]:
            print(f"   {f}::{n}")
out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
print("wrote", out.name)
