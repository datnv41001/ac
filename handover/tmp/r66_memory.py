"""Run 66, the memory note. (1) One new compact state bullet replaces the bullet of run 65. (2) Lines that record finished
work are removed: the state bullets labelled superseded, the order lines of runs that are over, the «DONE in run» notes;
their content lives in the archive of the repo. The per-run notes and lessons of runs 3 to 59 stay. (3) One order bullet.
(4) The index pointer moves to run 66. Numbers come from the closing facts, the ledger rows, the labels file and Git.
Usage: r66_memory.py <memory dir> <W> <evidence json> <ledger> <labels file> <records commit> [--write]"""
import json
import re
import subprocess
import sys
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
FACTS = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
LEDGER = Path(sys.argv[4]).read_text(encoding="utf-8")
LABELS = dict(line.split("=", 1) for line in Path(sys.argv[5]).read_text(encoding="utf-8").split("\n") if "=" in line)
HEAD = sys.argv[6]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
note, index = NOTE.read_bytes(), INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index, "a memory file holds CR"
lines = note.decode("utf-8").split("\n")
current = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 65 ("), current


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-4", "--format=%h").split()
backup = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7]
assert last == [HEAD, "060b128", "d75599b", "434c5b9"] and HEAD == backup and len(set(last)) == 4, (last, HEAD, backup)
assert (FACTS["head"], FACTS["code"] if "code" in FACTS else "060b128") == ("060b128", "060b128"), FACTS["head"]
AHEAD = int(git("rev-list", "--count", "origin/main..HEAD"))


def counter(label):
    return int(re.search(r"^\| " + re.escape(label) + r" \| (\d+) \|", LEDGER, re.M).group(1))


COUNTS = (counter("Lượt đã lấy khóa, tính dồn"), counter("Lượt BUSY hoặc BLOCKED: không có khóa"), counter("Lượt có tiến triển từ review 8 gần nhất"),
          counter("Lượt có tiến triển từ lần rà 32 gần nhất"))
assert COUNTS == (66, 12, 0, 1), COUNTS
items = re.search(r"\| Hạng mục của vòng tự động \| (\d+) hạng mục .*DONE (\d+), OPEN (\d+), IN_PROGRESS (\d+), BLOCKED (\d+) ", LEDGER)
ITEMS = tuple(int(value) for value in items.groups())
assert ITEMS == (58, 16, 38, 1, 3), ITEMS
schedule = next(line for line in LEDGER.split("\n") if line.startswith("| Lịch |"))
review_no, review_run = (int(value) for value in re.search(r"lần thứ (\d+) mở ở lượt (\d+); lần rà 32", schedule).groups())
next_r32 = int(re.search(r"lần kế ở đầu lượt (\d+)", schedule).group(1))
assert (review_no, review_run, next_r32) == (COUNTS[2] + 9, COUNTS[0] + 8, COUNTS[0] + 31), (review_no, review_run, next_r32)
D, LAB, FP, M, RED = FACTS["default"], FACTS["lab"], FACTS["fingerprint"], FACTS["mutation"]["mutation"], FACTS["default_first"]
F = json.loads((W / "evidence" / "AD-07" / "review8-8-facts.json").read_text(encoding="utf-8"))
assert (F["run_rows_window"], F["minutes_total"], F["commits_since"], F["commit_kinds"]["product code"]) == (8, 265, 20, 3)
assert (D["failed"], D["exit"], LAB["exit"], M["failed"], RED["failed"]) == (0, 0, 0, 1, 1), (D["exit"], LAB["exit"], M["failed"], RED["failed"])
assert (D["passed"], D["skipped"], LAB["passed"], FP["fingerprints"]) == (703, 412, 18, 189) and RED["failed"] == 1
assert (LABELS["DAY"], LABELS["STARTED"], LABELS["AT"], LABELS["RELEASE"]) and HEAD != FACTS["head"]
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-07a-lock.txt").read_text(encoding="utf-8")).group(1)
assert STARTED_FULL[:5] == LABELS["STARTED"], (STARTED_FULL, LABELS["STARTED"])

STATE = (
    f"- Current state after run 66 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"lock of run 66 (`AD-07a`, item `AD-07`) taken {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']}; commits `{last[3]}` (the 15-field sheet of AD-07 committed before any code), "
    f"`{last[2]}` (commercial module of AGY-03 in the sandbox: 3 tables with 7 row policies in one module migration, 5 API operations, startup fence, audit events, tests, two module docs), "
    f"`{last[1]}` (the create route pinned in `tests/test_body_identifier_inventory.py` plus an explicit row-3 sweep test) and `{HEAD}` (records); local `main` only, nothing pushed ({AHEAD} ahead of origin/main). "
    "AD-07 (AGY-03 Commercial in the sandbox) is IN_PROGRESS: data and API exist (a statement of work with numbered revisions; only a client contact signs, by revision number and digest; only the current revision can be "
    f"signed; in force is computed when read); tests green on SQLite and on the PostgreSQL lab; NO page, no browser journey, not yet reviewed against the six stage criteria, not closed. "
    f"The eighth eight-run review is written (archive part A: {F['run_rows_window']} runs {F['minutes_total']} minutes, {F['commits_since']} commits, {F['commit_kinds']['product code']} touching product code; way of working from now: each remaining "
    "module of the stage in three runs: open with sheet + data + API; page with a journey; six criteria then close). "
    f"Default suite on `{FACTS['head']}`: {D['passed']} passed, {D['skipped']} skipped, 0 failed, {D['subtests']} subtests (the first run on `{last[2]}` was red on the pinned inventory: the route was not pinned); "
    f"`tests/test_commercial.py` and `tests/test_support_desk.py` on the PostgreSQL lab: {LAB['passed']} passed; runtime fingerprint `{FP['fp_short']}` APPROVED ({FP['fingerprints']} fingerprints). "
    f"NEXT: run {COUNTS[0] + 1} (lock item `AD-07`; no review at its head) builds the page of the commercial module (SOW page for staff: create, revise, read the revisions and sign-offs; for client contacts: read the current "
    "revision and sign by its number and digest; Chromium journey at 1440, 820 and 390 px, light and dark, keyboard only; import the `client` fixture of `tests/browser_c3_content_gate.py`; templates `$W/tmp/r64.py` and the "
    "support desk page in `app/static`), then the six-criteria review and the closing of AD-07 (template `$W/tmp/r65.py`: sheet to archive part E with «Kết quả» and «Thách thức dành cho người phản biện»), then AD-08, AD-09, "
    f"then AD-56; the full PostgreSQL suite runs again only at the end of the stage; the next eight-run review opens at the head of run {review_run}, the next 32-run review at the head of run {next_r32}. "
    "Lessons of run 66 (each was a rule already in my notes and I did not apply it): (1) after changing `app/` or `migrations/` record the runtime fingerprint (`auto_runtime_lock.py check` then `append --reason`) BEFORE "
    "`auto_lab.py migrate` of the lab, because its registry publish step checks the recorded fingerprint (4 wasted attempts, then it passed); (2) a new route with an identifier field in its body must be pinned in "
    "`tests/test_body_identifier_inventory.py` in the commit that opens the module, and the inventory test run alone right after (a few seconds); (3) on PostgreSQL `SELECT … FOR UPDATE` needs the UPDATE policy, so never lock the "
    "parent row on a client-contact write path; (4) `c.fact(**x)` and `c.pytest_log(...)` return the values under the key they were given (`FACTS['lab']['passed']`), `c.tail` cannot replace a status cell: use `c.swap` with the status. "
    "Owner decisions still open for AGY-03: who may sign on the agency side; the fields a statement of work needs to be legally valid; tax and currency. "
    "Owner decisions still open for SAA-09: the SLA level committed per plan; who confirms recovery conditions in a one-staff tenant. "
    "Still open for the owner: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8, G-9; AD-53 needs Linux; AD-44 keeps the three historical-revision tests red. "
    "Housekeeping owed: the AD-05 hash list names six shared tools absent from `$W/evidence/AD-05/`; the fingerprint table of archive part D stopped at its seventh row (later fingerprints are in the measure rows). "
    "Known ledger inconsistencies (reported, not fixed): «Blocker | Không» against open rows in the section-11 table; AD-51 and AD-52 OPEN though they wait for the owner; AD-36 close time 00:11 against 00:10; archive part B mixes dd/mm/yyyy and ISO dates. "
    "Standing hazards: never leave `env` alone on a line, release the lock only with the run's own token and never end a turn with it held, no `python3`, derive counters by script, no model calls unless a budget is written first"
)
HISTORY = ("- History kept below: the per-run notes and lessons of runs 3 to 59 (read only when a task needs them). Orders of past runs, «DONE in run» notes and the state bullets labelled "
           "superseded were removed after run 66 (they are in the archive of the repo; the copy before the removal is `$W/logs/memory-before-r66/`). Remaining compaction: drop the lines of a run "
           "once its lessons are confirmed in `docs/AMC-AUTO-DEV-LESSONS.md` or in a feedback memory.")
ORDER = (f"- Next run order written in the ledger after run 66: run {COUNTS[0] + 1} (lock item `AD-07`, no review at its head) builds the page of the commercial module of AD-07 (SOW page for staff and for client contacts, "
         "a Chromium journey at three widths, light and dark, keyboard only), then the review of the six stage criteria and the closing of AD-07 at L3 in the lab; then AD-08, AD-09, each in three runs (sheet + data + API; page; six criteria "
         f"and closing), then AD-56; the full PostgreSQL suite runs again only at the end of the stage; the next eight-run review opens at the head of run {review_run}, the next 32-run review at the head of run {next_r32}")
DROP = ("- Superseded detail kept from the state after run ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ")
removed = [line for line in lines if line.startswith(DROP)]
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 65 (")]
assert len(at) == 1, at
new_lines = kept[:at[0]] + [STATE, HISTORY, ORDER] + kept[at[0] + 1:]
text = "\n".join(new_lines)
assert text.count("\n- Current state after run ") == 1 and text.count("\n- Next run order written in the ledger ") == 1 and not any(line.startswith(DROP) for line in new_lines if line != ORDER)
assert f"taken {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']}" in STATE and "{'" not in STATE and "}" not in STATE
itext = index.decode("utf-8")
amc = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(amc) == 1, amc
line = itext.split("\n")[amc[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
assert "state after run 65 (2026-12-13 08:27, HEAD `09ab1a4`)" in line[start:end], line[start:end][:140]
POINTER = (
    f" state after run 66 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`): AD-07 (AGY-03 Commercial in the sandbox) IN_PROGRESS with data, API and tests green on SQLite and the PostgreSQL lab and the create route pinned in the "
    "inventory of body identifier fields; no page yet; the eighth eight-run review is written (each remaining module of the stage in three runs); "
    f"run {COUNTS[0] + 1} (lock item `AD-07`) builds the page with a Chromium journey, then the six-criteria review and the closing, then AD-08, AD-09, then AD-56; the next eight-run review opens at run {review_run}, the next 32-run review "
    f"at run {next_r32}; counters {COUNTS[0]} productive, {COUNTS[1]} without lock, {COUNTS[2]} since review 8, {COUNTS[3]} since review 32; "
    "three rules of run 66 that were already in the notes: record the runtime fingerprint BEFORE `auto_lab.py migrate`, pin a new route with a body identifier in the commit that opens the module, no parent-row lock on a client write path; "
    f"items {ITEMS[0]}, DONE {ITEMS[1]} "
)
new_line = line[:start] + POINTER + line[end:]
itext = itext.replace(line, new_line, 1)
assert itext.count("«state»") == itext.count("«/state»") == 1 and f"state after run 66 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext
assert itext.count("\n") == index.decode("utf-8").count("\n")
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
print(f"{'written' if WRITE else 'dry'} | removed {len(removed)} lines ({sum(len(l) for l in removed)} chars) of {len(lines)}; note {len(note)} -> {len(text.encode('utf-8'))} bytes, "
      f"{len(new_lines)} lines | state {len(STATE)} chars at line {at[0] + 1} | order {len(ORDER)} chars | pointer {len(POINTER)} chars | index {len(index)} -> {len(itext.encode('utf-8'))} bytes")
