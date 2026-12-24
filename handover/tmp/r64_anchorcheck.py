"""Read-only: do the anchors of the run-64 closing script exist exactly once in the current ledger? The needles live in this file
because they hold Vietnamese letters. Usage: r64_anchorcheck.py <ledger>"""
import re
import sys
from pathlib import Path

rows = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")


def row(prefix):
    found = [line for line in rows if line.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


CHECKS = {
    "| Việc kế |": ["`AD-06` (SAA-09 Support/Admin, sandbox; mở ở lượt 63 với phần dữ liệu và API đã có phép thử: còn giao diện, phép thử cổng khởi động và tài liệu của module rồi đóng hạng mục, xem trường 15 của phiếu),",
                 "(mẫu: `$W/tmp/r63.py` và `$W/tmp/r63_brief.py` cho lượt mở một module mới có mã, `$W/tmp/r62.py` cho lượt đo và đóng hạng mục, `$W/tmp/r60.py` cho lượt có phép thử, `$W/tmp/r58.py` cho lượt review)"],
    "| Kiểm thử |": ["Mặc định 1102 phép thử trên SQLite: 697 đạt, 405 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lượt 02:47 ngày 13/12/2026, cây `3740781`;"],
    "| Kế tiếp |": [],
    "| SAA-09 ở sandbox (AD-06):": ["chưa có giao diện, chưa có thông báo khi vỡ hạn"],
    "| AD-06 |": [" | IN_PROGRESS"],
}
for prefix, needles in CHECKS.items():
    line = row(prefix)
    for needle in needles:
        print(f"{prefix} count {line.count(needle)} of {needle[:48]}")
        assert line.count(needle) == 1, (prefix, needle)
tail = row("| Kế tiếp |").rstrip()
print("Kế tiếp ends with:", tail[-70:])
assert tail.endswith("thêm AD-57 |")
floor = row("| Sàn test |")
old = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \([^()]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", floor)
assert old and old.group(3) == "3740781", (old and old.groups())
keep = "Lý do ghi ở trường 11 của phiếu AD-06."
second = floor.index(keep, old.end()) + len(keep)
span = floor[old.start():second]
print("floor span chars", len(span), "| «So với sàn trước đó»", span.count("So với sàn trước đó"), "| keeps", span.count(keep), "| after the span:", repr(floor[second:second + 12]))
assert span.count("So với sàn trước đó") == 1 and span.count(keep) == 1
for prefix in ("| Hạng mục đang làm |", "| Lượt trước |", "| Lịch |", "| Bộ đầy đủ có PostgreSQL |", "| Fingerprint runtime |", "**Checkpoint cho lượt kế (ghi lúc", "| Hạng mục của vòng tự động |",
               "### AD-06 · SAA-09 Support/Admin trong sandbox", "## 9. Milestone hiện tại và tiêu chí"):
    row(prefix)
print("single-row prefixes OK")
sheet = next(n for n, line in enumerate(rows) if line.startswith("### AD-06 · "))
end = next(n for n in range(sheet + 1, len(rows)) if rows[n].startswith(("### ", "## ")))
for field in ("6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff"):
    found = [n for n in range(sheet, end) if rows[n].startswith(f"| {field} |")]
    assert len(found) == 1 and rows[found[0]].rstrip().endswith("|"), (field, found)
print("sheet fields OK | sheet lines", end - sheet)
print("ANCHORS OK")
