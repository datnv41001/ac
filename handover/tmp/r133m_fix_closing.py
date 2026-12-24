"""Run 133 (main session): re-anchor the GENERATED closing script tmp/r133.py (a name-substituted copy of r132.py: same lines,
the names and the run numbers moved, everything else still of run 132) for part three of AD-61. Every edit addresses the line
numbers of the MODEL (r132.py) and asserts a distinctive substring of the first and the last old line before it replaces the
range; the edits run from the bottom up so the numbers stay valid. Nothing is replaced by memory alone: the old spans the
closing will swap are printed by tmp/r133m_probe_spans.py from the real ledger. A second call refuses (the tool is for a fresh
generated copy: `r133m_gen.py r132.py r133.py --force` first).
Usage: r133m_fix_closing.py"""
import sys
from pathlib import Path

T = Path(__file__).resolve().parent
P = T / "r133.py"
text = P.read_text(encoding="utf-8")
assert "NPOL = NDROP = NOPEN = NROUTE = None" in text and 'PREV, ITEM, LABEL, RUN = "cef150e"' in text, "r133.py is not the fresh generated copy of r132.py"
L = text.split("\n")
L0 = list(L)  # the lines of the generated copy before any edit (for the substring edits)
assert len(L) == len((T / "r132.py").read_text(encoding="utf-8").split("\n")), "the generated copy must have the lines of the model"
E = []



def subline(n, old_part, new_part):
    """replace ONE substring of the original line n (it must stand there once); the rest of the line stays as generated"""
    assert L0[n - 1].count(old_part) == 1, (n, old_part[:50], L0[n - 1].count(old_part))
    blk(n, n, old_part, old_part, L0[n - 1].replace(old_part, new_part))

def blk(first, last, exp_first, exp_last, new):
    E.append((first, last, exp_first, exp_last, new.strip("\n")))


def one(n, exp, new):
    blk(n, n, exp, exp, new)


D = r'''"""Run 133 (AD-61d, item AD-61): the closing script of a tests-and-mutations run WITHOUT any review at the head. The review 8
no. 16 and the fourth ra 32 were written at the head of run 131; the next ones open at runs 139 and 163, and this script only
ASSERTS those clauses of the ledger (read from the rows, never moved). What this run writes: part three of AD-61 — the test of
the error-response body of the create route of each stage-3 module (one parametrized test function — four modules, two kinds
of forced failure, two tenants — in the hygiene file `tests/test_error_response_hygiene.py`, the file sheet field 6 names),
a tests-and-mutations run when the item commit stands on a8eaa79: the item file byte for byte from the scratch clone, ruff,
the targeted test on SQLite, the lab arm, the driver q133_mutate.py (three mutants in memory by the pytest plugin r133mut.py:
the exception's own text, its traceback, the SQL statement with its bound values), a new floor because the new test is
collected, one matrix row citing the item commit (in the table of AD-05, right after its last row). WITHOUT the item commit:
no lab log, no mutation log, no new floor, no matrix row — the floor rows stay as they are and every text says part three
moves to run 134. The shape is read from Git, never a flag.
Lock-phase order: `r133.py <repo> <W> --facts` FIRST (measures everything the texts may quote and writes
W/tmp/r133-closing-facts.json — the {c.PATH} namespace of the filler — plus W/tmp/r133-texts-for-fill.json, the texts of the
main session with the variant of THIS shape under the plain keys), then `r133_texts_fill.py <texts for fill> <closing facts>
<filled> <W>`, then `r133.py <repo> <W> [--dry]` for the documents. The writing time AT and the day are the stamp the FILLED
texts carry (the clock of the filler), so the texts and the rows name the same minute. Every number is read by command from
Git, the logs of the label, the mutation log, the default-suite log, the labels of the previous run and the ledger rows.
Usage: r133.py <repo> <W> [--dry | --facts]"""'''
blk(1, 17, "Run 133 (AD-61d, item AD-61): the closing script", "Usage: r133.py <repo> <W> [--dry | --facts]", D)
one(31, 'PREV, ITEM, LABEL, RUN = "cef150e"', 'PREV, ITEM, LABEL, RUN = "a8eaa79", "AD-61", "AD-61d", 133')
one(34, "OLDFLOOR = [1325, 801, 524, 43]", "OLDFLOOR = [1329, 803, 526, 43]   # the floor of run 132, measured on its item commit")
one(35, 'OLDHEAD7 = "45abeb3"', 'OLDHEAD7 = "40b689d"')
one(36, "NEXT_REVIEW_RUN, NEXT_R32 = 139, 163", 'NEXT_REVIEW_RUN, NEXT_R32 = 139, 163  # as the ledger says since run 131; asserted against the «Lịch» row below, never moved here\nREVIEW_RUN = 131                # the run whose head wrote review 16 and the fourth ra 32 (the «Lịch» clause names its clock time)')
one(39, 'FILES_ITEM = ["tests/test_support_desk.py"]', 'FILES_ITEM = ["tests/test_error_response_hygiene.py"]')
one(40, 'SUBJECT_ITEM = "AD-61 part two tests:"', 'SUBJECT_ITEM = "AD-61 part three tests:"')
one(41, 'REQUIREMENT = "8 (T-06, phần hai)"', 'REQUIREMENT = "8 (T-06, phần ba)"   # the requirement line of the matrix: the matrix maps the generic error body of AD-05 to line 8 too')
one(43, 'E61 = W / "evidence" / "AD-61"', 'E61 = W / "evidence" / "AD-61"\n'
    'VARIANTS, VARIANTS_LAB = 8, 16  # items of the one new test on each branch: four modules x two failures (x two tenants inside the test); asserted against the logs\n'
    'FIELDS_OLD, FIELDS_NEW = "theo các trường 8, 10 và 11 của phiếu", "theo các trường 6, 8, 10 và 11 của phiếu"  # finding (a) of the reader of this run: the plan sentences dropped field 6')
one(47, 'c.fact(this_run=RUN, prev_run=RUN - 1', 'c.fact(this_run=RUN, prev_run=RUN - 1, requirement_line=8, last_review_no=16, next_review_no=17, review_run=REVIEW_RUN, variants=VARIANTS, variants_lab=VARIANTS_LAB,\n'
    '       fields_old=FIELDS_OLD, fields_new=FIELDS_NEW)\ntrust_text(FIELDS_OLD, FIELDS_NEW)')
subline(96, "the item commit must carry exactly the one test file of part two", "the item commit must carry exactly the one test file of part three")
one(107, "assert NEXT_REVIEW_RUN == RUN - 1 + REVIEW_EVERY", 'assert NEXT_REVIEW_RUN == REVIEW_RUN + REVIEW_EVERY and NEXT_R32 == REVIEW_RUN + RA_EVERY, "139 and 163 are the run that wrote the clauses plus 8 and 32"')
one(108, 'assert words(RUN) == "một trăm ba mươi hai"', 'assert words(RUN) == "một trăm ba mươi ba" and words(NEXT_REVIEW_RUN) == "một trăm ba mươi chín"')
blk(109, 112, "TESTS_ITEM = []  # the two node ids", "TESTS_ITEM), TESTS_ITEM", r'''TESTS_ITEM = []  # the one node id the lock phase ran; read only in the item shape (a no-item workspace needs no item inputs)
if HAS_ITEM:
    TESTS_ITEM = [line.strip() for line in (TT / "r133-item-tests.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(TESTS_ITEM) == 1 and all(t.startswith(FILES_ITEM[0] + "::test_") for t in TESTS_ITEM), TESTS_ITEM''')
one(121, "assert 0 <= GAP <= 600, GAP", "assert 0 <= GAP <= 1500, GAP  # the lock is taken after the reset of the provider's usage limit: hours after the previous release")
blk(143, 145, "SV_P = SV_S = LV_P = KILLED = TOTALM = GREEN = TOTALC = None", "NPOL = NDROP = NOPEN = NROUTE = None", r'''SV_P = SV_S = LV_P = KILLED = TOTALM = GREEN = TOTALC = None
SVSEC = LVSEC = A = FLOOR = G0 = G1 = DELTA = SUITE_AT = SUITE_DAY = MUTLOG = NEWFN = None
NECHO = NTRACE = NPARAMS = None
REDS = {}  # name of a killed mutant -> (red variants on the SQLite arm, red variants on the lab arm), read from the driver's lines''')
subline(149, "AD-61 part two tests, targeted tests on SQLite", "AD-61 part three tests, targeted tests on SQLite")
subline(162, "AD-61 part two tests, targeted tests on the lab branch", "AD-61 part three tests, targeted tests on the lab branch")
subline(174, "mutations of part two of AD-61 (q133_mutate.py, scratch copies only)", "mutations of part three of AD-61 (q133_mutate.py, in memory only)")
blk(179, 185, "MUTK = [ln for ln in MUTTXT.splitlines()", "NPOL = NOPEN + NDROP", r'''    MUTK = [ln for ln in MUTTXT.splitlines() if ln.startswith("mutation ") and re.search(r"\bKILLED\b", ln)]
    assert len(MUTK) == TOTALM, (len(MUTK), TOTALM, MUTK[:2])
    NECHO = sum(1 for ln in MUTK if ln.startswith("mutation 1: echo "))
    NTRACE = sum(1 for ln in MUTK if ln.startswith("mutation 2: trace "))
    NPARAMS = sum(1 for ln in MUTK if ln.startswith("mutation 3: params "))
    assert (NECHO, NTRACE, NPARAMS) == (1, 1, 1), (NECHO, NTRACE, NPARAMS, MUTK)
    for ln in MUTK:  # «mutation <n>: <name> ... KILLED | pytest exit <c> | judged on the SQLite arm: <x> of 8 variants red (...) | the same mutant on the lab arm (for the record): <y> of 16 variants red, pytest exit <c>»
        m = re.fullmatch(r"mutation (\d): (\w+) \.\.\. KILLED \| pytest exit (\d) \| judged on the SQLite arm: (\d+) of 8 variants red \((?:[a-z0-9, -]*)\) \| "
                         r"the same mutant on the lab arm \(for the record\): (\d+) of 16 variants red, pytest exit (\d)", ln)
        assert m and (m.group(1), m.group(3), m.group(6)) == (str(len(REDS) + 1), "1", "1"), ln[:220]
        REDS[m.group(2)] = (int(m.group(4)), int(m.group(5)))
    assert REDS == {"echo": (VARIANTS, VARIANTS_LAB), "trace": (VARIANTS, VARIANTS_LAB), "params": (VARIANTS // 2, VARIANTS_LAB // 2)}, REDS  # the statement-parameters mutant has no statement to show for the service failure''')
one(192, 'assert re.search(r"the SQLite branch RED, the lab branch green"', '    assert MUTTXT.count(f"of {VARIANTS} variants red") == TOTALM and MUTTXT.count(f"of {VARIANTS_LAB} variants red") == TOTALM, "each killed mutant names its red counts on both arms"')
blk(193, 194, "c.fact(killed=KILLED, total_mut=TOTALM", "mut_policy=NPOL)", r'''    c.fact(killed=KILLED, total_mut=TOTALM, controls_green=GREEN, controls_total=TOTALC, driver="$W/tmp/q133_mutate.py",
           mut_echo=NECHO, mut_trace=NTRACE, mut_params=NPARAMS,
           red_echo_sqlite=REDS["echo"][0], red_trace_sqlite=REDS["trace"][0], red_params_sqlite=REDS["params"][0],
           red_echo_lab=REDS["echo"][1], red_trace_lab=REDS["trace"][1], red_params_lab=REDS["params"][1])''')
blk(211, 212, "NEWFN = c.fact(new_functions=", "the two-branch pattern of field 11)", r'''    NEWFN = c.fact(new_functions=len(re.findall(r"^\+\s*def test_", git(repo, "show", "--format=", "--unified=0", CODEFULL), re.M)))["new_functions"]
    assert NEWFN == len(TESTS_ITEM) == 1 and G0 == G1 == VARIANTS * NEWFN, (NEWFN, G0, G1, TESTS_ITEM)  # one new test function of eight variants: eight newly passed SQLite items and eight newly skipped lab items (the two-branch pattern of field 11)''')
one(218, "each row leads to one of the two new tests", "    assert CITED == sorted(TESTS_ITEM), (CITED, TESTS_ITEM)  # the row leads to the new test")
one(260, "assert values ==", "assert values == [132, 130, 2, 45, 1, 1], values")
one(263, "assert RUN == values[0] + 1 and NEXT_REVIEW_RUN", "assert RUN == values[0] + 1 and NEXT_REVIEW_RUN == RUN + REVIEW_EVERY - (values[4] + 1) and NEXT_R32 == RUN + RA_EVERY - (values[5] + 1)  # 139 = 131 + 8 and 163 = 131 + 32: the counters restarted at run 131; every run since moves them by one")
one(269, "assert NEW_COUNTERS[4] == NEW_COUNTERS[5] == 1", "assert NEW_COUNTERS[4] == NEW_COUNTERS[5] == 2, NEW_COUNTERS  # run 132 and this run are the two progressed runs since the counters restarted")
blk(286, 287, "# --- what the read of this run found", "# unexplained difference of two minutes", "# --- what the read of this run found: one stale wording (the list of the sheet fields in three plan sentences, repaired below — every sentence this run\n"
    "# rewrites anyway) and nothing new beyond the carried lists — every number is READ from the ledger of PREV -----")
blk(301, 302, "assert (READF[\"hold_total\"]", "== (129, 128)", r'''CARRIED = re.search(r"hiệu của hai tổng phút giữ khóa \((\d+) trừ (\d+)\) lệch (\d+) phút khỏi số phút ghi cho lượt (\d+)", PREV_LED_TXT)  # the report of run 132, carried in «Lượt trước»
assert CARRIED and (READF["hold_total"] - int(CARRIED.group(1)) == READF["hold_progressive"] - int(CARRIED.group(2))  # run 132 added its own lock minutes to both sums
                    and READF["hold_gap"] == int(CARRIED.group(3)) and READF["hold_idle_run"] == int(CARRIED.group(4))), (READF, CARRIED and CARRIED.groups())
assert (AD59_RUN, int(PG_RUN)) == (129, 128), (AD59_RUN, PG_RUN)  # AD-59 closed at run 129; the full PostgreSQL suite re-run at run 128''')
blk(303, 314, "CF = {\"this_run\": RUN", "floor_delta_skipped\": G1})", r'''CF = {"this_run": RUN, "next_run": NEXT, "prev_run": RUN - 1, "enabled": EN, "active_streak": words(ORD_AFTER), "gap_before": GAP,
      "prev_release": PREV_RELEASE, "clone_dirs_tmp": CLONE_DIRS, "lines_read": READ_LINES,
      "reader_tokens": AG["reader"]["ag_reader_tokens"], "reader_tool_uses": AG["reader"]["ag_reader_tools"],
      "fingerprint_no": FPCOUNT, "agents_count": len(USAGE), "next_review_run": NEXT_REVIEW_RUN, "next_r32": NEXT_R32, "review_run": REVIEW_RUN,
      "old_floor": OLDFLOOR, "old_head": OLDHEAD7, "fields_old": FIELDS_OLD, "fields_new": FIELDS_NEW, **READF}
if HAS_ITEM:
    CF.update({"item_commit": CODE, "item_files": len(FILES_ITEM), "new_tests": DELTA, "new_functions": NEWFN, "matrix_rows": len(MATRIX_ROWS),
               "kills": KILLED, "mutants": TOTALM, "mutants_echo": NECHO, "mutants_trace": NTRACE, "mutants_params": NPARAMS,
               "variants": VARIANTS, "variants_lab": VARIANTS_LAB, "red_echo_sqlite": REDS["echo"][0], "red_trace_sqlite": REDS["trace"][0], "red_params_sqlite": REDS["params"][0],
               "red_echo_lab": REDS["echo"][1], "red_trace_lab": REDS["trace"][1], "red_params_lab": REDS["params"][1],
               "controls": GREEN, "sqlite_passed": SV_P, "sqlite_skipped": SV_S, "sqlite_seconds": SVSEC.replace(".", ","),
               "lab_passed": LV_P, "lab_seconds": LVSEC.replace(".", ","),
               "floor_collected": FLOOR[0], "floor_passed": FLOOR[1], "floor_skipped": FLOOR[2], "floor_failed": 0,
               "floor_delta": DELTA, "floor_delta_passed": G0, "floor_delta_skipped": G1})''')
one(346, 'assert "phần hai" in FILLED["journal"]', '    assert "phần ba" in FILLED["journal"], "the journal text of the texts file must name the shape it ran"')
one(348, "the no-item journal text must say part two moves to the next run", '    assert str(NEXT) in FILLED["journal"], "the no-item journal text must say part three moves to the next run"')
blk(349, 352, "COMMIT_CELL = (", "theo phiếu\")", r'''COMMIT_CELL = (f"`{CODE}` ({words(len(FILES_ITEM))} tệp phép thử có thêm phép thử của phần ba) và commit sổ của lượt này" if HAS_ITEM else
               "commit sổ của lượt này (không commit hạng mục ở lượt này)")
NEXT_CELL = (f"Lượt {NEXT}: phần bốn của `{ITEM}` (văn bản mang lệnh hoặc thẻ HTML) theo phiếu" if HAS_ITEM else
             f"Lượt {NEXT}: viết phần ba của `{ITEM}` (thân phản hồi lỗi của route bốn module) theo phiếu")''')
blk(358, 363, "c.measure(f\"| Phép thử và đột biến của phần hai", "thêm {DELTA} phép thử |\")", r'''    c.measure(f"| Phép thử và đột biến của phần ba của `AD-61` ({NEWFN} hàm phép thử mới trong tệp `{FILES_ITEM[0]}`, {VARIANTS} biến thể ở mỗi nhánh: bốn module × hai loại lỗi × hai tenant; cây chưa commit lúc chạy, được commit ở `{CODE}`; lượt {AT} ngày {WDAY} | "
              f"SQLite: {SV_P} đạt, {SV_S} bỏ qua ({SVSEC.replace('.', ',')} s); PostgreSQL lab (`AMC_TEST_PG=1`, env nạp trong subshell): {LV_P} đạt ({LVSEC.replace('.', ',')} s); ruff đạt. "
              f"Đột biến (chạy sau khi nhánh lab kết thúc, trước bộ mặc định) bằng `q133_mutate.py`, đổi trong bộ nhớ bằng plugin pytest `r133mut.py` (không bản sao nháp nào của lab): "
              f"{NECHO} đột biến app trả văn bản ngoại lệ (bị bắt ở {REDS['echo'][0]} của {VARIANTS} biến thể nhánh SQLite), {NTRACE} đột biến app trả traceback (bị bắt ở {REDS['trace'][0]} của {VARIANTS}), "
              f"{NPARAMS} đột biến app trả câu SQL và giá trị gắn (bị bắt ở {REDS['params'][0]} của {VARIANTS}: các biến thể lỗi cơ sở dữ liệu; các biến thể lỗi dịch vụ không có câu SQL nên xanh dưới đột biến này, ghi rõ): "
              f"{TOTALM} đột biến, {KILLED} bị bắt, {GREEN} phép đối chứng không đổi gì thì xanh, kết quả «RESULT: {KILLED} of {TOTALM} mutations killed; controls that stayed green: {GREEN} of {TOTALC}» ở `$W/logs/{MUTLOG}`; cây giữ nguyên trước và sau. "
              f"Bộ mặc định trên cây sạch `{CODE}`: {FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s) — sàn mới, phép thử mới của phần ba thêm {DELTA} phép thử |")''')
one(380, "commit phép thử của phần hai, thêm vào tệp có sẵn", "            f\"Cập nhật ở lượt {RUN} ({AT} ngày {WDAY}): `main` tại `{CODEFULL}` (commit phép thử của phần ba, thêm vào tệp có sẵn `{FILES_ITEM[0]}`; cha là `{PREVFULL}` ghi sổ của lượt {RUN - 1}; {FPKEEP}; \"")
blk(382, 387, "FIELD10 = (f\"Tiến độ lượt {RUN}", "phép thử đứng trong tệp của module đầu", r'''    FIELD10 = (f"Tiến độ lượt {RUN} ({AT} ngày {WDAY}, phần ba ở `{CODE}`): thân phản hồi lỗi của route tạo của bốn module có phép thử — một thân chung cho hai tenant, không traceback, không giá trị gắn, không dòng mới, không dòng nào còn lại "
               f"(đỏ với đột biến trong bộ nhớ, đạt trên SQLite và PostgreSQL lab); {KILLED} trên {TOTALM} đột biến bị bắt bằng `q133_mutate.py`, {GREEN} phép đối chứng xanh; "
               f"{words(len(MATRIX_ROWS))} dòng ma trận «{REQUIREMENT}» kèm lượt và commit; ruff đạt. "
               f"Chưa làm: phần bốn (văn bản mang lệnh hoặc thẻ HTML), phần năm (quét dòng 3, chờ G-9).")
    FIELD11_REC = (f"Lượt {RUN}: {KILLED} trên {TOTALM} đột biến bị bắt (ba đột biến đổi trong bộ nhớ bằng plugin pytest `r133mut.py`: app trả văn bản ngoại lệ, app trả traceback, app trả câu SQL kèm giá trị gắn — đột biến thứ ba chỉ bắt được các biến thể lỗi cơ sở dữ liệu), {GREEN} đối chứng xanh; "
                   f"SQLite {SV_P} đạt {SV_S} bỏ qua, lab {LV_P} đạt; sàn mới {FLOOR[0]} ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua); {words(len(MATRIX_ROWS))} dòng ma trận; phép thử đứng trong tệp vệ sinh thân lỗi như trường 6 của phiếu định, dòng ma trận xếp sau dòng cuối của bảng «Dòng thêm bởi AD-05»; không fingerprint mới, không migrate.")''')
blk(389, 395, 'c.brief(HEADING, "5. Current baseline commit",', "phần hai dời sang lượt {NEXT}.\")", r'''    c.brief(HEADING, "5. Current baseline commit",
            f"Cập nhật ở lượt {RUN} ({AT} ngày {WDAY}): `main` giữ `{PREVFULL}` ghi sổ của lượt {RUN - 1} (không commit hạng mục ở lượt này: phép thử của phần ba chưa sẵn sàng khi lấy khóa; "
            f"{FPKEEP}); sàn giữ {OLDFLOOR[0]} thu thập ({OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua, {OLDFLOOR[3]} subtest) trên cây `{OLDHEAD7}`.")
    FIELD10 = (f"Tiến độ lượt {RUN} ({AT} ngày {WDAY}): phần ba CHƯA LÀM — tệp phép thử chưa sẵn sàng khi lấy khóa, không commit hạng mục, không chạy test (cây mã bằng cây của sàn `{OLDHEAD7}`). "
               f"Chưa làm: phần ba (thân phản hồi lỗi), phần bốn (văn bản mang lệnh hoặc thẻ HTML), phần năm (quét dòng 3, chờ G-9).")
    FIELD11_REC = (f"Lượt {RUN}: phép thử của phần ba chưa sẵn sàng khi lấy khóa; không commit hạng mục, không đo, bộ mặc định không chạy lại (cây mã bằng cây của sàn); "
                   f"phần ba dời sang lượt {NEXT}.")''')
blk(406, 411, "HAND15 = (f\"Lượt {RUN} viết phần hai", "ruff, bộ mặc định khi số phép thử đổi.\")", r'''    HAND15 = (f"Lượt {RUN} viết phần ba: phép thử ở `{CODE}` ({KILLED} trên {TOTALM} đột biến bị bắt, {GREEN} đối chứng xanh; {words(len(MATRIX_ROWS))} dòng ma trận; sàn mới {FLOOR[0]}); "
              f"phép thử đứng trong tệp vệ sinh thân lỗi như trường 6 của phiếu định, dòng ma trận xếp sau dòng cuối của bảng «Dòng thêm bởi AD-05». "
              f"Lượt {NEXT} viết phần bốn (văn bản mang lệnh hoặc thẻ HTML; T-06, mức thấp) theo trường 6, 8, 10 và 11 của phiếu; phần năm chờ G-9.")
else:
    HAND15 = (f"Lượt {RUN} không viết được phần ba: tệp phép thử chưa sẵn sàng khi lấy khóa, không commit hạng mục, phần ba DỜI SANG LƯỢT {NEXT}. "
              f"Lượt {NEXT} viết phần ba (thân phản hồi lỗi của route bốn module; T-06, mức thấp) theo trường 6, 8, 10 và 11 của phiếu: phép thử cháy trước, đạt trên SQLite và PostgreSQL lab, dòng ma trận, ruff, bộ mặc định khi số phép thử đổi.")''')
blk(421, 424, "P1 = re.search(", 'TAIL7 = "; còn phần hai, phần ba, phần bốn', r'''P1 = re.search(r"; phần một có phép thử ở `([0-9a-f]{7})` \(lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4})", prow)
assert P1, "the row of AD-61 does not name the commit of the part-one tests"
P1CODE, P1AT, P1DAY = c.fact(part1_head=P1.group(1), part1_at=P1.group(2), part1_day=P1.group(3))["part1_head"], P1.group(2), P1.group(3)
P2 = re.search(r"; phần hai có phép thử ở `([0-9a-f]{7})` \(lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4})", prow)
assert P2 and P2.group(1) == OLDHEAD7, P2 and P2.groups()
P2CODE, P2AT, P2DAY = c.fact(part2_head=P2.group(1), part2_at=P2.group(2), part2_day=P2.group(3))["part2_head"], P2.group(2), P2.group(3)
TAIL7 = "; còn phần ba, phần bốn và phần năm (chờ G-9) | IN_PROGRESS |"''')
blk(428, 432, "TAIL7NEW = (f\"; phần hai có phép thử ở", 'còn phần hai, phần ba, phần bốn và phần năm (chờ G-9) | IN_PROGRESS |"', r'''    TAIL7NEW = (f"; phần ba có phép thử ở `{CODE}` (lượt {AT} ngày {WDAY}: thân phản hồi lỗi của route tạo của bốn module — một thân chung cho hai tenant, không traceback, không giá trị gắn, không dòng mới, không dòng nào còn lại; "
                f"SQLite {SV_P} đạt {SV_S} bỏ qua, PostgreSQL lab {LV_P} đạt, ruff đạt; {KILLED} trên {TOTALM} đột biến bị bắt, {GREEN} đối chứng xanh; {words(len(MATRIX_ROWS))} dòng ma trận; sàn mới {FLOOR[0]}); "
                f"còn phần bốn và phần năm (chờ G-9) | IN_PROGRESS |")
else:
    TAIL7NEW = f"; phần ba chưa có phép thử ở lượt {RUN} (tệp phép thử chưa sẵn sàng khi lấy khóa), dời sang lượt {NEXT}; còn phần ba, phần bốn và phần năm (chờ G-9) | IN_PROGRESS |"''')
blk(435, 438, "T06OLD = ", "dòng ma trận «{REQUIREMENT}»)\")", r'''    T06OLD = f"; sự kiện audit của một tenant không lộ sang tenant khác có phép thử từ lượt {P2AT} ngày {P2DAY} (route liệt kê và SELECT thô với chính sách dòng `audit_read`; hai dòng ma trận «8 (T-06, phần hai)»)"
    assert c.rows[c._line("| T-06 ·")].count(T06OLD) == 1
    print("old span of the T-06 row in section 7: " + T06OLD)
    c.swap("| T-06 ·", T06OLD, T06OLD + f"; thân phản hồi lỗi của route bốn module có phép thử từ lượt {AT} ngày {DAY} (một thân chung cho hai tenant, không traceback, không giá trị gắn; {words(len(MATRIX_ROWS))} dòng ma trận «{REQUIREMENT}»)")''')
subline(450, "(phép thử của phần hai AD-61 trong", "(phép thử của phần ba AD-61 trong")
one(453, "đều do các phép thử mới của phần hai", "           f\"So với sàn trước đó ({OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua): thêm {G0} đạt và {G1} bỏ qua, đều do phép thử mới của phần ba; lý do ghi ở trường 11 của phiếu AD-61 ở mục 8; sàn mới {FLOOR[0]}, {FLOOR[1]}, {FLOOR[2]}, {FLOOR[3]}. \" + EARLIER)")
one(458, '== ("16:44", "18/12/2026", OLDHEAD7)', "        and (KHEAD.group(5), KHEAD.group(6), KHEAD.group(7)) == (HEADM.group(1), HEADM.group(2), OLDHEAD7), KHEAD.groups() if KHEAD else None  # «lần đạt sàn gần nhất» names the run the floor was last NEW: run 132 on 40b689d (not the last re-run)")
one(461, "sàn mới sau khi thêm các phép thử của phần hai AD-61", "           f\"sàn mới sau khi thêm phép thử của phần ba AD-61; lượt {KHEAD.group(5)} ngày {KHEAD.group(6)}, cây `{KHEAD.group(7)}`, {KHEAD.group(8)}; \")")
one(466, "the review and ra-32 clauses are ASSERTED and stay as run 132 wrote them", "# --- «Lịch»: the check stamp, the streak, the totals; the review and ra-32 clauses are ASSERTED and stay as run 131 wrote them ----------")
one(494, "stay as run 132 wrote them", 'assert lich.count(SCHED.group(0)) == 1 and lich.count(GAPSTALE.group(0)) == 1, "the review and ra-32 clauses of «Lịch» stay as run 131 wrote them"')
one(496, "the plan sentence moves to part three", "# --- «Việc kế»: the list of closing-script models gains r133.py; the plan sentence moves to part four ----------------------")
blk(501, 504, "REVCLAUSE = re.search(", "sàn mới khi số phép thử đổi; không có commit hạng mục thì các dòng sàn giữ nguyên), \"", r'''REVCLAUSE = re.search(r"Review quản trị lần thứ 16 viết ở đầu lượt 131 \(.*?lần thứ 17 mở ở đầu lượt 139 \(.*?lượt kế \(lần thứ năm\) ở đầu lượt 163 \(", vk)
assert REVCLAUSE, "the review clause of «Việc kế» moved"
MODEL132 = "`$W/tmp/r132.py` cho lượt chỉ có phép thử và đột biến của một phần của hạng mục, không review ở đầu lượt (hai bộ đếm «từ review» và «từ lần rà» mỗi cái cộng một; sàn mới khi số phép thử đổi; không có commit hạng mục thì các dòng sàn giữ nguyên), "
MODEL133 = "`$W/tmp/r133.py` cho lượt chỉ có phép thử và đột biến của một phần của hạng mục, không review ở đầu lượt (một phép thử tham số hóa theo bốn module và hai loại lỗi trong tệp vệ sinh thân lỗi, đột biến đổi trong bộ nhớ; sàn mới khi số phép thử đổi; không có commit hạng mục thì các dòng sàn giữ nguyên), "''')
blk(505, 509, "for prefix in (VK, CP):", "c.swap(prefix, MODEL132, MODEL133 + MODEL132)", r'''for prefix in (VK, CP):
    row = c.rows[c._line(prefix)]
    assert row.count(MODEL132) == 1, (prefix, row.count(MODEL132))
    print(f"old span of the model list in {prefix}: " + MODEL132[:120] + "…")
    c.swap(prefix, MODEL132, MODEL133 + MODEL132)''')
blk(510, 519, "VK_PLAN = re.search(", "c.swap(VK, VK_PLAN.group(0), PLANNEW)", r'''VK_PLAN = re.search(r"Việc kế: lượt 133 viết phần ba của `AD-61` \(.*?chờ chủ dự án, không tự quyết;", vk)
assert VK_PLAN, "the plan sentence of «Việc kế» moved"
P1VK = re.search(r"phần một có phép thử ở `([0-9a-f]{7})` từ lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4})", VK_PLAN.group(0))
assert P1VK and (P1VK.group(1), P1VK.group(2), P1VK.group(3)) == (P1CODE, P1AT, P1DAY), P1VK and P1VK.groups()
P2VK = re.search(r"phần hai có phép thử ở `([0-9a-f]{7})` từ lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4})", VK_PLAN.group(0))
assert P2VK and (P2VK.group(1), P2VK.group(2), P2VK.group(3)) == (P2CODE, P2AT, P2DAY), P2VK and P2VK.groups()
assert VK_PLAN.group(0).count(FIELDS_OLD) == 1 and vk.count(FIELDS_OLD) == 1, "the plan sentence of «Việc kế» does not carry the old list of the sheet fields: finding (a) of the reader is gone"
print("old span of the «Việc kế» plan: " + VK_PLAN.group(0)[:170])
PLANNEW = (f"Việc kế: lượt {NEXT} viết phần bốn của `{ITEM}` (văn bản mang lệnh hoặc thẻ HTML; T-06, mức thấp) theo {FIELDS_NEW} ở mục 8 "
           f"(phần một có phép thử ở `{P1CODE}` từ lượt {P1AT} ngày {P1DAY}, phần hai có phép thử ở `{P2CODE}` từ lượt {P2AT} ngày {P2DAY}, phần ba có phép thử ở `{CODE}` từ lượt {AT} ngày {WDAY}); phần nào phụ thuộc đề xuất G-9 hoặc G-10 thì ghi rõ là chờ chủ dự án, không tự quyết;" if HAS_ITEM else
           f"Việc kế: lượt {NEXT} viết phần ba của `{ITEM}` (thân phản hồi lỗi của route bốn module; T-06, mức thấp) theo {FIELDS_NEW} ở mục 8 "
           f"(phần một có phép thử ở `{P1CODE}` từ lượt {P1AT} ngày {P1DAY}, phần hai có phép thử ở `{P2CODE}` từ lượt {P2AT} ngày {P2DAY}; phần ba chưa sẵn sàng ở lượt {RUN}, không commit hạng mục); phần nào phụ thuộc đề xuất G-9 hoặc G-10 thì ghi rõ là chờ chủ dự án, không tự quyết;")
c.swap(VK, VK_PLAN.group(0), PLANNEW)''')
blk(521, 545, "# --- three stale sentences the read of this run found", '«Việc kế» does not end with its new sentence"', r'''# --- the stale wording the read of this run found (finding (a) of the reader): three plan sentences name the old list of the sheet fields
# while sheet field 15 names the full one (field 8 sends parts two to four to the points of field 6). The plan sentence of «Việc kế» was
# rewritten above; the priority sentence and the «Bắt đầu bằng» sentence of the checkpoint are rewritten below, each with the full list. The
# two risk rows of section 11 and the last sentence of «Việc kế» (the repairs of run 132) are ASSERTED unchanged. -----
assert "theo trường 6, 8, 10 và 11 của phiếu" in next(PREV_LED[i] for i in range(pstart, pend) if PREV_LED[i].startswith("| 15. ")), "the old list does not differ from sheet field 15: nothing to repair"
RISK59, RISKPG = "| SAA-05 ở sandbox (AD-08, lượt 10:32):", "| Docker Desktop bị «Reset to factory defaults»"
for prefix in (RISK59, RISKPG):
    assert c.rows[c._line(prefix)] == next(r for r in PREV_LED if r.startswith(prefix)), "a risk row that run 132 repaired changed"
assert c.rows[c._line(VK)].rstrip().endswith("hết đứng từ khi hạng mục bắt đầu làm). |"), "the last sentence of «Việc kế» (the repair of run 132) moved"
VKNEW = c.rows[c._line(VK)]
assert VKNEW.count(FIELDS_NEW) == 1 and FIELDS_OLD not in VKNEW, "the plan sentence of «Việc kế» must carry the full list of the sheet fields"''')
blk(558, 561, "SEG133 = (f\"; Lượt {RUN} ({AT}): phần hai của AD-61", "c.tail(KE, LASTSEG, LASTSEG + SEG133)", r'''SEG133 = (f"; Lượt {RUN} ({AT}): phần ba của AD-61 có phép thử ở `{CODE}` ({words(len(MATRIX_ROWS))} dòng ma trận «{REQUIREMENT}»; SQLite {SV_P} đạt {SV_S} bỏ qua, lab {LV_P} đạt; {KILLED} trên {TOTALM} đột biến bị bắt, {GREEN} đối chứng xanh; sàn mới {FLOOR[0]})" if HAS_ITEM else
          f"; Lượt {RUN} ({AT}): phép thử của phần ba chưa sẵn sàng, không commit hạng mục (phần ba dời sang lượt {NEXT})")
print("old tail of «Kế tiếp»: " + LASTSEG)
c.tail(KE, LASTSEG, LASTSEG + SEG133)''')
one(569, "BEGINOLD = ", 'BEGINOLD = "Bắt đầu bằng: phiếu `AD-61` ở mục 8 (trường 8, 10 và 11 của phần ba), `$W/tmp/r132.py` (lượt chỉ có phép thử và đột biến của một phần của hạng mục, không review ở đầu lượt), "')
one(570, "FILESLIST = ", 'FILESLIST = "`docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`, năm tệp phép thử `tests/test_error_response_hygiene.py`, `tests/test_support_desk.py`, `tests/test_commercial.py`, `tests/test_billing.py`, `tests/test_influence.py`. Việc dang:"')
blk(577, 585, "PRIO_NEW = (f\"Việc ưu tiên: lượt {NEXT} viết phần ba", "`$W/tmp/r132.py` (lượt có review 8 kèm lần rà 32 ở đầu lượt kèm phần một của hạng mục), \")", r'''PRIO_NEW = (f"Việc ưu tiên: lượt {NEXT} viết phần bốn của `{ITEM}` (văn bản mang lệnh hoặc thẻ HTML; phần một có phép thử ở `{P1CODE}` từ lượt {P1AT} ngày {P1DAY}, phần hai có phép thử ở `{P2CODE}` từ lượt {P2AT} ngày {P2DAY}, phần ba có phép thử ở `{CODE}` từ lượt {AT} ngày {WDAY}: "
            f"thân phản hồi lỗi của route bốn module, {KILLED} trên {TOTALM} đột biến bị bắt, {GREEN} đối chứng xanh, {words(len(MATRIX_ROWS))} dòng ma trận, sàn mới {FLOOR[0]}; "
            f"phần bốn theo {FIELDS_NEW}; phần năm chờ G-9), các phần phụ thuộc G-9, G-10 ghi rõ chờ chủ dự án;" if HAS_ITEM else
            f"Việc ưu tiên: lượt {NEXT} viết phần ba của `{ITEM}` (chưa sẵn sàng ở lượt {RUN}: tệp phép thử lấy từ commit chuẩn của bản sao mã theo tệp đóng băng khi có; "
            f"phần một có phép thử ở `{P1CODE}` từ lượt {P1AT} ngày {P1DAY}, phần hai có phép thử ở `{P2CODE}` từ lượt {P2AT} ngày {P2DAY}), theo {FIELDS_NEW}: phép thử cháy trước (đỏ với đột biến đổi trong bộ nhớ), đạt trên SQLite và PostgreSQL lab, "
            f"dòng ma trận mới kèm lượt và commit, ruff, bộ mặc định chỉ khi số phép thử đổi; phần phụ thuộc G-9, G-10 ghi rõ chờ chủ dự án;")
BEGINNEW = (FILLED["checkpoint_notes"] + " Bắt đầu bằng: phiếu `AD-61` ở mục 8 (trường 6, 8, 10 và 11 của phần " + ("bốn" if HAS_ITEM else "ba") + "), "
            f"`$W/tmp/r133.py` (lượt chỉ có phép thử và đột biến của một phần của hạng mục, không review ở đầu lượt" + ("" if HAS_ITEM else " — không có commit hạng mục") + "), "
            "`$W/tmp/r132.py` (như vậy, phần ba), `$W/tmp/r131.py` (lượt có review 8 kèm lần rà 32 ở đầu lượt kèm phần một của hạng mục), ")''')
blk(595, 601, "if HAS_ITEM:  # the test files to read first gain the file part three extends", "quyết định thiết kế ở lưu trữ phần B.\")", r'''assert cp.count(FILESLIST) == 1, "the list of the test files to read first moved (it already names the hygiene file: nothing to swap)"
if HAS_ITEM:  # the sentence about the parts gains part three
    NCM2OLD = f"phép thử của phần một có từ lượt {P1AT} ngày {P1DAY} và phép thử của phần hai có từ lượt {P2AT} ngày {P2DAY}; quyết định thiết kế ở lưu trữ phần B."
    assert cp.count(NCM2OLD) == 1, "the sentence about the parts of the tests moved"
    print("old span of the checkpoint (parts): " + NCM2OLD)
    c.swap(CP, NCM2OLD, f"phép thử của phần một có từ lượt {P1AT} ngày {P1DAY}, của phần hai có từ lượt {P2AT} ngày {P2DAY} và của phần ba có từ lượt {AT} ngày {WDAY}; quyết định thiết kế ở lưu trữ phần B.")''')
one(604, "CPNEW.count(MODEL133) == 1", 'assert f"automation_check.py` ở đầu lượt {NEXT}" in CPNEW and CPNEW.count(MODEL133) == 1 and CPNEW.count(FIELDS_NEW) == 2 and FIELDS_OLD not in CPNEW')
blk(612, 618, "HDOLD = f\"Review quản trị lần thứ 16", "Việc kế: lượt {NEXT} viết phần hai của `{ITEM}` (sự kiện audit giữa hai tenant) theo phiếu.\")", r'''HDOLD = (f"Phần một có phép thử ở `{P1CODE}` từ lượt {P1AT} ngày {P1DAY}; phần hai có phép thử ở `{P2CODE}` từ lượt {P2AT} ngày {P2DAY}. "
         f"Việc kế: lượt {RUN} viết phần ba của `{ITEM}` (thân phản hồi lỗi của route bốn module) theo phiếu.")
assert hd.count(HDOLD) == 1, "the plan sentence of «Hạng mục đang làm» moved"
print("old span of «Hạng mục đang làm»: " + HDOLD)
HDNEW = (f"Phần một có phép thử ở `{P1CODE}` từ lượt {P1AT} ngày {P1DAY}; phần hai có phép thử ở `{P2CODE}` từ lượt {P2AT} ngày {P2DAY}; phần ba có phép thử ở `{CODE}` từ lượt {AT} ngày {WDAY}. "
         f"Việc kế: lượt {NEXT} viết phần bốn của `{ITEM}` (văn bản mang lệnh hoặc thẻ HTML) theo phiếu." if HAS_ITEM else
         f"Phần một có phép thử ở `{P1CODE}` từ lượt {P1AT} ngày {P1DAY}; phần hai có phép thử ở `{P2CODE}` từ lượt {P2AT} ngày {P2DAY}; phần ba chưa sẵn sàng ở lượt {RUN}, dời sang lượt {NEXT}. "
         f"Việc kế: lượt {NEXT} viết phần ba của `{ITEM}` (thân phản hồi lỗi của route bốn module) theo phiếu.")''')
one(633, "M132 = OLDLP[", 'M132 = OLDLP[OLDLP.index("Mới báo ở lượt này, chưa sửa: ") + len("Mới báo ở lượt này, chưa sửa: "):OLDLP.index("Chỉ báo, chưa sửa")].strip()')
one(634, 'assert M132.startswith("hai quy ước đếm khác nhau', 'assert M132.startswith("ở một khối review của mục 9, hiệu của hai tổng phút giữ khóa") and M132.endswith("phạm vi AD-61 của lượt này)."), M132[:90]  # the one new report of run 132')
one(636, "SEG.replace(\"Bản đọc vẫn báo, chưa sửa: \", f\"Bản đọc vẫn báo, chưa sửa: {M132[:-1]}; \", 1)", 'SEG = SEG.replace("Bản đọc vẫn báo, chưa sửa: ", f"Bản đọc vẫn báo, chưa sửa: {M132[:-1]}; ", 1)  # carried into the standing list: the story before «Chỉ báo» is rewritten every run')
blk(659, 669, "STORY = (f\"Lượt định kỳ {LOCKDAY}", '+ FILLED["story_tail"].rstrip() + " ")', r'''STORY = (f"Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Không có review ở đầu lượt này: review quản trị lần thứ 16 và lần rà 32 lần thứ tư đã viết ở đầu lượt {REVIEW_RUN}, "
         f"lần thứ 17 và lần rà 32 lần thứ năm mở ở đầu lượt {NEXT_REVIEW_RUN} và {NEXT_R32}. "
         + (f"Phần ba của `AD-61` có phép thử ở `{CODE}`: thân phản hồi lỗi của route tạo của bốn module — một thân chung cho hai tenant, không traceback, không giá trị gắn, không dòng mới, không dòng nào còn lại ({VARIANTS} biến thể: bốn module × hai loại lỗi × hai tenant; đỏ với đột biến đổi trong bộ nhớ, SQLite {SV_P} đạt {SV_S} bỏ qua, PostgreSQL lab {LV_P} đạt, ruff đạt); "
            f"{KILLED} trên {TOTALM} đột biến bị bắt bằng `q133_mutate.py` (plugin pytest `r133mut.py`, không bản sao nháp nào của lab: app trả văn bản ngoại lệ — {REDS['echo'][0]} của {VARIANTS} biến thể đỏ ở nhánh SQLite; app trả traceback — {REDS['trace'][0]} của {VARIANTS}; app trả câu SQL kèm giá trị gắn — {REDS['params'][0]} của {VARIANTS}, chỉ các biến thể lỗi cơ sở dữ liệu), {GREEN} phép đối chứng xanh; {words(len(MATRIX_ROWS))} dòng ma trận «{REQUIREMENT}» kèm lượt và commit, xếp sau dòng cuối của bảng «Dòng thêm bởi AD-05»; "
            f"bộ mặc định trên cây sạch `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest), sàn mới — phép thử mới của phần ba thêm {DELTA} phép thử; "
            f"không fingerprint mới (phép thử nằm ngoài phạm vi), không migrate. Phép thử, phép đo đột biến và công cụ chốt do phiên chính viết và chứng minh trên bản sao nháp trước khi lấy khóa (không có tác tử phép thử hay tác tử công cụ chốt nào trong lượt này). " if HAS_ITEM else
            f"Phép thử của phần ba của `AD-61` chưa sẵn sàng khi lấy khóa: không commit hạng mục, không chạy test (cây mã bằng cây của sàn `{OLDHEAD7}`), phần ba dời sang lượt {NEXT}; không fingerprint mới, không migrate. ")
         + f"{READ_TEXT}. "
         + FILLED["story_tail"].rstrip() + " ")''')
one(690, '"classes": {"policy_open": NOPEN', '                                 "classes": {"echo": NECHO, "trace": NTRACE, "params": NPARAMS}, "red_sqlite": {k: v[0] for k, v in REDS.items()}, "red_lab": {k: v[1] for k, v in REDS.items()}, "log": MUTLOG},')
one(694, '"repairs": {"count": 3', '         "repairs": {"count": 1, "what": "the list of the sheet fields in three plan sentences (the plan of «Việc kế», the priority and the «Bắt đầu bằng» sentence of the checkpoint)", "fields_old": FIELDS_OLD, "fields_new": FIELDS_NEW, "carried_new_report": M132},')

# ---- apply from the bottom up; every edit checks the old lines it replaces
for first, last, exp_first, exp_last, new in sorted(E, key=lambda e: -e[0]):
    assert exp_first in L[first - 1], ("first line differs", first, exp_first[:50], L[first - 1][:110])
    assert exp_last in L[last - 1], ("last line differs", last, exp_last[:50], L[last - 1][:110])
    L[first - 1:last] = new.split("\n")
new_text = "\n".join(L)
compile(new_text, "r133.py", "exec")
for gone in ("cef150e", "45abeb3\"", "NPOL", "NOPEN", "M131", "MODEL131", "SEG132", "VKNEW4", "RISKNEW5", "RISKNEW6", "policy_open", "test_support_desk.py", "part two", "phần hai\""):
    assert gone not in new_text, f"an anchor of run 132 is left: {gone}"
P.write_text(new_text, encoding="utf-8", newline="\n")
print(f"r133.py re-anchored for part three: {len(E)} edits, {len(new_text.split(chr(10)))} lines; compiled")
