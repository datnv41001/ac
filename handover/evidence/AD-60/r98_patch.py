import sys
from pathlib import Path
p = Path(sys.argv[1]); t = p.read_text(encoding="utf-8")
a = t.index('    f"| {re.search(')
b = t.index('.group(1)}, {LOCK} đến {AT} | {ITEM} |', a) + len('.group(1)}, {LOCK} đến {AT} | {ITEM} |')
t = t[:a] + '    f"| {LOCKDATE}, {LOCK} đến {AT} | {ITEM} |' + t[b:]
anchor = 'LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]'
assert t.count(anchor) == 1
t = t.replace(anchor, anchor + '\nLOCKDATE = c.fact(lock_date=re.search(r"started=(\d{4}-\d\d-\d\d)T", c.log(f"{PREFIX}-lock.txt")).group(1))["lock_date"]')
p.write_text(t, encoding="utf-8"); print("patched")
