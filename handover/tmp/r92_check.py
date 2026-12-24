"""Run 92: count every expected key phrase in the preview of r92.py (ledger part and archive part counted separately).
Expectations come from the counting pass on the dry-run preview (never typed before counting).
Usage: r92_check.py <preview file>"""
import re
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
LEDGER, REST = text.split("\nARCHIVE\n", 1)
ARCHIVE = REST.split("\nLESSONS\n", 1)[0]
LEDGER_READ = "trọn 446 dòng bọc (373 dòng không trống)"
CHECKS = [
    ("LEDGER", "sheet heading of AD-60", "### AD-60 · MKT-14 ngoài tín hiệu nghiệm thu trong sandbox", 1),
    ("LEDGER", "sheet field 1", "| 1. Task ID | AD-60.", 1),
    ("LEDGER", "sheet field 15", "| 15. Stop, rollback, handoff | Dừng khi sắp quá hai giờ giữ khóa", 1),
    ("LEDGER", "part one with its two tables", "(`influence_prospects`, `influence_prospect_decisions`", 1),
    ("LEDGER", "decisions table named", "`influence_prospect_decisions`", 2),
    ("LEDGER", "brief must be handed over", "`handed_over`", 1),
    ("LEDGER", "forward migration", "`002_execution.sql`", 1),
    ("LEDGER", "scope checks table", "`influence_scope_checks`", 1),
    ("LEDGER", "agreements table", "`influence_agreements`", 1),
    ("LEDGER", "event tasks table", "`influence_event_tasks`", 1),
    ("LEDGER", "outcomes table", "`influence_outcomes`", 1),
    ("LEDGER", "module document to write at closing", "`docs/INFLUENCE-OPERATIONS.md`", 1),
    ("LEDGER", "no AI capability added", "Hạng mục này không thêm năng lực AI", 1),
    ("LEDGER", "the AI role named", "`ai-pr-influencer-event-coordinator`", 3),
    ("LEDGER", "counter 92", "| Lượt đã lấy khóa, tính dồn | 92 |", 1),
    ("LEDGER", "counter 91 progressed", "| Trong đó có tiến triển | 91 |", 1),
    ("LEDGER", "counter 2 since review 8", "| Lượt có tiến triển từ review 8 gần nhất | 2 |", 1),
    ("LEDGER", "counter 26 since rà 32", "| Lượt có tiến triển từ lần rà 32 gần nhất | 26 |", 1),
    ("LEDGER", "items: AD-60 now in progress", "DONE 23, OPEN 35, IN_PROGRESS 1, BLOCKED 3", 1),
    ("LEDGER", "no OPEN status cell in a changed row", "| OPEN |", 0),
    ("LEDGER", "one IN_PROGRESS cell (AD-60)", "| IN_PROGRESS |", 1),
    ("LEDGER", "AD-60 row IN_PROGRESS", "quyết định thiết kế ở lưu trữ phần B | IN_PROGRESS |", 1),
    ("LEDGER", "schedule sentence", "Lịch: ứng dụng báo `enabled` 1, `active` ở đầu lượt 91 và lượt 92", 1),
    ("LEDGER", "schedule check at run 93", "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 93", 1),
    ("LEDGER", "fourth consecutive active run", "lượt thứ bốn liên tiếp báo hoạt động trở lại", 1),
    ("LEDGER", "counts in words", "Chín mươi hai lượt định kỳ có khóa tính đến lượt này; trong đó chín mươi mốt lượt có tiến triển", 1),
    ("LEDGER", "checkpoint for run 93", "Việc ưu tiên: lượt 93 lấy khóa bằng mã `AD-60` (đang IN_PROGRESS; phiếu 15 trường ở mục 8, sáu quyết định ở lưu trữ phần B)", 1),
    ("LEDGER", "next-work log segment", "mở AD-60 bằng phiếu 15 trường ở mục 8 trước khi viết mã (sáu quyết định ở phần B, ba nguồn ở phần C, không viết mã) |", 1),
    ("LEDGER", "six decisions named (six lines, one twice)", "sáu quyết định", 7),
    ("LEDGER", "no five-decision wording left", "năm quyết định", 0),
    ("LEDGER", "field 10 opens with part one", "Phần một: chuỗi đóng trên SQLite và PostgreSQL lab", 1),
    ("LEDGER", "full journeys live in part B", "hành trình đầy đủ ở lưu trữ phần B", 1),
    ("LEDGER", "old long field 11 gone", "không thuộc bộ mặc định", 0),
    ("LEDGER", "AD-60 is the item in work", "`AD-60` đang làm;", 1),
    ("LEDGER", "old clause gone", "`AD-59` và `AD-60` (phần ngoài tín hiệu nghiệm thu của hai module) còn mở;", 0),
    ("LEDGER", "next work in the plan row", "Việc kế: viết mã phần một của `AD-60`", 1),
    ("LEDGER", "tree of the inventory", "`b7aa6ab`", 2),
    ("LEDGER", "full hash of the baseline", "b7aa6ab1ebfa89a746468a75ff35da73c60cb33c", 1),
    ("LEDGER", "floor commit", "`9f537d1`", 3),
    ("LEDGER", "last full PG suite", "`3f627c5`", 3),
    ("LEDGER", "floor numbers", "1189 thu thập, 737 đạt, 452 bỏ qua, 43 subtest", 2),
    ("LEDGER", "suite not re-run", "Không viết mã, không chạy lại bộ thử", 1),
    ("LEDGER", "owner questions of AD-60", "(`AD-60`, phần ngoài tín hiệu nghiệm thu của MKT-14): bản thảo và phép kiểm phạm vi bằng mô hình", 1),
    ("ARCHIVE", "suite not re-run", "nên không chạy lại bộ thử mặc định", 1),
    ("ARCHIVE", "next run in the journal", "Lượt 93: lấy khóa bằng mã `AD-60` và viết mã phần một", 1),
    ("ARCHIVE", "six decisions", "Vòng tự động", 6),
    ("ARCHIVE", "six decisions in the journal", "sáu quyết định", 2),
    ("ARCHIVE", "decision 6 holds the journeys", "Mỗi phần của `AD-60` đóng bằng một hành trình nghiệm thu cố định, chép vào trường 10 của phiếu ở lượt làm phần đó", 1),
    ("ARCHIVE", "journey of part five at the end of the decision", "có digest biên lai thì `reconciled` | Hành trình của năm phần dài hơn giới hạn 700 ký tự mỗi lượt của review 10 cho trường 10", 1),
    ("ARCHIVE", "ledger read by a read-only agent", LEDGER_READ, 1),
    ("ARCHIVE", "role has no adapter", "chưa có bộ điều hợp", 1),
    ("ARCHIVE", "source 1", "Văn bản điều lệ trong repo, đọc nguyên văn ở lượt này", 1),
    ("ARCHIVE", "source 2", "Mã và phiếu đã đóng ở mức L3 trong lab + lệnh `git grep` ở lượt này", 1),
    ("ARCHIVE", "source 3", "Mã trong repo đọc ở lượt này + bằng chứng tự đo trong lab của các lượt 85 đến 91", 1),
]
bad = 0
for part, label, phrase, expected in CHECKS:
    found = {"LEDGER": LEDGER, "ARCHIVE": ARCHIVE}[part].count(phrase)
    ok = found == expected
    bad += not ok
    print(f"{'ok ' if ok else 'BAD'} | {part} | {label:40s} | found {found:2d} (expected == {expected})")
dates = sum(1 for line in ARCHIVE.split("\n") if re.match(r"^\| \d\d/\d\d/\d{4} \| ", line))
cells = sum(1 for line in ARCHIVE.split("\n") if line.startswith("| ") and line.count(" | ") == 5)
ok = dates == 9 and cells == 10
bad += not ok
print(f"{'ok ' if ok else 'BAD'} | ARCHIVE | 6 decisions + 3 sources + 1 journal        | dated rows {dates} (== 9), six-cell rows {cells} (== 10)")
SHAPES = [("no empty parentheses after a space", r"\s\(\)"), ("no inline fact hack", r"c\.values"), ("no builtins import", r"__import__"),
          ("no East Asian script slip", r"[\u3000-\u30ff\u4e00-\u9fff\uac00-\ud7af]"), ("no misspelt responsible marketing", r"trách nghiệm")]
for label, pattern in SHAPES:
    ok = not re.search(pattern, text)
    bad += not ok
    print(f"{'ok ' if ok else 'BAD'} | {label:56s} | pattern absent")
print(f"BAD checks: {bad}")
sys.exit(1 if bad else 0)
