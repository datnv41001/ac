"""Run 89 pre-code sheet update: finalize AD-57 field 8 with exact Part Two feature-flag route & validation details BEFORE writing code."""
import sys
from pathlib import Path

ledger = Path(sys.argv[1])
text = ledger.read_text(encoding="utf-8")
old = "Phần hai chốt chi tiết tuyến cờ tính năng trước khi viết mã phần hai. |"
new = (
    "Phần hai (chốt trước mã ở lượt 89): tuyến `/api/tenants/<tenant_id>/support/feature-flags`: "
    "`GET` danh sách và chi tiết (kèm lịch sử `seq` tăng dần) mở cho `viewer`+, `client_viewer` nhận 404 và 0 dòng RLS; "
    "`POST` lập cờ (`flag_key` `^[a-z][a-z0-9_.-]{1,63}$`, `description` tối đa 240, `enabled`, `reason` bắt buộc tối đa 400, trùng `flag_key` trả 409) "
    "và `PUT /<flag_id>` đổi trạng thái/mô tả theo `expected_version` kèm `reason` bắt buộc chỉ cho `admin`/`owner` (lệch phiên bản trả 409, `viewer`/`editor`/`client_viewer` nhận 404); "
    "mỗi thao tác ghi thêm 1 dòng lịch sử chỉ nhận thêm (`seq = version`) và 1 sự kiện audit. |"
)
assert text.count(old) == 1, text.count(old)
ledger.write_text(text.replace(old, new, 1), encoding="utf-8")
print("AD-57 field 8 updated before code")
