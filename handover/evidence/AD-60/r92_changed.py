"""Run 92: print the preview lines that hold the compacted fields 10 and 11, the sixth decision and every 'sáu quyết định'.
Usage: r92_changed.py <preview> <out>"""
import sys
from pathlib import Path

lines = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
keep = [l for l in lines if l.startswith("| 10. ") or l.startswith("| 11. ") or "sáu quyết định" in l or "Mỗi phần của `AD-60` đóng bằng" in l]
Path(sys.argv[2]).write_text("\n\n".join(keep) + "\n", encoding="utf-8")
print("lines kept:", len(keep))
