"""Run 110: five counted replacements in r110_spotcheck.py (each must hit exactly once). Usage: r110_patch_spot.py <spotcheck file>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
data = path.read_text(encoding="utf-8")
edits = [
    ("field 10 prefix keeps the space before the appended progress", "== field(LP, 10).rstrip()[:-2], \"\")", "== field(LP, 10)[:-2], \"\")"),
    ("field 15 prefix keeps the space before the appended handoff", "f15[:len(f15) - len(HAND)] == field(LP, 15).rstrip()[:-2]", "f15[:len(f15) - len(HAND)] == field(LP, 15)[:-2]"),
    ("caps measured against the records of the run before: total growth (sheet + records)", "g10 == F[\"grown\"][\"10\"] == 619 and g11 == F[\"grown\"][\"11\"] == 136", "g10 == F[\"total_growth\"][\"10\"] == 619 and g11 == F[\"total_growth\"][\"11\"] == 407"),
    ("archive: the three new rows sit anywhere (measure rows are inserted above the older ones)", "check(\"archive before the journal row of run 110 is the archive of run 109\", A[:A.index(j[0])].rstrip() == AP.rstrip() and A.count(j[0]) == 1)",
     "check(\"archive without the three new rows is the archive of run 109\", [line for line in A.split(\"\n\") if line not in (j[0], M1, M2)] == AP.split(\"\n\") and A.count(j[0]) == 1 and len(A.split(\"\n\")) == len(AP.split(\"\n\")) + 3)"),
    ("metadata path wrapped in Path", "json.loads((r\"C:\\Users", "json.loads(Path(r\"C:\\Users"),
    ("field 8 names the button without guillemets", "agent_3970fc18-d261-4336-a07e-81ef5dcc0b52\\metadata.json\").read_text(encoding=\"utf-8\"))", "agent_3970fc18-d261-4336-a07e-81ef5dcc0b52\\metadata.json\").read_text(encoding=\"utf-8\"))"),
]
# the last two edits touch the same line: apply as one replacement of the line head and tail
edits = edits[:4] + [
    ("metadata read through Path", "meta = json.loads((r\"C:", "meta = json.loads(Path(r\"C:"),
    ("metadata read through Path: closing parenthesis", "metadata.json\").read_text(encoding=\"utf-8\"))\n", "metadata.json\").read_text(encoding=\"utf-8\"))\n"),
    ("field 8 names the button without guillemets", "and \"«Rút lại»\" in f8, \"\")", "and \"rút lại\" in f8.lower(), \"\")"),
]
edits[5] = ("metadata read through Path: closing parenthesis", ".read_text(encoding=\"utf-8\"))\ncheck(\"reader metadata", ".read_text(encoding=\"utf-8\")))\ncheck(\"reader metadata")
for name, old, new in edits:
    assert data.count(old) == 1, (name, data.count(old))
    data = data.replace(old, new)
    print("patched:", name)
path.write_text(data, encoding="utf-8", newline="\n")
