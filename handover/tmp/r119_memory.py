"""Run 119: replace the «Current state» bullet of the project memory note (one long line) by the state after run 119. Every number
is read from the facts file of the run, the labels, the token scan, the spot check, Git and the folders (nothing typed by hand
except the expectations the asserts compare with, each copied from a tool output). The paragraphs (1) and (2) of the bullet of
run 118 are kept verbatim; the tail from «(5) LESSONS OF THE TURN» is kept with asserted replacements. The hook line of
MEMORY.md gets the same state. Backups: $W/logs/memory-before-r119/.
Usage: r119_memory.py <memory dir> <W> <repo>"""
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

MEM, W, REPO = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
EVID = W / "evidence" / "AD-59"
F = json.loads((EVID / "closing-facts-119.json").read_text(encoding="utf-8"))
assert (F["run"], F["item"], F["mode"]) == (119, "AD-59", "finished"), (F["run"], F["item"], F["mode"])
labels = dict(line.split("=", 1) for line in (EVID / "labels-119.txt").read_text(encoding="utf-8").splitlines() if "=" in line)
scan = (EVID / "token-scan-119.txt").read_text(encoding="utf-8")
spot = (EVID / "spotcheck-119.txt").read_text(encoding="utf-8")
seeded = (EVID / "spotcheck-119-seeded.txt").read_text(encoding="utf-8")
assert "SCAN clean" in scan, scan[-200:]
SCANNED = re.search(r"files scanned (\d+)", scan).group(1)
SP = re.search(r"RESULT: spot check (\d+) ok, (\d+) red", spot)
assert SP and SP.group(2) == "0", spot[-200:]
SEEDS = re.findall(r"^seed (\d+) exit 0$", seeded, re.M)
assert sorted(map(int, SEEDS)) == [1, 2, 3, 4, 5, 6], SEEDS


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


RECORDS = git("log", "-1", "--format=%h")
assert git("log", "-1", "--format=%s").startswith("AD-59 run 119 records:"), git("log", "-1", "--format=%s")
assert git("rev-list", "--count", f"{F['head']}..HEAD") == "1" and git("status", "--porcelain") == ""
assert (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD"), "backup != HEAD"
WLOG = (W / "logs" / "AD-59e-write.out").read_text(encoding="utf-8")
M = re.search(r"r119: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d)", WLOG)
assert M and M.group(4) == "0", WLOG[-300:]
T, FP, I, D, A, C = F["tests"], F["fingerprint"], F["items"], F["default"], F["agents"], F["counters_after"]
S, FX, LAB = F["sheet"], F["fixes_numbers"], F["lab"]
# the expectations below were printed by the tools of the run (the suite log, the append log, the probe of the ledger, the lab read)
assert C == [119, 117, 2, 27, 4, 20], C
assert (D["collected"], D["passed"], D["skipped"], D["subtests"]) == (1270, 776, 494, 43), D
assert (D["delta_collected"], D["delta_passed"], D["delta_skipped"]) == (13, 7, 6), D
assert FP["count"] == 220 and FP["fp"] == "abed244c30bd" and FP["draft"] is False, FP
assert (T["sqlite"], T["lab"]) == ([20, 21], [41]), T
assert FX == {"r117_before": 2, "r116_before": 2, "r78_before": 2, "sheet116": "00:13", "sheet117": "01:30", "records116": "00:30"}, FX
assert len(F["fixes"]) == 3 and F["files_count"] == 12, (len(F["fixes"]), F["files_count"])
assert LAB["version_after_migrate"] == "billing_versions [1, 2, 3]" and LAB["rehearsal_migrate_at"], LAB
assert S["amend11"] == 286 and F["total_growth"]["10"] <= 700 and F["total_growth"]["11"] <= 500, (S, F["total_growth"])
NEXTG = [C[0] + 1, C[1] + 1, C[2], C[3], C[4] + 1, C[5] + 1, I["total"], I["done"]]
TOOLS = sorted(p.name for p in (W / "tmp").iterdir() if p.is_file() and p.name.startswith("r119") and p.suffix in (".py", ".sh")
               and not p.name.startswith("r119-"))
assert "r119.py" in TOOLS and "r119m_patch1.py" in TOOLS and "r119m_labver.py" in TOOLS, TOOLS
READLINES = F.get("read_lines") or 509
HOLD = int(labels["HOLD_SECONDS"])
START = labels["LOCK_STARTED"][11:16]
REL = labels["RELEASE"]
FAILED = (A.get("failed") or {}).get("code") or {}
assert FAILED.get("status") == "failed" and A.get("code") is None, (FAILED, A.get("code"))
READER, REC = A.get("reader") or {}, A.get("records") or {}

note = MEM / "amc-project-location-and-env-caveats.md"
raw = note.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
lines = raw.decode("utf-8").split(eol)
hits = [n for n, line in enumerate(lines) if line.startswith("- Current state after run 118 (")]
assert len(hits) == 1, len(hits)
old = lines[hits[0]]
MARK = "(5) LESSONS OF THE TURN"
HOW = "read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`"
assert old.count(MARK) == 1 and HOW in old, (old.count(MARK), HOW in old)
tail = old[old.index(MARK):]
kept = old[old.index("(1) OPEN RECORD DEFECTS"):old.index("(3) NEXT (run 119)")]
assert kept.count("(2) PAGE FACTS") == 1 and len(kept) > 900, len(kept)
NOW = datetime.now().strftime("%d/%m/%Y %H:%M")
head = (
    f"- Current state after run 119 ({NOW}, HEAD `{RECORDS}`; compact line; " + HOW + "): RUN 119 (`AD-59e`, item `AD-59`) OPENED PART TWO OF AD-59 ON LOCAL `main`: THE SHEET AMENDED BEFORE THE CODE, THEN THE CODE (proration preview that writes nothing, trial of 0 to 30 days without an invoice, append-only credits ledger with the order rule; migration `003_balance.sql` takes the billing line to [1, 2, 3]); NO MODEL CALL. "
    f"Commits: `{F['sheet_commit']}` (sheet: the ledger only; fields 8, 9, 11 grew +{S['amend8']}, +{S['amend9']}, +{S['amend11']} characters), `{F['head']}` (item: 11 files + the runtime lock record), `{RECORDS}` (records: ledger {M.group(1)} lines, archive +{M.group(2)}, lesson +{M.group(3)}). "
    f"Lock {labels['LOCK_STARTED'][:10]} {START} -> {REL} ({HOLD} seconds; taken {F['gap']} minutes after run 118 released); backup == HEAD; guard ok; token scan clean ({SCANNED} files); spot check {SP.group(1)} ok, six seeds each caught. "
    f"**AD-59 STAYS IN_PROGRESS**: part one is COMPLETE (runs 116-118); part two HAS ITS CODE (run 119); NOT made: the page of part two, the `except` mutations of part two, the fixed acceptance journey of part two, part three (`004_payments.sql`). "
    f"NEW floor {D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']} on `{F['head']}` ({D['seconds']} s): +{D['delta_collected']} collected ({D['delta_passed']} passed, {D['delta_skipped']} skipped), all from the new `tests/test_billing_balance.py` (13 collected, counted by `pytest --collect-only`: 7 pass on SQLite, 6 run only on PostgreSQL); targeted tests SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped ({T['sqlite_seconds']} s), PostgreSQL lab {T['lab'][0]} passed ({T['lab_seconds']} s); ruff clean. "
    f"Fingerprint no. {FP['count']} = `{FP['fp']}` appended at {FP['appended']} BEFORE the migrate (equal to the clone's rehearsal fingerprint: the same runtime tree); the migrate under the lock found the lab ALREADY at billing version 3, because the pre-lock rehearsal on the clone had applied 003 first (said in the ledger rows, the journal, the measurement row and both commit messages; the lab answered `billing_versions [1, 2, 3]` before the lock and after the migrate: `$W/tmp/r119m_labver.py <out file>` with the lab env sourced, the DSN never printed). "
    f"Counters [{', '.join(map(str, C))}]; items {I['total']}: DONE {I['done']}, OPEN {I['tally']['OPEN']}, IN_PROGRESS 1 (AD-59), BLOCKED-OWNER 3. Review 8 #15 at the head of run 123; ra 32 #4 at run 131. "
    f"Run 119 made THREE COUNTED REPAIRS after the full read ({READLINES} wrapped lines, a reader agent): the `r117.py` and `r116.py` template sentences stood twice in «Việc kế» (now once each, in the general list; the AD-59 plan sentence names only `r119.py` and `r118.py`), `r78.py` stood twice in the checkpoint (the new «Bắt đầu bằng» list omits it), and the sheet time of run 116 was written 00:30 (its records time) in «Hạng mục đang làm» AND in the opening sentence of AD-59 in «Việc kế» where Git gives 00:13 for the sheet commit `c42ed19` (both rows now read 00:13). Reported only, not changed: «Lượt trước» mixes an ISO date in its head with day-first dates in its sentences (the head is read by a fixed pattern). "
    f"The sheet of AD-59 grew in fields 5, 10 (+{F['total_growth']['10']}), 11 (+{F['total_growth']['11']}: amendment 286 + the note), 14 and 15, within the caps of review 12; the decision row of part two is the newest row of archive part B and names the design limit: «an invoice that carries credit is not voided» (409 in `void_invoice`, a rule added in review) sits in the route and locks no row, so on PostgreSQL a `use` and a `void` of one invoice at the same instant could both pass it; a rule at the database level belongs to part three. "
    f"AGENTS of run 119 (copy each `metadata.json` the moment an agent finishes): ledger reader ({READER.get('agent_tokens')} tokens, {READER.get('agent_tools')} tool uses); the CODE agent wrote the code on `$W/tmp/r119-clone` and then DIED on the 5-hour usage limit of the model account (usage file: status `{FAILED['status']}`, error «{FAILED['error']}», NO token totals) — the main session reviewed the code file by file, added the registration of 003 in `migrations/apply.py` that the design brief had omitted, and ran the SQLite tests and the lab rehearsal on the clone itself; records agent ({REC.get('records_tokens')} tokens, {REC.get('records_tools')} tool uses) wrote `r119.py` and the lock-phase scripts and rehearsed them on its own clone; the main session patched them in three rounds before the lock (`r119m_patch1.py`, `r119m_patch_tools.py`, `r119m_patch3.py`; the agent's originals in `$W/tmp/r119-agent-original/`). "
    + kept.rstrip()
    + " NEW from the read of run 119: the three counted repairs above; still only reported: two date formats inside «Lượt trước». "
    f"(3) NEXT (run 120): the PAGE of part two — amend sheet field 8 for the page FIRST (its own sheet commit), then the page under `app/static` (the preview, the trial and the credits of `#/billing`), a new step in `tests/browser_billing.py` (keep `from browser_c3_content_gate import client`), one fingerprint ONLY if `app/` or `migrations/` changes (static files and tests are outside it), the Chromium journey at three widths, light and dark, by keyboard, the default suite (numbers unchanged by a page run); in a LATER run the `except` mutations of the new routes and the fixed acceptance journey of part two, then part three (`004_payments.sql`); "
    f"models `$W/tmp/r117.py` (page run of an opened part: sheet commit, item commit, at most one fingerprint, floor unchanged; the patched file is the model), `$W/tmp/r119.py` (code run of an opened part whose sheet is amended first: sheet commit, item commit with a migration and a new line version, one fingerprint before the migrate, a new floor, one decision row; the patched file is the model), `$W/tmp/r118.py`, `$W/tmp/r116.py`; "
    f"the guard of a run that changes no item status: `{' '.join(map(str, NEXTG))}`. "
    f"(4) Tools of run 119 in `$W/tmp`: {', '.join('`' + name + '`' for name in TOOLS)}; lab rehearsal logs of the code clone `tmp/r119-w0/logs/` (attempts 1 and 2), records-rehearsal previews `tmp/r119-reh4/`, `tmp/r119-reh6/`, logs `tmp/r119-rehearse-*.log`. "
    f"Evidence: `$W/evidence/AD-59/` ({len(list(EVID.iterdir()))} entries; run 119: `closing-facts-119.json`, `summary-lines-119.txt`, `labels-119.txt`, `guard-119.log`, `spotcheck-119*.txt`, `token-scan-119.txt`, `agent-119-read.txt`, `design-brief-119.txt`, `pre-lock-rehearsal-119-*`, the logs of the real run). "
    "LESSONS OF RUN 119: (a) a design brief for a new migration must name its REGISTRATION in `migrations/apply.py` (inside the fingerprint scope): the brief omitted it, the first lab rehearsal migrated nothing and the lab arm gave 1 failure and 36 errors «Apply the PostgreSQL schema migrations before starting the API»; "
    "(b) a patch whose new text contains its own anchor DOUBLES the passage when the script runs twice: restore the agent's originals and apply once behind a marker file (`r119m_patch_tools.py`), and never re-run a patch on an already patched file; "
    "(c) a rehearsal workspace whose fictitious lock starts earlier than the real rehearsal steps needs its real logs re-stamped in the order of the lock phase (`r119m_restamp.py`), otherwise the assert «the fingerprint is recorded before the migrate» reads a false order; "
    "(d) READ the whole preview, not only `problems 0`: five wording faults were found only by reading (a doubled phrase, a missing full stop, which the library then caught as DOUBLE SPACE, an English status phrase inside Vietnamese, the same wrong time in a second row, parentheses inside parentheses); "
    "(e) a usage file with `totalTokens: null` (an agent stopped on the usage limit) is reported as exactly that: a tool must not assert `status == completed` for every agent, and the run reports that the cost of that agent is unknown; "
    "(f) verify by command what a delta is made of before writing «all from the new file»: 13 new collected tests = the new file alone (`pytest --collect-only -q`), the inventory file adds none; "
    "(g) the time of a record is read from the clock of the file that recorded it (the append log's mtime), not from the committer date of a later commit. "
)
REPL = [
    ("Counters now 118 with the lock, 116 with progress, 2 failed (runs 71 and 98), 27 without the lock, 3 since review 14, 19 since ra 32 #3.",
     f"Counters now {C[0]} with the lock, {C[1]} with progress, {C[2]} failed (runs 71 and 98), {C[3]} without the lock, {C[4]} since review 14, {C[5]} since ra 32 #3."),
    ("`r118.py` (tests-and-mutations run of an opened part: no app change, no fingerprint, floor +4 skips, journey in field 10 and archive part B; the patched file is the model), `r82.py` (review 8 with item work)",
     "`r118.py` (tests-and-mutations run of an opened part: no app change, no fingerprint, floor +4 skips, journey in field 10 and archive part B; the patched file is the model), "
     "`r119.py` (code run of an opened part whose sheet is amended first: sheet commit, item commit with a migration and a new line version, one fingerprint before the migrate, a new floor, one decision row; the patched file is the model), `r82.py` (review 8 with item work)"),
]
for a, b in REPL:
    assert tail.count(a) == 1, (a[:60], tail.count(a))
    tail = tail.replace(a, b)
new = head + tail
assert "\n" not in new and "\r" not in new, "the bullet must stay one line"
(W / "logs" / "memory-before-r119").mkdir(parents=True, exist_ok=True)
shutil.copy2(note, W / "logs" / "memory-before-r119" / note.name)
index = MEM / "MEMORY.md"
shutil.copy2(index, W / "logs" / "memory-before-r119" / "MEMORY.md")
iraw = index.read_bytes()
ieol = "\r\n" if b"\r\n" in iraw else "\n"
itext = iraw.decode("utf-8")
OLDHOOK = ("state after run 118: HEAD `046bb7a`, AD-59 part one is complete (code, page, lab-only tests, 10 of 10 except-branch mutations, fixed acceptance journey; new floor 1257/769/488/43), part two opens next")
NEWHOOK = (f"state after run 119: HEAD `{RECORDS}`, AD-59 part two has its code (proration preview, trial, credits; billing line [1, 2, 3]; new floor {D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']}), "
           "the page of part two comes next (amend field 8 for the page first)")
assert itext.count(OLDHOOK) == 1, itext.count(OLDHOOK)
assert itext.count("- Current state after run 118 (") == 0 and itext.count("state after run 118:") == 1, "the index hook"
itext = itext.replace(OLDHOOK, NEWHOOK)
lines[hits[0]] = new
note.write_bytes(eol.join(lines).encode("utf-8"))
index.write_bytes(itext.encode("utf-8"))
print(f"state bullet replaced: {len(old)} -> {len(new)} characters; HEAD {RECORDS}; lock {START} -> {REL} ({HOLD} s); floor {D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']}; evidence entries {len(list(EVID.iterdir()))}; tools listed {len(TOOLS)}")
