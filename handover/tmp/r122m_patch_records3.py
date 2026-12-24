# r122m_patch_records3.py — run 122 (main session): two small corrections found by reading the lockless rehearsal's preview
# (13:09): the sentence on the runs without a lock had parentheses inside parentheses («12:58 ngày 16/12/2026 (`BLOCKED`):
# (…) …»), and the fictitious cause of the rehearsal note carried a garbled phrase. Every replacement must match the number
# of times given (asserted). Applied once (a second call changes nothing). Usage: r122m_patch_records3.py
import pathlib
import shutil

T = pathlib.Path(__file__).resolve().parent
BEFORE = T / "r122m-original-before-patch3"
BEFORE.mkdir(exist_ok=True)


def patch(name, marker, replacements):
    path = T / name
    text = path.read_text(encoding="utf-8")
    if marker in text:
        print(f"{name}: already applied")
        return
    if not (BEFORE / name).exists():
        shutil.copyfile(path, BEFORE / name)
    for old, new, times in replacements:
        count = text.count(old)
        assert count == times, f"{name}: «{old[:60]}» found {count}, expected {times}"
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"patched {name}: {len(replacements)} replacements applied")


patch("r122.py", "note['at']}, {note['kind']}", [
    ('LOCKLESS_LIST = "; ".join(f"{note[\'at\']} ({note[\'kind\']}): {note[\'cause\']}"',
     'LOCKLESS_LIST = "; ".join(f"{note[\'at\']}, {note[\'kind\']}: {note[\'cause\']}"', 1),
])
patch("r122m_locknote.py", "dòng dựt của bản tập dượt", [
    ('"(đựt tập dượt) động cơ Docker Desktop xuống nên không lấy khóa"', '"(dòng dựt của bản tập dượt) động cơ Docker Desktop xuống nên không lấy khóa"', 1),
])
