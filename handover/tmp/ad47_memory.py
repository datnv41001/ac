"""Add the tenth scheduled run to the AMC memory note and refresh the index line. Usage: ad47_memory.py <memory dir>"""

import sys
from pathlib import Path

folder = Path(sys.argv[1])
note = folder / "amc-project-location-and-env-caveats.md"
lines = note.read_text(encoding="utf-8").split("\n")
anchor = [i for i, line in enumerate(lines) if line.startswith("- Pushing `main` to GitHub")]
ninth = [i for i, line in enumerate(lines) if line.startswith("- Ninth scheduled run (lock item `AD-25`")]
order = [i for i, line in enumerate(lines) if line.startswith("- Next run order written in the ledger: AD-47 first")]
assert len(anchor) == len(ninth) == len(order) == 1, (anchor, ninth, order)
lines[order[0]] = ("- Next run order written in the ledger: AD-34 (inventory the evaluation assets under `docs/evaluation` and `tests/evaluation`, the capability "
                   "register; table of 21 criteria ↔ existing tooling ↔ what must be built; research item with a 15-field brief; no model call without a budget in the "
                   "brief), then AD-46 (decide fact order in `app/business_knowledge.py` `resolved()` with a test, before the benchmark), then AD-35.")
lines[anchor[0]:anchor[0]] = [
    "- Tenth scheduled run (lock item `AD-47`, 19:40 to 19:55 on 2026-12-11, fourteen minutes): `scripts/auto_lab.py` `processes()` fixed (code `9c46e1f`, ledger "
    "`a79572d`). Measured first: Windows PowerShell writes redirected output in IBM437 unless the command starts with `[Console]::OutputEncoding=[Text.Encoding]::UTF8; ` "
    "— then it is proper UTF-8 with Vietnamese intact. The listing now asks for UTF-8, reads bytes and decodes itself (`decode(\"utf-8\", \"replace\")`), returns \"\" when "
    "the command fails or PowerShell is missing; `tests/test_auto_lab.py` (3 tests) is in the default suite; real reproduction exits 0 in both Python modes. "
    "Default floor now 956 collected, 621 passed, 335 skipped, 43 subtests. Ledger: 48 items, DONE 8. Counters: 10 productive, 4 BUSY, 1 BLOCKED, 2 since review 8.",
    "- 19:40 and 19:45 on 2026-12-11: `CronList` and the prompt-copy check still said `paused` / `enabled: 0`, yet the 19:40 scheduled prompt arrived and the run "
    "completed. The flag in the app is not a reliable signal on its own: an arriving automation prompt is the trigger; report the disagreement to the owner instead of "
    "waiting for the flag to change.",
    "- Lessons from that run: (1) shared closing helpers live in `..\\tmp\\run_docs_lib.py` (`replace_row` refuses a replacement that loses its first cell or, for a table "
    "row, its closing pipe; `summary_of` returns seconds without the unit) — per-run scripts should import it and stay short; (2) match a row by a prefix that is stable "
    "across runs (a timestamp inside the prefix breaks the match); (3) never patch a script with a blanket \"replace every line equal to X\" — four lines matched and "
    "two were legitimate; patch by exact context or line number with an assertion; (4) record RED in its own log when the test is written, and do not reach for `git "
    "stash`/`reset` to re-check it — I ran `git stash` then `pop` once by habit; the tree was intact (stash list empty, fix present) and I disclosed it in the ledger; "
    "(5) any helper that shells out to PowerShell on this machine must read bytes and decode itself, never `text=True`; (6) reading the ledger: a section-by-section diff "
    "against the last version read in full (script comparing `git show <commit>:docs/AMC-AUTO-DEV-LEDGER.md` with the working file) shows which sections changed, so only "
    "those need reading again.",
]
note.write_text("\n".join(lines), encoding="utf-8")

index = folder / "MEMORY.md"
text = index.read_text(encoding="utf-8")
start = text.index("THE SCHEDULE WAS FOUND PAUSED IN THE APP at 19:25")
tail = "then AD-34, AD-46, AD-35;"
end = text.index(tail)
assert start < end
new = ("the app showed the schedule as PAUSED (19:25) while scheduled prompts kept arriving (19:40) — treat an arriving prompt as the trigger and report the flag; the tenth "
       "run (19:40–19:55) closed AD-47 (`run-status` no longer fails on non-ASCII PowerShell output; code `9c46e1f`, HEAD `a79572d`; default floor 621 passed, 335 skipped); "
       "NEXT: AD-34 (21-criteria table; brief with model budget before any call), then AD-46, AD-35;")
index.write_text(text[:start] + new + text[end + len(tail):], encoding="utf-8")
print("memory note and index updated")
