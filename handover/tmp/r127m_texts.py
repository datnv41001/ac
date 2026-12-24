"""Run 127 (main session): writes tmp/r127-page/texts.json — the amendment of fields 8 and 11 of the AD-59 sheet, written BEFORE the page
(the sheet commit of the lock phase), and the subject of that commit. {SHEET_TIME} is replaced by the sheet tool of the records agent.
Every number named here was measured on the working clone before the lock (one failing assertion on the old page; five journeys green
on the new page; the default collection of 1319 tests does not collect tests/browser_*.py).
Usage: r127m_texts.py <W>"""
import json
import sys
from pathlib import Path

W = Path(sys.argv[1])
NOTE_MIN = 220  # the progress note of the records in field 11 (the journeys, ruff, the floor, why the Python tests were not re-run, the fingerprint)
FIELD8 = ("Bổ sung ở lượt 127 ({SHEET_TIME}), trước khi vẽ trang: dòng của một yêu cầu hoàn tiền ở «Các yêu cầu hoàn tiền» và dòng hoàn tiền "
          "dưới lần thanh toán ở «Các lần thanh toán» mang ghi chú của quyết định (`decision_note`) khi người duyệt có ghi chú — "
          "«ghi chú của quyết định: …» viết bằng `textContent`; ở dòng yêu cầu ghi chú đứng sau mã tham chiếu của lần ghi và trước lúc xét "
          "(trạng thái và mã tham chiếu của một lần ghi vẫn đứng cạnh nhau như trước), ở dòng dưới lần thanh toán đứng cuối dòng; quyết định "
          "không có ghi chú không thêm chữ nào; ký tự đánh dấu trong ghi chú hiện nguyên văn, không sinh phần tử nào. Quyền không đổi: "
          "`viewer` đọc, `admin` và `owner` ghi, `editor` không có mục. Hành trình Chromium thứ năm ở `tests/browser_billing.py` đi trước "
          "khi vẽ: đỏ trên trang cũ (đo trên bản sao trước khi lấy khóa: một lỗi, dừng ở dòng yêu cầu chưa có ghi chú), phải xanh trên trang "
          "mới cùng bốn hành trình cũ — ba yêu cầu (duyệt có ghi chú; từ chối với ghi chú chứa ký tự đánh dấu và một dải 48 ký tự không tự "
          "ngắt dòng; duyệt không ghi chú), người xem đọc được cả hai dòng, tiêu điểm sau mỗi quyết định đứng ở tiêu đề «Hoàn tiền», ba bề "
          "rộng, sáng và tối. Câu «trang chưa hiện ghi chú» ở trên là trạng thái trước lượt này; «từ chối phải có ghi chú» vẫn là câu hỏi mở.")
FIELD11 = ("Bổ sung ở lượt 127 ({SHEET_TIME}), trước khi vẽ trang: hành trình Chromium thứ năm ở `tests/browser_billing.py` (tên ở trường 8) "
           "đỏ trên trang cũ (một lỗi trên bản sao) rồi xanh; bộ mặc định không thu thập `browser_*.py` nên sàn giữ 1319; không fingerprint mới.")
SUBJECT = ("AD-59 run 127 sheet: the note of a refund decision on the page written into fields 8 and 11 before the page "
           "(the fifth journey red on the old page first)")
for text in (FIELD8, FIELD11):
    assert text.startswith("Bổ sung ở lượt 127") and text.count("{SHEET_TIME}") == 1
    plain = text.replace("{SHEET_TIME}", "00:00 ngày 00/00/0000")
    assert "{" not in plain and "}" not in plain and "\n" not in text
LONG11 = len(FIELD11.replace("{SHEET_TIME}", "00:00 ngày 00/00/0000"))
assert LONG11 + 1 + NOTE_MIN <= 500, (LONG11, NOTE_MIN)
out = W / "tmp" / "r127-page"
out.mkdir(parents=True, exist_ok=True)
(out / "texts.json").write_text(json.dumps({"field8": FIELD8, "field11": FIELD11, "subjects": {"sheet": SUBJECT}}, ensure_ascii=False, indent=1) + "\n",
                              encoding="utf-8", newline="\n")
print("written", out / "texts.json", "| field 8 amendment", len(FIELD8.replace("{SHEET_TIME}", "00:00 ngày 00/00/0000")), "chars | field 11 amendment",
      LONG11, "chars (cap 500 for the whole run with", NOTE_MIN, "left for the records) | subject", len(SUBJECT), "chars")
