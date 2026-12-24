"""Run 85: AD-58 part two (commercial contracts from signed SOWs and numbered annexes) has its code, forward migration v3
(003_contracts.sql), SQLite/PostgreSQL lab tests, inventory pin, 4/4 mutations killed, committed at 2882088. This script records
the run within review-10 caps (<=700 total chars added to field 10 vs HEAD, <=500 field 11), updates Lab (quotes line level 3),
Fingerprint runtime (e988ca1723de, 203 keys), Sàn test (+6/+6 -> 1171/729/442/43), Kiểm thử, counters [85, 84, 1, 12, 3, 19],
schedule (12th consecutive paused report), archive (journal, 1 decision, 2 measures), and lesson 136.
Usage: r85.py <repo> <W> [--dry] [--provisional]"""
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

PREFIX, PREV, CODE, ITEM = "AD-58f", "c212f7c", "2882088", "AD-58"
EVIDENCE = W / "evidence" / "AD-58"
c = Closing(repo, W, DRY, "r85")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
FILES = ["app/contract_models.py", "app/contracts.py", "app/main.py", "migrations/apply.py",
         "migrations/quotes/003_contracts.sql", "migrations/quotes_contract.py", "migrations/registry-runtime.lock.json",
         "tests/test_body_identifier_inventory.py", "tests/test_contracts.py", "tests/test_quotes.py"]
NAMES = c.fact(names=["AD-58", "AD-57", "AD-60", "AD-59", "AD-61", "AD-07", "AD-35", "AD-49", "AGY-03", "G-10"],
               tools=["r85.py", "r85_sheet.py", "r85_widths.py", "r85_mutate.py", "003_contracts.sql", "PR16-ONBOARDING.md"],
               steps=[1, 2, 3, 4], status=[200, 201, 404, 409, 422, 42501, 55000])["names"]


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


# --- facts: Git, lock, model, automation, widths, inventory, tests, mutations, fingerprints, default suite ------------------------------
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
c.commits(PREV, {CODE: sorted(FILES)})
NUMSTAT = {row.split("\t")[2]: (int(row.split("\t")[0]), int(row.split("\t")[1])) for row in subprocess.run(
    ["git", "-C", str(repo), "show", "--numstat", "--format=", CODE], capture_output=True, text=True, check=True).stdout.strip().split("\n")}
ADDED = c.fact(insertions=sum(a for a, _ in NUMSTAT.values()), deletions=sum(d for _, d in NUMSTAT.values()), files=len(NUMSTAT))["insertions"]
assert len(NUMSTAT) == 10 and ADDED == 1223, NUMSTAT
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-before.txt" if PROVISIONAL else f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-58e-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 30, GAP
assert "columns too narrow: 0" in c.log(f"{PREFIX}-widths.log") and "1 passed" in c.log(f"{PREFIX}-inventory.log")
assert "1 error" in c.log(f"{PREFIX}-contracts-red-sqlite.log") and "cannot import name 'contracts'" in c.log(f"{PREFIX}-contracts-red-sqlite.log")
CSQL = verdict(f"{PREFIX}-contracts-sqlite-5.log")
CLAB1 = verdict(f"{PREFIX}-contracts-lab.log")
CLAB3 = verdict(f"{PREFIX}-contracts-lab-3.log")
QCLAB = verdict(f"{PREFIX}-quotes-commercial-lab.log")
assert (CSQL[0], CSQL[1], CSQL[2]) == (None, "6", "6") and (CLAB1[0], CLAB1[1]) == ("2", "10") and (CLAB3[0], CLAB3[1]) == (None, "12") and (QCLAB[0], QCLAB[1]) == (None, "24")
MUT = c.log(f"{PREFIX}-mutation-summary.log")
assert "RESULT: 4 of 4 mutations killed" in MUT and "only ledger open: True" in MUT
MUTS = c.fact(mutations=4, killed=4, widths=26)["mutations"]
assert "All checks passed!" in c.log(f"{PREFIX}-ruff-1.log") and "RESULT: APPROVED" in c.log(f"{PREFIX}-lock-check-3.log")
assert "Migrations and releases are current." in c.log(f"{PREFIX}-lab-migrate-2.log")
APPENDS = [datetime.fromtimestamp((W / "logs" / f"{PREFIX}-lock-append-{n}.log").stat().st_mtime).strftime("%H:%M") for n in ("1", "2", "3")]
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FP12 = c.fact(fingerprints=[KEYS[-1][:12], KEYS[-4][:12]], fingerprint_count=len(KEYS), appends=APPENDS, prev_fp_count=len(KEYS) - 3)["fingerprints"][0]
assert len(KEYS) == 203 and KEYS[-1].startswith("e988ca1723de") and KEYS[-4].startswith("0716ec16012b"), (len(KEYS), KEYS[-4:])
san = c.rows[c._line("| Sàn test |")]
trust_text(san)
HEAD = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \((.*)$", san)
OLDNUM = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", HEAD.group(4))
assert HEAD and HEAD.group(3) == "b6b84ef", san[:200]
OLD = c.fact(old=[int(OLDNUM.group(n)) for n in (1, 2, 3, 4)])["old"]
if PROVISIONAL:
    D = c.fact(provisional_default={"passed": 729, "skipped": 442, "subtests": 43, "seconds": "375.00", "exit": 0, "line": "729 passed, 442 skipped, 43 subtests passed in 375.00s"})["provisional_default"]
else:
    DT = c.log(f"{PREFIX}-default.log")
    assert DT.split("\n")[0] == f"tree {CODE} uncommitted=1" and DT.split("\n")[1] == "uncommitted files:  M docs/AMC-AUTO-DEV-LEDGER.md;", DT.split("\n")[:3]
    D = c.pytest_log(f"{PREFIX}-default.log")["pytest"]
    assert D["exit"] == 0 and "ended" in DT, D
GROWTH = c.fact(growth=[D["passed"] - OLD[1], D["skipped"] - OLD[2]], collected=D["passed"] + D["skipped"])["growth"]
assert GROWTH == [6, 6] and D["passed"] + D["skipped"] == 1171 and D["subtests"] == OLD[3], (D, OLD)
COLLECTED, PASSED, SKIPPED, SUBTESTS = D["passed"] + D["skipped"], D["passed"], D["skipped"], D["subtests"]
SECS = c.fact(seconds_comma=D["seconds"].replace(".", ","))["seconds_comma"]
LINES_READ = c.fact(lines_read=sum(1 for row in (W / "tmp" / "r85-ledger-wrap.txt").read_text(encoding="utf-8").split("\n") if row.strip()))["lines_read"]
T = c.fact(funcs=7, collected_file=12, field10_cap=700, field11_cap=500, lines_at_1=5, quote_level=3, routes=11, tables=2, screen=[1440, 820, 390])

# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [84, 83, 1, 12, 2, 18], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5), sched.group(8)) == ("10", "11", "90", "97"), (sched and sched.groups())
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
RUN = values[0] + 1
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, review_no=int(sched.group(3)), next_review_no=int(sched.group(4)), next_review_run=int(sched.group(5)),
           next_r32=int(sched.group(8)), since8=values[4], counters=values)
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 21, 37, 1, 3), (len(items), tally)
c.items(len(items), DONE)
c.fact(tally=dict(tally))
c.tally_folded()
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
PAUSED = c.fact(enabled=EN, paused_runs=list(range(74, RUN + 1)))["paused_runs"]
COUNT_WORD = {11: "mười một", 12: "mười hai", 13: "mười ba"}
RUNLIST = ", ".join(str(x) for x in PAUSED[:-1]) + f" và {PAUSED[-1]}"
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]

# --- the sheet of AD-58 (measure growth vs HEAD so r85_sheet.py + r85.py together obey review-10 caps <=700 / <=500!) --------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
OLD_LEDGER = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").splitlines()
oh = next(i for i, l in enumerate(OLD_LEDGER) if l.startswith(HEADING))
oe = next(i for i in range(oh + 1, len(OLD_LEDGER)) if OLD_LEDGER[i].startswith(("### ", "## ")))
OLD_FIELDS = {re.match(r"^\| (\d+)\. ", OLD_LEDGER[i]).group(1): OLD_LEDGER[i] for i in range(oh, oe) if re.match(r"^\| \d+\. ", OLD_LEDGER[i])}
FIELDS = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): c.rows[i] for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(FIELDS, key=int) == [str(n) for n in range(1, 16)] and "Mở rộng ở lượt 85" in FIELDS["6"]
trust_text(*FIELDS.values())
c.brief(HEADING, "9. Technical constraints",
        f"Bổ sung lượt {RUN}: phần hai thêm hai bảng (`commercial_contracts`, `commercial_annexes`) trên cùng dòng migration `migrations/quotes/003_contracts.sql` (`amc_acl.quote_versions` mức 3), `app/contract_models.py` (`GUARDS` SQLite phản chiếu luật không cần vai) và `app/contracts.py`. Lưu ý kiểm `wanted = 'nobody'` trong `quote_step()` ở lượt sau.")
c.brief(HEADING, "10. Acceptance criteria",
        f"Tiến độ lượt {AT} ngày {DAY} (`{CODE}`): mã phần hai đạt trên SQLite và PostgreSQL lab; 4/4 đột biến bị bắt; hai lỗi bắt trên lab (trigger thiếu `wanted = 'nobody'`; `FOR UPDATE` hàng cha làm treo đua phụ lục) đã sửa. Chưa làm: trang phần hai với hành trình Chromium, tài liệu phần hai, cập nhật AGY-03 và đóng L3.")
c.brief(HEADING, "11. Test requirements",
        f"Kết quả lượt {RUN}: `tests/test_contracts.py` (7 hàm, 12 thu thập) đạt SQLite 6/6 và PostgreSQL lab 12/12; `test_quotes.py` + `test_commercial.py` lab 24/24; 4/4 đột biến bị bắt; kiểm kê 1 đạt (ghim `POST .../contracts`); bề rộng 26 cột đạt; bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, +6/+6); ruff đạt; fingerprint `{FP12}`.")
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-58f-contracts-red-sqlite.log`, `AD-58f-contracts-sqlite-5.log`, `AD-58f-contracts-lab.log`, `AD-58f-contracts-lab-3.log`, `AD-58f-quotes-commercial-lab.log`, `AD-58f-widths.log`, `AD-58f-inventory.log`, `AD-58f-mutation-summary.log`, `AD-58f-default.log`; công cụ `$W/tmp/r85_sheet.py`, `r85_widths.py`, `r85_mutate.py`, `r85.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: mã phần hai ở `{CODE}`; lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` để (1) làm trang hợp đồng và phụ lục với hành trình Chromium ở 1440/820/390 px, sáng/tối, bằng bàn phím (mở ảnh 390 px từng vai), (2) tài liệu phần hai + cập nhật dòng AGY-03 ở `IMPLEMENTATION_STATUS.md` và `PR9-TRACEABILITY.md`, (3) rà `quote_step()` cho `wanted = 'nobody'`, viết «Thách thức dành cho người phản biện» và đóng `AD-58` ở mức L3 trong lab.")
GROWN_TOTAL = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) - len(OLD_FIELDS[re.match(r"^\| (\d+)\. ", c.rows[i]).group(1)])
               for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert GROWN_TOTAL["10"] <= T["field10_cap"] and GROWN_TOTAL["11"] <= T["field11_cap"], GROWN_TOTAL
c.fact(grown=GROWN_TOTAL)

# --- archive: journal, one decision, two measurements ------------------------------------------------------------------------------------
c.journal(
    f"| 2026-12-14, {LOCK} đến {AT} | {ITEM} | Mã phần hai của AD-58 (hợp đồng từ SOW đã ký và phụ lục đánh số trong sandbox, `{CODE}`, {ADDED} dòng thêm trong {len(NUMSTAT)} tệp). Mở rộng phiếu (trường 6, 8, 10) bằng `$W/tmp/r85_sheet.py` trước khi viết mã; phép thử cháy trước (`1 error`). "
    f"Triển khai `migrations/quotes/003_contracts.sql` (2 bảng `commercial_contracts`, `commercial_annexes`, nâng `amc_acl.quote_versions` lên mức 3, RLS + trigger `contract_step` và `annex_step`, lọc `sent_at IS NOT NULL` từ đầu), `app/contract_models.py` (`GUARDS` SQLite), `app/contracts.py` (11 route gồm bản in tất định ghép phụ lục đã ký), ghim `POST /commercial/contracts` (`sow_id`) vào bảng kiểm kê. "
    f"Kiểm tra 26 cột varchar (`r85_widths.py`: 0 hẹp), kiểm kê 1 đạt, SQLite 6 đạt / 6 bỏ qua. Lần đầu chạy PostgreSQL lab phát hiện 2 lỗi thật: trigger thiếu nhánh `wanted = 'nobody'` (cho lọt chuyển trạng thái sai ở SQL thô) và `FOR UPDATE` hàng cha trong `create_annex` gây khóa chờ FK khi đua phụ lục; đã sửa cả hai, cài lại nháp v3 trên lab (`AD-58f-lab-reinstall.log`) và chạy lại: `tests/test_contracts.py` lab 12 đạt, `test_quotes.py` + `test_commercial.py` lab 24 đạt; 4/4 đột biến trên lab bị bắt (`r85_mutate.py`). "
    f"Bộ mặc định trên cây `{CODE}` (chỉ sổ điều hành chưa commit): {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, {SUBTESTS} subtest, {SECS} s), sàn tăng 6 đạt và 6 bỏ qua; ruff đạt; fingerprint `{FP12}` (203 khóa) ghi trước migrate. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ mười hai liên tiếp ({GAP} phút sau lượt trước). Sổ do tác tử chỉ đọc đọc trọn ({LINES_READ} dòng bọc không trống). | `{CODE}` (mã phần hai, migration v3, phép thử, ghim kiểm kê, khóa runtime) và commit sổ của lượt này | `test_contracts.py` SQLite 6/6, lab 12/12; `test_quotes.py` + `test_commercial.py` lab 24/24; 4/4 đột biến; bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua); `$W/logs/AD-58f-*` | Lượt {N['next_run']}: trang phần hai `AD-58` với hành trình Chromium, tài liệu, cập nhật AGY-03 và đóng ở mức L3 trong lab |")
c.decision(
    f"| {DAY} | Hợp đồng (`commercial_contracts`) lập từ một SOW đã ký có hiệu lực (chụp bản SOW, giá và phạm vi) với phụ lục đánh số (`commercial_annexes`) gắn vào hợp đồng đang `active` và ghép vào bản in tất định `GET /contracts/<id>/printable`; cả hai đặt trên cùng dòng migration `migrations/quotes/003_contracts.sql` (mức 3) và không khóa `FOR UPDATE` hàng cha khi thêm phụ lục | Khớp đúng phạm vi trường 6 («hợp đồng sinh từ SOW đã ký để in; phụ lục ghép vào phạm vi»), tái dùng cổng khởi động của dòng báo giá thay vì đẻ thêm bảng phiên bản thứ bảy, áp ngay bài học `sent_at IS NOT NULL` ở RLS từ đầu, và tránh khóa chờ `FOR KEY SHARE` của PostgreSQL khi thêm phụ lục song song với khóa hàng cha | Mở dòng migration thứ bảy riêng cho hợp đồng (tăng số bảng phiên bản và cổng khởi động không cần thiết); giữ `FOR UPDATE` trên hợp đồng khi tạo phụ lục (gây deadlock chờ khóa FK với yêu cầu đồng thời trên PostgreSQL lab) | Thẩm quyền ký phía agency, trường pháp lý bắt buộc, thuế/chiết khấu và nhà cung cấp chữ ký số vẫn giữ nguyên ở bốn câu hỏi chờ chủ dự án (không tự quyết); lượt kế cần rà thêm nhánh `wanted = 'nobody'` của `quote_step()` ở `001_catalog.sql` | Vòng tự động |")
c.measure(
    f"| `tests/test_contracts.py` trên SQLite và PostgreSQL lab (`AMC_TEST_PG=1`), cây `{CODE}`, lượt {AT} ngày {DAY}; đột biến và module liền kề | PostgreSQL lab: 12 đạt, 0 bỏ qua, 0 lỗi ({CLAB3[4]} s) ở lần chạy thứ ba (lần đầu 2 lỗi / 10 đạt lộ thiếu `wanted = 'nobody'` trong trigger và lỗi `.scalar()` ở hàm phụ; lần hai quá giờ do `FOR UPDATE` hàng cha chờ khóa FK khi đua phụ lục); SQLite: 6 đạt, 6 bỏ qua ({CSQL[4]} s). Lần cháy trước mã: 1 lỗi thu thập. `tests/test_quotes.py` + `tests/test_commercial.py` trên lab: 24 đạt ({QCLAB[4]} s). Kiểm kê mã định danh: 1 đạt; bề rộng 26 cột varchar: 0 cột quá hẹp. Đột biến `$W/tmp/r85_mutate.py`: 4 nhánh `except` của `app/contracts.py`, 4 trên 4 bị bắt trên lab và hoàn nguyên |")
c.measure(
    f"| Bộ mặc định trên SQLite, cây `{CODE}` (chỉ sổ điều hành chưa commit: phần mở rộng phiếu của lượt này), lượt {AT} ngày {DAY} | {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt ({SECS} s). Sàn tăng 6 đạt và 6 bỏ qua: `tests/test_contracts.py` có 7 hàm, 12 thu thập (5 hàm dùng fixture `api` cho 5 đạt và 5 bỏ qua, 1 hàm thuần cho 1 đạt, 1 hàm chỉ PostgreSQL cho 1 bỏ qua). Ruff trên bốn thư mục đạt. Fingerprint runtime mới `{FP12}` ({len(KEYS)} fingerprint trong tệp khóa, 3 lần append trong lượt sau `{KEYS[-4][:12]}` của lượt 84 ở mức 200), ghi trước `migrate` của lab |")

# --- the ledger: section 7, counters, schedule, lab, previous run, item in progress, next work, floors, fingerprint, checkpoint ----------
c.swap(f"| {ITEM} |", "tài liệu phần một `docs/COMMERCIAL-QUOTES.md` (`b6b84ef`); còn hợp đồng và phụ lục, phần đóng | IN_PROGRESS",
       f"tài liệu phần một `docs/COMMERCIAL-QUOTES.md` (`b6b84ef`); lượt {RUN}: mã phần hai (hợp đồng từ SOW đã ký và phụ lục đánh số, migration v3, 7 hàm phép thử, 4/4 đột biến, `{CODE}`); còn trang phần hai, tài liệu, cập nhật AGY-03 và phần đóng | IN_PROGRESS")
c.counters(*NEW_COUNTERS, review_note)
PAUSEDOLD = re.search(r"ở đầu (mười|mười một|mười hai) lượt ([\d, ]+) và (\d+) liên tiếp", lich)
assert PAUSEDOLD and [int(x) for x in re.findall(r"\d+", PAUSEDOLD.group(0))] == PAUSED[:-1], (PAUSEDOLD and PAUSEDOLD.groups())
for old, new in (
        (PAUSEDOLD.group(0), f"ở đầu {COUNT_WORD[RUN - 73]} lượt {RUNLIST} liên tiếp"),
        (re.search(r"\(lượt này mở lúc \d\d:\d\d, \d+ phút sau khi lượt \d+ nhả khóa lúc \d\d:\d\d:\d\d\)", lich).group(0), f"(lượt này mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE})"),
        (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (f"{words(values[0]).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1])} lượt có tiến triển", f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển"),
        (f"trong khi cả {COUNT_WORD[values[0] - 73]} lượt vẫn được kích hoạt", f"trong khi cả {COUNT_WORD[RUN - 73]} lượt vẫn được kích hoạt")):
    c.swap("| Lịch |", old, new)
LBOLD = "Đo ở lượt 03:26 ngày 14/12/2026: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; năm dòng migration của support desk, thương mại, thanh toán, PR & Influence và bộ nhận webhook ở mức 1, dòng báo giá ở mức 2, đọc bằng lệnh từ các bảng phiên bản của lab)"
assert c.rows[c._line("| Lab |")].count(LBOLD) == 1
c.swap("| Lab |", LBOLD, f"Đo ở lượt {AT} ngày {DAY}: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; năm dòng migration của support desk, thương mại, thanh toán, PR & Influence và bộ nhận webhook ở mức 1, dòng báo giá và hợp đồng ở mức 3, đọc bằng lệnh từ các bảng phiên bản của lab)")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-14, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Mã phần hai (`{CODE}`): mở rộng phiếu trước mã, thêm hợp đồng từ SOW đã ký và phụ lục đánh số (`003_contracts.sql` mức 3, `app/contracts.py`, `app/contract_models.py`, bản in tất định, ghim kiểm kê `POST .../contracts`). "
    f"Lab bắt và đã sửa 2 lỗi (trigger thiếu `wanted = 'nobody'`; `FOR UPDATE` hàng cha gây chờ khóa FK khi đua phụ lục). `tests/test_contracts.py` (7 hàm): SQLite 6 đạt / 6 bỏ qua, PostgreSQL lab 12 đạt; `test_quotes.py` + `test_commercial.py` lab 24 đạt; 4/4 đột biến bị bắt. Bộ mặc định trên `{CODE}`: {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, {SUBTESTS} subtest đạt ({SECS} s), sàn tăng 6 đạt và 6 bỏ qua. Ruff đạt; fingerprint `{FP12}` ghi. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ mười hai liên tiếp, trong khi lượt vẫn tới |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | `{ITEM}` đang làm (IN_PROGRESS), phần một hoàn chỉnh (`4b4d231`, `32daaa7`, `46a3240`, `b6b84ef`) và mã phần hai (hợp đồng từ SOW đã ký, phụ lục đánh số, bản in, 7 hàm phép thử, 4/4 đột biến) ở `{CODE}` (lượt {AT} ngày {DAY}); còn trang phần hai với hành trình Chromium, tài liệu phần hai, cập nhật dòng AGY-03 và đóng ở mức L3 trong lab. "
    f"Quyết định thiết kế ở lưu trữ phần B. Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` làm trang phần hai, tài liệu và đóng ở mức L3 trong lab. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
TAILOLD = re.search(r"Việc kế: hợp đồng và phụ lục của `AD-58` \(mở rộng phiếu trước mã\), rồi đóng ở mức L3 trong lab, rồi AD-57, AD-60, AD-59 theo review 8 lần thứ \d+; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi\.", vk)
assert TAILOLD, "tail missing"
c.swap(VK, TAILOLD.group(0), f"Việc kế: trang phần hai (hợp đồng và phụ lục, mã ở `{CODE}`), tài liệu, cập nhật AGY-03 và đóng `AD-58` ở mức L3 trong lab, rồi AD-57, AD-60, AD-59 theo review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi.")
c.replace("| Sàn test |", (
    f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DAY} trên cây `{CODE}` (mã phần hai của AD-58: `tests/test_contracts.py` 7 hàm, 12 thu thập, 6 đạt, 6 bỏ qua; sổ điều hành của lượt chưa commit khi đo, không ảnh hưởng bộ thử): {COLLECTED} phép thử thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt ({SECS} s). So với sàn trước đó ({OLD[1]} đạt, {OLD[2]} bỏ qua): thêm {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua, đều do tệp phép thử mới (5 hàm dùng fixture `api` cho 5 đạt và 5 bỏ qua, 1 hàm thuần cho 1 đạt, 1 hàm chỉ lab cho 1 bỏ qua); không phép thử nào khác đổi trạng thái. Lý do ghi ở trường 11 của phiếu AD-58 ở mục 8. "
    f"Trước đó, lượt {HEAD.group(1)} ngày {HEAD.group(2)} trên cây `{HEAD.group(3)}` ({HEAD.group(4)}"))
kt = c.rows[c._line("| Kiểm thử |")]
trust_text(kt)
KHEAD = re.search(r"Mặc định \d+ phép thử trên SQLite: \d+ đạt, \d+ bỏ qua, 0 lỗi, 0 xfail, \d+ subtest đạt \(lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, cây `[0-9a-f]{7}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-58 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19 và AD-56 ở lưu trữ phần E\)\.", kt)
assert KHEAD, kt[:200]
c.swap("| Kiểm thử |", KHEAD.group(0), KHEAD.group(0)
       .replace(re.search(r"lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, cây `[0-9a-f]{7}`", KHEAD.group(0)).group(0), f"lượt {AT} ngày {DAY}, cây `{CODE}`")
       .replace(re.search(r"Mặc định \d+ phép thử trên SQLite: \d+ đạt, \d+ bỏ qua, 0 lỗi, 0 xfail, \d+ subtest đạt", KHEAD.group(0)).group(0),
                f"Mặc định {COLLECTED} phép thử trên SQLite: {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt"))
fp = c.rows[c._line("| Fingerprint runtime |")]
trust_text(fp)
OLD_FP = re.search(r"fingerprint mới nhất `([0-9a-f]{12})` ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) ", fp)
assert OLD_FP and KEYS[-4][:12] == OLD_FP.group(1), (OLD_FP and OLD_FP.groups(), KEYS[-4][:12])
c.swap("| Fingerprint runtime |", f"fingerprint mới nhất `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}",
       f"fingerprint mới nhất `{FP12}` ghi ở lượt {APPENDS[-1]} ngày {DAY} sau khi thêm phần hai hợp đồng và phụ lục của AD-58 (`app/contracts.py`, `app/contract_models.py`, `app/main.py`, `migrations/quotes/003_contracts.sql`, `migrations/apply.py`, `migrations/quotes_contract.py`), {len(KEYS)} fingerprint trong tệp khóa (3 lần append trong lượt); trước đó fingerprint `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}")
c.swap("| Fingerprint runtime |", f"{len(KEYS) - 3} fingerprint trong tệp khóa;", f"{len(KEYS) - 3} fingerprint trong tệp khóa lúc đó;")
knext = c.rows[c._line("| Kế tiếp |")]
NEXTOLD = re.search(r"Lượt 84 \(\d\d:\d\d\): sửa lọc `sent_at` cho báo giá nháp rút trước khi gửi \(migration v2\) và tài liệu phần một `docs/COMMERCIAL-QUOTES\.md` của AD-58 \(`b6b84ef`\)", knext)
assert NEXTOLD and knext.rstrip().endswith(NEXTOLD.group(0) + " |"), knext[-240:]
c.tail("| Kế tiếp |", NEXTOLD.group(0), NEXTOLD.group(0) + f"; Lượt {RUN} ({AT}): mã phần hai của AD-58 (hợp đồng từ SOW đã ký và phụ lục đánh số, migration v3, 7 hàm phép thử, 4/4 đột biến, `{CODE}`)")
k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
MIDDLE = (
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` (đang IN_PROGRESS; phần một hoàn chỉnh, mã phần hai ở `{CODE}`) để hoàn tất và đóng `{ITEM}` ở mức L3 trong lab: "
    "(1) trang hợp đồng và phụ lục (gắn gọn trong `#/quotes` hoặc màn hình riêng `#/contracts`) cho nhân viên (lập từ SOW đã ký, sửa nháp, gửi, thêm phụ lục, rút phụ lục, chấm dứt, mở bản in) và người liên hệ khách (chỉ thấy hợp đồng đã gửi của mình, ký hợp đồng và ký phụ lục theo digest, mở bản in) với hành trình Chromium ở 1440/820/390 px, sáng và tối, bằng bàn phím (import fixture `client` của `tests/browser_c3_content_gate.py`; mở ảnh 390 px của từng vai trước khi commit); "
    "(2) kiểm tra nhánh `wanted = 'nobody'` của `quote_step()` trong `001_catalog.sql` (nếu cần siết bằng migration tiến v4 + phép thử cháy trước); "
    "(3) cập nhật `docs/COMMERCIAL-QUOTES.md` (hoặc thêm `docs/COMMERCIAL-CONTRACTS.md`) và dòng AGY-03 của `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md`, rà từng tiêu chí trường 10, viết «Thách thức dành cho người phản biện», đóng `AD-58` ở mức L3 trong lab (chuyển phiếu sang lưu trữ phần E). "
    f"Giữ quy định review lần thứ {N['review_no']}: tối đa {T['field10_cap']} ký tự ở trường 10 và {T['field11_cap']} ký tự ở trường 11 mỗi lượt; đối chiếu trường 10 và trường 11 với tệp phép thử bằng lệnh trước khi viết «Chưa làm»; chỉ ghi «có lỗi» sau khi phép thử đỏ trên mã cũ. "
    f"Sau AD-58: AD-57, AD-60, AD-59 (review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án); `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. "
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). "
    f"Bắt đầu bằng: phiếu `{ITEM}` ở mục 8, `app/contracts.py`, `tests/test_contracts.py` và `app/static/quote-desk.js`. Việc dang: không có mã dở; cây sạch sau commit ghi sổ. ")
REST = CP[a1:]
SCHEDOLD = re.search(r"Lịch: ở đầu (mười|mười một|mười hai) lượt [\d, và]+ liên tiếp ứng dụng báo `enabled` \d, `\w+` trong khi cả (mười|mười một|mười hai) lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt\. Đầu lượt \d+ nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm\.", REST)
assert SCHEDOLD, "schedule sentence missing"
REST = REST.replace(SCHEDOLD.group(0), (
    f"Lịch: ở đầu {COUNT_WORD[RUN - 73]} lượt {RUNLIST} liên tiếp ứng dụng báo `enabled` {EN}, `{ST}` trong khi cả {COUNT_WORD[RUN - 73]} lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt. Đầu lượt {N['next_run']} nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm."))
REST = REST.replace("và của báo giá ở mức 2;", "và của báo giá ở mức 3;")
assert "và của báo giá ở mức 3;" in REST
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST
c.lesson(f"Hai bài học trên PostgreSQL lab khi viết module hợp đồng ở lượt {RUN}: (1) trong trigger chuyển trạng thái dạng `CASE ... ELSE 'nobody' END`, phải viết `IF wanted = 'nobody' OR (...)` vì hai vế kiểm vai trò bỏ qua `'nobody'` và để lọt chuyển trạng thái cấm ở SQL thô; (2) không đặt `SELECT ... FOR UPDATE` lên hàng cha (`commercial_contracts`) trong đường chỉ thêm hàng con (`create_annex`), vì khóa ngoại PostgreSQL (`FOR KEY SHARE`) phải chờ `FOR UPDATE` của hàng cha và làm treo phép thử đua ghi qua kết nối thứ hai. Lượt {RUN}.")
print(c.write())
if not DRY:
    facts = {"run": RUN, "at": AT, "day": DAY, "item": ITEM, "code": CODE, "prev": PREV, "lock": LOCKFULL, "calls": CALLS, "app": APPF["app"],
             "counters_before": values, "counters_after": NEW_COUNTERS, "review": N, "default": D, "collected": COLLECTED,
             "contracts_sqlite": CSQL, "contracts_lab": CLAB3, "quotes_commercial_lab": QCLAB, "mutations": MUTS,
             "fingerprint": FP12, "fingerprints_before": KEYS[-4][:12], "fingerprint_count": len(KEYS), "appends": APPENDS,
             "items": {"total": len(items), "done": DONE, "tally": dict(tally)}, "gap": GAP, "prev_release": PREV_RELEASE,
             "grown": GROWN_TOTAL, "files": sorted(FILES), "insertions": ADDED, "lines_read": LINES_READ}
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts-85.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")
