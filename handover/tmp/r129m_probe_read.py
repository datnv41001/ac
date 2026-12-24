"""Run 129 (main session): reads the outputs of the timing probe (tmp/r129m-probe-seq-<n>.json) and counts, per theme switch, how
often the IMMEDIATE audit failed and how often the audit after 1.5 s failed. Usage: r129m_probe_read.py <tmp dir>"""
import json
import sys
from pathlib import Path

T = Path(sys.argv[1])
runs = []
for path in sorted(T.glob("r129m-probe-seq-*.json")):
    data = json.loads(path.read_text(encoding="utf-8"))
    runs.append((path.name, data["runs"], data.get("browser")))
switches = {}
immediate_fail = settled_fail = total = 0
labels = set()
for name, rows, browser in runs:
    for row in rows:
        total += 1
        key = (row["width"], row["theme"])
        switches.setdefault(key, [0, 0])
        if row["immediate"]["failed"]:
            switches[key][0] += 1
            immediate_fail += 1
            for item in row["immediate"]["failed"]:
                labels.add((item["label"], item["color"], str(item.get("background")), round(item["ratio"], 2)))
        if row["after_1_5_s"]["failed"]:
            switches[key][1] += 1
            settled_fail += 1
print(f"probe runs {len(runs)} | browser {sorted({b for _, _, b in runs})} | captures {total} (width x theme x run)")
for key in sorted(switches):
    print(f"  width {key[0]} theme {key[1]:5}: immediate audit failed {switches[key][0]} time(s), audit after 1.5 s failed {switches[key][1]} time(s)")
print(f"IMMEDIATE failed {immediate_fail} of {total} | AFTER 1.5 s failed {settled_fail} of {total}")
print("failing elements (label, colour, background, ratio):", sorted(labels))
checked = {row["immediate"]["checked"] for _, rows, _ in runs for row in rows}
print("elements checked per audit:", sorted(checked))
