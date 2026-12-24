"""Run 116: add the lessons of the run to four feedback notes (one clause each, appended) and update their hooks and the hook of
the project note in MEMORY.md. Every index hook must be found once. Backups: $W/logs/memory-before-r116/.
Usage: r116_feedback.py <memory dir>"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])


def eol_of(raw):
    return "\r\n" if b"\r\n" in raw else "\n"


CLAUSES = {
    "amc-new-table-sqlite-vs-postgres.md": (
        "\n\n**Run 116 (AD-59 part one, a migration with PL/pgSQL).** The SQLite arm never runs PL/pgSQL, so it cannot show a variable named like a column: "
        "`invoice_open_draft` declared `id` and `number`, PostgreSQL answered «column reference \"id\" is ambiguous» and six lab tests got 500. **Why:** the whole lab arm was red once and cost a reinstall, a second fingerprint and a second migrate under the lock. "
        "**How to apply:** before the lock, check every DECLARE of a new function against the column names of the tables it reads (prefix variables, qualify columns). A raw-SQL negative expects the SQLSTATE of the FIRST check of a trigger "
        "(55000 when the version does not step, not 42501). When the lab is red: keep the logs of that pass under other names, drop the draft objects of THAT version only in one transaction (`$W/tmp/r116_reinstall.py` is the model; it prints the test rows it removes), "
        "record the fingerprint again (the lock file then holds two new keys), migrate again, rerun the arm; tests are outside the fingerprint. Write the records script for the two-fingerprint shape from the start (`$W/tmp/r116.py`, the `DRAFT` path), rehearsed with `DRAFT=1 bash r116_rehearse.sh`.\n"),
    "amc-rehearse-before-lock.md": (
        "\n\n**Run 116 (a code run; lock held 17 minutes).** The code and the records script were written by agents on scratch clones and I reviewed both; the lock phase ran as five scripts (`r116_a.sh`, `r116_lab.sh`, `r116_commit.sh`, `r116_default.sh`, `r116_c.sh`), each rehearsed before the lock. "
        "The full default suite rehearsed on a COPY of the code clone (not the clone itself while the agent edits it) takes about 8 minutes on an idle machine and needs the fingerprint recorded in the copy first: six `test_adapter_fingerprint` tests are red while it is not (expected, not a regression). "
        "**How to apply:** give lock-phase tools the label as an argument (`r116_lockcopy.py <lock> <copy> <item>`, `r116_model.py <W> <before|after> <label>`), take the «after» model measure before the first dry run (it sits at the head of `r116_c.sh`), "
        "and compare the real preview with the rehearsal preview after masking hashes, dates and numbers (`$W/tmp/r116_cmp.py`): 0 differing lines this run, so only the key rows with their real values had to be read. "
        "A background command of the harness may be cut at its timeout: start the suite detached (`nohup … &`) and wait for its `.done` file in a foreground loop.\n"),
    "amc-closing-library-gotchas.md": (
        "\n\n**Run 116.** Since this run `c.journal` and `_simple` assert the cell count of an inserted row and `c.write()` reports schedule problems of «Lịch» (`$W/tmp/r116_libcheck.py` proves both sides). "
        "The gap to the previous release must be measured between DATES: the lock fell on the day after (00:13 against a release at 23:15) and the old minute arithmetic gave a negative gap (found by the rehearsal, fixed before the lock). "
        "A write time carries the day of the WRITE (`WDAY`), not the day of the lock. `c.fact` needs a float for a seconds value written with a comma (`float(seconds)`). `c.pytest_log` needs a `pytest exit=` line. "
        "`r106_readdelta.py` reads the preview next to the `run_close.py` the script imported (in a rehearsal that is the copy inside the temporary W). A count in an agent's report is a claim: the code report said nine SQLite guards, the diff has seven.\n"),
    "amc-read-the-preview-not-only-the-lint.md": (
        "\n\n**Run 116.** The rehearsal preview said `problems 0`; reading all 183 wrapped lines found six faults the lint cannot see: «9 hàm SECURITY DEFINER» (nine functions, four of them definer), write times labelled with the day of the lock, "
        "the lab sentence still at «thanh toán ở mức 1», the scope sentence lost from «Hạng mục đang làm» when its row was rewritten whole, «mười tệp» for nine, a missing closing bracket. **How to apply:** read the ARCHIVE rows too (journal, fingerprint table, measurements), "
        "read the row a script replaces WHOLE for what the old row carried, and when a row repeats standing clauses check each stands once (`$W/tmp/r116_dupes.py`).\n"),
}
for name, clause in CLAUSES.items():
    path = MEM / "feedback" / name
    raw = path.read_bytes()
    eol = eol_of(raw)
    text = raw.decode("utf-8")
    assert "Run 116" not in text, f"{name} already has a run 116 clause"
    path.write_bytes((text.rstrip("\r\n") + eol + clause.replace("\n", eol)).encode("utf-8"))
    print(f"{name}: clause of {len(clause)} characters appended")

index = MEM / "MEMORY.md"
raw = index.read_bytes()
eol = eol_of(raw)
text = raw.decode("utf-8")
HOOKS = [
    ("the state, hazards, closing models and per-run history are in the note; user writes Vietnamese",
     "state after run 116: HEAD `a41a73b`, AD-59 part one has its code (floor 1253/769/484/43), its page is next; the state, hazards, closing models and per-run history are in the note; user writes Vietnamese"),
    ("`auto_lab.py migrate`. (per-run detail:", "`auto_lab.py migrate`; run 116: a PL/pgSQL variable named like a column is ambiguous and SQLite cannot show it — prefix variables; a red lab arm = keep its logs, drop the draft objects of that version, record the fingerprint again, migrate again. (per-run detail:"),
    ("(two AD-60-labelled tools failed or overwrote files under the lock; 102 seconds held)",
     "(two AD-60-labelled tools failed or overwrote files under the lock; 102 seconds held); run 116 (a code run): code and records script written by agents on clones and reviewed, the default suite rehearsed on a copy with its fingerprint recorded (about 8 minutes when idle), 17 minutes held"),
    ("numbers in backticks still need facts. (per-run detail:",
     "numbers in backticks still need facts; since run 116 `c.journal` counts cells and `c.write()` checks the schedule row, the gap to the previous release is measured between dates. (per-run detail:"),
    ("AMC closing scripts: `problems 0` is not proof. (per-run detail:",
     "AMC closing scripts: `problems 0` is not proof; run 116: six wording faults found by reading a clean preview, and the real preview compared with the rehearsal's after masking values. (per-run detail:"),
]
for a, b in HOOKS:
    assert text.count(a) == 1, (a[:60], text.count(a))
    text = text.replace(a, b)
index.write_bytes(text.encode("utf-8"))
print(f"MEMORY.md: {len(HOOKS)} hooks updated, {len(raw)} -> {len(text.encode('utf-8'))} bytes")
