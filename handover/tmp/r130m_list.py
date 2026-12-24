"""Run 130 (main session): list the files of run 130 under tmp (the records agent's tools and the main session's) with size and time.
Usage: r130m_list.py [prefix, default r130]"""
import sys
import time
from pathlib import Path
T = Path(__file__).resolve().parent
prefix = sys.argv[1] if len(sys.argv) > 1 else "r130"
rows = sorted(((p.stat().st_mtime, p) for p in T.glob(f"{prefix}*") if p.is_file()), key=lambda row: row[0])
for mtime, p in rows:
    print(f"{time.strftime('%H:%M:%S', time.localtime(mtime))}  {p.stat().st_size:>8}  {p.name}")
dirs = sorted(p.name for p in T.glob(f"{prefix}*") if p.is_dir())
print("folders:", " ".join(dirs))
