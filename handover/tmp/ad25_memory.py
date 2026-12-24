"""Add the ninth scheduled run to the AMC memory note and refresh the index line.

Usage: ad25_memory.py <memory dir>
"""

import sys
from pathlib import Path

folder = Path(sys.argv[1])
note = folder / "amc-project-location-and-env-caveats.md"
lines = note.read_text(encoding="utf-8").split("\n")
anchor = [i for i, line in enumerate(lines) if line.startswith("- Pushing `main` to GitHub")]
assert len(anchor) == 1, anchor
old_tail = ("the NEXT run must begin with the management review (ledger section 5), record it in archive part A and reset the «review 8» counter, "
            "then open AD-25 with a brief that states the model budget.")
eighth = [i for i, line in enumerate(lines) if line.startswith("- Eighth scheduled run")]
assert len(eighth) == 1 and old_tail in lines[eighth[0]], (eighth, old_tail in lines[eighth[0]])
lines[eighth[0]] = lines[eighth[0]].replace(old_tail, "(The ninth run below did the review and closed AD-25.)")
lines[anchor[0]:anchor[0]] = [
    "- Ninth scheduled run (lock item `AD-25`, 18:57 to 19:38 on 2026-12-11): the eight-run management review is in archive part A (findings: 259 working minutes over 8 runs "
    "for 170 lines of product code — too much went to bookkeeping and scaffolding; stop writing a new 300–440-line closing script per run; AD-44 and AD-45 are one question; "
    "focus shifts from plumbing to AI capability). AD-25 closed at L3: code `7fa3d1b` (`scripts/strategy_stability.py` pure `summarise()` + "
    "`tests/test_strategy_stability.py` in the default suite, journey `tests/browser_strategy_stability.py`, `drive()` now records request messages, two digests and seconds), "
    "ledger `f5f3c95`, HEAD `ba98a5c`. Measured on five WF-03 runs on one brief content: 5/5 complete, 15 calls, 0 failed, 2 301–2 308 tokens in / 257–273 out per run, "
    "2.2–6.4 s per call warm (16–22 s per run with fixture), 5/5 documents need editing (one `repetition` issue, 6 unresolved evidence statements each), all six model-written "
    "fields differ from the Studio suggestion in every run, no model text in the customer preview. The research and strategy inputs came in two versions (runs 1, 3 vs 2, 4, 5): "
    "`app/business_knowledge.py` `resolved()` iterates `sorted(claims)`, i.e. by revision UUID, so F1/F2 numbering and the prompt vary for identical brief content — new item "
    "AD-46 (decide fact order + test; do before the AD-35 benchmark). Three spare calls re-ran the M1 journey on the fixed policy (`1 passed`, chain 13/3/0). Default floor "
    "now 953 collected, 618 passed, 335 skipped, 43 subtests. Ledger: 48 items, DONE 7. Counters: 9 productive, 4 BUSY, 1 BLOCKED, 1 since review 8.",
    "- THE SCHEDULE IS PAUSED IN THE APP: `CronList` and my prompt-copy check showed `enabled: false`, `lifecycleStatus: paused` at 19:25 on 2026-12-11 (it was `active` at "
    "16:02). I did not pause it and did not call CronPauseSelf. Only the owner can resume it on the Automations page; I told the owner in the run-9 report. If the next message "
    "is not a scheduled prompt, do not create a new schedule.",
    "- Next run order written in the ledger: AD-47 first (small: `scripts/auto_lab.py` `processes()` crashes `run-status` with exit 1 under Python's UTF-8 mode when a listed "
    "python command line has non-ASCII text — PowerShell output decoded as UTF-8, then `.strip()` on `None`; add a test with sample bytes, then run the default suite), then "
    "AD-34 (inventory evaluation assets, table of 21 criteria; brief with budget before any model call), then AD-46, then AD-35.",
    "- Lessons from that run: (1) `auto_lab.py run-status` must not be called with `-X utf8` from a helper whose command line carries non-ASCII (title, note): pass such text "
    "through a file (`..\\tmp\\run_release.py <repo> <W> <item> <evidence folder> <text file>` writes the receipt BEFORE `run-end`); the ledger's own command has no `-X utf8` "
    "and is fine; (2) `replace_row(rows, prefix, new)` — the new text must start with the same `| prefix |`; I forgot it twice in one script, so make the helper assert "
    "`new.startswith(prefix)`; (3) a seconds helper that receives `\"365.61s\"` and prints `s` again yields `365,61s s` — keep units out of parsed numbers; (4) dry runs "
    "cannot see prose faults: after the real write, print the changed lines through Python (`git diff` piped into `python -c` with `sys.stdin.buffer`) — `cut -c` on UTF-8 "
    "turns the output into mojibake; (5) `..\\tmp\\run_guard.py <repo> <lock> <productive> <no-lock> <since-8> <since-32> <items> <done>` is the reusable pre-commit guard; "
    "(6) hash the model request, not only the output: two input versions pointed at a product cause with zero extra model calls (`sorted(claims)`, confirmed by a read-only "
    "query of `workforce_runs.knowledge->'c3_projection'->'facts'`); (7) `temperature` is 0 in the skill-library request, so identical prompts give identical outputs — "
    "output variation means input variation; (8) the stability journey takes about 16 s and 3 model calls per run when the model is warm (`AMC_STRATEGY_STABILITY_EVIDENCE`, "
    "`AMC_STRATEGY_STABILITY_RUNS=first-last`), so five runs fit in one foreground call; (9) keep the run-begin output as `logs/<ITEM>-run-begin.out` with the item code as "
    "passed to `--item`.",
]
note.write_text("\n".join(lines), encoding="utf-8")

index = folder / "MEMORY.md"
text = index.read_text(encoding="utf-8")
start = text.index("— M1 closed at L3 by the eighth run")
tail = "then AD-25 with a brief and model budget;"
end = text.index(tail)
assert start < end
new = ("— M1 closed at L3 (eighth run, 2026-12-11); the ninth run (18:57–19:38) did the 8-run management review and closed AD-25 (five WF-03 runs on one brief content: 5/5 "
       "complete, 5/5 need editing; code `7fa3d1b`, HEAD `ba98a5c`); two model-input versions traced to `sorted(claims)` in `app/business_knowledge.py` (AD-46); THE SCHEDULE "
       "WAS FOUND PAUSED IN THE APP at 19:25 and only the owner can resume it; the NEXT run does AD-47 first (`run-status` fails under `-X utf8` with non-ASCII python command "
       "lines), then AD-34, AD-46, AD-35;")
index.write_text(text[:start] + new + text[end + len(tail):], encoding="utf-8")
print("memory note and index updated")
