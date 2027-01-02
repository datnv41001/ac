"""The work that waits for one person (D4, step 1): late work handed to them, complaints, quote requests near their deadline, decisions of
an approver, documents a customer sent back, posts whose hour has come and tasks of a meeting. Nothing is stored and nothing is sent: every row is derived on read from the records of its
own screen, so it leaves the list when the work is done or the right is gone, and the count leaves with it.

Each source is read on its own. One that fails is named in `unread` and the others still answer, because a list that could not be read
must never look like a list without work. A customer's sales calls are not counted here: that screen does not exist yet."""
import logging
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, time, timedelta
from functools import cache
from types import SimpleNamespace
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import Text, and_, cast, func, select
from sqlalchemy.orm import Session

from . import campaign_role_desk, community_desk, manual_post, meeting_tasks, owner_overview, post_board, redaction, weekly_handover
from .billing import clock
from .claim_desk import no_cache
from .database import get_db
from .delivery_models import ClientReview, ReviewEntry
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import Store, aware, missing, parse_time
from .models import Brand, Campaign, Client, Deliverable, User
from .period_report import ZONE
from .revision_rounds import REQUESTS
from .security import current_user, require_tenant
from .staff_directory import STAFF, WORKERS, staff

router = APIRouter(prefix="/api/tenants/{tenant_id}", tags=["My work"])
LOG = logging.getLogger("amc.errors")
SALES, SOON, LISTED = "sales_recipient", timedelta(hours=48), 50
APPROVALS = ("plan", "spend_lock", "action", "optimization", "document")


@contextmanager
def _aside(db):
    """A read that leaves nothing behind: its failure does not end the request, and the locks its checks took are given back."""
    point = db.begin_nested()
    try:
        yield
    finally:
        point.rollback()


def _row(kind, why, source, campaign=None, deadline=None, **fields):
    return {"kind": kind, "why": why, "campaign": campaign and campaign.name, "deadline": deadline, **fields, "source": source}


def _place(campaign, screen="campaigns", **more):
    return {"screen": screen, "brand": campaign.brand_id, "campaign": campaign.id, **more}


def _handovers(desk):
    """Lines that name me and that I did not accept, of the two weeks the screen of handovers opens. Work named again in a newer week is taken
    there, and older work is on the list of this week again once its day has passed, where an approver names somebody for it."""
    if not desk.worker:
        return []
    campaign_id = Record.result["campaign_id"].as_string()
    mine = desk.db.scalars(select(campaign_id).distinct().where(
        Record.tenant_id == desk.tenant, Record.operation == weekly_handover.HAND, cast(Record.result, Text).contains(desk.me)))
    found = []
    for campaign in (desk.campaigns[ident] for ident in mine.all() if ident in desk.campaigns):
        for handover in weekly_handover.handovers(desk.store(campaign.client_id, campaign.brand_id), campaign.id):
            if handover["state"] != "current" or not weekly_handover.open_week(handover["week"], desk.now):
                continue
            lines = [line for line in handover["lines"] if line["receiver_id"] == desk.me and not line["accepted_at"] and not line["moved_to"]]
            if lines:
                found.append(_row("handover", "receiver", _place(campaign, area="handover", week=handover["week"]), campaign, min(line["new_due"] for line in lines), id=handover["id"],
                                  week=handover["week"], packages=[line["package_id"] for line in lines]))
    return found


def _complaints(desk):
    """Complaints nobody accepted: the person named takes them; an approver names one when there is none, or none who still may work."""
    if not desk.worker:
        return []
    brands = desk.db.execute(select(Record.client_id, Record.brand_id, Brand.name).distinct().join(
        Brand, and_(Brand.tenant_id == Record.tenant_id, Brand.id == Record.brand_id)).where(
        Record.tenant_id == desk.tenant, Record.operation == community_desk.READ)).all()
    found = []
    for client_id, brand_id, brand in brands:
        _, comments, steps = community_desk._desk(desk.store(client_id, brand_id))
        waiting = Counter()
        for comment in comments.values():
            step, why = steps.get(comment["id"]), None
            if step and step["owner_id"] not in desk.workers:
                why = desk.approver and "owner_left"
            elif step:
                why = step["state"] == "named" and step["owner_id"] == desk.me and "named"
            elif comment["label"] == "complaint":
                why = desk.approver and "unowned"
            if why:
                waiting[comment["channel"], comment["page"], why] += 1
        # No screen of AMC takes a complaint yet, so the row has no link.
        found += [_row("complaint", why, None, brand=brand, channel=channel, page=page, count=count) for (channel, page, why), count in waiting.items()]
    return found


def _quotes(desk):
    """Requests assigned to me whose answer is due within SOON or overdue, as the sales desk of the campaign shows them to me now."""
    found = []
    for campaign in desk.campaigns.values():
        # The role is asked for every campaign, so without opening its store: the inbox opens it and checks the campaign and the role again.
        asked = SimpleNamespace(db=desk.db, actor=desk.me, postgres=desk.postgres,
                                scope=dict(tenant_id=desk.tenant, client_id=campaign.client_id, brand_id=campaign.brand_id))
        with _aside(desk.db):  # on PostgreSQL the check of a role holds the lock of the brand
            if not campaign_role_desk.has_campaign_role(asked, campaign.id, SALES):
                continue
            inbox = campaign_role_desk.inbox(desk.tenant, campaign.id, SALES, desk.user, desk.db)
        found += [_row("quote", "assignee", _place(campaign), campaign, entry["response_due_at"], id=entry["rfq_id"])
                  for entry in inbox["coordination"]["entries"] if entry["next_step"] == "respond"
                  and entry["response_due_at"] and parse_time(entry["response_due_at"]) - desk.now <= SOON]
    return found


def _approvals(desk):
    """What the owner's screen says I may decide, without my own proposals."""
    if not desk.approver:
        return []
    found, authors = [], {}
    for ident, rows in owner_overview.journals(desk.db, desk.tenant, desk.campaigns).items():
        campaign = desk.campaigns[ident]
        authors |= {row.result["id"]: row.actor for row in rows if row.operation == "campaign_plan"}
        plans, plan, state = owner_overview._state(rows, desk.now)
        for item in owner_overview._decisions(campaign, plans, plan, state, desk.me):
            due = state["actions"][item["id"]]["due_at"] if item["kind"] == "action" else None
            found.append((item, campaign, due))
    found += [(item, desk.campaigns[item["source"]["campaign"]], None)
              for item in owner_overview._waiting_records(desk.db, desk.user, desk.tenant, desk.campaigns)]
    return [_row(item["kind"], "approver", item["source"], campaign, due, id=item["id"], subject=item["subject"]) for item, campaign, due in found
            if item["kind"] in APPROVALS and item["yours"] and not (item["kind"] == "plan" and authors[item["id"]] == desk.me)]


def _returned(desk):
    """Documents whose last shared version the customer sent back and nobody changed since. Without an author who still may work, an approver."""
    if not desk.worker:
        return []
    d, r, e = Deliverable, ClientReview, ReviewEntry
    newest = select(r.deliverable_id, func.max(r.version).label("version")).where(r.tenant_id == desk.tenant).group_by(r.deliverable_id).subquery()
    author = func.coalesce(d.last_editor_id, d.created_by)
    rows = desk.db.execute(
        select(d.id, d.title, d.campaign_id, author.label("author")).join(newest, newest.c.deliverable_id == d.id)
        .join(r, and_(r.tenant_id == d.tenant_id, r.deliverable_id == d.id, r.version == newest.c.version))
        .join(e, and_(e.tenant_id == r.tenant_id, e.review_id == r.id, e.kind.in_(REQUESTS)))
        .where(d.tenant_id == desk.tenant, d.status == "shared", d.title == r.title, d.content["client_preview"].as_string() == r.preview)
        .order_by(d.id)).all()
    return [_row("returned", "last_editor" if row.author == desk.me else "editor_left", _place(desk.campaigns[row.campaign_id], screen="deliverables"),
                 desk.campaigns[row.campaign_id], id=row.id, subject=row.title)
            for row in rows if row.author == desk.me or desk.approver and row.author not in desk.workers]


def _posts(desk):
    """Approved posts whose hour has come and that no link confirms (D5): the person in charge, or an approver where nobody is who may work."""
    if not desk.worker:
        return []
    brands = desk.db.execute(select(Record.client_id, Record.brand_id, Brand.name).distinct().join(
        Brand, and_(Brand.tenant_id == Record.tenant_id, Brand.id == Record.brand_id)).where(
        Record.tenant_id == desk.tenant, Record.operation.in_(post_board.OPS), Record.result["state"].as_string() == "scheduled")).all()
    found = []
    for client_id, brand_id, brand in brands:
        for card in manual_post.waiting(desk.store(client_id, brand_id), desk.now):
            person = card["person_id"]
            why = "poster" if person == desk.me else desk.approver and person not in desk.workers and ("poster_left" if person else "no_poster")
            if why:
                found.append(_row("post", why, {"screen": "campaigns", "brand": brand_id, "area": "post", "card": card["card_id"]}, brand=brand,
                                  deadline=manual_post.due_at(card).isoformat(), id=card["card_id"], subject=card["title"], publish_at=card["publish_at"]))
    return found


def _meetings(desk):
    """Open tasks of a meeting whose person in charge I am (C9)."""
    if not desk.worker:
        return []
    brands = desk.db.execute(select(Record.client_id, Record.brand_id, Brand.name).distinct().join(
        Brand, and_(Brand.tenant_id == Record.tenant_id, Brand.id == Record.brand_id)).where(
        Record.tenant_id == desk.tenant, Record.operation == meeting_tasks.TASK)).all()
    return [_row("meeting", "meeting", {"screen": "campaigns", "brand": brand_id, "area": "meeting"}, deadline=task["due"], brand=brand, id=task["task_id"], subject=task["title"])
            for client_id, brand_id, brand in brands for task in meeting_tasks.tasks(desk.store(client_id, brand_id)).values()
            if task["state"] == "open" and task["person_id"] == desk.me]


SOURCES = {"meeting": _meetings, "handover": _handovers, "complaint": _complaints, "approval": _approvals, "returned": _returned, "quote": _quotes, "post": _posts}


def _moment(deadline):
    """A deadline that is a day ends with that day in Viet Nam."""
    return datetime.combine(datetime.fromisoformat(deadline), time.max, ZONE) if len(deadline) == 10 else aware(parse_time(deadline))


@router.get("/my-work", dependencies=[Depends(no_cache)])
def my_work(tenant_id: str, user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)]):
    role = require_tenant(db, user, tenant_id).role
    if role not in STAFF:
        missing()
    known = (select(Campaign.id, Campaign.name, Campaign.brand_id, Brand.client_id).join(Brand, Brand.id == Campaign.brand_id)
             .join(Client, Client.id == Brand.client_id).where(Campaign.tenant_id == tenant_id, Brand.tenant_id == tenant_id, Client.tenant_id == tenant_id))
    desk = SimpleNamespace(
        db=db, user=user, me=user.id, tenant=tenant_id, postgres=db.get_bind().dialect.name == "postgresql", now=aware(clock(db)),
        approver=role in ("admin", "owner"), worker=role in WORKERS,
        workers={row["id"] for row in staff(db, tenant_id) if row["role"] in WORKERS},
        campaigns={row.id: row for row in db.execute(known.order_by(Campaign.name, Campaign.id))},
        store=cache(lambda client_id, brand_id: Store(db, user, tenant_id, client_id, brand_id, write=False)))
    items, unread = [], []
    for name, read in SOURCES.items():
        try:
            with _aside(db):
                items += read(desk)
        except Exception as failure:  # the other sources still answer, and the answer names this one
            LOG.error("my_work_source_unread source=%s\n%s", name, redaction.trace(failure))
            unread.append(name)
    for item in items:
        item["overdue"] = bool(item["deadline"]) and _moment(item["deadline"]) < desk.now
    items.sort(key=lambda row: (not row["deadline"], _moment(row["deadline"]) if row["deadline"] else desk.now, row["kind"], row["campaign"] or ""))
    return {"as_of": desk.now.isoformat(), "count": len(items), "items": items[:LISTED], "unread": unread}
