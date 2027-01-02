"""A request in cases or pieces becomes a quantity per SKU (MKT-15). The only source is the approved composition of the case, a field
of its C1 product revision; pieces that fill no whole case stay a remainder. A figure the composition does not state is a question for
Catalog: it is kept with the request, and it is open for as long as the approved revision of the case still lacks the figure."""
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field, StrictInt

from .business_knowledge import reader, writer
from .knowledge_authority import eligible, invalid
from .knowledge_contracts import Command, Input, Ref
from .knowledge_models import KnowledgeCommand, KnowledgeEvent, KnowledgeRevision as Revision
from .knowledge_store import conflict, in_window, restrictive, stamp
from .models import new_id

router = APIRouter(prefix="/api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/case-splits", tags=["Case splits"])
OP = "case_split"


class CaseLine(Input):
    case: Ref
    unit: Literal["box", "piece"]
    quantity: Annotated[StrictInt, Field(ge=1, le=1_000_000)]


class SplitIn(Command):
    lines: Annotated[list[CaseLine], Field(min_length=1, max_length=24)]


def approved(store, row, at):
    """The revision of this subject that is approved now, or None."""
    rows = store.db.scalars(store.query(Revision).filter_by(subject=row.subject).order_by(Revision.revision.desc()))
    return next((r for r in rows if store.summary(r, at)["state"] == "approved"), None)


def split(composition, unit, quantity):
    """Integers only. The remainder is a number of pieces; which SKUs they are is not known."""
    total = composition["total_units"]
    cases, remainder = (quantity, 0) if unit == "box" else divmod(quantity, total)
    counts = [None if part["units"] is None else cases * part["units"] for part in composition["lines"]]
    return {"cases": cases, "pieces": cases * total + remainder, "remainder_pieces": remainder,
            "unassigned_pieces": cases * total - sum(n for n in counts if n is not None)}, counts


def contents(store, current, at):
    """The composition of the approved revision with its SKU revisions, and what Catalog still has to state (reason, SKUs)."""
    if current is None:
        return None, [], ("case_not_approved", [])
    composition = current.data.get("composition")
    if not composition:
        return None, [], ("composition_missing", [])
    try:
        eligible(store, current, at, {})
    except HTTPException as exc:
        if exc.status_code != 409:
            raise
        return None, [], ("component_not_current", [])
    parts = [store.get(Revision, part["product"] or part["variant"]) for part in composition["lines"]]
    if any(part.data.get("composition") for part in parts):
        return None, [], ("nested_case", [])
    unstated = [part.data.get("sku") or part.data["name"] for part, line in zip(parts, composition["lines"], strict=True) if line["units"] is None]
    return composition, parts, ("sku_quantity_missing", unstated) if unstated or not parts else None


def label(row):
    return {"revision": row.id, "digest": row.digest, "subject": row.subject, "name": row.data["name"], "sku": row.data.get("sku")}


def split_line(store, line, at):
    row = store.get(Revision, line.case)
    if row.kind not in ("product", "variant"):
        invalid("Name the product or variant revision of a case")
    current = approved(store, row, at)
    if current is not None and current.id != row.id:
        conflict("Another revision of this case is approved; reload it")
    composition, parts, gap = contents(store, current, at)
    if composition:
        figures, counts = split(composition, line.unit, line.quantity)
    else:
        boxes = line.unit == "box"
        figures, counts = {"cases": line.quantity if boxes else None, "pieces": None if boxes else line.quantity,
                           "remainder_pieces": None, "unassigned_pieces": None}, []
    skus = [{"revision": part.id, "sku": part.data.get("sku"), "name": part.data["name"], "units_per_case": stated["units"], "quantity": count}
            for part, stated, count in zip(parts, composition["lines"] if composition else [], counts, strict=True)]
    return {"case": label(row), "unit": line.unit, "quantity": line.quantity, **figures, "skus": skus,
            "question": {"role": "catalog", "reason": gap[0], "skus": gap[1]} if gap else None}, row.visibility


@router.post("", status_code=201)
def split_request(body: SplitIn, s=Depends(writer)):
    def record(at):
        lines, classes = zip(*(split_line(s, line, at) for line in body.lines), strict=True)
        asked = sum(line["question"] is not None for line in lines)
        return {"id": new_id(), "at": stamp(at), "by": s.actor, "lines": list(lines), "questions": asked, "complete": not asked}, restrictive("internal", *classes), None

    return s.command(OP, body, record)


@router.get("")
def catalog_questions(s=Depends(reader)):
    """The queue of Catalog: one entry per case, with the requests that wait for it, the oldest first."""
    at, found = s.now(), {}
    rows = s.db.scalars(s.query(KnowledgeCommand).filter_by(operation=OP).order_by(KnowledgeCommand.effective_at, KnowledgeCommand.id))
    for request in (row.result for row in rows):
        for line in request["lines"]:
            if line["question"]:
                entry = found.setdefault(line["case"]["subject"], {"asked_at": request["at"], "waiting": []})
                entry["case"] = line["case"]
                entry["waiting"].append({"split": request["id"], "unit": line["unit"], "quantity": line["quantity"]})
    questions = []
    for entry in found.values():
        current = approved(s, s.get(Revision, entry["case"]["revision"]), at)
        try:
            gap = contents(s, current, at)[2]
        except HTTPException:  # a SKU this reader may not see: the question stays open for them, the rest of the queue is served
            gap = "component_not_current", []
        if gap:
            questions.append({**entry, "case": label(current) if current else entry["case"], "role": "catalog", "reason": gap[0], "skus": gap[1]})
    return {"questions": questions}


@router.get("/options")
def case_options(s=Depends(reader)):
    """The currently approved revision can sit behind a newer draft. A later approval without a composition removes the case."""
    latest = (s.query(KnowledgeEvent).with_only_columns(KnowledgeEvent.state)
              .where(KnowledgeEvent.revision_id == Revision.id).order_by(KnowledgeEvent.sequence.desc())
              .limit(1).correlate(Revision).scalar_subquery())
    rows = s.query(Revision).where(Revision.kind.in_(("product", "variant")), latest == "approved")
    seen, items, at = set(), [], s.now()
    for row in s.db.scalars(rows.order_by(Revision.subject, Revision.revision.desc())):
        if row.subject in seen or not in_window(row.data, at):
            continue
        seen.add(row.subject)
        if composition := row.data.get("composition"):
            items.append({**label(row), "kind": row.kind, "total_units": composition["total_units"]})
    return {"items": items}
