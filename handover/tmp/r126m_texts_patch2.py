"""Run 126 (main session): fills texts["luottruoc_repairs_intro"] with the counted repair of this run's ledger read (the head of
«Sàn test» named two files of a three-file commit). Idempotent.
Usage: r126m_texts_patch2.py <texts.json>"""
import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
data = json.loads(path.read_text(encoding="utf-8"))
NEW = ("Sửa trong lượt này nhờ bản đọc trọn sổ (mỗi chỗ một lệnh): đầu hiện tại của «Sàn test» liệt kê hai tệp — commit `13eddc9` đổi ba tệp, "
       "danh sách thêm tệp `migrations/registry-runtime.lock.json`. ")
if data["luottruoc_repairs_intro"] != NEW:
    data["luottruoc_repairs_intro"] = NEW
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("texts: the repair sentence is in luottruoc_repairs_intro")
else:
    print("texts: already patched")
