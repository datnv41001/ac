"""Run 90: management review 11 at the head of the run (written from the numbers of r90_review_facts.py for runs 82..89, the
counter «từ review 8» reset), then the #/support-ops screen of AD-57 with its Chromium journey, committed on its own at e13a8cf.
The script writes the review into archive part A above review 10, the journal row, two measurement rows and one lesson; records
the progress of the item in its sheet (review-10 caps <=700 field 10, <=500 field 11, measured against HEAD).
Usage: r90.py <repo> <W> [--dry] [--provisional]"""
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

PREFIX, PREV, CODE, FIX, ITEM = "AD-57d", "a9edac8", "e13a8cf", "9f537d1", "AD-57"
EVIDENCE = W / "evidence" / "AD-57"
c = Closing(repo, W, DRY, "r90")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
FILES = ["app/static/app.js", "app/static/design-system.css", "app/static/index.html", "app/static/screens.js",
         "app/static/support-ops.css", "app/static/support-ops.js", "tests/browser_support_ops.py"]
DOC, STAT_DOCS = "docs/SUPPORT-OPERATIONS.md", ["docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"]
c.fact(names=["AD-57", "AD-58", "AD-60", "AD-59", "AD-61", "AD-06", "AD-35", "AD-49", "SAA-09", "G-10"],
       tools=["r90.py", "r90_anchors.py", "r90_review_facts.py", "r90_probe_window.py", "r90_view.py", "PR16-ONBOARDING.md", "test_webhooks.py"], steps=[1, 2, 3], status=[200, 201, 401, 403, 404, 409])


def git_text(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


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


def fields_at(commit, item):
    """The length of every field of one sheet of the ledger at one commit."""
    lines = git_text("show", f"{commit}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").splitlines()
    h = next(i for i, row in enumerate(lines) if row.startswith(f"### {item} · "))
    e = next(i for i in range(h + 1, len(lines)) if lines[i].startswith(("### ", "## ")))
    return {re.match(r"^\| (\d+)\. ", lines[i]).group(1): len(lines[i]) for i in range(h, e) if re.match(r"^\| \d+\. ", lines[i])}


# --- facts: Git, the lock, the model, the automation, the journey, the checks of the run ----------------------------------------------------------------
H = c.head()
assert H["head"] == FIX and H["backup"] == PREV, H
c.commits(PREV, {CODE: sorted(FILES), FIX: ["tests/test_webhooks.py"]})
NUMSTAT = {row.split("\t")[2]: (int(row.split("\t")[0]), int(row.split("\t")[1])) for row in git_text("show", "--numstat", "--format=", CODE).strip().split("\n")}
ADDED = c.fact(insertions=sum(a for a, _ in NUMSTAT.values()), deletions=sum(d for _, d in NUMSTAT.values()), files=len(NUMSTAT),
               static_files=len([f for f in NUMSTAT if f.startswith("app/static/")]))["insertions"]
assert len(NUMSTAT) == 7 and not [f for f in NUMSTAT if f.startswith("migrations/")], NUMSTAT
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-before.txt" if PROVISIONAL else f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-57c-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 30, GAP
# The journey ran 13 times before the commit; each failing log is named by its failing line so the classification is read, not remembered.
J = {n: verdict(f"{PREFIX}-journey-{n}.log") for n in range(1, 14)}
PAGE, TEST, GREEN = [1, 2, 7, 8, 10], [3, 4, 5, 6, 9, 11], [12, 13]
MARK = {1: ("element(s) not found", ":239:"), 2: ("to_have_count(1)", ":216:"), 3: (":242:", "Actual value:"), 4: ("strict mode violation", "#3"),
        5: (":259:", "TimeoutError"), 6: ("to_have_count(1)", "Actual value: 2"), 7: ("to_have_count(0)", "Actual value: 1"),
        8: (":174:", "Xu"), 9: ("'str' object has no attribute 'focus'", ":316:"), 10: ("Locator expected to be visible", ":338:"), 11: (":292:", "contain text")}
for n in range(1, 14):
    text = c.log(f"{PREFIX}-journey-{n}.log")
    if n in PAGE or n in TEST:
        assert J[n][0] == "1" and J[n][1] == "1" and all(mark in text for mark in MARK[n]), (n, J[n])
    else:
        assert (J[n][0], J[n][1]) == (None, "2"), (n, J[n])
assert "element(s) not found" not in c.log(f"{PREFIX}-journey-3.log")
assert sorted(PAGE + TEST + GREEN) == list(range(1, 14))
RUNS = c.fact(journey_runs=13, journey_failed=len(PAGE) + len(TEST), page_failures=len(PAGE), test_failures=len(TEST), journey_green=len(GREEN))
FINAL = c.fact(journey_seconds=J[13][4], journey_seconds_comma=J[13][4].replace(".", ","))["journey_seconds_comma"]
SHOTS_DIR = EVIDENCE / "browser-support-ops"
OBS = json.loads((SHOTS_DIR / "browser-support-ops-observations.json").read_text(encoding="utf-8"))
steps = OBS["steps"]
WIDTHS = [pair[0] for pair in OBS["viewports"]]
assert WIDTHS == [1440, 820, 390] and OBS["themes"] == ["light", "dark"]
SH = c.fact(shots=len(list(SHOTS_DIR.glob("*.png"))), readings=len(OBS["readings"]), stages=len({r["stage"] for r in OBS["readings"]}),
            widths=len(WIDTHS), themes=len(OBS["themes"]), screen=WIDTHS,
            ratio=min(r["minimum_ratio"] for r in OBS["readings"]), ms_min=min(steps.values()), ms_max=max(steps.values()))
assert SH["readings"] == SH["stages"] * SH["widths"] * SH["themes"] == SH["shots"] and not any(r["contrast_failures"] or r["unresolved"] for r in OBS["readings"])
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log") and "syntax OK app/static/support-ops.js" in c.log(f"{PREFIX}-node-check.log")
assert "RESULT: APPROVED" in c.log(f"{PREFIX}-rt-check.log") and "already recorded           : True" in c.log(f"{PREFIX}-rt-check.log")
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FP12 = c.fact(fingerprints=[KEYS[-1][:12]], fingerprint_count=len(KEYS))["fingerprints"][0]
assert len(KEYS) == 206 and FP12 == "9e5565ce9e6b", (len(KEYS), FP12)
# --- the floor row is read before the default suite is compared with it -------------------------------------------------------------------
san = c.rows[c._line("| Sàn test |")]
trust_text(san)
HEAD = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \((.*)$", san)
G4 = HEAD.group(4)
OLDNUM = re.search(r"\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail(?:, (\d+) subtest đạt)? \(([\d,]+) s\)", G4)
assert HEAD and HEAD.group(3) == "5058d5b" and OLDNUM, san[:260]
OLD = c.fact(old=[int(OLDNUM.group(n)) for n in (1, 2, 3, 4)])["old"]
# The first run of the default suite (on the item commit) was red in a file this run did not touch; the boundary was reproduced
# by a probe with the receiver's clock pinned, the test was fixed at FIX and the whole suite ran again on that tree.
FIRST = verdict(f"{PREFIX}-default.log")
FIRSTLOG = c.log(f"{PREFIX}-default.log")
RED_TEST = "test_a_signed_webhook_is_recorded_once_and_a_replay_or_a_failure_duplicates_nothing[sqlite]"
PROBE = "{0.0: 401, 0.25: 401, 0.75: 401, 0.999: 401, 1.0: 201, 1.001: 201, 1.25: 201, 2.0: 201}" in c.log(f"{PREFIX}-window-probe.log")
WLAB = verdict(f"{PREFIX}-webhooks-lab.log")
assert (FIRST[0], FIRST[1], FIRST[2]) == ("1", "736", "452") and f"FAILED tests/test_webhooks.py::{RED_TEST}" in FIRSTLOG and "assert 201 == 401" in FIRSTLOG, FIRST
assert FIRSTLOG.split("\n")[0] == f"tree {CODE} uncommitted=0" and PROBE and (WLAB[0], WLAB[1], WLAB[2]) == (None, "11", "2"), (FIRSTLOG.split("\n")[0], PROBE, WLAB)
SECS1 = c.fact(first_seconds=FIRST[4].replace(".", ","))["first_seconds"]
SECOND = verdict(f"{PREFIX}-default-2.log")
SECS2 = c.fact(second_seconds=SECOND[4].replace(".", ","))["second_seconds"]
assert (SECOND[0], SECOND[1], SECOND[2]) == (None, "737", "452") and c.log(f"{PREFIX}-default-2.log").split("\n")[0] == f"tree {FIX} uncommitted=0", SECOND
if PROVISIONAL:
    D = c.fact(provisional_default={"passed": 737, "skipped": 452, "subtests": 43, "seconds": "380.00", "exit": 0,
                                    "line": "737 passed, 452 skipped, 43 subtests passed in 380.00s"})["provisional_default"]
else:
    DT = c.log(f"{PREFIX}-default-3.log")
    assert DT.split("\n")[1].startswith("started ") and "ended" in DT, DT.split("\n")[:3]
    D = c.pytest_log(f"{PREFIX}-default-3.log", tree=FIX)["pytest"]
    assert D["exit"] == 0, D
GROWTH = c.fact(growth=[D["passed"] - OLD[1], D["skipped"] - OLD[2]])["growth"]
assert GROWTH == [0, 0] and D["subtests"] == OLD[3], (D, OLD)
COLLECTED, PASSED, SKIPPED, SUBTESTS = D["passed"] + D["skipped"], D["passed"], D["skipped"], D["subtests"]
SECS = c.fact(seconds_comma=D["seconds"].replace(".", ","))["seconds_comma"]
LINES_READ = c.fact(lines_read=sum(1 for row in (W / "tmp" / "r90-ledger-wrap.txt").read_text(encoding="utf-8").split("\n") if row.strip()))["lines_read"]
DELTA = c.fact(delta=[int(x) for x in git_text("show", "--numstat", "--format=", PREV, "--", "docs/AMC-AUTO-DEV-LEDGER.md").split("\t")[:2]])["delta"]
# --- what the sheet calls done or not done, checked by command before it is written -------------------------------------------------------------
assert not (repo / DOC).exists() and all(ITEM not in (repo / p).read_text(encoding="utf-8") for p in STAT_DOCS)
FUNCS = {p: len(re.findall(r"^def test_", (repo / p).read_text(encoding="utf-8"), re.M)) for p in
         ("tests/browser_support_ops.py", "tests/test_support_ops.py", "tests/test_support_flags.py")}
assert sorted(FUNCS.values()) == [2, 4, 6], FUNCS
TEMPLATE = [row for row in (repo / "docs" / "PR16-ONBOARDING.md").read_text(encoding="utf-8").splitlines() if row.startswith("## ") and "lifecycle" not in row]
T = c.fact(field10=700, field11=500, doc=DOC, status_docs=len(STAT_DOCS), funcs_journey=FUNCS["tests/browser_support_ops.py"], funcs_ops=FUNCS["tests/test_support_ops.py"],
           funcs_flags=FUNCS["tests/test_support_flags.py"], doc_sections=len(TEMPLATE), charter=[49, 24])
# --- the caps of review 10 measured across the window: growth of fields 10 and 11 between consecutive ledger commits --------------------------------
CAPS = {}
for item, chain in ((ITEM, ["d7cc59b", "38f7ff7", PREV]), ("AD-58", ["082a2e1", "6c176b8", "60301a9", "c212f7c", "d341e84"])):
    rows = [fields_at(commit, item) for commit in chain]
    CAPS[item] = [[rows[i + 1]["10"] - rows[i]["10"], rows[i + 1]["11"] - rows[i]["11"]] for i in range(len(rows) - 1)]
CAP82 = CAPS["AD-58"].pop(0)  # run 82 wrote the rule of review 10; the rule holds from run 83
CAPMAX = c.fact(cap_max=[max(g[0] for v in CAPS.values() for g in v), max(g[1] for v in CAPS.values() for g in v)], cap82=CAP82)["cap_max"]
assert CAPMAX[0] <= T["field10"] and CAPMAX[1] <= T["field11"] and CAP82[1] > T["field11"], CAPS

# --- the facts of the review, measured by script --------------------------------------------------------------------------------------------
RV = json.loads((EVIDENCE / "review11-facts.json").read_text(encoding="utf-8"))
ROWS = RV["rows_since_review10"]
COUNT = Counter(r["item"] for r in ROWS)
N58, N57 = COUNT["AD-58"], COUNT["AD-57"]
long_i, short_i = ROWS.index(max(ROWS, key=lambda r: r["minutes"])), ROWS.index(min(ROWS, key=lambda r: r["minutes"]))
assert len(ROWS) == RV["productive_runs"] == 8
assert RV["failed_runs"] == 0 and [r["item"] for r in ROWS] == ["AD-58"] * 5 + ["AD-57"] * 3 and sorted(COUNT) == ["AD-57", "AD-58"]
assert sum(r["minutes"] for r in ROWS) == RV["minutes_total"] and RV["commits_since"] == sum(RV["commit_kinds"].values())
assert RV["rec81"] == "082a2e1" and RV["floor"] == [[1153, 720, 433], [1189, 737, 452]] and RV["items"][1][0] == 62 and RV["items"][1][1]["DONE"] == 22
row82 = next(r for r in c.arows if r.startswith("| 2026-12-14, 02:11 đến 02:40 |") and "Review quản trị lần thứ 10" in r)
PREV_TOTAL = int(re.search(r"tám lượt giữ khóa (\d+) phút", row82).group(1))
MUT58 = [int(x) for x in re.search(r"(\d+) đột biến, (\d+) bị bắt", row82).groups()]
PAUSED = sum(1 for r in ROWS if r["paused_note"])
V = c.fact(total=RV["minutes_total"], longest=RV["minutes_longest"], longest_run=82 + long_i, shortest=RV["minutes_shortest"], shortest_run=82 + short_i,
           over20=RV["over20"], over30=RV["over30"], over60=RV["over60"], mean=RV["mean"], hours=f"{RV['minutes_total'] / 60:.1f}".replace(".", ","),
           commits=RV["commits_since"], kinds=RV["commit_kinds"], added=RV["lines_added_by_area"], ledger=RV["ledger_chars"], archive=RV["archive_chars"],
           lessons=RV["lessons"], floor=RV["floor"], items=RV["items"], gaps=RV["gaps_minutes"], gap_min=min(RV["gaps_minutes"]), gap_max=max(RV["gaps_minutes"]),
           logs=RV["log_files"], scripts=RV["new_scripts"], dry=RV["dry_logs"], n58=N58, n57=N57, paused=PAUSED, previous=PREV_TOTAL, prior_runs=8,
           jour83=RV["log_words"]["AD-58d"]["journey"], mut58=MUT58, sentat_run=82 + 1, close_run=82 + 4, rec_run=81,
           sheets={s["item"]: (s["fields"]["10"], s["fields"].get("11", 0), s["sum"]) for s in RV["sheets"]}, window=[82, 89])

# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [89, 88, 1, 15, 7, 23], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5), sched.group(8)) == ("10", "11", "90", "97"), (sched and sched.groups())
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
RUN = values[0] + 1
assert RUN == int(sched.group(5)), (RUN, sched.group(5))
REVIEW_NO, NEXT_REVIEW_NO, NEXT_REVIEW_RUN, NEXT_R32 = int(sched.group(4)), int(sched.group(4)) + 1, RUN + 8, int(sched.group(8))
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, review_no=REVIEW_NO, prev_review_no=int(sched.group(3)), next_review_no=NEXT_REVIEW_NO,
           next_review_run=NEXT_REVIEW_RUN, next_r32=NEXT_R32, since8=values[4], counters=values, run_after_review=RUN + 2)
assert (REVIEW_NO, NEXT_REVIEW_NO, NEXT_REVIEW_RUN, NEXT_R32) == (11, 12, 98, 97), N
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 22, 36, 1, 3), (len(items), tally)
c.items(len(items), DONE)
c.fact(tally=dict(tally))
# Scheduled activations that arrived while this run held the lock are folded into the counter of runs without a lock (as run 88 did).
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
tally_delta = len(tally_lines) - folded_before
assert tally_delta >= 0 and values[3] == folded_before and all(re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d BUSY AD-57$", line) for line in tally_lines[folded_before:]), (len(tally_lines), folded_before, values[3])
BUSY = c.fact(tally_before=folded_before, tally_after=len(tally_lines), tally_delta=tally_delta)["tally_delta"]
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
assert (EN, ST) == (1, "active"), APPF
# The review run itself is not counted as progress since the review it writes (as in run 82).
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + tally_delta, 0, values[5] + 1]
NEW_NOTE = f"Sau review quản trị lần thứ {REVIEW_NO}; review gần nhất ở đầu lượt {AT} ngày {DAY}"

# --- the AD-57 sheet (ledger section 8): five fields grow by what this run measured ---------------------------------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
OLD_LEDGER = git_text("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").splitlines()
oh = next(i for i, row in enumerate(OLD_LEDGER) if row.startswith(HEADING))
oe = next(i for i in range(oh + 1, len(OLD_LEDGER)) if OLD_LEDGER[i].startswith(("### ", "## ")))
OLD_FIELDS = {re.match(r"^\| (\d+)\. ", OLD_LEDGER[i]).group(1): OLD_LEDGER[i] for i in range(oh, oe) if re.match(r"^\| \d+\. ", OLD_LEDGER[i])}
FIELDS = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): c.rows[i] for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(FIELDS, key=int) == [str(n) for n in range(1, 16)] and "Bàn giao từ lượt 89" in FIELDS["15"]
trust_text(*FIELDS.values())
M57A = re.search(r"(\d+)/(\d+) đột biến bị bắt, (\d+)/\d+ lớp khác giữ", FIELDS["11"])
M57B = re.search(r"(\d+)/(\d+) đột biến bị bắt \(`r89_mutate\.py`\)", FIELDS["11"])
assert M57A and M57B and (M57A.group(1), M57A.group(2), M57A.group(3)) == ("6", "7", "1") and M57B.group(1) == M57B.group(2) == "4", (M57A and M57A.groups(), M57B and M57B.groups())
c.fact(mut57a=[int(x) for x in M57A.groups()], sheet_fields=len(FIELDS), static_files=len([f for f in NUMSTAT if f.startswith("app/static/")]),
       paused_from=74, paused_to=88, done_after=DONE + 1)
STATIC = len([f for f in NUMSTAT if f.startswith("app/static/")])
assert STATIC == 6
c.brief(HEADING, "9. Technical constraints",
        f"Lượt {RUN} (`{CODE}`, chỉ `app/static` và phép thử hành trình): `app/static/support-ops.js` dựng mọi chuỗi bằng `textContent`; quyền vẽ lấy từ luật route của server: `viewer` và khách không có khối ghi, khách không có thẻ cờ tính năng (404), `viewer` không có nút mở lại (403), `viewer` và `editor` đọc được cờ; không đổi tệp Python dưới `app/` hay `migrations/`.")
c.brief(HEADING, "10. Acceptance criteria",
        f"Tiến độ lượt {AT} ngày {DAY} (`{CODE}`): giao diện phần một và hai đạt — `#/support-ops` với ba phân khu theo vai, hành trình Chromium {RUNS['journey_green']} đạt ở {SH['screen'][0]} px, {SH['screen'][1]} px và {SH['screen'][2]} px, sáng và tối, bằng bàn phím, đi trọn chuỗi nghiệm thu ở trên (nháp ẩn, xuất bản, ghi chú nội bộ ẩn với khách, trả lời công khai, giải quyết, khách mở lại, đóng, nâng cấp sự cố). "
        f"Chưa làm: `{T['doc']}`, cập nhật SAA-09 ở {T['status_docs']} tệp trạng thái, «Thách thức dành cho người phản biện» và đóng L3 (đối chiếu bằng lệnh trước khi ghi).")
c.brief(HEADING, "11. Test requirements",
        f"Kết quả lượt {RUN}: hành trình Chromium {T['funcs_journey']} hàm đạt; {RUNS['journey_runs']} lần chạy trước commit, {RUNS['journey_failed']} lần lỗi ({RUNS['page_failures']} của trang, {RUNS['test_failures']} của phép thử). "
        f"Bộ mặc định: lần đầu trên `{CODE}` đỏ {FIRST[0]} phép thử của `tests/test_webhooks.py` (cửa sổ dấu giờ: 201 thay cho 401), sửa phép thử ở `{FIX}` (ghim đồng hồ bộ nhận) rồi chạy lại hai lần trên `{FIX}`: {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, {SUBTESTS} subtest), sàn không đổi số; tệp đó trên lab {WLAB[1]} đạt, {WLAB[2]} bỏ qua; ruff đạt; fingerprint `{FP12}` không đổi.")
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-57d-journey-1.log` đến `AD-57d-journey-{RUNS['journey_runs']}.log`, `AD-57d-default.log` (bộ mặc định lần đầu, đỏ 1 phép thử), `AD-57d-default-2.log` (chạy lại), `AD-57d-window-probe.log`, `AD-57d-webhooks-lab.log`, `AD-57d-review-facts.log`; `$W/evidence/AD-57/review11-facts.json`, `$W/evidence/AD-57/browser-support-ops/` ({SH['shots']} ảnh và `browser-support-ops-observations.json`); công cụ `$W/tmp/r90_review_facts.py`, `r90_anchors.py`, `r90_probe_window.py`, `r90.py`, `r90_check.py`, `r90_spotcheck.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: mã phần một (`7ec5e98`), mã phần hai (`5058d5b`) và giao diện (`{CODE}`) đều xanh; lượt {N['next_run']} lấy khóa bằng mã `AD-57` và viết `{T['doc']}` theo mẫu {T['doc_sections']} mục của `docs/PR16-ONBOARDING.md`, cập nhật SAA-09 ở hai tệp trạng thái, rà trường 10, viết «Thách thức dành cho người phản biện» và đóng `AD-57` ở mức L3 trong lab (mẫu `$W/tmp/r86.py`).")
GROWN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) - len(OLD_FIELDS[re.match(r"^\| (\d+)\. ", c.rows[i]).group(1)])
         for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert GROWN["10"] <= T["field10"] and GROWN["11"] <= T["field11"] and max(GROWN.values()) <= T["field10"] + 200, GROWN
c.fact(grown=GROWN, caps=CAPS)

# --- the review (archive part A, above review 10) -------------------------------------------------------------------------------------
S57, S58 = V["sheets"]["AD-57"], V["sheets"]["AD-58"]
REVIEW = [
    f"**Review quản trị sau tám lượt có tiến triển (lần thứ {REVIEW_NO}) · viết lúc {AT} ngày {DAY} ở đầu lượt {RUN} · do chính phiên làm việc tự viết, tự kiểm, chưa có người phản biện độc lập.**",
    f"Phạm vi: tám lượt định kỳ có tiến triển, từ lượt {V['window'][0]} (mở lúc {ROWS[0]['start']} ngày {DAY}) đến lượt {V['window'][1]} (mở lúc {ROWS[-1]['start']} ngày {DAY}); không lượt nào thất bại hay không có khóa ở giữa; hạng mục của tám dòng: AD-58: {V['n58']}; AD-57: {V['n57']}. "
    f"Quy tắc là tám lượt có tiến triển sau một lần review; lần này đúng hạn. Số lấy bằng script từ bảng lượt của phần A, từ Git (từ `{RV['rec81']}`, commit ghi sổ của lượt {V['rec_run']}, đến HEAD trước lượt này) và từ tệp của sổ tại hai commit: `$W/tmp/r90_review_facts.py`, kết quả ở `$W/evidence/AD-57/review11-facts.json`. Chiến lược đã ghi ở lần rà 32 lần thứ hai (đầu lượt 65), không lặp lại. "
    f"Sổ của lượt này do một tác tử chỉ đọc đọc trọn ({LINES_READ} dòng bọc, không kể dòng trống); phiên làm việc đối chiếu bằng khác biệt với commit ghi sổ của lượt {N['prev']} ({DELTA[0]} dòng thêm, {DELTA[1]} dòng bớt ở sổ) và in các dòng mình sửa bằng script (`$W/tmp/r90_anchors.py`) rồi đọc lại. "
    f"Ghi chú vận hành: khoảng trống giữa các lượt từ {V['gap_min']} tới {V['gap_max']} phút ({V['gap_max']} phút giữa lượt {N['prev'] - 1} và {N['prev']}); ứng dụng báo lịch tạm dừng ở {V['paused']} lượt đầu của cửa sổ (từ lượt {V['window'][0]}) trong khi lượt vẫn tới, từ lượt {N['prev']} báo `enabled` {EN}, trạng thái `{ST}`.",
    f"1. **Giá trị đã tạo.** (a) AD-58 đóng ở mức L3 trong lab sau {V['n58']} lượt của cửa sổ: review kèm phép thử chèn đối thủ tìm ra hai lỗi thật của báo giá, trang `#/quotes`, sửa lọc `sent_at` cho báo giá nháp rút trước khi gửi, mã hợp đồng và phụ lục, trang `#/contracts`, vá trigger `quote_step()` và tài liệu AGY-03. "
    f"(b) AD-57 mở bằng phiếu {len(FIELDS)} trường, có mã phần một (trung tâm trợ giúp, phiếu hỗ trợ nối sự cố AD-06, lượt {82 + 6}) và mã phần hai (cờ tính năng theo tenant, lượt {82 + 7}); phép thử và đột biến của hai phần ghi ở bảng lượt. "
    f"(c) Bộ mặc định từ {V['floor'][0][0]} phép thử thu thập ({V['floor'][0][1]} đạt, {V['floor'][0][2]} bỏ qua) lên {V['floor'][1][0]} ({V['floor'][1][1]} đạt, {V['floor'][1][2]} bỏ qua) tại sàn của lượt {N['prev']}. "
    f"(d) Hạng mục giữ {V['items'][1][0]}, đã đóng từ {V['items'][0][1]['DONE']} lên {V['items'][1][1]['DONE']}; bài học từ {V['lessons'][0]} lên {V['lessons'][1]}. (e) Lịch của ứng dụng báo hoạt động trở lại từ lượt {N['prev']}. (f) Chưa có người dùng thật nào được hỏi hay hưởng lợi; giá trị tới nay là khả năng kiểm trong lab.",
    f"2. **Thời gian.** Tám lượt giữ khóa {V['total']} phút ({V['hours']} giờ): trung bình {V['mean']}, dài nhất {V['longest']} (lượt {V['longest_run']}, review kèm phép thử chèn đối thủ), ngắn nhất {V['shortest']} (lượt {V['shortest_run']}, mở AD-57 bằng phiếu); {V['over20']} lượt trên 20 phút, {V['over30']} trên 30, {V['over60']} quá 60. "
    f"Cửa sổ trước dùng {V['previous']} phút cho {V['prior_runs']} lượt (review lần thứ {N['prev_review_no']}). Tám lượt không gọi mô hình.",
    f"3. **Vấn đề lặp lại.** (a) Phép thử mới cần nhiều lần chạy vì kỳ vọng của người viết sai: hành trình Chromium của trang `#/quotes` để lại {V['jour83']} tệp log ở lượt {V['window'][0] + 1}; lượt này (giao diện `#/support-ops`) chạy {RUNS['journey_runs']} lần trước commit, {RUNS['journey_failed']} lần lỗi ({RUNS['page_failures']} của trang, {RUNS['test_failures']} của phép thử). Cùng dạng với review lần thứ {N['prev_review_no'] - 1} và {N['prev_review_no']}. "
    f"(b) Lỗi thật lộ ra ở bước sau của cùng hạng mục: lọc `sent_at` của báo giá thấy khi xem ảnh {SH['screen'][2]} px ở lượt {V['sentat_run']}, lỗ hổng `wanted = 'nobody'` của `quote_step()` thấy khi rà trước đóng ở lượt {V['close_run']}; lượt này trang vẽ điều khiển trái luật server (khách không gắn được vào phiếu do nhân viên mở; ô khách tùy chọn bắt buộc; thẻ cờ tính năng giấu cả với người được đọc), thêm một khối thao tác rỗng và một lỗi tự gây (xem mục 3d). "
    f"(c) Lịch của ứng dụng báo tạm dừng ở {V['paused']} lượt đầu của cửa sổ, gỡ từ lượt {N['prev']}. "
    f"(d) Mới ở lượt này: một thay thế toàn cục của chính phiên làm việc làm hỏng thẻ bài trong lúc sửa thẻ phiếu; hành trình bắt lại ở lần chạy kế tiếp. (e) Câu «Chưa làm» ở trường 10 được đối chiếu bằng lệnh trước khi ghi: lượt này kiểm `{T['doc']}` chưa tồn tại và `AD-57` chưa có ở {T['status_docs']} tệp trạng thái. "
    f"(f) Phép thử có điều kiện biên theo đồng hồ lại lộ ra một lần nữa (lượt 60: tuổi khóa âm một phút; lượt 79: thứ tự dưới đồng hồ thô): bộ mặc định của lượt này đỏ ở `tests/test_webhooks.py`, tệp lượt không chạm — dấu giờ nguyên ngoài cửa sổ một giây được nhận khi lần kiểm rơi sang giây kế tiếp; sửa gốc ở `{FIX}` kèm phép thăm dò ghim đồng hồ, chạy lại toàn bộ.",
    f"4. **Quá phức tạp.** Có, ở chỗ ghi chép: sổ từ {V['ledger'][0]} lên {V['ledger'][1]} ký tự, lưu trữ từ {V['archive'][0]} lên {V['archive'][1]} trong tám lượt; phiếu của AD-57 khi đang làm dài {S57[2]} ký tự (trường tiêu chí {S57[0]}, trường phép thử {S57[1]}); phiếu AD-58 sau khi đóng dài {S58[2]} ký tự (trường tiêu chí {S58[0]}, trường phép thử {S58[1]}). "
    f"Thước của review lần thứ {N['prev_review_no']} ({T['field10']} ký tự ở trường 10, {T['field11']} ở trường 11 mỗi lượt) đo lại bằng script trên cửa sổ: từ lượt {V['sentat_run']} trường 10 của hai phiếu lớn nhiều nhất {CAPMAX[0]} ký tự và trường 11 nhiều nhất {CAPMAX[1]} ký tự giữa hai commit ghi sổ liền nhau (trong giới hạn); riêng chính lượt {V['window'][0]}, lượt viết review, trường 11 của AD-58 lớn {CAP82[1]} ký tự trước khi thước có hiệu lực. "
    f"Mã sản phẩm trong {V['commits']} commit: thêm {V['added']['app/']} dòng dưới `app/`, {V['added']['migrations/']} dưới `migrations/`, {V['added']['tests/']} dưới `tests/`, {V['added']['docs/']} dưới `docs/`; {V['kinds']['code']} commit chạm `app/` hoặc `migrations/`, {V['kinds']['docs']} chỉ tài liệu ghi chép.",
    f"5. **Đào sâu một trường hợp.** Một: AD-58 đi từ phép thử chèn đối thủ (hai lỗi thật của báo giá) tới vá trigger `quote_step()` lúc đóng, {V['n58']} lượt trong cửa sổ; AD-57 {V['n57']} lượt rồi phần còn lại. Lượt này không đào sâu thêm: giao diện của AD-57 làm trong một lượt.",
    f"6. **Chức năng quan trọng đang bị bỏ.** Không đổi so với review lần thứ {N['prev_review_no']}: (a) năng lực AI: không lượt gọi mô hình nào kể từ lượt 23:01 ngày 11/12/2026; đề xuất G-10 (một hạng mục về chất lượng đầu ra của các vai AI) chờ chủ dự án; (b) vòng khách duyệt bản bàn giao (AD-42) và vòng đời run sau khi chia sẻ (AD-39); (c) ma trận {T['charter'][0]} module × tín hiệu nghiệm thu và {T['charter'][1]} workflow × phép kiểm (AD-10 đến AD-13); (d) nhu cầu thị trường: chưa có bằng chứng nào (AD-20 chưa có phiếu; đề xuất G-8 chờ); (e) hai lỗi thật đang mở: AD-53 (cần Linux) và AD-44 (ba phép thử của bản lịch sử). "
    f"(f) Mới: cờ tính năng của AD-57 mới là cấu hình lưu theo tenant, chưa có mã sản phẩm nào đọc một cờ; ô chọn người phụ trách của trang chỉ lấy những người đã xuất hiện trong danh sách phiếu vì chưa có API danh sách thành viên.",
    f"7. **Test chỉ chứng minh fixture.** Mọi bằng chứng dùng tài khoản và dữ liệu tổng hợp trong lab. Đường dương của giao diện chỉ được cho thấy bởi hành trình Chromium với tài khoản tổng hợp; các hành trình không thuộc bộ mặc định và không có CI. Lớp cơ sở dữ liệu của các module được tin theo phép thử âm ở API và SQL thô. "
    f"Đột biến: AD-58 {V['mut58'][0]}/{V['mut58'][1]} ở lượt {V['window'][0]} (`r82_mutate.py`); AD-57 phần một {M57A.group(1)}/{M57A.group(2)} bị bắt và {M57A.group(3)} lớp khác giữ, phần hai {M57B.group(1)}/{M57B.group(2)} (bảng lượt). "
    f"Lượt này không đo đột biến cho giao diện; {T['funcs_journey']} hàm hành trình đạt sau {RUNS['journey_runs']} lần chạy, {RUNS['test_failures']} lần lỗi do kỳ vọng của người viết.",
    f"8. **Đơn giản hóa.** (a) Giữ: mô tả một lần mỗi lượt ở bảng lượt; mỗi module đi theo phiếu → mã → trang → tài liệu và đóng. (b) Ghi chép: mỗi lượt thêm tối đa {T['field10']} ký tự ở trường 10 và {T['field11']} ký tự ở trường 11 của phiếu; con số để ở bảng số đo. "
    "(c) Trước khi viết «Chưa làm» ở trường 10: đối chiếu từng yêu cầu của trường 10 và trường 11 với tệp phép thử bằng lệnh, rồi ghi phần còn nợ. (d) Một phép thử chạy trên mã cũ mà đạt thì không phải bằng chứng của một lỗi: chỉ ghi «có lỗi» sau khi phép thử đỏ trên mã cũ. (e) Mỗi guard của SQLite đặt cạnh luật của trigger PostgreSQL mà nó phản chiếu; danh sách luật không có bản phản chiếu ghi ở trường 9 của phiếu. "
    f"(f) Mới từ lượt này: trước khi viết hành trình duyệt của một màn hình mới, lập bảng nút ↔ route ↔ vai được phép theo mã server, rồi vẽ trang và viết kỳ vọng theo bảng ấy; {RUNS['page_failures']} lần lỗi của trang ở lượt này là những chỗ bảng ấy đã bắt.",
    f"9. **Chuyển trọng tâm.** Không đổi: đóng `AD-57` (tài liệu, dòng SAA-09, «Thách thức dành cho người phản biện», mức L3 trong lab) ở lượt {N['next_run']}, rồi AD-60, AD-59; AD-61 sau nhóm đó. Khoảng trống lớn nhất vẫn là năng lực AI; đề xuất G-10 chờ chủ dự án kể từ lượt 74.",
    f"10. **Đổi cách làm từ lượt này.** (1) Lượt này viết review rồi làm giao diện `#/support-ops` ở `{CODE}`: hành trình bắt {RUNS['page_failures']} lỗi của trang (một lần do lỗi tự gây trong lượt) và một lỗi thấy khi đọc mã (nút «mở lại» của `viewer` trong khi server trả 403), sửa cùng lượt, không có lần chạy đỏ riêng cho lỗi cuối. "
    f"(2) Bộ đếm «từ review 8» đặt lại bằng review này; lần thứ {NEXT_REVIEW_NO} mở ở đầu lượt {NEXT_REVIEW_RUN} (tám lượt có tiến triển sau lượt này; mỗi lượt thất bại hoặc không có khóa dời thêm một lượt). (3) Ứng dụng báo lịch hoạt động trở lại ở hai lượt liên tiếp; vẫn kiểm ở đầu mỗi lượt, không tự tạo lịch mới. "
    "(4) Bài học của lượt này: bảng nút ↔ route ↔ vai trước khi viết hành trình; thay đúng một chuỗi trong đúng một hàm, không thay thế toàn cục khi sửa một trong hai hàm giống nhau. "
    f"(5) Bộ mặc định đỏ ở một tệp lượt không chạm thì không chạy lại để lấy xanh: lượt này tái lập biên bằng phép thăm dò với đồng hồ được ghim, sửa gốc phép thử ở `{FIX}`, chạy lại toàn bộ trên cây đó và ghi cả ba lần chạy.",
]
c.review(REVIEW)
c.journal(
    f"| 2026-12-14, {LOCK} đến {AT} | {ITEM} | Review quản trị lần thứ {REVIEW_NO} ở đầu lượt (viết sau tám lượt có tiến triển kể từ review lần thứ {N['prev_review_no']}, không lượt nào thất bại hay không có khóa ở giữa; tám lượt giữ khóa {V['total']} phút). "
    f"Rồi việc của AD-57: giao diện `#/support-ops` (`{CODE}`, {ADDED} dòng thêm trong {len(NUMSTAT)} tệp): trung tâm trợ giúp, phiếu hỗ trợ (trả lời công khai và ghi chú nội bộ, gán, giải quyết, mở lại, đóng, nâng cấp sự cố AD-06) và cờ tính năng theo vai, thẻ tab bằng bàn phím. "
    f"Hành trình Chromium `tests/browser_support_ops.py`: {RUNS['journey_runs']} lần chạy trước commit, {RUNS['journey_failed']} lần lỗi ({RUNS['page_failures']} của trang, {RUNS['test_failures']} của phép thử), lần cuối {RUNS['journey_green']} đạt; {SH['readings']} lần đo, tương phản tối thiểu {SH['ratio']}. "
    f"Bộ mặc định: lần chạy đầu trên cây `{CODE}` (cây sạch khi đo) đỏ {FIRST[0]} phép thử ở tệp lượt này không chạm (`tests/test_webhooks.py`: dấu giờ ngoài cửa sổ một giây được nhận 201 thay cho 401 khi lần kiểm rơi sang giây kế tiếp, vì phép thử cắt phần thập phân của đồng hồ); thăm dò ghim đồng hồ bộ nhận tái lập biên (từ chối tới trước giây kế, nhận từ giây kế); sửa phép thử ở `{FIX}` (ghim đồng hồ trong các lần gửi phải từ chối), `tests/test_webhooks.py` trên PostgreSQL lab {WLAB[1]} đạt, {WLAB[2]} bỏ qua; chạy lại toàn bộ hai lần trên cây `{FIX}` (cây sạch khi đo): lần hai ở chế độ in đầy đủ ({SECOND[1]} đạt, {SECOND[2]} bỏ qua, {SECS2} s, chế độ này không in số subtest), lần ba theo đúng lệnh ở mục 5 của sổ: {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, {SUBTESTS} subtest, {SECS} s), sàn không đổi số. Ruff đạt; fingerprint `{FP12}` giữ nguyên. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ hai liên tiếp ({GAP} phút sau khi lượt trước nhả khóa); {words(BUSY).capitalize()} kích hoạt định kỳ tới trong lúc lượt này giữ khóa được ghi BUSY và gộp vào bộ đếm không có khóa. "
    f"Sổ do tác tử chỉ đọc đọc trọn ({LINES_READ} dòng bọc không trống); phiên làm việc in các dòng mình sửa bằng script rồi đọc lại. | `{CODE}` (giao diện và hành trình Chromium), `{FIX}` (phép thử cửa sổ dấu giờ của bộ nhận webhook) và commit sổ của lượt này | hành trình Chromium {RUNS['journey_green']} đạt ({SH['shots']} ảnh chụp); bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, {SUBTESTS} subtest) sau một lần chạy đỏ {FIRST[0]} phép thử; `$W/evidence/AD-57/review11-facts.json`; `$W/logs/AD-57d-*` (không kể tệp chứa token) | Lượt {N['next_run']}: tài liệu `{T['doc']}`, cập nhật SAA-09, đóng `{ITEM}` ở mức L3 trong lab |")
c.measure(
    f"| Hành trình Chromium `tests/browser_support_ops.py`, cây `{CODE}`, lượt {AT} ngày {DAY}; bàn phím, {SH['screen'][0]} px, {SH['screen'][1]} px và {SH['screen'][2]} px, sáng và tối | {RUNS['journey_green']} đạt ({FINAL} s). {SH['readings']} lần đo ({SH['stages']} màn hình × {SH['widths']} độ rộng × {SH['themes']} giao diện): tương phản tối thiểu {SH['ratio']}, 0 lỗi tương phản, 0 chuyển động đang chạy, không cuộn ngang; {SH['shots']} ảnh chụp vào `$W/evidence/AD-57/browser-support-ops/`. "
    f"Thời gian ghi đo trong hành trình: từ {SH['ms_min']} ms tới {SH['ms_max']} ms. {RUNS['journey_runs']} lần chạy trước commit: {RUNS['journey_failed']} lần lỗi ({RUNS['page_failures']} của trang: không gắn được khách, ô khách tùy chọn bắt buộc, thẻ bài hỏng do thay thế toàn cục, thẻ cờ giấu với người đọc, khối thao tác rỗng; {RUNS['test_failures']} của phép thử: kỳ vọng số trả lời, locator, luồng trạng thái, chữ ký hàm, bước tab) |")
c.measure(
    f"| Bộ mặc định trên SQLite, cây `{FIX}` (sau sửa phép thử cửa sổ dấu giờ của bộ nhận webhook; cây sạch khi đo; lệnh của mục 5: `-q -p no:cacheprovider`), lượt {AT} ngày {DAY} | {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt ({SECS} s). So với sàn trước đó ({OLD[1]} đạt, {OLD[2]} bỏ qua): không đổi số: `tests/browser_support_ops.py` không thuộc bộ mặc định (AD-38), lượt này không đổi tệp Python dưới `app/` hay `migrations/`. "
    f"Lần hai của lượt, cùng cây, chế độ in đầy đủ (`-rfEs`): {SECOND[1]} đạt, {SECOND[2]} bỏ qua, 0 lỗi ({SECS2} s); chế độ này không in số subtest nên không dùng để so sàn. "
    f"Lần chạy đầu của lượt, trên cây `{CODE}`: {FIRST[0]} lỗi, {FIRST[1]} đạt, {FIRST[2]} bỏ qua ({SECS1} s) — `tests/test_webhooks.py::{RED_TEST}` nhận 201 thay cho 401; phép thăm dò `$W/tmp/r90_probe_window.py` ghim đồng hồ bộ nhận: từ chối khi đồng hồ chưa sang giây kế, nhận từ giây kế. Ruff đạt trên hai tệp phép thử; `node --check` đạt trên ba tệp JavaScript. Fingerprint runtime `{FP12}` ({len(KEYS)} fingerprint trong tệp khóa) không đổi, `auto_runtime_lock.py check` báo APPROVED |")

# --- the ledger: section 7, counters, schedule, milestone, previous run, item in progress, next work, floors, next, checkpoint -------------
c.swap(f"| {ITEM} |",
       f"lượt {N['prev']} mã phần hai cờ tính năng (migration v3, 4 hàm phép thử, 4/4 đột biến, `5058d5b`); còn giao diện, tài liệu `{T['doc']}`, cập nhật SAA-09 và đóng L3 | IN_PROGRESS",
       f"lượt {N['prev']} mã phần hai cờ tính năng (`5058d5b`); lượt {RUN} giao diện `#/support-ops` với hành trình Chromium (`{CODE}`); còn tài liệu `{T['doc']}`, cập nhật SAA-09 và đóng L3 | IN_PROGRESS")
c.counters(*NEW_COUNTERS, NEW_NOTE)
c.replace("| Lịch |", (
    f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']}). "
    f"Ứng dụng báo `enabled` {EN}, trạng thái `{ST}` ở đầu lượt {RUN} (lượt này mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ hai liên tiếp báo hoạt động trở lại. "
    f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển và một lượt có khóa mà không ra kết quả kiểm chứng (lượt 13:13 ngày 13/12/2026); {words(NEW_COUNTERS[3])} lượt không có khóa; "
    f"review 8 gần nhất ở đầu lượt {AT} ngày {DAY} (lần thứ {REVIEW_NO}), lần thứ {NEXT_REVIEW_NO} mở ở đầu lượt {NEXT_REVIEW_RUN} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt); lần rà 32 gần nhất ở đầu lượt {sched.group(6)} ngày {sched.group(7)} (lần thứ hai), lần kế ở đầu lượt {NEXT_R32} |"))
ms = c.rows[c._line("| Milestone |")]
MS = re.search(r"Review quản trị sau tám lượt có tiến triển: lần thứ (\d+) viết ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}), (.+?) \(lưu trữ phần A\)\.", ms)
assert MS and MS.group(1) == str(N['prev_review_no']) and MS.group(4).count(" và ") == 1, (MS and MS.groups())
c.swap("| Milestone |", MS.group(0), f"Review quản trị sau tám lượt có tiến triển: lần thứ {REVIEW_NO} viết ở lượt {AT} ngày {DAY}, lần thứ {MS.group(1)} ở lượt {MS.group(2)} ngày {MS.group(3)}, {MS.group(4).rsplit(' và ', 1)[0]} (lưu trữ phần A).")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-14, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Review quản trị lần thứ {REVIEW_NO} viết ở đầu lượt (sau tám lượt có tiến triển kể từ review lần thứ {N['prev_review_no']}; {V['total']} phút giữ khóa). "
    f"Việc của hạng mục: giao diện `#/support-ops` (`{CODE}`) với hành trình Chromium `tests/browser_support_ops.py` {RUNS['journey_green']} đạt ({SH['readings']} lần đo, tương phản tối thiểu {SH['ratio']}); {RUNS['journey_runs']} lần chạy trước commit, {RUNS['journey_failed']} lần lỗi ({RUNS['page_failures']} của trang, {RUNS['test_failures']} của phép thử). "
    f"Bộ mặc định: lần đầu trên `{CODE}` đỏ {FIRST[0]} phép thử của `tests/test_webhooks.py` (cửa sổ dấu giờ của bộ nhận webhook), sửa phép thử ở `{FIX}` rồi chạy lại toàn bộ trên `{FIX}`: {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, {SUBTESTS} subtest đạt ({SECS} s), sàn không đổi số. Ruff đạt; fingerprint `{FP12}` không đổi. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | `{ITEM}` đang làm (IN_PROGRESS): mã phần một (`7ec5e98`), mã phần hai cờ tính năng (`5058d5b`) và giao diện `#/support-ops` với hành trình Chromium (`{CODE}`, {RUNS['journey_green']} đạt ở {SH['screen'][0]} px, {SH['screen'][1]} px và {SH['screen'][2]} px sáng và tối, lượt {AT} ngày {DAY}) đều hoàn tất; còn tài liệu `{T['doc']}`, cập nhật SAA-09, «Thách thức dành cho người phản biện» và đóng ở mức L3 trong lab. "
    f"Quyết định thiết kế ở lưu trữ phần B. Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và làm phần còn lại để đóng. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
trust_text(vk)
REVOLD = re.search(r"Review quản trị lần thứ (\d+) viết ở đầu lượt (\d+) \(sau tám lượt có tiến triển, không lượt nào thất bại hay không có khóa ở giữa\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\), lần rà 32 kế tiếp ở đầu lượt (\d+)\.", vk)
assert REVOLD and [int(REVOLD.group(n)) for n in (1, 2, 3, 4, 5)] == [10, 82, 11, 90, 97], (REVOLD and REVOLD.groups())
c.swap(VK, REVOLD.group(0), f"Review quản trị lần thứ {REVIEW_NO} viết ở đầu lượt {RUN} (sau tám lượt có tiến triển, không lượt nào thất bại hay không có khóa ở giữa), lần thứ {NEXT_REVIEW_NO} mở ở đầu lượt {NEXT_REVIEW_RUN} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt), lần rà 32 kế tiếp ở đầu lượt {NEXT_R32}.")
TAILOLD = re.search(r"Việc kế: lượt 90 mở bằng review quản trị 8 lượt lần thứ 11, .*?`AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi\.", vk)
assert TAILOLD and vk.count("Việc kế: lượt 90 mở bằng") == 1, "tail missing"
c.swap(VK, TAILOLD.group(0), f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `AD-57` và làm phần còn lại để đóng: tài liệu `{T['doc']}` (mẫu {T['doc_sections']} mục của `docs/PR16-ONBOARDING.md`), cập nhật dòng SAA-09 ở hai tệp trạng thái, rà trường 10, viết «Thách thức dành cho người phản biện», đóng `AD-57` ở mức L3 trong lab (mã phần một ở `7ec5e98`, mã phần hai ở `5058d5b`, giao diện ở `{CODE}`), rồi AD-60, AD-59 theo review 8 lần thứ {REVIEW_NO}; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi.")
MODEL_OLD = "`$W/tmp/r82.py` cho lượt có review 8 kèm việc của hạng mục (review viết theo số của script, ba dòng lỗi thời của mục 0 sửa lại, phép thử chèn đối thủ), "
MODEL_NEW = "`$W/tmp/r90.py` cho lượt có review 8 kèm giao diện của hạng mục (review viết theo số của script, hành trình Chromium, sàn không đổi số), " + MODEL_OLD
c.swap(VK, MODEL_OLD, MODEL_NEW)
c.replace("| Sàn test |", (
    f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DAY} trên cây `{FIX}` (theo đúng lệnh ở mục 5; sau khi sửa phép thử cửa sổ dấu giờ của bộ nhận webhook trong `tests/test_webhooks.py`; giao diện `#/support-ops` của AD-57 ở `{CODE}`: {words(STATIC)} tệp dưới `app/static` và tệp hành trình `tests/browser_support_ops.py`, mà bộ mặc định không thu thập (AD-38); lượt này không đổi tệp mã Python dưới `app/` hay `migrations/`; cây sạch khi đo): "
    f"{COLLECTED} phép thử thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt ({SECS} s). So với sàn trước đó ({OLD[1]} đạt, {OLD[2]} bỏ qua): không đổi số. "
    f"Lần chạy đầu của lượt này, trên cây `{CODE}`: {FIRST[1]} đạt, {FIRST[0]} lỗi, {FIRST[2]} bỏ qua ({SECS1} s); phép thử đỏ là `tests/test_webhooks.py::{RED_TEST}` (dấu giờ ngoài cửa sổ một giây nhận 201 thay cho 401 khi lần kiểm rơi sang giây kế tiếp: phép thử cắt phần thập phân của đồng hồ, bộ nhận thì không), sửa ở `{FIX}` bằng cách ghim đồng hồ bộ nhận trong các lần gửi phải từ chối, biên tái lập bằng `$W/tmp/r90_probe_window.py` trước khi sửa. "
    f"Trước đó, lượt {HEAD.group(1)} ngày {HEAD.group(2)} trên cây `{HEAD.group(3)}` (" + G4))
kt = c.rows[c._line("| Kiểm thử |")]
trust_text(kt)
KHEAD = re.search(r"Mặc định \d+ phép thử trên SQLite: \d+ đạt, \d+ bỏ qua, 0 lỗi, 0 xfail, \d+ subtest đạt \(lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, cây `[0-9a-f]{7}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-57 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19, AD-56 và AD-58, nay ở lưu trữ phần E\)\.", kt)
assert KHEAD, kt[:240]
KTIME = re.search(r"lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}), cây `[0-9a-f]{7}`", KHEAD.group(0))
c.swap("| Kiểm thử |", KHEAD.group(0), KHEAD.group(0).replace(KTIME.group(0), f"lượt {AT} ngày {DAY}, cây `{FIX}`"))
knext = c.rows[c._line("| Kế tiếp |")]
tailtxt = knext.rstrip()
assert tailtxt.endswith(" |")
LASTSEG = tailtxt[:-2].rsplit("; ", 1)[1]
assert LASTSEG.startswith(f"Lượt {values[0]} ("), LASTSEG
c.tail("| Kế tiếp |", LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): review quản trị lần thứ {REVIEW_NO}, giao diện `#/support-ops` của AD-57 (hành trình Chromium {RUNS['journey_green']} đạt, `{CODE}`), sửa phép thử cửa sổ dấu giờ của bộ nhận webhook (`{FIX}`)")
k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
MIDDLE = "".join((
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` (đang IN_PROGRESS; mã phần một ở `7ec5e98`, mã phần hai ở `5058d5b`, giao diện ở `{CODE}`) và làm phần còn lại để đóng ở mức L3 trong lab: "
    f"(1) viết `{T['doc']}` theo cấu trúc {T['doc_sections']} mục của `docs/PR16-ONBOARDING.md` (mức L đã đạt và phần chưa làm; lấy số từ `$W/evidence/AD-57/closing-facts-88.json`, `closing-facts-89.json`, `closing-facts-90.json`); "
    f"(2) cập nhật dòng SAA-09 ở `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md` (mẫu: các dòng AGY-03 của lượt 86, `$W/tmp/r86.py`); "
    "(3) rà từng tiêu chí của trường 10 bằng lệnh đối chiếu với tệp phép thử, viết «Thách thức dành cho người phản biện» (ghi thẳng: cờ tính năng mới là cấu hình lưu theo tenant, chưa có mã sản phẩm nào đọc cờ; ô chọn người phụ trách chỉ có người đã xuất hiện trong danh sách phiếu vì chưa có API danh sách thành viên; bộ PostgreSQL đầy đủ lần gần nhất ở `3f627c5`; sổ của lượt 90 do tác tử chỉ đọc đọc thay), rồi đóng `AD-57` ở mức L3 trong lab: phiếu sang lưu trữ phần E, DONE 23 (mẫu `$W/tmp/r86.py` cho lượt thêm trang cuối và đóng). "
    f"Mỗi lần đổi `app/` hay `migrations/`: `auto_runtime_lock.py check` rồi `append --reason` trước khi chạy migrate của lab (lượt {RUN} không đổi tệp Python dưới `app/` hay `migrations/`, fingerprint `{FP12}` giữ nguyên). Giữ quy định review lần thứ {REVIEW_NO}: tối đa {T['field10']} ký tự ở trường 10 và {T['field11']} ký tự ở trường 11 mỗi lượt. "
    f"Không gọn trong một lượt thì dừng ở trạng thái nhất quán và để IN_PROGRESS. Sau AD-57: AD-60, AD-59 (review 8 lần thứ {REVIEW_NO}; đề xuất G-10 chờ chủ dự án); `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. Lần review 8 kế (lần thứ {NEXT_REVIEW_NO}) ở đầu lượt {NEXT_REVIEW_RUN}, lần rà 32 kế ở đầu lượt {NEXT_R32}. "
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). "
    f"Bắt đầu bằng: phiếu `{ITEM}` ở mục 8, `docs/PR16-ONBOARDING.md`, `docs/WEBHOOK-RECEIVER.md`, `$W/tmp/r86.py`. Việc dang: không có mã dở; cây sạch sau commit ghi sổ. ",
    ))
REST = CP[a1:]
SCHEDOLD = re.search(r"Lịch: ứng dụng đã báo trở lại `enabled` \d, `\w+` ở đầu lượt (\d+) \(kết thúc chuỗi 15 lượt 74\.\.88 báo tạm dừng\); tiếp tục kiểm bằng `automation_check\.py` ở đầu lượt (\d+), không tự tạo lịch mới\.", REST)
assert SCHEDOLD and REST.count(MODEL_OLD) == 1, (bool(SCHEDOLD), REST.count(MODEL_OLD))
REST = REST.replace(SCHEDOLD.group(0), (
    f"Lịch: ứng dụng báo `enabled` {EN}, `{ST}` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {N['next_run']}, không tự tạo lịch mới."))
REST = REST.replace(MODEL_OLD, MODEL_NEW)
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST
c.lesson(f"Trước khi viết hành trình duyệt của một màn hình mới, lập bảng nút ↔ route ↔ vai được phép theo mã server rồi vẽ trang và viết kỳ vọng theo bảng ấy: lượt {RUN} chạy hành trình `#/support-ops` {RUNS['journey_runs']} lần trước commit, {RUNS['journey_failed']} lần lỗi ({RUNS['page_failures']} của trang, {RUNS['test_failures']} của phép thử); trang vẽ nút «mở lại» cho `viewer` trong khi server trả 403, và giấu thẻ cờ tính năng với `viewer`/`editor` trong khi server cho hai vai đọc. Cùng lượt: một thay thế toàn cục trong lúc sửa làm hỏng thẻ khác; thay đúng một chuỗi trong đúng một hàm. Lượt {RUN}.")
c.lesson(f"Một phép thử so dấu giờ nguyên (cắt phần thập phân của đồng hồ) với đồng hồ của mã có phần thập phân thì phải ghim đồng hồ của mã: `tests/test_webhooks.py` gửi dấu giờ ngoài cửa sổ đúng một giây nên được nhận 201 thay cho 401 mỗi khi lần kiểm của bộ nhận rơi sang giây kế tiếp (bộ mặc định lượt {RUN}: {FIRST[0]} lỗi ở tệp lượt không chạm). Tái lập biên bằng phép thăm dò ghim đồng hồ, sửa phép thử, chạy lại toàn bộ, ghi cả hai lần chạy; không chạy lại để lấy xanh. Lượt {RUN}.")
print(c.write())
if not DRY:
    facts = {"run": RUN, "at": AT, "day": DAY, "item": ITEM, "code": CODE, "prev": PREV, "lock": LOCKFULL, "calls": CALLS, "app": APPF["app"],
             "counters_before": values, "counters_after": NEW_COUNTERS, "review": N, "default": D, "collected": COLLECTED,
             "journey": {"runs": RUNS, "final": J[13], "page": PAGE, "test": TEST}, "shots": SH, "mutations": {"AD-57 part one": M57A.groups(), "AD-57 part two": M57B.groups(), "AD-58": MUT58},
             "fingerprint": FP12, "fingerprint_count": len(KEYS), "items": {"total": len(items), "done": DONE, "tally": dict(tally)}, "gap": GAP,
             "prev_release": PREV_RELEASE, "grown": GROWN, "caps": CAPS, "files": sorted(FILES), "insertions": ADDED, "lines_read": LINES_READ, "review_facts": RV,
             "default_first": FIRST, "default_second": SECOND, "red_test": RED_TEST, "fix": FIX, "webhooks_lab": WLAB, "probe": PROBE, "tally_delta": tally_delta, "tally_after": len(tally_lines),
             "sheet": {"funcs": FUNCS, "doc_sections": T["doc_sections"]}}
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts-90.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    (W / "logs" / "run-tally.folded").write_text(f"{len(tally_lines)}\n", encoding="utf-8")
    print("closing-facts written")
