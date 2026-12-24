"""Run 81, before any code: the sheet of AD-58 grows by the design facts found while reading the closed commercial line. The
policies `sow_add` and `sow_revision_add` of AD-07 take a statement of work only from a staff member who is its author, so the
client's order cannot write the statement of work in the same request: a staff member writes it from the order in one step.
Usage: r81_sheet.py <repo> <W> [--dry]"""
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

c = Closing(repo, W, DRY, "r81s")
c.fact(run=81)
sow = (repo / "migrations" / "commercial" / "001_sow.sql").read_text(encoding="utf-8")
assert "AND author_id=current_setting('amc.user_id',true) AND current_revision=1" in sow and "AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'));" in sow
HEAD = "### AD-58 · "
# The three fields already carry numbers written by run 80; they are trusted as they stand, the lint covers the sentences added here.
start = c._line(HEAD)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
for existing in c.rows[start:end]:
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(existing))
AMEND = {
    "6. Scope": "Sửa ở lượt 81, trước khi viết mã (sau khi đọc chính sách dòng của phần đã đóng): đặt hàng của khách chỉ ghi một dòng đơn hàng trỏ về báo giá; "
                "SOW không được lập trong cùng yêu cầu đó vì chính sách chèn của AD-07 (`sow_add`, `sow_revision_add`) chỉ nhận SOW do nhân viên viết, với tác giả là chính người thao tác; "
                "thay vào đó nhân viên lập SOW từ đơn hàng bằng một thao tác («lập SOW»): giá bằng tổng báo giá, phạm vi gồm lời dẫn và các dòng, SOW nối với đơn hàng qua khóa yêu cầu "
                "có tiền tố `order:` và mã đơn hàng; lặp lại thao tác trả về cùng một SOW.",
    "8. Functional requirements": "Sửa ở lượt 81: dòng báo giá nhận thêm theo phiên bản (sửa một nháp là một phiên bản dòng mới; các phiên bản trước giữ nguyên; phiên bản hiện tại là "
                                   "`line_version` của báo giá); gửi báo giá chỉ được khi báo giá chuyển được thành SOW (phạm vi dựng từ lời dẫn và các dòng không quá giới hạn độ dài của SOW, "
                                   "tổng không quá giới hạn giá của SOW); thao tác «lập SOW từ đơn hàng» của nhân viên trả về cùng một SOW khi lặp lại.",
    "10. Acceptance criteria": "Sửa ở lượt 81: sau bước đặt hàng, chuỗi nghiệm thu là: một dòng đơn hàng trỏ về báo giá → nhân viên lập SOW từ đơn hàng → một SOW bản đầu tiên nối với đơn hàng "
                               "→ lặp lại thao tác lập SOW trả về cùng một SOW → khách ký SOW.",
}
for field, text in AMEND.items():
    assert "{" not in text, field
    c.brief(HEAD, field, text)
print(c.write())
