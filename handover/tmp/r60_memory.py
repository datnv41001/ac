"""Run 60, the memory note: insert one new, compact state bullet above the long bullet of run 59 (which is kept, demoted), add the
order bullet of the ledger after run 60 and move the index pointer to run 60. Every value comes from the arguments.
Usage: r60_memory.py <memory dir> <W> <write HH:MM> <records commit> <release HH:MM:SS> [--write]"""
import sys
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
AT, HEAD, RELEASE = sys.argv[3], sys.argv[4], sys.argv[5]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
OLD = "- Current state after run 59 ("
note = NOTE.read_bytes()
index = INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index, "a memory file holds CR"
lines = note.decode("utf-8").split("\n")
at = [n for n, line in enumerate(lines) if line.startswith(OLD)]
assert len(at) == 1, at
ORDER_OLD = "- Next run order written in the ledger after run 59:"
order_at = [n for n, line in enumerate(lines) if line.startswith(ORDER_OLD)]
assert len(order_at) == 1, order_at
for commit in ("11f7bd4", "10794b3", "a6c6d2d", HEAD):
    assert len(commit) == 7 and all(char in "0123456789abcdef" for char in commit), commit

STATE = (
    f"- Current state after run 60 (2026-12-13 {AT}, HEAD `{HEAD}`; compact line written instead of extending the long one; read with "
    "`grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`; the superseded long bullet right below keeps the older detail): "
    f"lock of run 60 (`AD-05ao`, item `AD-05`) taken 2026-12-12 23:42:10 and released {RELEASE}; commits `11f7bd4` (row 7 test in `tests/test_registry.py`), `10794b3` (reverse-direction test in `tests/test_c3_clarification.py`), `a6c6d2d` (lab tool fix: `lock_age` in `scripts/auto_lab.py` keeps the lock age at zero or more), `41a79b9` (matrix rows), `{HEAD}` (records); local `main` only, nothing pushed. "
    "AD-05 stays IN_PROGRESS, but after run 60 every missing row of `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md` has a test or a stated reason: rows 1, 2 (both directions of the quote-clarification approval), 3, 4, 7 (classic and registry-bound path), 8, 9 have tests; row 5 waits for the first webhook receiver; the suspended-tenant case of row 6 waits for AD-52. "
    "NEXT: run 61 (lock item `AD-05`) closes M3 in one whole run and opens with no review (the eighth eight-run review opens at run 66, the next 32-run review at run 65): re-check the five criteria of M3 in ledger section 9; read the paragraph «Khi đóng một milestone» in full (charter of 49 modules, 37 roles, 24 workflows, 18 business groups, 10 journeys, AI capability criteria) and add a new item to section 7 for each gap; "
    "write the eight-question closing report in archive part A answering with evidence only («chưa đo» where nothing was measured) and naming the rows without a test and why; move the AD-05 sheet to archive part E; mark AD-05 DONE with «Thách thức dành cho người phản biện» and the L level reached (at most L3 in lab); "
    f"short records (one description in the archive journal row; fields 6, 10, 11, 14, 15 of the sheet grow by at most 1500 characters together). Counters after run 60: 60 productive, 12 without lock, 0 failed, 2 since review 7, 27 since the 32-review; items 55, DONE 13. After AD-05: the next item per section 9 (AD-06 to AD-09), chosen by the priority order of the prompt. "
    "Tools: closing model for a test run `$W/tmp/r60.py` (and `$W/tmp/r59.py`), matrix `$W/tmp/r60_matrix.py`, preview joins `$W/tmp/r59_spots.py` (copy it and change the prefixes for a new run); "
    "shared in-memory probe `$W/tmp/probe_mutate.py` takes a spec JSON (`test`, `fixtures`, `plugins`, `target` with module/name/class/old/new; since run 60 also `arguments` for a parametrized fixture such as `api`, every variant then runs and the trace file holds the last variant); after `dedent` the body of a method has four leading spaces; a run under the lab env needs `AMC_TEST_PG=1 PYTHONPATH=.` and `AMC_PROBE_REPO`, `AMC_PROBE_SPEC`, `AMC_PROBE_TRACE`. "
    "Lab lessons: poll (`take()`) before `Lab.drain()` in a fresh lab, because a route is a candidate only while its worker polled within ten seconds; always assert that recorded request lists are not empty; a fake model reply must match the contract keys (drop `text`); a refused DAG node needs `ready_at` reset in both `workforce_runs` and `amc_ops.dag_nodes`; psycopg cannot read `-infinity` timestamps (cast to text). "
    "A default suite that goes red where the run did not touch anything is not re-run until green: reproduce the boundary condition with a deterministic regression test, fix the root, run the whole suite again and record both runs (lesson 96 of `docs/AMC-AUTO-DEV-LESSONS.md`; the flake of run 60 was `run-status` reporting a lock age of -1 minute on Windows). "
    "Open for the owner: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8, G-9; AD-53 needs a Linux environment; AD-44 has 2 known lab failures. "
    "Housekeeping owed: this note still carries the superseded 43k-character state detail of run 59 and earlier; compact it in a run with spare minutes; the two time inconsistencies the ledger reader reports (00:10/00:11 of AD-36, 10:23/10:24 of the 32-review) are unfixed "
    "no model calls unless a budget is written first"
)
new_lines = lines[:at[0]] + [STATE, lines[at[0]].replace(OLD, "- Superseded detail kept from the state after run 59 (", 1)] + lines[at[0] + 1:]
order_at = [n for n, line in enumerate(new_lines) if line.startswith(ORDER_OLD)][0]
ORDER = (f"- Next run order written in the ledger after run 60: run 61 (lock item `AD-05`) closes M3 (eight-question report in archive part A, AD-05 sheet to part E, DONE with the reviewer challenge and the L level); "
         "no review at the head of run 61; the eighth eight-run review opens at run 66")
new_lines = new_lines[:order_at] + [ORDER] + new_lines[order_at:]
text = "\n".join(new_lines)
assert text.count("\n- Current state after run ") == 1 and text.count("\n- Current state after run 60 (") == 1
old_pointer = "state after run 59 (2026-12-12 23:36, HEAD `7601d2a`)"
itext = index.decode("utf-8")
amc = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(amc) == 1 and itext.count(old_pointer) == 1, (amc, itext.count(old_pointer))
line = itext.split("\n")[amc[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
assert old_pointer in line[start:end], line[start:end][:120]
POINTER = (
    f" state after run 60 (2026-12-13 {AT}, HEAD `{HEAD}`): AD-05 still in progress, but every missing matrix row now has a test or a stated reason (row 5 waits for the first webhook receiver, the suspended-tenant case of row 6 waits for AD-52); "
    "run 61 closes M3 in one whole run (five criteria of ledger section 9, the eight-question report in archive part A, the AD-05 sheet to part E, DONE with the reviewer challenge and the L level, at most L3); after AD-05 the next item per section 9 (AD-06 to AD-09); "
    "a shared in-memory probe tool exists (`$W/tmp/probe_mutate.py`, spec key `arguments` for the parametrized `api` fixture); record each run once; the eighth review opens at run 66, the next 32-run review at run 65; counters 60 productive, 12 without lock, 2 since review 8, 27 since review 32 "
)
new_line = line[:start] + POINTER + line[end:]
itext = itext.replace(line, new_line, 1)
assert itext.count("«state»") == itext.count("«/state»") == 1 and f"state after run 60 (2026-12-13 {AT}, HEAD `{HEAD}`)" in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
print(f"{'written' if WRITE else 'dry'} | state bullet {len(STATE)} chars at line {at[0] + 1} | old bullet demoted | order bullet added | pointer {len(POINTER)} chars | note lines {text.count(chr(10))}")
