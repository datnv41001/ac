"""Discovery (AGY-02): plain questions about one campaign, answered by staff and confirmed by an approver of the tenant.

A sheet that lacks a priority-1 fact is returned with the facts by name and who must answer each. Every sheet and every decision is one
append-only record of the journal. The confirmation is bound to the revision and digest the approver read, and it says that the answers
are right about the business: it is no QA and no approval of a claim. A campaign that never opened its discovery keeps its old path."""
import unicodedata
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import Field, model_validator
from sqlalchemy.orm import Session

from .campaign_planner import campaign_store
from .campaign_schedule import approval_fits_time_of_use, plan_day
from .database import get_db
from .knowledge_contracts import Input, Key
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import canonical, conflict, digest, missing, stamp
from .models import User
from .security import current_user

router = APIRouter(prefix="/api/tenants/{tenant_id}/campaigns/{campaign_id}/discovery", tags=["Discovery"])
ANSWER, DECIDE = "discovery_answers", "discovery_decision"
Fact = Literal["problem", "user", "usage_date", "proof", "tried"]
Required = Literal["problem", "user", "usage_date", "proof"]
# fact: (priority, question, who can answer it), in Vietnamese and English
QUESTIONS = {
    "problem": (1, ("Khách của bạn đang gặp khó khăn gì mà bạn muốn giúp?", "What trouble do your customers have that you want to help with?"),
                ("Chủ doanh nghiệp", "The owner of the business")),
    "user": (1, ("Ai gặp khó khăn đó và sẽ dùng sản phẩm của bạn?", "Who has that trouble and will use your product?"),
             ("Người gặp khách hằng ngày", "The person who meets the customers every day")),
    "usage_date": (1, ("Bạn cần dùng kết quả vào ngày nào?", "On which day do you need to use the result?"),
                   ("Người sẽ dùng kết quả", "The person who will use the result")),
    "proof": (1, ("Giấy tờ nào cho thấy điều bạn nói về sản phẩm là đúng, ví dụ bảng giá hay nhãn hàng?",
                  "Which paper shows that what you say about the product is true, for example a price list or a label?"),
              ("Người giữ giấy tờ sản phẩm", "The person who keeps the product papers")),
    "tried": (2, ("Bạn đã thử cách nào rồi và kết quả ra sao?", "What have you tried already and how did it go?"),
              ("Chủ doanh nghiệp", "The owner of the business")),
}
# compared without accents, because many people type Vietnamese without them
NO_ANSWER = {"khong biet", "chua biet", "khong ro", "chua ro", "chua co", "khong co", "unknown", "not sure", "don't know", "i don't know", "none", "n/a", "tbd"}
NO_NUL = r"^[^\x00]*$"  # PostgreSQL cannot store it
CHANGED = "The discovery changed; reload the current answers"


def _is_answer(value):
    plain = "".join(c for c in unicodedata.normalize("NFD", value.casefold()) if not unicodedata.combining(c)).replace("’", "'")
    words = " ".join(plain.strip(" .!?…-").split()).removesuffix(" a")  # the polite «ạ»
    return words not in NO_ANSWER and any(c.isalnum() for c in value)


class Answers(Input):
    key: Key
    expected_revision: Annotated[int, Field(strict=True, ge=0)]
    # A fact that is not named keeps its answer; null takes it back.
    answers: Annotated[dict[Fact, Annotated[str, Field(max_length=600, pattern=NO_NUL)] | None], Field(min_length=1)]

    @model_validator(mode="after")
    def usable(self):
        for fact, value in self.answers.items():
            value = unicodedata.normalize("NFC", value or "")
            if not _is_answer(value):
                value = None
            elif fact == "usage_date":
                try:
                    value = date.fromisoformat(value).isoformat()
                except ValueError:
                    raise ValueError("Write a day of the calendar as YYYY-MM-DD, for example 2027-03-15") from None
            self.answers[fact] = value
        return self


class Decision(Input):
    key: Key
    expected_revision: Annotated[int, Field(strict=True, ge=1)]
    expected_digest: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    decision: Literal["confirm", "return"]
    facts: Annotated[list[Required], Field(max_length=4)] = Field(default_factory=list)
    note: Annotated[str, Field(min_length=1, max_length=480, pattern=NO_NUL)] | None = None

    @model_validator(mode="after")
    def complete(self):
        returned = self.decision == "return"
        if len(set(self.facts)) != len(self.facts) or bool(self.facts) != returned or bool(self.note) != returned:
            raise ValueError("Name each unclear fact once with a note to return the answers; a confirmation takes neither")
        return self


def _both(pair):
    return dict(zip(("vi", "en"), pair))


def _view(sheet, now):
    """One sheet with its state on this day. A confirmed sheet stays confirmed; the plan checks its own time of use."""
    answers, decision = sheet["answers"], sheet["decision"]
    lacking = {}
    if not (decision and decision["decision"] == "confirm"):
        lacking = {fact: "not_answered" for fact, (priority, *_) in QUESTIONS.items() if priority == 1 and not answers.get(fact)}
        if answers.get("usage_date") and date.fromisoformat(answers["usage_date"]) <= plan_day(now):
            lacking["usage_date"] = "date_passed"
        lacking |= {fact: "unclear" for fact in (decision or {}).get("facts", [])}
    state = "not_started" if not sheet["revision"] else "returned" if lacking else "confirmed" if decision else "ready"
    return {**sheet, "state": state, "returned_to": sheet["answered_by"] if state == "returned" else None,
            "missing": [{"fact": fact, "reason": lacking[fact], "question": _both(question), "who": _both(who)}
                        for fact, (_, question, who) in QUESTIONS.items() if fact in lacking]}


def current(store, campaign_id):
    """The newest sheet of a campaign with its decision, its state today and the priority-1 facts it lacks."""
    records = store.db.scalars(store.query(Record).where(Record.operation.in_((ANSWER, DECIDE)), Record.result["campaign_id"].as_string() == campaign_id))
    newest = max((r.result for r in records), key=lambda s: (s["revision"], s["decision"] is not None), default=None) or {
        "campaign_id": campaign_id, "revision": 0, "digest": None, "answers": {}, "answered_by": None, "answered_at": None, "decision": None}
    return _view(newest, store.now())


def check_plan(store, campaign_id, plan):
    """Called inside plan approval: an opened discovery must be confirmed, and the plan must end before its time of use."""
    sheet = current(store, campaign_id)
    if sheet["state"] == "not_started":
        return
    if sheet["state"] != "confirmed":
        conflict("The discovery of this campaign is not confirmed. " + _lacking(sheet))
    approval_fits_time_of_use({**plan, "usage_date": sheet["answers"]["usage_date"]}, store.now())


def _lacking(sheet):
    return "Still to answer: " + "; ".join(f"{m['fact']} ({m['question']['en']})" for m in sheet["missing"]) if sheet["missing"] else "An approver must confirm the answers"


@router.get("")
def read(tenant_id: str, campaign_id: str, user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)]):
    sheet = current(campaign_store(db, user, tenant_id, campaign_id, write=False), campaign_id)
    return {**sheet, "questions": [{"fact": fact, "priority": priority, "question": _both(question), "who": _both(who)}
                                   for fact, (priority, question, who) in QUESTIONS.items()]}


@router.post("", status_code=201)
def answer(tenant_id: str, campaign_id: str, body: Answers, user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)]):
    store = campaign_store(db, user, tenant_id, campaign_id, write=True)

    def save(at):
        before = current(store, campaign_id)
        if before["revision"] != body.expected_revision:
            conflict(CHANGED)
        # An answer a person called unclear is not carried: it has to be given again.
        unclear = (before["decision"] or {}).get("facts", [])
        merged = {fact: value for fact, value in before["answers"].items() if fact not in unclear} | body.answers
        sheet = {"campaign_id": campaign_id, "revision": before["revision"] + 1, "answers": {k: v for k, v in merged.items() if v}}
        sheet["digest"] = digest(canonical(sheet))
        return _view({**sheet, "answered_by": store.actor, "answered_at": stamp(at), "decision": None}, at), "internal", None

    return store.command(ANSWER, body, save, target=campaign_id)


@router.post("/decision", status_code=201)
def decide(tenant_id: str, campaign_id: str, body: Decision, user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)]):
    store = campaign_store(db, user, tenant_id, campaign_id, write=True)
    if not store.approver:
        missing()

    def save(at):
        sheet = current(store, campaign_id)
        if not sheet["revision"]:
            missing()
        if (sheet["revision"], sheet["digest"]) != (body.expected_revision, body.expected_digest):
            conflict(CHANGED)
        if sheet["state"] != "ready":
            conflict("These answers already have a decision" if sheet["decision"] else "The answers were returned. " + _lacking(sheet))
        decision = {"decision": body.decision, "facts": body.facts, "note": body.note, "by": store.actor, "at": stamp(at)}
        return _view({**sheet, "decision": decision}, at), "internal", None

    return store.command(DECIDE, body, save, target=campaign_id)
