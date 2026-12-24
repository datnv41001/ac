"""Run 131 (main session, after the records agent stopped at 13:36:58): exact-match repairs of the records agent's closing
script tmp/r131.py — every finding was measured by command against the real documents at 88b5a33 (tmp/r131m-check-r131.txt,
tmp/r131m-check-e.txt) before the patch. Each old span must stand exactly once; the file keeps its line endings; the result is
compiled; the new spans must stand exactly once and the old ones not at all.
  C2  the plan sentence of «Việc kế»: the real row carries the clause «`AD-60` đóng … đề xuất G-10 chờ chủ dự án; » between
      «không tự quyết; » and «`AD-61` xếp sau nhóm đó» — the span now ends at «không tự quyết;» and the new text ends the same
      way, so the carried clause stays (the carried-report check counts «… ở lượt 114» twice in this row);
  C3  the row «Bộ đầy đủ có PostgreSQL» says «chạy ở lượt … trên cây sạch `b17a914` (mô tả…): 1310 đạt, 3 lỗi, 6 bỏ qua»;
  C4  «mục tiêu SQLite» stands 0 times in «Hạng mục đang làm» since run 129 (the reader's report), not once;
  I1  the closing facts gain new_functions (added `def test_` lines of the item commit, read from Git); new_tests stays the
      number of newly collected items; the part-D row names the functions;
  I2  the docstring no longer announces an erratum row (retracted 13:09);
  I3  the part-D row attaches «sau khi nhánh lab kết thúc» to the mutation step and gives the lab seconds;
  I4  «0 xfail» is typed in three rows: the pytest line must not carry xfail/xpass;
  m   the no-item segment types 132 -> {NEXT}.
Usage: r131m_fix_r131.py <tmp dir>"""
import ast
import sys
from pathlib import Path

T = Path(sys.argv[1])
path = T / "r131.py"
raw = path.read_bytes()
CRLF = b"\r\n" in raw
text = raw.decode("utf-8").replace("\r\n", "\n")
before = text

EDITS = [
    # ---- I2 docstring
    ("run-128 journal row; the «Lịch» parenthetical of the 1755-minute gap names the loop stop explicitly; the checkpoint's\n"
     "«bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại» sentence is corrected to the run-128 rerun.\n",
     "«bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại» sentence is corrected to the run-128 rerun. The two end labels of\n"
     "the run-128 measurement (archive part D 05:59 for both branches, ledger 05:47 for the PostgreSQL branch alone) were checked\n"
     "by command and are both right: no erratum row (the reader's suspicion a was retracted at 13:09).\n"),
    ("span printed): the run-128 measurement label of archive part D (05:59 vs 05:47) gets an ERRATUM row directly above the\n",
     "span printed): the «Lịch» parenthetical of the 1755-minute gap names the loop stop explicitly; the checkpoint's\n"),
    # ---- I4
    ('    assert A["exit"] == 0 and "failed" not in A["line"] and "error" not in A["line"], A\n',
     '    assert A["exit"] == 0 and "failed" not in A["line"] and "error" not in A["line"] and "xfail" not in A["line"] and "xpass" not in A["line"], A  # «0 xfail» is typed below: measure it\n'),
    # ---- I1 new functions read from Git
    ('    assert DELTA == G0 + G1 and DELTA >= 1, (DELTA, G0, G1)\n',
     '    assert DELTA == G0 + G1 and DELTA >= 1, (DELTA, G0, G1)\n'
     '    NEWFN = c.fact(new_functions=len(re.findall(r"^\\+\\s*(?:async )?def test_", git(repo, "show", "--format=", "--unified=0", CODEFULL), re.M)))["new_functions"]\n'
     '    assert NEWFN == G0 == G1, (NEWFN, G0, G1)  # one new test function per newly passed SQLite item and per newly skipped lab item (the two-branch pattern of field 11)\n'),
    ('"item_commit": CODE, "item_files": len(FILES3), "new_tests": DELTA, "matrix_rows": len(MATRIX_ROWS),',
     '"item_commit": CODE, "item_files": len(FILES3), "new_tests": DELTA, "new_functions": NEWFN, "matrix_rows": len(MATRIX_ROWS),'),
    ('"matrix_rows": len(MATRIX_ROWS)} if HAS_ITEM else None),',
     '"new_functions": NEWFN, "matrix_rows": len(MATRIX_ROWS)} if HAS_ITEM else None),'),
    # ---- I3 + I1 the measurement row of part D
    ('c.measure(f"| Phép thử và đột biến của phần một của `AD-61` (ba tệp: `{FILES3[0]}`, `{FILES3[1]}`, `{FILES3[2]}`), cây chưa commit lúc chạy được commit ở `{CODE}`, lượt {AT} ngày {WDAY} | "',
     'c.measure(f"| Phép thử và đột biến của phần một của `AD-61` ({NEWFN} hàm phép thử mới trong ba tệp: `{FILES3[0]}`, `{FILES3[1]}`, `{FILES3[2]}`), cây chưa commit lúc chạy, được commit ở `{CODE}`; lượt {AT} ngày {WDAY} | "'),
    ("f\"SQLite: {SV_P} đạt, {SV_S} bỏ qua ({SVSEC.replace('.', ',')} s); PostgreSQL lab (`AMC_TEST_PG=1`, env nạp trong subshell, sau khi nhánh lab kết thúc): {LV_P} đạt; ruff đạt. \"",
     "f\"SQLite: {SV_P} đạt, {SV_S} bỏ qua ({SVSEC.replace('.', ',')} s); PostgreSQL lab (`AMC_TEST_PG=1`, env nạp trong subshell): {LV_P} đạt ({LVSEC.replace('.', ',')} s); ruff đạt. \""),
    ("f\"Đột biến trên lab bằng `q131_mutate.py` đổi trong bộ nhớ trên các bản sao `amc_test_r131_*` (lab không bị đột biến): {TOTALM} đột biến, {KILLED} bị bắt, {GREEN} phép đối chứng không đổi gì thì xanh, \"",
     "f\"Đột biến trên lab (chạy sau khi nhánh lab kết thúc) bằng `q131_mutate.py` đổi trong bộ nhớ trên các bản sao `amc_test_r131_*` (lab không bị đột biến): {TOTALM} đột biến, {KILLED} bị bắt, {GREEN} phép đối chứng không đổi gì thì xanh, \""),
    # ---- C2 the plan sentence of «Việc kế»
    ('r"theo các trường 8, 10 và 11 của phiếu ở mục 8; phần nào phụ thuộc đề xuất G-9 hoặc G-10 thì ghi rõ là chờ chủ dự án, không tự quyết; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi\\.", vk)',
     'r"theo các trường 8, 10 và 11 của phiếu ở mục 8; phần nào phụ thuộc đề xuất G-9 hoặc G-10 thì ghi rõ là chờ chủ dự án, không tự quyết;", vk)  # the span ends here: the carried clause «`AD-60` đóng … trừ khi chủ dự án đổi.» stays (counted twice below)'),
    ('f"(phần một có phép thử ở `{CODE}` từ lượt {AT} ngày {WDAY}); phần nào phụ thuộc đề xuất G-9 hoặc G-10 thì ghi rõ là chờ chủ dự án, không tự quyết." if HAS_ITEM else',
     'f"(phần một có phép thử ở `{CODE}` từ lượt {AT} ngày {WDAY}); phần nào phụ thuộc đề xuất G-9 hoặc G-10 thì ghi rõ là chờ chủ dự án, không tự quyết;" if HAS_ITEM else'),
    ('f"(hai lần review đã viết ở đầu lượt {RUN}; phần một chưa sẵn sàng ở lượt này, không commit hạng mục); phần nào phụ thuộc đề xuất G-9 hoặc G-10 thì ghi rõ là chờ chủ dự án, không tự quyết.")',
     'f"(hai lần review đã viết ở đầu lượt {RUN}; phần một chưa sẵn sàng ở lượt này, không commit hạng mục); phần nào phụ thuộc đề xuất G-9 hoặc G-10 thì ghi rõ là chờ chủ dự án, không tự quyết;")'),
    # ---- m
    ('", các phép thử của phần một chưa sẵn sàng, không commit hạng mục (phần một dời sang lượt 132)"))',
     '", các phép thử của phần một chưa sẵn sàng, không commit hạng mục (phần một dời sang lượt {NEXT})"))'),
    # ---- C3
    ('PGM = re.search(r"chạy lại ở lượt (\\d\\d:\\d\\d) đến (\\d\\d:\\d\\d) ngày (\\d\\d/\\d\\d/\\d{4}) trên cây `([0-9a-f]{7})` \\((\\d+) đạt, (\\d+) lỗi, (\\d+) bỏ qua\\)", PGROW)\n'
     'assert PGM and PGM.group(4) == "b17a914", PGM and PGM.groups()\n',
     'PGM = re.search(r"chạy ở lượt (\\d\\d:\\d\\d) đến (\\d\\d:\\d\\d) ngày (\\d\\d/\\d\\d/\\d{4}) trên cây sạch `([0-9a-f]{7})` (?:\\((?:[^()]|\\([^()]*\\))*\\)): (\\d+) đạt, (\\d+) lỗi, (\\d+) bỏ qua", PGROW)\n'
     'assert PGM and PGM.group(4) == "b17a914" and (PGM.group(1), PGM.group(2), PGM.group(3)) == ("04:56", "05:47", "18/12/2026"), PGM and PGM.groups()\n'),
    # ---- C4
    ('dup_stage=NEW_VK.count("15:21 ngày 13/12/2026"), dup_sqlite=NEW_HD.count("mục tiêu SQLite"),',
     'dup_stage=NEW_VK.count("15:21 ngày 13/12/2026"), sqlite_hd=NEW_HD.count("mục tiêu SQLite"),  # 0 since run 129 replaced that row (the reader\'s report, counted by command)'),
    ('assert DUP["dup_sqlite"] == 1 and DUP["pg_sentence"] == 1 and DUP["streak_sentence"] == 1, DUP\n',
     'assert DUP["sqlite_hd"] == 0 and DUP["pg_sentence"] == 1 and DUP["streak_sentence"] == 1, DUP\n'),
]
for n, (old, new) in enumerate(EDITS, 1):
    count = text.count(old)
    assert count == 1, (n, count, old[:90])
    text = text.replace(old, new)
ast.parse(text)
for n, (old, _new) in enumerate(EDITS, 1):
    assert text.count(old) == (1 if old in EDITS[n - 1][1] else 0), (n, "old span count after the patch", text.count(old))  # an insertion keeps its anchor line once
for n, (_old, new) in enumerate(EDITS, 1):
    assert text.count(new) == 1, (n, "new span count", text.count(new))
assert "dup_sqlite" not in text and "ERRATUM row directly" not in text
path.write_bytes(text.replace("\n", "\r\n").encode("utf-8") if CRLF else text.encode("utf-8"))
print(f"r131.py: {len(EDITS)} exact-match repairs applied; {len(before.splitlines())} -> {len(text.splitlines())} lines; CRLF={CRLF}")
