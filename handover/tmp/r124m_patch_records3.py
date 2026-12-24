"""Run 124, main session: patch 3 of the spot check — rehearsal 3 (tmp/r124rec-reh-finished-3-real.log) wrote every repaired passage
right and its own new check was wrong: «Lượt trước» ends with «…báo hoạt động trở lại). |» (the closing parenthesis of the
parenthetical, then the full stop). Applied once (marker tmp/r124m-patch-records3.marker).
Usage: r124m_patch_records3.py <W tmp>"""
import sys
from pathlib import Path

T = Path(sys.argv[1])
MARK = T / "r124m-patch-records3.marker"
assert not MARK.exists(), "patch 3 was already applied"
p = T / "r124_spotcheck.py"
s = p.read_bytes().decode("utf-8").replace("\r\n", "\n")
old = 'prev_row.rstrip().endswith("liên tiếp báo hoạt động trở lại. |")'
new = 'prev_row.rstrip().endswith("liên tiếp báo hoạt động trở lại). |")'
assert s.count(old) == 1, s.count(old)
p.write_bytes(s.replace(old, new).replace("\n", "\r\n" if b"\r\n" in p.read_bytes() else "\n").encode("utf-8"))
MARK.write_text("patch 3 applied\n", encoding="utf-8")
print("patch 3 applied")
