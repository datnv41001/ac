"""Run 114: positive side of the spot check. Copy the three committed record documents into a temporary folder, plant four errors
(the status of the item row, a counter, the duration of a risk row, the end of the journal row), run the spot check on the copies and
require that exactly the checks fed by the four seeds go red. Writes spotcheck-114-seeded.txt.
Usage: r114_seeded.py <repo> <W>"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E, T = W / "evidence" / "AD-60", W / "tmp"
F = json.loads((E / "closing-facts-114.json").read_text(encoding="utf-8"))
P = F["measure"]["pg"]
NAMES = ["docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"]
seed_dir = T / "r114-seeded"
if seed_dir.exists():
    for p in seed_dir.iterdir():
        p.unlink()
seed_dir.mkdir(exist_ok=True)
texts = {n: subprocess.run(["git", "-C", str(repo), "show", f"HEAD:{n}"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n") for n in NAMES}
led, arc, les = (texts[n] for n in NAMES)
SEED1 = "phiếu và thách thức phản biện ở lưu trữ phần E | DONE |"
item = [line for line in led.split("\n") if line.startswith("| AD-60 |")]
assert len(item) == 1 and item[0].count(SEED1) == 1, [i.count(SEED1) for i in item]
led = led.replace(item[0], item[0].replace(SEED1, SEED1.replace("| DONE |", "| IN_PROGRESS |"), 1), 1)
SEED2 = f"| Trong đó có tiến triển | {F['counters_after'][1]} |"
assert led.count(SEED2) == 1
led = led.replace(SEED2, f"| Trong đó có tiến triển | {F['counters_after'][1] - 1} |", 1)
SEED3 = f"mất khoảng {P['wall_minutes']} phút theo đồng hồ"
r1 = [line for line in led.split("\n") if line.startswith("| Bộ test đầy đủ trên PostgreSQL mất khoảng")]
assert len(r1) == 1 and r1[0].count(SEED3) == 1
led = led.replace(r1[0], r1[0].replace(SEED3, f"mất khoảng {P['wall_minutes'] + 1} phút theo đồng hồ", 1), 1)
SEED4 = "| Lượt 115: review quản trị lần thứ 14, rồi mở `AD-59` bằng phiếu 15 trường ở mục 8 trước khi viết mã |"
assert arc.count(SEED4) == 1, arc.count(SEED4)
arc = arc.replace(SEED4, "| Lượt 115: mở `AD-59` |", 1)
for n, text in zip(NAMES, (led, arc, les)):
    (seed_dir / Path(n).name).write_text(text, encoding="utf-8", newline="\n")
run = subprocess.run([sys.executable, "-X", "utf8", str(T / "r114_spotcheck.py"), str(repo), str(W), "--seeded", str(seed_dir)], capture_output=True, encoding="utf-8")
out = run.stdout + run.stderr
m = re.search(r": (\d+) ok, (\d+) red", out)
reds = re.findall(r"^RED   (.+?) \| ", out, re.M)
expected = ("item row is DONE with the closing", "items: 62 rows, 25 DONE, none IN_PROGRESS, 3 BLOCKED-OWNER", "counter Trong đó có tiến triển", "risk row of the full-suite duration", "journal row of this run: first row, six cells, both ends")
ok = m and int(m.group(2)) == len(expected) and len(reds) == len(expected) and sorted(reds) == sorted(expected) and "Traceback" not in out
result = [f"seeded copies in {seed_dir.name}: four errors planted (the item row set back to IN_PROGRESS, the counter of runs with progress, the duration of a risk row, the end of the journal row)",
          f"RESULT: seeded copies: {m.group(1) if m else '?'} ok, {m.group(2) if m else '?'} red = {len(expected)} checks, exactly those fed by the four seeds (the first seed feeds two checks): {bool(ok)}", "red checks:"] + [f"  - {r}" for r in reds]
if not ok:
    result.append(out[-1500:])
(E / "spotcheck-114-seeded.txt").write_text("\n".join(result) + "\n", encoding="utf-8", newline="\n")
print("\n".join(result[:2]))
sys.exit(0 if ok else 1)
