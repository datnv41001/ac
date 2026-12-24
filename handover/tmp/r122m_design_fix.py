# r122m_design_fix.py — run 122 (main session): replace the last bullet of section J of the design brief (the reading of
# the waiting plan was decided the other way after the red test) by the final decisions and the tests added. The anchor
# must match exactly once (asserted). Usage: r122m_design_fix.py
import pathlib

path = pathlib.Path(__file__).resolve().parent / "r122-design.md"
text = path.read_text(encoding="utf-8")
old = """- While a subscription is `past_due` a waiting plan does not take over at the next period; it takes over when the
  subscription is active again (the reading of the Python agent, kept: the trigger of 004 has no such move either).
"""
new = """- A plan that waits takes over at the next period of a subscription `past_due` exactly as of an active one (the reading
  «`past_due` is active with a debt»; the first version of the Python layer deferred the take-over, the test of the period
  rollover was seen red with it and is green now).
- The period policy and the period trigger of 001 accepted an active subscription only: 004 replaces both with the text of
  001 for `active` or `past_due`; the policy and the trigger of a grant refuse an `unpaid` subscription where 001 refused
  an ended one only (and the SQLite guard of a grant too).
- Staff below the role (`viewer`, `editor`) are refused on every write of part three with 404, as for an id that exists
  nowhere: the helper of the house (`staff(db, user, tenant_id, "admin")`) does so, as parts one and two do (the fixed
  journey of part two records the 404 of an editor). The brief asked for 403; that was a fault of the brief.
- Tests added by the main session (seen red first where the behaviour was missing): a late run that succeeds pays once
  and stops the rest; a new failure on an invoice that owed before opens a schedule numbered after the last (after the
  schedule ran out, and after a recorded refund opened the invoice again); a subscription `past_due` runs through the end
  of its period and the plan that waits takes over; (lab) the database refuses a grant to an `unpaid` subscription, its
  positive side first.
- SQLite only so far: the five targeted files 38 passed, 43 skipped (81 collected: the payments file 35 = 15 on both
  arms, 1 pure, 4 lab only); the PostgreSQL arm and the lab were NOT run: the lab is down (Docker Desktop's backend shut
  down at 10:45:06 on 16/12/2026, before the prompt of this run arrived).
"""
assert text.count(old) == 1, text.count(old)
path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
print("design brief section J updated")
