"""Run 95: AD-60 part three code (the agreement file of a prospect: lines with numbered revisions, one approval of the client
contact per revision, the contract drafted -> sent_outside -> signed) committed at 2d4fb97 (migration influence/004_agreements.sql
v4, agreement routes and models, SQLite/lab tests, 6/6 mutations killed incl. the two owed branches of part two). Updates ledger,
archive and lessons within the review caps (<=700 added to field 10, <=500 to field 11).
Usage: r95.py <repo> <W> [--dry] [--provisional]"""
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

PREFIX, PREV, CODE, ITEM = "AD-60d", "f563d75", "2d4fb97", "AD-60"
EVIDENCE = W / "evidence" / "AD-60"
c = Closing(repo, W, DRY, "r95")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
FILES = [
    "app/influence_execution.py", "app/influence_execution_models.py",
    "migrations/apply.py", "migrations/influence/004_agreements.sql", "migrations/influence_contract.py", "migrations/registry-runtime.lock.json",
    "tests/test_body_identifier_inventory.py", "tests/test_influence.py", "tests/test_influence_execution.py",
]
c.fact(names=["AD-60", "AD-59", "AD-61", "AD-09", "AD-57", "AD-58", "MKT-14", "WF-15", "AD-35", "AD-49", "G-10"],
       tools=["r94.py", "r95.py", "r94_widths.py", "r95_widths.py", "r94_mutate.py", "r95_mutate.py", "r93_lab_versions.py", "code_mutate_pg.py", "003_drafts.sql",
              "004_agreements.sql", "raw_update", "raw_sequence", "rowcount"],
       status=[200, 201, 404, 409, 422, 42501, 55000, 23505, 23514], steps=[1, 2, 3, 4, 5], widths=[1440, 820, 390],
       caps=[700, 500], parts=5, level=4, small=list(range(10)), part2=(4, 6))
for number in (210, 209, 1208, 746, 462, 43, 1216, 750, 466, 23, 34, 27, 14, 6, 10, 9, 4, 2, 25, 7, 19, 98, 97):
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
    return tuple(str(value) for value in totals) + (f"{sum(float(row[4]) for row in found):.2f}",)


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
assert len(NUMSTAT) == 9 and ADDED == 1188, NUMSTAT
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-before.txt" if PROVISIONAL else f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-60c-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 45, GAP
WD = c.log(f"{PREFIX}-widths.log")
assert "BAD widths: 0" in WD and sum(1 for line in WD.split("\n") if line.startswith("ok ")) == 23, WD[-200:]
assert "1 passed" in c.log(f"{PREFIX}-inventory.log")
RED = c.fact(red=summed(verdicts(f"{PREFIX}-red.log")))["red"]
SQ = verdict(f"{PREFIX}-sqlite-4.log")
if PROVISIONAL:
    LAB = list(c.fact(provisional_lab=(None, "34", None, None, "0.00"))["provisional_lab"])
else:
    LAB = verdict(f"{PREFIX}-lab-final.log")
lab_logs = [n for n in range(1, 60) if (W / "logs" / f"{PREFIX}-lab-{n}.log").exists()]
LAB_TRIES = c.fact(lab_tries=len(lab_logs))["lab_tries"]
LAB_FAILED = c.fact(lab_failed=sum(1 for n in lab_logs if " failed" in (W / "logs" / f"{PREFIX}-lab-{n}.log").read_text(encoding="utf-8", errors="replace")))["lab_failed"]
sq_logs = [n for n in range(1, 60) if (W / "logs" / f"{PREFIX}-sqlite-{n}.log").exists()]
SQ_TRIES = c.fact(sqlite_tries=len(sq_logs))["sqlite_tries"]
SQ_FAILED = c.fact(sqlite_failed=sum(1 for n in sq_logs if " failed" in (W / "logs" / f"{PREFIX}-sqlite-{n}.log").read_text(encoding="utf-8", errors="replace")))["sqlite_failed"]
assert RED == ("4", "0", "4", "0", "10.99") and (SQ[0], SQ[1], SQ[2]) == (None, "16", "18") and (LAB[0], LAB[1]) == (None, "34"), (RED, SQ, LAB)
assert (LAB_TRIES, LAB_FAILED, SQ_TRIES, SQ_FAILED) == (2, 1, 4, 2), (LAB_TRIES, LAB_FAILED, SQ_TRIES, SQ_FAILED)
MUT = "RESULT: 6 of 6 mutations killed; tree after the mutations: []" if PROVISIONAL else c.log(f"{PREFIX}-mutate.log")
assert "RESULT: 6 of 6 mutations killed" in MUT and "tree after the mutations: []" in MUT, MUT[-400:]
MFACT = c.fact(mutations=6, killed=6, widths=23, scenarios=6, part3_excepts=4, part2_excepts=2)
MUTS, KILLED, HELD = MFACT["mutations"], MFACT["killed"], MFACT["mutations"] - MFACT["killed"]
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log")
assert "RESULT: APPROVED" in c.log(f"{PREFIX}-fp-append.out")
assert "RESULT: APPROVABLE" in c.log(f"{PREFIX}-fp-check-pre.out")
assert "RESULT: APPROVED" in c.log(f"{PREFIX}-fp-check-2.out")
assert "Migrations and releases are current." in c.log(f"{PREFIX}-lab-migrate.log")
VERSIONS = c.log(f"{PREFIX}-lab-versions.log")
assert "support [1, 2, 3]" in VERSIONS and "influence [1, 2, 3, 4]" in VERSIONS and "quote [1, 2, 3, 4]" in VERSIONS and "commercial [1]" in VERSIONS and "billing [1]" in VERSIONS and "webhook [1]" in VERSIONS, VERSIONS
APPEND_AT = c.fact(append_at=datetime.fromtimestamp((W / "logs" / f"{PREFIX}-fp-append.out").stat().st_mtime).strftime("%H:%M"))["append_at"]
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FP12, FP1 = c.fact(fingerprints=[KEYS[-1][:12], KEYS[-2][:12], KEYS[-3][:12]], fingerprint_count=len(KEYS))["fingerprints"][:2]
assert len(KEYS) == 210 and KEYS[-2][:12] == "549535bc7415" and KEYS[-1] != KEYS[-2], (len(KEYS), KEYS[-3:])
san = c.rows[c._line("| Sàn test |")]
trust_text(san)
HEAD = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây (?:sạch )?`([0-9a-f]{7})` \((.*)$", san)
OLDNUM = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", HEAD.group(4))
assert HEAD and HEAD.group(3) == "08940d2", san[:260]
OLD = c.fact(old=[int(OLDNUM.group(n)) for n in (1, 2, 3, 4)])["old"]
if PROVISIONAL:
    D = c.fact(provisional_default={"passed": 750, "skipped": 466, "seconds": "0.00", "exit": 0, "subtests": 43, "line": "750 passed, 466 skipped, 43 subtests passed in 0.00s", "ended": "00:00"})["provisional_default"]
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
assert GROWTH == [4, 4] and D["passed"] + D["skipped"] == 1216 and SUB == 43, (D, OLD)
COLLECTED, PASSED, SKIPPED = D["passed"] + D["skipped"], D["passed"], D["skipped"]
SECS = c.fact(seconds_comma=D["seconds"].replace(".", ","))["seconds_comma"]
WRAP = (W / "tmp" / "r95-ledger-wrap.txt").read_text(encoding="utf-8")
LINES_READ, NONEMPTY = c.fact(lines_read=len(WRAP.splitlines()), lines_nonempty=sum(1 for row in WRAP.splitlines() if row.strip()))["lines_read"], sum(1 for row in WRAP.splitlines() if row.strip())
assert LINES_READ == 482 and NONEMPTY == 405, (LINES_READ, NONEMPTY)

# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [94, 93, 1, 20, 4, 28], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5), sched.group(8)) == ("11", "12", "98", "97"), (sched and sched.groups())
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
RUN = values[0] + 1
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, review_no=int(sched.group(3)), next_review_no=int(sched.group(4)),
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
_sql = (repo / "migrations/influence/004_agreements.sql").read_text(encoding="utf-8")
_app = (repo / "app/influence_execution.py").read_text(encoding="utf-8")
_mod = (repo / "app/influence_execution_models.py").read_text(encoding="utf-8")
_tst = (repo / "tests/test_influence_execution.py").read_text(encoding="utf-8")
_line_app = _app[_app.index("AGREEMENT_POLICY = "):]
_line_mod = _mod[_mod.index("AGREEMENT_GUARDS = ("):]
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
assert INV == {"tables": 3, "policies": 7, "functions": 4, "triggers": 5, "guards": 14, "routes": 6, "excepts": 4, "test_funcs": 14}, INV
assert INV["excepts"] == MFACT["part3_excepts"] and MUTS == MFACT["part3_excepts"] + MFACT["part2_excepts"]
NEW_FUNCS = c.fact(new_test_funcs=INV["test_funcs"] - 10)["new_test_funcs"]
COLLECT = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", "tests/test_influence_execution.py"],
                         cwd=repo, capture_output=True, text=True, encoding="utf-8").stdout
EXEC_COLLECTED = c.fact(exec_collected=len([line for line in COLLECT.split("\n") if "::test_" in line]))["exec_collected"]
assert EXEC_COLLECTED == 27, EXEC_COLLECTED
WIDTHS = c.fact(widths=23)["widths"]
PART2_FUNCS, PART2_KILLED, PART2_MUTS = c.fact(part2_funcs=INV["test_funcs"] - NEW_FUNCS - 6, part2_killed=4, part2_mutations=6)["part2_funcs"], 4, 6
assert (PART2_FUNCS, PART2_KILLED, PART2_MUTS) == (4, 4, 6) and MUTS == PART2_MUTS

# --- AD-60 sheet update (strictly inside the review caps: <=700 added to field 10, <=500 to field 11) ---------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
OLD_FIELDS = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): c.rows[i] for i in range(start, end) if re.match(r"^\| (\d+)\. ", c.rows[i])}
assert sorted(OLD_FIELDS, key=int) == [str(n) for n in range(1, 16)]
trust_text(*OLD_FIELDS.values())
c.brief(HEADING, "9. Technical constraints",
        f"Lượt {RUN} (`{CODE}`): cài `migrations/influence/004_agreements.sql` (`amc_acl.influence_versions=[1, 2, 3, 4]`; {INV['tables']} bảng: dòng `influence_agreements` giữ con trỏ bản hiện hành và trạng thái hợp đồng, còn bản `influence_agreement_revisions` và lần duyệt `influence_agreement_approvals` chỉ thêm; {INV['policies']} chính sách dòng, {INV['functions']} hàm trigger), thêm vào `app/influence_execution_models.py` ({INV['guards']} guard SQLite) và `app/influence_execution.py` ({INV['routes']} route; mỗi route một nhánh `except DBAPIError` phân biệt bằng `isinstance`, để mọi nhánh phân biệt được khi đột biến; không `FOR UPDATE` hàng cha).")
c.brief(HEADING, "10. Acceptance criteria",
        f"Tiến độ lượt {AT} ngày {DAY} (`{CODE}`): phần ba đạt trọn trên SQLite và PostgreSQL lab (ghi dòng thỏa thuận có mức phí; `signed` khi chưa có lần duyệt trả 409, không ghi gì; khách duyệt theo số bản và digest; `sent_outside`, rồi `signed` được nhận; bản mới làm lần duyệt cũ hết đếm; dòng đã `signed` cố định; chéo tenant và chéo khách trả 404 hai lần; SQL thô có đối chứng dương; audit nhân viên một, khách không; chèn đối thủ {MFACT['scenarios']} kịch bản và {KILLED}/{MUTS} đột biến bị bắt, gồm hai nhánh còn nợ của phần hai; cổng mức 4). Chưa làm: giao diện phần một đến ba, các phần bốn và năm, tài liệu module và đóng L3.")
c.brief(HEADING, "11. Test requirements",
        f"Lượt {RUN}: thêm {NEW_FUNCS} hàm phép thử ({EXEC_COLLECTED} thu thập): SQLite {SQ[1]}/{SQ[2]} bỏ qua, lab {LAB[1]}/{LAB[1]}; đột biến {KILLED}/{MUTS} ({MFACT['part3_excepts']} nhánh `except` phần ba, {MFACT['part2_excepts']} nhánh `IntegrityError` phần hai nay assert câu chữ); kiểm kê 1 đạt (ghim `prospect_id`); {WIDTHS} cột varchar đạt; bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, +{GROWTH[0]}/+{GROWTH[1]}); fingerprint `{FP12}`.")
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-60d-red.log`, `AD-60d-sqlite-4.log`, `AD-60d-lab-final.log`, `AD-60d-mutate.log`, `AD-60d-widths.log`, `AD-60d-inventory.log`, `AD-60d-lab-versions.log`, `AD-60d-fp-append.out`, `AD-60d-default.log`; công cụ `$W/tmp/r95_widths.py`, `r95_mutate.py`, `r95.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: mã phần ba ở `{CODE}` (`influence_versions=[1, 2, 3, 4]`); lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` viết mã phần bốn (hậu cần sự kiện: `influence_event_tasks`, migration mức 5, phép thử cháy trước, API, SQLite/lab, đột biến), rồi phần năm, giao diện `#/influence`, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng `AD-60` ở mức L3 trong lab.")
GROWN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) - len(OLD_FIELDS[re.match(r"^\| (\d+)\. ", c.rows[i]).group(1)])
         for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert GROWN["10"] <= 700 and GROWN["11"] <= 500, GROWN
c.fact(grown=GROWN)

# --- archive: 1 journal row, 1 decision, 2 measurement rows -----------------------------------------------------------------------------
row = (
    f"| {DAY} | Cách phần ba của `AD-60` giữ hiệu lực của lần duyệt và của hợp đồng: một dòng thỏa thuận (`influence_agreements`) đứng trên một ứng viên của brief đã bàn giao, giữ con trỏ bản hiện hành và trạng thái hợp đồng `drafted` → `sent_outside` → `signed`; nội dung (tham chiếu biểu mẫu đồng ý và digest của nó, mức phí kèm tiền tệ và đơn vị) nằm ở các bản chỉ thêm (`influence_agreement_revisions`); người liên hệ của khách duyệt mỗi bản một lần theo số bản và digest (`influence_agreement_approvals`); lần duyệt có hiệu lực tính lúc đọc cho đúng bản hiện hành; cơ sở dữ liệu tự từ chối `signed` khi chưa có lần duyệt của bản hiện hành, tự từ chối bước lui và từ chối sửa bản sau `signed`; mỗi route một nhánh `except DBAPIError` phân biệt bằng `isinstance` | Cùng cách nói với phần một, phần hai và `AD-09` (gắn theo digest, tính lúc đọc); hồ sơ hợp đồng phải còn nội dung cũ, nên bản chỉ thêm thay vì sửa tại chỗ; hai nhánh `except` kề cạnh cùng mã 409 không phân biệt được khi đột biến, nên mỗi route chỉ một nhánh | Sửa nội dung tại chỗ như ứng viên của phần một (mất lịch sử mức phí); gộp lần duyệt vào cùng bảng với dòng (khó giữ luật một lần mỗi bản bằng ràng buộc duy nhất); lưu trạng thái «đã duyệt» tính sẵn (trái trường 12); gửi và ký hợp đồng trong sản phẩm (ngoài phạm vi sandbox, chờ chủ dự án) | Mức phí là chữ số không có dấu phân tách (ví dụ `12000000`, có thể có hai số lẻ) để đọc giống nhau trên mọi thị trường; biểu mẫu đồng ý chỉ được nêu tên và digest, không lưu tệp; `sent_outside` chỉ ghi rằng hợp đồng đã gửi ở ngoài sản phẩm; một `UPDATE` sai vai ngoài API bị chính sách dòng lọc im lặng (không lỗi, không dòng nào đổi), nên phép thử phải đọc cả số dòng | Vòng tự động |")
assert row.count(" | ") == 5 and "{" not in row, row[:60]
c.decision(row)
BUSY = f"Gộp {tally_delta} lượt BUSY (tổng {NEW_COUNTERS[3]}). " if tally_delta else ""
c.journal(
    f"| 2026-12-14, {LOCK} đến {AT} | {ITEM} | Mã phần ba của AD-60 (hồ sơ quyền, hợp đồng, giá và thù lao: `influence_agreements`, `influence_agreement_revisions`, `influence_agreement_approvals`, `{CODE}`, {ADDED} dòng thêm trong {len(NUMSTAT)} tệp). "
    f"Phép thử cháy trước `tests/test_influence_execution.py` ({RED[0]} lỗi, {RED[1]} đạt, {RED[2]} bỏ qua trên mã cũ, hai lần chọn). Triển khai `migrations/influence/004_agreements.sql` ({INV['tables']} bảng, {INV['policies']} chính sách dòng, {INV['functions']} hàm trigger, nâng `amc_acl.influence_versions` lên `[1, 2, 3, 4]`), `migrations/apply.py`, `migrations/influence_contract.py`, thêm vào `app/influence_execution_models.py` ({INV['guards']} guard SQLite) và `app/influence_execution.py` ({INV['routes']} route, {INV['excepts']} nhánh `except`, không `FOR UPDATE` hàng cha), cổng mức 4 của hai tệp phép thử. "
    f"Nợ phần hai đã trả: phép thử chèn đối thủ của phần hai assert câu chữ («already changed», «already found within scope»). {LAB_FAILED} trong {LAB_TRIES} lần chạy lab đỏ vì phép thử, không vì sản phẩm (kỳ vọng SQLSTATE cho một `UPDATE` bị chính sách dòng lọc im lặng; sửa thành đọc số dòng: 0 với khách, 1 với nhân viên); {SQ_FAILED} trong {SQ_TRIES} lần SQLite đỏ vì phép thử (mức phí có dấu phẩy tách nghìn; bộ bốn yêu cầu gửi cả bốn khi chỉ ba bị cấm). Kiểm {WIDTHS} cột varchar (`r95_widths.py`: 0 hẹp), kiểm kê 1 đạt (1 route ghim `prospect_id`; id ứng viên ngoài phạm vi trả 404 hai lần), SQLite {SQ[1]} đạt / {SQ[2]} bỏ qua, ghi fingerprint `{FP12}` ({len(KEYS)} khóa) trước `auto_lab.py migrate` (đạt ở lần đầu), PostgreSQL lab {LAB[1]} đạt, {KILLED}/{MUTS} đột biến bị bắt (`r95_mutate.py`: {MFACT['part3_excepts']} nhánh phần ba và {MFACT['part2_excepts']} nhánh phần hai), ruff đạt. "
    f"Bộ mặc định trên cây sạch `{CODE}`: {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, {SECS} s, xong lúc {D['ended']}), sàn tăng {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua. {BUSY}Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt ({GAP} phút sau lượt trước). Sổ do một tác tử chỉ đọc đọc thay phiên chính, trọn {LINES_READ} dòng bọc ({NONEMPTY} dòng không trống). | `{CODE}` (mã phần ba, migration v4, phép thử, khóa runtime) và commit sổ của lượt này | `test_influence_execution.py` + `test_influence.py` SQLite {SQ[1]}/{SQ[2]} bỏ qua, lab {LAB[1]}/{LAB[1]}; {KILLED}/{MUTS} đột biến; bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua); `$W/logs/AD-60d-*` | Lượt {N['next_run']}: mã phần bốn (hậu cần sự kiện) rồi phần năm, giao diện và đóng ở mức L3 trong lab |")
c.measure(
    f"| `tests/test_influence_execution.py` + `tests/test_influence.py` trên SQLite và PostgreSQL lab (`AMC_TEST_PG=1`), cây `{CODE}`, lượt {AT} ngày {DAY}; kiểm kê, bề rộng và đột biến | PostgreSQL lab: {LAB[1]} đạt, 0 bỏ qua, 0 lỗi ({LAB[4]} s); SQLite: {SQ[1]} đạt, {SQ[2]} bỏ qua ({SQ[4]} s). Lần cháy trước mã: {RED[0]} lỗi, {RED[1]} đạt, {RED[2]} bỏ qua ({RED[4]} s). Kiểm kê mã định danh: 1 đạt (route mới có trường `prospect_id` trong thân, đã ghim). Bề rộng {WIDTHS} cột varchar: 0 cột quá hẹp (`r95_widths.py`). Đột biến `$W/tmp/r95_mutate.py`: {MUTS} đột biến, {KILLED} bị bắt ({MFACT['part3_excepts']} nhánh `except` của phần ba, mỗi route một nhánh; {MFACT['part2_excepts']} nhánh `except IntegrityError` của phần hai nay phân biệt được nhờ assert câu chữ), cây hoàn nguyên sạch |")
c.measure(
    f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`, lượt {AT} ngày {DAY} | {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUB} subtest đạt ({SECS} s; chạy với `-q`). Sàn tăng {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua: `tests/test_influence_execution.py` có {INV['test_funcs']} hàm, {EXEC_COLLECTED} thu thập ({NEW_FUNCS} hàm mới dùng fixture `api` cho {NEW_FUNCS} đạt và {NEW_FUNCS} bỏ qua). Ruff đạt. Fingerprint runtime mới `{FP12}` ({len(KEYS)} fingerprint trong tệp khóa) ghi ở lượt {APPEND_AT} sau mã phần ba của AD-60, trước `{FP1}` của lượt {values[0]} ở mức {len(KEYS) - 1}; ghi trước `migrate` của lab (`amc_acl.influence_versions=[1, 2, 3, 4]`) |")
c.lesson(f"Một `UPDATE` ngoài API do người không đủ vai, dưới RLS trên PostgreSQL lab, không trả lỗi: chính sách dòng lọc bỏ hàng, câu lệnh khớp 0 dòng và kết thúc im lặng, trigger không chạy vì không có hàng để kích hoạt. Phép thử SQL thô cho một phép từ chối theo vai trên `UPDATE` phải đọc cả số dòng bị đổi (`rowcount`: 0 với người ngoài vai, 1 với người đúng vai làm đối chứng dương), không kỳ vọng SQLSTATE. Lần chạy lab thứ nhất của lượt {RUN} đỏ vì điều này. Dùng `raw_update` của `tests/test_influence_execution.py`. Lượt {RUN}.")

# --- ledger: section 7, 11, counters, schedule, lab, previous run, item in progress, next work, floors, fingerprint, checkpoint --------------
c.swap(f"| {ITEM} |",
       "còn giao diện phần một và hai, các phần ba đến năm, tài liệu và đóng L3 | IN_PROGRESS",
       f"lượt {RUN}: mã phần ba (hồ sơ thỏa thuận `influence_agreements`, `influence_agreement_revisions`, `influence_agreement_approvals`, hợp đồng `drafted` → `sent_outside` → `signed`, migration v4, {NEW_FUNCS} hàm phép thử, {KILLED}/{MUTS} đột biến, `{CODE}`); còn giao diện phần một đến ba, các phần bốn và năm, tài liệu và đóng L3 | IN_PROGRESS")
c.swap("| MKT-14 ở sandbox (AD-09, lượt 12:04): ",
       "ghi trên brief đã bàn giao, ở `7f27941` từ lượt 13:42 ngày 14/12/2026; mã phần hai, bản thảo với kiểm «giữ đúng phạm vi» bằng quy tắc và dấu «đã kiểm», ở `08940d2` từ lượt 15:16 ngày 14/12/2026; quyết định của khách gắn với digest của nội dung",
       f"ghi trên brief đã bàn giao, ở `7f27941` từ lượt 13:42 ngày 14/12/2026; mã phần hai, bản thảo với kiểm «giữ đúng phạm vi» bằng quy tắc và dấu «đã kiểm», ở `08940d2` từ lượt 15:16 ngày 14/12/2026; mã phần ba, hồ sơ thỏa thuận với lần duyệt của khách theo số bản và digest, ở `{CODE}` từ lượt {AT} ngày {DAY}; quyết định của khách gắn với digest của nội dung")
c.counters(*NEW_COUNTERS, review_note)
CHECKED = re.search(r"\(lần kiểm gần nhất (\d\d/\d\d/\d{4}) lúc (\d\d:\d\d)\)", lich)
OPENED_AT = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) \(lượt này mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt (\d+) nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ (hai|ba|bốn|năm|sáu|bảy) liên tiếp báo hoạt động trở lại\.", lich)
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
LBOLD = "Đo ở lượt 15:16 ngày 14/12/2026: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; ba dòng migration của thương mại, thanh toán và bộ nhận webhook ở mức 1, dòng PR & Influence ở mức 3, dòng support desk ở mức 3, dòng báo giá và hợp đồng ở mức 4, đọc bằng lệnh từ các bảng phiên bản của lab, `$W/logs/AD-60c-lab-versions.log`)"
assert c.rows[c._line("| Lab |")].count(LBOLD) == 1
c.swap("| Lab |", LBOLD,
       f"Đo ở lượt {AT} ngày {DAY}: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; ba dòng migration của thương mại, thanh toán và bộ nhận webhook ở mức 1, dòng PR & Influence ở mức 4, dòng support desk ở mức 3, dòng báo giá và hợp đồng ở mức 4, đọc bằng lệnh từ các bảng phiên bản của lab, `$W/logs/AD-60d-lab-versions.log`)")
LTAIL = "Lượt 94 (AD-60): `auto_lab.py migrate` đạt ở lần đầu (`$W/logs/AD-60c-lab-migrate.log`, `amc_acl.influence_versions=[1, 2, 3]`); fingerprint được ghi trước migrate. Về lượt 93 (AD-60):"
assert c.rows[c._line("| Lab |")].count(LTAIL) == 1
c.swap("| Lab |", LTAIL,
       f"Lượt {RUN} (AD-60): `auto_lab.py migrate` đạt ở lần đầu (`$W/logs/AD-60d-lab-migrate.log`, `amc_acl.influence_versions=[1, 2, 3, 4]`); fingerprint được ghi trước migrate. Về lượt 94 (AD-60): `auto_lab.py migrate` đạt ở lần đầu (`$W/logs/AD-60c-lab-migrate.log`, `amc_acl.influence_versions=[1, 2, 3]`); fingerprint được ghi trước migrate. Về lượt 93 (AD-60):")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-14, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Mã phần ba (`{CODE}`): hồ sơ thỏa thuận của ứng viên trên brief đã bàn giao (`influence_agreements`, `influence_agreement_revisions`, `influence_agreement_approvals`; lần duyệt của khách theo số bản và digest; hợp đồng `drafted` → `sent_outside` → `signed`, `signed` chỉ nhận khi có lần duyệt của bản hiện hành), `004_agreements.sql` mức 4, thêm vào `app/influence_execution.py` và `app/influence_execution_models.py`. "
    f"{WIDTHS} cột varchar khớp, kiểm kê 1 đạt (ghim `prospect_id`), `test_influence_execution.py` + `test_influence.py`: SQLite {SQ[1]} đạt / {SQ[2]} bỏ qua, PostgreSQL lab {LAB[1]} đạt; {KILLED}/{MUTS} đột biến bị bắt (`r95_mutate.py`). Bộ mặc định trên cây sạch `{CODE}`: {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi ({SECS} s), sàn tăng {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua. Ruff đạt; fingerprint `{FP12}` ghi trước migrate. {BUSY}Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | `{ITEM}` đang làm (IN_PROGRESS; phiếu 15 trường ở mục 8 lập trước khi viết mã ở lượt 11:12 ngày 14/12/2026): năm phần theo các bước của WF-15 — nghiên cứu và danh sách chọn; bản thảo với kiểm «giữ đúng phạm vi»; hồ sơ quyền, hợp đồng, giá và thù lao; hậu cần sự kiện; đo lường. Lượt bàn giao của brief mở pha thực thi. "
    f"Mã phần một (nghiên cứu và danh sách chọn, migration v2) ở `7f27941` từ lượt 13:42 ngày 14/12/2026; mã phần hai (bản thảo, kiểm bằng quy tắc, dấu «đã kiểm», migration v3, {PART2_FUNCS} hàm phép thử, {PART2_KILLED}/{PART2_MUTS} đột biến) ở `08940d2` từ lượt 15:16 ngày 14/12/2026; mã phần ba (hồ sơ thỏa thuận, lần duyệt của khách, hợp đồng, migration v4, {NEW_FUNCS} hàm phép thử, {KILLED}/{MUTS} đột biến) ở `{CODE}` từ lượt {AT} ngày {DAY}; còn giao diện phần một đến ba, các phần bốn và năm, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab. Quyết định thiết kế ở lưu trữ phần B. "
    f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và viết mã phần bốn (hậu cần sự kiện). `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
TAILOLD = re.search(r"Việc kế: viết mã phần ba của `AD-60` \(hồ sơ quyền, hợp đồng, giá và thù lao: phép thử cháy trước, migration v4, API\), rồi các phần bốn và năm, trang `#/influence`, tài liệu `docs/INFLUENCE-OPERATIONS\.md` và đóng ở mức L3 trong lab \(mã phần một ở `7f27941`, phần hai ở `08940d2`\), rồi AD-59 theo review 8 lần thứ \d+;", vk)
assert TAILOLD, "tail missing"
c.swap(VK, TAILOLD.group(0),
       f"Việc kế: viết mã phần bốn của `AD-60` (hậu cần sự kiện: `influence_event_tasks`, phép thử cháy trước, migration v5, API), rồi phần năm, trang `#/influence`, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab (mã phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `{CODE}`), rồi AD-59 theo review 8 lần thứ {N['review_no']};")
c.replace("| Sàn test |", (
    f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DAY} trên cây sạch `{CODE}` (mã phần ba của AD-60: `tests/test_influence_execution.py` {INV['test_funcs']} hàm, {EXEC_COLLECTED} thu thập; sổ điều hành của lượt chưa commit khi đo, không ảnh hưởng bộ thử): {COLLECTED} phép thử thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUB} subtest đạt ({SECS} s). So với sàn trước đó ({OLD[1]} đạt, {OLD[2]} bỏ qua): thêm {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua, đều do tệp phép thử mới ({NEW_FUNCS} hàm mới dùng fixture `api` cho {NEW_FUNCS} đạt và {NEW_FUNCS} bỏ qua); không phép thử nào khác đổi trạng thái. Lý do ghi ở trường 11 của phiếu AD-60 ở mục 8. "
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
assert OLD_FP and KEYS[-2][:12] == OLD_FP.group(1), (OLD_FP and OLD_FP.groups(), KEYS[-2][:12])
c.swap("| Fingerprint runtime |", f"fingerprint mới nhất `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}",
       f"fingerprint mới nhất `{FP12}` ghi ở lượt {APPEND_AT} ngày {DAY} sau khi thêm mã phần ba của AD-60 (`app/influence_execution.py`, `app/influence_execution_models.py`, `migrations/influence/004_agreements.sql`, `migrations/apply.py`, `migrations/influence_contract.py`), {len(KEYS)} fingerprint trong tệp khóa; trước đó fingerprint `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}")
c.swap("| Fingerprint runtime |", "209 fingerprint trong tệp khóa; trước đó fingerprint `a6e3d0530902`", "209 fingerprint trong tệp khóa lúc đó; trước đó fingerprint `a6e3d0530902`")
knext = c.rows[c._line("| Kế tiếp |")]
NEXTOLD = re.search(r"Lượt 94 \(15:16\): mã phần hai của AD-60 \(bản thảo có bản đánh số, kiểm «giữ đúng phạm vi» bằng quy tắc, dấu «đã kiểm», migration v3, 4 hàm phép thử, 4/6 đột biến, `08940d2`\)", knext)
assert NEXTOLD and knext.rstrip().endswith(NEXTOLD.group(0) + " |"), knext[-240:]
c.tail("| Kế tiếp |", NEXTOLD.group(0), NEXTOLD.group(0) + f"; Lượt {RUN} ({AT}): mã phần ba của AD-60 (hồ sơ thỏa thuận, lần duyệt của khách theo số bản và digest, hợp đồng đến `signed`, migration v4, {NEW_FUNCS} hàm phép thử, {KILLED}/{MUTS} đột biến, `{CODE}`)")
k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
MIDDLE = "".join((
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` (đang IN_PROGRESS; mã phần một ở `7f27941`, mã phần hai ở `08940d2`, mã phần ba ở `{CODE}`, `influence_versions=[1, 2, 3, 4]`) và viết mã **phần bốn: hậu cần sự kiện** (`influence_event_tasks`, theo brief). Thứ tự: ",
    f"(1) TRƯỚC khi viết mã: mở ghi chú phản hồi về bảng mới (`feedback/amc-new-table-sqlite-vs-postgres.md`) và về đồng hồ/rollback (`feedback/amc-ordering-clock-and-rollback-expiry.md`); phép thử SQL thô cho mọi ràng buộc dùng `OR`; đối chứng dương nêu hàng chưa mang điều mà phép từ chối giữ; các câu lệnh thô phụ thuộc nhau chạy trong MỘT giao dịch (`raw_sequence`); một `UPDATE` ngoài API sai vai bị chính sách dòng lọc im lặng, nên đọc số dòng bằng `raw_update`, không kỳ vọng SQLSTATE (bài học {LESSON_NO} của lượt {RUN}). ",
    "(2) viết phép thử cháy trước trong `tests/test_influence_execution.py` (việc của sự kiện theo brief: việc `todo` → `done`, hạn kèm múi giờ; ba việc, hai việc xong, việc quá hạn tính lúc đọc; khách chỉ đọc, khách sửa trả 404; chéo tenant và chéo khách gửi hai lần có đối chứng; SQL thô; audit nhân viên một và khách không; chèn đối thủ và đột biến từng nhánh `except`, mỗi route một nhánh; cổng mức 5); ",
    "(3) migration của phần bốn (tệp kế tiếp của `migrations/influence/`, `amc_acl.influence_versions=[1, 2, 3, 4, 5]`), `migrations/apply.py`, `migrations/influence_contract.py`, cổng của `tests/test_influence.py` và `tests/test_influence_execution.py`, `app/influence_execution_models.py` (GUARDS SQLite), `app/influence_execution.py`; ",
    f"(4) đo bề rộng `varchar` bằng script (`$W/tmp/r95_widths.py` là mẫu), chạy kiểm kê riêng (route mới có trường định danh trong thân thì ghim), chạy SQLite, ghi fingerprint runtime TRƯỚC `auto_lab.py migrate`, chạy PostgreSQL lab, đột biến từng nhánh `except` trên lab (`$W/tmp/r95_mutate.py` là mẫu; chạy trước bộ mặc định vì nó đổi tệp trên cây rồi hoàn nguyên), ruff, commit tệp hạng mục rồi chạy bộ mặc định trên cây sạch ở tiến trình nền nhưng chờ bằng vòng lặp foreground (không kết thúc phiên khi còn giữ khóa). ",
    f"Nợ phần hai đã trả ở lượt {RUN}: phép thử chèn đối thủ của phần hai assert câu chữ («already changed», «already found within scope»), nên {KILLED}/{MUTS} đột biến của phần hai và ba bị bắt. Giữ quy định review lần thứ {N['review_no']}: tối đa 700 ký tự ở trường 10 và 500 ký tự ở trường 11 mỗi lượt; đối chiếu trường 10 và trường 11 với tệp phép thử bằng lệnh trước khi viết «Chưa làm»; chỉ ghi «có lỗi» sau khi phép thử đỏ trên mã cũ. ",
    f"Câu hỏi mang theo từ phần hai (xem lại khi làm phần bốn): ngày giờ, địa chỉ và số điện thoại trong thư cũng bị coi là số liệu của phép kiểm phạm vi, vì brief đã bàn giao không thêm mục được (quyết định của lượt {values[0]} ở lưu trữ phần B). Sau phần bốn: phần năm đo lường, rồi giao diện `#/influence` của cả năm phần (hành trình Chromium ở 1440 px, 820 px và 390 px, sáng và tối, bằng bàn phím), tài liệu `docs/INFLUENCE-OPERATIONS.md`, cập nhật dòng MKT-14 và đóng `AD-60` ở mức L3 trong lab; hành trình nghiệm thu đóng của từng phần ở quyết định thứ sáu của hạng mục (lưu trữ phần B). ",
    f"Sau `AD-60`: AD-59 (review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án); `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. Lần review 8 kế (lần thứ {N['next_review_no']}) ở đầu lượt {N['next_review_run']}, lần rà 32 kế ở đầu lượt {N['next_r32']}. ",
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). ",
    f"Bắt đầu bằng: phiếu `{ITEM}` ở mục 8 (trường 6, trường 8, trường 9), `app/influence.py`, `app/influence_execution.py`, `migrations/influence/004_agreements.sql` và `migrations/influence_contract.py`, `$W/tmp/r94.py` và `r95.py` (mẫu lượt viết mã của một hạng mục đã mở). Việc dang: không có mã dở; cây sạch sau commit ghi sổ. ",
))
REST = CP[a1:]
SCHEDOLD = re.search(r"Lịch: ứng dụng báo `enabled` \d, `\w+` ở đầu lượt (\d+) và lượt (\d+) \(sau chuỗi 15 lượt 74\.\.88 báo tạm dừng\); tiếp tục kiểm bằng `automation_check\.py` ở đầu lượt (\d+), không tự tạo lịch mới\.", REST)
assert SCHEDOLD and [SCHEDOLD.group(n) for n in (1, 2, 3)] == [str(values[0] - 1), str(values[0]), str(RUN)], (SCHEDOLD and SCHEDOLD.groups())
REST = REST.replace(SCHEDOLD.group(0), (
    f"Lịch: ứng dụng báo `enabled` {EN}, `{ST}` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {N['next_run']}, không tự tạo lịch mới."))
assert REST.count("của PR & Influence ở mức 3,") == 1
REST = REST.replace("của PR & Influence ở mức 3,", "của PR & Influence ở mức 4,")
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST
print(c.write())
if not DRY:
    (W / "logs" / "run-tally.folded").write_text(f"{len(tally_lines)}\n", encoding="utf-8")
    facts = {
        "run": RUN, "at": AT, "day": DAY, "item": ITEM, "code": CODE, "prev": PREV, "lock": LOCKFULL,
        "calls": CALLS, "app": APPF["app"], "counters_before": values, "counters_after": NEW_COUNTERS,
        "review": N, "default": D, "collected": COLLECTED, "subtests": SUB, "red": RED, "sqlite": SQ, "lab": LAB,
        "mutations": MUTS, "mutations_killed": KILLED, "mutations_held": HELD, "widths": 23, "code_counts": INV, "new_test_funcs": NEW_FUNCS, "exec_collected": EXEC_COLLECTED,
        "fingerprint": FP12, "fingerprint_before": KEYS[-2][:12], "fingerprint_count": len(KEYS), "append_at": APPEND_AT,
        "items": {"total": len(items), "done": DONE, "tally": dict(tally)}, "gap": GAP, "prev_release": PREV_RELEASE,
        "grown": GROWN, "files": sorted(FILES), "insertions": ADDED, "lines_read": LINES_READ, "lines_nonempty": NONEMPTY,
        "hold_minutes": HOLD_MIN, "tally_delta": tally_delta, "lab_tries": LAB_TRIES, "lab_failed": LAB_FAILED, "sqlite_tries": SQ_TRIES, "sqlite_failed": SQ_FAILED,
    }
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts-95.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")
