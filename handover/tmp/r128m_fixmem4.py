"""Run 128 (main session): three last fixes of tmp/r128m_memory_patch.py after the second rehearsal read (exact replacements, counts asserted):
the date order of the previous measurement (the ledger writes dd/mm/yyyy), one unbalanced parenthesis of the journeys limit, and the
redundant lead of the limit phrase. Usage: r128m_fixmem4.py <tmp dir>"""
import sys
from pathlib import Path
p = Path(sys.argv[1]) / "r128m_memory_patch.py"
text = p.read_text(encoding="utf-8")
PAIRS = [
    ("""PREVTXT = (f"run 113 on {_pm.group(3).split('/')[1]}/{_pm.group(3).split('/')[0]} (tree `{_pm.group(4)}`)""",
     """PREVTXT = (f"run 113 on {_pm.group(3)} (tree `{_pm.group(4)}`)"""),
    ("""J_LIMIT = (f"all contrast audits of the shared accessibility helper in journeys of OTHER modules: {len(J_OLD_RED)} red already in run 113 \"""",
     """J_LIMIT = (f"{len(J_OLD_RED)} red already in run 113 \""""),
    ("""           + (f" and {len(J_NEW)} NEW since run 113 ({NAMES(J_NEW)})" if J_NEW else "") + ")") if J["failed"] and J["audit_red"] == J["failed"] else \\""",
     """           + (f" and {len(J_NEW)} NEW since run 113 ({NAMES(J_NEW)})" if J_NEW else "")) if J["failed"] and J["audit_red"] == J["failed"] else \\"""),
    ("""    J_VERDICT = f"{J['passed']} passed, {J['skipped']} skipped, {J['failed']} failed ({J_LIMIT})\"""",
     """    J_VERDICT = f"{J['passed']} passed, {J['skipped']} skipped, {J['failed']} failed — contrast audits of the shared accessibility helper in journeys of other modules: {J_LIMIT}\""""),
]
for old, new in PAIRS:
    assert text.count(old) == 1, (old[:80], text.count(old))
    text = text.replace(old, new)
p.write_text(text, encoding="utf-8", newline="\n")
print("memory patch fixed:", len(PAIRS), "replacement(s)")
