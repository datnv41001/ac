# r122m_show4.py — run 122 (main session): print, as Python repr, the exact lines the tally and wording patches anchor on
# (r122.py, r122_spotcheck.py) so that no anchor is typed from a truncated display. Usage: r122m_show4.py
import pathlib

T = pathlib.Path(__file__).resolve().parent


def show(name, needles):
    lines = (T / name).read_text(encoding="utf-8").split("\n")
    for number, line in enumerate(lines, start=1):
        if any(needle in line for needle in needles):
            print(f"{name}:{number}: {line!r}")


show("r122.py", ['NEXT = c.fact(next_run', 'assert NEXT == 123', 'NEW_COUNTERS =', 'assert NEW_COUNTERS', 'TALLY_DELTA = c.fact', 'assert TALLY_DELTA',
                 'tally_lines = [', 'folded_before = int', 'SAME = (PREV_STATUS', 'liên tiếp báo', 'NEW_LICH, NEW_LICH[:400]', 'kèm migration và phiên bản mới).")',
                 'BEGIN_NEW)):', 'Lần review 8 kế (lần thứ 15)', 'lần rà 32 kế (lần thứ tư) ở đầu lượt 131" in', 'trong tệp khóa); {MIGRATED}', 'rồi lệnh migrate lab: {MIGRATED}',
                 '"next_run": NEXT, "next_review_run"', 'print("closing-facts written")', 'print(c.write())', "mới: SQLite", "và `unpaid`; SQLite {SV", 'f"(SQLite {SV'])
show("r122_spotcheck.py", ['checkers', 'check(f"counters', 'app_now = facts', 'check("«Lịch»', 'trạng thái `{app_now', 'and all(s in lich', 'lần thứ 15 mở ở đầu lượt 123", "lần kế', 'nhả khóa lúc {facts'])
