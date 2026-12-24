"""Run 131 (main session): follow-up read-only checks after the anchor check (texts against the assertions of r131.py,
the carried clause of «Việc kế», the mutant names of the driver). Prints only.
Usage: r131m_check_r131b.py <W>"""
import json
import re
import subprocess
import sys
from pathlib import Path

W = Path(sys.argv[1]); T = W / "tmp"; REPO = W / "main"


def p(*a):
    print(" ".join(str(x) for x in a)[:1400])


led = subprocess.run(["git", "-C", str(REPO), "show", "88b5a33:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, check=True).stdout.decode("utf-8").replace("\r\n", "\n")
L = led.split("\n")
tx = json.loads((T / "r131-texts.json").read_text(encoding="utf-8"))
rv = json.loads((T / "r131-review-facts.json").read_text(encoding="utf-8"))
p("review_next", rv.get("review_next"), "| review_later", rv.get("review_later"), "| ra32_later", rv.get("ra32_later"), "| this_run", rv.get("this_run"), "| next_run", rv.get("next_run"))

p("\n--- scope sentence asserted by r131.py L323:", "Chiến lược đã ghi ở lần rà 32 lần thứ tư (cùng lượt này, ở mục 9)." in tx["review16"]["scope"])
p("--- heading:", tx["review16"]["heading"])
p("--- scope (first 420):", tx["review16"]["scope"][:420])
for i, pt in enumerate(tx["review16"]["points"], 1):
    p(f"--- point {i} starts {pt[:14]!r} len {len(pt)}; one line: {chr(10) not in pt}")

p("\n--- checkpoint_notes (item):", tx["checkpoint_notes"])
p("\n--- checkpoint_notes_noitem:", tx["checkpoint_notes_noitem"])
for k in ("journal", "journal_noitem", "checkpoint_notes_noitem"):
    ph = sorted(set(re.findall(r"\{[^{}]*\}", tx[k])))
    p(f"\n--- {k}: {len(ph)} distinct placeholders: {ph}")
for k in ("journal_noitem", "checkpoint_notes_noitem"):
    for m in re.finditer(r"[^.;]*(?:sẵn sàng|chưa có|không có commit|không commit)[^.;]*[.;]", tx[k]):
        p(f"--- {k} reason fragment: {m.group(0).strip()[:420]!r}")

vk = L[15]
p("\n--- «Việc kế» count of «đóng ở mức L3 trong lab ở lượt 114»:", vk.count("đóng ở mức L3 trong lab ở lượt 114"), "| «114»:", vk.count("114"), "| «15:21 ngày 13/12/2026»:", vk.count("15:21 ngày 13/12/2026"))
for m in re.finditer(r"đóng ở mức L3 trong lab ở lượt 114", vk):
    p("    at", m.start(), ":", vk[max(0, m.start() - 90):m.start() + 150])
p("--- «Hạng mục đang làm» count «mục tiêu SQLite»:", L[14].count("mục tiêu SQLite"), "| checkpoint «r78.py»:", L[38].count("r78.py"), "| other row with r78.py:", [i for i, r in enumerate(L) if "r78.py" in r])
p("--- «Lịch» count «sau một lượt liên tiếp báo tạm dừng»:", L[17].count("sau một lượt liên tiếp báo tạm dừng"))

drv = (T / "q131_mutate.py").read_text(encoding="utf-8").split("\n")
p("\n--- driver: the mutant specifications")
for i, r in enumerate(drv):
    if re.search(r"without|overwrite|guard", r) and ("(" in r) and not r.strip().startswith("#"):
        p(f"  L{i + 1}: {r.strip()[:300]}")
p("--- driver: lines 150-170")
for i in range(149, min(170, len(drv))):
    p(f"  L{i + 1}: {drv[i][:220]}")
