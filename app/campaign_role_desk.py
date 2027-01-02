"""Campaign-scoped business handoffs share the sales and appointment state machines and signed journal."""
from functools import cache
from typing import Annotated, Literal, get_args

from fastapi import APIRouter, Depends
from pydantic import Field
from sqlalchemy import event, select, text
from sqlalchemy.orm import Session

from . import campaign_operations_appointments as appointments, campaign_operations_crm as crm
from . import quote_sheet, rfq_advice, rfq_aftercare, rfq_coordination, rfq_intake, rfq_permission, rfq_quotes
from .claim_desk import no_cache
from .campaign_operations import OP
from .campaign_operations_contracts import AdviceDigest, AppointmentDecision, Command, Consultation, Id, Note, Positive, Sales
from .campaign_planner import campaign_store
from .database import get_db
from .knowledge_contracts import Input
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import aware, canonical, conflict, digest, missing, parse_time, signed_document, stamp
from .models import Membership, User, new_id
from .security import current_user

router = APIRouter(prefix="/api/tenants/{tenant_id}/campaigns/{campaign_id}/business-desk", tags=["Campaign business desk"])
Role = Literal["marketing_operator","sales_recipient","service_assignee","reviewer","business_owner"]
ROUTING = {"marketing_operator","business_owner"}
GRANT = "campaign_role_grant"
FEEDBACK = "campaign_desk_feedback"


class Grant(Input):
    key: Id
    subject: Id
    role: Role
    enabled: bool
    expected_revision: Annotated[int,Field(strict=True,ge=0)]


class Feedback(Command):
    kind: Literal["review_feedback"]
    entity: Literal["leads","appointments"]
    entity_id: Id
    expected_revision: Positive
    note: Note


Decision = Annotated[rfq_aftercare.Aftercare | rfq_quotes.Quotation | Sales | Consultation | rfq_intake.NewRequest | AppointmentDecision | Feedback,Field(discriminator="kind")]


def sqlite_membership_epochs(connection):
    connection.exec_driver_sql("""CREATE TABLE IF NOT EXISTS campaign_member_epochs
        (tenant_id TEXT NOT NULL,user_id TEXT NOT NULL,epoch INTEGER NOT NULL,PRIMARY KEY(tenant_id,user_id))""")
    for suffix,clause in (("removed","DELETE"),("changed","UPDATE OF role,client_id")):
        condition="WHEN OLD.role IS NOT NEW.role OR OLD.client_id IS NOT NEW.client_id" if suffix=="changed" else ""
        connection.exec_driver_sql(f"""CREATE TRIGGER IF NOT EXISTS campaign_membership_{suffix} AFTER {clause} ON memberships
            FOR EACH ROW {condition} BEGIN INSERT INTO campaign_member_epochs VALUES(OLD.tenant_id,OLD.user_id,1)
            ON CONFLICT(tenant_id,user_id) DO UPDATE SET epoch=epoch+1; END""")


def sqlite_intake_guard(connection):
    connection.exec_driver_sql("""CREATE TRIGGER IF NOT EXISTS campaign_rfq_intake BEFORE INSERT ON knowledge_commands
        FOR EACH ROW WHEN NEW.operation='campaign_sandbox_v2' AND json_extract(NEW.result,'$.kind')='rfq'
        AND NOT EXISTS (SELECT 1 FROM knowledge_commands p JOIN knowledge_commands a ON
          a.tenant_id=p.tenant_id AND a.client_id=p.client_id AND a.brand_id=p.brand_id AND a.operation='campaign_plan_approve'
          AND json_extract(a.result,'$.id')=json_extract(p.result,'$.id') AND json_extract(a.result,'$.digest')=json_extract(p.result,'$.digest')
          WHERE p.operation='campaign_plan' AND p.tenant_id=NEW.tenant_id AND p.client_id=NEW.client_id AND p.brand_id=NEW.brand_id
          AND json_extract(p.result,'$.id')=json_extract(NEW.result,'$.plan_id')
          AND json_extract(p.result,'$.campaign_id')=json_extract(NEW.result,'$.campaign_id')
          AND (json_extract(p.result,'$.buyer_action')='rfq' OR (json_extract(p.result,'$.buyer_action')='appointment'
                AND EXISTS (SELECT 1 FROM json_each(p.result,'$.secondary_conversions') WHERE value='rfq'))))
        BEGIN SELECT RAISE(ABORT,'campaign plan does not authorize quote intake'); END""")


@event.listens_for(Record.__table__,"after_create")
def on_journal_create(_table,connection,**_):
    if connection.dialect.name=="sqlite":
        sqlite_intake_guard(connection)
        from migrations.sandbox_contract import sqlite_business_intake
        sqlite_business_intake(connection)


@event.listens_for(Membership.__table__,"after_create")
def on_membership_create(_table,connection,**_):
    if connection.dialect.name=="sqlite":
        sqlite_membership_epochs(connection)


def member_epoch(store,cid,subject,role):
    if store.postgres:
        envelope={**store.scope,"campaign_id":cid,"role":role,"actor":store.actor,"mode":"grant_epoch","subject":subject}
        return store.db.scalar(text("SELECT amc_acl.campaign_desk(:doc,:proof)"),signed_document(store.db,store.actor,"campaign_role_desk",envelope))
    return store.db.scalar(text("SELECT epoch FROM campaign_member_epochs WHERE tenant_id=:tenant_id AND user_id=:subject"),
                           {"tenant_id":store.scope["tenant_id"],"subject":subject}) or 0


def has_campaign_role(store,cid,role):
    """Check the current actor's scoped authority; callers still enforce their own resource and write contracts."""
    if store.postgres:
        envelope={**store.scope,"campaign_id":cid,"role":role,"actor":store.actor,"mode":"eligible","subject":store.actor}
        signed=signed_document(store.db,store.actor,"campaign_role_desk",envelope)
        return store.db.scalar(text("SELECT amc_acl.campaign_desk(:doc,:proof)"),signed) is True
    current=grant_head(store,cid,store.actor,role)
    return bool(current and current["enabled"] and current["membership_epoch"]==member_epoch(store,cid,store.actor,role))


def scope_rows(store,cid):
    return select(Record).filter_by(**store.scope,visibility="restricted").where(Record.result["campaign_id"].as_string()==cid)


def grant_head(store,cid,subject,role):
    query=scope_rows(store,cid).filter_by(operation=GRANT).where(Record.result["subject"].as_string()==subject,
        Record.result["role"].as_string()==role).order_by(Record.result["revision"].as_integer().desc()).limit(1)
    row=store.db.scalar(query)
    return row.result if row else None


@router.post("/grants")
def set_grant(tenant_id:str,campaign_id:str,body:Grant,user:User=Depends(current_user),db:Session=Depends(get_db)):
    store=campaign_store(db,user,tenant_id,campaign_id,write=True)
    if not store.approver:
        missing()
    def change(at):
        member=db.get(Membership,{"tenant_id":tenant_id,"user_id":body.subject})
        if body.enabled and (not member or member.role not in {"viewer","editor","admin","owner"}):
            missing()
        prior=grant_head(store,campaign_id,body.subject,body.role)
        if body.expected_revision!=(prior["revision"] if prior else 0):
            conflict("Campaign role revision changed")
        epoch=member_epoch(store,campaign_id,body.subject,body.role) if body.enabled else None
        if body.enabled and type(epoch) is not int:
            missing()
        return {"id":new_id(),"campaign_id":campaign_id,"subject":body.subject,"role":body.role,"enabled":body.enabled,"membership_epoch":epoch,
                "revision":body.expected_revision+1,"actor":user.id,"at":stamp(at)},"restricted",None
    return store.command(GRANT,body,change,target=campaign_id)


@router.get("/access")
def access(tenant_id:str,campaign_id:str,user:User=Depends(current_user),db:Session=Depends(get_db)):
    store=campaign_store(db,user,tenant_id,campaign_id,write=False)
    granted=[role for role in get_args(Role) if has_campaign_role(store,campaign_id,role)]
    return {"roles":granted,"may_manage":store.approver}


@router.get("/grants")
def grants(tenant_id:str,campaign_id:str,user:User=Depends(current_user),db:Session=Depends(get_db)):
    store=campaign_store(db,user,tenant_id,campaign_id,write=False)
    if not store.approver:
        missing()
    rows=sorted((r.result for r in db.scalars(scope_rows(store,campaign_id).filter_by(operation=GRANT))),key=lambda v:v["revision"])
    current={(r["subject"],r["role"]):r for r in rows}
    result=[]
    for grant in current.values():
        epoch=member_epoch(store,campaign_id,grant["subject"],grant["role"]) if grant["enabled"] else None
        result.append({**grant,"effective":type(epoch) is int and epoch==grant["membership_epoch"]})
    from .action_outlook import people
    names=people(store,[grant["subject"] for grant in result])
    return [{**grant,"member":names[grant["subject"]]} for grant in result]


class Desk:
    def __init__(self,db,user,tid,cid,role,*,write):
        if write and db.get_bind().dialect.name=="sqlite" and not db.connection().connection.driver_connection.in_transaction:
            db.execute(text("BEGIN IMMEDIATE"))
        self.store=campaign_store(db,user,tid,cid,write=False)
        self.db,self.actor,self.cid,self.role=db,user.id,cid,role

    def procedure(self,mode,**params):
        q={**self.store.scope,"campaign_id":self.cid,"role":self.role,"actor":self.actor,"mode":mode,"aftercare":1,"complaints":1,**params}
        signed=signed_document(self.db,self.actor,"campaign_role_desk",q)
        return self.db.scalar(text("SELECT amc_acl.campaign_desk(:doc,:proof)"),signed)

    def eligible(self,subject,role):
        if self.store.postgres:
            return self.procedure("eligible",subject=subject,role=role) is True
        member=self.db.get(Membership,{"tenant_id":self.store.scope["tenant_id"],"user_id":subject})
        entry=grant_head(self.store,self.cid,subject,role)
        return (member and member.role in {"viewer","editor","admin","owner"} and entry and entry["enabled"]
                and entry["membership_epoch"]==member_epoch(self.store,self.cid,subject,role))

    def active_grant(self, subject, role):
        """A later re-grant must not revive an earlier commercial approval."""
        if self.store.postgres:
            key = self.procedure("active_grant", subject=subject, role=role)
            return key if isinstance(key, str) else None
        if self.eligible(subject, role):
            return grant_head(self.store, self.cid, subject, role)["id"]
        return None

    def inspect(self,key=""):
        if self.store.postgres:
            result=self.procedure("inspect",key=key)
            if result is None:
                missing()
            return result
        if not self.eligible(self.actor,self.role):
            missing()
        rows=list(self.db.scalars(scope_rows(self.store,self.cid).where(Record.operation.in_(("campaign_sandbox_v1",OP,FEEDBACK)))))
        journal=sorted((r.result for r in rows if r.operation!=FEEDBACK), key=lambda e:e["sequence"])
        current={(e["entity"],e["entity_id"]):e["value"] for e in journal if e["entity"] in {"appointments","leads"}}
        items=[]
        for (entity,_),value in sorted(current.items()):
            if self.role=="reviewer":
                value={k:value[k] for k in ("id","revision","plan_id","state")}
            elif self.role == "service_assignee" and entity == "leads":
                if (value.get("support") or {}).get("assignee_id") != self.actor or not rfq_aftercare.assigned(self, value):
                    continue
            elif self.role not in ROUTING and (value.get("assignee_id")!=self.actor or
                    entity!={"sales_recipient":"leads","service_assignee":"appointments"}.get(self.role)):
                continue
            items.append({"entity":entity,"value":value})
        replay=next(({"digest":r.request_digest,"result":r.result} for r in rows if r.actor==self.actor and r.key==key),None)
        allowed={(x["entity"],x["value"]["id"]) for x in items}
        notes=[r.result for r in rows if r.operation==FEEDBACK and (r.result["entity"],r.result["entity_id"]) in allowed
               and not (self.role == "service_assignee" and r.result["entity"] == "leads")]
        visible = {rid for kind, rid in allowed if kind == "leads" and self.role != "reviewer"}
        return {"sources": rfq_permission.originals(rows, visible), "items":items,"feedback":sorted(notes,key=lambda r:(r["recorded_at"],r["id"])),"replay":replay,
                "sequence":(journal[-1]["sequence"] if journal else 0)+1}

    def append(self,prior,op,receipt,key,fp):
        now=self.store.now()
        row={**self.store.scope,"id":receipt["id"],"actor":self.actor,"operation":op,"request_digest":fp,"key":key,
             "visibility":"restricted","result":receipt,"snapshot_id":None,"queued_at":None,"effective_at":now}
        if self.store.postgres:
            self.procedure("append",row={**row,"effective_at":stamp(now)},key=key,prior_revision=prior)
        else:
            self.db.execute(Record.__table__.insert().values(**row))


def rfq_identity_review(value):
    """Campaign attribution and permission to answer are not buyer identity proofs."""
    intake = value.get("intake")
    consent = intake.get("consent") if isinstance(intake, dict) else None
    if value["state"] in {"cancelled", "rejected"}:
        reason = "inactive_request"
    elif value.get("contact_purpose") != "quote_request" or (
            "intake" in value and (consent != {"purpose": "quote_request", "granted": True} or consent["granted"] is not True)):
        reason = "no_quote_permission"
    else:
        # Neither the manual nor landing contract provides a verified contact yet.
        reason = "unverified_identity"
    return {"decision": "keep_separate", "reason": reason}


def assignment_time(value, now):
    # In the RFQ state machine only assign and commercial reassign enter assigned.
    # Use business time, never substitute the journal write time or the original intake.
    start, event_at = value.get("occurred_at"), value.get("last_event_at")
    if not value.get("assignee_id") or not isinstance(start, str) or not isinstance(event_at, str):
        return None
    try:
        received, assigned = parse_time(start), parse_time(event_at)
        if received.tzinfo is None or assigned.tzinfo is None:
            return None
        if aware(received) <= aware(assigned) <= now:
            return aware(assigned)
    except (ValueError, OverflowError):
        return None
    return None


def sales_queue(items, observed_at, eligible):
    """Read projection of visible pending assignments. Never stored in a decision receipt."""
    now = aware(observed_at)
    access, entries = {}, []
    for item in items:
        value = item["value"]
        if item["entity"] != "leads" or value["state"] != "assigned" or item.get("quote_blocked"):
            continue
        subject = value.get("assignee_id")
        if subject not in access:
            access[subject] = bool(subject and eligible(subject, "sales_recipient"))
        assigned = assignment_time(value, now)
        entries.append({
            "plan_id": value["plan_id"], "rfq_id": value["id"], "revision": value["revision"],
            "assigned_at": stamp(assigned) if assigned else None,
            "elapsed_seconds": int((now - assigned).total_seconds()) if assigned else None,
            "recipient_has_access": access[subject],
        })
    entries.sort(key=lambda row: (row["assigned_at"] is None, row["assigned_at"] or "", row["rfq_id"]))
    return {"observed_at": stamp(now), "entries": entries}


def visible_decision(role, record):
    value = record.get("value", {})
    if record.get("entity") != "leads" or not value:
        return record
    if role == "service_assignee":
        fields = ("id", "plan_id", "revision", "state", "support")
        return {**record, "value": {k: value[k] for k in fields}}
    if role in {"sales_recipient", "business_owner"} and "actor" not in record:
        value = crm.legacy_projection(value)
    hidden = {"nurture_receipt", "support_grant", "complaint_reporter", "complaint_review_grant"}
    if role not in {"sales_recipient", "business_owner"}:
        hidden.add("manual_consent")
    if role != "business_owner":
        hidden.add("support")
    elif "complaint" in (value.get("support") or {}):
        # The manager still sees the order, never damaged or withdrawn complaint evidence.
        if (not rfq_aftercare.valid_complaint(value["support"]) or not rfq_aftercare.confirmed_order(value)
                or value["support"].get("order_id") != rfq_aftercare.confirmed_order(value)
                or ("actor" not in record and not record.get("aftercare", {}).get("service_allowed"))):
            hidden.add("support")
    if role == "marketing_operator":
        hidden.add("opportunity")
        if value.get("opportunity"):
            hidden.update({"gross_vnd", "refunded_vnd"})
        if value.get("landing_source") and value["state"] == "rejected":
            value = {**value, "feedback": [{**f, "text": rfq_aftercare.returned(value)} if f["step"] == "reject" else f
                                           for f in value["feedback"]]}
    return {**record, "value": {k: v for k, v in value.items() if k not in hidden}}


@router.get("/{role}/inbox", dependencies=[Depends(no_cache)])
def inbox(tenant_id:str,campaign_id:str,role:Role,user:User=Depends(current_user),db:Session=Depends(get_db)):
    desk=Desk(db,user,tenant_id,campaign_id,role,write=False)
    state=desk.inspect()
    result = {"campaign_id": campaign_id, "role": role, "items": state["items"], "feedback": state["feedback"]}
    grants = rfq_permission.purposes(desk.store, user, campaign_id, state["sources"])
    if role != "reviewer":
        result["items"] = [visible_decision(role, item) for item in state["items"]
                           if item["entity"] != "leads" or rfq_aftercare.project(
                               desk, item, grants.get(item["value"]["id"], ()))]
    observed = desk.store.now()
    if role in {"business_owner", "service_assignee"}:
        result["support_queue"] = rfq_aftercare.support_queue(result["items"], role, observed)
    if role in ROUTING or role == "sales_recipient":
        stopped = {rid for rid, rights in grants.items() if "quote_request" not in rights}
        for item in result["items"]:
            if item["entity"] == "leads":
                value = item["value"]
                item["identity_review"] = rfq_identity_review(value)
                if value.get("landing_source") and (value["id"] in stopped or value["id"] not in state["sources"]):
                    item["quote_blocked"] = True
                    item["identity_review"]["reason"] = "no_quote_permission"
                elif (role in {"sales_recipient", "business_owner"} and (value.get("landing_source") or value.get("quote_source") == "manual")
                      and (value.get("opportunity") or {}).get("status") in {"draft", "approved"}):
                    item["quote_review"] = rfq_quotes.review(desk, value)
        eligible = cache(desk.eligible)  # Request-local only. Re-read grants on every refresh.
        result["sales_queue"] = sales_queue(result["items"], observed, eligible)
        result["coordination"] = rfq_coordination.snapshot(result["items"], role, observed, eligible)
    return result


@router.get("/{role}/rfq-intake", dependencies=[Depends(no_cache)])
def rfq_form(tenant_id: str, campaign_id: str, role: Role, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """What the form of a new request shows, or why this campaign takes none now."""
    if role not in rfq_intake.ROLES:
        missing()
    desk = Desk(db, user, tenant_id, campaign_id, role, write=False)
    if not desk.eligible(user.id, role):
        missing()
    return rfq_intake.form(desk)


@router.get("/sales_recipient/rfqs/{rfq_id}/advice", dependencies=[Depends(no_cache)])
def sales_advice(tenant_id: str, campaign_id: str, rfq_id: str,
                 user: User = Depends(current_user), db: Session = Depends(get_db)):
    desk = Desk(db, user, tenant_id, campaign_id, "sales_recipient", write=False)
    state = desk.inspect()
    for item in state["items"]:
        if item["entity"] == "leads" and item["value"]["id"] == rfq_id and item["value"]["assignee_id"] == user.id:
            return rfq_advice.advice(desk, user, item["value"], state["sources"])
    missing()


@router.get("/sales_recipient/rfqs/{rfq_id}/quote-items", dependencies=[Depends(no_cache)])
def sales_quote_items(tenant_id: str, campaign_id: str, rfq_id: str,
                      user: User = Depends(current_user), db: Session = Depends(get_db)):
    from . import quote_lines

    desk = Desk(db, user, tenant_id, campaign_id, "sales_recipient", write=False)
    value = quote_sheet.assigned_request(desk, user, rfq_id)
    if (value["state"] not in {"accepted", "quoted"} or value.get("ordered")
            or value.get("contact_purpose") != "quote_request" or value.get("sales_accepted") is not True):
        conflict("Chọn yêu cầu đã được Sales tiếp nhận và còn mở.")
    plan = rfq_advice.bound_plan(desk, value)
    if not plan:
        conflict("Kế hoạch đã thay đổi. Kiểm tra lại căn cứ trước khi thêm mặt hàng.")
    return {"items": quote_lines.options(desk.store, plan, value)}


@router.get("/sales_recipient/rfqs/{rfq_id}/quote-sheet", dependencies=[Depends(no_cache)])
def sales_quote_sheet(tenant_id: str, campaign_id: str, rfq_id: str, quote_digest: AdviceDigest,
                      user: User = Depends(current_user), db: Session = Depends(get_db)):
    desk = Desk(db, user, tenant_id, campaign_id, "sales_recipient", write=False)
    return quote_sheet.read_quote_sheet(desk, user, rfq_id, quote_digest)


def permitted(role,cmd):
    if isinstance(cmd, rfq_aftercare.Aftercare):
        return role == rfq_aftercare.ROLES[cmd.step]
    if isinstance(cmd, rfq_quotes.Quotation):
        return role == ("business_owner" if cmd.step == "approve" else "sales_recipient")
    if isinstance(cmd,Feedback):
        return role in {"reviewer","business_owner"}
    if isinstance(cmd,Consultation):
        return role=="sales_recipient"
    if isinstance(cmd, rfq_intake.NewRequest):
        return role in rfq_intake.ROLES
    if isinstance(cmd,Sales):
        if role in ROUTING:
            return cmd.step in {"refer","assign","reassign","cancel"}
        return role=="sales_recipient" and cmd.step in {"accept","reject","quote","order"}
    if role in ROUTING:
        return cmd.step in {"assign","confirm","cancel","reschedule","reassign"}
    return role=="service_assignee" and cmd.step in {"complete","no_show","cancel"}


@router.post("/{role}/decisions", dependencies=[Depends(no_cache)])
def decide(tenant_id:str,campaign_id:str,role:Role,body:Decision,user:User=Depends(current_user),db:Session=Depends(get_db)):
    if not permitted(role,body):
        missing()
    desk=Desk(db,user,tenant_id,campaign_id,role,write=True)
    key="desk:"+digest(canonical([campaign_id,body.request_id]))
    payload = body.model_dump(mode="json")
    if isinstance(body, rfq_quotes.Quotation) and body.manual_consent is None:
        payload.pop("manual_consent")  # Keep the fingerprint of existing quotation requests.
    if isinstance(body, rfq_quotes.Quotation) and body.lines is None:
        payload.pop("lines")  # Do not alter the request hash of a historical single-item quote.
    if isinstance(body, (Sales, rfq_quotes.Quotation)) and body.outcome_factor is None:
        payload.pop("outcome_factor")  # Preserve fingerprints of unclassified and historical decisions.
    if isinstance(body, Sales) and body.response_due_at is None:
        payload.pop("response_due_at")  # Keep historical request fingerprints stable.
    if isinstance(body, (Sales, Consultation)) and body.advice_digest is None:
        payload.pop("advice_digest")
    if isinstance(body, rfq_aftercare.Aftercare):
        for key_name in ("complaint_id", "category", "outcome"):
            if payload[key_name] is None:
                payload.pop(key_name)  # Keep the exact pre-complaint command fingerprint.
    fingerprint=digest(canonical([role, payload]))
    state=desk.inspect(key)
    if isinstance(body, rfq_intake.NewRequest):
        receipt = rfq_intake.record(desk, body, state, key, fingerprint)
        db.commit()
        return visible_decision(role, receipt)
    if isinstance(body,Feedback):
        entity,ident=body.entity,body.entity_id
    elif isinstance(body, (Sales, Consultation, rfq_quotes.Quotation, rfq_aftercare.Aftercare)):
        entity,ident="leads",body.rfq_id
    else:
        entity,ident="appointments",body.appointment_id
    prior=next((x["value"] for x in state["items"] if x["entity"]==entity and x["value"]["id"]==ident),None)
    if not prior or prior["plan_id"]!=body.plan_id:
        missing()
    if isinstance(body, rfq_aftercare.Aftercare):
        rfq_aftercare.check(desk, user, body, prior, state["sources"])
    if old:=state["replay"]:
        if old["digest"]!=fingerprint:
            conflict("Request already used for another business decision")
        if isinstance(body, rfq_aftercare.Aftercare) and body.step in {"open", "transfer", "complain", "review"}:
            saved = old["result"]["value"]
            if body.step == "review" and saved.get("complaint_review_grant") != desk.active_grant(desk.actor, "business_owner"):
                conflict("Quyền xét khiếu nại đã thay đổi.")
            if (saved["support_grant"] != prior.get("support_grant") or
                    saved["support"]["assignee_id"] != prior["support"]["assignee_id"] or
                    not rfq_aftercare.assigned(desk, prior)):
                conflict("Phân công hỗ trợ đã thay đổi. Đọc lại phiếu.")
        return visible_decision(role, old["result"])
    if prior["revision"]!=body.expected_revision:
        conflict("The business case revision changed; reload the inbox")
    event={"id":new_id(),"actor":user.id,"campaign_id":campaign_id,"plan_id":body.plan_id,"entity":entity,"entity_id":ident,
           "recorded_at":stamp(desk.store.now()),"kind":body.kind,"desk_role":role}
    if isinstance(body,Feedback):
        op=FEEDBACK
        event.update(reviewed_revision=prior["revision"],note=body.note)
    else:
        op=OP
        state_slice={entity:{ident:prior}}
        plan={"id":body.plan_id}
        if isinstance(body, rfq_aftercare.Aftercare):
            value = rfq_aftercare.decide(desk, body, prior, event)
        elif isinstance(body, rfq_quotes.Quotation):
            rfq_permission.check(desk.store, user, campaign_id, body, prior, state["sources"])
            value = rfq_quotes.decide(desk, body, prior, event)
        elif isinstance(body, (Sales, Consultation)):
            rfq_permission.check(desk.store, user, campaign_id, body, prior, state["sources"])
            if (isinstance(body, Sales) and body.step == "cancel" and prior["state"] == "ordered"
                    and crm.without_document(prior)):
                conflict("Quản trị viên cần ghi rõ lý do hủy đơn cũ trong sổ chiến dịch.")
            rfq_advice.verify(desk, user, body, prior, state, event)
            _,_,value=crm.observation(body,state_slice,plan,desk.store,recipient=desk.eligible,coordinator=role in ROUTING)
        else:
            _,_,value=appointments.appointment(body,state_slice,plan,desk.store,recipient=desk.eligible)
        event.update(sequence=state["sequence"],step=body.kind if isinstance(body,Consultation) else body.step,
                     value=value, intake_writer="business-intake/1",
                     origin="landing" if value.get("landing_source") else "manual")
    desk.append(prior["revision"],op,event,key,fingerprint)
    db.commit()
    return visible_decision(role, event)
