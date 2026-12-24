import sys
from pathlib import Path
path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8")
old = '    verdict = "KILLED" if text.startswith("RED") else "SURVIVED" if text.startswith("stayed green") else "BROKEN"\n'
new = ('    verdict = ("KILLED" if text.startswith("RED") else "SURVIVED" if text.startswith("stayed green") else "SKIPPED" if code == 0 and not text else "BROKEN")\n')
assert text.count(old) == 1
path.write_bytes(text.replace(old, new).encode("utf-8"))
print("driver: a run that skipped (no lab) is named SKIPPED, not BROKEN")
