# r123m_field11b.py — run 123 (main session): write the field-11 amendment of the sheet commit of run 123 in the style of
# run 120's (281 characters): requirements only, so that the closing's progress note fits the 500-character budget of the run.
# Usage: r123m_field11b.py <field11-page.txt>
import sys
NEW = ("Bổ sung ở lượt 123: hành trình Chromium thứ tư ở `tests/browser_billing.py` (thanh toán thất bại đưa thuê bao sang «Đang nợ», "
       "chạy lần đến hạn trả nốt hóa đơn, hoàn tiền xin, duyệt rồi ghi làm hóa đơn mở lại; `editor`, `viewer`, người liên hệ của khách), "
       "đỏ trên trang cũ rồi xanh; ảnh và số đo ở `$W/evidence/AD-59/screens-123/`.")
assert "{" not in NEW and "}" not in NEW and "\n" not in NEW
assert len(NEW) + 1 + 200 <= 500, len(NEW)  # 200 characters stay for the progress note of the closing
open(sys.argv[1], "w", encoding="utf-8", newline="\n").write(NEW + "\n")
print("field 11 amendment:", len(NEW), "chars | left for the progress note:", 500 - len(NEW) - 1)
