"""Run 79: the sheet of AD-56 learns, before the second code change, of the defect the race branch of the receiver carries on
PostgreSQL (field 10). The status codes come from the lab log of the first run after the first change.
Usage: r79_sheet2.py <repo> <W> [--write]"""
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

c = Closing(repo, W, "--write" not in sys.argv, "r79t")
h = c._line("### AD-56 · ")
e = next(k for k in range(h + 1, len(c.rows)) if c.rows[k].startswith(("### ", "## ")))
c.trusted.update(m.group(0).replace(" ", "") for row in c.rows[h:e] for m in NUMBER.finditer(row))
lab = c.log("AD-56d-webhooks2-lab.log")
assert "1 failed, 9 passed, 1 skipped" in lab and "webhook_events_pkey" in lab and "ObjectDeletedError" in lab, lab[-300:]
assert 'File "C:\\Users\\PC\\Documents\\Codex\\2026-11-23\\o\\outputs\\AMC-STRATEGY-PROVENANCE-01\\main\\app\\webhooks.py", line 244, in accept' in lab
F = c.fact(run=79, status=[500, 200, 409], branch="ObjectDeletedError", lock="0c931a4d9456")
BRIEF = (
    f"Lượt {F['run']} (00:18 ngày 14/12/2026), cũng ghi trước khi sửa mã: phép thử hồi quy gặp trùng khóa chính trên lab (mã ghim cố định còn sót từ lần chạy đỏ) và lộ ra lỗi thứ hai "
    "ở nhánh «cùng một sự kiện tới hai lần đồng thời» của bộ nhận: trên PostgreSQL nhánh này trả "
    f"{F['status'][0]} thay vì {F['status'][1]}, vì sau `rollback()` nó đọc lại `endpoint.id` và `tenant_id` của một đối tượng đã hết hạn trong giao dịch đã mất chứng minh của bộ nhận "
    f"(`{F['branch']}`), rồi đọc `first_result` sau `commit()`. Sửa: đọc mã điểm nhận và mã tenant vào biến trước khi chèn, đọc câu trả lời của dòng thắng trước khi commit; "
    f"thêm phép thử chỉ cho PostgreSQL, kèm đối thủ chèn qua kết nối khác đúng lúc tra trước khi chèn (thắng cùng digest thì nhận câu trả lời của dòng thắng, khác digest thì {F['status'][2]}), "
    f"chạy đỏ trước, xanh sau. Fingerprint sau sửa thứ nhất: `{F['lock']}`. Lần chạy đầu sau sửa thứ nhất có một lỗi trên lab do chính phép thử (mã cố định), ghi ở trường 11."
)
c.brief("### AD-56 · ", "10. Acceptance criteria", BRIEF)
print(c.write())
