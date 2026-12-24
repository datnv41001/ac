"""Run 132 (main session): the agents-evidence tool was generated from run 131's (four agents); run 132 has ONE agent (the reader).
Exact-match patch: the role set and the plan of reports. Usage: r132m_fix_eagents.py"""
from pathlib import Path
p = Path(__file__).resolve().parent / "r132m_evidence_agents.py"
t = p.read_text(encoding="utf-8")
edits = [
    ('assert set(ROLES) == {"reader", "tests", "review", "records"}, list(ROLES)  # run 132: reader, tests, review facts, records',
     'assert set(ROLES) == {"reader"}, list(ROLES)  # run 132 has ONE subagent: the reader (the tests, the proofs and the records are the main session\'s own work)'),
    ('for role, name in (("reader", "read"), ("tests", "tests"), ("review", "review"), ("records", "records")):  # the reader\'s report is filed as agent-132-read.txt',
     'for role, name in (("reader", "read"),):  # the reader\'s report is filed as agent-132-read.txt'),
]
for old, new in edits:
    assert t.count(old) == 1, old[:60]
    t = t.replace(old, new)
p.write_text(t, encoding="utf-8", newline="\n")
print("patched r132m_evidence_agents.py")
