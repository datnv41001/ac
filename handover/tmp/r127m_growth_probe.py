"""Run 127 (main session, post-release, read-only): why are the growths of fields 10 and 11 one character longer in the real run than in
rehearsal 7? Prints the segments of run 127 of both ledgers with their lengths, and the filled JGREEN of both facts files."""
import json
import re
import subprocess
import sys
from pathlib import Path

W = Path(sys.argv[1])


def ledger(repo):
    out = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout
    return out.replace("\r\n", "\n").split("\n")


for name, repo, facts in (("REAL", W / "main", W / "evidence/AD-59/closing-facts-127.json"),
                          ("REH7", W / "tmp/r127-records-clone-7", W / "tmp/r127-agent-w/evidence/AD-59/closing-facts-127.json")):
    F = json.loads(facts.read_text(encoding="utf-8"))
    rows = ledger(repo)
    start = next(i for i, r in enumerate(rows) if r.startswith("### AD-59 · "))
    f11 = next(r for r in rows[start:] if r.startswith("| 11. "))
    f10 = next(r for r in rows[start:] if r.startswith("| 10. "))
    seg11 = f11[f11.rindex("Lượt 127: "):]
    seg10 = f10[f10.rindex("Tiến độ lượt 127 ("):]
    print(f"=== {name}: field10_len {F['field10_len']} | total_growth 10 {F['total_growth']['10']} 11 {F['total_growth']['11']} | grown 10 {F['grown']['10']} 11 {F['grown']['11']} | journeys {F['journeys']}")
    print(f"  field 11 segment of run 127 ({len(seg11)} chars): {seg11}")
    print(f"  field 10 segment of run 127 ({len(seg10)} chars): {seg10}")
