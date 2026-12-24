"""Run 96: append what run 96 taught to three feedback notes (append-only; each file must not hold the marker yet).
Usage: r96_feedback.py <memory dir>"""
import sys
from pathlib import Path

M = Path(sys.argv[1]) / "feedback"
NOTES = {
    "amc-new-table-sqlite-vs-postgres.md": (
        "**Added in run 96 (2026-12-14, AD-60 part four):** a rule about the role of ANOTHER user (the staff member in charge of a task) cannot be read through `memberships` in the writer's session on PostgreSQL: "
        "the policy `membership_read` lets an editor read only their OWN row (`user_id = current_setting('amc.user_id') OR member_role IN ('admin','owner')`), so the route answered 404 and the trigger raised 42501 for a valid second staff member, "
        "while SQLite stayed green (the ORM lookup sees every row). Read such a role through a SECURITY DEFINER function of the migration owner on ALL three layers (policy, trigger, route): "
        "`amc_acl.influence_staff(tenant, user)` — `LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog`, bound to the tenant of the transaction, `REVOKE ALL … FROM PUBLIC; GRANT EXECUTE … TO amc_runtime`; the route branches on the dialect. "
        "The lab test must have an editor work with an assignee who is another member. When the lab finds a defect in a migration already installed: drop the draft objects of that version in the lab only "
        "(`$W/tmp/r96_reinstall.py`: assert that the database name starts with `amc_test` and that the version list is the expected one), fix the file, append the fingerprint again, migrate again. "
        "A mutation that survives one test node is not a surviving mutation until the test that really asserts the rule has been found (run 96: the staff lookup skipped on PostgreSQL stayed green with the isolation test, "
        "which keeps that rule in raw SQL only, and was killed by the overdue test: 409 instead of 404, because the row policy holds underneath). "
        "A test bug to watch in raw INSERT templates: a `str.replace` on a VALUES list can drop one expression (42601 `INSERT has more target columns than expressions`)."
    ),
    "amc-closing-library-gotchas.md": (
        "**Added after the release of run 96 (2026-12-14):** (54) the masked lock copy of a run has two shapes — the three lock lines (`item=`, `started=`, `token=<masked>`) in run 96, the one-line `run-status` report in run 95 — "
        "so the pre-write check compares item, start and the token line in the shape of the copy (run 96 stopped on the first attempt: nothing was written); "
        "(55) a collected count typed from arithmetic in the head is still a typed count (run 96: 1220 written for 754 + 470); keep the assert on the floor in the closing script, it caught it; "
        "(56) `auto_runtime_lock.py check --receipt <file> > log 2>&1` puts `RESULT:` into the log and the receipt into the file, so assert on the log for the later checks; "
        "(57) the first `RESULT` line of an `append` record is `APPROVABLE` (the state before) and the second is `APPROVED`: assert the second is present; "
        "(58) a spot check fails on its own typed expectations as often as on the record (run 96: changed lines must be counted positionally around an inserted row, and a phrase copied as «Mở từ 96» was written «Mở từ lượt 96»): print the facts behind a failed check before touching the record; "
        "(59) `c.after(prefix, [row])` inserts a row after a table row (a risk row at the end of the section-11 table); the guard then reports section 11 among the changed sections; "
        "(60) the evidence copy step and the hash listing must run AFTER every helper of the run exists, or run a second time for the late tools."
    ),
    "amc-rls-writes-and-db-policy-tests.md": (
        "**Added in run 96 (2026-12-14, AD-60 part four):** `membership_read` hides the membership rows of other members from an editor (see the new-table note): a route that checks the role of a user named in the body through `db.get(Membership, …)` "
        "returns 404 for every other staff member when the writer is an editor. The support desk's `assign_ticket` (`app/support_ops.py`) has that lookup and its tests only assign an editor to themself "
        "(risk row added to ledger section 11 in run 96; read in code, not reproduced on the lab; no item yet)."
    ),
}
for name, text in NOTES.items():
    path = M / name
    raw = path.read_bytes()
    assert b"\r" not in raw, name
    body = raw.decode("utf-8")
    marker = text.split("**")[1]
    assert body.count(marker) == 0, (name, body.count(marker))
    assert body.endswith("\n"), name
    path.write_bytes((body.rstrip("\n") + "\n\n" + text + "\n").encode("utf-8"))
    print(name, "->", len((body.rstrip("\n") + "\n\n" + text + "\n").encode("utf-8")), "bytes")
