"""Update the brief of the M1 run in ledger section 8 after the full PostgreSQL run exposed a regression.

Usage: m1_brief_update.py <repo> <HEAD short>
"""

import subprocess
import sys
from pathlib import Path

REPO = Path(sys.argv[1])
HEAD = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short=8", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
assert HEAD == sys.argv[2], (HEAD, sys.argv[2])
path = REPO / "docs" / "AMC-AUTO-DEV-LEDGER.md"
with open(path, newline="") as handle:
    text = handle.read()
eol = "\r\n" if "\r\n" in text else "\n"
rows = text.split(eol)
start = next(i for i, line in enumerate(rows) if line.startswith("### M1 · Chốt milestone M1"))
end = next(i for i, line in enumerate(rows) if line.startswith("### Chưa có phiếu đang mở"))


def cell(row):
    return row.rstrip("\r").strip().strip("|").split("|")


def set_field(number, body):
    found = [i for i in range(start, end) if rows[i].startswith(f"| {number}. ")]
    assert len(found) == 1, (number, found)
    parts = cell(rows[found[0]])
    assert len(parts) == 2, parts
    rows[found[0]] = f"| {parts[0].strip()} | {body} |"


set_field(6, "Đã xong (1) báo cáo tám câu hỏi soạn sẵn, chưa ghi vì M1 chưa chốt; (2) đối chiếu điều lệ và ghi hạng mục mới; (3) chạy bộ mặc định có nhánh PostgreSQL "
            "(`AMC_TEST_PG=1`) trên lược đồ 27, đọc lại chuỗi truy nguồn trước và sau. Thêm trong lượt, sau khi bộ test lộ hồi quy: (4) sửa chính sách chèn "
            "`review_plan_context` của migration 027 (bản chia sẻ không có khối kế hoạch bị từ chối), ghi fingerprint, chạy lại các phép thử không đạt; (5) cập nhật mục 0, 7, 8, 9, 11, 12.")
set_field(7, "Không đổi mã dưới `app/` (kể cả mapping ORM); không gọi mô hình trực tiếp; không mở AD-25 trong lượt này; không chạy `tests/check_*`; không sửa phép thử "
             "chạy mã của revision lịch sử (ghi thành hạng mục mới); không sửa tiêu chí nghiệm thu; không chốt M1 trong lượt này.")
set_field(9, "Phần đọc: chỉ đọc tài liệu và lab. Phần sửa: chỉ tệp `migrations/027_review_plan_context.sql`, theo quy trình `auto_runtime_lock.py check` rồi `append`; áp dụng lại "
             "tệp này lên lab rồi mới chạy phép thử có adapter hoặc chia sẻ trên PostgreSQL. Token của khóa không ghi vào sổ. Ngân sách mô hình: 0 lần gọi trực tiếp; bộ test "
             "đã chạy không làm mô hình sinh lần nào (số khối `prompt eval time` không đổi, còn 33).")
set_field(10, "Chưa đạt: M1 chưa chốt trong lượt này vì bộ PostgreSQL đầy đủ lộ hồi quy của chính hạng mục AD-02. Tín hiệu tạm của lượt: hồi quy đã sửa và được kiểm lại "
              "trên PostgreSQL; số phép thử không đạt còn lại được nêu kèm nguyên nhân; việc còn thiếu có hạng mục ở mục 7.")
set_field(11, "Bộ mặc định có nhánh PostgreSQL (đã chạy: 21 lỗi). Sau khi sửa: chạy lại đích danh các phép thử không đạt và phép thử của chính sách này trên PostgreSQL lab; "
              "bộ mặc định (SQLite) trên cây cuối cùng; đọc lại chuỗi truy nguồn. Chưa chạy lại toàn bộ bộ PostgreSQL sau khi sửa: ghi rõ là chưa.")
set_field(14, "`$W/logs/M1-pg-full.log` và `M1-pg-full.xml`; `$W/logs/M1-hotfix-pg-targeted.log`; `$W/logs/M1-default-pytest.log`; `$W/evidence/M1/chain-before-pg.json`, "
              "`chain-after-pg.json`, `chain-after-fix.json`; `close-receipt.txt`.")
set_field(15, "Dừng khi lab không còn dùng được hoặc khi phép thử sau khi sửa vẫn không đạt: để hồi quy ở mục 11 với ưu tiên cao nhất. Hoàn nguyên chính sách bằng cách áp dụng "
              "lại tệp tại commit trước lượt. Bàn giao cho lượt kế: chạy lại bộ PostgreSQL đầy đủ rồi chốt M1.")
rows[end:end] = [
    "",
    "Ghi chú trong lượt (15:35). Bộ mặc định có nhánh PostgreSQL trên lược đồ 27 cho 21 phép thử không đạt trong 45 phút 29 giây. 18 lỗi do chính sách "
    "`review_plan_context` của migration 027: ORM ghi `None` của cột JSON thành JSON null (một scalar), nên `client_reviews.plan IS NULL` sai, toán tử `-` báo "
    "`cannot delete from scalar` và mọi lần chia sẻ tài liệu không có khối kế hoạch trả 500. 3 lỗi do phép thử chạy mã của một revision lịch sử, revision đó chỉ nhận lược "
    "đồ 25 hoặc 26 nên không khởi động được trên lược đồ 27. Quay về gốc: bộ mặc định (SQLite) không có chính sách PostgreSQL, phép thử nhắm tới ở lượt 13:13 chỉ đo hàm "
    "`plan_context`, và phép thử âm ở cấp SQL cho chính sách đã bị bỏ trống. Quyết định: sửa chính sách ngay trong lượt; ba phép thử lịch sử thành hạng mục mới; M1 chưa chốt.",
    "",
]
with open(path, "w", newline="") as handle:
    handle.write(eol.join(rows))
print("brief updated; note added before the empty-brief heading")
