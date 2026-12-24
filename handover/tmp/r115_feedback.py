"""Run 115: append the run 115 clauses to three feedback notes (each anchor must be found exactly once) and amend two index lines of
MEMORY.md. Backups of the four files are in $W/logs/memory-before-r115/.
Usage: r115_feedback.py <memory dir>"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])


def load(name):
    raw = (MEM / name).read_bytes()
    return raw.decode("utf-8").split("\r\n" if b"\r\n" in raw else "\n"), ("\r\n" if b"\r\n" in raw else "\n")


def save(name, lines, eol):
    (MEM / name).write_bytes(eol.join(lines).encode("utf-8"))


def trim(lines):
    while lines and lines[-1] == "":
        lines.pop()
    return lines


GOTCHA = ("run 115: tools copied from an earlier run carry that run's label: `r106_lockcopy.py` asserts `item == \"AD-60\"` and refused the lock of AD-59, and `r114_model.py` writes `AD-60u-model-*.txt`, so calling it under the lock of run 115 "
          "OVERWROTE the two model files of run 114 (values still 0): copy every lock-phase tool with the new label before the lock (`r115_lockcopy.py`, `r115_model.py`) and run those copies in the rehearsal; `c.decision` and `c.source` insert at the top "
          "(call them on the reversed list when the first row should read on top); the rows of archive parts B and C are dated day-first (`| 15/12/2026 |`) while older rows are ISO, so a filter `startswith(\"| 20\")` misses the new rows; "
          "`git diff --name-only` has no status column (do not cut three characters); `--numstat` prints the added column first (the archive check reads the second one); `c.fact` of a float registers the dotted form too (`16.3`), so write the Vietnamese comma by hand; "
          "`words()` must say «lăm» in 15 and 115; the «Lịch» row counts consecutive active runs in words (26, 27), which is not the run number; the «Milestone» review list is comma-separated and drops its oldest entry; "
          "the facts files name `ledger_chars` but hold UTF-8 BYTES; the numbers of a review need a second script that shares no code with the first (`r115_verify.py` caught a wrong unit, per-commit versus net line counts and wrong JSON shapes); "
          "the model files of runs n..t print «after» in the before file too (match `(?:before|after)`); a decision batch that quotes a web page must keep the page's typographic apostrophe. Caught by the rehearsal on the clone and by the verify script, before the write.")
lines, eol = load("feedback/amc-closing-library-gotchas.md")
trim(lines)
assert lines[-1].startswith("run 114:") and not any(l.startswith("run 115:") for l in lines), lines[-1][:60]
lines.append(GOTCHA)
save("feedback/amc-closing-library-gotchas.md", lines, eol)
print("gotchas note: run 115 clause appended as line", len(lines))
REH = ("Run 115 (review 8 #14 and AD-59 opened by its sheet): 17 dry runs before the lock (11 stopped on tool faults: number words, files missing from the temporary W, regexes of the schedule and work rows, the 700-character cap of field 10, a decimal comma), "
      "whole part B on the clone (guard, message, a commit on the clone only), the spot check 25 ok there and 7 red on a seeded copy; the lock was held 102 seconds. Two tools of the lock phase were NOT in the rehearsal, the lock-copy tool and the model-call tool, "
      "both labelled AD-60: the first dry run under the lock stopped and the second tool overwrote two files of run 114. Put every tool the lock-phase scripts call into the rehearsal, with the run's label inside, and check the labels before `run-begin`.")
lines, eol = load("feedback/amc-rehearse-before-lock.md")
trim(lines)
rel = [n for n, l in enumerate(lines) if l.startswith("Related: [[")]
assert len(rel) == 1 and not any(l.startswith("Run 115") for l in lines), rel
lines[rel[0]:rel[0]] = [REH, ""]
save("feedback/amc-rehearse-before-lock.md", lines, eol)
print("rehearse note: Run 115 paragraph inserted before the Related line")
READ = ("run 115: `problems 0` let two wrong renderings through: «7 lượt quá 60» read from index 4 of a list whose «over 60» sits at index 6, and decimals with a dot («16.3 giờ»). Both were found by reading the rendered review and measurement row. "
        "Do not index a fact list by position (`V['previous'][4]`): name the value; when the full reading copy is too large, read it through `$W/tmp/r115_readsel.py` (word spans of the changed rows, the review block, the journal row, decisions, sources, the measurement row).")
lines, eol = load("feedback/amc-read-the-preview-not-only-the-lint.md")
trim(lines)
assert lines[-1].startswith("run 111:") and not any(l.startswith("run 115:") for l in lines), lines[-1][:60]
lines.append(READ)
save("feedback/amc-read-the-preview-not-only-the-lint.md", lines, eol)
print("read-the-preview note: run 115 clause appended as line", len(lines))
idx, eol = load("MEMORY.md")
ilines = trim(idx)
assert len(ilines) >= 28, len(ilines)


def amend(prefix, old_tail, new_tail):
    hits = [n for n, line in enumerate(ilines) if line.startswith(prefix)]
    assert len(hits) == 1 and ilines[hits[0]].count(old_tail) == 1, (prefix, len(hits), old_tail[:50])
    ilines[hits[0]] = ilines[hits[0]].replace(old_tail, new_tail)


amend("- [AMC closing library gotchas]", "per-run detail: 40 further clauses live in the topic file; 40 of them moved from the index on 2026-12-15", "per-run detail: 41 further clauses live in the topic file; 41 of them moved from the index on 2026-12-15")
amend("- [AMC rehearse before the lock]", "never chain `rm -rf` after a step that can fail", "never chain `rm -rf` after a step that can fail; run 115: every tool the lock-phase scripts call goes into the rehearsal WITH the run's label inside (two AD-60-labelled tools failed or overwrote files under the lock; 102 seconds held)")
amend("- [Read the preview, not only the lint]", "15 further clauses live in the topic file; 15 of them moved from the index on 2026-12-15", "16 further clauses live in the topic file; 16 of them moved from the index on 2026-12-15")
save("MEMORY.md", ilines, eol)
print(f"MEMORY.md: {len(idx)} -> {len(ilines)} lines, {len(eol.join(ilines).encode('utf-8'))} bytes; two index lines amended")
