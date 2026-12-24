# r122m_patch_sql.py — run 122 (main session): four corrections of migrations/billing/004_payments.sql on the code clone,
# found by reading the file the SQL agent wrote. Every replacement must match exactly once (asserted); the file is read
# and written as UTF-8 with LF. Usage: r122m_patch_sql.py <clone>
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "migrations" / "billing" / "004_payments.sql"
text = path.read_text(encoding="utf-8")

REPLACEMENTS = [
    # 1. A refund moves at its next version, as the comment of the table says and as every function does.
    ("    OR NEW.created_by IS DISTINCT FROM OLD.created_by OR NEW.created_at IS DISTINCT FROM OLD.created_at\n"
     "    OR NOT ((OLD.status = 'requested' AND NEW.status IN ('approved','rejected'))\n",
     "    OR NEW.created_by IS DISTINCT FROM OLD.created_by OR NEW.created_at IS DISTINCT FROM OLD.created_at\n"
     "    OR NEW.version <> OLD.version + 1\n"
     "    OR NOT ((OLD.status = 'requested' AND NEW.status IN ('approved','rejected'))\n"),
    # 2. A schedule that opens again on the same invoice is numbered after its last attempt (a schedule that ran out, or
    #    one stopped by a payment and reopened by a recorded refund): the unique pair is kept, the number is not capped.
    ("-- the policy of the tenant, one row per try. Only the state, the outcome and the decision moment ever move; the pair\n"
     "-- invoice and attempt number is unique in the tenant, so one invoice carries one schedule at a time.\n",
     "-- the policy of the tenant, one row per try. Only the state, the outcome and the decision moment ever move; the pair\n"
     "-- invoice and attempt number is unique in the tenant, so a schedule that opens again on the same invoice is numbered\n"
     "-- after the last attempt it already carries.\n"),
    (" CONSTRAINT billing_dunning_attempts_no CHECK (attempt_no BETWEEN 1 AND 3),\n",
     " CONSTRAINT billing_dunning_attempts_no CHECK (attempt_no > 0),\n"),
    ("        v_id varchar(36); digest varchar(64); v_day1 integer; v_day2 integer; v_day3 integer;\n",
     "        v_id varchar(36); digest varchar(64); v_day1 integer; v_day2 integer; v_day3 integer; v_base integer;\n"),
    ("     IF NOT FOUND THEN v_day1 := 3; v_day2 := 7; v_day3 := 14; END IF;\n",
     "     IF NOT FOUND THEN v_day1 := 3; v_day2 := 7; v_day3 := 14; END IF;\n"
     "     SELECT coalesce(max(attempt_no),0) INTO v_base FROM public.billing_dunning_attempts\n"
     "      WHERE tenant_id=p_tenant AND invoice_id=p_invoice;\n"),
    ("p_invoice,v_id,1,p_now + v_day1 * interval '1 day'", "p_invoice,v_id,v_base + 1,p_now + v_day1 * interval '1 day'"),
    ("p_invoice,v_id,2,p_now + v_day2 * interval '1 day'", "p_invoice,v_id,v_base + 2,p_now + v_day2 * interval '1 day'"),
    ("p_invoice,v_id,3,p_now + v_day3 * interval '1 day'", "p_invoice,v_id,v_base + 3,p_now + v_day3 * interval '1 day'"),
    # 3. Every failed payment moves an active subscription to past_due, whether or not it opened a schedule (the Python
    #    arm of the route does the same).
    ("     UPDATE public.subscriptions SET status='past_due', version=version + 1 WHERE tenant_id=p_tenant AND status='active';\n"
     "   END IF;\n"
     " END IF;\n"
     " RETURN true;\n",
     "   END IF;\n"
     "   UPDATE public.subscriptions SET status='past_due', version=version + 1 WHERE tenant_id=p_tenant AND status='active';\n"
     " END IF;\n"
     " RETURN true;\n"),
    # 4. The rows of the loop were read before the stops this run makes: each attempt is read again under its lock, and
    #    one this run stopped already is not run again (the trigger of an attempt refuses a second decision).
    ("DECLARE held public.billing_dunning_attempts%ROWTYPE; held_invoice public.billing_invoices%ROWTYPE;\n"
     "        v_id varchar(36); v_due integer; v_ran integer;\n",
     "DECLARE held public.billing_dunning_attempts%ROWTYPE; fresh public.billing_dunning_attempts%ROWTYPE;\n"
     "        held_invoice public.billing_invoices%ROWTYPE; v_id varchar(36); v_due integer; v_ran integer;\n"),
    ("             ORDER BY scheduled_for, invoice_id, attempt_no FOR UPDATE LOOP\n"
     "   -- An attempt stopped while this loop was open (its invoice was paid by an earlier attempt of the same run) is not\n"
     "   -- run again; the schedule order still holds for the rest.\n"
     "   CONTINUE WHEN held.state <> 'scheduled';\n",
     "             ORDER BY scheduled_for, invoice_id, attempt_no LOOP\n"
     "   -- The rows of the loop were read before the stops this run makes, so each attempt is read again under its lock:\n"
     "   -- one stopped already (its invoice was paid by an earlier attempt of the same run) is not run again.\n"
     "   SELECT * INTO fresh FROM public.billing_dunning_attempts WHERE tenant_id=p_tenant AND id=held.id FOR UPDATE;\n"
     "   IF NOT FOUND OR fresh.state <> 'scheduled' THEN CONTINUE; END IF;\n"
     "   held := fresh;\n"),
]
for old, new in REPLACEMENTS:
    count = text.count(old)
    assert count == 1, f"expected exactly one match, found {count}: {old[:70]!r}"
    text = text.replace(old, new)
path.write_text(text, encoding="utf-8", newline="\n")
print("patched", path.name, "|", len(REPLACEMENTS), "replacements |", text.count("\n") + 1, "lines")
print("dollar-quote tokens", text.count("$$"), "| END $$; count", text.count("END $$;"),
      "| attempt_no rule:", "CHECK (attempt_no > 0)" in text, "| CONTINUE WHEN left:", text.count("CONTINUE WHEN"))
