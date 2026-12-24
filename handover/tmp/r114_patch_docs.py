"""Run 114: close `AD-60` at L3-in-lab in the three documents of the item. Ten edits, character for character:
the closing sentence and the head of the full-suite paragraph of docs/INFLUENCE-OPERATIONS.md (its last sentence is
removed), five places of the MKT-14 lines of docs/IMPLEMENTATION_STATUS.md (head of the paragraph, catalog cell and
evidence cell of the row, start and end of the evidence paragraph) and two cells of the MKT-14 row of
docs/PR9-TRACEABILITY.md (the link cell and the text cell). Every anchor must match exactly once and the
new text must not be there yet. Every number of the new texts is read from the facts file of run 113
(evidence/AD-60/closing-facts-113.json: pg.pg_passed, pg.pg_failed, pg.pg_skipped, len(pg.pg_new), journeys.*,
lab_journeys.*) and asserted before anything is written; the run, the tree and the day come from the same file.
The line endings of each file are kept. --dry lists the edits and writes nothing.
Usage: r114_patch_docs.py <repo> [--dry]"""
import json
import sys
from pathlib import Path

repo = Path(sys.argv[1])
DRY = "--dry" in sys.argv[2:]
W = Path(__file__).resolve().parent.parent
FACTS = json.loads((W / "evidence" / "AD-60" / "closing-facts-113.json").read_text(encoding="utf-8"))
PG = FACTS["pg"]
PASSED, FAILED, SKIPPED, NEWN = PG["pg_passed"], PG["pg_failed"], PG["pg_skipped"], len(PG["new"])
assert (PASSED, FAILED, SKIPPED, NEWN) == (1229, 3, 6, 0), (PASSED, FAILED, SKIPPED, NEWN)
assert (FACTS["run"], FACTS["code"], FACTS["day"]) == (113, "ec7f755", "15/12/2026"), (FACTS["run"], FACTS["code"], FACTS["day"])
DAY, RUN, TREE = FACTS["day"], FACTS["run"], FACTS["code"]

MOD, IMPL, PR9 = repo / "docs" / "INFLUENCE-OPERATIONS.md", repo / "docs" / "IMPLEMENTATION_STATUS.md", repo / "docs" / "PR9-TRACEABILITY.md"
for path in (MOD, IMPL, PR9):
    assert path.exists(), path

E1_OLD = "`AD-60` chưa đóng: mỗi phần đã được xác minh trên SQLite, trên nhánh PostgreSQL lab của tệp phép thử và bằng hành trình Chromium cục bộ; lượt đóng sẽ chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ rồi mới tuyên bố L3."
E1_NEW = (f"`AD-60` đóng ở mức L3 trong lab (ngày {DAY}): bộ PostgreSQL đầy đủ chạy lại ở lượt {RUN} trên cây `{TREE}` với {PASSED} đạt, "
          f"{FAILED} lỗi đã biết của AD-44, {NEWN} lỗi mới; sáu hành trình Chromium của hạng mục đạt trên nhánh lab; "
          "ba hành trình của module khác đỏ ở kiểm độ tương phản và hành trình thanh toán đỏ không ổn định, đã ghi ở mục 11 của sổ điều hành.")
J, JL = FACTS["journeys"], FACTS["lab_journeys"]
RUNNABLE, JLP, JLS, JLF, SERVER = J["runnable_files"], JL["jl_passed"], JL["jl_skipped"], JL["jl_failed"], J["server_files"]
assert (RUNNABLE, JLP, JLS, JLF, SERVER) == (37, 49, 4, 3, 8), (RUNNABLE, JLP, JLS, JLF, SERVER)
assert len([t for t in JL["failed"] if t.startswith("tests/browser_influence")]) == 0, JL["failed"]  # no failed journey of the item
E2_OLD = "Bộ mặc định chạy trọn trên PostgreSQL lab lần cuối ở `3f627c5` (lượt 73), trước dòng thực thi. Sau đó chỉ nhánh lab của hai tệp phép thử chạy ở lượt viết mã từng phần:"
E2_NEW = (f"Bộ mặc định chạy trọn trên PostgreSQL lab lần cuối ở `{TREE}` (lượt {RUN}, cho lần đóng `AD-60`): {PASSED} đạt, {FAILED} lỗi đã biết của AD-44, {SKIPPED} bỏ qua, "
          f"{NEWN} lỗi mới (dòng «Bộ đầy đủ có PostgreSQL» của sổ điều hành). Trước đó bộ chạy trọn ở `3f627c5` (lượt 73), trước dòng thực thi; giữa hai lần đó chỉ nhánh lab của hai tệp phép thử chạy ở lượt viết mã từng phần:")
E2B_OLD = " Chạy lại bộ đầy đủ xếp ở lượt đóng `AD-60`."
E2B_NEW = ""
E3_OLD = "pha thực thi của brief đang làm ở mục `AD-60` (đã có mã của năm phần và lối rút lại, chưa đóng).**"
E3_NEW = f"pha thực thi của brief đóng ở mức L3 trong lab ở mục `AD-60` (ngày {DAY}).**"
E4_OLD = "pha thực thi của brief đã có mã của năm phần và lối rút lại, đang đóng ở mức L3 (mục `AD-60`) |"
E4_NEW = f"pha thực thi của brief đã có mã của năm phần và lối rút lại, đóng ở mức L3 trong lab (mục `AD-60`, ngày {DAY}) |"
E5_OLD = "(mục `AD-60`, đang làm: phép thử API đạt trên SQLite và trên nhánh PostgreSQL lab của tệp phép thử ở từng phần, chưa chạy lại bộ PostgreSQL đầy đủ); chưa nghiệm thu."
E5_NEW = (f"(mục `AD-60`, đóng ở mức L3 trong lab ngày {DAY}: phép thử API đạt trên SQLite và trên nhánh PostgreSQL lab ở từng phần, "
          f"bộ PostgreSQL đầy đủ chạy lại ở lượt {RUN} với {NEWN} lỗi mới); chưa nghiệm thu.")
E6_OLD = "Pha thực thi của brief đã bàn giao (mục `AD-60`, đang làm, vòng tự động nội bộ ngày 15/12/2026;"
E6_NEW = f"Pha thực thi của brief đã bàn giao (mục `AD-60`, đóng ở mức L3 trong lab, vòng tự động nội bộ ngày {DAY};"
E7_OLD = "pha thực thi (mục `AD-60`, đang làm): [API](../app/influence_execution.py)"
E7_NEW = f"pha thực thi (mục `AD-60`, đóng ở mức L3 trong lab ngày {DAY}): [API](../app/influence_execution.py)"
E8_OLD = ("đã có mã của năm phần và lối rút lại ở mục `AD-60`, đang làm, chưa đóng ở mức L3: phép thử API của từng phần đạt trên SQLite và trên nhánh PostgreSQL lab của tệp phép thử (lần cuối 54/54), "
          "bộ PostgreSQL đầy đủ chưa chạy lại cho lần đóng;")
E8_NEW = (f"đã có mã của năm phần và lối rút lại ở mục `AD-60`, đóng ở mức L3 trong lab ngày {DAY}: phép thử API của từng phần đạt trên SQLite và trên nhánh PostgreSQL lab của tệp phép thử (lần cuối 54/54), "
          f"bộ PostgreSQL đầy đủ chạy lại ở lượt {RUN} trên cây `{TREE}` ({PASSED} đạt, {FAILED} lỗi đã biết của AD-44, {SKIPPED} bỏ qua, {NEWN} lỗi mới);")
E9_OLD = "; chưa chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ cho lần đóng, nên pha thực thi chưa ghi «đóng ở mức L3»."
E9_NEW = (f"; bộ PostgreSQL đầy đủ chạy lại ở lượt {RUN} trên cây `{TREE}` ({PASSED} đạt, {FAILED} lỗi đã biết của AD-44, {SKIPPED} bỏ qua, {NEWN} lỗi mới) và {RUNNABLE} tệp hành trình chạy lại trên nhánh lab "
          f"({JLP} đạt, {JLS} bỏ qua, {JLF} lỗi, cả ba là kiểm độ tương phản trong audit tiếp cận của module khác; {SERVER} tệp cần máy chủ đang chạy nên chưa đo), nên pha thực thi ghi «đóng ở mức L3 trong lab».")

EDITS = {
    MOD: (("E1 closing sentence of the module document", E1_OLD, E1_NEW), ("E2 head of the full-suite paragraph", E2_OLD, E2_NEW),
          ("E2b last sentence of the full-suite paragraph (removed)", E2B_OLD, E2B_NEW)),
    IMPL: (("E3 head of the MKT-14 paragraph", E3_OLD, E3_NEW), ("E4 catalog cell of the MKT-14 row", E4_OLD, E4_NEW),
           ("E5 evidence cell of the MKT-14 row", E5_OLD, E5_NEW), ("E6 start of the evidence paragraph", E6_OLD, E6_NEW),
           ("E9 end of the evidence sentence of the paragraph", E9_OLD, E9_NEW)),
    PR9: (("E7 link cell of the MKT-14 row", E7_OLD, E7_NEW), ("E8 text cell of the MKT-14 row", E8_OLD, E8_NEW)),
}
total = 0
for path, edits in EDITS.items():
    raw = path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    doc = raw.decode("utf-8").replace("\r\n", "\n")
    for label, old, new in edits:
        count = doc.count(old)
        assert count == 1, (path.name, label, count)
        assert not new or new not in doc, (path.name, label, "already there")
        doc = doc.replace(old, new)
        total += 1
        print(f"ok   {path.name}: {label} ({len(old)} -> {len(new)} chars)")
    if not DRY:
        path.write_bytes(doc.replace("\n", eol).encode("utf-8"))
        print(f"     written {path.name} | eol {'CRLF' if eol == chr(13) + chr(10) else 'LF'} | lines {len(doc.split(chr(10))) - 1}")
print(f"RESULT: {total} edits{' written' if not DRY else ' checked (dry; nothing written)'}")
