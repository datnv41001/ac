"""Run 100: append what this run taught to four memory notes (append-only; each file must not hold its marker yet).
Dry by default (prints the lengths); --write applies. Usage: r100_feedback.py <memory dir> [--write]"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])
WRITE = "--write" in sys.argv
ADD = {
    "feedback/amc-closing-library-gotchas.md": (
        "**Added in run 100 (2026-12-14):**",
        "**Added in run 100 (2026-12-14):** (77) `release_text.py <repo> <out> <run> @<title file PATH>`: the text after `@` is a path; run 100 passed the title text itself, the tool stopped before anything was released, and `run_release.py` then had no release text (rerun with the path). "
        "(78) A dry run can run while the default suite is still running: `--dry --provisional` reads a placeholder of the suite log (model `r100.py`; `DLOG` is chosen by the flag); the real write reads the real log and asserts that its last line starts «suite end ». "
        "(79) The preview holds ONLY the changed lines: rows that just gain a sentence are compared as whole strings with `git show HEAD:` (`r100_check_rows2.py`), and the changed region of a long row is read whole (`r100_regions.py`); diff fragments (`r100_delta.py`) are a lead, not a reading. "
        "(80) `c.brief()` on a sheet row that already holds numbers needs `trust_text(row)` first, or the lint stops with «NUMBER NOT A FACT: 004» (a migration file name inside the row). "
        "(81) In the facts file the keys of a runs dict come back as strings (`J['runs'][str(n)]`): the first spot check of run 100 stopped on that, and its row comparison first assumed that the preview holds the whole ledger. "
        "(82) Helper scripts take their paths as arguments: a python heredoc that reads `sys.argv` without arguments fails (twice in run 100) — write the script with the Write tool, `py_compile`, then run it. "
        "(83) In a `sed` replacement `&` is the whole match (a one-line patch of a check script doubled its text); write `ok = ok and …` instead of `ok &= …` when patching by sed. "
        "(84) `r41_hashes.py` runs last: the evidence script copies the tools named `rNN*` of the run, so it runs again after a late tool.",
    ),
    "feedback/amc-read-the-preview-not-only-the-lint.md": (
        "**Run 100 (2026-12-14):**",
        "**Run 100 (2026-12-14):** the provisional preview was checked two ways: whole-string comparison of the twelve rows that only gain a sentence or swap one passage (12 ok), and reading the changed region of each long row whole. "
        "The reading caught one sentence: after «làm trang … theo bảng màn hình ↔ route ↔ vai (review 8 lần thứ 12)» was rewritten, the parenthetical about review 8 stayed attached to the table instead of the order (now «quyết định của lượt 100; thứ tự của review 8 lần thứ 12»). "
        "Typed counts in my own checks were wrong three times (6 and 7 for «rows inside the sheet», 2 for «complete provisional dry runs»): list the rows and read them, do not count them by hand. "
        "A dry-run log whose last line says «dry run complete» can still hold problems (the first dry run of run 100 stopped on the lint): read the lines before it. "
        "A citation found in a draft («quy định (f) của review 11») was checked against the archive before the write: review 11, point 8, clause (f).",
    ),
    "feedback/amc-browser-journey-import-file-client-fixture.md": (
        "**Run 100 (2026-12-14), page of AD-60 part one:**",
        "**Run 100 (2026-12-14), page of AD-60 part one:** (a) in Chromium a button inside a CLOSED `<details>` has a non-null `offsetParent`: the focus return sent focus to an invisible button — «shown» must be `!b.disabled && !b.closest('details:not([open])')`; "
        "(b) the form helper sets `required` on every field it builds: a field required only under a condition (the reason of a rejection) needs `required=false` right after creation, else an approval cannot be sent; "
        "(c) `to_be_required` does not exist in this Playwright version: read `el.required` through `evaluate`; "
        "(d) the POST of a brief item returns the brief VIEW, not the item view: read the item from `GET place`, and `item_id` is not the brief id; "
        "(e) do not reassign the page variable that helper closures use (`first` was reassigned to the worker page in three red runs); "
        "(f) the execution panel was added as a closed `<details>` inside the brief card, so the existing journey `tests/browser_influence.py` (zero buttons in a handed-over card) stayed green; "
        "(g) run the default suite in the background on the clean tree of the item commit and wait for it with a foreground poll loop while writing the closing script (lock held 35 minutes).",
    ),
    "feedback/amc-schedule-arrivals-stall-a-running-turn.md": (
        "**Run 100 (2026-12-14):**",
        "**Run 100 (2026-12-14):** the same pattern a second time: the agent was launched right after the lock (back at lock age 3 minutes 29 seconds), the default suite ran in the background and was waited for with a foreground poll loop while the closing script was written and its dry run read; the lock was released after 35 minutes and no activation was tallied during the hold.",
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
