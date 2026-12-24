"""Run 129 (AD-59o, item AD-59): the WRITING run of the closing of AD-59 at L3 in lab. The item commit (made before this script
runs by tmp/r129_doc.sh) holds the three documents of the item: docs/BILLING-OPERATIONS.md and the SAA-05 lines of
docs/IMPLEMENTATION_STATUS.md and docs/PR9-TRACEABILITY.md. No test ran in this run: the closing stands on the two
measurements of run 128 on tree b17a914 whose code equals the code of HEAD (checked by command: only files under docs/
differ) and equals the floor tree b850d68. This script records the closing: the item row DONE, the sheet of AD-59 moved
from ledger section 8 to archive part E with the closing sentence, «Kết quả» and «Thách thức dành cho người phản biện»,
field 10 checked by command (tmp/r129_field10.py, 14 criteria), THREE counted repairs (the section-11 contrast row that
named three journeys while four journeys have been red plus the classification of the new red journey; the missing page
sentence of part two in field 6 before the move; the «mục tiêu SQLite» cluster of the «Hạng mục đang làm» row ended by
the replacement of that row),
the counters, the M3 paragraph, the «Giai đoạn» row, the dashboard, «Kiểm thử», «Kế tiếp», «Lịch», «Lượt trước» (the
carried block with its counts re-read), «Hạng mục đang làm», «Việc kế» and the checkpoint; the journal row, ONE decision
and ONE measurement; no lesson unless this run has a real one (this run: «không bài học»).
Usage: r129.py <repo> <W> [--dry]"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git, words_to_number  # noqa: E402

PREFIX, PREV, ITEM, RUN, NEXT, ITEM_NEXT = "AD-59o", "253e07b", "AD-59", 129, 130, "AD-61"
MEASURE_RUN, MEASURE, FLOOR_TREE, FLOOR = 128, "b17a914", "b850d68", [1319, 798, 521, 43]
EVIDENCE = W / "evidence" / "AD-59"
TMP = W / "tmp"
ITEMFILES = [line.strip() for line in (TMP / "r129-item-files.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
assert len(ITEMFILES) == 3 and all(f.startswith("docs/") for f in ITEMFILES), ITEMFILES
TEXTS = json.loads((TMP / "r129-texts.json").read_text(encoding="utf-8"))
c = Closing(repo, W, DRY, "r129")
AT = c.clock()["at"]
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "
FPKEEP = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"]
c.fact(names=["AD-59", "AD-60", "AD-61", "AD-44", "AD-38", "AD-56", "AD-08", "AD-35", "AD-49", "AD-50", "SAA-05", "SAA-09", "MKT-14", "G-9", "G-10", "T-03", "T-06", "WF-15"],
       tools=["r129.py", "r129_field10.py", "r129_doc.sh", "r129_c.sh", "r129_patch_docs.py", "r129_doccheck.py", "r76.py", "r129-ledger-wrapped.txt",
              "docs/AMC-THREAT-MODEL-STAGE3.md", "docs/PR16-ONBOARDING.md", "docs/PRODUCT_SPEC_V1.md", "r129-records-clone"], caps=[700, 500], widths=[1440, 820, 390], fields_count=15)


def words(value):
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        unit = "lăm" if value % 10 == 5 else units[value % 10]
        return "mười" + ("" if value == 10 else " " + unit)
    if value < 100:
        unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
        return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)
    hundreds, rest = divmod(value, 100)
    head = ("một" if hundreds == 1 else units[hundreds]) + " trăm"
    return head if rest == 0 else (head + " lẻ " + units[rest] if rest < 10 else head + " " + words(rest))


def trust_text(*lines):
    c.trusted.update(m.group(0).replace(" ", "") for line in lines for m in NUMBER.finditer(line))


def seconds(hhmmss):
    hour, minute, second = (int(x) for x in hhmmss.split(":"))
    return hour * 3600 + minute * 60 + second


def fill(text, values):
    out = text
    for key, value in values.items():
        out = out.replace("{" + key + "}", str(value))
    assert "{" not in out and "}" not in out, out[:300]  # every placeholder is filled
    return out


# --- the field-10 check BY COMMAND runs first: it stops this script when a criterion is not met -----------------------------------
F10OUT = TMP / "r129-field10-run.out"
F10JSON = TMP / "r129-field10-facts.json"
WPOS = str(W)
subprocess.run([sys.executable, "-X", "utf8", str(TMP / "r129_field10.py"), str(repo), WPOS, str(F10OUT), "--json", str(F10JSON)], check=True)
F10 = json.loads(F10JSON.read_text(encoding="utf-8"))
assert F10["met"] == 14 and F10["not_met"] == [], (F10["met"], F10["not_met"])
NCRIT, NAPI, NJOUR = F10["met"], F10["api_ids_named"], len(F10["journeys_of_item"])
MUTN = {}
for logname, result in F10["mutations"].items():
    m = re.match(r"(\d+) of (\d+) mutations killed", result)
    MUTN[logname] = (int(m.group(1)), int(m.group(2)))
assert sorted(MUTN) == ["AD-59d-mutate.log", "AD-59g-mut-lab-1.log", "AD-59k-mut-lab-1.log"] and [v[0] == v[1] for v in MUTN.values()] == [True, True, True], MUTN
(M1, M1T), (M2, M2T), (M3, M3T) = MUTN["AD-59d-mutate.log"], MUTN["AD-59g-mut-lab-1.log"], MUTN["AD-59k-mut-lab-1.log"]
c.fact(field10={k: F10[k] for k in ("met", "not_met", "api_ids_named")}, njour=NJOUR, mutations=MUTN)
F10VERDICT = f"đối chiếu bằng lệnh: {NCRIT} tiêu chí của trường 10, {NCRIT} đạt"

# --- facts: Git, the measured tree, the two measurements of run 128 ----------------------------------------------------------------
H = c.head()
assert H["backup"] == PREV and H["head"] != PREV, H
CODE = H["head"]
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
c.commits(PREV, {CODE: sorted(ITEMFILES)})  # exactly one commit since the records of run 128: the three documents of the item
assert git(repo, "log", "-1", "--format=%s", CODE).startswith("AD-59 closed at L3 in lab"), git(repo, "log", "-1", "--format=%s", CODE)
SINCE_MEASURE = [f for f in git(repo, "diff", "--name-only", MEASURE, "HEAD").split() if f]
SINCE_FLOOR = [f for f in git(repo, "diff", "--name-only", FLOOR_TREE, "HEAD").split() if f]
assert SINCE_MEASURE and all(f.startswith("docs/") for f in SINCE_MEASURE), SINCE_MEASURE  # the code tree equals the measured tree
assert SINCE_FLOOR and all(f.startswith("docs/") for f in SINCE_FLOOR), SINCE_FLOOR  # and the floor tree
c.fact(files_since_measure=sorted(SINCE_MEASURE), files_since_floor=sorted(SINCE_FLOOR))
F128 = json.loads((EVIDENCE / "closing-facts-128.json").read_text(encoding="utf-8"))
assert F128["run"] == MEASURE_RUN and F128["head"] == MEASURE and F128["day"] == "18/12/2026" and F128["item"] == ITEM, (F128["run"], F128["head"])
P, J, L = F128["pg"], F128["journeys"], F128["journeys"]
assert (P["collected"], P["passed"], P["failed"], P["new_failed"], P["skipped"], P["subtests"]) == (1319, 1310, 3, [], 6, 43), P["passed"]
assert P["failed_ids"] == P["known_failed"] and len(P["known_failed"]) == 3, P["failed_ids"]
assert (J["files"], J["collected"], J["passed"], J["failed"], J["skipped"], J["audit_red"]) == (37, 60, 54, 2, 4, 2), J["failed"]
assert sorted(J["failed_ids"]) == sorted(["tests/browser_product_guide.py::test_guide_in_live_studio", "tests/browser_storyboard_workforce.py::test_staff_read_checked_content_handoff"]), J["failed_ids"]
assert F128["floor"] == FLOOR and F128["floor_tree"] == FLOOR_TREE and F128["counters_after"] == [MEASURE_RUN, MEASURE_RUN - 2, 2, 45, 5, 29], F128["counters_after"]
KNOWN_TEXT = "3 phép thử đã biết của AD-44, do mã của revision lịch sử không khởi động ở cổng lược đồ 27"
c.fact(pg=P | {"new": len(P["new_failed"]), "still": len(P["known_failed"]), "failed": P["failed"]}, journeys=J, audit_red=J["audit_red"], measure_run=MEASURE_RUN, measure_day=F128["day"])
JL_RED = ["tests/browser_product_guide.py::test_guide_in_live_studio", "tests/browser_storyboard_workforce.py::test_staff_read_checked_content_handoff"]
MEAS_START = re.search(r"^LOCK_STARTED=\d{4}-\d\d-\d\dT(\d\d:\d\d)", (EVIDENCE / "labels-128.txt").read_text(encoding="utf-8"), re.M).group(1)
MEAS_END = F128["journeys"]["ended"]
JSRV = F128["journeys"]["server_files"]
assert MEAS_START == "04:56" and MEAS_END == "05:59" and JSRV == 8, (MEAS_START, MEAS_END, JSRV)
c.fact(meas_start=MEAS_START, meas_end=MEAS_END, jsrv=JSRV)

# --- facts: the lock, the model, the automation, the release of run 128, the hold of run 128 ----------------------------------------
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
assert CALLS["calls"]["used"] == 0, CALLS
APPF = c.automation(f"{PREFIX}-automation.log")
LOCKFULL = re.search(r"item=(\S+)\nstarted=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
assert LOCKFULL and LOCKFULL.group(1) == ITEM, "the lock of this run is taken with --item AD-59"
LF = c.fact(lock_day=LOCKFULL.group(2), lock_at=LOCKFULL.group(3)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
DAY = c.fact(day=f"{LOCKDAY[8:]}/{LOCKDAY[5:7]}/{LOCKDAY[:4]}")["day"]
assert DAY == datetime.now().strftime("%d/%m/%Y"), DAY
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-59n-release.log")).group(1))["prev_release"]  # the release of run 128
assert PREV_RELEASE == "06:02:01", PREV_RELEASE
GAP = c.fact(gap=(seconds(LOCKFULL.group(3)) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 600, GAP
HOLD128 = c.fact(hold_128=int(re.search(r"^HOLD_SECONDS=(\d+)$", (EVIDENCE / "labels-128.txt").read_text(encoding="utf-8"), re.M).group(1)) // 60)["hold_128"]
assert HOLD128 == 65, HOLD128  # minutes run 128 held the lock (labels-128.txt, by command)
assert not list((W / "logs").glob(f"{PREFIX}-fp-append*.out")), "this run must NOT append a fingerprint (docs/ is outside the fingerprint scope)"
HEADCHK = c.log(f"{PREFIX}-fpcheck-head.out")
COMMITTED = c.log(f"{PREFIX}-fpcheck-committed.out")
for name, text in (("head", HEADCHK), ("committed", COMMITTED)):
    assert "RESULT: APPROVED" in text and "REFUSED" not in text and "APPROVABLE" not in text, (name, text[-200:])
FPFULL = re.search(r"fingerprint                : ([0-9a-f]{64})", HEADCHK).group(1)
assert FPFULL in COMMITTED, "the head and the committed checks name the same fingerprint"
FP12 = FPFULL[:12]
KEYS = list(FPKEEP)
FPCOUNT = len(KEYS)
assert KEYS[-1] == FPFULL and len(FPFULL) == 64 and FPCOUNT == 223 and FP12 == "8102935b98cf", (FPCOUNT, FP12)
c.fact(fp=FP12, fpfull=FPFULL, fpcount=FPCOUNT, fp_no_append=True)

# --- facts: the document check of the item commit and the edits of the patch --------------------------------------------------------
WORKCHK, COMMCHK = c.log(f"{PREFIX}-doccheck-working.out"), c.log(f"{PREFIX}-doccheck-committed.out")
assert WORKCHK.split("\n")[0].startswith(f"tree {PREV} uncommitted={len(ITEMFILES)} | document check of AD-59"), WORKCHK.split("\n")[0]
assert COMMCHK.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | document check of AD-59"), COMMCHK.split("\n")[0]
DCW, DCC = (re.search(r"RESULT: names (\d+) of (\d+) names found; statement checks (\d+) ok, (\d+) failed", t) for t in (WORKCHK, COMMCHK))
assert DCW and DCC and DCW.groups() == DCC.groups() and DCC.group(1) == DCC.group(2) and DCC.group(4) == "0", (DCW and DCW.group(0), DCC and DCC.group(0))
assert WORKCHK.split("\n")[1:] == COMMCHK.split("\n")[1:], "the two document checks are identical from line 2 on"
DOC = c.fact(names_ok=int(DCC.group(1)), names_total=int(DCC.group(2)), statements_ok=int(DCC.group(3)), statements_failed=int(DCC.group(4)))
EDITS = c.fact(edits=int(re.search(r"RESULT: (\d+) edits written", (TMP / "r129-patch-write.out").read_text(encoding="utf-8")).group(1)))["edits"]
assert EDITS == 8, EDITS

# --- the read-only agents: the reader report and the usage record -------------------------------------------------------------------
READTXT = (TMP / "agent-129-read.txt").read_text(encoding="utf-8")
READL = re.search(r"LINES READ: (\d+) of (\d+) \(wrapped copy `\$W/tmp/r129-ledger-wrapped\.txt`, ledger lines L1–L(\d+), none skipped\)", READTXT)
assert READL and READL.group(1) == READL.group(2), READL and READL.groups()
assert "No owner request to stop, pause or not do something was found anywhere" in READTXT, "the reader does not state the stop-request state"
WCRX = re.search(r"chars without CR and LF: (\d+)", READTXT)
assert WCRX and WCRX.group(1) == "317660", WCRX and WCRX.groups()
PREV_RAW = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md")
assert PREV_RAW.count("\n") == 426 and len(PREV_RAW) - PREV_RAW.count("\r") - PREV_RAW.count("\n") == int(WCRX.group(1)) == 317660, (PREV_RAW.count("\n"),)
WRAPPED = (TMP / "r129-ledger-wrapped.txt")
assert WRAPPED.exists() and len(WRAPPED.read_text(encoding="utf-8").rstrip("\n").split("\n")) == int(READL.group(1)), "the wrapped copy of the reader is not in the workspace"
READMETA = json.loads((TMP / "r129m-usage-agents.json").read_text(encoding="utf-8"))["reader"]
READUSE = READMETA["per_request"]
READ_TOKENS = READUSE["tokens"] if READUSE["requests"] >= 20 else READMETA["meta_total_tokens"]
if READUSE["requests"] >= 20:
    READ_TEXT = (f"Sổ đọc trọn bởi một tác tử chỉ đọc ({int(READL.group(3))} dòng bọc; {READ_TOKENS} token, {READUSE['requests']} lần gọi mô hình, "
                 f"{READMETA['tool_uses']} lần dùng công cụ)")
else:
    READ_TEXT = f"Sổ đọc trọn bởi một tác tử chỉ đọc ({int(READL.group(3))} dòng bọc; {READ_TOKENS} token, {READMETA['tool_uses']} lần dùng công cụ)"
READ = c.fact(read_lines=int(READL.group(3)), read_chars=317660, reader_tokens=READ_TOKENS, reader_requests=READUSE["requests"], reader_tools=READMETA["tool_uses"])
PREV_LED_NL = len(PREV_RAW.replace("\r\n", "\n").rstrip("\n").split("\n"))
assert READ["read_lines"] == PREV_LED_NL, (READ["read_lines"], PREV_LED_NL)  # the reader read the ledger of 253e07b, every line
# the two probes of the preparation: their verdict lines read by command (the red logs themselves are not copied)
PROBE = {}
for name in ("r129m-probe-A.log", "r129m-probe-B.log"):
    text = (TMP / name).read_bytes().decode("utf-8", errors="replace")
    verdict = re.findall(r"^FAILED (\S+)|^(\d+ failed in [\d.]+s)|^pytest exit=(\d+)$", text, re.M)
    assert verdict and any("browser_product_guide.py::test_guide_in_live_studio" in v[0] for v in verdict), (name, verdict[-3:])
    PROBE[name] = [v for tup in verdict for v in tup if v][-3:]
c.fact(probe=PROBE)
print("probe verdicts:", {k: v[-2:] for k, v in PROBE.items()})
# the instrumented re-measurement of the product-guide journey (the classification of the red journey; numbers by command)
SEQ = {"captures": 0, "immediate_failed": 0, "after_failed": 0, "immediate_dark": 0, "elem_checks": set(), "browser": set()}
for n in (1, 2, 3):
    path = TMP / f"r129m-probe-seq-{n}.json"
    assert path.exists(), f"the instrumented probe {path.name} is missing (never write a typed number)"
    d = json.loads(path.read_text(encoding="utf-8"))
    SEQ["browser"].add(d.get("browser"))
    for cap in d["runs"]:
        SEQ["captures"] += 1
        SEQ["immediate_failed"] += len(cap["immediate"]["failed"])
        SEQ["after_failed"] += len(cap["after_1_5_s"]["failed"])
        if cap["immediate"]["failed"] and cap["theme"] == "dark":
            SEQ["immediate_dark"] += 1
        SEQ["elem_checks"].add(cap["immediate"]["checked"])
SUMTXT = (TMP / "r129m-probe-summary.txt").read_text(encoding="utf-8")
MSUM = re.search(r"IMMEDIATE failed (\d+) of (\d+) \| AFTER 1\.5 s failed (\d+) of (\d+)", SUMTXT)
assert MSUM and (int(MSUM.group(1)), int(MSUM.group(2)), int(MSUM.group(3)), int(MSUM.group(4))) == (SEQ["immediate_failed"], SEQ["captures"], SEQ["after_failed"], SEQ["captures"]), MSUM and MSUM.groups()
assert SEQ["captures"] == 18 and SEQ["immediate_failed"] == 6 and SEQ["after_failed"] == 0 and SEQ["immediate_dark"] == 6 and SEQ["elem_checks"] == {20}, SEQ
assert SEQ["browser"] == {"159.0.8154.6"}, SEQ["browser"]
PA, PN, PNA = SEQ["immediate_failed"], SEQ["captures"], SEQ["captures"] - SEQ["after_failed"]
c.fact(probe_seq={"captures": PN, "immediate_failed": PA, "after_1_5_s_failed": SEQ["after_failed"], "elements": sorted(SEQ["elem_checks"]), "browser": sorted(SEQ["browser"])})
CLASSIF = (f"lỗi thời điểm đo của phép kiểm — phép đo tương phản ngay sau khi chuyển từ sáng sang tối, trước khi giao diện chuyển xong, lỗi {PA} trên {PN} lần (mọi lần lỗi ở bước sáng sang tối), "
           f"cùng phép đo sau 1,5 s đạt {PNA} trên {PN} ({sorted(SEQ['elem_checks'])[0]} phần tử mỗi lần), không phải lỗi tương phản của trang đứng yên và không phải thay đổi của AD-59")

# --- the codes of the runs of the item, read from the facts files and verified against Git -------------------------------------------
HIST = {run: json.loads((EVIDENCE / f"closing-facts-{run}.json").read_text(encoding="utf-8")) for run in (116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127)}
assert all(doc.get("item", ITEM) == ITEM for doc in HIST.values()), [run for run, doc in HIST.items() if doc.get("item", ITEM) != ITEM]
CODES = {run: doc["head"] for run, doc in HIST.items()}
EXPECT = {116: "b9b207c", 117: "802bb3b", 118: "84c635d", 119: "39e913e", 120: "0bef152", 121: "9e40027", 122: "c054c7b", 123: "c4b02db", 124: "2fb45c4", 125: "13eddc9", 126: "2d778ea", 127: "b850d68"}
assert CODES == EXPECT, CODES
for code in set(CODES.values()):
    assert not git(repo, "cat-file", "-e", code), code
    assert subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", code, "HEAD"], capture_output=True).returncode == 0, code
OPENED = git(repo, "log", "--format=%h", "-S", f"### {ITEM} · ", "--", "docs/AMC-AUTO-DEV-LEDGER.md").splitlines()[-1]
assert git(repo, "log", "-1", "--format=%s", OPENED).startswith("AD-59 run 115 records:"), OPENED  # the sheet was opened by the records commit of run 115
c.fact(opened=OPENED)
RUNS = c.fact(runs=[115, *HIST, MEASURE_RUN, RUN])["runs"]
assert len(RUNS) == 15, RUNS
c.fact(codes=[CODES[r] for r in sorted(CODES)])

# --- the counted repair 2: the page sentence of part two in field 6, verified before the sheet moves ---------------------------------
JS = (repo / "app/static/billing-desk.js").read_bytes().decode("utf-8")
HB = (repo / "docs/BILLING-OPERATIONS.md").read_bytes().decode("utf-8").replace("\r\n", "\n")
PAGE1, PAGE2 = "Xem trước khi đổi gói", "Tín dụng"
assert PAGE1 in JS and PAGE2 in JS and PAGE1 in HB and PAGE2 in HB, (PAGE1 in JS, PAGE2 in JS)
SHOW0 = git(repo, "show", "--name-only", "--format=", "0bef152").split()
assert "app/static/billing-desk.js" in SHOW0 and git(repo, "cat-file", "-e", "0bef152") == "", SHOW0
F6PAGE = "Trang `#/billing` có mục «Xem trước khi đổi gói» và «Tín dụng» cho phần hai. "

# --- counters, schedule, items -------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [MEASURE_RUN, MEASURE_RUN - 2, 2, 45, 5, 29], values
assert values == F128["counters_after"], values
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
TALLY_DELTA = c.fact(tally_delta=len(tally_lines) - folded_before, tally_before=folded_before, tally_after=len(tally_lines))["tally_delta"]
assert TALLY_DELTA >= 0 and values[3] == folded_before, (len(tally_lines), folded_before)
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + TALLY_DELTA, values[4] + 1, values[5] + 1]
assert NEW_COUNTERS == [RUN, RUN - 2, 2, 45 + TALLY_DELTA, 6, 30], NEW_COUNTERS
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == "Sau review quản trị lần thứ 15; review gần nhất ở đầu lượt 17:46 ngày 17/12/2026", review_note
lich = c.rows[c._line("| Lịch |")]
trust_text(lich)
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5)) == ("15", "16", "131"), sched and sched.groups()
ra32 = re.search(r"lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\w+)\), lần kế ở đầu lượt (\d+) ", lich)
assert ra32 and ra32.group(4) == "131", ra32 and ra32.groups()
NEXT_R32 = c.fact(next_r32=int(ra32.group(4)))["next_r32"]
TOTALS = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển", lich)
assert TOTALS and TOTALS.group(1) == words(values[0]).capitalize() and TOTALS.group(2) == words(values[1]), TOTALS and TOTALS.groups()
ACTIVE = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) và lượt (\d+) \(lượt \3 mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt \2 nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ ([\w ]+?) liên tiếp báo hoạt động trở lại; trước đó `enabled` (\d), trạng thái `(\w+)` ở đầu lượt (\d+), sau một lượt liên tiếp báo tạm dừng", lich)
assert ACTIVE and (ACTIVE.group(1), ACTIVE.group(2), ACTIVE.group(3)) == (APPF["app"]["status"], str(values[0] - 1), str(values[0])), ACTIVE and ACTIVE.groups()
ORD_BEFORE = words_to_number(ACTIVE.group(7))
assert ORD_BEFORE == 7, ORD_BEFORE  # the row of run 128 says «lượt thứ bảy liên tiếp» for the heads 127 and 128
ORD_AFTER = c.fact(ordinal_after=ORD_BEFORE + 1)["ordinal_after"]
assert words(ORD_AFTER) == "tám", words(ORD_AFTER)
CHECKEDOLD = re.search(r"\(lần kiểm gần nhất (\d\d/\d\d/\d{4}) lúc (\d\d:\d\d)\)", lich)
assert CHECKEDOLD, lich[:200]
assert words(129) == "một trăm hai mươi chín" and words(127) == "một trăm hai mươi bảy" and words(45) == "bốn mươi lăm", (words(129), words(127))
items = [r for r in c.rows if re.match(ITEM_ROW, r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
blocked = [r.split("|")[1].strip() for r in items if r.rstrip().endswith("| BLOCKED-OWNER |")]
assert (len(items), tally["DONE"], tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"], blocked) == (62, 25, 33, 1, 3, ["AD-35", "AD-49", "AD-50"]), (len(items), tally, blocked)
TALLY_BEFORE = dict(tally)
EN, STATUS = APPF["app"]["enabled"], APPF["app"]["status"]
AD61ROW = next(r for r in c.rows if r.startswith("| AD-61 |"))
trust_text(AD61ROW)
AD61M = re.search(r"\| AD-61 \| \d+ · ([^|]+)\|", AD61ROW)
AD61 = AD61M.group(1).strip().rstrip("|").strip()
AD61C = re.sub(r"\(độ rộng theo G-9\)", "— độ rộng theo G-9", AD61)
assert "bốn module giai đoạn 3" in AD61 and "SQL thô" in AD61, AD61[:120]
V = {"RUN": RUN, "AT": AT, "DAY": DAY, "CODE": CODE, "MEASURE_RUN": MEASURE_RUN, "MEASURE": MEASURE, "FLOOR_TREE": FLOOR_TREE,
     "FLOOR0": FLOOR[0], "FLOOR1": FLOOR[1], "FLOOR2": FLOOR[2], "FLOOR3": FLOOR[3], "OPENED": OPENED, "EDITS": EDITS,
     "NAMES": DOC["names_ok"], "STATEMENTS": DOC["statements_ok"], "PGC": P["collected"], "PGP": P["passed"], "PGF": P["failed"],
     "PGS": P["skipped"], "PGSUB": P["subtests"], "PGSEC": P["seconds"], "PGWALL": P["wall"], "JF": J["files"], "JC": J["collected"],
     "JLP": J["passed"], "JLS": J["skipped"], "JLF": J["failed"], "JSRV": JSRV, "NCRIT": NCRIT, "NAPI": NAPI, "NJOUR": NJOUR,
     "LOCKDAY": LOCKDAY, "LOCK": LOCK, "EN": EN, "STATUS": STATUS, "ORDW": words(ORD_AFTER), "AD61": AD61, "AD61C": AD61C,
     "PA": PA, "PN": PN, "PNA": PNA, "PELEM": sorted(SEQ["elem_checks"])[0],
     "M1": M1, "M1T": M1T, "M2": M2, "M2T": M2T, "M3": M3, "M3T": M3T,
     "KNOWN_TEXT": KNOWN_TEXT, "READ_TEXT": READ_TEXT, "F10VERDICT": F10VERDICT,
     "C116": CODES[116], "C117": CODES[117], "C118": CODES[118], "C119": CODES[119], "C120": CODES[120], "C121": CODES[121],
     "C122": CODES[122], "C123": CODES[123], "C124": CODES[124], "C125": CODES[125], "C126": CODES[126], "C127": CODES[127]}
c.fact(**{k: v for k, v in V.items() if k not in ("KNOWN_TEXT", "READ_TEXT")})

# --- section 8: the two repairs and the fields of the AD-59 sheet grow, then the sheet moves to archive part E ------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
assert any(c.rows[i].startswith("### AD-35 · ") for i in range(0, start)), "the sheet of AD-35 must stay in section 8"
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)], sorted(BEFORE_LEN, key=int)
trust_text(*(c.rows[i] for i in range(start, end)))
# repair 2: the page sentence of part two, inserted into field 6 before «Mỗi phần: phép thử SQLite»
f6i = next(i for i in range(start, end) if c.rows[i].startswith("| 6. Scope |"))
f6 = c.rows[f6i]
ANCH6 = "Mỗi phần: phép thử SQLite và PostgreSQL lab"
assert f6.count(ANCH6) == 1 and f6.count("Trang `#/billing`") == 2, (f6.count(ANCH6), f6.count("Trang `#/billing`"))
c.rows[f6i] = f6.replace(ANCH6, F6PAGE + ANCH6)
F6PAGES = c.rows[f6i].count("Trang `#/billing`")
assert F6PAGES == 3, "field 6 must carry three page sentences after the repair"
c.fact(f6_pages=F6PAGES)
# field 10: the tail «Chưa làm: đóng L3 (lượt 129).» becomes the closing verdict
CHUALAM = "Chưa làm: đóng L3 (lượt 129)."
f10i = next(i for i in range(start, end) if c.rows[i].startswith("| 10. Acceptance criteria |"))
row10 = c.rows[f10i]
assert row10.rstrip().endswith(CHUALAM + " |"), row10[-120:]
c.rows[f10i] = row10.rstrip()[:-(len(CHUALAM) + 2)] + fill(TEXTS["t10close"], V) + " |"
for field, key in (("5. Current baseline commit", "t5"), ("11. Test requirements", "t11"), ("13. Documentation requirements", "t13"), ("14. Required evidence", "t14"), ("15. Stop, rollback, handoff", "t15")):
    c.brief(HEADING, field, fill(TEXTS[key], V))
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
assert GROWN["10"] <= 700 and GROWN["11"] <= 500 and max(GROWN.values()) <= 900, GROWN
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("5", "6", "10", "11", "13", "14", "15")), GROWN
for name in ITEMFILES + ["app/billing.py", "app/billing_invoicing.py", "app/billing_balance.py", "app/billing_payments.py", "tests/test_billing.py", "tests/browser_billing.py", "app/static/billing-desk.js"]:
    assert (repo / name).exists(), name
for name in ("r76.py", "r114.py", "r126.py", "r128.py", "r129.py", "r129_field10.py", "r72_guard.py", "r117_dupecheck.py"):
    assert (TMP / name).exists(), name
assert any(line.startswith("### AD-08 · ") for line in c.arows), "the sheet of AD-08 is not in the archive"

sheet = list(c.rows[start:end])
print("the present sheet of AD-59 (rows before the move):", len(sheet))
while sheet and sheet[-1] == "":
    sheet.pop()
assert len(sheet) in (23, 24), len(sheet)
assert len(sheet) == 23 and sheet[6] == "| Trường | Nội dung |" and sheet[22].startswith("| 15. Stop, rollback, handoff |"), (len(sheet), sheet[6], sheet[-1][:40])
assert c.rows[start - 1] == "" and c.rows[end - 1] == "" and c.rows[end].startswith("## 9. Milestone hiện tại và tiêu chí")
del c.rows[start:end]
CLOSING = fill(TEXTS["closing"], V)
RESULT = (fill(TEXTS["result_head"], V) + fill(TEXTS["result_1"], V) + fill(TEXTS["result_2"], V) + fill(TEXTS["result_3"], V) + fill(TEXTS["result_4"], V))
CHALLENGE = fill(TEXTS["challenge"], V)
f_idx = next(n for n, line in enumerate(c.arows) if line.startswith("## F. Kiểm chứng lịch tự động"))
assert c.arows[f_idx - 1] == "" and c.arows[f_idx - 2].startswith("**Thách thức dành cho người phản biện.**")
assert not any(line.startswith(f"### {ITEM} · ") for line in c.arows)
BLOCK = [sheet[0], "", CLOSING, "", sheet[2], "", sheet[4], "", *sheet[6:], "", RESULT, "", CHALLENGE]
c.arows[f_idx - 1:f_idx - 1] = BLOCK
c.fact(block=len(BLOCK))

# --- archive: the journal row of run 128 has six cells (no erratum), one journal row, one decision, one measurement -------------------
JHEAD = "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"


def cells(line):
    return len(line.strip()[1:-1].split("|"))


def bad_rows():
    out = []
    for header in (JHEAD, "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |", "| Bộ test | Kết quả |"):
        i = next(n for n, line in enumerate(c.arows) if line.startswith(header))
        for line in c.arows[i + 2:]:
            if not line.startswith("|"):
                break
            if cells(line) != cells(header):
                out.append((header[:12], line[:60]))
    return out


BAD0 = bad_rows()
J128 = next(line for line in c.arows if line.startswith("| 2026-12-18, 04:56 đến 06:01 | AD-59 |"))
assert cells(J128) == 6, cells(J128)  # six cells: NO erratum (the census below keeps the pre-existing malformed rows as committed)
c.fact(malformed_before=[(h, ln) for h, ln in BAD0])
print("the malformed archive rows before this run (kept as committed; the archive only gains lines):")
for h, ln in BAD0:
    print("  ", h, "|", ln[:70])
trust_text(J128)
DIH = next(i for i, r in enumerate(c.arows) if r.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
DBEFORE = 0
for r in c.arows[DIH + 2:]:
    if not r.startswith("|"):
        break
    if r.startswith("|---") or r.startswith("| Ngày |"):
        continue
    if "AD-59" in r.split("|")[2]:
        DBEFORE += 1
assert DBEFORE == 13, DBEFORE
DEC12M = re.search(r"\), (\d+) quyết định ở lưu trữ phần B;", c.rows[c._line("| Việc kế |")])
assert DEC12M and DEC12M.group(1) == "12", DEC12M and DEC12M.groups()  # the row carries 12; the name count is 13 (carried item)
REPAIRS = (f"đầu dòng rủi ro «Ba hành trình đỏ» ở mục 11 nay gọi đúng bốn hành trình từng đỏ ở nhánh lab vì kiểm độ tương phản và phân loại ở lượt {RUN} cho hành trình đỏ mới: "
           f"{CLASSIF} (trước đó dòng gọi ba trong khi lần đo của lượt {MEASURE_RUN} còn đỏ một của ba và đỏ mới một); "
           f"trường 6 của phiếu có thêm câu trang cho phần hai (ba câu trang đủ cho ba phần) trước khi phiếu chuyển sang lưu trữ phần E; "
           f"cụm «mục tiêu SQLite» của dòng «Hạng mục đang làm» kết thúc khi dòng ấy được thay trọn")
c.fact(repairs=REPAIRS)
READSHORT = fill(TEXTS["lp_reader"], V)
JROW = (f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Đóng `{ITEM}` ở mức L3 trong lab: lượt ghi của lần đóng, lượt đo là lượt {MEASURE_RUN}. Lượt này không chạy lại phép thử: "
        f"`git diff --name-only {MEASURE} HEAD` chỉ có tệp dưới `docs/` (đối chiếu bằng lệnh). "
        f"(1) Ba tài liệu của hạng mục ở `{CODE}`: câu «đang làm, chưa đóng» và đoạn «Sàn PostgreSQL» và câu cuối của `docs/BILLING-OPERATIONS.md`, dòng SAA-05 của `docs/IMPLEMENTATION_STATUS.md` (đoạn và bảng) và của `docs/PR9-TRACEABILITY.md` (ô mô tả; ô liên kết, ô `in_progress` và ô «mở» giữ nguyên): "
        f"{EDITS} sửa đổi, {DOC['names_ok']}/{DOC['names_total']} tên và {DOC['statements_ok']} khẳng định đối chiếu bằng lệnh, lần in trước commit và lần in sau commit giống nhau. "
        f"(2) Sổ: dòng hạng mục sang DONE; phiếu 15 trường chuyển sang lưu trữ phần E kèm «Kết quả» và «Thách thức dành cho người phản biện» (câu trang cho phần hai thêm vào trường 6 trước khi chuyển); bộ đếm hạng mục; "
        f"dòng «Hạng mục đang làm», «Việc kế», «Kế tiếp», «Lịch», «Lượt trước» và checkpoint; ba sửa đếm được (một ở mục 11, một ở trường 6 của phiếu, một ở dòng «Hạng mục đang làm»): ({REPAIRS}); "
        f"đối chiếu trường 10 bằng lệnh: {NCRIT} tiêu chí, {NCRIT} đạt (`$W/tmp/r129_field10.py`; {NAPI} phép thử API của bốn tệp thanh toán và {NJOUR} hành trình của hạng mục đều đạt ở hai nhánh đo của lượt {MEASURE_RUN}). "
        f"Mức đóng đứng trên hai số đo của lượt {MEASURE_RUN} trên cây `{MEASURE}`: bộ PostgreSQL đầy đủ {P['collected']} thu thập, {P['passed']} đạt, {P['failed']} lỗi ({KNOWN_TEXT}; 0 lỗi mới), {P['skipped']} bỏ qua, {P['subtests']} subtest đạt; "
        f"hành trình trên nhánh lab {J['files']} tệp, {J['collected']} phép thử: {J['passed']} đạt, {J['skipped']} bỏ qua, {J['failed']} lỗi (cả {J['failed']} là kiểm độ tương phản trong audit tiếp cận của module khác; một hành trình đỏ mới kể từ lượt 113, đo lại ở lượt {RUN}: {CLASSIF}). {READSHORT.strip()} "
        f"Ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt, lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại; lấy khóa lúc {LOCK} "
        f"({GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}). | {CODE} (ba tài liệu của hạng mục) và commit sổ của lượt này | hai số đo của lượt {MEASURE_RUN}: `$W/logs/AD-59n-pg-full-1.log`, `AD-59n-journeys-lab-1.log`; lượt này: `$W/evidence/AD-59/doccheck-committed-129.txt`, `guard-129.log`, `field10-129.txt`, `spotcheck-129.txt` "
        f"| Lượt 130: mở `AD-61` bằng phiếu 15 trường ở mục 8 trước khi viết mã |")
c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(JROW))
c.journal(JROW)  # asserts six cells itself
DBAFTER = DBEFORE + 1
c.fact(decisions_before=DBEFORE, decisions_after=DBAFTER)
c.decision(
    f"| {DAY} | Đóng `AD-59` ở mức L3 trong lab trên hai số đo của lượt {MEASURE_RUN} (bộ PostgreSQL đầy đủ {P['passed']} đạt, {P['failed']} lỗi đã biết của AD-44, {P['skipped']} bỏ qua, 0 lỗi mới; hành trình trên nhánh lab {J['passed']} đạt, {J['skipped']} bỏ qua, {J['failed']} lỗi ngoài hạng mục), không chạy lại ở lượt đóng "
    f"| Cây mã của lượt đóng bằng cây đã đo (chỉ ba tài liệu đổi), nên chạy lại chỉ lặp lại cùng kết quả và giữ khóa thêm khoảng {HOLD128} phút (lượt {MEASURE_RUN} giữ {HOLD128} phút); hai hành trình của module khác đỏ ở kiểm độ tương phản: `tests/browser_storyboard_workforce.py::test_staff_read_checked_content_handoff` (đỏ ở cả lượt 113 và lượt {MEASURE_RUN}) và `tests/browser_product_guide.py::test_guide_in_live_studio` (đỏ mới kể từ lượt 113; đo lại ở lượt {RUN}: {CLASSIF}); cả hai còn mở ở mục 11, chưa xếp hạng mục, chưa sửa "
    f"| Chạy lại hai bộ ở lượt đóng (thêm khoảng {HOLD128} phút giữ khóa trên cùng một cây); để `AD-59` IN_PROGRESS cho tới khi hai kiểm độ tương phản được sửa (chưa xếp hạng mục) "
    f"| Mức L3 trong lab chỉ chứng minh tích hợp trong lab: chưa nghiệm thu nghiệp vụ, chưa có đánh giá độc lập; {JSRV} tệp hành trình cần máy chủ đang chạy nên chưa đo ở lab; hai kiểm độ tương phản còn mở ở mục 11, chưa xếp hạng mục, chưa sửa; «từ chối phải có ghi chú» và các câu hỏi khác chờ chủ dự án | Vòng tự động |")
c.measure(
    f"| Bộ PostgreSQL đầy đủ (`$W/logs/AD-59n-pg-full-1.log`) và hành trình trên nhánh lab (`$W/logs/AD-59n-journeys-lab-1.log`), cây `{MEASURE}`, đo ở lượt {MEASURE_RUN} ({MEAS_START} đến {MEAS_END} ngày {F128['day']}), dùng để đóng `AD-59` ở lượt {RUN} ({AT} ngày {DAY}) | "
    f"PostgreSQL: {P['collected']} thu thập, {P['passed']} đạt, {P['failed']} lỗi ({KNOWN_TEXT}), {P['skipped']} bỏ qua, {P['subtests']} subtest đạt ({P['seconds']} s theo pytest, {P['wall']} s theo đồng hồ); "
    f"hành trình: {J['files']} tệp, {J['collected']} thu thập, {J['passed']} đạt, {J['skipped']} bỏ qua, {J['failed']} lỗi ({F128['journeys']['seconds']} s). Lượt {RUN} không chạy lại: cây mã không đổi. Tài liệu: {EDITS} sửa đổi, {DOC['names_ok']}/{DOC['names_total']} tên, {DOC['statements_ok']} khẳng định |")
assert bad_rows() == BAD0, bad_rows()  # the census is unchanged: my three rows are well-formed and no old row was touched

# --- the ledger: section 7, section 9, section 11, section 12 -------------------------------------------------------------------------
c.swap(f"| {ITEM} |", "; còn đóng L3 | IN_PROGRESS |",
       f"; lượt {RUN} ({AT} ngày {DAY}): đóng ở mức L3 trong lab trên hai số đo của lượt {MEASURE_RUN} (cây mã không đổi, không chạy lại test), ba tài liệu của hạng mục ở `{CODE}`, phiếu và thách thức phản biện ở lưu trữ phần E | DONE |")
items_after = [r for r in c.rows if re.match(ITEM_ROW, r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items_after)
DONE = tally["DONE"]
assert (len(items_after), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 26, 33, 0, 3), (len(items_after), tally)
assert blocked == ["AD-35", "AD-49", "AD-50"]
c.items(len(items_after), DONE)
c.fact(tally_after=dict(tally), tally_before=TALLY_BEFORE)
c.replace("| Hạng mục của vòng tự động |",
          f"| Hạng mục của vòng tự động | {len(items_after)} hạng mục (AD-00 đến AD-61): DONE {DONE}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} ({', '.join(blocked)}; chờ chủ dự án) |")
M3 = "**M3 chốt lúc 01:00 ngày"
trust_text(c.rows[c._line(M3)])
c.swap(M3, "việc hiện tại là AD-59 (phần ngoài tín hiệu nghiệm thu của SAA-05), rồi AD-61.",
       f"AD-59 (phần ngoài tín hiệu nghiệm thu của SAA-05 trong sandbox) đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY}; việc hiện tại là {ITEM_NEXT} (phép thử âm còn thiếu của bốn module giai đoạn 3).")
GIA = "| Giai đoạn |"
trust_text(c.rows[c._line(GIA)])
c.swap(GIA, "việc hiện tại là AD-59, rồi AD-61; phần còn lại của M2 chờ chủ dự án",
       f"AD-59 (phần ngoài tín hiệu nghiệm thu của SAA-05 trong sandbox: giá giả định và hóa đơn, xem trước tính tiền theo tỷ lệ, dùng thử và tín dụng, cổng thanh toán giả định với hoàn tiền và nhắc nợ) đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY}; việc hiện tại là {ITEM_NEXT}; phần còn lại của M2 chờ chủ dự án")
# section 11: the counted repair of the contrast row; the SAA-05 risk row; the billing row is already true
CON = "| Ba hành trình đỏ"
CONI = c._line(CON)
crow = c.rows[CONI]
trust_text(crow)
OLDCELL = crow.split(" | ", 1)[0]
FOUR = ("| Bốn hành trình từng đỏ ở nhánh lab vì kiểm độ tương phản trong audit tiếp cận: `browser_storyboard_workforce.py::test_staff_read_checked_content_handoff`; "
        "`browser_strategy_handoff.py::test_content_handoff_in_staff_studio`; `browser_workspace_focus.py::test_campaign_focus_and_navigation`; "
        "`browser_product_guide.py::test_guide_in_live_studio`")
OLDNAMES = re.findall(r"`([\w/.]+\.py::\w+)`", OLDCELL)
FOURNAMES = re.findall(r"`([\w/.]+\.py::\w+)`", FOUR)
LASTCELL_OLD = crow.rstrip()[:-2].split(" | ")[-1]
LASTNAMES = re.findall(r"`([\w/.]+\.py::\w+)`", LASTCELL_OLD)
assert len(OLDNAMES) == 3 and len(FOURNAMES) == 4, (OLDNAMES, FOURNAMES)
assert FOURNAMES[:3] == OLDNAMES, (FOURNAMES[:3], OLDNAMES)  # the first three of FOUR are the committed label's three, in order
assert len(LASTNAMES) >= 1 and FOURNAMES[3] in LASTNAMES, (FOURNAMES[3], LASTNAMES)  # the fourth is the one the last cell names («đỏ mới lần này»)
c.rows[CONI] = crow.replace(OLDCELL + " | ", FOUR + " | ", 1)
assert c.rows[CONI].startswith("| Bốn hành trình từng đỏ") and len(c.rows[CONI].strip()[1:-1].split("|")) == len(crow.strip()[1:-1].split("|"))
PROBESENT = (f"; phân loại ở lượt {RUN} cho `browser_product_guide.py::test_guide_in_live_studio`: lỗi thời điểm đo của phép kiểm — chạy lại đúng các bước của hành trình có ghi số ở phần chuẩn bị của lượt {RUN}: "
             f"phép đo tương phản ngay sau khi chuyển từ sáng sang tối, trước khi giao diện chuyển xong, lỗi {PA} trên {PN} lần (mọi lần lỗi ở bước sáng sang tối), cùng phép đo sau 1,5 s đạt {PNA} trên {PN} ({sorted(SEQ['elem_checks'])[0]} phần tử mỗi lần); "
             f"thí nghiệm loại trừ: hành trình vẫn đỏ khi ba tệp tĩnh `app/static/billing-desk.css`, `app/static/billing-desk.js` và `app/static/index.html` trở về bản của `ec7f755`, nên các thay đổi tĩnh của AD-59 không phải là nguyên nhân; "
             f"ba hành trình còn lại cùng dấu hiệu nhưng chưa đo lại; chưa sửa |")
CONKEEP = "; chưa phân loại được lỗi giao diện hay thời điểm đo |"
assert c.rows[CONI].count(CONKEEP) == 1
c.rows[CONI] = c.rows[CONI].replace(CONKEEP, PROBESENT)
assert "chưa phân loại được lỗi giao diện hay thời điểm đo" not in c.rows[CONI]
SAA = "| Thanh toán và thuê bao (SAA-05"
SAA_ROW_PREFIX = "| Thanh toán và thuê bao (SAA-05) · sandbox"
SAAROW_PREFIXES = [r[:40] for r in c.rows if "(còn mở)" in r and "AD-59" in r]
assert len(SAAROW_PREFIXES) == 1, SAAROW_PREFIXES
R_COMO = SAAROW_PREFIXES[0]
saai = c._line(R_COMO)
saarow = c.rows[saai]
OLDMO = "phần ngoài tín hiệu nghiệm thu của module là hạng mục AD-59 (còn mở)"
assert saarow.count(OLDMO) == 1, saarow[:120]
c.rows[saai] = saarow.replace(OLDMO, f"phần ngoài tín hiệu nghiệm thu của module là hạng mục AD-59 (đã đóng ở mức L3 trong lab ở lượt {RUN}, {AT} ngày {DAY})")
BILL = "| Hành trình `tests/browser_billing.py` bước 4:"
assert c.rows[c._line(BILL)].endswith("lượt 128 trên nhánh lab (một tiến trình tuần tự, sau bộ PostgreSQL): phép thử của tệp này đạt |"), c.rows[c._line(BILL)][-140:]
print("the billing-journeys row already says all five green in run 128: no swap")
DURROW = "| Bộ test đầy đủ trên PostgreSQL mất khoảng"
assert c.rows[c._line(DURROW)] in c.old, "the duration row stays as run 128 wrote it"
c.counters(*NEW_COUNTERS, review_note)
trust_text(lich)
NEW_ACTIVE = (f"trạng thái `{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), "
              f"lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại; trước đó `enabled` {ACTIVE.group(8)}, trạng thái `{ACTIVE.group(9)}` ở đầu lượt {ACTIVE.group(10)}, sau một lượt liên tiếp báo tạm dừng")
for old, new in (
        (CHECKEDOLD.group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (ACTIVE.group(0), NEW_ACTIVE),
        (TOTALS.group(0), TOTALS.group(0).replace(TOTALS.group(1), words(RUN).capitalize(), 1).replace(TOTALS.group(2), words(values[1] + 1), 1))):
    assert lich.count(old) == 1, old[:70]
    c.swap("| Lịch |", old, new)
if TALLY_DELTA:
    assert lich.count(f"{words(values[3])} lượt không có khóa") == 1, words(values[3])
    c.swap("| Lịch |", f"{words(values[3])} lượt không có khóa", f"{words(values[3] + TALLY_DELTA)} lượt không có khóa")
NEW_LICH = c.rows[c._line("| Lịch |")]
assert f"ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}" in NEW_LICH and f"trong đó {words(values[1] + 1)} lượt có tiến triển" in NEW_LICH, NEW_LICH[-700:]
assert f"{words(RUN).capitalize()} lượt định kỳ" in NEW_LICH and f"lượt thứ {words(ORD_AFTER)} liên tiếp" in NEW_LICH, NEW_LICH[:400]
# section 12: «Kiểm thử» moves the pointer of the AD-59 sheet from mục 8 to the archive (only the exact clause changes)
KT = "| Kiểm thử |"
ktrow = c.rows[c._line(KT)]
KTKEY = "trường 11 của phiếu AD-59 ở mục 8 và của phiếu "
assert ktrow.count(KTKEY) == 1, ktrow.count(KTKEY)
kidx = ktrow.index(KTKEY)
LST = ktrow[kidx + len(KTKEY):ktrow.index(", nay ở lưu trữ phần E", kidx)]
KT_OLD = KTKEY + LST + ", nay ở lưu trữ phần E"
KT_NEWLIST = LST.replace(" và AD-60", ", AD-59 và AD-60")
assert KT_NEWLIST != LST and KT_NEWLIST.count("AD-59") == 1
KT_NEW = "trường 11 của phiếu " + KT_NEWLIST + ", nay ở lưu trữ phần E"
print("the present «Kiểm thử» clause about the sheet of AD-59, printed before the swap:")
print(KT_OLD)
for code in re.findall(r"AD-\d+", LST):
    assert any(l.startswith(f"### {code} · ") for l in c.arows), f"{code} has no block in archive part E"
sheets8 = [l[:12] for l in c.rows if l.startswith("### AD-") or (l.startswith("### XD-"))]
assert sheets8 == ["### AD-35 · "], sheets8  # after the move the only sheet left in section 8 is the blocked AD-35
c.swap(KT, KT_OLD, KT_NEW)
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
assert tailtxt.endswith(" |")
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
c.tail(KE, LASTSEG, LASTSEG + fill(TEXTS["ketiep_tail"], V))

# --- «Lượt trước»: the whole row replaced; the carried block carried with the two ended items removed and the decision item rewritten --
NEW_VK, NEW_HD = c.rows[c._line("| Việc kế |")], c.rows[c._line("| Hạng mục đang làm |")]
OLDLP = c.rows[c._line("| Lượt trước |")]
trust_text(OLDLP)
PGTEXT = "bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn"
PGRUNM = re.search(r"chưa nói đến lần chạy lại ở lượt (\d+) khi đóng AD-60", OLDLP)
assert PGRUNM, "the carried report about the full PostgreSQL suite is not where it was"
DUP = c.fact(dup_ad070809=[NEW_VK.count("đóng ở mức L3 trong lab ở lượt " + t) for t in ("09:45 ngày 13/12/2026", "11:07 ngày 13/12/2026", "14:04 ngày 13/12/2026")],
             dup_ad575860=[NEW_VK.count("đóng ở mức L3 trong lab ở lượt " + t) for t in ("10:37 ngày 14/12/2026", "04:25", "114")],
             dup_stage=NEW_VK.count("15:21 ngày 13/12/2026"), dup_sqlite=NEW_HD.count("mục tiêu SQLite"),
             pg_sentence=sum(r.count(PGTEXT) for r in c.rows if not r.startswith("| Lượt trước |")), pg_rerun_run=PGRUNM.group(1),
             f6_pages=F6PAGES)
assert all(n == 2 for n in DUP["dup_ad070809"] + DUP["dup_ad575860"]) and DUP["dup_stage"] == 2, DUP
assert DUP["dup_sqlite"] == 1 and DUP["pg_sentence"] == 1, DUP
WSTREAK = c.fact(wording_streak=NEW_LICH.count("sau một lượt liên tiếp báo tạm dừng"))["wording_streak"]
assert WSTREAK == 1, WSTREAK
BI = next(i for i, r in enumerate(c.rows) if r.startswith("| Hạng mục | Blocker | Quyết định cần có | Ai quyết | Điều kiện mở lại |"))


def bcells(row):
    return len(re.sub(r"`[^`]*`", "", row).strip().strip("|").split("|"))


BCOLS = bcells(c.rows[BI])
BBODY = []
for r in c.rows[BI + 2:]:
    if not r.startswith("|"):
        break
    BBODY.append(bcells(r))
BADB = c.fact(blocker_bad=BBODY.count(BCOLS - 1), blocker_cells=BCOLS - 1, blocker_cols=BCOLS)
assert BADB["blocker_bad"] == 10, BADB  # the carried count of the blocker rows is still true
i0 = OLDLP.index("Chỉ báo, chưa sửa (")
ENDM = "— số ở dòng giữ nguyên, cách đếm theo tên chưa chặt (câu chữ, số đếm). "
i1 = OLDLP.index(ENDM, i0) + len(ENDM)
CARRIED = OLDLP[i0:i1]
DECITEM = re.search(r"số «(\d+) quyết định ở lưu trữ phần B» ở «Việc kế»: đếm bằng lệnh các dòng có tên AD-59 ở bảng quyết định của phần B cho ra (\d+) dòng \((\d+) dòng trước hai dòng của lượt 125\)", CARRIED)
assert DECITEM and DECITEM.group(1) == DEC12M.group(1) and DECITEM.group(2) == str(DBEFORE) and DECITEM.group(3) == str(DBEFORE - 2), (DECITEM and DECITEM.groups(), DBEFORE)
NNOW = c.fact(dec_named_now=DBAFTER)["dec_named_now"]
NBEFORE = c.fact(dec_named_prev=DBEFORE)["dec_named_prev"]
NEWITEM = (f"số «{DECITEM.group(1)} quyết định ở lưu trữ phần B» ở «Việc kế»: đếm bằng lệnh các dòng có tên AD-59 ở bảng quyết định của phần B "
           f"cho ra {NNOW} dòng ({NBEFORE} dòng trước một dòng của lượt {RUN})")
CARRIED_NEW = CARRIED.replace(DECITEM.group(0), NEWITEM)
END6 = "; trường 6 của phiếu AD-59 có câu trang cho phần một và phần ba (2 chỗ) nhưng chưa có cho phần hai"
END7 = "; cụm «mục tiêu SQLite» ở dòng «Hạng mục đang làm» (1 chỗ, câu chữ)"
for gone in (END6, END7):
    assert CARRIED_NEW.count(gone) == 1, gone[:60]
    CARRIED_NEW = CARRIED_NEW.replace(gone, "")
assert CARRIED_NEW != CARRIED and "cho ra 14 dòng (13 dòng trước một dòng của lượt 129)" in CARRIED_NEW and "mục tiêu SQLite" not in CARRIED_NEW
GAPLICH = int(re.search(r"(\d+) phút từ lúc lượt 121 nhả khóa", NEW_LICH).group(1))
GAPROWS = [r for r in c.arows if "1756 phút" in r]
GAPVALS = {re.search(r"và (\d+) phút", r).group(1) for r in GAPROWS}
assert len(GAPROWS) == 2 and GAPVALS == {"1756"} and GAPLICH == 1755, (len(GAPROWS), GAPVALS, GAPLICH)
CCOLD = re.search(r"thông điệp commit `([0-9a-f]{7})` nói «archive \+(\d+)» mà `git show --numstat` cho (\d+) dòng thêm ở lưu trữ", OLDLP)
assert CCOLD, "the commit-message item is not in the row of run 128"
CCSAY, CCNUM = int(CCOLD.group(2)), int(CCOLD.group(3))
assert git(repo, "log", "-1", "--format=%s", CCOLD.group(1)).startswith("AD-59 run 123 records:"), CCOLD.group(1)
CCARC = int(re.search(r"^(\d+)\t\d+\tdocs/AMC-AUTO-DEV-ARCHIVE\.md$", git(repo, "show", "--numstat", "--format=", CCOLD.group(1)), re.M).group(1))
assert CCARC == CCNUM == 18 and CCSAY == 17, (CCARC, CCNUM)
c.fact(ccold=CCOLD.group(1), cc_say=CCSAY, cc_archive_numstat=CCNUM, gap_lich=GAPLICH, gap_archive=sorted(GAPVALS)[0])
assert f"khoảng giữa lượt 121 và lượt 122 là {GAPLICH} phút ở «Lịch» nhưng {sorted(GAPVALS)[0]} phút" in OLDLP
L113 = [len(re.findall(r"13:58 đến 15:02", "\n".join(c.rows))), len(re.findall(r"13:58 đến 15:10", "\n".join(c.arows))), len(re.findall(r"2026-12-15, 13:58 đến 15:15", "\n".join(c.arows)))]
assert L113[0] >= 1 and L113[1] == 2 and L113[2] == 1, L113
c.fact(labels_113_ledger=L113[0], labels_113_partd=L113[1], labels_113_journal=L113[2])
HISTORY = OLDLP[OLDLP.index("Sửa trong lượt 126 nhờ bản đọc trọn sổ (lịch sử):"):OLDLP.index("Bản đọc vẫn báo, chưa sửa: ")]
STILLRX = re.search(r"Bản đọc vẫn báo, chưa sửa: .*?chưa dòng nào nói rõ\. ", OLDLP)
assert STILLRX, "the carried reader report of run 128 is not where it was"
LP_VALUES = dict(V, REPAIRS=REPAIRS)
c.replace("| Lượt trước |", "| Lượt trước | " + fill(TEXTS["lp_head"], LP_VALUES) + READSHORT + CARRIED_NEW + HISTORY + fill(TEXTS["lp_fix129"], V) + STILLRX.group(0).strip() + " " + fill(TEXTS["lp_tail"], V))
NEWLP = c.rows[c._line("| Lượt trước |")]
assert "Chỉ báo, chưa sửa" in NEWLP and "đều đứng trong «Việc kế» hai lần" in NEWLP and "chưa nói đến lần chạy lại ở lượt" in NEWLP
assert "Sửa trong lượt 126 nhờ bản đọc trọn sổ (lịch sử)" in NEWLP and "Sửa trong lượt 129 nhờ bản đọc trọn sổ" in NEWLP
assert "cho ra 14 dòng (13 dòng trước một dòng của lượt 129)" in NEWLP and "phép đo PostgreSQL đầy đủ của lượt 113 mang ba nhãn giờ kết thúc" in NEWLP
assert NEWLP.count("mục tiêu SQLite") == 2 and "trường 6 của phiếu AD-59 có câu trang cho phần một và phần ba (2 chỗ) nhưng chưa có cho phần hai" not in NEWLP
assert NEWLP.rstrip().endswith("liên tiếp báo hoạt động trở lại). |")

# --- «Hạng mục đang làm», «Việc kế», the checkpoint -----------------------------------------------------------------------------------
HD = "| Hạng mục đang làm |"
assert NEW_HD.count("mục tiêu SQLite") == 1
c.replace(HD, fill(TEXTS["hd_new"], V))
assert c.rows[c._line(HD)].count("mục tiêu SQLite") == 0, "the «mục tiêu SQLite» phrase must be gone from the ledger after the replacement"
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
trust_text(vk)
VK_SPAN = ", 12 quyết định ở lưu trữ phần B; `AD-60` đóng ở mức L3 trong lab ở lượt 114"
assert vk.count(VK_SPAN) == 1, vk.count(VK_SPAN)
print("the span between the AD-59 clause and the AD-60 clause of «Việc kế», printed before the swap:")
print(VK_SPAN)
c.swap(VK, VK_SPAN, ", 12 quyết định ở lưu trữ phần B" + fill(TEXTS["vk_close"], V) + "; `AD-60` đóng ở mức L3 trong lab ở lượt 114")
vk = c.rows[c._line(VK)]
VK_CLAUSE = "`AD-59` (phần ngoài tín hiệu nghiệm thu của SAA-05) đã mở bằng phiếu ở mục 8 ở lượt 23:15 ngày 15/12/2026 (bổ sung"
assert vk.count(VK_CLAUSE) == 1, "the history clause of AD-59 moved"
assert vk.index(fill(TEXTS["vk_close"], V)) > vk.index(VK_CLAUSE) and vk.index("`AD-60` đóng ở mức L3 trong lab ở lượt 114") > vk.index(fill(TEXTS["vk_close"], V))
VK_PLAN_OLD = vk[vk.index("Việc kế: lượt 129 là lượt ghi đóng hạng mục AD-59"):]
vk_plan_old = VK_PLAN_OLD[:VK_PLAN_OLD.index("đề xuất G-10 chờ chủ dự án")]
print("the present plan sentence of «Việc kế», printed before the swap:")
print(vk_plan_old[:400])
assert vk.count(vk_plan_old) == 1, "the plan head of «Việc kế» moved"
# The old span also holds the closing clause of AD-60, which stays in the row (the carried count of that clause is two): it is taken
# from the old text, never typed, and put back after the new plan sentence; the sentence must not glue onto what follows it.
# (Run 129, the main session's reading of the first rehearsal preview: «…mở ở đầu lượt 131đề xuất G-10…» and the clause of AD-60
# was gone — the carried «(2, 2, 2 chỗ)» would have been stale; both seen by command on the rehearsal clone.)
AD60_HEAD = "`AD-60` đóng ở mức L3 trong lab ở lượt 114"
assert vk_plan_old.count(AD60_HEAD) == 1, vk_plan_old.count(AD60_HEAD)
AD60_KEEP = vk_plan_old[vk_plan_old.index(AD60_HEAD):]
assert AD60_KEEP.endswith("); ") and "đề xuất" not in AD60_KEEP, AD60_KEEP[-90:]
VK_PLAN_NEW = fill(TEXTS["vk_plan_new"], V) + "; " + AD60_KEEP
c.swap(VK, vk_plan_old, VK_PLAN_NEW)
VKNEW = c.rows[c._line(VK)]
assert VKNEW.count(VK_PLAN_NEW) == 1, "the new plan sentence must stand once"
VK_AFTER = VKNEW[VKNEW.index(VK_PLAN_NEW) + len(VK_PLAN_NEW):]
assert VK_AFTER.startswith("đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. |"), VK_AFTER[:90]
assert [VKNEW.count("đóng ở mức L3 trong lab ở lượt " + t) for t in ("10:37 ngày 14/12/2026", "04:25", "114")] == [2, 2, 2], "the carried counts of the closing sentences must hold AFTER the swap"
assert VKNEW.count(PGTEXT) == 1, "the carried sentence about the full PostgreSQL suite must stand once"
c.fact(vk_closing_counts=[VKNEW.count("đóng ở mức L3 trong lab ở lượt " + t) for t in ("10:37 ngày 14/12/2026", "04:25", "114")])
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
PRIO = re.search(r"Việc ưu tiên: lượt 129 là lượt ghi đóng hạng mục AD-59 .*?\(các câu hỏi giữ nguyên ở dòng «Chờ chủ dự án»\)\.", cp)
RUN128ROW = re.search(r"Lượt 128 đo hai nhánh của lần đóng `AD-59` trên cây `b17a914` [^.]*\.", cp)
CPLICH = re.search(r"`(\w+)` ở đầu lượt (\d+) và lượt (\d+) \(lượt thứ ([\w ]+?) liên tiếp\), trước đó `paused` ở đầu lượt 121 theo báo cáo", cp)
AUTOCHECK = "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 129,"
SAU59 = "Sau `AD-59`: `AD-61` (đề xuất G-10 chờ chủ dự án) trừ khi chủ dự án đổi."
MODELS_OLD = "`$W/tmp/r114.py` cho lượt ghi của lần đóng trên số đo đã có (chỉ tài liệu và sổ, không chạy lại test khi cây mã không đổi),"
BD_OLD = re.search(r"Bắt đầu bằng: phiếu `AD-59` ở mục 8 .*?Việc dang: không có mã dở; cây sạch sau commit ghi sổ\. ", cp)
assert PRIO and RUN128ROW and CPLICH and cp.count(AUTOCHECK) == 1 and cp.count(SAU59) == 1 and cp.count(MODELS_OLD) == 1 and BD_OLD, \
    (bool(PRIO), bool(RUN128ROW), bool(CPLICH), cp.count(AUTOCHECK), cp.count(SAU59), cp.count(MODELS_OLD), bool(BD_OLD))
assert (CPLICH.group(2), CPLICH.group(3)) == (str(values[0] - 1), str(values[0])) and CPLICH.group(4) == words(ORD_BEFORE)
print("the present «Việc ưu tiên:» span of the checkpoint, printed before the replacement:")
print(PRIO.group(0)[:200] + " …")
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** "),
        (PRIO.group(0), fill(TEXTS["cp_prio_new"], V)),
        (RUN128ROW.group(0), fill(TEXTS["cp_run129"], V) + RUN128ROW.group(0)),
        (CPLICH.group(0), CPLICH.group(0).replace(f"ở đầu lượt {CPLICH.group(2)} và lượt {CPLICH.group(3)} (lượt thứ {CPLICH.group(4)}",
                                                  f"ở đầu lượt {values[0]} và lượt {RUN} (lượt thứ {words(ORD_AFTER)}", 1)),
        (AUTOCHECK, f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT},"),
        (SAU59, fill(TEXTS["cp_after_sau_ad59"], V)),
        (MODELS_OLD, fill(TEXTS["cp_models_new"], V)),
        (BD_OLD.group(0), fill(TEXTS["cp_batdau_new"], V))):
    assert cp.count(old) == 1, old[:70]
    c.swap(CP, old, new)
CPNEW = c.rows[c._line(CP)]
assert CPNEW.count("r129.py") == 2, "r129.py stands twice in the whole checkpoint row (models list and Bắt đầu bằng)"
assert fill(TEXTS["cp_run129"], V) in CPNEW and CPNEW.index(fill(TEXTS["cp_run129"], V)) < CPNEW.index(RUN128ROW.group(0)), "the run-129 sentence stands before the run-128 sentence"
assert f"automation_check.py` ở đầu lượt {NEXT}" in CPNEW and "lượt 129 là lượt ghi đóng" not in CPNEW and "`AD-59` đang làm" not in CPNEW
assert f"Lần review 8 kế (lần thứ 16) ở đầu lượt {NEXT_R32}" in CPNEW and f"lần rà 32 kế (lần thứ tư) ở đầu lượt {NEXT_R32}" in CPNEW
assert sum(r.count("lượt thứ bảy liên tiếp") for r in c.rows) == 0, "an old ordinal of the seventh consecutive active run remains"
ORD3 = [r.startswith("| Lượt trước |") or r.startswith("| Lịch |") or r.startswith("**Checkpoint cho lượt kế") for r in c.rows if r.count("lượt thứ tám liên tiếp")]
assert sum(r.count("lượt thứ tám liên tiếp") for r in c.rows) == 3 and all(ORD3), sum(r.count("lượt thứ tám liên tiếp") for r in c.rows)
# the ledger-wide stale assertions
allled = "\n".join(c.rows)
for gone in ("`AD-59` đang làm", "việc hiện tại là AD-59", "còn đóng L3", "Chưa làm: đóng L3", "lượt 129 là lượt ghi đóng"):
    assert gone not in allled, gone
assert "IN_PROGRESS 1" not in c.rows[c._line("| Hạng mục của vòng tự động |")]

FACTS = {"run": RUN, "label": PREFIX, "item": ITEM, "kind": "writing run of the closing of AD-59 (documents and records only; no code, no test run, no model call; the closing stands on the two measurements of run 128 on tree b17a914)",
         "code": CODE, "head": CODE, "prev": PREV, "lock": LOCKFULL.group(0), "lock_day": LOCKDAY, "at": AT, "day": DAY, "gap": GAP, "prev_release": PREV_RELEASE, "hold_128": HOLD128,
         "calls": CALLS["calls"], "app": APPF["app"], "counters_before": values, "counters_after": NEW_COUNTERS, "tally_delta": TALLY_DELTA,
         "items": {"total": len(items_after), "done": DONE, "tally": dict(tally)}, "measure": {"run": MEASURE_RUN, "tree": MEASURE, "pg": P, "journeys": J, "files_since": sorted(SINCE_MEASURE)},
         "floor": FLOOR, "floor_tree": FLOOR_TREE, "field10": F10, "docs": {"edits": EDITS, "names_ok": DOC["names_ok"], "names_total": DOC["names_total"], "statements_ok": DOC["statements_ok"], "statements_failed": DOC["statements_failed"]},
         "opened": OPENED, "runs": RUNS, "codes": {str(k): v for k, v in sorted(CODES.items())}, "grown": GROWN, "repairs": REPAIRS,
         "fingerprint": {"fp": FP12, "full": FPFULL, "count": FPCOUNT, "no_append": True},
         "decisions": {"before": DBEFORE, "after": DBAFTER}, "reader": {"lines": READ["read_lines"], "chars": 317660, "tokens": READ["reader_tokens"], "requests": READ["reader_requests"], "tools": READ["reader_tools"]},
         "probe": PROBE, "probe_seq": {"captures": PN, "immediate_failed": PA, "after_1_5_s_failed": SEQ["after_failed"], "elements": sorted(SEQ["elem_checks"]), "browser": sorted(SEQ["browser"])},
         "next_run": NEXT, "next_item": ITEM_NEXT, "next_r32": NEXT_R32, "lesson": "không bài học", "archive_block": len(BLOCK)}
print("GUARD", RUN, NEW_COUNTERS[1], NEW_COUNTERS[2], NEW_COUNTERS[3], NEW_COUNTERS[4], NEW_COUNTERS[5], len(items_after), DONE)
print(FACTS)
if not DRY:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / f"closing-facts-{RUN}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8", newline="\n")
    if TALLY_DELTA:
        (W / "logs" / "run-tally.folded").write_text(str(len(tally_lines)) + "\n", encoding="utf-8")
    print("closing-facts written")
print(c.write())
