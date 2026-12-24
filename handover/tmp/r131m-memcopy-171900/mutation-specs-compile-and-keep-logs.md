---
name: mutation-specs-compile-and-keep-logs
description: Mutation-check specs for negative tests must be compile-checked
  before running, and every run must keep its own log; a red caused by a broken
  spec is not evidence
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

A mutation (temporary code change that should turn a negative test red) is evidence only when the mutated code compiles and the test fails at its refusal line. Compile each change before running it and give every attempt its own log name.

**Why:** AMC run 44 (2026-12-12): the `pin` mutation needed four attempts — extra closing paren, then `select` not imported in that module (`NameError`), then a lost paren because the replacement dropped the `scalar(` prefix of the matched text; the first rerun overwrote the previous log. Each wrong attempt cost about a minute and produced a red that proved nothing (recorded in lesson 79).

**How to apply:**
- In the spec generator, `compile(text.replace(old, new), file, "exec")` for every change before any run; the replacement must keep every opening paren that the matched `old` text contained.
- In a module that does not import `select`, use `Session.query(Model)` for an unscoped lookup instead.
- Both mutation tools take one change per JSON file; a multi-layer run passes several files.
- Predict from code, then run: a single removed layer often stays green because another scoped lookup answers (run 44: the approval route needed four layers removed to go red; run 43: my "green" prediction was wrong). Record what actually happened, including the count of layers.
- Use a real record of the other scope in the test; a random id also returns 404 but proves nothing about scope.
- A mutation that replaces a scoped lookup must keep its not-found branch: AMC run 47 (2026-12-12) replaced `s.get(T, key)` with `s.db.get(T, key)`; the store's `get` raises 404 when nothing is found, `db.get` returned `None`, a random id became a 500 and the test went red at the wrong line (before its first assertion). Use `s.db.query(T).filter(T.id == key).scalar() or missing()`. Before a red counts, read the failed test line in the log and the answer inside the assertion.
- `$W/tmp/code_mutate_pg.py` keeps `AMC_TEST_PG` but the lab env file does not set it: `export AMC_TEST_PG=1` in the same subshell, otherwise the run silently repeats the SQLite arm ("2 skipped") under a `-pg` log name (two such runs in run 47; renamed, not deleted, then rerun).
- A file mutation cannot test the PostgreSQL arm of a journey whose fixture needs the runtime fingerprint (AMC fixtures like `commission_lab` that load an adapter): any change under `app/` changes the fingerprint, the fixture breaks ("Unsupported adapter, role or skill version for …") and the test is red for the wrong reason (runs 36 and 48). Mutate in memory instead: `monkeypatch` the function under test with a wrapper passing a proxy store whose `get` is unfiltered, in a throwaway probe that imports its fixtures into its own namespace and calls the test function directly; the mutation tools do not pass `-s`, so the probe writes its trace to a file.
- Concrete in-memory pattern (AMC run 55, 2026-12-12, `$W/tmp/r55_probe_mutation.py`, evidence copy in `$W/evidence/AD-05/`): a throwaway probe module outside `tests/` run with `-c pyproject.toml` from the repo (`PYTHONPATH=.`, `AMC_TEST_PG=1`, repo `tests/` inserted into `sys.path`, fixtures and the test imported into its namespace; import the test under a non-`test_` alias or pytest collects it too); `inspect.getsource(handler)`, drop the decorator line, replace the check, `compile` + `exec` in `dict(vars(module))`, then `monkeypatch.setattr(dependant, "call", new)`. Find the dependant with `fastapi.routing._iter_routes_with_context` (included routers are groups; `app.routes` holds no `APIRoute` for them). Red is evidence only with the status list in the assertion (run 55: `[412, 404, …]` where the first case's 404 came from the removed check). Two probe slips: `except AssertionError as exc` has `exc.args`, not pytest's `exc.value`.
- Simpler in-memory variant when the route calls a plain module function through the module attribute (AMC run 56, `$W/tmp/r56_probe_mutation.py`): `inspect.getsource(module.func)`, replace the check, `compile` + `exec` in `dict(vars(module))`, `monkeypatch.setattr(module, "func", new)` — no route lookup needed (`studio.intake(...)` in `app/storyboard_distribution.py` resolves the attribute at call time). Worked first run: `[409, 200, 409]`.
- Read the answer inside the red assertion: a two-layer mutation that stays red may be held by a further layer (run 48: the knowledge store's authority check answered 409 when the command was recorded) — record the layer count and the message.
- Related: [[derive-counters-and-silent-checks]], [[amc-project-location-and-env-caveats]].


**Run 118 (AMC, AD-59 part one).** `probe_mutate.py` writes ONE trace file and it holds the outcome of the LAST variant that ran (the probe's own comment says so): a mutant that is red on the SQLite variant and green on the PostgreSQL variant read «SURVIVED» until the driver (`$W/tmp/r118_mutate.py`, patched by `r118_patch_driver4.py`) read each variant from the pytest log (red = the test itself failed, green = only the probe's assertion failed). Two rehearsal attempts shared one log label and the second overwrote the per-mutant logs of the first (the aggregate of attempt 1 is lost). **How to apply:** read the verdict per variant and name the variants in the record; give every attempt its own label (`--label=<text>`) before the first run; copy a finished attempt's logs into their own folder before starting the next.

Clauses moved from the index line on 2026-12-17:
- a red from a broken spec is not evidence (AMC run 44: four attempts for one mutation)
- keep the not-found branch
- journeys whose fixture needs the runtime fingerprint are mutated in memory, never by file
- run 118: the probe's trace file holds the LAST variant's outcome — read each variant from the pytest log and give every attempt its own label

Run 125 (2026-12-17): before measuring the `except` mutations of a function, COUNT its repeated blocks by command — `write_run` of app/billing_payments.py carried the same guard three times in a row since run 122 (behaviour unchanged, no test and no lint saw it), and on the unfixed tree the removal of the first copy SURVIVED because the two other copies hid it (the plain spec was BROKEN: «occurs 3 times»). Remove the copies first (a decision row), then measure. And two refusals that share a word («thành công» in «Chỉ hoàn tiền cho lần thanh toán thành công» and «Số hoàn tiền không vượt số đã ghi là thành công …») make a test that looks for that word blind: the first clone rehearsal of run 125 left mutation 25 alive; a test must look for the words of ONE refusal alone. Model of a mutation driver with a masked demonstration: `$W/tmp/q125_mutate.py` (`--check` for every anchor, `--masked`), rehearsal `tmp/r125m_mut.sh <clone> <label> …` (about 4 minutes for 39 runs on the lab).
