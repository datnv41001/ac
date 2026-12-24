"""Run 118: the spot check follows the patches of the main session (applied after the records agent was stopped):
(1) «Việc kế»: the opening sentence of AD-59 stays with its eight decisions (the hand-typed nine is gone).
(2) Sheet field 10 carries the journey itself in its compact form.
(3) A new check for the repairs of this run's read: no «bốn đường ghi» left, field 15 names as many POST routes as the code has
    (counted here again), the number of rows that held the wrong count equals what the ledger of the previous commit shows, the
    flagged four-cell risk rows are counted again here, and the read-line count equals the reader's report.
Usage: r118_patch9.py <path of tmp/r118_spotcheck.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
PAIRS = [
    ('''check("«Việc kế»: the plan of run 119 (fields 8, 9, 11 before code, migration 003_balance.sql, fingerprint, lab arm, then its page), nine decisions in part B",
      f"Việc kế: lượt {facts['next_run']} lấy khóa bằng mã `AD-59` rồi mở phần hai theo phiếu" in vk and "003_balance.sql" in vk and "9 quyết định ở lưu trữ phần B" in vk
''',
     '''check("«Việc kế»: the plan of run 119 (fields 8, 9, 11 before code, migration 003_balance.sql, fingerprint, lab arm, then its page), the opening sentence unchanged (eight decisions, no sheet amendment of this run named)",
      f"Việc kế: lượt {facts['next_run']} lấy khóa bằng mã `AD-59` rồi mở phần hai theo phiếu" in vk and "003_balance.sql" in vk and "8 quyết định ở lưu trữ phần B;" in vk and "bổ sung phép thử phần một" not in vk
'''),
    ('''      and f"phép thử ở `{ITEM}`" in sheet and "hành trình nghiệm thu cố định của phần một chốt ở lưu trữ phần B" in sheet
''',
     '''      and f"phép thử ở `{ITEM}`" in sheet and "Hành trình nghiệm thu cố định của phần một (đầy đủ ở lưu trữ phần B): mỗi kỳ một hóa đơn nháp ở giá giả định" in sheet
      and "mười đột biến nhánh `except` của ba đường ghi đều bị bắt" in sheet and "Chưa làm: phần hai, phần ba" in sheet
'''),
    ('''      and "Lượt 119 mở phần hai theo phiếu" in sheet and "003_balance.sql" in sheet)
''',
     '''      and "Lượt 119 mở phần hai theo phiếu" in sheet and "003_balance.sql" in sheet)
routes = len(re.findall(r"^@router\\.post\\(", (repo / "app" / "billing_invoicing.py").read_text(encoding="utf-8"), re.M))
said = re.search(r"của ba đường ghi của phần một \\(sửa ở lượt 118: đếm bằng lệnh (\\d+) route `POST`, bản cũ ghi «bốn»\\) trên lab", sheet)
fourrows = sum("bốn đường ghi" in r for r in git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").split("\\n"))
table = []
for r in led[led.index("| Hạng mục | Blocker |"):].split("\\n")[1:]:
    if not r.startswith("|"):
        break
    table.append(r)
shortrows = sum(1 for r in table if not r.startswith("|---") and cells(r) == 4)
readlines = re.search(r"^READ (\\d+) LINES: yes$", (W / "evidence" / "AD-59" / "agent-118-read.txt").read_text(encoding="utf-8"), re.M).group(1)
check(f"repairs of the read of run 118: «bốn đường ghi» gone ({fourrows} rows of the previous ledger held it), field 15 names {routes} POST routes counted here again, {shortrows} four-cell risk rows after the blocker row flagged, {readlines} wrapped lines read",
      "bốn đường ghi" not in led and said is not None and int(said.group(1)) == routes
      and f"«bốn đường ghi của phần một» đứng ở {fourrows} dòng" in prev and f"là {shortrows} dòng rủi ro có 4 ô và không có dòng tiêu đề riêng" in prev
      and f"({readlines} dòng bọc) kiểm bằng lệnh" in prev and "sửa ở dòng «Hạng mục đang làm», ở checkpoint và ở trường 15" in prev)
'''),
]
for old, new in PAIRS:
    assert text.count(old) == 1, (text.count(old), old[:70])
    text = text.replace(old, new)
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print(f"spot check patched: {len(PAIRS)} replacements")
