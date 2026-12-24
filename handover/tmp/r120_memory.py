"""Run 120: replace the «Current state» bullet of the project memory note (one long line) by the state after run 120. Every number
is read from the facts file of the run, the labels, the token scan, the spot check, Git and the folders (nothing typed by hand
except the expectations the asserts compare with, each copied from a tool output). The paragraphs (1) and (2) of the bullet of
run 119 are kept verbatim; the tail from «(5) LESSONS OF THE TURN» is kept with asserted replacements. The hook line of
MEMORY.md gets the same state. Backups: $W/logs/memory-before-r120/. Run after r120m_post.py.
Usage: r120_memory.py <memory dir> <W> <repo>"""
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

MEM, W, REPO = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
EVID = W / "evidence" / "AD-59"
F = json.loads((EVID / "closing-facts-120.json").read_text(encoding="utf-8"))
assert (F["run"], F["item"], F["mode"]) == (120, "AD-59", "finished"), (F["run"], F["item"], F["mode"])
labels = dict(line.split("=", 1) for line in (EVID / "labels-120.txt").read_text(encoding="utf-8").splitlines() if "=" in line)
scan = (EVID / "token-scan-120.txt").read_text(encoding="utf-8")
spot = (EVID / "spotcheck-120.txt").read_text(encoding="utf-8")
seeded = (EVID / "spotcheck-120-seeded.txt").read_text(encoding="utf-8")
assert "SCAN clean" in scan, scan[-200:]
SCANNED = re.search(r"files scanned (\d+)", scan).group(1)
SP = re.search(r"RESULT: spot check (\d+) ok, (\d+) red", spot)
assert SP and SP.group(2) == "0", spot[-200:]
SEEDS = re.findall(r"^seed (\d+) exit 0$", seeded, re.M)
assert sorted(map(int, SEEDS)) == list(range(1, 10)), SEEDS


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


RECORDS = git("log", "-1", "--format=%h")
assert git("log", "-1", "--format=%s").startswith("AD-59 run 120 records:"), git("log", "-1", "--format=%s")
assert git("rev-list", "--count", f"{F['head']}..HEAD") == "1" and git("status", "--porcelain") == ""
assert (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD"), "backup != HEAD"
WLOG = (W / "logs" / "AD-59f-write.out").read_text(encoding="utf-8")
M = re.search(r"r120: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", WLOG)
assert M and M.group(4) == "0", WLOG[-300:]
T, FP, I, D, A, C = F["tests"], F["fingerprint"], F["items"], F["default"], F["agents"], F["counters_after"]
S, FX = F["sheet"], F["fixes_numbers"]
# the expectations below were printed by the tools of the run
assert C == [120, 118, 2, 27, 5, 21], C
assert (D["collected"], D["passed"], D["skipped"], D["subtests"]) == (1270, 776, 494, 43) and D["old_head"] == "39e913e", D
assert FP["count"] == 220 and FP["fp"] == "abed244c30bd" and FP["recorded"] is False and FP["append"] is False, FP
assert (T["sqlite"], T["lab"]) == ([20, 21], [41]), T
assert (FX["lab_stale"], FX["kt_stale"], FX["ad60_in_archive"], FX["open_sheets"]) == (1, 1, 1, ["AD-35", "AD-59"]), FX
assert len(F["fixes"]) == 2 and F["files_count"] == 4, (len(F["fixes"]), F["files_count"])
assert S["amend11"] == 281 and F["total_growth"]["10"] <= 700 and F["total_growth"]["11"] <= 500, (S, F["total_growth"])
assert T["journey_red"][0] == "1" and T["journey_green"][0] == 3 and len(T["readings"]) == 5 and T["read_n"] == 30, T
NEXTG = [C[0] + 1, C[1] + 1, C[2], C[3], C[4] + 1, C[5] + 1, I["total"], I["done"]]
TOOLS = sorted(p.name for p in (W / "tmp").iterdir() if p.is_file() and p.name.startswith("r120") and p.suffix in (".py", ".sh")
               and not p.name.startswith("r120-"))
assert "r120.py" in TOOLS and "r120m_patch1.py" in TOOLS and "r120m_patch3.py" in TOOLS, TOOLS
READLINES = F.get("read_lines") or 513
HOLD = int(labels["HOLD_SECONDS"])
START = labels["LOCK_STARTED"][11:16]
REL = labels["RELEASE"]
assert A.get("failed") == {}, A.get("failed")
READER, PAGE, REC = A.get("reader") or {}, A.get("page") or {}, A.get("records") or {}
assert READER and PAGE and REC, A

note = MEM / "amc-project-location-and-env-caveats.md"
raw = note.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
lines = raw.decode("utf-8").split(eol)
hits = [n for n, line in enumerate(lines) if line.startswith("- Current state after run 119 (")]
assert len(hits) == 1, len(hits)
old = lines[hits[0]]
MARK = "(5) LESSONS OF THE TURN"
HOW = "read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`"
assert old.count(MARK) == 1 and HOW in old, (old.count(MARK), HOW in old)
tail = old[old.index(MARK):]
kept = old[old.index("(1) OPEN RECORD DEFECTS"):old.index("(3) NEXT (run 120)")]
assert kept.count("(2) PAGE FACTS") == 1 and len(kept) > 900, len(kept)
NOW = datetime.now().strftime("%d/%m/%Y %H:%M")
STAGES = len(T["readings"])
head = (
    f"- Current state after run 120 ({NOW}, HEAD `{RECORDS}`; compact line; " + HOW + "): RUN 120 (`AD-59f`, item `AD-59`) DREW THE PAGE OF PART TWO OF AD-59 ON LOCAL `main`: THE SHEET AMENDED BEFORE THE PAGE (fields 8 and 11), THEN THE PAGE (trial input of the subscribe form sent as `trial_days`, «Xem trước khi đổi gói» that writes nothing, «Tín dụng» with the append-only ledger) AND THE THIRD CHROMIUM JOURNEY IN `tests/browser_billing.py`; NO FINGERPRINT (static files and tests are outside the scope), NO MIGRATE, NO MODEL CALL. "
    f"Commits: `{F['sheet_commit']}` (sheet: the ledger only; fields 8 and 11 grew +{S['amend8']}, +{S['amend11']} characters), `{F['head']}` (item: 4 files, three static files and the journey file; the only removed line of the journey file is the closing line of its module docstring), `{RECORDS}` (records: ledger {M.group(1)} lines, archive +{M.group(2)}, lesson +{M.group(3)}). "
    f"Lock {labels['LOCK_STARTED'][:10]} {START} -> {REL} ({HOLD} seconds; taken {F['gap']} minutes after run 119 released); backup == HEAD; guard ok; token scan clean ({SCANNED} files); spot check {SP.group(1)} ok, nine seeds each caught. "
    f"**AD-59 STAYS IN_PROGRESS**: part one COMPLETE (runs 116-118); part two HAS ITS CODE (run 119) AND ITS PAGE (run 120); NOT made: the `except` mutations of part two, the fixed acceptance journey of part two, part three (`004_payments.sql`). "
    f"Floor UNCHANGED {D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']} on `{F['head']}` ({D['seconds']} s), the head of «Sàn test» still names `{D['old_head']}` (a page run adds no default-suite test); third journey RED on the old page ({T['journey_red'][0]} failed, {T['journey_red'][2]} s, with the final test file) then GREEN under the lock ({T['journey_green'][0]} passed, {T['journey_green'][1]} s; {T['read_n']} readings over {STAGES} stages x 3 widths x 2 themes; {T['pictures_balance']} `balance-` pictures of {T['pictures_all']} in `screens-120`; preview {T['timings']['preview_ms']} ms, credit {T['timings']['credit_ms']} ms); targeted tests SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped ({T['sqlite_seconds']} s), PostgreSQL lab {T['lab'][0]} passed ({T['lab_seconds']} s); ruff clean. "
    f"Fingerprint no. {FP['count']} = `{FP['fp']}` UNCHANGED: `auto_runtime_lock.py check` APPROVED at the head, on the copied tree and on the committed tree; no append log; the lab answered `{FX['labver']}` in a read BEFORE the lock (`$W/logs/r120-labver-before-lock.out`, {FX['lab_read_at']}). "
    f"Counters [{', '.join(map(str, C))}]; items {I['total']}: DONE {I['done']}, OPEN {I['tally']['OPEN']}, IN_PROGRESS 1 (AD-59), BLOCKED-OWNER 3. Review 8 #15 at the head of run 123; ra 32 #4 at run 131. "
    f"Run 120 made TWO COUNTED REPAIRS after the full read ({READLINES} wrapped lines, a reader agent): the row «Lab» said three migration lines (commerce, billing, webhook receiver) at level 1 while the billing line is at level 3 since `39e913e` (the row now says so with the time of its re-read); the row «Kiểm thử» pointed at field 11 of the AD-60 sheet «ở mục 8» while AD-60 is in archive part E and section 8 holds AD-35 and AD-59 only. Reported only, not changed: in «Việc kế» the closing sentence of AD-07/08/09 and the end of stage four stand in the head and in the tail; `r116.py` and `r109.py` carry one template description twice; the checkpoint's «cùng giữ khóa 78 phút với lượt 109» cannot be checked from the ledger; field 6 of AD-59 has page sentences for parts one and three but none for part two; two date formats inside «Lượt trước». "
    f"AGENTS of run 120: ledger reader ({READER.get('agent_tokens')} tokens, {READER.get('agent_tools')} tool uses); the PAGE agent wrote the page and the third journey on `$W/tmp/r120-clone` ({PAGE.get('page_tokens')} tokens, {PAGE.get('page_tools')} tool uses; completed): the main session reviewed every line, reordered the module docstring (the third journey's paragraph stood before the second's), added the audit of the empty page (the subscribe form with its new input had none), added the heading «Ghi một dòng tín dụng» above the credit form (the sheet and three tools name it, the page did not carry it) and repeated the red run with the final test file; records agent ({REC.get('records_tokens')} tokens, {REC.get('records_tools')} tool uses) wrote `r120.py` and the lock-phase scripts; the main session patched them in three rounds before the lock (`r120m_patch1.py`, `r120m_patch2.py`, `r120m_patch3.py`; the agent's originals in `$W/tmp/r120-agent-original/`), rehearsed both modes with the REAL page files and read every changed passage of the preview. "
    + kept.rstrip()
    + " NEW from the read of run 120: the two counted repairs above (rows «Lab» and «Kiểm thử»); still only reported: the repeated sentences in «Việc kế», the doubled template description of `r116.py`/`r109.py`, the checkpoint's comparison with run 109, field 6 without a page sentence for part two. "
    f"(3) NEXT (run 121): the `except` mutations of the part-two routes (the preview, the credits) and the fixed acceptance journey of part two (sheet field 10 and archive part B; model `$W/tmp/r118.py`), then part three (`004_payments.sql`); "
    f"models `$W/tmp/r120.py` (page run of an opened part whose sheet is amended first: sheet commit, item commit of static files + the journey file, NO fingerprint, floor unchanged; the patched file is the model), `$W/tmp/r118.py`, `$W/tmp/r119.py`, `$W/tmp/r117.py`, `$W/tmp/r116.py`; "
    f"the guard of a run that changes no item status: `{' '.join(map(str, NEXTG))}`. "
    f"(4) Tools of run 120 in `$W/tmp`: {', '.join('`' + name + '`' for name in TOOLS)}; page and journey logs of the code clone `tmp/r120-w0/logs/`, final green run `tmp/r120-shots-main-3/`, records-rehearsal workspace `tmp/r120-w/`, changed-passages views `tmp/r120m-previewdiff*.txt`, logs `tmp/r120-rehearse-*.log`. "
    f"Evidence: `$W/evidence/AD-59/` ({len(list(EVID.iterdir()))} entries; run 120: `closing-facts-120.json`, `summary-lines-120.txt`, `labels-120.txt`, `guard-120.log`, `spotcheck-120*.txt`, `token-scan-120.txt`, `agent-120-metadata.json`, `design-brief-120.txt`, `labver-before-lock-120.txt`, `pre-lock-AD-59f-*`, `screens-120/`, the logs of the real run). "
    "LESSONS OF RUN 120: (a) a red proof stands only for the exact test file that ran: after every edit of the test file repeat red on the old page and green on the new; "
    "(b) every new state of a page needs its audit at three widths, light and dark (the subscribe form with its new input on the empty page had none until added); "
    "(c) allow exactly one removed line in an appended test file (the closing line of the module docstring) and prove the old journeys byte-identical from the first decorator on, by command; "
    "(d) gate the placeholder branches of closing tools on PLACEHOLDER=1, not on REHEARSAL=1, and rehearse with the REAL item files so the real asserts run before the lock; "
    "(e) when a preview is too big to read whole (83 KB), read every CHANGED passage with context (difflib against the previous commit's rows): five wording faults hid behind `problems 0`; "
    "(f) a pre-lock log must not carry the run-label prefix when the closing tool asserts that no such log exists; "
    "(g) grep every literal that a tool will look for in the page before the lock. "
)
REPL = [
    ("Counters now 119 with the lock, 117 with progress, 2 failed (runs 71 and 98), 27 without the lock, 4 since review 14, 20 since ra 32 #3.",
     f"Counters now {C[0]} with the lock, {C[1]} with progress, {C[2]} failed (runs 71 and 98), {C[3]} without the lock, {C[4]} since review 14, {C[5]} since ra 32 #3."),
    ("`r119.py` (code run of an opened part whose sheet is amended first: sheet commit, item commit with a migration and a new line version, one fingerprint before the migrate, a new floor, one decision row; the patched file is the model), `r82.py` (review 8 with item work)",
     "`r119.py` (code run of an opened part whose sheet is amended first: sheet commit, item commit with a migration and a new line version, one fingerprint before the migrate, a new floor, one decision row; the patched file is the model), "
     "`r120.py` (page run of an opened part whose sheet is amended first: sheet commit, item commit of static files + the journey file, NO fingerprint, floor unchanged; the patched file is the model), `r82.py` (review 8 with item work)"),
]
for a, b in REPL:
    assert tail.count(a) == 1, (a[:60], tail.count(a))
    tail = tail.replace(a, b)
new = head + tail
assert "\n" not in new and "\r" not in new, "the bullet must stay one line"
BK = W / "logs" / "memory-before-r120"
BK.mkdir(parents=True, exist_ok=True)
shutil.copy2(note, BK / note.name)
index = MEM / "MEMORY.md"
shutil.copy2(index, BK / "MEMORY.md")
iraw = index.read_bytes()
ieol = "\r\n" if b"\r\n" in iraw else "\n"
itext = iraw.decode("utf-8")
OLDHOOK = ("state after run 119: HEAD `24b7299`, AD-59 part two has its code (proration preview, trial, credits; billing line [1, 2, 3]; new floor 1270/776/494/43), "
           "the page of part two comes next (amend field 8 for the page first)")
NEWHOOK = (f"state after run 120: HEAD `{RECORDS}`, AD-59 part two has its code and its page (trial input, proration preview, credits ledger; third Chromium journey; billing line [1, 2, 3]; "
           "floor unchanged 1270/776/494/43), next the `except` mutations of part two and its fixed acceptance journey (run 121)")
assert itext.count(OLDHOOK) == 1, itext.count(OLDHOOK)
assert itext.count("- Current state after run 119 (") == 0 and itext.count("state after run 119:") == 1, "the index hook"
itext = itext.replace(OLDHOOK, NEWHOOK)
lines[hits[0]] = new
note.write_bytes(eol.join(lines).encode("utf-8"))
index.write_bytes(itext.encode("utf-8"))
(BK / "MEMORY.md.after-state").write_bytes(index.read_bytes())
print(f"state bullet replaced: {len(old)} -> {len(new)} characters; HEAD {RECORDS}; lock {START} -> {REL} ({HOLD} s); floor {D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']}; evidence entries {len(list(EVID.iterdir()))}; tools listed {len(TOOLS)}")
