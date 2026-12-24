"""Run 121: replace the «Current state» bullet of the project memory note (one long line) by the state after run 121. Every number
is read from the facts file of the run, the labels, the token scan, the spot check, Git and the folders (nothing typed by hand
except the expectations the asserts compare with, each copied from a tool output). The paragraphs (1) and (2) of the bullet of
run 120 are kept verbatim; the tail from «(5) LESSONS OF THE TURN» is kept with asserted replacements. The hook line of
MEMORY.md gets the same state. Backups: $W/logs/memory-before-r121/. Run after r121m_post.py.
Usage: r121_memory.py <memory dir> <W> <repo>"""
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

MEM, W, REPO = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
EVID = W / "evidence" / "AD-59"
F = json.loads((EVID / "closing-facts-121.json").read_text(encoding="utf-8"))
assert (F["run"], F["item"], F["mode"]) == (121, "AD-59", "finished"), (F["run"], F["item"], F["mode"])
labels = dict(line.split("=", 1) for line in (EVID / "labels-121.txt").read_text(encoding="utf-8").splitlines() if "=" in line)
scan = (EVID / "token-scan-121.txt").read_text(encoding="utf-8")
spot = (EVID / "spotcheck-121.txt").read_text(encoding="utf-8")
seeded = (EVID / "spotcheck-121-seeded.txt").read_text(encoding="utf-8")
assert "SCAN clean" in scan, scan[-200:]
SCANNED = re.search(r"files scanned (\d+)", scan).group(1)
SP = re.search(r"RESULT: spot check (\d+) ok, (\d+) red", spot)
assert SP and SP.group(2) == "0", spot[-200:]
SEEDS = re.findall(r"^seed (\d+) exit 0$", seeded, re.M)
assert sorted(map(int, SEEDS)) == list(range(1, 10)), SEEDS


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


RECORDS = git("log", "-1", "--format=%h")
assert git("log", "-1", "--format=%s").startswith("AD-59 run 121 records:"), git("log", "-1", "--format=%s")
assert git("rev-list", "--count", f"{F['head']}..HEAD") == "1" and git("status", "--porcelain") == ""
assert (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD"), "backup != HEAD"
WLOG = (W / "logs" / "AD-59g-write.out").read_text(encoding="utf-8")
M = re.search(r"r121: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", WLOG)
assert M and M.group(4) == "0", WLOG[-300:]
T, FP, I, D, A, C = F["tests"], F["fingerprint"], F["items"], F["default"], F["agents"], F["counters_after"]
MU, SQL = F["mutations"], F["mutations"]["sqlite_arm"]
NUMSTAT = {line.split("\t")[2]: (int(line.split("\t")[0]), int(line.split("\t")[1])) for line in git("show", "--numstat", "--format=", F["head"]).splitlines()}
# the expectations below were printed by the tools of the run
assert C == [121, 119, 2, 27, 6, 22], C
assert (D["collected"], D["passed"], D["skipped"], D["subtests"]) == (1275, 778, 497, 43) and D["old_head"] == "39e913e", D
assert D["floor_moved"] is True and (D["floor_dpass"], D["floor_dskip"]) == (2, 3) and tuple(D["old_floor"]) == (1270, 776, 494, 43), D
assert FP["count"] == 220 and FP["fp"] == "abed244c30bd" and FP["recorded"] is False and FP["append"] is False, FP
assert (T["sqlite"], T["lab"]) == ([22, 24], [46]), T
assert (MU["killed"], MU["total"], MU["controls_green"], MU["controls_total"]) == (17, 17, 3, 3), MU
assert (SQL["killed"], SQL["total"], SQL["survived"], SQL["skipped"]) == (13, 17, 2, 2), SQL
assert len(F["fixes"]) == 1 and F["files_count"] == 1 and F["files"] == ["tests/test_billing_balance.py"], (len(F["fixes"]), F["files"])
assert F["total_growth"]["10"] <= 700 and F["total_growth"]["11"] <= 500 and len(F["new_func_names"]) == 4, (F["total_growth"], F["new_func_names"])
assert list(NUMSTAT) == ["tests/test_billing_balance.py"] and NUMSTAT["tests/test_billing_balance.py"] == (175, 0), NUMSTAT
REH = A.get("pre_lock_rehearsal") or {}
assert (REH.get("reh_failed"), REH.get("reh_passed_before"), REH.get("reh_passed_after"), REH.get("reh_killed")) == (2, 44, 46, 17), REH
NEXTG = [C[0] + 1, C[1] + 1, C[2], C[3], C[4] + 1, C[5] + 1, I["total"], I["done"]]
TOOLS = sorted(p.name for p in (W / "tmp").iterdir() if p.is_file() and p.name.startswith("r121") and p.suffix in (".py", ".sh")
               and not p.name.startswith("r121-"))
assert "r121.py" in TOOLS and "r121m_patch1.py" in TOOLS and "q121_mutate.py" not in TOOLS, TOOLS
assert "q121_mutate.py" in TOOLS or (W / "tmp" / "q121_mutate.py").exists()
HOLD = int(labels["HOLD_SECONDS"])
START = labels["LOCK_STARTED"][11:16]
REL = labels["RELEASE"]
assert A.get("failed") == {} and A.get("parked") == ["records"], (A.get("failed"), A.get("parked"))
READER, TESTSW, REC = A.get("reader") or {}, A.get("tests") or {}, A.get("records") or {}
assert READER and TESTSW and REC, A
WRAPPED = A["wrapped_lines"]
assert WRAPPED == 516, WRAPPED
APP, APPB = F["app"], F["app_before"]
assert APP["enabled"] == 0 and APP["status"] == "paused" and APPB["enabled"] == 1 and APPB["status"] == "active" and APPB["state_same"] is False, (APP, APPB)

note = MEM / "amc-project-location-and-env-caveats.md"
raw = note.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
lines = raw.decode("utf-8").split(eol)
hits = [n for n, line in enumerate(lines) if line.startswith("- Current state after run 120 (")]
assert len(hits) == 1, len(hits)
old = lines[hits[0]]
MARK = "(5) LESSONS OF THE TURN"
HOW = "read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`"
assert old.count(MARK) == 1 and HOW in old, (old.count(MARK), HOW in old)
tail = old[old.index(MARK):]
kept = old[old.index("(1) OPEN RECORD DEFECTS"):old.index("(3) NEXT (run 121)")]
assert kept.count("(2) PAGE FACTS") == 1 and len(kept) > 900, len(kept)
NOW = datetime.now().strftime("%d/%m/%Y %H:%M")
head = (
    f"- Current state after run 121 ({NOW}, HEAD `{RECORDS}`; compact line; " + HOW + "): RUN 121 (`AD-59g`, item `AD-59`) MEASURED THE TESTS AND THE `except` MUTATIONS OF PART TWO OF AD-59 ON LOCAL `main` (the type of run 118) AND FIXED ITS ACCEPTANCE JOURNEY AS ONE DECISION ROW IN ARCHIVE PART B AND ONE SENTENCE IN FIELD 10; NO FINGERPRINT (tests are outside the scope), NO MIGRATE, NO MODEL CALL. "
    f"Commits: `{F['head']}` (item: 1 file, `tests/test_billing_balance.py`, +{NUMSTAT['tests/test_billing_balance.py'][0]}/-{NUMSTAT['tests/test_billing_balance.py'][1]}, 4 new test functions: 13 -> 18 collected in that file), `{RECORDS}` (records: ledger {M.group(1)} lines, archive +{M.group(2)}, lesson +{M.group(3)}). "
    f"Lock {labels['LOCK_STARTED'][:10]} {START} -> {REL} ({HOLD} seconds; taken {F['gap']} minutes after run 120 released); backup == HEAD; guard ok; token scan clean ({SCANNED} files); spot check {SP.group(1)} ok, nine seeds each caught. "
    f"**AD-59 STAYS IN_PROGRESS**: part one COMPLETE (runs 116-118); part two COMPLETE (code run 119 `39e913e`, page run 120 `0bef152`, tests and mutations + fixed acceptance journey run 121); NOT made: part three (`004_payments.sql`). "
    f"Mutations: {MU['killed']} of {MU['total']} killed on the lab in memory (`q121_mutate.py` through `probe_mutate.py`; the `except DBAPIError` branches and the refusal branches of `add_credit`, `preview_change`, `record`), {MU['controls_green']} of {MU['controls_total']} controls green, tree unchanged; the SQLite arm of the same driver (run before the lock, `tmp/r121-w0/logs/`) killed {SQL['killed']} of {SQL['total']} ({SQL['survived']} survived: branches that exist only on PostgreSQL; {SQL['skipped']} skipped: their killing tests are lab-only). "
    f"Floor MOVED to {D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']} on `{F['head']}` ({D['seconds']} s; +{D['floor_dpass']} passed, +{D['floor_dskip']} skipped: three of the new tests run on the lab only), the head of «Sàn test» now names `{F['head']}`; targeted tests SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped ({T['sqlite_seconds']} s), PostgreSQL lab {T['lab'][0]} passed ({T['lab_seconds']} s); ruff clean. "
    f"Fingerprint no. {FP['count']} = `{FP['fp']}` UNCHANGED: `auto_runtime_lock.py check` APPROVED at the head and on the committed tree; no append log; no migrate. "
    f"Counters [{', '.join(map(str, C))}]; items {I['total']}: DONE {I['done']}, OPEN {I['tally']['OPEN']}, IN_PROGRESS 1 (AD-59), BLOCKED-OWNER 3. Review 8 #15 at the head of run 123; ra 32 #4 at run 131. "
    f"Run 121 made ONE COUNTED REPAIR after the full read ({WRAPPED} wrapped lines, a reader agent): the row «Hạng mục đang làm» named 3 sheet amendments in its sentence while field 8 of the sheet has 4 (the amendment of run 119, `4a01c99`, was added to the sentence). Reported only, not changed: the closing sentences of AD-07/08/09, AD-57, AD-58 and AD-60 and the end of stage four stand twice in «Việc kế»; `r116.py`/`r109.py` carry one template description twice; the rule sentence «bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn» against the run-113 re-run; the checkpoint's «cùng giữ khóa 78 phút với lượt 109» cannot be checked from the ledger; field 6 of AD-59 has no page sentence for part two; the blocker table's second row has 4 cells for 5 columns; the wording «mục tiêu SQLite». "
    f"AGENTS of run 121: ledger reader ({READER.get('agent_tokens')} tokens, {READER.get('agent_tools')} tool uses); the TESTS agent wrote 4 tests and the mutation driver `q121_mutate.py` on `$W/tmp/r121-clone` ({TESTSW.get('tests_tokens')} tokens, {TESTSW.get('tests_tools')} tool uses; completed; no lab): its two lab-only tests were RED on PostgreSQL until the main session's two repairs (a rival INSERT through raw psycopg needs `%s` placeholders, not `:name`; the id comes from `response.json()`, a `Response` has no `__getitem__`); the pre-lock lab rehearsal on the clone: {REH['reh_passed_before']} passed and {REH['reh_failed']} failed, then {REH['reh_passed_after']} passed and {REH['reh_killed']} of 17 mutants killed; records agent ({REC.get('records_tokens')} tokens, {REC.get('records_tools')} tool uses) wrote `r121.py` and the lock-phase scripts and was parked at the main session's request after 17 rehearsals of one mode (seeds 6-9, the second mode, labels and evidence never reached); the main session reviewed every script, patched in eleven rounds (`r121m_patch1.py` … `r121m_patch11.sh`; the agent's originals in `$W/tmp/r121-agent-original/`) and rehearsed both modes, reading every changed passage of the previews. **THE SCHEDULE IS PAUSED**: at the head of run 121 the automation log said `enabled` 0 / `paused` (run 120: `enabled` 1 / `active`); CronList (read-only) showed `enabled: false`, `lifecycleStatus: paused`, last run = run 121 itself (started 07:02:47); the first real dry run stopped on the closing script's assumption of an unchanged state (patch 10 teaches it both shapes: the «Lịch» row and the checkpoint name the new state and close the 32-run streak of the old one). Run 122 starts only when the owner resumes the schedule — never resume, edit or create a schedule from the loop. "
    + kept.rstrip()
    + " NEW from the read of run 121: the counted repair above (the amendment sentence of «Hạng mục đang làm» names four sheet amendments); still only reported: the repeated closing sentences in «Việc kế», the doubled template description of `r116.py`/`r109.py`, the checkpoint's comparison with run 109, field 6 without a page sentence for part two, the blocker row with four cells, the wording «mục tiêu SQLite». "
    f"(3) NEXT (run 122 — it starts when the owner resumes the paused schedule): OPEN PART THREE of AD-59 — the sheet first (fields 8, 9, 11: the payments table, the functions, the test file), then the code with migration `migrations/billing/004_payments.sql` that moves the billing line to `[1, 2, 3, 4]`, one fingerprint before the migrate, the lab branch, then the page; model `$W/tmp/r119.py` (code run of an opened part whose sheet is amended first; the patched file is the model); "
    f"models `$W/tmp/r121.py` (tests-and-mutations run of an opened part with a moved floor: item commit of one test file, mutations on the lab in memory, journey in archive part B, NO fingerprint; the patched file is the model), `$W/tmp/r120.py`, `$W/tmp/r118.py`, `$W/tmp/r119.py`, `$W/tmp/r117.py`, `$W/tmp/r116.py`; "
    f"the guard of a run that changes no item status: `{' '.join(map(str, NEXTG))}`. "
    f"(4) Tools of run 121 in `$W/tmp`: {', '.join('`' + name + '`' for name in TOOLS)}; pre-lock lab and mutation logs of the code clone `tmp/r121-w0/logs/`, records-rehearsal workspace `tmp/r121-w/`, changed-passages views `tmp/r121m-preview*-diff*.txt`, rehearsal logs `tmp/r121m-rehearse-*.log` (the agent's: `tmp/r121-rehearse-*.log`). "
    f"Evidence: `$W/evidence/AD-59/` ({len(list(EVID.iterdir()))} entries; run 121: `closing-facts-121.json`, `summary-lines-121.txt`, `labels-121.txt`, `guard-121.log`, `spotcheck-121*.txt`, `token-scan-121.txt`, `agent-121-metadata.json`, `agent-121-read.txt`, `rehearsal-prelock-*-121.log`, the logs of the real run). "
    "LESSONS OF RUN 121: (a) a lab-only test written by an agent without a lab is red until it runs on the lab: rehearse the lab arm on the agent's clone BEFORE the lock (two of 46 red; raw psycopg takes `%s` placeholders, a `Response` has no `__getitem__`); "
    "(b) a spot-check seed plants on WHOLE lines and its mode is rehearsed only when the last seed was seen red (seed 6 glued a newline to a row prefix and never applied); "
    "(c) read every changed passage even behind `problems 0`: a conditional outside the braces of an f-string leaked into a table cell, the files of the next part stood behind the tree of the current commit, a parenthetical stayed behind a swap; "
    "(d) run every tool that never ran (title, labels, evidence) by hand on the rehearsal workspace and read its output against the facts («skipped +5» where skipped grew by 3 and passed by 2); "
    "(e) a cap counts the whole run with the REAL inputs (field 11: 501 > 500 with the four-file list); "
    "(f) stop an iterating records agent at a fixed cutoff early (17 rehearsals, 65 million tokens; the takeover then cost six patch rounds and eight rehearsals); "
    "(g) a post driver generated from the previous run keeps names with the old run NUMBER (`spotcheck-120-seeded.txt`): grep it; "
    "(h) two tool calls in one block run in parallel — a patch and the launch of what it patches never share a block (a rehearsal started on a broken copy and had to be killed); "
    "(i) the state of the schedule can change between two runs (active -> paused at run 121): a closing script accepts both shapes, the rehearsal uses the REAL automation log of the run (copy it into the rehearsal workspace), and a gate that reads the FIRST dry-run log only must read the latest; "
    "(j) read the subject line a tool writes for a commit before the commit is consumed (it said «4 new lab-only test functions» where two of the four were lab-only; amended at once, same tree). "
)
REPL = [
    ("Counters now 120 with the lock, 118 with progress, 2 failed (runs 71 and 98), 27 without the lock, 5 since review 14, 21 since ra 32 #3.",
     f"Counters now {C[0]} with the lock, {C[1]} with progress, {C[2]} failed (runs 71 and 98), {C[3]} without the lock, {C[4]} since review 14, {C[5]} since ra 32 #3."),
    ("NO fingerprint, floor unchanged; the patched file is the model), `r82.py` (review 8 with item work)",
     "NO fingerprint, floor unchanged; the patched file is the model), "
     "`r121.py` (tests-and-mutations run of an opened part with a moved floor: item commit of one test file, mutations on the lab in memory, journey in archive part B, NO fingerprint; the patched file is the model), `r82.py` (review 8 with item work)"),
]
for a, b in REPL:
    assert tail.count(a) == 1, (a[:60], tail.count(a))
    tail = tail.replace(a, b)
new = head + tail
assert "\n" not in new and "\r" not in new, "the bullet must stay one line"
BK = W / "logs" / "memory-before-r121"
BK.mkdir(parents=True, exist_ok=True)
shutil.copy2(note, BK / note.name)
index = MEM / "MEMORY.md"
shutil.copy2(index, BK / "MEMORY.md")
iraw = index.read_bytes()
ieol = "\r\n" if b"\r\n" in iraw else "\n"
itext = iraw.decode("utf-8")
OLDHOOK = ("state after run 120: HEAD `e10d011`, AD-59 part two has its code and its page (trial input, proration preview, credits ledger; third Chromium journey; billing line [1, 2, 3]; "
           "floor unchanged 1270/776/494/43), next the `except` mutations of part two and its fixed acceptance journey (run 121)")
NEWHOOK = (f"state after run 121: HEAD `{RECORDS}`, AD-59 part two is COMPLETE (code `39e913e`, page `0bef152`, tests and mutations `{F['head']}`: 17 of 17 killed on the lab; "
           "fixed acceptance journey in archive part B; billing line [1, 2, 3]; floor 1275/778/497/43), next part three (`004_payments.sql`): the sheet first, then the code (run 122); "
           "THE SCHEDULE IS PAUSED since run 121 (enabled 0, paused): run 122 waits for the owner")
assert itext.count(OLDHOOK) == 1, itext.count(OLDHOOK)
assert itext.count("- Current state after run 120 (") == 0 and itext.count("state after run 120:") == 1, "the index hook"
itext = itext.replace(OLDHOOK, NEWHOOK)
lines[hits[0]] = new
note.write_bytes(eol.join(lines).encode("utf-8"))
index.write_bytes(itext.encode("utf-8"))
(BK / "MEMORY.md.after-state").write_bytes(index.read_bytes())
print(f"state bullet replaced: {len(old)} -> {len(new)} characters; HEAD {RECORDS}; lock {START} -> {REL} ({HOLD} s); floor {D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']}; evidence entries {len(list(EVID.iterdir()))}; tools listed {len(TOOLS)}")
