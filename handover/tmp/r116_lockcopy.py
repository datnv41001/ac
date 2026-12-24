"""Copy the lock file of a run to a log file with the token masked (the token is never printed). Label-free since run 116: the item
and the target path are arguments (the copies of earlier runs carried their run's item and refused or overwrote files of another label).
Usage: r116_lockcopy.py <lock file> <masked copy> <item>"""
import sys
from pathlib import Path

source, target, item = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
items = dict(line.split("=", 1) for line in source.read_text(encoding="utf-8").strip().splitlines() if "=" in line)
assert set(items) == {"item", "started", "token"} and items["item"] == item and len(items["token"]) >= 16, (sorted(items), items.get("item"))
target.write_text(f"item={items['item']}\nstarted={items['started']}\ntoken=<masked {len(items['token'])} chars>\n", encoding="utf-8", newline="\n")
print("lock copied with the token masked: item", items["item"], "started", items["started"], "->", target.name)
