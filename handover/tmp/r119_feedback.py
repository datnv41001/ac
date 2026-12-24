"""Run 119: append the «Run 119» clauses to four feedback memory files and their hook lines in MEMORY.md (appending only;
every anchor must stand exactly once; backups in $W/logs/memory-before-r119/feedback/). Run after r119_memory.py.
Usage: r119_feedback.py <memory dir> <W>"""
import shutil
import sys
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
BK = W / "logs" / "memory-before-r119" / "feedback"
BK.mkdir(parents=True, exist_ok=True)
assert not (BK / "done.txt").exists(), "the feedback of run 119 was written once already"

ADDS = {
    "feedback/amc-rehearse-before-lock.md": (
        "\n\n**Run 119.** A patch script whose NEW text contains its own anchor doubles the passage when it runs a second time (the item "
        "commit message and the evidence tool got a doubled paragraph before I restored the agent's originals). **How to apply:** keep the "
        "agent's originals in a folder (`$W/tmp/r119-agent-original/`), apply every patch from them exactly once behind a marker file the "
        "script refuses to overwrite, and compile-check after each round. A rehearsal workspace built with a fictitious lock start "
        "«release + N minutes» runs its REAL steps later than its placeholder log times once the clock passes that window: the ordering assert "
        "«the fingerprint is recorded before the migrate» then reads a false order — re-stamp the real logs of the rehearsal in lock-phase "
        "order before the dry run (`$W/tmp/r119m_restamp.py`). A new check of a spot check goes after the variables it reads (one inserted "
        "before `cp = …` raised NameError after an otherwise clean rehearsal). The time of a record comes from the clock of the file that "
        "recorded it (the append log's mtime), not from the committer date of a later commit.\n"),
    "feedback/amc-new-table-sqlite-vs-postgres.md": (
        "\n\nRun 119: the design brief for `003_balance.sql` named the migration file, the contract and the models but not the REGISTRATION in "
        "`migrations/apply.py` (the publisher runs each migration explicitly; the file is inside the fingerprint scope). The code agent followed "
        "the brief; the first lab rehearsal on the clone recorded a fingerprint and ran `auto_lab.py migrate`, which applied nothing "
        "(«Migrations and releases are current.»), and the lab arm gave 1 failure and 36 errors «Apply the PostgreSQL schema migrations before "
        "starting the API». **How to apply:** every migration brief lists `migrations/apply.py`; after `migrate` prints «current» read the line's "
        "version with one SELECT (`$W/tmp/r119m_labver.py <out file>`, lab env sourced, the DSN never printed) instead of trusting the message. "
        "A lab rehearsal on the clone that applies a migration leaves the SHARED lab at the new version before the lock: the order append → "
        "migrate still holds under the lock, but that migrate applies nothing more, so the records, the journal, the measurement row and both "
        "commit messages must say so (read the rehearsal log's time and the version from files). The rehearsal fingerprint equalled the real one "
        "(the same runtime tree): a free cross-check.\n"),
    "feedback/amc-read-the-preview-not-only-the-lint.md": (
        "\n\n**Run 119.** Reading the whole preview of a clean rehearsal (`problems 0`) found five wording faults: a phrase doubled across two "
        "parts of one row («Sổ đọc trọn bởi một tác tử chỉ đọc» in the read note and in the agents text), a read note without a full stop before "
        "the next sentence (the library then caught my fix as DOUBLE SPACE), a status phrase in English inside Vietnamese (use the ledger's "
        "earlier wording «tệp sử dụng của nó ghi trạng thái … không có số token vì bị dừng giữa chừng»), the same wrong time I had repaired in one "
        "row still standing in a second row, and parentheses inside parentheses. **How to apply:** after each wording round read the changed "
        "spans again; a reader's finding about one row is checked against every row by one grep over the ledger before the repair text is written. "
        "An agent that died on the usage limit has `totalTokens: null` and status `failed`: a closing tool must report that (the cost is unknown) "
        "and must not assert `status == completed` for every agent — the agent's tool would have crashed under the lock.\n"),
    "derive-counters-and-silent-checks.md": (
        "\n\nRun 119: before writing «all N new tests come from the new file», count by command: `pytest --collect-only -q <file>` on the clone "
        "gave 13 for the new file (my mental count said 12, and I nearly rewrote the reason text for a delta that did not exist) and the "
        "inventory file added none. Sheet times come from Git (`git show -s --format=%ci <sheet commit>`): the records of run 116 had written "
        "the records time where the sheet time belongs.\n"),
}
for name, text in ADDS.items():
    path = MEM / name
    raw = path.read_text(encoding="utf-8")
    assert "Run 119" not in raw, f"{name} already carries run 119"
    shutil.copy2(path, BK / path.name)
    eol = "\r\n" if "\r\n" in raw else "\n"
    path.write_bytes((raw.rstrip("\r\n") + text.replace("\n", eol)).encode("utf-8"))
    print("appended", name, len(raw), "->", path.stat().st_size, "bytes")

index = MEM / "MEMORY.md"
iraw = index.read_text(encoding="utf-8")
shutil.copy2(index, BK / "MEMORY.md.after-state")
HOOKS = [
    ("do everything that needs no lock first",
     "do everything that needs no lock first; run 119: a patch whose new text contains its anchor doubles the passage on a second run — apply "
     "from the agent's originals once behind a marker file; a rehearsal workspace whose fictitious lock starts before the real steps needs its "
     "real logs re-stamped (`r119m_restamp.py`)"),
    ("record the fingerprint again, migrate again. (per-run detail",
     "record the fingerprint again, migrate again; run 119: the brief omitted the registration of 003 in `migrations/apply.py` — the first lab "
     "migrate applied nothing; name it in every migration brief and read the lab's version with one SELECT (`r119m_labver.py`); a lab rehearsal "
     "that applies a migration leaves the lab at the new version before the lock: say so in the records (per-run detail"),
    ("against the real lock-phase order (which tree each step sees) before the first rehearsal.",
     "against the real lock-phase order (which tree each step sees) before the first rehearsal; run 119: five wording faults found by reading a "
     "clean preview (a phrase doubled across two parts of a row, a missing full stop, an English status phrase, the same wrong time in a second "
     "row, nested parentheses); an agent dead on the usage limit has `totalTokens: null` — report it, never assert every agent completed."),
    ("run `date` instead of estimating time",
     "run `date` instead of estimating time; run 119: count a delta per file by `pytest --collect-only` before writing «all from the new file» "
     "(13, not my mental 12); read sheet times from Git"),
]
for a, b in HOOKS:
    assert iraw.count(a) == 1, (a[:50], iraw.count(a))
    iraw = iraw.replace(a, b)
index.write_text(iraw, encoding="utf-8", newline="")
(BK / "done.txt").write_text("feedback of run 119 written\n", encoding="utf-8")
print("MEMORY.md hooks updated:", len(HOOKS))
