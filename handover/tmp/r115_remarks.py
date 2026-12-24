"""Run 115: check the three remarks of the ledger reader by command and write tmp/r115-remarks.json.
  R1  review cadence: ledger «Kế tiếp» says review 9 came after six runs with progress; the rule says eight.
  R2  the stall of run 114: «từ 16:05 tới 22:12 (366 phút theo hai lần đọc đồng hồ bằng lệnh)» — minute labels give 367.
  R3  rà 32 block of section 9: «31 lượt có tiến triển (lượt 66 đến 97) giữ khóa 1212 phút (20,2 giờ), trung bình 38».
Usage: r115_remarks.py <repo> <W>"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")


led, arc = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md").split("\n"), git("show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md").split("\n")
out = {}
# R1: the sentence of the ledger and the scope sentence of review 9 in the archive
knext = next(line for line in led if line.startswith("| Kế tiếp |"))
m1 = re.search(r"Lượt 74 \([^)]*\): review quản trị lần thứ 9 \([^)]*\)", knext)
h9 = next(n for n, line in enumerate(arc) if line.startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 9)"))
scope9 = next(line for line in arc[h9:h9 + 6] if line.startswith("Phạm vi:"))
out["R1"] = {"ledger_sentence": m1.group(0) if m1 else None, "review9_heading": arc[h9][:200], "review9_scope_head": scope9[:700],
             "explained_in_review9": "review này viết sau sáu vì sổ đã định ở lượt 66" in scope9}
# R2: the stall facts of run 114
F = json.loads((W / "evidence" / "AD-60" / "closing-facts-114.json").read_text(encoding="utf-8"))
stall = F["stall"]
m2 = re.search(r"phiên đứng từ (\d\d:\d\d) tới (\d\d:\d\d) \((\d+) phút theo hai lần đọc đồng hồ bằng lệnh\)", next(line for line in led if line.startswith("| Lượt trước |")))
out["R2"] = {"stall_facts": stall, "ledger_sentence": m2.group(0) if m2 else None}
# R3: minutes of runs 66..97 from the journal rows (first cell «day, HH:MM đến HH:MM»), runs mapped by their write time in «Kế tiếp»
segs = {int(a): b for a, b in re.findall(r"Lượt (\d+) \((\d\d:\d\d)\)", knext)}
rows = [(n, line) for n, line in enumerate(arc) if re.match(r"^\| 2026-12-\d\d, \d\d:\d\d đến \d\d:\d\d \| ", line)]
i97 = next(n for n, line in enumerate(arc) if re.match(r"^\| 2026-12-\d\d, \d\d:\d\d đến " + segs[97] + r" \| ", line))
i66 = next(n for n, line in enumerate(arc) if n > i97 and re.match(r"^\| 2026-12-\d\d, \d\d:\d\d đến " + segs[66] + r" \| ", line))
window = [line for line in arc[i97:i66 + 1] if re.match(r"^\| 2026-12-\d\d, \d\d:\d\d đến \d\d:\d\d \| ", line)]


def minutes(line):
    """Lock minutes written in the first cell; a row that crosses midnight (end before start) gets a day added."""
    a, b, c, d = (int(x) for x in re.match(r"^\| 2026-12-\d\d, (\d\d):(\d\d) đến (\d\d):(\d\d) \|", line).groups())
    value = (c * 60 + d) - (a * 60 + b)
    return value + 1440 if value < 0 else value


mins = [minutes(line) for line in window]
failed71 = [minutes(line) for line in window if "13:13" in line[:30]]
midnight_rows = sum(1 for line in window if re.match(r"^\| 2026-12-\d\d, 23:\d\d đến 00:\d\d \| ", line))
sentence3 = next(line for line in led if "lượt 66 đến 97" in line and "1212" in line)
m3 = re.search(r"31 lượt có tiến triển \(lượt 66 đến 97\) giữ khóa 1212 phút \(20,2 giờ\), trung bình 38", sentence3)
out["R3"] = {"rows_between_66_and_97": len(window), "sum_minutes": sum(mins), "minutes_per_run": mins, "failed_run_71_minutes": failed71, "rows_crossing_midnight": midnight_rows,
             "mean_over_all_rows": round(sum(mins) / len(mins), 1), "mean_over_rows_without_71": round((sum(mins) - sum(failed71)) / (len(mins) - len(failed71)), 1),
             "minutes_without_71": sum(mins) - sum(failed71), "sentence_found": bool(m3),
             "sentence_context": sentence3[max(0, m3.start() - 260):m3.end() + 260] if m3 else None, "runs_mapped": {r: segs[r] for r in (66, 71, 97)}}
(W / "tmp" / "r115-remarks.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=1))
