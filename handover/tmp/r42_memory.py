"""Memory update after run 42: four bullets in the project note, six targeted edits in the index file (five in the project line, one in the proposals line).
Usage: r42_memory.py <memory dir> <release time HH:MM> <records commit> [--write]
(without --write it only checks that every anchor is found once)"""
import sys
from pathlib import Path

folder, close, records = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
write = "--write" in sys.argv
assert len(close) == 5 and len(records) == 7, (close, records)
note = folder / "amc-project-location-and-env-caveats.md"
index = folder / "MEMORY.md"
text = note.read_text(encoding="utf-8")
rows = index.read_text(encoding="utf-8")

ANCHOR = "- Next run order written in the ledger after run 41: run 42 (lock item `AD-05`) opens with the FIFTH eight-run review"
bullets = [
    "- SUPERSEDED after run 42 (the fifth eight-run review changed the method): the order written after run 41 had run 42 do the review and then sweep the "
    "11 new routes and «17 unchecked fields» one route at a time. What happened: the review found that 17 undercounted (26 unchecked fields in 8 swept routes; "
    "54 with the new routes), decided to classify identifier fields by what they reference before writing tests (decision in archive part B), proposed G-9 to the "
    "owner, moved to one resource group per run, and made the per-run notes shorter from run 43.",
    f"- Forty-second scheduled run (lock item `AD-05`, token log `AD-05v-run-begin.out`, 15:10:00 to {close} on 2026-12-12, ledger close 15:26; commit `" + records + "` (records only: "
    "ledger sections 0, 7, 8, 11, 12; archive: review block 5, journal row, decision row, proposal G-9; lesson 75; matrix paragraph); no test or product file changed, so the default "
    "suite was not run (floor stays 1041 / 669 / 372 / 43 on `3aa97b5`); no model call; HEAD `" + records + "`, backup equal). The ledger was read in full after the context "
    "compaction, through a wrapped copy (`$W/tmp/r42_wrap.py <ledger> <out>`, 1800 characters a piece; lines reach 9 445 characters). FIFTH REVIEW (runs 34 to 41; "
    "`$W/tmp/r42_facts.py <repo> <W> <base> <end> <v2 json> <v3 json> <out facts json> <out cross json>` → `$W/evidence/AD-05/review8-5-facts.json`): all eight runs AD-05; "
    "243 minutes by the journal rows (one run of 90 because it was interrupted; the other seven 153 minutes, mean 21.9, longest 33); the window before 106; default suite 7 runs, "
    "3 528 seconds (38% of the steady time); 16 commits (8 documents only, 8 with tests), none touching `app/`; 7 test files, 8 functions (7 negative tests + the inventory pin); "
    "lessons 64 → 74; ledger 125 823 → 152 449 characters; brief fields 6, 10, 11, 14, 15 together 17 718 → 36 834. CORRECTION: the second inventory holds 28 routes and 54 "
    "fields; v3 minus v2 adds 29 fields to 9 old routes — `engine/plans` `intake_fields.id`; `sandbox/commands` `actor_key`, `details.schema_id`, `lines.allocation_id`; "
    "`clarifications/propose` 7; `marketing/manifests` 6; `marketing/readiness` 6; `knowledge/authorize` 3; `content-evidence/research-instructions`, `resolutions`, "
    "`studio/content-handoff` one each — so 26 fields in 8 swept routes (17 without an `id` name + 9 nested `*id`) and 3 in the partial route were never compared with a test; with "
    "the 25 in the 11 new routes 54 of 108. Run 41 counted 17 because its script kept only fields the name rule does not catch. CROSS-READ "
    "(`$W/evidence/AD-05/row3-new-routes-existing-tests.json`): POST call sites found for 5 of the 11 new routes — `business-desk/grants` (`tests/browser_role_desk.py`), "
    "`marketing/clarifications/approve` (`tests/test_c3_clarification.py`), `knowledge/claim-desk/drafts` (`tests/test_claim_desk.py`), `company-objectives` (`tests/c3_fixtures.py`), "
    "`workforce/runs/<rid>/storyboard-edition` (`tests/test_video_storyboard.py`, `tests/test_storyboard_distribution.py`); none found for 6; control: the same text search finds 16 "
    "of the 21 swept routes, so a miss proves nothing. Counters: 42 productive, 10 without lock, 0 since review 8 (the sixth review opens at run 50), 9 since review 32 (next "
    "32-run review at run 65). DECISION (archive part B): an identifier field that cannot select a record in scope (a permission key, a user name, a comparison token, the "
    "caller's own id) gets a classification and a reason in the matrix instead of a negative test; a field that selects a record of another scope must have a test. PROPOSAL G-9 "
    "awaits the owner (breadth of the row-3 sweep: A every field, B classify — proposed and applied meanwhile, C one test per enforcement layer). The §11 blocker row now "
    "describes the current state (it had described 00:22 of 12/12/2026).",
    "- Lessons from that run: (1) count «remaining» as the set difference of two inventory files and print the per-route lists; never recount by a widened rule (17 against 26); "
    "(2) in a facts script never reuse an earlier variable name for a loop variable (`lines` of the cross-read shadowed the journal rows; the same class as the run-34 lesson) — "
    "print the counts before writing any text; (3) a text search for test call sites must use the route tail after a base variable (`company + \"/company-objectives\"`, helper "
    "`post(api, …)`), and must be run over routes known to have tests as a control before its misses are read as «no test»; (4) when a freshly written closing script is modelled "
    "on another run's, re-read it before the first dry run: five defects were caught by reading (a dead line, a regex typo, a missing file write, a false claim «no leak in 21 "
    "runs», a dropped qualifier) and four more only by running (a missing key, «mốt» typed for «một»); (5) a review-only run has no suite and no arms: `c.commits(\"<HEAD>\", {})`, "
    "no measure row, and proposal details go before the trailing empty element of `c.arows` so the archive keeps its final newline.",
    "- Next run order written in the ledger after run 42: run 43 (lock item `AD-05`) starts directly with AD-05, no review opening: the knowledge group of row 3 — "
    "`knowledge/claim-desk/drafts`, `knowledge/previews`, `knowledge/revisions`, `knowledge/revisions/<revision_id>/events`, `company-objectives`, `…/catalog/items`. Step 0 of the "
    "group: read each handler and classify the identifier fields by what they reference; write tests only for fields that select a record of another scope (refusal on both arms, a "
    "positive control, a mutation check that removes layers until red); record reasons in the matrix for the rest; read the existing tests first. Then the workspace group "
    "(`business-workspace/briefs`, `marketing/clarifications/approve`, `business-desk/grants`) and the workforce group (`workforce/briefs/<bid>/run`, "
    "`workforce/runs/<rid>/storyboard-edition`), together with the 26 unchecked fields of the 8 swept routes and the 3 of `sandbox/commands`; then the five Studio production routes, "
    "the rest of row 8, the third branch of `review_plan_context` at SQL level, the workforce paths of rows 4 and 7, the approvals of row 2 and cross-tenant knowledge writes; then "
    "the M3 closing report against the five criteria of section 9; AD-54 and AD-53 stay open. From run 43 the per-run notes in brief fields 6, 10 and 15 hold only what changed "
    "(done work, changed figures, next work), not the list of everything left. Tools: test-adding runs close with `test_run_close.py` + JSON spec (model `$W/tmp/r41.json`, generator "
    "`$W/tmp/r41_spec.py`, `matrix_names_test: true` when the test file is already named); review runs with `$W/tmp/run_close.py` + a per-run script (model `$W/tmp/r42.py`, facts "
    "`$W/tmp/r42_facts.py`). Lab: `amc-auto-pg` running (schema 27), `amc-auto-model` absent; after a machine restart `up` then `migrate` first. Floor 1041 / 669 / 372 / 43 on "
    "`3aa97b5`. Owner decisions open: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8 and G-9; AD-53 needs a Linux environment to measure.",
]
lines = text.split("\n")
found = [i for i, line in enumerate(lines) if line.startswith(ANCHOR)]
assert len(found) == 1, ("note anchor", len(found))

pairs = [
    ("state after run 41 (2026-12-12 15:05, HEAD `a4e5764`;", f"state after run 42 (2026-12-12 {close}, HEAD `{records}`;"),
    ("row 3 under the third inventory: 21 swept under the old rule, 1 not applicable, 1 partial (`sandbox/commands`), 16 operations without a row-3 test recorded in the matrix (five Studio production routes + 11 new routes), 17 unchecked fields; a route or a field turns the inventory test red",
     f"row 3 under the third inventory: 21 swept, 1 not applicable, 1 partial (`sandbox/commands`), 16 operations without a row-3 test recorded in the matrix (five Studio production routes + 11 new routes), 54 fields never compared with a test (CORRECTED in run 42: run 41 recorded 17 unchecked fields in 7 swept routes; v3 minus v2 gives 26 in 8 swept routes — 17 without an `id` name + 9 nested `*id` fields such as `target.brief_id`, `target.campaign_id`, `intake_fields.id` — plus 3 in `sandbox/commands`, plus 25 in the new routes); "
     f"run 42 (`{records}`, records only): the FIFTH eight-run review (runs 34 to 41: 243 minutes incl. one 90-minute interrupted run, 16 commits, no product code change, no leak; facts by `$W/tmp/r42_facts.py` → `review8-5-facts.json`), a cross-read of the existing tests of the 11 new routes by text search (POST call sites found for 5; the same search finds only 16 of the 21 swept routes, so a miss proves nothing; `row3-new-routes-existing-tests.json`), DECISION (archive B): classify identifier fields by what they reference — a field that cannot select a record in scope gets a reason in the matrix instead of a negative test, a field that selects a record of another scope must have a test; PROPOSAL G-9 awaiting the owner (breadth: A every field, B classify, C one test per enforcement layer; B applied meanwhile); from run 43 one resource group per run and per-run notes in brief fields 6, 10, 15 hold only what changed; the §11 blocker row rewritten to the current state; "
     "a route or a field turns the inventory test red"),
    ("`$W/tmp/r41.json` is the latest model (built by `$W/tmp/r41_spec.py <r40.json> <v2 json> <v3 json> <out>`;",
     "`$W/tmp/r41.json` is the latest model for test-adding runs (built by `$W/tmp/r41_spec.py <r40.json> <v2 json> <v3 json> <out>`; review runs close with `$W/tmp/run_close.py` + a per-run script (model `$W/tmp/r42.py`, facts `$W/tmp/r42_facts.py`); after a context compaction read the ledger through `$W/tmp/r42_wrap.py <ledger> <out>`;"),
    ("NEXT: run 42 opens with the FIFTH eight-run review first (archive part A, reset only the «since review 8» counter; model `$W/tmp/r34.py`, facts `$W/tmp/r34_facts.py`, closing `$W/tmp/run_close.py`; read the ledger in full after a context compaction), then AD-05 in this order: (1) the 11 new routes of the third inventory (knowledge group first; read each route's existing tests before calling it unswept), (2) the 17 unverified fields of the 7 swept routes, (3) then the five unswept Studio production routes under ",
     "NEXT: run 43 (lock item `AD-05`) starts directly with AD-05, no review opening (the fifth review was written in run 42; the sixth opens at run 50): the knowledge group of row 3 (`knowledge/claim-desk/drafts`, `knowledge/previews`, `knowledge/revisions`, `knowledge/revisions/<revision_id>/events`, `company-objectives`, `…/catalog/items`) — step 0: read each handler and classify the identifier fields by what they reference, test only fields that select a record of another scope, record reasons in the matrix for the rest, read existing tests first (`$W/evidence/AD-05/row3-new-routes-existing-tests.json`; the text search misses about a quarter), notes in brief fields 6, 10, 15 hold only what changed; then the workspace group and the workforce group, the 26 unchecked fields of the 8 swept routes and the 3 of `sandbox/commands`, then the five unswept Studio production routes under "),
    ("counters «since review 8» is 7 (the fourth eight-run review was written in run 34; the fifth opens at run 42) and «since review 32» is 8;",
     "counters «since review 8» is 0 (the fifth eight-run review was written in run 42; the sixth opens at run 50) and «since review 32» is 9 (the next 32-run review opens at run 65);"),
    ("G-7 (the lock owner interrupted by a restart) and G-8 (one AD-20 research run between AD-05 groups, proposed by the 32-run review) are awaiting the owner since 2026-12-12;",
     "G-7 (the lock owner interrupted by a restart), G-8 (one AD-20 research run between AD-05 groups, proposed by the 32-run review) and G-9 (breadth of the matrix row-3 sweep: test every identifier field, or classify fields by what they reference and test only those that select a record of another scope; proposed by the fifth eight-run review in run 42, the classification applied meanwhile as the automation's stated reading of criterion (2) of M3) are awaiting the owner since 2026-12-12;"),
]
for old, new in pairs:
    assert rows.count(old) == 1, ("index anchor", rows.count(old), old[:50])
for line in bullets:
    assert "\r" not in line and all(ord(ch) >= 32 for ch in line), "control character in a bullet"
if write:
    lines[found[0] + 1:found[0] + 1] = bullets
    note.write_text("\n".join(lines), encoding="utf-8", newline="")
    for old, new in pairs:
        rows = rows.replace(old, new)
    index.write_text(rows, encoding="utf-8", newline="")
    print("written: 4 bullets after line", found[0] + 1, "| index edits", len(pairs))
else:
    print("anchors ok: note line", found[0] + 1, "| index edits", len(pairs), "| nothing written")
