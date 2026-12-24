"""Run 111: check the committed records of run 111 (a documentation run) against the logs, the facts file, Git and the document.
The three documents are read at <records commit> through git show, so the same check runs on a seeded clone.
Usage: r111_spotcheck.py <repo> <W> <records commit> <result file>
Prints one line per check and ends with RESULT: spotcheck-111: N ok, M failed"""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

repo, W, REC, OUT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
E = W / "evidence" / "AD-60"
F = json.loads((E / "closing-facts-111.json").read_text(encoding="utf-8"))
RUN, CODE, PREV, FLOOR_TREE, ITEM = F["run"], F["code"], F["head"]["backup"], F["floor_tree"], F["item"]
assert (RUN, CODE, PREV, FLOOR_TREE, ITEM) == (111, "2932153", "e3856c0", "4161326", "AD-60"), (RUN, CODE, PREV, FLOOR_TREE, ITEM)
DOC = "docs/INFLUENCE-OPERATIONS.md"
results = []


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f" | {str(detail)[:220]}" if not ok else ""))


def at(commit, path):
    return git("show", f"{commit}:{path}").replace("\r\n", "\n")


def row(text, prefix):
    return [line for line in text.split("\n") if line.startswith(prefix)]


def field(text, number):
    """The row of field <number> in the sheet of AD-60: the ledger holds two sheets, AD-60's is the later one."""
    hits = row(text, f"| {number}. ")
    assert len(hits) == 2, (number, len(hits))
    return hits[-1]


L, A, S = at(REC, "docs/AMC-AUTO-DEV-LEDGER.md"), at(REC, "docs/AMC-AUTO-DEV-ARCHIVE.md"), at(REC, "docs/AMC-AUTO-DEV-LESSONS.md")
LP, AP, SP = at(PREV, "docs/AMC-AUTO-DEV-LEDGER.md"), at(PREV, "docs/AMC-AUTO-DEV-ARCHIVE.md"), at(PREV, "docs/AMC-AUTO-DEV-LESSONS.md")
lrows = L.split("\n")

# --- commits and the code tree ------------------------------------------------------------------------------------------------------------------
subject = git("log", "-1", "--format=%s", REC).strip()
check("records commit subject starts 'AD-60 run 111 records'", subject.startswith("AD-60 run 111 records:"), subject[:60])
check("records commit changes exactly the three record documents", sorted(git("show", "--name-only", "--format=", REC).split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
since = git("rev-list", "--reverse", f"{PREV}..{REC}").split()
check("two commits since the records of run 110: the document, then the records", len(since) == 2 and since[0].startswith(CODE) and since[1].startswith(REC[:7]), [p[:7] for p in since])
check("item commit holds the module document only, subject 'AD-60 module document:'", git("show", "--name-only", "--format=", CODE).split() == [DOC] and git("log", "-1", "--format=%s", CODE).startswith("AD-60 module document:"))
numstat = {line.split("\t")[2]: (int(line.split("\t")[0]), int(line.split("\t")[1])) for line in git("show", "--numstat", "--format=", REC).strip().split("\n")}
check("numstat of the records commit: archive 2/0, lessons 1/0, ledger as many lines added as removed", numstat.get("docs/AMC-AUTO-DEV-ARCHIVE.md") == (2, 0) and numstat.get("docs/AMC-AUTO-DEV-LESSONS.md") == (1, 0) and numstat.get("docs/AMC-AUTO-DEV-LEDGER.md") == (16, 16), numstat)  # 16 rows of the sheet of AD-60, as the write log says
changed_since_floor = git("diff", "--name-only", FLOOR_TREE, CODE).split()
check("the code tree equals the tree of the floor: only documents changed since 4161326", bool(changed_since_floor) and all(f.startswith("docs/") for f in changed_since_floor) and DOC in changed_since_floor, changed_since_floor)

# --- the document at the item commit --------------------------------------------------------------------------------------------------------------
D = at(CODE, DOC)
NEW = ["Bảy migration của `migrations/influence/`", "`007_withdrawal.sql` (mức 7, không bảng mới: ba cột `withdraw_reason`, `withdrawn_at`, `withdrawn_by` của `influence_outcomes`", "đúng bằng `[1, 2, 3, 4, 5, 6, 7]`",
       "Fingerprint runtime hiện là `eb3b1a83c3c1`", "Pha thực thi (30 route,", "`PUT /{brief_id}/outcomes/{outcome_id}/receipt`; `PUT /{brief_id}/outcomes/{outcome_id}/withdraw`",
       "| `editor`, `admin`, `owner` | Rút lại một kết quả đo đang khai: `reason` đã cắt khoảng trống, 1 đến 240 ký tự, và `expected_version` | 200; 422", "`The outcome is already withdrawn; it takes no change`, `A reconciled outcome is not withdrawn; it keeps its receipt`",
       "`influence.outcome_reconciled`, `influence.outcome_withdrawn`", "phần bốn 5/5, phần năm 4/4, lối rút lại 8/8 bị bắt", "18/18, 26/26, 34/34, 42/42, 50/50 và 54/54 đạt", "15 cột của bảng kết quả đo đo lại ở lối rút lại, gồm hai cột mới",
       "test_startup_refuses_a_partial_influence_line_at_version_7", "test_a_declared_outcome_is_withdrawn_once_with_a_reason_counts_in_no_total_and_is_declared_again", "test_rival_writes_reach_the_refusal_of_the_withdrawal_and_the_database_keeps_its_rules",
       "`declared` → `withdrawn` (đặt `withdraw_reason`, `withdrawn_at`, `withdrawn_by`)", "trên cây `4161326` chạy 1238 collected, 761 passed, 477 skipped, 43 subtests", "nút «Rút lại» ở `4161326`.", "lối rút lại ở `aa8953a`;"]
GONE = ["(29 route", "Sáu migration của", "259476d9cfb0", "at_version_6", "chưa rút lại được", "migration mức 7) và nút «Rút lại» của trang; cập nhật dòng MKT-14"]
check(f"the document holds the {len(NEW)} new statements", all(D.count(s) == 1 for s in NEW), [s[:50] for s in NEW if D.count(s) != 1])
check(f"the {len(GONE)} outdated statements are gone", all(s not in D for s in GONE), [s for s in GONE if s in D])
check("document: 106 lines, the five section headings", len(D.split("\n")) - (1 if D.endswith("\n") else 0) == F["doc"]["lines"] == 106 and [h[3:] for h in D.split("\n") if h.startswith("## ")] == F["doc"]["headings"], len(D.split("\n")))
contract = at(CODE, "migrations/influence_contract.py")
check("code facts the document states: contract 1 to 7, 30 execution routes, migration 7 replaces two functions and adds three columns", "== [1, 2, 3, 4, 5, 6, 7]" in contract
      and len(re.findall(r"@router\.(?:get|post|put|delete)\(", at(CODE, "app/influence_execution.py"))) == F["counts"]["routes_execution"] == 30 and "007_withdrawal.sql" in at(CODE, "migrations/apply.py")
      and re.findall(r"CREATE (?:OR REPLACE )FUNCTION [\w.]*?(\w+)\(", at(CODE, "migrations/influence/007_withdrawal.sql")) == F["counts"]["replaced"] and at(CODE, "migrations/influence/007_withdrawal.sql").count(" ADD COLUMN ") == 3)

# --- logs and evidence ------------------------------------------------------------------------------------------------------------------------------
dc = (E / "doccheck-111.txt").read_text(encoding="utf-8").replace("\r\n", "\n")
check("document check before the commit: 247/247 names, 26 statement checks ok, 0 failed, no FAIL or MISSING line", "RESULT: names 247/247; statement checks 26 ok, 0 failed" in dc and "FAIL" not in dc and "MISSING" not in dc and F["doc"] == {"names_ok": 247, "names_total": 247, "statements_ok": 26, "statements_failed": 0, "lines": 106, "headings": F["doc"]["headings"], "code": CODE})
check("document check on the committed tree equals the check before the commit", (W / "logs" / "AD-60r-doccheck.out").read_text(encoding="utf-8").replace("\r\n", "\n") == dc)
shape = (W / "logs" / "AD-60r-docshape-doc.out").read_text(encoding="utf-8")
check("shape check of the committed document: 39 table rows, 0 unterminated", "HEAD {'rows': 39, 'unterminated': 0" in shape and "now {'rows': 39, 'unterminated': 0" in shape)
patch = (W / "tmp" / "r111-patch-write.out").read_text(encoding="utf-8")
check("the patch wrote once with 25 counted edits and every anchor hit once", patch.count("ok   ") == 25 and "edits 25 + 1" in patch and patch.count("written") == 1 and F["patch"] == {"patch_edits": 25, "diff_hunks": 17, "diff_spans": 39})
check("model calls: none before, none after", "model calls after: 0" in (W / "logs" / "AD-60r-model-before.txt").read_text(encoding="utf-8") and "model calls after: 0" in (W / "logs" / "AD-60r-model-after.txt").read_text(encoding="utf-8") and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0})
auto = (W / "logs" / "AD-60r-automation.log").read_text(encoding="utf-8", errors="replace")
check("automation check IDENTICAL at 11:01", "IDENTICAL" in auto and F["app"]["app"] == {"enabled": 1, "status": "active", "checked": "11:01"} and time.strftime("%H:%M", time.localtime((W / "logs" / "AD-60r-automation.log").stat().st_mtime)) == "11:01")
fp = (W / "tmp" / "r111-fpcheck.out").read_text(encoding="utf-8")
check("runtime lock check APPROVED with the fingerprint the document names", "RESULT: APPROVED" in fp and "fingerprint                : " + F["fingerprint"]["fingerprints"][0] in fp and F["fingerprint"]["fingerprint_count"] == 216)

# --- ledger ---------------------------------------------------------------------------------------------------------------------------------------------
labels = ["Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"]
values = [int(row(L, f"| {label} |")[0].split("|")[2]) for label in labels]
check("counters 111 / 109 / 2 / 27 / 4 / 12", values == [111, 109, 2, 27, 4, 12] == F["counters_after"] and [int(row(LP, f"| {label} |")[0].split("|")[2]) for label in labels] == F["counters_before"] == [110, 108, 2, 27, 3, 11], values)
items = [r for r in lrows if re.match(r"\| (?:AD|XD)-\d+[a-z]? \| ", r)]
done = sum(1 for r in items if r.rstrip().endswith("| DONE |"))
check("62 item rows, 24 DONE", len(items) == 62 and done == 24 == F["items"]["done"], (len(items), done))
item = row(L, "| AD-60 |")
check("item row names the document at 2932153 and what is left, IN_PROGRESS", len(item) == 1 and item[0].endswith(f"); tài liệu module `{DOC}` cho lối rút lại ở `{CODE}` (lượt {F['at']} ngày {F['day']}: 247/247 tên đối chiếu với mã bằng script, 26 khẳng định đạt); còn cập nhật dòng MKT-14 và đóng L3 | IN_PROGRESS |"), item[0][-200:] if item else None)
prev = row(L, "| Lượt trước |")
PREV_OK = (len(prev) == 1 and prev[0].startswith(f"| Lượt trước | Lượt định kỳ 2026-12-15, 11:01 đến {F['at']}: `AD-60` (IN_PROGRESS), không gọi mô hình. Tài liệu module `{DOC}` cập nhật cho lối rút lại ở `{CODE}` (106 dòng)")
           and "247/247 tên có trong mã, 26 khẳng định đạt, 0 lỗi; `doc_shape_check.py` đạt. Không đổi mã, không chạy test (cây mã bằng cây của sàn `4161326`)." in prev[0]
           and f"({F['lines']} dòng bọc), tác tử trả lời khi khóa mới {F['agent_age']} phút;" in prev[0] and prev[0].rstrip().endswith("lượt thứ hai mươi ba liên tiếp |"))
check("«Lượt trước»: the documentation run of 11:01 with its checks and the reader", PREV_OK, prev[0][:100] if prev else None)
lich = row(L, "| Lịch |")
fmt = "%Y-%m-%d %H:%M:%S"
gap = int((time.mktime(time.strptime(F["lock"][len("started="):].replace("T", " "), fmt)) - time.mktime(time.strptime("2026-12-15 " + F["prev_release"], fmt))) // 60)
check(f"«Lịch»: check at 11:01, active at runs 110 and 111, opened {gap} minutes after run 110 released", len(lich) == 1 and "(lần kiểm gần nhất 15/12/2026 lúc 11:01)" in lich[0] and f"`active` ở đầu lượt 110 và lượt 111 (lượt 111 mở lúc 11:01, {gap} phút sau khi lượt 110 nhả khóa lúc {F['prev_release']}), lượt thứ hai mươi ba liên tiếp" in lich[0] and "Một trăm mười một lượt định kỳ có khóa tính đến lượt này; trong đó một trăm chín lượt có tiến triển" in lich[0] and "lần thứ 14 mở ở đầu lượt 115 " in lich[0] and gap == F["gap"], (gap, F["gap"]))
check("floor row, «Kiểm thử» and «Lab» row unchanged (no suite ran)", row(L, "| Sàn test |") == row(LP, "| Sàn test |") and row(L, "| Kiểm thử |") == row(LP, "| Kiểm thử |") and row(L, "| Lab |") == row(LP, "| Lab |"))
hd, vk = row(L, "| Hạng mục đang làm |"), row(L, "| Việc kế |")
check("«Hạng mục đang làm»: the document recorded, run 112 takes the MKT-14 line", len(hd) == 1 and f"tài liệu module `{DOC}` cho lối rút lại ở `{CODE}` từ lượt {F['at']} ngày {F['day']}; còn cập nhật dòng MKT-14 và đóng ở mức L3 trong lab." in hd[0]
      and "Việc kế: lượt 112 lấy khóa bằng mã `AD-60` và cập nhật dòng MKT-14 ở hai tệp trạng thái;" in hd[0] and "lượt kế nữa: đóng AD-60 ở mức L3 trong lab, chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ" in hd[0])
check("«Việc kế»: run 112 takes the MKT-14 line, the document named, the closing model noted", len(vk) == 1 and "Việc kế: lượt 112 lấy khóa bằng mã `AD-60` và cập nhật dòng MKT-14 ở hai tệp trạng thái (tài liệu module ở `2932153`, đã nói lối rút lại;" in vk[0]
      and "sau đó đóng `AD-60` ở mức L3 trong lab (chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ), rồi AD-59" in vk[0] and "`$W/tmp/r111.py` cho lượt cập nhật tài liệu module của một phần đã viết mã (không chạy test: cây mã bằng cây của sàn), `$W/tmp/r110.py`" in vk[0])
kep = row(L, "| Kế tiếp |")
check("«Kế tiếp» ends with run 111", len(kep) == 1 and kep[0].rstrip().endswith(f"; Lượt 111 ({F['at']}): tài liệu module `{DOC}` cho lối rút lại (`{CODE}`; 247/247 tên đối chiếu với mã bằng script, 26 khẳng định đạt), không đổi mã, không chạy test |"), kep[0][-120:] if kep else None)
cp = [line for line in lrows if line.startswith("**Checkpoint cho lượt kế")]
CP_NEW = [f"**Checkpoint cho lượt kế (ghi lúc {F['at']} ngày {F['day']}).** ", f"Việc ưu tiên: lượt 112 lấy khóa bằng mã `AD-60` (đang IN_PROGRESS; tài liệu module `{DOC}` ở `{CODE}` (đã nói lối rút lại, từ lượt 111);",
         ") và cập nhật dòng MKT-14 ở `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md` theo mã đã có (quyết định của lượt 100 và của lượt 106 ở lưu trữ phần B;", f"(3) sau tài liệu module cho lối rút lại ở `{CODE}` từ lượt 111 (",
         "Bắt đầu bằng: dòng MKT-14 ở `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md` (đối chiếu với mã đã có: năm phần, lối rút lại, giao diện của `AD-60`; ba chỗ: đoạn mở đầu và dòng `| MKT-14 |` của tệp thứ nhất, dòng `| MKT-14 | PR & Influence |` của tệp thứ hai; hai tệp không nằm trong mục 6 của sổ, đã kiểm ở lượt 111),", "`$W/tmp/r111_doccheck.py` (mẫu kiểm tên và khẳng định của một tài liệu bằng lệnh),",
         "`active` ở đầu lượt 110 và lượt 111 (sau chuỗi", "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 112", "Lần review 8 kế (lần thứ 14) ở đầu lượt 115"]
CP_GONE = ["chưa nói lối rút lại: lượt 110 cập nhật", "cần cập nhật cho lối rút lại: 29 route thành 30", "`$W/tmp/r108_doccheck.py` (mẫu kiểm tên và khẳng định của tài liệu bằng lệnh)"]
check("checkpoint: one row for run 112 with the MKT-14 line first, the stale note of the module document gone", len(cp) == 1 and all(s in cp[0] for s in CP_NEW) and not any(s in cp[0] for s in CP_GONE), [s[:40] for s in CP_NEW if len(cp) == 1 and s not in cp[0]] + [s[:40] for s in CP_GONE if len(cp) == 1 and s in cp[0]])
f10, f11, f14, f15 = (field(L, n) for n in (10, 11, 14, 15))
T10 = f"Tiến độ lượt {F['at']} ngày {F['day']} (`{CODE}`): tài liệu module `{DOC}` cập nhật cho lối rút lại (migration mức 7, hợp đồng bảy mức, route `PUT …/outcomes/<id>/withdraw`, trạng thái `withdrawn`, nút «Rút lại» của trang, hai phép thử và node id của phép thử khởi động ở mức 7, fingerprint mới, sàn và số đo của lượt 110; 30 route của pha thực thi). Kiểm bằng lệnh trước khi commit: 247/247 tên có trong mã, 26 khẳng định đạt, 0 lỗi; `doc_shape_check.py` đạt. Chưa làm: dòng MKT-14 ở hai tệp trạng thái và đóng L3. |"
T11 = "Lượt 111: không chạy test (không đổi mã, không đổi phép thử; cây mã bằng cây của sàn `4161326`). Kiểm tài liệu bằng script (`$W/tmp/r111_doccheck.py`): 247/247 tên trong tài liệu có trong mã, 26 khẳng định kiểm bằng lệnh đạt, 0 lỗi (bản vá đạt ngay lần đầu); `doc_shape_check.py` đạt trên tệp đã sửa. |"
T14 = f"Thêm lượt 111: `{DOC}` (`{CODE}`); `$W/evidence/AD-60/doccheck-111.txt` (tên và khẳng định đối chiếu với mã trên cây đã commit); `$W/logs/AD-60r-*` (không kể tệp chứa token); công cụ `$W/tmp/r111.py`, `r111_patch_doc.py` (25 điểm sửa, mỗi mỏ neo khớp đúng một lần), `r111_doccheck.py`. |"
T15 = "Bàn giao từ lượt 111: tài liệu module đã nói lối rút lại ở `2932153`. Lượt 112 lấy khóa bằng mã `AD-60` và cập nhật dòng MKT-14 ở `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md` theo mã đã có (năm phần, lối rút lại, giao diện), commit riêng trước guard; lượt kế nữa đóng `AD-60` ở mức L3 trong lab (mẫu `$W/tmp/r79.py`, `r86.py`: chạy lại toàn bộ hành trình Chromium và bộ PostgreSQL đầy đủ trên nhánh lab). Giới hạn mang theo không đổi: chưa có API liệt kê nhân viên của tenant cho editor. |"
for n, new, old, tail in ((10, f10, field(LP, 10), T10), (11, f11, field(LP, 11), T11), (14, f14, field(LP, 14), T14), (15, f15, field(LP, 15), T15)):
    check(f"field {n} is the field of run 110 with the text of run 111 appended", new == old[:-1] + tail, new[-100:])
g10, g11 = len(f10) - len(field(LP, 10)), len(f11) - len(field(LP, 11))
check(f"caps: field 10 grew {g10} (<= 700), field 11 grew {g11} (<= 500), as in the facts", g10 == F["grown"]["10"] and g11 == F["grown"]["11"] and g10 <= 700 and g11 <= 500, (g10, g11))
guard = (E / "guard-111.log").read_text(encoding="utf-8")
check("guard of run 111: six protected sections identical, token scan of the diff clean", "protected ledger sections identical to HEAD: 6" in guard and "token and secret scan of the diff: clean" in guard and "counters [111, 109, 2, 27, 4, 12] | items 62 | DONE 24" in guard)

# --- archive and lessons -----------------------------------------------------------------------------------------------------------------------------
j = [line for line in A.split("\n") if line.startswith("| 2026-12-15, 11:01 đến")]
JT_OK = (len(j) == 1 and j[0].startswith(f"| 2026-12-15, 11:01 đến {F['at']} | AD-60 | Tài liệu module `{DOC}` cập nhật cho lối rút lại của dòng influence (`{CODE}`, 106 dòng): mức của dòng lên 7 và migration `007_withdrawal.sql`")
         and "hợp đồng `[1, 2, 3, 4, 5, 6, 7]`, route `PUT …/outcomes/<id>/withdraw`" in j[0] and "lab 54/54 và 8/8 đột biến của lượt 109, 216 fingerprint trong tệp khóa" in j[0] and "bản vá có 25 điểm sửa, mỗi mỏ neo khớp đúng một lần; mọi khác biệt đọc theo từng từ (17 khối, 39 đoạn)" in j[0]
         and "247/247 tên trong tài liệu có trong mã, 26 khẳng định đạt, 0 lỗi; `doc_shape_check.py`: 39 dòng bảng, 0 dòng hở" in j[0] and f"({F['lines']} dòng bọc; tác tử trả lời khi khóa mới {F['agent_age']} phút, {F['agent']['agent_tokens']} token)" in j[0]
         and f"lượt thứ hai mươi ba liên tiếp, mở {F['gap']} phút sau khi lượt 110 nhả khóa" in j[0] and "Không đổi mã, không chạy test, không gọi mô hình" in j[0])
check("journal: one row of run 111 with the document, the method, the checks and the schedule", JT_OK, (len(j), j[0][-80:] if j else None))
check("journal: ends with the next run; six cells; the floor quoted as measured by run 110", len(j) == 1 and j[0].rstrip().endswith("| Lượt 112: cập nhật dòng MKT-14 ở hai tệp trạng thái, rồi đóng L3 |") and j[0].count(" | ") == 5 and "không chạy test (cây mã bằng cây của sàn `4161326`: 1238 thu thập, 761 đạt, 477 bỏ qua, 43 subtest, đo ở lượt 110)" in j[0], j[0].count(" | ") if j else None)
M = f"| Tài liệu module `{DOC}`, cây `{CODE}`, lượt {F['at']} ngày {F['day']}; kiểm bằng `$W/tmp/r111_doccheck.py` | 106 dòng, 5 mục; 247/247 tên trong tài liệu có trong mã (đường dẫn, route, node id, thông điệp); 26 khẳng định kiểm bằng lệnh đạt, 0 lỗi: 7 route của brief, 30 route của pha thực thi, 14 bảng bật RLS, 35 chính sách dòng, 23 trigger (migration 7 không thêm bảng, chính sách hay trigger; thay 2 hàm), 28 hàm phép thử API, 6 hành trình Chromium; `doc_shape_check.py`: 39 dòng bảng, 0 dòng hở |"
check("archive: the measurement row of the document check, once", A.count(M) == 1, A.count(M))
check("archive without the two new rows is the archive of run 110", len(j) == 1 and [line for line in A.split("\n") if line not in (j[0], M)] == AP.split("\n") and len(A.split("\n")) == len(AP.split("\n")) + 2)
les = [line for line in S.split("\n") if line.startswith("159. ")]
check("lessons: one new lesson 159, no 160, the rest as before", len(les) == 1 and les[0].startswith("159. Khi cập nhật tài liệu module cho một phần mới") and les[0].rstrip().endswith("Lượt 111.") and not any(line.startswith("160. ") for line in S.split("\n")) and S.replace(les[0] + "\n", "").replace(les[0], "") == SP, len(les))

# --- reader and release -------------------------------------------------------------------------------------------------------------------------------
meta = json.loads(Path(F["agent_meta"]).read_text(encoding="utf-8")) if F.get("agent_meta") else None
if F.get("agent_answered", 1) == 0:  # the reader did not answer in this run: the committed rows must say so
    said = [line for line in L.split("\n") if line.startswith("| Lượt trước |")][0]
    check("the records say that the reader did not answer (no full read by an agent in this run)", "Sổ chưa được đọc trọn bởi tác tử chỉ đọc (chưa trả lời sau" in said and "giới hạn của lượt này" in said and meta is None and "Sổ CHƯA được đọc trọn bởi tác tử chỉ đọc: tác tử chạy nền chưa trả lời sau" in (j[0] if j else ""), "")
else:
    report = (W / "tmp" / "r111-ledger-read.txt").read_text(encoding="utf-8")
    check("reader report starts with the 515 wrapped lines, tokens as in the facts", report.startswith(f"LINES READ: {F['lines']}") and F["lines"] == 515 and (meta["totalTokens"], meta["totalToolUseCount"]) == (F["agent"]["agent_tokens"], F["agent"]["agent_tool_uses"]), report[:20])
REL = (W / "logs" / "AD-60r-release.log").read_text(encoding="utf-8")
released = dict(line.split("=", 1) for line in (E / "labels-111.txt").read_text(encoding="utf-8").strip().split("\n"))["RELEASE"]  # the labels are read back from the committed ledger and the release log
check("release: own token, lock none, backup equal to HEAD", f"nhả khóa lúc {released}" in REL and "run lock: none" in REL and "trùng khít: yes" in REL and "token của lượt này khớp token trong tệp khóa: yes" in REL and not (W / "lab" / "RUN.lock").exists())
scan = (E / "token-scan-111.txt").read_text(encoding="utf-8") if (E / "token-scan-111.txt").exists() else ""
check("token scan clean: one holder, the run-begin record", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-60r-run-begin.out']" in scan)

failed = [name for name, ok in results if not ok]
line = f"RESULT: spotcheck-111: {len(results) - len(failed)} ok, {len(failed)} failed"
print(line)
OUT.write_text("\n".join(f"{'ok  ' if ok else 'FAIL'} {name}" for name, ok in results) + "\n" + line + "\n", encoding="utf-8", newline="\n")
sys.exit(0 if not failed else 1)
