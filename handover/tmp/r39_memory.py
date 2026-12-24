"""Memory update after run 39: four bullets in the project note, five targeted edits in the index line.
Usage: r39_memory.py <memory dir> <close time HH:MM> <records commit> <default seconds> [--write]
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

ANCHOR = "- Next run order written in the ledger after run 38: run 39 (lock item `AD-05`) starts directly with AD-05"
bullets = [
    "- SUPERSEDED after run 39 (`business-desk/<role>/decisions` is swept; run 40 starts directly with AD-05): the order written after run 38 had run 39 do "
    "`clarifications/propose` first, then the business desk. What happened: reading the existing tests showed both routes already had refusals in the default "
    "suite; I swept the missing identifiers of the business desk (one test); `clarifications/propose` is next.",
    f"- Thirty-ninth scheduled run (lock item `AD-05`, token log `AD-05s-run-begin.out`, 14:05:36 to {close} on 2026-12-12; commits `39b2cfb` "
    "(`tests/test_business_desk_identifier_scope.py`, 1 function), `" + records + "` (ledger sections 0 incl. the corrected «Lab» row, 7, 8, 12; archive: one journal "
    "row, one measure row; lesson 71; matrix paragraph); no `app/` change, no model call; HEAD `" + records + "`, backup equal). EXISTING COVERAGE FOUND: "
    "`tests/test_campaign_role_desk.py::test_scoped_role_cannot_read_another_customers_business_case` (both arms) already refuses a wrong role, another campaign in the "
    "path and an assignee who is not eligible (the other customer's client viewer, 409) on the decisions route; `tests/test_c3_clarification.py::test_guided_unit_recovery[service-01]` already refuses "
    "another tenant on `clarifications/propose` (404), a stale offer digest (409) and `confirm_same_terms: false` (422). TEST "
    "`test_decision_cannot_name_a_record_or_plan_of_another_campaign(api, agency)`: `service_campaign(api, agency, secondary=True)` for the first customer, then "
    "`second_customer_plan(api, base, owner, other, other_scope)` = the same three steps for the second customer of the `agency` fixture (brand from the campaign "
    "list, `prepare_inputs(… CASES[1], workflows=(LANDING,))`, plan with `secondary_rfq: True`, approve); `agency` = `owner, base, ((customer, scope), (other, other_scope))`, "
    "the owner acts for both customers; intake by the owner on `…/sandbox/commands` (kind `appointment` with `contract: service-appointment/1`, kind `rfq`) in both "
    "campaigns; `reader(api, owner, \"viewer\")` gives staff, grants on `…/business-desk/grants`; refusals as `marketing_operator`: real `appointment_id` and `rfq_id` of the "
    "other customer's campaign → 404, own record with the other campaign's real `plan_id` or an unknown one → 404, as `reviewer`: `review_feedback` with the foreign "
    "`entity_id` → 404; nothing recorded in either campaign, both inboxes without feedback; control: the four refused request ids are then accepted for own decisions. "
    "SQLite 1 passed / 1 skipped (5.12 s); lab 2 passed (16.14 s). File mutations on SQLite: record lookup without the id condition → red at the first refusal line "
    "(200 instead of 404); plan comparison removed → red at the plan line (409 instead of 404: the state machine is a second layer). Default suite on tree `39b2cfb`: "
    f"668 passed, 371 skipped, 43 subtests in {seconds} s — floor 1039 / 668 / 371 / 43. Counters: 39 productive, 10 without lock, 5 since review 8 (opens at run 42), "
    "6 since review 32. Row 3 after run 39: 20 swept, 1 not applicable, 1 partial (`sandbox/commands`), 6 unswept (five Studio production routes, `clarifications/propose`).",
    "- Lessons from that run: (1) read a route's existing tests before calling it unswept — the inventory said 7 unswept while two routes already had refusals in the "
    "default suite; sweep only the missing identifiers and name the tests that already hold; (2) in a mutation spec the `new` text must not put a `#` comment inside an "
    "open parenthesis: the file no longer parses and the test is red for the wrong reason (`SyntaxError: '(' was never closed`); (3) `GET …/sandbox` returns a computed "
    "`optimization` block with a new id per read — compare the other keys when proving «nothing was recorded»; (4) `auto_lab.py status` takes no `--env-file`; the model-call "
    "counts are two hand-written files `logs/<prefix>-model-before.txt` and `-after.txt` of the form `model calls before: 0 (…)`; (5) the §0 «Lab» row still said two "
    "containers were running while every handoff since 08:54 said the model container was not — corrected in run 39; §0 rows that state environment facts must be re-measured, "
    "not carried over; (6) the closing spec of a run is generated by a script from the previous model (`$W/tmp/r39_spec.py <model json> <W> <out>`), with mutation times read "
    "from the logs by regex.",
    "- Next run order written in the ledger after run 39: run 40 (lock item `AD-05`) starts directly with AD-05, no review opening (review 8 opens at run 42): (1) the 6 "
    "unswept row-3 operations — (a) `…/business-workspace/marketing/clarifications/propose` (body `{\"selection\": Selection, \"correction\": Proposal}`; route "
    "`app/c3_projection.py::propose_unit` runs `describe(target)`, `resolve_brief(workspace, selection.workspace_brief_id)`, then `c3_clarification.propose` which refuses "
    "when the actor is not an approver or `correction.claim` is not in `selection.claims`, and whose `prepare=check_selection` rebuilds and needs the GENERIC_UNIT 409; "
    "missing cases: `workspace_brief_id` of another scope in `selection`, `claim` outside `selection.claims` (expect a second layer in `commercial_rows`); fixtures "
    "`internal_workspace(api)` + `start_recovery(api, case, owner, base, client, brand, campaign)` + `readiness` → `clarifications[0]` + `attestation(case, issue)` for case "
    "`service-01`; template `tests/test_c3_clarification.py`); (b) the Studio production group, five routes under `…/deliverables/<did>/studio/production/`: `<pid>/visits` "
    "and `<pid>/submissions` (via `production_studios.intake`: `visit_id` must be this visitor's visit of this landing package → 409), `<pid>/storyboard-distributions` "
    "(`Commission`: `storyboard_document_id` looked up in the tenant, then the same campaign, client and brand as the landing → 404; `expected_run_id` mismatch → 412 per "
    "code), `<pid>/storyboard-distributions/<ident>/visits` and `<ident>/submissions`; read `tests/test_storyboard_distribution.py` and `tests/test_production_studios.py` "
    "first; heavy fixtures (`pool`, `tests/test_registry.py`, needs `AMC_MIGRATION_DSN`) — mutate in memory if they need adapters; (2) the rest of `sandbox/commands` (nine "
    "untested fields, a real action id of another campaign); (3) the rest of row 8 (routers outside `app/main.py`, 422 echo of unauthenticated routes); (4) SQL-level test "
    "of the third branch of `review_plan_context`; (5) remaining workforce paths of rows 4 and 7; (6) other approval paths of row 2 and knowledge writes between tenants; "
    "then the M3 closing report against the five criteria of section 9, which also updates the §11 blocker row «sáu trong tám dòng…». When a route with body identifiers is "
    "added, the pinned test goes red: sweep it or record why, then update `PINNED`. If the owner approves G-8, write the AD-20 brief in section 8 first, then give one whole "
    "run to it. Tools: test-adding runs close with `test_run_close.py` + JSON spec (model `$W/tmp/r39.json`, generator `$W/tmp/r39_spec.py`; count table cells with "
    "`$W/tmp/r38_check_preview.py <repo> <preview>`). Lab: `amc-auto-pg` running (schema 27), `amc-auto-model` absent; after a machine restart `up` then `migrate` first. "
    "Floor 1039 / 668 / 371 / 43 on `39b2cfb`. Owner decisions open: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7 and G-8; AD-53 needs a Linux environment to measure.",
]
lines = text.split("\n")
found = [i for i, line in enumerate(lines) if line.startswith(ANCHOR)]
assert len(found) == 1, ("note anchor", len(found))

pairs = [
    ("state after run 38 (2026-12-12 13:57, HEAD `f1d52ce`;", f"state after run 39 (2026-12-12 {close}, HEAD `{records}`;"),
    ("row 3 after run 38 per the second inventory: 19 swept, 1 not applicable, 1 partial (`sandbox/commands`), 7 unswept; INCIDENT of run 31:",
     f"run 39 (`39b2cfb`, records `{records}`): `tests/test_business_desk_identifier_scope.py` for `business-desk/<role>/decisions` (two customers of one tenant; real `appointment_id`, "
     "`rfq_id`, `plan_id`, feedback `entity_id` of the other customer's campaign → 404, nothing recorded; `agency` fixture + `service_campaign(…, secondary=True)` + "
     "`second_customer_plan`; SQLite 1 passed, lab 2 passed; file mutations red: record lookup without the id condition → 200, plan comparison removed → 409); EXISTING "
     "COVERAGE: `tests/test_campaign_role_desk.py` already held role, foreign path and an ineligible assignee (409) for the desk, `tests/test_c3_clarification.py` already held "
     "another tenant (404) for `clarifications/propose` — read a route's existing tests before calling it unswept; the §0 «Lab» row was corrected (model container absent); "
     "floor 1039 / 668 / 371 / 43 on `39b2cfb`; row 3 after run 39: 20 swept, 1 not applicable, 1 partial (`sandbox/commands`), 6 unswept (five Studio production routes, "
     "`clarifications/propose`); INCIDENT of run 31:"),
    ("`$W/tmp/r38.json` is the latest model (",
     "`$W/tmp/r39.json` is the latest model (built by `$W/tmp/r39_spec.py <model json> <W> <out>`, mutation times read from the logs; a mutation's `new` text must not hold a "
     "`#` comment inside an open parenthesis; "),
    ("NEXT: run 39 starts directly with AD-05 (no review opening; review 8 opens at run 42) — the 7 unswept row-3 operations in this order: `marketing/clarifications/propose` "
     "(`workspace_brief_id`; `app/c3_clarification.py`, `tests/test_c3_clarification.py`), `business-desk/<role>/decisions` (six ids; `app/campaign_role_desk.py`, "
     "`tests/test_business_authority_paths.py`), then the five Studio production routes under ",
     "NEXT: run 40 starts directly with AD-05 (no review opening; review 8 opens at run 42) — the 6 unswept row-3 operations: `marketing/clarifications/propose` first (already has "
     "a cross-tenant 404 in `tests/test_c3_clarification.py::test_guided_unit_recovery[service-01]`; missing: `workspace_brief_id` of another scope in `selection`, `claim` outside "
     "`selection.claims`; route `app/c3_projection.py::propose_unit` → `c3_clarification.propose`; fixtures `internal_workspace` + `start_recovery` of case `service-01`), then the "
     "five Studio production routes under "),
    ("counters «since review 8» is 4 (the fourth eight-run review was written in run 34; the next opens at run 42) and «since review 32» is 5;",
     "counters «since review 8» is 5 (the fourth eight-run review was written in run 34; the next opens at run 42) and «since review 32» is 6;"),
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
