"""Run 114 (AD-60u, item AD-60): the writing run of the closing of AD-60 at L3 in lab. The item commit (made before this script
runs) holds the three documents of the item: docs/INFLUENCE-OPERATIONS.md and the MKT-14 lines of docs/IMPLEMENTATION_STATUS.md
and docs/PR9-TRACEABILITY.md. No test ran in this run: the closing stands on the two measurements of run 113 on a tree whose code
equals the code of HEAD (checked by command: only files under docs/ differ). This script records the closing: the item row DONE,
the sheet of AD-60 moved from ledger section 8 to archive part E with the closing sentence, «Kết quả» and «Thách thức dành cho
người phản biện», the item count, the M3 paragraph and the «Giai đoạn» row, three risk rows of section 11 (one stale duration, one
phrase reading as a doubled word, one calling AD-60 in progress), «Hạng mục đang làm», «Việc kế», «Kế tiếp», «Lịch», «Lượt trước»
and the checkpoint; the counters; the journal row, one decision and one measurement; an erratum row directly below the journal row of run
113 (five cells for six columns: that row stays as committed because the archive only gains lines); one lesson.
Usage: r114.py <repo> <W> [--dry]"""
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git  # noqa: E402

PREFIX, PREV, ITEM, RUN, NEXT, ITEM_NEXT = "AD-60u", "70830ea", "AD-60", 114, 115, "AD-59"
EVIDENCE = W / "evidence" / "AD-60"
TMP = W / "tmp"
c = Closing(repo, W, DRY, "r114")
AT = c.clock()["at"]
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "
UNITS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
MIGRATIONS = ("001_briefs.sql", "002_execution.sql", "003_drafts.sql", "004_agreements.sql", "005_event_tasks.sql", "006_outcomes.sql", "007_withdrawal.sql")
FILES = ["docs/IMPLEMENTATION_STATUS.md", "docs/INFLUENCE-OPERATIONS.md", "docs/PR9-TRACEABILITY.md"]
c.fact(names=["AD-60", "AD-59", "AD-61", "AD-44", "AD-38", "AD-56", "AD-55", "SAA-05", "SAA-09", "MKT-14", "G-10", "WF-15"], tools=[
    "r114.py", "r113.py", "r112.py", "r86.py", "r79.py", "r107.py", "r90.py", "r82.py", "r76.py", "r114_patch_docs.py", "r114_doccheck.py", "007_withdrawal.sql",
    "app/billing.py", "app/billing_models.py", "tests/test_billing.py", "tests/browser_billing.py", "app/static/billing-desk.js", "migrations/billing_contract.py",
    "docs/PRODUCT_SPEC_V1.md", "r114-remarks.json", "r114-ledger-read.txt", "r114-clone"], caps=[700, 500], widths=[1440, 820, 390], fields_count=15)


def under100(value):
    if value < 10:
        return UNITS[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + ("lăm" if value % 10 == 5 else UNITS[value % 10]))
    tens = UNITS[value // 10] + " mươi"
    if value % 10 == 0:
        return tens
    return tens + (" mốt" if value % 10 == 1 else " lăm" if value % 10 == 5 else " " + UNITS[value % 10])


def words(value):
    if value < 100:
        return under100(value)
    assert value < 200, value
    rest = value - 100
    return "một trăm" if rest == 0 else ("một trăm lăm" if rest == 5 else "một trăm " + under100(rest))


def trust_text(*lines):
    c.trusted.update(m.group(0).replace(" ", "") for line in lines for m in NUMBER.finditer(line))


def seconds(hhmmss):
    hour, minute, second = (int(x) for x in hhmmss.split(":"))
    return hour * 3600 + minute * 60 + second


def read(name):
    return (repo / name).read_bytes().decode("utf-8").replace("\r\n", "\n")


def records_run(run):
    return git(repo, "log", "--format=%h", "-1", f"--grep=^AD-60 run {run} records").strip()


# --- facts: Git, the measured tree, the two measurements of run 113 ----------------------------------------------------------------------------
H = c.head()
assert H["backup"] == PREV and H["head"] != PREV, H
CODE = H["head"]
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
c.commits(PREV, {CODE: sorted(FILES)})  # exactly one commit since the records of run 113: the three documents of the item
assert git(repo, "log", "-1", "--format=%s", CODE).startswith("AD-60 closed at L3 in lab"), git(repo, "log", "-1", "--format=%s", CODE)
F113 = json.loads((EVIDENCE / "closing-facts-113.json").read_text(encoding="utf-8"))
MEASURE_RUN, MEASURE = F113["run"], F113["code"]
assert MEASURE_RUN == 113 and MEASURE == "ec7f755" and F113["provisional"] is False and F113["item"] == ITEM, (MEASURE_RUN, MEASURE)
SINCE = [f for f in git(repo, "diff", "--name-only", MEASURE, "HEAD").split() if f]
assert SINCE and all(f.startswith("docs/") for f in SINCE), SINCE  # the code tree equals the tree the two arms measured
c.fact(files_since_measure=len(SINCE))
P, J, L, S = F113["pg"], F113["journeys"], F113["lab_journeys"], F113["shards"]
assert (P["pg_passed"], P["pg_failed"], P["pg_skipped"], P["pg_subtests"], P["collected"], P["pg_exit"], P["pg_wall"], P["wall_minutes"]) == (1229, 3, 6, 43, 1238, 1, 3857, 64), P["pg_passed"]
assert (P["pg_seconds"], P["pg_started"], P["pg_ended"], F113["lock"], F113["at"], F113["day"]) == ("3843,49", "13:58", "15:02", "started=2026-12-15T13:58:00", "15:15", "15/12/2026")
assert len(P["new"]) == 0 and len(P["still"]) == 3 and len(P["failed"]) == 3 and P["failed"] == P["still"]
assert (J["browser_files"], J["server_files"], J["runnable_files"], J["journey_collected"]) == (45, 8, 37, 56)
assert (L["jl_passed"], L["jl_failed"], L["jl_skipped"], L["jl_seconds"], L["jl_started"], L["jl_ended"]) == (49, 3, 4, "477,59", "15:02", "15:10")
assert len(L["failed"]) == 3 and all(not t.startswith("tests/browser_influence") for t in L["failed"]) and sum(k for _, _, k in L["skipped_at"]) == 4
assert L["jl_passed"] + L["jl_failed"] + L["jl_skipped"] == J["journey_collected"]
JLLOG = (W / "logs" / "AD-60t-journeys-lab-1.log").read_bytes().decode("utf-8", errors="replace")
AUDIT_RED = c.fact(audit_red=len(re.findall(r"^E\s+AssertionError: (\[\{'label'|\{'surface')", JLLOG, re.M)))["audit_red"]  # the same count as r113.py: contrast audits of the shared helper
assert AUDIT_RED == L["jl_failed"] == 3, AUDIT_RED
c.fact(cells=[5, 6], blocker_cells=[4, 5], opened_run=92, pg=P | {"new": len(P["new"]), "still": len(P["still"]), "failed": P["failed"]}, journeys=J, lab_journeys=L | {"failed": L["failed"]},
       billing_alone_runs=F113["billing"]["billing_alone_runs"], billing_alone_passed=F113["billing"]["billing_alone_passed"], billing_alone_failed=F113["billing"]["billing_alone_failed"],
       audit_red=AUDIT_RED, measure_day=F113["day"], measure_run=MEASURE_RUN)
known_text = "3 phép thử đã biết của AD-44, do mã của revision lịch sử không khởi động ở cổng lược đồ 27"
assert F113["known_phrase"] == " lỗi đã biết" and c.rows[c._line("| Bộ đầy đủ có PostgreSQL |")].count(known_text) >= 1
JL_SHORT = f"{J['runnable_files']} tệp thu thập {J['journey_collected']} phép thử, {L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {L['jl_failed']} lỗi (cả {L['jl_failed']} là kiểm độ tương phản trong audit tiếp cận của module khác; tên ở dòng «Sàn test» và ở mục 11)"

# --- facts: the lock, the model, the automation, the previous release ---------------------------------------------------------------------------
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
assert CALLS["calls"]["used"] == 0, CALLS
APPF = c.automation(f"{PREFIX}-automation.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
LF = c.fact(lock_day=LOCKFULL.group(1), lock_at=LOCKFULL.group(2)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
DAY = c.fact(day=f"{LOCKDAY[8:]}/{LOCKDAY[5:7]}/{LOCKDAY[:4]}")["day"]
assert DAY == datetime.now().strftime("%d/%m/%Y"), DAY
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-60t-release.log")).group(1))["prev_release"]  # the release of run 113
assert PREV_RELEASE == "15:16:41", PREV_RELEASE
GAP = c.fact(gap=(seconds(LOCKFULL.group(2)) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 600, GAP
STAL = json.loads((TMP / "r114-stall.json").read_text(encoding="utf-8"))
STALL = c.fact(stall_minutes=STAL["minutes"], stall_from=STAL["last_write_before"][:5], stall_to=STAL["first_command_after"][:5], stall_wrote=STAL["last_write_before"], stall_resumed=STAL["first_command_after"])
assert seconds(STALL["stall_wrote"]) < seconds(LOCKFULL.group(2)) and STAL["repo_at_the_return"]["lock_present"] is False and STAL["repo_at_the_return"]["head"] == PREV, STAL
STALL_TEXT = (f"Lời gọi định kỳ của lượt này đến trước khi các công cụ được viết; phiên đứng từ {STALL['stall_from']} tới {STALL['stall_to']} ({STALL['stall_minutes']} phút theo hai lần đọc đồng hồ bằng lệnh) "
              "khi hai lời gọi định kỳ kế đến dồn vào phiên đang chạy; trong lúc đó không giữ khóa và repo không đổi (đối chiếu bằng lệnh khi phiên tiếp tục), rồi việc tiếp tục từ phần diễn tập đã xong")
HOLD113 = c.fact(hold_113=(seconds(PREV_RELEASE) - seconds(F113["lock"][-8:])) // 60)["hold_113"]  # minutes run 113 held the lock
assert HOLD113 == 78, HOLD113

# --- facts: the documents of the item commit, measured again by r114_doccheck.py --------------------------------------------------------------
DC = (EVIDENCE / "doccheck-114.txt").read_text(encoding="utf-8")
M_DC = re.search(r"RESULT: names (\d+) of (\d+) names found; statement checks (\d+) ok, (\d+) failed", DC)
PATCH = (TMP / "r114-patch-write.out").read_text(encoding="utf-8")
EDITS = c.fact(edits=int(re.search(r"RESULT: (\d+) edits written", PATCH).group(1)))["edits"]
DOC = c.fact(names_ok=int(M_DC.group(1)), names_total=int(M_DC.group(2)), statements_ok=int(M_DC.group(3)), statements_failed=int(M_DC.group(4)))
assert DOC["names_ok"] == DOC["names_total"] and DOC["statements_failed"] == 0 and EDITS == 10, (DOC, EDITS)
assert len(re.findall(r"^FAIL ", DC, re.M)) == 0 and DC.rstrip().endswith(f"{DOC['statements_ok']} ok, 0 failed"), DC[-120:]

# --- facts: the acceptance criteria of field 10 against the test files and the migrations, by command ------------------------------------------
ROUTE = r"@router\.(?:get|post|put|delete)\("
TESTF = r"^def (test_\w+)"
SQL = "\n".join(read("migrations/influence/" + n) for n in MIGRATIONS)
CN = c.fact(routes_brief=len(re.findall(ROUTE, read("app/influence.py"))), routes_execution=len(re.findall(ROUTE, read("app/influence_execution.py"))),
            rls_tables=len(re.findall(r"ENABLE ROW LEVEL SECURITY", SQL)), policies=len(re.findall(r"CREATE POLICY (\w+)", SQL)), triggers=len(re.findall(r"CREATE TRIGGER (\w+)", SQL)),
            api_test_functions=len(re.findall(TESTF, read("tests/test_influence_execution.py"), re.M)), journeys_execution=len(re.findall(TESTF, read("tests/browser_influence_execution.py"), re.M)),
            brief_test_functions=len(re.findall(TESTF, read("tests/test_influence.py"), re.M)), brief_journeys=len(re.findall(TESTF, read("tests/browser_influence.py"), re.M)), migrations=len(MIGRATIONS))
F111 = json.loads((EVIDENCE / "closing-facts-111.json").read_text(encoding="utf-8"))["counts"]
assert (CN["routes_brief"], CN["routes_execution"], CN["rls_tables"], CN["policies"], CN["triggers"], CN["api_test_functions"], CN["brief_test_functions"]) == (
    F111["routes_brief"], F111["routes_execution"], F111["rls"], F111["policies"], F111["triggers"], F111["tests_execution"], F111["tests_brief"]), (CN, F111)
assert CN["journeys_execution"] + CN["brief_journeys"] == F111["journeys"] == 6 and CN["journeys_execution"] == 5, CN


def passed(name):
    hits = re.findall(r"(\d+) passed in [\d.]+s", (W / "logs" / name).read_bytes().decode("utf-8", errors="replace"))
    assert hits, name
    return int(hits[-1])


LAB = [passed(n) for n in ("AD-60b-lab-4.log", "AD-60c-lab-final.log", "AD-60d-lab-final.log", "AD-60e-lab-final.log", "AD-60f-lab-final.log", "AD-60p-lab-2.log")]
assert LAB == [18, 26, 34, 42, 50, 54], LAB
c.fact(lab_parts=LAB)


def muts(name):
    rows = []
    for line in (W / "logs" / name).read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n").split("\n"):
        m = re.match(r"mutation \d+ \(def (\w+)\(.*\| (KILLED|SURVIVED OR NOT REVERTED)$", line)
        if m:
            rows.append((m.group(1), m.group(2) == "KILLED"))
    return rows


killed = lambda rows: sum(1 for _, k in rows if k)  # noqa: E731
prospect, draft_first, run95, task, outcome, withdraw = (muts(n) for n in ("AD-60b-mutate.log", "AD-60c-mutate.log", "AD-60d-mutate.log", "AD-60e-mutations.log", "AD-60f-mutations.log", "AD-60p-mutations.log"))
AGREEMENT = {"add_agreement", "approve_agreement", "record_contract", "revise_agreement"}
agreement, draft_again = [x for x in run95 if x[0] in AGREEMENT], [x for x in run95 if x[0] not in AGREEMENT]
table = (killed(prospect), len(prospect), killed(draft_first) + len(draft_again), len(draft_first), killed(agreement), len(agreement), killed(task) + 1, len(task), killed(outcome), len(outcome), killed(withdraw), len(withdraw))
assert table == (5, 5, 6, 6, 4, 4, 5, 5, 4, 4, 8, 8) and all(k for _, k in draft_again), table
MUT = c.fact(mut_killed=[table[0], table[2], table[4], table[6], table[8], table[10]], mut_total=[table[1], table[3], table[5], table[7], table[9], table[11]])["mut_killed"]
assert MUT == [5, 6, 4, 5, 4, 8]


def listing(parts):  # "a, b và c"
    return ", ".join(parts[:-1]) + " và " + parts[-1]


MUTLIST = listing([f"{k}/{t}" for k, t in zip(MUT, [5, 6, 4, 5, 4, 8])])
LABLIST = listing([str(x) for x in LAB])

# --- facts: the read-only agents and the wrapped ledger the reader read ---------------------------------------------------------------------------
WRAPPED = (TMP / "r114-ledger-w.txt").read_text(encoding="utf-8").split("\n")
while WRAPPED and WRAPPED[-1] == "":
    WRAPPED.pop()
prev_ledger = TMP / "r114-ledger-prev.txt"
prev_ledger.write_text(git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md"), encoding="utf-8", newline="\n")
import subprocess  # noqa: E402

subprocess.run([sys.executable, "-X", "utf8", str(TMP / "r42_wrap_generic.py"), str(prev_ledger), str(TMP / "r114-ledger-prev-w.txt"), "1500"], check=True, capture_output=True)
assert (TMP / "r114-ledger-prev-w.txt").read_text(encoding="utf-8") == "\n".join(WRAPPED) + "\n", "the wrapped file the reader read is not the ledger at the previous records commit"
REPORT = (TMP / "r114-ledger-read.txt").read_text(encoding="utf-8")
LINES = c.fact(lines=len(WRAPPED))["lines"]
assert REPORT.startswith("LINES READ: ") and int(REPORT.split("\n")[0].split(": ")[1]) in (LINES, LINES + 1) and "NOTES FOR THE NEXT WRITER" in REPORT, (REPORT[:40], LINES)
READER_META = json.loads((TMP / "r114-agent-meta.json").read_text(encoding="utf-8"))
FIRST = json.loads((TMP / "r114-agent-meta-first.json").read_text(encoding="utf-8"))["first_completion"]
AG = c.fact(agent_tokens=FIRST["subagent_tokens"], agent_tool_uses=FIRST["tool_uses"], agent_seconds=FIRST["duration_ms"] // 1000,
            agent_again_tokens=READER_META["totalTokens"], agent_again_tool_uses=READER_META["totalToolUseCount"])
ANSWERED = datetime.fromisoformat(READER_META["completedAt"].replace("Z", "+00:00"))
BEFORE_LOCK = c.fact(answered_again=ANSWERED.astimezone().strftime("%H:%M:%S"))["answered_again"]
assert seconds(BEFORE_LOCK) < seconds(LOCKFULL.group(2)), (BEFORE_LOCK, LOCK)  # both answers came before the lock of this run
HELPER_META = json.loads((TMP / "r114-helper-meta.json").read_text(encoding="utf-8"))
HG = c.fact(helper_tokens=HELPER_META["totalTokens"], helper_tool_uses=HELPER_META["totalToolUseCount"], helper_seconds=HELPER_META["totalDurationMs"] // 1000)
REMARKS = json.loads((TMP / "r114-remarks.json").read_text(encoding="utf-8"))
assert REMARKS["total"] == 7 and len(REMARKS["edited"]) == 2 and len(REMARKS["kept"]) == 5, REMARKS
BLOCKER = c.fact(blocker=[4, 5], remarks_total=REMARKS["total"], remarks_edited=len(REMARKS["edited"]), remarks_kept=len(REMARKS["kept"]))["blocker"]
RISK1 = c.rows[c._line("| Bộ test đầy đủ trên PostgreSQL mất khoảng")]
M_RISK1 = re.search(r"mất khoảng (\d+) phút theo đồng hồ \((\d+) s ở lần gần nhất\)", RISK1)
OLDM = c.fact(old_minutes=int(M_RISK1.group(1)), old_seconds=int(M_RISK1.group(2)))
assert (OLDM["old_minutes"], OLDM["old_seconds"]) == (51, 3042), OLDM
REMARK_TEXT = (f"{words(REMARKS['total']).capitalize()} nhận xét của bản đọc kiểm bằng lệnh trước khi dùng: {words(len(REMARKS['edited']))} đúng và đã sửa ở lượt này "
               f"(dòng rủi ro «Bộ test đầy đủ trên PostgreSQL» ở mục 11 còn ghi {OLDM['old_minutes']} phút và {OLDM['old_seconds']} s, nay {P['wall_minutes']} phút và {P['pg_wall']} s theo số đo của lượt {MEASURE_RUN}; "
               f"cụm «tác tử chỉ đọc đọc sổ» ở dòng rủi ro «Quy tắc hai giờ của khóa» đọc như lặp chữ, nay «tác tử chỉ đọc đang đọc sổ»), "
               f"{words(len(REMARKS['kept']))} giữ nguyên: lịch sử đúng tính đến lượt được ghi, một dòng blocker {BLOCKER[0]} ô cho {BLOCKER[1]} cột đã biết từ lượt 108 và định nghĩa bộ đếm có ghi ngay trong ô của nó (rà 32: «review 8 không đổi số này»).")
READ_TEXT = (f"Sổ đọc trọn bởi một tác tử chỉ đọc ({LINES} dòng bọc; bản đọc trả lời trước khi lấy khóa, {AG['agent_tokens']} token và {AG['agent_tool_uses']} lần dùng công cụ, "
             f"trả lời lại nguyên văn khi được hỏi lần hai với {AG['agent_again_tokens']} token); một tác tử thứ hai dựng công cụ vá và kiểm ba tài liệu trên bản sao và diễn tập ({HG['helper_tokens']} token, {HG['helper_tool_uses']} lần dùng công cụ).")
trust_text(REMARK_TEXT, READ_TEXT)

# --- counters, schedule, items ------------------------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [113, 111, 2, 27, 6, 14], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5)) == ("13", "14", "115"), sched and sched.groups()
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
assert values[0] + 1 == RUN
N_R32 = int(re.search(r"lần rà 32 gần nhất ở đầu lượt \d\d:\d\d ngày \d\d/\d\d/\d{4} \(lần thứ \w+\), lần kế ở đầu lượt (\d+) ", lich).group(1))
assert N_R32 == 131 and values == F113["counters_after"]
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
TALLY_DELTA = c.fact(tally_delta=len(tally_lines) - folded_before, tally_before=folded_before, tally_after=len(tally_lines))["tally_delta"]
assert TALLY_DELTA >= 0 and values[3] == folded_before and all(re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d BUSY AD-60$", line) for line in tally_lines[folded_before:]), (len(tally_lines), folded_before)
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + TALLY_DELTA, values[4] + 1, values[5] + 1]
items = [r for r in c.rows if re.match(ITEM_ROW, r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
blocked = [r.split("|")[1].strip() for r in items if r.rstrip().endswith("| BLOCKED-OWNER |")]
assert (len(items), tally["DONE"], tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"], blocked) == (62, 24, 34, 1, 3, ["AD-35", "AD-49", "AD-50"]), (len(items), tally, blocked)
TALLY_BEFORE = dict(tally)
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
ORDINAL, PREV_ORDINAL = words(RUN - 88), words(values[0] - 88)
N = c.fact(run=RUN, prev=values[0], next_run=NEXT, next_review_no=int(sched.group(4)), next_r32=N_R32, counters=values, lines=LINES, ordinal=ORDINAL, items_before=len(items))
assert (ORDINAL, PREV_ORDINAL, words(RUN), words(values[1] + 1), words(values[3] + TALLY_DELTA)) == ("hai mươi sáu", "hai mươi lăm", "một trăm mười bốn", "một trăm mười hai", "hai mươi bảy"), (ORDINAL, PREV_ORDINAL, words(RUN), words(values[1] + 1), words(values[3] + TALLY_DELTA))

# --- section 8: fields 5, 10, 11, 14 and 15 of the AD-60 sheet grow, then the sheet moves to archive part E ------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)]
trust_text(*(c.rows[i] for i in range(start, end)))
T5 = f"Lúc đóng (lượt {RUN}, {AT} ngày {DAY}): ba tài liệu của hạng mục hoàn tất ở `{CODE}`; cây mã bằng cây đã đo ở lượt {MEASURE_RUN} (`{MEASURE}`), chỉ tệp dưới `docs/` đổi kể từ đó (đối chiếu bằng lệnh)."
T10 = (f"Đối chiếu lúc đóng lượt {RUN} ({AT} ngày {DAY}) bằng lệnh trên cây `{CODE}`: {CN['routes_brief']} route của brief và {CN['routes_execution']} route của pha thực thi; {CN['rls_tables']} bảng bật RLS, "
       f"{CN['policies']} chính sách dòng, {CN['triggers']} trigger; {CN['api_test_functions']} hàm phép thử API và {CN['journeys_execution']} hành trình Chromium của pha thực thi; "
       f"phép thử đạt trên lab theo từng phần {LABLIST}; lần chạy đột biến cuối của từng phần bắt đủ {MUTLIST}. Mọi tiêu chí trên đạt, bằng chứng hai nhánh ở mục trên (lượt {MEASURE_RUN}). Đóng ở mức L3 trong lab.")
T11 = (f"Lượt {RUN}: không chạy lại phép thử (cây mã bằng cây đã đo ở lượt {MEASURE_RUN}). Kiểm tài liệu bằng lệnh (`$W/tmp/r114_doccheck.py`): {EDITS} sửa đổi ở ba tài liệu, "
       f"{DOC['names_ok']}/{DOC['names_total']} tên và {DOC['statements_ok']} khẳng định đạt, lần in trước commit và lần in sau commit giống nhau.")
T14 = (f"Thêm lượt {RUN}: `$W/evidence/AD-60/` (nhãn lượt {RUN}: `closing-facts-114.json`, `doccheck-114.txt`, `guard-114.log`, `labels-114.txt`, `close-receipt-114.txt`, `spotcheck-114.txt`), "
       f"`$W/tmp/r114.py`, `r114_patch_docs.py`, `r114_doccheck.py`.")
T15 = (f"Bàn giao từ lượt {RUN}: `AD-60` đóng ở mức L3 trong lab (phiếu, kết quả và thách thức phản biện chuyển sang lưu trữ phần E); lượt {NEXT} mở bằng review quản trị lần thứ {N['next_review_no']}, "
       f"rồi mở `{ITEM_NEXT}` bằng phiếu 15 trường ở mục 8 trước khi viết mã.")
for field, text in (("5. Current baseline commit", T5), ("10. Acceptance criteria", T10), ("11. Test requirements", T11), ("14. Required evidence", T14), ("15. Stop, rollback, handoff", T15)):
    assert not any(ch in text for ch in "{}"), field
    c.brief(HEADING, field, text)
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
assert GROWN["10"] <= 700 and GROWN["11"] <= 500 and max(GROWN.values()) <= 900, GROWN
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("5", "10", "11", "14", "15")), GROWN
for name in FILES + ["app/billing.py", "app/billing_models.py", "tests/test_billing.py", "tests/browser_billing.py", "app/static/billing-desk.js", "migrations/billing_contract.py", "docs/PRODUCT_SPEC_V1.md"]:
    assert (repo / name).exists(), name
for name in ("r107.py", "r90.py", "r82.py", "r76.py", "r79.py", "r86.py", "r112.py", "r113.py", "r114.py"):
    assert (TMP / name).exists(), name
assert any(line.startswith("### AD-08 · ") for line in c.arows), "the sheet of AD-08 is not in the archive"  # the starting point named for the next item

sheet = list(c.rows[start:end])
while sheet and sheet[-1] == "":
    sheet.pop()
assert len(sheet) == 24 or len(sheet) == 23, len(sheet)
assert len(sheet) == 23 and sheet[6] == "| Trường | Nội dung |" and sheet[22].startswith("| 15. Stop, rollback, handoff |"), (len(sheet), sheet[6], sheet[-1][:40])
assert c.rows[start - 1] == "" and c.rows[end - 1] == "" and c.rows[end].startswith("## 9. Milestone hiện tại và tiêu chí")
del c.rows[start:end]

OPENED = git(repo, "log", "--format=%h", "-S", HEADING, "--", "docs/AMC-AUTO-DEV-LEDGER.md").splitlines()[-1]
assert OPENED == git(repo, "log", "--format=%h", "-1", "--grep=^Record run 92: open AD-60").strip(), OPENED  # the sheet was opened by the records commit of run 92, before any code
c.fact(opened=OPENED)
HIST = {run: json.loads((EVIDENCE / f"closing-facts-{run}.json").read_text(encoding="utf-8")) for run in (92, 93, 94, 95, 96, 97, 100, 101, 102, 105, 106, 108, 109, 110, 111, 112)}
assert all(doc.get("item", ITEM) == ITEM for doc in HIST.values()), [run for run, doc in HIST.items() if doc.get("item", ITEM) != ITEM]
CODES = {run: (doc["code"] if "code" in doc else doc["doc"]["code"]) for run, doc in HIST.items() if run != 92}
item_row = c.rows[c._line(f"| {ITEM} |")]
assert all(f"`{code}`" in item_row for code in CODES.values()), [run for run, code in CODES.items() if f"`{code}`" not in item_row]
RUNS = c.fact(runs=[*HIST, MEASURE_RUN, RUN])["runs"]  # the runs of the item with a result: the sixteen facts files, the measurement run and this run
assert len(RUNS) == 18 and len(HIST) == 16
c.fact(codes=list(CODES.values()))
CLOSING = (f"Đóng ở lượt định kỳ {RUN}, {AT} ngày {DAY}. Mức đạt: L3 trong lab (tích hợp đã xác minh trong lab: pytest trên SQLite và PostgreSQL lab, bộ PostgreSQL đầy đủ của lượt {MEASURE_RUN} trên cây mã không đổi, "
          f"hành trình Chromium trên máy chủ cục bộ, kiểm kê mã định danh và kiểm tra đột biến); không phải đánh giá bảo mật độc lập và không phải nghiệm thu nghiệp vụ L4. "
          f"Phiếu mở ở commit `{OPENED}`; phần ghi sổ ở commit của dòng lượt cùng tên.")
RESULT = (f"**Kết quả.** Đóng ở mức L3 trong lab sau {words(len(RUNS))} lượt có kết quả của hạng mục (lượt 92 mở phiếu; lượt 93 mã phần một `{CODES[93]}`; lượt 94 mã phần hai `{CODES[94]}`; lượt 95 mã phần ba `{CODES[95]}`; "
          f"lượt 96 mã phần bốn `{CODES[96]}`; lượt 97 mã phần năm `{CODES[97]}`; lượt 100 đến 102 và 105, 106 giao diện năm phần của trang `#/influence` (`{CODES[100]}`, `{CODES[101]}`, `{CODES[102]}`, `{CODES[105]}`, `{CODES[106]}`); "
          f"lượt 108 tài liệu module `{CODES[108]}`; lượt 109 lối rút lại `{CODES[109]}`; lượt 110 nút «Rút lại» `{CODES[110]}`; lượt 111 tài liệu cho lối rút lại `{CODES[111]}`; lượt 112 dòng MKT-14 `{CODES[112]}`; "
          f"lượt {MEASURE_RUN} đo hai nhánh; lượt {RUN} đóng ở `{CODE}`). "
          f"(1) Năm phần theo các bước của WF-15, mỗi phần một migration (mức 2 đến 6): nghiên cứu và danh sách chọn với kết quả `contacted` rồi `agreed`/`declined`; bản thảo với kiểm «giữ đúng phạm vi» bằng quy tắc và dấu «đã kiểm»; "
          f"hồ sơ thỏa thuận với lần duyệt của khách theo số bản và digest, hợp đồng `drafted` → `sent_outside` → `signed`; việc của sự kiện với hạn mang múi giờ và «quá hạn» tính lúc đọc; đo lường với nguồn và ngày, đối soát bằng digest biên lai, tổng hợp tính lúc đọc. "
          f"(2) Lối rút lại (migration 7, `{CODES[109]}`): một kết quả đã khai sai thì rút lại đúng một lần kèm lý do rồi khai lại; kết quả đã đối soát không rút lại được (quyết định của lượt 106 ở lưu trữ phần B); nút «Rút lại» của trang ở `{CODES[110]}`. "
          f"(3) Đối chiếu bằng lệnh lúc đóng: {CN['routes_brief']} route của brief và {CN['routes_execution']} route của pha thực thi; {CN['rls_tables']} bảng bật RLS, {CN['policies']} chính sách dòng, {CN['triggers']} trigger; "
          f"{CN['api_test_functions']} hàm phép thử API của pha thực thi và {CN['journeys_execution']} hành trình Chromium (cùng {CN['brief_test_functions']} hàm phép thử và {CN['brief_journeys']} hành trình của brief); "
          f"phép thử đạt trên lab theo từng phần {LABLIST}; lần chạy đột biến cuối của từng phần bắt đủ {MUTLIST}. "
          f"(4) Bằng chứng hai nhánh đo ở lượt {MEASURE_RUN} trên cây `{MEASURE}` (cây mã bằng cây của lượt đóng): bộ PostgreSQL đầy đủ {P['collected']} thu thập, {P['pg_passed']} đạt, {P['pg_failed']} lỗi ({known_text}; 0 lỗi mới), {P['pg_skipped']} bỏ qua, {P['pg_subtests']} subtest đạt "
          f"({P['pg_seconds']} s theo pytest, {P['pg_wall']} s theo đồng hồ); hành trình trên nhánh lab {J['runnable_files']} tệp thu thập {J['journey_collected']} phép thử: {L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {L['jl_failed']} lỗi (cả {L['jl_failed']} là kiểm độ tương phản trong audit tiếp cận của module khác); "
          f"{J['server_files']} tệp cần máy chủ đang chạy nên chưa đo. "
          f"(5) Tài liệu của hạng mục đóng ở `{CODE}` ({EDITS} sửa đổi ở ba tài liệu, {DOC['names_ok']}/{DOC['names_total']} tên và {DOC['statements_ok']} khẳng định đối chiếu bằng lệnh): `docs/INFLUENCE-OPERATIONS.md` và dòng MKT-14 của `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md`.")
CHALLENGE = (
    "**Thách thức dành cho người phản biện.** (1) Một mô hình, một phiên viết mã, phép thử, hành trình và tài liệu của hạng mục; chưa có người phản biện độc lập; «L3 trong lab» chỉ chứng minh tích hợp trong lab, không phải nghiệm thu nghiệp vụ L4 và không phải đánh giá bảo mật độc lập. "
    f"(2) Lượt đóng không chạy lại phép thử nào: mức đóng đứng trên hai số đo của lượt {MEASURE_RUN} trên cây `{MEASURE}`, có mã bằng cây của lượt đóng (chỉ tài liệu đổi kể từ đó, đối chiếu bằng lệnh). Ba phép thử đã biết của AD-44 vẫn đỏ trong bộ PostgreSQL đầy đủ; "
    f"{L['jl_failed']} hành trình của module khác đỏ ở kiểm độ tương phản và hành trình thanh toán đỏ không ổn định ({F113['billing']['billing_alone_failed']} trong {F113['billing']['billing_alone_runs']} lần chạy riêng một mình) còn mở ở mục 11, chưa xếp hạng mục; "
    f"{J['server_files']} tệp hành trình cần máy chủ đang chạy (`AMC_BROWSER_TEST_URL`) nên chưa bao giờ chạy ở lab. "
    "(3) Toàn bộ dữ liệu là tổng hợp trong sandbox: không có KOL, hãng truyền thông, hợp đồng, hóa đơn hay thanh toán thật; lượt «bàn giao» của brief chưa nối vào đường bàn giao bản giao hay đường điều phối thật; ai duyệt ở tenant không có người liên hệ của khách, "
    "agency có cần bước duyệt nội bộ không, mẫu phát ngôn và «giữ đúng phạm vi» do ai duyệt vẫn là câu hỏi của chủ dự án; ngày giờ, địa chỉ và số điện thoại trong thư có bị coi là số liệu của phép kiểm phạm vi hay không (quyết định của lượt 94) vẫn chờ chủ dự án hoặc lần rà 32 lần thứ tư. "
    "(4) «Quá hạn» và các tổng hợp tính lúc đọc, không lưu thành số; đối soát một kết quả đo chỉ chứng minh tệp biên lai có digest như đã khai được nộp lên, không chứng minh số liệu là đúng; rút lại chỉ cho kết quả chưa đối soát và đúng một lần. "
    "(5) Chưa có API liệt kê nhân viên của tenant cho editor nên ô người phụ trách chỉ chọn trong những người brief đã nhắc tên hoặc nhận mã nhân viên; pha thực thi chưa có năng lực AI (bản thảo do người viết); phép thử đột biến chạy theo từng phần trên nhánh lab, không phải trên bộ đầy đủ.")
f_idx = next(n for n, line in enumerate(c.arows) if line.startswith("## F. Kiểm chứng lịch tự động"))
assert c.arows[f_idx - 1] == "" and c.arows[f_idx - 2].startswith("**Thách thức dành cho người phản biện.**")
assert not any(line.startswith(f"### {ITEM} · ") for line in c.arows)
BLOCK = [sheet[0], "", CLOSING, "", sheet[2], "", sheet[4], "", *sheet[6:], "", RESULT, "", CHALLENGE]
c.arows[f_idx - 1:f_idx - 1] = BLOCK
c.fact(block=len(BLOCK))

# --- archive: the repair of the journal row of run 113, the journal row, one decision, one measurement --------------------------------------
JHEAD = "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"


def bad_rows():
    out = []
    for header in (JHEAD, "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |", "| Bộ test | Kết quả |"):
        i = next(n for n, line in enumerate(c.arows) if line.startswith(header))
        for line in c.arows[i + 2:]:
            if not line.startswith("|"):
                break
            if line.count(" | ") != header.count(" | "):
                out.append((header[:12], line[:50], line.count(" | ")))
    return out


BAD = bad_rows()
assert len(BAD) == 1 and BAD[0][1].startswith(f"| 2026-12-15, {F113['lock'][-8:][:5]} đến {F113['at']} |") and BAD[0][2] == 4, BAD
j113 = [n for n, line in enumerate(c.arows) if line.startswith(f"| 2026-12-15, {F113['lock'][-8:][:5]} đến {F113['at']} |")]
assert len(j113) == 1
ROW113 = c.arows[j113[0]]
CELL_OLD = "| không có commit của hạng mục; `$W/logs/AD-60t-pg-full-1.log`"
assert ROW113.count(CELL_OLD) == 1 and f"| {LOCKDAY}, {F113['lock'][-8:][:5]} đến {F113['at']} | {ITEM} |" in ROW113 and ROW113.endswith(f"Lượt {RUN}: đóng `AD-60` ở mức L3 trong lab bằng hai số đo của lượt này |"), ROW113[-110:]
trust_text(ROW113)
# The archive only gains lines (the guard refuses a changed or removed archive line), so the malformed row stays as committed and an
# erratum row goes right below it: the erratum is journaled first (it ends up second), then the row of this run (it ends up first).
ERRATUM = (f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} (đính chính dòng ngay dưới đây, nhật ký của lượt {MEASURE_RUN}) | Dòng ấy chỉ có 5 ô cho 6 cột: ô «Commit» và ô «Test» dính thành một ô; các ô khác đúng. "
           f"Đọc đúng thế này. Commit: không có commit của hạng mục; commit ghi sổ của lượt {MEASURE_RUN}: `{PREV}`. Test: `$W/logs/AD-60t-pg-full-1.log`, `AD-60t-journeys-lab-1.log`, `AD-60t-journeys-shard-1` đến `-4` (không kể tệp chứa token). "
           f"Ghi ở lượt {RUN}; dòng cũ giữ nguyên vì lưu trữ chỉ được thêm dòng (guard trước commit ghi sổ), việc sửa dòng cũ chờ chủ dự án hoặc lần rà 32 lần thứ tư. "
           f"| `{PREV}` (commit ghi sổ của lượt {MEASURE_RUN}, tham chiếu) | nội dung ô «Test» của dòng ấy, xem ở ô «Kết quả» | như dòng của lượt {RUN} bên trên |")
assert ERRATUM.count(" | ") == 5
c.journal(ERRATUM)
e_row = [n for n, line in enumerate(c.arows) if line == ERRATUM]
assert len(e_row) == 1 and c.arows[e_row[0] + 1] == ROW113, "the erratum must lie directly below the journal row of run 113"
c.fact(erratum_row=e_row[0] + 1)
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Đóng `{ITEM}` ở mức L3 trong lab: lượt ghi của lần đóng, lượt đo là lượt {MEASURE_RUN}. Lượt này không chạy lại phép thử: `git diff --name-only {MEASURE} HEAD` chỉ có tệp dưới `docs/` (đối chiếu bằng lệnh). "
    f"(1) Ba tài liệu của hạng mục ở `{CODE}`: câu «`AD-60` chưa đóng» và đoạn «Sàn PostgreSQL» của `docs/INFLUENCE-OPERATIONS.md`, dòng MKT-14 của `docs/IMPLEMENTATION_STATUS.md` (đoạn và bảng) và của `docs/PR9-TRACEABILITY.md` (ô liên kết và ô mô tả; ô `in_progress` và ô «mở» giữ nguyên): "
    f"{EDITS} sửa đổi, {DOC['names_ok']}/{DOC['names_total']} tên và {DOC['statements_ok']} khẳng định đối chiếu bằng lệnh, lần in trước commit và lần in sau commit giống nhau. "
    f"(2) Sổ: dòng hạng mục sang DONE; phiếu 15 trường chuyển sang lưu trữ phần E kèm «Kết quả» và «Thách thức dành cho người phản biện»; bộ đếm hạng mục; dòng «Hạng mục đang làm», «Việc kế», «Kế tiếp», «Lịch» và checkpoint; "
    f"sửa ba dòng rủi ro ở mục 11 (thời lượng bộ đầy đủ, cụm đọc như lặp chữ, dòng còn gọi `AD-60` đang làm) và ghi dòng đính chính ngay dưới dòng nhật ký của lượt {MEASURE_RUN} (dòng ấy có 5 ô cho 6 cột; giữ nguyên vì lưu trữ chỉ được thêm dòng). "
    f"Mức đóng đứng trên hai số đo của lượt {MEASURE_RUN} trên cây `{MEASURE}`: bộ PostgreSQL đầy đủ {P['collected']} thu thập, {P['pg_passed']} đạt, {P['pg_failed']} lỗi ({known_text}; 0 lỗi mới), {P['pg_skipped']} bỏ qua, {P['pg_subtests']} subtest đạt; "
    f"hành trình trên nhánh lab {JL_SHORT}. {READ_TEXT} {REMARK_TEXT} {STALL_TEXT}. "
    f"Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ {ORDINAL} liên tiếp; lấy khóa lúc {LOCK} ({GAP} phút sau khi lượt {values[0]} nhả khóa). "
    f"| `{CODE}` (ba tài liệu của hạng mục) và commit sổ của lượt này | hai số đo của lượt {MEASURE_RUN}: `$W/logs/AD-60t-pg-full-1.log`, `AD-60t-journeys-lab-1.log`; lượt này: `$W/evidence/AD-60/doccheck-114.txt`, `guard-114.log`, `spotcheck-114.txt` "
    f"| Lượt {NEXT}: review quản trị lần thứ {N['next_review_no']}, rồi mở `{ITEM_NEXT}` bằng phiếu 15 trường ở mục 8 trước khi viết mã |")
c.decision(
    f"| {DAY} | Đóng `AD-60` ở mức L3 trong lab trên hai số đo của lượt {MEASURE_RUN} (bộ PostgreSQL đầy đủ {P['pg_passed']} đạt, {P['pg_failed']} lỗi đã biết của AD-44, {P['pg_skipped']} bỏ qua, 0 lỗi mới; hành trình trên nhánh lab {L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {L['jl_failed']} lỗi ngoài hạng mục), không chạy lại ở lượt đóng "
    f"| Cây mã của lượt đóng bằng cây đã đo (chỉ ba tài liệu đổi), nên chạy lại chỉ lặp lại cùng kết quả và giữ khóa thêm khoảng {P['wall_minutes']} phút (lượt {MEASURE_RUN} giữ {HOLD113} phút); quyết định của lượt 100 và của lượt 106 ở lưu trữ phần B đã đòi chạy lại toàn bộ hành trình và bộ đầy đủ, và hai lần chạy đó xong ở lượt {MEASURE_RUN}; "
    f"{L['jl_failed']} hành trình đỏ là kiểm độ tương phản của module khác (ghi ở mục 11) và hành trình thanh toán đỏ không ổn định, không thuộc phạm vi đóng của hạng mục "
    f"| Chạy lại hai bộ ở lượt đóng (thêm khoảng {P['wall_minutes']} phút giữ khóa trên cùng một cây); để `AD-60` IN_PROGRESS cho tới khi {L['jl_failed']} kiểm độ tương phản được sửa (chưa xếp hạng mục) "
    f"| Mức L3 trong lab chỉ chứng minh tích hợp trong lab: chưa nghiệm thu nghiệp vụ, chưa có đánh giá độc lập; {J['server_files']} tệp hành trình cần máy chủ đang chạy nên chưa đo ở lab; {L['jl_failed']} kiểm độ tương phản và hành trình thanh toán đỏ không ổn định còn mở ở mục 11; câu hỏi ai duyệt và mẫu phát ngôn chờ chủ dự án | Vòng tự động |")
c.measure(
    f"| Bộ PostgreSQL đầy đủ (`$W/logs/AD-60t-pg-full-1.log`) và hành trình trên nhánh lab (`$W/logs/AD-60t-journeys-lab-1.log`), cây `{MEASURE}`, đo ở lượt {MEASURE_RUN} ({P['pg_started']} đến {L['jl_ended']} ngày {F113['day']}), dùng để đóng `AD-60` ở lượt {RUN} ({AT} ngày {DAY}) | "
    f"PostgreSQL: {P['collected']} thu thập, {P['pg_passed']} đạt, {P['pg_failed']} lỗi ({known_text}; 0 lỗi mới), {P['pg_skipped']} bỏ qua, {P['pg_subtests']} subtest đạt ({P['pg_seconds']} s theo pytest, {P['pg_wall']} s theo đồng hồ); "
    f"hành trình: {J['runnable_files']} tệp, {J['journey_collected']} thu thập, {L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {L['jl_failed']} lỗi ({L['jl_seconds']} s). Lượt {RUN} không chạy lại: cây mã không đổi. Tài liệu: {EDITS} sửa đổi, {DOC['names_ok']}/{DOC['names_total']} tên, {DOC['statements_ok']} khẳng định |")
assert len(bad_rows()) == 1 and bad_rows()[0][2] == 4, bad_rows()  # the row of run 113 stays as committed; the erratum lies directly below it

# --- the ledger: sections 7, 9, 11, 0 -------------------------------------------------------------------------------------------------------------
c.swap(f"| {ITEM} |", "; còn đóng L3 | IN_PROGRESS |",
       f"; lượt {RUN} ({AT} ngày {DAY}): đóng ở mức L3 trong lab trên hai số đo của lượt {MEASURE_RUN} (cây mã không đổi, không chạy lại test), ba tài liệu của hạng mục ở `{CODE}`, phiếu và thách thức phản biện ở lưu trữ phần E | DONE |")
items_after = [r for r in c.rows if re.match(ITEM_ROW, r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items_after)
DONE = tally["DONE"]
assert (len(items_after), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 25, 34, 0, 3), (len(items_after), tally)
c.items(len(items_after), DONE)
c.fact(tally_after=dict(tally))
c.replace("| Hạng mục của vòng tự động |",
          f"| Hạng mục của vòng tự động | {len(items_after)} hạng mục (AD-00 đến AD-61): DONE {DONE}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} ({', '.join(blocked)}; chờ chủ dự án) |")
M3 = "**M3 chốt lúc 01:00 ngày"
trust_text(c.rows[c._line(M3)])
c.swap(M3, "việc hiện tại là AD-60 (phần ngoài tín hiệu nghiệm thu của MKT-14), rồi AD-59.",
       f"AD-60 (phần ngoài tín hiệu nghiệm thu của MKT-14 trong sandbox) đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY}; việc hiện tại là {ITEM_NEXT} (phần ngoài tín hiệu nghiệm thu của SAA-05), rồi AD-61.")
c.swap("| Giai đoạn |", "việc hiện tại là AD-60, rồi AD-59; phần còn lại của M2 chờ chủ dự án",
       f"AD-60 (ứng viên và danh sách chọn, bản thảo, thỏa thuận và hợp đồng, việc của sự kiện, đo lường và rút lại trong sandbox của MKT-14) đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY}; việc hiện tại là {ITEM_NEXT}, rồi AD-61; phần còn lại của M2 chờ chủ dự án")
c.counters(*NEW_COUNTERS, review_note)
trust_text(lich)
ACTIVE = re.search(r"ở đầu lượt (\d+) và lượt (\d+) \(lượt (\d+) mở lúc \d\d:\d\d, \d+ phút sau khi lượt (\d+) nhả khóa lúc \d\d:\d\d:\d\d\), lượt thứ (\w+(?: \w+)*) liên tiếp", lich)
assert ACTIVE and ACTIVE.group(1, 2, 3, 4, 5) == (str(values[0] - 1), str(values[0]), str(values[0]), str(values[0] - 1), PREV_ORDINAL), ACTIVE and ACTIVE.groups()
TOTALS = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển", lich)
assert TOTALS and TOTALS.group(1) == words(values[0]).capitalize() and TOTALS.group(2) == words(values[1]), (TOTALS and TOTALS.groups(), words(values[0]), words(values[1]))
NEW_ACTIVE = f"ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ {ORDINAL} liên tiếp"
for old, new in (
        (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (ACTIVE.group(0), NEW_ACTIVE),
        (TOTALS.group(0), f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển")):
    assert c.rows[c._line("| Lịch |")].count(old) == 1, old[:60]
    c.swap("| Lịch |", old, new)
if TALLY_DELTA:
    assert lich.count(f"{words(values[3])} lượt không có khóa") == 1, words(values[3])
    c.swap("| Lịch |", f"{words(values[3])} lượt không có khóa", f"{words(values[3] + TALLY_DELTA)} lượt không có khóa")
NEW_LICH = c.rows[c._line("| Lịch |")]
assert NEW_ACTIVE in NEW_LICH and f"trong đó {words(values[1] + 1)} lượt có tiến triển" in NEW_LICH and f"{words(RUN).capitalize()} lượt định kỳ có khóa" in NEW_LICH, NEW_LICH[-520:]
# section 11: three risk rows
R1 = "| Bộ test đầy đủ trên PostgreSQL mất khoảng"
for old, new in (
        (M_RISK1.group(0), f"mất khoảng {P['wall_minutes']} phút theo đồng hồ ({P['pg_wall']} s ở lần gần nhất, lượt {MEASURE_RUN} ngày {F113['day']}; {OLDM['old_seconds']} s ở lần trước đó)"),
        ("khi kết thúc giai đoạn bốn module (cây `3f627c5`); lần sau ở giai đoạn kế tiếp |",
         f"khi kết thúc giai đoạn bốn module (cây `3f627c5`); chạy lại ở lượt {MEASURE_RUN} ngày {F113['day']} cho lần đóng `{ITEM}` (cây `{MEASURE}`: {P['pg_passed']} đạt, {P['pg_failed']} lỗi đã biết của AD-44, 0 lỗi mới); "
         f"một lần đóng có bộ test dài thì chia hai lượt, lượt đo rồi lượt ghi (như lượt {MEASURE_RUN} và {RUN}); lần sau ở giai đoạn kế tiếp |")):
    assert c.rows[c._line(R1)].count(old) == 1, old[:60]
    c.swap(R1, old, new)
R3 = "| Quy tắc hai giờ của khóa"
for old, new in (
        ("phiên đứng trong lúc chờ tác tử chỉ đọc đọc sổ ở nền;", "phiên đứng trong lúc chờ tác tử chỉ đọc đang đọc sổ ở nền;"),
        ("hoặc đóng lượt ngay khi khóa quá sáu mươi phút.",
         f"hoặc đóng lượt ngay khi khóa quá sáu mươi phút. Lượt {MEASURE_RUN} giữ khóa {HOLD113} phút cho hai nhánh đo của một lần đóng (không treo, không chờ tác tử nền nào khi ghi sổ); từ lượt {RUN} một lần đóng có bộ test dài tách thành lượt đo rồi lượt ghi.")):
    assert c.rows[c._line(R3)].count(old) == 1, old[:60]
    c.swap(R3, old, new)
R4 = "| MKT-14 ở sandbox (AD-09,"
assert c.rows[c._line(R4)].count("nay là `AD-60` (đang làm: mã phần một,") == 1
c.swap(R4, "nay là `AD-60` (đang làm: mã phần một,", f"nay là `AD-60` (đã đóng ở mức L3 trong lab ở lượt {RUN}, {AT} ngày {DAY}: mã phần một,")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (đóng ở mức L3 trong lab), không gọi mô hình. Lượt ghi của lần đóng, không chạy lại test (cây mã bằng cây đã đo ở lượt {MEASURE_RUN}: chỉ ba tài liệu và sổ đổi): "
    f"câu «`AD-60` chưa đóng» và đoạn «Sàn PostgreSQL» của `docs/INFLUENCE-OPERATIONS.md`, dòng MKT-14 của `docs/IMPLEMENTATION_STATUS.md` và của `docs/PR9-TRACEABILITY.md` sửa ở `{CODE}` ({EDITS} sửa đổi; {DOC['names_ok']}/{DOC['names_total']} tên và {DOC['statements_ok']} khẳng định đối chiếu bằng lệnh, trước và sau commit giống nhau); "
    f"mức đóng đứng trên hai số đo của lượt {MEASURE_RUN} trên cây `{MEASURE}`: bộ PostgreSQL đầy đủ {P['pg_passed']} đạt, {P['pg_failed']} lỗi đã biết của AD-44, {P['pg_skipped']} bỏ qua, 0 lỗi mới; hành trình trên nhánh lab {L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {L['jl_failed']} lỗi (cả {L['jl_failed']} là kiểm độ tương phản trong audit tiếp cận), hành trình thanh toán đỏ không ổn định (mục 11). "
    f"Ghi dòng đính chính dưới dòng nhật ký của lượt {MEASURE_RUN} (5 ô cho 6 cột, dòng cũ giữ nguyên) và sửa ba dòng rủi ro ở mục 11 theo nhận xét của bản đọc sổ. {READ_TEXT} {STALL_TEXT}. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ {ORDINAL} liên tiếp |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | Không còn hạng mục IN_PROGRESS: `{ITEM}` (phần ngoài tín hiệu nghiệm thu của MKT-14 trong sandbox: nghiên cứu và danh sách chọn, bản thảo với kiểm «giữ đúng phạm vi», hồ sơ thỏa thuận, hợp đồng, giá và thù lao, việc của sự kiện, đo lường và lối rút lại) "
    f"đóng ở mức L3 trong lab ở lượt {RUN} ({LOCK} đến {AT} ngày {DAY}; ba tài liệu ở `{CODE}`; phiếu, kết quả và thách thức phản biện ở lưu trữ phần E). "
    f"Việc kế: lượt {NEXT} mở bằng review quản trị lần thứ {N['next_review_no']}, rồi mở `{ITEM_NEXT}` bằng phiếu 15 trường ở mục 8 trước khi viết mã, theo dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
HD, VK = "| Hạng mục đang làm |", "| Việc kế |"
trust_text(c.rows[c._line(VK)])
assert c.rows[c._line(VK)].count("`AD-60` đang làm;") == 1
c.swap(VK, "`AD-60` đang làm;", f"`AD-60` đóng ở mức L3 trong lab ở lượt {RUN} ({AT} ngày {DAY});")
vk = c.rows[c._line(VK)]
i0, i1 = vk.find("Việc kế: lượt 114 lấy khóa bằng mã `AD-60`"), vk.find("; đề xuất G-10", vk.find("Việc kế: lượt 114 lấy khóa bằng mã `AD-60`"))
assert 0 < i0 < i1 and vk[i0:i1].endswith("câu hỏi số khai sai đã quyết ở lượt 106 ở lưu trữ phần B: rút lại rồi khai lại); sau đó AD-59 theo review 8 lần thứ 12"), (i0, i1, vk[i0:i0 + 40], vk[i1 - 60:i1])
VK_OLD = vk[i0:i1]
c.swap(VK, VK_OLD, (
    f"Việc kế: lượt {NEXT} mở bằng review quản trị lần thứ {N['next_review_no']} (mẫu `$W/tmp/r107.py` cho lượt chỉ có review 8, `$W/tmp/r90.py` cho lượt có review 8 kèm việc của hạng mục), "
    f"rồi mở `{ITEM_NEXT}` (phần ngoài tín hiệu nghiệm thu của SAA-05 trong sandbox) bằng phiếu 15 trường ở mục 8 trước khi viết mã, cùng quyết định thiết kế ở lưu trữ phần B (mẫu `$W/tmp/r76.py`); "
    f"`AD-60` đóng ở mức L3 trong lab ở lượt {RUN} ({AT} ngày {DAY}; phiếu, kết quả và thách thức phản biện ở lưu trữ phần E)"))
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
assert tailtxt.endswith(" |")
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
c.tail(KE, LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): đóng `AD-60` ở mức L3 trong lab trên hai số đo của lượt {MEASURE_RUN} (ba tài liệu ở `{CODE}`; phiếu sang lưu trữ phần E), ghi dòng đính chính cho dòng nhật ký của lượt {MEASURE_RUN} (5 ô cho 6 cột), sửa ba dòng rủi ro ở mục 11, không chạy lại test")
k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
HEADOLD = re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", CP).group(0)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index(" (4) quy tắc giữ nguyên:")
assert CP[a0:a0 + 31] == "Việc ưu tiên: lượt 114 lấy khóa"[:31] and a0 < a1, CP[a0:a0 + 40]
MIDDLE = (
    f"Việc ưu tiên: lượt {NEXT} mở bằng review quản trị lần thứ {N['next_review_no']} (mẫu `$W/tmp/r107.py` cho lượt chỉ có review 8; sau review, nếu khóa chưa quá sáu mươi phút thì làm tiếp việc của hạng mục trong cùng lượt như mẫu `$W/tmp/r90.py`, `r82.py`): "
    f"mở `{ITEM_NEXT}` (phần ngoài tín hiệu nghiệm thu của SAA-05 trong sandbox: nhà cung cấp thanh toán, hóa đơn, thuế, hoàn tiền, tính tiền theo tỷ lệ, nhắc nợ, dùng thử và tín dụng, bảng điều khiển gói của người vận hành; nối cổng cấp việc vào đường điều phối thật; chia phần rõ ràng, ưu tiên phần có giá trị thực tế và không đụng bí mật hay quyền ngoài sandbox) "
    f"bằng phiếu 15 trường ở mục 8 TRƯỚC khi viết mã cùng quyết định thiết kế ở lưu trữ phần B (mẫu `$W/tmp/r76.py`; trường 4 dẫn `docs/PRODUCT_SPEC_V1.md` (mục SAA-05), `app/billing.py` và `app/billing_models.py`; giữ nguyên các câu hỏi chủ dự án). "
    f"Không còn hạng mục IN_PROGRESS: `AD-60` đóng ở mức L3 trong lab ở lượt {RUN} ({AT} ngày {DAY}; phiếu, kết quả và thách thức phản biện ở lưu trữ phần E). "
    f"Giữ quy định review lần thứ 12: tối đa {700} ký tự ở trường 10 và {500} ký tự ở trường 11 mỗi lượt; đối chiếu trường 10 và trường 11 với tệp phép thử bằng lệnh trước khi viết «Chưa làm»; chỉ ghi «có lỗi» sau khi phép thử đỏ trên mã cũ. "
    f"Sau `{ITEM_NEXT}`: `AD-61` (đề xuất G-10 chờ chủ dự án) trừ khi chủ dự án đổi. "
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). Một lượt giữ khóa tới sáu mươi phút mà còn việc thì dừng ở trạng thái nhất quán và để phần còn lại sang lượt sau.")
NEWCP = CP[:a0] + MIDDLE + CP[a1:]
NEWCP = NEWCP.replace(HEADOLD, f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** ")
assert NEWCP.count("**Checkpoint cho lượt kế (ghi lúc") == 1
for old, new in (
        ("Câu hỏi mang theo từ phần hai (giao diện phần hai đã vẽ ở lượt 101:", f"Câu hỏi mang theo từ `AD-60` (đã đóng ở mức L3 trong lab ở lượt {RUN}; giao diện phần hai đã vẽ ở lượt 101:"),
        ("chưa đổi cách ghi. Sau `AD-60`: AD-59 (review 8 lần thứ 12; đề xuất G-10 chờ chủ dự án); `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi.",
         f"chưa đổi cách ghi; dòng nhật ký của lượt {MEASURE_RUN} ở lưu trữ phần F có 5 ô cho 6 cột (lượt {RUN} ghi dòng đính chính ngay bên dưới; sửa dòng cũ cần chủ dự án cho phép sửa một dòng đã commit của lưu trữ). "
         f"Sau `{ITEM_NEXT}`: `AD-61` (đề xuất G-10 chờ chủ dự án) trừ khi chủ dự án đổi; `AD-60` đóng ở mức L3 trong lab ở lượt {RUN}."),
        (f"`active` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi", f"`active` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi"),
        (f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN},", f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT},"),
        ("`$W/tmp/r104.py` cho lượt đóng hạng mục bằng kiểm chứng không có tài liệu module (chạy lại tệp phép thử trên SQLite và PostgreSQL lab, phiếu sang lưu trữ phần E),",
         "`$W/tmp/r104.py` cho lượt đóng hạng mục bằng kiểm chứng không có tài liệu module (chạy lại tệp phép thử trên SQLite và PostgreSQL lab, phiếu sang lưu trữ phần E), "
         f"`$W/tmp/r113.py` cho lượt đo hai nhánh của một lần đóng (bộ PostgreSQL đầy đủ và toàn bộ hành trình trên nhánh lab, không đổi mã) và `$W/tmp/r114.py` cho lượt ghi của lần đóng trên số đo đã có (chỉ tài liệu và sổ, không chạy lại test khi cây mã không đổi),")):
    assert NEWCP.count(old) == 1, old[:60]
    NEWCP = NEWCP.replace(old, new)
b0 = NEWCP.index("Bắt đầu bằng: lượt đóng `AD-60`")
ENDKEY = "Việc dang: không có mã dở; cây sạch sau commit ghi sổ."
b1 = NEWCP.index(ENDKEY) + len(ENDKEY)
assert b0 < b1 < NEWCP.index("Khâu chốt: tệp của hạng mục")
NEWCP = NEWCP[:b0] + (
    f"Bắt đầu bằng: review quản trị lần thứ {N['next_review_no']} ở đầu lượt {NEXT} (đọc các review ở lưu trữ phần A, các dòng «Lịch», «Kế tiếp» và nhật ký của tám lượt có khóa kể từ review lần thứ 13), "
    f"rồi dòng `| {ITEM_NEXT} |` ở mục 7, `docs/PRODUCT_SPEC_V1.md` (mục SAA-05), `app/billing.py`, `app/billing_models.py`, `migrations/billing_contract.py`, `tests/test_billing.py`, `tests/browser_billing.py` và `app/static/billing-desk.js` "
    f"(phần thanh toán có từ AD-08), `docs/AMC-AUTO-DEV-ARCHIVE.md` phần E (phiếu `AD-08`), `$W/tmp/r114.py` (lượt ghi của một lần đóng). Việc dang: không có mã dở; cây sạch sau commit ghi sổ.") + NEWCP[b1:]
assert f"Lần review 8 kế (lần thứ {N['next_review_no']}) ở đầu lượt {NEXT}" in NEWCP and f"lần rà 32 kế (lần thứ tư) ở đầu lượt {N_R32}" in NEWCP
assert "đang IN_PROGRESS" not in NEWCP and "lượt đóng `AD-60`" not in NEWCP and "(1) TRƯỚC khi vẽ mỗi phần" not in NEWCP
c.rows[k] = NEWCP
c.lesson(f"Một lần đóng có hai bộ test dài thì tách thành lượt đo rồi lượt ghi (như lượt {MEASURE_RUN} và {RUN}): lượt ghi chỉ còn tài liệu và sổ, lấy khóa khi không còn bộ nào chạy và giữ khóa vài phút. "
         f"Trước khi đóng, đọc lại bản in của từng tài liệu để tìm câu cũ nằm ngoài danh sách sửa đổi (lượt {RUN} tìm ra ba chỗ: ô mô tả của dòng MKT-14, câu dự phòng ở đoạn MKT-14 và câu «lần cuối» đứng cạnh câu mới). "
         f"Đếm ô của mỗi dòng mới viết ở bảng nhật ký, bảng quyết định và bảng số đo trước khi ghi (lượt {MEASURE_RUN}: 5 ô cho 6 cột). Lỗi hình dạng của một dòng đã commit không sửa được bằng lượt thường: lưu trữ chỉ được thêm dòng, nên chỉ ghi được dòng đính chính ngay bên dưới. Lượt {RUN}.")
FACTS = {"run": RUN, "at": AT, "day": DAY, "item": ITEM, "kind": "writing run of the closing (documents and records only; no code, no test run)", "code": CODE, "head": H, "calls": CALLS, "app": APPF,
         "lock": LOCKFULL.group(0), "gap": GAP, "prev_release": PREV_RELEASE, "hold_113": HOLD113, "counters_before": values, "counters_after": NEW_COUNTERS, "tally_delta": TALLY_DELTA,
         "agent": AG, "helper": HG, "answered_again": BEFORE_LOCK, "lines": LINES, "items_before": {"total": len(items), "done": TALLY_BEFORE["DONE"], "tally": TALLY_BEFORE}, "items": {"total": len(items_after), "done": DONE, "tally": dict(tally)},
         "grown": GROWN, "counts": CN, "lab_parts": LAB, "mutation_killed": MUT, "docs": DOC | {"edits": EDITS}, "files": sorted(FILES), "opened": OPENED, "codes": CODES,
         "measure": {"run": MEASURE_RUN, "tree": MEASURE, "pg": P, "journeys": J, "lab_journeys": L, "shards": S, "files_since": SINCE},
         "next_run": NEXT, "next_item": ITEM_NEXT, "next_review_no": N["next_review_no"], "next_r32": N_R32, "remarks": REMARKS, "old_duration": OLDM, "stall": STAL,
         "agent_meta": str(TMP / "r114-agent-meta.json"), "agent_meta_first": str(TMP / "r114-agent-meta-first.json"), "helper_meta": str(TMP / "r114-helper-meta.json"), "archive_block": len(BLOCK)}
print("r114 facts:", {k: FACTS[k] for k in ("run", "at", "code", "lock", "gap", "counters_after", "lines", "hold_113")}, "| docs", DOC, "| edits", EDITS, "| counts", CN["routes_execution"], CN["policies"], CN["triggers"])
if not DRY:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / f"closing-facts-{RUN}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8", newline="\n")
    if TALLY_DELTA:
        (W / "logs" / "run-tally.folded").write_text(str(len(tally_lines)) + "\n", encoding="utf-8")
    print("closing-facts written")
print(c.write())
