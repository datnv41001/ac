"""Run 118: the memory bullet of run 118 says «None tokens» for the records agent (its usage file has no totals: the agent was
stopped). One replacement, asserted.
Usage: r118_memfix.py <memory dir>"""
import sys
from pathlib import Path

note = Path(sys.argv[1]) / "amc-project-location-and-env-caveats.md"
raw = note.read_bytes()
text = raw.decode("utf-8")
old = "records agent (None tokens, None tool uses; wrote `r118.py` and the scripts, rehearsed on its own clone; I patched `r118.py` by `r118_patch1.py` and `r118_lab.sh` by `r118_patch2.py` before the lock)"
new = "records agent STOPPED by me at my cutoff with its finished-mode rehearsal passed and its running-mode spot check still red (usage file has no totals; it wrote `r118.py` and the scripts); I then patched `r118.py` (`r118_patch1.py`, `3`, `5` to `12`, `14`), `r118_lab.sh` (`r118_patch2.py`), the spot check (`9` to `11`), the messages, the setup and the evidence tool, and rehearsed one whole finished-mode pass myself before the lock"
assert text.count(old) == 1, text.count(old)
note.write_bytes(text.replace(old, new).encode("utf-8"))
print("memory bullet: the stopped records agent is described as stopped")
