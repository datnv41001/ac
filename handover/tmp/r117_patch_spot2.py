"""Run 117: the spot check counted two repaired phrases in the WHOLE ledger; the «Lượt trước» row of this run quotes both phrases
when it names the repairs, so the count was 2. The check now counts inside the two rows that were repaired.
Usage: r117_patch_spot2.py <path of tmp/r117_spotcheck.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8")
old = 'led.count("Chưa có người chấm.") == 1 and led.count("không tự tạo lịch mới") == 1'
new = (r'next(r for r in led.split("\n") if r.startswith("| Chất lượng đầu ra |")).count("Chưa có người chấm.") == 1 '
       r'and next(r for r in led.split("\n") if r.startswith("**Checkpoint cho lượt kế")).count("không tự tạo lịch mới") == 1')
assert text.count(old) == 1, text.count(old)
text = text.replace(old, new)
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print("spot check patched: the two phrases are counted inside their rows")
