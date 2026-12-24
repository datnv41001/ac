"""Run 93: AD-60 part one code (research list and shortlist of a handed-over brief: prospects of three kinds, client decisions
bound to the content digest, outcomes in order) committed at 7f27941 (migration influence/002_execution.sql v2,
app/influence_execution_models.py, app/influence_execution.py, SQLite/lab tests, 5/5 mutations killed). Updates ledger,
archive and lessons within the review caps (<=700 added to field 10, <=500 to field 11).
Usage: r93.py <repo> <W> [--dry] [--provisional]"""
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

PREFIX, PREV, CODE, ITEM = "AD-60b", "d2ec7d8", "7f27941", "AD-60"
EVIDENCE = W / "evidence" / "AD-60"
c = Closing(repo, W, DRY, "r93")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
FILES = [
    "app/influence_execution.py", "app/influence_execution_models.py", "app/main.py",
    "migrations/apply.py", "migrations/influence/002_execution.sql", "migrations/influence_contract.py", "migrations/registry-runtime.lock.json",
    "tests/test_influence.py", "tests/test_influence_execution.py",
]
c.fact(names=["AD-60", "AD-59", "AD-61", "AD-09", "AD-57", "AD-58", "MKT-14", "WF-15", "AD-35", "AD-49", "G-10"],
       tools=["r93.py", "r93_widths.py", "r93_mutate.py", "r93_reinstall.py", "r93_lab_versions.py", "r93_crosscheck.py", "002_execution.sql", "003_feature_flags.sql",
              "r88.py", "r89.py", "PR16-ONBOARDING.md"],
       status=[200, 201, 404, 409, 422, 42501, 55000, 23514, 42601], steps=[1, 2, 3, 4], widths=[1440, 820, 390],
       caps=[700, 500], parts=5, level=3, small=list(range(10)))
for number in (27, 208, 206, 207, 1189, 737, 452, 43, 1200, 742, 458, 11, 6, 5, 8, 10, 18, 12, 13, 14):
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
assert len(NUMSTAT) == 9 and ADDED == 1180, NUMSTAT
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-before.txt" if PROVISIONAL else f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-60a-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 30, GAP
WD = c.log(f"{PREFIX}-widths.log")
assert "BAD widths: 0" in WD and sum(1 for line in WD.split("\n") if line.startswith("ok ")) == 27, WD[-200:]
assert "1 passed" in c.log(f"{PREFIX}-inventory.log")
RED, SQ, LAB = verdict(f"{PREFIX}-red.log"), verdict(f"{PREFIX}-sqlite-5.log"), verdict(f"{PREFIX}-lab-4.log")
assert (RED[0], RED[2]) == ("5", "6") and (SQ[0], SQ[1], SQ[2]) == (None, "8", "10") and (LAB[0], LAB[1]) == (None, "18"), (RED, SQ, LAB)
MUT = c.log(f"{PREFIX}-mutate.log")
assert "RESULT: 5 of 5 mutations killed" in MUT and "tree after the mutations: []" in MUT, MUT[-400:]
MUTS = c.fact(mutations=5, killed=5, widths=27)["mutations"]
_sql = (repo / "migrations/influence/002_execution.sql").read_text(encoding="utf-8")
_app = (repo / "app/influence_execution.py").read_text(encoding="utf-8")
_mod = (repo / "app/influence_execution_models.py").read_text(encoding="utf-8")
_tst = (repo / "tests/test_influence_execution.py").read_text(encoding="utf-8")
INV = c.fact(code_counts={
    "tables": len(re.findall(r"^CREATE TABLE ", _sql, re.M)),
    "policies": len(re.findall(r"^CREATE POLICY ", _sql, re.M)),
    "functions": len(re.findall(r"^CREATE FUNCTION ", _sql, re.M)),
    "triggers": len(re.findall(r"^CREATE TRIGGER ", _sql, re.M)),
    "routes": len(re.findall(r"^@router\.", _app, re.M)),
    "excepts": len(re.findall(r"^\s*except\b", _app, re.M)),
    "guards": len(re.findall(r"CREATE TRIGGER IF NOT EXISTS ", _mod)),
    "test_funcs": len(re.findall(r"^def test_", _tst, re.M)),
})["code_counts"]
assert INV == {"tables": 2, "policies": 5, "functions": 2, "triggers": 2, "routes": 7, "excepts": 5, "guards": 12, "test_funcs": 6}, INV
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log")
for name in ("fingerprint-check.log", "fingerprint-check-2.log"):
    assert "RESULT: APPROVABLE" in c.log(f"{PREFIX}-{name}"), name
for name in ("fingerprint-append.log", "fingerprint-append-2.log"):
    assert "RESULT: APPROVED" in c.log(f"{PREFIX}-{name}"), name
for name in ("lab-migrate.log", "lab-migrate-2.log"):
    assert "Migrations and releases are current." in c.log(f"{PREFIX}-{name}"), name
assert "influence versions now: [(1,)]" in c.log(f"{PREFIX}-lab-reinstall.log")
VERSIONS = c.log(f"{PREFIX}-lab-versions.log")
assert "support [1, 2, 3]" in VERSIONS and "influence [1, 2]" in VERSIONS and "quote [1, 2, 3, 4]" in VERSIONS and "commercial [1]" in VERSIONS and "billing [1]" in VERSIONS and "webhook [1]" in VERSIONS, VERSIONS
APPEND1 = c.fact(append1=datetime.fromtimestamp((W / "logs" / f"{PREFIX}-fingerprint-append.log").stat().st_mtime).strftime("%H:%M"))["append1"]
APPEND_AT = c.fact(append_at=datetime.fromtimestamp((W / "logs" / f"{PREFIX}-fingerprint-append-2.log").stat().st_mtime).strftime("%H:%M"))["append_at"]
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FP12, FP1 = c.fact(fingerprints=[KEYS[-1][:12], KEYS[-2][:12], KEYS[-3][:12]], fingerprint_count=len(KEYS))["fingerprints"][:2]
assert len(KEYS) == 208 and KEYS[-3].startswith("9e5565ce9e6b") and KEYS[-1] != KEYS[-2], (len(KEYS), KEYS[-3:])
san = c.rows[c._line("| Sàn test |")]
trust_text(san)
HEAD = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây (?:sạch )?`([0-9a-f]{7})` \((.*)$", san)
OLDNUM = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", HEAD.group(4))
assert HEAD and HEAD.group(3) == "9f537d1", san[:260]
OLD = c.fact(old=[int(OLDNUM.group(n)) for n in (1, 2, 3, 4)])["old"]
if PROVISIONAL:
    D = c.fact(provisional_default={"passed": 742, "skipped": 458, "seconds": "0.00", "exit": 0, "subtests": 43, "line": "742 passed, 458 skipped in 0.00s", "ended": "00:00"})["provisional_default"]
else:
    DT = c.log(f"{PREFIX}-default.log")
    assert DT.split("\n")[0] == f"tree {CODE} uncommitted=0" and "on the clean tree of the item commit" in DT.split("\n")[1], DT.split("\n")[:10]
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
assert GROWTH == [5, 6] and D["passed"] + D["skipped"] == 1200 and SUB == 43, (D, OLD)
COLLECTED, PASSED, SKIPPED = D["passed"] + D["skipped"], D["passed"], D["skipped"]
SECS = c.fact(seconds_comma=D["seconds"].replace(".", ","))["seconds_comma"]
WRAP = (W / "tmp" / "r93-ledger-wrap.txt").read_text(encoding="utf-8")
LINES_READ, NONEMPTY = c.fact(lines_read=len(WRAP.splitlines()), lines_nonempty=sum(1 for row in WRAP.splitlines() if row.strip()))["lines_read"], sum(1 for row in WRAP.splitlines() if row.strip())
assert LINES_READ == 475 and NONEMPTY == 398, (LINES_READ, NONEMPTY)

# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [92, 91, 1, 17, 2, 26], values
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
CROSS = c.log(f"{PREFIX}-crosscheck.log")
assert "RESULT: 14 of 14 checks ok" in CROSS, CROSS[-300:]
CROSSED = c.fact(crossed=14)["crossed"]
LESSON_NO = c.fact(lesson_no=len([r for r in c.lesson_rows if re.match(r"^\d+\. ", r)]) + 1)["lesson_no"]

# --- AD-60 sheet update (strictly inside the review caps: <=700 added to field 10, <=500 to field 11) ---------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
OLD_FIELDS = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): c.rows[i] for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(OLD_FIELDS, key=int) == [str(n) for n in range(1, 16)]
trust_text(*OLD_FIELDS.values())
c.brief(HEADING, "9. Technical constraints",
        f"Lượt {RUN} (`{CODE}`): cài `migrations/influence/002_execution.sql` (`amc_acl.influence_versions=[1, 2]`), `app/influence_execution_models.py` ({INV['guards']} guard SQLite phản chiếu luật không cần vai; digest của nội dung do ứng dụng đặt ở cả hai nhánh, không có luật tương ứng ở cơ sở dữ liệu) và `app/influence_execution.py` ({INV['routes']} route; không đường nào đặt `FOR UPDATE` hàng cha: thêm ứng viên là thêm hàng con, quyết định của khách đi qua chính sách dòng và trigger).")
c.brief(HEADING, "10. Acceptance criteria",
        f"Tiến độ lượt {AT} ngày {DAY} (`{CODE}`): phần một đạt trọn trên SQLite và PostgreSQL lab (chuỗi đóng, brief còn nháp trả 409, sai thứ tự kết quả trả 409, chéo tenant và chéo khách trả 404 gửi hai lần, SQL thô gồm bước không ai được làm trả 42501, audit nhân viên một và khách không, chèn đối thủ và 5/5 đột biến bị bắt, chuỗi trống 422, cổng mức 2). Chưa làm: giao diện phần một, các phần hai đến năm, tài liệu module và đóng L3.")
c.brief(HEADING, "11. Test requirements",
        f"Kết quả lượt {RUN}: `tests/test_influence_execution.py` (6 hàm, 11 thu thập) + `test_influence.py` đạt SQLite 8/10 bỏ qua và PostgreSQL lab 18/18; 5/5 đột biến bị bắt (`r93_mutate.py`); nhánh SQLite bơm lỗi ở 4/5 nhánh (nhánh quyết định chỉ đo trên lab); kiểm kê 1 đạt, không route nào phải ghim; 27 cột varchar đạt; bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, +5/+6); ruff đạt; fingerprint `{FP12}`.")
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-60b-red.log`, `AD-60b-sqlite-5.log`, `AD-60b-lab-4.log`, `AD-60b-mutate.log`, `AD-60b-widths.log`, `AD-60b-inventory.log`, `AD-60b-lab-reinstall.log`, `AD-60b-fingerprint-append.log`, `AD-60b-fingerprint-append-2.log`, `AD-60b-default.log`, `AD-60b-crosscheck.log`; công cụ `$W/tmp/r93_widths.py`, `r93_mutate.py`, `r93_reinstall.py`, `r93_crosscheck.py`, `r93.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: mã phần một ở `{CODE}` (`influence_versions=[1, 2]`); lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` viết mã phần hai (bản thảo và kiểm «giữ đúng phạm vi»: `003_drafts.sql` mức 3, phép thử cháy trước, API, SQLite/lab, đột biến), rồi các phần ba đến năm, giao diện `#/influence`, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng `AD-60` ở mức L3 trong lab.")
GROWN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) - len(OLD_FIELDS[re.match(r"^\| (\d+)\. ", c.rows[i]).group(1)])
         for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert GROWN["10"] <= 700 and GROWN["11"] <= 500, GROWN
c.fact(grown=GROWN)

# --- archive: 1 journal row, 1 decision, 2 measurement rows -----------------------------------------------------------------------------
for row in reversed([(
    f"| {DAY} | Cách phần một của `AD-60` giữ ý nghĩa của lần duyệt: quyết định của khách gắn với digest của nội dung hiện tại (sửa nội dung thì các lần quyết định trước hết hiệu lực, tính lúc đọc); sau kết quả cuối (`agreed`, `declined`) ứng viên giữ nguyên nội dung và danh sách; `agreed` cũng chỉ nhận sau `contacted`; một quyết định gửi lại không ghi gì, muốn đổi ý phải sửa nội dung rồi quyết định lại; không đường nào đặt `FOR UPDATE` hàng cha | Thêm ứng viên là thêm hàng con: khóa cha chặn phép chèn đối thủ (bài học của các lượt trước về `FOR KEY SHARE`); quyết định của khách đi qua chính sách dòng và trigger nên không cần khóa; gắn theo digest giữ hiệu lực của lần duyệt khi chỉ đổi danh sách; kết quả cuối là việc đã xảy ra ngoài sản phẩm nên nội dung không sửa nữa | Gắn theo cả số phiên bản (đổi danh sách làm lần duyệt hết hiệu lực dù nội dung không đổi); cho đổi `approved` thành `rejected` rồi ngược lại trên cùng một nội dung (không phân biệt được với gửi lại); đóng băng nội dung ngay sau `contacted` (không ghi được mức phí mới sau khi liên hệ) | Một người liên hệ của khách đã từ chối không thể duyệt lại cùng nội dung: nhân viên phải sửa nội dung (ví dụ dải phí) để khách quyết định lại; tenant không có người liên hệ của khách thì chưa có ai duyệt (câu hỏi cũ của `AD-09`) | Vòng tự động |")]):
    assert row.count(" | ") == 5 and "{" not in row, row[:60]
    c.decision(row)
c.journal(
    f"| 2026-12-14, {LOCK} đến {AT} | {ITEM} | Mã phần một của AD-60 (danh sách nghiên cứu và danh sách chọn trên brief đã bàn giao: `influence_prospects`, `influence_prospect_decisions`, `{CODE}`, {ADDED} dòng thêm trong {len(NUMSTAT)} tệp). "
    f"Phép thử cháy trước `tests/test_influence_execution.py` ({RED[0]} lỗi / {RED[2]} bỏ qua trên mã cũ). Triển khai `migrations/influence/002_execution.sql` ({INV['tables']} bảng, {INV['policies']} chính sách dòng, {INV['functions']} hàm trigger với `IF wanted = 'nobody' OR (...)`, nâng `amc_acl.influence_versions` lên `[1, 2]`), `migrations/apply.py`, `migrations/influence_contract.py`, `app/influence_execution_models.py` ({INV['guards']} guard SQLite), `app/influence_execution.py` ({INV['routes']} route, {INV['excepts']} nhánh `except`, không `FOR UPDATE` hàng cha), cổng mức 2 của `tests/test_influence.py`. "
    f"Lần đầu cài bản nháp: phép thử SQL thô trên lab bắt ràng buộc `reason` nhận NULL (`length(trim(NULL)) > 0` là NULL), SQLite xanh nhờ guard; sửa tệp migration trước khi commit, gỡ đối tượng nháp (`r93_reinstall.py`), cài lại. Kiểm 27 cột varchar (`r93_widths.py`: 0 hẹp), kiểm kê 1 đạt (0 route phải ghim), SQLite 8 đạt / 10 bỏ qua, ghi fingerprint `{FP1}` rồi `{FP12}` ({len(KEYS)} khóa) trước mỗi lần `auto_lab.py migrate`, PostgreSQL lab 18 đạt (`test_influence_execution.py` 11 + `test_influence.py` 7), 5/5 đột biến bị bắt (`r93_mutate.py`, năm nhánh `except`), ruff đạt. "
    f"Bộ mặc định trên cây sạch `{CODE}`: {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, {SECS} s, xong lúc {D['ended']}), sàn tăng 5 đạt và 6 bỏ qua. Gộp {tally_delta} lượt BUSY phát sinh khi bộ thử đang chạy (tổng {NEW_COUNTERS[3]} lượt không có khóa); các lần đánh thức đến giữa chừng làm phiên đứng chờ đến khi khóa quá hai giờ ({HOLD_MIN} phút trước lúc chốt) — vẫn tính là lượt có tiến triển vì mã và đủ bằng chứng thử đã xong trước khi chốt. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt ({GAP} phút sau lượt trước). Sổ do một tác tử chỉ đọc đọc thay phiên chính, trọn {LINES_READ} dòng bọc ({NONEMPTY} dòng không trống). | `{CODE}` (mã phần một, migration v2, phép thử, khóa runtime) và commit sổ của lượt này | `test_influence_execution.py` + `test_influence.py` SQLite 8/10 bỏ qua, lab 18/18; 5/5 đột biến; bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua); `$W/logs/AD-60b-*` | Lượt {N['next_run']}: mã phần hai (bản thảo và kiểm «giữ đúng phạm vi») rồi các phần ba đến năm, giao diện và đóng ở mức L3 trong lab |")
c.measure(
    f"| `tests/test_influence_execution.py` + `tests/test_influence.py` trên SQLite và PostgreSQL lab (`AMC_TEST_PG=1`), cây `{CODE}`, lượt {AT} ngày {DAY}; kiểm kê, bề rộng và đột biến | PostgreSQL lab: 18 đạt, 0 bỏ qua, 0 lỗi ({LAB[4]} s — `test_influence_execution.py` 11 đạt, `test_influence.py` 7 đạt, 0 hồi quy AD-09); SQLite: 8 đạt, 10 bỏ qua ({SQ[4]} s). Lần cháy trước mã: 5 lỗi, 6 bỏ qua ({RED[4]} s). Kiểm kê mã định danh: 1 đạt (không route mới có trường định danh trong thân); bề rộng 27 cột varchar: 0 cột quá hẹp (`r93_widths.py`). Đột biến `$W/tmp/r93_mutate.py`: 5 nhánh `except` (5/5 bị bắt trên cả hai nhánh), cây hoàn nguyên sạch |")
c.measure(
    f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`, lượt {AT} ngày {DAY} | {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUB} subtest đạt ({SECS} s; chạy với `-q`). Sàn tăng 5 đạt và 6 bỏ qua: `tests/test_influence_execution.py` có 6 hàm, 11 thu thập (5 hàm dùng fixture `api` cho 5 đạt và 5 bỏ qua, 1 hàm chỉ PostgreSQL cho 1 bỏ qua). Ruff đạt. Fingerprint runtime mới `{FP12}` ({len(KEYS)} fingerprint trong tệp khóa) ghi ở lượt {APPEND_AT} sau bản sửa của bản nháp, sau fingerprint `{FP1}` ({len(KEYS) - 1} fingerprint trong tệp khóa lúc đó) ghi ở lượt {APPEND1} sau mã phần một của AD-60, sau `{KEYS[-3][:12]}` của lượt 89 ở mức 206; cả hai lần ghi trước `migrate` của lab (`amc_acl.influence_versions=[1, 2]`) |")
c.lesson("Ràng buộc `CHECK` và điều kiện `WHEN` của trigger SQLite qua giá trị NULL: `length(trim(NULL)) > 0` cho NULL và một ràng buộc qua NULL, phép thử SQL thô trên PostgreSQL lab mới bắt trong khi SQLite xanh nhờ guard; `NOT (A OR B)` với một vế NULL không kích hoạt trigger. Viết `coalesce(..., 0) > 0` ở ràng buộc và quy tắc bước bằng `CASE` ở guard, và có phép thử SQL thô cho mọi ràng buộc dùng `OR` trước khi tin nhánh SQLite. Lượt 93.")

# --- ledger: section 7, 11, counters, schedule, lab, previous run, item in progress, next work, floors, fingerprint, checkpoint --------------
c.swap(f"| {ITEM} |",
       "quyết định thiết kế ở lưu trữ phần B | IN_PROGRESS",
       f"quyết định thiết kế ở lưu trữ phần B; lượt {RUN}: mã phần một (nghiên cứu và danh sách chọn `influence_prospects`, `influence_prospect_decisions`, migration v2, 6 hàm phép thử, 5/5 đột biến, `{CODE}`); còn giao diện phần một, các phần hai đến năm, tài liệu và đóng L3 | IN_PROGRESS")
c.swap("| MKT-14 ở sandbox (AD-09, lượt 12:04): ", "phần ngoài tín hiệu nghiệm thu của module cần hạng mục riêng",
       f"phần ngoài tín hiệu nghiệm thu của module cần hạng mục riêng, nay là `AD-60` (đang làm: mã phần một, danh sách nghiên cứu và danh sách chọn với kết quả `contacted` rồi `agreed`/`declined` ghi trên brief đã bàn giao, ở `{CODE}` từ lượt {AT} ngày {DAY}; quyết định của khách gắn với digest của nội dung, gửi lại một quyết định không ghi gì, quyết định ở lưu trữ phần B)")
c.counters(*NEW_COUNTERS, review_note)
CHECKED = re.search(r"\(lần kiểm gần nhất (\d\d/\d\d/\d{4}) lúc (\d\d:\d\d)\)", lich)
OPENED_AT = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) \(lượt này mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt (\d+) nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ (hai|ba|bốn|năm) liên tiếp báo hoạt động trở lại\.", lich)
COUNTS = re.search(r"[.;] ([A-Za-zÀ-Ỹà-ỹ ]+?) lượt định kỳ có khóa tính đến lượt này; trong đó ([A-Za-zÀ-Ỹà-ỹ ]+?) lượt có tiến triển", lich)
ORDINAL = {"hai": "ba", "ba": "bốn", "bốn": "năm"}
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
NOLOCK = re.search(r"[.;] ([A-Za-zÀ-Ỹà-ỹ ]+?) lượt không có khóa;", lich)
assert NOLOCK and NOLOCK.group(1) == words(values[3]), (NOLOCK and NOLOCK.groups(), words(values[3]))
if NEW_COUNTERS[3] != values[3]:
    c.swap("| Lịch |", f"{NOLOCK.group(1)} lượt không có khóa;", f"{words(NEW_COUNTERS[3])} lượt không có khóa;")
LBOLD = "Đo ở lượt 08:29 ngày 14/12/2026: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; bốn dòng migration của thương mại, thanh toán, PR & Influence và bộ nhận webhook ở mức 1, dòng support desk ở mức 3, dòng báo giá và hợp đồng ở mức 4, đọc bằng lệnh từ các bảng phiên bản của lab)"
assert c.rows[c._line("| Lab |")].count(LBOLD) == 1
c.swap("| Lab |", LBOLD,
       f"Đo ở lượt {AT} ngày {DAY}: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; ba dòng migration của thương mại, thanh toán và bộ nhận webhook ở mức 1, dòng PR & Influence ở mức 2, dòng support desk ở mức 3, dòng báo giá và hợp đồng ở mức 4, đọc bằng lệnh từ các bảng phiên bản của lab, `$W/logs/AD-60b-lab-versions.log`)")
LTAIL = "`auto_lab.py migrate` đạt ở cả hai lần."
assert c.rows[c._line("| Lab |")].count(LTAIL) == 1
c.swap("| Lab |", LTAIL,
       f"Lượt {RUN} (AD-60): `auto_lab.py migrate` đạt ở cả hai lần; lần đầu cài bản nháp với ràng buộc `reason` nhận NULL (phép thử SQL thô trên lab bắt), sửa tệp migration trước khi commit, gỡ các đối tượng nháp (`$W/logs/AD-60b-lab-reinstall.log`), ghi fingerprint rồi cài lại đúng (`$W/logs/AD-60b-lab-migrate-2.log`); fingerprint được ghi trước cả hai lần. Về lượt 70 của AD-09: `auto_lab.py migrate` đạt ở cả hai lần.")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-14, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Mã phần một (`{CODE}`): danh sách nghiên cứu và danh sách chọn trên brief đã bàn giao (`influence_prospects`, `influence_prospect_decisions`, quyết định của khách gắn với digest của nội dung, kết quả theo bước), `002_execution.sql` mức 2, `app/influence_execution.py`, `app/influence_execution_models.py`. "
    f"27 cột varchar khớp, kiểm kê 1 đạt, `test_influence_execution.py` + `test_influence.py`: SQLite 8 đạt / 10 bỏ qua, PostgreSQL lab 18 đạt; 5/5 đột biến bị bắt (`r93_mutate.py`). Bộ mặc định trên cây sạch `{CODE}`: {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi ({SECS} s), sàn tăng 5 đạt và 6 bỏ qua. Ruff đạt; fingerprint `{FP12}` ghi trước migrate. Gộp {tally_delta} lượt BUSY (tổng {NEW_COUNTERS[3]}). Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | `{ITEM}` đang làm (IN_PROGRESS; phiếu 15 trường ở mục 8 lập trước khi viết mã ở lượt 11:12 ngày 14/12/2026): năm phần theo các bước của WF-15 — nghiên cứu và danh sách chọn; bản thảo với kiểm «giữ đúng phạm vi»; hồ sơ quyền, hợp đồng, giá và thù lao; hậu cần sự kiện; đo lường. Lượt bàn giao của brief mở pha thực thi. "
    f"Mã phần một (nghiên cứu và danh sách chọn, migration v2, 6 hàm phép thử, 5/5 đột biến) ở `{CODE}` từ lượt {AT} ngày {DAY}; còn giao diện phần một, các phần hai đến năm, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab. Quyết định thiết kế ở lưu trữ phần B. "
    f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và viết mã phần hai (bản thảo và kiểm «giữ đúng phạm vi»). `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
TAILOLD = re.search(r"Việc kế: viết mã phần một của `AD-60` \(nghiên cứu và danh sách chọn: phép thử cháy trước, migration v2, API\), rồi các phần hai đến năm, trang, tài liệu và đóng ở mức L3 trong lab, rồi AD-59 theo review 8 lần thứ \d+; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi\.", vk)
assert TAILOLD, "tail missing"
c.swap(VK, TAILOLD.group(0),
       f"Việc kế: viết mã phần hai của `AD-60` (bản thảo và kiểm «giữ đúng phạm vi»: phép thử cháy trước, migration v3, API), rồi các phần ba đến năm, trang `#/influence`, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab (mã phần một ở `{CODE}`), rồi AD-59 theo review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi.")
c.replace("| Sàn test |", (
    f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DAY} trên cây sạch `{CODE}` (mã phần một của AD-60: `tests/test_influence_execution.py` 6 hàm, 11 thu thập, 5 đạt, 6 bỏ qua; sổ điều hành của lượt chưa commit khi đo, không ảnh hưởng bộ thử): {COLLECTED} phép thử thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUB} subtest đạt ({SECS} s). So với sàn trước đó ({OLD[1]} đạt, {OLD[2]} bỏ qua): thêm {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua, đều do tệp phép thử mới (5 hàm dùng fixture `api` cho 5 đạt và 5 bỏ qua, 1 hàm chỉ lab cho 1 bỏ qua); không phép thử nào khác đổi trạng thái. Lý do ghi ở trường 11 của phiếu AD-60 ở mục 8. "
    f"Trước đó, lượt {HEAD.group(1)} ngày {HEAD.group(2)} trên cây `{HEAD.group(3)}` ({HEAD.group(4)}"))
kt = c.rows[c._line("| Kiểm thử |")]
trust_text(kt)
KHEAD = re.search(r"Mặc định \d+ phép thử trên SQLite: \d+ đạt, \d+ bỏ qua, 0 lỗi, 0 xfail, \d+ subtest đạt \(lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, cây `[0-9a-f]{7}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19, AD-56, AD-57 và AD-58, nay ở lưu trữ phần E\)\.", kt)
assert KHEAD, kt[:260]
c.swap("| Kiểm thử |", KHEAD.group(0),
       f"Mặc định {COLLECTED} phép thử trên SQLite: {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUB} subtest đạt (lượt {AT} ngày {DAY}, cây `{CODE}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-60 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19, AD-56, AD-57 và AD-58, nay ở lưu trữ phần E).")
fp = c.rows[c._line("| Fingerprint runtime |")]
trust_text(fp)
OLD_FP = re.search(r"fingerprint mới nhất `([0-9a-f]{12})` ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) ", fp)
assert OLD_FP and KEYS[-3][:12] == OLD_FP.group(1), (OLD_FP and OLD_FP.groups(), KEYS[-3][:12])
c.swap("| Fingerprint runtime |", f"fingerprint mới nhất `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}",
       f"fingerprint mới nhất `{FP12}` ghi ở lượt {APPEND_AT} ngày {DAY} sau khi sửa ràng buộc `reason` của migration nháp phần một của AD-60 (`app/influence_execution_models.py`, `migrations/influence/002_execution.sql`), {len(KEYS)} fingerprint trong tệp khóa; trước đó fingerprint `{FP1}` ghi ở lượt {APPEND1} ngày {DAY} sau khi thêm mã phần một của AD-60 (`app/influence_execution.py`, `app/influence_execution_models.py`, `app/main.py`, `migrations/influence/002_execution.sql`, `migrations/apply.py`, `migrations/influence_contract.py`), {len(KEYS) - 1} fingerprint trong tệp khóa lúc đó (2 lần ghi trong lượt); trước đó fingerprint `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}")
c.swap("| Fingerprint runtime |", "206 fingerprint trong tệp khóa; trước đó fingerprint `96f3d6353682`", "206 fingerprint trong tệp khóa lúc đó; trước đó fingerprint `96f3d6353682`")
knext = c.rows[c._line("| Kế tiếp |")]
NEXTOLD = re.search(r"Lượt 92 \(\d\d:\d\d\): mở AD-60 bằng phiếu 15 trường ở mục 8 trước khi viết mã \(sáu quyết định ở phần B, ba nguồn ở phần C, không viết mã\)", knext)
assert NEXTOLD and knext.rstrip().endswith(NEXTOLD.group(0) + " |"), knext[-240:]
c.tail("| Kế tiếp |", NEXTOLD.group(0), NEXTOLD.group(0) + f"; Lượt {RUN} ({AT}): mã phần một của AD-60 (danh sách nghiên cứu và danh sách chọn, quyết định của khách theo digest của nội dung, migration v2, 6 hàm phép thử, 5/5 đột biến, `{CODE}`)")
k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
MIDDLE = "".join((
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` (đang IN_PROGRESS; mã phần một ở `{CODE}`, `influence_versions=[1, 2]`) và viết mã **phần hai: bản thảo và kiểm «giữ đúng phạm vi»** (`influence_drafts`, `influence_draft_revisions`, `influence_scope_checks`). Thứ tự: ",
    f"(1) TRƯỚC khi viết mã: mở ghi chú phản hồi về bảng mới (`feedback/amc-new-table-sqlite-vs-postgres.md`) và về đồng hồ/rollback (`feedback/amc-ordering-clock-and-rollback-expiry.md`); đã có phép thử SQL thô cho mọi ràng buộc dùng `OR` (bài học {LESSON_NO} của lượt {RUN}). ",
    "(2) viết phép thử cháy trước trong `tests/test_influence_execution.py` (bản thảo ba loại `outreach`, `press_release`, `statement` với bản đánh số và digest; phép kiểm bằng quy tắc: mọi đoạn trích trong dấu « » và mọi số liệu phải có nguyên văn trong một bản đang được duyệt của mục brief; kết quả `outside_scope` hoặc `within_scope` chỉ thêm và gắn với số bản và digest của bản thảo; đánh dấu «đã kiểm» chỉ nhận với `within_scope` của đúng digest đó; chéo tenant và chéo khách gửi hai lần có đối chứng; SQL thô; audit nhân viên một và khách không; chèn đối thủ và đột biến từng nhánh `except`; cổng mức 3); ",
    "(3) `migrations/influence/003_drafts.sql` (`amc_acl.influence_versions=[1, 2, 3]`), `migrations/apply.py`, `migrations/influence_contract.py`, cổng của `tests/test_influence.py` và `tests/test_influence_execution.py`, `app/influence_execution_models.py` (GUARDS SQLite), `app/influence_execution.py`, `app/main.py` khi cần; ",
    "(4) đo bề rộng `varchar` bằng script, chạy kiểm kê riêng, chạy SQLite, ghi fingerprint runtime TRƯỚC `auto_lab.py migrate`, chạy PostgreSQL lab (`test_influence_execution.py` + `test_influence.py`), đột biến từng nhánh `except` trên lab, ruff, commit tệp hạng mục rồi chạy bộ mặc định trên cây sạch. ",
    f"Giữ quy định review lần thứ {N['review_no']}: tối đa 700 ký tự ở trường 10 và 500 ký tự ở trường 11 mỗi lượt; đối chiếu trường 10 và trường 11 với tệp phép thử bằng lệnh trước khi viết «Chưa làm»; chỉ ghi «có lỗi» sau khi phép thử đỏ trên mã cũ. ",
    f"Sau phần hai: phần ba hồ sơ thỏa thuận, phần bốn hậu cần sự kiện, phần năm đo lường, rồi giao diện `#/influence` của cả năm phần (hành trình Chromium ở 1440 px, 820 px và 390 px, sáng và tối, bằng bàn phím), tài liệu `docs/INFLUENCE-OPERATIONS.md`, cập nhật dòng MKT-14 và đóng `AD-60` ở mức L3 trong lab; hành trình nghiệm thu đóng của từng phần ở quyết định thứ sáu của hạng mục (lưu trữ phần B). ",
    f"Sau `AD-60`: AD-59 (review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án); `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. Lần review 8 kế (lần thứ {N['next_review_no']}) ở đầu lượt {N['next_review_run']}, lần rà 32 kế ở đầu lượt {N['next_r32']}. ",
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). ",
    f"Bắt đầu bằng: phiếu `{ITEM}` ở mục 8 (trường 6, trường 8, trường 9), `app/influence.py`, `app/influence_execution.py`, `migrations/influence/002_execution.sql` và `migrations/influence_contract.py`, `$W/tmp/r88.py`, `r89.py` và `r93.py` (mẫu lượt viết mã của một hạng mục đã mở). Việc dang: không có mã dở; cây sạch sau commit ghi sổ. ",
    ))
REST = CP[a1:]
SCHEDOLD = re.search(r"Lịch: ứng dụng báo `enabled` \d, `\w+` ở đầu lượt (\d+) và lượt (\d+) \(sau chuỗi 15 lượt 74\.\.88 báo tạm dừng\); tiếp tục kiểm bằng `automation_check\.py` ở đầu lượt (\d+), không tự tạo lịch mới\.", REST)
assert SCHEDOLD and [SCHEDOLD.group(n) for n in (1, 2, 3)] == [str(values[0] - 1), str(values[0]), str(RUN)], (SCHEDOLD and SCHEDOLD.groups())
REST = REST.replace(SCHEDOLD.group(0), (
    f"Lịch: ứng dụng báo `enabled` {EN}, `{ST}` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {N['next_run']}, không tự tạo lịch mới."))
assert REST.count("của PR & Influence ở mức 1,") == 1
REST = REST.replace("của PR & Influence ở mức 1,", "của PR & Influence ở mức 2,")
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST
print(c.write())
if not DRY:
    (W / "logs" / "run-tally.folded").write_text(f"{len(tally_lines)}\n", encoding="utf-8")
    facts = {
        "run": RUN, "at": AT, "day": DAY, "item": ITEM, "code": CODE, "prev": PREV, "lock": LOCKFULL,
        "calls": CALLS, "app": APPF["app"], "counters_before": values, "counters_after": NEW_COUNTERS,
        "review": N, "default": D, "collected": COLLECTED, "subtests": SUB, "red": RED, "sqlite": SQ, "lab": LAB,
        "mutations": MUTS, "mutations_killed": 5, "widths": 27, "code_counts": INV, "fingerprint": FP12, "fingerprint_first": FP1,
        "fingerprint_before": KEYS[-3][:12], "fingerprint_count": len(KEYS), "append_at": APPEND_AT, "append1": APPEND1,
        "items": {"total": len(items), "done": DONE, "tally": dict(tally)}, "gap": GAP, "prev_release": PREV_RELEASE,
        "grown": GROWN, "files": sorted(FILES), "insertions": ADDED, "lines_read": LINES_READ, "lines_nonempty": NONEMPTY, "crossed": CROSSED,
        "hold_minutes": HOLD_MIN, "tally_delta": tally_delta,
    }
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts-93.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")
