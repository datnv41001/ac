-- Influence line version 5 (AD-60, part four of MKT-14 beyond its acceptance signal): the event tasks of a brief that was
-- handed over. Shares amc_acl.influence_versions -> [1, 2, 3, 4, 5]; the core sequence stays at 27.
-- A task has a title, a deadline that is an instant (the request names its UTC offset), a staff member of the tenant in
-- charge, and a status todo or done with the time and the author of the finish. Staff add a task, change the staff member in
-- charge and finish it; every change moves the version by one and is made from the version that was read. Whether a task is
-- overdue is computed when it is read, never stored. A finished task takes no change. The contact of the client reads.
-- Whether a user holds a staff role of the tenant is read as the migration owner, as amc_acl.member_role does for the actor:
-- the row policy of memberships lets an editor read their own membership only, and the staff member in charge of a task
-- is often another member. The function answers for the tenant of the transaction only.

CREATE FUNCTION amc_acl.influence_staff(t text, u text) RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog AS $$
    SELECT EXISTS (SELECT 1 FROM public.memberships m
                   WHERE m.tenant_id=t AND t=current_setting('amc.tenant_id',true) AND m.user_id=u
                     AND m.role IN ('editor','admin','owner'))
$$;
REVOKE ALL ON FUNCTION amc_acl.influence_staff(text, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION amc_acl.influence_staff(text, text) TO amc_runtime;

CREATE TABLE public.influence_event_tasks (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 brief_id varchar(36) NOT NULL,
 title varchar(160) NOT NULL,
 assignee_id varchar(36) NOT NULL REFERENCES public.users(id),
 deadline timestamptz NOT NULL,
 status varchar(8) NOT NULL,
 done_at timestamptz,
 done_by varchar(36) REFERENCES public.users(id),
 author_id varchar(36) NOT NULL REFERENCES public.users(id),
 version integer NOT NULL,
 request_key varchar(96) NOT NULL,
 request_digest varchar(64) NOT NULL,
 created_at timestamptz NOT NULL,
 updated_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, brief_id) REFERENCES public.influence_briefs (tenant_id, id),
 CONSTRAINT uq_influence_event_tasks_tenant_id UNIQUE (tenant_id, id),
 CONSTRAINT uq_influence_event_tasks_request UNIQUE (tenant_id, author_id, request_key),
 CONSTRAINT influence_event_tasks_title CHECK (length(trim(title)) > 0),
 CONSTRAINT influence_event_tasks_status CHECK (status IN ('todo','done')),
-- A finished task carries the time and the author of its finish; a task still to do carries neither.
 CONSTRAINT influence_event_tasks_finished CHECK ((status = 'done' AND done_at IS NOT NULL AND done_by IS NOT NULL)
                                                  OR (status = 'todo' AND done_at IS NULL AND done_by IS NULL)),
 CONSTRAINT influence_event_tasks_version CHECK (version > 0),
 CONSTRAINT influence_event_tasks_digest CHECK (length(request_digest) = 64)
);
CREATE INDEX ix_influence_event_tasks_brief ON public.influence_event_tasks (tenant_id, brief_id, deadline);
ALTER TABLE public.influence_event_tasks ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.influence_event_tasks FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.influence_event_tasks FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.influence_event_tasks TO amc_runtime;
-- A task is never removed and keeps its brief, its title, its deadline, its author and its request; only the staff member in
-- charge, the finish and the version move.
GRANT UPDATE (assignee_id, status, done_at, done_by, version, updated_at) ON public.influence_event_tasks TO amc_runtime;
-- A task is read by whoever reads its brief; the policy of the brief narrows the lookup.
CREATE POLICY influence_event_task_read ON public.influence_event_tasks FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.influence_briefs b WHERE (b.tenant_id,b.id)=(influence_event_tasks.tenant_id,influence_event_tasks.brief_id)));
-- Only staff write a task: at its first version, still to do, on a brief that was handed over, with a staff member of the
-- tenant in charge.
CREATE POLICY influence_event_task_add ON public.influence_event_tasks FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND author_id=current_setting('amc.user_id',true)
 AND version=1 AND status='todo' AND done_at IS NULL AND done_by IS NULL
 AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner')
 AND EXISTS (SELECT 1 FROM public.influence_briefs b
             WHERE (b.tenant_id,b.id)=(influence_event_tasks.tenant_id,influence_event_tasks.brief_id) AND b.status='handed_over')
 AND amc_acl.influence_staff(influence_event_tasks.tenant_id, influence_event_tasks.assignee_id));
-- A task is changed by staff, and the staff member in charge stays a staff member of the tenant.
CREATE POLICY influence_event_task_change ON public.influence_event_tasks FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'))
 WITH CHECK (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner')
             AND amc_acl.influence_staff(influence_event_tasks.tenant_id, influence_event_tasks.assignee_id));

-- A task is fixed but for its assignee, its finish and its version; a change changes something; a finished task takes no
-- change; the time and the author of the finish are written with the finish.
CREATE FUNCTION amc_acl.influence_event_task_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.brief_id IS DISTINCT FROM OLD.brief_id
    OR NEW.title IS DISTINCT FROM OLD.title OR NEW.deadline IS DISTINCT FROM OLD.deadline OR NEW.author_id IS DISTINCT FROM OLD.author_id
    OR NEW.request_key IS DISTINCT FROM OLD.request_key OR NEW.request_digest IS DISTINCT FROM OLD.request_digest
    OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
   RAISE EXCEPTION 'An event task keeps its brief, its title, its deadline, its author and its request' USING ERRCODE='55000';
 END IF;
 IF NEW.assignee_id IS NOT DISTINCT FROM OLD.assignee_id AND NEW.status IS NOT DISTINCT FROM OLD.status
    AND NEW.done_at IS NOT DISTINCT FROM OLD.done_at AND NEW.done_by IS NOT DISTINCT FROM OLD.done_by THEN
   RAISE EXCEPTION 'A change of an event task changes something' USING ERRCODE='55000';
 END IF;
 IF OLD.status = 'done' THEN
   RAISE EXCEPTION 'A finished event task takes no change' USING ERRCODE='55000';
 END IF;
 IF NEW.status IS NOT DISTINCT FROM OLD.status AND (NEW.done_at IS DISTINCT FROM OLD.done_at OR NEW.done_by IS DISTINCT FROM OLD.done_by) THEN
   RAISE EXCEPTION 'The time and the author of the finish are written with the finish' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.influence_event_task_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER influence_event_task_fixed BEFORE UPDATE ON public.influence_event_tasks
 FOR EACH ROW EXECUTE FUNCTION amc_acl.influence_event_task_fixed();

-- Every change moves the version by one.
CREATE FUNCTION amc_acl.influence_event_task_step() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.version <> OLD.version + 1 THEN
   RAISE EXCEPTION 'Every change of an event task moves its version by one' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.influence_event_task_step() FROM PUBLIC,amc_runtime;
CREATE TRIGGER influence_event_task_step BEFORE UPDATE ON public.influence_event_tasks
 FOR EACH ROW EXECUTE FUNCTION amc_acl.influence_event_task_step();

-- The staff member in charge of a task is a staff member of the tenant, and changes only before the task is finished.
CREATE FUNCTION amc_acl.influence_event_task_assignee() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE staff boolean; wanted text;
BEGIN
 IF NEW.assignee_id IS DISTINCT FROM OLD.assignee_id THEN
   staff := amc_acl.member_role(NEW.tenant_id) IN ('editor','admin','owner');
   wanted := CASE WHEN OLD.status <> 'done' AND amc_acl.influence_staff(NEW.tenant_id, NEW.assignee_id)
                  THEN 'staff' ELSE 'nobody' END;
   IF wanted = 'nobody' OR (wanted = 'staff' AND NOT staff) THEN
     RAISE EXCEPTION 'The staff member in charge of an event task is a staff member of the tenant, and changes before the task is finished' USING ERRCODE='42501';
   END IF;
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.influence_event_task_assignee() FROM PUBLIC,amc_runtime;
CREATE TRIGGER influence_event_task_assignee BEFORE UPDATE ON public.influence_event_tasks
 FOR EACH ROW EXECUTE FUNCTION amc_acl.influence_event_task_assignee();

-- A task is finished once, with the time and the author of the finish, by the staff member who finishes it; it never goes back.
CREATE FUNCTION amc_acl.influence_event_task_done() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE staff boolean; wanted text;
BEGIN
 IF NEW.status IS DISTINCT FROM OLD.status THEN
   staff := amc_acl.member_role(NEW.tenant_id) IN ('editor','admin','owner');
   wanted := CASE WHEN OLD.status = 'todo' AND NEW.status = 'done' AND NEW.done_at IS NOT NULL AND NEW.done_by IS NOT NULL
                  THEN 'staff' ELSE 'nobody' END;
   IF wanted = 'nobody' OR (wanted = 'staff' AND NOT staff) THEN
     RAISE EXCEPTION 'An event task is finished once, with the time and the author of the finish; it never goes back' USING ERRCODE='42501';
   END IF;
   IF NEW.done_by IS DISTINCT FROM current_setting('amc.user_id',true) THEN
     RAISE EXCEPTION 'The author of the finish is the staff member who finishes the task' USING ERRCODE='55000';
   END IF;
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.influence_event_task_done() FROM PUBLIC,amc_runtime;
CREATE TRIGGER influence_event_task_done BEFORE UPDATE ON public.influence_event_tasks
 FOR EACH ROW EXECUTE FUNCTION amc_acl.influence_event_task_done();

INSERT INTO amc_acl.influence_versions VALUES (5);
