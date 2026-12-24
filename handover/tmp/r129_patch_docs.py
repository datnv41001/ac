"""Run 129: close `AD-59` at L3-in-lab in the three documents of the item. Eight edits, character for character:
the level sentence, the end of the «Sàn PostgreSQL» paragraph and the last sentence of «Nghiệm thu và bằng chứng» of
docs/BILLING-OPERATIONS.md (D1-D3), the bold head, the start of the sandbox passage, the «Chưa làm» sentence of line 7
and the SAA-05 gap-table row of docs/IMPLEMENTATION_STATUS.md (D4-D7), and the SAA-05 row of docs/PR9-TRACEABILITY.md
(D8; the status cell `in_progress` and the last cell «mở» stay — the business acceptance L4 is not reached).
Every anchor must match exactly once and the new text must not be there yet; the tool verifies all eight anchors and
stops BEFORE writing anything if one fails. Every number of the new texts is read from the facts file of run 128
(evidence/AD-59/closing-facts-128.json: pg.*, journeys.*, head, day) and asserted before anything is written; the
closing run is 129 (a constant, equal to the facts file's next_run); the day is --day (rehearsals only) or the local
date of the clock. After the patch no sentence says AD-59 is in progress or not closed: the four stale phrases are
asserted gone. The line endings of each file are kept as found. Default is dry.
Usage: r129_patch_docs.py <repo> [--write] [--day DD/MM/YYYY]"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo = Path(sys.argv[1])
rest = sys.argv[2:]
WRITE = "--write" in rest
rest = [a for a in rest if a != "--write"]
DAY_ARG = None
if "--day" in rest:
    i = rest.index("--day")
    DAY_ARG = rest[i + 1]
    assert re.fullmatch(r"\d{2}/\d{2}/\d{4}", DAY_ARG), DAY_ARG
    rest = rest[:i] + rest[i + 2:]
assert not rest, rest

W = Path(__file__).resolve().parent.parent
FACTS = json.loads((W / "evidence" / "AD-59" / "closing-facts-128.json").read_text(encoding="utf-8"))
PG, J = FACTS["pg"], FACTS["journeys"]
assert (FACTS["run"], FACTS["day"], FACTS["head"]) == (128, "18/12/2026", "b17a914"), (FACTS["run"], FACTS["day"], FACTS["head"])
assert FACTS["next_run"] == 129, FACTS["next_run"]
assert (PG["collected"], PG["passed"], PG["failed"], PG["skipped"], PG["subtests"]) == (1319, 1310, 3, 6, 43), PG
assert PG["new_failed"] == [] and PG["failed_ids"] == PG["known_failed"] and len(PG["known_failed"]) == 3, PG
assert (J["files"], J["collected"], J["passed"], J["failed"], J["skipped"]) == (37, 60, 54, 2, 4), J
assert J["failed_ids"] == ["tests/browser_product_guide.py::test_guide_in_live_studio", "tests/browser_storyboard_workforce.py::test_staff_read_checked_content_handoff"], J["failed_ids"]
assert len(J["skipped_ids"]) == 4 and all(s.startswith("tests/browser_strategy_") for s in J["skipped_ids"]), J["skipped_ids"]
assert J["audit_red"] == 2 and FACTS["floor_tree"] == "b850d68" and FACTS["floor"] == [1319, 798, 521, 43], (J["audit_red"], FACTS["floor_tree"], FACTS["floor"])

RUN = 129  # the closing run, a constant (equal to the facts file's next_run, asserted above)
MRUN, MDAY, TREE = FACTS["run"], FACTS["day"], FACTS["head"]
COLLECTED, PASSED, FAILED, NEWN, SKIPPED, SUBTESTS = PG["collected"], PG["passed"], PG["failed"], len(PG["new_failed"]), PG["skipped"], PG["subtests"]
JFILES, JCOLLECTED, JPASSED, JFAILED, JSKIPPED = J["files"], J["collected"], J["passed"], J["failed"], J["skipped"]
DAY = DAY_ARG or f"{datetime.now():%d/%m/%Y}"
VALUES = dict(DAY=DAY, RUN=RUN, MRUN=MRUN, MDAY=MDAY, TREE=TREE, COLLECTED=COLLECTED, PASSED=PASSED, FAILED=FAILED,
              NEWN=NEWN, SKIPPED=SKIPPED, SUBTESTS=SUBTESTS, JFILES=JFILES, JCOLLECTED=JCOLLECTED, JPASSED=JPASSED,
              JFAILED=JFAILED, JSKIPPED=JSKIPPED)

MOD = repo / "docs" / "BILLING-OPERATIONS.md"
IMPL = repo / "docs" / "IMPLEMENTATION_STATUS.md"
PR9 = repo / "docs" / "PR9-TRACEABILITY.md"
for path in (MOD, IMPL, PR9):
    assert path.exists(), path

D1_OLD = "`AD-59` đang làm, chưa đóng ở mức L3 trong lab: ba phần sandbox có mã, phép thử trên SQLite và trên PostgreSQL lab, giao diện kiểm ở 1440 px, 820 px và 390 px, sáng và tối, bằng bàn phím; đột biến nhánh `except` và nhánh từ chối đo trên lab: phần một 10 trên 10, phần hai 17 trên 17, phần ba 36 trên 36 bị bắt, mỗi lần ba phép đối chứng không đổi gì thì xanh; hành trình nghiệm thu cố định của ba phần ghi ở lưu trữ phần B của `docs/AMC-AUTO-DEV-ARCHIVE.md`. Chưa có nghiệm thu L4, chưa bật production."
D1_NEW = "`AD-59` đóng ở mức L3 trong lab (ngày {DAY}, lượt {RUN} của sổ điều hành): ba phần sandbox có mã, phép thử trên SQLite và trên PostgreSQL lab, giao diện kiểm ở 1440 px, 820 px và 390 px, sáng và tối, bằng bàn phím; đột biến nhánh `except` và nhánh từ chối đo trên lab: phần một 10 trên 10, phần hai 17 trên 17, phần ba 36 trên 36 bị bắt, mỗi lần ba phép đối chứng không đổi gì thì xanh; hành trình nghiệm thu cố định của ba phần ghi ở lưu trữ phần B của `docs/AMC-AUTO-DEV-ARCHIVE.md`; bộ PostgreSQL đầy đủ chạy lại ở lượt {MRUN} trên cây `{TREE}` với {PASSED} đạt, {FAILED} lỗi đã biết của AD-44, {NEWN} lỗi mới, {SKIPPED} bỏ qua; năm hành trình Chromium của hạng mục đạt trên nhánh lab ở lượt {MRUN}; hai hành trình của module khác đỏ ở kiểm độ tương phản (một hành trình đỏ mới kể từ lượt 113: đo lại ở lượt {RUN} cho thấy phép kiểm đọc màu ngay khi chuyển từ sáng sang tối, trước khi giao diện chuyển xong; chờ trang đứng yên thì đạt — lỗi thời điểm đo của phép kiểm, chưa sửa), đã ghi ở mục 11 của sổ điều hành. Chưa có nghiệm thu L4, chưa bật production."
D2_OLD = "Bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại ngày 17/12/2026 (dòng «Bộ đầy đủ có PostgreSQL» của sổ điều hành)."
D2_NEW = "Bộ PostgreSQL đầy đủ chạy lại ở lượt {MRUN} (ngày {MDAY}) trên cây `{TREE}` của lab dựng lại ngày 17/12/2026: {COLLECTED} thu thập, {PASSED} đạt, {FAILED} lỗi (ba phép thử đã biết của AD-44), {SKIPPED} bỏ qua, {SUBTESTS} subtest đạt; {JFILES} tệp hành trình chạy lại ở lượt {MRUN}: {JCOLLECTED} phép thử thu thập, {JPASSED} đạt, {JFAILED} lỗi là kiểm độ tương phản của module khác, {JSKIPPED} bỏ qua (dòng «Bộ đầy đủ có PostgreSQL» của sổ điều hành)."
D3_OLD = "Việc còn lại của `AD-59` trước khi đóng ở mức L3 trong lab: chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ trên nhánh lab ở lượt đóng, đối chiếu từng tiêu chí của phiếu bằng lệnh."
D3_NEW = "`AD-59` đóng ở mức L3 trong lab ở lượt {RUN} của sổ điều hành (ngày {DAY}): mức đóng đứng trên hai số đo của lượt {MRUN} (bộ PostgreSQL đầy đủ và toàn bộ hành trình trên nhánh lab, trên cây `{TREE}` có mã bằng cây của lượt đóng) và trên phép đối chiếu từng tiêu chí của phiếu bằng lệnh ở lượt đóng (phiếu, kết quả và thách thức phản biện ở lưu trữ phần E của `docs/AMC-AUTO-DEV-ARCHIVE.md`). Việc còn lại chờ chủ dự án hoặc nghiệm thu: «từ chối phải có ghi chú», phạm vi bảng điều khiển `/operator/*`, nhà cung cấp thanh toán thật, hóa đơn điện tử theo luật, thuế theo thị trường; nghiệm thu L4 chưa có."
D4_OLD = "mục `AD-08` đóng ở mức L3 trong lab, mục `AD-59` đang làm, chưa đóng.**"
D4_NEW = "mục `AD-08` đóng ở mức L3 trong lab, mục `AD-59` đóng ở mức L3 trong lab (ngày {DAY}).**"
D5_OLD = "Phần sandbox của mục `AD-59` (đang làm, chưa đóng ở mức L3 trong lab):"
D5_NEW = "Phần sandbox của mục `AD-59` (đóng ở mức L3 trong lab ngày {DAY}):"
D6_OLD = "Chưa làm: lần chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ cho lần đóng."
D6_NEW = "Bộ PostgreSQL đầy đủ chạy lại ở lượt {MRUN} trên cây `{TREE}` của lab dựng lại ngày 17/12/2026 ({PASSED} đạt, {FAILED} lỗi đã biết của AD-44, {SKIPPED} bỏ qua, {NEWN} lỗi mới) và {JFILES} tệp hành trình chạy lại trên nhánh lab ở lượt {MRUN} ({JPASSED} đạt, {JSKIPPED} bỏ qua, {JFAILED} lỗi là kiểm độ tương phản của module khác), nên mục `AD-59` ghi «đóng ở mức L3 trong lab»."
D7_OLD = "của SAA-05 ở mục `AD-59` (đang làm, chưa đóng), sự cố"
D7_NEW = "của SAA-05 ở mục `AD-59` (đóng ở mức L3 trong lab ngày {DAY}), sự cố"
D8_OLD = "phần sandbox còn lại ở mục `AD-59` (đang làm, chưa đóng): giá giả định và hóa đơn với tỷ lệ thuế của tenant, xem trước tính tiền theo tỷ lệ, dùng thử, tín dụng, cổng thanh toán giả định với hoàn tiền và nhắc nợ (phép thử trên SQLite và PostgreSQL lab, năm hành trình Chromium);"
D8_NEW = "phần sandbox còn lại ở mục `AD-59` (đóng ở mức L3 trong lab ngày {DAY}): giá giả định và hóa đơn với tỷ lệ thuế của tenant, xem trước tính tiền theo tỷ lệ, dùng thử, tín dụng, cổng thanh toán giả định với hoàn tiền và nhắc nợ (phép thử trên SQLite và PostgreSQL lab, năm hành trình Chromium; bộ PostgreSQL đầy đủ chạy lại ở lượt {MRUN} trên cây `{TREE}` với {PASSED} đạt, {FAILED} lỗi đã biết của AD-44, {SKIPPED} bỏ qua, {NEWN} lỗi mới);"

EDITS = {
    MOD: (("D1 the level sentence", D1_OLD, D1_NEW), ("D2 end of the paragraph «Sàn PostgreSQL»", D2_OLD, D2_NEW),
          ("D3 last sentence of «Nghiệm thu và bằng chứng»", D3_OLD, D3_NEW)),
    IMPL: (("D4 bold head of the SAA-05 paragraph", D4_OLD, D4_NEW), ("D5 start of the passage on AD-59", D5_OLD, D5_NEW),
           ("D6 the sentence «Chưa làm»", D6_OLD, D6_NEW), ("D7 the row SAA-05, SAA-09 of the gap table", D7_OLD, D7_NEW)),
    PR9: (("D8 the SAA-05 row", D8_OLD, D8_NEW),),
}
STALE = ("`AD-59` đang làm", "(đang làm, chưa đóng", "Chưa làm:", "trước khi đóng ở mức L3")

# pass 1: verify every anchor on every file before anything is replaced or written
docs, eols = {}, {}
for path, edits in EDITS.items():
    raw = path.read_bytes()
    eols[path] = "\r\n" if b"\r\n" in raw else "\n"
    doc = raw.decode("utf-8").replace("\r\n", "\n")
    for label, old, new_raw in edits:
        count = doc.count(old)
        assert count == 1, (path.name, label, count, "anchor must match exactly once")
    docs[path] = doc
# pass 2: replace, fill the placeholders, assert the stale phrases gone and no placeholder left
for path, edits in EDITS.items():
    doc = docs[path]
    for label, old, new_raw in edits:
        new = new_raw.format(**VALUES)
        assert "{" not in new and "}" not in new, (path.name, label, "placeholder left")
        assert new not in docs[path], (path.name, label, "already there")
        docs[path] = doc = doc.replace(old, new)
for path in EDITS:
    for phrase in STALE:
        assert phrase not in docs[path], (path.name, phrase, "stale phrase still there")
# pass 3: report, then write only if --write
total = 0
for path, edits in EDITS.items():
    for label, old, new_raw in edits:
        new = new_raw.format(**VALUES)
        print(f"ok   {path.name}: {label} ({len(old)} -> {len(new)} chars)")
        total += 1
if WRITE:
    for path in EDITS:
        doc, eol = docs[path], eols[path]
        path.write_bytes(doc.replace("\n", eol).encode("utf-8"))
        print(f"     written {path.name} | eol {'CRLF' if eol == chr(13) + chr(10) else 'LF'} | lines {len(doc.split(chr(10))) - 1}")
print(f"RESULT: {total} edits{' written' if WRITE else ' checked (dry; nothing written)'}")
