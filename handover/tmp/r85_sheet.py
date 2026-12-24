"""Run 85, before code: extend AD-58 sheet fields 6, 8 and 10 for Part Two (contracts generated from signed SOWs, numbered annexes,
printable view), keeping the four owner questions intact and staying well within the review-10 cap for field 10.
Usage: r85_sheet.py <repo> <W> [--dry]"""
import re
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

c = Closing(repo, W, DRY, "r85s")
HEADING = "### AD-58 · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
for i in range(start, end):
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[i]))
c.fact(run=85, v=3, status=[200, 201, 404, 409, 422])
c.brief(HEADING, "6. Scope",
        "Mở rộng ở lượt 85 cho phần hai (hợp đồng và phụ lục trong sandbox): hợp đồng (`commercial_contracts`) lập từ một SOW đã ký có hiệu lực (chụp bản SOW, giá và phạm vi, kèm điều khoản và ngày hiệu lực, sinh bản in); phụ lục đánh số (`commercial_annexes`) gắn vào hợp đồng đang hiệu lực để điều chỉnh phạm vi và cộng/trừ giá, ghép vào bản in sau khi khách ký; giữ nguyên bốn câu hỏi chờ chủ dự án.")
c.brief(HEADING, "8. Functional requirements",
        "Phần hai (lượt 85, tiền tố `/api/tenants/<tenant_id>/commercial`): `POST`/`GET /contracts`, `GET`/`PUT /contracts/<id>` (sửa khi `draft` theo `base_digest`), `POST .../send`, `POST .../sign` (khách ký theo `digest` → `active`, lặp lại trả 200), `POST .../terminate`, `GET .../printable` (văn bản hợp đồng + phụ lục đã ký); `POST /contracts/<id>/annexes` (đánh số tuần tự trên hợp đồng `active`, trạng thái `sent`), `POST .../annexes/<aid>/sign` (khách ký theo `digest` → `signed`), `POST .../withdraw`. Hợp đồng nháp chưa gửi bị dừng (`sent_at` trống) ẩn với khách (404 và RLS).")
c.brief(HEADING, "10. Acceptance criteria",
        "Bổ sung lượt 85 cho phần hai: chuỗi hợp đồng từ SOW đã ký → gửi → khách ký (`active`) → phụ lục 1 (ký) và 2 (rút) → bản in ghép phụ lục đã ký → chấm dứt hợp đồng (chặn phụ lục mới); phép thử âm chéo tenant/khách, SQL thô RLS/trigger, audit, chèn đối thủ từng nhánh `except`, cổng khởi động mức 3.")
print(c.write())
