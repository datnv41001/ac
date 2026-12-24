"""Compare the frozen set with the holdout. Read-only. Usage: ad35_sets.py <repo>"""
import json, sys
from pathlib import Path
root = Path(sys.argv[1])
holdout = json.loads((root / "tests/evaluation/c3/holdout-v1.json").read_text(encoding="utf-8"))
frozen = json.loads((root / "tests/evaluation/c3/qualification-v2.json").read_text(encoding="utf-8"))
by_id = {case["id"]: case for case in holdout["cases"]}
print("holdout version:", holdout.get("version"), "| frozen version:", frozen.get("version"), "| frozen scope:", frozen.get("scope"))
print("frozen cases:", [(case["id"], case["workflow"], case["persona"]) for case in frozen["cases"]])
inside = [case["id"] in by_id for case in frozen["cases"]]
print("frozen ids present in holdout:", inside)
same = [case["id"] in by_id and {k: v for k, v in case.items() if k != "evaluation_notes"} == {k: v for k, v in by_id[case["id"]].items() if k != "evaluation_notes"} for case in frozen["cases"]]
print("frozen content equal to holdout content (ignoring evaluation_notes):", same)
print("frozen keys:", sorted(frozen["cases"][0]))
wf3 = [case for case in holdout["cases"] if case["workflow"] == "WF-03"]
print("holdout WF-03 ids by persona:", {p: [c["id"] for c in wf3 if c["persona"] == p] for p in sorted({c["persona"] for c in wf3})})
print("distinct buyer/channel values in holdout WF-03:", sorted({c["channel"] for c in wf3}), "| units:", sorted({f["price"]["unit"] for c in wf3 for f in c["facts"] if f.get("price")}))
print("max lengths (objective, audience, product, wording0, qual0):", [max(len(x) for x in xs) for xs in ([c["objective"] for c in wf3], [c["audience"] for c in wf3], [c["product"] for c in wf3], [c["facts"][0]["wording"] for c in wf3], [c["facts"][0]["qualifiers"] for c in wf3])])
