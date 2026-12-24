"""Run 106, the memory note: the head of the state bullet (the part before «Owner decisions still open:») is rebuilt for run 106 from
files (Git, the labels, the agent metadata copy, the closing facts, the spot check when its file exists); the sentences that still hold
(review findings, page hazards, the shared evidence folder, how to read a preview, closing models) are cut from the old head by their
openings, never retyped. The tail from «Owner decisions still open:» is carried unchanged. The index line of MEMORY.md stays as it is.
Dry by default (writes r106-memory-dry.txt); --write applies.
Usage: r106_memory.py <memory dir> <W> <repo> [--write]"""
import json
import re
import subprocess
import sys
from pathlib import Path

MEM, W, repo = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
WRITE = "--write" in sys.argv[4:]
NOTE = MEM / "amc-project-location-and-env-caveats.md"
MARK = "Owner decisions still open:"
E = W / "evidence" / "AD-60"
note = NOTE.read_text(encoding="utf-8")
lines = note.split("\n")
hits = [i for i, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(hits) == 1, hits
old = lines[hits[0]]
assert old.startswith("- Current state after run 105 (15/12/2026 04:54, HEAD `fbe74e9`;") and old.count(MARK) == 1
oldhead = old[:old.index(MARK)]
tail = old[old.index(MARK):]
assert " Standing hazards:" not in tail


def between(text, start, end):
    assert text.count(start) == 1 and text.count(end) == 1, (start[:40], text.count(start), end[:40], text.count(end))
    i, j = text.index(start), text.index(end)
    assert i < j, (start[:30], end[:30])
    return text[i:j]


def swap(text, a, b):
    assert text.count(a) == 1, (a[:50], text.count(a))
    return text.replace(a, b)


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


labels = dict(part.split("=", 1) for part in (E / "labels-106.txt").read_text(encoding="utf-8").strip().split("\n") if "=" in part)
REC = git("log", "-1", "--format=%h").strip()
assert git("log", "-1", "--format=%s").startswith("AD-60 run 106 records")
assert git("rev-parse", "--short", "HEAD~1").strip() == "0a26104"
facts = json.loads((E / "closing-facts-106.json").read_text(encoding="utf-8"))
NOLOCK = facts["counters_after"][3]
SINCE8, SINCE32 = facts["counters_after"][4], facts["counters_after"][5]
FLOOR = facts["floor"]
SECONDS = facts["suite"]["seconds"].replace(".", ",")
G8, G10, G11, G15 = facts["grown"]["8"], facts["grown"]["10"], facts["grown"]["11"], facts["grown"]["15"]
meta = json.loads((E / "agent-106-metadata.json").read_text(encoding="utf-8"))
TOKENS, USES, SECS = meta["totalTokens"], meta["totalToolUseCount"], round(meta["totalDurationMs"] / 1000)
spot_file = E / "spotcheck-106.txt"
spot = re.search(r"RESULT: spotcheck-106: (\d+) ok, (\d+) failed", spot_file.read_text(encoding="utf-8")) if spot_file.exists() else None
assert spot is None or spot.group(2) == "0", spot and spot.group(0)
SPOT = f"Spot check {spot.group(1)} ok. " if spot else ""

FINDINGS = between(oldhead, "Review findings to carry:", "Page hazards found in runs 100 to 102")
PAGEHAZ = between(oldhead, "Page hazards found in runs 100 to 102", "Stale rows reported and NOT edited:")
PAGEHAZ += ("Page hazard of run 106: a journey appended to the file must keep the whole decorator line `@pytest.mark.parametrize(\"api\", [\"sqlite\"], indirect=True)` "
            "(without `indirect=True` the test receives the string «sqlite» and the error shows at fixture setup); dates print «05/11/2026» (helper `day()`), datetimes «09:30 20/12/26»; "
            "`crypto.subtle` (the digest of a receipt file) exists only in a secure context (localhost or https), so the page keeps a field to write the digest by hand. ")
STALE = between(oldhead, "Stale rows reported and NOT edited:", "EVIDENCE FOLDER OF AD-60 IS SHARED")
SHARED = between(oldhead, "EVIDENCE FOLDER OF AD-60 IS SHARED", "BEFORE THE RECORDS WRITE of a run:")
BEFORE = between(oldhead, "BEFORE THE RECORDS WRITE of a run:", "Run the default suite with tracebacks short")
BEFORE += ("A character-level diff of two long rows cannot be read: read word-level spans with the words on both sides (`$W/tmp/r106_readdelta.py <repo> <preview> <out>`, "
           "then cut the long sheet rows to their changed end). Two more anchors typed from memory failed at run 106 (a «never»/«nothing» fallback in a parser, a subscript typo in three f-strings): compile and run the first dry run early. ")
TRACE = between(oldhead, "Run the default suite with tracebacks short", "CLOSING A RUN:")
CLOSING = between(oldhead, "CLOSING A RUN:", "Standing hazards: never leave")
CLOSING = swap(CLOSING, "`r105.py` (a run that adds the next page part",
               "`r106.py` (a run that decides a design question: a decision row in archive part B and the requirement written into the sheet BEFORE any code, plus the last page part: "
               "the floor keeps its numbers, six sheet fields grow, a decision row, journey measures), `r105.py` (a run that adds the next page part")
CLOSING = swap(CLOSING, "`r105_labels.py`, `r105_receipt.py`, `r105_spotcheck.py`, `r105_evidence.py`, `r105_hash_flow.py`",
               "`r105_labels.py`, `r105_receipt.py`, `r105_spotcheck.py`, `r105_evidence.py`, `r105_hash_flow.py` and their run-106 copies `r106_labels.py`, `r106_receipt.py`, "
               "`r106_spotcheck.py`, `r106_evidence.py`, `r106_hash_flow.py`")
NEXT = ("NEXT (run 107, lock `AD-60`): the run OPENS WITH REVIEW 8 number 13 (the eighth productive run since review 12; written from numbers computed by script; the note goes "
        "above the older reviews and above the run table of archive part A, and the counter «since review 8» is reset there; models `$W/tmp/r90.py` (review with page), `r82.py` "
        "(review with item work), `r99.py`, `r66.py`); AFTER the review take the lock with code `AD-60` and write the module doc `docs/INFLUENCE-OPERATIONS.md` after "
        "`docs/PR16-ONBOARDING.md` for the five parts as built (documents only: model `$W/tmp/r91.py`; names taken by script from the code; module docs are committed on their own "
        "before the guard). Run 108: code of the withdrawal path — migration v7 of the influence line: `withdrawn` in the two CHECK constraints, transition declared -> withdrawn by "
        "staff with a reason of 1..240 characters recorded in the audit event `influence.outcome_withdrawn`, route `PUT …/outcomes/<id>/withdraw` with the reason and "
        "`expected_version` (409 for a second withdrawal, a reconciled outcome or a stale version), totals ignore a withdrawn outcome, tests on SQLite and the lab, mutations on the "
        "lab, fingerprint append, the startup test of the line updated — then the page button «Rút lại» and a journey step. Then the MKT-14 matrix line and the closing of AD-60 at L3 "
        "in lab (models `r79.py`, `r86.py`) rerunning ALL browser journeys and the FULL PostgreSQL suite in that closing run (last full run at run 73); after AD-60: AD-59, AD-61. "
        "Field 8 of the AD-60 sheet holds the withdrawal requirement since run 106 (written before the code). ")
OWED = ("Owed design question of part five: DECIDED at run 106 (decision row in archive part B): a declared outcome is never edited; a wrong one is withdrawn and declared again. "
        "Still open for the owner: no path to correct a RECONCILED outcome. ")
HEAD = (
    f"- Current state after run 106 (15/12/2026 {labels['AT']}, HEAD `{REC}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    "RUN 106 (`AD-60m`, item `AD-60`) DECIDED the owed design question and DREW PAGE PART FIVE (measured outcomes) of `#/influence` at `0a26104` (item commit of 05:44:58: "
    "`app/static/influence-desk.js`, `app/static/influence-desk.css`, `tests/browser_influence_execution.py`; no Python, no fingerprint change: `259476d9cfb0`, 214 keys): the fifth block of "
    "the execution panel of a handed-over brief: staff from the editor role declare what a post reached, about one prospect or one draft, with the source of the figures and its date; the "
    "page computes the SHA-256 digest of a receipt file chosen by the user (the file is read by the browser and not sent) and reconciles a declared outcome once from the version read; "
    "the totals (reconciled, declared) are the server's; the client contact reads only. Journey `test_staff_declare_outcomes_and_reconcile_one_with_a_receipt_from_the_page` red on the old "
    f"page (1 failed; one earlier run errored at fixture setup because `indirect=True` was missing), green on the new page; all five journeys of the file 5 passed in {facts['journeys']['all']['seconds']} s; "
    f"the brief journey 1 passed. Default suite on the clean tree `0a26104`: {FLOOR[0]} collected, {FLOOR[1]} passed, {FLOOR[2]} skipped, {FLOOR[3]} subtests, exit 0 ({SECONDS} s): the floor keeps its numbers. "
    f"Records `{REC}` (ledger 20 rows changed, none new; archive 4 new lines: 1 decision row, 1 journal row, 2 measure rows; lesson 154): six sheet fields grow (8 +{G8}, 10 +{G10}, 11 +{G11}, 15 +{G15}, "
    "under the caps of review 12). DECISION (archive part B): a declared outcome is never edited; a wrong one will be WITHDRAWN by staff from the version read, with a reason, and declared again "
    "(status `withdrawn` counts in no total and stays readable; a reconciled outcome takes no change as before); the database keeps post, figures, source and author of an outcome (column grant and "
    "trigger `influence_outcome_fixed` of migration 6, pinned by negative tests), so correcting in place was rejected; the requirement sits in field 8 of the sheet BEFORE any code. Wording fix: "
    f"the opening of «Hạng mục đang làm» no longer says «đang làm … đang làm» (found by the full read). Lock 05:32:59 -> {labels['RELEASE']}. The read-only agent (Explore: no Write tool, its report is inline "
    f"and was saved verbatim) read the whole ledger (503 wrapped lines; {TOKENS} tokens, {USES} tool uses, {SECS} s); the main session did not read the ledger itself (identity by delta, each row to edit "
    f"read whole). {SPOT}"
    f"Counters: 106 with the lock, 104 with progress, 2 failed (runs 71 and 98), {NOLOCK} without the lock, {SINCE8} since review 12, {SINCE32} since ra 32 #3; next review 8 (#13) OPENS run 107, next ra 32 (#4) "
    "at the head of run 131 (each failed or lockless run moves them by one run). Items 62, DONE 24, OPEN 34, IN_PROGRESS 1 (AD-60), BLOCKED-OWNER 3. AD-60 IN_PROGRESS: code of five parts (1 `7f27941`, 2 `08940d2`, "
    "3 `2d4fb97`, 4 `ecc2f15`, 5 `26253da`), page part one (prospects) at `152d649`, part two (drafts) at `1843293`, part three (agreements) at `68762f4`, part four (event tasks) at `e7c2ee0`, part five "
    "(measured outcomes) at `0a26104`; LEFT: code of the withdrawal path (migration v7) and the page button «Rút lại», the module doc, the closing at L3. "
    + NEXT + OWED
    + "Carried question of part two (decision of run 94, open for the owner or the next ra 32): dates, addresses and phone numbers of a letter count as figures of the scope check. "
    + FINDINGS + PAGEHAZ + STALE + SHARED
    + BEFORE + TRACE + CLOSING
    + "Standing hazards: never leave `env` alone on a line, release the lock only with the run's own token and never end a turn with it held, no `python3` (pinned 3.12.16 interpreter; Windows paths via "
    "`cygpath -m`), derive the counters of ledger section 0 by script, never type them; a scheduled activation can stall a running turn while the lock ages: when a stalled turn resumes after a long time, "
    "close short with the real measures and release, no new work; CronList of the session showed cronExpr `*/30` (a 30-minute cadence) while the prompt says 15 minutes (seen at run 103, not changed, "
    "reported to the owner); items 62, DONE 24. "
)
assert not re.search(r"(carry:Review|102Page hazards|edited:Stale|SHARED EVIDENCE|run: BEFORE|short Run the default|A RUN: CLOSING)", HEAD), "an opening was prefixed twice"
new = HEAD + tail
dry = [f"state bullet: {len(old)} -> {len(new)} chars (head {len(HEAD)}, carried tail {len(tail)}); spot sentence: {bool(SPOT)}", HEAD, "----- carried tail (first 300): " + tail[:300]]
out = "\n".join(dry) + "\n"
if WRITE:
    lines[hits[0]] = new
    NOTE.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print("memory written: state bullet", len(new), "chars; spot sentence:", bool(SPOT))
else:
    (W / "tmp" / "r106-memory-dry.txt").write_text(out, encoding="utf-8", newline="\n")
    print("dry:", dry[0])
