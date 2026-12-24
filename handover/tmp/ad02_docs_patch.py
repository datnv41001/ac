"""Two wording updates for ad02_docs.py after reading decide_span and the customer edition schema."""

from pathlib import Path

import sys

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")

old_note = (
    "Chưa đọc: thân `decide_span`, `c3_customer_assets.schema`, cách lập ủy quyền "
    "\"\n    \"chuyên gia cho campaign có run thật.\")"
)
new_note = (
    "`decide_span` chỉ nhận câu `unresolved` của bản đang `submitted`, người trả lời không phải người tạo hay người sửa, "
    "ủy quyền được duyệt đúng `claim_type` của câu; nguồn chọn (`handle`) phải nằm trong trích dẫn của câu, mọi định tính của nguồn "
    "phải có trong văn bản câu, nguồn không có giá hay điều kiện áp dụng. Bản cho khách của workflow Strategy có hai nhóm "
    "`client_strategy` (target, decision, activation, next_decision) và `client_measurement` (hypothesis, conversion, method), đề xuất "
    "sẵn từ `c3_customer_assets.strategy`; trường `client_*` không được chỉ là một thực thể, `conversion` phải bằng nhãn hành động "
    "người mua. Chưa đọc: cách lập ủy quyền chuyên gia cho campaign có run thật; giao diện trang nhận của khách.\")"
)
assert text.count(old_note) == 1, text.count(old_note)
text = text.replace(old_note, new_note)

old_checkpoint = (
    "Chưa đọc: thân `decide_span` trong `app/c3_evidence_review.py`, \"\n    \"`c3_customer_assets.schema` và cách lập "
    "`studio-content-qualification` cho một campaign có run thật. Lab: hai container đang chạy.\")"
)
new_checkpoint = (
    "Chưa đọc: cách lập ủy quyền chuyên gia cho một campaign có run thật, và giao diện trang nhận của khách. "
    "Lab: hai container đang chạy.\")"
)
assert text.count(old_checkpoint) == 1, text.count(old_checkpoint)
text = text.replace(old_checkpoint, new_checkpoint)
path.write_text(text, encoding="utf-8", newline="")
print("updated")
