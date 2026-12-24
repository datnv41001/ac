# r121m_patch8.py — run 121, main session, patch 8 (applied once, marker file), after reading the previews of rehearsal 7
# (finished) and 3 (running): the sentence «Bắt đầu bằng» of the checkpoint named the tests commit without its noun
# («`0bef152` (trang), ở `<tree>`; phần ba chưa viết mã») — it now reads «phép thử và đột biến của phần hai ở `<tree>`».
import pathlib, sys

T = pathlib.Path(__file__).resolve().parent
MARK = T / "r121m-patch8.done"
if MARK.exists():
    print("marker present: nothing done")
    sys.exit(0)
path = T / "r121.py"
text = path.read_bytes().decode("utf-8")
old = "`0bef152` (trang), {PIECE}; phần ba chưa viết mã, khi viết sẽ thêm "
new = "`0bef152` (trang), phép thử và đột biến của phần hai {PIECE}; phần ba chưa viết mã, khi viết sẽ thêm "
assert text.count(old) == 1, text.count(old)
path.write_bytes(text.replace(old, new).encode("utf-8"))
MARK.write_text("patch 8 applied: the noun of the tests commit in the sentence «Bắt đầu bằng»\n", encoding="utf-8")
print("patch 8 applied")
