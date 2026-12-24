"""Run 133 (main session): one line-reference correction in tmp/r133m_fix_closing.py — the no-item block of sheet field 5 starts
at the line of r132.py that opens c.brief (389), not at the next one. Usage: r133m_patch_fixtool2.py"""
from pathlib import Path

T = Path(__file__).resolve().parent
p = T / "r133m_fix_closing.py"
t = p.read_text(encoding="utf-8")
OLD = 'blk(390, 395, "f\\"Cập nhật ở lượt {RUN} ({AT} ngày {WDAY}): `main` giữ", '
NEW = 'blk(389, 395, \'c.brief(HEADING, "5. Current baseline commit",\', '
assert t.count(OLD) == 1, t.count(OLD)
t = t.replace(OLD, NEW)
p.write_text(t, encoding="utf-8", newline="\n")
compile(t, "fix", "exec")
print("patched: the no-item block of field 5 starts at line 389")
