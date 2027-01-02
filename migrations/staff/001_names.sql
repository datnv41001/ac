-- Staff directory (C14), an independent product-module line like the customer accounts: the core sequence stays at 27.
-- A staff member writes their own display name for one workspace. The row policies of memberships and users stay as they are:
-- colleagues are read through one function that answers id, name and role, and nothing else, to the staff of that workspace.
CREATE TABLE amc_acl.staff_versions (version integer PRIMARY KEY);
REVOKE ALL ON amc_acl.staff_versions FROM PUBLIC,amc_runtime;
GRANT SELECT ON amc_acl.staff_versions TO amc_runtime;

CREATE TABLE public.staff_names (
 tenant_id varchar(36) NOT NULL,
 user_id varchar(36) NOT NULL,
 name varchar(60) NOT NULL,
 updated_at timestamptz NOT NULL,
 PRIMARY KEY (tenant_id, user_id),
 -- The name leaves with the membership.
 FOREIGN KEY (tenant_id, user_id) REFERENCES public.memberships (tenant_id, user_id) ON DELETE CASCADE,
 CONSTRAINT staff_name_text CHECK (length(btrim(name)) > 0 AND position('@' in name) = 0)
);
ALTER TABLE public.staff_names ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.staff_names FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.staff_names FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT, DELETE, UPDATE (name, updated_at) ON public.staff_names TO amc_runtime;
-- One policy for every verb: the signed person, their own row, while they are staff of the workspace of the transaction.
CREATE POLICY staff_name_own ON public.staff_names TO amc_runtime
 USING (amc_acl.authenticated_actor() AND user_id=current_setting('amc.user_id',true)
        AND amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner'))
 WITH CHECK (amc_acl.authenticated_actor() AND user_id=current_setting('amc.user_id',true)
        AND amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner'));

-- member_role answers NULL outside the workspace of the transaction, so a foreign workspace gives no row.
CREATE FUNCTION amc_acl.staff_directory(t text) RETURNS TABLE (id text, name text, role text)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog AS $$
 SELECT m.user_id::text, n.name::text, m.role::text
 FROM public.memberships m LEFT JOIN public.staff_names n ON (n.tenant_id,n.user_id)=(m.tenant_id,m.user_id)
 WHERE m.tenant_id=t AND m.role IN ('viewer','editor','admin','owner')
   AND amc_acl.authenticated_actor() AND amc_acl.member_role(t) IN ('viewer','editor','admin','owner')
$$;
REVOKE ALL ON FUNCTION amc_acl.staff_directory(text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION amc_acl.staff_directory(text) TO amc_runtime;

INSERT INTO amc_acl.staff_versions VALUES (1);
