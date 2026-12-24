---
name: amc-new-table-sqlite-vs-postgres
description: AMC — adding a module with new tables (AD-07 to AD-09 follow AD-06): order of operations around the runtime fingerprint and `auto_lab.py migrate`, and the five things SQLite does not catch that the PostgreSQL lab does
metadata:
  type: feedback
---

When an AMC run adds tables or routes under `app/` and `migrations/`, run the PostgreSQL lab branch of the new test file before trusting the SQLite result, and keep this order:

1. Write the test first, record the red run, then the code.
2. `auto_runtime_lock.py check` (expect `APPROVABLE`) then `append --reason "..."` **before** `auto_lab.py migrate` — the migrate step also runs the registry publisher, which refuses with "Unsupported adapter, role or skill version" until the fingerprint is recorded. Append again after any later code change; each append adds an entry to `migrations/registry-runtime.lock.json` (commit it with the code).
3. A new POST route whose body has fields ending in `id` must be added to `PINNED` in `tests/test_body_identifier_inventory.py`, with a scope test using a real id from another scope.

What SQLite let through and the lab caught (run 63, AD-06, 2026-12-13):
- **Read the response before `db.commit()`**: the actor signature is bound to the transaction, so reloading a row after commit fails under row security ("row is otherwise not present"). Build the view, then commit, then return it.
- **Client contacts (`client_viewer`) read no `brands` row** — the policy is staff only. A `db.get(Brand, …)` that works on SQLite returns `None` on the lab. Before querying any table for a client role, read its policies from `pg_policies` (`$W/tmp/r63_policies.py`).
- **SQLite ignores varchar width**: size columns for the longest value (`condition_confirmed` needed `varchar(24)`).
- A scope policy must not rely on `x IS NOT DISTINCT FROM NULL` for unknown actors: require the membership lookup to be non-null, or a non-member sees tenant-wide rows.
- **`SELECT … FOR UPDATE` needs the UPDATE policy** (run 66, AD-07, 2026-12-13): a row lock on a path written by a client contact (INSERT-only policy) returns nothing, so the route answers 404 on the lab and works on SQLite. Lock the parent row only on a staff write path; on a client write path rely on the policy, the unique constraint and a state computed when read.

**Why:** each of these cost a lab retry in run 63; the first one to two will recur for every remaining sandbox module. This is my own reading of the run, not a correction from the user. Run 66 repeated steps 2 and 3 although this file already said them: `auto_lab.py migrate` ran four times before the fingerprint was recorded, and the default suite went red on the inventory test. Knowing the rule was not enough; the file was not opened before the code was written.

**How to apply:** open this file before the first line of code of a module, and turn steps 2 and 3 into commands of the run, not intentions: right after the last edit of `app/` or `migrations/` run `auto_runtime_lock.py check` and `append --reason`, then `auto_lab.py migrate`; right after the last route is written run `pytest tests/test_body_identifier_inventory.py` alone (a few seconds) and pin what it names. If a draft migration of the current, uncommitted run was already installed in the lab, drop its objects and re-run migrate (`$W/tmp/r63_reinstall.py` as the pattern) rather than adding a fix-up migration. Expected default-suite growth from a new test file: each test using the `api` fixture adds two collected items (one passed, one skipped), a test that needs `AMC_TEST_PG` and a pure test add one each. Related: [[feedback/amc-rls-writes-and-db-policy-tests]], [[feedback/amc-read-a-valid-caller-first]], [[derive-counters-and-silent-checks]].
