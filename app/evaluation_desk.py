"""Evaluation of the texts of one campaign (AIO-09): rubric, pass mark and cases are locked before the first grade, a case has one return,
and every text of the campaign stays in the denominator. Known-bad (red) cases are mixed with the texts: each criterion has at least one,
one grader who is not told which they are grades everything, and an evaluation in which one of them was not graded red is invalid and
supports no decision."""
from typing import Annotated, Literal
from unicodedata import normalize

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field, StrictBool, StrictInt
from sqlalchemy import select

from .business_knowledge import reader, writer
from .campaign_operations_contracts import Id, Note
from .knowledge_authority import invalid
from .knowledge_contracts import Command, Input
from .knowledge_models import KnowledgeCommand
from .knowledge_store import canonical, conflict, digest, missing, stamp
from .models import Campaign, Deliverable, new_id
from .product_guide_studio import subject_runs
from .revision_qa import content_digest

router = APIRouter(prefix="/api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/evaluations", tags=["Evaluations"])
LOCK, RETURN, DECISION = "evaluation_lock", "evaluation_return", "evaluation_decision"
MAX_TEXTS = 40
Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class Criterion(Input):
    id: Id
    requirement: Note


class RedCase(Input):
    title: Annotated[str, Field(min_length=2, max_length=160)]
    text: Annotated[str, Field(min_length=1, max_length=30000)]
    breaks: Id


class LockIn(Command):
    campaign_id: Id
    rubric: Annotated[list[Criterion], Field(min_length=1, max_length=6)]
    min_pass_percent: Annotated[StrictInt, Field(ge=1, le=100)]
    red_cases: Annotated[list[RedCase], Field(max_length=12)]


class Mark(Input):
    criterion: Id
    met: StrictBool
    evidence: Note


class ReturnIn(Command):
    evaluation_digest: Digest
    case: Id
    case_digest: Digest
    marks: Annotated[list[Mark], Field(max_length=6)] | None = None
    unscored_reason: Note | None = None


class DecisionIn(Command):
    result_digest: Digest
    decision: Literal["accept", "reject"]
    note: Note


def preview(row):
    value = row.content.get("client_preview")
    return value if isinstance(value, str) and value.strip() else None


def plain(text):
    return " ".join(normalize("NFC", text).split()).casefold()


def case(title, text, breaks, deliverable=None):
    return {"digest": content_digest(title, text or ""), "title": title, "text": text, "red": breaks, "deliverable": deliverable}


def campaign_cases(store, campaign_id):
    """Every deliverable of the campaign, also the failed ones: the author of an evaluation cannot leave one out."""
    tenant = store.scope["tenant_id"]
    if not store.db.scalar(select(Campaign.id).filter_by(tenant_id=tenant, brand_id=store.scope["brand_id"], id=campaign_id)):
        missing()
    rows = store.db.scalars(select(Deliverable).filter_by(tenant_id=tenant, campaign_id=campaign_id).order_by(Deliverable.id)).all()
    if not rows or len(rows) > MAX_TEXTS:
        conflict(f"An evaluation needs a campaign with 1 to {MAX_TEXTS} deliverables")
    if subject_runs(store.db, tenant, [row.id for row in rows]):
        conflict("This campaign holds a guide with its own readers; its text is reviewed in Marketing Studio only")
    return [case(row.title, preview(row), None, {"id": row.id, "revision": row.qa_revision, "writers": sorted({row.created_by, row.last_editor_id} - {None})})
            for row in rows]


def outcome(lock, returns):
    """None while a return is missing. `red.escaped` lists the known-bad cases that were not graded red on the criterion they break."""
    counts, escaped = {"cases": 0, "passed": 0, "failed": 0, "unscored": 0, "no_text": 0}, []
    for item in lock["cases"]:
        given = returns.get(item["id"])
        if item["text"] is not None and given is None:
            return None
        unmet = None if given is None or given["marks"] is None else {m["criterion"] for m in given["marks"] if not m["met"]}
        if item["red"] is None:
            counts["cases"] += 1
            counts["no_text" if given is None else "unscored" if unmet is None else "failed" if unmet else "passed"] += 1
        elif unmet is None or item["red"] not in unmet:
            reason = "unscored" if unmet is None else "failed_for_another_reason" if unmet else "passed"
            escaped.append({"case": item["id"], "breaks": item["red"], "reason": reason})
    reds = sum(item["red"] is not None for item in lock["cases"])
    result = {**counts, "pass_percent": counts["passed"] * 100 // counts["cases"], "min_pass_percent": lock["min_pass_percent"],
              "reached": counts["passed"] * 100 >= lock["min_pass_percent"] * counts["cases"],
              "red": {"cases": reds, "graded_red": reds - len(escaped), "escaped": escaped}}
    return {**result, "result_digest": digest(canonical([lock["digest"], result, [returns[key] for key in sorted(returns)]]))}


def load(store, evaluation_id=None):
    """The evaluations of this brand as (lock, returns by case, decision), the oldest first."""
    rows = store.db.scalars(store.query(KnowledgeCommand).where(KnowledgeCommand.operation.in_((LOCK, RETURN, DECISION)))
                            .order_by(KnowledgeCommand.effective_at, KnowledgeCommand.id)).all()
    found = {row.result["id"]: [row.result, {}, None] for row in rows if row.operation == LOCK and evaluation_id in (None, row.result["id"])}
    for row in rows:
        if row.operation == LOCK or row.result["evaluation"] not in found:
            continue
        if row.operation == RETURN:
            found[row.result["evaluation"]][1][row.result["case"]] = row.result
        else:
            found[row.result["evaluation"]][2] = row.result
    if evaluation_id is not None and not found:
        missing()
    return list(found.values())


def head(lock, returns, decision):
    result = outcome(lock, returns)
    state = "open" if result is None else "invalid" if result["red"]["escaped"] else "decided" if decision else "ready"
    return {**{name: lock[name] for name in ("id", "digest", "campaign_id", "author", "at", "rubric", "min_pass_percent")},
            "state": state, "outcome": result, "decision": decision}


def entry(store, at, lock, **fields):
    return {"id": new_id(), "at": stamp(at), "by": store.actor, "evaluation": lock["id"], **fields}, "internal", None


def separate(store, lock, *graders):
    """Who wrote one of the texts also knows that the others are the known-bad cases, so a writer has no part in the whole evaluation."""
    writers = {name for item in lock["cases"] if item["deliverable"] for name in item["deliverable"]["writers"]}
    if store.actor in {lock["author"], *writers, *graders}:
        raise HTTPException(403, "Who locked the evaluation or wrote one of its texts neither grades nor decides, and the grader does not decide")


@router.post("", status_code=201)
def lock_evaluation(body: LockIn, s=Depends(writer)):
    def record(at):
        criteria = [c.id for c in body.rubric]
        if len(set(criteria)) != len(criteria):
            invalid("A criterion is named twice")
        if {red.breaks for red in body.red_cases} != set(criteria):
            invalid("Every criterion needs a known-bad case that breaks it, and a known-bad case breaks a criterion of this rubric")
        texts, reds = campaign_cases(s, body.campaign_id), [case(red.title, red.text, red.breaks) for red in body.red_cases]
        words = [plain(item["text"]) for item in (*reds, *texts) if item["text"]]
        if any(words.count(text) > 1 for text in words[:len(reds)]):
            invalid("A known-bad case repeats another case")
        used = {plain(item["text"]) for old, _, _ in load(s) for item in old["cases"] if item["red"]}
        if used.intersection(words[:len(reds)]):
            invalid("A known-bad case of an earlier evaluation is no longer a secret; write a new one")
        # The order of the digests says nothing about which cases are red.
        cases = [{"id": f"c{n}", **item} for n, item in enumerate(sorted((*texts, *reds), key=lambda item: item["digest"]), 1)]
        lock = {"id": new_id(), "at": stamp(at), "author": s.actor, "campaign_id": body.campaign_id, "min_pass_percent": body.min_pass_percent,
                "rubric": [c.model_dump() for c in body.rubric], "cases": cases}
        return {**lock, "digest": digest(canonical(lock))}, "internal", None

    lock = s.command(LOCK, body, record)
    return {"id": lock["id"], "digest": lock["digest"], "at": lock["at"], "cases": len(lock["cases"])}


@router.get("")
def evaluations(s=Depends(reader)):
    """Every evaluation of the brand stays listed, the invalid ones included."""
    return {"evaluations": [head(*found) for found in load(s)]}


@router.get("/{evaluation_id}")
def evaluation(evaluation_id: str, s=Depends(reader)):
    (lock, returns, decision), = load(s, evaluation_id)
    view = head(lock, returns, decision)
    cases = [{**{name: item[name] for name in ("id", "digest", "title", "text")}, "returned": item["id"] in returns} for item in lock["cases"]]
    if view["outcome"] or s.actor == lock["author"]:
        for shown, item in zip(cases, lock["cases"], strict=True):
            shown.update(red=item["red"], deliverable=item["deliverable"])
    if view["outcome"]:
        ids = [item["deliverable"]["id"] for item in lock["cases"] if item["deliverable"]]
        now = {row.id: (row.qa_revision, content_digest(row.title, preview(row) or ""))
               for row in s.db.scalars(select(Deliverable).where(Deliverable.tenant_id == s.scope["tenant_id"], Deliverable.id.in_(ids)))}
        for shown, item in zip(cases, lock["cases"], strict=True):
            given, source = returns.get(item["id"]), item["deliverable"]
            shown.update({"return": given, "passed": bool(given and given["marks"] and all(m["met"] for m in given["marks"])),
                          "changed_since": bool(source) and now.get(source["id"]) != (source["revision"], item["digest"])})
    return {**view, "cases": cases}


@router.post("/{evaluation_id}/returns", status_code=201)
def return_case(evaluation_id: str, body: ReturnIn, s=Depends(writer)):
    def record(at):
        (lock, returns, _), = load(s, evaluation_id)
        item = next((c for c in lock["cases"] if c["id"] == body.case), None) or missing()
        separate(s, lock)
        if (body.evaluation_digest, body.case_digest) != (lock["digest"], item["digest"]):
            conflict("This is not the locked rubric and text; reload the evaluation")
        if item["text"] is None:
            conflict("This case has no text to grade; it stays in the denominator as not passed")
        if item["id"] in returns:
            conflict("This case has its return; the first one counts")
        if any(given["by"] != s.actor for given in returns.values()):
            conflict("An evaluation has one grader: the known-bad cases prove only the person who graded them")
        if (body.marks is None) == (body.unscored_reason is None):
            invalid("Give the marks, or the reason why the case cannot be scored")
        if body.marks is not None and sorted(m.criterion for m in body.marks) != sorted(c["id"] for c in lock["rubric"]):
            invalid("Mark every criterion of the locked rubric once")
        return entry(s, at, lock, case=item["id"], case_digest=item["digest"], unscored_reason=body.unscored_reason,
                     marks=None if body.marks is None else [m.model_dump() for m in body.marks])

    return s.command(RETURN, body, record, target=evaluation_id)


@router.post("/{evaluation_id}/decision", status_code=201)
def decide(evaluation_id: str, body: DecisionIn, s=Depends(writer)):
    if not s.approver:
        missing()

    def record(at):
        (lock, returns, decision), = load(s, evaluation_id)
        result = outcome(lock, returns)
        if result is None:
            conflict("Cases without a return are left; nothing can be decided yet")
        if result["red"]["escaped"]:
            conflict("A known-bad case was not graded red: this evaluation is invalid and supports no decision")
        separate(s, lock, *(given["by"] for given in returns.values()))
        if decision:
            conflict("This evaluation has its decision")
        if body.result_digest != result["result_digest"]:
            conflict("The result differs from the one you read; reload the evaluation")
        if body.decision == "accept" and not result["reached"]:
            conflict("The result is below the locked pass mark; it can only be rejected")
        return entry(s, at, lock, decision=body.decision, note=body.note, result_digest=body.result_digest)

    return s.command(DECISION, body, record, target=evaluation_id)
