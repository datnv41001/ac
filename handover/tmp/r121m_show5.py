# r121m_show5.py — run 121: write the old (e10d011) and new (rehearsal 5 preview) forms of three checkpoint passages and
# two rows into a UTF-8 file for reading. Reading aid only.
import subprocess, sys
from pathlib import Path

repo, prev, preview, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
old = subprocess.run(["git", "-C", str(repo), "show", f"{prev}:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout
new = preview.read_text(encoding="utf-8")
NEEDLES = ["Bắt đầu bằng:", "rôi trang phần ba", "rồi phần ba (`004_payments.sql`)", "Lượt 120 (06:41)", "Lượt 119 (04:55)", "phần hai có mã ở", "phần hai đủ ở"]
with open(out, "w", encoding="utf-8", newline="\n") as h:
    for label, text in (("OLD (e10d011)", old), ("NEW (preview of rehearsal 5)", new)):
        for n in NEEDLES:
            i = text.find(n)
            if i < 0:
                h.write(f"##### {label} | {n!r}: no hit\n\n")
                continue
            after = 1500 if n in ("Bắt đầu bằng:", "rôi trang phần ba", "rồi phần ba (`004_payments.sql`)", "Lượt 120 (06:41)") else 700
            h.write(f"##### {label} | {n!r} @ {i} (of {text.count(n)} hits)\n…{text[max(0, i - 200):i + after]}…\n\n")
print("written", out, out.stat().st_size)
