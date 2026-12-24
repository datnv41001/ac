# r122m_patch3.py — run 122 (main session): third round of corrections on the code clone, after the new tests were seen red.
# 1. The Python mirror of the dunning run does not run an attempt again that the run itself stopped (as the SQL now does).
# 2. A plan that waits takes over at the next period of a subscription past due exactly as of an active one (the reading
#    «past_due is active with a debt»): the trigger of 004, its SQLite guard, window() and settle().
# 3. The test of the new schedules reads the attempts by their number: the API lists them by their scheduled time, and
#    the schedules of one invoice interleave once a second one opens.
# Every anchor must match exactly once (asserted). Usage: r122m_patch3.py <clone>
import sys
from pathlib import Path

clone = Path(sys.argv[1])


def patch(relative, replacements):
    path = clone / relative
    text = path.read_text(encoding="utf-8")
    for old, new in replacements:
        count = text.count(old)
        if count == 0 and new in text:
            print("   already applied:", old[:60].replace("\n", " "))
            continue
        assert count == 1, f"{relative}: expected exactly one match, found {count}: {old[:80]!r}"
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8", newline="\n")
    print("patched", relative, "|", len(replacements), "replacements")


patch("app/billing_payments.py", [
    ("    for attempt in due:\n",
     "    for attempt in due:\n"
     "        if attempt.state != \"scheduled\":\n"
     "            # An attempt this run stopped already (its invoice was paid by an earlier attempt) is not run again.\n"
     "            continue\n"),
])

patch("app/billing.py", [
    ("the plan waiting for the next period is the plan\n"
     "    of every period after the last one written, and it takes over only from a subscription that is active again.\"\"\"\n",
     "the plan waiting for the next period is the plan\n"
     "    of every period after the last one written.\"\"\"\n"),
    ("    if subscription.status == \"active\":\n"
     "        plan = subscription.pending_plan or plan\n",
     "    plan = subscription.pending_plan or plan\n"),
    ("        if subscription.status == \"active\" and subscription.pending_plan:\n"
     "            # The plan that waited becomes the plan in force before the period that runs on it is written; a subscription\n"
     "            # past due runs on the plan in force until it pays, and the waiting plan takes over only then.\n",
     "        if subscription.pending_plan:\n"
     "            # The plan that waited becomes the plan in force before the period that runs on it is written, for a\n"
     "            # subscription past due as for an active one: it runs with a debt, and nothing else changes.\n"),
])

patch("migrations/billing/004_payments.sql", [
    ("-- plan, as before; every move is the next version. Field 10 of the sheet decides: the failure moves to past_due at once.\n",
     "-- plan, as before; every move is the next version. Field 10 of the sheet decides: the failure moves to past_due at once.\n"
     "-- A subscription past due runs as an active one with a debt, so the plan that waits takes over at its next period too.\n"),
    ("           OR (NEW.status = 'unpaid' AND NEW.plan_code = OLD.plan_code\n"
     "               AND NEW.pending_plan IS NOT DISTINCT FROM OLD.pending_plan AND NEW.ended_at IS NULL)\n"
     "           OR (NEW.status = 'canceled' AND NEW.plan_code = OLD.plan_code AND NEW.pending_plan IS NULL AND NEW.ended_at IS NULL)) THEN\n"
     "     RAISE EXCEPTION 'A subscription that owes goes active or unpaid, or is cancelled' USING ERRCODE='42501';\n",
     "           OR (NEW.status = 'unpaid' AND NEW.plan_code = OLD.plan_code\n"
     "               AND NEW.pending_plan IS NOT DISTINCT FROM OLD.pending_plan AND NEW.ended_at IS NULL)\n"
     "           OR (NEW.status = 'past_due' AND NEW.plan_code IS NOT DISTINCT FROM OLD.pending_plan AND NEW.pending_plan IS NULL\n"
     "               AND NEW.plan_code IS DISTINCT FROM OLD.plan_code AND NEW.ended_at IS NULL)\n"
     "           OR (NEW.status = 'canceled' AND NEW.plan_code = OLD.plan_code AND NEW.pending_plan IS NULL AND NEW.ended_at IS NULL)) THEN\n"
     "     RAISE EXCEPTION 'A subscription that owes goes active or unpaid, or is cancelled' USING ERRCODE='42501';\n"),
    ("      (NEW.status = 'active' AND NEW.plan_code IS NOT DISTINCT FROM OLD.pending_plan AND NEW.pending_plan IS NULL AND NEW.ended_at IS NULL)\n"
     "      OR NEW.status = 'ended') THEN\n",
     "      (NEW.status = 'active' AND NEW.plan_code IS NOT DISTINCT FROM OLD.pending_plan AND NEW.pending_plan IS NULL AND NEW.ended_at IS NULL)\n"
     "      OR (NEW.status = 'past_due' AND NEW.plan_code IS NOT DISTINCT FROM OLD.pending_plan AND NEW.pending_plan IS NULL AND NEW.ended_at IS NULL)\n"
     "      OR NEW.status = 'ended') THEN\n"),
])

patch("app/billing_models.py", [
    ("                 OR (OLD.status = 'past_due' AND NEW.status = 'canceled' AND NEW.plan_code = OLD.plan_code AND NEW.pending_plan IS NULL AND NEW.ended_at IS NULL)\n",
     "                 OR (OLD.status = 'past_due' AND NEW.status = 'past_due' AND NEW.plan_code IS OLD.pending_plan AND NEW.pending_plan IS NULL AND NEW.plan_code IS NOT OLD.plan_code AND NEW.ended_at IS NULL)\n"
     "                 OR (OLD.status = 'past_due' AND NEW.status = 'canceled' AND NEW.plan_code = OLD.plan_code AND NEW.pending_plan IS NULL AND NEW.ended_at IS NULL)\n"),
])

patch("tests/test_billing_payments.py", [
    ("    assert [(attempt[\"attempt_no\"], attempt[\"state\"]) for attempt in dunning[\"attempts\"][3:6]] == [(4, \"done\"), (5, \"stopped\"), (6, \"stopped\")]\n"
     "    assert [(attempt[\"attempt_no\"], attempt[\"scheduled_for\"]) for attempt in dunning[\"attempts\"][6:]] == [\n"
     "        (7, (once_more + 3 * DAY).isoformat()), (8, (once_more + 7 * DAY).isoformat()), (9, (once_more + 14 * DAY).isoformat())]\n",
     "    # The API lists the attempts by their scheduled time, and the two schedules of the invoice interleave: read by number.\n"
     "    by_number = {attempt[\"attempt_no\"]: attempt for attempt in dunning[\"attempts\"]}\n"
     "    assert [by_number[number][\"state\"] for number in (4, 5, 6)] == [\"done\", \"stopped\", \"stopped\"]\n"
     "    assert [by_number[number][\"scheduled_for\"] for number in (7, 8, 9)] == [\n"
     "        (once_more + 3 * DAY).isoformat(), (once_more + 7 * DAY).isoformat(), (once_more + 14 * DAY).isoformat()]\n"
     "    assert sorted(by_number) == list(range(1, 10))\n"),
])
