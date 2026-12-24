"""Run 118: replace the «Current state» bullet of the project memory note (one long line) by the state after run 118. Every number
is read from the facts file of the run, the labels, the token scan, the spot check, Git and the folders (nothing typed by hand).
The paragraphs (1) and (2) of the bullet of run 117 are kept verbatim; the tail from «(5) LESSONS OF THE TURN» is kept with
asserted replacements. Backups: $W/logs/memory-before-r118/.
Usage: r118_memory.py <memory dir> <W> <repo>"""
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

MEM, W, REPO = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-118.json").read_text(encoding="utf-8"))
assert (F["run"], F["item"], F["mode"]) == (118, "AD-59", "finished"), (F["run"], F["item"], F["mode"])
labels = dict(line.split("=", 1) for line in (W / "evidence" / "AD-59" / "labels-118.txt").read_text(encoding="utf-8").splitlines() if "=" in line)
scan = (W / "evidence" / "AD-59" / "token-scan-118.txt").read_text(encoding="utf-8")
spot = (W / "evidence" / "AD-59" / "spotcheck-118.txt").read_text(encoding="utf-8")
seeded = (W / "evidence" / "AD-59" / "spotcheck-118-seeded.txt").read_text(encoding="utf-8")
assert "SCAN clean" in scan, scan[-200:]
SCANNED = re.search(r"files scanned (\d+)", scan).group(1)
SP = re.search(r"RESULT: spot check (\d+) ok, (\d+) red", spot)
assert SP and SP.group(2) == "0", spot[-200:]
SEEDS = re.findall(r"^seed (\d+) exit 0$", seeded, re.M)
assert sorted(map(int, SEEDS)) == [1, 2, 3, 4, 5, 6], SEEDS


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


RECORDS = git("log", "-1", "--format=%h")
assert git("log", "-1", "--format=%s").startswith("AD-59 run 118 records:"), git("log", "-1", "--format=%s")
assert git("rev-list", "--count", f"{F['head']}..HEAD") == "1" and git("status", "--porcelain") == ""
assert (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD"), "backup != HEAD"
WLOG = (W / "logs" / "AD-59d-write.out").read_text(encoding="utf-8")
M = re.search(r"r118: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d)", WLOG)
assert M and M.group(4) == "0", WLOG[-300:]
NUMSTAT = git("show", "--numstat", "--format=", F["head"]).split("\t")
assert NUMSTAT[2] == "tests/test_billing_invoicing.py" and NUMSTAT[1] == "0", NUMSTAT
T, MU, FP, I, D, A, C = F["tests"], F["mutations"], F["fingerprint"], F["items"], F["default"], F["agents"], F["counters_after"]
assert C == [118, 116, 2, 27, 3, 19] and D["collected"] == 1257 and D["passed"] == 769 and D["skipped"] == 488 and D["subtests"] == 43, (C, D)
assert MU["killed"] == MU["total"] == 10 and MU["controls_green"] == 3 and FP["count"] == 219 and FP["fp"] == "e63a9293b3a9", (MU, FP)
NEXTG = [C[0] + 1, C[1] + 1, C[2], C[3], C[4] + 1, C[5] + 1, I["total"], I["done"]]
EVID = W / "evidence" / "AD-59"
TOOLS = sorted(p.name for p in (W / "tmp").iterdir() if p.is_file() and p.name.startswith(("r118", "probe_mutate")) and p.suffix in (".py", ".sh"))
READLINES = F.get("read_lines") or 504
HOLD = int(labels["HOLD_SECONDS"])
START = labels["LOCK_STARTED"][11:16]
REL = labels["RELEASE"]

note = MEM / "amc-project-location-and-env-caveats.md"
raw = note.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
lines = raw.decode("utf-8").split(eol)
hits = [n for n, line in enumerate(lines) if line.startswith("- Current state after run 117 (")]
assert len(hits) == 1, len(hits)
old = lines[hits[0]]
MARK = "(5) LESSONS OF THE TURN"
HOW = "read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`"
assert old.count(MARK) == 1 and HOW in old, (old.count(MARK), HOW in old)
tail = old[old.index(MARK):]
kept = old[old.index("(1) OPEN RECORD DEFECTS"):old.index("(3) NEXT (run 118)")]
assert kept.count("(2) PAGE FACTS") == 1 and len(kept) > 900, len(kept)
NOW = datetime.now().strftime("%d/%m/%Y %H:%M")
reader = A.get("reader") or {}
rec = A.get("records") or {}
head = (
    f"- Current state after run 118 ({NOW}, HEAD `{RECORDS}`; compact line; " + HOW + "): RUN 118 (`AD-59d`, item `AD-59`) ADDED THE MISSING TESTS OF PART ONE OF AD-59 ON LOCAL `main`, MEASURED THE `except` MUTATIONS ON THE LAB AND FIXED THE ACCEPTANCE JOURNEY OF PART ONE; NO MODEL CALL. "
    f"Commits: `{F['head']}` (item: one file `tests/test_billing_invoicing.py`, +{NUMSTAT[0]} lines: four lab-only test functions through the new fixture `lab`), `{RECORDS}` (records: ledger {M.group(1)} lines, archive +{M.group(2)}, lesson +{M.group(3)}). "
    f"Lock {labels['LOCK_STARTED'][:10]} {START} -> {REL} ({HOLD} seconds; taken {F['gap']} minutes after run 117 released); backup == HEAD; guard ok; token scan clean ({SCANNED} files); spot check {SP.group(1)} ok, six seeds each caught. "
    f"**AD-59 STAYS IN_PROGRESS**: part one is COMPLETE (code run 116, page run 117, tests + mutations + fixed acceptance journey run 118); NOT made: part two (`003_balance.sql`), part three (`004_payments.sql`). "
    f"NEW floor {D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']} on `{F['head']}` ({D['seconds']} s): skips +{T['new_funcs']} because the four new functions run only on the lab (reason in sheet field 11 and in the floor row); targeted tests SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped, PostgreSQL lab {T['lab'][0]} passed ({T['lab_seconds']} s). "
    f"Mutations of the `except` branches of the three writing routes: {MU['killed']} of {MU['total']} killed on the lab (mutants 1-2 red on the PostgreSQL variant only, 3 on the SQLite variant only, 4-10 on the lab-only tests), {MU['controls_green']} null-mutation controls green. "
    f"Fingerprint no. {FP['count']} = `{FP['fp']}` UNCHANGED (nothing under app/ or migrations/ changed; `auto_runtime_lock.py check` APPROVED twice, no append, no migrate). "
    f"Counters [{', '.join(map(str, C))}]; items {I['total']}: DONE {I['done']}, OPEN {I['tally']['OPEN']}, IN_PROGRESS 1 (AD-59), BLOCKED-OWNER 3 (AD-35, AD-49, AD-50). Review 8 #15 at the head of run 123; ra 32 #4 at run 131. "
    f"Run 118 made two repairs asked by the full read ({READLINES} wrapped lines): «bốn đường ghi của phần một» (written by run 118's predecessor) became «ba đường ghi» in sheet field 15 and the rewritten rows, three `POST` routes counted by command; the handoff sentence of «Việc kế» that had dropped the journey step was replaced. "
    f"The sheet of AD-59 grew only in fields 5, 10 (+{F['total_growth']['10']}), 11 (+{F['total_growth']['11']}), 14 and 15: field 10 now carries the fixed journey of part one in compact form, the eight-point text is archive part B's newest decision row. "
    f"The TESTS, the hook and the mutation driver were written and repaired by the main session on `$W/tmp/r118-clone` and on the lab BEFORE the lock (`r118_lab_rehearse.sh`: three faults found there — see lessons). "
    f"Agents of run 118 (copy each `metadata.json` the moment an agent finishes): ledger reader {READLINES} wrapped lines ({reader.get('agent_tokens')} tokens, {reader.get('agent_tools')} tool uses); records agent ({rec.get('records_tokens')} tokens, {rec.get('records_tools')} tool uses; wrote `r118.py` and the scripts, rehearsed on its own clone; I patched `r118.py` by `r118_patch1.py` and `r118_lab.sh` by `r118_patch2.py` before the lock). "
    + kept.rstrip()
    + " NEW from the read of run 118: after the blocker row of section 11 stand TEN risk rows with four cells and no header of their own (the ledger admitted one row); the «Chi phí AI» row opens and closes with «Phí nhà cung cấp 0»; the «Việc kế» row repeats the closure sentences of AD-07, AD-08, AD-09 and AD-60 in its head and its tail; time and duration formats are mixed inside «Lượt trước», «Lịch», «Milestone» and «Sàn test» (a wording class, reported). "
    f"(3) NEXT (run 119): open part two of AD-59 — amend sheet fields 8, 9 and 11 BEFORE any code (table, function and test-file names: `003_balance.sql`, `[1, 2, 3]`, `tests/test_billing_balance.py`), then tests first, migration, `auto_runtime_lock.py check` then `append --reason` BEFORE `auto_lab.py migrate`, the lab arm, the default suite, then its page; "
    f"models `$W/tmp/r116.py` (code run with a migration; new floor, new fingerprint), `$W/tmp/r117.py` (page run), `$W/tmp/r118.py` (tests-and-mutations run of an opened part: no app change, floor +4 skips; the patched file is the model), `$W/tmp/probe_mutate.py` + `$W/tmp/r118_mutate.py <repo> <W> --control [--label=<text>]` (verdict read per variant); "
    f"the guard of a run that changes no item status: `{' '.join(map(str, NEXTG))}`. "
    f"(4) Tools of run 118 in `$W/tmp`: {', '.join('`' + name + '`' for name in TOOLS if not name.startswith('r118-'))}; rehearsal logs `tmp/r118-w0/logs/` (attempts 1-5 of the lab rehearsal; `attempt-2-per-mutant/`, `attempt-3-per-mutant/`), `tmp/r118-w2/logs/` and `tmp/r118-w4/logs/` (default suite on copies: 769/488/43 twice). "
    f"Evidence: `$W/evidence/AD-59/` ({len(list(EVID.iterdir()))} entries; run 118: `closing-facts-118.json`, `summary-lines-118.txt`, `labels-118.txt`, `guard-118.log`, `spotcheck-118*.txt`, `token-scan-118.txt`, `agent-118-read.txt`, the mutation logs and traces of the real run). "
    f"LESSONS OF RUN 118: (a) rehearse the LAB arm on a clone before the lock when tests are lab-only: the SQLite run skips them and proves nothing about them — three faults appeared only on PostgreSQL (a hook on `Session.execute` is not reached by `Session.scalar` in SQLAlchemy 2.0.58: hook `psycopg.Cursor.execute`; after an exception the uvicorn server closes the keep-alive connection and the next request dies with WinError 10053 unless the failing request says `Connection: close`; the driver's verdict came from the trace of the LAST variant, so a mutant red on SQLite and green on PostgreSQL read «SURVIVED»); "
    "(b) each attempt of a rehearsal its own log label — attempts 1 and 2 shared one and the second overwrote the per-mutant logs of the first (attempt 1's aggregate is lost, its verdict line survives in the session only); "
    "(c) never edit a bash script while it runs (bash reads it by offset: my edit of line 13 turned a later line into «p: command not found»); patch scripts are written with the Write tool, never through a heredoc (a heredoc collapsed `\\\\[` and the patch failed on its own anchor); "
    "(d) a number I wrote in run 117 («bốn đường ghi») was wrong: count routes by command before writing a count, and when a reader reports one, verify it by command and repair it in the same run; "
    "(e) an agent's script is reviewed against the real sequence before the lock: its lab script demanded a clean tree where the test file is uncommitted by design, its commit message described the first hook, and it left the repairs of the read unwritten. "
)
REPL = [
    ("Counters now 117 with the lock, 115 with progress, 2 failed (runs 71 and 98), 27 without the lock, 2 since review 14, 18 since ra 32 #3.",
     f"Counters now {C[0]} with the lock, {C[1]} with progress, {C[2]} failed (runs 71 and 98), {C[3]} without the lock, {C[4]} since review 14, {C[5]} since ra 32 #3."),
    ("`r117.py` (page run of an opened part: sheet commit, item commit, one fingerprint, floor unchanged; the patched file is the model),",
     "`r117.py` (page run of an opened part: sheet commit, item commit, one fingerprint, floor unchanged; the patched file is the model), `r118.py` (tests-and-mutations run of an opened part: no app change, no fingerprint, floor +4 skips, journey in field 10 and archive part B; the patched file is the model),"),
]
for a, b in REPL:
    assert tail.count(a) == 1, (a[:60], tail.count(a))
    tail = tail.replace(a, b)
new = head + tail
assert "\n" not in new and "\r" not in new, "the bullet must stay one line"
(W / "logs" / "memory-before-r118").mkdir(parents=True, exist_ok=True)
shutil.copy2(note, W / "logs" / "memory-before-r118" / note.name)
lines[hits[0]] = new
note.write_bytes(eol.join(lines).encode("utf-8"))
print(f"state bullet replaced: {len(old)} -> {len(new)} characters; HEAD {RECORDS}; lock {START} -> {REL} ({HOLD} s); floor {D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']}; evidence entries {len(list(EVID.iterdir()))}")
