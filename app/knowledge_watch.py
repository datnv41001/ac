"""Which approved source ends soon, which one lost its validity under open work, and the work that rests on it. Derived on read: a person decides
what to do. Work counts only where a dependency was recorded (snapshot, brief, run, plan); text written without a source link is not found."""
from datetime import timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import and_, func, or_, select

from . import knowledge_models as m
from .business_knowledge import reader
from .claim_desk import no_cache
from .delivery import status
from .delivery_models import ClientReview, ReviewEntry
from .knowledge_store import aware, ended, in_window, parse_time, stamp
from .models import Campaign, Deliverable
from .workforce_models import WorkforceBrief, WorkforceRun

router = APIRouter(prefix="/api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/knowledge-watch", tags=["business knowledge"],
                   dependencies=[Depends(no_cache)])
PAGE = 100
LOST = ("withdrawn", "disputed", "superseded")
AFTER_SHARE = {"pending": "with_customer", "expired": "customer_deadline_passed", "approved": "customer_approved", "changes_requested": "returned_by_customer",
               "rejected": "returned_by_customer", "cancelled": "share_cancelled", "superseded": "share_cancelled"}
BEFORE_SHARE = {"draft": "editing", "rejected": "returned_by_qa", "approved": "qa_approved"}
R, E = m.KnowledgeRevision, m.KnowledgeEvent
UNTIL = R.data["valid_until"].as_string()


def current(s):
    """Each revision this reader may see with its newest event. A revision without an event is a draft and is left out."""
    newest = s.query(E).with_only_columns(E.revision_id, func.max(E.sequence).label("sequence")).group_by(E.revision_id).subquery()
    return (s.query(R).join(newest, newest.c.revision_id == R.id).join(E, and_(E.revision_id == R.id, E.sequence == newest.c.sequence))
            .with_only_columns(R.id, R.subject, R.kind, R.revision, UNTIL.label("until"), E.state, E.effective_at))


def plans(s):
    """The snapshots named by the approved plan of each campaign. Plans are restricted rows of the journal: only an approver gets any."""
    c = m.KnowledgeCommand
    rows = s.db.execute(s.query(c).where(c.operation.in_(("campaign_plan", "campaign_plan_approve"))).with_only_columns(
        c.operation, c.result["id"].as_string().label("id"), c.result["campaign_id"].as_string().label("campaign"),
        c.result["revision"].as_integer().label("revision"), c.result["manifests"].label("manifests"))).all()
    approved = {row.id for row in rows if row.operation == "campaign_plan_approve"}
    active = {}
    for row in rows:
        if row.operation == "campaign_plan" and row.id in approved and row.revision > getattr(active.get(row.campaign), "revision", 0):
            active[row.campaign] = row
    return {ref["id"]: {"id": row.id, "revision": row.revision} for row in active.values() for ref in row.manifests.values()}


def works(s, revisions):
    """{revision id: [one line for each brief]}, the versions a customer received first. `revisions` holds ids or selects them."""
    d, snap, b, run, doc = m.KnowledgeDependency, m.KnowledgeSnapshot, WorkforceBrief, WorkforceRun, Deliverable
    resting = s.query(d).join(snap, snap.id == d.snapshot_id).where(d.revision_id.in_(revisions), snap.brief_id.is_not(None))
    briefs = s.db.execute(
        select(b.id, b.title, b.campaign_id, Campaign.name, Campaign.status.label("campaign_status"), run.id.label("run_id"), run.state,
               run.knowledge["c3_manifest", "id"].as_string().label("pinned"), doc.id.label("doc_id"), doc.title.label("doc_title"), doc.status)
        .join(Campaign, and_(Campaign.id == b.campaign_id, Campaign.tenant_id == b.tenant_id))
        .outerjoin(run, and_(run.brief_id == b.id, run.tenant_id == b.tenant_id))
        .outerjoin(doc, and_(doc.id == run.deliverable_id, doc.tenant_id == run.tenant_id))
        .where(b.id.in_(resting.with_only_columns(snap.brief_id)), *(getattr(b, key) == value for key, value in s.scope.items()))).all()
    r, e = ClientReview, ReviewEntry
    newest = select(r.deliverable_id, func.max(r.version).label("version")).filter_by(**s.scope).group_by(r.deliverable_id).subquery()
    reviews = {row.deliverable_id: row for row in s.db.execute(
        select(r.id, r.deliverable_id, r.version, r.created_at, r.expires_at, e.kind)
        .join(newest, and_(newest.c.deliverable_id == r.deliverable_id, newest.c.version == r.version))
        .outerjoin(e, and_(e.review_id == r.id, e.kind != "comment")).where(r.tenant_id == s.scope["tenant_id"]))}
    snapshots = {}
    for revision, brief, snapshot in s.db.execute(resting.with_only_columns(d.revision_id, snap.brief_id, snap.id)):
        snapshots.setdefault((revision, brief), set()).add(snapshot)
    # Before a run starts, the last snapshot prepared for the brief is the one that work will use.
    latest = dict(s.db.execute(s.query(snap).where(snap.brief_id.in_(resting.with_only_columns(snap.brief_id))).with_only_columns(snap.brief_id, snap.id)
                               .order_by(snap.preview_created_at, snap.id)).all())
    planned, known, result = plans(s), {row.id: row for row in briefs}, {}
    for (revision, brief), found in snapshots.items():
        row = known.get(brief)
        if row is None:
            continue  # pinned while this answer was read, or a brief this reader may not open
        plan = next((planned[key] for key in found if key in planned), None)
        used = row.pinned or row.run_id is None and latest.get(brief)  # an older run names no snapshot: every one of its brief counts
        if used and used not in found and not plan:
            continue  # the work was made, or is prepared again, from another snapshot of this brief
        review = reviews.get(row.doc_id)
        sent = review and {"review_id": review.id, "version": review.version, "at": stamp(review.created_at),
                           "state": status(review, [review] if review.kind else [])}
        if row.doc_id is None:
            state = row.state or "not_started"
        elif row.status == "shared" and sent:
            state = AFTER_SHARE[sent["state"]]
        else:
            state = BEFORE_SHARE.get(row.status, "awaiting_qa")
        result.setdefault(revision, []).append({
            "brief_id": row.id, "title": row.title, "campaign": {"id": row.campaign_id, "name": row.name}, "run_id": row.run_id, "state": state,
            "document": row.doc_id and {"id": row.doc_id, "title": row.doc_title}, "shared": sent, "plan": plan, "open": row.campaign_status != "completed",
            "target": {"screen": "reviews" if row.doc_id else "workforce", "brand": s.scope["brand_id"], "campaign": row.campaign_id}})
    for lines in result.values():
        lines.sort(key=lambda line: (line["shared"] is None, line["campaign"]["name"], line["title"], line["brief_id"]))
    return result


def described(s, ids, at):
    """{id: name, price and state in time} of revisions. As on the claim desk, only an approver reads the wording of a claim."""
    rows = s.db.scalars(s.query(R).where(R.id.in_(ids))).all()
    items = {id_ for row in rows if (place := row.data.get("placement")) for id_ in (place["product"], place["variant"]) if id_}
    names = dict(s.db.execute(s.query(R).where(R.id.in_(items)).with_only_columns(R.id, R.data["name"].as_string())).all())
    result = {}
    for row in rows:
        data, place, name = row.data, row.data.get("placement"), row.data.get("name")
        if place:
            name = " · ".join(filter(None, (names.get(place["variant"] or place["product"]), data.get("payment"), data.get("warranty"), data.get("shipping"))))
        elif row.kind in ("claim", "binding"):
            name = data["assertion"]["wording"] if s.approver else None
        elif row.kind in ("source", "qualification"):
            name = data["document" if row.kind == "source" else "category"]
        price = data.get("price") and {key: data["price"][key] for key in ("amount_minor", "currency", "unit", "basis_quantity")}
        result[row.id] = {"name": name or None, "price": price, "in_force": in_window(data, at)}
    return result


def successors(s, rows, at):
    """The approved revision that stands in for each lost one: the one a person preferred, else the newest of the same subject."""
    ids = [row.id for row in rows]
    link = m.KnowledgeLink
    preferred = dict(s.db.execute(s.query(link).where(link.relation == "preferred_authority", link.revision_id.in_(ids))
                                  .with_only_columns(link.revision_id, link.target_id)).all())
    chosen = s.db.execute(current(s).where(E.state == "approved", or_(R.subject.in_({row.subject for row in rows}), R.id.in_(preferred.values())))
                          .order_by(R.revision)).all()
    valid = {row.id: row for row in chosen if not ended({"valid_until": row.until}, at)}
    newest = {row.subject: row for row in valid.values()}
    return {row.id: valid.get(preferred.get(row.id)) or newest.get(row.subject) for row in rows}


@router.get("")
def watch(days: int = Query(30, ge=1, le=90), s=Depends(reader)):
    at = aware(s.now())
    # Dates are compared by day in the database, where both engines read them alike, and to the instant below.
    near = and_(E.state == "approved", func.substr(UNTIL, 1, 10) <= (at + timedelta(days=days)).date().isoformat())
    chosen = current(s).where(or_(near, E.state.in_(LOST)))
    rows = s.db.execute(chosen).all()
    resting = works(s, chosen.with_only_columns(R.id))
    ending, lost = [], []
    for row in rows:
        until = parse_time(row.until) if row.until else None
        if row.state == "approved" and until > at:
            if until <= at + timedelta(days=days):
                ending.append((until, row, row.state))
        elif any(line["open"] for line in resting.get(row.id, ())):
            lost.append((until, row, "expired") if row.state == "approved" else (aware(row.effective_at), row, row.state))
    ending.sort(key=lambda item: (item[0], item[1].id))
    lost.sort(key=lambda item: (item[0], item[1].id), reverse=True)
    more = {"ending": len(ending) > PAGE, "lost": len(lost) > PAGE}
    ending, lost = ending[:PAGE], lost[:PAGE]
    after = successors(s, [row for _, row, _ in lost], at)
    texts = described(s, [row.id for _, row, _ in ending + lost] + [row.id for row in after.values() if row], at)

    def item(date, row, state):
        text = texts[row.id]
        return {"id": row.id, "kind": row.kind, "subject": row.subject, "revision": row.revision, "name": text["name"], "price": text["price"],
                "state": state if state != "approved" or text["in_force"] else "pending_effective", "date": stamp(date),
                "works": len(resting.get(row.id, ()))}

    return {
        "as_of": stamp(at), "days": days, "more": more, "restricted_may_exist": not s.approver,
        "ending": [item(*entry) | {"within_7_days": entry[0] <= at + timedelta(days=7)} for entry in ending],
        "lost": [item(*entry) | {"successor": (next_ := after[entry[1].id]) and {
            "id": next_.id, "revision": next_.revision, **texts[next_.id]}} for entry in lost]}


@router.get("/revisions/{revision_id}/work")
def work(revision_id: str, s=Depends(reader)):
    row, at = s.get(R, revision_id), s.now()
    summary, text = s.summary(row, at), described(s, [row.id], at)[row.id]
    lines = works(s, [row.id]).get(row.id, [])
    return {"revision": {key: summary[key] for key in ("id", "kind", "subject", "revision", "state")} | {"name": text["name"], "price": text["price"]},
            "work": lines[:PAGE], "total": len(lines), "more": len(lines) > PAGE, "restricted_may_exist": not s.approver}
