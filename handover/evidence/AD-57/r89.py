"""Run 89: AD-57 part two code (tenant-scoped sandbox feature flags with mandatory reason, optimistic versioning and append-only
history) committed at 5058d5b (migration 003_feature_flags.sql v3, app/support_flags_models.py, app/support_flags.py, fingerprint
9e5565ce9e6b, SQLite/PG lab tests 26/26 + 4/4 mutations killed). Updates ledger & archive within review-10 caps (<=700/<=500).
Usage: r89.py <repo> <W> [--dry] [--provisional]"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
PROVISIONAL = "--provisional" in sys.argv[3:]
assert not (PROVISIONAL and not DRY), "provisional is only allowed with --dry"
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

PREFIX, PREV, CODE, ITEM = "AD-57c", "38f7ff7", "5058d5b", "AD-57"
EVIDENCE = W / "evidence" / "AD-57"
c = Closing(repo, W, DRY, "r89")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
FILES = [
    "app/main.py", "app/support_flags.py", "app/support_flags_models.py",
    "migrations/apply.py", "migrations/registry-runtime.lock.json", "migrations/support_contract.py",
    "migrations/support_desk/003_feature_flags.sql",
    "tests/test_support_desk.py", "tests/test_support_flags.py", "tests/test_support_ops.py",
]
c.fact(names=["AD-57", "AD-58", "AD-60", "AD-59", "AD-61", "AD-06", "AD-35", "AD-49", "SAA-09", "G-10"],
       tools=["r89.py", "r89_sheet.py", "r89_mutate.py", "003_feature_flags.sql", "PR16-ONBOARDING.md"],
       steps=[1, 2, 3, 4], status=[200, 201, 404, 409, 422, 42501, 55000])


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


# --- facts: Git, lock, model, automation, widths, inventory, tests, mutations, fingerprint, default suite --------------------------------
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
c.commits(PREV, {CODE: sorted(FILES)})
NUMSTAT = {row.split("\t")[2]: (int(row.split("\t")[0]), int(row.split("\t")[1])) for row in subprocess.run(
    ["git", "-C", str(repo), "show", "--numstat", "--format=", CODE], capture_output=True, text=True, check=True).stdout.strip().split("\n")}
ADDED = c.fact(insertions=sum(a for a, _ in NUMSTAT.values()), deletions=sum(d for _, d in NUMSTAT.values()), files=len(NUMSTAT))["insertions"]
assert len(NUMSTAT) == 10 and ADDED == 663, NUMSTAT
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-before.txt" if PROVISIONAL else f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-57b-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 360, GAP
assert "VERIFIED 11 varchar columns: SQL == ORM and all >= max code length; bad=0" in c.log(f"{PREFIX}-widths.log")
assert "1 passed" in c.log(f"{PREFIX}-inventory.log")
RED = verdict(f"{PREFIX}-red.log")
SQ = verdict(f"{PREFIX}-sqlite.log")
LAB = verdict(f"{PREFIX}-lab.log")
assert (RED[0], RED[2]) == ("3", "4") and (SQ[0], SQ[1], SQ[2]) == (None, "12", "14") and (LAB[0], LAB[1]) == (None, "26"), (RED, SQ, LAB)
MUT = c.log(f"{PREFIX}-mutate.log")
assert "RESULT: 4 of 4 mutations killed" in MUT and "only ledger open: True" in MUT, MUT[-300:]
MUTS = c.fact(mutations=4, killed=4, widths=11)["mutations"]
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log") and "RESULT: APPROVED" in c.log(f"{PREFIX}-rt-check-after.log")
assert "Migrations and releases are current." in c.log(f"{PREFIX}-lab-migrate.log")
assert "support_versions: [1, 2, 3]" in c.log(f"{PREFIX}-lab-versions.log")
APPEND_AT = c.fact(append_at=datetime.fromtimestamp((W / "logs" / f"{PREFIX}-rt-append.log").stat().st_mtime).strftime("%H:%M"))["append_at"]
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FP12 = c.fact(fingerprints=[KEYS[-1][:12], KEYS[-2][:12]], fingerprint_count=len(KEYS), prev_fp_count=len(KEYS) - 1)["fingerprints"][0]
assert len(KEYS) == 206 and KEYS[-1].startswith("9e5565ce9e6b") and KEYS[-2].startswith("96f3d6353682"), (len(KEYS), KEYS[-2:])
san = c.rows[c._line("| Sàn test |")]
trust_text(san)
HEAD = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \((.*)$", san)
OLDNUM = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail \(([\d,]+) s\)", HEAD.group(4))
assert HEAD and HEAD.group(3) == "7ec5e98" and OLDNUM, san[:240]
OLD = c.fact(old=[int(OLDNUM.group(n)) for n in (1, 2, 3)])["old"]
if PROVISIONAL:
    D = c.fact(provisional_default={"passed": 737, "skipped": 452, "subtests": 43, "seconds": "380.00", "exit": 0,
                                    "line": "737 passed, 452 skipped, 43 subtests passed in 380.00s"})["provisional_default"]
else:
    DT = c.log(f"{PREFIX}-default.log")
    assert DT.split("\n")[0] == f"tree {CODE} uncommitted=1" and DT.split("\n")[1] == "uncommitted files:  M docs/AMC-AUTO-DEV-LEDGER.md;", DT.split("\n")[:3]
    D = c.pytest_log(f"{PREFIX}-default.log")["pytest"]
    assert D["exit"] == 0 and "ended" in DT, D
GROWTH = c.fact(growth=[D["passed"] - OLD[1], D["skipped"] - OLD[2]], collected=D["passed"] + D["skipped"])["growth"]
assert GROWTH == [3, 4] and D["passed"] + D["skipped"] == 1189 and D["subtests"] == 43, (D, OLD)
COLLECTED, PASSED, SKIPPED, SUBTESTS = D["passed"] + D["skipped"], D["passed"], D["skipped"], D["subtests"]
SECS = c.fact(seconds_comma=D["seconds"].replace(".", ","))["seconds_comma"]
LINES_READ = c.fact(lines_read=sum(1 for row in (W / "tmp" / "r89-ledger-wrap.txt").read_text(encoding="utf-8").split("\n") if row.strip()))["lines_read"]
T = c.fact(funcs=4, collected_file=7, flags_lab_passed=7, ops_lab_passed=11, desk_lab_passed=8,
           field10_cap=700, field11_cap=500, routes=4, tables=2, support_level=3, quote_level=4, lines_at_1=4, screen=[1440, 820, 390])

# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [88, 87, 1, 15, 6, 22], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5), sched.group(8)) == ("10", "11", "90", "97"), (sched and sched.groups())
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
RUN = values[0] + 1
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, review_no=int(sched.group(3)), next_review_no=int(sched.group(4)),
           next_review_run=int(sched.group(5)), next_r32=int(sched.group(8)), since8=values[4], counters=values, run_after_review=RUN + 2)
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 22, 36, 1, 3), (len(items), tally)
c.items(len(items), DONE)
c.fact(tally=dict(tally))
c.tally_folded()
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
assert (EN, ST) == (1, "active"), APPF
c.fact(enabled=EN, active_again=RUN)
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]

# --- AD-57 sheet update (measure vs HEAD so r89_sheet.py + r89.py obey review-10 caps <=700 field 10, <=500 field 11) --------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
OLD_LEDGER = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").splitlines()
oh = next(i for i, l in enumerate(OLD_LEDGER) if l.startswith(HEADING))
oe = next(i for i in range(oh + 1, len(OLD_LEDGER)) if OLD_LEDGER[i].startswith(("### ", "## ")))
OLD_FIELDS = {re.match(r"^\| (\d+)\. ", OLD_LEDGER[i]).group(1): OLD_LEDGER[i] for i in range(oh, oe) if re.match(r"^\| \d+\. ", OLD_LEDGER[i])}
FIELDS = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): c.rows[i] for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(FIELDS, key=int) == [str(n) for n in range(1, 16)] and "Phần hai (chốt trước mã ở lượt 89)" in FIELDS["8"]
trust_text(*FIELDS.values())
c.brief(HEADING, "9. Technical constraints",
        f"Lượt {RUN} (`{CODE}`): cài `migrations/support_desk/003_feature_flags.sql` (`amc_acl.support_versions=[1, 2, 3]`), `app/support_flags_models.py` (4 guard SQLite) và `app/support_flags.py` (4 route; `admin`/`owner` ghi kèm `reason` và `expected_version`, `viewer`/`editor` chỉ đọc, `client_viewer` nhận 404 và 0 dòng RLS).")
c.brief(HEADING, "10. Acceptance criteria",
        f"Tiến độ lượt {AT} ngày {DAY} (`{CODE}`): mã phần hai cờ tính năng đạt trọn trên SQLite và PostgreSQL lab (`admin`/`owner` lập & bật/tắt kèm `reason`, `viewer`/`editor` chỉ đọc, `client_viewer` 404 & 0 dòng RLS, chéo tenant 2 lần, lịch sử chỉ nhận thêm, chèn đối thủ + 4/4 đột biến bị bắt, cổng v3). Chưa làm: giao diện phần một & hai, hành trình Chromium, `docs/SUPPORT-OPERATIONS.md`, cập nhật SAA-09 và đóng L3.")
c.brief(HEADING, "11. Test requirements",
        f"Kết quả lượt {RUN}: `tests/test_support_flags.py` (4 hàm, 7 thu thập) + `test_support_ops.py` + `test_support_desk.py` đạt SQLite 12/14 bỏ qua và PostgreSQL lab 26/26; 4/4 đột biến bị bắt (`r89_mutate.py`); kiểm kê 1 đạt; 11 cột varchar đạt; bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, {SUBTESTS} subtest, +3/+4); ruff đạt; fingerprint `{FP12}`.")
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-57c-red.log`, `AD-57c-widths.log`, `AD-57c-inventory.log`, `AD-57c-sqlite.log`, `AD-57c-lab.log`, `AD-57c-mutate.log`, `AD-57c-ruff.log`, `AD-57c-default.log`; công cụ `$W/tmp/r89_sheet.py`, `r89_mutate.py`, `r89.py`, `r89_spotcheck.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: mã phần một (`7ec5e98`) và phần hai (`{CODE}`, `support_versions=[1, 2, 3]`) đều xanh; lượt {N['next_run']} mở bằng **review quản trị 8 lượt lần thứ {N['next_review_no']}** rồi dựng giao diện `#/support-ops` (trung tâm trợ giúp, phiếu hỗ trợ, cờ tính năng) với hành trình Chromium 1440/820/390 px sáng/tối bằng bàn phím (mở ảnh 390 px từng vai), viết `docs/SUPPORT-OPERATIONS.md`, cập nhật SAA-09 và đóng `AD-57` ở mức L3 trong lab.")
GROWN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) - len(OLD_FIELDS[re.match(r"^\| (\d+)\. ", c.rows[i]).group(1)])
         for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert GROWN["10"] <= T["field10_cap"] and GROWN["11"] <= T["field11_cap"], GROWN
c.fact(grown=GROWN)

# --- archive: 1 journal row + 2 measurement rows -----------------------------------------------------------------------------------------
c.journal(
    f"| 2026-12-14, {LOCK} đến {AT} | {ITEM} | Mã phần hai của AD-57 (cờ tính năng theo tenant trong sandbox `support_feature_flags` và lịch sử chỉ nhận thêm `support_feature_flag_events`, `{CODE}`, {ADDED} dòng thêm trong {len(NUMSTAT)} tệp). "
    f"Kiểm 11 cột varchar (0 hẹp), kiểm kê 1 đạt, SQLite 12 đạt / 14 bỏ qua, ghi fingerprint `{FP12}` (206 khóa) trước `auto_lab.py migrate`, PostgreSQL lab 26 đạt (`test_support_flags.py` 7 + `test_support_ops.py` 11 + `test_support_desk.py` 8), {MUTS}/{MUTS} đột biến bị bắt (`r89_mutate.py`), ruff đạt. "
    f"Bộ mặc định trên cây `{CODE}` (chỉ sổ điều hành chưa commit): {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, {SUBTESTS} subtest, {SECS} s), sàn tăng 3 đạt và 4 bỏ qua. Ứng dụng báo lịch trở lại `enabled` {EN}, `{ST}` ở đầu lượt (kết thúc chuỗi 15 lượt 74..88 báo tạm dừng; cách lượt trước {GAP} phút). Sổ do tác tử chỉ đọc đọc trọn ({LINES_READ} dòng bọc không trống). | `{CODE}` (mã phần hai, migration v3, phép thử, khóa runtime) và commit sổ của lượt này | `test_support_flags.py` + `test_support_ops.py` + `test_support_desk.py` SQLite 12/14 bỏ qua, lab 26/26; {MUTS}/{MUTS} đột biến; bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, {SUBTESTS} subtest); `$W/logs/AD-57c-*` | Lượt {N['next_run']}: review quản trị 8 lượt lần thứ 11, rồi giao diện `#/support-ops`, tài liệu `docs/SUPPORT-OPERATIONS.md`, cập nhật SAA-09 và đóng `AD-57` ở mức L3 trong lab |")
c.measure(
    f"| `tests/test_support_flags.py` + `tests/test_support_ops.py` + `tests/test_support_desk.py` trên SQLite và PostgreSQL lab (`AMC_TEST_PG=1`), cây `{CODE}`, lượt {AT} ngày {DAY}; kiểm kê, bề rộng và đột biến | PostgreSQL lab: 26 đạt, 0 bỏ qua, 0 lỗi ({LAB[4]} s — `test_support_flags.py` 7 đạt, `test_support_ops.py` 11 đạt, `test_support_desk.py` 8 đạt, 0 hồi quy); SQLite: 12 đạt, 14 bỏ qua ({SQ[4]} s). Lần cháy trước mã: 3 lỗi, 4 bỏ qua ({RED[4]} s). Kiểm kê mã định danh: 1 đạt; bề rộng 11 cột varchar: SQL khớp ORM, 0 cột quá hẹp. Đột biến `$W/tmp/r89_mutate.py`: 2 nhánh `except` trên PostgreSQL lab + 2 guard SQLite, {MUTS} trên {MUTS} bị bắt và hoàn nguyên |")
c.measure(
    f"| Bộ mặc định trên SQLite, cây `{CODE}` (chỉ sổ điều hành chưa commit: phần chốt trường 8 của lượt này), lượt {AT} ngày {DAY} | {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt ({SECS} s). Sàn tăng 3 đạt và 4 bỏ qua: `tests/test_support_flags.py` có 4 hàm, 7 thu thập (3 hàm dùng fixture `api` cho 3 đạt và 3 bỏ qua, 1 hàm chỉ PostgreSQL cho 1 bỏ qua). Ruff đạt. Fingerprint runtime mới `{FP12}` ({len(KEYS)} fingerprint trong tệp khóa sau `{KEYS[-2][:12]}` của lượt 88 ở mức 205), ghi trước `migrate` của lab (`amc_acl.support_versions=[1, 2, 3]`) |")

# --- ledger: section 7, counters, schedule, lab, previous run, item in progress, next work, floors, fingerprint, checkpoint --------------
c.swap(f"| {ITEM} |",
       "lượt 88: mã phần một (trung tâm trợ giúp, phiếu hỗ trợ nối sự cố AD-06, migration v2, 6 hàm phép thử, 6/7 đột biến, `7ec5e98`); còn phần hai cờ tính năng, giao diện, tài liệu và đóng L3 | IN_PROGRESS",
       f"lượt 88 mã phần một (`7ec5e98`); lượt {RUN} mã phần hai cờ tính năng (migration v3, 4 hàm phép thử, 4/4 đột biến, `{CODE}`); còn giao diện, tài liệu `docs/SUPPORT-OPERATIONS.md`, cập nhật SAA-09 và đóng L3 | IN_PROGRESS")
c.counters(*NEW_COUNTERS, review_note)
c.replace("| Lịch |", (
    f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']}). "
    f"Ứng dụng báo `enabled` {EN}, trạng thái `{ST}` ở đầu lượt {RUN} (lượt này mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), kết thúc chuỗi mười lăm lượt 74 đến 88 báo tạm dừng trong khi lượt vẫn tới. "
    f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển và một lượt có khóa mà không ra kết quả kiểm chứng (lượt 13:13 ngày 13/12/2026); {words(NEW_COUNTERS[3])} lượt không có khóa; "
    f"review 8 gần nhất ở đầu lượt 02:40 ngày 14/12/2026 (lần thứ 10), lần thứ 11 mở ở đầu lượt 90 (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt); lần rà 32 gần nhất ở đầu lượt 08:27 ngày 13/12/2026 (lần thứ hai), lần kế ở đầu lượt 97 |"))
LBOLD = "Đo ở lượt 05:04 ngày 14/12/2026: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; bốn dòng migration của thương mại, thanh toán, PR & Influence và bộ nhận webhook ở mức 1, dòng support desk ở mức 2, dòng báo giá và hợp đồng ở mức 4, đọc bằng lệnh từ các bảng phiên bản của lab)"
assert c.rows[c._line("| Lab |")].count(LBOLD) == 1
c.swap("| Lab |", LBOLD,
       f"Đo ở lượt {AT} ngày {DAY}: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; bốn dòng migration của thương mại, thanh toán, PR & Influence và bộ nhận webhook ở mức 1, dòng support desk ở mức 3, dòng báo giá và hợp đồng ở mức 4, đọc bằng lệnh từ các bảng phiên bản của lab)")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-14, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Mã phần hai (`{CODE}`): chốt trường 8 trước mã, thêm cờ tính năng theo tenant (`003_feature_flags.sql` mức 3, `app/support_flags.py`, `app/support_flags_models.py`, khóa lạc quan `expected_version`, `reason` bắt buộc, ẩn khỏi `client_viewer` ở API & RLS). "
    f"11 cột varchar khớp, kiểm kê 1 đạt, `test_support_flags.py` + `test_support_ops.py` + `test_support_desk.py`: SQLite 12 đạt / 14 bỏ qua, PostgreSQL lab 26 đạt; {MUTS}/{MUTS} đột biến bị bắt (`r89_mutate.py`). Bộ mặc định trên `{CODE}`: {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, {SUBTESTS} subtest đạt ({SECS} s), sàn tăng 3 đạt và 4 bỏ qua. Ruff đạt; fingerprint `{FP12}` ghi trước migrate. Ứng dụng báo lịch trở lại `enabled` {EN}, `{ST}` ở đầu lượt |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | `{ITEM}` đang làm (IN_PROGRESS): mã phần một (`7ec5e98`) và mã phần hai cờ tính năng (`{CODE}`, `support_versions=[1, 2, 3]`, 26/26 lab, 4/4 đột biến, lượt {AT} ngày {DAY}) đều hoàn tất; còn giao diện `#/support-ops` với hành trình Chromium 1440/820/390 px sáng/tối bằng bàn phím, tài liệu `docs/SUPPORT-OPERATIONS.md`, cập nhật SAA-09 và đóng ở mức L3 trong lab. "
    f"Quyết định thiết kế ở lưu trữ phần B. Việc kế: lượt {N['next_run']} mở bằng review quản trị 8 lượt lần thứ {N['next_review_no']} rồi làm giao diện và đóng `{ITEM}` ở mức L3 trong lab. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
TAILOLD = re.search(r"Việc kế: phần hai cờ tính năng \(`003_feature_flags\.sql` v3\) cùng giao diện, tài liệu `docs/SUPPORT-OPERATIONS\.md`, cập nhật SAA-09 và đóng `AD-57` ở mức L3 trong lab \(mã phần một ở `7ec5e98`\), rồi AD-60, AD-59 theo review 8 lần thứ \d+; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi\.", vk)
assert TAILOLD, "tail missing"
c.swap(VK, TAILOLD.group(0),
       f"Việc kế: lượt {N['next_run']} mở bằng review quản trị 8 lượt lần thứ {N['next_review_no']}, rồi giao diện `#/support-ops`, tài liệu `docs/SUPPORT-OPERATIONS.md`, cập nhật SAA-09 và đóng `AD-57` ở mức L3 trong lab (mã phần một ở `7ec5e98`, mã phần hai ở `{CODE}`), rồi AD-60, AD-59 theo review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi.")
c.replace("| Sàn test |", (
    f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DAY} trên cây `{CODE}` (mã phần hai của AD-57: `tests/test_support_flags.py` 4 hàm, 7 thu thập, 3 đạt, 4 bỏ qua; sổ điều hành của lượt chưa commit khi đo, không ảnh hưởng bộ thử): {COLLECTED} phép thử thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt ({SECS} s). So với sàn trước đó ({OLD[1]} đạt, {OLD[2]} bỏ qua): thêm {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua, đều do tệp phép thử mới (3 hàm dùng fixture `api` cho 3 đạt và 3 bỏ qua, 1 hàm chỉ lab cho 1 bỏ qua); không phép thử nào khác đổi trạng thái. Lý do ghi ở trường 11 của phiếu AD-57 ở mục 8. "
    f"Trước đó, lượt {HEAD.group(1)} ngày {HEAD.group(2)} trên cây sạch `{HEAD.group(3)}` ({HEAD.group(4)}"))
kt = c.rows[c._line("| Kiểm thử |")]
trust_text(kt)
KHEAD = re.search(r"Mặc định \d+ phép thử trên SQLite: \d+ đạt, \d+ bỏ qua, 0 lỗi, 0 xfail \(lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, cây `[0-9a-f]{7}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-57 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19, AD-56 và AD-58, nay ở lưu trữ phần E\)\.", kt)
assert KHEAD, kt[:240]
c.swap("| Kiểm thử |", KHEAD.group(0),
       f"Mặc định {COLLECTED} phép thử trên SQLite: {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt (lượt {AT} ngày {DAY}, cây `{CODE}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-57 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19, AD-56 và AD-58, nay ở lưu trữ phần E).")
fp = c.rows[c._line("| Fingerprint runtime |")]
trust_text(fp)
OLD_FP = re.search(r"fingerprint mới nhất `([0-9a-f]{12})` ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) ", fp)
assert OLD_FP and KEYS[-2][:12] == OLD_FP.group(1), (OLD_FP and OLD_FP.groups(), KEYS[-2][:12])
c.swap("| Fingerprint runtime |", f"fingerprint mới nhất `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}",
       f"fingerprint mới nhất `{FP12}` ghi ở lượt {APPEND_AT} ngày {DAY} sau khi thêm mã phần hai cờ tính năng của AD-57 (`app/support_flags.py`, `app/support_flags_models.py`, `app/main.py`, `migrations/support_desk/003_feature_flags.sql`, `migrations/apply.py`, `migrations/support_contract.py`), {len(KEYS)} fingerprint trong tệp khóa; trước đó fingerprint `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}")
c.swap("| Fingerprint runtime |", f"{len(KEYS) - 1} fingerprint trong tệp khóa;", f"{len(KEYS) - 1} fingerprint trong tệp khóa lúc đó;")
knext = c.rows[c._line("| Kế tiếp |")]
NEXTOLD = re.search(r"Lượt 88 \(\d\d:\d\d\): mã phần một của AD-57 \(trung tâm trợ giúp, phiếu hỗ trợ nối AD-06, migration v2, 6 hàm phép thử, 6/7 đột biến, `7ec5e98`\)", knext)
assert NEXTOLD and knext.rstrip().endswith(NEXTOLD.group(0) + " |"), knext[-240:]
c.tail("| Kế tiếp |", NEXTOLD.group(0), NEXTOLD.group(0) + f"; Lượt {RUN} ({AT}): mã phần hai cờ tính năng của AD-57 (migration v3, 4 hàm phép thử, 4/4 đột biến, `{CODE}`)")
k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
MIDDLE = (
    f"Việc ưu tiên: lượt {N['next_run']} mở bằng **review quản trị 8 lượt lần thứ {N['next_review_no']}** (mẫu `$W/tmp/r82.py`: lấy số đo bằng script cho cửa sổ 8 lượt từ lượt 82 đến lượt {RUN}, đặt lại bộ đếm review 8), rồi làm phần giao diện `#/support-ops` của `{ITEM}` (mã phần một ở `7ec5e98`, mã phần hai ở `{CODE}`, `support_versions=[1, 2, 3]`): "
    "(1) màn hình riêng `#/support-ops` (`app/static/support-ops.js`, `.css` và định tuyến `app.js`/`screens.js`/`index.html` — giữ nguyên `#/support` và `tests/browser_support.py` của AD-06!) với 3 phân khu: Trung tâm trợ giúp (nhân viên lập/sửa/xuất bản/lưu trữ; khách chỉ thấy bài `published` `client_visible`), Phiếu hỗ trợ (mở phiếu, gán, phản hồi công khai/nội bộ ẩn với khách, giải quyết/mở lại/đóng, nâng cấp sang sự cố AD-06), và Cờ tính năng (ẩn hoàn toàn với khách, `admin`/`owner` lập & bật/tắt kèm `reason`); "
    "(2) hành trình Chromium `tests/browser_support_ops.py` (import `client` từ `tests/browser_c3_content_gate.py`; 1440/820/390 px, sáng và tối, đi hết bằng bàn phím; mở ảnh 390 px của từng vai trước khi commit); "
    f"(3) viết `docs/SUPPORT-OPERATIONS.md` theo mẫu 5 mục `docs/PR16-ONBOARDING.md`, cập nhật dòng SAA-09 ở `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md`, rà tiêu chí trường 10, viết «Thách thức dành cho người phản biện» và đóng `AD-57` ở mức L3 trong lab (nếu kịp lượt {N['next_run']}; nếu không thì tách đóng sang lượt {N['run_after_review']}). "
    f"Giữ quy định review lần thứ {N['next_review_no']}: tối đa {T['field10_cap']} ký tự ở trường 10 và {T['field11_cap']} ký tự ở trường 11 mỗi lượt. "
    f"Sau `AD-57`: AD-60, AD-59 (review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án); `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. Lần rà 32 kế ở đầu lượt {N['next_r32']}. "
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). "
    f"Bắt đầu bằng: review 8 lần thứ {N['next_review_no']} (script tổng hợp lượt 82 đến {RUN}), phiếu `{ITEM}` ở mục 8, `app/support_ops.py`, `app/support_flags.py`, `app/static/contract-desk.js`. Việc dang: không có mã dở; cây sạch sau commit ghi sổ. ")
REST = CP[a1:]
SCHEDOLD = re.search(r"Lịch: ở đầu mười lăm lượt [\d, và]+ liên tiếp ứng dụng báo `enabled` \d, `\w+` trong khi cả mười lăm lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt\. Đầu lượt \d+ nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm\.", REST)
assert SCHEDOLD, "schedule sentence missing"
REST = REST.replace(SCHEDOLD.group(0), (
    f"Lịch: ứng dụng đã báo trở lại `enabled` {EN}, `{ST}` ở đầu lượt {RUN} (kết thúc chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {N['next_run']}, không tự tạo lịch mới."))
REST = REST.replace("của support desk ở mức 2,", "của support desk ở mức 3,")
assert "của support desk ở mức 3," in REST
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST
print(c.write())
if not DRY:
    facts = {
        "run": RUN, "at": AT, "day": DAY, "item": ITEM, "code": CODE, "prev": PREV, "lock": LOCKFULL,
        "calls": CALLS, "app": APPF["app"], "counters_before": values, "counters_after": NEW_COUNTERS,
        "review": N, "default": D, "collected": COLLECTED, "red": RED, "sqlite": SQ, "lab": LAB,
        "mutations": MUTS, "widths": 11, "fingerprint": FP12, "fingerprint_before": KEYS[-2][:12],
        "fingerprint_count": len(KEYS), "append_at": APPEND_AT,
        "items": {"total": len(items), "done": DONE, "tally": dict(tally)}, "gap": GAP, "prev_release": PREV_RELEASE,
        "grown": GROWN, "files": sorted(FILES), "insertions": ADDED, "lines_read": LINES_READ,
    }
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts-89.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")
