"""Run 124, main session: patch 1 of the records tools of the records agent, after reading its report, every changed passage of
its preview and the reader's report. Each replacement must match exactly once (twice where said) or nothing is written.
  r124.py            — the reader's coverage read from its report file (a fact) and the two repairs it asked for (the risk row of
                       section 11, the surplus parenthesis of «Kiểm thử»); «Lịch» keeps `enabled`; the «Lab» row keeps the story of
                       004 and adds 005; the checkpoint keeps the page of part three and the pointers of «Bắt đầu bằng»; «Việc kế»
                       names the journey of part two like the other rows; «Lượt trước» ends with a complete sentence and no longer
                       says the ledger read is not done; the journal and the measurement rows say what the red control shows;
                       decimal commas; field 11 counts functions and collected ids; no capital letters for emphasis.
  r124_messages.py   — the records commit message: the ledger read IS done, the usage files of the finished agents are there.
  r124_evidence.py   — four agents; the same wording; six archive rows, not four.
  r124_spotcheck.py  — the carried «Lượt trước» check follows the new sentence; five more checks for the repairs.
  r124_rehearse_setup.py — copies the reader's report and the four metadata files into the rehearsal workspace.
Applied once (marker tmp/r124m-patch-records1.marker).  Usage: r124m_patch_records1.py <W tmp>"""
import sys
from pathlib import Path

T = Path(sys.argv[1])
MARK = T / "r124m-patch-records1.marker"
assert not MARK.exists(), "patch 1 of the records tools was already applied"


def patch(name, pairs):
    p = T / name
    raw = p.read_bytes().decode("utf-8")
    eol = "\r\n" if "\r\n" in raw else "\n"
    s = raw.replace("\r\n", "\n")
    for old, new, count in pairs:
        assert s.count(old) == count, (name, s.count(old), count, old[:80])
        s = s.replace(old, new)
    p.write_bytes(s.replace("\n", eol).encode("utf-8"))
    print("patched", name, len(pairs))


patch("r124.py", [
    # A — «Lịch» keeps the word `enabled`
    ("""          f"lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại; trước đó `{ACTIVE.group(8)}`, trạng thái `{ACTIVE.group(9)}` ở đầu lượt {ACTIVE.group(10)}, sau một lượt liên tiếp báo tạm dừng"),""",
     """          f"lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại; trước đó `enabled` {ACTIVE.group(8)}, trạng thái `{ACTIVE.group(9)}` ở đầu lượt {ACTIVE.group(10)}, sau một lượt liên tiếp báo tạm dừng"),""", 1),
    # B0 — the reader's coverage, read from its report (a fact), before the journal row
    ("""c.decision(DECROW)  # the decision of the order change stands on top of part B
""",
     """c.decision(DECROW)  # the decision of the order change stands on top of part B
# --- the full ledger read of this run: done by a second reader after the usage reset, before the lock; its coverage is read from its report ---
READTXT = (W / "tmp" / "agent-124-read.txt").read_text(encoding="utf-8")
READC, READL = re.search(r"Total characters read: ([\\d,]+)", READTXT), re.search(r"every line 1-(\\d+) read from character 0 to its end", READTXT)
assert READC and READL, "the ledger reader's report does not state its coverage"
READ = c.fact(read_lines=int(READL.group(1)), read_chars=int(READC.group(1).replace(",", "")))
PREV_ROWS = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\\r\\n", "\\n").split("\\n")
assert READ["read_lines"] == len(PREV_ROWS) and PREV_ROWS[-1] == "", (READ["read_lines"], len(PREV_ROWS))  # the reader read the ledger of PREV: every split element, the empty tail included
assert "No active stop request" in READTXT, "the reader's report does not say that no stop request stands"
c.trusted.update({str(READ["read_lines"]), str(READ["read_chars"])})
READ_CH = f"{READ['read_chars']:,}".replace(",", " ")
READ_TEXT = f"đọc đủ {READ['read_lines']} phần tử dòng của sổ ở `{PREV}`, {READ_CH} ký tự"
""", 1),
    # B1 — the journal row
    ("""    f"Lượt này đổi thứ tự so với bàn giao của lượt 123: sửa ghi chú TRƯỚC khi đo đột biến, vì bản sửa đổi chính hàm""",
     """    f"Lượt này đổi thứ tự so với bàn giao của lượt 123: sửa ghi chú trước khi đo đột biến, vì bản sửa đổi chính hàm""", 1),
    ("""    f"Hai tác tử của lần chuẩn bị đầu dừng vì hết hạn mức sử dụng của mô hình lúc {DIED.group(1)} (đặt lại {DIED.group(2)}), không có tổng token để ghi; mã do phiên chính viết trên bản sao với phép thử trước (đỏ trên mã cũ: {REDV.group(1)} lỗi `KeyError: 'decision_note'`; ảnh mirror đỏ: «assert not blocked»); "
    f"bản nháp đầu của migration bị đường phát hành từ chối trên bản sao nháp của lab («function result type must be specified» — mất `RETURNS trigger`), sửa trước khóa; phép đối chứng đỏ trên bản sao khẳng định phép thử mới bắt đúng thiếu ảnh trigger ({CTRL2.group(1)} lỗi, {CTRL2.group(2)} đạt). "
    f"Bản đọc trọn sổ của lượt {RUN} chưa làm (hai tác tử trên dừng vì hạn mức; đọc lại trước hoặc sau khi lấy khóa). Không gọi mô hình. "
""",
     """    f"Hai tác tử của lần chuẩn bị đầu (đọc sổ trọn, viết mã) dừng vì hết hạn mức sử dụng của mô hình lúc {DIED.group(1)} (đặt lại {DIED.group(2)}), không có tổng token để ghi; mã do phiên chính viết trên bản sao với phép thử trước (đỏ trên mã cũ: {REDV.group(1)} lỗi `KeyError: 'decision_note'`; phép thử ảnh SQLite đỏ trên ảnh cũ: «assert not blocked»); "
    f"bản nháp đầu của migration bị đường phát hành từ chối trên bản sao nháp của lab («function result type must be specified» — mất `RETURNS trigger`), sửa trước khóa; phép đối chứng đỏ trên bản sao (cột mới và hàm `refund_decide` mới, hàm kích hoạt của 004) cho thấy phép thử chỉ trên lab bắt đúng dòng thiếu của hàm kích hoạt PostgreSQL ({CTRL2.group(1)} lỗi, {CTRL2.group(2)} đạt). "
    f"Bản đọc trọn sổ của lượt {RUN} do một tác tử đọc khác làm sau khi đặt lại hạn mức, trước khi lấy khóa ({READ_TEXT}). Không gọi mô hình. "
""", 1),
    # C — the measurement rows
    ("""f"fingerprint runtime `{FP}` ghi lúc {APPEND} trước khi migrate lab; migrate áp `005` lên lab và kết thúc «Migrations and releases are current.»; {MIGRATED} |")""",
     """f"fingerprint runtime `{FP}` ghi lúc {APPEND} trước khi migrate lab, migrate kết thúc «Migrations and releases are current.»; {MIGRATED} |")""", 1),
    ("""c.measure(f"| Tập dượt trước khóa trên hai bản sao nháp của cơ sở dữ liệu lab (không phải lab thật), cây bản sao mã `{CLONEFP[:12]}` là fingerprint của cây hạng mục ghi vào bản ghi khóa của chính bản sao | \"""",
     """c.measure(f"| Tập dượt trước khóa trên hai bản sao nháp của cơ sở dữ liệu lab (không phải lab thật; bản sao mã `tmp/r124-clone` mang fingerprint `{CLONEFP[:12]}` của cây hạng mục trong bản ghi khóa của chính nó) | \"""", 1),
    ("""nhánh lab năm tệp trên bản sao cuối `{SCARM.group(1)} đạt` ({SCARM.group(2)} s); \"""",
     """nhánh lab năm tệp trên cây cuối của bản sao mã `{SCARM.group(1)} đạt` ({SCARM.group(2).replace('.', ',')} s); \"""", 1),
    ("""phép thử chỉ lab fails đúng ở «record step + a change of the note»""",
     """phép thử chỉ trên lab đỏ đúng ở «record step + a change of the note»""", 1),
    # D — field 11: functions and collected ids
    ("""f"Lượt {RUN}: hai phép thử mới của ghi chú quyết định hoàn tiền: SQLite""",
     """f"Lượt {RUN}: hai hàm phép thử mới của ghi chú quyết định hoàn tiền (ba phép thử thu thập): SQLite""", 2),
    # E — field 15
    ("""sửa ghi chú của quyết định hoàn tiền TRƯỚC khi đo đột biến, vì bản sửa đổi chính hàm `decide_refund` mà đột biến sẽ đo, nên đo trước khi sửa là phải đo lại \"""",
     """sửa ghi chú của quyết định hoàn tiền trước khi đo đột biến, vì bản sửa đổi chính hàm `decide_refund` mà đột biến sẽ đo, nên đo trước khi sửa là phải đo lại \"""", 1),
    # F + J — the «Lab» row keeps the story of 004; two repairs of the ledger read
    ("""c.swap("| Lab |", LABOLD, f"dòng thanh toán ở mức 5 ({MIGRATED})")
""",
     """c.swap("| Lab |", LABOLD, "dòng thanh toán ở mức 5 (migration `004_payments.sql` chạy lần đầu lúc 13:50 ngày 17/12/2026 trên bản sao nháp của lab (`amc_test_r122_scratch`), "
       "rồi áp lên lab ở lượt tập dượt trước khóa (14:10 ngày 17/12/2026, trên bản sao có bản ghi khóa riêng), nên lệnh migrate dưới khóa của lượt "
       f"{c.fact(run_of_004=values[0] - 1)['run_of_004']} thấy hiện hành và không áp gì thêm; {MIGRATED})")
# --- two repairs the full ledger read of this run asked for (both verified by command on the ledger of PREV before the lock) --------------
RISKROW = "| Docker Desktop bị «Reset to factory defaults»"
assert sum(r.startswith(RISKROW) for r in c.rows) == 1
c.swap(RISKROW, "3 lượt làm việc liên tiếp của lượt 122 kết thúc không có khóa vì cùng lỗi môi trường", "3 lượt làm việc liên tiếp trước lượt 122 kết thúc không có khóa vì cùng lỗi môi trường")
KTROW = "| Kiểm thử |"
assert c.rows[c._line(KTROW)].count("nay ở lưu trữ phần E).") == 1
c.swap(KTROW, "nay ở lưu trữ phần E).", "nay ở lưu trữ phần E.")
REPAIRS = c.fact(reader_repairs=["the risk row of section 11: the three lockless arrivals came before run 122, not of it", "«Kiểm thử»: one closing parenthesis too many"])
""", 1),
    # G — «Việc kế» names the journey of part two
    ("""f"Việc kế: lượt {NEXT} lấy khóa bằng mã `AD-59` rồi đo đột biến nhánh `except` của các đường của phần ba và chốt hành trình nghiệm thu cố định của phần ba vào trường 10 và lưu trữ phần B, rồi tài liệu `docs/BILLING-OPERATIONS.md` \"""",
     """f"Việc kế: lượt {NEXT} lấy khóa bằng mã `AD-59` rồi đo đột biến nhánh `except` của các đường của phần ba — nay đo trên đường `decide_refund` đã đổi — rồi chốt hành trình nghiệm thu cố định của phần ba (cùng hành trình còn thiếu của phần hai) vào trường 10 và lưu trữ phần B, rồi tài liệu `docs/BILLING-OPERATIONS.md` \"""", 1),
    # H — the checkpoint keeps the page of part three
    ("""            f"phần ba có mã ở `c054c7b`, trang phần ba ở `c4b02db`, ghi chú của quyết định hoàn tiền ở `{CODE}` từ lượt {AT} ngày {WDAY}: migration `005_refund_note.sql` `[1, 2, 3, 4, 5]`) "
""",
     """            f"phần ba có mã ở `c054c7b`, trang phần ba ở `c4b02db` từ lượt 17:46 ngày 17/12/2026 («Thanh toán giả định», «Hoàn tiền», «Nhắc nợ», hành trình Chromium thứ tư; không fingerprint mới vì tệp tĩnh và phép thử nằm ngoài fingerprint); "
            f"ghi chú của quyết định hoàn tiền ở `{CODE}` từ lượt {AT} ngày {WDAY} (migration `005_refund_note.sql` `[1, 2, 3, 4, 5]`, fingerprint số {FPCOUNT})) "
""", 1),
    # I — «Bắt đầu bằng» keeps the pointers of the page and of the mutations
    ("""        (BEG1, "(trường 10 và trường 15: việc của lượt 125)"),""",
     """        (BEG1, f"(trường 8: các đường của phần ba và ghi chú của quyết định hoàn tiền; trường 10 và trường 15: việc của lượt {NEXT})"),""", 1),
    ("""        (BEG2, f"phần ba có mã ở `c054c7b`, trang phần ba ở `c4b02db`, ghi chú của quyết định hoàn tiền ở `{CODE}`: `migrations/billing/005_refund_note.sql`, `tests/test_billing_payments.py`")):""",
     """        (BEG2, f"phần ba có mã ở `c054c7b`, trang phần ba ở `c4b02db`: `app/static/` (trang phần ba), `tests/browser_billing.py`, `tests/test_billing_payments.py`, ghi chú của quyết định hoàn tiền ở `{CODE}`: `migrations/billing/005_refund_note.sql`")):""", 1),
    # K — «Lượt trước»: the reader's result, the repairs, a complete ending (two small replacements: no indentation to match)
    ("""không có tổng token để ghi; bản đọc trọn sổ của lượt {RUN} vì thế chưa làm, đọc lại trước hoặc sau khi lấy khóa. \"""",
     """không có tổng token để ghi; bản đọc trọn sổ của lượt {RUN} do một tác tử đọc khác làm sau khi đặt lại hạn mức, trước khi lấy khóa ({READ_TEXT}); không có yêu cầu dừng nào của chủ dự án trong sổ. \"""", 1),
    ("""), ảnh mirror đỏ («assert not blocked») rồi xanh; \"""",
     """), phép thử ảnh SQLite đỏ trên ảnh cũ («assert not blocked») rồi xanh; \"""", 1),
    ("""          f"{words(BAD['blocker_bad'])} dòng của bảng blocker ở mục 11 có {BAD['blocker_cells']} ô cho {BCOLS} cột; cụm «mục tiêu SQLite» ở dòng «Hạng mục đang làm» ({DUP['dup_sqlite']} chỗ, câu chữ). "
          f"Ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt |")""",
     """          f"{words(BAD['blocker_bad'])} dòng của bảng blocker ở mục 11 có {BAD['blocker_cells']} ô cho {BCOLS} cột; cụm «mục tiêu SQLite» ở dòng «Hạng mục đang làm» ({DUP['dup_sqlite']} chỗ, câu chữ). "
          f"Sửa trong lượt này nhờ bản đọc trọn sổ: dòng rủi ro ở mục 11 gọi ba lượt không có khóa là «của lượt 122» (thực tế là ba lượt trước lượt 122), dòng «Kiểm thử» có một dấu ngoặc đóng thừa. "
          + (f"Bản đọc vẫn báo, chưa sửa: dòng nhật ký của lượt 123 nói «4 hành trình đạt dưới khóa (4 đạt, …)», cùng một số hai lần trong một cụm (dòng đã commit của lưu trữ). " if JRED else "")
          + f"Ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt {RUN} (lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại). |")""", 1),
    ("""OLDLP = c.rows[c._line("| Lượt trước |")]
""",
     """OLDLP = c.rows[c._line("| Lượt trước |")]
JRED = sum("4 hành trình đạt dưới khóa (4 đạt" in a for a in c.arows)  # the redundancy of the journal row of run 123, reported by the reader (a committed archive row)
assert JRED >= 1
c.trusted.add("4")  # the digit stands in the quoted archive row: the count the journal row of run 123 gives twice
""", 1),
    (""""lesson": LESSON_TEXT, "carried_reports": DUP, "blocker": BAD}""",
     """"lesson": LESSON_TEXT, "carried_reports": DUP, "blocker": BAD, "reader": READ, "reader_repairs": REPAIRS}""", 1),
])

patch("r124_messages.py", [
    ("""Both first-preparation agents died on the model usage limit (totalTokens null: no usage file reports a completed run); "
        f"the full ledger read of this run is NOT done and the closing says so; the code was written by the main session on the clone, tests-first (red on the old code, red mirror, then green). \"""",
     """Both first-preparation agents died on the model usage limit (totalTokens null); "
        f"a second reader and a records agent ran after the reset and finished before the lock: the full ledger read of this run is done (its coverage is read from the reader's report) and two of its repairs are in the records; "
        f"the code was written by the main session on the clone, tests-first (red on the old code, red SQLite-mirror test, then green). \"""", 1),
    ("""        f"The closing script was written by an agent on a scratch clone whose usage file may not be there at write time; the main session reviewed it against the real order of the lock phase before the real repository was touched. \"""",
     """        f"The closing script was written by a records agent on a scratch clone and patched by the main session after reading every changed passage of its preview; the main session reviewed the scripts against the real order of the lock phase before the real repository was touched. \"""", 1),
])

patch("r124_evidence.py", [
    ("""for key, name in (("reader", "r124-reader-agent-meta.json"), ("code", "r124-code-agent-meta.json"), ("records", "r124-records-agent-meta.json")):""",
     """for key, name in (("reader-first", "r124-reader1-agent-meta.json"), ("code-first", "r124-code1-agent-meta.json"), ("reader", "r124-reader2-agent-meta.json"), ("records", "r124-records-agent-meta.json")):""", 1),
    ("""— totalTokens null, không có tổng token để ghi; bản đọc trọn sổ của lượt {RUN} chưa làm. \"""",
     """— totalTokens null, không có tổng token để ghi; hai tác tử chạy lại sau khi đặt lại hạn mức và chạy xong trước khi lấy khóa (tác tử đọc trọn sổ: báo cáo ở agent-124-read.txt; tác tử công cụ ghi sổ: báo cáo ở agent-124-records.txt). \"""", 1),
    ("""ảnh mirror đỏ: «assert not blocked»""", """phép thử ảnh SQLite đỏ trên ảnh cũ: «assert not blocked»""", 1),
    ("""phép đối chứng đỏ bắt đúng thiếu ảnh trigger""", """phép đối chứng đỏ cho thấy phép thử chỉ trên lab bắt đúng dòng thiếu của hàm kích hoạt PostgreSQL""", 1),
    ("""    f"Bốn dòng mới ở lưu trữ: dòng nhật ký của lượt {RUN}, dòng quyết định của việc đổi thứ tự (phần B), dòng số đo mục tiêu và dòng số đo bộ mặc định (phần D), dòng tập dượt bản sao nháp (phần D); một bài học mới về phần đầu hàm của migration ghép và ảnh SQLite của trigger.",""",
     """    f"Sáu dòng mới ở lưu trữ: dòng nhật ký của lượt {RUN}, dòng quyết định của việc đổi thứ tự (phần B), dòng fingerprint số {F2['count']} (phần D), dòng số đo mục tiêu, dòng số đo bộ mặc định và dòng tập dượt bản sao nháp (phần D); một bài học mới về phần đầu hàm của migration ghép và ảnh SQLite của trigger.",""", 1),
])

patch("r124_spotcheck.py", [
    ("""      and "không có tổng token để ghi" in prev_row and "chưa làm" in prev_row)""",
     """      and "không có tổng token để ghi" in prev_row and "do một tác tử đọc khác làm sau khi đặt lại hạn mức" in prev_row and "chưa làm, đọc lại" not in prev_row)""", 1),
    ("""check("«Lượt trước» carries the open «Chỉ báo, chưa sửa» list with counts re-read and names the two dead agents without token totals",""",
     """check("«Lượt trước» carries the open «Chỉ báo, chưa sửa» list with counts re-read, names the two dead agents without token totals and the second reader that finished before the lock",""", 1),
    ("""itemrows = [r for r in led.split("\\n") if re.match(r"^\\| (?:AD|XD)-\\d+[a-z]? \\| ", r)]""",
     """ktrow = row(led_lines, "| Kiểm thử |")
risk = row(led_lines, "| Docker Desktop bị «Reset to factory defaults»")
check("repairs of the ledger read: the risk row of section 11 names the three lockless arrivals as before run 122, «Kiểm thử» closes its parentheses, «Lịch» keeps `enabled` 0",
      "3 lượt làm việc liên tiếp trước lượt 122 kết thúc không có khóa vì cùng lỗi môi trường" in risk and "của lượt 122 kết thúc không có khóa" not in risk
      and ktrow.count("(") == ktrow.count(")") and "nay ở lưu trữ phần E." in ktrow and "nay ở lưu trữ phần E)." not in ktrow
      and "trước đó `enabled` 0, trạng thái `paused`" in lich)
check("«Lượt trước» ends with a complete sentence that names run 124 as the third active run; the checkpoint keeps the page of part three and the pointers of «Bắt đầu bằng»",
      prev_row.rstrip().endswith("liên tiếp báo hoạt động trở lại. |") and f"`{facts['app']['status']}` ở đầu lượt {facts['run']} (lượt thứ ba liên tiếp" in prev_row
      and "Sửa trong lượt này nhờ bản đọc trọn sổ" in prev_row
      and "trang phần ba ở `c4b02db` từ lượt 17:46 ngày 17/12/2026 («Thanh toán giả định», «Hoàn tiền», «Nhắc nợ», hành trình Chromium thứ tư" in cp
      and "`app/static/` (trang phần ba), `tests/browser_billing.py`, `tests/test_billing_payments.py`, ghi chú của quyết định hoàn tiền ở" in cp)
check("«Lab» keeps the story of 004 under the level 5 of this run", "migration `004_payments.sql` chạy lần đầu lúc 13:50 ngày 17/12/2026" in lab and "migrate dưới khóa của lượt 122 thấy hiện hành" in lab)
itemrows = [r for r in led.split("\\n") if re.match(r"^\\| (?:AD|XD)-\\d+[a-z]? \\| ", r)]""", 1),
])

patch("r124_rehearse_setup.py", [
    ("""for name in ("r124-item-files.txt", "r124-item-tests.txt", "r124-fp-reason.txt", "r124m-state.txt"):""",
     """for name in ("r124-item-files.txt", "r124-item-tests.txt", "r124-fp-reason.txt", "r124m-state.txt", "agent-124-read.txt",
             "r124-reader1-agent-meta.json", "r124-code1-agent-meta.json", "r124-reader2-agent-meta.json", "r124-records-agent-meta.json"):""", 1),
])
MARK.write_text("patch 1 of the records tools applied\n", encoding="utf-8")
print("patch 1 of the records tools applied")
