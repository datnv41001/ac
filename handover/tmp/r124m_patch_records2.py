"""Run 124, main session: patch 2 of the records tools — rehearsal 2 (tmp/r124rec-reh-finished-2-real.log) stopped at the dry run with
«NUMBER NOT A FACT: 140,17»: the decimal-comma form of the scratch arm's seconds is now a fact. Applied once (marker
tmp/r124m-patch-records2.marker).  Usage: r124m_patch_records2.py <W tmp>"""
import sys
from pathlib import Path

T = Path(sys.argv[1])
MARK = T / "r124m-patch-records2.marker"
assert not MARK.exists(), "patch 2 was already applied"
p = T / "r124.py"
s = p.read_bytes().decode("utf-8").replace("\r\n", "\n")
old = "nhánh lab năm tệp trên cây cuối của bản sao mã `{SCARM.group(1)} đạt` ({SCARM.group(2).replace('.', ',')} s); "
new = "nhánh lab năm tệp trên cây cuối của bản sao mã `{SCARM.group(1)} đạt` ({c.fact(scratch_seconds=SCARM.group(2).replace('.', ','))['scratch_seconds']} s); "
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
p.write_bytes(s.replace("\n", "\r\n" if b"\r\n" in p.read_bytes() else "\n").encode("utf-8"))
MARK.write_text("patch 2 applied\n", encoding="utf-8")
print("patch 2 applied")
