"""Run 117, step one (under the lock, before any page code): the sheet of AD-59 in ledger section 8 gains what the page of part
one needs and the sheet did not name — the «Hóa đơn» section of #/billing with the assumed prices beside each plan (GET /plans
returns price_minor and price_kind) — in field 8, and field 11 names the new Chromium journey and the price checks of the two test
files (the texts are the ones decided by the main session, verbatim; the script fills HH:MM and the date from the clock at write
time). Only these two rows change (numstat 2 2 on docs/AMC-AUTO-DEV-LEDGER.md); no counter moves (the records of the run come
after the page, as in run 116). Field 15 keeps its handoff for the records of this run.
Usage: r117_sheet.py <repo> <W> [--dry]"""
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import NUMBER, Closing, git  # noqa: E402


def trust_text(*lines):
    """The numbers already written in the rows this script edits stay allowed (they were checked when they were written)."""
    c.trusted.update(m.group(0).replace(" ", "") for line in lines for m in NUMBER.finditer(line))


PREV, ITEM = "a41a73b", "AD-59"
c = Closing(repo, W, DRY, "r117s")
AT = c.clock()["at"]
H = c.head()
assert H["head"] == PREV and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the sheet is amended"
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
RUN = c.fact(run=117, conflict=409)["run"]
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
assert c._line("| Lượt đã lấy khóa, tính dồn |") and int(c.rows[c._line("| Lượt đã lấy khóa, tính dồn |")].split("|")[2]) == RUN - 1
assert c.rows[c._line(f"| {ITEM} |")].rstrip().endswith("| IN_PROGRESS |")
before8 = next(c.rows[i] for i in range(start, end) if c.rows[i].startswith("| 8. Functional requirements |"))
before11 = next(c.rows[i] for i in range(start, end) if c.rows[i].startswith("| 11. Test requirements |"))
trust_text(*(c.rows[i] for i in range(start, end)))
assert "GET /tax-rates" in before8 and "POST /tax-rates" in before8, "the amendment of run 116 stands in field 8"
assert "Lượt 116:" in before11, "the amendment of run 116 stands in field 11"
FIELD8 = (f"Bổ sung ở lượt {RUN} ({AT} ngày {DAY}), trước khi viết mã, cho trang của phần một: `GET /plans` trả thêm `price_minor` (số nguyên đơn vị tiền nhỏ, do migration gieo) và `price_kind` (luôn `assumed`) để trang ghi giá; "
          f"trang `#/billing` ghi «giá giả định của sandbox» cạnh giá mỗi gói và có mục «Hóa đơn» (danh sách tỷ lệ thuế, mẫu thêm tỷ lệ, hóa đơn theo kỳ với dòng giá, «Phát hành» cho hóa đơn nháp và «Vô hiệu» có lý do cho hóa đơn đã phát hành) cho `admin`, `owner`; "
          f"`viewer` chỉ đọc; `editor` không có mục này (API vẫn cho `editor` đọc như thuê bao, trường 12); người liên hệ của khách không có lối vào; từ chối 409 thì đọc lại trang trước, từ chối khác giữ nội dung đã gõ; "
          f"không ghi tên tiền tệ vì đơn vị tiền tệ thật chưa chọn (quyết định 15/12/2026 ở lưu trữ phần B).")
FIELD11 = (f"Lượt {RUN}: hành trình Chromium mới ở `tests/browser_billing.py` (bước của mục «Hóa đơn»: chủ tenant thêm tỷ lệ thuế, phát hành, vô hiệu; trang mở từ trước bị từ chối; người xem chỉ đọc; `editor` không có mục), đỏ trên trang cũ rồi xanh; "
           f"fixture đồng hồ đặt thêm `app.billing_invoicing.clock`; `tests/test_billing_invoicing.py` kiểm thêm giá ở `/plans`; hai tệp phép thử `tests/test_billing.py` và `tests/test_billing_invoicing.py` chạy trên SQLite và trên nhánh lab.")
c.brief(HEADING, "8. Functional requirements", FIELD8)
c.brief(HEADING, "11. Test requirements", FIELD11)
after8 = next(c.rows[i] for i in range(start, end) if c.rows[i].startswith("| 8. Functional requirements |"))
after11 = next(c.rows[i] for i in range(start, end) if c.rows[i].startswith("| 11. Test requirements |"))
assert after8.startswith(before8.rstrip()[:-2].rstrip()) and len(after8) > len(before8) and "{" not in after8, (before8[-60:], after8[len(before8) - 60:len(before8) + 80])
assert after11.startswith(before11.rstrip()[:-2].rstrip()) and len(after11) > len(before11) and "{" not in after11, (before11[-60:], after11[len(before11) - 60:len(before11) + 80])
changed = [n for n in ("8", "11") for i in range(start, end) if c.rows[i].startswith(f"| {n}. ") and c.rows[i] not in c.old]
assert len(changed) == 2, changed
print(f"field 8 +{len(after8) - len(before8)} chars, field 11 +{len(after11) - len(before11)} chars")
print(c.write())
