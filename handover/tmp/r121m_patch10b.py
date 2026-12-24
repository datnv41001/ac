# r121m_patch10b.py — run 121: repair of patch 10 (the checkpoint says «`enabled` 1, `active` ở đầu lượt …» without the words
# «trạng thái»; my anchor had them). Applied once, marker file.
import pathlib, sys
T = pathlib.Path(__file__).resolve().parent
MARK = T / "r121m-patch10b.done"
if MARK.exists():
    print("marker present: nothing done"); sys.exit(0)
path = T / "r121.py"
text = path.read_bytes().decode("utf-8")
pairs = [
    ("f\"Lịch: ứng dụng báo `enabled` {ENOLD.group(1)}, trạng thái `{ACTIVE.group(1)}` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi\")",
     "f\"Lịch: ứng dụng báo `enabled` {ENOLD.group(1)}, `{ACTIVE.group(1)}` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi\")"),
    ("f\"Lịch: ứng dụng báo `enabled` {EN}, trạng thái `{STATUS}` ở đầu lượt {RUN}, trước đó `{ACTIVE.group(1)}` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi\"),",
     "f\"Lịch: ứng dụng báo `enabled` {EN}, `{STATUS}` ở đầu lượt {RUN}, trước đó `{ACTIVE.group(1)}` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi\"),"),
]
for old, new in pairs:
    assert text.count(old) == 1, (text.count(old), old[:60])
    text = text.replace(old, new)
path.write_bytes(text.encode("utf-8"))
MARK.write_text("patch 10b applied: the checkpoint's schedule sentence has no «trạng thái»\n", encoding="utf-8")
print("patch 10b applied")
