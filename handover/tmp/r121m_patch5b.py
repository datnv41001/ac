# r121m_patch5b.py — run 121, main session: repair of patch 5's own fault in r121_evidence.py (the fallback count of the
# proven seeds lost one closing parenthesis; py_compile caught it). Applied once, marker file.
import pathlib, sys

T = pathlib.Path(__file__).resolve().parent
MARK = T / "r121m-patch5b.done"
if MARK.exists():
    print("marker present: nothing done")
    sys.exit(0)
path = T / "r121_evidence.py"
text = path.read_bytes().decode("utf-8")
old = 'if re.search(r"seed \\d+: [1-9]\\d* of \\d+ checks RED", text(p).strip().splitlines()[-1]))'
new = 'if re.search(r"seed \\d+: [1-9]\\d* of \\d+ checks RED", text(p).strip().splitlines()[-1])))'
assert text.count(old) == 1, text.count(old)
path.write_bytes(text.replace(old, new).encode("utf-8"))
MARK.write_text("patch 5b applied: one closing parenthesis in the seed count of r121_evidence.py\n", encoding="utf-8")
print("patch 5b applied")
