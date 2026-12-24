"""Run 115: replace field 10 of the sheet texts in r115_sheet.py by a shorter text (the review cap is 700 characters for a new sheet) and
add the sentence about the per-part journeys to field 6; prints the widths. Each old text must be found exactly once.
Usage: r115_patch3.py <r115_sheet.py>"""
import importlib.util
import sys
from pathlib import Path

path = Path(sys.argv[1])
s = path.read_text(encoding="utf-8")
a = s.index('"| 10. Acceptance criteria | Phần một')
b = s.index('"| 11. Test requirements |')
assert s[a:b].count('"| 10. Acceptance criteria |') == 1
NEW10 = (
    '"| 10. Acceptance criteria | Phần một: mỗi kỳ có một hóa đơn nháp với các dòng giá; phát hành thì số tăng dần, tên và tỷ lệ thuế hiệu lực ghi vào hóa đơn; đổi tỷ lệ về sau không sửa hóa đơn đã phát hành; vô hiệu có lý do. "\n'
    '        "Phần hai: xem trước trả dòng âm và dòng dương đúng bằng số tay, không đổi thuê bao; dùng thử thì cấp việc được, không có hóa đơn; tín dụng trừ theo thứ tự hóa đơn mở, không âm. "\n'
    '        "Phần ba: thanh toán giả định thất bại làm thuê bao `past_due`, hết lịch thử thì `unpaid`, cấp việc bị từ chối; gửi lại cùng khóa không ghi hai lần; hoàn tiền không vượt số đã ghi là thành công. "\n'
    '        "Chung: người của tenant khác và người liên hệ của khách nhận 404 ở API và SQL thô; ruff đạt; bộ mặc định không dưới sàn; đóng khi đủ, tối đa L3 trong lab. |",\n'
)
s = s[:a] + NEW10 + s[b:]
OLD6 = "Phần làm của từng lượt ghi ở trường 10 và trường 15. |\","
assert s.count(OLD6) == 1, s.count(OLD6)
s = s.replace(OLD6, "Phần làm của từng lượt ghi ở trường 10 và trường 15; hành trình nghiệm thu của từng phần ghi ở lưu trữ phần B khi làm phần đó. |\",")
path.write_text(s, encoding="utf-8", newline="\n")
spec = importlib.util.spec_from_file_location("r115_sheet_check", path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
sh = mod.sheet("23:05", "15/12/2026", 115, "AD-59a", "33e1031", "x" * 40, "23:05", 116, len(mod.DECISIONS), len(mod.SOURCES), dict(routes=6, classes=4, tables=5, policies=9, triggers_pg=5, tests=5, journeys=1))
print("lines", len(sh), "| braces", sum(l.count("{") + l.count("}") for l in sh), "| field10", len(mod.field_body(sh, "10")), "| field11", len(mod.field_body(sh, "11")), "| sheet chars", sum(len(x) for x in sh), "| double spaces", sum("  " in l for l in sh))
