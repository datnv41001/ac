"""Run 115: clean five lines of r115.py that were written sloppily (each old line is matched by its exact content first).
Usage: r115_patch.py <r115.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
lines = path.read_text(encoding="utf-8").split("\n")
DROP = [
    'assert sorted(VV["item_commits"]) == sorted(VV["code"] * [""] + VV["item_commits"]) or True',
    'HDOLD = c.rows[c._line("| Hạng mục đang làm |")]',
]
SWAP = {
    'REPAIRS = c.fact(repairs=[SUBJ[REC108].count("schedule row of run 107 repaired"), SUBJ[REC109].count("label of run 98 repair"), 113])': [
        'REPAIRS = c.fact(repairs=[SUBJ[REC108].count("schedule row of run 107 repaired"), SUBJ[REC109].count("label of run 98 repair")])'],
    'assert REPAIRS["repairs"] == [1, 1, 113] and "8/8 đột biến trên lab bị bắt" in ROWS[2]["result"] if isinstance(ROWS[2]["result"], str) else True': [
        'assert REPAIRS["repairs"] == [1, 1], (REPAIRS, SUBJ[REC108][:120], SUBJ[REC109][:120])'],
    'MUT110 = "đột biến" in row110': ['assert "đột biến" not in row110, "run 110\'s row mentions mutations: adjust the text"'],
    'assert MUT110 is False, "run 110\'s row mentions mutations: adjust the text"': [],
    'c.fact(ra32_hours=RA["ra32_total"] / 60)': [],
}
out, hit = [], {k: 0 for k in DROP + list(SWAP)}
for line in lines:
    key = line.strip()
    if key in DROP:
        hit[key] += 1
        continue
    if key in SWAP:
        hit[key] += 1
        out += SWAP[key]
        continue
    out.append(line)
assert all(v == 1 for v in hit.values()), {k[:60]: v for k, v in hit.items() if v != 1}
old = next(l for l in out if l.startswith('assert led_row.endswith("| OPEN |")'))
new = 'assert led_row.endswith("| OPEN |"), led_row[-40:]'
assert out.count(old) == 1
out[out.index(old)] = new
path.write_text("\n".join(out), encoding="utf-8", newline="\n")
print(f"patched: dropped {len(DROP)}, swapped {sum(1 for v in SWAP.values() if v)}, lines {len(lines)} -> {len(out)}")
