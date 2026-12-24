"""Run 127 (main session): the sentences of the three documents that said the page does not show the note of a refund decision are
repaired in the same run as the page: docs/BILLING-OPERATIONS.md (L5, L73, L82, L98, L104, L106), docs/IMPLEMENTATION_STATUS.md (L7)
and docs/PR9-TRACEABILITY.md (L33). Every old span must occur exactly once on its line; the files keep their CRLF endings.
Idempotent: a second run refuses when the new sentence is already there.
Usage: r127m_patch_docs.py <repo>"""
import sys
from pathlib import Path

repo = Path(sys.argv[1])
NEW_PAGE = "«ghi chú của quyết định: "
JOURNEY = "tests/browser_billing.py::test_owner_reads_the_note_of_a_refund_decision_through_the_page"


def patch(name, edits):
    path = repo / name
    raw = path.read_bytes()
    assert b"\r\n" in raw and raw.count(b"\n") == raw.count(b"\r\n"), f"{name} must be CRLF throughout"
    lines = raw.decode("utf-8").replace("\r\n", "\n").split("\n")
    for number, old, new in edits:
        line = lines[number - 1]
        if old is None:
            assert new in line, (name, number, "the new text is not on the line")
            continue
        assert line.count(old) == 1, (name, number, "the old span was not found exactly once:", old[:80], line.count(old))
        lines[number - 1] = line.replace(old, new)
    path.write_bytes("\n".join(lines).replace("\n", "\r\n").encode("utf-8"))
    print("patched", name, len(edits), "spans")


book = repo / "docs" / "BILLING-OPERATIONS.md"
text = book.read_bytes().decode("utf-8")
assert NEW_PAGE not in text, "the documents already carry the page of run 127"
patch("docs/BILLING-OPERATIONS.md", [
    (5, "giao diện phần một ở `802bb3b`, phần hai ở `0bef152`, phần ba ở `c4b02db`;",
        "giao diện phần một ở `802bb3b`, phần hai ở `0bef152`, phần ba ở `c4b02db`, ghi chú của quyết định hoàn tiền hiện trên trang từ ngày 18/12/2026;"),
    (73, "Ghi chú của quyết định hoàn tiền được gửi, giữ trên yêu cầu (`decision_note` trong `refund_view`) và đưa vào sự kiện `billing.refund_decided`, nhưng trang chưa hiện ghi chú đó trên thẻ yêu cầu hoàn tiền.",
        "Ghi chú của quyết định hoàn tiền được gửi, giữ trên yêu cầu (`decision_note` trong `refund_view`) và đưa vào sự kiện `billing.refund_decided`; trang hiện ghi chú đó trong dòng của yêu cầu hoàn tiền ở «Các yêu cầu hoàn tiền» "
        "(sau mã tham chiếu của lần ghi, trước lúc xét) và ở dòng hoàn tiền dưới lần thanh toán trong «Các lần thanh toán», viết bằng `textContent` nên ký tự đánh dấu hiện nguyên văn; quyết định không có ghi chú không thêm chữ nào."),
    (82, "; bảng điều khiển `/operator/*` và việc nối cổng cấp việc vào đường điều phối thật chờ chủ dự án; trang chưa hiện ghi chú của quyết định hoàn tiền.",
        "; bảng điều khiển `/operator/*` và việc nối cổng cấp việc vào đường điều phối thật chờ chủ dự án."),
    (104, "bốn hành trình Chromium đạt ở ba bề rộng, sáng và tối, bằng bàn phím.",
        "năm hành trình Chromium ở ba bề rộng, sáng và tối, bằng bàn phím (hành trình thứ năm, về ghi chú của quyết định trên trang)."),
    (106, "Việc còn lại của `AD-59` trước khi đóng ở mức L3 trong lab: một lượt trang cho trang hiện ghi chú của quyết định hoàn tiền (câu «trang chưa hiện ghi chú» của tài liệu này được sửa trong cùng lượt); ở lượt đóng, chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ trên nhánh lab, đối chiếu từng tiêu chí của phiếu bằng lệnh.",
        "Việc còn lại của `AD-59` trước khi đóng ở mức L3 trong lab: chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ trên nhánh lab ở lượt đóng, đối chiếu từng tiêu chí của phiếu bằng lệnh."),
])
# the proof row of the journey: a new row after the refund row of the table of proofs
lines = book.read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
refund_row = [i for i, l in enumerate(lines) if l.startswith("| Hoàn tiền không vượt số đã ghi là thành công;")]
assert len(refund_row) == 1, refund_row
at = refund_row[0]
new_row = ("| Trang hiện ghi chú của quyết định hoàn tiền: duyệt có ghi chú, từ chối có ghi chú chứa ký tự đánh dấu và một dải ký tự không "
           "tự ngắt dòng, duyệt không có ghi chú; dòng yêu cầu và dòng dưới lần thanh toán; `viewer` đọc được, `editor` không có mục; "
           "tiêu điểm sau mỗi quyết định đứng ở tiêu đề «Hoàn tiền»; ba bề rộng, sáng và tối | `" + JOURNEY + "` |")
lines.insert(at + 1, new_row)
book.write_bytes("\n".join(lines).replace("\n", "\r\n").encode("utf-8"))
print("proof row inserted after line", at + 1, "| handbook lines now", len(lines) - 1)

patch("docs/IMPLEMENTATION_STATUS.md", [
    (7, "và từ 16/12/2026 đến 17/12/2026 (mục `AD-59`)", "và từ 16/12/2026 đến 18/12/2026 (mục `AD-59`)"),
    (7, "đều bị bắt trên lab (10/10, 17/17, 36/36), bốn hành trình Chromium. Chưa làm: trang hiện ghi chú của quyết định hoàn tiền; lần chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ cho lần đóng.",
        "đều bị bắt trên lab (10/10, 17/17, 36/36), năm hành trình Chromium (trang hiện ghi chú của quyết định hoàn tiền từ 18/12/2026). "
        "Chưa làm: lần chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ cho lần đóng."),
])
patch("docs/PR9-TRACEABILITY.md", [
    (33, "và từ 16/12/2026 đến 17/12/2026 (`AD-59`)", "và từ 16/12/2026 đến 18/12/2026 (`AD-59`)"),
    (33, "(phép thử trên SQLite và PostgreSQL lab, bốn hành trình Chromium)", "(phép thử trên SQLite và PostgreSQL lab, năm hành trình Chromium)"),
])
