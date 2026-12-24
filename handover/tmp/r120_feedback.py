"""Run 120: append the «Run 120» clauses to four feedback memory files and their hook lines in MEMORY.md (appending only;
every anchor must stand exactly once; backups in $W/logs/memory-before-r120/feedback/). Run after r120_memory.py.
Usage: r120_feedback.py <memory dir> <W>"""
import shutil
import sys
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
BK = W / "logs" / "memory-before-r120" / "feedback"
BK.mkdir(parents=True, exist_ok=True)
assert not (BK / "done.txt").exists(), "the feedback of run 120 was written once already"

ADDS = {
    "feedback/amc-rehearse-before-lock.md": (
        "\n\n**Run 120.** A red proof stands only for the exact test file that ran: I changed the journey file after the agent's red run "
        "(docstring order, one added audit) and had to run red again with the final file on the old page before green on the new. The "
        "records rehearsal used placeholder item files, so the real asserts of the closing tools (page needles, the one-line rule of the "
        "journey file) never ran before the lock. **How to apply:** gate the placeholder branches on `PLACEHOLDER=1`, not on `REHEARSAL=1`, "
        "and rehearse with the REAL item files (`SRC` of the rehearsal script); when a rule says «no deleted line» but a docstring must grow, "
        "allow exactly the closing line of the module docstring and prove the old journeys byte-identical from the first decorator on "
        "(`NEW[NEW.index(MARK):].startswith(OLD[OLD.index(MARK):])`). An anchor typed from memory failed («of this run's» against the file's "
        "«this run's»): the patch asserted `count == 1` before writing and nothing was written — print the real snippet first. A patch tool "
        "for the records was applied in three rounds, each from a known state behind its own marker file (`r120m_patch1.py` … `r120m_patch3.py`).\n"),
    "feedback/amc-read-the-preview-not-only-the-lint.md": (
        "\n\n**Run 120.** The preview of a clean rehearsal (`problems 0`) measured 83 KB in 35 lines (three rows of ten thousand characters). "
        "I read it through a changed-passages view instead of whole: every new or changed row between the ledger of the previous commit and "
        "the records commit, only the inserted or replaced passages with 90 characters of context on both sides, whole rows when they have "
        "no counterpart (`$W/tmp/r120m_previewdiff.py`, difflib; a near row in the archive is no counterpart — print those whole). Five "
        "wording faults hid behind `problems 0`: «hành trình Chromium ba hành trình», two colons in a row («… lượt này: dòng «Lab»: cụm …»), "
        "parentheses nested inside a parenthetical (the row «Lab»), a claim that the field-8 amendment «is that sentence» of field 6, and a "
        "sentence about positions («ở đầu lẫn cuối») that I kept only after checking the offsets by command. **How to apply:** after each "
        "wording round regenerate the view and grep the repaired passages; a claim about where something stands is checked by command.\n"),
    "feedback/amc-browser-journey-import-file-client-fixture.md": (
        "\n\nRun 120: a page whose old journeys assert exact button lists (`get_by_role(\"button\")` equals a fixed list) and look controls up "
        "by substring labels grows only OUTSIDE the counted scopes: new containers after the asserted ones, shown only with a subscription, "
        "no new button named like an old one, no «gói» in a label of the subscribe form, nothing written by a preview (so no re-read is "
        "needed). Every NEW state of the page needs its audit at three widths, light and dark: the subscribe form with its new input on the "
        "EMPTY page had none until I added it. A literal the sheet and three closing tools look for («Ghi một dòng tín dụng») was absent "
        "from the page (0 occurrences): grep each such literal in the page before the lock; the fix was a heading above the form.\n"),
    "derive-counters-and-silent-checks.md": (
        "\n\nRun 120: a pre-lock log named with the run-label prefix (`logs/AD-59f-labver-before-lock.out`) collided with the closing "
        "tool's assert «no lab version read under this label» — a log written before the lock gets a name without the label "
        "(`r120-labver-before-lock.out`). A tool that heads a pytest log with a first line must take the log's own line ending (pytest's "
        "stdout on Windows is CRLF) and count the body bytes from after that ending. Every count quoted in a repair text comes from the "
        "closing script at run time (`VK0.count(phrase)` asserted against the number I had measured by hand), never from my notes.\n"),
}
for name, text in ADDS.items():
    path = MEM / name
    raw = path.read_text(encoding="utf-8")
    assert "Run 120" not in raw, f"{name} already carries run 120"
    shutil.copy2(path, BK / path.name)
    eol = "\r\n" if "\r\n" in raw else "\n"
    path.write_bytes((raw.rstrip("\r\n") + text.replace("\n", eol)).encode("utf-8"))
    print("appended", name, len(raw), "->", path.stat().st_size, "bytes")

index = MEM / "MEMORY.md"
iraw = index.read_text(encoding="utf-8")
shutil.copy2(index, BK / "MEMORY.md.after-state")
HOOKS = [
    ("apply from the agent's originals once behind a marker file",
     "apply from the agent's originals once behind a marker file; run 120: rehearse with the REAL item files (gate placeholder branches on "
     "`PLACEHOLDER=1`), and repeat red and green after every edit of the test file — a red proof stands only for the file that ran"),
    ("a «stale action refused» step must follow the other party's change (run 72)",
     "a «stale action refused» step must follow the other party's change (run 72); run 120: new controls go outside scopes that old journeys "
     "count (exact button lists, substring labels); audit every new page state at three widths, light and dark; grep each literal a closing "
     "tool looks for in the page"),
    ("report it, never assert every agent completed.",
     "report it, never assert every agent completed. Run 120: five wording faults found again behind `problems 0` by reading only the CHANGED "
     "passages of an 83 KB preview (difflib against the previous commit's rows with 90 characters of context: `r120m_previewdiff.py`)."),
    ("run `date` instead of estimating time; run 119: count a delta per file by `pytest --collect-only` before writing «all from the new file» "
     "(13, not my mental 12); read sheet times from Git",
     "run `date` instead of estimating time; run 119: count a delta per file by `pytest --collect-only` before writing «all from the new file» "
     "(13, not my mental 12); read sheet times from Git; run 120: an anchor typed from memory failed («of this run's») — the patch asserted "
     "count == 1 and wrote nothing; a pre-lock log gets a name without the run-label prefix (`AD-59f-labver-…` tripped the closing assert)"),
]
for a, b in HOOKS:
    assert iraw.count(a) == 1, (a[:50], iraw.count(a))
    iraw = iraw.replace(a, b)
index.write_text(iraw, encoding="utf-8", newline="")
(BK / "done.txt").write_text("feedback of run 120 written\n", encoding="utf-8")
print("MEMORY.md hooks updated:", len(HOOKS))
