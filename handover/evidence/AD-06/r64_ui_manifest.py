"""The hash list of the support desk screenshots and observations of run 64 (the shape of sha256sum).
Usage: r64_ui_manifest.py <folder> <out>"""
import hashlib
import sys
from pathlib import Path

folder, out = Path(sys.argv[1]), Path(sys.argv[2])
names = sorted(p.name for p in folder.iterdir() if p.is_file())
assert names and all(name.endswith((".png", ".json")) for name in names), names
out.write_text("".join(f"{hashlib.sha256((folder / name).read_bytes()).hexdigest()} *support-ui/{name}\n" for name in names), encoding="utf-8", newline="\n")
print(len(names), "files listed")
