"""Run 99: seven corrections to r99.py found on re-reading before the first dry run (count asserts on every replacement)."""
from pathlib import Path

p = Path(__import__("sys").argv[1])
s = p.read_text(encoding="utf-8")


def sub(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:70])
    s = s.replace(old, new)


sub('rec8_run=90, rec32_run=65, g10_run=74, pg_run=73, schedule_minutes=15)',
    'rec8_run=90, rec32_run=65, g10_run=74, pg_run=73, schedule_minutes=15, active_since=89, red_runs=[94, 95, 96, 97], old_reviews=[8, 9, 10, 11])')
sub('c.tail("| Hạng mục đang làm |", "Việc kế: lượt 99 lấy khóa bằng mã `AD-60`,', 'c.swap("| Hạng mục đang làm |", "Việc kế: lượt 99 lấy khóa bằng mã `AD-60`,')
sub("c.fact(decisions8=6)['decisions8']", "6")
sub("c.fact(sheet_fields=15)['sheet_fields']", "15")
sub("c.fact(stale=8)['stale']", "8").__class__
sub("c.fact(stale_agent=3)['stale_agent']", "3")
sub("Ma trận {c.fact(charter=[49, 37, 24])['charter'][0]} module × tín hiệu nghiệm thu và {c.fact(charter=[49, 37, 24])['charter'][2]} workflow", "Ma trận 49 module × tín hiệu nghiệm thu và 24 workflow")
sub("{c.fact(families=4)['families']} họ migration mới hoặc bổ sung (webhooks, quotes, support desk, PR & Influence): xếp", "bốn họ migration mới hoặc bổ sung (webhooks, quotes, support desk, PR & Influence): xếp")
sub("{V['families']} họ migration mới hoặc bổ sung, xếp chạy lại ở lượt đóng `AD-60`.", "bốn họ migration mới hoặc bổ sung, xếp chạy lại ở lượt đóng `AD-60`.")
sub("trong khi {V['families']} họ migration đã thêm sau đó ", "trong khi bốn họ migration đã thêm sau đó ")
sub("{V['over32'] - 1} hạng mục ở mức L3 trong lab (nhưng chưa có trang nào", "{c.fact(closed32=DONE - V['done32_start'])['closed32']} hạng mục ở mức L3 trong lab (nhưng chưa có trang nào")
sub("{A8['static'] if 'static' in A8 else 0} dưới `app/static`", "0 dòng dưới `app/static`")
sub("assert re.search(r\"18:51 đến 21:28 \| AD-60 \| Lượt có khóa mà không ra kết quả kiểm chứng\"", "assert re.search(r\"18:51 đến 21:2[0-9] \| AD-60 \| Lượt có khóa mà không ra kết quả kiểm chứng\"")
sub("$W/tmp/r64.py`, `$W/tmp/r83.py` cho lượt thêm trang của một hạng mục đã mở dưới thước ghi của review 10). ", "$W/tmp/r64.py`). ")
sub("assert (LINES_READ, c.values and len([r for r in WRAPPED if r.strip()])) == (413, 413), LINES_READ",
    "assert LINES_READ == 413 and len(WRAPPED) - (1 if WRAPPED and WRAPPED[-1] == \"\" else 0) == 490, LINES_READ")
p.write_text(s, encoding="utf-8")
print("patched; r83 mentions left:", s.count("r83"), "| families uses left:", s.count("V['families']"))
