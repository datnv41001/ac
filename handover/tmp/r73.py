"""Run 73: the four-module sandbox stage is ended and AD-19 is opened. The sheet of AD-19 was written and committed before (r73_brief.py,
commit 0647d0e) while the full PostgreSQL suite ran in the background; that log is turned into facts by r62_parse.py
(evidence/AD-19/full-run.json). This script writes the suite's measurement into the ledger (the row «Bộ đầy đủ có PostgreSQL», three
rows of section 11, the rows of section 12), adds the items for the parts of three modules that lie outside their acceptance signals
(the rule of section 9; SAA-09 already has AD-57), writes the stage report into archive part A above the M3 report, the journal row,
two decisions, one measurement row and a lesson, and the checkpoint for run 74. Every failure of the full suite that is not one of the
three known tests of AD-44 must have an entry in $W/tmp/r73_triage.json (test, cause, level, where, and an item with title and
deliverable when one is needed). Nothing under app/, migrations/ or catalog/ is changed.
Usage: r73.py <repo> <W> [--dry]"""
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
PREFIX, HEAD_CODE, PREV, FLOOR_CODE = "AD-19a", "0647d0e", "3f627c5", "652e8fa"
BRIEF = "### AD-19 · Threat model cho bốn module mới của giai đoạn 3"
EVIDENCE = W / "evidence" / "AD-19"
ITEM_OF = {"support_desk": "06", "commercial": "07", "billing": "08", "influence": "09"}
c = Closing(repo, W, DRY, "r73")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))
NOW = datetime.now()


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def d(value):
    """Seconds with a decimal comma."""
    return value.replace(".", ",") if isinstance(value, str) else f"{value:.2f}".replace(".", ",")


def words(value):
    """A count in words, lower case (12 -> «mười hai», 73 -> «bảy mươi ba»)."""
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


def signed(value):
    return ("+" if value > 0 else "") + str(value)


def trust_text(*lines):
    c.trusted.update(m.group(0).replace(" ", "") for line in lines for m in NUMBER.finditer(line))


# --- facts of the full PostgreSQL run ------------------------------------------------------------------------------------------------
H = c.head()
# HEAD is the commit that opened the sheet of AD-19; the backup still holds the records of run 72 (the tree the full suite measured).
assert H["head"] == HEAD_CODE and H["backup"] == PREV, H
c.commits(PREV, {HEAD_CODE: ["docs/AMC-AUTO-DEV-LEDGER.md"]})
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
assert CALLS["calls"]["used"] == 0, CALLS
APPF = c.automation(f"{PREFIX}-automation-check.log")
LOCK = re.search(r"started=\S+T(\d\d:\d\d):\d\d", (W / "logs" / f"{PREFIX}-lock.txt").read_text(encoding="utf-8")).group(1)
# A provisional dry run (--provisional, never together with a real write) reads placeholder facts to test the anchors before the suite ends.
PROVISIONAL = "--provisional" in sys.argv[3:]
assert not PROVISIONAL or DRY, "a provisional run can only be a dry run"
RUN = json.loads((EVIDENCE / ("full-run.provisional.json" if PROVISIONAL else "full-run.json")).read_text(encoding="utf-8"))
LOGNAME = f"{PREFIX}-pg-full" + (".provisional" if PROVISIONAL else "") + ".log"
assert RUN["tree"] == PREV and RUN["uncommitted"] == 0 and RUN["exit"] in (0, 1), (RUN["tree"], RUN["uncommitted"], RUN["exit"])
KNOWN = [line[len("FAILED "):].split(" - ")[0].strip() for line in (W / "logs" / "M1b-ad44-red.log").read_text(encoding="utf-8", errors="replace").split("\n") if line.startswith("FAILED ")]
assert len(KNOWN) == len(set(KNOWN)) == 3, KNOWN
failed = list(RUN["failed"])
NEW = [test for test in failed if test not in KNOWN]
GONE = [test for test in KNOWN if test not in failed]
STILL = [test for test in KNOWN if test in failed]
TRIAGE = json.loads((W / "tmp" / "r73_triage.json").read_text(encoding="utf-8")) if (W / "tmp" / "r73_triage.json").exists() else []
assert sorted(entry["test"] for entry in TRIAGE) == sorted(NEW), (sorted(entry["test"] for entry in TRIAGE), sorted(NEW))
CNT = dict(RUN["counts"])
R = c.fact(passed=CNT.get("passed", 0), failed=CNT.get("failed", 0), skipped=CNT.get("skipped", 0), xfail=CNT.get("xfailed", 0), errors=CNT.get("errors", 0) + CNT.get("error", 0),
           subtests=CNT.get("subtests", 0), seconds=float(RUN["seconds"]), wall=RUN["wall_seconds"], exit=RUN["exit"], known=len(KNOWN), still=len(STILL), gone=len(GONE), new=len(NEW), tree=RUN["tree"],
           summary=RUN["summary"], zero=0, run=73, next_run=74, review8_run=74, next_r32=97, review_no=8, next_review_no=9, flag="AMC_TEST_PG=1", new_tests=NEW,
           log=LOGNAME)
assert R["failed"] + R["errors"] == len(failed) == R["still"] + R["new"], (R["failed"], R["errors"], len(failed), R["still"], R["new"])
S, E = RUN["started"][:5], RUN["ended"][:5]
assert S < E and (PROVISIONAL or E <= AT), (S, E, AT)
WALL_MIN = c.fact(wall_minutes=round(R["wall"] / 60))["wall_minutes"]
log = (W / "logs" / LOGNAME).read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").split("\n")
skipped_at = [(m.group(2).replace("\\", "/"), m.group(3), int(m.group(1))) for m in (re.match(r"^SKIPPED \[(\d+)\] (\S+?):(\d+):", line) for line in log) if m]
assert sum(n for _, _, n in skipped_at) == R["skipped"] and len(skipped_at) == len(set(skipped_at)), (skipped_at, R["skipped"])
SKIP = c.fact(skipped_list=[f"`{a}:{b}` ({n})" for a, b, n in skipped_at])["skipped_list"]
trust_text(*SKIP)
known_text = (f"{R['still']} phép thử đã biết của AD-44" if R["still"] == R["known"] else f"{R['still']} phép thử đã biết của AD-44, còn {R['gone']} trong ba phép thử đó giờ đạt") + \
             ", do mã của revision lịch sử không khởi động ở cổng lược đồ 27"
new_text = f"{R['new']} lỗi mới" + ("" if not NEW else ": " + "; ".join(f"`{entry['test']}` ({entry['level']}; {entry['where']})" for entry in TRIAGE))
VERDICT = "0 lỗi mới" if not NEW else f"{R['new']} lỗi mới, đã ghi ở mục 11" + (" và lập hạng mục" if any(entry.get("item") for entry in TRIAGE) else "")
old_row = c.rows[c._line("| Bộ đầy đủ có PostgreSQL |")]
START = "Mặc định có nhánh PostgreSQL đầy đủ (`AMC_TEST_PG=1`), lược đồ 27, cơ sở dữ liệu lab; "
END = "Bằng chứng `$W/evidence/AD-55/`, log `$W/logs/AD-55a-pg-full.log`."
OLD_START = "chạy ở lượt 01:08 đến 01:55 ngày 13/12/2026 trên cây `d70af2d` (sau M3; AD-55)"
assert old_row.startswith("| Bộ đầy đủ có PostgreSQL | " + START) and old_row.count(END) == 1 and old_row.count(OLD_START) == 1
OLD_SENT = old_row[old_row.index(OLD_START):old_row.index(END)].rstrip()
old_pg = re.search(r"\(sau M3; AD-55\): (\d+) đạt, (\d+) lỗi, (\d+) bỏ qua", old_row)
OLD = c.fact(old_passed=int(old_pg.group(1)), old_failed=int(old_pg.group(2)), old_skipped=int(old_pg.group(3)))
assert (OLD["old_passed"], OLD["old_failed"], OLD["old_skipped"]) == (1090, 3, 4), OLD
DP, DF, DS = R["passed"] - OLD["old_passed"], R["failed"] - OLD["old_failed"], R["skipped"] - OLD["old_skipped"]
c.fact(deltas=[abs(DP), abs(DF), abs(DS)])
assert DP > 0, (DP, DF, DS)
NEWHEAD = (START + f"chạy ở lượt {S} đến {E} ngày {DAY['day']} trên cây `{R['tree']}` (kết thúc giai đoạn bốn module trong sandbox, sau AD-06 đến AD-09): "
           f"{R['passed']} đạt, {R['failed']} lỗi, {R['skipped']} bỏ qua, 0 xfail, {R['subtests']} subtest đạt ({d(R['seconds'])} s theo pytest, {R['wall']} s theo đồng hồ; mã thoát {R['exit']}). "
           f"Lỗi: {known_text}; {new_text}. Bỏ qua: {R['skipped']} phép thử, lần này gọi được tệp và dòng nhờ chạy với `-rs`: " + ", ".join(SKIP) + ". "
           f"So với lần trước (lượt 01:08 ngày 13/12/2026, cây `d70af2d`: {OLD['old_passed']} đạt, {OLD['old_failed']} lỗi, {OLD['old_skipped']} bỏ qua): đạt {signed(DP)}, lỗi {signed(DF)}, bỏ qua {signed(DS)}. "
           "Chạy trên cơ sở dữ liệu lab có sẵn dữ liệu hành trình, không phải cơ sở dữ liệu trống như CI. "
           f"Bằng chứng `$W/evidence/AD-19/`, log `$W/logs/{LOGNAME}`. Lần trước (AD-55): {OLD_SENT} " + END
           + f" Ghi chú của từng lượt trước lần chạy ở lượt {S} ngày {DAY['day']} (mỗi câu «chưa chạy lại» đúng tính đến lượt đó):")
c.swap("| Bộ đầy đủ có PostgreSQL |", old_row[old_row.index(START):old_row.index(END) + len(END)], NEWHEAD)

# --- facts of the stage, from Git and the evidence of the closed items --------------------------------------------------------------------------
STAGE_FIRST = git("log", "--format=%h", "-S", "### AD-06 ", "--", "docs/AMC-AUTO-DEV-LEDGER.md").splitlines()[-1]
assert STAGE_FIRST == "fd33159", STAGE_FIRST
stage = git("log", "--format=%h", f"{STAGE_FIRST}^..{PREV}").split()


def touching(*folders):
    return set(git("log", "--format=%h", f"{STAGE_FIRST}^..{PREV}", "--", *folders).split())


APP_COMMITS, TEST_COMMITS = touching("app", "migrations"), touching("tests")
OTHER = [h for h in stage if h not in APP_COMMITS | TEST_COMMITS]
OTHER_FOLDERS = sorted({name.split("/")[0] for h in OTHER for name in git("show", "--name-only", "--format=", h).split()})
G = c.fact(stage_commits=len(stage), stage_app=len(APP_COMMITS), stage_tests=len(TEST_COMMITS), stage_other=len(OTHER), fields=15, widths=[1440, 820, 390])
assert (G["stage_commits"], G["stage_app"], G["stage_tests"]) == (28, 8, 10) and OTHER_FOLDERS == ["docs"], (G, OTHER_FOLDERS)
inv = json.loads((EVIDENCE / "inventory.json").read_text(encoding="utf-8"))
M = inv["modules"]
T = c.fact(tables=sum(m["tables_n"] for m in M.values()), policies=sum(m["policies_n"] for m in M.values()), triggers=sum(m["triggers_n"] for m in M.values()),
           routes=sum(m["routes_n"] for m in M.values()), events=sum(m["events_n"] for m in M.values()), tests=sum(len(m["tests"]) for m in M.values()),
           matrix_lines=len(inv["matrix"]["lines_naming_a_test_of_the_four_modules"]), per_module={name: m["events_n"] for name, m in M.items()},
           mutation_runs=[68, 70])
assert (T["tables"], T["policies"], T["triggers"], T["routes"], T["events"], T["tests"], T["matrix_lines"]) == (14, 33, 15, 26, 16, 20, 0), T
status_doc = (repo / "docs" / "IMPLEMENTATION_STATUS.md").read_text(encoding="utf-8")
assert all(status_doc.count(f"mục `AD-{ITEM_OF[name]}` đóng ở mức L3 trong lab.**") == 1 for name in ITEM_OF)
for needle in ("proposal, service catalog, báo giá, order, hợp đồng, phụ lục, hóa đơn, thuế, chữ ký số, thông báo khi có bản mới",
               "nhà cung cấp thanh toán, hóa đơn, thuế, hoàn tiền, tính tiền theo tỷ lệ, nhắc nợ, dùng thử và tín dụng, bảng điều khiển gói của người vận hành; cổng cấp việc mới là một đơn vị của module, chưa nối vào đường điều phối thật",
               "nghiên cứu và chọn KOL, media list, thông cáo báo chí, thư liên hệ, mẫu phát ngôn và kiểm «giữ đúng phạm vi», hợp đồng, giá và thù lao KOL, hậu cần sự kiện, đo lường"):
    assert status_doc.count(needle) == 1, needle[:60]
archive_text = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8")
CLOSED = {code: archive_text.count(f"### {code} · ") for code in ("AD-06", "AD-07", "AD-08", "AD-09")}
assert CLOSED == {"AD-06": 1, "AD-07": 1, "AD-08": 1, "AD-09": 1}, CLOSED
a8 = archive_text[archive_text.index("### AD-08 · "):archive_text.index("### AD-09 · ")]
a9 = archive_text[archive_text.index("### AD-09 · "):]
assert a8.count("đo ở lượt 68)") == 1 and a9.count("đo ở lượt 70)") == 1, (a8.count("đo ở lượt 68)"), a9.count("đo ở lượt 70)"))
REVIEW8_HEAD = c.fact(review8_head_run=int(re.search(r"\(lần thứ 8\) · viết lúc \d\d:\d\d ngày [\d/]+ ở đầu lượt (\d+)", archive_text).group(1)))["review8_head_run"]
assert REVIEW8_HEAD == 66, REVIEW8_HEAD
B = c.pytest_log("AD-09c-journeys-committed.log", tree=FLOOR_CODE)["pytest"]
assert (B["passed"], B["exit"]) == (4, 0), B
F = c.pytest_log("AD-09c-default.log", tree=FLOOR_CODE)["pytest"]
assert (F["passed"], F["skipped"], F["exit"]) == (710, 420, 0), F
c.values.update({d(B["seconds"]), d(F["seconds"])})  # the comma forms of the two durations read from the logs
c.fact(floor_collected=F["passed"] + F["skipped"])
floor_row = c.rows[c._line("| Sàn test |")]
old = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \([^()]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", floor_row)
assert old and (old.group(3), old.group(4), old.group(5), old.group(6), old.group(7)) == (FLOOR_CODE, "1130", "710", "420", "43"), old.groups()
BEFORE = c.log(f"{PREFIX}-lock-check-before.log")
FP_LINE = re.search(r"([0-9a-f]{64})", BEFORE).group(1)
registry = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"]
L = c.fact(fingerprints=len(registry), fp_short=FP_LINE[:12], appends=len(list((W / "logs").glob(f"{PREFIX}-lock-append*.log"))))
assert "RESULT: APPROVED" in BEFORE and L["appends"] == 0 and FP_LINE in registry and list(registry)[-1] == FP_LINE and L["fp_short"] == "17de091a4f70", L
values = [int([r for r in c.rows if r.startswith(f"| {label} |")][0].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [72, 71, 1, 12, 5, 6], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở lượt (\d+); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5), sched.group(8)) == ("8", "9", "74", "97"), (sched and sched.groups())
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
c.fact(review8_at=sched.group(1), review8_day=sched.group(2), review_no=int(sched.group(3)), next_review_no=int(sched.group(4)), review8_run=int(sched.group(5)),
       r32_at=sched.group(6), r32_day=sched.group(7), next_r32=int(sched.group(8)))
N = c.fact(run=values[0] + 1, prev=values[0], next_run=values[0] + 2, code=PREV, prev_code=FLOOR_CODE, brief=HEAD_CODE)
assert (N["run"], N["next_run"], R["review8_run"], R["next_r32"], int(sched.group(5)), int(sched.group(8))) == (73, 74, 74, 97, 74, 97), N
c.tally_folded()
WRAPPED_TEXT = (W / "tmp" / "r73-ledger-wrapped.txt").read_text(encoding="utf-8")
WRAPPED = c.fact(wrapped_lines=len(WRAPPED_TEXT.rstrip("\n").split("\n")))["wrapped_lines"]
assert (words(N["run"]), words(N["prev"]), words(values[3]), words(values[4] + 1)) == ("bảy mươi ba", "bảy mươi hai", "mười hai", "sáu"), (words(N["run"]), words(N["prev"]), words(values[3]), words(values[4] + 1))
RESULTS = (f"bộ có PostgreSQL đầy đủ trên cây `{R['tree']}` ({S} đến {E}): {R['passed']} đạt, {R['failed']} lỗi ({known_text}; {new_text}), {R['skipped']} bỏ qua, {R['subtests']} subtest đạt ({d(R['seconds'])} s theo pytest, {R['wall']} s theo đồng hồ); "
           f"bộ mặc định trên SQLite không chạy lại trong lượt này (lượt này không đổi mã; sàn ở lượt 14:04 ngày 13/12/2026 trên cây `{FLOOR_CODE}`: {F['passed'] + F['skipped']} thu thập, {F['passed']} đạt, {F['skipped']} bỏ qua)")
OPENAT = c.fact(opened_at=re.search(r"đang làm \(IN_PROGRESS\) từ lượt (\d\d:\d\d) ngày", c.rows[c._line("| Hạng mục đang làm |")]).group(1))["opened_at"]

# --- section 7: a row per new failure, three items for the parts outside the acceptance signals, the row of AD-19 ---------------
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
assert (len(items), sum(r.rstrip().endswith("| DONE |") for r in items), sum(r.rstrip().endswith("| OPEN |") for r in items)) == (58, 19, 35), len(items)
OPENED_AT = f"mở ở lượt {AT} ngày {DAY['day']} khi kết thúc giai đoạn bốn module"
c.after("| AD-57 |", [
    f"| AD-58 | 3 · AGY-03, phần ngoài tín hiệu nghiệm thu: proposal, service catalog, báo giá, order, hợp đồng, phụ lục, hóa đơn, thuế, chữ ký số, thông báo khi có bản mới (sandbox) | Mỗi phần có phép thử và trang cho đúng người nhận khi bắt đầu; {OPENED_AT}, theo quy tắc ở mục 9 (phần ngoài tín hiệu nghiệm thu lập hạng mục riêng) | OPEN |",
    f"| AD-59 | 3 · SAA-05, phần ngoài tín hiệu nghiệm thu: nhà cung cấp thanh toán, hóa đơn, thuế, hoàn tiền, tính tiền theo tỷ lệ, nhắc nợ, dùng thử và tín dụng, bảng điều khiển gói của người vận hành; nối cổng cấp việc vào đường điều phối thật | Mỗi phần có phép thử và trang cho đúng người nhận khi bắt đầu; {OPENED_AT}, theo quy tắc ở mục 9 | OPEN |",
    f"| AD-60 | 3 · MKT-14, phần ngoài tín hiệu nghiệm thu: nghiên cứu và chọn KOL, media list, thông cáo báo chí, thư liên hệ, mẫu phát ngôn và kiểm «giữ đúng phạm vi», hợp đồng, giá và thù lao KOL, hậu cần sự kiện, đo lường; nối lượt «bàn giao» của brief vào đường bàn giao hay đường điều phối thật | Mỗi phần có phép thử và trang cho đúng người nhận khi bắt đầu; {OPENED_AT}, theo quy tắc ở mục 9 | OPEN |",
])
LAST = "| AD-60 |"
for entry in TRIAGE:
    if entry.get("item"):
        c.after(LAST, [f"| {entry['item']} | 5 · Lỗi mới ở bộ đầy đủ có PostgreSQL: {entry['title']} | {entry['deliverable']} | OPEN |"])
        LAST = f"| {entry['item']} |"
NEW_ITEMS = [entry["item"] for entry in TRIAGE if entry.get("item")]
c.swap("| AD-19 |", "lượt mở cũng là lượt kết thúc giai đoạn bốn module | IN_PROGRESS |",
       f"lượt mở cũng là lượt kết thúc giai đoạn bốn module (đã làm trong lượt mở: bộ đầy đủ chạy lại ở lượt {S} đến {E}, báo cáo giai đoạn ở lưu trữ phần A); việc của hạng mục chưa bắt đầu | IN_PROGRESS |")
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
blocked = [r.split("|")[1].strip() for r in items if r.rstrip().endswith("| BLOCKED-OWNER |")]
DONE = tally["DONE"]
LAST_NO = c.fact(last_item=60 + len(NEW_ITEMS))["last_item"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"], blocked) == (61 + len(NEW_ITEMS), 19, 38 + len(NEW_ITEMS), 1, 3, ["AD-35", "AD-49", "AD-50"]), (len(items), tally, blocked)
c.items(len(items), DONE)
c.fact(open_items=tally["OPEN"], active=tally["IN_PROGRESS"])
c.replace("| Hạng mục của vòng tự động |",
          f"| Hạng mục của vòng tự động | {len(items)} hạng mục (AD-00 đến AD-{LAST_NO}): DONE {DONE}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} ({', '.join(blocked)}; chờ chủ dự án) |")

# --- section 11: the rows that carry the last measurement of the full suite, and a row per new failure -------------------------
c.swap("| Từ lược đồ 27, cổng khởi động", "Bộ test đầy đủ trên PostgreSQL (khoảng 43 phút) đã chạy lại với lược đồ 27, lần gần nhất ở lượt 01:08 ngày 13/12/2026 (dòng «Bộ đầy đủ có PostgreSQL»)",
       f"Bộ test đầy đủ trên PostgreSQL (khoảng {WALL_MIN} phút theo đồng hồ) đã chạy lại với lược đồ 27, lần gần nhất ở lượt {S} đến {E} ngày {DAY['day']} khi kết thúc giai đoạn bốn module (dòng «Bộ đầy đủ có PostgreSQL»)")
c.swap("| Từ lược đồ 27, cổng khởi động", "Bộ PostgreSQL đầy đủ chạy lại ở lượt 01:08 đến 01:55 ngày 13/12/2026 trên cây `d70af2d` sau M3: 1090 đạt, 3 lỗi, 4 bỏ qua, 43 subtest đạt (2817,01 s); lỗi: 3 phép thử đã biết của AD-44, do mã của revision lịch sử không khởi động ở cổng lược đồ 27; 0 lỗi mới.",
       f"Bộ PostgreSQL đầy đủ chạy lại ở lượt {S} đến {E} ngày {DAY['day']} trên cây `{R['tree']}` khi kết thúc giai đoạn bốn module: {R['passed']} đạt, {R['failed']} lỗi, {R['skipped']} bỏ qua, {R['subtests']} subtest đạt ({d(R['seconds'])} s); lỗi: {known_text}; {new_text}. "
       "Trước đó, sau M3, ở lượt 01:08 đến 01:55 ngày 13/12/2026 trên cây `d70af2d`: 1090 đạt, 3 lỗi, 4 bỏ qua, 43 subtest đạt (2817,01 s); lỗi: 3 phép thử đã biết của AD-44, do mã của revision lịch sử không khởi động ở cổng lược đồ 27; 0 lỗi mới.")
c.swap("| Từ lược đồ 27, cổng khởi động", "Vòng tự động (AD-44, AD-41, AD-45; trước khi kết thúc giai đoạn)", "Vòng tự động (AD-44, AD-41, AD-45; bộ đầy đủ chạy lại ở mỗi lần kết thúc giai đoạn)")
if R["still"] == R["known"]:
    c.swap("| Ba phép thử chạy mã của revision lịch sử không khởi động được trên lược đồ 27", "Vẫn đỏ ở lần chạy lại lượt 01:08 ngày 13/12/2026 (3 phép thử, đo ở AD-55).",
           f"Vẫn đỏ ở lần chạy gần nhất, lượt {S} ngày {DAY['day']} khi kết thúc giai đoạn bốn module ({R['still']} phép thử), và ở lần trước, lượt 01:08 ngày 13/12/2026 (3 phép thử, đo ở AD-55).")
c.swap("| Bộ test đầy đủ trên PostgreSQL mất", "| Bộ test đầy đủ trên PostgreSQL mất khoảng 43 phút, chỉ chạy lúc kết thúc giai đoạn |",
       f"| Bộ test đầy đủ trên PostgreSQL mất khoảng {WALL_MIN} phút theo đồng hồ ({R['wall']} s ở lần gần nhất), chỉ chạy lúc kết thúc giai đoạn |")
c.swap("| Bộ test đầy đủ trên PostgreSQL mất", "lần sau khi kết thúc giai đoạn |",
       f"chạy lại ở lượt {S} đến {E} ngày {DAY['day']} khi kết thúc giai đoạn bốn module (cây `{R['tree']}`); lần sau ở giai đoạn kế tiếp |")
LAST = "| Bộ test đầy đủ trên PostgreSQL mất"
for entry in TRIAGE:
    c.after(LAST, [f"| Lỗi mới ở bộ đầy đủ có PostgreSQL: `{entry['test']}` | {entry['cause']} | Vòng tự động ({entry.get('item') or 'chưa xếp hạng mục'}) | Mở từ lượt {AT} ngày {DAY['day']}; mức {entry['level']} |"])
    LAST = f"| Lỗi mới ở bộ đầy đủ có PostgreSQL: `{entry['test']}` |"

# --- section 12 and section 0: the measurement of the full suite, the state of the stage ------------------------------------------------------
test_row = c.rows[c._line("| Kiểm thử |")]
pg = re.search(r"Cùng bộ có nhánh PostgreSQL, lược đồ 27: lần gần nhất ở lượt 01:08 ngày 13/12/2026 trên cây `d70af2d` sau M3 \(1090 đạt, 3 lỗi \(([^()]*)\), 4 bỏ qua\); lần trước: lượt 15:53 ngày 11/12/2026, cây mã `00813faf` \(944 đạt, 3 lỗi thuộc AD-44, 2 bỏ qua\)\.", test_row)
assert pg, test_row[:600]
c.swap("| Kiểm thử |", pg.group(0),
       f"Cùng bộ có nhánh PostgreSQL, lược đồ 27: lần gần nhất ở lượt {S} đến {E} ngày {DAY['day']} trên cây `{R['tree']}` khi kết thúc giai đoạn bốn module ({R['passed']} đạt, {R['failed']} lỗi ({known_text}; {new_text}), {R['skipped']} bỏ qua); "
       "lần trước: lượt 01:08 ngày 13/12/2026, cây `d70af2d` (1090 đạt, 3 lỗi thuộc AD-44, 4 bỏ qua).")
c.swap("| Sàn test |", "số đo gần nhất ở dòng «Bộ đầy đủ có PostgreSQL» (chạy lại ở lượt 01:08 ngày 13/12/2026)", f"số đo gần nhất ở dòng «Bộ đầy đủ có PostgreSQL» (chạy lại ở lượt {S} ngày {DAY['day']})")
c.swap("| Sàn test |", "Bộ PostgreSQL đầy đủ đã chạy lại ở lượt 01:08 ngày 13/12/2026 trên cây `d70af2d` (dòng «Bộ đầy đủ có PostgreSQL»), gồm thay đổi ba tệp `app/` của AD-46;",
       f"Bộ PostgreSQL đầy đủ chạy lần gần nhất ở lượt {S} đến {E} ngày {DAY['day']} trên cây `{R['tree']}` khi kết thúc giai đoạn bốn module ({R['passed']} đạt, {R['failed']} lỗi, {R['skipped']} bỏ qua). "
       "Trước đó, bộ đã chạy lại ở lượt 01:08 ngày 13/12/2026 trên cây `d70af2d` (dòng «Bộ đầy đủ có PostgreSQL»), gồm thay đổi ba tệp `app/` của AD-46;")
STAGE = "bốn module của giai đoạn đã đóng hạng mục, còn kết thúc giai đoạn (chạy lại bộ có PostgreSQL đầy đủ và báo cáo ở lưu trữ phần A) rồi AD-19;"
assert c.rows[c._line("| Giai đoạn |")].count(STAGE) == 1
c.swap("| Giai đoạn |", STAGE,
       f"giai đoạn bốn module đã kết thúc ở lượt {AT} ngày {DAY['day']} (bộ có PostgreSQL đầy đủ chạy lại ở lượt {S} đến {E} trên cây `{R['tree']}`: {R['passed']} đạt, {R['failed']} lỗi, {R['skipped']} bỏ qua; báo cáo ở lưu trữ phần A); việc hiện tại là AD-19 rồi AD-56;")
c.swap("**M3 chốt lúc 01:00 ngày", "bốn module của giai đoạn đã đóng hạng mục, còn kết thúc giai đoạn (chạy lại bộ có PostgreSQL đầy đủ và báo cáo giai đoạn) rồi AD-19.",
       f"bốn module của giai đoạn đã đóng hạng mục và giai đoạn đã kết thúc ở lượt {AT} ngày {DAY['day']} (báo cáo ở lưu trữ phần A); việc hiện tại là AD-19.")
CRIT = "**Tiêu chí của giai đoạn bốn module trong sandbox"
c.note(CRIT, f"Giai đoạn kết thúc ở lượt {AT} ngày {DAY['day']}: báo cáo ở lưu trữ phần A; ba module AGY-03, SAA-05 và MKT-14 nhận hạng mục riêng cho phần ngoài tín hiệu nghiệm thu (AD-58, AD-59, AD-60), SAA-09 đã có AD-57.")
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | `AD-19` đang làm (IN_PROGRESS) từ lượt {OPENAT} ngày {DAY['day']}: phiếu ở mục 8, lập trước khi viết mã; việc của hạng mục (tài liệu threat model cho bốn module, phép thử đọc tài liệu, dòng ma trận) chưa bắt đầu. "
          f"Giai đoạn bốn module trong sandbox đã kết thúc ở lượt này ({AT} ngày {DAY['day']}): bộ có PostgreSQL đầy đủ chạy lại ở lượt {S} đến {E} trên cây `{R['tree']}` ({R['passed']} đạt, {R['failed']} lỗi, {R['skipped']} bỏ qua), báo cáo ở lưu trữ phần A. "
          f"Lượt {N['next_run']} mở đầu bằng review 8 lần thứ {R['next_review_no']}. Mô tả ở bảng lượt của lưu trữ; việc kế ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
OPEN = re.search(r"kết thúc giai đoạn bốn module trong sandbox: chạy lại bộ mặc định có nhánh PostgreSQL đầy đủ trên lab \(`AMC_TEST_PG=1`, lược đồ 27; đọc `auto_runtime_lock\.py check` trước, chạy migrate nếu lab mới khởi động lại\) rồi viết báo cáo giai đoạn ở lưu trữ phần A nêu module nào còn thiếu và vì sao; `AD-19` \(threat model cho bốn module mới của giai đoạn 3\) mở bằng phiếu ở mục 8 sau báo cáo đó\.", c.rows[c._line("| Việc kế |")]).group(0)
c.swap("| Việc kế |", OPEN,
       f"kết thúc giai đoạn bốn module trong sandbox đã làm ở lượt {AT} ngày {DAY['day']}: bộ đầy đủ chạy lại ở lượt {S} đến {E} trên cây `{R['tree']}` ({R['passed']} đạt, {R['failed']} lỗi, {R['skipped']} bỏ qua) và báo cáo giai đoạn ở lưu trữ phần A; "
       f"`AD-19` (threat model cho bốn module mới của giai đoạn 3) đã mở bằng phiếu ở mục 8 ở cùng lượt và đang làm: tài liệu, phép thử đọc tài liệu, dòng ma trận. `AD-57`, `AD-58`, `AD-59` và `AD-60` (phần ngoài tín hiệu nghiệm thu của bốn module) còn mở; thứ tự của chúng so với AD-56 do review 8 lần thứ {R['next_review_no']} xếp.")
c.swap("| Việc kế |", "`AD-56` (bộ nhận webhook đầu tiên và phép thử dòng 5) làm cùng module tích hợp có webhook, sau AD-09.",
       "`AD-56` (bộ nhận webhook đầu tiên và phép thử dòng 5) làm cùng module tích hợp có webhook, sau AD-19.")
for module, item in (("AGY-03", "AD-58"), ("SAA-05", "AD-59"), ("MKT-14", "AD-60")):
    c.swap("| Việc kế |", f"phần ngoài tín hiệu nghiệm thu của {module} lập hạng mục riêng khi bắt đầu", f"phần ngoài tín hiệu nghiệm thu của {module} là {item}")
CP = "**Checkpoint cho lượt kế (ghi lúc"
rest = c.rows[c._line(CP)]
trust_text(rest)
REST_START = "sau khi đổi `app/` hay `migrations/`: `auto_runtime_lock.py check`"
assert rest.count(REST_START) == 1
REST = rest[rest.index(REST_START):]
assert REST.endswith("không tự tạo lịch mới."), REST[-60:]
MODELS = re.search(r"\(mẫu: `\$W/tmp/.*?lần rà 32\)", rest).group(0)
OLD_MODELS = "`$W/tmp/r66.py` cho lượt review 8,"
assert MODELS.count(OLD_MODELS) == 1, MODELS[:120]
NEW_MODELS = MODELS.replace(OLD_MODELS, f"`$W/tmp/r73.py` cho lượt kết thúc giai đoạn, {OLD_MODELS}")
c.fact(tool_runs=sorted({int(x) for x in re.findall(r"/r(\d\d)", NEW_MODELS)}))
assert c.rows[c._line("| Việc kế |")].count(OLD_MODELS) == 1
c.swap("| Việc kế |", OLD_MODELS, f"`$W/tmp/r73.py` cho lượt kết thúc giai đoạn, {OLD_MODELS}")
c.tail("| Việc kế |", "Việc kế: kết thúc giai đoạn (bộ có PostgreSQL đầy đủ trên lab, báo cáo giai đoạn ở lưu trữ phần A) rồi `AD-19`.",
       f"Giai đoạn bốn module đã kết thúc ở lượt {AT} ngày {DAY['day']}. Việc kế: `AD-19` đang làm, rồi `AD-56`.")
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ 2026-12-13, {LOCK} đến {AT}: `AD-19` (IN_PROGRESS), không gọi mô hình. Kết thúc giai đoạn bốn module trong sandbox: {RESULTS}; báo cáo giai đoạn ở lưu trữ phần A; mở AD-19 bằng phiếu ở mục 8 (`{HEAD_CODE}`) |")
c.replace("| Lịch |",
          f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất {DAY['day']} lúc {APPF['app']['checked']}). Ứng dụng báo `enabled` {APPF['app']['enabled']}, trạng thái `{APPF['app']['status']}`. {words(N['run']).capitalize()} lượt định kỳ có khóa tính đến lượt này; "
          f"trong đó {words(N['prev'])} lượt có tiến triển và một lượt có khóa mà không ra kết quả kiểm chứng (lượt 13:13 ngày 13/12/2026); {words(values[3])} lượt không có khóa; "
          f"review 8 gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)} (lần thứ {sched.group(3)}), lần thứ {sched.group(4)} mở ở lượt {sched.group(5)}; "
          f"lần rà 32 gần nhất ở đầu lượt {sched.group(6)} ngày {sched.group(7)} (lần thứ hai), lần kế ở đầu lượt {sched.group(8)} |")
c.counters(values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1, review_note)
c.tail("| Kế tiếp |", "rồi `AD-19`, sau đó `AD-56`",
       f"rồi `AD-19`, sau đó `AD-56`; Lượt {N['run']} ({AT}): kết thúc giai đoạn bốn module (bộ có PostgreSQL đầy đủ ở lượt {S} đến {E} trên cây `{R['tree']}`: {R['passed']} đạt, {R['failed']} lỗi, {R['skipped']} bỏ qua; báo cáo giai đoạn ở lưu trữ phần A), mở AD-19 bằng phiếu (`{HEAD_CODE}`)")
c.replace(CP,
          f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY['day']}).** Việc ưu tiên: lượt {N['next_run']} mở đầu bằng review quản trị lần thứ {R['next_review_no']} (sổ định lần này mở ở lượt {R['review8_run']}, sau {words(values[4] + 1)} lượt có tiến triển kể từ review 8 ở đầu lượt {REVIEW8_HEAD}; nếu review đọc rằng phải đủ tám lượt thì dời và ghi lý do ở kết luận của báo cáo giai đoạn ở lưu trữ phần A; đặt lại bộ đếm «từ review 8»), "
          f"rồi tiếp tục `AD-19` (phiếu ở mục 8, đã mở ở lượt {N['run']}; khóa lượt lấy bằng mã `AD-19`) theo trường 6 và trường 8 của phiếu: tài liệu `docs/AMC-THREAT-MODEL-STAGE3.md` cho bốn module (tài sản, chủ thể, ranh giới tin cậy, từng điểm cuối trong {T['routes']} thao tác với lớp giữ ở ứng dụng và ở cơ sở dữ liệu và phép thử chứng minh), phép thử `tests/test_threat_model_stage3.py` đọc tài liệu, dòng mới của ma trận; số bảng và chính sách trên lab đo bằng catalog, không bằng biểu thức chính quy (số đếm theo biểu thức trong `inventory.json` của lượt này không dùng). "
          "Review xếp thứ tự của AD-19, AD-56 và bốn hạng mục phần ngoài tín hiệu nghiệm thu (AD-57, AD-58, AD-59, AD-60; ba hạng mục cuối lập ở lượt này theo quy tắc ở mục 9). "
          "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). "
          "Bắt đầu bằng: phiếu AD-19 ở mục 8 (trường 4 dẫn mẫu ở `docs/PR16-ONBOARDING.md`), `$W/evidence/AD-19/inventory.json`, bốn phiếu đã đóng ở lưu trữ phần E, báo cáo giai đoạn ở lưu trữ phần A. "
          "Việc dang: không còn mã dở; cây sạch sau commit ghi sổ. "
          "Khâu chốt: tệp của hạng mục (tài liệu, phép thử, dòng ma trận) commit riêng trước guard (guard chỉ nhận sổ, lưu trữ, bài học và một số tệp theo mẫu tên: đọc guard trước khi dùng; guard trước commit ghi sổ dùng `$W/tmp/r72_guard.py`, tám số, bộ đếm «thất bại» có thể khác không); "
          f"một script mỗi lượt dùng lớp `Closing` của `$W/tmp/run_close.py` {NEW_MODELS}; {REST}")

# --- section 8: two sentences in the sheet of AD-19 -----------------------------------------------------------------------------------------
start = c._line(BRIEF)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
trust_text(*[row for row in c.rows[start:end] if re.match(r"^\| 1[45]\. ", row)])
c.brief(BRIEF, "15. Stop, rollback, handoff", f"Lượt {AT} ngày {DAY['day']}: mở phiếu trong lúc bộ đầy đủ chạy ở nền; lượt này chỉ làm phần kết thúc giai đoạn, việc của hạng mục chưa bắt đầu.")
c.brief(BRIEF, "14. Required evidence", f"Thêm ở lượt {AT}: `full-run.json` (số đo bộ đầy đủ do `r62_parse.py` đọc từ log), `inventory.json`, `closing-facts-73.json`, `summary-lines-73.txt`.")

# --- the archive: the stage report above the M3 report, the journal row, two decisions, one measurement row, one lesson ---------------
W0, W1, W2 = G["widths"]
AD44 = f"(g) {R['still']} phép thử của AD-44 vẫn đỏ trên lược đồ 27." if R["still"] else "(g) Ba phép thử của AD-44 đã đạt ở lần chạy này."
REPORT = [
    f"**Báo cáo kết thúc giai đoạn bốn module trong sandbox · đóng lúc {AT} ngày {DAY['day']} · mức L3 trong phòng lab, chưa nghiệm thu nghiệp vụ (L4).**",
    "",
    f"Phạm vi đo: bốn module SAA-09 (AD-06), AGY-03 (AD-07), SAA-05 (AD-08) và MKT-14 (AD-09), mỗi hạng mục đã đóng ở mức L3 trong lab (phiếu ở phần E); sáu tiêu chí của giai đoạn ở mục 9 của sổ; bộ mặc định có nhánh PostgreSQL đầy đủ chạy lại trên cây `{R['tree']}` ({S} đến {E} ngày {DAY['day']}). Toàn bộ do một mô hình, một phiên tạo và tự kiểm; chưa có reviewer độc lập.",
    "",
    f"**1. Sáu tiêu chí, đối chiếu bằng chứng.** (1) Mỗi module có một phép thử đi hết tín hiệu nghiệm thu của nó, đạt trên SQLite và trên PostgreSQL lab (bốn phép thử, nêu ở «Kết quả» của từng phiếu ở phần E). "
    f"(2) {T['tables']} bảng mới có {T['policies']} chính sách dòng và {T['triggers']} trigger trên PostgreSQL, với phép thử âm dùng bản ghi thật của scope khác (người của tenant khác, người liên hệ của khách khác trong cùng tenant; gửi hai lần, không ghi gì, có đối chứng), ở API và ở SQL thô trên lab. "
    f"(3) {T['events']} sự kiện audit cho thao tác ghi của nhân viên (hỗ trợ sự cố {T['per_module']['support_desk']}, thương mại {T['per_module']['commercial']}, thanh toán {T['per_module']['billing']}, PR & Influence {T['per_module']['influence']}); mỗi module có phép thử đếm sự kiện; đột biến tắt ghi audit làm phép thử đỏ ở cả hai nhánh ở thanh toán và PR & Influence (phiếu ghi «đo ở lượt {T['mutation_runs'][0]}» và «đo ở lượt {T['mutation_runs'][1]}»), còn hai phiếu kia ghi «đỏ khi tắt ghi audit trong bộ nhớ». "
    f"(4) Bốn trang trong workspace cho đúng người nhận, hành trình Chromium ở {W0} px, {W1} px và {W2} px, sáng và tối, bằng bàn phím; bốn hành trình cùng đạt trên cây `{FLOOR_CODE}` ({B['passed']} đạt, {d(B['seconds'])} s). "
    f"(5) Ruff đạt; bộ mặc định trên SQLite không giảm sàn ({F['passed'] + F['skipped']} thu thập, {F['passed']} đạt, {F['skipped']} bỏ qua ở lần đo sau cùng của giai đoạn); fingerprint runtime ghi sau mỗi lần đổi `app/` hay `migrations/` ({L['fingerprints']} fingerprint trong tệp khóa). "
    "(6) Tài liệu của bốn module ghi mức L3 trong lab, phần chưa làm và quyết định chờ chủ dự án.",
    "",
    f"**2. Bộ đầy đủ có PostgreSQL.** Trên cây `{R['tree']}`, {S} đến {E}: {R['passed']} đạt, {R['failed']} lỗi ({known_text}; {VERDICT}), {R['skipped']} bỏ qua, {R['subtests']} subtest đạt ({d(R['seconds'])} s theo pytest, {R['wall']} s theo đồng hồ; mã thoát {R['exit']}). "
    f"So với lần sau M3: đạt {signed(DP)}, lỗi {signed(DF)}, bỏ qua {signed(DS)}. Lần này chạy với `-rs` nên mọi phép thử bỏ qua gọi được tệp và dòng. Ba phép thử của AD-44 vẫn là nợ của hạng mục đó.",
    "",
    "**3. Từng module còn thiếu gì và vì sao.** Giai đoạn chỉ đo tín hiệu nghiệm thu của từng module ở `docs/AMC-WORK-BREAKDOWN.md`; phần còn lại của module chưa làm và nay có hạng mục riêng: "
    "SAA-09: help center, feature flag, cấu hình model, connector, giá nội bộ (AD-57, đã có từ lúc mở AD-06; tài liệu module còn kể ticket và thông báo quá hạn). "
    "AGY-03: proposal, service catalog, báo giá, order, hợp đồng, phụ lục, hóa đơn, thuế, chữ ký số, thông báo khi có bản mới (AD-58). "
    "SAA-05: nhà cung cấp thanh toán, hóa đơn, thuế, hoàn tiền, tính tiền theo tỷ lệ, nhắc nợ, dùng thử và tín dụng, bảng điều khiển gói của người vận hành; cổng cấp việc mới là một đơn vị của module, chưa nối vào đường điều phối thật (AD-59). "
    "MKT-14: nghiên cứu và chọn KOL, media list, thông cáo báo chí, thư liên hệ, mẫu phát ngôn và «giữ đúng phạm vi», hợp đồng, giá và thù lao, hậu cần sự kiện, đo lường; «bàn giao» của brief mới là một lượt chuyển trạng thái (AD-60). "
    "Vì sao chưa làm: các phần này cần quyết định của chủ dự án (ai ký phía agency, trường nào làm một bản phạm vi có giá trị pháp lý; nhà cung cấp thanh toán và cách tính tiền; ai duyệt ở tenant không có người liên hệ của khách) hoặc thuộc tích hợp với bên ngoài; chúng không nằm trong tín hiệu nghiệm thu nên không chặn việc đóng giai đoạn. Đọc «bốn module đã làm xong» là đọc quá mức.",
    "",
    "**4. Người dùng nào được hưởng lợi?** Chưa có người dùng thật nào được hỏi hay hưởng lợi: chưa đo. Người mà bốn module phục vụ là người của một agency: nhân viên viết hợp đồng, xử lý sự cố, cấp việc, viết brief truyền thông; chủ tenant quản lý thuê bao; người liên hệ của khách ký hợp đồng, xác nhận điều kiện khôi phục và duyệt từng mục của brief. Bằng chứng của giai đoạn là về khả năng kiểm trong lab, không phải về giá trị đã đến tay người dùng.",
    "",
    "**5. Họ có thể giao việc gì cho AMC?** Trong lab, với dữ liệu tổng hợp: lập hợp đồng phạm vi công việc và ký đúng bản đã đọc; báo một sự cố, nhận việc, thêm và xác nhận điều kiện khôi phục rồi đóng sự cố; đăng ký thuê bao, đổi gói, hủy và cấp việc có đối chiếu theo kỳ; viết brief truyền thông, duyệt từng mục theo số bản và digest rồi bàn giao. Ngoài lab: chưa có việc nào.",
    "",
    "**6. Điều gì chưa được chứng minh?** (a) Chưa có người dùng thật, khách thật, dữ liệu kinh doanh thật. (b) Cổng cấp việc chưa nối vào đường điều phối thật; «bàn giao» của brief chưa nối vào đường bàn giao bản giao. (c) Tenant không có người liên hệ của khách chưa có ai duyệt mục của brief; tenant tạm ngưng chưa có trạng thái (AD-52). "
    "(d) Ma trận phép thử âm chưa có dòng nào dẫn tới phép thử của bốn module; chưa có threat model (AD-19, đang mở), đánh giá bảo mật độc lập, audit kháng can thiệp, lọc bí mật trong log, hạn mức tần suất, header bảo mật, SBOM (AD-14 đến AD-18). "
    "(e) Các tệp phép thử hành trình mà bộ mặc định không thu thập (AD-38) chưa chạy lại sau các thay đổi của giai đoạn, trừ bốn hành trình của bốn module. (f) Năng lực AI: benchmark với model trình diễn chờ chủ dự án (AD-35), catalog còn nhãn `specification_only`. "
    + AD44,
    "",
    f"**7. Chi phí thực hiện là bao nhiêu?** Phí nhà cung cấp mô hình của giai đoạn: 0 (bốn phiếu ghi không gọi mô hình; lượt này cũng không). Từ commit mở phiếu AD-06 (`{STAGE_FIRST}`) đến cây trước lượt này: {G['stage_commits']} commit, trong đó {G['stage_app']} commit chạm `app/` hoặc `migrations/`, {G['stage_tests']} commit chạm `tests/` (hai nhóm chồng nhau), {G['stage_other']} commit còn lại chỉ chạm `docs/`. Thời gian giữ khóa của từng lượt ghi ở bảng lượt; chưa trừ thời gian phiên đứng yên.",
    "",
    "**8. Còn thiếu gì để khách hàng thực sự sử dụng?** (a) AD-19 rồi AD-56 (bộ nhận webhook và phép thử dòng 5). (b) Bốn hạng mục phần ngoài tín hiệu nghiệm thu (AD-57 đến AD-60), thứ tự chờ review. (c) Các hạng mục bảo mật còn mở: AD-14 đến AD-18, AD-41, AD-44, AD-45, AD-52. (d) Năng lực AI chưa chứng minh; M2 chờ chủ dự án (XD-02, AD-35, AD-49, AD-50, AD-51). (e) Chưa có người dùng thật và dữ liệu thật; cổng phát hành vẫn đóng theo `docs/SECURITY_AND_GA_BLOCKERS.md`.",
    "",
    f"**Kết luận.** Giai đoạn bốn module trong sandbox đạt sáu tiêu chí đã ghi ở mục 9 của sổ, ở mức L3 trong phòng lab, theo cách đối chiếu của vòng tự động; không phải nghiệm thu nghiệp vụ. Bộ đầy đủ có PostgreSQL chạy lại trên cây sau giai đoạn: {R['passed']} đạt, {R['failed']} lỗi ({known_text}; {VERDICT}). Phần ngoài tín hiệu nghiệm thu của bốn module đã có hạng mục riêng. Sản phẩm chưa chứng minh được giá trị cho người dùng thật qua giai đoạn này; hai bộ đếm nghiệm thu không đổi.",
    "",
    "**Thách thức dành cho người phản biện ở mức giai đoạn.** (1) Một mô hình, một phiên viết mã, phép thử, tài liệu và cả báo cáo này; «đạt sáu tiêu chí» là tự đối chiếu, chưa có người phản biện độc lập. (2) Phép thử âm chứng minh mã chặn kèm đối chứng dương; chưa chứng minh người dùng thật dùng được đường dương. "
    "(3) Trên lab, đột biến bỏ bộ lọc theo khách của ứng dụng ở module PR & Influence không làm phép thử đỏ vì chính sách dòng giữ: dữ liệu được giữ bởi cơ sở dữ liệu, nhưng phép thử không tự chứng minh lớp ứng dụng ở nhánh đó. (4) Bốn hành trình duyệt dùng tài khoản tổng hợp, chạy trên máy phát triển, không thuộc bộ mặc định và không có CI. "
    "(5) Bộ đầy đủ vẫn có ba phép thử đỏ của AD-44 và các phép thử nâng cấp `tests/check_*` chưa chạy lại với lược đồ 27. (6) Bốn hạng mục phần ngoài tín hiệu nghiệm thu mới có tên, chưa có phép đo giá trị; có thể là việc không cần làm cho V1. "
    "(7) «Đóng» nghĩa là phép thử đạt tín hiệu ở L3 trong lab; không có khách thật, không có doanh thu, không có ROI.",
]
# The stage report sits with the milestone reports, newest first (above the M3 report), under the review blocks.
m3 = [n for n, line in enumerate(c.arows) if line.startswith("**Báo cáo đóng milestone M3")]
assert len(m3) == 1 and not any(line.startswith("**Báo cáo kết thúc giai đoạn") for line in c.arows), m3
c.arows[m3[0]:m3[0]] = REPORT + [""]
c.journal(f"| 2026-12-13, {LOCK} đến {AT} | AD-19 | Kết thúc giai đoạn bốn module trong sandbox và mở AD-19. Lấy khóa với mã `AD-19`; đọc trọn sổ rồi khởi động ngay ở nền bộ mặc định có nhánh PostgreSQL đầy đủ trên lab (`AMC_TEST_PG=1`, lược đồ 27, chạy với `-rs`), trong lúc chờ lập phiếu {G['fields']} trường của AD-19 ở mục 8 và commit riêng (`{HEAD_CODE}`), soạn báo cáo giai đoạn. "
          f"Kết quả bộ đầy đủ trên cây `{R['tree']}` ({S} đến {E}): {R['passed']} đạt, {R['failed']} lỗi ({known_text}; {VERDICT}), {R['skipped']} bỏ qua, {R['subtests']} subtest đạt ({d(R['seconds'])} s theo pytest, {R['wall']} s theo đồng hồ); so với lần sau M3: đạt {signed(DP)}, lỗi {signed(DF)}, bỏ qua {signed(DS)}; mọi phép thử bỏ qua gọi được tệp và dòng nhờ `-rs`. "
          f"Báo cáo giai đoạn ở phần A (sáu tiêu chí với bằng chứng, bộ đầy đủ, từng module còn thiếu gì và vì sao, chi phí, thách thức phản biện). Lập ba hạng mục cho phần ngoài tín hiệu nghiệm thu: AD-58 (AGY-03), AD-59 (SAA-05), AD-60 (MKT-14), theo quy tắc ở mục 9; SAA-09 đã có AD-57. "
          f"Sửa các dòng còn ghi bộ đầy đủ «khoảng 43 phút» hay «lần gần nhất ở lượt 01:08» theo số đo thật. Lượt này không đổi mã, không chạy lại bộ mặc định trên SQLite (sàn không đổi). Fingerprint `{L['fp_short']}` không đổi. "
          f"Sổ của lượt này do một tác tử chỉ đọc đọc trọn ({WRAPPED} dòng bao), phiên làm việc đối chiếu bằng khác biệt với commit ghi sổ của lượt {N['prev']}: không có điều kiện dừng hay chặn; chỗ lệch đã biết: `Việc kế` ghi AD-19 mở phiếu «sau báo cáo» trong khi checkpoint ghi mở phiếu trong lúc bộ chạy (đã sửa theo checkpoint), và review lần thứ {R['next_review_no']} được định ở lượt {R['review8_run']} sau {words(values[4] + 1)} lượt có tiến triển, không phải tám. "
          f"| `{HEAD_CODE}` (phiếu AD-19), commit sổ, lưu trữ, bài học của lượt này | {RESULTS}; `$W/logs/{PREFIX}-*` | "
          f"Lượt {N['next_run']}: review 8 lần thứ {R['next_review_no']} ở đầu lượt, rồi làm AD-19 (tài liệu threat model, phép thử đọc tài liệu, dòng ma trận) |")
c.decision(f"| {DAY['day']} | Lập ba hạng mục AD-58, AD-59 và AD-60 cho phần ngoài tín hiệu nghiệm thu của AGY-03, SAA-05 và MKT-14 khi kết thúc giai đoạn bốn module | Mục 9 của sổ ghi «thiếu thì lập hạng mục riêng»; AD-57 đã lập theo cách này cho SAA-09; để phần thiếu trong văn xuôi của tài liệu module và phiếu thì nó không thấy trên bảng hạng mục | Giữ nguyên dạng ghi trong tài liệu module và phiếu, không lập hạng mục | Danh sách việc dài thêm ba hạng mục chưa có phép đo giá trị; review 8 lần thứ {R['next_review_no']} xếp thứ tự của chúng với AD-19 và AD-56 | Vòng tự động (quyết định về ghi sổ, đảo ngược được) |")
c.decision(f"| {DAY['day']} | Bộ đầy đủ trên PostgreSQL chạy với `-rs` | Lần trước ba trong bốn phép thử bỏ qua không gọi tên được vì lần chạy dùng `-q` không có `-rs` và không có junit XML; với `-rs` log có tệp và dòng của mọi phép thử bỏ qua | Thêm junit XML (một tệp bằng chứng nữa phải giữ và đối chiếu) | Dòng tổng kết ngắn trong log dài thêm; `-rs` thay tổ hợp mặc định nên log không còn dòng `FAILED` (lần này đọc tên phép thử lỗi từ đầu mục); lần sau dùng `-rfEs`; số đo không đổi | Vòng tự động (quyết định kỹ thuật, đảo ngược được) |")
c.measure(f"| Bộ mặc định có nhánh PostgreSQL đầy đủ, cây `{R['tree']}`, lượt {S} đến {E} ngày {DAY['day']} | {R['passed']} đạt, {R['failed']} lỗi ({known_text}; {VERDICT}), {R['skipped']} bỏ qua, 0 xfail, {R['subtests']} subtest đạt ({d(R['seconds'])} s theo pytest, {R['wall']} s theo đồng hồ; mã thoát {R['exit']}). Bỏ qua ở: " + ", ".join(SKIP) + ". Chạy khi kết thúc giai đoạn bốn module |")
c.lesson(f"Bộ đầy đủ trên PostgreSQL chạy với `-rs`: lần chạy trước không gọi tên được ba phép thử bỏ qua; với `-rs` log có dòng SKIPPED kèm tệp và dòng của mọi phép thử bỏ qua, đủ để đối chiếu mà không cần junit XML. Chú ý `-rs` thay tổ hợp mặc định nên log không còn dòng `FAILED`: đọc tên phép thử lỗi từ đầu mục, hoặc dùng `-rfEs` từ lần sau. Lượt {N['run']} cũng cho thấy một lượt kết thúc giai đoạn vừa giữ khóa vừa chờ bộ đầy đủ (khoảng {WALL_MIN} phút theo đồng hồ): khởi động bộ ở nền ngay sau khi đọc sổ, việc còn lại (phiếu của hạng mục mới, báo cáo, script ghi sổ) làm trong lúc chờ.")
fresh = [line for line in c.rows if line not in c.old] + [line for line in c.arows if line not in c.aold]
assert not any("{'" in line for line in fresh) and not any("{c." in line for line in fresh), "a dict repr or an expression leaked into a new line"
for line in fresh:
    if line.startswith(f"| {DAY['day']} | ") or line.startswith(f"| 2026-12-13, {LOCK} đến "):
        assert line.count(" | ") == 5, ("a decision row or the journal row must have six cells", line[:90])
    if line.startswith("| Bộ mặc định có nhánh PostgreSQL đầy đủ, cây ") or line.startswith("| Bộ test đầy đủ trên PostgreSQL mất"):
        assert line.count(" | ") == (1 if line.startswith("| Bộ mặc định có nhánh") else 3), ("a measurement row has two cells, a risk row four", line[:90])
    if line.startswith(("| Lỗi mới ở bộ đầy đủ có PostgreSQL:", "| AD-58 |", "| AD-59 |", "| AD-60 |")) or any(line.startswith(f"| {code} |") for code in NEW_ITEMS):
        assert line.count(" | ") == 3, ("a risk row and an item row have four cells", line[:90])
STALE = ["còn kết thúc giai đoạn", "khoảng 43 phút", "mở bằng phiếu ở mục 8 sau báo cáo đó", "Việc kế: kết thúc giai đoạn", "lượt mở cũng là lượt kết thúc giai đoạn bốn module | IN_PROGRESS |",
         "lập hạng mục riêng khi bắt đầu"]
left = [(phrase, n + 1) for phrase in STALE for n, line in enumerate(c.rows) if phrase in line]
assert not left, left
print(json.dumps({"run": RUN | {"wall_minutes": WALL_MIN, "new": NEW, "gone": GONE}, "stage": G, "modules": {k: T[k] for k in ("tables", "policies", "triggers", "routes", "events", "tests")},
                  "counters": [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1], "tally": dict(tally), "items": len(items), "skipped": SKIP,
                  "report_lines": len(REPORT), "calls": CALLS, "app": APPF["app"], "fp": L["fp_short"]}, ensure_ascii=False, default=str))
print(c.write())
if not DRY:
    facts = {"head": H["head"], "backup": H["backup"], "at": AT, "day": DAY["day"], "read_at": NOW.strftime("%Y-%m-%d %H:%M:%S"), "run": N["run"],
             "full_run": RUN | {"wall_minutes": WALL_MIN, "new_failures": NEW, "gone": GONE, "known": KNOWN, "skipped_at": skipped_at},
             "stage": G, "modules": {k: T[k] for k in ("tables", "policies", "triggers", "routes", "events", "tests", "matrix_lines")}, "tally": dict(tally),
             "items": {"total": len(items), "done": DONE, "added": ["AD-58", "AD-59", "AD-60"] + NEW_ITEMS}, "counters": [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1],
             "counters_before": values, "report_lines": len(REPORT), "floor": F, "journeys": B, "calls": CALLS, "app": APPF["app"], "started": LOCK, "code": PREV, "prev_code": FLOOR_CODE,
             "brief_commit": HEAD_CODE, "wrapped": WRAPPED, "review8_head_run": REVIEW8_HEAD, "next_review_run": int(sched.group(5)), "next_r32_run": int(sched.group(8)), "triage": TRIAGE}
    (EVIDENCE / "closing-facts-73.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")
