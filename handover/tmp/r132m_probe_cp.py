"""Run 132 (main session): why does the spot check count «Lượt 132 thêm phép thử của phần hai `AD-61` ở `<code>`» ZERO times
in the checkpoint of the rehearsal ledger? Prints the code points around the place for both strings (read-only).
Usage: r132m_probe_cp.py <repo>"""
import json
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1])
led = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8").stdout
cp = next(r for r in led.split("\n") if r.startswith("**Checkpoint cho lượt kế"))
for needle in ("thêm phép thử của phần hai", "Lượt 132"):
    start = 0
    while True:
        i = cp.find(needle, start)
        if i < 0:
            break
        seg = cp[max(0, i - 12):i + 90]
        print(f"[{needle}] at {i}: {seg}")
        odd = [(k, hex(ord(ch))) for k, ch in enumerate(seg) if ord(ch) > 0x2000 and ch not in "«»–—’“…"]
        print("   non-ASCII beyond letters/punctuation:", odd[:12])
        start = i + 1
expected = "Lượt 132 thêm phép thử của phần hai `AD-61`"
print("expected found:", expected in cp, "| count of 'phần hai `AD-61`':", cp.count("phần hai `AD-61`"), "| count of 'Lượt 132 ':", cp.count("Lượt 132 "))
for m in __import__("re").finditer("Lượt 132", cp):
    i = m.start()
    print("after:", repr(cp[i:i + 70]))
