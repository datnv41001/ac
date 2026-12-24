---
name: amc-rls-writes-and-db-policy-tests
description: AMC tests that write into RLS tables or exercise a database policy
  — assert the row count, take the session tenant from the row, mutate the
  policy through its migration file, and keep pytest tracebacks short
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

Lessons from AMC run 52 (2026-12-12, AD-05, the `review_plan_context` insert policy), found by my own failures, not by user correction:

- An `UPDATE`/`INSERT` under RLS that matches no row raises nothing. When a test writes into an RLS table itself, assert `.rowcount` and fail there; otherwise the test goes red later for a misleading reason. The session context (`set_context`) must take the tenant of the ROW being written, not the account dict's `tenant` key — `account()["tenant"]` in `tests/agency_fixtures.py` is not the owner's tenant.
- A policy that lives in the database cannot be mutated with a file tool. Change it on the lab database by re-running its migration file minus one line, run the test, restore by re-running the unchanged file, and compare `pg_policies` before/after (model: `$W/tmp/r52_mutate.py`). A refusal alone proves nothing about which comparison refused: have the same statement accepted first, then vary one field at a time.
- Check what a fixture really produces before building on its name: `commission_lab` makes a run WITHOUT a commission, and the application answers 409 when sharing an internal-workspace document.
- A long pytest traceback prints fixture accounts' bearer tokens into the log. Run lab tests with `--tb=short` and prefer `api.post(...)` + `assert status, response.text` over `create()` where a failure may dump an actor dict.
- In closing scripts, a `trust(prefix)` helper that looks a row up by field name can match two sheets (`| 11. Test requirements |` exists for AD-35 and AD-05); resolve the row inside the AD-05 brief instead.

**Why:** each of these cost a debugging cycle inside a ~20-minute scheduled run (three failed shapes of one test, one diagnostic run, a clean-up of a leaking log).

**How to apply:** in any AMC test that writes rows directly or tests a SQL-level control, add the `rowcount` assertion, the positive control before the negatives, and `--tb=short` from the first run. Related: [[verify-controls-positive-side]], [[mutation-specs-compile-and-keep-logs]], [[derive-counters-and-silent-checks]].

**Added in run 96 (2026-12-14, AD-60 part four):** `membership_read` hides the membership rows of other members from an editor (see the new-table note): a route that checks the role of a user named in the body through `db.get(Membership, …)` returns 404 for every other staff member when the writer is an editor. The support desk's `assign_ticket` (`app/support_ops.py`) has that lookup and its tests only assign an editor to themself (risk row added to ledger section 11 in run 96; read in code, not reproduced on the lab; no item yet).


**Run 118 (lab-only tests of the writing routes of AD-59 part one).** A test that takes only the lab fixture proves nothing on SQLite (it is skipped there): the SQLite run was green three times while on PostgreSQL 2 of 4 new tests failed. (a) `Session.scalar()` does not pass through a patched `Session.execute()` in SQLAlchemy 2.0.58 (it calls `_execute_internal`): to act «where the API sends its write», hook `psycopg.Cursor.execute` (the statement arrives there as a `str`). (b) After an unhandled route exception uvicorn closes the keep-alive connection right after the 500; the NEXT request of the test then dies with `httpx.ReadError: [WinError 10053]`: send the failing request with `Connection: close` (the client then drops the connection itself). (c) A lost race is reproduced for real by letting a second session call the SAME database function and commit before the API's statement is sent: the function raises 55000 and the route answers 409; the loser's audit list stays empty. **How to apply:** rehearse the lab arm on a scratch clone before the lock (`$W/tmp/r118_lab_rehearse.sh <clone> <workspace> <label> [ARM-ONLY]`), at least twice for timing-sensitive requests.

Run 121: a raw psycopg connection takes `%s` placeholders (an agent without a lab wrote `:name` — the SQLAlchemy form — into a rival INSERT; «syntax error at or near ":"»), and a FastAPI `Response` has no `__getitem__` (`.json()["id"]`). An agent without a lab cannot run its lab-only tests: rehearse the lab arm on its clone BEFORE the lock — the first lab run found two of 46 red, the run after two repairs passed and killed every mutant. A mutation arm on SQLite reports the mutants of PostgreSQL-only branches as SURVIVED or SKIPPED (13 of 17 here): say so in the ledger instead of a bare count.

Clauses moved from the index line on 2026-12-17:
- session tenant from the row, not the account dict)
- mutate a database policy via its migration file and compare `pg_policies`
- `commission_lab` runs have no commission
- run lab tests with `--tb=short` (long tracebacks print fixture tokens)
- `trust()` by field name can match two sheets 
- run 96: the support desk's `assign_ticket` has the same lookup (risk row in section 11, not reproduced on the lab)
- run 118: a lab-only test proves nothing on SQLite — rehearse the lab arm on a clone before the lock
- `Session.scalar()` bypasses a patched `Session.execute()` (hook `psycopg.Cursor.execute`)
- after an unhandled exception the server closes the keep-alive connection (`Connection: close` on the failing request)
- run 121: raw psycopg takes `%s` placeholders and a `Response` has no `__getitem__`
- rehearse the lab arm of an agent without a lab on its clone before the lock
