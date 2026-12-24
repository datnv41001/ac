"""Run 115: copy the lock file of this run to logs/AD-59a-lock.txt with the token masked (the token is never printed).
Usage: r115_lockcopy.py <lock file> <masked copy>"""
import sys
from pathlib import Path

source, target = Path(sys.argv[1]), Path(sys.argv[2])
items = dict(line.split("=", 1) for line in source.read_text(encoding="utf-8").strip().splitlines() if "=" in line)
assert set(items) == {"item", "started", "token"} and items["item"] == "AD-59" and len(items["token"]) >= 16, sorted(items)
target.write_text(f"item={items['item']}\nstarted={items['started']}\ntoken=<masked {len(items['token'])} chars>\n", encoding="utf-8", newline="\n")
print("lock copied with the token masked: item", items["item"], "started", items["started"])
