"""Measure the model calls of a run for the «before» / «after» file (read-only listing of the amc-auto containers; prints no URL, no DSN).
Same measurement as r114_model.py and r115_model.py; the label is an argument since run 116 (r114_model.py wrote AD-60u-* whatever
the run and overwrote the model files of run 114 during run 115). The model container is not running in these runs, so no call was
made or possible.
Usage: r116_model.py <W> <before|after> <label>"""
import subprocess
import sys
import time
from pathlib import Path

W, role, label = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
assert role in ("before", "after") and label and "/" not in label and "\\" not in label, (role, label)
listing = subprocess.run(["docker", "ps", "-a", "--filter", "name=amc-auto", "--format", "{{.Names}}\t{{.State}}"], capture_output=True, text=True, check=True).stdout
rows = [line.split("\t") for line in listing.strip().split("\n") if line.strip()]
others = [row for row in rows if row[0] != "amc-auto-pg"]
found = [row for row in others if row[0] == "amc-auto-model"]
running = [row for row in found if row[1].lower() == "running"]
when = "at the start of the run" if role == "before" else "before the records are written"
if not found or not running:
    text = (f"model calls {role}: 0 (the model container amc-auto-model is not running in this run: {len(found)} found and {len(running)} running among the amc-auto containers "
            f"besides amc-auto-pg ({len(others)} other amc-auto containers listed), so no call was made or possible; measured at {time.strftime('%H:%M:%S')} {when})")
    code = 0
else:
    text = f"model calls {role}: UNKNOWN (the model container amc-auto-model is running: count its calls through the ledger's tool before writing the records); measured at {time.strftime('%H:%M:%S')} {when}"
    code = 1
(W / "logs" / f"{label}-model-{role}.txt").write_text(text + "\n", encoding="utf-8", newline="\n")
print(f"{label}-model-{role}.txt: {text[:60]}...")
sys.exit(code)
