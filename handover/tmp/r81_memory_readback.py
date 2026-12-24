"""Run 81, read-only: the memory files read back after the write — the state bullet, the index pointer, the two feedback notes, and every
other memory file byte-identical to the backup taken before the write. Prints «ok» or «FAILED» per check and the count on the last line.
Usage: r81_memory_readback.py <memory dir> <backup dir> <records commit> <item commit>"""
import sys
from pathlib import Path

MEM, BACK, HEAD, CODE = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
results = []


def check(name, condition, detail=""):
    results.append(bool(condition))
    print(f"{'ok' if condition else 'FAILED'} | {name}" + (f" | {detail}" if not condition and detail else ""))


NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
raw = {path: path.read_bytes() for path in MEM.rglob("*.md")}
check("no memory file holds CR", all(b"\r" not in data for data in raw.values()))
lines = raw[NOTE].decode("utf-8").split("\n")
state = [line for line in lines if line.startswith("- Current state after run ")]
STATE = state[0] if state else ""
check("one state bullet, of run 81, written at 01:58 with HEAD 082a2e1", len(state) == 1 and STATE.startswith(f"- Current state after run 81 (14/12/2026 01:58, HEAD `{HEAD}`;"), [line[:60] for line in state])
for phrase in ("took the lock 2026-12-14 01:26:13 and released 02:00:25", "eighth run in a row", f"PART ONE HAS ITS CODE: item commit `{CODE}` (10 files, +1298:", "records commit `082a2e1` (3 files, +26/-21)",
               "the SOW of an order is written by a STAFF member with a separate action", "WHAT EXISTS (router prefix `/api/tenants/<tenant_id>/commercial`)", "the EIGHTH is the staff-written statement",
               "default-suite floor NOW 1153 collected / 720 passed / 433 skipped / 43 subtests on tree `4b4d231` (374,54 s;", "fingerprint `b3a7888b6d9c` (198 keys), recorded before the lab migrate",
               "NEXT (run 82): it OPENS WITH REVIEW 10", "OWED FROM RUN 81 AND NOT YET IN THE SHEET", "rival-insertion test per `except` branch", "CLOSING TOOLS OF RUN 81: `$W/tmp/r81.py`",
               "`r70_model_after.py <out>` WRITES to its first argument", "Counters: 81 runs with the lock, 80 with progress, 1 with the lock and no verified result, 12 without the lock, 7 since review 9, 15 since review 32.",
               "Items 62, DONE 21, OPEN 37, IN_PROGRESS 1, BLOCKED 3.", "Owner decisions still open:"):
    check(f"state carries {phrase[:64]!r}", STATE.count(phrase) == 1, STATE.count(phrase))
check("state ends with the carried standing hazards", STATE.rstrip().endswith("no model calls unless a budget is written first"))
check("no leftover placeholder or doubled brace in the state", "{{" not in STATE and "{'" not in STATE and "<ITEM>" not in STATE)
history = [line for line in lines if line.startswith("- History kept below: ")]
order = [line for line in lines if line.startswith("- Next run order written in the ledger after run ")]
check("history line names the backup of run 81; one order line, of run 81, naming review 10 and the owed tests first",
      len(history) == 1 and "removed after run 81 (" in history[0] and "memory-before-r81/" in history[0] and len(order) == 1
      and order[0].startswith("- Next run order written in the ledger after run 81: run 82 opens with review 10") and "FIRST adds the rival-insertion tests of the five `except` branches" in order[0])
check("no line of the note still opens the state of run 80", not any(line.startswith("- Current state after run 80 (") for line in lines) and len(lines) == 165)
itext = raw[INDEX].decode("utf-8")
iline = [line for line in itext.split("\n") if line.startswith("- [AMC project location & env caveats](")]
POINTER = iline[0][iline[0].index("«state»"):iline[0].index("«/state»")] if iline else ""
check("index pointer: one, opening on run 81 with HEAD 082a2e1 and the code commit", len(iline) == 1 and POINTER.startswith("«state» state after run 81 (14/12/2026 01:58, HEAD `082a2e1`): AD-58 IN_PROGRESS — part one HAS ITS CODE (item commit `4b4d231`, records `082a2e1`)"), POINTER[:120])
check("index pointer carries the floor, the paused schedule, review 10 and run 81 in its list of closing models",
      "default-suite floor: 1153 collected / 720 passed / 433 skipped / 43 subtests on tree `4b4d231` (run 81)" in POINTER and "eighth run in a row" in POINTER
      and "review 10 at the head of run 82" in POINTER and "Run 82 (review 10 first, then lock item `AD-58`)" in POINTER and "`r81.py` of a code run whose sheet was amended before the code" in POINTER
      and "counters 81 with lock (1 failed), 12 without lock, 7 since review 9, 15 since review 32" in POINTER)
check("the index names run 81 once in the pointer and has no state pointer of run 80", "state after run 80 (" not in itext and itext.count("state after run 81 (") == 1 and itext.count("«state»") == itext.count("«/state»") == 1)
A = raw[MEM / "feedback" / "amc-new-table-sqlite-vs-postgres.md"].decode("utf-8")
B = raw[MEM / "feedback" / "amc-closing-library-gotchas.md"].decode("utf-8")
check("feedback note on new tables carries the paragraph of run 81 before its how-to-apply", A.count("Added in run 81 (2026-12-14, AD-58, the quote module):") == 1
      and A.index("Added in run 81") < A.index("**How to apply:**") and "rival-insertion test per `except` branch" in A and "near \"%\": syntax error" in A)
check("feedback note on the closing library carries the paragraph of run 81 before its related links", B.count("Added in run 81 (2026-12-14): `r70_model_after.py <out>` WRITES to its first argument") == 1
      and B.index("Added in run 81") < B.index("Related: [[amc-read-the-preview-not-only-the-lint]]"))
for prefix in ("- [AMC new tables: SQLite vs PostgreSQL](", "- [AMC closing library gotchas]("):
    line = next((l for l in itext.split("\n") if l.startswith(prefix)), "")
    check(f"index line {prefix[4:40]!r} names run 81 once", line.count("run 81") == 1, line.count("run 81"))
before = {path.relative_to(BACK): path.read_bytes() for path in BACK.rglob("*.md")}
after = {path.relative_to(MEM): path.read_bytes() for path in MEM.rglob("*.md")}
changed = sorted(str(name) for name in before if before[name] != after.get(name))
check("exactly the four intended files differ from the backup; no file was added or lost",
      changed == sorted([str(Path("MEMORY.md")), str(Path("amc-project-location-and-env-caveats.md")), str(Path("feedback") / "amc-closing-library-gotchas.md"), str(Path("feedback") / "amc-new-table-sqlite-vs-postgres.md")])
      and set(before) == set(after), (changed, sorted(str(n) for n in set(before) ^ set(after))))
print(f"RESULT: {sum(results)} ok, {len(results) - sum(results)} failed | note {len(raw[NOTE])} bytes, index {len(raw[INDEX])} bytes, {len(after)} files")
sys.exit(0 if all(results) else 1)
