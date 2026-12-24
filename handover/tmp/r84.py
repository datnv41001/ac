"""Run 84: AD-58 client visibility fix for withdrawn-before-sent drafts (API + quotes migration v2 RLS + tests) and part-one
documentation docs/COMMERCIAL-QUOTES.md are committed at b6b84ef; this script records the run within review-10 caps
(<=700 chars field 10, <=500 chars field 11), updates Lab (quotes line at level 2), Fingerprint runtime (0716ec16012b, 200 keys),
Sàn test (+1 passed, +1 skipped -> 1159/723/436/43), Kiểm thử, counters [84, 83, 1, 12, 2, 18], schedule (11th consecutive paused
report), archive (journal, 1 decision, 2 measures) and lesson 135.
Usage: r84.py <repo> <W> [--dry] [--provisional]"""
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

PREFIX, PREV, CODE, ITEM = "AD-58e", "60301a9", "b6b84ef", "AD-58"
FIRST, SECOND, THIRD = "4b4d231", "32daaa7", "46a3240"
EVIDENCE = W / "evidence" / "AD-58"
c = Closing(repo, W, DRY, "r84")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
FILES = ["app/quotes.py", "docs/COMMERCIAL-QUOTES.md", "migrations/apply.py", "migrations/quotes/002_withdrawn_draft_hidden.sql",
         "migrations/quotes_contract.py", "migrations/registry-runtime.lock.json", "tests/browser_quotes.py", "tests/test_quotes.py"]
NAMES = c.fact(names=["AD-58", "AD-57", "AD-60", "AD-59", "AD-61", "AD-07", "AD-35", "AD-49", "AGY-03", "G-10"],
               tools=["r84.py", "PR16-ONBOARDING.md", "COMMERCIAL-QUOTES.md", "002_withdrawn_draft_hidden.sql"],
               steps=[1, 2, 3, 4], status=[404, 409])["names"]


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


# --- facts: Git, lock, model, automation, tests, fingerprint, default suite ---------------------------------------------------------------
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
c.commits(PREV, {CODE: sorted(FILES)})
NUMSTAT = {row.split("\t")[2]: (int(row.split("\t")[0]), int(row.split("\t")[1])) for row in subprocess.run(
    ["git", "-C", str(repo), "show", "--numstat", "--format=", CODE], capture_output=True, text=True, check=True).stdout.strip().split("\n")}
ADDED = c.fact(insertions=sum(a for a, _ in NUMSTAT.values()), deletions=sum(d for _, d in NUMSTAT.values()), files=len(NUMSTAT))["insertions"]
assert len(NUMSTAT) == 8 and ADDED == 150, NUMSTAT
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-before.txt" if PROVISIONAL else f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-58d-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 30, GAP
REDS = verdict(f"{PREFIX}-red-sqlite.log")
REDL = verdict(f"{PREFIX}-red-lab.log")
QSQL = verdict(f"{PREFIX}-quotes-sqlite.log")
QLAB = verdict(f"{PREFIX}-quotes-lab.log")
JOUR = verdict(f"{PREFIX}-journeys.log")
assert (REDS[0], REDL[0]) == ("1", "2") and (QSQL[0], QSQL[1], QSQL[2]) == (None, "7", "7") and (QLAB[0], QLAB[1]) == (None, "14") and (JOUR[0], JOUR[1]) == (None, "3"), (REDS, REDL, QSQL, QLAB, JOUR)
assert "All checks passed!" in c.log(f"{PREFIX}-ruff-1.log") and "RESULT: APPROVABLE" in c.log(f"{PREFIX}-lock-check-1.log")
assert "RESULT: APPROVED" in c.log(f"{PREFIX}-lock-check-2.log") and "Migrations and releases are current." in c.log(f"{PREFIX}-lab-migrate-1.log")
APPENDS = [datetime.fromtimestamp((W / "logs" / f"{PREFIX}-lock-append-1.log").stat().st_mtime).strftime("%H:%M")]
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FP12 = c.fact(fingerprints=[KEYS[-1][:12], KEYS[-2][:12]], fingerprint_count=len(KEYS), appends=APPENDS)["fingerprints"][0]
assert len(KEYS) == 200 and KEYS[-1].startswith("0716ec16012b") and KEYS[-2].startswith("2c5a2fe24b9a"), (len(KEYS), KEYS[-2:])
san = c.rows[c._line("| Sàn test |")]
trust_text(san)
HEAD = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \((.*)$", san)
OLDNUM = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", HEAD.group(4))
assert HEAD and HEAD.group(3) == THIRD, san[:200]
OLD = c.fact(old=[int(OLDNUM.group(n)) for n in (1, 2, 3, 4)])["old"]
if PROVISIONAL:
    D = c.fact(provisional_default={"passed": 723, "skipped": 436, "subtests": 43, "seconds": "370.00", "exit": 0, "line": "723 passed, 436 skipped, 43 subtests passed in 370.00s"})["provisional_default"]
else:
    D = c.pytest_log(f"{PREFIX}-default.log", tree=CODE)["pytest"]
    assert D["exit"] == 0 and "ended" in c.log(f"{PREFIX}-default.log"), D
GROWTH = c.fact(growth=[D["passed"] - OLD[1], D["skipped"] - OLD[2]], collected=D["passed"] + D["skipped"])["growth"]
assert GROWTH == [1, 1] and D["passed"] + D["skipped"] == 1159 and D["subtests"] == OLD[3], (D, OLD)
COLLECTED, PASSED, SKIPPED, SUBTESTS = D["passed"] + D["skipped"], D["passed"], D["skipped"], D["subtests"]
SECS = c.fact(seconds_comma=D["seconds"].replace(".", ","))["seconds_comma"]
LINES_READ = c.fact(lines_read=sum(1 for row in (W / "tmp" / "r84-ledger-wrap.txt").read_text(encoding="utf-8").split("\n") if row.strip()))["lines_read"]
T = c.fact(quote_funcs=8, quote_collected=14, sections=5, field10_cap=700, field11_cap=500, lines_at_1=5, quote_level=2, doc_lines=76, screen390=390)

# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [83, 82, 1, 12, 1, 17], values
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
COUNT_WORD = {10: "mười", 11: "mười một", 12: "mười hai"}
RUNLIST = ", ".join(str(x) for x in PAUSED[:-1]) + f" và {PAUSED[-1]}"
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]

# --- the sheet of AD-58 (ledger section 8): four fields grow strictly within review-10 caps (<=700 / <=500) ------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
FIELDS = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): c.rows[i] for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(FIELDS, key=int) == [str(n) for n in range(1, 16)]
trust_text(*FIELDS.values())
c.brief(HEADING, "10. Acceptance criteria",
        f"Tiến độ lượt {AT} ngày {DAY} (`{CODE}`): sửa lọc `sent_at IS NOT NULL` ở `app/quotes.py` và migration `002_withdrawn_draft_hidden.sql` (RLS `quote_read`, phiên bản báo giá mức 2): báo giá nháp rút trước khi gửi ẩn với khách (404 ở API, 0 dòng ở SQL thô RLS, vắng trên ảnh 390 px), báo giá đã gửi rồi rút vẫn hiện và từ chối đặt hàng (409). Viết tài liệu phần một `docs/COMMERCIAL-QUOTES.md` (5 mục theo `docs/PR16-ONBOARDING.md`, nêu rõ mức đạt và phần chưa làm). Chưa làm: hợp đồng và phụ lục (mở rộng phiếu trước mã), phần đóng ở mức L3 trong lab.")
c.brief(HEADING, "11. Test requirements",
        f"Kết quả lượt {RUN}: `tests/test_quotes.py` (8 hàm, 14 thu thập) đạt SQLite 7/7 và PostgreSQL lab 14/14 (đỏ trước khi sửa: 1 SQLite, 2 lab); `tests/browser_quotes.py` + `tests/browser_commercial.py` đạt 3/3; bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, +1/+1); ruff đạt; fingerprint `{FP12}` ghi trước lab migrate.")
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `docs/COMMERCIAL-QUOTES.md`, `$W/evidence/AD-58/client-sent-390-dark-r84.png`; `$W/logs/AD-58e-red-sqlite.log`, `AD-58e-red-lab.log`, `AD-58e-quotes-sqlite.log`, `AD-58e-quotes-lab.log`, `AD-58e-journeys.log`, `AD-58e-lock-append-1.log`, `AD-58e-lab-migrate-1.log`, `AD-58e-default.log`; công cụ `$W/tmp/r84.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: phần một đã hoàn chỉnh mã, trang, tài liệu (`docs/COMMERCIAL-QUOTES.md`) và bản sửa lọc `sent_at` (`{CODE}`); lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` để (1) mở rộng phiếu ở trường 6, 8 và 10 cho hợp đồng và phụ lục (giữ các câu hỏi chủ dự án, không tự quyết), rồi viết phép thử cháy trước, migration và API; sau đó (2) trang, tài liệu và đóng ở mức L3 trong lab.")
GROWN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) - len(FIELDS[re.match(r"^\| (\d+)\. ", c.rows[i]).group(1)])
         for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert GROWN["10"] <= T["field10_cap"] and GROWN["11"] <= T["field11_cap"] and max(GROWN.values()) <= T["field10_cap"], GROWN
c.fact(grown=GROWN)

# --- archive: journal, one decision, two measurements ------------------------------------------------------------------------------------
c.journal(
    f"| 2026-12-14, {LOCK} đến {AT} | {ITEM} | Hoàn tất phần một của AD-58 (`{CODE}`, {ADDED} dòng thêm trong {len(NUMSTAT)} tệp): (1) sửa lỗi phát hiện khi xem ảnh 390 px ở lượt 83 — báo giá nháp bị rút trước khi gửi (`sent_at` trống) nay ẩn hoàn toàn với người liên hệ khách ở cả `app/quotes.py` (`visible()`) và chính sách đọc RLS của PostgreSQL qua migration tiến `migrations/quotes/002_withdrawn_draft_hidden.sql` (`amc_acl.quote_versions` mức 2, cập nhật `apply.py` và `quotes_contract.py`), trong khi báo giá đã gửi rồi mới rút vẫn hiển thị và từ chối đặt hàng (409); "
    f"phép thử cháy trước trên mã cũ đỏ ở cả hai nhánh (1 lỗi SQLite, 2 lỗi PostgreSQL lab); sau sửa `tests/test_quotes.py` (8 hàm, 14 thu thập) đạt SQLite 7 đạt / 7 bỏ qua và PostgreSQL lab 14 đạt; `tests/browser_quotes.py` bổ sung khẳng định ẩn `QUOTE_WITHDRAW` và chạy cùng `tests/browser_commercial.py`: 3 đạt, đã mở ảnh 390 px xác nhận thẻ biến mất. "
    f"(2) Viết tài liệu phần một `docs/COMMERCIAL-QUOTES.md` ({T['doc_lines']} dòng, 5 mục theo cấu trúc `docs/PR16-ONBOARDING.md`, nêu rõ AD-58 vẫn `IN_PROGRESS` và bốn câu hỏi chờ chủ dự án). "
    f"Bộ mặc định trên cây `{CODE}`: {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, {SUBTESTS} subtest, {SECS} s), sàn tăng 1 đạt và 1 bỏ qua do hàm mới dùng fixture `api`; ruff đạt; fingerprint `{FP12}` (200 khóa) ghi trước khi chạy `migrate` của lab. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ mười một liên tiếp ({GAP} phút sau khi lượt trước nhả khóa). Sổ do một tác tử chỉ đọc đọc trọn ({LINES_READ} dòng bọc không trống); phiên chính đọc các dòng sửa. | `{CODE}` (sửa lọc `sent_at`, migration v2, phép thử, tài liệu phần một, khóa runtime) và commit sổ của lượt này | `tests/test_quotes.py` SQLite 7/7, lab 14/14; hành trình Chromium 3/3; bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua); `$W/logs/AD-58e-*`, `$W/evidence/AD-58/client-sent-390-dark-r84.png` | Lượt {N['next_run']}: mở rộng phiếu trước mã cho hợp đồng và phụ lục của `AD-58`, rồi mã, trang, đóng ở mức L3 trong lab |")
c.decision(
    f"| {DAY} | Siết lọc hiển thị `sent_at IS NOT NULL` cho `client_viewer` bằng migration tiến mới `migrations/quotes/002_withdrawn_draft_hidden.sql` (`amc_acl.quote_versions` mức 2) và `app/quotes.py` thay vì sửa trực tiếp `001_catalog.sql` | Lab đã cài `001_catalog.sql` ở mức 1 nên sửa tệp cũ không cập nhật chính sách RLS trên cơ sở dữ liệu đang chạy; migration tiến bảo đảm cả nâng cấp lab hiện có lẫn cài mới đều áp chính sách `quote_read` mới (còn `quote_line_read` và `order_read` tự thừa kế qua `EXISTS`) và cổng khởi động từ chối nếu thiếu phiên bản 2 | Chỉ lọc ở `app/quotes.py` (để hở chính sách RLS ở cấp SQL thô trên PostgreSQL); sửa tại chỗ `001_catalog.sql` (lab đang chạy không áp lại và làm sai lịch sử phiên bản) | Các dòng tài liệu cũ hơn của lượt 81–83 ghi phiên bản báo giá ở mức 1 (đúng tại thời điểm đó); từ lượt này `amc_acl.quote_versions` giữ phiên bản 1 và 2 | Vòng tự động |")
c.measure(
    f"| `tests/test_quotes.py` trên SQLite và PostgreSQL lab (`AMC_TEST_PG=1`), cây `{CODE}`, lượt {AT} ngày {DAY}; hành trình Chromium | PostgreSQL lab: 14 đạt, 0 bỏ qua, 0 lỗi ({QLAB[4]} s theo pytest) ở lần chạy đầu sau khi cài migration mức 2; SQLite: 7 đạt, 7 bỏ qua ({QSQL[4]} s). Lần cháy trước khi sửa trên cây `{PREV}`: SQLite 1 lỗi, 1 bỏ qua ({REDS[4]} s); PostgreSQL lab 2 lỗi ({REDL[4]} s). Hành trình Chromium (`tests/browser_quotes.py` + `tests/browser_commercial.py`): 3 đạt ({JOUR[4]} s), đã mở ảnh `client-sent-390-dark-r84.png` xác nhận báo giá nháp bị rút trước khi gửi không còn trong danh sách khách |")
c.measure(
    f"| Bộ mặc định trên SQLite, cây `{CODE}`, lượt {AT} ngày {DAY} | {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt ({SECS} s). Sàn tăng 1 đạt và 1 bỏ qua: hàm mới `test_a_draft_withdrawn_before_sending_stays_hidden_from_the_client_while_a_sent_one_stays_visible` dùng fixture `api`. Ruff trên bốn thư mục đạt. Fingerprint runtime mới `{FP12}` ({len(KEYS)} fingerprint trong tệp khóa), ghi sau `{KEYS[-2][:12]}` của lượt 82, trước khi chạy `migrate` của lab |")

# --- the ledger: section 7, counters, schedule, lab, previous run, item in progress, next work, floors, fingerprint, checkpoint ----------
c.swap(f"| {ITEM} |", "lượt 83: trang phần một `#/quotes` và hành trình Chromium (`46a3240`); còn tài liệu phần một, sửa lọc báo giá rút chưa gửi, hợp đồng và phụ lục, phần đóng | IN_PROGRESS",
       f"lượt 83: trang phần một `#/quotes` và hành trình Chromium (`46a3240`); lượt {RUN}: sửa lọc `sent_at` cho báo giá nháp rút trước khi gửi (migration v2) và tài liệu phần một `docs/COMMERCIAL-QUOTES.md` (`{CODE}`); còn hợp đồng và phụ lục, phần đóng | IN_PROGRESS")
c.counters(*NEW_COUNTERS, review_note)
PAUSEDOLD = re.search(r"ở đầu (ba|bốn|năm|sáu|bảy|tám|chín|mười|mười một) lượt ([\d, ]+) và (\d+) liên tiếp", lich)
assert PAUSEDOLD and [int(x) for x in re.findall(r"\d+", PAUSEDOLD.group(0))] == PAUSED[:-1], (PAUSEDOLD and PAUSEDOLD.groups())
for old, new in (
        (PAUSEDOLD.group(0), f"ở đầu {COUNT_WORD[RUN - 73]} lượt {RUNLIST} liên tiếp"),
        (re.search(r"\(lượt này mở lúc \d\d:\d\d, \d+ phút sau khi lượt \d+ nhả khóa lúc \d\d:\d\d:\d\d\)", lich).group(0), f"(lượt này mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE})"),
        (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (f"{words(values[0]).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1])} lượt có tiến triển", f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển"),
        (f"trong khi cả {COUNT_WORD[values[0] - 73]} lượt vẫn được kích hoạt", f"trong khi cả {COUNT_WORD[RUN - 73]} lượt vẫn được kích hoạt")):
    c.swap("| Lịch |", old, new)
LBOLD = "Đo ở lượt 02:40 ngày 14/12/2026: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; sáu dòng migration của support desk, thương mại, thanh toán, PR & Influence, bộ nhận webhook và báo giá, mỗi dòng ở mức 1, đọc bằng lệnh từ các bảng phiên bản của lab)"
assert c.rows[c._line("| Lab |")].count(LBOLD) == 1
c.swap("| Lab |", LBOLD, f"Đo ở lượt {AT} ngày {DAY}: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; năm dòng migration của support desk, thương mại, thanh toán, PR & Influence và bộ nhận webhook ở mức 1, dòng báo giá ở mức 2, đọc bằng lệnh từ các bảng phiên bản của lab)")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-14, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Hoàn tất phần một (`{CODE}`): sửa lọc `sent_at IS NOT NULL` ở `app/quotes.py` và migration tiến `002_withdrawn_draft_hidden.sql` (RLS `quote_read`, phiên bản báo giá mức 2) để báo giá nháp rút trước khi gửi ẩn với khách (404 / 0 dòng RLS / vắng trên ảnh 390 px), trong khi báo giá đã gửi rồi rút vẫn hiện (409 khi đặt); viết tài liệu phần một `docs/COMMERCIAL-QUOTES.md` (5 mục theo `docs/PR16-ONBOARDING.md`). "
    f"`tests/test_quotes.py` (8 hàm): đỏ trước sửa (1 SQLite, 2 lab), sau sửa SQLite 7 đạt / 7 bỏ qua, PostgreSQL lab 14 đạt; hành trình Chromium 3 đạt. Bộ mặc định trên `{CODE}`: {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, {SUBTESTS} subtest đạt ({SECS} s), sàn tăng 1 đạt và 1 bỏ qua. Ruff đạt; fingerprint `{FP12}` ghi trước lab migrate. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ mười một liên tiếp, trong khi lượt vẫn tới |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | `{ITEM}` đang làm (IN_PROGRESS), phần một hoàn chỉnh ở `{FIRST}` (mã), `{SECOND}` (phép thử chèn đối thủ), `{THIRD}` (trang `#/quotes`), `{CODE}` (sửa lọc `sent_at` + migration v2 + tài liệu `docs/COMMERCIAL-QUOTES.md`, lượt {AT} ngày {DAY}): biểu giá, báo giá, đơn hàng, lập SOW, trang và tài liệu phần một đã có; còn hợp đồng và phụ lục, phần đóng ở mức L3 trong lab. "
    f"Quyết định thiết kế ở lưu trữ phần B. Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` mở rộng phiếu cho hợp đồng và phụ lục trước khi viết mã. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
OPENED = re.search(r"đã có mã phần một ở `4b4d231`, phép thử chèn đối thủ và hai sửa đổi ở `32daaa7` \(7 hàm đạt, 6 đột biến bị bắt\), và từ lượt \d\d:\d\d ngày 14/12/2026 trang phần một `#/quotes` ở `46a3240` với hành trình Chromium đạt ở ba độ rộng, sáng và tối\.", vk)
assert OPENED, "AD-58 sentence of run 83 missing"
c.swap(VK, OPENED.group(0), f"phần một đã hoàn chỉnh: mã `{FIRST}`, phép thử chèn đối thủ `{SECOND}`, trang `#/quotes` `{THIRD}`, và từ lượt {AT} ngày {DAY} bản sửa lọc `sent_at` (migration v2) cùng tài liệu `docs/COMMERCIAL-QUOTES.md` ở `{CODE}` (8 hàm đạt trên SQLite và lab, hành trình Chromium 3 đạt).")
TAILOLD = re.search(r"Việc kế: tài liệu phần một của `AD-58` và sửa lọc báo giá nháp rút chưa gửi, rồi hợp đồng và phụ lục, đóng ở mức L3 trong lab, rồi AD-57, AD-60, AD-59 theo review 8 lần thứ \d+; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi\.", vk)
assert TAILOLD, "tail missing"
c.swap(VK, TAILOLD.group(0), f"Việc kế: hợp đồng và phụ lục của `AD-58` (mở rộng phiếu trước mã), rồi đóng ở mức L3 trong lab, rồi AD-57, AD-60, AD-59 theo review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi.")
c.replace("| Sàn test |", (
    f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DAY} trên cây `{CODE}` (sửa lọc `sent_at` của AD-58 và thêm một hàm phép thử dùng fixture `api` trong `tests/test_quotes.py`: 8 hàm, 14 thu thập, 7 đạt, 7 bỏ qua; thêm tài liệu `docs/COMMERCIAL-QUOTES.md` và migration `002_withdrawn_draft_hidden.sql`): {COLLECTED} phép thử thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt ({SECS} s). So với sàn trước đó ({OLD[1]} đạt, {OLD[2]} bỏ qua): thêm {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua, đều do hàm phép thử mới dùng fixture `api`; không phép thử nào khác đổi trạng thái. Lý do ghi ở trường 11 của phiếu AD-58 ở mục 8. "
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
assert OLD_FP and KEYS[-2][:12] == OLD_FP.group(1), (OLD_FP and OLD_FP.groups(), KEYS[-2][:12])
c.swap("| Fingerprint runtime |", f"fingerprint mới nhất `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}",
       f"fingerprint mới nhất `{FP12}` ghi ở lượt {APPENDS[0]} ngày {DAY} sau khi siết lọc `sent_at` cho báo giá nháp rút trước khi gửi (`app/quotes.py`, `migrations/quotes/002_withdrawn_draft_hidden.sql`, `migrations/apply.py`, `migrations/quotes_contract.py`), {len(KEYS)} fingerprint trong tệp khóa; trước đó fingerprint `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}")
c.swap("| Fingerprint runtime |", f"{len(KEYS) - 1} fingerprint trong tệp khóa;", f"{len(KEYS) - 1} fingerprint trong tệp khóa lúc đó;")
knext = c.rows[c._line("| Kế tiếp |")]
NEXTOLD = re.search(r"Lượt 83 \(\d\d:\d\d\): trang phần một `#/quotes` của AD-58 \(`46a3240`\): biểu giá, báo giá, đặt hàng theo digest, lập SOW từ đơn hàng; hành trình Chromium 3 đạt ở ba độ rộng, sáng và tối, bằng bàn phím", knext)
assert NEXTOLD and knext.rstrip().endswith(NEXTOLD.group(0) + " |"), knext[-240:]
c.tail("| Kế tiếp |", NEXTOLD.group(0), NEXTOLD.group(0) + f"; Lượt {RUN} ({AT}): sửa lọc `sent_at` cho báo giá nháp rút trước khi gửi (migration v2) và tài liệu phần một `docs/COMMERCIAL-QUOTES.md` của AD-58 (`{CODE}`)")
k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
MIDDLE = (
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` (đang IN_PROGRESS; phần một đã hoàn chỉnh ở `{FIRST}`, `{SECOND}`, `{THIRD}`, `{CODE}`) và làm phần hai (hợp đồng và phụ lục trong sandbox): "
    "(1) mở rộng phiếu `AD-58` ở trường 6, trường 8 và trường 10 trước khi viết mã (bốn câu hỏi chủ dự án giữ nguyên ở dòng «Chờ chủ dự án» và trường 15; không tự quyết); ghi quyết định thiết kế vào lưu trữ phần B; "
    "(2) viết phép thử cháy trước trên SQLite và PostgreSQL lab (mở ghi chú vận hành về bảng mới trước khi viết mã; có phép thử âm chéo tenant/khách, phép thử kiểm kê mã định danh nếu thêm POST có id, và phép thử chèn đối thủ cho từng nhánh `except`), cài migration (ghi fingerprint trước `auto_lab.py migrate`), API; "
    "(3) trang cho đúng người nhận với hành trình Chromium (1440/820/390 px, sáng/tối, bàn phím; import fixture `client` của `tests/browser_c3_content_gate.py`; mở ảnh 390 px của từng vai trước khi commit); "
    "(4) tài liệu, cập nhật dòng AGY-03 ở `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md`, rà đủ tiêu chí trường 10, viết «Thách thức dành cho người phản biện», đóng `AD-58` ở mức L3 trong lab (phiếu sang lưu trữ phần E). "
    f"Giữ quy định review lần thứ {N['review_no']}: tối đa {T['field10_cap']} ký tự ở trường 10 và {T['field11_cap']} ký tự ở trường 11 mỗi lượt; đối chiếu trường 10 và trường 11 với tệp phép thử bằng lệnh trước khi viết «Chưa làm»; chỉ ghi «có lỗi» sau khi phép thử đỏ trên mã cũ. "
    f"Sau AD-58: AD-57, AD-60, AD-59 (review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án); `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. "
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). "
    f"Bắt đầu bằng: phiếu `{ITEM}` ở mục 8, `docs/COMMERCIAL-QUOTES.md`, `app/quotes.py` và `app/commercial.py`. Việc dang: không có mã dở; cây sạch sau commit ghi sổ. ")
REST = CP[a1:]
SCHEDOLD = re.search(r"Lịch: ở đầu (ba|bốn|năm|sáu|bảy|tám|chín|mười|mười một) lượt [\d, và]+ liên tiếp ứng dụng báo `enabled` \d, `\w+` trong khi cả (ba|bốn|năm|sáu|bảy|tám|chín|mười|mười một) lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt\. Đầu lượt \d+ nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm\.", REST)
assert SCHEDOLD, "schedule sentence missing"
REST = REST.replace(SCHEDOLD.group(0), (
    f"Lịch: ở đầu {COUNT_WORD[RUN - 73]} lượt {RUNLIST} liên tiếp ứng dụng báo `enabled` {EN}, `{ST}` trong khi cả {COUNT_WORD[RUN - 73]} lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt. Đầu lượt {N['next_run']} nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm."))
REST = REST.replace("và của báo giá ở mức 1;", "và của báo giá ở mức 2;")
assert "và của báo giá ở mức 2;" in REST
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST
c.lesson(f"Khi siết lại chính sách đọc RLS của một dòng migration đã cài trong lab, luôn thêm một tệp migration tiến (như `002_withdrawn_draft_hidden.sql` nâng `amc_acl.quote_versions` lên mức 2) thay vì sửa tệp `001`, và chạy phép thử cháy trên cả SQLite lẫn PostgreSQL lab trước khi áp migration để chứng minh cả hai tầng đều bắt đúng ranh giới mới. Lượt {RUN}.")
print(c.write())
if not DRY:
    facts = {"run": RUN, "at": AT, "day": DAY, "item": ITEM, "code": CODE, "first": FIRST, "second": SECOND, "third": THIRD, "prev": PREV, "lock": LOCKFULL,
             "calls": CALLS, "app": APPF["app"], "counters_before": values, "counters_after": NEW_COUNTERS, "review": N, "default": D, "collected": COLLECTED,
             "red_sqlite": REDS, "red_lab": REDL, "quotes_sqlite": QSQL, "quotes_lab": QLAB, "journeys": JOUR, "fingerprint": FP12, "fingerprints_before": KEYS[-2][:12],
             "fingerprint_count": len(KEYS), "appends": APPENDS, "items": {"total": len(items), "done": DONE, "tally": dict(tally)}, "gap": GAP, "prev_release": PREV_RELEASE,
             "grown": GROWN, "files": sorted(FILES), "insertions": ADDED, "lines_read": LINES_READ}
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts-84.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")
