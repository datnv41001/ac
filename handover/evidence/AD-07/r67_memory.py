"""Run 67, the memory note. (1) One new compact state bullet replaces the bullet of run 66. (2) Lines that record finished
work are removed: the state bullets labelled superseded, the order lines of runs that are over, the «DONE in run» notes;
their content lives in the archive of the repo. The per-run notes and lessons of runs 3 to 59 stay. (3) One order bullet.
(4) The index pointer moves to run 67. Numbers come from the closing facts, the ledger rows, the labels file and Git.
Usage: r67_memory.py <memory dir> <W> <evidence json> <ledger> <labels file> <records commit> <docs commit> <code commit> [--write]"""
import json
import re
import subprocess
import sys
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
FACTS = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
LEDGER = Path(sys.argv[4]).read_text(encoding="utf-8")
LABELS = dict(line.split("=", 1) for line in Path(sys.argv[5]).read_text(encoding="utf-8").split("\n") if "=" in line)
HEAD, DOCS, CODE = sys.argv[6], sys.argv[7], sys.argv[8]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
note, index = NOTE.read_bytes(), INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index, "a memory file holds CR"
lines = note.decode("utf-8").split("\n")
current = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 66 ("), current


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-4", "--format=%h").split()
backup = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7]
assert last == [HEAD, DOCS, CODE, "77d87e0"] and HEAD == backup and len(set(last)) == 4 and FACTS["head"] == CODE, (last, HEAD, backup, DOCS, CODE)
AHEAD = int(git("rev-list", "--count", "origin/main..HEAD"))


def counter(label):
    return int(re.search(r"^\| " + re.escape(label) + r" \| (\d+) \|", LEDGER, re.M).group(1))


COUNTS = (counter("Lượt đã lấy khóa, tính dồn"), counter("Lượt BUSY hoặc BLOCKED: không có khóa"), counter("Lượt có tiến triển từ review 8 gần nhất"),
          counter("Lượt có tiến triển từ lần rà 32 gần nhất"))
assert COUNTS == (67, 12, 1, 2), COUNTS
items = re.search(r"\| Hạng mục của vòng tự động \| (\d+) hạng mục .*DONE (\d+), OPEN (\d+), IN_PROGRESS (\d+), BLOCKED (\d+) ", LEDGER)
ITEMS = tuple(int(value) for value in items.groups())
assert ITEMS == (58, 17, 38, 0, 3), ITEMS
assert "| AD-07 |" in LEDGER and re.search(r"^\| AD-07 \|.*\| DONE \|$", LEDGER, re.M)
schedule = next(line for line in LEDGER.split("\n") if line.startswith("| Lịch |"))
review_no, review_run = (int(value) for value in re.search(r"lần thứ (\d+) mở ở lượt (\d+); lần rà 32", schedule).groups())
next_r32 = int(re.search(r"lần kế ở đầu lượt (\d+)", schedule).group(1))
assert (review_no, review_run, next_r32) == (COUNTS[2] + 8, COUNTS[0] + 7, COUNTS[0] + 30), (review_no, review_run, next_r32)
D, B, FP, UI = FACTS["default"], FACTS["journey"], FACTS["fingerprint"], FACTS["ui"]
assert (D["failed"], D["exit"], B["exit"], UI["readings"]) == (0, 0, 0, 24) and (D["passed"], D["skipped"], B["passed"]) == (703, 412, 2)
assert (LABELS["DAY"], LABELS["STARTED"], LABELS["AT"], LABELS["RELEASE"]) and HEAD not in (DOCS, CODE)
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-07b-lock.txt").read_text(encoding="utf-8")).group(1)
assert STARTED_FULL[:5] == LABELS["STARTED"], (STARTED_FULL, LABELS["STARTED"])

STATE = (
    f"- Current state after run 67 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"lock of run 67 (`AD-07b`, item `AD-07`) taken {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']}; commits `{CODE}` (statement-of-work page in the workspace, its Chromium journey, "
    f"two module status lines), `{DOCS}` (the two module docs at closing: level, what is not done) and `{HEAD}` (records); local `main` only, nothing pushed ({AHEAD} ahead of origin/main). "
    "AD-07 (AGY-03 Commercial in the sandbox) is DONE at L3 in the lab, closed in the run that built its page (all six stage criteria had evidence; decision in archive part B): its sheet is in archive part E with "
    "«Kết quả» and «Thách thức dành cho người phản biện». Two sandbox modules are closed (AD-06 and AD-07); two remain: AD-08, AD-09. "
    f"Default suite on `{CODE}`: {D['passed']} passed, {D['skipped']} skipped, 0 failed, {D['subtests']} subtests; both Chromium journeys (commercial and support desk) pass on the committed tree; runtime fingerprint "
    f"`{FP}` APPROVED and unchanged ({FACTS['fingerprints']} fingerprints; static files do not move it). "
    f"NEXT: run {COUNTS[0] + 1} (lock item `AD-08`, no review at its head) opens AD-08 (SAA-05 Subscription & Billing in the sandbox, no payment provider; acceptance signal «Đổi gói và hủy. Đối chiếu entitlement theo kỳ trước "
    "khi cấp việc», WF-24): the 15-field sheet in ledger section 8 committed before any code, the inventory of the module's existing code by script, the six stage criteria of section 9; if data, API and tests are green, the page "
    "and the closing may follow in the next run or the same one. Templates: `$W/tmp/r66_brief.py` and `$W/tmp/r66.py` (opening a module), `$W/tmp/r67.py` (page + journey + closing), `$W/tmp/r64.py` (page only), "
    "`tests/browser_commercial.py` (a journey for two roles), `$W/tmp/r67_docs.py` (module status lines). BEFORE THE FIRST LAB RUN of a new module, as commands not intentions (three rules were missed in run 66): record the runtime "
    "fingerprint (`auto_runtime_lock.py check` then `append --reason`) BEFORE `auto_lab.py migrate`; pin every new mutating route with an identifier field in its body in `tests/test_body_identifier_inventory.py` and run that "
    "test alone; never lock a parent row with `SELECT … FOR UPDATE` on a client-contact write path. In the page: give the workspace section the column `minmax(0,1fr)` and track minimums `min(…,100%)`, or a grid form widens the "
    f"page at 390 px; measure every screen a user acts from, not only one role's. Then AD-09 (MKT-14 PR & Influence), then AD-56; the full PostgreSQL suite runs again only at the end of the stage; the next eight-run review opens at the head of run {review_run}, "
    f"the next 32-run review at the head of run {next_r32}. "
    "Owner decisions still open for AGY-03: who may sign on the agency side; the fields a statement of work needs to be legally valid; tax and currency. For SAA-09: the SLA level committed per plan; who confirms recovery conditions in a one-staff tenant. "
    "Still open for the owner: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8, G-9; AD-53 needs Linux; AD-44 keeps the three historical-revision tests red. "
    "Housekeeping owed: the AD-05 hash list names six shared tools absent from `$W/evidence/AD-05/`; the fingerprint table of archive part D stopped at its seventh row (later fingerprints are in the measure rows); parts of AGY-03 outside its acceptance "
    "signal (proposal, catalog, quote, order, contract, appendix, invoices, tax, notifications when a revision changes) need their own item when that work starts. "
    "Known ledger inconsistencies (reported, not fixed): «Blocker | Không» against open rows in the section-11 table; AD-51 and AD-52 OPEN though they wait for the owner; AD-36 close time 00:11 against 00:10; archive part B mixes dd/mm/yyyy and ISO dates. "
    "Standing hazards: never leave `env` alone on a line, release the lock only with the run's own token and never end a turn with it held, no `python3`, derive counters by script, no model calls unless a budget is written first"
)
HISTORY = ("- History kept below: the per-run notes and lessons of runs 3 to 59 (read only when a task needs them). Orders of past runs, «DONE in run» notes and the state bullets labelled "
           "superseded were removed after run 67 (they are in the archive of the repo; the copy before the removal is `$W/logs/memory-before-r67/`). Remaining compaction: drop the lines of a run "
           "once its lessons are confirmed in `docs/AMC-AUTO-DEV-LESSONS.md` or in a feedback memory.")
ORDER = (f"- Next run order written in the ledger after run 67: run {COUNTS[0] + 1} (lock item `AD-08`, no review at its head) opens AD-08 (SAA-05 Subscription & Billing in the sandbox, no payment provider): the 15-field sheet in ledger section 8 "
         "committed before any code, the inventory of the module's existing code by script, the six stage criteria of section 9; then AD-09 (MKT-14), then AD-56; the full PostgreSQL suite runs again only at the end of the stage; "
         f"the next eight-run review opens at the head of run {review_run}, the next 32-run review at the head of run {next_r32}")
DROP = ("- Superseded detail kept from the state after run ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ")
removed = [line for line in lines if line.startswith(DROP)]
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 66 (")]
assert len(at) == 1, at
new_lines = kept[:at[0]] + [STATE, HISTORY, ORDER] + kept[at[0] + 1:]
text = "\n".join(new_lines)
assert text.count("\n- Current state after run ") == 1 and text.count("\n- Next run order written in the ledger ") == 1 and not any(line.startswith(DROP) for line in new_lines if line != ORDER)
assert f"taken {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']}" in STATE and "{'" not in STATE and " or … " not in STATE
itext = index.decode("utf-8")
amc = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(amc) == 1, amc
line = itext.split("\n")[amc[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
assert "state after run 66 (2026-12-13 09:19, HEAD `77d87e0`)" in line[start:end], line[start:end][:140]
POINTER = (
    f" state after run 67 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`): AD-07 (AGY-03 Commercial in the sandbox) DONE at L3 in the lab in the run that built its page (sheet in archive part E); two sandbox modules remain; "
    f"run {COUNTS[0] + 1} (lock item `AD-08`) opens AD-08 (SAA-05 Subscription & Billing, no payment provider) with a 15-field sheet before any code, then AD-09, then AD-56; the next eight-run review opens at run {review_run}, the next 32-run review "
    f"at run {next_r32}; counters {COUNTS[0]} productive, {COUNTS[1]} without lock, {COUNTS[2]} since review 8, {COUNTS[3]} since review 32; "
    "before the first lab run of a new module: record the runtime fingerprint BEFORE `auto_lab.py migrate`, pin new routes with a body identifier and run the inventory test alone, no parent-row lock on a client write path; "
    f"items {ITEMS[0]}, DONE {ITEMS[1]} "
)
new_line = line[:start] + POINTER + line[end:]
itext = itext.replace(line, new_line, 1)
assert itext.count("«state»") == itext.count("«/state»") == 1 and f"state after run 67 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext
assert itext.count("\n") == index.decode("utf-8").count("\n")
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
print(f"{'written' if WRITE else 'dry'} | removed {len(removed)} lines ({sum(len(l) for l in removed)} chars) of {len(lines)}; note {len(note)} -> {len(text.encode('utf-8'))} bytes, "
      f"{len(new_lines)} lines | state {len(STATE)} chars at line {at[0] + 1} | order {len(ORDER)} chars | pointer {len(POINTER)} chars | index {len(index)} -> {len(itext.encode('utf-8'))} bytes")
