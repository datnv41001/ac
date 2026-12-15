-- Influence line version 7 (AD-60, the withdrawal path of MKT-14; decision of run 106 in archive part B): a declared outcome
-- that was recorded wrong is never edited; staff withdraw it with a reason, and the outcome is declared again. Shares
-- amc_acl.influence_versions -> [1, 2, 3, 4, 5, 6, 7]; the core sequence stays at 27. A withdrawn outcome takes no change, stays
-- readable and counts in neither total (totals are computed when they are read and look at two statuses only). A reconciled
-- outcome is never withdrawn.

ALTER TABLE public.influence_outcomes
 ADD COLUMN withdraw_reason varchar(240),
 ADD COLUMN withdrawn_at timestamptz,
 ADD COLUMN withdrawn_by varchar(36) REFERENCES public.users(id);
ALTER TABLE public.influence_outcomes DROP CONSTRAINT influence_outcomes_status;
ALTER TABLE public.influence_outcomes ADD CONSTRAINT influence_outcomes_status CHECK (status IN ('declared','reconciled','withdrawn'));
-- A reconciled outcome carries its receipt; a withdrawn one carries its reason, the time and the author of the withdrawal; a
-- declared one carries neither.
ALTER TABLE public.influence_outcomes DROP CONSTRAINT influence_outcomes_receipt;
ALTER TABLE public.influence_outcomes ADD CONSTRAINT influence_outcomes_receipt CHECK (
   (status = 'reconciled' AND receipt_digest IS NOT NULL AND reconciled_at IS NOT NULL AND reconciled_by IS NOT NULL
    AND withdraw_reason IS NULL AND withdrawn_at IS NULL AND withdrawn_by IS NULL)
 OR (status = 'declared' AND receipt_digest IS NULL AND reconciled_at IS NULL AND reconciled_by IS NULL
    AND withdraw_reason IS NULL AND withdrawn_at IS NULL AND withdrawn_by IS NULL)
 OR (status = 'withdrawn' AND receipt_digest IS NULL AND reconciled_at IS NULL AND reconciled_by IS NULL
    AND withdraw_reason IS NOT NULL AND withdrawn_at IS NOT NULL AND withdrawn_by IS NOT NULL));
-- The reason of a withdrawal is 1 to 240 characters once trimmed.
ALTER TABLE public.influence_outcomes ADD CONSTRAINT influence_outcomes_withdraw_reason
 CHECK (withdraw_reason IS NULL OR length(btrim(withdraw_reason)) BETWEEN 1 AND 240);
-- An outcome keeps its post, its figures, its source, its author and its request; the receipt, the withdrawal and the version move.
GRANT UPDATE (status, receipt_digest, reconciled_at, reconciled_by, withdraw_reason, withdrawn_at, withdrawn_by, version, updated_at)
 ON public.influence_outcomes TO amc_runtime;

-- An outcome is fixed but for its receipt, its withdrawal and its version; a change changes something; a reconciled outcome and
-- a withdrawn one take no change; the receipt is written with the reconcile; the withdrawal is written with the withdraw.
CREATE OR REPLACE FUNCTION amc_acl.influence_outcome_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.brief_id IS DISTINCT FROM OLD.brief_id
    OR NEW.prospect_id IS DISTINCT FROM OLD.prospect_id OR NEW.draft_id IS DISTINCT FROM OLD.draft_id
    OR NEW.post_address IS DISTINCT FROM OLD.post_address OR NEW.posted_on IS DISTINCT FROM OLD.posted_on
    OR NEW.reach IS DISTINCT FROM OLD.reach OR NEW.views IS DISTINCT FROM OLD.views
    OR NEW.interactions IS DISTINCT FROM OLD.interactions OR NEW.reposts IS DISTINCT FROM OLD.reposts
    OR NEW.source IS DISTINCT FROM OLD.source OR NEW.source_date IS DISTINCT FROM OLD.source_date
    OR NEW.author_id IS DISTINCT FROM OLD.author_id OR NEW.request_key IS DISTINCT FROM OLD.request_key
    OR NEW.request_digest IS DISTINCT FROM OLD.request_digest OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
   RAISE EXCEPTION 'An outcome keeps its post, its figures, its source, its author and its request' USING ERRCODE='55000';
 END IF;
 IF NEW.status IS NOT DISTINCT FROM OLD.status AND NEW.receipt_digest IS NOT DISTINCT FROM OLD.receipt_digest
    AND NEW.reconciled_at IS NOT DISTINCT FROM OLD.reconciled_at AND NEW.reconciled_by IS NOT DISTINCT FROM OLD.reconciled_by
    AND NEW.withdraw_reason IS NOT DISTINCT FROM OLD.withdraw_reason AND NEW.withdrawn_at IS NOT DISTINCT FROM OLD.withdrawn_at
    AND NEW.withdrawn_by IS NOT DISTINCT FROM OLD.withdrawn_by THEN
   RAISE EXCEPTION 'A change of an outcome changes something' USING ERRCODE='55000';
 END IF;
 IF OLD.status = 'reconciled' THEN
   RAISE EXCEPTION 'A reconciled outcome takes no change' USING ERRCODE='55000';
 END IF;
 IF OLD.status = 'withdrawn' THEN
   RAISE EXCEPTION 'A withdrawn outcome takes no change' USING ERRCODE='55000';
 END IF;
 IF NEW.status IS NOT DISTINCT FROM OLD.status AND (NEW.receipt_digest IS DISTINCT FROM OLD.receipt_digest
    OR NEW.reconciled_at IS DISTINCT FROM OLD.reconciled_at OR NEW.reconciled_by IS DISTINCT FROM OLD.reconciled_by) THEN
   RAISE EXCEPTION 'The receipt of an outcome is written with its reconcile' USING ERRCODE='55000';
 END IF;
 IF NEW.status IS NOT DISTINCT FROM OLD.status AND (NEW.withdraw_reason IS DISTINCT FROM OLD.withdraw_reason
    OR NEW.withdrawn_at IS DISTINCT FROM OLD.withdrawn_at OR NEW.withdrawn_by IS DISTINCT FROM OLD.withdrawn_by) THEN
   RAISE EXCEPTION 'The withdrawal of an outcome is written with its withdraw' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;

-- An outcome leaves its status declared once: it is reconciled with the digest of its receipt, or withdrawn by staff with a
-- reason, the time and the author of the withdrawal; it never goes back.
CREATE OR REPLACE FUNCTION amc_acl.influence_outcome_reconcile() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE staff boolean; wanted text;
BEGIN
 IF NEW.status IS DISTINCT FROM OLD.status THEN
   staff := amc_acl.member_role(NEW.tenant_id) IN ('editor','admin','owner');
   IF OLD.status = 'declared' AND NEW.status = 'withdrawn' THEN
     IF NEW.withdraw_reason IS NULL OR NEW.withdrawn_at IS NULL OR NEW.withdrawn_by IS NULL THEN
       RAISE EXCEPTION 'An outcome is withdrawn with a reason, the time and the author of the withdrawal' USING ERRCODE='42501';
     END IF;
     wanted := 'staff';
   ELSE
     wanted := CASE WHEN OLD.status = 'declared' AND NEW.status = 'reconciled' AND NEW.receipt_digest IS NOT NULL
                         AND NEW.reconciled_at IS NOT NULL AND NEW.reconciled_by IS NOT NULL
                    THEN 'staff' ELSE 'nobody' END;
   END IF;
   IF wanted = 'nobody' OR (wanted = 'staff' AND NOT staff) THEN
     IF OLD.status <> 'declared' THEN
       RAISE EXCEPTION 'An outcome leaves its status declared once, reconciled or withdrawn; it never goes back' USING ERRCODE='42501';
     ELSIF NEW.status = 'withdrawn' THEN
       RAISE EXCEPTION 'An outcome is withdrawn once, by staff, with a reason' USING ERRCODE='42501';
     ELSE
       RAISE EXCEPTION 'An outcome is reconciled once, with the digest of its receipt; it never goes back to declared' USING ERRCODE='42501';
     END IF;
   END IF;
   IF NEW.status = 'reconciled' AND NEW.reconciled_by IS DISTINCT FROM current_setting('amc.user_id',true) THEN
     RAISE EXCEPTION 'The author of the reconcile is the staff member who reconciles the outcome' USING ERRCODE='55000';
   END IF;
   IF NEW.status = 'withdrawn' AND NEW.withdrawn_by IS DISTINCT FROM current_setting('amc.user_id',true) THEN
     RAISE EXCEPTION 'The author of the withdrawal is the staff member who withdraws the outcome' USING ERRCODE='55000';
   END IF;
 END IF;
 RETURN NEW;
END $$;

INSERT INTO amc_acl.influence_versions VALUES (7);
