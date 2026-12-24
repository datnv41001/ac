"""Run 74, read-only: keys of the review facts file, the four item rows AD-57..AD-60, the AI cost row, and (from Git) the counter
«từ review 8» right after the records commit of the run that carried review 8, with the checkpoint line of that commit.
Usage: r74_probe2.py <repo> <facts.json> <out>"""
import json
import subprocess
import sys
from pathlib import Path

repo, facts, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
RV = json.loads(facts.read_text(encoding="utf-8"))
out_lines = [f"facts keys: {sorted(RV)}", f"rows_since_review8[0]: {RV['rows_since_review8'][0]}", f"sheets[0] keys: {sorted(RV['sheets'][0])} | {str(RV['sheets'][0])[:300]}",
             f"commit_kinds: {RV['commit_kinds']} | rec66: {RV.get('rec66')}"]
L = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
for prefix in ("| AD-57 |", "| AD-58 |", "| AD-59 |", "| AD-60 |"):
    hits = [line for line in L if line.startswith(prefix)]
    out_lines.append(f"{prefix} {len(hits)} rows | " + " || ".join(h[:520] for h in hits))
for prefix in ("| Chi phí AI |",):
    hits = [line for line in L if line.startswith(prefix)]
    out_lines.append(f"{prefix} {len(hits)} rows | " + " || ".join(h[:900] for h in hits))
old = subprocess.run(["git", "-C", str(repo), "show", "77d87e0:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
for line in old:
    if line.startswith(("| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất |", "| Lịch |")):
        out_lines.append("at 77d87e0 | " + line[:700])
cp = next((line for line in old if line.startswith("**Checkpoint cho lượt kế")), "")
k = cp.find("Việc ưu tiên:")
out_lines.append("at 77d87e0 checkpoint | " + cp[k:k + 900])
for line in old:
    if line.startswith("| Lượt có tiến triển từ review 8 gần nhất |") or line.startswith("| Lượt có tiến triển từ review 7"):
        out_lines.append("at 77d87e0 counter row | " + line)
Path(out).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
print(len(out_lines), "lines ->", out.name)
