"""Run 114: append the run 114 clause to the feedback note on the closing library (after its run 113 clause, the last line) and update
the three index lines of MEMORY.md that point at the notes changed in this run. Each anchor must be found exactly once; a second
call changes nothing (the clause must not be there yet). Backups of both files are in $W/logs/memory-before-r114/.
Usage: r114_feedback.py <memory dir>"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])
got = MEM / "feedback" / "amc-closing-library-gotchas.md"
idx = MEM / "MEMORY.md"
raw = got.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
lines = raw.decode("utf-8").split(eol)
while lines and lines[-1] == "":
    lines.pop()
assert lines[-1].startswith("run 113: `c.journal(row)` does not count cells"), lines[-1][:80]
assert not any(line.startswith("run 114:") for line in lines), "the clause of run 114 is already there"
lines.append("run 114: the guard `$W/tmp/r72_guard.py` requires the archive's numstat to start «0 removed» (the archive only gains lines), so a committed archive row is never edited: a malformed journal row (run 113: five cells for six columns) gets an ERRATUM ROW right below it — `c.journal(ERRATUM)` first, then `c.journal(<row of the run>)`, because each call inserts at the top of the table — and its repair goes on the owner's list; `bad_rows()` in `r114.py` and `r114_shapes.py` count the cells of the journal, decision and measurement tables; a `Counter` tally loses the keys that fall to zero (`tally[\"IN_PROGRESS\"]` raised `KeyError` in the messages tool after the item closed: use `.get(key, 0)`); `c.model_calls(before, after)` returns `{\"calls\": {...}}` (the used count is `CALLS[\"calls\"][\"used\"]`); the final line of `r114_doccheck.py` is «RESULT: names N of N names found; statement checks M ok, K failed» (the line «NAMES: RESULT: names …» has no statement counts); a real write rewrites the preview file too: redo the dry run and the reading copy before each rerun of part B; the rehearsal's messages tool must run from the temporary W's copy of `tmp/` (it reads the facts file of its own workspace); a map regex over `findall` groups must skip the hex tree before `int()`. Caught by the rehearsal on the clone, before any lock was held.")
got.write_bytes((eol.join(lines) + eol).encode("utf-8"))
after = got.read_bytes().decode("utf-8").split(eol)
assert sum(1 for line in after if line.startswith("run 114:")) == 1 and after[-2].startswith("run 114:")
index = idx.read_bytes().decode("utf-8")
ieol = "\r\n" if "\r\n" in index else "\n"
ilines = index.split(ieol)


def amend(prefix, old_tail, new_tail):
    hits = [n for n, line in enumerate(ilines) if line.startswith(prefix)]
    assert len(hits) == 1 and ilines[hits[0]].count(old_tail) == 1, (prefix, len(hits), old_tail)
    ilines[hits[0]] = ilines[hits[0]].replace(old_tail, new_tail)


amend("- [AMC closing with two long suites]", "journeys are outside the default suite", "journeys are outside the default suite; run 114 (the writing run): rehearse part B too, the guard lets the archive only gain lines (an erratum row, never an edit)")
amend("- [AMC closing library gotchas]", "39 further clauses live in the topic file", "40 further clauses live in the topic file")
amend("- [AMC closing library gotchas]", "39 of them moved from the index on 2026-12-15", "40 of them moved from the index on 2026-12-15")
amend("- [AMC schedule arrivals stall a running turn]", "the token scan can take minutes under load", "the token scan can take minutes under load; run 114: a 366-minute stall hit BEFORE the lock (two queued prompts reached the running turn), no lock held, the run resumed from the finished rehearsal and held the lock 58 seconds — do everything that needs no lock first")
idx.write_bytes(ieol.join(ilines).encode("utf-8"))
print(f"feedback clause appended (note lines {len(lines)}); MEMORY.md {len(index)} -> {len(ieol.join(ilines).encode('utf-8'))} bytes; three index lines amended")
