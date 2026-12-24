"""Run 92: apply the measured expectation changes to r92_check.py (idempotent, each old text must be present once)."""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
EDITS = [
    ('    ("LEDGER", "checkpoint for run 93", "Việc ưu tiên: lượt 93 lấy khóa bằng mã `AD-60` (đang IN_PROGRESS; phiếu 15 trường ở mục 8, năm quyết định ở lưu trữ phần B)", 1),\n',
     '    ("LEDGER", "checkpoint for run 93", "Việc ưu tiên: lượt 93 lấy khóa bằng mã `AD-60` (đang IN_PROGRESS; phiếu 15 trường ở mục 8, sáu quyết định ở lưu trữ phần B)", 1),\n'),
    ('    ("LEDGER", "next-work log segment", "mở AD-60 bằng phiếu 15 trường ở mục 8 trước khi viết mã (năm quyết định ở phần B, ba nguồn ở phần C, không viết mã) |", 1),\n',
     '    ("LEDGER", "next-work log segment", "mở AD-60 bằng phiếu 15 trường ở mục 8 trước khi viết mã (sáu quyết định ở phần B, ba nguồn ở phần C, không viết mã) |", 1),\n'
     '    ("LEDGER", "six decisions named (six lines, one twice)", "sáu quyết định", 7),\n'
     '    ("LEDGER", "no five-decision wording left", "năm quyết định", 0),\n'
     '    ("LEDGER", "field 10 opens with part one", "Phần một: chuỗi đóng trên SQLite và PostgreSQL lab", 1),\n'
     '    ("LEDGER", "full journeys live in part B", "hành trình đầy đủ ở lưu trữ phần B", 1),\n'
     '    ("LEDGER", "old long field 11 gone", "không thuộc bộ mặc định", 0),\n'),
    ('    ("ARCHIVE", "five decisions", "Vòng tự động", 5),\n',
     '    ("ARCHIVE", "six decisions", "Vòng tự động", 6),\n'
     '    ("ARCHIVE", "six decisions in the journal", "sáu quyết định", 2),\n'
     '    ("ARCHIVE", "decision 6 holds the journeys", "Mỗi phần của `AD-60` đóng bằng một hành trình nghiệm thu cố định, chép vào trường 10 của phiếu ở lượt làm phần đó", 1),\n'
     '    ("ARCHIVE", "journey of part five at the end of the decision", "có digest biên lai thì `reconciled` | Hành trình của năm phần dài hơn giới hạn 700 ký tự mỗi lượt của review 10 cho trường 10", 1),\n'),
    ('ok = dates == 8 and cells == 9\n', 'ok = dates == 9 and cells == 10\n'),
    ('(== 8), six-cell rows {cells} (== 9)")', '(== 9), six-cell rows {cells} (== 10)")'),
    ('| ARCHIVE | 5 decisions + 3 sources + 1 journal        |', '| ARCHIVE | 6 decisions + 3 sources + 1 journal        |'),
]
for old, new in EDITS:
    assert text.count(old) == 1, old[:70]
    text = text.replace(old, new)
path.write_text(text, encoding="utf-8")
print("patched", len(EDITS))
