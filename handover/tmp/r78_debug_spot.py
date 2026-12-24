"""Run 78: why the spot check's measurement-row check fails — print each of its conditions from the committed archive.
Usage: r78_debug_spot.py <repo> <W>"""
import json
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
FACTS = json.loads((W / "evidence" / "AD-56" / "closing-facts-78.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (W / "logs" / "AD-56c-labels.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
DMY = f"{LABELS['DAY'][8:10]}/{LABELS['DAY'][5:7]}/{LABELS['DAY'][:4]}"
A = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
D, CODE, FP, AT = FACTS["default"], FACTS["code"], FACTS["fingerprint"], LABELS["AT"]
heads = [n for n, line in enumerate(A) if line.startswith("| Bộ test | Kết quả |")]
print("headers at", heads)
mt = heads[0]
first, second = A[mt + 2], A[mt + 3]
want = f"| Bộ mặc định trên SQLite, cây `{CODE}`, lượt {AT} ngày {DMY} | {D['passed'] + D['skipped']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua"
print("1a", first.startswith(want), "|", first[:150])
print("1b", f"`{FP}`" in first, "|", FP)
print("2a", second.startswith("| `tests/browser_webhooks.py` trên Chromium"), "|", second[:120])
print("2b", f"{FACTS['pictures']} tấm" in second, "| pictures", FACTS["pictures"], "|", "18 tấm" in second, "|", [second[max(0, n - 30):n + 12] for n in range(len(second)) if second.startswith("tấm", n)])
