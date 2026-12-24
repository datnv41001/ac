"""Run 101: append what this run taught to four memory notes (append-only; each file must not hold its marker yet).
Dry by default (prints the lengths); --write applies. Usage: r101_feedback.py <memory dir> [--write]"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])
WRITE = "--write" in sys.argv
ADD = {
    "feedback/amc-closing-library-gotchas.md": (
        "**Added in run 101 (2026-12-14):**",
        "**Added in run 101 (2026-12-14):** (85) Demoting the previous head of «Sàn test»: the new text must END with the WHOLE old head («Trước đó, lượt <time> ngày <date> trên cây sạch `<tree>` (»). "
        "Run 101 matched the whole old head with a regex and replaced it, but ended its new text with «Trước đó, lượt » only: the link of the floor of run 100 lost «22:52 ngày 14/12/2026 trên cây sạch `152d649` («. "
        "The region printout skips the floor row and the whole-string comparison sat in the spot check, which runs after the commit: the defect reached the ledger and is an owed fix for run 102. Compare every changed row as a whole string in the DRY RUN. "
        "(86) Decision rows carry dd/mm/yyyy (`c.decision(f\"| {VDAY} | …\")`), journal rows carry ISO dates: the decision row of run 101 has an ISO date (archive part B mixes both; not edited). "
        "(87) A pytest verdict line can hold two counts («1 failed, 1 deselected in 4.38s», «1 failed, 1 passed in 20.48s»): a check that matches «N kind in Xs» from the start fails; match with an optional «, M other» part. "
        "(88) The preview of the real dry run can be diffed against the provisional preview (`r101-preview-diff.out`): only the write time and the suite seconds may differ. "
        "(89) A helper shared by journeys that reads a variable of a `with` block (`origin`) needs it as a parameter: the first run of the red journey of run 101 stopped on that NameError and is not evidence about the page (kept as `AD-60j-journey-red0-refactor.log`). "
        "(90) Helpers take arguments: an argument-less python heredoc fails (again); and one long f-string of an evidence script did not compile under 3.12.16 for no visible reason (plain concatenation by line number replaced it).",
    ),
    "feedback/amc-read-the-preview-not-only-the-lint.md": (
        "**Run 101 (2026-12-14):**",
        "**Run 101 (2026-12-14):** the preview was read through a region printout that skips the rows «another check compares as whole strings» — but that other check was the spot check, which runs after the commit. "
        "A lost «Trước đó» label in the floor row (the script replaced the whole earlier head instead of its opening) therefore reached the ledger; the spot check caught it one step too late and the fix is owed to run 102. "
        "Rule: every row the script changes is compared or read BEFORE the write; the spot check only repeats it afterwards. What worked: the real dry-run preview diffed against the provisional one (only the write time and the suite seconds differed).",
    ),
    "feedback/amc-browser-journey-import-file-client-fixture.md": (
        "**Run 101 (2026-12-14), page of AD-60 part two:**",
        "**Run 101 (2026-12-14), page of AD-60 part two:** (a) text inside a CLOSED `<details>` is read with `text_content()` / `all_text_contents()`; `inner_text()` gives an empty string because the part is not rendered; "
        "(b) an assertion about the blocks inside a panel goes after `open_panel` and after the expectation that waits for the panel to load (placed before, it finds no element and is red for a reason of the test); "
        "(c) the helpers of several journeys in one file live in one module-level function `tools(browser, origin, problems, out, readings, title, tenant)`; a variable of the `with` block (`origin`) is a parameter of it; "
        "(d) a journey of two tests in one file: run `-k` for the red on the old page and the whole file for the evidence run (two observation files); "
        "(e) a scope check names its findings by the kind the server returns («Trích dẫn «…»», «Số liệu 37%»): dates, addresses and phone numbers appear under «Số liệu» (design question of run 94 still open).",
    ),
    "feedback/amc-schedule-arrivals-stall-a-running-turn.md": (
        "**Run 101 (2026-12-14):**",
        "**Run 101 (2026-12-14):** the pattern held a third time: the agent was launched right after the lock (back when the lock was 6 minutes 23 seconds old), the default suite ran in the background on the clean tree of the item commit and was waited for with a foreground poll loop while the closing script was written and its dry run read; the lock was released after 22 minutes and no activation was tallied during the hold.",
    ),
}
for name, (marker, text) in ADD.items():
    p = MEM / name
    old = p.read_text(encoding="utf-8")
    assert marker not in old and chr(13) not in old, name
    new = old.rstrip("\n") + "\n\n" + text + "\n"
    assert new.startswith(old.rstrip("\n")), name
    print(f"{name}: {len(old)} -> {len(new)} chars, +{len(new) - len(old)}")
    if WRITE:
        p.write_text(new, encoding="utf-8", newline="\n")
print("written" if WRITE else "dry")
