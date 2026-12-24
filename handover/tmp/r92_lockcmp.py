"""Run 92: compare the real lock file with the masked copy made at run-begin, trying the copy's own layout. Prints flags only.
Usage: r92_lockcmp.py <real lock> <masked copy>"""
import sys
from pathlib import Path

real = Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()
copy = Path(sys.argv[2]).read_text(encoding="utf-8").splitlines()
items = {line.split("=", 1)[0]: line.split("=", 1)[1] for line in real if "=" in line}
masked = [f"{k}=<masked>" if k == "token" else f"{k}={v}" for k, v in items.items()]
joined = " ".join(masked)
joined_star = " ".join(f"{k}=***" if k == "token" else f"{k}={v}" for k, v in items.items())
print("copy lines:", len(copy), "| copy line 1 starts with 'run lock: ':", copy[0].startswith("run lock: "))
print("copy line 1 equals 'run lock: ' + lock lines joined by spaces (token=<masked>):", copy[0] == "run lock: " + joined)
print("same with token=***:", copy[0] == "run lock: " + joined_star)
print("copy line 1 contains item=<value> of the real lock:", f"item={items.get('item')}" in copy[0], "| started=<value> of the real lock:", f"started={items.get('started')}" in copy[0])
print("copy line 1 contains the real token value:", items.get("token", "\x00") in copy[0])
print("copy line 2 keys:", [seg.split("=", 1)[0] for seg in copy[1].split(" ") if "=" in seg] if len(copy) > 1 else None)
print("copy line 2 equals 'token=<masked>':", len(copy) > 1 and copy[1] == "token=<masked>", "| equals 'token=***':", len(copy) > 1 and copy[1] == "token=***")
print("real keys:", list(items), "| item:", items.get("item"), "| started:", items.get("started"))
