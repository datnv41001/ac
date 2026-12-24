"""Run 113 (AD-60t, item AD-60): the measurement run of the closing. No code, no document and no test changed; the script records the two
arms measured under the lock of this run in the ledger: the full default suite on the PostgreSQL lab branch (row «Bộ đầy đủ có PostgreSQL»,
the rows of sections 0, 11 and 12 that carry its latest measurement) and the browser journeys `tests/browser_*.py` (outside the default
suite, AD-38; 37 files on the lab branch after the PostgreSQL suite, a preliminary run without the lab env in four parallel shards), a risk
row for the billing journey, the sheet fields 10, 11, 14 and 15, the item row (still IN_PROGRESS), «Hạng mục đang làm», «Việc kế»,
«Kế tiếp», «Lượt trước» and the checkpoint; the counters, the schedule row and its totals; the journal row, one measurement row and lessons.
Usage: r113.py <repo> <W> [--dry] [--provisional] --agent-meta <metadata.json> --helper-meta <metadata.json>
A provisional dry run reads placeholder numbers (the previous measurement and the shard logs) to test the anchors before the suites end."""
import json
import os
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
PROVISIONAL = "--provisional" in sys.argv[3:]
assert not PROVISIONAL or DRY, "a provisional run can only be a dry run"
STOPPED = "--stopped" in sys.argv[3:]  # the fallback: the PostgreSQL suite was stopped before its end to release the lock before two hours
assert not (STOPPED and PROVISIONAL)
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git  # noqa: E402

PREFIX, PREV, FLOOR_TREE, ITEM, RUN = "AD-60t", "ec7f755", "4161326", "AD-60", 113
PREV_PREFIX = "AD-60s"
EVIDENCE = W / "evidence" / "AD-60"
c = Closing(repo, W, DRY, "r113")
DETAILED = ("| Bộ đầy đủ có PostgreSQL |", "| Kiểm thử |", "| Từ lược đồ 27, cổng khởi động", "| Ba phép thử chạy mã của revision lịch sử")  # rows that carry a COMPLETE measurement


def swap(prefix, old, new):
    if STOPPED and prefix in DETAILED:
        return None  # a stopped suite is not a measurement of those rows; it is recorded in the journal, the sheet and «Lượt trước»
    return c.swap(prefix, old, new)
AT = c.clock()["at"]
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "
UNITS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
SUMMARY_RX = r"^((?:\d+ (?:failed|passed|skipped|xfailed|xpassed|errors?|warnings|deselected|subtests passed)(?:, )?)+) in ([\d.]+)s(?: \([\d:]+\))?$"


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


def readlog(name):
    return (W / "logs" / name).read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n")


def dec(value):
    return f"{value:.2f}".replace(".", ",")


def stamp(path):
    info = os.stat(path)
    return datetime.fromtimestamp(getattr(info, "st_birthtime", info.st_ctime))


# --- facts: Git, the lock, the model, the automation --------------------------------------------------------------------------------------------------
H = c.head()
assert H["backup"] == PREV and H["head"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
assert not git(repo, "rev-list", f"{PREV}..HEAD").strip(), "no commit since the records of run 112: this run changes no code and no document"
CODE = PREV
SINCE_FLOOR = [f for f in git(repo, "diff", "--name-only", FLOOR_TREE, "HEAD").split() if f]
assert SINCE_FLOOR and all(f.startswith("docs/") for f in SINCE_FLOOR), SINCE_FLOOR  # the code tree equals the tree of the floor
c.fact(files_since_floor=len(SINCE_FLOOR))
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-automation.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
LF = c.fact(lock_day=LOCKFULL.group(1), lock_at=LOCKFULL.group(2)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
DAY = c.fact(day=f"{LOCKDAY[8:]}/{LOCKDAY[5:7]}/{LOCKDAY[:4]}")["day"]
assert DAY == datetime.now().strftime("%d/%m/%Y"), DAY
PREV_FACTS = json.loads((EVIDENCE / "closing-facts-112.json").read_text(encoding="utf-8"))
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-60s-release.log")).group(1))["prev_release"]  # the release of run 112
assert PREV_FACTS["lock"] == "started=2026-12-15T13:39:55" and PREV_FACTS["gap"] == 115 and PREV_FACTS["prev_release"] == "11:44:45"
assert PREV_RELEASE == "13:41:33", PREV_RELEASE
GAP = c.fact(gap=(seconds(LOCKFULL.group(2)) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 300, GAP
HELPER_PATH = Path(sys.argv[sys.argv.index("--helper-meta") + 1])
READER_META = json.loads(Path(sys.argv[sys.argv.index("--agent-meta") + 1]).read_text(encoding="utf-8"))
HELPER_META = json.loads(HELPER_PATH.read_text(encoding="utf-8"))
READER_AT = datetime.fromisoformat(READER_META["createdAt"].replace("Z", "+00:00"))
READER_LOCAL = c.fact(reader_started=READER_AT.astimezone().strftime("%H:%M:%S"))["reader_started"]  # the scheduled prompt came before this
assert 0 <= seconds(LOCKFULL.group(2)) - seconds(READER_LOCAL) <= 600, (READER_LOCAL, LOCK)

# --- arm 1: the full default suite on the PostgreSQL lab branch ---------------------------------------------------------------------------------
PGNAME = "AD-60t-pg-full-1.log"
PGLOG = readlog(PGNAME)
PREV_PG = json.loads((W / "evidence" / "AD-19" / "full-run.json").read_text(encoding="utf-8"))
KNOWN = [t.replace("\\", "/") for t in PREV_PG["failed"]]
assert len(KNOWN) == len(set(KNOWN)) == 3 and PREV_PG["tree"] == "3f627c5" and PREV_PG["counts"] == {"failed": 3, "passed": 1123, "skipped": 4, "subtests": 43}, KNOWN
ids = [line.strip().replace("\\", "/") for line in (W / "tmp" / "r113-full-collected.txt").read_text(encoding="utf-8", errors="replace").split("\n")
       if "::" in line and line.strip().startswith("tests/")]
assert len(ids) == 1238, len(ids)
progress = "".join(re.findall(r"^([.sFxEX]+)(?: +\[\s*\d+%\])?$", PGLOG, re.M))
MAPPED = [ids[i] for i, ch in enumerate(progress) if ch in "FE" and i < len(ids)]
if PROVISIONAL:
    PG = dict(passed=PREV_PG["counts"]["passed"], failed=3, skipped=PREV_PG["counts"]["skipped"], subtests=PREV_PG["counts"]["subtests"], seconds=PREV_PG["seconds"],
              wall=PREV_PG["wall_seconds"], exit=1, started="14:29:54", ended="15:20:36", failed_names=KNOWN, chars=len(progress), new=[], still=KNOWN, gone=[], skipped_ids=[])
else:
    summaries = [m for m in (re.match(SUMMARY_RX, line) for line in PGLOG.split("\n")) if m]
    assert len(summaries) == 1, [m.group(0) for m in summaries]
    counts = {k: int(n) for n, k in re.findall(r"(\d+) (failed|passed|skipped|xfailed|xpassed|errors|error|warnings|deselected)", summaries[0].group(1))}
    sub = re.search(r"(\d+) subtests? passed", summaries[0].group(0))
    exit_line = (W / "logs" / "AD-60t-pg-full-1.exit").read_text(encoding="utf-8").strip()
    assert re.fullmatch(r"exit \d+", exit_line), exit_line
    started_at, ended_at = stamp(W / "logs" / PGNAME), datetime.fromtimestamp(os.stat(W / "logs" / "AD-60t-pg-full-1.exit").st_mtime)
    FAILED = [t.replace("\\", "/") for t in re.findall(r"^FAILED (\S+)", PGLOG, re.M)]
    assert sorted(MAPPED) == sorted(FAILED), (MAPPED, FAILED)  # the characters mapped to the collected ids name the same tests as the summary
    PG_SKIPPED = [ids[i] for i, ch in enumerate(progress) if ch == "s"]  # the run had no -rs: the skip places are named by mapping
    assert len(PG_SKIPPED) == counts.get("skipped", 0) and len(progress) == len(ids), (len(PG_SKIPPED), len(progress), len(ids))
    NEW, GONE, STILL = [t for t in FAILED if t not in KNOWN], [t for t in KNOWN if t not in FAILED], [t for t in KNOWN if t in FAILED]
    PG = dict(passed=counts.get("passed", 0), failed=counts.get("failed", 0) + counts.get("errors", 0) + counts.get("error", 0), skipped=counts.get("skipped", 0), xfail=counts.get("xfailed", 0),
              subtests=int(sub.group(1)) if sub else 0, seconds=float(summaries[0].group(2)), wall=int((ended_at - started_at).total_seconds()), exit=int(exit_line.split()[1]),
              started=started_at.strftime("%H:%M:%S")[:5], ended=ended_at.strftime("%H:%M:%S")[:5], failed_names=FAILED, chars=len(progress), new=NEW, still=STILL, gone=GONE, skipped_ids=PG_SKIPPED)
    assert PG["failed"] == len(PG["failed_names"]) == len(PG["still"]) + len(NEW) and len(progress) <= len(ids), PG
    assert PG["started"] == "13:58" and PG["ended"] <= AT, (PG["started"], PG["ended"], AT)
c.fact(pg_new=len(PG["new"]), pg_still=len(PG["still"]), pg_gone=len(PG["gone"]), pg_chars=PG["chars"])
P = c.fact(pg_passed=PG["passed"], pg_failed=PG["failed"], pg_skipped=PG["skipped"], pg_subtests=PG["subtests"], pg_seconds=dec(PG["seconds"]), pg_wall=PG["wall"], pg_exit=PG["exit"],
           pg_started=PG["started"], pg_ended=PG["ended"], wall_minutes=round(PG["wall"] / 60), collected=len(ids))
assert (PREV_PG["counts"]["passed"], PREV_PG["counts"]["failed"], PREV_PG["counts"]["skipped"], PREV_PG["counts"]["subtests"]) == (1123, 3, 4, 43)
DP, DF, DS = P["pg_passed"] - 1123, P["pg_failed"] - 3, P["pg_skipped"] - 4
c.fact(delta_passed=abs(DP), delta_failed=abs(DF), delta_skipped=abs(DS))
sign = lambda x: "+" if x > 0 else ("" if x == 0 else "−")  # noqa: E731
known_text = (f"{len(PG['still'])} phép thử đã biết của AD-44" if len(PG["still"]) == 3 else f"{len(PG['still'])} phép thử đã biết của AD-44, còn {len(PG['gone'])} trong ba phép thử đó giờ đạt") + \
             ", do mã của revision lịch sử không khởi động ở cổng lược đồ 27"
new_text = f"{len(PG['new'])} lỗi mới" + ("" if not PG["new"] else ": " + "; ".join(f"`{t}`" for t in PG["new"]))
KNOWN_PHRASE = " lỗi đã biết" if not PG["new"] else f" lỗi, trong đó {len(PG['new'])} lỗi mới"
PREV_PG_LABEL = "lượt 14:29 đến 15:20 ngày 13/12/2026, cây `3f627c5`"
PG_SKIP = [t for t in PG["skipped_ids"]]
OLD_FOUR = ("tests/test_device_sessions.py::test_wrong_tab_leaves_postgres_family_and_history_unchanged[sqlite]", "tests/test_device_sessions.py::test_two_workers_commit_orders_and_credential_change[sqlite]", "tests/test_evidence_statement_scope.py::test_statement_of_no_document_here_cannot_be_resolved[postgres]", "tests/test_reviewer_qualification_scope.py::test_resolution_cannot_stand_on_a_qualification_of_another_tenant[postgres]")
assert (not PROVISIONAL and sorted(PG_SKIP) == sorted(OLD_FOUR + ("tests/test_webhooks.py::test_raw_sql_records_an_event_only_as_the_signed_receiver_and_one_effect_per_event[sqlite]", "tests/test_webhooks.py::test_a_delivery_that_loses_the_race_to_its_own_twin_gets_the_twin_s_answer_and_records_nothing_more[sqlite]"))) or PROVISIONAL, PG_SKIP
PG_SKIP_TEXT = "" if PROVISIONAL else "; ".join(f"`{t}`" for t in PG_SKIP)
c.fact(pg_skips_named=len(PG_SKIP), pg_skips_new=len(PG_SKIP) - 4)
trust_text(known_text, new_text, KNOWN_PHRASE, PREV_PG_LABEL, PG_SKIP_TEXT, *OLD_FOUR)

# --- arm 2: the browser journeys --------------------------------------------------------------------------------------------------------------
tests_dir = repo / "tests"
BROWSER = sorted(f for f in os.listdir(tests_dir) if f.startswith("browser_") and f.endswith(".py"))
EXCLUDED = sorted(line.strip() for line in (W / "tmp" / "r113-journey-excluded.txt").read_text(encoding="utf-8").split("\n") if line.strip())
assert len(EXCLUDED) == 8 and all(f in BROWSER for f in EXCLUDED), EXCLUDED
SERVER_OUT = (W / "tmp" / "r113-server-files-collect.txt").read_text(encoding="utf-8", errors="replace").replace("\\", "/")
SERVER_ERRORS = re.findall(r"^ERROR tests/(browser_\w+\.py) - KeyError: 'AMC_BROWSER_TEST_URL'$", SERVER_OUT, re.M)  # collect-only without the URL: every one fails at import
assert sorted(SERVER_ERRORS) == EXCLUDED and "8 errors" in SERVER_OUT.split("\n")[-2], (SERVER_ERRORS, SERVER_OUT[-120:])
RUNNABLE = [f for f in BROWSER if f not in EXCLUDED]
COUNTS_LINE = (W / "tmp" / "r113-journey-counts.txt").read_text(encoding="utf-8").split("\n")[0]
CM = re.match(r"collected ids (\d+); files \d+; browser files (\d+); browser ids (\d+)", COUNTS_LINE)
assert CM and int(CM.group(1)) == int(CM.group(3)) and int(CM.group(2)) == len(RUNNABLE) - 4, COUNTS_LINE
J = c.fact(browser_files=len(BROWSER), server_files=len(EXCLUDED), runnable_files=len(RUNNABLE), journey_collected=int(CM.group(1)), files_with_tests=int(CM.group(2)))
assert (J["browser_files"], J["server_files"], J["runnable_files"], J["journey_collected"], J["files_with_tests"]) == (45, 8, 37, 56, 33), J


def shard(name):
    text = readlog(name)
    head = re.search(r"started (\d\d:\d\d:\d\d) on", text)
    m = [x for x in (re.match(SUMMARY_RX, line) for line in text.split("\n")) if x]
    assert len(m) == 1 and re.search(r"^pytest exit=(\d+)$", text, re.M) and re.search(r"^shard end (\d\d:\d\d:\d\d)$", text, re.M), name
    n = {k: int(v) for v, k in re.findall(r"(\d+) (failed|passed|skipped)", m[0].group(1))}
    return dict(passed=n.get("passed", 0), failed=n.get("failed", 0), skipped=n.get("skipped", 0), started=head.group(1)[:5], end=re.search(r"^shard end (\d\d:\d\d:\d\d)$", text, re.M).group(1)[:5],
                exit=int(re.search(r"^pytest exit=(\d+)$", text, re.M).group(1)), failed_names=[t.replace("\\", "/") for t in re.findall(r"^FAILED (\S+)", text, re.M)],
                seconds=float(m[0].group(2)))


SH = [shard(f"AD-60t-journeys-shard-{n}-1.log") for n in (1, 2, 3, 4)]
assert [s["failed"] for s in SH] == [0, 1, 1, 0] and [s["exit"] for s in SH] == [0, 1, 1, 0] and SH[0]["started"] == "14:12" and SH[0]["end"] == "14:17" and SH[3]["end"] == "14:18", SH
assert SH[1]["failed_names"] == ["tests/browser_billing.py::test_staff_subscribe_grant_change_and_cancel_the_subscription_through_the_page[sqlite]"] and \
    SH[2]["failed_names"] == ["tests/browser_research_instruction.py::test_internal_research_decision_in_browser"], SH
SP, SS = sum(s["passed"] for s in SH), sum(s["skipped"] for s in SH)
S = c.fact(shard_passed=SP, shard_skipped=SS, shard_failed=sum(s["failed"] for s in SH), shard_started=SH[0]["started"], shard_ended=max(s["end"] for s in SH), shard_seconds=sum(s["seconds"] for s in SH))
assert (S["shard_passed"], S["shard_skipped"], S["shard_failed"]) == (44, 10, 2) and S["shard_passed"] + S["shard_skipped"] + S["shard_failed"] == J["journey_collected"], S
PROBE = re.search(r"^1 passed in ([\d.]+)s$", readlog("AD-60t-journey-billing-probe.log"), re.M)
assert PROBE, "the billing journey alone"
ALONE = []
for path in sorted((W / "logs").glob("AD-60t-journey-billing-alone-*.log"), key=lambda p: int(re.search(r"alone-(\d+)\.log$", p.name).group(1))):
    m = re.search(r"^(\d+) (passed|failed) in [\d.]+s$", readlog(path.name), re.M)
    ALONE.append((int(m.group(1)), m.group(2)) if m else (0, "running"))
assert PROVISIONAL or (ALONE and all(s != "running" for _, s in ALONE)), ALONE  # every run alone has ended before the record
BA = c.fact(billing_alone_seconds=dec(float(PROBE.group(1))), billing_alone_runs=1 + len(ALONE),
            billing_alone_passed=1 + sum(n for n, s in ALONE if s == "passed"), billing_alone_failed=sum(n for n, s in ALONE if s == "failed"))
BILLING_ALONE_TEXT = (f"chạy riêng {BA['billing_alone_runs']} lần: {BA['billing_alone_passed']} đạt" + (f", {BA['billing_alone_failed']} lỗi" if BA["billing_alone_failed"] else "") + f" (lần đầu {BA['billing_alone_seconds']} s)")
trust_text(BILLING_ALONE_TEXT)
JLNAME = "AD-60t-journeys-lab-1.log"
if PROVISIONAL:
    JL = dict(passed=44, failed=2, skipped=10, started=SH[3]["end"], end="15:30", exit=1, seconds=600.0, failed_names=[n for s in SH for n in s["failed_names"]], skipped_at=[], collected=56, model_url_red=0)
else:
    text = readlog(JLNAME)
    head = re.search(r"lab branch \(env sourced, AMC_TEST_PG=1\), (\d+) files in one sequential process, started (\d\d:\d\d:\d\d) on \S+, after the PostgreSQL suite exit file: exit (\d+)", text)
    m = [x for x in (re.match(SUMMARY_RX, line) for line in text.split("\n")) if x]
    assert head and len(m) == 1 and re.search(r"^pytest exit=(\d+)$", text, re.M) and re.search(r"^journeys end (\d\d:\d\d:\d\d)$", text, re.M), text[:300]
    n = {k: int(v) for v, k in re.findall(r"(\d+) (failed|passed|skipped|xfailed|xpassed|errors|error)", m[0].group(1))}
    JIDS = [line.strip().replace("\\", "/") for line in (W / "tmp" / "r113-journey-collected.txt").read_text(encoding="utf-8", errors="replace").split("\n") if "::" in line and line.strip().startswith("tests/")]
    JPROGRESS = "".join(re.findall(r"^([.sFxEX]+)(?: +\[\s*\d+%\])?$", text, re.M))
    assert len(JPROGRESS) == len(JIDS) == J["journey_collected"], (len(JPROGRESS), len(JIDS))  # -rs lists the skips only: the failures are named by mapping
    JFAILED = [JIDS[i] for i, ch in enumerate(JPROGRESS) if ch in "FE"]
    skipped_at = [(a.replace("\\", "/"), b, int(k)) for k, a, b in re.findall(r"^SKIPPED \[(\d+)\] (\S+?):(\d+):", text, re.M)]
    JL = dict(passed=n.get("passed", 0), failed=n.get("failed", 0) + n.get("errors", 0) + n.get("error", 0), skipped=n.get("skipped", 0), started=head.group(2)[:5],
              end=re.search(r"^journeys end (\d\d:\d\d:\d\d)$", text, re.M).group(1)[:5], exit=int(head.group(3)), seconds=float(m[0].group(2)),
              failed_names=JFAILED, skipped_at=skipped_at, collected=int(head.group(1)))
    JL["audit_red"] = len(re.findall(r"^E\s+AssertionError: (\[\{'label'|\{'surface')", text, re.M))  # contrast audits of the shared accessibility helper
    assert sum(k for _, _, k in skipped_at) == JL["skipped"] and JL["failed"] == len(JL["failed_names"]), JL
    JL["model_url_red"] = len(re.findall(r"^E\s+KeyError: 'AMC_LOCAL_MODEL_URL'", text, re.M))  # measuring journeys need the local model; the sheet has no model budget
    assert JL["model_url_red"] <= JL["failed"]
    assert JL["started"] >= P["pg_ended"] and JL["end"] <= AT and JL["collected"] == J["runnable_files"], (JL["started"], P["pg_ended"], JL["end"], AT)
c.fact(jl_new=len([t for t in JL["failed_names"] if t not in SH[1]["failed_names"] + SH[2]["failed_names"]]), billing_alone="yes", model_url_red=JL["model_url_red"])
MODEL_URL_TEXT = f", trong đó {JL['model_url_red']} phép đỏ vì thiếu `AMC_LOCAL_MODEL_URL` (hành trình đo cần mô hình cục bộ; phiếu của hạng mục không có ngân sách mô hình nên không đặt biến này)" if JL["model_url_red"] else ""
L = c.fact(jl_passed=JL["passed"], jl_failed=JL["failed"], jl_skipped=JL["skipped"], jl_started=JL["started"], jl_ended=JL["end"], jl_seconds=dec(JL["seconds"]), jl_skipped_places=len(JL["skipped_at"]))
assert L["jl_passed"] + L["jl_failed"] + L["jl_skipped"] == J["journey_collected"], L
JL_SHORT_NAMES = "; ".join(f"`{t.split('::')[0].replace('tests/', '')}::{t.split('::')[1].split('[')[0]}`" for t in JL["failed_names"])
AUDIT_ALL = JL.get("audit_red", 0) == L["jl_failed"] and JL["failed"] > 0
c.fact(jl_audit_red=JL.get("audit_red", 0))
jl_failed_full = f"{L['jl_failed']} lỗi" + ("" if not JL["failed_names"] else f" ({JL_SHORT_NAMES}" + (": kiểm độ tương phản trong audit tiếp cận" if AUDIT_ALL else "") + ")")
jl_failed_text = f"{L['jl_failed']} lỗi" + (f" (cả {L['jl_failed']} là kiểm độ tương phản trong audit tiếp cận; tên ở dòng «Sàn test» và ở mục 11)" if AUDIT_ALL else (" (" + JL_SHORT_NAMES + ")" if JL["failed_names"] else ""))
trust_text(jl_failed_full, jl_failed_text)
VERSIONS = re.search(r"influence versions: (\[.*?\])", c.log(f"{PREFIX}-lab-versions.log"))
LEVELS = re.findall(r"\((\d+),\)", VERSIONS.group(1)) if VERSIONS else []
assert LEVELS == [str(n) for n in range(1, 8)], VERSIONS and VERSIONS.group(0)
LV = c.fact(influence_level=int(LEVELS[-1]), influence_versions=len(LEVELS))
MOVED = sorted(p.name for p in (W / "logs" / "AD-60t-knowledge-browser-evidence").iterdir())
assert MOVED == ["content-evidence", "marketing-studio", "unit-clarification"], MOVED
MV = c.fact(moved_folders=len(MOVED))

# --- the read-only agents: the wrapped file the reader read is the ledger at the previous records commit; the remarks checked by command --------------
WRAPPED = (W / "tmp" / "r113-ledger-w.txt").read_text(encoding="utf-8").split("\n")
while WRAPPED and WRAPPED[-1] == "":
    WRAPPED.pop()
prev_ledger = W / "tmp" / "r113-ledger-prev.txt"
prev_ledger.write_text(git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md"), encoding="utf-8", newline="\n")
subprocess.run([sys.executable, "-X", "utf8", str(W / "tmp" / "r42_wrap_generic.py"), str(prev_ledger), str(W / "tmp" / "r113-ledger-prev-w.txt"), "1500"], check=True, capture_output=True)
assert (W / "tmp" / "r113-ledger-prev-w.txt").read_text(encoding="utf-8") == "\n".join(WRAPPED) + "\n", "the wrapped file the reader read is not the ledger at the previous records commit"
REPORT = (W / "tmp" / "r113-ledger-read.txt").read_text(encoding="utf-8")
assert REPORT.startswith("LINES READ: ") and int(REPORT.split("\n")[0].split(": ")[1]) in (len(WRAPPED), len(WRAPPED) + 1) and "NOTES FOR THE NEXT WRITER" in REPORT, (REPORT[:40], len(WRAPPED))
AG = c.fact(agent_tokens=READER_META["totalTokens"], agent_tool_uses=READER_META["totalToolUseCount"], agent_seconds=READER_META["totalDurationMs"] // 1000)
lock_dt = datetime(*map(int, LOCKFULL.group(1).split("-")), *map(int, LOCKFULL.group(2).split(":")))
ANSWERED = datetime.fromisoformat(READER_META["completedAt"].replace("Z", "+00:00"))
AGENT_AFTER = c.fact(agent_after=int((ANSWERED.timestamp() - lock_dt.timestamp()) // 60))["agent_after"]  # the reader answered while the PostgreSQL suite ran, before any write
assert 0 <= AGENT_AFTER <= 60, AGENT_AFTER
HG = c.fact(helper_tokens=HELPER_META["totalTokens"], helper_tool_uses=HELPER_META["totalToolUseCount"], helper_seconds=HELPER_META["totalDurationMs"] // 1000)
REMARKS = json.loads((W / "tmp" / "r113-remarks.json").read_text(encoding="utf-8"))
assert REMARKS["total"] == REMARKS["true"] + REMARKS["not_errors"] + REMARKS["known"] == 6 and set(REMARKS) >= {"total", "true", "not_errors", "known", "text", "short"}, REMARKS
c.fact(remarks_total=REMARKS["total"], remarks_true=REMARKS["true"], remarks_not=REMARKS["not_errors"], remarks_known=REMARKS["known"])
# remark checks by command: (1) the first sentence of the Lab row names level 6 while the lab holds level 7 (VERSIONS above); (2) the time labels of «Sàn test»
# lie in the lock windows of runs 110, 109 and 102; (3) the word boundary exists; (4) the counter carries the note of its own row; (5) 115 minutes is 13:39:55 - 11:44:45
LABROW = c.rows[c._line("| Lab |")]
LAB_OLD = (f"Đo ở lượt {REMARKS['lab_stamp']} ngày 14/12/2026: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; ba dòng migration của thương mại, thanh toán và bộ nhận webhook ở mức 1, "
           "dòng PR & Influence ở mức 6, dòng support desk ở mức 3, dòng báo giá và hợp đồng ở mức 4, đọc bằng lệnh từ các bảng phiên bản của lab, `$W/logs/AD-60f-lab-versions.log`)")
assert LABROW.count(LAB_OLD) == 1 and "ở mức 6" in LAB_OLD, LABROW[:420]
trust_text(LAB_OLD)
WINDOWS = {run: json.loads((EVIDENCE / f"closing-facts-{run}.json").read_text(encoding="utf-8")) for run in (102, 109, 110)}


def inside(run, label):  # the time label lies between the lock start and the record time of the run (the window may cross midnight)
    lock5, at5 = WINDOWS[run]["lock"][-8:][:5], WINDOWS[run]["at"]
    return lock5 <= label <= at5 if lock5 <= at5 else (label >= lock5 or label <= at5)


assert all(inside(run, label) for run, label in ((110, "10:22"), (109, "09:14"), (102, "00:10"))), {r: (WINDOWS[r]["lock"], WINDOWS[r]["at"]) for r in WINDOWS}
assert "Toàn bộ bộ mặc định" in "\n".join(c.rows)
r32_note = c.rows[c._line("| Lượt có tiến triển từ lần rà 32 gần nhất |")].split("|")[3].strip()
assert r32_note == "Chỉ sau một lần rà 32; review 8 không đổi số này", r32_note
assert (seconds("13:39:55") - seconds(PREV_FACTS["prev_release"])) // 60 == 115 and PREV_FACTS["prev_release"] == "11:44:45"  # the remark on «115 minutes»: run 112 against the release of run 111
RA32 = re.search(r"(\d+) lượt có tiến triển \(lượt 66 đến 97\) giữ khóa (\d+) phút \(([\d,]+) giờ\), trung bình (\d+)", "\n".join(c.rows))
MEAN32 = c.fact(ra32_runs=int(RA32.group(1)), ra32_minutes=int(RA32.group(2)), ra32_mean_as_written=int(RA32.group(4)), mean_over_32=f"{int(RA32.group(2)) / 32:.1f}".replace(".", ","))
assert MEAN32["mean_over_32"] == "37,9" and REMARKS["text"].startswith("Sáu nhận xét") and "37,9" in REMARKS["text"] and "đã sửa ở lượt này" in REMARKS["text"], MEAN32
trust_text(REMARKS["text"], REMARKS["short"])


def records_run(run):
    return git(repo, "log", "--format=%h", "-1", f"--grep=^AD-60 run {run} records").strip()


REVIEW13 = records_run(107)
WINDOW = c.fact(review13_run=107, review13_commit=REVIEW13, window_first=99, window_last=106)
assert REVIEW13 and 107 - 99 == 8, WINDOW

# --- counters, schedule, items --------------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [112, 110, 2, 27, 5, 13], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5)) == ("13", "14", "115"), sched and sched.groups()
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
assert values[0] + 1 == RUN
NEXT = RUN + 1
NEXT_REVIEW_RUN, NEXT_R32 = int(sched.group(5)), int(re.search(r"lần rà 32 gần nhất ở đầu lượt \d\d:\d\d ngày \d\d/\d\d/\d{4} \(lần thứ \w+\), lần kế ở đầu lượt (\d+) ", lich).group(1))
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
TALLY_DELTA = c.fact(tally_delta=len(tally_lines) - folded_before, tally_before=folded_before, tally_after=len(tally_lines))["tally_delta"]
assert TALLY_DELTA >= 0 and values[3] == folded_before and all(re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d BUSY AD-60$", line) for line in tally_lines[folded_before:]), (len(tally_lines), folded_before)
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + TALLY_DELTA, values[4] + 1, values[5] + 1]
items = [r for r in c.rows if re.match(ITEM_ROW, r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 24, 34, 1, 3), (len(items), tally)
c.items(len(items), DONE)
c.fact(tally=dict(tally))
ORDINAL, PREV_ORDINAL = words(RUN - 88), words(values[0] - 88)
N = c.fact(run=RUN, prev=values[0], next_run=NEXT, next_review_run=NEXT_REVIEW_RUN, next_r32=NEXT_R32, counters=values, lines=len(WRAPPED), ordinal=ORDINAL)
assert (ORDINAL, PREV_ORDINAL, words(RUN), words(values[1] + 1), words(values[3] + TALLY_DELTA)) == ("hai mươi lăm", "hai mươi bốn", "một trăm mười ba", "một trăm mười một", "hai mươi bảy"), (ORDINAL, PREV_ORDINAL, words(RUN), words(values[1] + 1), words(values[3] + TALLY_DELTA))
READ_TEXT = f"Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc; tác tử trả lời {AGENT_AFTER} phút sau khi lấy khóa, trong lúc bộ PostgreSQL chạy và trước mọi lần ghi sổ, {AG['agent_tokens']} token); một tác tử chỉ đọc thứ hai tìm lệnh và công cụ của các lượt đóng trước ({HG['helper_tokens']} token, {HG['helper_tool_uses']} lần dùng công cụ)."
PREV_READ = f"Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc), tác tử trả lời {AGENT_AFTER} phút sau khi lấy khóa và trước mọi lần ghi sổ;"
FLOOR_HEAD = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \(.*?\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest", c.rows[c._line("| Sàn test |")])
assert FLOOR_HEAD and FLOOR_HEAD.group(3) == FLOOR_TREE, FLOOR_HEAD and FLOOR_HEAD.groups()
FL = c.fact(floor=[int(x) for x in FLOOR_HEAD.group(4, 5, 6, 7)], floor_run=values[0] - 2)  # measured by run 110; runs 112 and 113 did not rerun the default suite
FLOOR, FLOOR_RUN = FL["floor"], FL["floor_run"]
assert FLOOR == [1238, 761, 477, 43] and FLOOR_RUN == 110, FL

# --- section 8: fields 10, 11, 14 and 15 of the AD-60 sheet grow ------------------------------------------------------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)]
trust_text(*(c.rows[i] for i in range(start, end)))
PG_SHORT = f"bộ PostgreSQL đầy đủ trên nhánh lab: {P['pg_passed']} đạt, {P['pg_failed']} lỗi ({known_text}; {new_text}), {P['pg_skipped']} bỏ qua"
JL_SHORT = f"hành trình Chromium trên nhánh lab: {J['runnable_files']} tệp thu thập {J['journey_collected']} phép thử, {L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {jl_failed_text}; {J['server_files']} tệp cần máy chủ đang chạy nên chưa đo"
T10 = (f"Tiến độ lượt {AT} ngày {DAY} (lượt đo, không đổi mã): {PG_SHORT}, {P['pg_subtests']} subtest đạt; {JL_SHORT}. Chưa làm: đóng L3 (lượt {NEXT}).")
T11 = (f"Lượt {RUN}: bộ PostgreSQL đầy đủ (`AMC_TEST_PG=1`, nạp env lab; `$W/logs/{PGNAME}`) và {J['runnable_files']} tệp hành trình trên nhánh lab (`$W/logs/{JLNAME}`); "
       f"bộ mặc định không chạy lại (cây mã bằng cây của sàn `{FLOOR_TREE}`).")
T14 = (f"Thêm lượt {RUN}: `$W/logs/{PGNAME}`, `AD-60t-journeys-lab-1.log`, `AD-60t-journeys-shard-1` đến `-4` (bốn nhóm không nạp env), `AD-60t-journey-billing-probe.log`, `AD-60t-lab-versions.log`, "
       f"`$W/logs/AD-60t-knowledge-browser-evidence/` (thư mục do hành trình ghi vào gốc repo, đã chuyển ra); `$W/tmp/r113.py`, `r113_progress.py` (ánh xạ ký tự tiến độ sang tên phép thử).")
T15 = (f"Bàn giao từ lượt {RUN}: hai số đo đã ghi ở dòng «Bộ đầy đủ có PostgreSQL», ở dòng «Kiểm thử» và trong nhật ký; AD-60 vẫn IN_PROGRESS. Lượt {NEXT} lấy khóa bằng mã `{ITEM}` và đóng `{ITEM}` ở mức L3 trong lab "
       f"(mẫu `$W/tmp/r79.py`, `r86.py`; cây mã không đổi thì không chạy lại hai bộ; sửa câu «chưa đóng» của `docs/INFLUENCE-OPERATIONS.md` và dòng MKT-14 của hai tệp trạng thái trong cùng lượt đóng; "
       f"ghi «Thách thức dành cho người phản biện» rồi chuyển phiếu sang lưu trữ phần E). Giới hạn mang theo không đổi: chưa có API liệt kê nhân viên của tenant cho editor.")
trust_text(T10, T11, T14, T15)
c.brief(HEADING, "10. Acceptance criteria", T10)
c.brief(HEADING, "11. Test requirements", T11)
c.brief(HEADING, "14. Required evidence", T14)
c.brief(HEADING, "15. Stop, rollback, handoff", T15)
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
assert GROWN["10"] <= 700 and GROWN["11"] <= 500 and max(GROWN.values()) <= 900, GROWN
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("10", "11", "14", "15")), GROWN

# --- archive: the journal row and one measurement -----------------------------------------------------------------------------------------
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Lượt đo hai nhánh của lần đóng, không đổi mã, không đổi tài liệu, không gọi mô hình. Bộ PostgreSQL đầy đủ (`AMC_TEST_PG=1`, nạp env lab): chạy ở lượt {LOCK} đến {P['pg_ended']} ngày {DAY} trên cây sạch `{CODE}` "
    f"({P['collected']} phép thử thu thập): {P['pg_passed']} đạt, {P['pg_failed']} lỗi ({known_text}; {new_text}), {P['pg_skipped']} bỏ qua, {P['pg_subtests']} subtest đạt ({P['pg_seconds']} s theo pytest, {P['pg_wall']} s theo đồng hồ, tính từ giờ tạo tệp log đến giờ tạo tệp mã thoát; mã thoát {P['pg_exit']}); "
    f"vị trí phép đỏ đối chiếu bằng cách ánh xạ ký tự tiến độ sang danh sách thu thập (`$W/tmp/r113_progress.py`). So với lần trước ({PREV_PG_LABEL}: 1123 đạt, 3 lỗi, 4 bỏ qua): đạt {sign(DP)}{DP}, lỗi {sign(DF)}{DF}, bỏ qua {sign(DS)}{DS}. "
    f"Hành trình Chromium `tests/browser_*.py` (ngoài bộ mặc định, AD-38): {J['browser_files']} tệp; {J['server_files']} tệp đọc `AMC_BROWSER_TEST_URL` lúc import nên chỉ chạy được với máy chủ đang chạy (CI), chưa đo ở đây; {J['runnable_files']} tệp còn lại thu thập {J['journey_collected']} phép thử. "
    f"Trên nhánh lab (nạp env lab, `AMC_TEST_PG=1`, một tiến trình tuần tự, chạy sau khi bộ PostgreSQL xong): {L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {jl_failed_full} ({L['jl_seconds']} s){MODEL_URL_TEXT}. "
    f"Lần chạy sơ bộ không nạp env, chia bốn nhóm chạy song song lúc {S['shard_started']}: {S['shard_passed']} đạt, {S['shard_skipped']} bỏ qua, {S['shard_failed']} lỗi: `browser_research_instruction.py` (phép thử đòi PostgreSQL: `postgres_api()` khẳng định dialect nên đỏ thay vì bỏ qua khi thiếu env) và `browser_billing.py` bước 4 (trang đọc trước bị chấp nhận thay vì 409; {BILLING_ALONE_TEXT}; đã ghi ở mục 11). "
    f"Hành trình ghi thư mục `knowledge-browser-evidence/` vào gốc repo (chưa được bỏ qua): đã chuyển ra `$W/logs/AD-60t-knowledge-browser-evidence/` và `$W/logs/AD-60t-knowledge-browser-evidence-lab/` (sau lần sơ bộ và sau lần trên nhánh lab). Bộ mặc định không chạy lại (cây mã bằng cây của sàn `{FLOOR_TREE}`). "
    f"{READ_TEXT} {REMARKS['text']} "
    f"Ứng dụng báo lịch `enabled` {APPF['app']['enabled']}, `{APPF['app']['status']}` ở đầu lượt, lượt thứ {N['ordinal']} liên tiếp; lời gọi định kỳ đến trước {READER_LOCAL[:5]} (tác tử đọc sổ khởi động lúc {READER_LOCAL}), lấy khóa lúc {LOCK} ({GAP} phút sau khi lượt {values[0]} nhả khóa). "
    f"| không có commit của hạng mục; `$W/logs/AD-60t-pg-full-1.log`, `AD-60t-journeys-lab-1.log`, `AD-60t-journeys-shard-1` đến `-4` (không kể tệp chứa token) "
    f"| Lượt {NEXT}: đóng `AD-60` ở mức L3 trong lab bằng hai số đo của lượt này |")
c.measure(
    f"| Bộ PostgreSQL đầy đủ (`$W/logs/{PGNAME}`) và hành trình trên nhánh lab (`$W/logs/{JLNAME}`), cây `{CODE}`, lượt {LOCK} đến {L['jl_ended']} ngày {DAY} | "
    f"PostgreSQL: {P['collected']} thu thập, {P['pg_passed']} đạt, {P['pg_failed']} lỗi ({known_text}; {new_text}), {P['pg_skipped']} bỏ qua, {P['pg_subtests']} subtest đạt ({P['pg_seconds']} s theo pytest, {P['pg_wall']} s theo đồng hồ); "
    f"hành trình: {J['runnable_files']} tệp, {J['journey_collected']} thu thập, {L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {jl_failed_full} ({L['jl_seconds']} s); sơ bộ không nạp env, bốn nhóm song song: {S['shard_passed']} đạt, {S['shard_skipped']} bỏ qua, {S['shard_failed']} lỗi |")

# --- the ledger: counters, schedule, item row, previous run, current work, next work, checkpoint ---------------------------------
c.counters(*NEW_COUNTERS, review_note)
trust_text(lich)
ACTIVE = re.search(r"ở đầu lượt (\d+) và lượt (\d+) \(lượt (\d+) mở lúc \d\d:\d\d, \d+ phút sau khi lượt (\d+) nhả khóa lúc \d\d:\d\d:\d\d\), lượt thứ (\w+(?: \w+)*) liên tiếp", lich)
assert ACTIVE and ACTIVE.group(1, 2, 3, 4, 5) == (str(values[0] - 1), str(values[0]), str(values[0]), str(values[0] - 1), PREV_ORDINAL), ACTIVE and ACTIVE.groups()
TOTALS = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển", lich)
assert TOTALS and TOTALS.group(1) == words(values[0]).capitalize() and TOTALS.group(2) == words(values[1]), (TOTALS and TOTALS.groups(), words(values[0]), words(values[1]))
NEW_ACTIVE = f"ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ {N['ordinal']} liên tiếp"
for old, new in (
        (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (ACTIVE.group(0), NEW_ACTIVE),
        (TOTALS.group(0), f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển")):
    swap("| Lịch |", old, new)
if TALLY_DELTA:
    assert lich.count(f"{words(values[3])} lượt không có khóa") == 1, words(values[3])
    swap("| Lịch |", f"{words(values[3])} lượt không có khóa", f"{words(values[3] + TALLY_DELTA)} lượt không có khóa")
NEW_LICH = c.rows[c._line("| Lịch |")]
assert NEW_ACTIVE in NEW_LICH and f"trong đó {words(values[1] + 1)} lượt có tiến triển" in NEW_LICH and f"{words(RUN).capitalize()} lượt định kỳ có khóa" in NEW_LICH, NEW_LICH[-520:]
# section 0 and 12: the rows that carry the latest measurement of the full suite, and the lab
PGROW = "| Bộ đầy đủ có PostgreSQL |"
OLD_PGHEAD = ("cơ sở dữ liệu lab; chạy ở lượt 14:29 đến 15:20 ngày 13/12/2026 trên cây `3f627c5` (kết thúc giai đoạn bốn module trong sandbox, sau AD-06 đến AD-09): 1123 đạt, 3 lỗi, 4 bỏ qua, 0 xfail, 43 subtest đạt "
              "(3028,87 s theo pytest, 3042 s theo đồng hồ; mã thoát 1). Lỗi: 3 phép thử đã biết của AD-44, do mã của revision lịch sử không khởi động ở cổng lược đồ 27; 0 lỗi mới. Bỏ qua: 4 phép thử, lần này gọi được tệp và dòng nhờ chạy với `-rs`:")
assert c.rows[c._line(PGROW)].count(OLD_PGHEAD) == 1, c.rows[c._line(PGROW)][:300]
trust_text(OLD_PGHEAD)
NEW_PGHEAD = (f"cơ sở dữ liệu lab; chạy ở lượt {LOCK} đến {P['pg_ended']} ngày {DAY} trên cây sạch `{CODE}` (lượt đo của lần đóng `AD-60`, dòng PR & Influence ở mức {LV['influence_level']} theo `$W/logs/AD-60t-lab-versions.log`): "
              f"{P['pg_passed']} đạt, {P['pg_failed']} lỗi, {P['pg_skipped']} bỏ qua, 0 xfail, {P['pg_subtests']} subtest đạt ({P['pg_seconds']} s theo pytest, {P['pg_wall']} s theo đồng hồ, tính từ giờ tạo tệp log đến giờ tạo tệp mã thoát; mã thoát {P['pg_exit']}). "
              f"Lỗi: {known_text}; {new_text}. Bỏ qua: {P['pg_skipped']} phép thử, gọi tên bằng cách ánh xạ ký tự tiến độ sang danh sách thu thập (lý do bỏ qua không in vì chạy với `-q` không có `-rs` và không có junit XML): {PG_SKIP_TEXT}; bốn phép như lần trước, hai phép thêm là hai biến thể `[sqlite]` của phép thử SQL thô và của phép thử đua của bộ nhận webhook (`AD-56`). "
              f"So với lần trước (lượt 14:29 đến 15:20 ngày 13/12/2026, cây `3f627c5`: 1123 đạt, 3 lỗi, 4 bỏ qua): đạt {sign(DP)}{DP}, lỗi {sign(DF)}{DF}, bỏ qua {sign(DS)}{DS}. "
              "Chạy trên cơ sở dữ liệu lab có sẵn dữ liệu hành trình, không phải cơ sở dữ liệu trống như CI. Bằng chứng `$W/evidence/AD-60/` (nhãn lượt 113), log `$W/logs/AD-60t-pg-full-1.log`. Trước đó, chạy ở lượt 14:29 đến 15:20 ngày 13/12/2026 trên cây `3f627c5` (kết thúc giai đoạn bốn module trong sandbox, sau AD-06 đến AD-09): "
              "1123 đạt, 3 lỗi, 4 bỏ qua, 0 xfail, 43 subtest đạt (3028,87 s theo pytest, 3042 s theo đồng hồ; mã thoát 1). Lỗi: 3 phép thử đã biết của AD-44, do mã của revision lịch sử không khởi động ở cổng lược đồ 27; 0 lỗi mới. Bỏ qua: 4 phép thử, lần này gọi được tệp và dòng nhờ chạy với `-rs`:")
swap(PGROW, OLD_PGHEAD, NEW_PGHEAD)
for old, new in (
        ("(chạy lại ở lượt 14:29 ngày 13/12/2026)", f"(chạy lại ở lượt {LOCK} ngày {DAY}; trước đó ở lượt 14:29 ngày 13/12/2026)"),
        ("Bộ PostgreSQL đầy đủ chạy lần gần nhất ở lượt 14:29 đến 15:20 ngày 13/12/2026 trên cây `3f627c5` khi kết thúc giai đoạn bốn module (1123 đạt, 3 lỗi, 4 bỏ qua). Trước đó, bộ đã chạy lại ở lượt 01:08",
         f"Bộ PostgreSQL đầy đủ chạy lần gần nhất ở lượt {LOCK} đến {P['pg_ended']} ngày {DAY} trên cây sạch `{CODE}` ({P['pg_passed']} đạt, {P['pg_failed']} lỗi, {P['pg_skipped']} bỏ qua; dòng «Bộ đầy đủ có PostgreSQL»). "
         "Trước đó, ở lượt 14:29 đến 15:20 ngày 13/12/2026 trên cây `3f627c5` khi kết thúc giai đoạn bốn module (1123 đạt, 3 lỗi, 4 bỏ qua). Trước đó, bộ đã chạy lại ở lượt 01:08"),
        ("Phép thử hành trình `browser_*.py` không thuộc bộ mặc định (AD-38).",
         f"Phép thử hành trình `browser_*.py` không thuộc bộ mặc định (AD-38). Đo ở lượt {RUN} trên nhánh lab: {J['runnable_files']} tệp thu thập {J['journey_collected']} phép thử, {L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {jl_failed_full}; "
         f"{J['server_files']} tệp khác cần máy chủ đang chạy (`AMC_BROWSER_TEST_URL`) nên chưa chạy.")):
    assert c.rows[c._line("| Sàn test |")].count(old) == 1, old[:70]
    swap("| Sàn test |", old, new)
KT = "| Kiểm thử |"
OLD_KT = ("lần gần nhất ở lượt 14:29 đến 15:20 ngày 13/12/2026 trên cây `3f627c5` khi kết thúc giai đoạn bốn module (1123 đạt, 3 lỗi (3 phép thử đã biết của AD-44, do mã của revision lịch sử không khởi động ở cổng lược đồ 27; 0 lỗi mới), 4 bỏ qua); "
          "lần trước: lượt 01:08 ngày 13/12/2026, cây `d70af2d` (1090 đạt, 3 lỗi thuộc AD-44, 4 bỏ qua).")
assert c.rows[c._line(KT)].count(OLD_KT) == 1, c.rows[c._line(KT)][-700:]
trust_text(OLD_KT)
swap(KT, OLD_KT,
       f"lần gần nhất ở lượt {LOCK} đến {P['pg_ended']} ngày {DAY} trên cây sạch `{CODE}` ({P['pg_passed']} đạt, {P['pg_failed']} lỗi ({known_text}; {new_text}), {P['pg_skipped']} bỏ qua); "
       "lần trước: lượt 14:29 đến 15:20 ngày 13/12/2026, cây `3f627c5` (1123 đạt, 3 lỗi thuộc AD-44, 4 bỏ qua); trước đó: lượt 01:08 ngày 13/12/2026, cây `d70af2d` (1090 đạt, 3 lỗi thuộc AD-44, 4 bỏ qua).")
NEW_LAB = (f"Đo ở lượt {LOCK} ngày {DAY}: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; ba dòng migration của thương mại, thanh toán và bộ nhận webhook ở mức 1, dòng PR & Influence ở mức {LV['influence_level']}, dòng support desk ở mức 3, "
           f"dòng báo giá và hợp đồng ở mức 4, đọc bằng lệnh từ các bảng phiên bản của lab, `$W/logs/AD-60t-lab-versions.log`)")
trust_text(NEW_LAB)
swap("| Lab |", LAB_OLD, NEW_LAB)
# section 11: the rows that carry the latest measurement of the full suite, the row of AD-38 with the new count, and a risk row for the billing journey
RS = "| Từ lược đồ 27, cổng khởi động"
for old, new in (
        ("Bộ test đầy đủ trên PostgreSQL (khoảng 51 phút theo đồng hồ) đã chạy lại với lược đồ 27, lần gần nhất ở lượt 14:29 đến 15:20 ngày 13/12/2026 khi kết thúc giai đoạn bốn module (dòng «Bộ đầy đủ có PostgreSQL»)",
         f"Bộ test đầy đủ trên PostgreSQL (khoảng {P['wall_minutes']} phút theo đồng hồ ở lần gần nhất) đã chạy lại với lược đồ 27, lần gần nhất ở lượt {LOCK} đến {P['pg_ended']} ngày {DAY} (dòng «Bộ đầy đủ có PostgreSQL»)"),
        ("Bộ PostgreSQL đầy đủ chạy lại ở lượt 14:29 đến 15:20 ngày 13/12/2026 trên cây `3f627c5` khi kết thúc giai đoạn bốn module: 1123 đạt, 3 lỗi, 4 bỏ qua, 43 subtest đạt (3028,87 s); lỗi: 3 phép thử đã biết của AD-44, do mã của revision lịch sử không khởi động ở cổng lược đồ 27; 0 lỗi mới. Trước đó, sau M3,",
         f"Bộ PostgreSQL đầy đủ chạy lại ở lượt {LOCK} đến {P['pg_ended']} ngày {DAY} trên cây `{CODE}`: {P['pg_passed']} đạt, {P['pg_failed']} lỗi, {P['pg_skipped']} bỏ qua, {P['pg_subtests']} subtest đạt ({P['pg_seconds']} s); lỗi: {known_text}; {new_text}. "
         "Trước đó, ở lượt 14:29 đến 15:20 ngày 13/12/2026 trên cây `3f627c5` khi kết thúc giai đoạn bốn module: 1123 đạt, 3 lỗi, 4 bỏ qua, 43 subtest đạt (3028,87 s); lỗi: 3 phép thử đã biết của AD-44, do mã của revision lịch sử không khởi động ở cổng lược đồ 27; 0 lỗi mới. Trước đó, sau M3,")):
    assert c.rows[c._line(RS)].count(old) == 1, old[:70]
    swap(RS, old, new)
R3 = "| Ba phép thử chạy mã của revision lịch sử"
if len(PG["still"]) == 3:
    THREE = "Vẫn đỏ ở lần chạy gần nhất, lượt 14:29 ngày 13/12/2026 khi kết thúc giai đoạn bốn module (3 phép thử), và ở lần trước, lượt 01:08 ngày 13/12/2026 (3 phép thử, đo ở AD-55)."
    assert c.rows[c._line(R3)].count(THREE) == 1, c.rows[c._line(R3)][-420:]
    swap(R3, THREE, f"Vẫn đỏ ở lần chạy gần nhất, lượt {LOCK} đến {P['pg_ended']} ngày {DAY} (3 phép thử), và ở lần trước, lượt 14:29 ngày 13/12/2026 khi kết thúc giai đoạn bốn module (3 phép thử).")
AD38 = "| Bộ mặc định chỉ thu thập tệp theo mẫu `test_*.py`."
AD38_OLD = "`browser_strategy_provenance.py` và `browser_strategy_model_return.py` chưa có trong `ci.yml`."
assert c.rows[c._line(AD38)].count(AD38_OLD) == 1, c.rows[c._line(AD38)][:500]
swap(AD38, AD38_OLD, AD38_OLD + f" Đo lại ở lượt {RUN}: {J['browser_files']} tệp `tests/browser_*.py`, trong đó {J['runnable_files']} tệp thu thập được {J['journey_collected']} phép thử và {J['server_files']} tệp cần máy chủ đang chạy (`AMC_BROWSER_TEST_URL` lúc import); {L['jl_skipped']} phép thử bỏ qua trên nhánh lab.")
BILLING_RED = c.fact(billing_lab_red=len([t for t in JL["failed_names"] if t.startswith("tests/browser_billing.py::")]))["billing_lab_red"]
BILLING_STATE = (f"vẫn đỏ ở {BILLING_RED} phép thử của tệp này trên nhánh lab của lượt này" if BILLING_RED else "trên nhánh lab của lượt này (một tiến trình tuần tự) phép thử của tệp này đạt")
ALONE_RED = [f"`$W/logs/AD-60t-journey-billing-alone-{i}.log`" for i, (_, s) in enumerate(ALONE, 1) if s == "failed"]
BILLING_WHERE = f"một lần trong lần chạy sơ bộ bốn nhóm song song không nạp env (lượt {RUN}, `$W/logs/AD-60t-journeys-shard-2-1.log`)" + \
    (f" và {len(ALONE_RED)} lần trong {len(ALONE)} lần chạy riêng một mình sau đó ({', '.join(ALONE_RED)})" if ALONE_RED else "")
BILLING = (f"| Hành trình `tests/browser_billing.py` bước 4: trang đọc trước khi đổi gói bị máy chủ chấp nhận thay vì trả 409: {BILLING_WHERE} "
           f"| Nếu là lỗi của máy chủ thì hai người đổi gói cùng lúc có thể mất cập nhật; nếu do trang nạp lại giữa chừng thì phép thử không ổn định dưới tải. Đã đọc mã: máy chủ so `body.version` với phiên bản của thuê bao (`app/billing.py`), trang gửi phiên bản của lần `load()` gần nhất (`app/static/billing-desk.js`), vỏ ứng dụng không có bộ đếm thời gian nạp lại route; gốc chưa rõ | Vòng tự động (AD-08) "
           f"| Mở từ lượt {AT} ngày {DAY}; {BILLING_ALONE_TEXT}, dưới tải của bộ PostgreSQL; {BILLING_STATE}; chưa sửa |")
c.after(AD38, [BILLING])
if AUDIT_ALL:
    CONTRAST = (f"| Ba hành trình đỏ ở nhánh lab vì kiểm độ tương phản trong audit tiếp cận: {JL_SHORT_NAMES} | Văn bản có độ tương phản thấp ở chế độ tối làm người dùng đọc khó; nếu phép kiểm đọc màu trước khi giao diện chuyển xong thì phép thử không ổn định | Vòng tự động (chưa xếp hạng mục) "
                f"| Mở từ lượt {AT} ngày {DAY}; các phép này đạt ở lần chạy sơ bộ không nạp env (bốn nhóm song song), đỏ ở lần chạy tuần tự trên nhánh lab của lượt {RUN}; chưa phân loại được lỗi giao diện hay thời điểm đo |")
    c.after("| Hành trình `tests/browser_billing.py` bước 4:", [CONTRAST])
# the item row: still IN_PROGRESS; the measurement is recorded
ITEM_ROW_PREFIX = f"| {ITEM} |"
ITEM_OLD = "khẳng định đạt); còn đóng L3 | IN_PROGRESS |"
assert c.rows[c._line(ITEM_ROW_PREFIX)].endswith(ITEM_OLD), c.rows[c._line(ITEM_ROW_PREFIX)][-200:]
swap(ITEM_ROW_PREFIX, ITEM_OLD,
       f"khẳng định đạt); lượt {AT} ngày {DAY}: bộ PostgreSQL đầy đủ {P['pg_passed']} đạt, {P['pg_failed']}{KNOWN_PHRASE}, {P['pg_skipped']} bỏ qua; hành trình trên nhánh lab {L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {jl_failed_text}; còn đóng L3 | IN_PROGRESS |")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Lượt đo hai nhánh của lần đóng, không đổi mã, không đổi tài liệu: bộ PostgreSQL đầy đủ trên nhánh lab {P['pg_passed']} đạt, {P['pg_failed']} lỗi ({known_text}; {new_text}), {P['pg_skipped']} bỏ qua, {P['pg_subtests']} subtest đạt "
    f"({P['pg_seconds']} s theo pytest, {P['pg_wall']} s theo đồng hồ), so với lần trước ({PREV_PG_LABEL}: 1123 đạt, 3 lỗi, 4 bỏ qua): đạt {sign(DP)}{DP}, lỗi {sign(DF)}{DF}, bỏ qua {sign(DS)}{DS}; "
    f"hành trình Chromium trên nhánh lab ({J['runnable_files']} tệp, {J['journey_collected']} phép thử): {L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {jl_failed_text}; {J['server_files']} tệp cần máy chủ đang chạy nên chưa đo; "
    f"lần sơ bộ không nạp env, bốn nhóm song song: {S['shard_passed']} đạt, {S['shard_skipped']} bỏ qua, {S['shard_failed']} lỗi (ghi ở mục 11 và ở mục 0). "
    f"{PREV_READ} {REMARKS['short']} Ứng dụng báo lịch `enabled` {APPF['app']['enabled']}, `{APPF['app']['status']}` ở đầu lượt, lượt thứ {N['ordinal']} liên tiếp |"))
HD, VK = "| Hạng mục đang làm |", "| Việc kế |"
trust_text(c.rows[c._line(HD)], c.rows[c._line(VK)])
for old, new in (
        (f"Việc kế: lượt {RUN} lấy khóa bằng mã `AD-60` và đóng `AD-60` ở mức L3 trong lab, chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ;",
         f"Việc kế: lượt {NEXT} lấy khóa bằng mã `AD-60` và đóng `AD-60` ở mức L3 trong lab bằng hai số đo của lượt {RUN} (bộ PostgreSQL đầy đủ: {P['pg_passed']} đạt, {P['pg_failed']} lỗi, {P['pg_skipped']} bỏ qua; hành trình trên nhánh lab: {L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {jl_failed_text}), không chạy lại hai bộ nếu cây mã không đổi;"),
        ("ở `e781faa` từ lượt 13:41 ngày 15/12/2026; còn đóng ở mức L3 trong lab.",
         f"ở `e781faa` từ lượt 13:41 ngày 15/12/2026; lượt {RUN} đo hai nhánh của lần đóng (không đổi mã), {P['pg_passed']} đạt và {P['pg_failed']}{KNOWN_PHRASE} trong bộ PostgreSQL đầy đủ; còn đóng ở mức L3 trong lab.")):
    assert c.rows[c._line(HD)].count(old) == 1, old[:60]
    swap(HD, old, new)
vk = c.rows[c._line(VK)]
VK_OLD = f"Việc kế: lượt {RUN} lấy khóa bằng mã `AD-60` và đóng `AD-60` ở mức L3 trong lab (chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ; tài liệu module ở `2932153`,"
assert vk.count(VK_OLD) == 1, VK_OLD[:60]
swap(VK, VK_OLD, f"Việc kế: lượt {NEXT} lấy khóa bằng mã `AD-60` và đóng `AD-60` ở mức L3 trong lab (lượt {RUN} đã đo: bộ PostgreSQL đầy đủ {P['pg_passed']} đạt, {P['pg_failed']} lỗi đã biết, {P['pg_skipped']} bỏ qua; hành trình trên nhánh lab {L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {jl_failed_text}; tài liệu module ở `2932153`,")
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
assert tailtxt.endswith(" |")
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
c.tail(KE, LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): đo hai nhánh của lần đóng `AD-60` (bộ PostgreSQL đầy đủ {P['pg_passed']} đạt, {P['pg_failed']} lỗi, {P['pg_skipped']} bỏ qua; hành trình trên nhánh lab {L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {jl_failed_text}), không đổi mã, không đổi tài liệu")
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** "),
        (f"Việc ưu tiên: lượt {RUN} lấy khóa bằng mã `AD-60` (đang IN_PROGRESS;", f"Việc ưu tiên: lượt {NEXT} lấy khóa bằng mã `AD-60` (đang IN_PROGRESS;"),
        (") và đóng `AD-60` ở mức L3 trong lab, chạy lại toàn bộ hành trình Chromium và bộ PostgreSQL đầy đủ trên nhánh lab (quyết định của lượt 100 và của lượt 106 ở lưu trữ phần B; tài liệu module cho lối rút lại ở lượt 111, dòng MKT-14 ở lượt 112: mẫu `$W/tmp/r112.py` cho lượt cập nhật dòng trạng thái của một hạng mục đang làm (chỉ tài liệu, không chạy test),",
         f") và đóng `AD-60` ở mức L3 trong lab (hai nhánh đã đo ở lượt {RUN} trên cây `{CODE}`: bộ PostgreSQL đầy đủ {P['pg_passed']} đạt, {P['pg_failed']} lỗi, {P['pg_skipped']} bỏ qua; hành trình trên nhánh lab {L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {jl_failed_text}; cây mã không đổi thì không chạy lại; quyết định của lượt 100 và của lượt 106 ở lưu trữ phần B; tài liệu module cho lối rút lại ở lượt 111, dòng MKT-14 ở lượt 112, số đo hai nhánh ở lượt {RUN}: mẫu `$W/tmp/r112.py` cho lượt cập nhật dòng trạng thái của một hạng mục đang làm (chỉ tài liệu, không chạy test), `$W/tmp/r113.py` cho lượt đo hai nhánh của một lần đóng (không đổi mã),"),
        ("(3) sau dòng MKT-14 ở `e781faa` từ lượt 112 (mã lối rút lại ở `aa8953a` từ lượt 109, nút «Rút lại» ở `4161326` từ lượt 110; yêu cầu ở trường 8, kết quả ở trường 11 của phiếu): đóng `AD-60` ở mức L3 trong lab (mẫu lượt đóng: `$W/tmp/r79.py`, `r86.py`; ở lượt đóng chạy lại toàn bộ hành trình Chromium và bộ PostgreSQL đầy đủ trên nhánh lab, bộ đầy đủ chạy lần cuối ở lượt 73).",
         f"(3) sau số đo hai nhánh của lượt {RUN} (dòng MKT-14 ở `e781faa` từ lượt 112, mã lối rút lại ở `aa8953a` từ lượt 109, nút «Rút lại» ở `4161326` từ lượt 110; yêu cầu ở trường 8, kết quả ở trường 11 của phiếu): đóng `AD-60` ở mức L3 trong lab (mẫu lượt đóng: `$W/tmp/r79.py`, `r86.py`; lượt {RUN} đã chạy bộ PostgreSQL đầy đủ và {J['runnable_files']} tệp hành trình trên nhánh lab, cây mã không đổi thì lượt đóng không chạy lại)."),
        ("Bắt đầu bằng: lượt đóng `AD-60` ở mức L3 trong lab (mẫu `$W/tmp/r79.py`, `r86.py`: `auto_lab.py up` rồi `migrate` nếu lab chưa chạy, chạy lại toàn bộ hành trình Chromium và bộ PostgreSQL đầy đủ trên nhánh lab; đối chiếu trường 10 với tệp phép thử bằng lệnh trước khi ghi mức đã đạt;",
         f"Bắt đầu bằng: lượt đóng `AD-60` ở mức L3 trong lab (mẫu `$W/tmp/r79.py`, `r86.py`, số đo của lượt {RUN} ở dòng «Bộ đầy đủ có PostgreSQL» và trong nhật ký; `auto_lab.py up` rồi `migrate` nếu lab chưa chạy; đối chiếu trường 10 với tệp phép thử bằng lệnh trước khi ghi mức đã đạt;"),
        (f"`active` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi", f"`active` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi"),
        (f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN},", f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT},")):
    assert cp.count(old) == 1, old[:70]
    swap(CP, old, new)
assert f"Lần review 8 kế (lần thứ 14) ở đầu lượt {NEXT_REVIEW_RUN}" in c.rows[c._line(CP)]
c.lesson(f"Trước khi chạy lại toàn bộ hành trình cho một lần đóng: đọc cách mỗi tệp hành trình lấy môi trường (tệp cần máy chủ đang chạy, tệp cần env lab; thiếu env thì đỏ chứ không bỏ qua), "
         f"chạy trên nhánh lab sau khi bộ PostgreSQL xong và bằng một tiến trình tuần tự; phép thử hành trình có thể ghi thư mục vào gốc repo nên phải kiểm `git status` sau khi chạy. "
         f"Một lượt đóng có hai bộ test dài thì tách thành lượt đo và lượt ghi như lượt {RUN}, lấy khóa khi không còn bộ nào chạy. Lượt {RUN}.")
FACTS = {"run": RUN, "at": AT, "day": DAY, "item": ITEM, "kind": "measurement run of the closing (no code, no document, no test): full PostgreSQL suite and browser journeys", "code": CODE, "head": H, "calls": CALLS, "app": APPF,
         "lock": LOCKFULL.group(0), "gap": GAP, "prompt_before": READER_LOCAL, "prev_release": PREV_RELEASE, "counters_before": values, "counters_after": NEW_COUNTERS, "tally_delta": TALLY_DELTA,
         "agent_after": AGENT_AFTER, "agent": AG, "helper": HG, "lines": len(WRAPPED), "items": {"total": len(items), "done": DONE, "tally": dict(tally)}, "grown": GROWN, "facts": N,
         "pg": P | {"failed": PG["failed_names"], "new": PG["new"], "still": PG["still"], "gone": PG["gone"]}, "journeys": J, "lab_journeys": L | {"failed": JL["failed_names"], "skipped_at": JL["skipped_at"]},
         "shards": S | {"list": [{"passed": s["passed"], "failed": s["failed"], "skipped": s["skipped"], "seconds": s["seconds"]} for s in SH]}, "floor": FLOOR, "floor_tree": FLOOR_TREE, "floor_run": FLOOR_RUN,
         "next_run": NEXT, "next_review_run": NEXT_REVIEW_RUN, "next_r32": NEXT_R32, "files_since_floor": SINCE_FLOOR, "remarks": REMARKS, "agent_meta": str(Path(sys.argv[sys.argv.index("--agent-meta") + 1])), "helper_meta": str(HELPER_PATH),
         "provisional": PROVISIONAL, "lab_versions": LV, "moved": MV, "billing": BA, "known_phrase": KNOWN_PHRASE}
print(FACTS)
if not DRY:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / f"closing-facts-{RUN}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8", newline="\n")
    if TALLY_DELTA:
        (W / "logs" / "run-tally.folded").write_text(str(len(tally_lines)) + "\n", encoding="utf-8")
print(c.write())
