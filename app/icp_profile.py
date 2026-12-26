"""Ideal customer profile (WF-03 to WF-04, MKT-02): what the approved observations say about the buyers of one product.

A part of the profile holds one explanation, or several that contradict each other under the open question that would tell them apart. Every
explanation cites observations of market_observations.py, so excerpt, date and source stay pinned. A revision counts once a second person
approved exactly that digest. The rest is derived on read: when a source falls, the whole part that rests on it is withheld from the strategy
until an approver drops the explanation or keeps it as an assumption. That decision covers the loss that was seen, not a later one.
Rows live in the knowledge journal, open to all staff of the brand: a restricted source stays out."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import Field, StrictInt, model_validator
from sqlalchemy import select

from .business_knowledge import reader, writer
from .input_rules import INTEGER
from .knowledge_authority import invalid, scoped_references
from .knowledge_contracts import Input, Key, Name, Note, Ref, Subject
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_models import KnowledgeEvent, KnowledgeLink, KnowledgeRevision
from .knowledge_store import aware, canonical, conflict, digest, missing, parse_time, stamp
from .knowledge_watch import current as decided_revisions
from .market_observations import OBSERVATION, cited_rows, observed, pinned_source, support
from .models import new_id

router = APIRouter(prefix="/api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/icp", tags=["Ideal customer profile"])
PROFILE, APPROVAL, DECISION = "icp_profile", "icp_approval", "icp_decision"
PRODUCTS, SOURCES, OBSERVATIONS = 100, 50, 100  # each answer says «more» when it leaves something out
Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
Index = Annotated[StrictInt, Field(ge=0, le=11)]


class Explanation(Input):
    statement: Note
    observations: Annotated[list[Ref], Field(min_length=1, max_length=8)]


class Part(Input):
    aspect: Literal["who", "situation", "need", "barrier", "alternative", "channel"]
    explanations: Annotated[list[Explanation], Field(min_length=1, max_length=4)]
    open_question: Note | None = None

    @model_validator(mode="after")
    def told_apart(self):
        if len(self.explanations) > 1 and not self.open_question:
            raise ValueError("Contradicting explanations need the open question that would tell them apart")
        if len({one.statement for one in self.explanations}) != len(self.explanations):
            raise ValueError("State each explanation once")
        if any(len(set(one.observations)) != len(one.observations) for one in self.explanations):
            raise ValueError("Cite an observation once for each explanation")
        return self


class ProfileIn(Input):
    key: Key
    product: Ref
    product_digest: Digest
    expected_revision: Annotated[StrictInt, Field(ge=0, lt=INTEGER)]
    name: Name
    parts: Annotated[list[Part], Field(min_length=1, max_length=12)]
    change_note: Note | None = None


class ApprovalIn(Input):
    key: Key
    expected_digest: Digest


class DecisionIn(Input):
    key: Key
    expected_digest: Digest
    part: Index
    explanation: Index
    basis: Digest
    choice: Literal["drop", "assumption"]
    reason: Note


def _rows(store, operation, field, value):
    return store.db.scalars(store.query(Record).filter_by(operation=operation).where(Record.result[field].as_string() == value)).all()


def _chain(store, subject):
    """All revisions of the profile of one product, oldest first, and the approval of each one that has it."""
    rows = sorted(_rows(store, PROFILE, "product_subject", subject), key=lambda row: row.result["revision"])
    return rows, {row.result["profile_id"]: row for row in _rows(store, APPROVAL, "product_subject", subject)}


def _find(store, profile_id):
    """The profile row with its chain, its approvals and the revision in use."""
    row = next(iter(_rows(store, PROFILE, "id", profile_id)), None) or missing()
    rows, approvals = _chain(store, row.result["product_subject"])
    return row, rows, approvals, next((r for r in reversed(rows) if r.result["id"] in approvals), None)


def _subject_of(store, source, locator):
    """The product an entry of a source speaks about. Its later revisions keep the subject."""
    entry = next(e for e in source.data["entries"] if e["locator"] == locator)
    return store.get(KnowledgeRevision, entry["assertion"]["placement"]["product"]).subject


def aged(store, row, at, sources):
    """An observation with the days since it was made (None when nobody knows) and, apart from that, since its document was filed."""
    item = observed(store, row, at, sources)
    item["age_days"] = (at - parse_time(item["observed_at"])).days if item["observed_at"] else None
    item["source"]["filed_days"] = (at - parse_time(item["source"]["recorded_at"])).days
    return item


def view(store, row, approval, at):
    """One revision as it stands now. `use` says how an explanation may serve a strategy; None waits for a decision."""
    data, sources = row.result, {}
    cited = cited_rows(store, {key for part in data["parts"] for one in part["explanations"] for key in one["observations"]})
    shown = {key: aged(store, found, at, sources) for key, found in cited.items()}
    taken = {}
    for found in _rows(store, DECISION, "profile_id", data["id"]):
        taken.setdefault((found.result["part"], found.result["explanation"]), []).append(found)
    parts = []
    for p, part in enumerate(data["parts"]):
        lines = []
        for n, one in enumerate(part["explanations"]):
            items = [shown[key] for key in one["observations"]]
            state, reasons = support(items)
            lost = [reason for reason in reasons if reason["issue"].startswith("source_")]
            basis = digest(canonical(lost)) if lost else None
            made = next((d for d in taken.get((p, n), ()) if d.result["choice"] == "drop" or d.result["basis"] == basis), None)
            use = made.result["choice"].replace("drop", "dropped") if made else None if lost else "evidence"
            lines.append({"statement": one["statement"], "state": state, "reasons": reasons, "observations": items, "basis": basis, "use": use,
                          "awaiting_decision": use is None and approval is not None,
                          "decision": made and {"choice": made.result["choice"], "reason": made.result["reason"], "by": made.actor,
                                                "at": stamp(made.effective_at)}})
        parts.append({"aspect": part["aspect"], "open_question": part["open_question"], "contested": len(lines) > 1,
                      "withheld": any(line["use"] is None for line in lines), "explanations": lines})
    product = store.get(KnowledgeRevision, data["product"])
    return {**{key: data[key] for key in ("id", "revision", "digest", "name", "change_note", "closed_questions")},
            "state": "approved" if approval else "draft", "author": row.actor, "own": row.actor == store.actor, "recorded_at": stamp(row.effective_at),
            "approved": approval and {"by": approval.actor, "at": stamp(approval.effective_at)}, "parts": parts,
            "product": {"id": product.id, "digest": product.digest, "name": product.data["name"], "state": store.summary(product, at)["state"]}}


def strategy_basis(store, profile_id, expected_digest):
    """What a strategy may rest on, for WF-04. `basis_digest` changes when a source falls or a decision is taken: pin it and compare it later."""
    row, _, approvals, in_use = _find(store, profile_id)
    if row.result["digest"] != expected_digest:
        conflict("The profile differs from the one you read; reload it")
    if profile_id not in approvals:
        conflict("The profile is not approved yet")
    if in_use is None or in_use.id != row.id:
        conflict("A newer revision of the profile is approved; read that one")
    at = store.now()
    seen = view(store, row, approvals[profile_id], at)
    if seen["product"]["state"] != "approved":
        conflict("The product changed or lost its approval; write a new revision of the profile")
    parts, withheld = [], []
    for number, part in enumerate(seen["parts"]):
        kept = [line for line in part["explanations"] if line["use"] in ("evidence", "assumption")]
        if part["withheld"] or not kept:
            withheld.append({"part": number, "aspect": part["aspect"], "issue": "awaiting_decision" if part["withheld"] else "dropped"})
            continue
        parts.append({"part": number, "aspect": part["aspect"], "contested": part["contested"], "open_question": part["open_question"],
                      "dropped": [line["statement"] for line in part["explanations"] if line["use"] == "dropped"],
                      "explanations": [{key: line[key] for key in ("statement", "use", "state", "decision")} | {
                          "observations": [o for o in line["observations"] if o["source"]["state"] == "approved"]} for line in kept]})
    if not parts:
        conflict("Every part waits for a decision about a source that fell" if any(w["issue"] == "awaiting_decision" for w in withheld)
                 else "Nothing is left of this profile; write a new revision")
    pins = [[p["part"], [[line["statement"], line["use"], [o["id"] for o in line["observations"]]] for line in p["explanations"]]] for p in parts]
    return {"profile": {key: seen[key] for key in ("id", "revision", "digest", "name", "approved")}, "product": seen["product"], "parts": parts,
            "withheld": withheld, "basis_digest": digest(canonical([seen["digest"], pins, withheld])), "as_of": stamp(at)}


def _everyone_reads(store, source):
    """Whether all staff may read the source and everything it names. A reader without the right cannot even resolve a name."""
    try:
        return all(row.visibility != "restricted" for row in (source, *scoped_references(store, source.data).values()))
    except HTTPException:
        return False


def _material(store, subject, at):
    """What can be cited about a product: the entries of approved sources, and the observations made from its sources."""
    revisions = store.query(KnowledgeRevision).filter_by(subject=subject).with_only_columns(KnowledgeRevision.id)
    naming = store.query(KnowledgeLink).filter_by(relation="product").where(KnowledgeLink.target_id.in_(revisions)).with_only_columns(KnowledgeLink.revision_id)
    approved = decided_revisions(store).where(KnowledgeEvent.state == "approved", KnowledgeRevision.kind == "source",
                                                KnowledgeRevision.visibility != "restricted", KnowledgeRevision.id.in_(naming))
    found = store.db.scalars(select(KnowledgeRevision).where(KnowledgeRevision.id.in_(approved.with_only_columns(KnowledgeRevision.id)))
                             .order_by(KnowledgeRevision.created_at.desc(), KnowledgeRevision.id).limit(SOURCES + 1)).all()
    evidence = [{"source_revision": source.id, "source_digest": source.digest, "publisher": source.data["publisher"], "document": source.data["document"],
                 "locator": entry["locator"], "excerpt": entry["excerpt"], "recorded_at": stamp(source.created_at), "filed_days": (at - aware(source.created_at)).days}
                for source in found[:SOURCES] if store.summary(source, at)["state"] == "approved" and _everyone_reads(store, source)
                for entry in source.data["entries"] if _subject_of(store, source, entry["locator"]) == subject]
    rows = store.db.scalars(store.query(Record).filter_by(operation=OBSERVATION).where(
        Record.visibility != "restricted", Record.result["source_revision"].as_string().in_(naming))
        .order_by(Record.effective_at.desc(), Record.id).limit(OBSERVATIONS + 1)).all()
    sources = {}
    mine = [row for row in rows[:OBSERVATIONS]
            if _subject_of(store, pinned_source(store, row.result["source_revision"], at, sources)[0], row.result["locator"]) == subject]
    return {"evidence": evidence, "observations": [aged(store, row, at, sources) for row in mine],
            "more": len(found) > SOURCES or len(rows) > OBSERVATIONS}


def _products(store):
    """The newest usable revision of each product and service that all staff may read, or its last one when none is approved."""
    chosen = {}
    rows = store.db.execute(decided_revisions(store).where(KnowledgeRevision.kind.in_(("product", "service")), KnowledgeRevision.visibility != "restricted")
                            .add_columns(KnowledgeRevision.digest, KnowledgeRevision.data["name"].as_string().label("name"))
                            .order_by(KnowledgeRevision.subject, KnowledgeRevision.revision)).all()
    for row in rows:
        if row.state == "approved" or getattr(chosen.get(row.subject), "state", None) != "approved":
            chosen[row.subject] = row
    return chosen


@router.get("")
def products(store=Depends(reader)):
    """The products of the brand with the state of their profile: none, draft or approved, and the id and digest of the approved revision."""
    columns = [Record.result[key].as_string().label(key) for key in ("id", "product_subject", "digest")]
    heads = store.db.execute(store.query(Record).filter_by(operation=PROFILE).with_only_columns(*columns, Record.result["revision"].as_integer().label("revision"))).all()
    approved = set(store.db.scalars(store.query(Record).filter_by(operation=APPROVAL).with_only_columns(Record.result["profile_id"].as_string())))
    in_use, known = {}, {row.product_subject for row in heads}
    for row in sorted(heads, key=lambda row: row.revision):
        if row.id in approved:
            in_use[row.product_subject] = {"id": row.id, "revision": row.revision, "digest": row.digest}
    items = [{"subject": subject, "id": row.id, "digest": row.digest, "name": row.name, "product_state": row.state, "profile": in_use.get(subject),
              "state": "approved" if subject in in_use else "draft" if subject in known else "none"}
             for subject, row in _products(store).items() if row.state == "approved" or subject in known]
    return {"products": items[:PRODUCTS], "more": len(items) > PRODUCTS}


@router.get("/products/{subject}")
def product_desk(subject: Subject, store=Depends(reader)):
    product, at = _products(store).get(subject) or missing(), store.now()
    rows, approvals = _chain(store, subject)
    in_use = next((row for row in reversed(rows) if row.result["id"] in approvals), None)
    draft = rows[-1] if rows and rows[-1] is not in_use else None
    return {"as_of": stamp(at), "may_write": store.role != "viewer", "may_decide": store.approver,
            "product": {"subject": subject, "id": product.id, "digest": product.digest, "name": product.name, "state": product.state},
            "current": in_use and view(store, in_use, approvals[in_use.result["id"]], at), "draft": draft and view(store, draft, None, at),
            "history": [{**{key: row.result[key] for key in ("id", "revision", "name", "change_note", "closed_questions")},
                         "recorded_at": stamp(row.effective_at), "approved": row.result["id"] in approvals} for row in reversed(rows)],
            **_material(store, subject, at)}


@router.post("", status_code=201)
def write(body: ProfileIn, store=Depends(writer)):
    def make(at):
        product = store.get(KnowledgeRevision, body.product)
        if product.kind not in ("product", "service") or product.visibility == "restricted":
            invalid("Choose a product or a service that all staff may read")
        if product.digest != body.product_digest or store.summary(product, at)["state"] != "approved":
            conflict("The product changed or lost its approval; reload it")
        rows, _ = _chain(store, product.subject)
        if body.expected_revision != len(rows):
            conflict("Somebody saved a newer revision of this profile; reload it")
        if rows and not body.change_note:
            invalid("Say what changed since the last revision")
        parts = body.model_dump(mode="json")["parts"]
        ids = {key for part in parts for one in part["explanations"] for key in one["observations"]}
        cited, sources = cited_rows(store, ids), {}
        if len(cited) != len(ids):
            missing()
        for row in cited.values():
            source, state = pinned_source(store, row.result["source_revision"], at, sources)
            if row.visibility == "restricted":
                invalid("All staff read a profile; leave out the observation of a restricted source")
            if state != "approved":
                conflict("A cited source is no longer approved")
            if _subject_of(store, source, row.result["locator"]) != product.subject:
                invalid("An observation speaks about another product")
        asked = {part["open_question"] for part in parts}
        content = {"product_subject": product.subject, "product": product.id, "product_digest": product.digest, "revision": len(rows) + 1,
                   "name": body.name, "parts": parts, "change_note": body.change_note,
                   "closed_questions": [q for part in (rows[-1].result["parts"] if rows else ()) if (q := part["open_question"]) and q not in asked]}
        return {"id": new_id(), "digest": digest(canonical(content)), **content}, "internal", None

    return store.command(PROFILE, body, make)


def _expected(store, profile_id, body):
    """The revision an approver decides on: exactly the one that was read, and never one's own."""
    row, rows, approvals, in_use = _find(store, profile_id)
    if row.result["digest"] != body.expected_digest:
        conflict("The profile differs from the one you read; reload it")
    if row.actor == store.actor:
        conflict("A second person decides on a profile you wrote")
    return row, rows, approvals, in_use


@router.post("/{profile_id}/approval", status_code=201)
def approve(profile_id: str, body: ApprovalIn, store=Depends(writer)):
    if not store.approver:
        missing()

    def make(at):
        row, rows, approvals, _ = _expected(store, profile_id, body)
        if profile_id in approvals:
            conflict("This revision is already approved")
        if row.id != rows[-1].id:
            conflict("There is a newer revision of the profile; approve that one")
        seen = view(store, row, None, at)
        if seen["product"]["state"] != "approved" or any(part["withheld"] for part in seen["parts"]):
            conflict("The product or a cited source is no longer approved; write a new revision")
        return {"id": new_id(), "profile_id": profile_id, "product_subject": row.result["product_subject"], "revision": row.result["revision"],
                "digest": row.result["digest"]}, "internal", None

    return store.command(APPROVAL, body, make, target=profile_id)


@router.post("/{profile_id}/decisions", status_code=201)
def decide(profile_id: str, body: DecisionIn, store=Depends(writer)):
    """What happens to an explanation whose source fell. Each decision names the loss (`basis`) it was taken on."""
    if not store.approver:
        missing()

    def make(at):
        row, _, approvals, in_use = _expected(store, profile_id, body)
        if in_use is None or in_use.id != row.id:
            conflict("Decide on the approved newest revision of the profile")
        parts = view(store, row, approvals[profile_id], at)["parts"]
        if body.part >= len(parts) or body.explanation >= len(parts[body.part]["explanations"]):
            invalid("No such explanation in this profile")
        line = parts[body.part]["explanations"][body.explanation]
        if not line["awaiting_decision"]:
            conflict("Nothing to decide here: no source fell, or somebody has decided")
        if line["basis"] != body.basis:
            conflict("Another source fell since you read this. Reload it")
        return {"id": new_id(), "profile_id": profile_id, "digest": row.result["digest"], "part": body.part, "explanation": body.explanation,
                "basis": body.basis, "choice": body.choice, "reason": body.reason}, "internal", None

    return store.command(DECISION, body, make, target=profile_id)


@router.get("/{profile_id}/strategy-basis")
def read_strategy_basis(profile_id: str, digest: Annotated[str, Query(pattern=r"^[0-9a-f]{64}$")], store=Depends(reader)):
    return strategy_basis(store, profile_id, digest)
