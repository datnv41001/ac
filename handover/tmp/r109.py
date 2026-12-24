"""Run 109 (AD-60p, item AD-60): the withdrawal path of the influence line (migration v7, the route, its tests), committed on its
own before this script runs. The sheet of AD-60 grows (fields 10, 11, 14, 15), its section 7 row gains the code, the runtime
fingerprint row of the ledger and the fingerprint table of archive part D get the new fingerprint, the floor row gets the new floor;
the schedule row is updated and its label of run 98 (a lock start among write times: finding of the full read) is repaired; the
journal row, three measurements and one lesson are added.
Usage: r109.py <repo> <W> [--dry] [--provisional]"""
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
PROV = "--provisional" in sys.argv[3:]  # a dry run may read a marked placeholder of the suite log while the suite still runs
assert not PROV or DRY, "the provisional placeholder is for dry runs only"
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git  # noqa: E402

PREFIX, PREV, CODE, ITEM = "AD-60p", "e7340ee", "aa8953a", "AD-60"
FILES = ["app/influence_execution.py", "app/influence_execution_models.py", "migrations/apply.py", "migrations/influence_contract.py", "migrations/influence/007_withdrawal.sql",
         "migrations/registry-runtime.lock.json", "tests/test_influence.py", "tests/test_influence_execution.py"]
DLOG = f"{PREFIX}-default-provisional.log" if PROV else f"{PREFIX}-default.log"
c = Closing(repo, W, DRY, "r109")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "
AGENT = Path(r"C:\Users\PC\.zcode\cli\agents\sess_75dbaddb-edee-4e0e-99f3-390fddebf949\agent_6cfb680c-5fec-4974-a1cb-8e92bc9e82da")
RIVAL = "test_rival_writes_reach_the_refusal_of_the_withdrawal_and_the_database_keeps_its_rules"
JOURNEY = "test_a_declared_outcome_is_withdrawn_once_with_a_reason_counts_in_no_total_and_is_declared_again"
STARTUP = "test_startup_refuses_a_partial_influence_line_at_version_7"


def words(value):
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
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
APPF = c.automation(f"{PREFIX}-automation.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
LF = c.fact(lock_day=LOCKFULL.group(1), lock_at=LOCKFULL.group(2)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-60o-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL.group(2)) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 90, GAP
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FPN = c.fact(fingerprints=[KEYS[-1][:12], KEYS[-2][:12], KEYS[-3][:12]], fingerprint_count=len(KEYS), fingerprint_full=KEYS[-1])
assert FPN["fingerprint_count"] == 216 and FPN["fingerprints"] == ["eb3b1a83c3c1", "df7b2b9ccd17", "259476d9cfb0"] and len(KEYS[-1]) == 64, (len(KEYS), KEYS[-3:])
MIGRATIONS = sorted(p.name for p in (repo / "migrations" / "influence").glob("0*.sql"))
MIGNO = c.fact(migration_no=MIGRATIONS[-1].split("_")[0], migration_files=len(MIGRATIONS))["migration_no"]  # «007» of the newest migration file of the line
assert MIGNO == "007" and MIGRATIONS[-1] == "007_withdrawal.sql" and len(MIGRATIONS) == 7, MIGRATIONS
c.trusted.update(m.group(0) for key in (KEYS[-1], KEYS[-2]) for m in re.finditer(r"\d+", key))  # digit runs inside the two full fingerprints of the new rows
PREV_WRAPPED = (W / "tmp" / "r108-ledger-w.txt").read_text(encoding="utf-8").split("\n")  # counted like the lines of this run (interior empty lines kept)
while PREV_WRAPPED and PREV_WRAPPED[-1] == "":
    PREV_WRAPPED.pop()
PREV_LINES = c.fact(prev_lines=len(PREV_WRAPPED))["prev_lines"]
assert PREV_LINES == 509, PREV_LINES  # the reader of this run notes that the ledger says 509 where its own file has 510 lines: 509 is the measurement of run 108
FP, FPDRAFT, FPOLD, FPCOUNT, FPFULL = FPN["fingerprints"][0], FPN["fingerprints"][1], FPN["fingerprints"][2], FPN["fingerprint_count"], FPN["fingerprint_full"]
APPEND = c.fact(appended=datetime.fromtimestamp((W / "logs" / f"{PREFIX}-fp-append-2.out").stat().st_mtime).strftime("%H:%M"))["appended"]
APPEND1 = c.fact(appended_first=datetime.fromtimestamp((W / "logs" / f"{PREFIX}-fp-append.out").stat().st_mtime).strftime("%H:%M"))["appended_first"]
assert "RESULT: APPROVABLE" in c.log(f"{PREFIX}-fp-check.out") and "RESULT: APPROVABLE" in c.log(f"{PREFIX}-fp-check-2.out")
# the committed tree still carries the recorded fingerprint (the check is read-only; run on the clean tree of the item commit)
assert f"fingerprint                : {FPFULL}" in c.log(f"{PREFIX}-fp-check-committed.out") and "RESULT: APPROVED" in c.log(f"{PREFIX}-fp-check-committed.out")
assert "RESULT: APPROVED" in c.log(f"{PREFIX}-fp-append.out") and "RESULT: APPROVED" in c.log(f"{PREFIX}-fp-append-2.out")
assert "Migrations and releases are current." in c.log(f"{PREFIX}-lab-migrate.log") and "Migrations and releases are current." in c.log(f"{PREFIX}-lab-migrate-2.log")
REINSTALL = c.log(f"{PREFIX}-lab-reinstall.log")
assert "influence versions now: [(1,), (2,), (3,), (4,), (5,), (6,)]" in REINSTALL, REINSTALL
DRAFTROWS = c.fact(draft_rows=int(re.search(r"removed with it: (\d+)", REINSTALL).group(1)))["draft_rows"]
TESTFILE = (repo / "tests" / "test_influence_execution.py").read_text(encoding="utf-8")
FUNCS = c.fact(test_functions=len(re.findall(r"^def (test_\w+)", TESTFILE, re.M)))["test_functions"]
assert FUNCS == 24 and f"def {RIVAL}(" in TESTFILE and f"def {JOURNEY}(" in TESTFILE and f"def {STARTUP}(" in TESTFILE and "at_version_6" not in TESTFILE
ROUTES = len(re.findall(r"@router\.(?:get|post|put|delete)\(", (repo / "app" / "influence_execution.py").read_text(encoding="utf-8")))
assert ROUTES == 30, ROUTES
VERSIONS = list(conn for conn in re.findall(r"\[(?:\d(?:, )?)+\]", (repo / "migrations" / "influence_contract.py").read_text(encoding="utf-8")))
assert VERSIONS == ["[1, 2, 3, 4, 5, 6, 7]"], VERSIONS
# The tests of the run: red on the old code, one full SQLite run that stopped on the test itself, the final runs, the lab, the mutations.
RED, SQL1, SQL, LAB, LAB1, RED3 = (verdict(f"{PREFIX}-{name}.log") for name in ("red", "sqlite-1", "sqlite-final", "lab-2", "lab-1", "sqlite-3"))
assert (RED[0], RED[1], RED[2]) == ("2", None, "2") and "404 == 409" in c.log(f"{PREFIX}-red.log"), RED  # no route yet on the old code
assert (SQL1[0], SQL1[1], SQL1[2]) == ("1", "25", "28") and "influence.outcome_added" in c.log(f"{PREFIX}-sqlite-1.log"), SQL1  # the test's own ordering
assert (RED3[0], RED3[1]) == (None, "2"), RED3
# The first lab run found a defect of the migration: the reconcile trigger read its three new columns without NEW. (500 instead of 409).
assert (LAB1[0], LAB1[1], LAB1[2]) == ("2", "52", None) and 'column "withdraw_reason" does not exist' in c.log(f"{PREFIX}-lab-1.log"), LAB1
assert SQL[0] is None and SQL[1] is not None and LAB[0] is None and LAB[1] is not None and LAB[2] is None and LAB[3] is None, (SQL, LAB)
assert int(LAB[1]) == int(SQL[1]) + int(SQL[2]), (SQL, LAB)  # the lab arm runs what SQLite skips
MUTLOG = c.log(f"{PREFIX}-mutations.log")
MUTF = re.search(r"RESULT: (\d+) of (\d+) mutations killed", MUTLOG)
assert MUTF and MUTF.group(1) == MUTF.group(2) == "8" and "tree after the mutations: []" in MUTLOG, MUTLOG[-300:]
MUTK, MUTN = c.fact(mutations_killed=int(MUTF.group(1)), mutations=int(MUTF.group(2)))["mutations_killed"], int(MUTF.group(2))
assert "1 passed" in c.log(f"{PREFIX}-inventory.log") and "BAD widths: 0" in c.log(f"{PREFIX}-widths.log") and "All checks passed!" in c.log(f"{PREFIX}-ruff.log")
WIDTHS = c.fact(varchar_columns=int(re.search(r"varchar columns of influence_outcomes: (\d+)", c.log(f"{PREFIX}-widths.log")).group(1)))["varchar_columns"]
assert WIDTHS == 15, WIDTHS
DT = c.log(DLOG)
A = c.pytest_log(DLOG, tree=CODE)["pytest"]
assert DT.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ") and A["exit"] == 0, DT.split("\n")[0]
FLOOR = c.fact(floor=[A["passed"] + A["skipped"], A["passed"], A["skipped"], A["subtests"]])["floor"]
# the floor row of the ledger: its head names the tree of the previous floor and its numbers
k = c._line("| Sàn test |")
HEADM = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \((.*?)\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", c.rows[k])
assert HEADM and HEADM.group(3) == "0a26104" and c.rows[k].count(HEADM.group(0)[:60]) == 1, HEADM and HEADM.groups()
OLDFLOOR = c.fact(old_floor=[int(x) for x in HEADM.group(5, 6, 7, 8)])["old_floor"]
assert OLDFLOOR == [1234, 759, 475, 43], OLDFLOOR
GROWTH = c.fact(growth=[FLOOR[1] - OLDFLOOR[1], FLOOR[2] - OLDFLOOR[2]], collected=FLOOR[0] - OLDFLOOR[0])["growth"]
assert GROWTH == [2, 2] and FLOOR[0] - OLDFLOOR[0] == 4 and FLOOR[3] == OLDFLOOR[3], (FLOOR, GROWTH)  # two new tests, each with two items: its SQLite item passes, its lab item is skipped without the lab
c.fact(red_seconds=RED[4].replace(".", ","), sqlite_first_seconds=SQL1[4].replace(".", ","), lab_first_seconds=LAB1[4].replace(".", ","))  # the seconds the rows print with a comma
SECS = c.fact(seconds_comma=A["seconds"].replace(".", ","), lab_seconds=LAB[4].replace(".", ","), sqlite_seconds=SQL[4].replace(".", ","))["seconds_comma"]
SUITE_AT = end_hour(DLOG)
meta = json.loads((AGENT / "metadata.json").read_text(encoding="utf-8"))
AGENTAGE = c.fact(agent_age=int((AGENT / "output.txt").stat().st_mtime - datetime(*map(int, LOCKFULL.group(1).split("-")), *map(int, LOCKFULL.group(2).split(":"))).timestamp()) // 60)["agent_age"]
AG = c.fact(agent_tokens=meta["totalTokens"], agent_tool_uses=meta["totalToolUseCount"], agent_seconds=round(meta["totalDurationMs"] / 1000))
WRAPPED = [line for line in (W / "tmp" / "r109-ledger-w.txt").read_text(encoding="utf-8").split("\n")]
while WRAPPED and WRAPPED[-1] == "":
    WRAPPED.pop()
REPORT = (W / "tmp" / "r109-ledger-read.txt").read_text(encoding="utf-8")
assert REPORT.startswith(f"LINES READ: {len(WRAPPED)}") and "NOTES FOR THE NEXT WRITER" in REPORT, (REPORT[:40], len(WRAPPED))
# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [108, 106, 2, 27, 1, 9], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5)) == ("13", "14", "115") and "lần rà 32 gần nhất ở đầu lượt 22:04 ngày 14/12/2026 (lần thứ ba), lần kế ở đầu lượt 131 " in lich
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
RUN = values[0] + 1
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]
items = [r for r in c.rows if re.match(ITEM_ROW, r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 24, 34, 1, 3), (len(items), tally)
c.items(len(items), DONE)
c.fact(tally=dict(tally))
TALLY = c.tally_folded()["tally"]
assert TALLY == values[3] == 27, TALLY
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, review_no=int(sched.group(3)), next_review_run=int(sched.group(5)), next_r32=131, since8=values[4], since32=values[5], counters=values,
           lines=len(WRAPPED), agent=AG, agent_age=AGENTAGE, ordinal="hai mươi mốt", failed2_old="18:51", failed2_new="21:27", versions=7)
# the finding of the full read about «Lịch»: the second failed run is named by its lock start; the journal row of run 98 gives its write time
ARC = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
FAILED2 = [r for r in ARC if r.startswith("| 2026-12-14, 18:51 đến ")]
assert len(FAILED2) == 1 and re.match(r"\| 2026-12-14, 18:51 đến (\d\d:\d\d) \| AD-60 \| ", FAILED2[0]).group(1) == N["failed2_new"], FAILED2
FAILED1 = [r for r in ARC if r.startswith("| 2026-12-13, ") and " đến 13:13 | " in r[:40]]
assert len(FAILED1) == 1, FAILED1
# --- section 8: fields 10, 11, 14 and 15 of the AD-60 sheet grow --------------------------------------------------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)]
trust_text(*(c.rows[i] for i in range(start, end)))
ROW8 = next(r for r in c.rows[start:end] if r.startswith("| 8. "))  # found by its label: the rows between the heading and field 1 shift an index
assert "Thêm ở lượt 106, trước khi viết mã: nhân viên rút lại một kết quả đang `declared` theo phiên bản đã đọc, kèm lý do dài 1 đến 240 ký tự" in ROW8
# Fields 10 and 11 are compared with the test files by command before «Chưa làm» is written: what is claimed done is in the test
# file and the route is in the module; what is claimed left is in none of the page, the journey, the module document, the status lines.
BROWSER = (repo / "tests" / "browser_influence_execution.py").read_text(encoding="utf-8")
PAGE = (repo / "app" / "static" / "influence-desk.js").read_text(encoding="utf-8")  # the page script of #/influence (other pages withdraw other things)
MODULE = (repo / "app" / "influence_execution.py").read_text(encoding="utf-8")
MODULE_DOC = (repo / "docs" / "INFLUENCE-OPERATIONS.md").read_text(encoding="utf-8")
MKT14 = [line for name in ("IMPLEMENTATION_STATUS.md", "PR9-TRACEABILITY.md") for line in (repo / "docs" / name).read_text(encoding="utf-8").split("\n") if "MKT-14" in line]
LEFT = c.fact(left={"route_in_module": MODULE.count("/{brief_id}/outcomes/{outcome_id}/withdraw"), "tests_in_file": TESTFILE.count(f"def {JOURNEY}(") + TESTFILE.count(f"def {RIVAL}("),
                     "page_withdraw": len(re.findall(r"/withdraw|Rút lại", PAGE)), "page_promise": PAGE.count("withdrawing one comes with the next version"),
                     "journey_withdraw": len(re.findall(r"/withdraw|Rút lại", BROWSER)),
                     "module_doc_withdraw": len(re.findall(r"withdraw", MODULE_DOC)), "mkt14_lines": len(MKT14), "mkt14_withdraw": sum(len(re.findall(r"withdraw|rút lại", line, re.I)) for line in MKT14)})["left"]
assert LEFT == {"route_in_module": 1, "tests_in_file": 2, "page_withdraw": 0, "page_promise": 1, "journey_withdraw": 0, "module_doc_withdraw": 0, "mkt14_lines": 3, "mkt14_withdraw": 0}, LEFT
c.brief(HEADING, "10. Acceptance criteria",
        f"Tiến độ lượt {AT} ngày {DAY} (`{CODE}`): lối rút lại đạt trên SQLite và PostgreSQL lab (nhân viên rút lại một kết quả đang `declared` theo phiên bản đã đọc với lý do 1 đến 240 ký tự; kết quả đã rút vẫn đọc được, không vào hai tổng; rút lần hai, rút kết quả đã đối soát và phiên bản cũ trả 409; nhận biên lai trên kết quả đã rút trả 409; người ngoài tenant và vai dưới editor trả 404; một sự kiện audit mỗi lần rút). "
        f"Lab bắt một lỗi của migration ở lần chạy đầu (trigger thiếu `NEW.`, 500 thay vì 409); sửa, gỡ bản nháp khỏi lab, ghi fingerprint lần hai, lab chạy lại đạt. "
        f"Chưa làm: nút «Rút lại» của trang, bước hành trình, tài liệu module, dòng MKT-14 ở hai tệp trạng thái và đóng L3.")
c.brief(HEADING, "11. Test requirements",
        f"Lượt {RUN}: 2 hàm phép thử mới (tệp {FUNCS} hàm; tên ở dòng số đo của lưu trữ), đỏ trên mã cũ (`AD-60p-red.log`); SQLite lần cuối {SQL[1]} đạt, {SQL[2]} bỏ qua; lab lần đầu {LAB1[0]} lỗi (lỗi của migration), lần sau {LAB[1]} đạt; đột biến {MUTK}/{MUTN}; bộ mặc định {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua); fingerprint `{FP}`.")
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-60p-*` (không kể tệp chứa token); công cụ `$W/tmp/r109.py`, `r109_mutate.py`, `r109_widths.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: mã lối rút lại ở `{CODE}` (`influence_versions=[1, 2, 3, 4, 5, 6, 7]`, route `PUT …/outcomes/<id>/withdraw` với `reason` 1 đến 240 ký tự và `expected_version`). Lượt {N['next_run']} lấy khóa bằng mã `AD-60` và vẽ nút «Rút lại» của trang `#/influence` trên kết quả đang `declared` (ô lý do, gửi kèm phiên bản đang thấy; đọc lại sau khi rút), thêm bước vào hành trình đo lường, cập nhật tài liệu module cho lối rút lại (tài liệu ở `6af8fca` chưa nói: số route, số migration, trạng thái `withdrawn`, bảng node id); sau đó cập nhật dòng MKT-14 ở hai tệp trạng thái và đóng ở mức L3 trong lab. "
        f"Giới hạn mang theo không đổi: trang chưa có nút «Rút lại» (mới có route); chưa có API liệt kê nhân viên của tenant cho editor.")
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
assert GROWN["10"] <= 700 and GROWN["11"] <= 500 and max(GROWN.values()) <= 900, GROWN  # the caps of review 12: 700 and 500 characters a run
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("10", "11", "14", "15")), GROWN
# --- section 7: the row of AD-60 gains the code -------------------------------------------------------------------------------------------
TAIL60 = "; còn mã lối rút lại và nút «Rút lại», dòng MKT-14 và đóng L3 | IN_PROGRESS |"
assert c.rows[c._line(f"| {ITEM} |")].endswith(TAIL60)
c.swap(f"| {ITEM} |", TAIL60, f"; mã lối rút lại ở `{CODE}` (lượt {AT} ngày {DAY}: SQLite {SQL[1]} đạt {SQL[2]} bỏ qua, PostgreSQL lab {LAB[1]} đạt, {MUTK}/{MUTN} đột biến, migration v7); còn nút «Rút lại» của trang, cập nhật tài liệu module, dòng MKT-14 và đóng L3 | IN_PROGRESS |")
# --- archive: fingerprint table (part D), journal, measurements ---------------------------------------------------------------------------
di = c._table("| Lần | Commit | Interpreter | Fingerprint | Lý do |", lambda s: s == "|---|---|---|---|---|")
assert c.arows[di + 2].startswith("| 214 | trước `6dac3ab`"), c.arows[di + 2][:60]
c.arows[di + 2:di + 2] = [f"| {FPCOUNT} | trước `{CODE}` (cây chưa commit lúc ghi fingerprint, được kiểm bởi bộ mặc định tại `{CODE}`) | cpython-3.12.16 | `{FPFULL}` | AD-60: lối rút lại, bản sửa theo lab (trigger đọc ba cột mới với `NEW.`) của `migrations/influence/007_withdrawal.sql` |",
                         f"| {FPCOUNT - 1} | bản nháp của lối rút lại trước khi vào lab (`{FPDRAFT}`; các đối tượng nháp được gỡ khỏi lab bằng `$W/tmp/r109_reinstall.py`) | cpython-3.12.16 | `{KEYS[-2]}` | AD-60: nhân viên rút lại một kết quả đã khai với lý do (`migrations/influence/007_withdrawal.sql`, `app/influence_execution.py`) |"]
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Mã lối rút lại của một kết quả đã khai (`{CODE}`): migration `007_withdrawal.sql` của dòng influence lên phiên bản 7 (`withdrawn` trong hai CHECK, ba cột lý do, giờ và người rút; trigger giữ «rút lại một lần, từ `declared`, bởi nhân viên, với lý do»; hợp đồng `[1, 2, 3, 4, 5, 6, 7]`), route `PUT …/outcomes/<id>/withdraw` với `reason` 1 đến 240 ký tự và `expected_version`, nhận biên lai trên kết quả đã rút lại trả 409, tổng không tính kết quả đã rút lại, sự kiện audit `influence.outcome_withdrawn`, mirror SQLite trong model. "
    f"Hai hàm phép thử mới (tên ở dòng số đo dưới đây) đỏ trên mã cũ (chưa có route), xanh trên SQLite; phép thử khởi động của dòng đổi theo phiên bản 7 (`{STARTUP}`), bốn câu lệnh khởi động trong `tests/test_influence.py` theo đó. "
    f"Lần chạy SQLite đầu của cả hai tệp dừng ở lỗi của chính phép thử (mốc audit lấy sau khi tạo kết quả), sửa phép thử. "
    f"Lab bắt một lỗi của migration ở lần chạy đầu ({LAB1[0]} lỗi, {LAB1[1]} đạt: trigger `influence_outcome_reconcile` đọc ba cột mới không có `NEW.`, nên 500 thay vì 409; SQLite không thấy vì mirror không phụ thuộc tệp migration): gỡ các đối tượng nháp của phiên bản 7 (`$W/tmp/r109_reinstall.py`, {DRAFTROWS} dòng thử của bản nháp bị xóa), ghi fingerprint lần hai (`{FP}`, {FPCOUNT} trong tệp khóa; bản nháp `{FPDRAFT}` ghi lúc {APPEND1}), migrate lại; lần chạy lab thứ hai {LAB[1]} đạt ({LAB[4].replace(".", ",")} s). "
    f"Lần cuối SQLite {SQL[1]} đạt {SQL[2]} bỏ qua; {MUTK}/{MUTN} đột biến trên lab bị bắt; kiểm kê 1 đạt; ruff đạt. "
    f"Bộ mặc định trên cây sạch `{CODE}`: {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s); sàn mới ({GROWTH[0]} đạt và {GROWTH[1]} bỏ qua thêm, do hai phép thử mới). "
    f"Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc; tác tử trả lời khi khóa mới {AGENTAGE} phút). Sáu nhận xét của bản đọc kiểm bằng lệnh: một đúng và đã sửa (dòng «Lịch» ghi nhãn lượt 98 bằng giờ mở khóa {N['failed2_old']} giữa các nhãn giờ ghi: sửa thành {N['failed2_new']} theo dòng lượt của lưu trữ); ba không phải lỗi (giờ ở các đoạn «Trước đó» của «Sàn test» là giờ chạy bộ mặc định; hai dòng mục 10 được chú thích sẵn; «{PREV_LINES} dòng bọc» là số đo của lượt {values[0]}); hai đã biết từ trước («6/6 đột biến» của phần hai có chú thích «từ lượt 95»; số trung bình của bản rà 32 ở lưu trữ, không sửa được). "
    f"Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ {N['ordinal']} liên tiếp, mở {GAP} phút sau khi lượt {N['prev']} nhả khóa. "
    f"| `{CODE}` (tám tệp: mã, migration, hợp đồng, khóa runtime, hai tệp phép thử) và commit sổ của lượt này | hai phép thử đỏ rồi xanh; SQLite {SQL[1]} đạt {SQL[2]} bỏ qua; lab lần đầu {LAB1[0]} lỗi (lỗi của migration), lần sau {LAB[1]} đạt; {MUTK}/{MUTN} đột biến; bộ mặc định {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest) trên cây `{CODE}`; `$W/logs/AD-60p-*` (không kể tệp chứa token) "
    f"| Lượt {N['next_run']}: nút «Rút lại» của trang, bước hành trình, cập nhật tài liệu module |")
c.measure(f"| Hai phép thử mới của lối rút lại, mã cũ rồi `{CODE}` (`tests/test_influence_execution.py::{JOURNEY}`, `::{RIVAL}`) | trên mã cũ: {RED[0]} lỗi (chưa có route; {RED[4].replace(".", ",")} s); lần chạy SQLite đầu của cả hai tệp: {SQL1[0]} lỗi, {SQL1[1]} đạt ({SQL1[4].replace(".", ",")} s; lỗi của chính phép thử); lần cuối trên SQLite: {SQL[1]} đạt, {SQL[2]} bỏ qua ({SQL[4].replace(".", ",")} s); PostgreSQL lab (`AMC_TEST_PG=1`) lần đầu: {LAB1[0]} lỗi, {LAB1[1]} đạt ({LAB1[4].replace(".", ",")} s; lỗi của migration); lần sau: {LAB[1]} đạt ({LAB[4].replace(".", ",")} s); đột biến trên lab (sửa tệp rồi hoàn nguyên sau mỗi phép thử): {MUTK}/{MUTN} bị bắt |")
c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của tám tệp hạng mục), xong lúc {SUITE_AT} ngày {DAY} | {FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s). So với sàn trước đó ({OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua): thêm {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua, đều do hai phép thử mới; sàn mới {FLOOR[0]}, {FLOOR[1]}, {FLOOR[2]}, {FLOOR[3]} |")
c.measure(f"| Migration `007_withdrawal.sql`, hai lần ghi fingerprint (`{FPDRAFT}` lúc {APPEND1}, `{FP}` lúc {APPEND}) và hai lần migrate lab | phiên bản dòng influence `[1, 2, 3, 4, 5, 6, 7]`; {FPCOUNT} fingerprint trong tệp khóa; {DRAFTROWS} dòng thử của bản nháp gỡ khỏi lab; {WIDTHS} cột varchar của `influence_outcomes` đạt (`$W/tmp/r109_widths.py`: mỗi cột rộng đủ cho giá trị dài nhất); kiểm kê mã định danh 1 đạt |")
# --- the ledger: counters, schedule (with the repair), floors, fingerprint, previous run, rows, checkpoint ---------------------------------
c.counters(*NEW_COUNTERS, review_note)
trust_text(lich)
FAILED_OLD = f"(lượt 13:13 ngày 13/12/2026 và lượt {N['failed2_old']} ngày 14/12/2026)"
TOTALS = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển", lich)
assert TOTALS and TOTALS.group(2) == words(values[1]) and lich.count(FAILED_OLD) == 1, (TOTALS and TOTALS.groups(), lich.count(FAILED_OLD))
ACTIVE = re.search(r"ở đầu lượt 107 và lượt 108 \(lượt 108 mở lúc \d\d:\d\d, \d+ phút sau khi lượt 107 nhả khóa lúc \d\d:\d\d:\d\d\), lượt thứ hai mươi liên tiếp", lich)
assert ACTIVE, lich[-900:]
for old, new in (
        (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (ACTIVE.group(0), f"ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ {N['ordinal']} liên tiếp"),
        (TOTALS.group(0), f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển"),
        (FAILED_OLD, f"(lượt 13:13 ngày 13/12/2026 và lượt {N['failed2_new']} ngày 14/12/2026)")):
    assert lich.count(old) == 1, old[:60]
    c.swap("| Lịch |", old, new)
NEW_LICH = c.rows[c._line("| Lịch |")]
assert (f"`active` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ {N['ordinal']} liên tiếp" in NEW_LICH
        and f"và lượt {N['failed2_new']} ngày 14/12/2026)" in NEW_LICH and f"{N['failed2_old']} ngày 14/12/2026" not in NEW_LICH and f"trong đó {words(values[1] + 1)} lượt có tiến triển" in NEW_LICH), NEW_LICH[-700:]
assert words(RUN) == "một trăm chín" and words(values[1] + 1) == "một trăm bảy"
# The head of the floor row is demoted: the new text ENDS with the whole earlier head.
EARLIER = "Trước đó, lượt " + HEADM.group(0).split("chạy lại ở lượt ", 1)[1]
c.swap("| Sàn test |", HEADM.group(0), f"Mặc định (SQLite): chạy lại ở lượt {SUITE_AT} ngày {DAY} trên cây sạch `{CODE}` (lối rút lại của AD-60: `app/influence_execution.py`, `app/influence_execution_models.py`, `migrations/influence/007_withdrawal.sql`, `migrations/apply.py`, `migrations/influence_contract.py`, hai phép thử mới trong `tests/test_influence_execution.py`, fingerprint runtime `{FP}`): "
       f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s). So với sàn trước đó ({OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua): thêm {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua, đều do hai phép thử mới; sàn mới {FLOOR[0]}, {FLOOR[1]}, {FLOOR[2]}, {FLOOR[3]}. " + EARLIER)
assert c.rows[k].count(EARLIER) == 1
kt = c.rows[c._line("| Kiểm thử |")]
trust_text(kt)
KHEAD = "Mặc định 1234 phép thử trên SQLite: 759 đạt, 475 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lần đạt sàn gần nhất: lượt 05:56 ngày 15/12/2026, cây `0a26104`, sàn không đổi số; "
assert kt.count(KHEAD) == 1, kt[:400]
c.swap("| Kiểm thử |", KHEAD, f"Mặc định {FLOOR[0]} phép thử trên SQLite: {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt (lần đạt sàn gần nhất: lượt {SUITE_AT} ngày {DAY}, cây `{CODE}`, sàn mới sau khi thêm lối rút lại; lượt 05:56 ngày 15/12/2026, cây `0a26104`, sàn không đổi số; ")
fp = c.rows[c._line("| Fingerprint runtime |")]
trust_text(fp)
OLD_FP = "fingerprint mới nhất `259476d9cfb0` ghi ở lượt 03:10 ngày 15/12/2026 sau khi sửa gốc thứ tự sự kiện của lịch sử duyệt của AD-54 (`app/delivery.py`), 214 fingerprint trong tệp khóa; "
assert fp.count(OLD_FP) == 1 and OLD_FP.count("`259476d9cfb0`") == 1, fp.count(OLD_FP)
DRAFTCOUNT = c.fact(fingerprint_count_draft=FPCOUNT - 1)["fingerprint_count_draft"]
c.swap("| Fingerprint runtime |", OLD_FP, f"fingerprint mới nhất `{FP}` ghi ở lượt {APPEND} ngày {DAY} sau khi sửa migration của lối rút lại theo lab (trigger đọc ba cột mới với `NEW.`: `migrations/influence/007_withdrawal.sql`), {FPCOUNT} fingerprint trong tệp khóa; trước đó fingerprint `{FPDRAFT}` ghi ở lượt {APPEND1} ngày {DAY} cho bản nháp của cùng mã, trước khi vào lab (`app/influence_execution.py`, `app/influence_execution_models.py`, `migrations/influence/007_withdrawal.sql`, `migrations/apply.py`, `migrations/influence_contract.py`), {DRAFTCOUNT} fingerprint trong tệp khóa lúc đó; trước đó fingerprint `259476d9cfb0` ghi ở lượt 03:10 ngày 15/12/2026 sau khi sửa gốc thứ tự sự kiện của lịch sử duyệt của AD-54 (`app/delivery.py`), 214 fingerprint trong tệp khóa lúc đó; ")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Mã lối rút lại của một kết quả đã khai (`{CODE}`): migration v7 của dòng influence, route `PUT …/outcomes/<id>/withdraw`, hai phép thử mới đỏ trên mã cũ rồi xanh trên SQLite và PostgreSQL lab ({LAB[1]} đạt), {MUTK}/{MUTN} đột biến bị bắt; fingerprint runtime `{FP}` ({FPCOUNT} trong tệp khóa). "
    f"Bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi), sàn mới; ruff đạt. Sửa nhãn giờ của lượt 98 ở dòng «Lịch» ({N['failed2_old']} thành {N['failed2_new']}: giờ ghi, không phải giờ mở khóa; bản đọc trọn sổ chỉ ra). Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc), tác tử trả lời khi khóa mới {AGENTAGE} phút. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ {N['ordinal']} liên tiếp |"))
HD, VK = "| Hạng mục đang làm |", "| Việc kế |"
HD1 = "; còn mã của lối rút lại, nút «Rút lại» của trang và đóng ở mức L3 trong lab. Quyết định thiết kế"
HD2 = f"Việc kế: lượt {RUN} lấy khóa bằng mã `AD-60` và viết mã của lối rút lại (migration v7 của dòng influence, yêu cầu ở trường 8 của phiếu) rồi nút «Rút lại» của trang, thêm bước vào hành trình đo lường; câu hỏi số khai sai"
for old in (HD1, HD2):
    assert c.rows[c._line(HD)].count(old) == 1, old[:50]
c.swap(HD, HD1, f"; mã lối rút lại (migration v7, route `PUT …/outcomes/<id>/withdraw`) ở `{CODE}` từ lượt {AT} ngày {DAY}; còn nút «Rút lại» của trang, cập nhật tài liệu module và đóng ở mức L3 trong lab. Quyết định thiết kế")
c.swap(HD, HD2, f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `AD-60` và vẽ nút «Rút lại» của trang `#/influence`, thêm bước vào hành trình đo lường, cập nhật tài liệu module cho lối rút lại; câu hỏi số khai sai")
VK1 = f"Việc kế: lượt {RUN} lấy khóa bằng mã `AD-60` và viết mã của lối rút lại (migration v7 của dòng influence, yêu cầu ở trường 8 của phiếu) cùng nút «Rút lại» của trang (tài liệu module ở `6af8fca`; mã của năm phần:"
VK2 = "phần năm ở `26253da`; giao diện phần một ở `152d649`"
VK3 = "`$W/tmp/r99.py` cho lượt có đồng thời review 8 và lần rà 32 ("
vk = c.rows[c._line(VK)]
trust_text(vk)
assert vk.count(VK1) == 1 and vk.count(VK2) == 1 and vk.count(VK3) == 1, (vk.count(VK1), vk.count(VK2), vk.count(VK3))
c.swap(VK, VK1, f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `AD-60` và vẽ nút «Rút lại» của trang cùng cập nhật tài liệu module (tài liệu module ở `6af8fca`, chưa nói lối rút lại; mã của năm phần:")
c.swap(VK, VK2, f"phần năm ở `26253da`, mã lối rút lại ở `{CODE}`; giao diện phần một ở `152d649`")
c.swap(VK, VK3, f"`$W/tmp/r109.py` cho lượt viết mã của một phần đã mở kèm migration và phiên bản mới (sàn mới, fingerprint mới, không có dòng quyết định), " + VK3)
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
c.tail(KE, LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): mã lối rút lại của AD-60 (`{CODE}`): migration v7, route rút lại, hai phép thử đỏ trên mã cũ rồi xanh trên SQLite và PostgreSQL lab, {MUTK}/{MUTN} đột biến, bộ mặc định {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua), sàn mới, fingerprint `{FP}`")
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** "),
        (f"Việc ưu tiên: lượt {RUN} lấy khóa bằng mã `AD-60` (đang IN_PROGRESS; tài liệu module `docs/INFLUENCE-OPERATIONS.md` ở `6af8fca`; mã phần một",
         f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `AD-60` (đang IN_PROGRESS; tài liệu module `docs/INFLUENCE-OPERATIONS.md` ở `6af8fca` (bản của lượt {values[0]}, chưa nói lối rút lại: lượt {N['next_run']} cập nhật); mã phần một"),
        ("`influence_versions=[1, 2, 3, 4, 5, 6]`; giao diện phần một", f"mã lối rút lại ở `{CODE}` (migration v7), `influence_versions=[1, 2, 3, 4, 5, 6, 7]`; giao diện phần một"),
        (") và viết mã của lối rút lại một kết quả đã khai (migration v7 của dòng influence) rồi nút «Rút lại» của trang `#/influence` và bước mới trong hành trình đo lường (quyết định của lượt 100 và của lượt 106 ở lưu trữ phần B; tài liệu module viết ở lượt 108:",
         f") và vẽ nút «Rút lại» của trang `#/influence` trên kết quả đang `declared` (route `PUT …/outcomes/<id>/withdraw`: lý do 1 đến 240 ký tự, gửi kèm phiên bản đang thấy; đọc lại sau khi rút), thêm bước vào hành trình đo lường và cập nhật tài liệu module cho lối rút lại (quyết định của lượt 100 và của lượt 106 ở lưu trữ phần B; mã lối rút lại viết ở lượt {RUN}: mẫu `$W/tmp/r109.py` cho lượt viết mã của một phần đã mở kèm migration và phiên bản mới; tài liệu module viết ở lượt 108:"),
        ("(3) sau mã của lối rút lại (chi tiết ở trường 8 của phiếu: `withdrawn` trong hai CHECK, một chuyển trạng thái declared → withdrawn của nhân viên có lý do, route `PUT …/outcomes/<id>/withdraw`, phép thử SQLite và lab, đột biến trên lab, fingerprint mới): cập nhật dòng MKT-14 và đóng",
         f"(3) sau nút «Rút lại» và bản cập nhật của tài liệu module (mã lối rút lại ở `{CODE}` từ lượt {RUN}; yêu cầu ở trường 8, kết quả ở trường 11 của phiếu): cập nhật dòng MKT-14 và đóng"),
        (f"Lịch: ứng dụng báo `enabled` {EN}, `{ST}` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi", f"Lịch: ứng dụng báo `enabled` {EN}, `{ST}` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi"),
        (f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}, không tự tạo lịch mới.", f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {N['next_run']}, không tự tạo lịch mới."),
        ("Bắt đầu bằng: phiếu `AD-60` ở mục 8 (trường 8: yêu cầu của lối rút lại), quyết định thiết kế ở lưu trữ phần B, `docs/INFLUENCE-OPERATIONS.md`, ",
         f"Bắt đầu bằng: phiếu `AD-60` ở mục 8 (trường 8: yêu cầu của lối rút lại; trường 11: kết quả của mã lối rút lại), quyết định thiết kế ở lưu trữ phần B, `docs/INFLUENCE-OPERATIONS.md` (cần cập nhật cho lối rút lại), route `withdraw_outcome` ở `app/influence_execution.py`, ")):
    assert cp.count(old) == 1, old[:70]
    c.swap(CP, old, new)
assert f"Lần review 8 kế (lần thứ 14) ở đầu lượt {N['next_review_run']}" in c.rows[c._line(CP)]
c.lesson(f"SQLite không đọc tệp migration (mirror trong model độc lập với tệp ấy), nên một lỗi PL/pgSQL của migration chỉ hiện ở nhánh lab: lab bắt trigger đọc ba cột mới không có `NEW.` (500 thay vì 409); sửa migration, gỡ đối tượng nháp của đúng phiên bản, ghi fingerprint lần hai, migrate lần hai. Trong phép thử, lấy mốc audit trước thao tác đầu tiên (mốc lấy sau khi tạo kết quả làm phép thử mới sai ở chính phép thử). Một nhãn giờ ở «Lịch» ghi lượt bằng giờ mở khóa giữa các nhãn giờ ghi: bản đọc trọn sổ chỉ ra, kiểm bằng dòng lượt của lưu trữ rồi sửa (lượt {RUN}).")
print(c.write())
if not DRY:
    facts = {"run": RUN, "at": AT, "day": DAY, "item": ITEM, "kind": "code of the withdrawal path (migration v7, route, tests)", "code": CODE, "prev": PREV, "lock": LOCKFULL.group(0), "lock_day": LOCKDAY,
             "calls": CALLS, "app": APPF["app"], "counters_before": values, "counters_after": NEW_COUNTERS, "facts": N, "default": A, "floor": FLOOR, "old_floor": OLDFLOOR, "growth": GROWN, "floor_growth": GROWTH,
             "tests": {"red": RED, "sqlite_first": SQL1, "sqlite": SQL, "lab_first": LAB1, "lab": LAB, "mutations": [MUTK, MUTN], "functions": FUNCS, "routes": ROUTES, "varchar": WIDTHS},
             "fingerprint": FP, "fingerprint_draft": FPDRAFT, "fingerprint_old": FPOLD, "fingerprint_count": FPCOUNT, "fingerprint_full": FPFULL, "appended": APPEND, "appended_first": APPEND1, "draft_rows": DRAFTROWS, "items": {"total": len(items), "done": DONE, "tally": dict(tally)},
             "gap": GAP, "prev_release": PREV_RELEASE, "files": sorted(FILES), "suite_at": SUITE_AT, "agent": AG, "lines": len(WRAPPED), "left": LEFT}
    (W / "evidence" / "AD-60" / f"closing-facts-{RUN}.json").write_text(json.dumps(facts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("closing-facts written")
