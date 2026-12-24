"""Run 86: close AD-58 at L3 in lab. Item files committed at 424b4f4 (17 files: #/contracts UI, Chromium journey
tests/browser_contracts.py, forward migration 004_quote_step_nobody.sql fixing wanted='nobody' in quote_step at v4,
updated docs/COMMERCIAL-QUOTES.md and AGY-03 rows in IMPLEMENTATION_STATUS.md & PR9-TRACEABILITY.md).
This script updates fields 5, 6, 10, 11, 14, 15 within review-10 caps (<=700 field 10, <=500 field 11), moves the AD-58
sheet from ledger section 8 to archive part E with «Kết quả» and «Thách thức dành cho người phản biện», updates sections
0, 7, 9, 12 (DONE 22, OPEN 37, IN_PROGRESS 0, BLOCKED 3; counters [86, 85, 1, 12, 4, 20]; Lab quotes line level 4;
fingerprint 1855f6266233 with 204 keys; schedule 13th consecutive paused run), writes archive journal + 1 decision + 2
measurements, and adds lesson 137. Next run (87): open AD-57 by a 15-field sheet before code.
Usage: r86.py <repo> <W> [--dry] [--provisional]"""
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

PREFIX, PREV, CODE, ITEM, NEXT = "AD-58g", "d341e84", "424b4f4", "AD-58", "AD-57"
EVIDENCE = W / "evidence" / "AD-58"
c = Closing(repo, W, DRY, "r86")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
FILES = [
    "app/static/app.js", "app/static/contract-desk.css", "app/static/contract-desk.js", "app/static/design-system.css",
    "app/static/index.html", "app/static/interface-icons.svg", "app/static/screens.js",
    "docs/COMMERCIAL-QUOTES.md", "docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md",
    "migrations/apply.py", "migrations/quotes/004_quote_step_nobody.sql", "migrations/quotes_contract.py",
    "migrations/registry-runtime.lock.json",
    "tests/browser_contracts.py", "tests/test_contracts.py", "tests/test_quotes.py",
]
c.fact(names=["AD-58", "AD-57", "AD-60", "AD-59", "AD-61", "AD-07", "AD-35", "AD-38", "AD-49", "AD-50", "AGY-03", "SAA-09", "G-10"],
       tools=["r86.py", "004_quote_step_nobody.sql", "001_catalog.sql", "002_withdrawn_draft_hidden.sql", "003_contracts.sql", "PR16-ONBOARDING.md"],
       steps=[1, 2, 3, 4, 5, 6, 7, 8], status=[200, 201, 404, 409, 422, 42501, 55000],
       viewports=[1440, 820, 390, 900, 1000, 844], caps=[700, 500], fields_count=15, tables=6, pages=2, shots=18)


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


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


# --- facts: Git, lock, model, automation, tests, browser observations, fingerprints, default suite --------------------------------------
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
c.commits(PREV, {CODE: sorted(FILES)})
NUMSTAT = {row.split("\t")[2]: (int(row.split("\t")[0]), int(row.split("\t")[1])) for row in git("show", "--numstat", "--format=", CODE).splitlines()}
ADDED = c.fact(insertions=sum(a for a, _ in NUMSTAT.values()), deletions=sum(d for _, d in NUMSTAT.values()), files=len(NUMSTAT))["insertions"]
assert len(NUMSTAT) == 17 and ADDED == 862, NUMSTAT
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-before.txt" if PROVISIONAL else f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-58f-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 30, GAP

QRED = verdict(f"{PREFIX}-quote-step-red-lab.log")
BRED = verdict(f"{PREFIX}-browser-red.log")
QCLAB = verdict(f"{PREFIX}-quotes-contracts-lab.log")
QCSQL = verdict(f"{PREFIX}-quotes-contracts-sqlite.log")
JOUR = verdict(f"{PREFIX}-journeys.log")
assert QRED[0] == "1" and BRED[0] == "1" and QCLAB[1] == "26" and (QCSQL[1], QCSQL[2]) == ("13", "13") and JOUR[1] == "5"
assert "All checks passed!" in c.log(f"{PREFIX}-ruff-1.log") and "RESULT: APPROVED" in c.log(f"{PREFIX}-lock-check-3.log")
assert "Migrations and releases are current." in c.log(f"{PREFIX}-lab-migrate-1.log")
OBS = json.loads((EVIDENCE / "browser-contracts" / "browser-contracts-observations.json").read_text(encoding="utf-8"))
MIN_LIGHT = min(r["minimum_ratio"] for r in OBS["readings"] if r["theme"] == "light")
MIN_DARK = min(r["minimum_ratio"] for r in OBS["readings"] if r["theme"] == "dark")
assert len(OBS["readings"]) == 18 and all(r["contrast_failures"] == 0 and r["running_motion"] == 0 and r["reflow"] for r in OBS["readings"])
c.fact(obs_steps=OBS["steps"], min_light=MIN_LIGHT, min_dark=MIN_DARK, readings_count=len(OBS["readings"]))

APPEND_AT = datetime.fromtimestamp((W / "logs" / f"{PREFIX}-lock-append-1.log").stat().st_mtime).strftime("%H:%M")
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FP12 = c.fact(fingerprints=[KEYS[-1][:12], KEYS[-2][:12]], fingerprint_count=len(KEYS), append_at=APPEND_AT, prev_fp_count=len(KEYS) - 1)["fingerprints"][0]
assert len(KEYS) == 204 and KEYS[-1].startswith("1855f6266233") and KEYS[-2].startswith("e988ca1723de"), (len(KEYS), KEYS[-2:])

san = c.rows[c._line("| Sàn test |")]
trust_text(san)
HEAD = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \((.*)$", san)
OLDNUM = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", HEAD.group(4))
assert HEAD and HEAD.group(3) == "2882088", san[:200]
OLD = c.fact(old=[int(OLDNUM.group(n)) for n in (1, 2, 3, 4)])["old"]
if PROVISIONAL:
    D = c.fact(provisional_default={"passed": 729, "skipped": 442, "subtests": 43, "seconds": "380.00", "exit": 0, "line": "729 passed, 442 skipped, 43 subtests passed in 380.00s"})["provisional_default"]
else:
    D = c.pytest_log(f"{PREFIX}-default.log", tree=CODE)["pytest"]
    assert D["exit"] == 0, D
assert (D["passed"], D["skipped"], D["subtests"]) == (OLD[1], OLD[2], OLD[3]), (D, OLD)
COLLECTED, PASSED, SKIPPED, SUBTESTS = D["passed"] + D["skipped"], D["passed"], D["skipped"], D["subtests"]
SECS = c.fact(seconds_comma=D["seconds"].replace(".", ","))["seconds_comma"]
LINES_READ = c.fact(lines_read=sum(1 for row in (W / "tmp" / "r86-ledger-wrap.txt").read_text(encoding="utf-8").split("\n") if row.strip()))["lines_read"]

# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [85, 84, 1, 12, 3, 19], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5), sched.group(8)) == ("10", "11", "90", "97"), (sched and sched.groups())
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
RUN = values[0] + 1
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, review_no=int(sched.group(3)), next_review_no=int(sched.group(4)), next_review_run=int(sched.group(5)),
           next_r32=int(sched.group(8)), since8=values[4], counters=values)
items_before = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tb = Counter(r.rstrip().split("|")[-2].strip() for r in items_before)
blocked = [r.split("|")[1].strip() for r in items_before if r.rstrip().endswith("| BLOCKED-OWNER |")]
assert (len(items_before), tb["DONE"], tb["OPEN"], tb["IN_PROGRESS"], tb["BLOCKED-OWNER"], blocked) == (62, 21, 37, 1, 3, ["AD-35", "AD-49", "AD-50"]), (len(items_before), tb, blocked)
c.tally_folded()
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
PAUSED = c.fact(enabled=EN, paused_runs=list(range(74, RUN + 1)))["paused_runs"]
COUNT_WORD = {12: "mười hai", 13: "mười ba", 14: "mười bốn"}
RUNLIST = ", ".join(str(x) for x in PAUSED[:-1]) + f" và {PAUSED[-1]}"
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]

# --- grow AD-58 sheet within review-10 caps (<=700 field 10, <=500 field 11), then move sheet to archive part E --------------------------
HEADING = f"### {ITEM} · "
h = c._line(HEADING)
e = next(k for k in range(h + 1, len(c.rows)) if c.rows[k].startswith(("### ", "## ")))
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[k]).group(1): len(c.rows[k]) for k in range(h, e) if re.match(r"^\| \d+\. ", c.rows[k])}
for k in range(h, e):
    trust_text(c.rows[k])
c.brief(HEADING, "5. Current baseline commit", f"Lúc đóng (lượt {AT} ngày {DAY}): tệp hoàn tất ở `{CODE}`, sàn bộ mặc định đo trên cây sạch `{CODE}`.")
c.brief(HEADING, "6. Scope", f"Tiến độ lượt {AT} ngày {DAY}: trang phần hai `#/contracts` với hành trình Chromium, vá trigger `quote_step()` (`004_quote_step_nobody.sql` mức 4), cập nhật `docs/COMMERCIAL-QUOTES.md` cùng dòng AGY-03 và đóng hạng mục.")
c.brief(HEADING, "10. Acceptance criteria",
        f"Đối chiếu lúc đóng lượt {AT} ngày {DAY} (`{CODE}`): (1) phần một và phần hai đạt trên SQLite và PostgreSQL lab, gồm vá `wanted = 'nobody'` của `quote_step()` (`004_quote_step_nobody.sql`, đỏ trước khi sửa); (2) trang `#/quotes` và `#/contracts` đạt ở 1440/820/390 px, sáng/tối, bàn phím (đã mở ảnh 390 px từng vai); (3) tài liệu `docs/COMMERCIAL-QUOTES.md` và dòng AGY-03 cập nhật, ruff đạt, bộ mặc định giữ sàn, fingerprint `{FP12}` ghi trước migrate. Đóng ở mức L3 trong lab.")
c.brief(HEADING, "11. Test requirements",
        f"Kết quả lượt {RUN}: đỏ trước khi sửa (`quote_step` lab 1 lỗi; `browser_contracts.py` 1 lỗi). Sau sửa: `test_quotes.py` + `test_contracts.py` SQLite 13/13, lab 26/26; hành trình Chromium 5/5 (18 ảnh mới, tương phản >= {MIN_LIGHT:.3f}/{MIN_DARK:.3f}); ruff đạt; bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, không đổi số); fingerprint `{FP12}`.")
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/evidence/AD-58/browser-contracts/` (18 ảnh và `browser-contracts-observations.json`), `$W/logs/AD-58g-*` (trừ token), `closing-facts-86.json`, `summary-lines-86.txt`, `spotcheck-86.txt`, `$W/tmp/r86.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: `AD-58` đóng ở mức L3 trong lab (phiếu, kết quả và thách thức phản biện chuyển sang lưu trữ phần E); lượt {N['next_run']} lấy khóa bằng mã `{NEXT}` và mở hạng mục bằng phiếu 15 trường ở mục 8 trước khi viết mã.")
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[k]).group(1): len(c.rows[k]) for k in range(h, e) if re.match(r"^\| \d+\. ", c.rows[k])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in ("5", "6", "10", "11", "14", "15")})["grown"]
assert GROWN["10"] <= 700 and GROWN["11"] <= 500, GROWN

sheet = list(c.rows[h:e])
while sheet and sheet[-1] == "":
    sheet.pop()
assert len(sheet) == 23 and sheet[6] == "| Trường | Nội dung |" and sheet[22].startswith("| 15. Stop, rollback, handoff |"), (len(sheet), sheet[6], sheet[-1][:40])
assert c.rows[h - 1] == "" and c.rows[e - 1] == "" and c.rows[e].startswith("## 9. Milestone hiện tại và tiêu chí")
trust_text(*sheet)
del c.rows[h:e]

OPENED = git("log", "--format=%h", "-S", HEADING, "--", "docs/AMC-AUTO-DEV-LEDGER.md").splitlines()[-1]
assert OPENED == "dd78d98", OPENED
c.fact(opened=OPENED)
CLOSING = (
    f"Đóng ở lượt định kỳ {AT} ngày {DAY}. Mức đạt: L3 trong lab (tích hợp đã xác minh trong lab: pytest trên SQLite và PostgreSQL lab, hành trình Chromium trên máy chủ cục bộ, kiểm kê mã định danh và kiểm tra đột biến); "
    f"không phải đánh giá bảo mật độc lập và không phải nghiệm thu nghiệp vụ L4. Phiếu mở ở commit `{OPENED}`; phần ghi sổ ở commit của dòng lượt cùng tên.")
RESULT = (
    "**Kết quả.** Đóng ở mức L3 trong lab sau bảy lượt có kết quả của hạng mục (lượt 80 mở phiếu, lượt 81 mã phần một `4b4d231`, lượt 82 phép thử chèn đối thủ và hai sửa đổi `32daaa7`, lượt 83 trang `#/quotes` `46a3240`, lượt 84 sửa lọc `sent_at` migration v2 và tài liệu phần một `b6b84ef`, lượt 85 mã phần hai hợp đồng/phụ lục/bản in migration v3 và 4/4 đột biến `2882088`, lượt 86 hoàn tất ở `" + CODE + "`). "
    "(1) Phần một: biểu giá dịch vụ, báo giá theo phiên bản dòng, đơn hàng theo digest lập SOW `AD-07`, trang `#/quotes`, `tests/test_quotes.py` (8 hàm, 14 thu thập, 6/6 đột biến) và `tests/browser_quotes.py` (2 hàm). "
    "(2) Phần hai: hợp đồng lập từ SOW đã ký có hiệu lực, phụ lục đánh số ghép vào tổng hiệu lực và bản in tất định, trang `#/contracts`, `tests/test_contracts.py` (7 hàm, 12 thu thập, 4/4 đột biến) và `tests/browser_contracts.py` (2 hàm, 18 ảnh 1440/820/390 px sáng/tối, tương phản tối thiểu " + f"{MIN_LIGHT:.3f}/{MIN_DARK:.3f}" + "). "
    "(3) Lượt đóng phát hiện và vá lỗi SQL thô `wanted = 'nobody'` trong `amc_acl.quote_step()` bằng phép thử cháy trước (`AD-58g-quote-step-red-lab.log`) và migration tiến `004_quote_step_nobody.sql` (`amc_acl.quote_versions` mức 4). "
    "(4) Tài liệu đầy đủ `docs/COMMERCIAL-QUOTES.md`, cập nhật dòng AGY-03 của `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md`, ghim đủ các tuyến POST có mã định danh trong thân (`tests/test_body_identifier_inventory.py`). "
    f"(5) Sau sửa: `test_quotes.py` + `test_contracts.py` đạt SQLite 13/13 và PostgreSQL lab 26/26; hành trình Chromium (`browser_contracts.py`, `browser_quotes.py`, `browser_commercial.py`) đạt 5/5; ruff đạt; fingerprint `{FP12}` (204 khóa) ghi trước lab migrate; bộ mặc định trên `{CODE}`: {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, {SUBTESTS} subtest đạt ({SECS} s).")
CHALLENGE = (
    "**Thách thức dành cho người phản biện.** (1) Một mô hình, một phiên viết mã, phép thử, hành trình và tài liệu; chưa có người phản biện độc lập; «L3 trong lab» chỉ chứng minh tích hợp trong lab, không phải nghiệm thu nghiệp vụ L4 và không phải đánh giá bảo mật độc lập. "
    "(2) Toàn bộ dữ liệu là tổng hợp trong sandbox: không có hóa đơn, thuế, chiết khấu nhiều cấp, chuyển đổi tiền tệ, cổng thanh toán, thông báo tự động khi có bản mới hay nhà cung cấp chữ ký số pháp lý; bốn câu hỏi pháp lý/thương mại/thuế/chữ ký số vẫn mở chờ chủ dự án ở mục 10 và mục 11. "
    "(3) Lỗi `wanted = 'nobody'` trong `quote_step()` chỉ bị phát hiện sau khi cùng mẫu trigger lộ lỗi ở `003_contracts.sql`: các trigger SQL cũ hơn ngoài dòng `quotes/` chưa được kiểm lại theo mẫu tương tự trong lượt này. "
    "(4) Hành trình Chromium (`browser_quotes.py`, `browser_contracts.py`) chạy trên SQLite cục bộ, không thuộc bộ mặc định (AD-38) và chưa chạy trên PostgreSQL lab; bộ PostgreSQL đầy đủ chạy lần gần nhất ở cây `3f627c5` trước khi mở `AD-58`. "
    "(5) Phép thử đua ghi dùng một đối thủ chèn qua kết nối thứ hai đúng lúc tra trước khi ghi, không phải tải đồng thời nhiều tiến trình thật; bản in là văn bản thuần tất định (`text/plain` trong JSON), chưa xuất PDF có chữ ký số hay đóng dấu thời gian pháp lý.")
f_idx = next(n for n, line in enumerate(c.arows) if line.startswith("## F. Kiểm chứng lịch tự động"))
assert c.arows[f_idx - 1] == "" and c.arows[f_idx - 2].startswith("**Thách thức dành cho người phản biện.**")
assert not any(line.startswith("### AD-58 ") for line in c.arows)
BLOCK = [sheet[0], "", CLOSING, "", sheet[2], "", sheet[4], "", *sheet[6:], "", RESULT, "", CHALLENGE]
c.arows[f_idx - 1:f_idx - 1] = BLOCK
c.fact(block=len(BLOCK))

# --- archive: journal, one decision, two measurements ------------------------------------------------------------------------------------
c.journal(
    f"| 2026-12-14, {LOCK} đến {AT} | {ITEM} | Hoàn tất và đóng `AD-58` ở mức L3 trong lab (`{CODE}`, {ADDED} dòng thêm trong {len(NUMSTAT)} tệp). "
    "(1) Vá lỗ hổng SQL thô `wanted = 'nobody'` trong `amc_acl.quote_step()` của `001_catalog.sql`: phép thử cháy trước trên PostgreSQL lab đỏ (`AD-58g-quote-step-red-lab.log`: `UPDATE quotes SET state='draft'` trên báo giá `ordered` từng lọt trả `None` thay vì `42501`); thêm migration tiến `migrations/quotes/004_quote_step_nobody.sql` (`amc_acl.quote_versions` mức 4), cập nhật `apply.py`, `quotes_contract.py` và cổng khởi động, ghi fingerprint `" + FP12 + "` (204 khóa) trước `auto_lab.py migrate`; chạy lại `test_quotes.py` + `test_contracts.py` đạt SQLite 13/13 và PostgreSQL lab 26/26. "
    "(2) Giao diện phần hai `#/contracts` (`app/static/contract-desk.js`, `contract-desk.css`, nối dây 5 tệp tĩnh) và hành trình Chromium `tests/browser_contracts.py` (đỏ trước mã: `AD-58g-browser-red.log`): nhân viên lập hợp đồng từ SOW đã ký, sửa nháp theo digest, gửi, thêm/rút phụ lục, chấm dứt, mở bản in; khách chỉ thấy hợp đồng đã gửi của mình, ký hợp đồng và phụ lục theo digest, mở bản in ghép phụ lục đã ký; `viewer`/khách khác/tenant khác cách ly; chạy cùng `browser_quotes.py` + `browser_commercial.py` đạt 5/5 (18 ảnh 1440/820/390 px sáng/tối, tương phản tối thiểu " + f"{MIN_LIGHT:.3f}/{MIN_DARK:.3f}" + ", đã mở ảnh 390 px từng vai trước commit). "
    "(3) Cập nhật `docs/COMMERCIAL-QUOTES.md` đủ cả hai phần và dòng AGY-03 ở `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md`; ruff đạt. "
    f"Bộ mặc định trên cây sạch `{CODE}`: {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, {SUBTESTS} subtest, {SECS} s, không đổi sàn). Chuyển phiếu `AD-58` sang lưu trữ phần E kèm «Kết quả» và «Thách thức dành cho người phản biện». "
    f"Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ mười ba liên tiếp ({GAP} phút sau lượt trước). Sổ do tác tử chỉ đọc đọc trọn ({LINES_READ} dòng bọc không trống). | `{CODE}` (vá trigger v4, trang `#/contracts`, hành trình Chromium, tài liệu AGY-03, khóa runtime) và commit sổ của lượt này | `test_quotes.py` + `test_contracts.py` SQLite 13/13, lab 26/26; hành trình Chromium 5/5; bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua); `$W/logs/AD-58g-*`, `$W/evidence/AD-58/browser-contracts/` | Lượt {N['next_run']}: mở `{NEXT}` bằng phiếu 15 trường ở mục 8 trước khi viết mã |")
c.decision(
    f"| {DAY} | Đóng `AD-58` ở mức L3 trong lab sau khi hoàn tất màn hình riêng `#/contracts` (`app/static/contract-desk.js`), hành trình Chromium 5/5, vá trigger `quote_step()` bằng migration tiến `004_quote_step_nobody.sql` (mức 4) và cập nhật tài liệu `docs/COMMERCIAL-QUOTES.md` cùng dòng AGY-03 | Tách `#/contracts` khỏi `#/quotes` giữ nguyên hành trình phần một không vỡ bố cục 390 px và tách rõ chặng trước/sau SOW; vá `wanted = 'nobody'` bằng migration tiến giữ bất biến lịch sử migration cũ và bịt lỗ hổng SQL thô đã chứng minh đỏ trước khi sửa; mọi tiêu chí trường 10 đã đạt và đối chiếu | Nhồi hợp đồng vào trong `#/quotes` (tăng chiều dài màn hình 390 px và trộn hai luồng); giữ `AD-58` mở thêm một lượt khi phần còn lại (hóa đơn, thuế, chữ ký số) thuộc quyền chủ dự án | Các phần ngoài sandbox và 4 câu hỏi thương mại/pháp lý/thuế/chữ ký số giữ mở cho chủ dự án; bộ PostgreSQL đầy đủ chạy lại khi kết thúc giai đoạn | Vòng tự động |")
c.measure(
    f"| `tests/test_quotes.py` + `tests/test_contracts.py` và hành trình Chromium (`browser_contracts.py`, `browser_quotes.py`, `browser_commercial.py`), cây `{CODE}`, lượt {AT} ngày {DAY} | Trước sửa: `quote_step` trên PostgreSQL lab đỏ 1 lỗi (`ordered -> draft` trả `None` thay vì `42501`); `browser_contracts.py` đỏ 1 lỗi trước khi có UI. Sau sửa (`004_quote_step_nobody.sql`, mức 4): SQLite 13 đạt / 13 bỏ qua ({QCSQL[4]} s), PostgreSQL lab 26 đạt / 0 bỏ qua ({QCLAB[4]} s). Hành trình Chromium 5 đạt ({JOUR[4]} s): 18 ảnh 1440/820/390 px sáng/tối, 0 lỗi reflow, 0 lỗi tương phản (tối thiểu {MIN_LIGHT:.3f} sáng / {MIN_DARK:.3f} tối), 0 animation treo; tạo hợp đồng {OBS['steps']['create_contract_ms']} ms, gửi {OBS['steps']['send_contract_ms']} ms, khách ký hợp đồng {OBS['steps']['client_sign_contract_ms']} ms, ký phụ lục {OBS['steps']['client_sign_annex_ms']} ms, mở bản in {OBS['steps']['printable_ms']} ms |")
c.measure(
    f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`, lượt {AT} ngày {DAY} | {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt ({SECS} s). Sàn không đổi số so với `2882088` (phép thử `quote_step` thêm vào hàm có sẵn; hành trình `browser_contracts.py` không thuộc bộ mặc định, AD-38). Ruff 4 thư mục đạt. Fingerprint runtime mới `{FP12}` ({len(KEYS)} fingerprint trong tệp khóa, 1 lần append sau `{KEYS[-2][:12]}` ở mức 203), ghi trước `auto_lab.py migrate` |")

# --- the ledger: sections 7, 9, 12, 0 ----------------------------------------------------------------------------------------------------
c.swap(f"| {ITEM} |",
       "lượt 85: mã phần hai (hợp đồng từ SOW đã ký và phụ lục đánh số, migration v3, 7 hàm phép thử, 4/4 đột biến, `2882088`); còn trang phần hai, tài liệu, cập nhật AGY-03 và phần đóng | IN_PROGRESS |",
       f"lượt 85: mã phần hai (`2882088`); lượt {RUN} ({AT} ngày {DAY}): trang phần hai `#/contracts` + hành trình Chromium, vá `quote_step()` v4, tài liệu `docs/COMMERCIAL-QUOTES.md` + dòng AGY-03 (`{CODE}`); đóng ở mức L3 trong lab, phiếu và thách thức phản biện ở lưu trữ phần E | DONE |")
items_after = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items_after)
DONE = tally["DONE"]
assert (len(items_after), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 22, 37, 0, 3), (len(items_after), tally)
c.items(len(items_after), DONE)
c.fact(tally=dict(tally))
c.replace("| Hạng mục của vòng tự động |",
          f"| Hạng mục của vòng tự động | {len(items_after)} hạng mục (AD-00 đến AD-61): DONE {DONE}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} ({', '.join(blocked)}; chờ chủ dự án) |")
M3 = "**M3 chốt lúc 01:00 ngày"
trust_text(c.rows[c._line(M3)])
c.swap(M3, "việc hiện tại là AD-58 (phần ngoài tín hiệu nghiệm thu của AGY-03), rồi AD-57, AD-60, AD-59.",
       f"AD-58 đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY}; việc hiện tại là {NEXT} (phần ngoài tín hiệu nghiệm thu của SAA-09), rồi AD-60, AD-59.")
c.swap("| Giai đoạn |", "việc hiện tại là AD-58, rồi AD-57, AD-60, AD-59; phần còn lại của M2 chờ chủ dự án",
       f"AD-58 (biểu giá, báo giá, đơn hàng, hợp đồng và phụ lục trong sandbox của AGY-03) đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY}; việc hiện tại là {NEXT}, rồi AD-60, AD-59; phần còn lại của M2 chờ chủ dự án")

c.counters(*NEW_COUNTERS, review_note)
PAUSEDOLD = re.search(r"ở đầu (mười một|mười hai|mười ba) lượt ([\d, ]+) và (\d+) liên tiếp", lich)
assert PAUSEDOLD and [int(x) for x in re.findall(r"\d+", PAUSEDOLD.group(0))] == PAUSED[:-1], (PAUSEDOLD and PAUSEDOLD.groups())
for old, new in (
        (PAUSEDOLD.group(0), f"ở đầu {COUNT_WORD[RUN - 73]} lượt {RUNLIST} liên tiếp"),
        (re.search(r"\(lượt này mở lúc \d\d:\d\d, \d+ phút sau khi lượt \d+ nhả khóa lúc \d\d:\d\d:\d\d\)", lich).group(0), f"(lượt này mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE})"),
        (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (f"{words(values[0]).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1])} lượt có tiến triển", f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển"),
        (f"trong khi cả {COUNT_WORD[values[0] - 73]} lượt vẫn được kích hoạt", f"trong khi cả {COUNT_WORD[RUN - 73]} lượt vẫn được kích hoạt")):
    c.swap("| Lịch |", old, new)
LBOLD = "Đo ở lượt 03:56 ngày 14/12/2026: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; năm dòng migration của support desk, thương mại, thanh toán, PR & Influence và bộ nhận webhook ở mức 1, dòng báo giá và hợp đồng ở mức 3, đọc bằng lệnh từ các bảng phiên bản của lab)"
assert c.rows[c._line("| Lab |")].count(LBOLD) == 1
c.swap("| Lab |", LBOLD, f"Đo ở lượt {AT} ngày {DAY}: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; năm dòng migration của support desk, thương mại, thanh toán, PR & Influence và bộ nhận webhook ở mức 1, dòng báo giá và hợp đồng ở mức 4, đọc bằng lệnh từ các bảng phiên bản của lab)")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-14, {LOCK} đến {AT}: `{ITEM}` (đóng ở mức L3 trong lab), không gọi mô hình. Hoàn tất phần hai và đóng (`{CODE}`): vá lỗ hổng SQL thô `wanted = 'nobody'` của `quote_step()` bằng migration tiến `004_quote_step_nobody.sql` mức 4 (đỏ trước khi sửa), thêm trang `#/contracts` với hành trình Chromium (`browser_contracts.py`, 5/5 cùng `browser_quotes.py` và `browser_commercial.py`, 18 ảnh 1440/820/390 px sáng/tối, đã mở ảnh 390 px từng vai), cập nhật `docs/COMMERCIAL-QUOTES.md` và dòng AGY-03. "
    f"`test_quotes.py` + `test_contracts.py`: SQLite 13/13, PostgreSQL lab 26/26. Bộ mặc định trên cây sạch `{CODE}`: {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, {SUBTESTS} subtest đạt ({SECS} s, không đổi sàn). Ruff đạt; fingerprint `{FP12}` (204 khóa) ghi trước lab migrate. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ mười ba liên tiếp, trong khi lượt vẫn tới |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | Không còn hạng mục IN_PROGRESS: `{ITEM}` (phần ngoài tín hiệu nghiệm thu của AGY-03 trong sandbox: biểu giá, báo giá, đơn hàng lập SOW, hợp đồng từ SOW đã ký, phụ lục đánh số và bản in tất định) đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY} (`{CODE}`; phiếu, kết quả và thách thức phản biện ở lưu trữ phần E). "
    f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{NEXT}` và mở hạng mục bằng phiếu 15 trường ở mục 8 trước khi viết mã, theo dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
c.swap(VK, "`AD-57`, `AD-59` và `AD-60` (phần ngoài tín hiệu nghiệm thu của ba module) còn mở; `AD-58` đang làm;",
       f"`AD-57`, `AD-59` và `AD-60` (phần ngoài tín hiệu nghiệm thu của ba module) còn mở; `AD-58` đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY};")
TAILOLD = re.search(r"Việc kế: trang phần hai \(hợp đồng và phụ lục, mã ở `2882088`\), tài liệu, cập nhật AGY-03 và đóng `AD-58` ở mức L3 trong lab, rồi AD-57, AD-60, AD-59 theo review 8 lần thứ \d+; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi\.", vk)
assert TAILOLD, "tail missing"
c.swap(VK, TAILOLD.group(0),
       f"`AD-58` hoàn tất ở `{CODE}` (trang `#/contracts`, vá `quote_step()` v4, tài liệu đầy đủ `docs/COMMERCIAL-QUOTES.md`, cập nhật AGY-03) và đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY} (phiếu ở lưu trữ phần E). Việc kế: mở `{NEXT}` bằng phiếu 15 trường ở mục 8 trước khi viết mã, rồi AD-60, AD-59 theo review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi.")
c.replace("| Sàn test |", (
    f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DAY} trên cây sạch `{CODE}` (hoàn tất và đóng AD-58: trang `#/contracts`, hành trình `tests/browser_contracts.py` không thuộc bộ mặc định (AD-38), vá `quote_step()` v4 thêm phép thử vào hàm có sẵn, tài liệu AGY-03): {COLLECTED} phép thử thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt ({SECS} s). So với sàn trước đó ({OLD[1]} đạt, {OLD[2]} bỏ qua): không đổi số. Lý do ghi ở trường 11 của phiếu AD-58, nay ở lưu trữ phần E. "
    f"Trước đó, lượt {HEAD.group(1)} ngày {HEAD.group(2)} trên cây `{HEAD.group(3)}` ({HEAD.group(4)}"))
kt = c.rows[c._line("| Kiểm thử |")]
trust_text(kt)
KHEAD = re.search(r"Mặc định \d+ phép thử trên SQLite: \d+ đạt, \d+ bỏ qua, 0 lỗi, 0 xfail, \d+ subtest đạt \(lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, cây `[0-9a-f]{7}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-58 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19 và AD-56 ở lưu trữ phần E\)\.", kt)
assert KHEAD, kt[:220]
c.swap("| Kiểm thử |", KHEAD.group(0),
       f"Mặc định {COLLECTED} phép thử trên SQLite: {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt (lượt {AT} ngày {DAY}, cây `{CODE}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19, AD-56 và AD-58, nay ở lưu trữ phần E).")
fp = c.rows[c._line("| Fingerprint runtime |")]
trust_text(fp)
OLD_FP = re.search(r"fingerprint mới nhất `([0-9a-f]{12})` ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) ", fp)
assert OLD_FP and KEYS[-2][:12] == OLD_FP.group(1), (OLD_FP and OLD_FP.groups(), KEYS[-2][:12])
c.swap("| Fingerprint runtime |", f"fingerprint mới nhất `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}",
       f"fingerprint mới nhất `{FP12}` ghi ở lượt {APPEND_AT} ngày {DAY} sau khi thêm migration tiến `004_quote_step_nobody.sql` (`amc_acl.quote_versions` mức 4, `migrations/apply.py`, `migrations/quotes_contract.py`), {len(KEYS)} fingerprint trong tệp khóa; trước đó fingerprint `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}")
c.swap("| Fingerprint runtime |", f"{len(KEYS) - 1} fingerprint trong tệp khóa (3 lần append trong lượt);",
       f"{len(KEYS) - 1} fingerprint trong tệp khóa lúc đó (3 lần append trong lượt);")
knext = c.rows[c._line("| Kế tiếp |")]
NEXTOLD = re.search(r"Lượt 85 \(\d\d:\d\d\): mã phần hai của AD-58 \(hợp đồng từ SOW đã ký và phụ lục đánh số, migration v3, 7 hàm phép thử, 4/4 đột biến, `2882088`\)", knext)
assert NEXTOLD and knext.rstrip().endswith(NEXTOLD.group(0) + " |"), knext[-240:]
c.tail("| Kế tiếp |", NEXTOLD.group(0), NEXTOLD.group(0) + f"; Lượt {RUN} ({AT}): trang phần hai `#/contracts`, hành trình Chromium 5/5, vá `quote_step()` v4, tài liệu AGY-03 và đóng AD-58 ở mức L3 trong lab (`{CODE}`)")

k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
MIDDLE = (
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{NEXT}` (không còn hạng mục IN_PROGRESS; `AD-58` đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY}) và mở `{NEXT}` (phần ngoài tín hiệu nghiệm thu của SAA-09 trong sandbox: help center, feature flag, cấu hình model, connector, giá nội bộ — chia phần rõ ràng, ưu tiên phần có giá trị thực tế và không đụng bí mật/quyền ngoài) bằng phiếu 15 trường ở mục 8 TRƯỚC khi viết mã cùng quyết định thiết kế ở lưu trữ phần B (mẫu `r80.py`/`r76.py`; trường 4 dẫn `docs/PR16-ONBOARDING.md` và `docs/SUPPORT-DESK.md` hoặc `app/support_desk.py`, giữ nguyên các câu hỏi chủ dự án). "
    f"Giữ quy định review lần thứ {N['review_no']}: tối đa 700 ký tự ở trường 10 và 500 ký tự ở trường 11 mỗi lượt; đối chiếu trường 10 và trường 11 với tệp phép thử bằng lệnh trước khi viết «Chưa làm»; chỉ ghi «có lỗi» sau khi phép thử đỏ trên mã cũ. "
    f"Sau `{NEXT}`: AD-60, AD-59 (review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án); `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. Review 8 lần thứ {N['next_review_no']} mở ở đầu lượt {N['next_review_run']}, lần rà 32 kế ở đầu lượt {N['next_r32']}. "
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). "
    f"Bắt đầu bằng: dòng `| {NEXT} |` ở mục 7, `app/support_desk.py`, `tests/test_support_desk.py`, `docs/PRODUCT_SPEC_V1.md` (mục SAA-09) và `docs/AMC-AUTO-DEV-ARCHIVE.md` phần E (phiếu `AD-06`). Việc dang: không có mã dở; cây sạch sau commit ghi sổ. ")
REST = CP[a1:]
SCHEDOLD = re.search(r"Lịch: ở đầu (mười một|mười hai|mười ba) lượt [\d, và]+ liên tiếp ứng dụng báo `enabled` \d, `\w+` trong khi cả (mười một|mười hai|mười ba) lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt\. Đầu lượt \d+ nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm\.", REST)
assert SCHEDOLD, "schedule sentence missing"
REST = REST.replace(SCHEDOLD.group(0), (
    f"Lịch: ở đầu {COUNT_WORD[RUN - 73]} lượt {RUNLIST} liên tiếp ứng dụng báo `enabled` {EN}, `{ST}` trong khi cả {COUNT_WORD[RUN - 73]} lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt. Đầu lượt {N['next_run']} nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm."))
REST = REST.replace("và của báo giá ở mức 3;", "và của báo giá ở mức 4;")
assert "và của báo giá ở mức 4;" in REST
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST

c.lesson(f"Khi bắt được lỗi mẫu trong trigger SQL mới (`wanted = 'nobody'` bị bỏ qua ở `003_contracts.sql` lượt 85), kiểm ngay các trigger cùng khuôn ở migration trước đó (`amc_acl.quote_step()` ở `001_catalog.sql`): một phép thử SQL thô cháy trước (`UPDATE quotes SET state='draft'` trên báo giá `ordered` trả `None` thay vì `42501`) xác nhận đúng lỗi cũ và vá gọn bằng migration tiến (`004_quote_step_nobody.sql`) trước khi đóng hạng mục. Lượt {RUN}.")
print(c.write())
if not DRY:
    facts = {"run": RUN, "at": AT, "day": DAY, "item": ITEM, "next": NEXT, "code": CODE, "prev": PREV, "opened": OPENED, "lock": LOCKFULL,
             "calls": CALLS, "app": APPF["app"], "counters_before": values, "counters_after": NEW_COUNTERS, "review": N,
             "default": D, "collected": COLLECTED, "quotes_contracts_sqlite": QCSQL, "quotes_contracts_lab": QCLAB, "journeys": JOUR,
             "obs_steps": OBS["steps"], "min_light": MIN_LIGHT, "min_dark": MIN_DARK, "fingerprint": FP12,
             "fingerprints_before": KEYS[-2][:12], "fingerprint_count": len(KEYS), "append_at": APPEND_AT,
             "items": {"total": len(items_after), "done": DONE, "tally": dict(tally)}, "gap": GAP, "prev_release": PREV_RELEASE,
             "grown": GROWN, "files": sorted(FILES), "insertions": ADDED, "lines_read": LINES_READ, "archive_block": len(BLOCK)}
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts-86.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")
