"""Run 100: the measurement of the journey (stages, shots, readings) was fetched from the steps dict instead of the dict that holds it.
Usage: r100_patch2.py <r100.py>"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
old = 'STEP = c.fact(steps=OBS["steps"], stages=len({s.split("-")[0] for s in shots}), shots=len(shots), readings=len(OBS["readings"]))["steps"]'
new = 'MEAS = c.fact(steps=OBS["steps"], stages=len({s.split("-")[0] for s in shots}), shots=len(shots), readings=len(OBS["readings"]))\nSTEP = MEAS["steps"]'
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
for key in ("stages", "shots", "readings"):
    assert s.count("STEP['" + key + "']") >= 1, key
    s = s.replace("STEP['" + key + "']", "MEAS['" + key + "']")
p.write_text(s, encoding="utf-8")
print("patched; MEAS uses:", s.count("MEAS['"), "| STEP keys left:", sorted(set(part.split("'")[0] for part in s.split("STEP['")[1:])))
