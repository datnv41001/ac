"""Run 106: write the masked copy of the lock file (item, start, token masked) and print only item and start.
Usage: r106_lockcopy.py <lock file> <out>"""
import sys
from pathlib import Path

lines = [line for line in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines() if line.strip()]
items = dict(line.split("=", 1) for line in lines if "=" in line)
assert set(items) == {"item", "started", "token"} and items["item"] == "AD-60" and len(items["token"]) >= 16, sorted(items)
Path(sys.argv[2]).write_text(f"item={items['item']}\nstarted={items['started']}\ntoken=<masked {len(items['token'])} chars>\n", encoding="utf-8", newline="\n")
print("lock copy written | item:", items["item"], "| started:", items["started"], "| token chars:", len(items["token"]))
