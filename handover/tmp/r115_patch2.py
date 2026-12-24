"""Run 115: patch the sheet texts of r115_sheet.py (each old text must be found exactly once).
Usage: r115_patch2.py <r115_sheet.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
s = path.read_text(encoding="utf-8")
REPL = [
    ("/invoices/{invoice_id}", "/invoices/<invoice_id>"),
    ("/payments/{payment_id}/refunds", "/payments/<payment_id>/refunds"),
    ("/refunds/{refund_id}/decide", "/refunds/<refund_id>/decide"),
    ("/refunds/{refund_id}/record", "/refunds/<refund_id>/record"),
]
for old, new in REPL:
    assert old in s, old
    s = s.replace(old, new)
assert s.count("_id}") == 0, "a brace placeholder is left"
assert s.count("SQL thó") == 3, s.count("SQL thó")
s = s.replace("SQL thó", "SQL thô")
OLD10 = s[s.index('"| 10. Acceptance criteria | Phần một'):s.index('"Chung: người của tenant khác và người liên hệ của khách nhận 404 ở API và ở SQL thô; ruff đạt')]
assert OLD10.count("Phần ba:") == 1 and OLD10.startswith('"| 10. Acceptance criteria | Phần một'), OLD10[:80]
NEW10 = (
    '"| 10. Acceptance criteria | Phần một: mỗi kỳ có một hóa đơn nháp với các dòng giá; phát hành thì số tăng dần, tên và tỷ lệ thuế đang hiệu lực ghi vào hóa đơn; đổi tỷ lệ về sau không sửa hóa đơn đã phát hành; vô hiệu có lý do. "\n'
    '        "Phần hai: xem trước trả dòng âm và dòng dương đúng bằng số tay, không đổi thuê bao; dùng thử thì cấp việc được, không có hóa đơn; tín dụng trừ theo thứ tự hóa đơn mở, không âm. "\n'
    '        "Phần ba: thanh toán giả định thất bại làm thuê bao `past_due`, hết lịch thử thì `unpaid` và cấp việc bị từ chối; gửi lại cùng khóa không ghi hai lần; hoàn tiền không vượt số đã ghi là thành công. "\n'
)
s = s.replace(OLD10, NEW10)
OLD_TAIL = '"Chung: người của tenant khác và người liên hệ của khách nhận 404 ở API và ở SQL thô; ruff đạt; bộ mặc định không dưới sàn; hành trình đầy đủ ở lưu trữ phần B; đóng khi đủ, tối đa L3 trong lab. |"'
assert s.count(OLD_TAIL) == 1
s = s.replace(OLD_TAIL, '"Chung: người của tenant khác và người liên hệ của khách nhận 404 ở API và ở SQL thô; ruff đạt; bộ mặc định không dưới sàn; hành trình nghiệm thu của từng phần ghi ở lưu trữ phần B khi làm phần đó; đóng khi đủ, tối đa L3 trong lab. |"')
# the eighth decision: each part closes by a fixed acceptance journey written when the part is made
for name, extra in (("DECISIONS", '"Mỗi phần của `AD-59` đóng bằng một hành trình nghiệm thu cố định, chép vào trường 10 của phiếu ở lượt làm phần đó; trường 10 của phiếu mở chỉ nêu mốc chốt của ba phần"'),
                    ("REASONS", '"Thước 700 ký tự của trường 10 không đủ cho ba hành trình; cách này đã dùng cho năm phần của AD-60"'),
                    ("REJECTED", '"Viết đủ ba hành trình vào phiếu mở (vượt thước)"'),
                    ("RISKS", '"Đến lượt làm phần mới có hành trình đầy đủ"')):
    start = s.index(name + " = [")
    end = s.index("]\n", start)
    block = s[start:end]
    assert block.rstrip().endswith('",'), (name, block[-60:])
    s = s[:start] + block.rstrip()[:-1] + ",\n    " + extra + s[end:]
assert s.count("OWNERS = ") == 1
s = s.replace('OWNERS = ["Vòng tự động (quyết định kỹ thuật, đảo ngược được)"] * 7', 'OWNERS = ["Vòng tự động (quyết định kỹ thuật, đảo ngược được)"] * 8')
path.write_text(s, encoding="utf-8", newline="\n")

import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location("r115_sheet_check", path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
sh = mod.sheet("23:05", "15/12/2026", 115, "AD-59a", "33e1031", "x" * 40, "23:05", 116, len(mod.DECISIONS), len(mod.SOURCES), dict(routes=6, classes=4, tables=5, policies=9, triggers_pg=5, tests=5, journeys=1))
print("lines", len(sh), "| braces", sum(l.count("{") + l.count("}") for l in sh), "| field10", len(mod.field_body(sh, "10")), "| field11", len(mod.field_body(sh, "11")), "| sheet chars", sum(len(x) for x in sh),
      "| decisions", len(mod.DECISIONS), [len(x) for x in (mod.DECISIONS, mod.REASONS, mod.REJECTED, mod.RISKS, mod.OWNERS)], "| double spaces", sum("  " in l for l in sh))
