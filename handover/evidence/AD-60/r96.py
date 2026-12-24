"""Run 96: AD-60 part four code (the event tasks of a handed-over brief: title, deadline that is an instant, a staff member in
charge, todo -> done with the time and the author of the finish; overdue computed when read) committed at ecc2f15 (migration
influence/005_event_tasks.sql v5 with amc_acl.influence_staff, task routes and models, SQLite/lab tests, 5/5 mutations killed).
The first lab run found a product defect (the role of another member read under the writer's RLS). Updates ledger, archive and
lessons within the review caps (<=700 added to field 10, <=500 to field 11).
Usage: r96.py <repo> <W> [--dry] [--provisional]"""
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

PREFIX, PREV, CODE, ITEM = "AD-60e", "9695402", "ecc2f15", "AD-60"
EVIDENCE = W / "evidence" / "AD-60"
c = Closing(repo, W, DRY, "r96")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
FILES = [
    "app/influence_execution.py", "app/influence_execution_models.py",
    "migrations/apply.py", "migrations/influence/005_event_tasks.sql", "migrations/influence_contract.py", "migrations/registry-runtime.lock.json",
    "tests/test_body_identifier_inventory.py", "tests/test_influence.py", "tests/test_influence_execution.py",
]
c.fact(names=["AD-60", "AD-59", "AD-61", "AD-09", "AD-57", "AD-58", "AD-56", "AD-52", "AD-40", "XD-01", "XD-02", "G-7", "G-8", "G-9", "G-10", "MKT-14", "WF-15", "7f27941", "08940d2", "2d4fb97"],
       tools=["r95.py", "r96.py", "r96_widths.py", "r96_mutate.py", "r96_mutate_b.py", "r96_reinstall.py", "r93_lab_versions.py", "code_mutate_pg.py", "004_agreements.sql",
              "005_event_tasks.sql", "raw_update", "raw_sequence", "rowcount", "influence_staff", "assign_ticket", "membership_read", "AMC_TEST_PG=1"],
       status=[200, 201, 404, 409, 422, 42501, 55000, 23505, 23514, 42601], steps=[1, 2, 3, 4, 5, 6], widths=[1440, 820, 390],
       caps=[700, 500], parts=5, level=5, small=list(range(10)), part2=(4, 6, 6), part3=(4, 6, 6), part4=(4, 5, 5))
for number in (212, 211, 210, 1224, 754, 470, 43, 1216, 750, 466, 23, 35, 42, 21, 22, 18, 14, 6, 9, 12, 2, 25, 7, 19, 98, 97, 144):
    c.fact(**{f"n{number}": number})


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


def verdicts(name):
    """Every verdict line of a log (a log can hold more than one selection), each as strings or None."""
    found = []
    for part in c.log(name).split("\n"):
        if re.search(r"\d+ (passed|failed|error)(?:, \d+ \w+)* in [\d.]+s", part):
            def take(pattern, line=part):
                hit = re.search(pattern, line)
                return hit.group(1) if hit else None
            found.append((take(r"(\d+) failed"), take(r"(\d+) passed"), take(r"(\d+) skipped"), take(r"(\d+) errors?"), take(r"in ([\d.]+)s")))
    return found


def summed(found):
    """The verdicts of several selections added: failed, passed, skipped, errors and seconds."""
    totals = [sum(int(row[n] or 0) for row in found) for n in range(4)]
    return tuple(str(value) for value in totals) + (f"{sum(float(row[4]) or 0.0 for row in found):.2f}",)


def verdict(name):
    """The last verdict of a log, registered as a fact like every number that a text quotes."""
    return c.fact(**{name: verdicts(name)[-1]})[name]


# --- facts: Git, lock, model, automation, widths, inventory, tests, mutations, fingerprint, default suite --------------------------------
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
c.commits(PREV, {CODE: sorted(FILES)})
NUMSTAT = {row.split("\t")[2]: (int(row.split("\t")[0]), int(row.split("\t")[1])) for row in subprocess.run(
    ["git", "-C", str(repo), "show", "--numstat", "--format=", CODE], capture_output=True, text=True, check=True).stdout.strip().split("\n")}
ADDED = c.fact(insertions=sum(a for a, _ in NUMSTAT.values()), deletions=sum(d for _, d in NUMSTAT.values()), files=len(NUMSTAT))["insertions"]
assert len(NUMSTAT) == 9 and ADDED == 759, NUMSTAT
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-before.txt" if PROVISIONAL else f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-60d-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 45, GAP
WD = c.log(f"{PREFIX}-widths-2.log")
assert "BAD widths: 0" in WD and sum(1 for line in WD.split("\n") if line.startswith("ok ")) == 10, WD[-200:]
assert "1 passed" in c.log(f"{PREFIX}-inventory.log")
RED = c.fact(red=summed(verdicts(f"{PREFIX}-red.log")))["red"]
SQ = verdict(f"{PREFIX}-sqlite-6.log")
LAB2 = c.fact(lab_two=verdicts(f"{PREFIX}-lab-2.log")[-1])["lab_two"]
if PROVISIONAL:
    LAB = list(c.fact(provisional_lab=(None, "42", None, None, "0.00"))["provisional_lab"])
else:
    LAB = verdict(f"{PREFIX}-lab-final.log")
lab_logs = [n for n in range(1, 60) if (W / "logs" / f"{PREFIX}-lab-{n}.log").exists()]
LAB_TRIES = c.fact(lab_tries=len(lab_logs))["lab_tries"]
LAB_FAILED = c.fact(lab_failed=sum(1 for n in lab_logs if " failed" in (W / "logs" / f"{PREFIX}-lab-{n}.log").read_text(encoding="utf-8", errors="replace")))["lab_failed"]
sq_logs = [n for n in range(1, 60) if (W / "logs" / f"{PREFIX}-sqlite-{n}.log").exists()]
SQ_TRIES = c.fact(sqlite_tries=len(sq_logs))["sqlite_tries"]
SQ_FAILED = c.fact(sqlite_failed=sum(1 for n in sq_logs if " failed" in (W / "logs" / f"{PREFIX}-sqlite-{n}.log").read_text(encoding="utf-8", errors="replace")))["sqlite_failed"]
assert RED == ("4", "0", "4", "0", "9.89") and (SQ[0], SQ[1], SQ[2]) == (None, "21", "22") and (LAB[0], LAB[1]) == (None, "42"), (RED, SQ, LAB)
assert (LAB_TRIES, LAB_FAILED, SQ_TRIES, SQ_FAILED) == (2, 1, 6, 4), (LAB_TRIES, LAB_FAILED, SQ_TRIES, SQ_FAILED)
MUTA = "RESULT: 4 of 5 mutations killed; tree after the mutations: []" if PROVISIONAL else c.log(f"{PREFIX}-mutations.log")
MUTB = "RESULT: 1 of 1; tree after the mutation: []" if PROVISIONAL else c.log(f"{PREFIX}-mutations-b.log")
assert "RESULT: 4 of 5 mutations killed" in MUTA and "tree after the mutations: []" in MUTA, MUTA[-400:]
assert "RESULT: 1 of 1" in MUTB and "tree after the mutation: []" in MUTB, MUTB[-400:]
MFACT = c.fact(mutations=5, killed_first=4, killed_again=1, widths=10, scenarios=3, excepts=3, except_mutations=4, lookup=1)
MUTS, KILLED = MFACT["mutations"], MFACT["killed_first"] + MFACT["killed_again"]
assert MUTS == MFACT["except_mutations"] + MFACT["lookup"] and MFACT["except_mutations"] > MFACT["excepts"] and KILLED == MUTS
assert "All checks passed!" in c.log(f"{PREFIX}-ruff-2.log")
assert "RESULT: APPROVED" in c.log(f"{PREFIX}-fp-append.out")
assert "RESULT: APPROVABLE" in c.log(f"{PREFIX}-fp-check-pre.out")
assert "RESULT: APPROVABLE" in c.log(f"{PREFIX}-fp-check-3.log")
assert "RESULT: APPROVED" in c.log(f"{PREFIX}-fp-append-2.out")
assert "RESULT: APPROVED" in c.log(f"{PREFIX}-fp-check-4.log")
assert "Migrations and releases are current." in c.log(f"{PREFIX}-lab-migrate.log") and "Migrations and releases are current." in c.log(f"{PREFIX}-lab-migrate-2.log")
assert "rows removed with the draft objects: 7" in c.log(f"{PREFIX}-reinstall.log") and "influence versions now: [(1,), (2,), (3,), (4,)]" in c.log(f"{PREFIX}-reinstall.log")
VERSIONS = c.log(f"{PREFIX}-lab-versions-2.log")
assert "support [1, 2, 3]" in VERSIONS and "influence [1, 2, 3, 4, 5]" in VERSIONS and "quote [1, 2, 3, 4]" in VERSIONS and "webhook [1]" in VERSIONS, VERSIONS
APPEND_AT = c.fact(append_at=datetime.fromtimestamp((W / "logs" / f"{PREFIX}-fp-append-2.out").stat().st_mtime).strftime("%H:%M"))["append_at"]
APPEND1 = c.fact(append_first=datetime.fromtimestamp((W / "logs" / f"{PREFIX}-fp-append.out").stat().st_mtime).strftime("%H:%M"))["append_first"]
LOCKDOC = json.loads((repo / "migrations/registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FP12, FP1, FP0 = c.fact(fingerprints=[KEYS[-1][:12], KEYS[-2][:12], KEYS[-3][:12]], fingerprint_count=len(KEYS))["fingerprints"]
assert len(KEYS) == 212 and FP0 == "84cea00c2f91" and len(set(KEYS[-3:])) == 3, (len(KEYS), KEYS[-3:])
san = c.rows[c._line("| Sàn test |")]
trust_text(san)
HEAD = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây (?:sạch )?`([0-9a-f]{7})` \((.*)$", san)
OLDNUM = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", HEAD.group(4))
assert HEAD and HEAD.group(3) == "2d4fb97", san[:260]
OLD = c.fact(old=[int(OLDNUM.group(n)) for n in (1, 2, 3, 4)])["old"]
if PROVISIONAL:
    D = c.fact(provisional_default={"passed": 754, "skipped": 470, "seconds": "0.00", "exit": 0, "subtests": 43, "line": "754 passed, 470 skipped, 43 subtests passed in 0.00s", "ended": "00:00"})["provisional_default"]
else:
    DT = c.log(f"{PREFIX}-default.log")
    assert DT.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 |") and "on the clean tree of the item commit" in DT.split("\n")[0], DT.split("\n")[:10]
    dm = re.search(r"(\d+) passed, (\d+) skipped(?:, \d+ subtests passed)? in ([\d.]+)s", DT)
    em = re.search(r"^pytest exit=(\d+)$", DT, re.M)
    sm = re.search(r"(\d+) subtests passed", DT)
    endm = re.search(r"^ended (\d\d:\d\d):\d\d$", DT, re.M)
    assert dm and em and sm and endm and int(em.group(1)) == 0 and "failed" not in dm.group(0), (dm, em, sm, endm)
    D = c.fact(default_suite={"passed": int(dm.group(1)), "skipped": int(dm.group(2)), "seconds": dm.group(3), "exit": int(em.group(1)), "subtests": int(sm.group(1)),
                              "line": dm.group(0), "ended": endm.group(1)})["default_suite"]
HOLD_MIN = c.fact(hold_minutes=(seconds(datetime.now().strftime("%H:%M:%S")) - seconds(LOCKFULL)) // 60)["hold_minutes"]
GROWTH = c.fact(growth=[D["passed"] - OLD[1], D["skipped"] - OLD[2]], collected=D["passed"] + D["skipped"])["growth"]
SUB = c.fact(subtests=D["subtests"])["subtests"]
assert GROWTH == [4, 4] and D["passed"] + D["skipped"] == 1224 and SUB == 43, (D, OLD)
COLLECTED, PASSED, SKIPPED = D["passed"] + D["skipped"], D["passed"], D["skipped"]
SECS = c.fact(seconds_comma=D["seconds"].replace(".", ","))["seconds_comma"]
WRAP = (W / "tmp" / "r96-ledger-wrap.txt").read_text(encoding="utf-8")
LINES_READ, NONEMPTY = c.fact(lines_read=len(WRAP.splitlines()), lines_nonempty=sum(1 for row in WRAP.splitlines() if row.strip()))["lines_read"], sum(1 for row in WRAP.splitlines() if row.strip())
assert LINES_READ == 484 and NONEMPTY == 407, (LINES_READ, NONEMPTY)

# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [95, 94, 1, 20, 5, 29], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5), sched.group(8)) == ("11", "12", "98", "97"), (sched and sched.groups())
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
RUN = values[0] + 1
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, part2_run=values[0] - 1, review_no=int(sched.group(3)), next_review_no=int(sched.group(4)),
           next_review_run=int(sched.group(5)), next_r32=int(sched.group(8)), since8=values[4], counters=values)
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 23, 35, 1, 3), (len(items), tally)
c.items(len(items), DONE)
c.fact(tally=dict(tally))
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
tally_delta = len(tally_lines) - folded_before
assert tally_delta >= 0 and values[3] == folded_before, (len(tally_lines), folded_before, values[3])
c.fact(tally_before=folded_before, tally_after=len(tally_lines), tally_delta=tally_delta)
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + tally_delta, values[4] + 1, values[5] + 1]
LESSON_NO = c.fact(lesson_no=len([r for r in c.lesson_rows if re.match(r"^\d+\. ", r)]) + 1)["lesson_no"]

# --- code counts of the committed files (never typed from memory) ----------------------------------------------------------------
_sql = (repo / "migrations/influence/005_event_tasks.sql").read_text(encoding="utf-8")
_app = (repo / "app/influence_execution.py").read_text(encoding="utf-8")
_mod = (repo / "app/influence_execution_models.py").read_text(encoding="utf-8")
_tst = (repo / "tests/test_influence_execution.py").read_text(encoding="utf-8")
_line_app = _app[_app.index("STAFF = ("):]
_line_mod = _mod[_mod.index("TASK_GUARDS = ("):]
INV = c.fact(code_counts={
    "tables": len(re.findall(r"^CREATE TABLE ", _sql, re.M)),
    "policies": len(re.findall(r"^CREATE POLICY ", _sql, re.M)),
    "functions": len(re.findall(r"^CREATE FUNCTION ", _sql, re.M)),
    "triggers": len(re.findall(r"^CREATE TRIGGER ", _sql, re.M)),
    "guards": _line_mod.count("CREATE TRIGGER IF NOT EXISTS "),
    "routes": len(re.findall(r"^@router\.", _line_app, re.M)),
    "excepts": len(re.findall(r"^\s*except\b", _line_app, re.M)),
    "test_funcs": len(re.findall(r"^def test_", _tst, re.M)),
})["code_counts"]
assert INV == {"tables": 1, "policies": 3, "functions": 5, "triggers": 4, "guards": 9, "routes": 5, "excepts": 3, "test_funcs": 18}, INV
assert INV["excepts"] == MFACT["excepts"] and INV["functions"] == INV["triggers"] + MFACT["lookup"]
NEW_FUNCS = c.fact(new_test_funcs=INV["test_funcs"] - 14)["new_test_funcs"]
COLLECT = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", "tests/test_influence_execution.py"],
                         cwd=repo, capture_output=True, text=True, encoding="utf-8").stdout
EXEC_COLLECTED = c.fact(exec_collected=len([line for line in COLLECT.split("\n") if "::test_" in line]))["exec_collected"]
assert EXEC_COLLECTED == 35, EXEC_COLLECTED
WIDTHS = c.fact(widths=10)["widths"]
PART2, PART3, PART4 = c.fact(part2=(4, 6, 6), part3=(4, 6, 6), part4=(NEW_FUNCS, KILLED, MUTS))["part2"], c.fact(part3=(4, 6, 6))["part3"], (NEW_FUNCS, KILLED, MUTS)
assert PART4 == (NEW_FUNCS, KILLED, MUTS) and NEW_FUNCS == 4, (PART4, NEW_FUNCS, KILLED, MUTS)

# --- AD-60 sheet update (strictly inside the review caps: <=700 added to field 10, <=500 to field 11) ---------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
OLD_FIELDS = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): c.rows[i] for i in range(start, end) if re.match(r"^\| (\d+)\. ", c.rows[i])}
assert sorted(OLD_FIELDS, key=int) == [str(n) for n in range(1, 16)]
trust_text(*OLD_FIELDS.values())
c.brief(HEADING, "9. Technical constraints",
        f"Lượt {RUN} (`{CODE}`): cài `migrations/influence/005_event_tasks.sql` (`amc_acl.influence_versions=[1, 2, 3, 4, 5]`; {INV['tables']} bảng `influence_event_tasks`: việc có tiêu đề, hạn là một thời điểm, người phụ trách, trạng thái kèm giờ và người hoàn thành, phiên bản; {INV['policies']} chính sách dòng, {INV['triggers']} hàm trigger, và hàm `amc_acl.influence_staff` đọc vai trò nhân viên của tenant với quyền chủ migration, vì chính sách `membership_read` chỉ cho editor đọc dòng thành viên của chính họ), thêm vào `app/influence_execution_models.py` ({INV['guards']} guard SQLite) và `app/influence_execution.py` ({INV['routes']} route; mỗi route ghi một nhánh `except DBAPIError`; không `FOR UPDATE` hàng cha).")
c.brief(HEADING, "10. Acceptance criteria",
        f"Tiến độ lượt {AT} ngày {DAY} (`{CODE}`): phần bốn đạt trọn trên SQLite và PostgreSQL lab (ba việc có hạn kèm múi giờ và người phụ trách, hoàn thành hai việc, việc quá hạn hiện đúng ở lần đọc; khách sửa nhận 404; chéo tenant và chéo khách trả 404 hai lần; SQL thô có đối chứng dương; audit nhân viên một, khách không; {KILLED}/{MUTS} đột biến bị bắt; cổng mức 5). Lab bắt một lỗi sản phẩm: hỏi vai trò của người phụ trách khác trong phiên của người viết trả rỗng với editor, sửa bằng `amc_acl.influence_staff`. Chưa làm: giao diện phần một đến bốn, phần năm, tài liệu module và đóng L3.")
c.brief(HEADING, "11. Test requirements",
        f"Lượt {RUN}: thêm {NEW_FUNCS} hàm phép thử ({EXEC_COLLECTED} thu thập): SQLite {SQ[1]}/{SQ[2]} bỏ qua, lab {LAB[1]}/{LAB[1]}; {LAB_FAILED} trong {LAB_TRIES} lần chạy lab đỏ (một lỗi sản phẩm do lab bắt và một lỗi câu lệnh SQL thô của phép thử); đột biến {KILLED}/{MUTS} (một đột biến bị bắt ở phép thử quá hạn khi chạy lại); kiểm kê 1 đạt (ghim `assignee_id` của hai route ghi); {WIDTHS} cột varchar đạt; bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, +{GROWTH[0]}/+{GROWTH[1]}); fingerprint `{FP12}`.")
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-60e-red.log`, `AD-60e-sqlite-6.log`, `AD-60e-lab-2.log`, `AD-60e-lab-final.log`, `AD-60e-mutations.log`, `AD-60e-mutations-b.log`, `AD-60e-widths-2.log`, `AD-60e-inventory.log`, `AD-60e-lab-versions-2.log`, `AD-60e-fp-append-2.out`, `AD-60e-default.log`; công cụ `$W/tmp/r96_widths.py`, `r96_mutate.py`, `r96_mutate_b.py`, `r96_reinstall.py`, `r96.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: mã phần bốn ở `{CODE}` (`influence_versions=[1, 2, 3, 4, 5]`); lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` viết mã phần năm (đo lường kết quả: `influence_outcomes`, migration mức 6, phép thử cháy trước, API, SQLite/lab, đột biến), rồi giao diện `#/influence`, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng `AD-60` ở mức L3 trong lab.")
GROWN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) - len(OLD_FIELDS[re.match(r"^\| (\d+)\. ", c.rows[i]).group(1)])
         for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert GROWN["10"] <= 700 and GROWN["11"] <= 500, GROWN
c.fact(grown=GROWN)

# --- archive: 1 journal row, 1 decision, 2 measurement rows -----------------------------------------------------------------------------
row = (
    f"| {DAY} | Cách phần bốn của `AD-60` giữ việc và hạn của sự kiện: một bảng `influence_event_tasks` trên brief đã bàn giao (tiêu đề, hạn là một thời điểm mang múi giờ của yêu cầu, người phụ trách là nhân viên của tenant, trạng thái `todo` → `done` kèm giờ và người hoàn thành, phiên bản tăng một mỗi lần đổi); «quá hạn» tính lúc đọc, không lưu; việc đã xong không đổi nữa; khách đọc; và ai là nhân viên của tenant được hỏi qua một hàm `SECURITY DEFINER` của cơ sở dữ liệu (`amc_acl.influence_staff`) ở cả chính sách, trigger và route | «Quá hạn» là câu hỏi về «bây giờ», nên lưu nó là lưu kết quả tính sẵn (trái trường 12) và lỗi thời ngay khi đồng hồ đi tiếp; phiên bản đọc-đổi bắt được lượt ghi đua (đổi người phụ trách hoặc hoàn thành từ bản đã đọc); trên PostgreSQL chính sách `membership_read` chỉ cho editor đọc dòng thành viên của chính họ, nên hỏi vai trò của người phụ trách khác qua bảng `memberships` trong phiên của người viết trả rỗng ở cả ba lớp (lab bắt được: 404 ở route, 42501 ở trigger), SQLite không bắt được | Lưu cờ quá hạn và tính lại bằng công việc nền (thêm trạng thái để lệch); một cột «quá hạn» cập nhật bằng trigger theo đồng hồ (trigger chỉ chạy khi có lệnh ghi); sửa ngầm một `UPDATE` của editor để tự tra vai trò qua bảng với quyền người viết (vẫn rỗng dưới RLS); đọc vai trò trong route bằng câu hỏi riêng cho từng vai (trùng lặp ba lớp) | Hạn nhập không mang độ lệch múi giờ bị từ chối 422; `amc_acl.influence_staff` chỉ trả lời cho tenant của giao dịch và bị `REVOKE` từ `PUBLIC`; một `UPDATE` sai vai ngoài API vẫn im lặng dưới RLS (đọc số dòng); route gán người phụ trách của module hỗ trợ còn cách tra cũ (ghi ở mục 11) | Vòng tự động |")
assert row.count(" | ") == 5 and "{" not in row, row[:60]
c.decision(row)
BUSY = f"Gộp {tally_delta} lượt BUSY (tổng {NEW_COUNTERS[3]}). " if tally_delta else ""
c.journal(
    f"| 2026-12-14, {LOCK} đến {AT} | {ITEM} | Mã phần bốn của AD-60 (hậu cần sự kiện: `influence_event_tasks`, `{CODE}`, {ADDED} dòng thêm trong {len(NUMSTAT)} tệp). "
    f"Phép thử cháy trước `tests/test_influence_execution.py` ({RED[0]} lỗi, {RED[2]} bỏ qua trên mã cũ). Triển khai `migrations/influence/005_event_tasks.sql` ({INV['tables']} bảng, {INV['policies']} chính sách dòng, {INV['functions']} hàm: {INV['triggers']} trigger và `amc_acl.influence_staff`, nâng `amc_acl.influence_versions` lên `[1, 2, 3, 4, 5]`), `migrations/apply.py`, `migrations/influence_contract.py`, thêm vào `app/influence_execution_models.py` ({INV['guards']} guard SQLite) và `app/influence_execution.py` ({INV['routes']} route, {INV['excepts']} nhánh `except`), cổng mức 5 của hai tệp phép thử. "
    f"Lần chạy lab thứ nhất đỏ vì lỗi sản phẩm và lỗi phép thử: hỏi vai trò của người phụ trách khác qua `memberships` dưới RLS của người viết trả rỗng với editor (sửa bằng hàm `amc_acl.influence_staff` ở chính sách, trigger và route; gỡ các đối tượng nháp của lab bằng `$W/tmp/r96_reinstall.py`, ghi fingerprint lần hai rồi migrate lần hai), và câu lệnh SQL thô «sinh ra đã xong» thiếu một biểu thức (42601). {SQ_FAILED} trong {SQ_TRIES} lần SQLite đỏ vì phép thử (dữ liệu hành trình làm một việc quá hạn ngay giữa trưa; route `assignee` chưa ghim; tên biến che một hàm trợ giúp; giá trị không dùng dấu nháy trong SQL thô). Kiểm {WIDTHS} cột varchar (`r96_widths.py`: 0 hẹp), kiểm kê 1 đạt (hai route ghi ghim `assignee_id`), SQLite {SQ[1]} đạt / {SQ[2]} bỏ qua, fingerprint `{FP12}` ({len(KEYS)} khóa) trước `auto_lab.py migrate` lần hai, PostgreSQL lab {LAB[1]} đạt, {KILLED}/{MUTS} đột biến bị bắt (`r96_mutate.py`: {MFACT['killed_first']} trong {MUTS} ở lần đầu; `r96_mutate_b.py`: đột biến còn lại với phép thử quá hạn), ruff đạt. "
    f"Bộ mặc định trên cây sạch `{CODE}`: {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, {SECS} s, xong lúc {D['ended']}), sàn tăng {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua. {BUSY}Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt ({GAP} phút sau lượt trước). Sổ do một tác tử chỉ đọc đọc thay phiên chính, trọn {LINES_READ} dòng bọc ({NONEMPTY} dòng không trống). | `{CODE}` (mã phần bốn, migration v5, phép thử, khóa runtime) và commit sổ của lượt này | `test_influence_execution.py` + `test_influence.py` SQLite {SQ[1]}/{SQ[2]} bỏ qua, lab {LAB[1]}/{LAB[1]}; {KILLED}/{MUTS} đột biến; bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua); `$W/logs/AD-60e-*` | Lượt {N['next_run']}: mã phần năm (đo lường kết quả) rồi giao diện, tài liệu và đóng ở mức L3 trong lab |")
c.measure(
    f"| `tests/test_influence_execution.py` + `tests/test_influence.py` trên SQLite và PostgreSQL lab (`AMC_TEST_PG=1`), cây `{CODE}`, lượt {AT} ngày {DAY}; kiểm kê, bề rộng và đột biến | PostgreSQL lab: {LAB[1]} đạt, 0 bỏ qua, 0 lỗi ({LAB[4]} s; trước đó lần hai trên cùng mã: {LAB2[1]} đạt, {LAB2[4]} s; lần thứ nhất đỏ vì lỗi sản phẩm và lỗi phép thử). Lần cháy trước mã: {RED[0]} lỗi, {RED[2]} bỏ qua ({RED[4]} s). Kiểm kê mã định danh: 1 đạt (hai route ghi của phần bốn có trường `assignee_id` trong thân, đã ghim). Bề rộng {WIDTHS} cột varchar: 0 cột quá hẹp (`r96_widths.py`). Đột biến `$W/tmp/r96_mutate.py` và `r96_mutate_b.py`: {MUTS} đột biến, {KILLED} bị bắt ({MFACT['except_mutations']} đột biến trên {MFACT['excepts']} nhánh `except` của phần bốn, mỗi route một nhánh; một đột biến của phép tra người phụ trách trên PostgreSQL: sống sót ở phép thử cách ly, vốn giữ quy tắc đó bằng SQL thô, bị bắt ở phép thử quá hạn vì chính sách dòng trả 409 thay vì 404), cây hoàn nguyên sạch |")
c.measure(
    f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`, lượt {AT} ngày {DAY} | {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUB} subtest đạt ({SECS} s; chạy với `-q`). Sàn tăng {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua: `tests/test_influence_execution.py` có {INV['test_funcs']} hàm, {EXEC_COLLECTED} thu thập ({NEW_FUNCS} hàm mới dùng fixture `api` cho {NEW_FUNCS} đạt và {NEW_FUNCS} bỏ qua). Ruff đạt. Fingerprint runtime mới `{FP12}` ({len(KEYS)} fingerprint trong tệp khóa) ghi ở lượt {APPEND_AT} sau mã phần bốn của AD-60 đã sửa theo lab, sau fingerprint `{FP1}` của bản nháp ghi ở lượt {APPEND1} trước lần migrate đầu, và trước `{FP0}` của lượt {values[0]}; mỗi lần ghi đều trước `migrate` của lab (`amc_acl.influence_versions=[1, 2, 3, 4, 5]`) |")
c.lesson(f"Trên PostgreSQL lab, hỏi vai trò của một người dùng KHÁC qua bảng `memberships` trong phiên của người viết chỉ thấy dòng của chính người viết khi người viết là editor (chính sách `membership_read`: `user_id` là người viết, hoặc admin và chủ tenant). Route, chính sách dòng và trigger của phần bốn lượt {RUN} đều hỏi như vậy nên editor không giao việc được cho người khác (404 ở route, 42501 ở trigger); SQLite không bắt được. Sửa bằng một hàm `SECURITY DEFINER` (`amc_acl.influence_staff(tenant, user)`, chỉ trả lời cho tenant của giao dịch) dùng ở cả ba lớp. Khi một luật nói về vai trò của người thứ ba, đọc bằng hàm của chủ migration ở mọi lớp, và phép thử trên lab phải có editor làm việc với người phụ trách là người khác. Lượt {RUN}.")

# --- ledger: section 7, 11, counters, schedule, lab, previous run, item in progress, next work, floors, fingerprint, checkpoint --------------
c.swap(f"| {ITEM} |",
       "còn giao diện phần một đến ba, các phần bốn và năm, tài liệu và đóng L3 | IN_PROGRESS",
       f"lượt {RUN}: mã phần bốn (việc của sự kiện `influence_event_tasks`, hạn mang múi giờ, người phụ trách, `todo` → `done`, «quá hạn» tính lúc đọc, migration v5, {NEW_FUNCS} hàm phép thử, {KILLED}/{MUTS} đột biến, `{CODE}`); còn giao diện phần một đến bốn, phần năm, tài liệu và đóng L3 | IN_PROGRESS")
MK = "| MKT-14 ở sandbox (AD-09, lượt 12:04): "
MKOLD = re.search(r"mã phần ba, hồ sơ thỏa thuận với lần duyệt của khách theo số bản và digest, ở `2d4fb97` từ lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}); quyết định của khách gắn với digest của nội dung", c.rows[c._line(MK)])
assert MKOLD, c.rows[c._line(MK)][-400:]
c.swap(MK, MKOLD.group(0),
       f"mã phần ba, hồ sơ thỏa thuận với lần duyệt của khách theo số bản và digest, ở `2d4fb97` từ lượt {MKOLD.group(1)} ngày {MKOLD.group(2)}; mã phần bốn, việc của sự kiện với hạn mang múi giờ và «quá hạn» tính lúc đọc, ở `{CODE}` từ lượt {AT} ngày {DAY}; quyết định của khách gắn với digest của nội dung")
c.counters(*NEW_COUNTERS, review_note)
CHECKED = re.search(r"\(lần kiểm gần nhất (\d\d/\d\d/\d{4}) lúc (\d\d:\d\d)\)", lich)
OPENED_AT = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) \(lượt này mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt (\d+) nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ (hai|ba|bốn|năm|sáu|bảy|tám) liên tiếp báo hoạt động trở lại\.", lich)
COUNTS = re.search(r"[.;] ([A-Za-zÀ-Ỹà-ỹ ]+?) lượt định kỳ có khóa tính đến lượt này; trong đó ([A-Za-zÀ-Ỹà-ỹ ]+?) lượt có tiến triển", lich)
ORDINAL = {"hai": "ba", "ba": "bốn", "bốn": "năm", "năm": "sáu", "sáu": "bảy", "bảy": "tám"}
assert CHECKED and OPENED_AT and COUNTS and (OPENED_AT.group(2), OPENED_AT.group(5)) == (str(values[0]), str(values[0] - 1)), (CHECKED and CHECKED.groups(), OPENED_AT and OPENED_AT.groups())
assert (COUNTS.group(1).lower(), COUNTS.group(2)) == (words(values[0]), words(values[1])), (COUNTS.groups(), words(values[0]), words(values[1]))
for old, new in (
    (CHECKED.group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
    (OPENED_AT.group(0), OPENED_AT.group(0).replace(f"ở đầu lượt {values[0]} (", f"ở đầu lượt {RUN} (").replace(
        f"lượt này mở lúc {OPENED_AT.group(3)}, {OPENED_AT.group(4)} phút sau khi lượt {OPENED_AT.group(5)} nhả khóa lúc {OPENED_AT.group(6)}",
        f"lượt này mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}").replace(f"lượt thứ {OPENED_AT.group(7)} liên tiếp", f"lượt thứ {ORDINAL[OPENED_AT.group(7)]} liên tiếp")),
    (f"{COUNTS.group(1)} lượt định kỳ có khóa tính đến lượt này; trong đó {COUNTS.group(2)} lượt có tiến triển",
     f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển"),
):
    c.swap("| Lịch |", old, new)
LBOLD = "Đo ở lượt 16:14 ngày 14/12/2026: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; ba dòng migration của thương mại, thanh toán và bộ nhận webhook ở mức 1, dòng PR & Influence ở mức 4, dòng support desk ở mức 3, dòng báo giá và hợp đồng ở mức 4, đọc bằng lệnh từ các bảng phiên bản của lab, `$W/logs/AD-60d-lab-versions.log`)"
assert c.rows[c._line("| Lab |")].count(LBOLD) == 1
c.swap("| Lab |", LBOLD,
       f"Đo ở lượt {AT} ngày {DAY}: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; ba dòng migration của thương mại, thanh toán và bộ nhận webhook ở mức 1, dòng PR & Influence ở mức 5, dòng support desk ở mức 3, dòng báo giá và hợp đồng ở mức 4, đọc bằng lệnh từ các bảng phiên bản của lab, `$W/logs/AD-60e-lab-versions-2.log`)")
LTAIL = "Lượt 95 (AD-60): `auto_lab.py migrate` đạt ở lần đầu (`$W/logs/AD-60d-lab-migrate.log`, `amc_acl.influence_versions=[1, 2, 3, 4]`); fingerprint được ghi trước migrate. Về lượt 94 (AD-60):"
assert c.rows[c._line("| Lab |")].count(LTAIL) == 1
c.swap("| Lab |", LTAIL,
       f"Lượt {RUN} (AD-60): `auto_lab.py migrate` đạt hai lần (`$W/logs/AD-60e-lab-migrate.log` cài bản nháp mức 5; `$W/logs/AD-60e-lab-migrate-2.log` cài lại bản đã sửa sau khi gỡ các đối tượng nháp bằng `$W/tmp/r96_reinstall.py`, `amc_acl.influence_versions=[1, 2, 3, 4, 5]`); fingerprint được ghi trước mỗi lần migrate (`$W/logs/AD-60e-fp-append.out`, `$W/logs/AD-60e-fp-append-2.out`). Về lượt 95 (AD-60): `auto_lab.py migrate` đạt ở lần đầu (`$W/logs/AD-60d-lab-migrate.log`, `amc_acl.influence_versions=[1, 2, 3, 4]`); fingerprint được ghi trước migrate. Về lượt 94 (AD-60):")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-14, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Mã phần bốn (`{CODE}`): việc của sự kiện trên brief đã bàn giao (`influence_event_tasks`: tiêu đề, hạn mang múi giờ, người phụ trách là nhân viên của tenant, `todo` → `done` kèm giờ và người hoàn thành, phiên bản tăng một mỗi lần đổi, «quá hạn» tính lúc đọc), `005_event_tasks.sql` mức 5 với `amc_acl.influence_staff`, thêm vào `app/influence_execution.py` và `app/influence_execution_models.py`. "
    f"{WIDTHS} cột varchar khớp, kiểm kê 1 đạt (ghim `assignee_id`), `test_influence_execution.py` + `test_influence.py`: SQLite {SQ[1]} đạt / {SQ[2]} bỏ qua, PostgreSQL lab {LAB[1]} đạt; {KILLED}/{MUTS} đột biến bị bắt (`r96_mutate.py`, `r96_mutate_b.py`). Bộ mặc định trên cây sạch `{CODE}`: {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi ({SECS} s), sàn tăng {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua. Ruff đạt; fingerprint `{FP12}` ghi trước mỗi lần migrate. {BUSY}Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | `{ITEM}` đang làm (IN_PROGRESS; phiếu 15 trường ở mục 8 lập trước khi viết mã ở lượt 11:12 ngày 14/12/2026): năm phần theo các bước của WF-15 — nghiên cứu và danh sách chọn; bản thảo với kiểm «giữ đúng phạm vi»; hồ sơ quyền, hợp đồng, giá và thù lao; hậu cần sự kiện; đo lường. Lượt bàn giao của brief mở pha thực thi. "
    f"Mã phần một (nghiên cứu và danh sách chọn, migration v2) ở `7f27941` từ lượt 13:42 ngày 14/12/2026; mã phần hai (bản thảo, kiểm bằng quy tắc, dấu «đã kiểm», migration v3, {PART2[0]} hàm phép thử, {PART2[1]}/{PART2[2]} đột biến; phép thử chèn đối thủ assert câu chữ từ lượt {N['prev']}) ở `08940d2` từ lượt 15:16 ngày 14/12/2026; mã phần ba (hồ sơ thỏa thuận, lần duyệt của khách, hợp đồng, migration v4, {PART3[0]} hàm phép thử, {PART3[1]}/{PART3[2]} đột biến) ở `2d4fb97` từ lượt 16:14 ngày 14/12/2026; mã phần bốn (hậu cần sự kiện, migration v5, {NEW_FUNCS} hàm phép thử, {KILLED}/{MUTS} đột biến) ở `{CODE}` từ lượt {AT} ngày {DAY}; còn giao diện phần một đến bốn, phần năm, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab. Quyết định thiết kế ở lưu trữ phần B. "
    f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và viết mã phần năm (đo lường kết quả). `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
WAITOLD = "Chờ chủ dự án: XD-02, AD-49, AD-50, AD-51, AD-52, AD-35 (hai brief, cách đọc câu cổng), đề xuất G-7, G-8 và G-9."
assert vk.count(WAITOLD) == 1, vk.count(WAITOLD)
c.swap(VK, WAITOLD, "Chờ chủ dự án: XD-01, XD-02, AD-49, AD-50, AD-51, AD-52, AD-35 (hai brief, cách đọc câu cổng), một câu hỏi của AD-40, đề xuất G-7, G-8, G-9 và G-10.")
TAILOLD = re.search(r"Việc kế: viết mã phần bốn của `AD-60` \(hậu cần sự kiện: `influence_event_tasks`, phép thử cháy trước, migration v5, API\), rồi phần năm, trang `#/influence`, tài liệu `docs/INFLUENCE-OPERATIONS\.md` và đóng ở mức L3 trong lab \(mã phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`\), rồi AD-59 theo review 8 lần thứ \d+;", vk)
assert TAILOLD, "tail missing"
c.swap(VK, TAILOLD.group(0),
       f"Việc kế: viết mã phần năm của `AD-60` (đo lường kết quả: `influence_outcomes`, phép thử cháy trước, migration v6, API), rồi trang `#/influence`, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab (mã phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`, phần bốn ở `{CODE}`), rồi AD-59 theo review 8 lần thứ {N['review_no']};")
MIL = "| Milestone |"
MILOLD = "phần còn thiếu có hạng mục AD-56, AD-52)"
assert c.rows[c._line(MIL)].count(MILOLD) == 1
trust_text(c.rows[c._line("| AD-56 |")])
c.swap(MIL, MILOLD, "phần còn thiếu có hạng mục AD-56, đóng ở mức L3 trong lab ở lượt 00:36 ngày 14/12/2026, và AD-52)")
c.replace("| Sàn test |", (
    f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DAY} trên cây sạch `{CODE}` (mã phần bốn của AD-60: `tests/test_influence_execution.py` {INV['test_funcs']} hàm, {EXEC_COLLECTED} thu thập; sổ điều hành của lượt chưa commit khi đo, không ảnh hưởng bộ thử): {COLLECTED} phép thử thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUB} subtest đạt ({SECS} s). So với sàn trước đó ({OLD[1]} đạt, {OLD[2]} bỏ qua): thêm {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua, đều do tệp phép thử mới ({NEW_FUNCS} hàm mới dùng fixture `api` cho {NEW_FUNCS} đạt và {NEW_FUNCS} bỏ qua); không phép thử nào khác đổi trạng thái. Lý do ghi ở trường 11 của phiếu AD-60 ở mục 8. "
    f"Trước đó, lượt {HEAD.group(1)} ngày {HEAD.group(2)} trên cây `{HEAD.group(3)}` ({HEAD.group(4)}"))
kt = c.rows[c._line("| Kiểm thử |")]
trust_text(kt)
KHEAD = re.search(r"Mặc định \d+ phép thử trên SQLite: \d+ đạt, \d+ bỏ qua, 0 lỗi, 0 xfail, \d+ subtest đạt \(lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, cây `[0-9a-f]{7}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu [^)]*\)\.", kt)
assert KHEAD, kt[:260]
c.swap("| Kiểm thử |", KHEAD.group(0),
       f"Mặc định {COLLECTED} phép thử trên SQLite: {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUB} subtest đạt (lượt {AT} ngày {DAY}, cây `{CODE}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-60 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19, AD-56, AD-57 và AD-58, nay ở lưu trữ phần E).")
fp = c.rows[c._line("| Fingerprint runtime |")]
trust_text(fp)
OLD_FP = re.search(r"fingerprint mới nhất `([0-9a-f]{12})` ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) ", fp)
assert OLD_FP and FP0 == OLD_FP.group(1), (OLD_FP and OLD_FP.groups(), FP0)
c.swap("| Fingerprint runtime |", f"fingerprint mới nhất `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}",
       f"fingerprint mới nhất `{FP12}` ghi ở lượt {APPEND_AT} ngày {DAY} sau khi sửa mã phần bốn của AD-60 theo lab (`app/influence_execution.py`, `migrations/influence/005_event_tasks.sql`, `migrations/registry-runtime.lock.json`), {len(KEYS)} fingerprint trong tệp khóa; trước đó fingerprint `{FP1}` ghi ở lượt {APPEND1} ngày {DAY} cho bản nháp của cùng mã, trước khi vào lab; trước đó fingerprint `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}")
c.swap("| Fingerprint runtime |", "210 fingerprint trong tệp khóa; trước đó fingerprint `549535bc7415`", "210 fingerprint trong tệp khóa lúc đó; trước đó fingerprint `549535bc7415`")
RISK = "| Quy tắc hai giờ của khóa (ghi ở lượt 13:13 ngày 13/12/2026): "
assert c.rows[c._line(RISK)].startswith(RISK) and c.rows[c._line(RISK) + 1].strip() == "", "the risk table does not end where expected"
c.after(RISK, [
    f"| Lượt {RUN} (AD-60, ghi lúc {AT} ngày {DAY}): route gán người phụ trách của module hỗ trợ (`app/support_ops.py`, `assign_ticket`) tra dòng `memberships` của người khác trong phiên của người viết; trên PostgreSQL chính sách `membership_read` chỉ cho editor đọc dòng của chính họ, nên theo mã một editor không gán việc được cho nhân viên khác (404); phép thử của module chỉ có editor gán cho chính họ. Phần bốn của AD-60 đã sửa cách tra này bằng `amc_acl.influence_staff` | Editor không phân việc được trong hỗ trợ trên PostgreSQL; chỉ hiện trên lab | Vòng tự động | Mở từ lượt {RUN}; kết luận từ đọc mã và chính sách, chưa tái hiện qua route trên lab; chưa có hạng mục riêng, chưa sửa mã |"])
knext = c.rows[c._line("| Kế tiếp |")]
NEXTOLD = re.search(r"Lượt 95 \(16:14\): mã phần ba của AD-60 \(hồ sơ thỏa thuận, lần duyệt của khách theo số bản và digest, hợp đồng đến `signed`, migration v4, 4 hàm phép thử, 6/6 đột biến, `2d4fb97`\)", knext)
assert NEXTOLD and knext.rstrip().endswith(NEXTOLD.group(0) + " |"), knext[-240:]
c.tail("| Kế tiếp |", NEXTOLD.group(0), NEXTOLD.group(0) + f"; Lượt {RUN} ({AT}): mã phần bốn của AD-60 (việc của sự kiện, hạn mang múi giờ, «quá hạn» tính lúc đọc, migration v5, {NEW_FUNCS} hàm phép thử, {KILLED}/{MUTS} đột biến, `{CODE}`)")
k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
MIDDLE = "".join((
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` (đang IN_PROGRESS; mã phần một ở `7f27941`, mã phần hai ở `08940d2`, mã phần ba ở `2d4fb97`, mã phần bốn ở `{CODE}`, `influence_versions=[1, 2, 3, 4, 5]`) và viết mã **phần năm: đo lường kết quả** (`influence_outcomes`, theo brief). Thứ tự: ",
    f"(1) TRƯỚC khi viết mã: mở ghi chú phản hồi về bảng mới (`feedback/amc-new-table-sqlite-vs-postgres.md`) và về đồng hồ/rollback (`feedback/amc-ordering-clock-and-rollback-expiry.md`); đọc quyết định thứ sáu của hạng mục (lưu trữ phần B) cho hành trình nghiệm thu đóng của phần năm. Một luật nói về vai trò của người dùng KHÁC (người phụ trách, người duyệt) thì đọc bằng hàm `SECURITY DEFINER` của chủ migration (`amc_acl.influence_staff(tenant, user)` đã có từ phần bốn; chỉ trả lời cho tenant của giao dịch) ở cả chính sách, trigger và route, vì chính sách `membership_read` chỉ cho editor đọc dòng thành viên của chính họ (bài học {LESSON_NO} của lượt {RUN}); phép thử trên lab phải có editor làm việc với một người khác. ",
    "(2) viết phép thử cháy trước trong `tests/test_influence_execution.py` (kết quả khai báo `declared` → `reconciled` chỉ khi có digest biên nhận; tổng số tính lúc đọc; thiếu nguồn hoặc ngày trả 422; khách chỉ đọc; chéo tenant và chéo khách gửi hai lần có đối chứng; SQL thô phụ thuộc nhau trong MỘT giao dịch (`raw_sequence`), một `UPDATE` sai vai đọc số dòng (`raw_update`); audit nhân viên một và khách không; chèn đối thủ và đột biến từng nhánh `except`, mỗi route một nhánh; cổng mức 6); ",
    "(3) migration của phần năm (tệp kế tiếp của `migrations/influence/`, `amc_acl.influence_versions=[1, 2, 3, 4, 5, 6]`), `migrations/apply.py`, `migrations/influence_contract.py`, cổng của `tests/test_influence.py` và `tests/test_influence_execution.py`, `app/influence_execution_models.py` (GUARDS SQLite), `app/influence_execution.py`; ",
    f"(4) đo bề rộng `varchar` bằng script (`$W/tmp/r96_widths.py` là mẫu), chạy kiểm kê riêng (route mới có trường định danh trong thân thì ghim), chạy SQLite, ghi fingerprint runtime TRƯỚC `auto_lab.py migrate`, chạy PostgreSQL lab; nếu lab bắt lỗi ở migration đã cài thì gỡ các đối tượng nháp của đúng phiên bản đó (`$W/tmp/r96_reinstall.py` là mẫu: kiểm tên cơ sở dữ liệu lab và danh sách phiên bản), sửa tệp, ghi fingerprint lần hai rồi migrate lần hai; đột biến từng nhánh `except` trên lab (`$W/tmp/r96_mutate.py` là mẫu) chạy trước bộ mặc định vì nó đổi tệp trên cây rồi hoàn nguyên; một đột biến sống sót thì tìm phép thử thật sự assert luật đó trước khi kết luận (`$W/tmp/r96_mutate_b.py`); ruff, commit tệp hạng mục rồi chạy bộ mặc định trên cây sạch ở tiến trình nền nhưng chờ bằng vòng lặp foreground (không kết thúc phiên khi còn giữ khóa). ",
    f"Giữ quy định review lần thứ {N['review_no']}: tối đa 700 ký tự ở trường 10 và 500 ký tự ở trường 11 mỗi lượt; đối chiếu trường 10 và trường 11 với tệp phép thử bằng lệnh trước khi viết «Chưa làm»; chỉ ghi «có lỗi» sau khi phép thử đỏ trên mã cũ. ",
    f"Câu hỏi mang theo từ phần hai (xem lại khi làm phần năm): ngày giờ, địa chỉ và số điện thoại trong thư cũng bị coi là số liệu của phép kiểm phạm vi, vì brief đã bàn giao không thêm mục được (quyết định của lượt {N['part2_run']} ở lưu trữ phần B). Việc còn ghi ở mục 11: route gán người phụ trách của module hỗ trợ tra vai trò trong phiên của người viết (ghi ở lượt {RUN}; chưa tái hiện trên lab). Sau phần năm: giao diện `#/influence` của cả năm phần (hành trình Chromium ở 1440 px, 820 px và 390 px, sáng và tối, bằng bàn phím), tài liệu `docs/INFLUENCE-OPERATIONS.md`, cập nhật dòng MKT-14 và đóng `AD-60` ở mức L3 trong lab; hành trình nghiệm thu đóng của từng phần ở quyết định thứ sáu của hạng mục (lưu trữ phần B). ",
    f"Sau `AD-60`: AD-59 (review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án); `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. Lần review 8 kế (lần thứ {N['next_review_no']}) ở đầu lượt {N['next_review_run']}, lần rà 32 kế ở đầu lượt {N['next_r32']}. ",
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). ",
    f"Bắt đầu bằng: phiếu `{ITEM}` ở mục 8 (trường 6, trường 8, trường 9), `app/influence.py`, `app/influence_execution.py`, `migrations/influence/005_event_tasks.sql` và `migrations/influence_contract.py`, `$W/tmp/r95.py` và `r96.py` (mẫu lượt viết mã của một hạng mục đã mở). Việc dang: không có mã dở; cây sạch sau commit ghi sổ. ",
))
REST = CP[a1:]
SCHEDOLD = re.search(r"Lịch: ứng dụng báo `enabled` \d, `\w+` ở đầu lượt (\d+) và lượt (\d+) \(sau chuỗi 15 lượt 74\.\.88 báo tạm dừng\); tiếp tục kiểm bằng `automation_check\.py` ở đầu lượt (\d+), không tự tạo lịch mới\.", REST)
assert SCHEDOLD and [SCHEDOLD.group(n) for n in (1, 2, 3)] == [str(values[0] - 1), str(values[0]), str(RUN)], (SCHEDOLD and SCHEDOLD.groups())
REST = REST.replace(SCHEDOLD.group(0), (
    f"Lịch: ứng dụng báo `enabled` {EN}, `{ST}` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {N['next_run']}, không tự tạo lịch mới."))
assert REST.count("của PR & Influence ở mức 4,") == 1
REST = REST.replace("của PR & Influence ở mức 4,", "của PR & Influence ở mức 5,")
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST
print(c.write())
if not DRY:
    (W / "logs" / "run-tally.folded").write_text(f"{len(tally_lines)}\n", encoding="utf-8")
    facts = {
        "run": RUN, "at": AT, "day": DAY, "item": ITEM, "code": CODE, "prev": PREV, "lock": LOCKFULL,
        "calls": CALLS, "app": APPF["app"], "counters_before": values, "counters_after": NEW_COUNTERS,
        "review": N, "default": D, "collected": COLLECTED, "subtests": SUB, "red": RED, "sqlite": SQ, "lab": LAB, "lab_two": LAB2,
        "mutations": MUTS, "mutations_killed": KILLED, "mutations_killed_first": MFACT["killed_first"], "mutations_killed_again": MFACT["killed_again"],
        "widths": 10, "code_counts": INV, "new_test_funcs": NEW_FUNCS, "exec_collected": EXEC_COLLECTED,
        "fingerprint": FP12, "fingerprint_draft": FP1, "fingerprint_before": FP0, "fingerprint_count": len(KEYS), "append_at": APPEND_AT, "append_first": APPEND1,
        "items": {"total": len(items), "done": DONE, "tally": dict(tally)}, "gap": GAP, "prev_release": PREV_RELEASE,
        "grown": GROWN, "files": sorted(FILES), "insertions": ADDED, "lines_read": LINES_READ, "lines_nonempty": NONEMPTY,
        "hold_minutes": HOLD_MIN, "tally_delta": tally_delta, "lab_tries": LAB_TRIES, "lab_failed": LAB_FAILED, "sqlite_tries": SQ_TRIES, "sqlite_failed": SQ_FAILED,
    }
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts-96.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")
