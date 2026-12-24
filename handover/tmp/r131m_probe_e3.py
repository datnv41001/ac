"""Run 131 (main session, post-release): the three claims the evidence tool's summary makes about the reader's findings, checked
against the ledger and the archive at HEAD by command (counts and the sentences around the anchors only).
Usage: r131m_probe_e3.py <repo>"""
import re
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1])


def show(path):
    return subprocess.run(["git", "-C", str(repo), "show", f"HEAD:{path}"], capture_output=True, encoding="utf-8", check=True).stdout


led, arc = show("docs/AMC-AUTO-DEV-LEDGER.md"), show("docs/AMC-AUTO-DEV-ARCHIVE.md")
print("1. «1755» in the ledger: %d occurrence(s); «1394»: %d" % (led.count("1755"), led.count("1394")))
for m in re.finditer(r"1755", led):
    line = led[:m.start()].count("\n") + 1
    print("   ledger L%d: …%s…" % (line, led[max(0, m.start() - 160):m.start() + 330].replace("\n", " ")))
print("2. «chưa chạy lại trên lab dựng lại» in the ledger: %d; in the archive: %d" % (led.count("chưa chạy lại trên lab dựng lại"), arc.count("chưa chạy lại trên lab dựng lại")))
for m in re.finditer(r"chưa chạy lại trên lab dựng lại", led):
    line = led[:m.start()].count("\n") + 1
    print("   ledger L%d: …%s…" % (line, led[max(0, m.start() - 260):m.start() + 120].replace("\n", " ")))
print("3. the run-128 end labels in part D and in the ledger:")
for m in re.finditer(r"đo ở lượt 128 \(([^)]*)\)", arc):
    line = arc[:m.start()].count("\n") + 1
    print("   archive L%d: (%s)" % (line, m.group(1)))
for m in re.finditer(r"04:56[^.;|]{0,80}", led):
    line = led[:m.start()].count("\n") + 1
    print("   ledger L%d: %s" % (line, m.group(0)))
print("4. the «Lịch» row of the ledger (first 900 chars):")
row = next((r for r in led.split("\n") if r.startswith("| Lịch |")), "")
print("   %s" % row[:900])
print("   … row length %d chars" % len(row))
print("5. «Chỉ báo, chưa sửa» count in the ledger: %d; does it name 1755 or 1394? %s / %s" % (led.count("Chỉ báo, chưa sửa"), "1755" in row or any("1755" in r for r in led.split("\n") if "Chỉ báo, chưa sửa" in r), "1394" in led))
