"""Run 69, read-only: the SAA-05 row of the work breakdown (its acceptance signal, quoted by the module docs and the closing script)
and the head of the section 9 paragraph of the six criteria.
Usage: r69_signal.py <repo> <ledger> <out>"""
import sys
from pathlib import Path

repo, ledger, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
rows = (repo / "docs" / "AMC-WORK-BREAKDOWN.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
lines = [f"AMC-WORK-BREAKDOWN.md: {len(rows)} lines"]
for n, line in enumerate(rows, 1):
    if "SAA-05" in line:
        lines.append(f"{n}: " + line)
text = ledger.read_bytes().decode("utf-8")
start = text.index("**Tiêu chí của giai đoạn bốn module trong sandbox")
end = text.index("\n", start)
lines += ["", "=== section 9 paragraph ===", text[start:end]]
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("written", len(lines), "lines")
