# r121m_patch5.py — run 121, main session, patch 5 of the records tools (applied once, marker file), after reading every
# changed passage of the preview of rehearsal 5. Found by reading, not by `problems 0`:
#   r121.py — (1) a Python expression that was never evaluated leaked into the measurement row («cây e10d011'+tests' if …»);
#                the row now follows the wording of the run-118 rows.
#            (2) the SQLite arm of the driver says why its four mutants are not killed (two live only on PostgreSQL, two are
#                killed only by lab-only tests), counted from the log.
#            (3) the row «Hạng mục đang làm»: the old sentence of run 120 keeps its own words («mục tiêu SQLite» stays as the
#                reader reported it: report-only, named in the read note with its count); the new piece no longer nests
#                parentheses inside a parenthetical.
#            (4) the checkpoint: the sentence «Bắt đầu bằng» glued the files of part three (not written yet) behind the tree
#                of the tests commit; the priority sentence kept «(`004_payments.sql`)» behind «trang phần ba».
#            (5) hashes inside parentheses carry backticks as in the earlier rows («Kế tiếp», the journal row).
#            (6) the lesson: no hand-typed duration or count (the rehearsal count comes from the folder).
#   r121-journey.txt  — backticks around the item hash, as in the journey row of part one.
#   r121_evidence.py  — the fallback count of proven seeds read «0 of 44 checks RED» as red.
# Every anchor must occur the stated number of times; nothing else changes.
import pathlib, sys

T = pathlib.Path(__file__).resolve().parent
MARK = T / "r121m-patch5.done"
if MARK.exists():
    print("marker present: nothing done")
    sys.exit(0)


def patch(name, pairs):
    path = T / name
    text = path.read_bytes().decode("utf-8")
    for old, new, n in pairs:
        got = text.count(old)
        assert got == n, (name, got, n, old[:80])
        text = text.replace(old, new)
    path.write_bytes(text.encode("utf-8"))
    print("patched", name, len(pairs))


patch("r121.py", [
    # (1) the measurement row
    ("c.measure(f\"| Mục tiêu AD-59 phần hai (bốn tệp phép thử của phần hai, cây {PREV[:7]}'+tests' if ITEMCOMMIT else ''{' chưa commit, được commit ở' if ITEMCOMMIT else ' sạch, không commit hạng mục, ghi sổ của lượt trước ở'} `{CODE if ITEMCOMMIT else PREV[:7]}`), lượt {AT} ngày {WDAY} | \"\n",
     "c.measure(\"| Mục tiêu AD-59 phần hai (bốn tệp phép thử của phần hai), SQLite rồi PostgreSQL lab, \"\n"
     "          + (f\"cây chưa commit lúc chạy được commit ở `{CODE}`\" if ITEMCOMMIT else f\"cây sạch `{PREV[:7]}`, không commit hạng mục, ghi sổ của lượt trước ở `{PREV[:7]}`\")\n"
     "          + f\", lượt {AT} ngày {WDAY} | \"\n", 1),
    # (2) the SQLite arm of the driver
    ("SQLKILLED, SQLTOTAL = int(SQLRES.group(1)), int(SQLRES.group(2))\n",
     "SQLKILLED, SQLTOTAL = int(SQLRES.group(1)), int(SQLRES.group(2))\n"
     "SQLSURV = len(re.findall(r\"^mutation \\d+ .*: SURVIVED \\|\", SQLTXT, re.M))  # a mutant of a branch that exists only on PostgreSQL stays green on SQLite\n"
     "SQLSKIP = len(re.findall(r\"^mutation \\d+ .*: SKIPPED \\|\", SQLTXT, re.M))  # its killing test is lab-only and skips on SQLite\n"
     "assert SQLKILLED + SQLSURV + SQLSKIP == SQLTOTAL, (SQLKILLED, SQLSURV, SQLSKIP, SQLTOTAL)\n", 1),
    ("SQLVERDICT = (f\"{SQLKILLED} trên {SQLTOTAL} bị bắt, exit {SQLEXIT}\" if SQLEXIT is not None else f\"{SQLKILLED} trên {SQLTOTAL} bị bắt (log không có dòng exit)\")\n"
     "c.fact(sql_arm_log=SQLNAME, sql_arm_path=f\"$W/tmp/r121-w0/logs/{SQLNAME}\", sql_arm_killed=SQLKILLED, sql_arm_total=SQLTOTAL, sql_arm_exit=SQLEXIT, sql_arm_verdict=SQLVERDICT)\n",
     "SQLWHY = (f\"{SQLSURV} sống vì nhánh chỉ có ở PostgreSQL, {SQLSKIP} bỏ qua vì phép thử bắt chỉ chạy trên lab\" if (SQLSURV or SQLSKIP)\n"
     "          else \"cả nhánh chỉ PostgreSQL cũng với tới được\")\n"
     "SQLVERDICT = (f\"{SQLKILLED} trên {SQLTOTAL} bị bắt ({SQLWHY}), exit {SQLEXIT}\" if SQLEXIT is not None else f\"{SQLKILLED} trên {SQLTOTAL} bị bắt ({SQLWHY}; log không có dòng exit)\")\n"
     "c.fact(sql_arm_log=SQLNAME, sql_arm_path=f\"$W/tmp/r121-w0/logs/{SQLNAME}\", sql_arm_killed=SQLKILLED, sql_arm_total=SQLTOTAL, sql_arm_survived=SQLSURV,\n"
     "       sql_arm_skipped=SQLSKIP, sql_arm_exit=SQLEXIT, sql_arm_verdict=SQLVERDICT)\n", 1),
    # (3) the row «Hạng mục đang làm» and the read note
    ("READNOTE = (\"Một lỗi đếm được đã sửa sau khi đọc trọn sổ ở lượt này: \" + \"; \".join(FIXES) + \". \"\n",
     "NTARGET = c.fact(sqlite_wording=c.rows[c._line(\"| Hạng mục đang làm |\")].count(\"mục tiêu SQLite\"))[\"sqlite_wording\"]\n"
     "assert NTARGET == 1, NTARGET  # the wording the reader reported; it stays as it is (report-only)\n"
     "READNOTE = (\"Một lỗi đếm được đã sửa sau khi đọc trọn sổ ở lượt này: \" + \"; \".join(FIXES) + \". \"\n", 1),
    ("            f\"trường 6 của phiếu AD-59 chưa có câu trang cho phần hai; dòng thứ hai của bảng blocker ở mục 11 có {NBLK} ô cho năm cột. \")\n",
     "            f\"trường 6 của phiếu AD-59 chưa có câu trang cho phần hai; dòng thứ hai của bảng blocker ở mục 11 có {NBLK} ô cho năm cột; \"\n"
     "            f\"cụm «mục tiêu SQLite» ở dòng «Hạng mục đang làm» ({NTARGET} chỗ, câu chữ). \")\n", 1),
    ("       f\"ba hành trình Chromium đạt; phép thử nhắm tới SQLite 20 đạt 21 bỏ qua, PostgreSQL lab 41 đạt; ruff đạt; không fingerprint mới — fingerprint runtime giữ `{FP}`), phép thử và đột biến của phần hai {PIECE} từ lượt {AT} ngày {WDAY} \"\n"
     "       f\"({KILLED} trong {TOTALM} đột biến nhánh `except` và nhánh từ chối của các hàm của phần hai ({', '.join(FUNCS_OF)}) bị bắt trên lab bằng `q121_mutate.py` đổi trong bộ nhớ, {GREEN} phép đối chứng không đổi gì thì xanh; \"\n",
     "       f\"ba hành trình Chromium đạt; mục tiêu SQLite 20 đạt 21 bỏ qua, PostgreSQL lab 41 đạt; ruff đạt; không fingerprint mới — fingerprint runtime giữ `{FP}`), phép thử và đột biến của phần hai {PIECE} từ lượt {AT} ngày {WDAY} \"\n"
     "       f\"({KILLED} trong {TOTALM} đột biến nhánh `except` và nhánh từ chối của các hàm của phần hai — {', '.join(FUNCS_OF)} — bị bắt trên lab bằng `q121_mutate.py` đổi trong bộ nhớ, {GREEN} phép đối chứng không đổi gì thì xanh; \"\n", 1),
    # (4) the checkpoint
    ("for old, new in (\n        (re.match(r\"^\\*\\*Checkpoint cho lượt kế",
     "for old, new in (\n        (\"rồi phần ba (`004_payments.sql`); bảng điều khiển\", \"rồi phần ba; bảng điều khiển\"),  # the migration is named in the new priority sentence\n"
     "        (re.match(r\"^\\*\\*Checkpoint cho lượt kế", 1),
    ("`0bef152` (trang), {PIECE}: \"\n                         \"`migrations/billing/004_payments.sql`, `tests/test_billing_payments.py`, \"\n",
     "`0bef152` (trang), {PIECE}; phần ba chưa viết mã, khi viết sẽ thêm \"\n                         \"`migrations/billing/004_payments.sql`, `tests/test_billing_payments.py`, với các mẫu \"\n", 1),
    # (5) backticks around hashes inside parentheses
    ("c.tail(KE, LASTSEG, LASTSEG + f\"; Lượt {RUN} ({AT}): phép thử và đột biến của phần hai AD-59 ({TREE}): {KILLED} trong",
     "c.tail(KE, LASTSEG, LASTSEG + f\"; Lượt {RUN} ({AT}): phép thử và đột biến của phần hai AD-59 (`{TREE}`): {KILLED} trong", 1),
    ("    f\"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Phép thử và đột biến của phần hai AD-59 ({TREE}\"\n"
     "    + (f\"; {len(ITEMFILES)} tệp hạng mục sửa: {', '.join(ITEMFILES)} — thêm các phép thử của phần hai\" if ITEMCOMMIT else",
     "    f\"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Phép thử và đột biến của phần hai AD-59 (`{TREE}`\"\n"
     "    + (f\"; {len(ITEMFILES)} tệp hạng mục sửa: {', '.join('`' + f + '`' for f in ITEMFILES)} — thêm các phép thử của phần hai\" if ITEMCOMMIT else", 1),
    # (6) the lesson
    ("LESSON_TEXT = (\"Một phép thử chỉ chạy trên môi trường đích phải được chạy thật trên môi trường đó trước khi kết luận:",
     "REHLOGS = len(list((W / \"tmp\").glob(\"r121-rehearse-*.log\")))  # the rehearsals of the records agent, counted from the folder\n"
     "REHNOTE = f\"{c.fact(records_rehearsals=REHLOGS)['records_rehearsals']} lần liên tiếp \" if REHLOGS else \"\"\n"
     "LESSON_TEXT = (\"Một phép thử chỉ chạy trên môi trường đích phải được chạy thật trên môi trường đó trước khi kết luận:", 1),
    ("lần tập dượt nhánh lab trước khóa trên bản sao bắt hai lỗi đó trong một phút, và lần đo sau đó bắt đủ mọi đột biến. Một tác tử chốt sửa mỗi lần tập một khẳng định, mười bảy lần liên tiếp mà chưa tới hình dạng thứ hai:",
     "lần tập dượt nhánh lab trước khóa trên bản sao bắt hai lỗi đó ngay ở lần chạy đầu, và lần đo sau đó bắt đủ mọi đột biến. Một tác tử chốt sửa mỗi lần tập một vài khẳng định, \" + REHNOTE + \"mà chưa tới hình dạng thứ hai:", 1),
])
patch("r121-journey.txt", [
    ("phép thử đột biến ({ITEM})", "phép thử đột biến (`{ITEM}`)", 1),
])
patch("r121_evidence.py", [
    ('if " RED" in text(p).strip().splitlines()[-1]))', 'if re.search(r"seed \\d+: [1-9]\\d* of \\d+ checks RED", text(p).strip().splitlines()[-1]))', 1),
])
MARK.write_text("patch 5 applied: measurement row, SQLite-arm reason, HD row + read note, checkpoint sentences, backticks, lesson, journey file, seed count\n", encoding="utf-8")
print("patch 5 applied")
