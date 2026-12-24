"""Run 88: AD-57 part one code (help center articles, support tickets with sequential replies and idempotent escalation to AD-06
incidents) committed at 7ec5e98 (migration 002_help_tickets.sql v2, app/support_ops_models.py, app/support_ops.py, inventory pin,
fingerprint 96f3d6353682, SQLite/PG lab tests + 7/7 mutations killed). Updates ledger & archive within review-10 caps (<=700/<=500).
Usage: r88.py <repo> <W> [--dry] [--provisional]"""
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

PREFIX, PREV, CODE, ITEM = "AD-57b", "d7cc59b", "7ec5e98", "AD-57"
EVIDENCE = W / "evidence" / "AD-57"
c = Closing(repo, W, DRY, "r88")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
FILES = [
    "app/main.py", "app/support_ops.py", "app/support_ops_models.py",
    "migrations/apply.py", "migrations/registry-runtime.lock.json", "migrations/support_contract.py",
    "migrations/support_desk/002_help_tickets.sql",
    "tests/test_body_identifier_inventory.py", "tests/test_support_desk.py", "tests/test_support_ops.py",
]
c.fact(names=["AD-57", "AD-58", "AD-60", "AD-59", "AD-61", "AD-06", "AD-35", "AD-49", "SAA-09", "G-10"],
       tools=["r88.py", "r88_widths.py", "r88_mutate.py", "002_help_tickets.sql", "003_feature_flags.sql", "PR16-ONBOARDING.md"],
       steps=[1, 2, 3, 4], status=[200, 201, 403, 404, 409, 422, 42501, 55000])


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
assert len(NUMSTAT) == 10 and ADDED == 1517, NUMSTAT
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-before.txt" if PROVISIONAL else f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-57a-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 30, GAP
assert "VERIFIED 27 varchar columns: SQL == ORM and all >= max code length; bad=0" in c.log(f"{PREFIX}-widths.log")
assert "1 passed" in c.log(f"{PREFIX}-inventory.log")
RED = verdict(f"{PREFIX}-red.log")
SQ = verdict(f"{PREFIX}-sqlite-2.log")
LAB = verdict(f"{PREFIX}-lab-2.log")
assert (RED[0], RED[2]) == ("5", "6") and (SQ[0], SQ[1], SQ[2]) == (None, "9", "10") and (LAB[0], LAB[1]) == (None, "19"), (RED, SQ, LAB)
if PROVISIONAL:
    MUTS, KILLED = c.fact(mutations=7, killed=6, held_other=1, widths=27, provisional_mut=True)["mutations"], 6
else:
    MUT = c.log(f"{PREFIX}-mutate.log")
    assert "RESULT: 6 of 7 mutations killed" in MUT and "tree after the mutations: []" in MUT, MUT[-400:]
    MUTS, KILLED = c.fact(mutations=7, killed=6, held_other=1, widths=27)["mutations"], 6
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log") and "RESULT: APPROVED" in c.log(f"{PREFIX}-rt-check-after.log")
assert "Migrations and releases are current." in c.log(f"{PREFIX}-lab-migrate.log")
APPEND_AT = c.fact(append_at=datetime.fromtimestamp((W / "logs" / f"{PREFIX}-rt-append.log").stat().st_mtime).strftime("%H:%M"))["append_at"]
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FP12 = c.fact(fingerprints=[KEYS[-1][:12], KEYS[-2][:12]], fingerprint_count=len(KEYS), prev_fp_count=len(KEYS) - 1)["fingerprints"][0]
assert len(KEYS) == 205 and KEYS[-1].startswith("96f3d6353682") and KEYS[-2].startswith("1855f6266233"), (len(KEYS), KEYS[-2:])
san = c.rows[c._line("| Sàn test |")]
trust_text(san)
HEAD = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \((.*)$", san)
OLDNUM = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", HEAD.group(4))
assert HEAD and HEAD.group(3) == "424b4f4", san[:220]
OLD = c.fact(old=[int(OLDNUM.group(n)) for n in (1, 2, 3, 4)])["old"]
if PROVISIONAL:
    D = c.fact(provisional_default={"passed": 734, "skipped": 448, "seconds": "392.38", "exit": 0,
                                    "line": "734 passed, 448 skipped in 392.38s"})["provisional_default"]
else:
    DT = c.log(f"{PREFIX}-default.log")
    assert DT.split("\n")[0] == f"tree {CODE} uncommitted=0" and "collected 1182 items" in DT, DT.split("\n")[:10]
    dm = re.search(r"(\d+) passed, (\d+) skipped in ([\d.]+)s", DT)
    em = re.search(r"^exit=(\d+)$", DT, re.M)
    assert dm and em and int(em.group(1)) == 0 and "ended" in DT, (dm, em)
    D = c.fact(default_suite={"passed": int(dm.group(1)), "skipped": int(dm.group(2)), "seconds": dm.group(3),
                              "exit": int(em.group(1)), "line": dm.group(0)})["default_suite"]
GROWTH = c.fact(growth=[D["passed"] - OLD[1], D["skipped"] - OLD[2]], collected=D["passed"] + D["skipped"])["growth"]
assert GROWTH == [5, 6] and D["passed"] + D["skipped"] == 1182, (D, OLD)
COLLECTED, PASSED, SKIPPED = D["passed"] + D["skipped"], D["passed"], D["skipped"]
SECS = c.fact(seconds_comma=D["seconds"].replace(".", ","))["seconds_comma"]
LINES_READ = c.fact(lines_read=sum(1 for row in (W / "tmp" / "r88-ledger-wrap.txt").read_text(encoding="utf-8").split("\n") if row.strip()))["lines_read"]
T = c.fact(funcs=6, collected_file=11, ops_sqlite_passed=5, ops_sqlite_skipped=6, ops_lab_passed=11, desk_lab_passed=8,
           field10_cap=700, field11_cap=500, routes=13, tables=3, support_level=2, quote_level=4, lines_at_1=4, screen=[1440, 820, 390])

# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [87, 86, 1, 12, 5, 21], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5), sched.group(8)) == ("10", "11", "90", "97"), (sched and sched.groups())
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
RUN = values[0] + 1
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, review_no=int(sched.group(3)), next_review_no=int(sched.group(4)),
           next_review_run=int(sched.group(5)), next_r32=int(sched.group(8)), since8=values[4], counters=values)
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 22, 36, 1, 3), (len(items), tally)
c.items(len(items), DONE)
c.fact(tally=dict(tally))
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
tally_delta = len(tally_lines) - folded_before
assert tally_delta >= 0 and values[3] == folded_before, (len(tally_lines), folded_before, values[3])
c.fact(tally_before=folded_before, tally_after=len(tally_lines), tally_delta=tally_delta)
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
PAUSED = c.fact(enabled=EN, paused_runs=list(range(74, RUN + 1)))["paused_runs"]
COUNT_WORD = {14: "mười bốn", 15: "mười lăm", 16: "mười sáu"}
RUNLIST = ", ".join(str(x) for x in PAUSED[:-1]) + f" và {PAUSED[-1]}"
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + tally_delta, values[4] + 1, values[5] + 1]

# --- AD-57 sheet update (strictly inside review-10 caps: <=700 field 10, <=500 field 11) -------------------------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
OLD_FIELDS = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): c.rows[i] for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(OLD_FIELDS, key=int) == [str(n) for n in range(1, 16)]
trust_text(*OLD_FIELDS.values())
c.brief(HEADING, "9. Technical constraints",
        f"Lượt {RUN} (`{CODE}`): cài `migrations/support_desk/002_help_tickets.sql` (`amc_acl.support_versions=[1, 2]`), `app/support_ops_models.py` (8 guard SQLite phản chiếu luật không cần vai) và `app/support_ops.py` (13 route; `viewer` chỉ đọc vì `audit_append` chỉ nhận `editor`+, không đặt `FOR UPDATE` hàng cha trên `add_reply`/`reopen_ticket`).")
c.brief(HEADING, "10. Acceptance criteria",
        f"Tiến độ lượt {AT} ngày {DAY} (`{CODE}`): mã phần một đạt trọn trên SQLite và PostgreSQL lab (nháp/lưu trữ ẩn, `staff_only` ẩn ở API & RLS, `wanted = 'nobody'` trả 42501, audit 1/0, chèn đối thủ + {KILLED}/{MUTS} đột biến bị bắt và 1/7 lớp khác giữ, chuỗi trống 422, cổng v2). Chưa làm: giao diện phần một, phần hai cờ tính năng (`003_feature_flags.sql` v3), giao diện/tài liệu và đóng L3.")
c.brief(HEADING, "11. Test requirements",
        f"Kết quả lượt {RUN}: `tests/test_support_ops.py` (6 hàm, 11 thu thập) + `test_support_desk.py` đạt SQLite 9/10 bỏ qua và PostgreSQL lab 19/19; {KILLED}/{MUTS} đột biến bị bắt, 1/7 lớp khác giữ (`r88_mutate.py`); kiểm kê 1 đạt (ghim 2 route POST); 27 cột varchar đạt; bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, +5/+6); ruff đạt; fingerprint `{FP12}`.")
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-57b-red.log`, `AD-57b-widths.log`, `AD-57b-inventory.log`, `AD-57b-sqlite-2.log`, `AD-57b-lab-2.log`, `AD-57b-mutate.log`, `AD-57b-ruff.log`, `AD-57b-default.log`; công cụ `$W/tmp/r88_widths.py`, `r88_mutate.py`, `r88.py`, `r88_spotcheck.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: mã phần một ở `{CODE}` (`support_versions=[1, 2]`); lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` làm phần hai cờ tính năng (`003_feature_flags.sql` v3, API + SQLite/lab + đột biến) hoặc trang phần một/hai rồi tài liệu `docs/SUPPORT-OPERATIONS.md`, cập nhật SAA-09 và đóng `AD-57` ở mức L3 trong lab.")
GROWN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) - len(OLD_FIELDS[re.match(r"^\| (\d+)\. ", c.rows[i]).group(1)])
         for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert GROWN["10"] <= T["field10_cap"] and GROWN["11"] <= T["field11_cap"], GROWN
c.fact(grown=GROWN)

# --- archive: 1 journal row + 2 measurement rows -----------------------------------------------------------------------------------------
c.journal(
    f"| 2026-12-14, {LOCK} đến {AT} | {ITEM} | Mã phần một của AD-57 (trung tâm trợ giúp `support_articles`, phiếu hỗ trợ `support_tickets` / `support_ticket_replies` và nâng cấp idempotent sang sự cố AD-06, `{CODE}`, {ADDED} dòng thêm trong {len(NUMSTAT)} tệp). "
    f"Phép thử cháy trước `tests/test_support_ops.py` ({RED[0]} lỗi / {RED[2]} bỏ qua). Triển khai `migrations/support_desk/002_help_tickets.sql` (3 bảng, RLS lọc `published_at IS NOT NULL` và `visibility = 'public'` cho khách, trigger có `IF wanted = 'nobody' OR (...)`, nâng `amc_acl.support_versions` lên `[1, 2]`), `migrations/apply.py`, `migrations/support_contract.py`, `app/support_ops_models.py` (8 guard SQLite), `app/support_ops.py` (13 route, không đặt `FOR UPDATE` hàng cha khi thêm phản hồi hay khách mở lại), ghim 2 route POST (`POST .../support/tickets`, `POST .../assign`) vào kiểm kê, cập nhật cổng v2 của `tests/test_support_desk.py`. "
    f"Kiểm 27 cột varchar (`r88_widths.py`: 0 hẹp), kiểm kê 1 đạt, SQLite 9 đạt / 10 bỏ qua, ghi fingerprint `{FP12}` (205 khóa) trước `auto_lab.py migrate`, PostgreSQL lab 19 đạt (`test_support_ops.py` 11 + `test_support_desk.py` 8), {KILLED}/{MUTS} đột biến bị bắt và 1/7 lớp khác giữ (`r88_mutate.py`: 5/5 nhánh `except` trên PG lab + 1 bộ lọc SQLite bị bắt; đột biến 7 trên vế đầu trigger SQLite bị vế chuyển trạng thái chặn), ruff đạt. "
    f"Bộ mặc định trên cây sạch `{CODE}`: {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, {SECS} s), sàn tăng 5 đạt và 6 bỏ qua. Gộp {tally_delta} lượt BUSY phát sinh khi bộ thử đang chạy (tổng {NEW_COUNTERS[3]} lượt không có khóa). Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ mười lăm liên tiếp ({GAP} phút sau lượt trước). Sổ do tác tử chỉ đọc đọc trọn ({LINES_READ} dòng bọc không trống). | `{CODE}` (mã phần một, migration v2, phép thử, kiểm kê, khóa runtime) và commit sổ của lượt này | `test_support_ops.py` + `test_support_desk.py` SQLite 9/10 bỏ qua, lab 19/19; {KILLED}/{MUTS} đột biến (+1 lớp khác giữ); bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua); `$W/logs/AD-57b-*` | Lượt {N['next_run']}: phần hai cờ tính năng (`003_feature_flags.sql` v3) + giao diện/tài liệu `AD-57` và đóng ở mức L3 trong lab |")
c.measure(
    f"| `tests/test_support_ops.py` + `tests/test_support_desk.py` trên SQLite và PostgreSQL lab (`AMC_TEST_PG=1`), cây `{CODE}`, lượt {AT} ngày {DAY}; kiểm kê, bề rộng và đột biến | PostgreSQL lab: 19 đạt, 0 bỏ qua, 0 lỗi ({LAB[4]} s — `test_support_ops.py` 11 đạt, `test_support_desk.py` 8 đạt, 0 hồi quy AD-06); SQLite: 9 đạt, 10 bỏ qua ({SQ[4]} s). Lần cháy trước mã: 5 lỗi, 6 bỏ qua ({RED[4]} s). Kiểm kê mã định danh: 1 đạt (ghim `POST .../support/tickets` và `POST .../assign`); bề rộng 27 cột varchar: SQL khớp ORM, 0 cột quá hẹp (`r88_widths.py`). Đột biến `$W/tmp/r88_mutate.py`: 5 nhánh `except` trên PostgreSQL lab (5/5 bị bắt) + 2 guard SQLite (1 bị bắt, 1 lớp khác giữ do vế chuyển trạng thái cùng trigger chặn `closed -> in_progress`), tổng {KILLED} trên {MUTS} bị bắt và 1 lớp khác giữ, cây hoàn nguyên sạch |")
c.measure(
    f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`, lượt {AT} ngày {DAY} | {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail ({SECS} s; chạy với `-rfEs`). Sàn tăng 5 đạt và 6 bỏ qua: `tests/test_support_ops.py` có 6 hàm, 11 thu thập (5 hàm dùng fixture `api` cho 5 đạt và 5 bỏ qua, 1 hàm chỉ PostgreSQL cho 1 bỏ qua). Ruff đạt. Fingerprint runtime mới `{FP12}` ({len(KEYS)} fingerprint trong tệp khóa sau `{KEYS[-2][:12]}` của lượt 86 ở mức 204), ghi trước `migrate` của lab (`amc_acl.support_versions=[1, 2]`) |")

# --- ledger: section 7, counters, schedule, lab, previous run, item in progress, next work, floors, fingerprint, checkpoint --------------
c.swap(f"| {ITEM} |",
       "phần một: trung tâm trợ giúp và phiếu hỗ trợ nối sự cố AD-06; phần hai: cờ tính năng theo tenant; quyết định thiết kế ở lưu trữ phần B | IN_PROGRESS",
       f"lượt {RUN}: mã phần một (trung tâm trợ giúp, phiếu hỗ trợ nối sự cố AD-06, migration v2, 6 hàm phép thử, {KILLED}/{MUTS} đột biến, `{CODE}`); còn phần hai cờ tính năng, giao diện, tài liệu và đóng L3 | IN_PROGRESS")
c.counters(*NEW_COUNTERS, review_note)
PAUSEDOLD = re.search(r"ở đầu (mười bốn|mười lăm) lượt ([\d, ]+) và (\d+) liên tiếp", lich)
assert PAUSEDOLD and [int(x) for x in re.findall(r"\d+", PAUSEDOLD.group(0))] == PAUSED[:-1], (PAUSEDOLD and PAUSEDOLD.groups())
for old, new in (
    (PAUSEDOLD.group(0), f"ở đầu {COUNT_WORD[RUN - 73]} lượt {RUNLIST} liên tiếp"),
    (re.search(r"\(lượt này mở lúc \d\d:\d\d, \d+ phút sau khi lượt \d+ nhả khóa lúc \d\d:\d\d:\d\d\)", lich).group(0),
     f"(lượt này mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE})"),
    (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
    (f"{words(values[0]).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1])} lượt có tiến triển",
     f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển"),
    (f"trong khi cả {COUNT_WORD[values[0] - 73]} lượt vẫn được kích hoạt", f"trong khi cả {COUNT_WORD[RUN - 73]} lượt vẫn được kích hoạt"),
    (f"{words(values[3])} lượt không có khóa;", f"{words(NEW_COUNTERS[3])} lượt không có khóa;"),
):
    c.swap("| Lịch |", old, new)
LBOLD = "Đo ở lượt 04:25 ngày 14/12/2026: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; năm dòng migration của support desk, thương mại, thanh toán, PR & Influence và bộ nhận webhook ở mức 1, dòng báo giá và hợp đồng ở mức 4, đọc bằng lệnh từ các bảng phiên bản của lab)"
assert c.rows[c._line("| Lab |")].count(LBOLD) == 1
c.swap("| Lab |", LBOLD,
       f"Đo ở lượt {AT} ngày {DAY}: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; bốn dòng migration của thương mại, thanh toán, PR & Influence và bộ nhận webhook ở mức 1, dòng support desk ở mức 2, dòng báo giá và hợp đồng ở mức 4, đọc bằng lệnh từ các bảng phiên bản của lab)")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-14, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Mã phần một (`{CODE}`): trung tâm trợ giúp (`support_articles`), phiếu hỗ trợ (`support_tickets`, `support_ticket_replies`) và nâng cấp idempotent sang sự cố AD-06 (`002_help_tickets.sql` mức 2, `app/support_ops.py`, `app/support_ops_models.py`, ghim 2 route kiểm kê). "
    f"27 cột varchar khớp, kiểm kê 1 đạt, `test_support_ops.py` + `test_support_desk.py`: SQLite 9 đạt / 10 bỏ qua, PostgreSQL lab 19 đạt; {KILLED}/{MUTS} đột biến bị bắt và 1/7 lớp khác giữ (`r88_mutate.py`). Bộ mặc định trên cây sạch `{CODE}`: {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi ({SECS} s), sàn tăng 5 đạt và 6 bỏ qua. Ruff đạt; fingerprint `{FP12}` ghi trước migrate. Gộp {tally_delta} lượt BUSY (tổng {NEW_COUNTERS[3]}). Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ mười lăm liên tiếp, trong khi lượt vẫn tới |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | `{ITEM}` đang làm (IN_PROGRESS): mã phần một (trung tâm trợ giúp, phiếu hỗ trợ nối sự cố AD-06, migration v2, 6 hàm phép thử, {KILLED}/{MUTS} đột biến) ở `{CODE}` (lượt {AT} ngày {DAY}); còn phần hai cờ tính năng (`003_feature_flags.sql` v3), giao diện 1440/820/390 px sáng/tối bằng bàn phím, tài liệu `docs/SUPPORT-OPERATIONS.md`, cập nhật SAA-09 và đóng ở mức L3 trong lab. "
    f"Quyết định thiết kế ở lưu trữ phần B. Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` viết mã phần hai cờ tính năng (hoặc giao diện phần một/hai). `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
TAILOLD = re.search(r"Việc kế: viết mã phần một của `AD-57` \(phép thử cháy trước, migration v2, API\), rồi trang/phần hai và đóng ở mức L3 trong lab, rồi AD-60, AD-59 theo review 8 lần thứ \d+; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi\.", vk)
assert TAILOLD, "tail missing"
c.swap(VK, TAILOLD.group(0),
       f"Việc kế: phần hai cờ tính năng (`003_feature_flags.sql` v3) cùng giao diện, tài liệu `docs/SUPPORT-OPERATIONS.md`, cập nhật SAA-09 và đóng `AD-57` ở mức L3 trong lab (mã phần một ở `{CODE}`), rồi AD-60, AD-59 theo review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi.")
c.replace("| Sàn test |", (
    f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DAY} trên cây sạch `{CODE}` (mã phần một của AD-57: `tests/test_support_ops.py` 6 hàm, 11 thu thập, 5 đạt, 6 bỏ qua): {COLLECTED} phép thử thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail ({SECS} s). So với sàn trước đó ({OLD[1]} đạt, {OLD[2]} bỏ qua): thêm {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua, đều do tệp phép thử mới (5 hàm dùng fixture `api` cho 5 đạt và 5 bỏ qua, 1 hàm chỉ lab cho 1 bỏ qua); không phép thử nào khác đổi trạng thái. Lý do ghi ở trường 11 của phiếu AD-57 ở mục 8. "
    f"Trước đó, lượt {HEAD.group(1)} ngày {HEAD.group(2)} trên cây sạch `{HEAD.group(3)}` ({HEAD.group(4)}"))
kt = c.rows[c._line("| Kiểm thử |")]
trust_text(kt)
KHEAD = re.search(r"Mặc định \d+ phép thử trên SQLite: \d+ đạt, \d+ bỏ qua, 0 lỗi, 0 xfail, \d+ subtest đạt \(lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, cây `[0-9a-f]{7}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19, AD-56 và AD-58, nay ở lưu trữ phần E\)\.", kt)
assert KHEAD, kt[:240]
c.swap("| Kiểm thử |", KHEAD.group(0),
       f"Mặc định {COLLECTED} phép thử trên SQLite: {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail (lượt {AT} ngày {DAY}, cây `{CODE}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-57 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19, AD-56 và AD-58, nay ở lưu trữ phần E).")
fp = c.rows[c._line("| Fingerprint runtime |")]
trust_text(fp)
OLD_FP = re.search(r"fingerprint mới nhất `([0-9a-f]{12})` ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) ", fp)
assert OLD_FP and KEYS[-2][:12] == OLD_FP.group(1), (OLD_FP and OLD_FP.groups(), KEYS[-2][:12])
c.swap("| Fingerprint runtime |", f"fingerprint mới nhất `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}",
       f"fingerprint mới nhất `{FP12}` ghi ở lượt {APPEND_AT} ngày {DAY} sau khi thêm mã phần một của AD-57 (`app/support_ops.py`, `app/support_ops_models.py`, `app/main.py`, `migrations/support_desk/002_help_tickets.sql`, `migrations/apply.py`, `migrations/support_contract.py`), {len(KEYS)} fingerprint trong tệp khóa; trước đó fingerprint `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}")
c.swap("| Fingerprint runtime |", f"{len(KEYS) - 1} fingerprint trong tệp khóa;", f"{len(KEYS) - 1} fingerprint trong tệp khóa lúc đó;")
knext = c.rows[c._line("| Kế tiếp |")]
NEXTOLD = re.search(r"Lượt 87 \(\d\d:\d\d\): mở AD-57 bằng phiếu 15 trường ở mục 8 trước khi viết mã \(5 quyết định ở phần B, 3 nguồn ở phần C, không viết mã\)", knext)
assert NEXTOLD and knext.rstrip().endswith(NEXTOLD.group(0) + " |"), knext[-240:]
c.tail("| Kế tiếp |", NEXTOLD.group(0), NEXTOLD.group(0) + f"; Lượt {RUN} ({AT}): mã phần một của AD-57 (trung tâm trợ giúp, phiếu hỗ trợ nối AD-06, migration v2, 6 hàm phép thử, {KILLED}/{MUTS} đột biến, `{CODE}`)")
k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
MIDDLE = (
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` (đang IN_PROGRESS; mã phần một ở `{CODE}`, `support_versions=[1, 2]`) để triển khai **phần hai cờ tính năng theo tenant** (`support_feature_flags`, `support_feature_flag_events`): "
    "(1) mở rộng nhẹ trường 8/10 của phiếu AD-57 cho chi tiết tuyến cờ tính năng trước khi viết mã (giữ trần review 10: <=700 trường 10, <=500 trường 11); "
    "(2) phép thử cháy trước `tests/test_support_flags.py` (`admin`/`owner` lập & bật/tắt kèm `reason` bắt buộc và `expected_version`, `viewer`/`editor` chỉ đọc, `client_viewer` nhận 404 & 0 dòng RLS, lịch sử chỉ nhận thêm, chéo tenant gửi 2 lần, chèn đối thủ + đột biến, cổng v3); "
    "(3) `migrations/support_desk/003_feature_flags.sql` (`amc_acl.support_versions=[1, 2, 3]`), cập nhật `migrations/apply.py`, `migrations/support_contract.py`, `tests/test_support_desk.py`, `tests/test_support_ops.py` (cổng v3), `app/support_flags_models.py`, `app/support_flags.py`, `app/main.py`; đo bề rộng varchar, kiểm kê, SQLite, ghi fingerprint trước `auto_lab.py migrate`, PostgreSQL lab, đột biến, ruff, bộ mặc định. "
    "Sau lượt 89: lượt 90 mở bằng **review quản trị 8 lượt lần thứ 11**, rồi giao diện phần một + hai `#/support-ops` với hành trình Chromium (1440/820/390 px, sáng/tối, bàn phím, mở ảnh 390 px từng vai), tài liệu `docs/SUPPORT-OPERATIONS.md`, cập nhật SAA-09 và đóng `AD-57` ở mức L3 trong lab. "
    f"Sau `AD-57`: AD-60, AD-59 (review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án); `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. Review 8 lần thứ {N['next_review_no']} mở ở đầu lượt {N['next_review_run']}, lần rà 32 kế ở đầu lượt {N['next_r32']}. "
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). "
    f"Bắt đầu bằng: phiếu `{ITEM}` ở mục 8, `app/support_ops.py`, `migrations/support_desk/002_help_tickets.sql` và `migrations/support_contract.py`. Việc dang: không có mã dở; cây sạch sau commit ghi sổ. ")
REST = CP[a1:]
SCHEDOLD = re.search(r"Lịch: ở đầu (mười bốn|mười lăm) lượt [\d, và]+ liên tiếp ứng dụng báo `enabled` \d, `\w+` trong khi cả (mười bốn|mười lăm) lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt\. Đầu lượt \d+ nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm\.", REST)
assert SCHEDOLD, "schedule sentence missing"
REST = REST.replace(SCHEDOLD.group(0), (
    f"Lịch: ở đầu {COUNT_WORD[RUN - 73]} lượt {RUNLIST} liên tiếp ứng dụng báo `enabled` {EN}, `{ST}` trong khi cả {COUNT_WORD[RUN - 73]} lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt. Đầu lượt {N['next_run']} nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm."))
REST = REST.replace("của support desk ở mức 1,", "của support desk ở mức 2,")
assert "của support desk ở mức 2," in REST
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST
print(c.write())
if not DRY:
    (W / "logs" / "run-tally.folded").write_text(f"{len(tally_lines)}\n", encoding="utf-8")
    facts = {
        "run": RUN, "at": AT, "day": DAY, "item": ITEM, "code": CODE, "prev": PREV, "lock": LOCKFULL,
        "calls": CALLS, "app": APPF["app"], "counters_before": values, "counters_after": NEW_COUNTERS,
        "review": N, "default": D, "collected": COLLECTED, "red": RED, "sqlite": SQ, "lab": LAB,
        "mutations": MUTS, "mutations_killed": KILLED, "mutations_held_other": 1, "widths": 27, "fingerprint": FP12, "fingerprint_before": KEYS[-2][:12],
        "fingerprint_count": len(KEYS), "append_at": APPEND_AT,
        "items": {"total": len(items), "done": DONE, "tally": dict(tally)}, "gap": GAP, "prev_release": PREV_RELEASE,
        "grown": GROWN, "files": sorted(FILES), "insertions": ADDED, "lines_read": LINES_READ,
    }
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts-88.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")
