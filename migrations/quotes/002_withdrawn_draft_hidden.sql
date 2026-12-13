-- Quotes version 2 (AD-58): a draft quote withdrawn before it was ever sent (sent_at IS NULL) is internal work and stays
-- hidden from client contacts at the database policy layer too. Quote lines and orders inherit this through EXISTS on quotes.
DROP POLICY quote_read ON public.quotes;
CREATE POLICY quote_read ON public.quotes FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND coalesce(current_setting('amc.worker_campaign',true),'')=''
 AND (amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner')
      OR (amc_acl.client_scope(tenant_id) IS NOT NULL AND client_id IS NOT DISTINCT FROM amc_acl.client_scope(tenant_id)
          AND state <> 'draft' AND sent_at IS NOT NULL)));
INSERT INTO amc_acl.quote_versions VALUES (2);
