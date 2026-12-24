"""Run 124 (main session): print the passages of the REHEARSAL ledger that the preview diff showed as suspicious.
Usage: r124m_see.py <repo at the rehearsal records commit>"""
import sys
from pathlib import Path

led = (Path(sys.argv[1]) / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")


def around(n, needle, before, after):
    at = led[n - 1].find(needle)
    print(f"--- L{n} len {len(led[n - 1])} | «{needle}» count {led[n - 1].count(needle)} at {at}")
    if at >= 0:
        print("…" + led[n - 1][max(0, at - before):at + after] + "…")


around(18, "trước đó", 60, 120)
around(21, "| Sàn test |", 0, 1750)
around(21, "Trước đó,", 20, 520)
around(21, "c4b02db", 60, 100)
around(39, "phần ba có mã ở", 0, 760)
around(39, "Bắt đầu bằng:", 0, 700)
around(17, "Ứng dụng báo lịch", 0, 80)
print("--- L405 parens", led[404].count("("), led[404].count(")"))
arc = (Path(sys.argv[1]) / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
print("--- archive line 581 head:", arc[580][:150])
for i, r in enumerate(arc):
    if r.startswith("| 17/12/2026 | AD-59: giữ ghi chú"):
        print("decision row at", i + 1, "|", r[:60])
