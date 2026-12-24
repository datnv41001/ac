"""Run 131 (main session): record the sha256 of tools AS READ IN FULL by the main session, with the read time, so that a later
change is detected by hash (a tool changed after the reading must be read again). Never typed: the list is the argument.
Usage: r131m_readhash.py <snapshot file> <tool>[@HH:MM] [<tool>[@HH:MM] ...]
A tool with @HH:MM is recorded only when its modification time is not later than that minute of TODAY (a tool of an earlier day
passes); a tool without a time is recorded as «time not declared»."""
import hashlib
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

out, T = Path(sys.argv[1]), Path(__file__).resolve().parent
rows = []
for spec in sys.argv[2:]:
    name, _, read = spec.partition("@")
    p = T / name
    assert p.is_file(), name
    mtime = p.stat().st_mtime
    stamp = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(mtime))
    if read:
        limit = (datetime.combine(datetime.now().date(), datetime.strptime(read, "%H:%M").time()) + timedelta(seconds=59)).timestamp()
        assert mtime <= limit, (name, "modified after the declared reading minute", stamp, read)
    rows.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {name}  (mtime {stamp}; read in full {read or 'time not declared'})")
with out.open("a", encoding="utf-8", newline="\n") as h:
    h.write(f"--- snapshot {time.strftime('%H:%M:%S')}\n" + "\n".join(rows) + "\n")
print(f"{len(rows)} tools recorded in {out.name}")
