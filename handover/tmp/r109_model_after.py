"""Run 109: measure the model calls of the run for the «after» file (read-only listing of the amc-auto containers; prints no URL, no DSN).
The model container amc-auto-model is not used by this run: when it is neither present nor running, no call was made or possible.
Usage: r109_model_after.py <W>"""
import subprocess
import sys
import time
from pathlib import Path

W = Path(sys.argv[1])
listing = subprocess.run(["docker", "ps", "-a", "--filter", "name=amc-auto", "--format", "{{.Names}}\t{{.State}}"], capture_output=True, text=True, check=True).stdout
rows = [line.split("\t") for line in listing.strip().split("\n") if line.strip()]
others = [row for row in rows if row[0] != "amc-auto-pg"]
found = [row for row in others if row[0] == "amc-auto-model"]
running = [row for row in found if row[1].lower() == "running"]
before = (W / "logs" / "AD-60p-model-before.txt").read_text(encoding="utf-8")
assert "model calls after: 0 (the model container amc-auto-model is not running in this run" in before, before[:120]
if not found or not running:
    text = (f"model calls after: 0 (the model container amc-auto-model is not running in this run: {len(found)} found and {len(running)} running among the amc-auto containers "
            f"besides amc-auto-pg ({len(others)} other amc-auto containers listed), so no call was made or possible; measured at {time.strftime('%H:%M:%S')} before the records are written)")
else:
    text = f"model calls after: UNKNOWN (the model container amc-auto-model is running: count its calls through the ledger's tool before writing the records); measured at {time.strftime('%H:%M:%S')}"
(W / "logs" / "AD-60p-model-after.txt").write_text(text + "\n", encoding="utf-8", newline="\n")
print(text)
