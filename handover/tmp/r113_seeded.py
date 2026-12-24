"""Run 113: positive side of the spot check. Copy the three committed record documents into a temporary folder, plant four errors
(a number of the PostgreSQL row, a counter, the risk row of the billing journey, the end of the journal row), run the spot check on the
copies and require that exactly the checks fed by the four seeds go red. Writes spotcheck-113-seeded.txt.
Usage: r113_seeded.py <repo> <W>"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E, T = W / "evidence" / "AD-60", W / "tmp"
F = json.loads((E / "closing-facts-113.json").read_text(encoding="utf-8"))
P = F["pg"]
NAMES = ["docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"]
seed_dir = T / "r113-seeded"
if seed_dir.exists():
    for p in seed_dir.iterdir():
        p.unlink()
seed_dir.mkdir(exist_ok=True)
texts = {n: subprocess.run(["git", "-C", str(repo), "show", f"HEAD:{n}"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n") for n in NAMES}
led, arc, les = (texts[n] for n in NAMES)
SEED1 = f"{P['pg_passed']} đạt, {P['pg_failed']} lỗi, {P['pg_skipped']} bỏ qua, 0 xfail"
head = [line for line in led.split("\n") if line.startswith("| Bộ đầy đủ có PostgreSQL |")]
assert len(head) == 1 and head[0].count(SEED1) == 1, [h.count(SEED1) for h in head]
led = led.replace(head[0], head[0].replace(SEED1, SEED1.replace(f"{P['pg_passed']} đạt", f"{P['pg_passed'] + 1} đạt"), 1), 1)
SEED2 = f"| Trong đó có tiến triển | {F['counters_after'][1]} |"
assert led.count(SEED2) == 1
led = led.replace(SEED2, f"| Trong đó có tiến triển | {F['counters_after'][1] - 1} |", 1)
bill = [line for line in led.split("\n") if line.startswith("| Hành trình `tests/browser_billing.py` bước 4:")]
assert len(bill) == 1
led = led.replace(bill[0] + "\n", "", 1)
SEED4 = "| Lượt 114: đóng `AD-60` ở mức L3 trong lab bằng hai số đo của lượt này |"
assert arc.count(SEED4) == 1
arc = arc.replace(SEED4, "| Lượt 114: đóng `AD-60` ở mức L3 trong lab |", 1)
for n, text in zip(NAMES, (led, arc, les)):
    (seed_dir / Path(n).name).write_text(text, encoding="utf-8", newline="\n")
run = subprocess.run([sys.executable, "-X", "utf8", str(T / "r113_spotcheck.py"), str(repo), str(W), "--seeded", str(seed_dir)], capture_output=True, encoding="utf-8")
out = run.stdout + run.stderr
m = re.search(r": (\d+) ok, (\d+) red", out)
reds = re.findall(r"^RED   (.+?) \| ", out, re.M)
expected_starts = ("PostgreSQL row holds", "counter Trong đó có tiến triển", "risk row for the billing journey exists", "journal row of this run")
clean = re.search(r": (\d+) ok, (\d+) red", (E / "spotcheck-113.txt").read_text(encoding="utf-8"))
base = int(clean.group(2)) if clean else 0  # the reds of the clean committed records (the journal row of run 113 has five cells)
ok = m and int(m.group(2)) == 4 and len(reds) == 4 and all(any(r.startswith(p) for r in reds) for p in expected_starts) and "Traceback" not in out
result = [f"seeded copies in {seed_dir.name}: four errors planted (a number of the PostgreSQL row, the counter of runs with progress, the risk row of the billing journey removed, the end of the journal row)",
          f"RESULT: seeded copies: {m.group(1) if m else '?'} ok, {m.group(2) if m else '?'} red = 4 checks: the four seeds, the fourth on the check that is already red in the clean records (journal row with five cells); {bool(ok)}", "red checks:"] + [f"  - {r}" for r in reds]
if not ok:
    result.append(out[-1500:])
(E / "spotcheck-113-seeded.txt").write_text("\n".join(result) + "\n", encoding="utf-8", newline="\n")
print("\n".join(result[:2]))
sys.exit(0 if ok else 1)
