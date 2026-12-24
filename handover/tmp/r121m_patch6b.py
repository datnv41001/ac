# r121m_patch6b.py — run 121, main session: repair of patch 6's own fault in r121_spotcheck.py (the closing parenthesis of
# startswith was lost; py_compile caught it). Applied once, marker file.
import pathlib, sys

T = pathlib.Path(__file__).resolve().parent
MARK = T / "r121m-patch6b.done"
if MARK.exists():
    print("marker present: nothing done")
    sys.exit(0)
path = T / "r121_spotcheck.py"
text = path.read_bytes().decode("utf-8")
old = 'sum(1 for r in rows if r.startswith("| Mục tiêu AD-59 phần hai (bốn tệp phép thử của phần hai), SQLite rồi PostgreSQL lab, "\n'
new = 'sum(1 for r in rows if r.startswith("| Mục tiêu AD-59 phần hai (bốn tệp phép thử của phần hai), SQLite rồi PostgreSQL lab, ")\n'
assert text.count(old) == 1, text.count(old)
path.write_bytes(text.replace(old, new).encode("utf-8"))
MARK.write_text("patch 6b applied: one closing parenthesis in r121_spotcheck.py\n", encoding="utf-8")
print("patch 6b applied")
