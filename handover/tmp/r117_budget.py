"""Run 117 records: measure the lengths the caps of review 12 will see. Reads the ledger of the run before (a41a73b) from the
clone, measures fields 8/10/11 there, appends nothing: only prints the lengths of the VERBATIM texts decided by the main session
and the budget left for the records-side text of field 11.
Usage: r117_budget.py <clone-ledger>"""
import sys
from pathlib import Path

led = Path(sys.argv[1]).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
start = next(i for i, r in enumerate(led) if r.startswith("### AD-59 · "))
end = next(i for i in range(start + 1, len(led)) if led[i].startswith(("### ", "## ")))
LEN = {re_: len(led[i]) for i in range(start, end) if (re_ := (led[i][2:4].rstrip("."))) and led[i][2].isdigit()}
FIELD11_SHEET = (" Lượt 117: hành trình Chromium mới ở `tests/browser_billing.py` (bước của mục «Hóa đơn»: chủ tenant thêm tỷ lệ thuế, phát hành, vô hiệu; "
                 "trang mở từ trước bị từ chối; người xem chỉ đọc; `editor` không có mục), đỏ trên trang cũ rồi xanh; fixture đồng hồ đặt thêm "
                 "`app.billing_invoicing.clock`; `tests/test_billing_invoicing.py` kiểm thêm giá ở `/plans`; hai tệp phép thử `tests/test_billing.py` "
                 "và `tests/test_billing_invoicing.py` chạy trên SQLite và trên nhánh lab.")
FIELD8_SHEET = (" Bổ sung ở lượt 117 (HH:MM ngày DD/MM/YYYY), trước khi viết mã, cho trang của phần một: `GET /plans` trả thêm `price_minor` (số nguyên đơn vị tiền nhỏ, do migration gieo) và `price_kind` (luôn `assumed`) để trang ghi giá; trang `#/billing` ghi «giá giả định của sandbox» cạnh giá mỗi gói và có mục «Hóa đơn» (danh sách tỷ lệ thuế, mẫu thêm tỷ lệ, hóa đơn theo kỳ với dòng giá, «Phát hành» cho hóa đơn nháp và «Vô hiệu» có lý do cho hóa đơn đã phát hành) cho `admin`, `owner`; `viewer` chỉ đọc; `editor` không có mục này (API vẫn cho `editor` đọc như thuê bao, trường 12); người liên hệ của khách không có lối vào; từ chối 409 thì đọc lại trang trước, từ chối khác giữ nội dung đã gõ; không ghi tên tiền tệ vì đơn vị tiền tệ thật chưa chọn (quyết định 15/12/2026 ở lưu trữ phần B).")
print("field lengths at a41a73b:", {k: v for k, v in sorted(LEN.items())})
print("field 8 sheet text:", len(FIELD8_SHEET), "-> field 8 total growth:", len(FIELD8_SHEET))
print("field 11 sheet text:", len(FIELD11_SHEET), "-> field 11 total growth after sheet:", LEN["11"] + len(FIELD11_SHEET) - LEN["11"])
budget = 500 - len(FIELD11_SHEET)
print("budget left for the records-side field 11 text (cap 500):", budget)
