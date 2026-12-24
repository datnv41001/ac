"""Run 79: two lessons for the lessons file of the project, paid for by the closing of AD-56 (a browser journey that went red
on the order of two events with the same clock value, and a race branch that answered 500 on PostgreSQL). The ledger and the
archive are not touched.
Usage: r79_lessons.py <repo> <W> [--write]"""
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing  # noqa: E402

c = Closing(repo, W, "--write" not in sys.argv, "r79u")
assert not any(line.startswith("### AD-56 · ") for line in c.rows), "the sheet of AD-56 must already be in the archive"
c.fact(opened=56)
FIRST = ("Sắp xếp theo dấu giờ rồi theo mã ngẫu nhiên không giữ được thứ tự tới khi đồng hồ của máy chạy nhích từng bước vài miligiây: hai lần ghi liên tiếp có thể cùng dấu giờ và đổi chỗ "
         "(lượt đóng AD-56: hành trình Chromium đỏ một hàm, phép thử hồi quy ghim đồng hồ và mã thì đỏ trên cả hai nhánh). Trước khi khẳng định một thứ tự, đo độ phân giải của đồng hồ trên máy chạy; "
         "muốn giữ thứ tự tới thì đóng dấu mỗi dòng ngay sau dòng mới nhất của cùng một phạm vi, và chặn giá trị cần so trong phép thử để lần đỏ tái lập được.")
SECOND = ("Sau khi rollback, đối tượng ORM đã hết hạn: đọc thuộc tính của nó là một câu tra mới, trong một giao dịch đã mất các cài đặt theo giao dịch (chứng minh của tên hệ thống, mã điểm nhận), "
          "nên trên PostgreSQL có chính sách dòng câu tra đó không trả dòng và máy chủ trả lỗi (nhánh đua của bộ nhận webhook, chỉ lộ ra ở lượt đóng). Đọc vào biến thường mọi giá trị cần dùng sau khi ghi, "
          "trước khi ghi; đọc câu trả lời trước khi commit; mỗi nhánh `except` của một đường ghi cần một phép thử chèn đối thủ qua kết nối khác đúng lúc tra trước khi chèn. "
          "Phép thử ghim mã cố định sẽ va với dòng còn sót trong cơ sở dữ liệu lab, vốn không được dọn giữa các lần chạy: dùng tiền tố ngẫu nhiên mỗi lần chạy.")
c.lesson(FIRST)
c.lesson(SECOND)
print(c.write())
if "--write" in sys.argv:
    for line in FIRST, SECOND:
        print(line)
