"""Run 97: AD-60 part five code (the outcomes of a handed-over brief: about one prospect or one draft, with the source of its
figures; declared until the digest of a receipt is recorded; totals computed when read) committed at 26253da (migration
influence/006_outcomes.sql v6, outcome routes and models, SQLite/lab tests, 4/4 mutations killed). Three stale rows of the ledger
itself are corrected with asserted swaps (the date of the next 32-run review in «Lịch» and «Việc kế», the opening of the matrix row
of section 11, the owner list of «Kế tiếp»). Updates ledger, archive and lessons within the review caps (<=700 added to field 10,
<=500 to field 11).
Usage: r97.py <repo> <W> [--dry] [--provisional]"""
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

PREFIX, PREV, CODE, ITEM = "AD-60f", "fdebf98", "26253da", "AD-60"
EVIDENCE = W / "evidence" / "AD-60"
c = Closing(repo, W, DRY, "r97")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
FILES = [
    "app/influence_execution.py", "app/influence_execution_models.py",
    "migrations/apply.py", "migrations/influence/006_outcomes.sql", "migrations/influence_contract.py", "migrations/registry-runtime.lock.json",
    "tests/test_body_identifier_inventory.py", "tests/test_influence.py", "tests/test_influence_execution.py",
]
c.fact(names=["AD-60", "AD-59", "AD-61", "AD-09", "AD-57", "AD-58", "AD-56", "AD-52", "AD-40", "AD-36", "XD-01", "XD-02", "G-7", "G-8", "G-9", "G-10",
              "MKT-14", "WF-15", "AGY-03", "SAA-05", "7f27941", "08940d2", "2d4fb97", "ecc2f15", "PR16-ONBOARDING.md"],
       tools=["r96.py", "r97.py", "r82.py", "r65.py", "r79.py", "r86.py", "r97_widths.py", "r97_mutate.py", "r96_reinstall.py", "r93_lab_versions.py",
              "code_mutate_pg.py", "005_event_tasks.sql", "006_outcomes.sql", "influence_outcomes", "raw_sqlstate", "raw_update", "AMC_TEST_PG=1"],
       status=[200, 201, 404, 409, 422, 42501, 55000, 23514, 23502], steps=[1, 2, 3, 4, 5, 6], widths=[1440, 820, 390],
       caps=[700, 500], parts=5, level=6, small=list(range(10)))
for number in (213, 212, 1232, 758, 474, 43, 1224, 754, 470, 23, 35, 50, 25, 26, 22, 18, 9, 13, 12, 71, 98, 97, 145):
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
assert len(NUMSTAT) == 9 and ADDED == 783, NUMSTAT
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-before.txt" if PROVISIONAL else f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-60e-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 45, GAP
WD = c.log(f"{PREFIX}-widths.log")
assert "BAD widths: 0" in WD and sum(1 for line in WD.split("\n") if line.startswith("ok ")) == 13, WD[-200:]
assert "1 passed" in c.log(f"{PREFIX}-inventory.log")
RED = c.fact(red=summed(verdicts(f"{PREFIX}-red.log")))["red"]
SQ = verdict(f"{PREFIX}-sqlite-4.log")
LAB2 = c.fact(lab_two=verdicts(f"{PREFIX}-lab-2.log")[-1])["lab_two"]
if PROVISIONAL:
    LAB = list(c.fact(provisional_lab=(None, "50", None, None, "0.00"))["provisional_lab"])
else:
    LAB = verdict(f"{PREFIX}-lab-final.log")
lab_logs = [n for n in range(1, 60) if (W / "logs" / f"{PREFIX}-lab-{n}.log").exists()]
LAB_TRIES = c.fact(lab_tries=len(lab_logs))["lab_tries"]
LAB_FAILED = c.fact(lab_failed=sum(1 for n in lab_logs if " failed" in (W / "logs" / f"{PREFIX}-lab-{n}.log").read_text(encoding="utf-8", errors="replace")))["lab_failed"]
sq_logs = [n for n in range(1, 60) if (W / "logs" / f"{PREFIX}-sqlite-{n}.log").exists()]
SQ_TRIES = c.fact(sqlite_tries=len(sq_logs))["sqlite_tries"]
SQ_FAILED = c.fact(sqlite_failed=sum(1 for n in sq_logs if " failed" in (W / "logs" / f"{PREFIX}-sqlite-{n}.log").read_text(encoding="utf-8", errors="replace")))["sqlite_failed"]
assert RED == ("4", "0", "4", "0", "10.12") and (SQ[0], SQ[1], SQ[2]) == (None, "25", "26") and (LAB[0], LAB[1]) == (None, "50"), (RED, SQ, LAB)
assert (LAB_TRIES, LAB_FAILED, SQ_TRIES, SQ_FAILED) == (2, 1, 4, 3), (LAB_TRIES, LAB_FAILED, SQ_TRIES, SQ_FAILED)
MUT = "RESULT: 4 of 4 mutations killed; tree after the mutations: []" if PROVISIONAL else c.log(f"{PREFIX}-mutations.log")
assert "RESULT: 4 of 4 mutations killed" in MUT and "tree after the mutations: []" in MUT, MUT[-400:]
MFACT = c.fact(mutations=4, killed=4, widths=13, excepts=2, except_mutations=3, summary=1)
MUTS, KILLED = MFACT["mutations"], MFACT["killed"]
assert MUTS == MFACT["except_mutations"] + MFACT["summary"] and KILLED == MUTS and MFACT["except_mutations"] > MFACT["excepts"]
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log")
assert "RESULT: APPROVABLE" in c.log(f"{PREFIX}-fp-check-pre.log")
assert "RESULT: APPROVED" in c.log(f"{PREFIX}-fp-append.out")
assert "RESULT: APPROVED" in c.log(f"{PREFIX}-fp-check-2.log")
assert "Migrations and releases are current." in c.log(f"{PREFIX}-lab-migrate.log")
VERSIONS = c.log(f"{PREFIX}-lab-versions.log")
assert "support [1, 2, 3]" in VERSIONS and "influence [1, 2, 3, 4, 5, 6]" in VERSIONS and "quote [1, 2, 3, 4]" in VERSIONS and "webhook [1]" in VERSIONS, VERSIONS
APPEND_AT = c.fact(append_at=datetime.fromtimestamp((W / "logs" / f"{PREFIX}-fp-append.out").stat().st_mtime).strftime("%H:%M"))["append_at"]
assert (W / "logs" / f"{PREFIX}-fp-append.out").stat().st_mtime < (W / "logs" / f"{PREFIX}-lab-migrate.log").stat().st_mtime
LOCKDOC = json.loads((repo / "migrations/registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FP12, FP1 = c.fact(fingerprints=[KEYS[-1][:12], KEYS[-2][:12]], fingerprint_count=len(KEYS))["fingerprints"]
assert len(KEYS) == 213 and KEYS[-2][:12] == "5d17b08a3020" and KEYS[-1] != KEYS[-2], (len(KEYS), KEYS[-3:])
san = c.rows[c._line("| Sàn test |")]
trust_text(san)
HEAD = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây (?:sạch )?`([0-9a-f]{7})` \((.*)$", san)
OLDNUM = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", HEAD.group(4))
assert HEAD and HEAD.group(3) == "ecc2f15", san[:260]
OLD = c.fact(old=[int(OLDNUM.group(n)) for n in (1, 2, 3, 4)])["old"]
if PROVISIONAL:
    D = c.fact(provisional_default={"passed": 758, "skipped": 474, "seconds": "0.00", "exit": 0, "subtests": 43, "line": "758 passed, 474 skipped, 43 subtests passed in 0.00s", "ended": "00:00"})["provisional_default"]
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
assert GROWTH == [4, 4] and D["passed"] + D["skipped"] == 1232 and SUB == 43, (D, OLD)
COLLECTED, PASSED, SKIPPED = D["passed"] + D["skipped"], D["passed"], D["skipped"]
SECS = c.fact(seconds_comma=D["seconds"].replace(".", ","))["seconds_comma"]
WRAP = (W / "tmp" / "r97-ledger-wrap.txt").read_text(encoding="utf-8")
LINES_READ, NONEMPTY = c.fact(lines_read=len(WRAP.splitlines()), lines_nonempty=sum(1 for row in WRAP.splitlines() if row.strip()))["lines_read"], sum(1 for row in WRAP.splitlines() if row.strip())
assert LINES_READ == 488 and NONEMPTY == 411, (LINES_READ, NONEMPTY)

# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [96, 95, 1, 20, 6, 30], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5), sched.group(8)) == ("11", "12", "98", "97"), (sched and sched.groups())
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
RUN = values[0] + 1
# The schedule of the reviews follows the rule written in the «Lịch» row itself: the next review opens N runs after the review run,
# one more for every failed or lock-less run in between. With the counters read above this puts both reviews at one run; the row
# named that run for review 8 and the run before it for the 32-run review (the failed run 71 was not added there).
NEXT_R8 = (values[0] + 1) + (8 - 1 - values[4])
NEXT_R32 = (values[0] + 1) + (32 - 1 - values[5])
assert NEXT_R8 == int(sched.group(5)) == 98 and NEXT_R32 == 98 and int(sched.group(8)) == NEXT_R32 - 1, (NEXT_R8, NEXT_R32, sched.group(8))
knext_row = c.rows[c._line("| Kế tiếp |")]
PART2_RUN = int(re.search(r"Lượt (\d+) \(\d\d:\d\d\): mã phần hai của `?AD-60", knext_row).group(1))
assert PART2_RUN == RUN - 3, PART2_RUN
assert c.rows[c._line("| Việc kế |")].count("Chờ chủ dự án: XD-01, XD-02, AD-49, AD-50, AD-51, AD-52, AD-35 (hai brief, cách đọc câu cổng), một câu hỏi của AD-40, đề xuất G-7, G-8, G-9 và G-10.") == 1
milestone = c.rows[c._line("| Milestone |")]
assert milestone.count("`AD-36` đóng ở mức L2 ở lượt 00:11 ngày 12/12/2026") == 1
m2 = [r for r in c.rows if r.startswith("**M2 · Năng lực AI") and "`AD-36` đóng ở lượt 00:10 ngày 12/12/2026" in r]
assert len(m2) == 1 and m2[0].count("`AD-36` đóng ở lượt 00:10 ngày 12/12/2026") == 1
agy = c.rows[c._line("| AGY-03 ở sandbox")]
assert agy.count("AD-58 mở ở lượt 01:12 ngày 14/12/2026") == 1
assert "cần hạng mục" in c.rows[c._line("| SAA-05 ở sandbox")]
san_row = c.rows[c._line("| Sàn test |")]
assert san_row.count("phiếu AD-57 ở mục 8") >= 1 and san_row.count("phiếu AD-58 ở mục 8") >= 1, (san_row.count("phiếu AD-57 ở mục 8"), san_row.count("phiếu AD-58 ở mục 8"))
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, part2_run=PART2_RUN, review_no=int(sched.group(3)), next_review_no=int(sched.group(4)),
           next_review_run=NEXT_R8, next_r32=NEXT_R32, r32_stale=int(sched.group(8)), failed_run=71, since8=values[4], counters=values)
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
assert LESSON_NO == 145, LESSON_NO

# --- code counts of the committed files (never typed from memory) ----------------------------------------------------------------
_sql = (repo / "migrations/influence/006_outcomes.sql").read_text(encoding="utf-8")
_app = (repo / "app/influence_execution.py").read_text(encoding="utf-8")
_mod = (repo / "app/influence_execution_models.py").read_text(encoding="utf-8")
_tst = (repo / "tests/test_influence_execution.py").read_text(encoding="utf-8")
_line_app = _app[_app.index("COUNTS = ("):]
_line_mod = _mod[_mod.index("OUTCOME_GUARDS = ("):]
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
assert INV == {"tables": 1, "policies": 3, "functions": 3, "triggers": 3, "guards": 9, "routes": 5, "excepts": 2, "test_funcs": 22}, INV
assert INV["excepts"] == MFACT["excepts"] and INV["functions"] == INV["triggers"]
NEW_FUNCS = c.fact(new_test_funcs=INV["test_funcs"] - 18)["new_test_funcs"]
COLLECT = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", "tests/test_influence_execution.py"],
                         cwd=repo, capture_output=True, text=True, encoding="utf-8").stdout
EXEC_COLLECTED = c.fact(exec_collected=len([line for line in COLLECT.split("\n") if "::test_" in line]))["exec_collected"]
assert EXEC_COLLECTED == 43, EXEC_COLLECTED
WIDTHS = c.fact(widths=13)["widths"]
FIELD12 = c.fact(field=12)["field"]
PART2, PART3, PART4 = c.fact(part2=(4, 6, 6), part3=(4, 6, 6), part4=(4, 5, 5))["part2"], (4, 6, 6), (4, 5, 5)
PART5 = (NEW_FUNCS, KILLED, MUTS)
assert NEW_FUNCS == 4 and KILLED == MUTS == 4, (PART5,)

# --- AD-60 sheet update (strictly inside the review caps: <=700 added to field 10, <=500 to field 11) ---------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
OLD_FIELDS = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): c.rows[i] for i in range(start, end) if re.match(r"^\| (\d+)\. ", c.rows[i])}
assert sorted(OLD_FIELDS, key=int) == [str(n) for n in range(1, 16)]
trust_text(*OLD_FIELDS.values())
c.brief(HEADING, "9. Technical constraints",
        f"Lượt {RUN} (`{CODE}`): cài `migrations/influence/006_outcomes.sql` (`amc_acl.influence_versions=[1, 2, 3, 4, 5, 6]`; {INV['tables']} bảng `influence_outcomes`: kết quả gắn đúng một ứng viên hoặc bản thảo của brief, địa chỉ đăng dạng văn bản, ngày đăng, bốn số khai, nguồn và ngày của nguồn, trạng thái `declared` → `reconciled` kèm digest biên lai, giờ và người đối soát; {INV['policies']} chính sách dòng, {INV['functions']} hàm trigger), thêm vào `app/influence_execution_models.py` ({INV['guards']} guard SQLite) và `app/influence_execution.py` ({INV['routes']} route: danh sách, tóm tắt tính lúc đọc, đọc một kết quả, thêm, ghi biên lai; mỗi route ghi một nhánh `except DBAPIError`; không `FOR UPDATE` hàng cha; địa chỉ đăng không được tải).")
c.brief(HEADING, "10. Acceptance criteria",
        f"Tiến độ lượt {AT} ngày {DAY} (`{CODE}`): phần năm đạt trọn trên SQLite và PostgreSQL lab (hai kết quả có nguồn và ngày, bản tóm tắt tính lúc đọc đúng tổng, tách số đã đối soát khỏi số mới khai; thiếu nguồn hoặc ngày trả 422; có digest biên lai thì `reconciled`, đã đối soát thì không đổi; khách chỉ đọc; chéo tenant và chéo khách trả 404 hai lần; SQL thô có đối chứng dương; audit nhân viên một, khách không; {KILLED}/{MUTS} đột biến bị bắt; cổng mức 6). Chưa làm: giao diện phần một đến năm, tài liệu module và đóng L3.")
c.brief(HEADING, "11. Test requirements",
        f"Lượt {RUN}: thêm {NEW_FUNCS} hàm phép thử ({EXEC_COLLECTED} thu thập): SQLite {SQ[1]}/{SQ[2]} bỏ qua (ba tệp, gồm kiểm kê), lab {LAB[1]}/{LAB[1]}; {LAB_FAILED} trong {LAB_TRIES} lần chạy lab đỏ vì phép thử (kỳ vọng 23514 ở nơi chính sách dòng trả 42501 trước); đột biến {KILLED}/{MUTS}; kiểm kê 1 đạt (ghim `prospect_id`, `draft_id` của route mới); {WIDTHS} cột varchar đạt; bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, +{GROWTH[0]}/+{GROWTH[1]}); fingerprint `{FP12}`.")
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-60f-red.log`, `AD-60f-sqlite-4.log`, `AD-60f-lab-2.log`, `AD-60f-lab-final.log`, `AD-60f-mutations.log`, `AD-60f-widths.log`, `AD-60f-inventory.log`, `AD-60f-lab-versions.log`, `AD-60f-fp-append.out`, `AD-60f-default.log`; công cụ `$W/tmp/r97_widths.py`, `r97_mutate.py`, `r97.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: mã phần năm ở `{CODE}` (`influence_versions=[1, 2, 3, 4, 5, 6]`); lượt {N['next_run']} lấy khóa bằng mã `{ITEM}`, mở bằng review 8 lần thứ {N['next_review_no']} và lần rà 32 lần thứ ba (ngày đã sửa ở dòng «Lịch»), rồi trang `#/influence` của cả năm phần, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng `AD-60` ở mức L3 trong lab. Câu hỏi thiết kế còn nợ: chưa có đường sửa một số khai đã ghi nhưng chưa đối soát.")
GROWN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) - len(OLD_FIELDS[re.match(r"^\| (\d+)\. ", c.rows[i]).group(1)])
         for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert GROWN["10"] <= 700 and GROWN["11"] <= 500, GROWN
c.fact(grown=GROWN)

# --- archive: 1 journal row, 1 decision, 2 measurement rows -----------------------------------------------------------------------------
row = (
    f"| {DAY} | Cách phần năm của `AD-60` giữ số đo trung thực: một bảng `influence_outcomes` trên brief đã bàn giao, gắn đúng một ứng viên hoặc một bản thảo của brief đó (ràng buộc và chính sách dòng cùng giữ); mỗi kết quả có địa chỉ đăng dạng văn bản (không tải), ngày đăng, bốn số khai không âm, nguồn và ngày của nguồn (không được trống; ngày nguồn không trước ngày đăng, trả 422 ở route); `declared` cho tới khi nhân viên ghi digest biên lai thì thành `reconciled` (một lần, kèm giờ và người đối soát, không quay lại); tổng hợp tính lúc đọc và tách số đã đối soát khỏi số mới khai, không lưu | Tổng là câu hỏi về «bây giờ» của nhiều bản ghi, nên lưu tổng là lưu kết quả tính sẵn (trái trường {FIELD12} của phiếu) và phải sửa mỗi khi có bản ghi mới; gắn với một chủ thể duy nhất để tổng theo ứng viên hoặc theo bản thảo có nghĩa; số chưa đối soát và số đã đối soát kể hai chuyện khác nhau nên không cộng chung (một con số khai chưa kiểm không được đọc như đã xác nhận) | Lưu bảng tổng và cập nhật bằng trigger (trọng tải ghi, dễ lệch); chỉ nhận kết quả đã có biên lai (bỏ lần đo nhanh chưa có biên nhận); một kết quả gắn với cả ứng viên và bản thảo (khó đọc tổng); cho sửa số khai bất cứ lúc nào kể cả sau đối soát (mất nghĩa «đã đối soát») | Chưa có đường sửa một số khai đã ghi nhưng chưa đối soát: ghi sai thì bản sai vẫn nằm trong tổng «đã khai» cho tới khi có biên lai (nợ thiết kế, ghi ở trường 15); địa chỉ đăng là dữ liệu tổng hợp trong sandbox, route không kiểm tra dạng địa chỉ | Vòng tự động |")
assert row.count(" | ") == 5 and "{" not in row, row[:60]
c.decision(row)
BUSY = f"Gộp {tally_delta} lượt BUSY (tổng {NEW_COUNTERS[3]}). " if tally_delta else ""
c.journal(
    f"| 2026-12-14, {LOCK} đến {AT} | {ITEM} | Mã phần năm của AD-60 (đo lường: `influence_outcomes`, `{CODE}`, {ADDED} dòng thêm trong {len(NUMSTAT)} tệp). "
    f"Phép thử cháy trước `tests/test_influence_execution.py` ({RED[0]} lỗi, {RED[2]} bỏ qua trên mã cũ). Triển khai `migrations/influence/006_outcomes.sql` ({INV['tables']} bảng, {INV['policies']} chính sách dòng, {INV['functions']} hàm trigger, nâng `amc_acl.influence_versions` lên `[1, 2, 3, 4, 5, 6]`), `migrations/apply.py`, `migrations/influence_contract.py`, thêm vào `app/influence_execution_models.py` ({INV['guards']} guard SQLite) và `app/influence_execution.py` ({INV['routes']} route, {INV['excepts']} nhánh `except`), cổng mức 6 của hai tệp phép thử. "
    f"{LAB_FAILED} trong {LAB_TRIES} lần chạy lab đỏ vì phép thử, không vì sản phẩm (kỳ vọng 23514 cho kết quả không có chủ thể, trong khi chính sách dòng chèn trả 42501 trước ràng buộc CHECK); {SQ_FAILED} trong {SQ_TRIES} lần chạy SQLite đỏ trước khi xanh: trong đó mã còn thiếu route đọc một kết quả (phép thử hành trình bắt, thêm route); những lỗi còn lại ở phía phép thử (đếm sự kiện audit trước khi tạo ứng viên; một dấu ngoặc đặt sai chỗ trong phép thử SQL thô; hai kết quả cùng ngày đăng làm thứ tự danh sách không xác định). Kiểm {WIDTHS} cột varchar (`r97_widths.py`: 0 hẹp), kiểm kê 1 đạt (ghim `prospect_id`, `draft_id` của route mới), SQLite {SQ[1]} đạt / {SQ[2]} bỏ qua (ba tệp, gồm phép thử kiểm kê), fingerprint `{FP12}` ({len(KEYS)} khóa) trước `auto_lab.py migrate` (đạt ở lần đầu), PostgreSQL lab {LAB[1]} đạt, {KILLED}/{MUTS} đột biến bị bắt (`r97_mutate.py`: {MFACT['except_mutations']} đột biến trên {MFACT['excepts']} nhánh `except` phần năm và một đột biến của phép tách tổng đã đối soát khỏi mới khai), ruff đạt. "
    f"Bộ mặc định trên cây sạch `{CODE}`: {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, {SECS} s, xong lúc {D['ended']}), sàn tăng {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua. {BUSY}Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt ({GAP} phút sau lượt trước). Sổ do một tác tử chỉ đọc đọc thay phiên chính, trọn {LINES_READ} dòng bọc ({NONEMPTY} dòng không trống). Ba chỗ lỗi thời của chính sổ sửa bằng phép thay có đối chiếu: ngày lần rà 32 kế ở dòng «Lịch» và «Việc kế» ({N['r32_stale']} thành {N['next_r32']}: lượt {N['failed_run']} thất bại dời thêm một lượt, theo quy tắc của dòng «Lịch»), câu mở của dòng ma trận ở mục 11 (còn thiếu một dòng, không phải hai; dòng 5 đã có phép thử), danh sách chờ chủ dự án ở dòng «Kế tiếp». | `{CODE}` (mã phần năm, migration v6, phép thử, khóa runtime) và commit sổ của lượt này | `test_influence_execution.py` + `test_influence.py` SQLite {SQ[1]}/{SQ[2]} bỏ qua, lab {LAB[1]}/{LAB[1]}; {KILLED}/{MUTS} đột biến; bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua); `$W/logs/AD-60f-*` | Lượt {N['next_run']}: hai lần review ở đầu lượt, rồi trang `#/influence`, tài liệu và đóng ở mức L3 trong lab |")
c.measure(
    f"| `tests/test_influence_execution.py` + `tests/test_influence.py` trên SQLite và PostgreSQL lab (`AMC_TEST_PG=1`), cây `{CODE}`, lượt {AT} ngày {DAY}; kiểm kê, bề rộng và đột biến | PostgreSQL lab: {LAB[1]} đạt, 0 bỏ qua, 0 lỗi ({LAB[4]} s; trước đó lần hai trên cùng mã: {LAB2[1]} đạt, {LAB2[4]} s; lần thứ nhất đỏ vì phép thử). Lần cháy trước mã: {RED[0]} lỗi, {RED[2]} bỏ qua ({RED[4]} s). Kiểm kê mã định danh: 1 đạt (route ghi mới của phần năm có hai trường chủ thể `prospect_id`, `draft_id` trong thân, đã ghim). Bề rộng {WIDTHS} cột varchar: 0 cột quá hẹp (`r97_widths.py`). Đột biến `$W/tmp/r97_mutate.py`: {MUTS} đột biến, {KILLED} bị bắt ({MFACT['except_mutations']} đột biến trên {MFACT['excepts']} nhánh `except` của phần năm: route ghi kết quả hai lần, route ghi biên lai một lần; một đột biến của phép tách tổng đã đối soát khỏi tổng mới khai, bắt bởi phép thử hành trình), cây hoàn nguyên sạch |")
c.measure(
    f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`, lượt {AT} ngày {DAY} | {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUB} subtest đạt ({SECS} s; chạy với `-q`). Sàn tăng {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua: `tests/test_influence_execution.py` có {INV['test_funcs']} hàm, {EXEC_COLLECTED} thu thập ({NEW_FUNCS} hàm mới dùng fixture `api` cho {NEW_FUNCS} đạt và {NEW_FUNCS} bỏ qua). Ruff đạt. Fingerprint runtime mới `{FP12}` ({len(KEYS)} fingerprint trong tệp khóa) ghi ở lượt {APPEND_AT} sau mã phần năm của AD-60, trước `{FP1}` của lượt {values[0]}; ghi trước `migrate` của lab (`amc_acl.influence_versions=[1, 2, 3, 4, 5, 6]`), migrate đạt ở lần đầu |")
c.lesson(f"Trên PostgreSQL lab, với INSERT chính sách dòng (WITH CHECK) được kiểm trước các ràng buộc CHECK của bảng: một luật được giữ ở cả hai lớp trả 42501, không phải 23514; mã 23514 chỉ tới khi chính sách đi qua. Lượt {RUN} đỏ một lần vì kỳ vọng 23514 cho một kết quả không có chủ thể. Khi phép thử SQL thô muốn chứng minh một luật có ở tầng bảng, hãy đọc định nghĩa ràng buộc và so với tệp migration, và kỳ vọng mã của lớp được kiểm đầu tiên. Lượt {RUN}.")

# --- ledger: section 7, 11, 12, counters, schedule, lab, previous run, item in progress, next work, floors, fingerprint, checkpoint ---------
c.swap(f"| {ITEM} |",
       "còn giao diện phần một đến bốn, phần năm, tài liệu và đóng L3 | IN_PROGRESS",
       f"lượt {RUN}: mã phần năm (đo lường `influence_outcomes`, `declared` → `reconciled` với digest biên lai, tổng hợp tính lúc đọc, migration v6, {NEW_FUNCS} hàm phép thử, {KILLED}/{MUTS} đột biến, `{CODE}`); còn giao diện phần một đến năm, tài liệu và đóng L3 | IN_PROGRESS")
MK = "| MKT-14 ở sandbox (AD-09, lượt 12:04): "
MKOLD = re.search(r"mã phần bốn, việc của sự kiện với hạn mang múi giờ và «quá hạn» tính lúc đọc, ở `ecc2f15` từ lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}); quyết định của khách gắn với digest của nội dung", c.rows[c._line(MK)])
assert MKOLD, c.rows[c._line(MK)][-400:]
c.swap(MK, MKOLD.group(0),
       f"mã phần bốn, việc của sự kiện với hạn mang múi giờ và «quá hạn» tính lúc đọc, ở `ecc2f15` từ lượt {MKOLD.group(1)} ngày {MKOLD.group(2)}; mã phần năm, đo lường với nguồn và ngày, đối soát bằng digest biên lai, tổng hợp tính lúc đọc, ở `{CODE}` từ lượt {AT} ngày {DAY}; quyết định của khách gắn với digest của nội dung")
c.counters(*NEW_COUNTERS, review_note)
CHECKED = re.search(r"\(lần kiểm gần nhất (\d\d/\d\d/\d{4}) lúc (\d\d:\d\d)\)", lich)
OPENED_AT = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) \(lượt này mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt (\d+) nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ (hai|ba|bốn|năm|sáu|bảy|tám) liên tiếp báo hoạt động trở lại\.", lich)
COUNTS = re.search(r"[.;] ([A-Za-zÀ-Ỹà-ỹ ]+?) lượt định kỳ có khóa tính đến lượt này; trong đó ([A-Za-zÀ-Ỹà-ỹ ]+?) lượt có tiến triển", lich)
ORDINAL = {"hai": "ba", "ba": "bốn", "bốn": "năm", "năm": "sáu", "sáu": "bảy", "bảy": "tám", "tám": "chín"}
assert CHECKED and OPENED_AT and COUNTS and (OPENED_AT.group(2), OPENED_AT.group(5)) == (str(values[0]), str(values[0] - 1)), (CHECKED and CHECKED.groups(), OPENED_AT and OPENED_AT.groups())
assert (COUNTS.group(1).lower(), COUNTS.group(2)) == (words(values[0]), words(values[1])), (COUNTS.groups(), words(values[0]), words(values[1]))
for old, new in (
    (CHECKED.group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
    (OPENED_AT.group(0), OPENED_AT.group(0).replace(f"ở đầu lượt {values[0]} (", f"ở đầu lượt {RUN} (").replace(
        f"lượt này mở lúc {OPENED_AT.group(3)}, {OPENED_AT.group(4)} phút sau khi lượt {OPENED_AT.group(5)} nhả khóa lúc {OPENED_AT.group(6)}",
        f"lượt này mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}").replace(f"lượt thứ {OPENED_AT.group(7)} liên tiếp", f"lượt thứ {ORDINAL[OPENED_AT.group(7)]} liên tiếp")),
    (f"{COUNTS.group(1)} lượt định kỳ có khóa tính đến lượt này; trong đó {COUNTS.group(2)} lượt có tiến triển",
     f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển"),
    # The date of the next 32-run review: the row itself says every failed run moves it by one run; the failed run 71 was not added.
    (f"lần kế ở đầu lượt {N['r32_stale']}", f"lần kế ở đầu lượt {N['next_r32']} (lượt {N['failed_run']} thất bại dời thêm một lượt; sửa ở lượt {RUN})"),
):
    c.swap("| Lịch |", old, new)
LBOLD = "Đo ở lượt 17:17 ngày 14/12/2026: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; ba dòng migration của thương mại, thanh toán và bộ nhận webhook ở mức 1, dòng PR & Influence ở mức 5, dòng support desk ở mức 3, dòng báo giá và hợp đồng ở mức 4, đọc bằng lệnh từ các bảng phiên bản của lab, `$W/logs/AD-60e-lab-versions-2.log`)"
assert c.rows[c._line("| Lab |")].count(LBOLD) == 1
c.swap("| Lab |", LBOLD,
       f"Đo ở lượt {AT} ngày {DAY}: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; ba dòng migration của thương mại, thanh toán và bộ nhận webhook ở mức 1, dòng PR & Influence ở mức 6, dòng support desk ở mức 3, dòng báo giá và hợp đồng ở mức 4, đọc bằng lệnh từ các bảng phiên bản của lab, `$W/logs/AD-60f-lab-versions.log`)")
LTAIL = "Lượt 96 (AD-60): `auto_lab.py migrate` đạt hai lần ("
assert c.rows[c._line("| Lab |")].count(LTAIL) == 1
c.swap("| Lab |", LTAIL,
       f"Lượt {RUN} (AD-60): `auto_lab.py migrate` đạt ở lần đầu (`$W/logs/AD-60f-lab-migrate.log`, `amc_acl.influence_versions=[1, 2, 3, 4, 5, 6]`); fingerprint được ghi trước migrate. Về lượt 96 (AD-60): `auto_lab.py migrate` đạt hai lần (")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-14, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Mã phần năm (`{CODE}`): đo lường trên brief đã bàn giao (`influence_outcomes`: kết quả gắn đúng một ứng viên hoặc bản thảo, địa chỉ đăng dạng văn bản, ngày đăng, bốn số khai, nguồn và ngày của nguồn; `declared` → `reconciled` với digest biên lai; tổng hợp tính lúc đọc, tách số đã đối soát khỏi số mới khai), `006_outcomes.sql` mức 6, thêm vào `app/influence_execution.py` và `app/influence_execution_models.py`. "
    f"{WIDTHS} cột varchar khớp, kiểm kê 1 đạt (ghim `prospect_id`, `draft_id`), `test_influence_execution.py` + `test_influence.py`: SQLite {SQ[1]} đạt / {SQ[2]} bỏ qua, PostgreSQL lab {LAB[1]} đạt; {KILLED}/{MUTS} đột biến bị bắt (`r97_mutate.py`). Bộ mặc định trên cây sạch `{CODE}`: {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi ({SECS} s), sàn tăng {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua. Ruff đạt; fingerprint `{FP12}` ghi trước migrate. {BUSY}Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | `{ITEM}` đang làm (IN_PROGRESS; phiếu 15 trường ở mục 8 lập trước khi viết mã ở lượt 11:12 ngày 14/12/2026): năm phần theo các bước của WF-15 — nghiên cứu và danh sách chọn; bản thảo với kiểm «giữ đúng phạm vi»; hồ sơ quyền, hợp đồng, giá và thù lao; hậu cần sự kiện; đo lường. Lượt bàn giao của brief mở pha thực thi. "
    f"Mã phần một (nghiên cứu và danh sách chọn, migration v2) ở `7f27941` từ lượt 13:42 ngày 14/12/2026; mã phần hai (bản thảo, kiểm bằng quy tắc, dấu «đã kiểm», migration v3, {PART2[0]} hàm phép thử, {PART2[1]}/{PART2[2]} đột biến; phép thử chèn đối thủ assert câu chữ từ lượt 95) ở `08940d2` từ lượt 15:16 ngày 14/12/2026; mã phần ba (hồ sơ thỏa thuận, lần duyệt của khách, hợp đồng, migration v4, {PART3[0]} hàm phép thử, {PART3[1]}/{PART3[2]} đột biến) ở `2d4fb97` từ lượt 16:14 ngày 14/12/2026; mã phần bốn (hậu cần sự kiện, migration v5, {PART4[0]} hàm phép thử, {PART4[1]}/{PART4[2]} đột biến) ở `ecc2f15` từ lượt 17:17 ngày 14/12/2026; mã phần năm (đo lường, migration v6, {PART5[0]} hàm phép thử, {PART5[1]}/{PART5[2]} đột biến) ở `{CODE}` từ lượt {AT} ngày {DAY}; còn giao diện phần một đến năm, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab. Quyết định thiết kế ở lưu trữ phần B. "
    f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}`, mở bằng review 8 lần thứ {N['next_review_no']} và lần rà 32 lần thứ ba (dòng «Lịch»), rồi trang `#/influence`, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
R32OLD = f"lần rà 32 kế tiếp ở đầu lượt {N['r32_stale']}."
assert vk.count(R32OLD) == 1, vk.count(R32OLD)
c.swap(VK, R32OLD, f"lần rà 32 kế tiếp ở đầu lượt {N['next_r32']} (lượt {N['failed_run']} thất bại dời thêm một lượt, theo quy tắc của dòng «Lịch»; sửa ở lượt {RUN}).")
TAILOLD = "Việc kế: viết mã phần năm của `AD-60` (đo lường kết quả: `influence_outcomes`, phép thử cháy trước, migration v6, API), rồi trang `#/influence`, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab (mã phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`, phần bốn ở `ecc2f15`)"
assert vk.count(TAILOLD) == 1, vk.count(TAILOLD)
c.swap(VK, TAILOLD,
       f"Việc kế: hai lần review ở đầu lượt {N['next_run']} (review 8 lần thứ {N['next_review_no']} và lần rà 32 lần thứ ba), rồi trang `#/influence` của cả năm phần, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng `AD-60` ở mức L3 trong lab (mã phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`, phần bốn ở `ecc2f15`, phần năm ở `{CODE}`)")
MATRIX = "| Hai dòng của ma trận còn phần chưa có phép thử"
MATRIXOLD = "Hai dòng của ma trận còn phần chưa có phép thử, đóng bằng lý do khi đóng AD-05 (lượt 01:00 ngày 13/12/2026; `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`): dòng 5 chờ bộ nhận webhook đầu tiên (AD-56) và trường hợp tenant tạm ngưng của dòng 6 chờ AD-52; bảy dòng còn lại có phép thử."
assert c.rows[c._line(MATRIX)].count(MATRIXOLD) == 1
trust_text(c.rows[c._line(MATRIX)])
c.swap(MATRIX, MATRIXOLD,
       "Một dòng của ma trận còn phần chưa có phép thử, đóng bằng lý do khi đóng AD-05 (lượt 01:00 ngày 13/12/2026; `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`): trường hợp tenant tạm ngưng của dòng 6 chờ AD-52; khi đóng AD-05 còn hai dòng thiếu, dòng 5 cho bộ nhận webhook đầu tiên (AD-56) đã có phép thử sau đó; bảy dòng còn lại có phép thử.")
knext = c.rows[c._line("| Kế tiếp |")]
OWNEROLD = "Chờ chủ dự án: XD-02, AD-49, AD-50, AD-51, AD-52 và AD-35 (hai brief, cách đọc câu cổng)."
assert knext.count(OWNEROLD) == 1, knext.count(OWNEROLD)
c.swap("| Kế tiếp |", OWNEROLD,
       "Chờ chủ dự án: XD-01, XD-02, AD-49, AD-50, AD-51, AD-52 và AD-35 (hai brief, cách đọc câu cổng), một câu hỏi của AD-40, đề xuất G-7, G-8, G-9 và G-10 (cùng danh sách với câu «Chờ chủ dự án» của mục 0; bổ sung ở lượt 97).")
NEXTOLD = re.search(r"Lượt 96 \(17:17\): mã phần bốn của AD-60 \(việc của sự kiện, hạn mang múi giờ, «quá hạn» tính lúc đọc, migration v5, 4 hàm phép thử, 5/5 đột biến, `ecc2f15`\)", knext)
assert NEXTOLD and knext.rstrip().endswith(NEXTOLD.group(0) + " |"), knext[-240:]
c.tail("| Kế tiếp |", NEXTOLD.group(0), NEXTOLD.group(0) + f"; Lượt {RUN} ({AT}): mã phần năm của AD-60 (đo lường với nguồn và ngày, đối soát bằng digest biên lai, tổng hợp tính lúc đọc, migration v6, {NEW_FUNCS} hàm phép thử, {KILLED}/{MUTS} đột biến, `{CODE}`)")
c.replace("| Sàn test |", (
    f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DAY} trên cây sạch `{CODE}` (mã phần năm của AD-60: `tests/test_influence_execution.py` {INV['test_funcs']} hàm, {EXEC_COLLECTED} thu thập; sổ điều hành của lượt chưa commit khi đo, không ảnh hưởng bộ thử): {COLLECTED} phép thử thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUB} subtest đạt ({SECS} s). So với sàn trước đó ({OLD[1]} đạt, {OLD[2]} bỏ qua): thêm {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua, đều do tệp phép thử mới ({NEW_FUNCS} hàm mới dùng fixture `api` cho {NEW_FUNCS} đạt và {NEW_FUNCS} bỏ qua); không phép thử nào khác đổi trạng thái. Lý do ghi ở trường 11 của phiếu AD-60 ở mục 8. "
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
assert OLD_FP and FP1 == OLD_FP.group(1), (OLD_FP and OLD_FP.groups(), FP1)
c.swap("| Fingerprint runtime |", f"fingerprint mới nhất `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}",
       f"fingerprint mới nhất `{FP12}` ghi ở lượt {APPEND_AT} ngày {DAY} sau khi thêm mã phần năm của AD-60 (`app/influence_execution.py`, `app/influence_execution_models.py`, `migrations/influence/006_outcomes.sql`, `migrations/apply.py`, `migrations/influence_contract.py`), {len(KEYS)} fingerprint trong tệp khóa; trước đó fingerprint `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}")
c.swap("| Fingerprint runtime |", "212 fingerprint trong tệp khóa; trước đó fingerprint `7a8addd19178`", "212 fingerprint trong tệp khóa lúc đó; trước đó fingerprint `7a8addd19178`")
k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
MIDDLE = "".join((
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` (đang IN_PROGRESS; mã phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`, phần bốn ở `ecc2f15`, phần năm ở `{CODE}`, `influence_versions=[1, 2, 3, 4, 5, 6]`) và MỞ BẰNG HAI LẦN REVIEW theo dòng «Lịch»: review 8 lần thứ {N['next_review_no']} (mẫu `$W/tmp/r82.py`: review viết theo số của script, kiểm lại lưu trữ, sửa dòng lỗi thời của mục 0, kèm việc của hạng mục) và lần rà 32 lần thứ ba (rà toàn bộ lộ trình theo mục 9, cập nhật mục 9 nếu cần; mẫu `$W/tmp/r65.py`); đặt lại đúng bộ đếm sau mỗi lần review, chỉ sau lần review ấy. Thứ tự: ",
    "(1) TRƯỚC khi làm: đọc mục 9, dòng «Lịch» và `AGENTS.md`; trong lần rà 32 hỏi: việc gì đã tạo giá trị cho người dùng, chức năng quan trọng nào đang bị bỏ (giao diện của năm phần chưa có), có đang làm quá phức tạp không. ",
    "(2) sau review: mở phiếu và quyết định thứ sáu của hạng mục (lưu trữ phần B) cho hành trình nghiệm thu đóng của từng phần; trang `#/influence` của cả năm phần (hành trình Chromium ở 1440 px, 820 px và 390 px, sáng và tối, bằng bàn phím; import fixture `client` của `tests/browser_c3_content_gate.py`; đợi hết animation ở chế độ giảm chuyển động); ",
    "(3) tài liệu `docs/INFLUENCE-OPERATIONS.md` theo `docs/PR16-ONBOARDING.md`, cập nhật dòng MKT-14, đóng `AD-60` ở mức L3 trong lab (mẫu lượt đóng: `$W/tmp/r79.py`, `r86.py`); câu hỏi thiết kế còn nợ: chưa có đường sửa một số khai đã ghi nhưng chưa đối soát (ghi ở trường 15) — quyết trước khi vẽ giao diện phần năm, sửa phiếu trước mã nếu thêm route. ",
    f"(4) quy tắc giữ nguyên: luật nói về vai trò của người KHÁC đọc bằng hàm `SECURITY DEFINER` của chủ migration ở cả chính sách, trigger và route; với INSERT chính sách dòng trả 42501 trước ràng buộc CHECK (bài học {LESSON_NO} của lượt {RUN}); phép thử SQL thô mỗi câu một lần đọc mã trạng thái (`raw_sqlstate`), một `UPDATE` sai vai đọc số dòng (`raw_update`); mỗi route ghi một nhánh `except DBAPIError`; đột biến trên lab trước bộ mặc định, một đột biến sống sót thì tìm phép thử thật sự assert luật đó; nếu lab bắt lỗi ở migration đã cài thì gỡ các đối tượng nháp của đúng phiên bản (`$W/tmp/r96_reinstall.py` là mẫu), ghi fingerprint lần hai rồi migrate lần hai; ruff, commit tệp hạng mục rồi chạy bộ mặc định trên cây sạch ở tiến trình nền nhưng chờ bằng vòng lặp foreground (không kết thúc phiên khi còn giữ khóa). ",
    f"Giữ quy định review lần thứ {N['next_review_no']}: tối đa 700 ký tự ở trường 10 và 500 ký tự ở trường 11 mỗi lượt; đối chiếu trường 10 và trường 11 với tệp phép thử bằng lệnh trước khi viết «Chưa làm»; chỉ ghi «có lỗi» sau khi phép thử đỏ trên mã cũ. ",
    f"Câu hỏi mang theo từ phần hai (xem lại khi làm giao diện): ngày giờ, địa chỉ và số điện thoại trong thư cũng bị coi là số liệu của phép kiểm phạm vi (quyết định của lượt {N['part2_run']} ở lưu trữ phần B). Việc còn ghi ở mục 11: route gán người phụ trách của module hỗ trợ tra vai trò trong phiên của người viết (ghi ở lượt 96; chưa tái hiện trên lab). Dòng lỗi thời còn lại của sổ (bản đọc trọn lượt {RUN} của một tác tử chỉ đọc, kiểm lại bằng lệnh ở lượt này): dòng «Milestone» ở mục 0 ghi `AD-36` đóng lúc 00:11 ngày 12/12/2026 trong khi dòng M2 ở mục 9 ghi 00:10; dòng AGY-03 ở mục 11 còn dừng ở «AD-58 mở ở lượt 01:12 ngày 14/12/2026», chưa nhắc AD-58 đã đóng; dòng SAA-05 ở mục 11 còn nói phần ngoài tín hiệu nghiệm thu «cần hạng mục» trong khi AD-59 đã có ở mục 7; các câu đo cũ ở dòng «Sàn test» còn ghi «phiếu AD-57 ở mục 8» và «phiếu AD-58 ở mục 8» trong khi hai phiếu đã sang lưu trữ phần E — sửa dần ở các lượt review bằng phép thay có đối chiếu. ",
    f"Sau `AD-60`: AD-59 (review 8 lần thứ {N['next_review_no']}; đề xuất G-10 chờ chủ dự án); `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. Lần review 8 kế (lần thứ {N['next_review_no']}) ở đầu lượt {N['next_review_run']}, lần rà 32 kế ở đầu lượt {N['next_r32']}. ",
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). ",
    f"Bắt đầu bằng: mục 9 của sổ, dòng «Lịch`, `$W/tmp/r82.py`, `r65.py`, `r97.py` (mẫu lượt viết mã của một hạng mục đã mở), trang `#/quotes` và `#/contracts` của `app/static` (mẫu trang của hạng mục đã mở). Việc dang: không có mã dở; cây sạch sau commit ghi sổ. ",
))
MIDDLE = MIDDLE.replace("dòng «Lịch`,", "dòng «Lịch»,")
REST = CP[a1:]
SCHEDOLD = re.search(r"Lịch: ứng dụng báo `enabled` \d, `\w+` ở đầu lượt (\d+) và lượt (\d+) \(sau chuỗi 15 lượt 74\.\.88 báo tạm dừng\); tiếp tục kiểm bằng `automation_check\.py` ở đầu lượt (\d+), không tự tạo lịch mới\.", REST)
assert SCHEDOLD and [SCHEDOLD.group(n) for n in (1, 2, 3)] == [str(values[0] - 1), str(values[0]), str(RUN)], (SCHEDOLD and SCHEDOLD.groups())
REST = REST.replace(SCHEDOLD.group(0), (
    f"Lịch: ứng dụng báo `enabled` {EN}, `{ST}` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {N['next_run']}, không tự tạo lịch mới."))
assert REST.count("của PR & Influence ở mức 5,") == 1
REST = REST.replace("của PR & Influence ở mức 5,", "của PR & Influence ở mức 6,")
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST
print(c.write())
if not DRY:
    (W / "logs" / "run-tally.folded").write_text(f"{len(tally_lines)}\n", encoding="utf-8")
    facts = {
        "run": RUN, "at": AT, "day": DAY, "item": ITEM, "code": CODE, "prev": PREV, "lock": LOCKFULL,
        "calls": CALLS, "app": APPF["app"], "counters_before": values, "counters_after": NEW_COUNTERS,
        "review": N, "default": D, "collected": COLLECTED, "subtests": SUB, "red": RED, "sqlite": SQ, "lab": LAB, "lab_two": LAB2,
        "mutations": MUTS, "mutations_killed": KILLED, "mutations_except": MFACT["except_mutations"], "mutations_summary": MFACT["summary"],
        "widths": 13, "code_counts": INV, "new_test_funcs": NEW_FUNCS, "exec_collected": EXEC_COLLECTED,
        "fingerprint": FP12, "fingerprint_before": FP1, "fingerprint_count": len(KEYS), "append_at": APPEND_AT,
        "items": {"total": len(items), "done": DONE, "tally": dict(tally)}, "gap": GAP, "prev_release": PREV_RELEASE,
        "grown": GROWN, "files": sorted(FILES), "insertions": ADDED, "lines_read": LINES_READ, "lines_nonempty": NONEMPTY,
        "hold_minutes": HOLD_MIN, "tally_delta": tally_delta, "lab_tries": LAB_TRIES, "lab_failed": LAB_FAILED, "sqlite_tries": SQ_TRIES, "sqlite_failed": SQ_FAILED,
    }
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts-97.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")
