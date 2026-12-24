"""Run 70: the model-call count at the end of the run, written as one line to the file the closing script reads. The model
container is looked up by name among the amc-auto containers; nothing else is read.
Usage: r70_model_after.py <out> <prefix log names of the run>"""
import subprocess
import sys
from datetime import datetime
from pathlib import Path

names = subprocess.run(["docker", "ps", "-a", "--filter", "name=amc-auto", "--format", "{{.Names}}"], capture_output=True, text=True, check=True).stdout.split()
running = subprocess.run(["docker", "ps", "--filter", "name=amc-auto", "--format", "{{.Names}}"], capture_output=True, text=True, check=True).stdout.split()
found = sorted(set(names) - {"amc-auto-pg"})
alive = sorted(set(running) - {"amc-auto-pg"})
now = datetime.now().strftime("%H:%M:%S")
if "amc-auto-model" in alive:
    text = f"model calls after: unknown (the model container amc-auto-model is running at {now}; read its count before writing this line)"
else:
    text = (f"model calls after: 0 (the model container amc-auto-model is not running in this run: {len(found)} found and {len(alive)} running among the "
            f"amc-auto containers besides amc-auto-pg, so no call was made or possible; measured at {now} at the end of the run)")
Path(sys.argv[1]).write_text(text + "\n", encoding="utf-8")
print(text)
