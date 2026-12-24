"""Run 110: check the committed records of run 110 against the logs, the facts file, Git and the page code (read-only).
The three documents are read at <records commit> through git show, so the same check runs on a seeded clone.
Usage: r110_spotcheck.py <repo> <W> <records commit> <result file>
Prints one line per check and ends with RESULT: spotcheck-110: N ok, M failed"""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

repo, W, REC, OUT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
E = W / "evidence" / "AD-60"
F = json.loads((E / "closing-facts-110.json").read_text(encoding="utf-8"))
RUN, CODE, SHEET, PREV = F["run"], F["code"], F["sheet"], F["prev"]
assert (RUN, CODE, SHEET, PREV) == (110, "4161326", "3831068", "4c389db"), (RUN, CODE, SHEET, PREV)
results = []


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f" | {str(detail)[:200]}" if not ok else ""))


def at(commit, path):
    return git("show", f"{commit}:{path}")


def row(text, prefix):
    return [line for line in text.split("\n") if line.startswith(prefix)]


def log(name):
    return (W / "logs" / f"AD-60q-{name}").read_text(encoding="utf-8", errors="replace")


L, A, S = at(REC, "docs/AMC-AUTO-DEV-LEDGER.md"), at(REC, "docs/AMC-AUTO-DEV-ARCHIVE.md"), at(REC, "docs/AMC-AUTO-DEV-LESSONS.md")
LP = at(PREV, "docs/AMC-AUTO-DEV-LEDGER.md")
AP, SP = at(PREV, "docs/AMC-AUTO-DEV-ARCHIVE.md"), at(PREV, "docs/AMC-AUTO-DEV-LESSONS.md")
lrows = L.split("\n")

# --- commits ------------------------------------------------------------------------------------------------------------------------------------
subject = git("log", "-1", "--format=%s", REC).strip()
check("records commit subject starts 'AD-60 run 110 records'", subject.startswith("AD-60 run 110 records:"), subject[:60])
check("records commit changes exactly the three documents", sorted(git("show", "--name-only", "--format=", REC).split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
parents = git("rev-list", "--reverse", f"{PREV}..{REC}").split()
check("three commits since the records of run 109: sheet, item, records", len(parents) == 3 and parents[0].startswith(SHEET) and parents[1].startswith(CODE) and parents[2].startswith(REC[:7]), [p[:7] for p in parents])
check("item commit holds the two files of the facts", sorted(git("show", "--name-only", "--format=", CODE).split()) == sorted(F["files"]), F["files"])
check("sheet commit holds the ledger only, subject 'AD-60 run 110 sheet'", git("show", "--name-only", "--format=", SHEET).split() == ["docs/AMC-AUTO-DEV-LEDGER.md"] and git("log", "-1", "--format=%s", SHEET).startswith("AD-60 run 110 sheet"))
numstat = {line.split("\t")[2]: (int(line.split("\t")[0]), int(line.split("\t")[1])) for line in git("show", "--numstat", "--format=", REC).strip().split("\n")}
check("numstat of the records commit: ledger 18/18, archive 3/0, lessons 1/0", numstat == {"docs/AMC-AUTO-DEV-LEDGER.md": (18, 18), "docs/AMC-AUTO-DEV-ARCHIVE.md": (3, 0), "docs/AMC-AUTO-DEV-LESSONS.md": (1, 0)}, numstat)
guard = (E / "guard-110.log").read_text(encoding="utf-8")
check("guard of run 110: six protected sections identical, token scan of the diff clean", "protected ledger sections identical to HEAD: 6" in guard and "token and secret scan of the diff: clean" in guard and "counters [110, 108, 2, 27, 3, 11] | items 62 | DONE 24" in guard)

# --- page code and journey file at the item commit --------------------------------------------------------------------------------------------
PAGE, TEST = at(CODE, "app/static/influence-desk.js"), at(CODE, "tests/browser_influence_execution.py")
check("page: one call to withdraw with the version it shows", PAGE.count("+'/withdraw','PUT'") == 1 and "reason:reason.value.trim(),expected_version:o.version" in PAGE, PAGE.count("+'/withdraw','PUT'"))
check("page: one withdraw part, one withdrawn label, the withdrawn line with reason, time and author", PAGE.count("'influence-outcome-withdraw'") == 1 and PAGE.count("'Đã rút lại'") == 1 and PAGE.count("o.withdraw_reason") == 1 and PAGE.count("o.withdrawn_at") == 1 and PAGE.count("o.withdrawn_by") == 1, {s: PAGE.count(s) for s in ("'influence-outcome-withdraw'", "'Đã rút lại'", "o.withdraw_reason", "o.withdrawn_at", "o.withdrawn_by")})
declared, part = PAGE.find("o.status==='declared'"), PAGE.find("'influence-outcome-withdraw'")
check("page: the withdraw part stands after the declared condition (the journey proves the reconciled card has none)", 0 <= declared < part and PAGE.count("o.status==='declared'") == 1, (declared, part, PAGE.count("o.status==='declared'")))
check("page: the card head names three statuses (reconciled, withdrawn, declared)", "o.status==='reconciled' ? 'Đã đối soát' : o.status==='withdrawn' ? 'Đã rút lại'" in PAGE)
COUNTS = {s: TEST.count(s) for s in ('"withdraw_to_card_ms"]', '"stale_withdraw_to_card_ms"]', "def open_undo(", 'audit(worker, quan, "outcome-withdrawn")', "WITHDRAW_REASON")}  # the stale key holds the other as a substring: count the quoted keys
check("journey: two timing keys, the keyboard helper, the audit event once each; the reason constant", all(v == 1 for k, v in COUNTS.items() if k != "WITHDRAW_REASON") and COUNTS["WITHDRAW_REASON"] >= 1, COUNTS)
flat = re.sub(r"\s+", "", TEST)
check("journey: the final API states of the three outcomes", '("reconciled",2,12500,RECEIPT_SHA),("withdrawn",2,8000,None),("declared",1,6000,None)' in flat, "")

# --- logs --------------------------------------------------------------------------------------------------------------------------------------
red = log("journey-red.log")
RED = red.rstrip().split("\n")
check("red run of the journey: 1 failed, in the withdraw part", "1 failed" in RED[-3] and "1 passed" not in RED[-3] and "withdraw" in red.lower(), RED[-3][:80])
T = F["tests"]
for key, name, count in (("journey", "journey-1.log", "1"), ("all", "journeys-all-1.log", "5"), ("brief", "journey-brief.log", "1")):
    lines = log(name).rstrip().split("\n")
    m = re.search(r"(\d+) passed.*? in ([\d.]+)s", lines[-3])
    check(f"{name}: {count} passed, exit 0, seconds as in the facts", lines[-2] == "pytest exit=0" and bool(m) and (m.group(1), m.group(2).replace(".", ",")) == (count, T[key][4]), (lines[-3][-70:], lines[-2], m.group(0) if m else None))
check("ruff: all checks passed", "All checks passed!" in log("ruff.log"))
D = log("default.log").rstrip().split("\n")
check("default suite: started on the clean tree of the item commit, summary as in the facts, exit 0, ended 10:22", D[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started 10:04:56") and D[-3] == F["default"]["line"] and D[-2] == "pytest exit=0" and D[-1] == "suite end 10:22:45", (D[0][:70], D[-3], D[-1]))
check("default suite: floor numbers 1238 / 761 / 477 / 43, unchanged", F["floor"] == [1238, 761, 477, 43] and F["floor"] == F["old_floor"] and F["suite_finished"] is True, F["floor"])
check("model calls: none before, none after", "model calls after: 0" in log("model-before.txt") and "model calls after: 0" in log("model-after.txt") and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0})
auto = (W / "logs" / "AD-60q-automation.log").read_text(encoding="utf-8", errors="replace")
check("automation check IDENTICAL at 09:43", "IDENTICAL" in auto and F["app"] == {"enabled": 1, "status": "active", "checked": "09:43"} and time.strftime("%H:%M", time.localtime((W / "logs" / "AD-60q-automation.log").stat().st_mtime)) == F["app"]["checked"])
SCREENS = W / "evidence" / "AD-60" / "screens-110"
pics = sorted(p.name for p in SCREENS.glob("*.png"))
check("pictures: 90 png, 18 of the three outcome cards at three widths in both themes", len(pics) == 90 == T["pictures"] and sorted(n for n in pics if n.startswith("outcome-")) == sorted(f"outcome-{s}-{w}-{t}.png" for s in ("declared", "reconciled", "withdrawn") for w in (1440, 820, 390) for t in ("light", "dark")), len(pics))
obs = json.loads((SCREENS / "browser-observations-outcomes.json").read_text(encoding="utf-8"))["steps"]
check("observation file: five timings as in the facts", isinstance(obs, dict) and all(obs.get(k) == v for k, v in T["timing"].items()) and len(obs) == 5, {k: obs.get(k) for k in T["timing"]})
REL = log("release.log")
check("release: own token, 10:34:53, lock none, backup equal to HEAD", "nhả khóa lúc 10:34:53" in REL and "run lock: none" in REL and "trùng khít: yes" in REL and "token của lượt này khớp token trong tệp khóa: yes" in REL and not (W / "lab" / "RUN.lock").exists())
scan = (E / "token-scan-110.txt").read_text(encoding="utf-8")
check("token scan clean: one holder, the run-begin record", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-60q-run-begin.out']" in scan)

# --- counters and history ------------------------------------------------------------------------------------------------------------------------
labels = ["Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"]
values = [int(row(L, f"| {label} |")[0].split("|")[2]) for label in labels]
check("counters 110 / 108 / 2 / 27 / 3 / 11", values == [110, 108, 2, 27, 3, 11] == F["counters_after"] and [int(row(LP, f"| {label} |")[0].split("|")[2]) for label in labels] == F["counters_before"], values)


def since_review(run):
    commit = git("log", "--format=%H", "-1", f"--grep=^AD-60 run {run} records").strip()
    text = git("show", f"{commit}:docs/AMC-AUTO-DEV-LEDGER.md")
    return int([line for line in text.split("\n") if line.startswith("| Lượt có tiến triển từ review 8 gần nhất |")][0].split("|")[2])


history = {run: since_review(run) for run in (106, 107, 108, 109)}
check("counter since review 13 read from Git: 7 after 106, 0 after 107, 1 after 108, 2 after 109", history == {106: 7, 107: 0, 108: 1, 109: 2} and history[109] + 1 == values[4], history)

# --- ledger rows ---------------------------------------------------------------------------------------------------------------------------------
items = [r for r in lrows if re.match(r"\| AD-\d\d[a-z]? \| ", r)]
done = sum(1 for r in items if r.rstrip().endswith("| DONE |"))
check("62 item rows, 24 DONE", len(items) == 62 and done == 24 == F["items"]["done"], (len(items), done))
item = row(L, "| AD-60 |")
check("item row ends with the page button at 4161326, IN_PROGRESS", len(item) == 1 and item[0].endswith(f"; nút «Rút lại» của trang ở `{CODE}` (lượt {F['at']} ngày {F['day']}: hành trình đo lường đạt, năm hành trình đạt); còn cập nhật tài liệu module, dòng MKT-14 và đóng L3 | IN_PROGRESS |"), item[0][-200:] if item else None)
prev = row(L, "| Lượt trước |")
PREV_OK = (len(prev) == 1 and prev[0].startswith("| Lượt trước | Lượt định kỳ 2026-12-15, 09:42 đến 10:31: `AD-60` (IN_PROGRESS), không gọi mô hình. Nút «Rút lại» của trang `#/influence` (`4161326`; phiếu bổ sung trước mã ở `3831068`)")
           and "1238 thu thập, 761 đạt, 477 bỏ qua, 0 lỗi, 43 subtest đạt (1045,40 s); sàn không đổi số." in prev[0] and "(checkpoint: dòng PR & Influence ở mức 7; dòng «Lab»: phép đo migrate của lượt 109)" in prev[0]
           and "(513 dòng bọc), tác tử trả lời khi khóa mới 19 phút" in prev[0] and prev[0].rstrip().endswith("lượt thứ hai mươi hai liên tiếp |"))
check("«Lượt trước»: 09:42 to 10:31, the page button, the suite, the two repairs, the reader, the active chain", PREV_OK, prev[0][:90] if prev else None)
lich = row(L, "| Lịch |")
fmt = "%Y-%m-%d %H:%M:%S"
gap = int((time.mktime(time.strptime(F["lock"][len("started="):], "%Y-%m-%dT%H:%M:%S")) - time.mktime(time.strptime("2026-12-15 " + F["prev_release"], fmt))) // 60)
check(f"«Lịch»: check at 09:43, active at runs 109 and 110, opened {gap} minutes after run 109 released", len(lich) == 1 and "lần kiểm gần nhất 15/12/2026 lúc 09:43" in lich[0] and f"`active` ở đầu lượt 109 và lượt 110 (lượt 110 mở lúc 09:42, {gap} phút sau khi lượt 109 nhả khóa lúc {F['prev_release']}), lượt thứ hai mươi hai liên tiếp" in lich[0] and "Một trăm mười lượt định kỳ có khóa tính đến lượt này; trong đó một trăm tám lượt có tiến triển" in lich[0] and "lần thứ 14 mở ở đầu lượt 115 " in lich[0] and gap == 25, (gap, lich[0][-200:] if lich else None))
floor, floor_prev = row(L, "| Sàn test |"), row(LP, "| Sàn test |")
HEAD_OLD = "chạy lại ở"
FLOOR_TEXT = f"chạy lại ở lượt 10:22 ngày 15/12/2026 trên cây sạch `{CODE}` (nút «Rút lại» của trang `#/influence`: `app/static/influence-desk.js`, `tests/browser_influence_execution.py` ngoài bộ mặc định): 1238 phép thử thu thập, 761 đạt, 477 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (1045,40 s); sàn không đổi số. Trước đó,"
check("floor row: the suite of this run in front of the one of run 109, once", len(floor) == 1 and FLOOR_TEXT in floor[0] and L.count(FLOOR_TEXT) == 1 and floor[0].index(FLOOR_TEXT) == len("| Sàn test | Mặc định (SQLite): "), (len(floor), L.count(FLOOR_TEXT)))
check("floor row: the rest of the row is the row of run 109 (the new head replaced the three words «chạy lại ở»)", len(floor) == 1 and len(floor_prev) == 1 and floor_prev[0].count(HEAD_OLD) >= 1 and floor[0].replace(FLOOR_TEXT, HEAD_OLD, 1) == floor_prev[0])
kt = row(L, "| Kiểm thử |")
check("«Kiểm thử»: new latest pass, numbers unchanged", len(kt) == 1 and kt[0].startswith("| Kiểm thử | Mặc định 1238 phép thử") and "lần đạt sàn gần nhất: lượt 10:22 ngày 15/12/2026, cây `4161326`, sàn không đổi số; lượt 09:14 ngày 15/12/2026, cây `aa8953a`" in kt[0], kt[0][:120] if kt else None)
lab, lab_prev = row(L, "| Lab |"), row(LP, "| Lab |")
OLD97, NEW97 = "Lượt 97 (AD-60): `auto_lab.py migrate` đạt ở lần đầu", " Về lượt 97 (AD-60): `auto_lab.py migrate` đạt ở lần đầu"
LAB_NEW = "Lượt 109 (AD-60): `auto_lab.py migrate` đạt hai lần (`$W/logs/AD-60p-lab-migrate.log`"
a, b = lab[0].index(LAB_NEW), lab[0].index(NEW97) + len(NEW97) if len(lab) == 1 else (0, 0)
LAB_SPAN = lab[0][a:b]
check("«Lab» row: the migration measurement of run 109 in front of the one of run 97, the rest unchanged", len(lab) == 1 and len(lab_prev) == 1 and LAB_SPAN.endswith(NEW97) and LAB_SPAN.startswith(LAB_NEW) and "$W/logs/AD-60p-lab-migrate-2.log" in LAB_SPAN and "$W/logs/AD-60p-lab-versions.log" in LAB_SPAN and lab[0].replace(LAB_SPAN, OLD97, 1) == lab_prev[0] and lab[0].count(LAB_NEW) == 1, (len(lab), len(lab_prev)))
check("«Lab» row names files that exist", all((W / "logs" / n).exists() for n in ("AD-60p-lab-migrate.log", "AD-60p-lab-migrate-2.log", "AD-60p-lab-versions.log", "AD-60p-fp-append.out", "AD-60p-fp-append-2.out")) and (W / "tmp" / "r109_reinstall.py").exists())
kep = row(L, "| Kế tiếp |")
check("«Kế tiếp» ends with run 110", len(kep) == 1 and kep[0].rstrip().endswith(f"; Lượt 110 ({F['at']}): nút «Rút lại» của trang `#/influence` (`4161326`; phiếu trước mã ở `3831068`): hành trình đo lường thêm bước rút, đỏ trên trang cũ rồi đạt, năm hành trình đạt, bộ mặc định đạt, sàn không đổi số |"), kep[0][-120:] if kep else None)
cp = [line for line in lrows if "**Checkpoint cho lượt kế (ghi lúc" in line]
CP_OK = (len(cp) == 1 and "**Checkpoint cho lượt kế (ghi lúc 10:31 ngày 15/12/2026).**" in cp[0] and "của PR & Influence ở mức 7" in cp[0] and "của PR & Influence ở mức 6" not in cp[0] and "`active` ở đầu lượt 109 và lượt 110" in cp[0]
         and "kiểm bằng `automation_check.py` ở đầu lượt 111" in cp[0] and ", nút «Rút lại» ở `4161326`)" in cp[0] and "cần cập nhật cho lối rút lại: 29 route thành 30, sáu migration thành bảy, trạng thái `withdrawn`, bảng node id" in cp[0])
check("checkpoint: one row, written 10:31, level 7, the button at 4161326, active at 109 and 110, automation check at 111", CP_OK, len(cp))


def field(text, number):
    """The row of field <number> in the sheet of AD-60: the ledger holds two sheets (another item's and AD-60's), AD-60's is the later one."""
    hits = row(text, f"| {number}. ")
    assert len(hits) == 2, (number, len(hits))
    return hits[-1]


f8, f10, f11, f14, f15 = (field(L, n) for n in (8, 10, 11, 14, 15))
check("the five fields read belong to the sheet of AD-60", f14.startswith("| 14. Required evidence | `$W/evidence/AD-60/`") and f10.startswith("| 10. Acceptance criteria | Phần một: chuỗi đóng trên SQLite và PostgreSQL lab (brief đã bàn giao") and f11.startswith("| 11. Test requirements | `tests/test_influence_execution.py`") and f15.startswith("| 15. Stop, rollback, handoff | Dừng khi sắp quá hai giờ giữ khóa"), f14[:60])
check("field 8 is the requirement committed before the code", f8 == field(at(SHEET, "docs/AMC-AUTO-DEV-LEDGER.md"), 8) and "rút lại" in f8.lower(), "")
F10_TAIL = f"Tiến độ lượt {F['at']} ngày {F['day']} (`4161326`): nút «Rút lại» của trang `#/influence` có hành trình Chromium đạt (nhân viên mở «Rút lại kết quả đo» từ bàn phím, ghi lý do, gửi kèm phiên bản đang thấy; thẻ hiện «Đã rút lại» kèm lý do, giờ và người rút, không còn nút; tổng «đã khai» về 0; trang thứ hai còn giữ phiên bản cũ bị từ chối rồi đọc lại; khai lại cùng chủ đề; khách đọc thẻ đã rút mà không thấy nút; ảnh chụp ở 1440 px, 820 px, 390 px, sáng và tối, trong đó bốn ảnh đã mở xem). Bộ mặc định đạt, sàn không đổi số. Chưa làm: cập nhật tài liệu module cho lối rút lại, dòng MKT-14 ở hai tệp trạng thái và đóng L3. |"
check("field 10 ends with the progress of run 110, once", f10.rstrip().endswith(F10_TAIL) and L.count(f"Tiến độ lượt {F['at']} ngày {F['day']}") == 1, f10[-120:])
check("field 10 is the field of run 109 with the progress of run 110 appended", f10 == field(LP, 10)[:-1] + F10_TAIL, "")
check("field 11 ends with the result line of run 110", f11.rstrip().endswith("Lượt 110: hành trình đo lường thêm bước rút lại, đỏ ở phần rút trên trang cũ rồi đạt; cả năm hành trình đạt; ruff đạt; bộ mặc định đạt. |") and f11.startswith(field(LP, 11).rstrip()[:-2]), f11[-100:])
HAND = "Bàn giao từ lượt 110: nút «Rút lại» của trang ở `4161326` (phiếu bổ sung ở `3831068` trước khi viết mã). Lượt 111 lấy khóa bằng mã `AD-60` và cập nhật `docs/INFLUENCE-OPERATIONS.md` cho lối rút lại (30 route, bảy migration, trạng thái `withdrawn`, bảng node id) bằng script đối chiếu tên; sau đó cập nhật dòng MKT-14 ở hai tệp trạng thái và đóng ở mức L3 trong lab. Giới hạn mang theo không đổi: chưa có API liệt kê nhân viên của tenant cho editor. |"
check("field 15 ends with the handoff of run 110 (run 111 takes the lock)", f15.rstrip().endswith(HAND) and f15.count("Bàn giao từ lượt 110:") == 1 and f15 == field(LP, 15)[:-1] + HAND, f15[-100:])
check("field 14 ends with the evidence of run 110", f14.rstrip().endswith("Thêm lượt 110: `$W/logs/AD-60q-*` (không kể tệp chứa token); ảnh và số đo ở `$W/evidence/AD-60/screens-110/`; công cụ `$W/tmp/r110.py`. |") and f14.count("Thêm lượt 110:") == 1, f14[-120:])
# caps of review 12: at most 700 characters a run on field 10 and 500 on field 11, measured against the records of the run before
g10, g11 = len(f10) - len(field(LP, 10)), len(f11) - len(field(LP, 11))
check(f"caps: field 10 grew {g10} (<= 700), field 11 grew {g11} (<= 500), as in the facts", g10 == F["total_growth"]["10"] == 619 and g11 == F["total_growth"]["11"] == 407 and g10 <= 700 and g11 <= 500, (g10, g11))
# the handoff's numbers: the route exists in the code and is not yet in the module document
DOC, APP = at(CODE, "docs/INFLUENCE-OPERATIONS.md"), at(CODE, "app/influence_execution.py")
check("handoff numbers: withdraw_outcome is in the code and not yet in the module document; migration 7 exists and is not named there", "withdraw_outcome" in APP and "withdraw_outcome" not in DOC and "migrations/influence/007_withdrawal.sql" in git("ls-tree", "-r", "--name-only", CODE, "migrations/influence/") and "007_withdrawal" not in DOC)
check("handoff numbers: the document still says 29 routes", "29" in DOC)

# --- archive and lessons -----------------------------------------------------------------------------------------------------------------------
j = [line for line in A.split("\n") if line.startswith("| 2026-12-15, 09:42 đến")]
JT = "đỏ trên trang cũ ở phần rút (1 lỗi), đạt với nút (1 đạt, 155,32 s); cả năm hành trình 5 đạt (252,89 s); hành trình brief 1 đạt (199,31 s); ruff đạt."
check("journal: one row of run 110 with the journey numbers", len(j) == 1 and j[0].startswith("| 2026-12-15, 09:42 đến 10:31 | AD-60 | Nút «Rút lại» của trang `#/influence` (`4161326`; phiếu bổ sung trước mã ở `3831068`)") and JT in j[0] and "(18 ảnh), trong đó bốn ảnh đã mở xem" in j[0] and "1238 thu thập, 761 đạt, 477 bỏ qua, 0 lỗi, 43 subtest đạt (1045,40 s); sàn không đổi số" in j[0], (len(j), j[0][-80:] if j else None))
check("journal: reader numbers and the six remarks with the counter history", "(513 dòng bọc; tác tử trả lời khi khóa mới 19 phút, 360877 token)" in j[0] and "review 13 mở ở đầu lượt 107 khi bộ đếm đọc 7 sau lượt 106; lượt review không có tiến triển nên bộ đếm về 0 sau lượt ấy, rồi 1 sau lượt 108 và 2 sau lượt 109; 4 lượt có tiến triển nữa đưa nó tới 7 nên lần thứ 14 mở ở đầu lượt 115" in j[0] and "một đúng và đã sửa ở hai chỗ" in j[0] and "trong khi lab ở mức 7 từ lượt 109" in j[0] and "dòng «Lab» thiếu phép đo migrate của lượt 109" in j[0])
check("journal: ends with the next run; six cells", j[0].rstrip().endswith("| Lượt 111: cập nhật tài liệu module cho lối rút lại |") and j[0].count(" | ") == 5, j[0].count(" | "))
M1 = "| Bộ mặc định trên SQLite, cây sạch `4161326` (commit của trang và hành trình), xong lúc 10:22 ngày 15/12/2026 | 1238 phép thử thu thập, 761 đạt, 477 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (1045,40 s); sàn không đổi số (tệp hành trình nằm ngoài bộ mặc định) |"
M2 = "| Hành trình Chromium của nút «Rút lại» (mã lối rút lại ở `aa8953a`, nút ở `4161326`) | hành trình đo lường thêm bước rút: đỏ trên trang cũ (1 lỗi ở phần rút, 48,22 s), đạt với nút (1 đạt, 155,32 s); cả năm hành trình của tệp: 5 đạt (252,89 s); hành trình brief: 1 đạt (199,31 s); nhận-đến-thẻ ghi kết quả 218 ms, đối soát 250 ms, rút lại 235 ms, trang cũ bị từ chối 172 ms (đối soát) và 157 ms (rút lại); 90 ảnh ở `$W/evidence/AD-60/screens-110/` |"
check("archive: two measure rows as in the logs and the observation file, once each", A.count(M1) == 1 and A.count(M2) == 1 and "1 failed" in RED[-3] and "48.22s" in RED[-3] and all(obs[k] == v for k, v in T["timing"].items()), (A.count(M1), A.count(M2)))
NL = chr(10)
check("archive without the three new rows is the archive of run 109", [line for line in A.split(NL) if line not in (j[0], M1, M2)] == AP.split(NL) and A.count(j[0]) == 1 and len(A.split(NL)) == len(AP.split(NL)) + 3)
les = [line for line in S.split("\n") if line.startswith("158. ")]
check("lessons: one new lesson 158, no 159, the rest as before", len(les) == 1 and les[0].startswith("158. Thêm một trạng thái mới vào model thì rà mọi phép so sánh hai trạng thái của trang") and "không kết thúc phiên khi còn giữ khóa" in les[0] and not any(line.startswith("159. ") for line in S.split("\n")) and S.replace(les[0] + "\n", "").replace(les[0], "") == SP, len(les))

# --- reader -----------------------------------------------------------------------------------------------------------------------------------
meta = json.loads(Path(r"C:\Users\PC\.zcode\cli\agents\sess_75dbaddb-edee-4e0e-99f3-390fddebf949\agent_3970fc18-d261-4336-a07e-81ef5dcc0b52\metadata.json").read_text(encoding="utf-8"))
check("reader metadata as in the facts", (meta["totalTokens"], meta["totalToolUseCount"]) == (F["agent"]["agent_tokens"], F["agent"]["agent_tool_uses"]) == (360877, 5) and meta["status"] == "completed", (meta["totalTokens"], meta["totalToolUseCount"], meta.get("status")))
report = (W / "tmp" / "r110-ledger-read.txt").read_text(encoding="utf-8")
check("reader report starts with the 513 wrapped lines", report.startswith("LINES READ: 513") and F["lines"] == 513, report[:20])

failed = [name for name, ok in results if not ok]
line = f"RESULT: spotcheck-110: {len(results) - len(failed)} ok, {len(failed)} failed"
print(line)
OUT.write_text("\n".join(f"{'ok  ' if ok else 'FAIL'} {name}" for name, ok in results) + "\n" + line + "\n", encoding="utf-8", newline="\n")
sys.exit(0 if not failed else 1)
