-- Billing line version 5 (AD-59: the note of a refund decision). Version 4 took the note of the person who decides a
-- request for a refund and checked its length, but kept it nowhere: the row had no column, so the note was lost as soon
-- as the answer was sent. The note is kept with the decision now: the one who asked, the one who records the returned
-- money and the auditor read why a refund was approved or rejected next to its status, and the audit event of the
-- decision carries it too. The column is written in the decision step alone and never moves after it; the trigger of
-- the table keeps that law as it keeps the steps themselves. The runtime role keeps the read of the whole table that
-- 004 granted (a grant on a table covers a column added later) and still writes nothing itself; no policy changes.
-- Shares amc_acl.billing_versions -> [1, 2, 3, 4, 5]. Re-run only through the migration publisher.
ALTER TABLE public.billing_refunds ADD COLUMN decision_note varchar(160) NOT NULL DEFAULT '';

-- A refund moves requested -> approved or rejected, then approved -> recorded, at its next version. Everything but the
-- status, the version and the decision columns is fixed; a rejected refund never moves again. The note of the decision
-- arrives with the first move alone: in the recording it is fixed like the rest. The body is the one of 004 plus that
-- one line.
CREATE OR REPLACE FUNCTION amc_acl.billing_refund_step() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.payment_id IS DISTINCT FROM OLD.payment_id
    OR NEW.amount_minor IS DISTINCT FROM OLD.amount_minor OR NEW.reason IS DISTINCT FROM OLD.reason
    OR NEW.request_key IS DISTINCT FROM OLD.request_key OR NEW.request_digest IS DISTINCT FROM OLD.request_digest
    OR NEW.created_by IS DISTINCT FROM OLD.created_by OR NEW.created_at IS DISTINCT FROM OLD.created_at
    OR NEW.version <> OLD.version + 1
    OR NOT ((OLD.status = 'requested' AND NEW.status IN ('approved','rejected'))
            OR (OLD.status = 'approved' AND NEW.status = 'recorded'))
    OR (OLD.status <> 'requested' AND NEW.decision_note IS DISTINCT FROM OLD.decision_note) THEN
   RAISE EXCEPTION 'refund_state' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.billing_refund_step() FROM PUBLIC,amc_runtime;

-- Decides a requested refund as an administrator or the owner: approved, or rejected, now with the note of the decision
-- on the row. A stale version or a refund that is no longer requested is refused. An approval never lets the approved
-- and recorded refunds of the payment go past what the payment carries, so two requests approved together cannot
-- overdraw it. The body is the one of 004; the update writes the note it received.
CREATE OR REPLACE FUNCTION amc_acl.refund_decide(p_tenant varchar, p_refund varchar, p_decision varchar, p_note varchar,
                                      p_version integer, p_now timestamptz, p_actor varchar) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE held public.billing_refunds%ROWTYPE; held_payment public.billing_payments%ROWTYPE;
BEGIN
 IF amc_acl.authenticated_actor() IS NOT TRUE OR p_tenant IS DISTINCT FROM current_setting('amc.tenant_id',true)
    OR p_actor IS DISTINCT FROM current_setting('amc.user_id',true)
    OR amc_acl.member_role(p_tenant) NOT IN ('admin','owner') THEN
   RAISE EXCEPTION 'Only an administrator or the owner of the tenant decides a refund' USING ERRCODE='42501';
 END IF;
 PERFORM pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_tenant,42));
 IF p_decision IS NULL OR p_decision NOT IN ('approve','reject') OR p_note IS NULL OR length(p_note) > 160 THEN
   RAISE EXCEPTION 'A decision approves or rejects, with a note that fits' USING ERRCODE='42501';
 END IF;
 SELECT * INTO held FROM public.billing_refunds WHERE tenant_id=p_tenant AND id=p_refund FOR UPDATE;
 IF NOT FOUND THEN
   RAISE EXCEPTION 'The refund is not part of this tenant' USING ERRCODE='42501';
 END IF;
 IF p_version IS DISTINCT FROM held.version THEN
   RAISE EXCEPTION 'refund_version' USING ERRCODE='55000';
 END IF;
 IF held.status <> 'requested' THEN
   RAISE EXCEPTION 'refund_state' USING ERRCODE='55000';
 END IF;
 SELECT * INTO held_payment FROM public.billing_payments WHERE tenant_id=p_tenant AND id=held.payment_id;
 IF p_decision = 'approve'
    AND coalesce((SELECT sum(r.amount_minor) FROM public.billing_refunds r
                  WHERE (r.tenant_id,r.payment_id)=(p_tenant,held_payment.id)
                    AND r.status IN ('approved','recorded') AND r.id <> held.id),0) + held.amount_minor > held_payment.amount_minor THEN
   RAISE EXCEPTION 'refund_amount' USING ERRCODE='55000';
 END IF;
 UPDATE public.billing_refunds SET status=(CASE p_decision WHEN 'approve' THEN 'approved' ELSE 'rejected' END),
        decided_by=p_actor, decided_at=p_now, version=held.version + 1, decision_note=p_note
  WHERE tenant_id=p_tenant AND id=held.id;
 RETURN true;
END $$;
REVOKE ALL ON FUNCTION amc_acl.refund_decide(varchar,varchar,varchar,varchar,integer,timestamptz,varchar) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION amc_acl.refund_decide(varchar,varchar,varchar,varchar,integer,timestamptz,varchar) TO amc_runtime;

INSERT INTO amc_acl.billing_versions VALUES (5);
