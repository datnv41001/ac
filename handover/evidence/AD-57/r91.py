"""Run 91: close AD-57 at L3 in lab with a documents-only run. Item files committed on their own at 8e5b88c (module document
docs/SUPPORT-OPERATIONS.md with the five sections of docs/PR16-ONBOARDING.md, SAA-09 rows of IMPLEMENTATION_STATUS.md and
PR9-TRACEABILITY.md) and 0bf2a1c (two wording corrections found by a script that matches every backticked name of the
document against the repository).
The script grows fields 5, 6, 10, 11, 14, 15 within the review-10 caps (<=700 field 10, <=500 field 11), moves the AD-57 sheet
from ledger section 8 to archive part E with «Kết quả» and «Thách thức dành cho người phản biện», updates sections 0, 7, 9, 11, 12
(DONE 23, OPEN 36, IN_PROGRESS 0, BLOCKED 3; counters [91, 90, 1, 17, 1, 25] when no BUSY line arrived), writes the archive
journal row, one decision and one measurement, and adds one lesson. Next run (92): open AD-60 by a 15-field sheet before code.
Usage: r91.py <repo> <W> [--dry]"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

PREFIX, PREV, CODE, FIXDOC, ITEM, NEXT = "AD-57e", "b2abd67", "8e5b88c", "0bf2a1c", "AD-57", "AD-60"
EVIDENCE = W / "evidence" / "AD-57"
DOC, STATUS = "docs/SUPPORT-OPERATIONS.md", ["docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"]
FILES = sorted([DOC, *STATUS])
TESTS = ["tests/test_support_flags.py", "tests/test_support_ops.py", "tests/test_support_desk.py"]
c = Closing(repo, W, DRY, "r91")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
c.fact(names=[ITEM, NEXT, "AD-59", "AD-61", "AD-58", "AD-09", "AD-06", "AD-35", "AD-49", "AD-50", "SAA-09", "MKT-14", "G-10"],
       tools=["r91.py", "r91_names.py", "r91_rows.py", "r91_crosscheck.py", "r91_docnames.py", "r91_anchors.py", "r87.py", "r80.py", "PR16-ONBOARDING.md", "SUPPORT-OPERATIONS.md"],
       steps=[1, 2, 3, 4, 5, 6], status=[200, 201, 403, 404, 409, 422, 42501, 55000], viewports=[1440, 820, 390],
       caps=[700, 500], fields_count=15)


def git_text(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def words(value):
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


def trust_text(*lines):
    c.trusted.update(m.group(0).replace(" ", "") for line in lines for m in NUMBER.finditer(line))


def seconds(hhmmss):
    hour, minute, second = (int(x) for x in hhmmss.split(":"))
    return hour * 3600 + minute * 60 + second


def verdict(name):
    line = next(part for part in reversed(c.log(name).split("\n")) if re.search(r"\d+ (passed|failed|error)(?:, \d+ \w+)* in [\d.]+s", part))

    def take(pattern):
        found = re.search(pattern, line)
        return found.group(1) if found else None

    return c.fact(**{name: (take(r"(\d+) failed"), take(r"(\d+) passed"), take(r"(\d+) skipped"), take(r"(\d+) errors?"), take(r"in ([\d.]+)s"))})[name]


# --- facts: Git, the lock, the model, the automation, the re-runs, the checks of the run ----------------------------------------------------------------
H = c.head()
assert H["head"] == FIXDOC and H["backup"] == PREV, H
c.commits(PREV, {CODE: FILES, FIXDOC: [DOC]})
NUMSTAT = {row.split("\t")[2]: (int(row.split("\t")[0]), int(row.split("\t")[1])) for row in git_text("show", "--numstat", "--format=", CODE).splitlines()}
ADDED = c.fact(insertions=sum(a for a, _ in NUMSTAT.values()), deletions=sum(d for _, d in NUMSTAT.values()), files=len(NUMSTAT))["insertions"]
assert len(NUMSTAT) == 3, NUMSTAT
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-57d-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 30, GAP

SQL, LAB, JOUR, DESK = (verdict(name) for name in ("AD-57e-sqlite.log", "AD-57e-lab.log", "AD-57e-journey.log", "AD-57e-journey-desk.log"))
assert SQL[0] is None and SQL[3] is None and LAB[0] is None and (SQL[1], SQL[2], LAB[1], JOUR[1], DESK[1]) == ("12", "14", "26", "2", "1"), (SQL, LAB, JOUR, DESK)
SECS = c.fact(sql_s=SQL[4].replace(".", ","), lab_s=LAB[4].replace(".", ","), jour_s=JOUR[4].replace(".", ","), desk_s=DESK[4].replace(".", ","))
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log") and c.log(f"{PREFIX}-ruff.log").count("ruff exit=0") == 1
CROSS = re.search(r"RESULT: (\d+) of (\d+) checks ok", (EVIDENCE / "crosscheck-91.txt").read_text(encoding="utf-8"))
NAMES = re.search(r"RESULT: (\d+) of (\d+) names found", (EVIDENCE / "docnames-91.txt").read_text(encoding="utf-8"))
assert CROSS and NAMES and CROSS.group(1) == CROSS.group(2) and NAMES.group(1) == NAMES.group(2), (CROSS and CROSS.groups(), NAMES and NAMES.groups())
CROSS_OK, CROSS_TOTAL = c.fact(cross_ok=int(CROSS.group(1)), cross_total=int(CROSS.group(2)))["cross_ok"], int(CROSS.group(2))
NAMES_OK, NAMES_TOTAL = c.fact(names_ok=int(NAMES.group(1)), names_total=int(NAMES.group(2)))["names_ok"], int(NAMES.group(2))
FUNCS = {path: len(re.findall(r"^def test_\w+\(", (repo / path).read_text(encoding="utf-8"), re.M)) for path in [*TESTS, "tests/browser_support_ops.py"]}
assert [FUNCS[p] for p in TESTS] == [4, 6, 5] and FUNCS["tests/browser_support_ops.py"] == 2, FUNCS
c.fact(funcs=FUNCS)
DOC_SECTIONS = c.fact(doc_sections=len([line for line in (repo / DOC).read_text(encoding="utf-8").split("\n") if line.startswith("## ")]))["doc_sections"]
assert DOC_SECTIONS == 5, DOC_SECTIONS

F88 = json.loads((EVIDENCE / "closing-facts-88.json").read_text(encoding="utf-8"))
F89 = json.loads((EVIDENCE / "closing-facts-89.json").read_text(encoding="utf-8"))
F90 = json.loads((EVIDENCE / "closing-facts-90.json").read_text(encoding="utf-8"))
PART1, PART2, UI, FLOOR = c.fact(part1=F88["code"], part2=F89["code"], ui=F90["code"], floor=F90["fix"])["part1"], F89["code"], F90["code"], F90["fix"]
assert (PART1, PART2, UI, FLOOR) == ("7ec5e98", "5058d5b", "e13a8cf", "9f537d1"), (PART1, PART2, UI, FLOOR)
assert subprocess.run(["git", "-C", str(repo), "diff", "--quiet", FLOOR, "HEAD", "--", "app", "tests", "migrations", "catalog", "scripts", "requirements.txt",
                       "requirements-dev.txt", "pyproject.toml"]).returncode == 0, "code changed since the commit of the floor"
COLLECTED = c.fact(collected=F90["collected"], floor=[F90["default"][k] for k in ("passed", "skipped", "subtests")], runs=[F88["run"] - 1, F88["run"], F89["run"], F90["run"]])["collected"]
PASSED, SKIPPED, SUBTESTS = (F90["default"][k] for k in ("passed", "skipped", "subtests"))
R = [F88["run"] - 1, F88["run"], F89["run"], F90["run"]]
assert R == [87, 88, 89, 90], R
MUT = c.fact(mutations=[F88["mutations"], F88["mutations_killed"], F89["mutations"]])["mutations"]
assert MUT == [7, 6, 4] and F88["mutations_held_other"] == 1, MUT
KEYS = list(json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"])
FP12 = c.fact(fingerprints=[KEYS[-1][:12]], fingerprint_count=len(KEYS))["fingerprints"][0]
assert FP12 == F90["fingerprint"] and len(KEYS) == F90["fingerprint_count"], (FP12, len(KEYS))
WRAPPED = (W / "tmp" / "r91-ledger-wrap.txt").read_text(encoding="utf-8").split("\n")
if WRAPPED and WRAPPED[-1] == "":
    WRAPPED.pop()
LINES_READ = c.fact(lines_read=len(WRAPPED), lines_nonempty=sum(1 for row in WRAPPED if row.strip()))["lines_read"]
NONEMPTY = sum(1 for row in WRAPPED if row.strip())
assert (LINES_READ, NONEMPTY) == (474, 397), (LINES_READ, NONEMPTY)
SPEC_LINE = c.fact(spec_line=next(n for n, line in enumerate((repo / "docs" / "PRODUCT_SPEC_V1.md").read_text(encoding="utf-8").split("\n"), 1) if line.startswith("| MKT-14 |")))["spec_line"]

# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [90, 89, 1, 17, 0, 24], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5), sched.group(8)) == ("11", "12", "98", "97"), (sched and sched.groups())
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
RUN = values[0] + 1
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, review_no=int(sched.group(3)), next_review_no=int(sched.group(4)), next_review_run=int(sched.group(5)),
           next_r32=int(sched.group(8)), since8=values[4], counters=values)
assert (N["review_no"], N["next_review_no"], N["next_review_run"], N["next_r32"]) == (11, 12, 98, 97), N
items_before = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tb = Counter(r.rstrip().split("|")[-2].strip() for r in items_before)
blocked = [r.split("|")[1].strip() for r in items_before if r.rstrip().endswith("| BLOCKED-OWNER |")]
assert (len(items_before), tb["DONE"], tb["OPEN"], tb["IN_PROGRESS"], tb["BLOCKED-OWNER"], blocked) == (62, 22, 36, 1, 3, ["AD-35", "AD-49", "AD-50"]), (len(items_before), tb, blocked)
c.items(len(items_before), tb["DONE"])
c.fact(tally_before=dict(tb))
# Scheduled activations that arrived while this run held the lock are folded into the counter of runs without a lock (as runs 88 and 90 did).
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
tally_delta = len(tally_lines) - folded_before
assert tally_delta >= 0 and values[3] == folded_before and all(re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d BUSY AD-57$", line) for line in tally_lines[folded_before:]), (len(tally_lines), folded_before, values[3])
c.fact(tally_before_lines=folded_before, tally_after_lines=len(tally_lines), tally_delta=tally_delta)
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
assert (EN, ST) == (1, "active"), APPF
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + tally_delta, values[4] + 1, values[5] + 1]
c.fact(new_counters=NEW_COUNTERS)

# --- the AD-57 sheet (ledger section 8): six fields grow by what this run measured, then the sheet moves to archive part E --------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)]
FIELDS = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): c.rows[i] for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
trust_text(*FIELDS.values())
c.brief(HEADING, "5. Current baseline commit", f"Lúc đóng (lượt {AT} ngày {DAY}): tệp hoàn tất ở `{CODE}` và `{FIXDOC}`; mã không đổi kể từ `{FLOOR}` (commit của sàn bộ mặc định).")
c.brief(HEADING, "6. Scope", f"Tiến độ lượt {AT} ngày {DAY}: tài liệu module `{DOC}` ({DOC_SECTIONS} mục theo `docs/PR16-ONBOARDING.md`), dòng SAA-09 ở hai tệp trạng thái, rà trường 10 bằng lệnh và đóng hạng mục.")
c.brief(HEADING, "10. Acceptance criteria",
        f"Đối chiếu lúc đóng lượt {AT} ngày {DAY} (`{FIXDOC}`): {CROSS_OK}/{CROSS_TOTAL} kiểm đối chiếu với tệp phép thử đạt (chuỗi nghiệm thu, phép thử âm, cờ tính năng, tài liệu {DOC_SECTIONS} mục, dòng SAA-09); "
        f"chạy lại ba tệp hỗ trợ: SQLite {SQL[1]} đạt, {SQL[2]} bỏ qua; PostgreSQL lab {LAB[1]} đạt; hành trình Chromium {JOUR[1]} đạt; ruff đạt. Đóng ở mức L3 trong lab.")
c.brief(HEADING, "11. Test requirements",
        f"Kết quả lượt {RUN} (chỉ tài liệu; mã không đổi kể từ `{FLOOR}` nên không chạy lại bộ mặc định, sàn giữ {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, {SUBTESTS} subtest): "
        f"SQLite {SQL[1]} đạt, {SQL[2]} bỏ qua ({SECS['sql_s']} s); PostgreSQL lab {LAB[1]} đạt ({SECS['lab_s']} s); hành trình `browser_support_ops.py` {JOUR[1]} đạt ({SECS['jour_s']} s), `browser_support_desk.py` {DESK[1]} đạt ({SECS['desk_s']} s); ruff đạt; fingerprint `{FP12}` không đổi.")
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-57e-sqlite.log`, `AD-57e-lab.log`, `AD-57e-journey.log`, `AD-57e-journey-desk.log`, `AD-57e-ruff.log`, `AD-57e-shape.log`; "
        f"`$W/evidence/AD-57/closing-facts-91.json`, `crosscheck-91.txt`, `docnames-91.txt`, `summary-lines-91.txt`; công cụ `$W/tmp/r91_names.py`, `r91_rows.py`, `r91_crosscheck.py`, `r91_docnames.py`, `r91.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: `{ITEM}` đóng ở mức L3 trong lab (phiếu, kết quả và thách thức phản biện chuyển sang lưu trữ phần E); lượt {N['next_run']} lấy khóa bằng mã `{NEXT}` và mở hạng mục bằng phiếu 15 trường ở mục 8 trước khi viết mã.")
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
assert GROWN["10"] <= 700 and GROWN["11"] <= 500 and max(GROWN.values()) <= 900, GROWN

sheet = list(c.rows[start:end])
while sheet and sheet[-1] == "":
    sheet.pop()
assert len(sheet) == 23 and sheet[6] == "| Trường | Nội dung |" and sheet[22].startswith("| 15. Stop, rollback, handoff |"), (len(sheet), sheet[6], sheet[-1][:40])
assert c.rows[start - 1] == "" and c.rows[end - 1] == "" and c.rows[end].startswith("## 9. Milestone hiện tại và tiêu chí")
trust_text(*sheet)
del c.rows[start:end]

OPENED = c.fact(opened=git_text("log", "--format=%h", "-S", HEADING, "--", "docs/AMC-AUTO-DEV-LEDGER.md").splitlines()[-1])["opened"]
assert OPENED == F88["prev"], (OPENED, F88["prev"])
CLOSING = (
    f"Đóng ở lượt định kỳ {AT} ngày {DAY}. Mức đạt: L3 trong lab (tích hợp đã xác minh trong lab: pytest trên SQLite và PostgreSQL lab, hành trình Chromium trên máy chủ cục bộ, kiểm kê mã định danh và kiểm tra đột biến); "
    f"không phải đánh giá bảo mật độc lập và không phải nghiệm thu nghiệp vụ L4. Phiếu mở ở commit `{OPENED}`; phần ghi sổ ở commit của dòng lượt cùng tên.")
RESULT = (
    "**Kết quả.** Đóng ở mức L3 trong lab sau năm lượt của hạng mục (lượt " + str(R[0]) + " mở phiếu `" + OPENED + "`, lượt " + str(R[1]) + " mã phần một `" + PART1 + "`, lượt " + str(R[2]) + " mã phần hai `" + PART2
    + "`, lượt " + str(R[3]) + " giao diện `" + UI + "` và phép thử cửa sổ dấu giờ của bộ nhận webhook `" + FLOOR + "`, lượt " + str(RUN) + " tài liệu `" + CODE + "` và `" + FIXDOC + "`). "
    "(1) Trung tâm trợ giúp: bài viết theo tenant (`support_articles`, `slug` duy nhất, `audience` là `staff_only` hoặc `client_visible`, `draft` → `published` → `archived`); người liên hệ của khách chỉ đọc bài đã xuất bản và hiện với khách. "
    "(2) Phiếu hỗ trợ (`support_tickets`, `support_ticket_replies`): khách mở phiếu cho khách của mình; nhân viên giao, bắt đầu, trả lời công khai hoặc bằng ghi chú `staff_only`, giải quyết, đóng; khách trả lời công khai và mở lại phiếu đã giải quyết; nâng cấp thành sự cố của `AD-06` idempotent. "
    "(3) Cờ tính năng theo tenant (`support_feature_flags`, `support_feature_flag_events`): `admin` và `owner` lập và đảo kèm `reason` và `expected_version`, lịch sử chỉ thêm. "
    f"(4) Phép thử: `tests/test_support_ops.py` ({FUNCS['tests/test_support_ops.py']} hàm), `tests/test_support_flags.py` ({FUNCS['tests/test_support_flags.py']} hàm), `tests/test_support_desk.py` ({FUNCS['tests/test_support_desk.py']} hàm, cổng khởi động theo dòng phiên bản) và `tests/browser_support_ops.py` ({FUNCS['tests/browser_support_ops.py']} hàm); đột biến phần một {MUT[1]}/{MUT[0]} bị bắt, phần hai {MUT[2]}/{MUT[2]}. "
    "(5) Giao diện `#/support-ops` (`app/static/support-ops.js`): ba thẻ theo vai, kiểm ở 1440 px, 820 px và 390 px, sáng và tối, bằng bàn phím. "
    f"(6) Lượt đóng: `{DOC}` ({DOC_SECTIONS} mục, {NAMES_OK}/{NAMES_TOTAL} tên trong tài liệu đối chiếu với mã bằng script), dòng SAA-09 ở `{STATUS[0]}` và `{STATUS[1]}`; đối chiếu trường 10 bằng lệnh: {CROSS_OK}/{CROSS_TOTAL} kiểm đạt; "
    f"chạy lại ba tệp hỗ trợ: SQLite {SQL[1]} đạt, {SQL[2]} bỏ qua; PostgreSQL lab {LAB[1]} đạt; hành trình Chromium {JOUR[1]} đạt; ruff đạt; fingerprint `{FP12}` ({len(KEYS)} khóa) không đổi. "
    f"Bộ mặc định giữ sàn đo trên `{FLOOR}` ({COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, {SUBTESTS} subtest) vì mã không đổi kể từ commit đó.")
CHALLENGE = (
    "**Thách thức dành cho người phản biện.** (1) Một mô hình, một phiên viết mã, phép thử, hành trình và tài liệu; chưa có người phản biện độc lập; «L3 trong lab» chỉ chứng minh tích hợp trong lab, không phải nghiệm thu nghiệp vụ L4 và không phải đánh giá bảo mật độc lập. "
    "(2) Cờ tính năng mới là cấu hình được lưu theo tenant kèm lịch sử thay đổi: chưa có mã sản phẩm nào đọc một cờ, nên giá trị thực tế của phần này chưa được chứng minh. "
    "(3) Ô «Nhân viên phụ trách» chỉ liệt kê người đã xuất hiện trong các phiếu đang tải vì chưa có API danh sách thành viên; giao người ngoài danh sách đó phải gọi API trực tiếp. "
    "(4) Bộ mặc định chạy trên SQLite và không chứa hành trình Chromium (AD-38); bộ có PostgreSQL chạy trọn lần cuối ở cây `3f627c5` trước `AD-58` và `AD-57`; từ đó chỉ nhánh lab của các tệp bị đụng được chạy. "
    "(5) Phần còn lại của SAA-09 chưa làm và chưa có hạng mục riêng: thông báo khi vỡ hạn, cấu hình model, connector, giá nội bộ; mức SLA cam kết theo gói và người được xác nhận điều kiện khôi phục ở tenant chỉ có một nhân viên chờ chủ dự án. "
    f"(6) Sổ của lượt {RUN} do một tác tử chỉ đọc đọc thay phiên chính (bối cảnh của phiên không đủ giữ trọn sổ); tài liệu module viết ở lượt đóng nên mọi số đo trong đó tra lại từ mã và tệp bằng chứng ở `$W/evidence/AD-57/`, không phải từ trí nhớ.")
f_idx = next(n for n, line in enumerate(c.arows) if line.startswith("## F. Kiểm chứng lịch tự động"))
assert c.arows[f_idx - 1] == "" and c.arows[f_idx - 2].startswith("**Thách thức dành cho người phản biện.**")
assert not any(line.startswith(f"### {ITEM} ") for line in c.arows)
e_idx = next(n for n, line in enumerate(c.arows) if line.startswith("## E. Phiếu của hạng mục đã đóng"))
assert e_idx < f_idx and any(line.startswith("### AD-58 ") for n, line in enumerate(c.arows) if e_idx < n < f_idx)
BLOCK = [sheet[0], "", CLOSING, "", sheet[2], "", sheet[4], "", *sheet[6:], "", RESULT, "", CHALLENGE]
c.arows[f_idx - 1:f_idx - 1] = BLOCK
c.fact(block=len(BLOCK))

# --- archive: journal, one decision, one measurement ------------------------------------------------------------------------------------
c.journal(
    f"| 2026-12-14, {LOCK} đến {AT} | {ITEM} | Đóng `{ITEM}` ở mức L3 trong lab bằng lượt chỉ có tài liệu (`{CODE}`, `{FIXDOC}`): viết `{DOC}` theo {DOC_SECTIONS} mục của `docs/PR16-ONBOARDING.md` (mức L3 trong lab, phần chưa làm, câu hỏi chờ chủ dự án; {NAMES_OK}/{NAMES_TOTAL} tên trong tài liệu đối chiếu với mã bằng script), cập nhật dòng SAA-09 ở `{STATUS[0]}` và `{STATUS[1]}`. "
    f"Rà từng tiêu chí trường 10 bằng lệnh đối chiếu với tệp phép thử ({CROSS_OK}/{CROSS_TOTAL} kiểm đạt). Chạy lại `{TESTS[0]}` + `{TESTS[1]}` + `{TESTS[2]}`: SQLite {SQL[1]} đạt, {SQL[2]} bỏ qua; PostgreSQL lab {LAB[1]} đạt; hành trình Chromium `tests/browser_support_ops.py` {JOUR[1]} đạt và `tests/browser_support_desk.py` {DESK[1]} đạt; ruff đạt. "
    f"Bộ mặc định không chạy lại ở lượt này vì mã không đổi kể từ `{FLOOR}` (commit của sàn: {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, {SUBTESTS} subtest). Không gọi mô hình; fingerprint `{FP12}` không đổi. "
    f"Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt ({GAP} phút sau khi lượt trước nhả khóa). Sổ do một tác tử chỉ đọc đọc thay phiên chính, trọn {LINES_READ} dòng bọc ({NONEMPTY} dòng không trống). "
    f"| `{CODE}`, `{FIXDOC}` (tài liệu) và commit sổ của lượt này | chạy lại ba tệp hỗ trợ: SQLite {SQL[1]} đạt, {SQL[2]} bỏ qua, PostgreSQL lab {LAB[1]} đạt; hai hành trình Chromium đạt; ruff đạt; `$W/evidence/AD-57/crosscheck-91.txt`, `docnames-91.txt`, `closing-facts-91.json`; `$W/logs/AD-57e-*` (không kể tệp chứa token) "
    f"| Lượt {N['next_run']}: mở `{NEXT}` bằng phiếu 15 trường ở mục 8 trước khi viết mã |")
c.decision(
    f"| {DAY} | Đóng `{ITEM}` ở mức L3 trong lab sau năm lượt: tài liệu module `{DOC}`, dòng SAA-09 ở hai tệp trạng thái và đối chiếu trường 10 bằng lệnh (`{CODE}`, `{FIXDOC}`) "
    f"| Mọi tiêu chí trường 10 đã đạt và được đối chiếu lại bằng lệnh với tệp phép thử ({CROSS_OK}/{CROSS_TOTAL}); ba tệp hỗ trợ chạy lại xanh trên SQLite và PostgreSQL lab, hai hành trình Chromium xanh, trên cùng mã với commit của sàn bộ mặc định (`{FLOOR}`); phần ngoài sandbox (cấu hình model, connector, giá nội bộ, mức SLA cam kết) thuộc quyền chủ dự án nên không giữ hạng mục mở thêm "
    f"| Giữ `{ITEM}` mở thêm một lượt chỉ để chạy lại toàn bộ bộ có PostgreSQL (mã không đổi kể từ sàn ở `{FLOOR}`; bộ đầy đủ chạy lại khi kết thúc giai đoạn, như ghi ở `AD-58`); viết lại các số đo của các lượt trước vào tài liệu thay vì dẫn tới tệp bằng chứng "
    "| Cờ tính năng chưa có mã sản phẩm nào đọc; ô chọn người phụ trách chưa có API danh sách thành viên; thông báo khi vỡ hạn chưa có hạng mục riêng; một mô hình, một phiên, chưa có người phản biện độc lập | Vòng tự động |")
c.measure(
    f"| Ba tệp hỗ trợ và hai hành trình của `{ITEM}`, cây `{FIXDOC}` (chỉ tài liệu khác `{FLOOR}`), lượt {AT} ngày {DAY} | SQLite: {SQL[1]} đạt, {SQL[2]} bỏ qua ({SECS['sql_s']} s). PostgreSQL lab (`AMC_TEST_PG=1`, `--tb=short`): {LAB[1]} đạt ({SECS['lab_s']} s). "
    f"Chromium: `tests/browser_support_ops.py` {JOUR[1]} đạt ({SECS['jour_s']} s), `tests/browser_support_desk.py` {DESK[1]} đạt ({SECS['desk_s']} s). Ruff đạt. Đối chiếu trường 10 bằng lệnh: {CROSS_OK}/{CROSS_TOTAL} kiểm đạt. Tên trong tài liệu đối chiếu với mã: {NAMES_OK}/{NAMES_TOTAL}. "
    f"Bộ mặc định không chạy lại ở lượt này (mã không đổi kể từ `{FLOOR}`; sàn {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, {SUBTESTS} subtest). Fingerprint runtime `{FP12}` ({len(KEYS)} khóa) không đổi |")

# --- the ledger: sections 7, 9, 11, 12, 0 ----------------------------------------------------------------------------------------------
c.swap(f"| {ITEM} |",
       f"lượt {values[0]} giao diện `#/support-ops` với hành trình Chromium (`{UI}`); còn tài liệu `{DOC}`, cập nhật SAA-09 và đóng L3 | IN_PROGRESS |",
       f"lượt {values[0]} giao diện `#/support-ops` với hành trình Chromium (`{UI}`); lượt {RUN} ({AT} ngày {DAY}): tài liệu `{DOC}`, dòng SAA-09 (`{CODE}`, `{FIXDOC}`); đóng ở mức L3 trong lab, phiếu và thách thức phản biện ở lưu trữ phần E | DONE |")
items_after = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items_after)
DONE = tally["DONE"]
assert (len(items_after), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 23, 36, 0, 3), (len(items_after), tally)
c.items(len(items_after), DONE)
c.fact(tally=dict(tally))
c.replace("| Hạng mục của vòng tự động |",
          f"| Hạng mục của vòng tự động | {len(items_after)} hạng mục (AD-00 đến AD-61): DONE {DONE}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} ({', '.join(blocked)}; chờ chủ dự án) |")
M3 = "**M3 chốt lúc 01:00 ngày"
trust_text(c.rows[c._line(M3)])
c.swap(M3, "việc hiện tại là AD-57 (phần ngoài tín hiệu nghiệm thu của SAA-09), rồi AD-60, AD-59.",
       f"`{ITEM}` (trung tâm trợ giúp, phiếu hỗ trợ và cờ tính năng của SAA-09) đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY}; việc hiện tại là {NEXT} (phần ngoài tín hiệu nghiệm thu của MKT-14), rồi AD-59.")
c.swap("| Giai đoạn |", "việc hiện tại là AD-57, rồi AD-60, AD-59; phần còn lại của M2 chờ chủ dự án",
       f"`{ITEM}` (trung tâm trợ giúp, phiếu hỗ trợ nối sự cố và cờ tính năng trong sandbox của SAA-09) đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY}; việc hiện tại là {NEXT}, rồi AD-59; phần còn lại của M2 chờ chủ dự án")
S11 = "| SAA-09 ở sandbox (AD-06)"
assert c.rows[c._line(S11)].count("phần còn lại của module (help center, ticket, thông báo khi vỡ hạn, feature flag) thuộc AD-57; hạng mục AD-06 đóng ở mức L3 trong lab") == 1
c.swap(S11, "phần còn lại của module (help center, ticket, thông báo khi vỡ hạn, feature flag) thuộc AD-57; hạng mục AD-06 đóng ở mức L3 trong lab",
       f"help center, ticket và feature flag đã có ở hạng mục `{ITEM}` (đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY}), hạng mục AD-06 đóng ở mức L3 trong lab; thông báo khi vỡ hạn chưa có hạng mục riêng, chờ chủ dự án xếp")

c.counters(*NEW_COUNTERS, review_note)
CHECKED = re.search(r"\(lần kiểm gần nhất (\d\d/\d\d/\d{4}) lúc (\d\d:\d\d)\)", lich)
OPENED_AT = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) \(lượt này mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt (\d+) nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ (hai|ba) liên tiếp báo hoạt động trở lại\.", lich)
COUNTS = re.search(r"[.;] ([A-Za-zÀ-Ỹà-ỹ ]+?) lượt định kỳ có khóa tính đến lượt này; trong đó ([A-Za-zÀ-Ỹà-ỹ ]+?) lượt có tiến triển", lich)
assert CHECKED and OPENED_AT and COUNTS and (OPENED_AT.group(2), OPENED_AT.group(5), OPENED_AT.group(7)) == (str(values[0]), str(values[0] - 1), "hai"), (CHECKED and CHECKED.groups(), OPENED_AT and OPENED_AT.groups())
assert (COUNTS.group(1).lower(), COUNTS.group(2)) == (words(values[0]), words(values[1])), (COUNTS.groups(), words(values[0]), words(values[1]))
COUNTS_OLD = f"{COUNTS.group(1)} lượt định kỳ có khóa tính đến lượt này; trong đó {COUNTS.group(2)} lượt có tiến triển"
for old, new in (
        (CHECKED.group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (OPENED_AT.group(0), OPENED_AT.group(0).replace(f"ở đầu lượt {values[0]} (", f"ở đầu lượt {RUN} (").replace(f"lượt này mở lúc {OPENED_AT.group(3)}, {OPENED_AT.group(4)} phút sau khi lượt {OPENED_AT.group(5)} nhả khóa lúc {OPENED_AT.group(6)}", f"lượt này mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}").replace("lượt thứ hai liên tiếp", "lượt thứ ba liên tiếp")),
        (COUNTS_OLD, f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển")):
    c.swap("| Lịch |", old, new)
NOLOCK = re.search(r"[.;] ([A-Za-zÀ-Ỹà-ỹ ]+?) lượt không có khóa;", lich)
assert NOLOCK and NOLOCK.group(1) == words(values[3]), (NOLOCK and NOLOCK.groups(), words(values[3]))
c.swap("| Lịch |", f"{NOLOCK.group(1)} lượt không có khóa;", f"{words(NEW_COUNTERS[3])} lượt không có khóa;")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-14, {LOCK} đến {AT}: `{ITEM}` (đóng ở mức L3 trong lab), không gọi mô hình. Việc của hạng mục: tài liệu module `{DOC}` theo {DOC_SECTIONS} mục của `docs/PR16-ONBOARDING.md`, dòng SAA-09 ở `{STATUS[0]}` và `{STATUS[1]}` (`{CODE}`, `{FIXDOC}`); "
    f"rà từng tiêu chí trường 10 bằng lệnh đối chiếu với tệp phép thử ({CROSS_OK}/{CROSS_TOTAL} kiểm đạt); chạy lại ba tệp hỗ trợ: SQLite {SQL[1]} đạt, {SQL[2]} bỏ qua; PostgreSQL lab {LAB[1]} đạt; hành trình Chromium `tests/browser_support_ops.py` {JOUR[1]} đạt và `tests/browser_support_desk.py` {DESK[1]} đạt. "
    f"Bộ mặc định không chạy lại ở lượt này vì mã không đổi kể từ `{FLOOR}` (sàn {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, {SUBTESTS} subtest); ruff đạt; fingerprint `{FP12}` không đổi. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | Không còn hạng mục IN_PROGRESS: `{ITEM}` (phần ngoài tín hiệu nghiệm thu của SAA-09 trong sandbox: trung tâm trợ giúp, phiếu hỗ trợ nối sự cố `AD-06`, cờ tính năng theo tenant, trang `#/support-ops`) đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY} (`{CODE}`, `{FIXDOC}`; phiếu, kết quả và thách thức phản biện ở lưu trữ phần E). "
    f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{NEXT}` và mở hạng mục bằng phiếu 15 trường ở mục 8 trước khi viết mã, theo dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
trust_text(vk)
c.swap(VK, "`AD-59` và `AD-60` (phần ngoài tín hiệu nghiệm thu của hai module) còn mở; `AD-57` đang làm;",
       f"`AD-59` và `AD-60` (phần ngoài tín hiệu nghiệm thu của hai module) còn mở; `{ITEM}` đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY};")
TAILOLD = re.search(r"Việc kế: lượt 91 lấy khóa bằng mã `AD-57` và làm phần còn lại để đóng: .*?`AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi\.", vk)
assert TAILOLD and vk.count("Việc kế: lượt 91 lấy khóa bằng mã") == 1, "tail missing"
c.swap(VK, TAILOLD.group(0),
       f"`{ITEM}` hoàn tất ở `{CODE}` và `{FIXDOC}` (tài liệu `{DOC}`, dòng SAA-09) và đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY} (phiếu ở lưu trữ phần E). Việc kế: mở `{NEXT}` bằng phiếu 15 trường ở mục 8 trước khi viết mã, rồi AD-59 theo review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi.")
MODEL_OLD = "`$W/tmp/r90.py` cho lượt có review 8 kèm giao diện của hạng mục (review viết theo số của script, hành trình Chromium, sàn không đổi số), "
MODEL_NEW = "`$W/tmp/r91.py` cho lượt đóng hạng mục chỉ bằng tài liệu (tên lấy bằng script từ mã, đối chiếu trường 10 bằng lệnh, chạy lại nhánh lab và hành trình, không chạy lại bộ mặc định khi mã không đổi), " + MODEL_OLD
assert vk.count(MODEL_OLD) == 1, vk.count(MODEL_OLD)
c.swap(VK, MODEL_OLD, MODEL_NEW)
kt = c.rows[c._line("| Kiểm thử |")]
trust_text(kt)
KPOINTER = "trường 11 của phiếu AD-57 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19, AD-56 và AD-58, nay ở lưu trữ phần E"
assert kt.count(KPOINTER) == 1, kt[:260]
c.swap("| Kiểm thử |", KPOINTER, "trường 11 của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19, AD-56, AD-57 và AD-58, nay ở lưu trữ phần E")
knext = c.rows[c._line("| Kế tiếp |")]
tailtxt = knext.rstrip()
assert tailtxt.endswith(" |")
LASTSEG = tailtxt[:-2].rsplit("; ", 1)[1]
assert LASTSEG.startswith(f"Lượt {values[0]} ("), LASTSEG
c.tail("| Kế tiếp |", LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): tài liệu `{DOC}`, dòng SAA-09 và đóng AD-57 ở mức L3 trong lab (`{CODE}`, `{FIXDOC}`)")

k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
MIDDLE = "".join((
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{NEXT}` (không còn hạng mục IN_PROGRESS; `{ITEM}` đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY}) và mở `{NEXT}` (phần ngoài tín hiệu nghiệm thu của MKT-14 trong sandbox: nghiên cứu và chọn KOL, media list, thông cáo báo chí, thư liên hệ, mẫu phát ngôn và kiểm «giữ đúng phạm vi», hợp đồng, giá và thù lao KOL, hậu cần sự kiện, đo lường; nối lượt «bàn giao» của brief vào đường bàn giao hay đường điều phối thật — chia phần rõ ràng, ưu tiên phần có giá trị thực tế và không đụng bí mật hay quyền ngoài, không liên hệ KOL hay báo chí thật, không chi tiền) "
    f"bằng phiếu 15 trường ở mục 8 TRƯỚC khi viết mã cùng quyết định thiết kế ở lưu trữ phần B (mẫu `$W/tmp/r87.py` và `$W/tmp/r80.py`; trường 4 dẫn `docs/PRODUCT_SPEC_V1.md` dòng {SPEC_LINE} (MKT-14), `docs/AMC-WORK-BREAKDOWN.md` và phiếu `AD-09` ở lưu trữ phần E; giữ nguyên các câu hỏi chủ dự án). ",
    f"Giữ quy định review lần thứ {N['review_no']}: tối đa 700 ký tự ở trường 10 và 500 ký tự ở trường 11 mỗi lượt; đối chiếu trường 10 và trường 11 với tệp phép thử bằng lệnh trước khi viết «Chưa làm»; chỉ ghi «có lỗi» sau khi phép thử đỏ trên mã cũ. ",
    f"Sau `{NEXT}`: AD-59 (review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án); `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. Lần review 8 kế (lần thứ {N['next_review_no']}) ở đầu lượt {N['next_review_run']}, lần rà 32 kế ở đầu lượt {N['next_r32']}. ",
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). ",
    f"Bắt đầu bằng: dòng `| {NEXT} |` ở mục 7, `docs/PRODUCT_SPEC_V1.md` (dòng MKT-14), `docs/AMC-WORK-BREAKDOWN.md` (MKT-14), `docs/PR16-ONBOARDING.md` và `docs/AMC-AUTO-DEV-ARCHIVE.md` phần E (phiếu `AD-09`). Việc dang: không có mã dở; cây sạch sau commit ghi sổ. ",
    ))
REST = CP[a1:]
SCHEDOLD = re.search(r"Lịch: ứng dụng báo `enabled` \d, `\w+` ở đầu lượt (\d+) và lượt (\d+) \(sau chuỗi 15 lượt 74\.\.88 báo tạm dừng\); tiếp tục kiểm bằng `automation_check\.py` ở đầu lượt (\d+), không tự tạo lịch mới\.", REST)
assert SCHEDOLD and [SCHEDOLD.group(n) for n in (1, 2, 3)] == [str(values[0] - 1), str(values[0]), str(RUN)], (SCHEDOLD and SCHEDOLD.groups())
assert REST.count(MODEL_OLD) == 1, REST.count(MODEL_OLD)
REST = REST.replace(SCHEDOLD.group(0), (
    f"Lịch: ứng dụng báo `enabled` {EN}, `{ST}` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {N['next_run']}, không tự tạo lịch mới."))
REST = REST.replace(MODEL_OLD, MODEL_NEW)
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST

c.lesson(f"Khi đóng một hạng mục bằng tài liệu: lấy mọi tên trong tài liệu module bằng script từ mã (`r91_names.py`), rồi trước khi commit đối chiếu lại từng tên của tài liệu với repo bằng script (`r91_docnames.py`: lượt {RUN} tìm hai dạng danh sách phiên bản viết chưa đúng); lập kỳ vọng của script đối chiếu từ lần đếm thật, không gõ tay (lượt {RUN}: hai con số gõ tay sai, và mẫu kết quả giả định dấu `===` mà chế độ `-q` không in); `doc_shape_check.py` đọc `HEAD:<tệp>` nên tệp mới phải được kiểm sau commit. Lượt {RUN}.")
print(c.write())
if not DRY:
    facts = {"run": RUN, "at": AT, "day": DAY, "item": ITEM, "next": NEXT, "code": CODE, "docfix": FIXDOC, "prev": PREV, "opened": OPENED, "lock": LOCKFULL,
             "calls": CALLS, "app": APPF["app"], "counters_before": values, "counters_after": NEW_COUNTERS, "review": N,
             "sqlite": SQL, "lab": LAB, "journey": JOUR, "journey_desk": DESK, "cross": [CROSS_OK, CROSS_TOTAL], "names": [NAMES_OK, NAMES_TOTAL],
             "funcs": FUNCS, "doc_sections": DOC_SECTIONS, "floor_commit": FLOOR, "floor": [COLLECTED, PASSED, SKIPPED, SUBTESTS],
             "fingerprint": FP12, "fingerprint_count": len(KEYS), "items": {"total": len(items_after), "done": DONE, "tally": dict(tally)}, "gap": GAP,
             "prev_release": PREV_RELEASE, "grown": GROWN, "files": FILES, "insertions": ADDED, "lines_read": LINES_READ, "archive_block": len(BLOCK),
             "tally_delta": tally_delta, "tally_after": len(tally_lines)}
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts-91.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    (W / "logs" / "run-tally.folded").write_text(f"{len(tally_lines)}\n", encoding="utf-8")
    print("closing-facts written")
