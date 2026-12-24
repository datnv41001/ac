"""Run 116, reviewer's second patch of r116.py and r116_fixes.py, after reading the whole preview of the rehearsal:
F1 «9 hàm SECURITY DEFINER» named every function of the migration: 9 functions, 4 of them SECURITY DEFINER (journal, «Lượt trước»);
F2 a write-time label carried the day of the lock: the write may fall on the next day, so it carries the day of the write;
F3 the checkpoint's lab sentence still said the billing line of the lab was at level 1 (the migrate of this run brings it to 2);
F4 field 5 now also names the new fingerprint and the lab level;
F12 «Hạng mục đang làm» lost the scope sentence of the item: a compact one is put back;
F17 the erratum row said the row of run 115 stood right below it (it is the second row below).
Every anchor must occur as many times as stated.
Usage: r116_patch2.py <W>"""
import sys
from pathlib import Path

T = Path(sys.argv[1]) / "tmp"


def patch(name, pairs):
    path = T / name
    text = path.read_text(encoding="utf-8")
    for old, new, count in pairs:
        assert text.count(old) == count, (name, repr(old[:70]), text.count(old), count)
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"{name}: {len(pairs)} edits applied")


patch("r116.py", [
    ('AT = c.clock()["at"]\n',
     'AT = c.clock()["at"]\n'
     'WDAY = c.fact(write_day=datetime.now().strftime("%d/%m/%Y"))["write_day"]  # the write may fall on the day after the lock\n', 1),
    ("{AT} ngày {DAY}", "{AT} ngày {WDAY}", 11),
    ("{FUNCS_PG} hàm `SECURITY DEFINER`, {TRIGGERS_PG} trigger PostgreSQL", "{FUNCS_PG} hàm PostgreSQL ({DEFINERS} hàm `SECURITY DEFINER`), {TRIGGERS_PG} trigger", 1),
    ("{FUNCS_PG} hàm `SECURITY DEFINER` và {TRIGGERS_PG} trigger;", "{FUNCS_PG} hàm PostgreSQL ({DEFINERS} hàm `SECURITY DEFINER`) và {TRIGGERS_PG} trigger;", 1),
    ('        (AUTOCHECK, f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT}, không tự tạo lịch mới."),\n',
     '        (AUTOCHECK, f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT}, không tự tạo lịch mới."),\n'
     '        ("của thanh toán ở mức 1", "của thanh toán ở mức 2"),  # the migrate of this run brings the billing line of the lab to version 2\n', 1),
    ('ghi sổ của lượt 115). "\n        + (f"Bộ mặc định mới nhất đo trên cây',
     'ghi sổ của lượt 115; "\n'
     '        f"fingerprint runtime `{FP}` ghi ở lượt {APPEND} ngày {APPEND_DAY} ({FPCOUNT} trong tệp khóa), lab chạy dòng thanh toán ở mức 2. "\n'
     '        + (f"Bộ mặc định mới nhất đo trên cây', 1),
    ('`AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))',
     '`AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng). Phần hai và phần ba chưa viết mã; hai việc chờ chủ dự án (bảng điều khiển `/operator/*`, '
     'nối cổng cấp việc vào đường điều phối thật); quyết định thiết kế ở lưu trữ phần B |"))', 1),
])
patch("r116_fixes.py", [
    ("ngay dưới đây) | \"", "ở bảng này) | \"", 1),
])
print("patch 2 applied")
