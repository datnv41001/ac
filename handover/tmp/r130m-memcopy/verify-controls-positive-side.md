---
name: verify-controls-positive-side
description: In AMC negative tests a "nothing recorded" control must be shown to
  work on its positive side first; nested fields need the whole foreign parent
  sent as well as each child; a green mutation on PostgreSQL may be RLS; trace a green mutation by frames before naming the layer
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

Three lessons from AMC runs 45 and 46 (2026-12-12), each found by my own checks, not by user feedback:

1. **Check a control's positive side before using it as proof.** `GET …/business-workspace/commands/<key>` returned 404 even after a Marketing manifest existed, so "404 before the control" proved nothing. The working control was the command key itself: the own body is still accepted under the same key after the refusals, and returns 409 «Command key already used with different inputs» once recorded.
2. **Nested fields: send the whole foreign parent and each child separately.** A test that only replaced `target.campaign_id` or `target.brief_id` alone stayed green under a two-layer mutation; the whole-foreign-target variant was what went red (the holding layer was the brief recipient's membership in the caller's tenant).
3. **A mutation that stays green on PostgreSQL may be held by RLS, not by a missing check.** Removing the application scope from a snapshot get still returned None for the other tenant's row (`knowledge_snapshots` has RLS enabled and forced). Prove it with a trace written at the lookup inside a try/except helper (`$W/tmp/r45_probe_mutation.py`) before adding more application layers. On SQLite the same lookup was unreachable (the route refuses earlier), so no single-layer mutation could go red there.

4. **Trace a green mutation by stack frames before naming the holding layer — reading the code guesses wrong.** (AMC run 57, 2026-12-12.) I lowered the route's role in memory and, from reading, named the knowledge-store `Workspace` as the layer that held; a frame trace (wrapping `HTTPException.__init__` and recording `function:line`, `$W/tmp/r57_probe_mutation.py`) showed the 404s came from `working_copy` and the forced `staff_read` row policy on `deliverables`. Probe requirements that cost extra runs when skipped: a route inside a router group has two `dependant` objects (the route's and the group context's) — swap both and assert the swap; `not <generator>` is always False (use `list(...)`); a method's `inspect.getsource` is indented (`textwrap.dedent` before `compile`); a probe file outside the repo needs `pytest_plugins = ["agency_fixtures", "conftest"]`.

5. **A review of mutation logs cannot trust the pytest summary line.** (AMC run 58, seventh eight-run review, 2026-12-12.) A probe that ends with its own assertion reports "1 failed" exactly like a test refusing correctly, and baseline/restored control runs report "passed" exactly like a mutation that stayed green. Classify each log by reading the matrix paragraph of its run (final red, final green, control, repeat, own failure, error), encode that table in the facts script, and let the script assert it agrees with the summaries. Hand recounts matched only after that pass.

6. **Write the model-calls "before" file right after taking the lock.** In run 58 it was forgotten and only the "after" file could be written; the closing scripts do not remind.

7. **Seed one fault per run when proving a spot check of records.** (AMC run 116, 2026-12-16.) Six faults seeded at once made only five checks red (three faults hit the same «Sàn test» check), which proves nothing per fault; run the checker six times with `--seed=1…6` and require at least one red each (`$W/tmp/r116_spotcheck.py`). A raw-SQL negative expects the SQLSTATE of the trigger's FIRST check (55000 when the version does not step), and an agent's count in a report is a claim to recount by command.

**Why:** a vacuous control or a missing variant makes a negative test look verified when it is not; the ledger records these runs as evidence.

**How to apply:** when writing a row-3 negative test in the AMC loop, state the positive side of every control, enumerate the variants of a nested field (whole parent, each child), and when a mutation is green, trace the lookup before concluding anything. Related: [[mutation-specs-compile-and-keep-logs]], [[check-existing-tools-before-writing]], [[amc-project-location-and-env-caveats]].

8. **A proposed negative-test scenario is checked against the code it claims to test before it goes into a sheet.** (AMC run 130, 2026-12-18.) The first draft of field 8 read «raw SQL moves the pointer to a revision written by someone else → refused 42501»; read against `sow_pointer`, the same actor who inserts a revision and then moves the pointer is NOT refused (the author clause is `r.author_id=current_setting('amc.user_id',true)`). State the PROPERTY (a pointer moved by raw SQL to an EXISTING revision written by ANOTHER actor is refused 42501; control: the actor's own revision is accepted) and leave the construction of «another actor» to the run that writes the test, proven red on a copy without the author clause. In the same run: a claim about existing tests («no test sends instruction text or HTML») was wider than the scan behind it (four patterns, 0 files) — a record names the scan and its patterns; «the database sets the time» was verified per module by a case-insensitive clock scan (one trigger sets times; the billing functions only read the clock inside), and the rule of `closed_at` by reading its trigger line (value compared with `ends_at`, no clock read) instead of repeating the comment of its test.
