"""Run 103 (AD-54a, item AD-54): the root fix of the coarse-clock ordering of the review history, committed on its own before this
script runs. The sheet of AD-54 (15 fields) is opened in section 8, its section 7 row turns IN_PROGRESS, the risk row of section 11
and the dashboard rows are updated, the runtime fingerprint row of the ledger and the fingerprint table of archive part D get the
new fingerprint; the journal row, one decision, three measurements and one lesson are added.
The default suite ran twice: before the change on the clean tree of the previous records commit and after it on the clean tree of
the item commit. The sheet was written after the code commit of the same run (said in the sheet and in the journal).
Usage: r103.py <repo> <W> [--dry]"""
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
PROV = "--provisional" in sys.argv[3:]  # a dry run may read a marked placeholder of the after-suite log while the suite still runs
assert not PROV or DRY, "the provisional placeholder is for dry runs only"
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git  # noqa: E402

PREFIX, PREV, CODE, ITEM, OTHER = "AD-54a", "3697ec6", "6dac3ab", "AD-54", "AD-60"
FILES = ["app/delivery.py", "migrations/registry-runtime.lock.json", "tests/test_review_lifecycle.py"]
EVIDENCE = W / "evidence" / "AD-54"
DLOG = f"{PREFIX}-default-provisional.log" if PROV else f"{PREFIX}-default.log"
c = Closing(repo, W, DRY, "r103")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "
REDTEST = "tests/test_review_lifecycle.py::test_history_keeps_the_order_of_events_that_share_one_clock_tick"
FLAKED = "tests/test_review_lifecycle.py::test_exact_version_and_independent_rights"


def words(value):
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value == 101:
        return "một trăm lẻ một"
    if 100 <= value < 110:
        return "một trăm" + ("" if value == 100 else " " + units[value - 100])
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
    """(failed, passed, skipped, errors, seconds) read from the last verdict line of one pytest log; None where the line names none."""
    line = next(part for part in reversed(c.log(name).split("\n")) if re.search(r"\d+ (passed|failed|error)(?:, \d+ \w+)* in [\d.]+s", part))

    def take(pattern):
        found = re.search(pattern, line)
        return found.group(1) if found else None

    return c.fact(**{name: (take(r"(\d+) failed"), take(r"(\d+) passed"), take(r"(\d+) skipped"), take(r"(\d+) errors?"), take(r"in ([\d.]+)s"))})[name]


def end_hour(name):
    """The hour a suite log ends («suite end HH:MM:SS», its last line)."""
    last = c.log(name).rstrip().split("\n")[-1]
    found = re.search(r"^suite end (\d\d:\d\d):\d\d$", last)
    assert found, last
    return c.fact(**{name + "_end": found.group(1)})[name + "_end"]


# --- facts: Git, the lock, the model, the automation, the fingerprint, the suites and the tests of the run --------------------------------
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
c.commits(PREV, {CODE: sorted(FILES)})
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
LF = c.fact(lock_day=LOCKFULL.group(1), lock_at=LOCKFULL.group(2)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
CHECKED = re.search(r"now (\d{4})-(\d\d)-(\d\d) (\d\d):(\d\d):\d\d", c.log(f"{PREFIX}-prelock.log"))
CHECKDAY = c.fact(checked_day=f"{CHECKED.group(3)}/{CHECKED.group(2)}/{CHECKED.group(1)}")["checked_day"]
assert CHECKED.group(4) + ":" + CHECKED.group(5) == APPF["app"]["checked"] and CHECKED.group(1) + "-" + CHECKED.group(2) + "-" + CHECKED.group(3) == LOCKFULL.group(1), (CHECKED.groups(), APPF["app"])
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-60k-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL.group(2)) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 60, GAP
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FPN = c.fact(fingerprints=[KEYS[-1][:12], KEYS[-2][:12]], fingerprint_count=len(KEYS), fingerprint_full=KEYS[-1])
assert FPN["fingerprint_count"] == 214 and FPN["fingerprints"] == ["259476d9cfb0", "f10c9a788240"] and len(KEYS[-1]) == 64, (len(KEYS), KEYS[-2:])
FP, FPOLD, FPCOUNT, FPFULL = FPN["fingerprints"][0], FPN["fingerprints"][1], FPN["fingerprint_count"], FPN["fingerprint_full"]
APPEND = c.fact(appended=datetime.fromtimestamp((W / "logs" / f"{PREFIX}-fp-append.log").stat().st_mtime).strftime("%H:%M"))["appended"]
assert "RESULT: APPROVABLE" in c.log(f"{PREFIX}-fp-check-fix.out") and "RESULT: APPROVED" in c.log(f"{PREFIX}-fp-check-post.out") and "Migrations and releases are current." in c.log(f"{PREFIX}-lab-migrate.log")
# The default suite before the change (clean tree of the previous records commit) and after it (clean tree of the item commit).
BT = c.log(f"{PREFIX}-default-before.log")
B = c.pytest_log(f"{PREFIX}-default-before.log", tree=PREV)["pytest"]
assert BT.split("\n")[0].startswith(f"tree {PREV} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ") and BT.rstrip().split("\n")[-1].startswith("suite end "), BT.split("\n")[0]
BFAILED = c.fact(before_failed=re.search(r"(\d+) failed", B["line"]).group(1) if "failed" in B["line"] else "0")["before_failed"]
OLDFLOOR = c.fact(old_floor=[1232, 758, 474, 43])["old_floor"]
DT = c.log(DLOG)
A = c.pytest_log(DLOG, tree=CODE)["pytest"]
assert DT.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ") and A["exit"] == 0, DT.split("\n")[0]
FLOOR = c.fact(floor=[A["passed"] + A["skipped"], A["passed"], A["skipped"], A["subtests"]])["floor"]
GROWTH = c.fact(growth=[FLOOR[1] - OLDFLOOR[1], FLOOR[2] - OLDFLOOR[2]], collected=FLOOR[0] - OLDFLOOR[0])["growth"]
assert FLOOR == [1234, 759, 475, 43] and GROWTH == [1, 1], (FLOOR, GROWTH)
SECS = c.fact(seconds_comma=A["seconds"].replace(".", ","), before_seconds=B["seconds"].replace(".", ","), before_collected=B["passed"] + B["skipped"] + int(BFAILED))["seconds_comma"]
SUITE_AT, BEFORE_AT = end_hour(DLOG), end_hour(f"{PREFIX}-default-before.log")
# The regression test: one run that stopped on the test itself, red on the old code, green after the fix; the file on the lab; two mutations.
RED0, RED, GREEN, LAB, MUT1, MUT2 = (verdict(f"{PREFIX}-{name}.log") for name in ("regression-red0-test-fault", "regression-red", "regression-green", "lab-1", "mutation-1", "mutation-2"))
assert (RED0[0], RED0[1]) == ("1", None) and "TypeError" in c.log(f"{PREFIX}-regression-red0-test-fault.log"), RED0
assert (RED[0], RED[1]) == ("1", None) and "At index 0 diff" in c.log(f"{PREFIX}-regression-red.log") and "('approved', '') != ('comment', 'first')" in c.log(f"{PREFIX}-regression-red.log"), RED
assert (GREEN[0], GREEN[1]) == (None, "1") and (LAB[0], LAB[1]) == (None, "17") and LAB[2] is None, (GREEN, LAB)
assert (MUT1[0], MUT1[1]) == (None, "1") and (MUT2[0], MUT2[1]) == ("1", None) and "pytest exit=1" in c.log(f"{PREFIX}-mutation-2.log"), (MUT1, MUT2)
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log") and "schema version 27 ready" in c.log(f"{PREFIX}-lab-migrate.log")
meta = json.loads(Path(r"C:\Users\PC\.zcode\cli\agents\sess_75dbaddb-edee-4e0e-99f3-390fddebf949\agent_8869263e-b467-4e75-aef0-d83768fdd172\metadata.json").read_text(encoding="utf-8"))
AGENT = c.fact(agent_tokens=meta["totalTokens"], agent_tool_uses=meta["totalToolUseCount"], agent_seconds=round(meta["totalDurationMs"] / 1000))
REPORT = (W / "tmp" / "r103-ledger-read.txt").read_text(encoding="utf-8")
assert REPORT.startswith("LINES READ: 501") and "no `### AD-54` sheet" not in REPORT and "Sheet `### AD-54` in section 8: NO." in REPORT, REPORT[:80]
T = c.fact(fields=15, seed=54054, lesson_run=79, first_met="01:19", variants=2, rank=5, python="3.12.16", zero=0)
# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [102, 100, 2, 27, 3, 3], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5)) == ("12", "13", "107"), sched and sched.groups()
assert "lần rà 32 gần nhất ở đầu lượt 22:04 ngày 14/12/2026 (lần thứ ba), lần kế ở đầu lượt 131 " in lich
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
RUN = values[0] + 1
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]
items = [r for r in c.rows if re.match(ITEM_ROW, r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 23, 35, 1, 3), (len(items), tally)
c.items(len(items), DONE)
c.fact(tally=dict(tally))
TALLY = c.tally_folded()["tally"]
assert TALLY == values[3] == 27, TALLY
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, after_next=RUN + 2, review_no=int(sched.group(3)), next_review_run=int(sched.group(5)), next_r32=131, since8=values[4], since32=values[5],
           counters=values, lines=501, agent=AGENT, open_after=tally["OPEN"] - 1, in_progress_after=tally["IN_PROGRESS"] + 1)
L102 = dict(line.split("=", 1) for line in (W / "evidence" / "AD-60" / "labels-102.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
# --- section 8: the sheet of AD-54 is opened (written after the code commit of this run: said in the sheet) --------------------------------
SHEET = [
    f"### {ITEM} · Thứ tự lịch sử duyệt khi đồng hồ thô: sự kiện của một bản duyệt giữ đúng thứ tự ghi",
    "",
    f"Phiếu mở lúc {AT} ngày {DAY}, sau khi mã của hạng mục đã commit ở `{CODE}` trong cùng lượt: sai trình tự «phiếu trước mã» (quyết định thiết kế có trước mã, ghi ở lưu trữ phần B); ghi lại ở đây để lượt sau không lặp lại. Khóa lượt lấy với mã `{ITEM}`.",
    "",
    f"Ưu tiên bậc {T['rank']} (lỗi chức năng), xếp trước giao diện phần bốn của AD-60 theo checkpoint của lượt 102. Phụ thuộc: module bàn giao (`app/delivery.py`), bảng `review_entries`, lược đồ 27. Rủi ro: dấu thời gian trôi về sau một micrô giây mỗi sự kiện (vô hại); hai người ghi cùng lúc vào một bản duyệt trên PostgreSQL chờ nhau ở khóa tư vấn; dữ liệu cũ có dấu trùng giữ thứ tự cũ.",
    "",
    "| Trường | Nội dung |",
    "|---|---|",
    f"| 1. Task ID | {ITEM}. Mỗi lượt của hạng mục lấy khóa với mã `{ITEM}`. |",
    f"| 2. Background | Lịch sử duyệt của một bản duyệt (`review_entries`) được đọc theo `created_at` rồi `id`; `id` là UUID ngẫu nhiên và `created_at` lấy giờ đồng hồ lúc ghi. Trên máy có đồng hồ bước {c.fact(step_ms='15,6')['step_ms']} ms hai sự kiện ghi liên tiếp nhận cùng dấu, nên UUID quyết định thứ tự: đo ở lượt {T['first_met']} ngày 12/12/2026 và gặp lại ở lượt {N['prev']}, bộ mặc định đỏ ở `{FLAKED}`. |",
    "| 3. Business objective | Người duyệt và người tiếp quản đọc đúng trình tự sự kiện của một bản duyệt (bình luận rồi quyết định), và bộ mặc định không đỏ ngẫu nhiên vì phép thử thời điểm. |",
    f"| 4. Canonical references | `app/delivery.py` (`event_list`, `append`, `next_entry_stamp`), `app/delivery_models.py` (`ReviewEntry`), `tests/test_review_lifecycle.py`; cách làm đã dùng ở lượt {T['lesson_run']} cho báo giá (dấu giờ sau dòng mới nhất của phạm vi). |",
    f"| 5. Current baseline commit | `main` tại `3697ec6` trước khi sửa; mã của hạng mục ở `{CODE}`. |",
    f"| 6. Scope | Một việc: sự kiện mới của một bản duyệt nhận dấu thời gian sau mọi sự kiện sẵn có của bản đó; một phép thử hồi quy tất định; fingerprint runtime `{FP}`. |",
    "| 7. Non-scope | Không thêm cột hay migration; không viết lại dấu của dữ liệu cũ; không đổi cách sắp danh sách bản duyệt (`client_reviews`, cũng theo `created_at` rồi `id`: hai bản duyệt cùng dấu có thể đổi chỗ, ghi ở trường 15). |",
    f"| 8. Functional requirements | `append()` ghi `created_at` bằng `next_entry_stamp()`: trên PostgreSQL lấy `pg_advisory_xact_lock(hashtextextended('review_entries:' || id, {T['seed']}))`, đọc sự kiện mới nhất của bản duyệt, trả giờ lớn hơn giữa đồng hồ và «mới nhất cộng một micrô giây»; `event_list()` giữ thứ tự `created_at`, `id`. |",
    "| 9. Technical constraints | Không đổi RLS, quyền ghi, khóa chính, chỉ mục duy nhất `uq_review_terminal`; một câu lệnh khóa tư vấn chỉ trên PostgreSQL; SQLite giữ nguyên; mỗi lần đổi `app/` thì `auto_runtime_lock.py check`, `append --reason`, rồi migrate của lab. |",
    f"| 10. Acceptance criteria | Phép thử hồi quy với đồng hồ đứng yên và `id` giảm dần: mã cũ cho `['approved', 'comment second', 'comment first']` (đỏ), mã mới cho `['comment first', 'comment second', 'approved']` với ba dấu khác nhau (xanh) trên SQLite và PostgreSQL lab; một đột biến (trả về giờ đồng hồ) bị phép thử bắt; bộ mặc định sau khi sửa 0 lỗi ({FLOOR[0]} thu thập, {FLOOR[1]} đạt). Chưa làm: đóng hạng mục ở mức L3 («Thách thức dành cho người phản biện», phiếu sang lưu trữ phần E). |",
    f"| 11. Test requirements | `{REDTEST}` ({T['variants']} biến thể của fixture `api`): đỏ trên mã cũ ở `$W/logs/AD-54a-regression-red.log`, xanh sau khi sửa ở `AD-54a-regression-green.log`; cả tệp trên PostgreSQL lab: {LAB[1]} đạt (`AD-54a-lab-1.log`); đột biến: `AD-54a-mutation-2.log` bắt được (`AD-54a-mutation-1.log`: đột biến đọc nhầm tên giờ của chính nó, không phải bằng chứng); ruff đạt trên hai tệp đã đổi. |",
    "| 12. Security requirements | RLS giữ nguyên; khóa tư vấn không đụng quyền; phép thử âm có sẵn của tệp vẫn đạt trên lab. |",
    "| 13. Documentation requirements | Mục 0, 7, 8, 11, 12 của sổ; dòng «Fingerprint runtime»; lưu trữ phần A, B, D. |",
    f"| 14. Required evidence | `$W/evidence/{ITEM}/`; `$W/logs/AD-54a-*` (không kể tệp chứa token); công cụ `$W/tmp/r103.py`. |",
    f"| 15. Stop, rollback, handoff | Hoàn nguyên bằng `git revert` commit `{CODE}` rồi `auto_runtime_lock.py check`. Còn nợ: đóng {ITEM} ở mức L3 ở lượt {N['next_run']}; danh sách bản duyệt cũng sắp theo `created_at` rồi `id` (không sửa ở đây); phiếu của hạng mục này viết sau commit mã (xem dòng mở phiếu). |",
    "",
]
c.add_brief(SHEET)
# --- section 7: the row of AD-54 turns IN_PROGRESS -----------------------------------------------------------------------------------------
R54 = c.rows[c._line(f"| {ITEM} |")]
TAIL54 = "Sửa cần khóa phụ tăng dần (kèm migration) hoặc sắp theo thứ tự chèn; chưa sửa | OPEN |"
assert R54.endswith(TAIL54), R54[-200:]
c.swap(f"| {ITEM} |", TAIL54, f"Sửa gốc ở lượt {RUN} (`{CODE}`): mỗi sự kiện mới nhận dấu thời gian sau sự kiện mới nhất của bản duyệt, khóa tư vấn theo bản duyệt trên PostgreSQL; phép thử hồi quy tất định đỏ trên mã cũ, xanh trên SQLite và PostgreSQL lab; phiếu ở mục 8; còn đóng hạng mục ở mức L3 | IN_PROGRESS |")
# --- archive: fingerprint table (part D), decision, journal, measurements -------------------------------------------------------------------
di = c._table("| Lần | Commit | Interpreter | Fingerprint | Lý do |", lambda s: s == "|---|---|---|---|---|")
assert c.arows[di + 2].startswith("| 6 | trước `256a424`"), c.arows[di + 2][:60]
c.arows[di + 2:di + 2] = [f"| {FPCOUNT} | trước `{CODE}` (cây chưa commit lúc ghi fingerprint, được kiểm bởi bộ mặc định tại `{CODE}`) | cpython-{T['python']} | `{FPFULL}` | {ITEM}: sự kiện của một bản duyệt nhận dấu thời gian sau sự kiện mới nhất của bản đó (`app/delivery.py`) |"]
c.decision(f"| {DAY} | Thứ tự sự kiện trong lịch sử duyệt được giữ bằng dấu thời gian tăng dần: `append()` ghi `created_at` bằng `next_entry_stamp()` (giờ lớn hơn giữa đồng hồ và «sự kiện mới nhất của bản duyệt cộng một micrô giây»; trên PostgreSQL lấy khóa tư vấn `hashtextextended('review_entries:' || id, {T['seed']})` trước khi đọc) "
           f"| Đồng hồ của máy đi theo bước ({c.fact(step_ms2='15,6')['step_ms2']} ms), hai sự kiện của một bản duyệt nhận cùng dấu và UUID ngẫu nhiên quyết định thứ tự (đỏ ở lượt 01:19 ngày 12/12/2026 và ở lượt {N['prev']}); cách này không cần cột hay migration, đã dùng ở lượt 79 cho báo giá, và được kiểm tất định bằng phép thử ghim đồng hồ và `id` "
           f"| Cột khóa phụ tăng dần kèm migration (thêm lược đồ, chính sách và fingerprint cho một lỗi nhỏ); sắp theo thứ tự chèn qua `ctid` (không bền); chỉ ghim phép thử (giấu lỗi) "
           f"| Dấu thời gian trôi về sau vài micrô giây; hai bản duyệt cùng dấu trong danh sách vẫn có thể đổi chỗ (ngoài phạm vi); dữ liệu cũ có dấu trùng giữ thứ tự cũ "
           f"| Vòng tự động (quyết định kỹ thuật, đảo ngược được; chủ dự án có thể bác) |")
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Sửa gốc thứ tự lịch sử duyệt khi đồng hồ thô (`{CODE}`): mỗi sự kiện mới của một bản duyệt nhận dấu thời gian sau sự kiện mới nhất của bản đó, khóa tư vấn theo bản duyệt trên PostgreSQL (`app/delivery.py`). "
    f"Phép thử hồi quy tất định `{REDTEST}` (đồng hồ đứng yên, `id` giảm dần): một lần chạy dừng ở lỗi của chính phép thử (default của cột nhận ngữ cảnh thực thi), đỏ trên mã cũ, xanh sau khi sửa trên SQLite; cả tệp trên PostgreSQL lab {LAB[1]} đạt ({LAB[4]} s); hai đột biến trong bộ nhớ: lần thứ nhất sống sót vì đọc nhầm tên giờ của chính nó, lần thứ hai bị bắt. "
    f"Fingerprint runtime `{FP}` ghi lúc {APPEND} ({FPCOUNT} trong tệp khóa), lab migrate lại. Phiếu {T['fields']} trường của {ITEM} mở ở mục 8 sau khi mã đã commit trong cùng lượt (sai trình tự «phiếu trước mã», ghi ở phiếu); dòng mục 7 sang IN_PROGRESS. "
    f"Bộ mặc định trước khi sửa trên cây sạch `{PREV}`: {B['passed'] + B['skipped'] + int(BFAILED)} thu thập, {B['passed']} đạt, {BFAILED} lỗi, {B['skipped']} bỏ qua ({B['seconds'].replace('.', ',')} s); sau khi sửa trên cây sạch `{CODE}`: {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s); sàn mới. "
    f"Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc). Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ mười lăm liên tiếp, trong khi lượt tới ({GAP} phút sau khi lượt {N['prev']} nhả khóa). "
    f"| `{CODE}` (`app/delivery.py`, `migrations/registry-runtime.lock.json`, `tests/test_review_lifecycle.py`) và commit sổ của lượt này | `{REDTEST}` đỏ rồi xanh; lab {LAB[1]} đạt; bộ mặc định {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest) trên cây `{CODE}`; `$W/logs/AD-54a-*` (không kể tệp chứa token) "
    f"| Lượt {N['next_run']}: đóng {ITEM} ở mức L3; lượt {N['after_next']}: giao diện phần bốn (việc của sự kiện) của trang `#/influence` |")
c.measure(f"| Phép thử hồi quy `{REDTEST}` (đồng hồ đứng yên, `id` giảm dần), cây cũ `{PREV}` rồi cây `{CODE}` | trên mã cũ: {RED[0]} lỗi ({RED[4]} s), lịch sử ra `['approved', 'comment second', 'comment first']`; sau khi sửa trên SQLite: {GREEN[1]} đạt ({GREEN[4]} s); cả tệp `tests/test_review_lifecycle.py` trên PostgreSQL lab (`AMC_TEST_PG=1`): {LAB[1]} đạt ({LAB[4]} s); đột biến trong bộ nhớ: lần thứ nhất ({MUT1[1]} đạt) không phải bằng chứng, lần thứ hai {MUT2[0]} lỗi, bị bắt |")
c.measure(f"| Bộ mặc định trên SQLite trước khi sửa mã, cây sạch `{PREV}`, xong lúc {BEFORE_AT} ngày {DAY} | {B['passed'] + B['skipped'] + int(BFAILED)} phép thử thu thập, {B['passed']} đạt, {BFAILED} lỗi, {B['skipped']} bỏ qua, 0 xfail, {B['subtests']} subtest đạt ({B['seconds'].replace('.', ',')} s); sàn lúc đó {OLDFLOOR[1]} đạt |")
c.measure(f"| Bộ mặc định trên SQLite sau khi sửa mã, cây sạch `{CODE}` (commit của ba tệp hạng mục), xong lúc {SUITE_AT} ngày {DAY} | {FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s). So với sàn trước đó ({OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua): thêm {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua, đều do phép thử mới; phép thử đỏ của lượt {N['prev']} đạt trong lần này |")
# --- the ledger: dashboard rows, section 7 tally, counters, schedule, floors, fingerprint, previous run, next work, checkpoint, risk -------------
DASH = "| Hạng mục của vòng tự động |"
DOLD = "DONE 23, OPEN 35, IN_PROGRESS 1, BLOCKED 3 (AD-35, AD-49, AD-50; chờ chủ dự án)"
assert c.rows[c._line(DASH)].count(DOLD) == 1
c.swap(DASH, DOLD, f"DONE 23, OPEN {N['open_after']}, IN_PROGRESS {N['in_progress_after']} (AD-54, AD-60), BLOCKED 3 (AD-35, AD-49, AD-50; chờ chủ dự án)")
c.counters(*NEW_COUNTERS, review_note)
trust_text(lich)
ACTIVE = re.search(r"ở đầu lượt 101 và lượt 102 \(lượt 102 mở lúc \d\d:\d\d, \d+ phút sau khi lượt 101 nhả khóa lúc \d\d:\d\d:\d\d\), lượt thứ mười bốn liên tiếp báo hoạt động trở lại", lich)
assert ACTIVE
for old, new in (
        (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {CHECKDAY} lúc {APPF['app']['checked']})"),
        (ACTIVE.group(0), f"ở đầu lượt {values[0] - 1} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ mười lăm liên tiếp báo hoạt động trở lại"),
        (f"Một trăm hai lượt định kỳ có khóa tính đến lượt này; trong đó một trăm lượt có tiến triển", f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển")):
    c.swap("| Lịch |", old, new)
assert words(RUN) == "một trăm ba" and words(values[1] + 1) == "một trăm lẻ một"
# The head of the floor row (the run below the floor of run 102) is demoted: the new text ENDS with the whole earlier head.
k = c._line("| Sàn test |")
HEADM = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt \d\d:\d\d ngày \d\d/\d\d/\d{4} trên cây sạch `68762f4` \(", c.rows[k])
assert HEADM and c.rows[k].count(HEADM.group(0)) == 1, HEADM
EARLIER = "Trước đó, lượt " + HEADM.group(0).split("chạy lại ở lượt ", 1)[1]
c.swap("| Sàn test |", HEADM.group(0), f"Mặc định (SQLite): chạy lại ở lượt {SUITE_AT} ngày {DAY} trên cây sạch `{CODE}` (sửa gốc thứ tự sự kiện của lịch sử duyệt của {ITEM}: `app/delivery.py`, thêm một phép thử hồi quy vào `tests/test_review_lifecycle.py`, fingerprint runtime `{FP}`): "
       f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s). So với sàn trước đó ({OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua): thêm {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua, đều do phép thử mới ({T['variants']} biến thể của fixture `api`: một đạt, một bỏ qua khi không có lab); phép thử đỏ của lượt {N['prev']} (`{FLAKED}`) đạt trong lần này; sàn mới {FLOOR[0]}, {FLOOR[1]}, {FLOOR[2]}, {FLOOR[3]}. "
       f"Bộ mặc định chạy lần đầu trong lượt này trên cây sạch `{PREV}` trước khi sửa mã: {B['passed'] + B['skipped'] + int(BFAILED)} thu thập, {B['passed']} đạt, {BFAILED} lỗi, {B['skipped']} bỏ qua, {B['subtests']} subtest đạt ({B['seconds'].replace('.', ',')} s). Lý do ghi ở trường 11 của phiếu {ITEM} ở mục 8. " + EARLIER)
assert c.rows[k].count(EARLIER) == 1
kt = c.rows[c._line("| Kiểm thử |")]
trust_text(kt)
KHEAD = re.search(r"Mặc định \d+ phép thử trên SQLite: \d+ đạt, \d+ bỏ qua, 0 lỗi, 0 xfail, \d+ subtest đạt \(lần đạt sàn gần nhất: lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, cây `[0-9a-f]{7}`; lượt \d\d:\d\d ngày \d\d/\d\d/\d{4} trên cây `([0-9a-f]{7})`: (\d+) đạt, (\d+) lỗi, (\d+) bỏ qua, (\d+) subtest đạt, dưới sàn (\d+) đạt \([^()]+\); sàn và lý do", kt)
assert KHEAD and kt.count(KHEAD.group(0)) == 1, kt[:300]
BELOW = re.search(r"; lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})`: (\d+) đạt, (\d+) lỗi, (\d+) bỏ qua, (\d+) subtest đạt, dưới sàn (\d+) đạt \([^()]+\); sàn và lý do$", KHEAD.group(0))
assert BELOW, KHEAD.group(0)[-300:]
OLDAT, OLDDAY, OLDTREE = BELOW.group(1, 2, 3)
OLDN = tuple(int(g) for g in BELOW.group(4, 5, 6, 7, 8))
assert sum(OLDN[:3]) == B["passed"] + B["skipped"] and OLDN[3] == B["subtests"], OLDN
U = c.fact(under=OLDN[4])
c.swap("| Kiểm thử |", KHEAD.group(0), f"Mặc định {FLOOR[0]} phép thử trên SQLite: {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt (lượt {SUITE_AT} ngày {DAY}, cây `{CODE}`, sàn mới sau khi sửa gốc; lượt {OLDAT} ngày {OLDDAY} trên cây `{OLDTREE}` dưới sàn {U['under']} đạt; sàn và lý do")
c.swap("| Kiểm thử |", "trường 11 của phiếu AD-60 ở mục 8 và của phiếu", f"trường 11 của phiếu {ITEM} và AD-60 ở mục 8 và của phiếu")
fp = c.rows[c._line("| Fingerprint runtime |")]
trust_text(fp)
OLD_FP = re.search(r"fingerprint mới nhất `([0-9a-f]{12})` ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) ", fp)
assert OLD_FP and OLD_FP.group(1) == FPOLD, (OLD_FP and OLD_FP.groups(), FPOLD)
c.swap("| Fingerprint runtime |", f"fingerprint mới nhất `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)} ",
       f"fingerprint mới nhất `{FP}` ghi ở lượt {APPEND} ngày {DAY} sau khi sửa gốc thứ tự sự kiện của lịch sử duyệt của {ITEM} (`app/delivery.py`), {FPCOUNT} fingerprint trong tệp khóa; trước đó fingerprint `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)} ")
assert fp.count("213 fingerprint trong tệp khóa;") == 1
c.swap("| Fingerprint runtime |", "213 fingerprint trong tệp khóa;", "213 fingerprint trong tệp khóa lúc đó;")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Sửa gốc thứ tự lịch sử duyệt khi đồng hồ thô: mỗi sự kiện mới của một bản duyệt nhận dấu thời gian sau sự kiện mới nhất của bản đó, khóa tư vấn theo bản duyệt trên PostgreSQL (`{CODE}`); "
    f"phép thử hồi quy tất định (đồng hồ đứng yên, `id` giảm dần) đỏ trên mã cũ, xanh sau khi sửa trên SQLite; cả tệp trên PostgreSQL lab {LAB[1]} đạt; một đột biến bị bắt (đột biến thứ nhất đọc nhầm tên giờ của chính nó); fingerprint runtime `{FP}` ({FPCOUNT} trong tệp khóa). Phiếu {T['fields']} trường của {ITEM} mở ở mục 8 sau khi mã đã commit trong cùng lượt (ghi ở trường 15). "
    f"Bộ mặc định trước khi sửa trên cây `{PREV}`: {B['passed'] + B['skipped'] + int(BFAILED)} thu thập, {B['passed']} đạt, {BFAILED} lỗi, {B['skipped']} bỏ qua; sau khi sửa trên cây `{CODE}`: {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, sàn mới; ruff đạt trên hai tệp đã đổi. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ mười lăm liên tiếp |"))
DL = "| Hạng mục đang làm |"
DESIGN = "Quyết định thiết kế ở lưu trữ phần B. Việc kế:"
assert c.rows[c._line(DL)].count(DESIGN) == 1, c.rows[c._line(DL)][-500:]
c.swap(DL, DESIGN, f"Quyết định thiết kế ở lưu trữ phần B. `{ITEM}` (thứ tự lịch sử duyệt khi đồng hồ thô) cũng đang làm (IN_PROGRESS): mã ở `{CODE}`, phiếu {T['fields']} trường ở mục 8, còn đóng ở mức L3. Việc kế:")
NEXT_OLD = f"Việc kế: lượt {RUN} lấy khóa bằng mã `{ITEM}` để sửa gốc rủi ro đồng hồ thô (phép thử `{FLAKED}[sqlite]`), rồi lượt {N['after_next'] - 1} dựng giao diện phần bốn"
NEXT_NEW = f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và đóng hạng mục (chạy lại phép thử hồi quy trên SQLite và PostgreSQL lab, rà từng tiêu chí ở trường 10, viết «Thách thức dành cho người phản biện», chuyển phiếu sang lưu trữ phần E), rồi lượt {N['after_next']} dựng giao diện phần bốn"
for prefix in (DL, "| Việc kế |"):
    assert c.rows[c._line(prefix)].count(NEXT_OLD) == 1, c.rows[c._line(prefix)][-500:]
    c.swap(prefix, NEXT_OLD, NEXT_NEW)
RISK = "| Trên máy có đồng hồ thô"
assert c.rows[c._line(RISK)].count("sửa gốc ở lượt 103)") == 1 and c.rows[c._line(RISK)].endswith("| Vòng tự động (AD-54) | Mở từ lượt 01:19 ngày 12/12/2026 |")
c.swap(RISK, "sửa gốc ở lượt 103)", f"gốc sửa ở lượt {RUN} (`{CODE}`), phép thử hồi quy tất định)")
c.swap(RISK, "| Vòng tự động (AD-54) | Mở từ lượt 01:19 ngày 12/12/2026 |", f"| Vòng tự động (AD-54) | Đã xử lý ở lượt {RUN} (`{CODE}`): sự kiện mới nhận dấu sau sự kiện mới nhất của bản duyệt; mở từ lượt 01:19 ngày 12/12/2026; dữ liệu cũ có dấu trùng giữ thứ tự cũ |")
knext = c.rows[c._line("| Kế tiếp |")]
trust_text(knext)
TAIL102 = re.search(r"; Lượt 102 \(\d\d:\d\d\): giao diện phần ba của AD-60 \(.*?lượt treo từ 00:10 tới 02:32 rồi chốt ngắn\)", knext)
assert TAIL102 and knext.rstrip().endswith(TAIL102.group(0) + " |"), knext[-300:]
c.tail("| Kế tiếp |", TAIL102.group(0), TAIL102.group(0) + f"; Lượt {RUN} ({AT}): sửa gốc thứ tự lịch sử duyệt của {ITEM} (`{CODE}`): phép thử hồi quy đỏ trên mã cũ, xanh trên SQLite và PostgreSQL lab, bộ mặc định {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua), sàn mới, fingerprint `{FP}`; phiếu {ITEM} mở ở mục 8 sau commit mã (sai trình tự, đã ghi)")
k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
assert CP.count("(1) TRƯỚC khi vẽ mỗi phần:") == 1 and CP.count("Thứ tự: (0) Bài học lượt 98 giữ hiệu lực:") == 1
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Thứ tự: (0) Bài học lượt 98 giữ hiệu lực:")
MIDDLE = (
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` (đang IN_PROGRESS; mã ở `{CODE}`, phiếu {T['fields']} trường ở mục 8, quyết định ở lưu trữ phần B) và đóng hạng mục ở mức L3 trong lab (mẫu lượt đóng bằng kiểm chứng: `$W/tmp/r91.py`; lượt đóng sau mã và trang: `$W/tmp/r79.py`): "
    f"chạy lại `tests/test_review_lifecycle.py` trên SQLite và trên PostgreSQL lab (`AMC_TEST_PG=1`, nạp các biến của `$W/lab/auto.env` trong shell con, không in), rà từng tiêu chí ở trường 10 của phiếu, viết «Thách thức dành cho người phản biện» và mức L đã đạt vào phiếu, chuyển phiếu sang lưu trữ phần E, dòng mục 7 sang `DONE`; mã không đổi thì không chạy lại bộ mặc định, ghi rõ điều đó. "
    f"Rồi lượt {N['after_next']} lấy khóa bằng mã `{OTHER}` (đang IN_PROGRESS; mã phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`, phần bốn ở `ecc2f15`, phần năm ở `26253da`, `influence_versions=[1, 2, 3, 4, 5, 6]`; giao diện phần một ở `152d649`, phần hai ở `1843293`, phần ba ở `68762f4`) và dựng giao diện phần bốn (việc của sự kiện) của trang `#/influence` theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (quyết định của lượt 100; mẫu: `$W/tmp/r102.py` cho lượt thêm một phần trang và sửa một dòng sổ, `$W/tmp/r103.py` cho lượt sửa gốc một rủi ro đã ghi ở mục 11 bằng phép thử hồi quy tất định, `$W/tmp/r101.py`, `$W/tmp/r100.py`). ")
REST = CP[a1:]
SCHEDOLD = f"Lịch: ứng dụng báo `enabled` {EN}, `{ST}` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}, không tự tạo lịch mới."
assert REST.count(SCHEDOLD) == 1, REST.count(SCHEDOLD)
REST = REST.replace(SCHEDOLD, f"Lịch: ứng dụng báo `enabled` {EN}, `{ST}` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {N['next_run']}, không tự tạo lịch mới.")
ORDER_OLD = "Bắt đầu bằng: phiếu `AD-60` ở mục 8, quyết định thiết kế ở lưu trữ phần B,"
assert REST.count(ORDER_OLD) == 1
REST = REST.replace(ORDER_OLD, "Bắt đầu bằng: phiếu `AD-54` ở mục 8 (rồi `AD-60` ở mục 8), quyết định thiết kế ở lưu trữ phần B, mã ở `app/delivery.py`,")
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST
c.lesson(f"Một phép thử đỏ ở tệp lượt không đụng tới: tìm dòng rủi ro ở mục 11 trước khi ghi «dưới sàn»; khi sửa gốc, phép thử hồi quy ghim đồng hồ và `id` để đỏ là tất định (lượt {RUN}: một lần chạy dừng ở lỗi của chính phép thử, default của cột nhận ngữ cảnh thực thi); một đột biến phải đọc tên của module bị thử (đột biến thứ nhất đọc tên của chính nó nên sống sót); phiếu 15 trường viết trước khi commit mã (lượt {RUN} viết sau: sai trình tự, ghi ở phiếu). Lượt {RUN}.")
print(c.write())
if not DRY:
    facts = {"run": RUN, "at": AT, "day": DAY, "item": ITEM, "kind": "root fix of the coarse-clock ordering (sheet opened in the same run, after the code commit)", "code": CODE, "prev": PREV,
             "lock": LOCKFULL.group(2), "lock_day": LOCKDAY, "calls": CALLS, "app": APPF["app"], "counters_before": values, "counters_after": NEW_COUNTERS, "review": N,
             "default_before": B, "before_failed": BFAILED, "default": A, "floor": FLOOR, "old_floor": OLDFLOOR, "growth": GROWTH, "tests": {"red0": RED0, "red": RED, "green": GREEN, "lab": LAB, "mutation1": MUT1, "mutation2": MUT2},
             "fingerprint": FP, "fingerprint_old": FPOLD, "fingerprint_count": FPCOUNT, "fingerprint_full": FPFULL, "appended": APPEND, "items": {"total": len(items), "done": DONE, "tally": dict(tally)},
             "gap": GAP, "prev_release": PREV_RELEASE, "files": sorted(FILES), "suite_at": SUITE_AT, "before_at": BEFORE_AT, "sheet_before": None}
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / f"closing-facts-{RUN}.json").write_text(json.dumps(facts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("closing-facts written")
