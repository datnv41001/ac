"""Run 131 (main session): sixth exact-match correction of the texts — the journal cell (both shapes) says plainly what
happened before the lock: the records-tools agent stopped in its rehearsal at 13:36:58 because the model's usage limit was
reached (server id 20261218143658 is UTC+8), the main session stalled in the same turn until after the reset (15:10:51 local),
no lock was held meanwhile, and the main session read, repaired and rehearsed the agent's tools itself.
Usage: r131m_texts_fix6.py <tmp dir>"""
import hashlib
import json
import sys
from pathlib import Path

T = Path(sys.argv[1])
TAIL = "Không gọi mô hình."
ADD = (" Tác tử công cụ chốt dừng giữa tập dượt lúc 13:37 vì hết hạn mức dùng của mô hình (phiên chính cũng bị đứng cho tới sau 15:10; "
       "không có khóa nào bị giữ trong lúc đó); phiên chính đọc trọn phần công cụ còn lại, sửa các chỗ sẽ gãy dưới khóa bằng script "
       "thay khớp chính xác (`tmp/r131m_fix_r131.py`, `tmp/r131m_fix_r131b.py`, `tmp/r131m_fix_r131c.py`), rồi tự tập dượt lại trên "
       "bản sao với log thật và các đường đỏ (`tmp/r131m_rehearse.sh`) trước khi lấy khóa.")
EDITS = {  # draft file -> text keys that end with the tail
    "r131m-texts-draft-2.json": ["journal", "checkpoint_notes"],
    "r131m-texts-draft-3.json": ["journal_noitem", "checkpoint_notes_noitem"],
}
done = []
for name, keys in EDITS.items():
    path = T / name
    data = json.loads(path.read_text(encoding="utf-8"))
    inner = data if isinstance(data, dict) and "journal" in data or "journal_noitem" in data else None
    assert inner is not None, (name, sorted(data)[:6])
    for k in keys:
        if k.startswith("checkpoint_notes"):
            continue  # the checkpoint stays short: the sentence belongs to the journal cell
        assert data[k].endswith(TAIL), (name, k, data[k][-40:])
        data[k] = data[k] + ADD
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    done.append(f"{name}: {', '.join(k for k in keys if k.startswith('journal'))}")
final = T / "r131-texts.json"
data = json.loads(final.read_text(encoding="utf-8"))
for k in ("journal", "journal_noitem"):
    assert data[k].endswith(TAIL) and ADD not in data[k], (k, data[k][-40:])
    data[k] = data[k] + ADD
final.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("drafts:", "; ".join(done))
print(f"r131-texts.json: journal and journal_noitem extended; sha256 {hashlib.sha256(final.read_bytes()).hexdigest()}")
