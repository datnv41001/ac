"""Run 61: close milestone M3 and item AD-05. The M3 sheet was opened in the ledger before the work (r61_brief.py); this script
(1) checks the five criteria against evidence, (2) counts the charter in the repo, (3) writes the eight-question report in archive
part A above the M1 report, (4) moves both sheets to archive part E, (5) marks AD-05 DONE, adds AD-55 and AD-56, rewrites the
rows of sections 0, 7, 9, 11, 12, adds the closing paragraph of the matrix and one line of the roadmap. Every number comes from a
file, a log, Git or the ledger row it replaces; nothing under app/, migrations/ or catalog/ is changed.
Usage: r61.py <repo> <W> [--dry]"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

DRY = "--dry" in sys.argv[3:]
BRIEF_AD05 = "### AD-05 · Viết phép thử âm còn thiếu theo ma trận của AD-04, sửa lỗi lộ ra"
BRIEF_M3 = "### M3 · Chốt milestone M3: báo cáo tám câu, đối chiếu điều lệ"
HEAD_CODE, PREFIX, BASE = "8b1e962", "AD-05ap", "5e29ead"
c = Closing(repo, W, DRY, "r61")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"), day_parts=[int(part) for part in datetime.now().strftime("%d/%m/%Y").split("/")])
EVIDENCE = W / "evidence" / "M3"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout


def d1(value):
    return f"{value:.1f}".replace(".", ",")


def words(value):
    """A count in words, lower case (12 → «mười hai», 61 → «sáu mươi mốt»)."""
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


def trust_text(*lines):
    """Numbers of lines that are moved unchanged may stay."""
    for line in lines:
        c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(line))


def trust(prefix):
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[c._line(prefix)]))


def lines_of(path):
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")


# --- facts ----------------------------------------------------------------------------------------------------------------------------------
H = c.head()
assert H["head"] == HEAD_CODE and H["backup"] == "e0f0b61", H
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
assert CALLS["calls"] == {"before": 0, "after": 0, "used": 0}, CALLS
APP = c.automation(f"{PREFIX}-automation-check.log")
charter = json.loads((EVIDENCE / "charter-count.json").read_text(encoding="utf-8"))
policies = json.loads((EVIDENCE / "clients-policies.json").read_text(encoding="utf-8"))
MODULES = charter["documents"]["AMC-WORK-BREAKDOWN.md"]["module_codes"]
assert MODULES == charter["documents"]["PRODUCT_SPEC_V1.md"]["module_codes"] == 49, charter["documents"]
CH = c.fact(modules=MODULES, roles=charter["roles"], roles_so=charter["roles_by_status"]["specification_only"], workflows=charter["workflows"], workflows_so=charter["workflows_by_status"]["specification_only"])
assert (CH["roles"], CH["roles_so"], CH["workflows"], CH["workflows_so"]) == (37, 37, 24, 24), CH
mi = lines_of(repo / "docs" / "AMC-MASTER-INSTRUCTIONS.md")
f0, g0, h0, i0 = (next(n for n, line in enumerate(mi) if line.startswith(start)) for start in ("## F. Phạm vi", "## G. Phát triển", "## H. Hệ thống", "## I. Trải nghiệm"))
groups = [line for line in mi[f0:g0] if line.startswith("| ") and not line.startswith("| Nhóm nghiệp vụ")]
journeys = [line for line in mi[g0:h0] if re.match(r"^\d+\. ", line)]
bench = [line for line in mi[h0:i0] if "tiêu chí của AMC AI Capability Benchmark" in line]
assert len(bench) == 1, len(bench)
criteria = bench[0].split("Benchmark:")[1].split(". Kiểm kê")[0].count(";") + 1


def mentions(folder):
    return sum(1 for path in (repo / folder).rglob("*.py") if "webhook" in path.read_bytes().decode("utf-8", errors="replace").lower())


MI = c.fact(groups=len(groups), journeys=len(journeys), criteria=criteria, webhook_app=mentions("app"), webhook_tests=mentions("tests"))
assert [MI[k] for k in ("groups", "journeys", "criteria", "webhook_app", "webhook_tests")] == [18, 10, 21, 0, 0], MI
scoped = [p for p in policies["policies"] if p["table"] == "clients" and p["policy"] == "scoped_read"]
assert dict((t, r) for t, r in policies["rowsecurity"])["clients"] is True and len(scoped) == 1 and scoped[0]["command"] == "SELECT" and "amc_acl.client_scope(" in scoped[0]["using"], policies
POLICY_TABLES = sorted({p["table"] for p in policies["policies"]})
assert POLICY_TABLES == ["clients", "memberships"] and len(policies["policies"]) == 9, (POLICY_TABLES, len(policies["policies"]))
MATRIX = repo / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
mlines = lines_of(MATRIX)
head = next(n for n, line in enumerate(mlines) if line.startswith("| Lượt | Commit |"))
table = []
for line in mlines[head + 2:]:
    if not line.startswith("| "):
        break
    table.append(line)
LINE = re.compile(r"^\| (\d+) \| (`[0-9a-f]{7}`[^|]*) \| (\d) \| (.+?) \| ([^|]+?) \| ([^|]+?) \| ")
MATRIX_END = next(n for n, line in enumerate(mlines) if line == "## Kiểm lại")
section = mlines[head + 2:MATRIX_END]
table = [line for line in section if LINE.match(line)]
stray = [line for line in section if line.startswith("| ") and not LINE.match(line) and not line.startswith(("|---", "| Lượt | Commit |"))]
assert table and not stray, [line[:60] for line in stray]
added = [m for m in (LINE.match(line) for line in table) if m]
paragraphs = [line for line in section if line.strip() and not line.startswith("| ")]
MX = c.fact(matrix_lines=len(mlines) - 1, matrix_rows=len(added), matrix_tests=len({name for m in added for name in re.findall(r"`([^`]+)`", m.group(4))}), matrix_runs=len({m.group(1) for m in added}),
           lab_only=sum(m.group(5).strip().startswith("bỏ qua") for m in added), pg_plain=sum(m.group(6).strip().startswith("đạt") for m in added),
           pg_unmeasured=sum(m.group(6).strip() == "như trên" or "chưa đo riêng" in m.group(6) for m in added), pg_none=sum(m.group(6).strip() == "—" for m in added),
           per_row=dict(Counter(m.group(3) for m in added)), rows_tested=sorted({int(m.group(3)) for m in added}))
assert (MX["matrix_rows"], MX["lab_only"], MX["pg_plain"], MX["pg_unmeasured"], MX["pg_none"], MX["matrix_runs"]) == (43, 7, 40, 2, 1, 25), MX
assert MX["pg_plain"] + MX["pg_unmeasured"] + MX["pg_none"] == MX["matrix_rows"] and paragraphs and paragraphs[-1].startswith("Dòng 7 và dòng 2 sau lượt 60"), (MX, paragraphs[-1][:40] if paragraphs else None)
TEST_DEF = re.compile(r"\bdef (test_[A-Za-z0-9_]+)")


def test_names(ref):
    return set(TEST_DEF.findall(git("grep", "-h", "-E", r"^[[:space:]]*(async )?def test_", ref, "--", "tests")))


names_base, names_head = test_names(BASE), test_names("HEAD")
assert names_head and not names_base - names_head, sorted(names_base - names_head)[:5]
existed = set(git("ls-tree", "-r", "--name-only", BASE, "--", "tests").split())
status_lines = git("log", "--format=", "--name-status", f"{BASE}..HEAD", "--", "tests").splitlines()
modified = sorted({line.split("\t")[1] for line in status_lines if line.startswith("M\t")} & existed)
born_changes = [line for line in status_lines if line.startswith("M\t") and line.split("\t")[1] not in existed]
numstat = [line.split("\t") for line in git("diff", "--numstat", f"{BASE}..HEAD", "--", *modified).splitlines()]
removed = [line[1:] for line in git("diff", "-U0", f"{BASE}..HEAD", "--", *modified).splitlines() if line.startswith("-") and not line.startswith("---")]
C5 = c.fact(tests_at_base=len(names_base), tests_at_head=len(names_head), tests_removed=len(names_base - names_head), tests_added=len(names_head - names_base), files_gone=len(git("diff", "--name-only", "--diff-filter=DR", f"{BASE}..HEAD", "--", "tests").split()),
            pre_files=len(modified), pre_added=sum(int(a) for a, _, _ in numstat), pre_removed=len(removed), pre_blank_removed=sum(1 for line in removed if not line.strip()),
            pre_assert_removed=sum(1 for line in removed if "assert" in line), born_files=len({line.split("\t")[1] for line in born_changes}), born_changes=len(born_changes))
assert C5["files_gone"] == 0 and len(numstat) == len(modified) and C5["pre_assert_removed"] == 0 and C5["pre_removed"] == 9, C5
assert (C5["born_files"], C5["born_changes"]) == (6, 8), C5
TOLERANCE = "coi kết nối bị ngắt ở server thật là một câu trả lời không lộ gì"
assert sum(TOLERANCE in line for line in c.arows) == 1 and "tests/test_error_response_hygiene.py" in git("show", "--format=", "--name-only", "4c30f0e"), "the recorded conditional tolerance of the row 8 test"
EXC = c.fact(exception_code="4c30f0e", exception_at="00:46", exception_day="12/12/2026", exception_item="AD-53")
CODE_PATHS = ("app", "migrations", "catalog", "tests", "scripts")
commits = git("log", "--format=%h", f"{BASE}..HEAD").split()
TOUCH = {path: git("log", "--format=%h", f"{BASE}..HEAD", "--", path).split() for path in CODE_PATHS}
RECORDS = [h for h in commits if all(h not in TOUCH[path] for path in CODE_PATHS)]
G = c.fact(commits=len(commits), commits_tests=len(TOUCH["tests"]), commits_app=len(TOUCH["app"]), commits_migrations=len(TOUCH["migrations"]), commits_catalog=len(TOUCH["catalog"]),
           commits_scripts=len(TOUCH["scripts"]), commits_records=len(RECORDS), base=BASE, first=commits[-1])
assert commits[-1] == "078a5fd" and BASE not in commits and len(RECORDS) == len(commits) - len({h for path in CODE_PATHS for h in TOUCH[path]})
LOCK_NUMSTAT = [line.split("\t") for line in git("show", "--format=", "--numstat", "8b83601", "--", "migrations", "catalog").splitlines()]
assert TOUCH["catalog"] == [] and TOUCH["migrations"] == ["8b83601"] and TOUCH["scripts"] == ["a6c6d2d"] and len(LOCK_NUMSTAT) == 1, (TOUCH["migrations"], LOCK_NUMSTAT)
assert LOCK_NUMSTAT[0][2] == "migrations/registry-runtime.lock.json" and LOCK_NUMSTAT[0][1] == "0", LOCK_NUMSTAT
c.fact(lock_added=int(LOCK_NUMSTAT[0][0]))


def show(ref):
    return git("show", "--format=", "--name-only", ref).split()


assert "tests/test_registry.py" in show("11f7bd4") and "tests/test_c3_clarification.py" in show("10794b3") and "tests/test_registry.py" not in show("10794b3")
J = re.compile(r"^\| (\d{4})-(\d\d)-(\d\d), (\d\d):(\d\d) đến (\d\d):(\d\d)")
minutes, jrows = 0, 0
for line in c.arows:
    cells = line.split(" | ")
    if len(cells) > 2 and cells[1] in ("AD-05", "AD-04") and J.match(line):
        m = J.match(line)
        start, end = int(m.group(4)) * 60 + int(m.group(5)), int(m.group(6)) * 60 + int(m.group(7))
        minutes += end - start if end >= start else end + 1440 - start
        jrows += 1
JR = c.fact(journal_rows=jrows, journal_minutes=minutes, journal_minutes_text=f"{minutes:,}".replace(",", " "))
items = [r for r in c.rows if re.match(r"\| AD-\d\d \| ", r)]
DONE = sum(r.rstrip().endswith("| DONE |") for r in items)
assert (len(items), DONE) == (55, 13), (len(items), DONE)
values = [int([r for r in c.rows if r.startswith(f"| {label} |")][0].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [60, 60, 0, 12, 2, 27], values
started = re.search(r"started=\S+T(\d\d:\d\d):\d\d", (W / "logs" / f"{PREFIX}-lock.txt").read_text(encoding="utf-8")).group(1)
floor_row = c.rows[c._line("| Sàn test |")]
floor = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \([^()]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", floor_row)
assert floor, floor_row[:200]
FLOOR = (floor.group(3), int(floor.group(4)), int(floor.group(5)), int(floor.group(6)), int(floor.group(7)))
c.fact(floor_at=floor.group(1), floor_day=floor.group(2), floor_code=FLOOR[0], floor_numbers=list(FLOOR[1:]))
pg = re.search(r"lược đồ \d+ \(lượt (\d\d:\d\d), cây mã `([0-9a-f]{7,40})`\): (\d+) đạt, (\d+) lỗi thuộc AD-44", c.rows[c._line("| Kiểm thử |")])
assert pg, c.rows[c._line("| Kiểm thử |")][:400]
risk = c.rows[c._line("| Bộ test đầy đủ trên PostgreSQL mất khoảng")]
PG_MINUTES = int(re.search(r"mất khoảng (\d+) phút", risk).group(1))
c.tally_folded()
N = c.fact(run=61, next_run=62, review8_run=66, review32_run=65, review_no=7, next_review_no=8, limit_runs=3, items=57, items_done=14, items_open=40, items_blocked=3, items_active=0,
           pg_known_failed=int(pg.group(4)), pg_known_passed=int(pg.group(3)), pg_at=pg.group(1), pg_code=pg.group(2), pg_minutes=PG_MINUTES, rank=4, criteria=5, row3_reason=5, statuses=[404, 409, 422],
           policy_rows=len(policies["policies"]), names=("PRODUCT_SPEC_V1", "AD-05ap", "AMC_TEST_PG=1", "/v1/", "r60.py", "r58.py", "r60_matrix.py", "G-7", "G-8", "G-9"))
assert (N["pg_known_failed"], N["pg_known_passed"], PG_MINUTES) == (3, 944, 43), (N["pg_known_failed"], N["pg_known_passed"], PG_MINUTES)
assert (words(N["run"]), words(values[3])) == ("sáu mươi mốt", "mười hai"), (words(N["run"]), words(values[3]))

# --- the two sheets leave section 8 ---------------------------------------------------------------------------------------------------------
h05, hM3, e = c._line(BRIEF_AD05), c._line(BRIEF_M3), c._line("## 9. Milestone hiện tại và tiêu chí")
assert h05 < hM3 < e and c.rows[h05 - 1] == "" and c.rows[hM3 - 1] == "" and c.rows[hM3 - 2] == "", (h05, hM3, e)
sheet05 = list(c.rows[h05:hM3])
while sheet05 and sheet05[-1] == "":
    sheet05.pop()
sheetM3 = list(c.rows[hM3:e])
assert len(sheet05) == 21 and sheet05[6].startswith("| 1. Task ID") and sheet05[-1].startswith("| 15. Stop"), sheet05[:3]
assert len(sheetM3) == 23 and sheetM3[2].startswith("Lập phiếu lúc") and sheetM3[17].startswith("| 10. Acceptance criteria") and sheetM3[-1].startswith("| 15. Stop"), sheetM3[:3]
trust_text(*sheet05, *sheetM3)
del c.rows[h05:e]
assert c.rows[h05 - 1] == "" and c.rows[h05].startswith("## 9.") and c.rows[h05 - 2].startswith("| 15. Stop"), (c.rows[h05 - 2][:30], c.rows[h05][:30])

# --- section 7: AD-05 DONE, two new items --------------------------------------------------------------------------------------------------
trust("| AD-05 |")
MISATTRIBUTED = "dòng 7 trên đường có registry binding và chiều ngược của duyệt đơn giá có phép thử (`10794b3`)"
c.swap("| AD-05 |", MISATTRIBUTED, "dòng 7 trên đường có registry binding có phép thử (`11f7bd4`) và chiều ngược của duyệt đơn giá có phép thử (`10794b3`)")
c.swap("| AD-05 |", "(`a6c6d2d`) | IN_PROGRESS |",
       f"(`a6c6d2d`); đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY['day']}: bảy trong chín dòng thiếu có phép thử, hai dòng còn phần đóng bằng lý do (AD-56, AD-52), chi tiết và thách thức phản biện ở lưu trữ phần E | DONE |")
ITEMS = [
    f"| AD-55 | {N['rank']} · Chạy lại bộ mặc định có nhánh PostgreSQL đầy đủ (`AMC_TEST_PG=1`) trên cây sau M3 ở lược đồ 27, ghi số đo vào mục 0 và lưu trữ phần D | Số đạt, lỗi, bỏ qua, thời gian và commit đo của bộ đầy đủ ghi ở mục 0; ba phép thử đã biết của AD-44 nêu kèm nguyên nhân; mọi lỗi mới có hạng mục ở mục 7 hoặc dòng ở mục 11 kèm mức độ. Mở ở lượt {N['run']} khi chốt M3: bộ đầy đủ lần cuối chạy lúc {N['pg_at']} ngày 11/12/2026 ({N['pg_known_passed']} đạt, {N['pg_known_failed']} lỗi đã biết, cây `{N['pg_code']}`), trước các phép thử lab của AD-05 | OPEN |",
    f"| AD-56 | {N['rank']} · Bộ nhận webhook đầu tiên theo điều lệ (`docs/PRODUCT_SPEC_V1.md`: tuyến `POST /v1/webhooks/` có xác minh chữ ký, idempotency nghiêm ngặt) trong sandbox, cùng phép thử âm của dòng 5: webhook lỗi hoặc phát lại không nhân đôi chi tiêu quảng cáo, đăng bài, thư hay hóa đơn | Một bộ nhận cho một provider thử, không kết nối nền tảng thật; phép thử âm của dòng 5 đạt trên SQLite và PostgreSQL lab và ghi trong ma trận; thiết kế ghi ở lưu trữ phần B. Làm cùng module tích hợp có webhook, sau AD-09. Mở ở lượt {N['run']} khi chốt M3: dòng 5 của ma trận chưa có phép thử và mã dưới `app/` cũng như phép thử chưa nhắc webhook ({MI['webhook_app']} và {MI['webhook_tests']} tệp, đọc ở lượt này) | OPEN |",
]
for row in ITEMS:
    assert row.count(" | ") == 3 and row.endswith("| OPEN |"), row[:40]
c.after("| AD-54 |", ITEMS)
c.items(N["items"], N["items_done"])
tally = Counter(r.rstrip().rsplit("|", 2)[-2].strip() for r in c.rows if re.match(r"\| AD-\d\d \| ", r))
assert (sum(tally.values()), tally["DONE"], tally["OPEN"], tally["BLOCKED-OWNER"], tally["IN_PROGRESS"]) == (N["items"], N["items_done"], N["items_open"], N["items_blocked"], N["items_active"]), tally
c.swap("| Kiểm thử |", "trường 11 của phiếu AD-05)", "trường 11 của phiếu AD-05, nay ở lưu trữ phần E)")

# --- section 9: the AD-05 bullet and the closing line -----------------------------------------------------------------------------------------
AD05_BULLET = (f"- AD-05: viết phép thử âm còn thiếu, sửa lỗi lộ ra. Đạt ở lượt định kỳ {AT} ngày {DAY['day']}, mức L3 trong lab: bảy trong chín dòng thiếu có phép thử; hai dòng còn phần đóng bằng lý do (dòng 5: AD-56; trường hợp tenant tạm ngưng của dòng 6: AD-52); "
               f"ma trận thêm {MX['matrix_rows']} dòng cho {MX['matrix_tests']} phép thử trong {MX['matrix_runs']} lượt có ghi dòng ({MX['lab_only']} dòng chỉ có nhánh PostgreSQL lab, chạy riêng trên lab, từng tệp); số hàm phép thử trong `tests/` tăng từ {C5['tests_at_base']} trước M3 lên {C5['tests_at_head']} (gồm cả phép thử của hạng mục khác). "
               "Một lỗi lộ ra của sản phẩm đã sửa (`8b83601`: engine ẩn tham số trong văn bản lỗi cơ sở dữ liệu). Tiêu chí (5) đo bằng Git ở lượt đóng: không hàm phép thử nào mất, không tệp phép thử nào bị xóa hay đổi tên, không dòng khẳng định nào bị bỏ trong các tệp có từ trước; "
               f"một ngoại lệ đã ghi từ lượt {EXC['exception_at']} ngày {EXC['exception_day']} (`{EXC['exception_code']}`, {EXC['exception_item']}): phép thử dòng 8 coi kết nối bị ngắt ở server thật của lab là một câu trả lời không lộ gì và gửi lại một lần, nên ở chính những lần đó phép thử không kiểm thân phản hồi. "
               "Chi tiết và thách thức phản biện ở lưu trữ phần E.")
CLOSING = (f"**M3 chốt lúc {AT} ngày {DAY['day']} ở mức L3 trong phòng lab. Cách đọc: M3 là khối tiêu chí bảo mật ở trên (AD-04, AD-05); bốn module trong sandbox (AD-06 đến AD-09) là giai đoạn kế tiếp, như lần rà 32 đã ghi; cách đọc này ghi ở lưu trữ phần B kèm phương án đã loại.** "
           f"Năm tiêu chí có bằng chứng; tiêu chí (5) đạt kèm một ngoại lệ đã ghi từ lượt {EXC['exception_at']} ngày {EXC['exception_day']} (phép thử dòng 8 chấp nhận kết nối bị ngắt ở server thật của lab, {EXC['exception_item']}); nếu chủ dự án không chấp nhận ngoại lệ đó thì M3 mở lại qua {EXC['exception_item']}. "
           "Phần còn thiếu có hạng mục: dòng 5 chờ bộ nhận webhook đầu tiên (AD-56), trường hợp tenant tạm ngưng của dòng 6 chờ AD-52. Báo cáo tám câu ở lưu trữ phần A. "
           "Việc còn lại: AD-55 (chạy lại bộ mặc định có nhánh PostgreSQL đầy đủ trên cây sau M3), AD-14 đến AD-19. Từ lúc chốt, việc hiện tại là AD-55, rồi AD-06.")
c.after("- AD-04: đối chiếu tám phép thử âm bắt buộc", ["", AD05_BULLET, "", CLOSING])

# --- sections 0, 11 and 12: one change per row ---------------------------------------------------------------------------------------------
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | Không còn hạng mục IN_PROGRESS: AD-05 đóng và M3 chốt ở mức L3 trong lab ở lượt {AT} ngày {DAY['day']} (báo cáo tám câu ở lưu trữ phần A). Lượt kế lấy khóa với mã `AD-55`: chạy lại bộ mặc định có nhánh PostgreSQL đầy đủ trên cây sau M3, rồi `AD-06` (bốn module trong sandbox). `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
c.replace("| Việc kế |",
          "| Việc kế | Sau M3, theo thứ tự bảng mục 7: `AD-55` (một lượt dài): chạy lại bộ mặc định có nhánh PostgreSQL đầy đủ (`AMC_TEST_PG=1`) trên cây sau M3 ở lược đồ 27, ghi số đo vào dòng «Sàn test», lưu trữ phần D và `$W/evidence/AD-55/`; lỗi mới thì ghi ở mục 11 kèm nguyên nhân và hạng mục, ba phép thử đã biết của AD-44 không tính là lỗi mới. "
          "Rồi bốn module trong sandbox: `AD-06`, `AD-07`, `AD-08`, `AD-09` (mỗi module: migration có RLS, API, test âm liên tenant và brand, giao diện cho đúng người nhận, tài liệu; lập phiếu ở mục 8 trước khi làm). `AD-56` (bộ nhận webhook đầu tiên và phép thử dòng 5) làm cùng module tích hợp có webhook. "
          f"Review quản trị lần thứ {N['next_review_no']} mở ở lượt {N['review8_run']}, lần rà 32 kế tiếp ở lượt {N['review32_run']}. Khâu chốt giữ nguyên: một script mỗi lượt dùng lớp `Closing` của `$W/tmp/run_close.py` (mẫu: `$W/tmp/r60.py` cho lượt có phép thử, `$W/tmp/r{N['run']}.py` cho lượt đóng hạng mục hay milestone, `$W/tmp/r58.py` cho lượt review); ma trận ghi bằng script riêng giữ CRLF (`$W/tmp/r60_matrix.py`); "
          "đột biến trong bộ nhớ bằng `$W/tmp/probe_mutate.py` (khóa `arguments` cho fixture `api` tham số hóa), còn xanh thì đọc tệp vết rồi ghi «lớp khác giữ»; với fixture `pool`: thăm dò trước khi `drain()` ở lần đầu của một lab mới, câu trả lời của mô hình giả phải đúng tập khóa của hợp đồng, một nốt bị từ chối cần đặt lại `ready_at` ở cả hai bảng; "
          "bộ mặc định đỏ ở chỗ lượt không đụng tới thì tái lập điều kiện ranh giới rồi sửa gốc, không chạy lại để lấy xanh; chạy `--dry` và đọc bản xem trước rồi mới ghi; sáu bộ đếm của mục 0 lấy bằng script từ dòng của lượt trước rồi cộng một; nhãn giờ và ngày lấy từ giờ ghi thật; một câu mô tả mỗi lượt, ở bảng lượt của lưu trữ. "
          "Lab: nếu máy khởi động lại giữa hai lượt thì đầu lượt phải `up` rồi `migrate`. Không bao giờ để lệnh `env` đứng một mình trên một dòng. Chờ chủ dự án: XD-02, AD-49, AD-50, AD-51, AD-52, AD-35 (hai brief, cách đọc câu cổng), đề xuất G-7, G-8 và G-9. Kế thừa: AD-39 đến AD-45; `tests/check_*` với lược đồ 27 (AD-41); thứ tự nâng cấp (AD-45). |")
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ 2026-12-13, {started} đến {AT}: đóng M3 và AD-05 ở mức L3 trong lab (không gọi mô hình, không đổi mã). Lập phiếu M3 trước khi làm (`{HEAD_CODE}`); đối chiếu điều lệ bằng đếm trong repo ({CH['modules']} module, {CH['roles']} vai trò, {CH['workflows']} workflow; {MI['groups']} nhóm nghiệp vụ, {MI['journeys']} hành trình, {MI['criteria']} tiêu chí năng lực AI) và đọc chính sách dòng của bảng `clients` trên lab; báo cáo tám câu ở lưu trữ phần A; hai phiếu chuyển sang phần E; thêm AD-55 và AD-56. "
          f"Bộ mặc định không chạy lại vì không đổi mã (sàn gần nhất: cây `{FLOOR[0]}`, {FLOOR[1]} thu thập, {FLOOR[2]} đạt, {FLOOR[3]} bỏ qua, 0 lỗi) |")
c.replace("| Lịch |",
          f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất 13/12/2026 lúc {APP['app']['checked']}). Ứng dụng báo `enabled` {APP['app']['enabled']}, trạng thái `{APP['app']['status']}`. {words(N['run']).capitalize()} lượt định kỳ có tiến triển tính đến lượt này; "
          f"{words(values[3])} lượt không có khóa; review 8 gần nhất ở đầu lượt 23:07 ngày 12/12/2026 (lần thứ {N['review_no']}), lần thứ {N['next_review_no']} mở ở lượt {N['review8_run']}; lần rà 32 gần nhất ở đầu lượt 10:23 ngày 12/12/2026 |")
c.counters(values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1, f"Sau review quản trị lần thứ {N['review_no']}; review gần nhất ở đầu lượt 23:07 ngày 12/12/2026")
trust("| Milestone |")
c.swap("| Milestone |", "M3 · bảo mật bắt buộc đang làm:",
       f"M3 · bảo mật bắt buộc đã chốt ở L3 trong lab lúc {AT} ngày {DAY['day']} (báo cáo tám câu ở lưu trữ phần A; phần còn thiếu có hạng mục AD-56, AD-52):")
c.swap("| Milestone |", "`AD-05` đang làm (mục 9;", f"`AD-05` đóng ở mức L3 trong lab ở lượt {AT} (mục 9;")
trust("| Kế tiếp |")
OLD_OPEN = "M3: AD-05 tiếp tục (dòng 3 hết phần thiếu từ lượt 56, bốn đường duyệt còn lại của dòng 2 và chiều ngược của duyệt đơn giá có phép thử từ lượt 57 và lượt 60, dòng 4 và dòng 7 có phép thử trên đường có registry binding từ lượt 59 và lượt 60; còn báo cáo đóng M3 theo mục 9 ở lượt 61)"
c.swap("| Kế tiếp |", OLD_OPEN,
       f"Sau M3, chốt lúc {AT} ngày {DAY['day']}: AD-55 (chạy lại bộ mặc định có nhánh PostgreSQL đầy đủ trên cây sau M3), rồi AD-06 đến AD-09 (bốn module trong sandbox), rồi AD-56 (bộ nhận webhook đầu tiên và phép thử dòng 5); "
       "AD-05 đã đóng ở mức L3 trong lab (dòng 3 hết phần thiếu từ lượt 56, bốn đường duyệt còn lại của dòng 2 và chiều ngược của duyệt đơn giá có phép thử từ lượt 57 và lượt 60, dòng 4 và dòng 7 có phép thử trên đường có registry binding từ lượt 59 và lượt 60)")
LIST_OLD = "chiều ngược của duyệt đơn giá có phép thử trong `tests/test_c3_clarification.py`::test_the_other_clients_reviewer_cannot_approve_the_unit_correction (`10794b3`)"
c.swap("| Kế tiếp |", LIST_OLD, f"{LIST_OLD}; Lượt {N['run']} ({AT}): đóng M3 và AD-05 ở mức L3 trong lab, thêm AD-55 và AD-56")
trust("| Chín dòng thiếu của ma trận")
OLD_BLOCKER = "Chín dòng thiếu của ma trận chưa đóng hết (AD-05, `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`): dòng 8 hết phần thiếu"
NEW_BLOCKER = "Hai dòng của ma trận còn phần chưa có phép thử, đóng bằng lý do khi đóng AD-05"
c.swap("| Chín dòng thiếu của ma trận", OLD_BLOCKER,
       f"{NEW_BLOCKER} (lượt {AT} ngày {DAY['day']}; `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`): dòng 5 chờ bộ nhận webhook đầu tiên (AD-56) và trường hợp tenant tạm ngưng của dòng 6 chờ AD-52; bảy dòng còn lại có phép thử. Lịch sử của dòng này: dòng 8 hết phần thiếu")
c.swap(f"| {NEW_BLOCKER}", "Vòng tự động (AD-05); chủ dự án quyết AD-52", "Vòng tự động (AD-56); chủ dự án quyết AD-52")
c.swap(f"| {NEW_BLOCKER}", "; trước đó nó mô tả trạng thái từ lượt 00:22 ngày 12/12/2026",
       f"; AD-05 đóng ở lượt {N['run']} ({AT} ngày {DAY['day']}); trước đó nó mô tả trạng thái từ lượt 00:22 ngày 12/12/2026")
c.swap("| Bộ test đầy đủ trên PostgreSQL mất khoảng", "| Chấp nhận có ghi chú |", "| Chấp nhận có ghi chú; chạy lại sau khi chốt M3 (AD-55) |")
c.tail("| Server thật của lab đóng một số kết nối thay vì trả 500 khi một yêu cầu có thân", "Mở từ lượt 00:46 ngày 12/12/2026",
       f"Mở từ lượt 00:46 ngày 12/12/2026; khi chốt M3 (lượt {AT} ngày {DAY['day']}) ghi chỗ chấp nhận kết nối bị ngắt của phép thử dòng 8 (`{EXC['exception_code']}`) là ngoại lệ của tiêu chí (5): đóng AD-53 thì phép thử đó phải hết chỗ chấp nhận")
c.swap("| Giai đoạn |", "hiện tại M3 bảo mật bắt buộc;", f"M3 bảo mật bắt buộc đã chốt ở L3 trong lab lúc {AT} ngày {DAY['day']}; hiện tại AD-55 rồi bốn module trong sandbox (AD-06 đến AD-09);")
c.replace("| Hạng mục của vòng tự động |",
          f"| Hạng mục của vòng tự động | {N['items']} hạng mục (AD-00 đến AD-56): DONE {N['items_done']}, OPEN {N['items_open']}, IN_PROGRESS {N['items_active']}, BLOCKED {N['items_blocked']} (AD-35, AD-49, AD-50; chờ chủ dự án) |")
c.pipe("| Giá trị đang tạo |", "Tám dạng tấn công hoặc sự cố bắt buộc có bộ phép thử giữ chân trên mã hiện có, trừ phần còn thiếu của hai dòng đã có hạng mục")
c.replace("**Checkpoint cho lượt kế (ghi lúc",
          f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY['day']}).** Việc ưu tiên: `AD-55`, chạy lại bộ mặc định có nhánh PostgreSQL đầy đủ (`AMC_TEST_PG=1`) trên cây sau M3 ở lược đồ 27; khóa lượt kế lấy bằng mã `AD-55`. Lượt kế không mở đầu bằng review (lần thứ {N['next_review_no']} mở ở lượt {N['review8_run']}). "
          f"Bắt đầu bằng: dòng «Việc kế», lệnh ở mục 2 và mục 5 của sổ (nạp tệp môi trường của lab trong ngoặc đơn, `export AMC_TEST_PG=1 PYTHONPATH=.`, chạy `pytest -q` không có `--tb` dài để vết lỗi không in giá trị của fixture); lần chạy đầy đủ mất khoảng {N['pg_minutes']} phút (dòng rủi ro ở mục 11; lần gần nhất lúc {N['pg_at']} ngày 11/12/2026), chạy ở chế độ nền rồi chờ; lập phiếu AD-55 ở mục 8 trước khi chạy. "
          f"Việc dang: M3 đã chốt, AD-05 đã đóng (phiếu ở lưu trữ phần E, báo cáo ở phần A); cây sạch sau commit ghi sổ. Khâu chốt: `$W/tmp/r{N['run']}.py` là mẫu cho lượt đóng hạng mục hay milestone (phiếu lập trước khi làm bằng một script riêng rồi commit, chuyển phiếu sang phần E khi đóng, báo cáo tám câu đặt trên báo cáo M1 ở phần A); "
          "lỗi mới của bộ đầy đủ ghi ở mục 11 kèm nguyên nhân và hạng mục, ba phép thử đã biết của AD-44 không tính là lỗi mới; chạy `--dry` và đọc bản xem trước rồi mới ghi; sáu bộ đếm của mục 0 lấy bằng script từ dòng của lượt trước rồi cộng một; nhãn giờ và ngày lấy từ giờ ghi thật. "
          "Lab: `amc-auto-pg` đang chạy (lược đồ 27), `amc-auto-model` không chạy; nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. Cảnh báo giữ lại: không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm cả giá trị mật. Fingerprint runtime `APPROVED`. "
          "Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")

# --- archive part A: the eight-question report, the run row, the decision ------------------------------------------------------------------
S = N["statuses"]
REPORT = [
    f"**Báo cáo đóng milestone M3 · chốt lúc {AT} ngày {DAY['day']} · mức L3 trong phòng lab, chưa nghiệm thu nghiệp vụ (L4).**",
    "",
    "Phạm vi đo: tám dạng tấn công hoặc sự cố bắt buộc ở `docs/SECURITY_AND_GA_BLOCKERS.md`, đo trên mã hiện có của repo bằng pytest trên SQLite và PostgreSQL lab; ma trận ở `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`. Mỗi câu dẫn bằng chứng hoặc ghi «chưa đo». Toàn bộ do một mô hình, một phiên tạo và tự kiểm; chưa có reviewer độc lập.",
    "",
    f"**1. Người dùng nào được hưởng lợi?** Chưa có người dùng thật nào được hỏi hay hưởng lợi: chưa đo. Người mà các phép thử bảo vệ là người của một tenant doanh nghiệp hoặc agency: mỗi phép thử âm giữ chân một đường người này đọc, ghi hoặc duyệt thay người khác. Đây là bằng chứng về khả năng kiểm ({MX['matrix_tests']} phép thử được dẫn trong {MX['matrix_rows']} dòng của ma trận), không phải bằng chứng về giá trị đã đến tay người dùng.",
    "",
    "**2. Họ có thể giao công việc gì cho AMC?** Không thêm việc nào: M3 không thêm năng lực cho sản phẩm. Việc khách có thể giao vẫn là việc đã chứng minh ở M1, trong lab: tạo một tài liệu Strategy từ một kế hoạch campaign đã duyệt.",
    "",
    f"**3. AMC thực hiện công việc đó như thế nào?** Mã sản phẩm gần như không đổi: {G['commits']} commit của M3 (sau `{G['base']}`, commit cuối đóng AD-36 lúc 00:10 ngày 12/12/2026; mở bằng `{G['first']}`), trong đó {G['commits_app']} commit chạm `app/` (ẩn tham số trong văn bản lỗi cơ sở dữ liệu, `8b83601`; commit này kèm ghi fingerprint runtime theo quy trình mục 5: {c.values and int(LOCK_NUMSTAT[0][0])} dòng thêm vào `migrations/registry-runtime.lock.json`), {G['commits_catalog']} commit chạm `catalog/`, {G['commits_tests']} commit có phép thử, {G['commits_scripts']} commit sửa công cụ lab, {G['commits_records']} commit chỉ ghi sổ. Cơ chế được kiểm: vai và quyền (`require_tenant`, vai ghi của workspace), chính sách dòng theo tenant và theo khách (ví dụ chính sách `scoped_read` của bảng `clients`, đọc ở `$W/evidence/M3/clients-policies.json`), hợp đồng đầu ra và nguồn của chuyên viên, đường yêu cầu của workforce. Bỏ đúng một lớp thì phép thử đỏ; khi còn xanh thì do lớp khác giữ và được ghi rõ ở từng lượt.",
    "",
    f"**4. Đầu ra có sử dụng được không?** Về kỹ thuật: có, là bộ phép thử trong bộ mặc định ({FLOOR[2]} đạt, {FLOOR[3]} bỏ qua, 0 lỗi trên cây `{FLOOR[0]}`) và các phép thử chỉ có nhánh lab ({MX['lab_only']} dòng của ma trận) chạy riêng trên lab, từng tệp. Về nghiệp vụ: M3 không tạo đầu ra cho người dùng; chưa đo.",
    "",
    "**5. Có cần con người làm lại không?** Chưa đo với người. Việc chắc chắn cần người: một đánh giá bảo mật độc lập (chưa có; AD-19 chưa làm) và một người đọc lại bộ phép thử, vì mọi phép thử do cùng một phiên viết.",
    "",
    f"**6. Điều gì chưa được chứng minh?** (a) Dòng 5 (webhook) chưa có phép thử nào; trường hợp tenant tạm ngưng của dòng 6 chưa có phép thử; {N['row3_reason']} thao tác của dòng 3 đóng bằng lý do. (b) Bộ mặc định có nhánh PostgreSQL đầy đủ chưa chạy lại trên cây sau M3: lần cuối lúc {N['pg_at']} ngày 11/12/2026 với {N['pg_known_passed']} đạt và {N['pg_known_failed']} lỗi đã biết (AD-55). (c) Phép thử chứng minh mã chặn ({S[0]}, {S[1]}, {S[2]}) kèm một đối chứng dương, chưa chứng minh người dùng thật dùng được đường dương. (d) Chưa có threat model (AD-19), SBOM và quét dependency (AD-18), kiểm kê rate limit và quota (AD-16), header bảo mật (AD-17), audit kháng can thiệp (AD-14). "
    f"(e) Điều lệ: {CH['modules']} module, {CH['roles']} vai trò, {CH['workflows']} workflow; {MI['groups']} nhóm nghiệp vụ, {MI['journeys']} hành trình và {MI['criteria']} tiêu chí năng lực AI ở Master Instructions đều đã có hạng mục mở (AD-10, AD-12, AD-30, AD-31, AD-34, AD-35) nhưng chưa đối chiếu tới mã và phép thử; catalog vẫn mang nhãn `specification_only` trên {CH['roles_so']} vai trò và {CH['workflows_so']} workflow, nên phép thử âm chỉ phủ phần đã có mã.",
    "",
    f"**7. Chi phí thực hiện là bao nhiêu?** Phí nhà cung cấp mô hình: 0 (M3 không gọi mô hình). Thời gian: AD-04 và AD-05 chiếm {JR['journal_rows']} dòng lượt ở bảng lượt, khoảng {JR['journal_minutes_text']} phút giữ khóa tính theo giờ ghi ở bảng (script, chưa trừ thời gian phiên đứng yên). {G['commits']} commit: {G['commits_tests']} có phép thử, {G['commits_app']} chạm `app/`, {G['commits_scripts']} sửa công cụ lab, {G['commits_records']} chỉ ghi sổ (các nhóm chồng nhau ở commit vừa sửa công cụ vừa có phép thử hồi quy).",
    "",
    "**8. Còn thiếu gì để khách hàng thực sự sử dụng?** (a) Xong hai phần còn thiếu của M3: AD-56 và AD-52. (b) Chạy lại bộ PostgreSQL đầy đủ (AD-55). (c) Các hạng mục bảo mật còn mở: AD-14 đến AD-19. (d) Năng lực AI chưa chứng minh; M2 chờ chủ dự án (XD-02, AD-35, AD-49, AD-50, AD-51). (e) Chưa có người dùng thật, chưa có dữ liệu kinh doanh thật; cổng phát hành vẫn đóng theo `docs/SECURITY_AND_GA_BLOCKERS.md`.",
    "",
    f"**Kết luận.** M3 đạt {N['criteria']} tiêu chí đã ghi ở mục 9 của sổ, ở mức L3 trong phòng lab (kiểm tích hợp trong lab trên hai nhánh cơ sở dữ liệu); không phải nghiệm thu nghiệp vụ. Tiêu chí (5) đo bằng Git lúc đóng: {C5['tests_at_base']} hàm phép thử ở `{G['base']}`, {C5['tests_at_head']} ở HEAD, {C5['tests_removed']} hàm mất; {C5['files_gone']} tệp phép thử bị xóa hay đổi tên; {C5['pre_files']} tệp có từ trước M3 bị sửa với {C5['pre_removed']} dòng bị thay (chữ ký hàm, import, lời gọi hàm và {C5['pre_blank_removed']} dòng trống), {C5['pre_assert_removed']} dòng khẳng định bị bỏ; sàn của bộ mặc định không giảm. "
    f"Tiêu chí (5) có một ngoại lệ đã ghi từ lượt {EXC['exception_at']} ngày {EXC['exception_day']} (`{EXC['exception_code']}`, quyết định ở phần B, điểm mờ của review lần thứ ba, hạng mục {EXC['exception_item']} còn mở): phép thử dòng 8 coi kết nối bị ngắt ở server thật của lab là một câu trả lời không lộ gì và gửi lại một lần, nên ở chính những lần đó phép thử không kiểm thân phản hồi; bộ mặc định trên SQLite không gặp hiện tượng này. "
    f"{C5['born_changes']} lần sửa lại {C5['born_files']} tệp phép thử sinh ra trong M3 đọc lại diff lúc đóng: thêm hoặc siết, trừ chỗ chấp nhận vừa nêu. Vòng tự động đọc tiêu chí (5) là đạt kèm ngoại lệ đó; chủ dự án có thể đọc khác. Phần còn thiếu đã có hạng mục. Trong lúc làm lộ ra và sửa một lỗi của sản phẩm (tham số câu lệnh lọt vào văn bản lỗi cơ sở dữ liệu, `8b83601`) và một phép thử không ổn định của công cụ lab (`a6c6d2d`). Sản phẩm chưa chứng minh được giá trị cho người dùng thật qua M3.",
    "",
    "**Thách thức dành cho người phản biện ở mức milestone.** (1) Một mô hình, một phiên; chưa có reviewer độc lập. (2) Cách đọc M3 do chính phiên làm việc chọn và ghi ở phần B: khối tiêu chí bảo mật ở mục 9 (AD-04, AD-05); bốn module trong sandbox (AD-06 đến AD-09) là giai đoạn kế tiếp, như lần rà 32 đã ghi. Nếu chủ dự án đọc M3 gồm cả bốn module trong sandbox thì M3 chưa đóng theo cách đọc đó. "
    f"(3) Tiêu chí (5) đạt kèm một ngoại lệ: phép thử dòng 8 không kiểm thân phản hồi ở những lần server thật của lab ngắt kết nối (`{EXC['exception_code']}`; {EXC['exception_item']}). (4) Dòng 5 và một trường hợp của dòng 6 chưa có phép thử; bảng thêm của ma trận có {MX['pg_unmeasured']} dòng dựa vào một phép thử có sẵn của bộ mặc định, chưa đo riêng cho thao tác đó trên lab (lượt 54), và {MX['pg_none']} dòng đóng bằng lý do, không có phép thử. (5) Bộ PostgreSQL đầy đủ chưa chạy lại trên cây sau M3; {MX['lab_only']} dòng của ma trận chỉ có nhánh lab và chỉ được chạy từng tệp. (6) Phép thử chứng minh mã chặn, không chứng minh người dùng thật dùng được đường dương. (7) Nhãn `specification_only` còn trên toàn bộ catalog: M3 chỉ kiểm phần đã có mã. (8) «Đóng» nghĩa là các phép thử đạt tín hiệu ở L3 trong lab; hai bộ đếm nghiệm thu không đổi.",
    "",
]
a = next(n for n, line in enumerate(c.arows) if line.startswith("**Báo cáo đóng milestone M1 ·"))
assert c.arows[a - 1] == "" and c.arows[a - 2].startswith("10. **Đổi cách làm từ lượt này.**"), (c.arows[a - 2][:40], c.arows[a - 1][:20])
c.arows[a:a] = REPORT
c.journal(f"| 2026-12-13, {started} đến {AT} | M3 | Đóng M3 và AD-05 ở mức L3 trong lab. Lập phiếu trước khi làm (`{HEAD_CODE}`). Đối chiếu {N['criteria']} tiêu chí của mục 9 với bằng chứng, tiêu chí (5) đo bằng Git ({C5['tests_at_base']} hàm phép thử ở `{G['base']}`, {C5['tests_at_head']} ở HEAD, {C5['tests_removed']} hàm mất, {C5['files_gone']} tệp mất; một ngoại lệ đã ghi: `{EXC['exception_code']}`, {EXC['exception_item']}); đối chiếu điều lệ bằng đếm trong repo ({CH['modules']} module ở hai tài liệu điều lệ, {CH['roles']} vai trò và {CH['workflows']} workflow trong catalog, đều mang nhãn `specification_only`; {MI['groups']} nhóm nghiệp vụ, {MI['journeys']} hành trình, {MI['criteria']} tiêu chí năng lực AI ở Master Instructions đều đã có hạng mục mở) và đọc {N['policy_rows']} chính sách dòng của hai bảng trên lab; "
          f"báo cáo tám câu ở phần A (khối ngay trên báo cáo M1); phiếu M3 và phiếu AD-05 chuyển sang phần E; thêm AD-55 và AD-56. Sửa ghi chép của lượt 60 ở dòng AD-05 của mục 7: phép thử dòng 7 nằm ở `11f7bd4`, phép thử chiều ngược ở `10794b3` (lượt 60 ghi một commit cho cả hai). Không đổi mã, không gọi mô hình. | Không có commit mã; `{HEAD_CODE}` (phiếu M3), phần ghi sổ ở commit của dòng này | Không có phép thử mới; bộ mặc định không chạy lại vì không đổi mã (sàn: cây `{FLOOR[0]}`, {FLOOR[1]} thu thập, {FLOOR[2]} đạt, {FLOOR[3]} bỏ qua, 0 lỗi); bằng chứng `$W/evidence/M3/` | AD-55, rồi AD-06 |")
c.decision(f"| 2026-12-13 | Đóng M3 sau AD-05 theo cách đọc: M3 là khối tiêu chí bảo mật ở mục 9 (AD-04, AD-05), bốn module trong sandbox là giai đoạn kế tiếp; tiêu chí (5) đọc là đạt kèm ngoại lệ đã ghi (`{EXC['exception_code']}`, {EXC['exception_item']}); mở AD-55 và AD-56 | Tiêu chí (1) đến ({N['criteria']}) có bằng chứng; lần rà 32 ghi «M3, rồi bốn module trong sandbox (AD-06 đến AD-09)»; review lần thứ {N['review_no']} giới hạn AD-05 trong {N['limit_runs']} lượt; ngoại lệ của tiêu chí (5) đã có quyết định riêng ở phần B từ lượt {EXC['exception_at']} ngày {EXC['exception_day']}; hai phần chưa có phép thử cần mã mới nên tách thành hạng mục thay vì để IN_PROGRESS | Để AD-05 mở cho tới khi có bộ nhận webhook và trạng thái tenant tạm ngưng (làm chậm giai đoạn kế tiếp và che trạng thái thật); đóng M3 không kèm ngoại lệ (không đúng bằng chứng) | Bộ PostgreSQL đầy đủ chưa chạy lại trên cây sau M3; phép thử chỉ chứng minh mã chặn; chủ dự án có thể đọc M3 hoặc tiêu chí (5) khác cách đọc này | Vòng tự động; chủ dự án có thể mở lại |")

# --- archive part E: the M3 sheet with its result, then the AD-05 sheet moved unchanged -----------------------------------------------------
m3 = list(sheetM3)
m3[2] = f"Đóng ở lượt định kỳ {AT} ngày {DAY['day']}. Mức đạt: L3 trong phòng lab; không phải nghiệm thu nghiệp vụ. AD-05 đóng; thêm AD-55 và AD-56. Phiếu mở ở commit `{HEAD_CODE}`; phần ghi sổ ở commit của dòng lượt cùng tên."
m3[17] = (f"| 10. Acceptance criteria | Đạt: M3 theo {N['criteria']} tiêu chí ở mục 9, báo cáo tám câu ở phần A, việc còn thiếu có hạng mục (AD-55, AD-56). Tiêu chí (5) đạt kèm một ngoại lệ đã ghi từ lượt {EXC['exception_at']} ngày {EXC['exception_day']}: "
          f"phép thử dòng 8 chấp nhận kết nối bị ngắt ở server thật của lab (`{EXC['exception_code']}`; {EXC['exception_item']}). AD-05: đóng ở mức L3 trong lab, phiếu ở phần E ngay dưới phiếu này. |")
PART_E = m3[:2] + [m3[2], ""] + m3[4:] + ["", "**Thách thức dành cho người phản biện.** Xem khối «Thách thức dành cho người phản biện ở mức milestone» trong báo cáo tám câu của M3 ở phần A.", ""]
AD05 = [sheet05[0], "",
        f"Đóng ở lượt định kỳ {AT} ngày {DAY['day']}. Mức đạt: L3 trong lab (tích hợp đã xác minh trong lab: phép thử chạy bằng pytest trên SQLite và PostgreSQL lab); không phải nghiệm thu nghiệp vụ.",
        "", *sheet05[2:], "", "",
        f"**Kết quả.** Ma trận có thêm {MX['matrix_rows']} dòng cho {MX['matrix_tests']} phép thử trong {MX['matrix_runs']} lượt có ghi dòng; {MX['lab_only']} dòng chỉ có nhánh PostgreSQL lab (bỏ qua khi `AMC_TEST_PG` không đặt). Số hàm phép thử trong `tests/` tăng từ {C5['tests_at_base']} trước M3 lên {C5['tests_at_head']} (gồm cả phép thử của hạng mục khác). Bảy trong chín dòng thiếu có phép thử; hai dòng còn phần đóng bằng lý do (dòng 5: AD-56; trường hợp tenant tạm ngưng của dòng 6: AD-52). Một lỗi của sản phẩm lộ ra và đã sửa trong hạng mục: engine ẩn tham số trong văn bản lỗi cơ sở dữ liệu (`8b83601`). Bộ mặc định trên cây sau hạng mục: {FLOOR[1]} thu thập, {FLOOR[2]} đạt, {FLOOR[3]} bỏ qua, 0 lỗi (`{FLOOR[0]}`).",
        "",
        f"**Thách thức dành cho người phản biện.** (1) Phép thử chủ yếu chứng minh bằng mã trạng thái ({S[0]}, {S[1]}, {S[2]}) kèm một đối chứng dương; chưa phép thử nào cho thấy người dùng thật dùng được đường dương. (2) {MX['lab_only']} dòng của ma trận chỉ có nhánh PostgreSQL lab và chỉ được chạy từng tệp trên lab; bộ PostgreSQL đầy đủ chưa chạy lại trên cây sau M3 (AD-55). (3) Dòng 5 chưa có phép thử nào; trường hợp tenant tạm ngưng của dòng 6 chưa có phép thử. (4) Một số lần kiểm đột biến còn xanh vì lớp khác giữ, ghi «lớp khác giữ» ở từng lượt; ở lượt 60 lớp giữ trên PostgreSQL mới được đối chiếu với chính sách dòng ở lượt {N['run']}. "
        f"(5) Phép thử dòng 8 không kiểm thân phản hồi ở những lần server thật của lab ngắt kết nối (`{EXC['exception_code']}`; {EXC['exception_item']}). (6) Điều lệ: catalog vẫn mang nhãn `specification_only` trên {CH['roles_so']} vai trò và {CH['workflows_so']} workflow; phép thử âm chỉ phủ phần đã có mã. (7) Toàn bộ do một mô hình, một phiên tự làm và tự kiểm; chưa có đánh giá bảo mật độc lập.",
        ""]
assert PART_E[0].startswith(BRIEF_M3) and PART_E[4].startswith("Ưu tiên bậc 4") and PART_E[-1] == "" and AD05[0].startswith(BRIEF_AD05) and AD05[8].startswith("| 1. Task ID")
f = next(n for n, line in enumerate(c.arows) if line.startswith("## F. Kiểm chứng lịch tự động"))
c.arows[f:f] = ([""] if c.arows[f - 1] != "" else []) + PART_E + AD05
assert c.arows[next(n for n, line in enumerate(c.arows) if line.startswith("## F. Kiểm chứng lịch tự động")) - 1] == ""


# --- the matrix and the roadmap: one closing paragraph and one line, both keeping their line endings -------------------------
def plan(path, change):
    raw = path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    rows = raw.decode("utf-8").replace("\r\n", "\n").split("\n")
    change(rows)
    return path, eol.join(rows).encode("utf-8"), len(rows) - 1


MATRIX_LINE = (f"Trạng thái sau AD-05 (đóng ở lượt {N['run']} lúc {AT} ngày {DAY['day']}, khi chốt M3): bảy trong chín dòng thiếu có phép thử (dòng 1, 2, 3, 4, 7, 8 và phép thử ở cấp SQL của dòng 9); "
               "hai dòng còn phần đóng bằng lý do và đã có hạng mục: dòng 5 chờ bộ nhận webhook đầu tiên (AD-56), trường hợp tenant tạm ngưng của dòng 6 chờ AD-52. Bảng tám dòng ở đầu tệp giữ đánh giá của lượt 00:22 ngày 12/12/2026; "
               f"Bảng «Dòng thêm bởi AD-05» có {MX['matrix_rows']} dòng cho {MX['matrix_tests']} phép thử trong {MX['matrix_runs']} lượt có ghi dòng; {MX['lab_only']} dòng chỉ có nhánh PostgreSQL lab. Tiêu chí (5) của M3 đạt kèm một ngoại lệ đã ghi ở đoạn «Phát hiện kèm theo, ghi thành hạng mục AD-53» phía trên.")


def matrix_change(rows):
    end = [n for n, line in enumerate(rows) if line == "## Kiểm lại"]
    assert len(end) == 1 and rows[end[0] - 1] == "" and rows[end[0] - 2].startswith("Dòng 7 và dòng 2 sau lượt 60"), end
    assert sum("Phát hiện kèm theo, ghi thành hạng mục AD-53" in line for line in rows) == 1, "the matrix paragraph that records AD-53"
    rows[end[0]:end[0]] = [MATRIX_LINE, ""]


ROAD = repo / "docs" / "AMC-ROADMAP.md"
ROAD_ENTRY = (f"**{DAY['day']} · Milestone M3 chốt ở L3 trong lab, chưa PASS_DEV.** Hai hạng mục AD-04, AD-05 đạt tín hiệu: tám dạng tấn công hoặc sự cố bắt buộc có bộ phép thử âm trên mã hiện có, trừ phần còn thiếu của hai dòng đã có hạng mục (webhook: AD-56; tenant tạm ngưng: AD-52); "
              f"tiêu chí (5) đạt kèm một ngoại lệ đã ghi (AD-53); báo cáo tám câu ở [lưu trữ phần A](AMC-AUTO-DEV-ARCHIVE.md). Việc còn lại: chạy lại bộ PostgreSQL đầy đủ (AD-55), AD-14 đến AD-19; bốn module trong sandbox (AD-06 đến AD-09) là giai đoạn kế tiếp.")


def roadmap_change(rows):
    i = next(n for n, line in enumerate(rows) if line.startswith("**11/12/2026 · Milestone M1 chốt ở L3 trong lab, chưa PASS_DEV.**"))
    assert rows[i - 1] == "" and rows[i + 1] == "" and "Milestone M3" not in "\n".join(rows), rows[i - 1][:40]
    rows[i:i] = [ROAD_ENTRY, ""]


matrix_plan, roadmap_plan = plan(MATRIX, matrix_change), plan(ROAD, roadmap_change)
for text in (MATRIX_LINE, ROAD_ENTRY):
    assert not c._check(text), c._check(text)

# --- every remaining mention of AD-05 in the ledger, with context, for a read before writing ---------------------------------
STALE = re.compile(r"đang làm|IN_PROGRESS|còn báo cáo|mục 8|tiếp tục|chưa đóng|chưa đo")
spots = [f"L{n} c{m.start()}: …{line[max(0, m.start() - 90):m.end() + 60]}…" for n, line in enumerate(c.rows, start=1) if "AD-05" in line for m in STALE.finditer(line)]
(W / "tmp" / "r61_stale.txt").write_text(f"{len(spots)} spots\n" + "\n".join(spots) + "\n", encoding="utf-8")

print(json.dumps({"MX": MX, "G": G, "JR": JR, "C5": C5, "MI": MI, "calls": CALLS, "app": APP, "pg": (pg.group(1), pg.group(2), pg.group(3), pg.group(4)), "matrix_lines": matrix_plan[2], "roadmap_lines": roadmap_plan[2], "stale_spots": len(spots)}, ensure_ascii=False, default=str))
print(c.write())
if not DRY:
    for path, data, _ in (matrix_plan, roadmap_plan):
        path.write_bytes(data)
    FACTS = {"head": HEAD_CODE, "at": AT, "day": DAY["day"], "charter": charter, "master_instructions": MI, "policies": {"tables": POLICY_TABLES, "count": len(policies["policies"])}, "matrix": MX, "git": G,
             "journal": JR, "criterion5": C5, "exception": EXC, "floor": FLOOR, "pg_full_suite_last": {"at": pg.group(1), "day": "11/12/2026", "tree": pg.group(2), "passed": int(pg.group(3)), "failed": int(pg.group(4))},
             "matrix_lines": matrix_plan[2], "roadmap_lines": roadmap_plan[2], "items": {"before": [len(items), DONE], "after": [N["items"], N["items_done"]]},
             "counters": [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1], "report_lines": len(REPORT), "part_e_lines": len(PART_E) + len(AD05), "stale_spots": len(spots)}
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("matrix and roadmap written; closing-facts.json written")
