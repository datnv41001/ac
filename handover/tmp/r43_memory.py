"""Memory update after run 43.

1. The AMC line of the index had grown to 23 KB and pushed four other entries past the index loading limit, so it moves into the
   project note as one bullet («Current state after run …», after the short base caveats) and the index keeps a short pointer.
   Nothing of the old line is lost: it is moved verbatim after the run-43 edits.
2. Four bullets with the run-43 record go after the run-42 «Next run order» bullet of the note.
Usage: r43_memory.py <memory dir> <ledger close HH:MM> <HEAD commit> <records commit> <test commit> <correction commit> [--write]
(without --write it only checks that every anchor is found once and prints sizes)"""
import sys
from pathlib import Path

folder, close, head, records, test, fix = (Path(sys.argv[1]), *sys.argv[2:7])
write = "--write" in sys.argv
assert all(len(value) == 7 for value in (head, records, test, fix)), (head, records, test, fix)
note, index = folder / "amc-project-location-and-env-caveats.md", folder / "MEMORY.md"
text = note.read_text(encoding="utf-8")
rows = index.read_text(encoding="utf-8")
assert "\r" not in text and "\r" not in rows

# ---------- 1. the long AMC line of the index: edit, then move it into the note ----------
TITLE = "- [AMC project location & env caveats](amc-project-location-and-env-caveats.md) — "
amc = [row for row in rows.split("\n") if row.startswith(TITLE)]
assert len(amc) == 1, len(amc)
moved = amc[0][len(TITLE):]
line_pairs = [
    ("state after run 42 (2026-12-12 15:27, HEAD `7cebea5`;", f"state after run 43 (2026-12-12 {close}, HEAD `{head}`;"),
    ("the §11 blocker row rewritten to the current state; a route or a field turns the inventory test red",
     "the §11 blocker row rewritten to the current state; run 43 (`" + test + "` test, `" + records + "` records, `" + fix + "` correction of one counter): the knowledge group of row 3 is closed — "
     "`tests/test_knowledge_identifier_scope.py` (4 tests: event `preferred_revision`, preview `claims` and `target`, draft `source_revision`, company-objective `subject` of another client or "
     "tenant → 404 and nothing recorded, observed through the API with a positive control; SQLite 4 passed, lab 8 passed; 7 mutation runs: 6 red — four after one layer, two after two layers — "
     "the one-layer `target` mutation stays green because the brief must belong to the named campaign and the campaign is looked up by tenant and brand); classification table "
     "`$W/evidence/AD-05/row3-knowledge-group-classification.json` (`$W/tmp/r43_classify.py <v3 json> <out>`): 16 fields — 6 tested, 9 reasoned (`subject` of three routes is a stream name inside "
     "the scope; the six `assertion.*` codes of a draft must equal the stored entry of the source in scope), 1 open (`qualification_revision` of the events route: the same scoped `Store.get`, "
     "reached only when an approver who is not the author approves a sensitive claim); references typed inside free `data` dicts are outside the inventory and are already refused by "
     "`tests/test_knowledge_commercial.py::test_cross_scope_binding_and_snapshot_history` and `tests/test_company_objectives.py::test_shared_company_brand_campaign_and_cross_scope`; "
     "floor 1049 / 673 / 376 / 43 on `" + test + "`; row 3 after run 43: 25 operations with tests, 2 closed by reason, 1 not applicable, 1 partial, 10 without a row-3 test recorded in the matrix "
     "(five Studio production routes + five new routes), 39 fields never compared with a test (26 in 8 swept routes, 3 in `sandbox/commands`, 10 in the new routes = 9 untouched + the open one); "
     "a route or a field turns the inventory test red"),
    ("`$W/tmp/r41.json` is the latest model for test-adding runs (built by `$W/tmp/r41_spec.py <r40.json> <v2 json> <v3 json> <out>`;",
     "`$W/tmp/r43.json` is the latest model for test-adding runs (built by `$W/tmp/r43_spec.py <r41.json> <v3 json> <review8-5-facts json> <classification json> <W> <repo> <out>`; "
     "a fragment that follows a period needs `sentence()` (capital first letter) — run 43's first preview had «bỏ phạm vi…» after a period in two rows; "
     "`$W/tmp/r43_preview_rows.py <preview> <repo> <out>` prints only the changed span of each row with context — its «OLD ROW NOT FOUND» on the §11 blocker row is a false alarm because that row's "
     "first cell itself changes (compare pipe counts); `doc_shape_check.py` and `doc_eol_check.py` print nothing unless the file names are passed as arguments — a silent run is not a check; "
     "`run_guard.py` asserts the archive is among the changed files, so it does not fit a correction commit (`$W/tmp/r43_guard_correction.py <repo> <records commit> <since 8> <since 32> <items> <done>`); "
     "COUNTERS OF LEDGER SECTION 0 ARE DERIVED, NEVER TYPED: read the four rows at the previous records commit and add one (lesson 78; run 43 typed 9 where 10 was right);"),
    ("NEXT: run 43 (lock item `AD-05`) starts directly with AD-05, no review opening (the fifth review was written in run 42; the sixth opens at run 50): the knowledge group of row 3 (`knowledge/claim-desk/drafts`, `knowledge/previews`, `knowledge/revisions`, `knowledge/revisions/<revision_id>/events`, `company-objectives`, `…/catalog/items`) — step 0: read each handler and classify the identifier fields by what they reference, test only fields that select a record of another scope, record reasons in the matrix for the rest, read existing tests first (`$W/evidence/AD-05/row3-new-routes-existing-tests.json`; the text search misses about a quarter), notes in brief fields 6, 10, 15 hold only what changed; then the workspace group and the workforce group, the 26 unchecked fields of the 8 swept routes and the 3 of `sandbox/commands`, then the five unswept Studio production routes under ",
     "NEXT: run 44 (lock item `AD-05`) starts directly with AD-05, no review opening (the fifth review was written in run 42; the sixth opens at run 50): the workspace group of row 3 — "
     "`business-workspace/briefs` (`app/business_workspace.py`, prefix `BRAND = \"/brands/{brand_id}/business-workspace\"`), `marketing/clarifications/approve` (`app/c3_projection.py`, "
     "`tests/test_c3_clarification.py` already posts), `business-desk/grants` (`app/campaign_role_desk.py`; the text search finds only `tests/browser_role_desk.py` posting) — step 0: read each handler "
     "and classify the identifier fields by their lookup in a table like `$W/evidence/AD-05/row3-knowledge-group-classification.json`, test only fields that select a record of another scope "
     "(observe «nothing recorded» through the API with a positive control: on SQLite the `api` fixture runs on its own in-memory engine, so counting rows through `app.database.engine` gives 0), "
     "record reasons in the matrix for the rest, notes in brief fields 6, 10, 15 hold only what changed; then the workforce group (`workforce/briefs/<bid>/run`, `workforce/runs/<rid>/storyboard-edition`) "
     "and `qualification_revision` of the knowledge events route (needs a sensitive claim approved by someone other than its author), the 26 unchecked fields of the 8 swept routes and the 3 of "
     "`sandbox/commands`, then the five unswept Studio production routes under "),
    ("counters «since review 8» is 0 (the fifth eight-run review was written in run 42; the sixth opens at run 50) and «since review 32» is 9 (the next 32-run review opens at run 65);",
     "counters «since review 8» is 1 (the fifth eight-run review was written in run 42; the sixth opens at run 50) and «since review 32» is 10 (the next 32-run review opens at run 65; run 43 first wrote 9, "
     "the value after run 42, and corrected it in the same turn — `" + fix + "`);"),
    ("fires without a lock so far: 6 (the 08:04 fire of 2026-12-12 was recorded BLOCKED because the lock of the restarted run was 379 minutes old);",
     "fires without a lock so far: 10 by the counter table of ledger section 0 (this figure had stayed at 6 in the index since run 31 — take it from the ledger, not from here; the 08:04 fire of "
     "2026-12-12 was recorded BLOCKED because the lock of the restarted run was 379 minutes old);"),
]
for old, new in line_pairs:
    assert moved.count(old) == 1, ("index line anchor", moved.count(old), old[:60])
    moved = moved.replace(old, new)

POINTER = (
    TITLE + "AI Marketing Company: work only on local `main` in `Documents\\Codex\\2026-11-23\\o\\outputs\\AMC-STRATEGY-PROVENANCE-01\\main` "
    "(the `AMC-MAIN-INTEGRATION` checkout is read-only; local commits only, GitHub push still awaits the user); a 15-minute automation sends each run as the next prompt of one long "
    "conversation; «state» state after run 43 (2026-12-12 " + close + ", HEAD `" + head + "`): AD-05 in progress — matrix row 3 has 25 operations with tests, 10 without, 39 identifier fields "
    "never compared with a test; next run 44 = workspace group (`business-workspace/briefs`, `marketing/clarifications/approve`, `business-desk/grants`), no review opening (sixth eight-run "
    "review opens at run 50, next 32-run review at run 65); counters 43 productive, 10 without lock, 1 since review 8, 10 since review 32 «/state»; standing hazards: never leave `env` alone on a "
    "line (run 31 printed lab secrets), release the lock only with the run's own token and never end a turn with it held, no `python3` (pinned 3.12.16 interpreter; Windows paths via `cygpath -m`), "
    "derive the counters of ledger section 0 by script, never type them; the consolidated state, tools, open owner decisions and the per-run history are in the note — read its «Current state after "
    "run» bullet first (one long line: `grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`), then `docs/AMC-AUTO-DEV-LEDGER.md`; user writes Vietnamese"
)
assert POINTER.count("\n") == 0 and all(ord(ch) >= 32 for ch in POINTER)

STATE_BULLET = (
    "- Current state after run 43 (consolidated line: it was the AMC line of `MEMORY.md` until run 43 on 2026-12-12, when the index had grown past its loading limit and four other "
    "entries were cut off; each run's memory script edits this bullet in place, the anchors are the phrases «state after run», «run 43 (`», «is the latest model», «NEXT: run», «counters "
    "«since review 8»», «fires without a lock»; one long line — read it wrapped: `grep -m1 \"^- Current state after run\" <this note> > <tmp>` then "
    "`\"$PY\" -X utf8 \"$W/tmp/r42_wrap_generic.py\" <tmp> <out> 1500`): " + moved
)
assert STATE_BULLET.count("\n") == 0 and all(ord(ch) >= 32 for ch in STATE_BULLET)

BASE = "- Quote SHAs and counts from tool output, never by hand ([[never-hand-transcribe-hashes]])."
lines = text.split("\n")
base_at = [i for i, row in enumerate(lines) if row == BASE]
assert len(base_at) == 1, ("base anchor", len(base_at))
assert not any(row.startswith("- Current state after run") for row in lines), "the state bullet already exists"
assert text.count("\nmetadata:\n") == 1
DESCRIPTION_OLD = "  (safe.directory, CRLF, pinned Python, no python3); user writes Vietnamese\nmetadata:\n"
DESCRIPTION_NEW = ("  (safe.directory, CRLF, pinned Python, no python3); user writes Vietnamese;\n"
                   "  the bullet «Current state after run …» right after the base caveats holds the consolidated state, tools,\n"
                   "  counters and open decisions of the automation loop\nmetadata:\n")
assert text.count(DESCRIPTION_OLD) == 1

# ---------- 2. the run-43 record of the note ----------
ANCHOR = "- Next run order written in the ledger after run 42: run 43 (lock item `AD-05`) starts directly with AD-05"
found = [i for i, row in enumerate(lines) if row.startswith(ANCHOR)]
assert len(found) == 1, ("note anchor", len(found))
WRONG_CLOSE = "15:10:00 to 15:27 on 2026-12-12, ledger close 15:26; commit `7cebea5`"
assert text.count(WRONG_CLOSE) == 1, text.count(WRONG_CLOSE)

bullets = [
    "- SUPERSEDED after run 43 (the knowledge group is closed; one counter had to be corrected): the order written after run 42 had run 43 do the knowledge group of row 3 and then the "
    "workspace and workforce groups. What happened: the knowledge group is closed — four routes tested in `tests/test_knowledge_identifier_scope.py`, two closed by classification reasons, one "
    "field left open (`qualification_revision`); the workspace group moves to run 44. The counter «lượt có tiến triển từ lần rà 32 gần nhất» was written as 9 (right: 10) and corrected in the same turn.",
    f"- Forty-third scheduled run (lock item `AD-05`, token log `AD-05w-run-begin.out`, 15:31:06 to 15:57:25 on 2026-12-12, ledger close {close}; commits `{test}` (test), `{records}` (records), "
    f"`{fix}` (correction of the counter); no file under `app/` changed; no model call; HEAD `{head}`, backup equal). The ledger was NOT re-read in full after the context compaction of this run: "
    "it had been read in full at 15:09 in run 42 in the same context, so a script proved that only the 17 lines of the run-42 close differ from the commit read in full "
    "(`$W/tmp/r43_ledger_delta.py <repo> <commit read in full> <out section 0> <out journal row>`), and section 0 was re-read in full through a wrapped copy; the ledger's sha256 at lock time was "
    "checked again before the write. CLASSIFICATION (`$W/tmp/r43_classify.py <v3 json> <out>` → `$W/evidence/AD-05/row3-knowledge-group-classification.json`, asserts that the table lists exactly the "
    "inventory's fields of the six routes): 16 fields — 6 select a record and were tested (`preferred_revision` at the events route; `claims`, `target.campaign_id`, `target.brief_id` at previews; "
    "`source_revision` at drafts; `subject` at company-objectives), 9 reasoned (`subject` of revisions, drafts and catalog items is a stream name inside the scope; the six `assertion.*` codes of a "
    "draft must equal the stored entry of the chosen source in scope, 409 otherwise), 1 open (`qualification_revision`: the same scoped `Store.get`, reached only on a sensitive-claim approval). "
    "Lookups: `Store.get`/`query` filter tenant, client and brand (`app/knowledge_store.py`); `knowledge_target.describe` selects the workforce brief by all five keys and then the campaign by tenant "
    "and brand; company objectives by tenant and client rows. TESTS `tests/test_knowledge_identifier_scope.py` (helpers of `tests/knowledge_fixtures.py`: `scope`, `call`, `accepted`, `revision`, "
    "`bundle`; `target_in` built like `tests/test_knowledge_target.py`; company objectives through `workspace`, `post`, `read` of `tests/test_business_workspace.py`): SQLite 4 passed (6.51 s); "
    "lab 8 passed (21.32 s). LESSON: the `api` fixture on SQLite runs on its own in-memory engine (`app.dependency_overrides[get_db]`), so counting rows through `app.database.engine` returns 0 — "
    "the first version of the test went red at its own control; «nothing recorded» is observed through the API (the command receipt of the refused key stays absent, the same request sent again is "
    "refused again, history and dependent snapshots and lists stay unchanged) and the control moves those observations. MUTATIONS (file-based, SQLite, before the default suite; "
    "`$W/tmp/r43_mutations.py` and `$W/tmp/r43_mutation_target_campaign.py` write the seven `r43-mutation-*.json`): `preferred` one layer → red (409); `claims` one layer (`resolved` unscoped) → "
    "red (409 «Revision lacks current approved authority» — my prediction «green» was wrong: the scoped event history answers); `claims` plus the reference walker → still red with the same 409; "
    "`target` one layer → GREEN (two more layers hold); `target` two layers → red (409 «Brief recipient no longer has this scope»); `draft` one layer → red (409); `objective` one layer → red (201). "
    "Default suite on `" + test + "`: 1049 collected, 673 passed, 376 skipped, 43 subtests (445.36 s) — floor 1049 / 673 / 376 / 43. Counters: 43 productive, 10 without lock, 1 since review 8, "
    "10 since review 32. The §0 row «Chờ chủ dự án» no longer says «không có đề xuất nào chờ duyệt» (G-7, G-8 and G-9 are listed). From this run the per-run notes in the brief are short "
    "(fields 6, 10 and 15 hold only what changed).",
    f"- DEFECT OF MINE, corrected in the same turn (`{fix}`; lock taken again 16:00:23 and released 16:01:33, token log `AD-05x-run-begin.out`): after run 43 the ledger said «lượt có tiến triển từ "
    "lần rà 32 gần nhất» = 9, the value after run 42 (the row reads 7, 8, 9 after runs 40, 41, 42; right after run 43 is 10). Cause: `spec[\"counters\"]` is typed in the closing spec generator and I "
    "copied the old number; `run_guard.py` compares the ledger with the number I pass, so it agreed with the wrong value. Fix: the row reads 10 with the reason in its third cell; lesson 78 in "
    "`docs/AMC-AUTO-DEV-LESSONS.md`; checks by `$W/tmp/r43_guard_correction.py` (six protected sections identical, only section 0 changed since the records commit, token scan clean). "
    "From run 44: derive the four counters in the generator from the ledger rows at the previous records commit (read, add one) and pass the derived values to the guard.",
    "- Next run order written in the ledger after run 43: run 44 (lock item `AD-05`) starts directly with AD-05, no review opening (the sixth eight-run review opens at run 50): the workspace group "
    "of row 3 — `business-workspace/briefs` (`app/business_workspace.py`, prefix `BRAND = \"/brands/{brand_id}/business-workspace\"`), `marketing/clarifications/approve` (`app/c3_projection.py`; "
    "`tests/test_c3_clarification.py` already posts), `business-desk/grants` (`app/campaign_role_desk.py`; the text search finds only `tests/browser_role_desk.py` posting, and a miss proves "
    "nothing). Step 0: read each handler, classify the identifier fields by their lookup in a table like `$W/evidence/AD-05/row3-knowledge-group-classification.json`; write tests only for fields "
    "that select a record of another scope (refusal on both arms, «nothing recorded» through the API with a positive control, a mutation check that removes layers until red); reasons in the matrix "
    "for the rest. Then the workforce group (`workforce/briefs/<bid>/run`, `workforce/runs/<rid>/storyboard-edition`) and `qualification_revision` of the knowledge events route (needs a sensitive "
    "claim approved by someone other than its author); the 26 unchecked fields of the 8 swept routes and the 3 of `sandbox/commands` (list: `$W/evidence/AD-05/review8-5-facts.json`, key `extra`); "
    "the five Studio production routes; the rest of row 8; the third branch of `review_plan_context`; the workforce paths of rows 4 and 7; the approvals of row 2 and cross-tenant knowledge writes; "
    "then the M3 closing report against the five criteria of section 9; AD-54 and AD-53 stay open. Tools: test-adding runs close with `test_run_close.py` + JSON spec (model `$W/tmp/r43.json`, generator "
    "`$W/tmp/r43_spec.py <r41.json> <v3 json> <review8-5-facts json> <classification json> <W> <repo> <out>`; the test file of a group is named in the matrix from its run on, so a spec that touches "
    "it needs `matrix_names_test: true`); mutations before the default suite, never while it runs; `doc_shape_check.py` and `doc_eol_check.py` need the file names. Lab: `amc-auto-pg` running "
    "(schema 27), `amc-auto-model` absent; after a machine restart `up` then `migrate` first. Floor 1049 / 673 / 376 / 43 on `" + test + "`. Owner decisions open: XD-02, AD-35, AD-49, AD-50, AD-51, "
    "AD-52, G-7, G-8 and G-9; AD-53 needs a Linux environment to measure.",
]
for row in bullets:
    assert "\r" not in row and all(ord(ch) >= 32 for ch in row), "control character in a bullet"

if write:
    lines[base_at[0] + 1:base_at[0] + 1] = ["", STATE_BULLET]
    lines = ["\n".join(lines).replace(WRONG_CLOSE, "15:10:00 to 15:27 on 2026-12-12, ledger close 15:27; commit `7cebea5`")]
    text = lines[0]
    lines = text.split("\n")
    found = [i for i, row in enumerate(lines) if row.startswith(ANCHOR)]
    assert len(found) == 1
    lines[found[0] + 1:found[0] + 1] = bullets
    text = "\n".join(lines)
    assert text.count(DESCRIPTION_OLD) == 1
    note.write_text(text.replace(DESCRIPTION_OLD, DESCRIPTION_NEW), encoding="utf-8", newline="")
    assert rows.count(amc[0]) == 1
    index.write_text(rows.replace(amc[0], POINTER), encoding="utf-8", newline="")
    print("written: state bullet after line", base_at[0] + 1, "| 4 bullets after line", found[0] + 5, "| index line", len(amc[0]), "->", len(POINTER), "characters")
else:
    print("anchors ok | state bullet", len(STATE_BULLET), "chars | pointer", len(POINTER), "chars | index would be", len(rows) - len(amc[0]) + len(POINTER), "chars | nothing written")
