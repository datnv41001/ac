"""Run 110: line-ending census of the three documents in the working tree and in HEAD (bytes, no decoding).
Usage: r110_eol.py <repo>"""
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1])
for name in ("docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"):
    now = (repo / name).read_bytes()
    head = subprocess.run(["git", "-C", str(repo), "show", f"HEAD:{name}"], capture_output=True, check=True).stdout
    for label, data in (("now", now), ("HEAD", head)):
        crlf = data.count(b"\r\n")
        print(f"{name} {label}: lines {data.count(b'\\n')}, CRLF {crlf}, bare LF {data.count(b'\\n') - crlf}, bare CR {data.count(b'\\r') - crlf}, bytes {len(data)}")
