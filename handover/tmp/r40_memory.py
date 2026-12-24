"""Memory update after run 40: four bullets in the project note, five targeted edits in the index line.
Usage: r40_memory.py <memory dir> <close time HH:MM> <records commit> <default seconds> [--write]
(without --write it only checks that every anchor is found once)"""
import sys
from pathlib import Path

folder, close, records, seconds = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
write = "--write" in sys.argv
assert len(close) == 5 and len(records) == 7, (close, records)
note = folder / "amc-project-location-and-env-caveats.md"
index = folder / "MEMORY.md"
text = note.read_text(encoding="utf-8")
rows = index.read_text(encoding="utf-8")

ANCHOR = "- Next run order written in the ledger after run 39: run 40 (lock item `AD-05`) starts directly with AD-05"
bullets = [
    "- SUPERSEDED after run 40 (`clarifications/propose` is swept; run 41 starts directly with AD-05 with a third inventory): the order written after run 39 had run 40 do "
    "`clarifications/propose` first, then the Studio production group. What happened: the propose route has its test; while writing it I saw that the inventory criterion misses "
    "identifiers not named `*id` and nested model fields, so a third inventory comes before the Studio group.",
    f"- Fortieth scheduled run (lock item `AD-05`, token log `AD-05t-run-begin.out`, 14:29:32 to {close} on 2026-12-12; commits `f2efb24` (`tests/test_clarification_proposal_scope.py`, "
    "1 function), `" + records + "` (ledger sections 0, 7, 8, 12; archive: one journal row, one measure row; lessons 72 and 73; matrix paragraph); no `app/` change, no model call; HEAD `"
    + records + "`, backup equal). The ledger was not re-read in full this run: I read it in full at 14:05 in the same context, proved by script that only the 20 lines of the run-39 close "
    "differed (`$W/tmp/r40_ledger_delta.py`), and re-read section 0. TEST `test_proposal_cannot_use_a_brief_or_claim_outside_its_selection(api)`: helper `workspace_with_price_issue(api)` = "
    "`internal_workspace(api)` (a NEW tenant each call) + `start_recovery(api, CASE, owner, base, client, brand, campaign)` for case `service-01` + `readiness` → one clarification; two "
    "tenants; `attestation(CASE, issue)` gives the correction; refusals on `POST …/marketing/clarifications/propose` (body `selection` + `correction`): the other tenant's real `claim` "
    "in `correction` (not in `selection.claims`) → 404; the other tenant's real `workspace_brief_id` or an unknown one in `selection` → 404; nothing recorded in either workspace, the "
    "commercial reviewer's inbox empty; control: the own proposal is accepted and replayed to the same result. SQLite 1 passed / 1 skipped (5.08 s); lab 2 passed (17.29 s). MUTATIONS "
    "(SQLite, file-based; the fixtures need no adapter): four single-layer mutations left the test GREEN — `propose`'s `body.claim not in selection.claims` removed; the route's "
    "`resolve_brief` removed (`build` inside `check_selection` resolves again); `knowledge_store.Store.get` unscoped (`obj = self.db.get(table, key)`); `owned_briefs` without brand and "
    "actor. RED only with layers removed together: claim first layer + unscoped `Store.get` → red at the claim line (409 instead of 404); `Workspace.rows` without tenant/client filter + "
    "`owned_briefs` unscoped + `Store.get` unscoped → red at the brief line (409 instead of 404); tenant filter + `owned_briefs` unscoped alone (two layers) stayed green. So the route is "
    "held by two layers for the claim and three for the brief. Default suite on tree `f2efb24`: 669 passed, 372 skipped, 43 subtests in " + seconds + " s — floor 1041 / 669 / 372 / 43. "
    "Counters: 40 productive, 10 without lock, 6 since review 8 (review 5 opens at run 42), 7 since review 32. Row 3 after run 40: 21 swept, 1 not applicable, 1 partial (`sandbox/commands`), "
    "5 unswept (the Studio production group). INVENTORY LIMITATION: the inventory picks fields by name (`*id`, `*_ids`) and only at the top level of the body models; `claim` here is an "
    "identifier with another name, and nested models (e.g. `Selection.target`) are not walked — a third inventory by field type with nested traversal is step 0 of run 41.",
    "- Lessons from that run: (1) a negative test that stays green after a single-layer mutation is not a weak test — another layer holds; before writing «red under mutation» remove layers "
    "until the test fails, then record the number of layers and the red line; write single-layer-green results as «another layer holds», never as «red»; (2) a mutation of a deeper layer "
    "alone proves nothing while the first layer is intact — mutate the layers together (`$W/tmp/r40_mutate_multi.py <repo> <test> <log> <spec.json>...` reverts every touched file); "
    "(3) read the class behind a method before mutating it: `s.get` in `c3_projection` is `knowledge_store.Store.get` (imported), which I confirmed only after a blind mutation; "
    "(4) the mutation tool reads files with `newline=\"\"`, so a multi-line `old` does not match CRLF sources — use single-line `old` and a syntactically valid `new` such as `pass`; "
    "(5) when a run starts right after a full ledger read in the same context, prove by script that only the lines of the previous close differ and re-read section 0 instead of reading "
    "141k characters again; (6) count the review-8 schedule from the counter, not from «next run»: after run 40 the counter is 6, so run 41 has no review and run 42 opens with it.",
    "- Next run order written in the ledger after run 40: run 41 (lock item `AD-05`) starts directly with AD-05, no review opening (review 8 opens at run 42): (0) third inventory of row 3 by "
    "field type — walk nested body models (e.g. `Selection.target`), take fields typed like references whatever their name (`Ref`, `Id`; e.g. `claim`), compare with the 28 routes in "
    "`$W/evidence/AD-05/body-id-routes-v2.json`, read the existing tests of any new route first, then update the criterion and the pinned list of "
    "`tests/test_body_identifier_inventory.py` (start from `$W/tmp/r38_inventory.py`); (1) the five unswept Studio production routes under `…/deliverables/<did>/studio/production/`: "
    "`<pid>/visits` and `<pid>/submissions` (via `production_studios.intake`: `visit_id` must be this visitor's visit of this landing package → 409), `<pid>/storyboard-distributions` "
    "(`Commission`: `storyboard_document_id` looked up in the tenant, then the same campaign, client and brand as the landing → 404; `expected_run_id` mismatch → 412 per code), "
    "`<pid>/storyboard-distributions/<ident>/visits` and `<ident>/submissions`; read `tests/test_storyboard_distribution.py` and `tests/test_production_studios.py` first; heavy fixtures "
    "(`pool`, `tests/test_registry.py`, needs `AMC_MIGRATION_DSN`) — mutate in memory if they need adapters; (2) the rest of `sandbox/commands` (nine untested fields, a real action id of "
    "another campaign); (3) the rest of row 8 (routers outside `app/main.py`, 422 echo of unauthenticated routes); (4) SQL-level test of the third branch of `review_plan_context`; "
    "(5) remaining workforce paths of rows 4 and 7; (6) other approval paths of row 2 and knowledge writes between tenants; then the M3 closing report against the five criteria of section 9, "
    "which also updates the §11 blocker row «sáu trong tám dòng…». Run 42 opens with the fifth eight-run review (facts by script, model `$W/tmp/r34_facts.py`). Tools: test-adding runs "
    "close with `test_run_close.py` + JSON spec (model `$W/tmp/r40.json`, generator `$W/tmp/r40_spec.py`; count cells with `$W/tmp/r38_check_preview.py <repo> <preview>`; show only "
    "changed segments with `$W/tmp/r39_preview_diff.py <preview> <repo>`). Lab: `amc-auto-pg` running (schema 27), `amc-auto-model` absent; after a machine restart `up` then `migrate` first. "
    "Floor 1041 / 669 / 372 / 43 on `f2efb24`. Owner decisions open: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7 and G-8; AD-53 needs a Linux environment to measure.",
]
lines = text.split("\n")
found = [i for i, line in enumerate(lines) if line.startswith(ANCHOR)]
assert len(found) == 1, ("note anchor", len(found))

pairs = [
    ("state after run 39 (2026-12-12 14:22, HEAD `a89e30f`;", f"state after run 40 (2026-12-12 {close}, HEAD `{records}`;"),
    ("row 3 after run 39: 20 swept, 1 not applicable, 1 partial (`sandbox/commands`), 6 unswept (five Studio production routes, `clarifications/propose`); INCIDENT of run 31:",
     f"run 40 (`f2efb24`, records `{records}`): `tests/test_clarification_proposal_scope.py` for `clarifications/propose` (other tenant's real `claim` and `workspace_brief_id` → 404, nothing "
     "recorded; SQLite 1 passed, lab 2 passed; four single-layer mutations stayed green — another layer holds; red only with claim layer + unscoped `Store.get`, or tenant filter + "
     "`owned_briefs` + `Store.get` all removed); floor 1041 / 669 / 372 / 43 on `f2efb24`; row 3 after run 40: 21 swept, 1 not applicable, 1 partial (`sandbox/commands`), 5 unswept "
     "(five Studio production routes); INVENTORY LIMITATION: fields are picked by name `*id` at the top level only — identifiers like `claim` and nested models are missed, a third inventory "
     "by field type is step 0 of run 41; INCIDENT of run 31:"),
    ("`$W/tmp/r39.json` is the latest model (built by `$W/tmp/r39_spec.py <model json> <W> <out>`, mutation times read from the logs; a mutation's `new` text must not hold a `#` comment inside an open parenthesis; ",
     "`$W/tmp/r40.json` is the latest model (built by `$W/tmp/r40_spec.py <model json> <W> <out>`, red-run times read from the logs; several code changes at once with "
     "`$W/tmp/r40_mutate_multi.py <repo> <test> <log> <spec.json>...`; a single-layer mutation that stays green means another layer holds — remove layers until red, then record the count; "
     "a mutation's `new` text must not hold a `#` comment inside an open parenthesis; "),
    ("NEXT: run 40 starts directly with AD-05 (no review opening; review 8 opens at run 42) — the 6 unswept row-3 operations: `marketing/clarifications/propose` first (already has a cross-tenant "
     "404 in `tests/test_c3_clarification.py::test_guided_unit_recovery[service-01]`; missing: `workspace_brief_id` of another scope in `selection`, `claim` outside `selection.claims`; route "
     "`app/c3_projection.py::propose_unit` → `c3_clarification.propose`; fixtures `internal_workspace` + `start_recovery` of case `service-01`), then the five Studio production routes under ",
     "NEXT: run 41 starts directly with AD-05 (no review opening; review 8 opens at run 42) — step 0: third inventory of row 3 by field type (reference-typed fields whatever their name, e.g. "
     "`claim`; nested body models, e.g. `Selection.target`), compare with the 28 routes, read existing tests of any new route, update the criterion and pinned list of "
     "`tests/test_body_identifier_inventory.py`; then the five unswept Studio production routes under "),
    ("counters «since review 8» is 5 (the fourth eight-run review was written in run 34; the next opens at run 42) and «since review 32» is 6;",
     "counters «since review 8» is 6 (the fourth eight-run review was written in run 34; the next opens at run 42) and «since review 32» is 7;"),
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
