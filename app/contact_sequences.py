"""Contact sequences with consent (WF-14): messages in steps for people who agreed to this purpose on this channel.

A contact is a synthetic code; no address is kept and nothing is sent. An approver other than the author approves the exact text. The
recipients of a step are worked out when the step runs, from the consents and opt-outs recorded until then, so a person who opts out
between two steps is left out of the next one, and stays out of that sequence even after a new consent."""
import re
from datetime import datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import AfterValidator, Field, model_validator

from .business_knowledge import reader, writer
from .knowledge_contracts import Input, Key
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import canonical, conflict, digest, missing, parse_time, stamp
from .models import new_id

router = APIRouter(prefix="/api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/contact-sequences", tags=["Contact sequences"])
CONSENT, LEAVE, WRITE, DECIDE, STEP = OPS = (
    "contact_consent", "contact_opt_out", "contact_sequence", "contact_decision", "contact_step")
LIMITS = ["Synthetic contacts; nothing is sent and no delivery is measured.",
          "An opt-out counts from the moment it is recorded; a consent counts again only when it was given after that."]


def _code(value):
    if re.search(r"\d{7}|(?:\d-?){10}", value):
        raise ValueError("Use a code of your own, not a telephone number")
    return value.upper()  # an opt-out typed in small letters is the same person


def _moment(value):
    if datetime.fromisoformat(value).utcoffset() is None:
        raise ValueError("A time needs its offset")
    return value


Contact = Annotated[str, Field(pattern=r"^[A-Za-z][A-Za-z0-9-]{2,39}$"), AfterValidator(_code)]
Moment = Annotated[str, Field(pattern=r"^20\d\d-\d\d-\d\dT[0-9:.]{5,15}(Z|[+-]\d\d:\d\d)$"), AfterValidator(_moment)]
Line = Annotated[str, Field(min_length=1, max_length=200, pattern=r"^[^\x00-\x1f\x7f]+$")]
Text = Annotated[str, Field(min_length=1, max_length=1000, pattern=r"^[^\x00-\x08\x0b-\x1f\x7f]+$")]
Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
Channel = Literal["email", "sms", "zalo"]
Purpose = Literal["newsletter", "offers", "service_follow_up"]


class Consent(Input):
    key: Key
    synthetic: Literal[True]
    contact: Contact
    channel: Channel
    purpose: Purpose
    given_at: Moment
    evidence: Line


class OptOut(Input):
    key: Key
    contact: Contact
    channel: Channel | None = None  # None: every channel
    note: Line


class Step(Input):
    after_days: Annotated[int, Field(strict=True, ge=0, le=365)]
    text: Text


class Sequence(Input):
    key: Key
    name: Line
    channel: Channel
    purpose: Purpose
    contacts: Annotated[list[Contact], Field(min_length=1, max_length=200)]
    steps: Annotated[list[Step], Field(min_length=1, max_length=10)]
    opt_out_line: Annotated[str, Field(min_length=5, max_length=200, pattern=r"^[^\x00-\x1f\x7f]+$")]

    @model_validator(mode="after")
    def ordered(self):
        days = [step.after_days for step in self.steps]
        if days != sorted(days) or len(set(self.contacts)) != len(self.contacts):
            raise ValueError("Steps follow their days and a contact is named once")
        return self


class Decision(Input):
    key: Key
    decision: Literal["approve", "stop"]
    digest: Digest


class Run(Input):
    key: Key
    digest: Digest
    step: Annotated[int, Field(strict=True, ge=1, le=10)]


def _rows(s):
    rows = {op: [] for op in OPS}
    for row in s.db.scalars(s.query(Record).where(Record.operation.in_(OPS)).order_by(Record.effective_at, Record.id)):
        rows[row.operation].append(row.result)
    return rows


def barred(rows, contacts, channel, purpose, since=None):
    """The contacts that may not be written to for this purpose on this channel now, each with the reason. In a sequence written
    at `since` an opt-out recorded after that holds to its end, whatever the person agreed to later."""
    given, left = {}, {}
    for row in rows[CONSENT]:
        if (row["channel"], row["purpose"]) == (channel, purpose):
            given[row["contact"]] = max(given.get(row["contact"], parse_time(row["given_at"])), parse_time(row["given_at"]))
    for row in rows[LEAVE]:
        if row["channel"] in (None, channel):
            left[row["contact"]] = max(left.get(row["contact"], parse_time(row["recorded_at"])), parse_time(row["recorded_at"]))
    found = []
    for contact in contacts:
        if contact in left and (contact not in given or given[contact] <= left[contact] or since and left[contact] >= parse_time(since)):
            found.append({"contact": contact, "reason": "opted_out"})
        elif contact not in given:
            found.append({"contact": contact, "reason": "no_consent"})
    return found


def _state(rows, sequence):
    """Where one sequence stands: its decisions, the steps that ran and the contacts still in it."""
    decisions = {d["decision"]: d for d in rows[DECIDE] if d["sequence_id"] == sequence["id"]}
    steps = sorted((r for r in rows[STEP] if r["sequence_id"] == sequence["id"]), key=lambda r: r["step"])
    state = ("stopped" if "stop" in decisions else "draft" if "approve" not in decisions
             else "finished" if len(steps) == len(sequence["steps"]) else "approved")
    return state, decisions.get("approve"), steps, steps[-1]["recipients"] if steps else sequence["contacts"]


def _find(rows, sequence_id, expected):
    sequence = next((q for q in rows[WRITE] if q["id"] == sequence_id), None)
    if not sequence:
        missing()
    if sequence["digest"] != expected:
        conflict("This is not the sequence you read; reload it")
    return sequence


@router.get("")
def sequences(s=Depends(reader)):
    rows, shown = _rows(s), []
    for sequence in rows[WRITE]:
        state, approval, steps, still = _state(rows, sequence)
        shown.append({**sequence, "state": state, "approval": approval, "runs": steps, "in_sequence": still,
                      "barred_now": barred(rows, still, sequence["channel"], sequence["purpose"], sequence["written_at"]), "sent": False,
                      "report": [{"step": r["step"], "recipients": len(r["recipients"]), "left_out": len(r["left_out"])} for r in steps]})
    return {"synthetic": True, "limits": LIMITS, "sequences": shown}


@router.post("/consents", status_code=201)
def consent(body: Consent, s=Depends(writer)):
    def make(at):
        if parse_time(body.given_at) > at:
            conflict("A consent cannot be given in the future")
        return {"id": new_id(), **body.model_dump(exclude={"key"}), "recorded_by": s.actor, "recorded_at": stamp(at)}, "internal", None
    return s.command(CONSENT, body, make)


@router.post("/opt-outs", status_code=201)
def opt_out(body: OptOut, s=Depends(writer)):
    # Never refused: a person who is not known yet stays out as well.
    return s.command(LEAVE, body, lambda at: ({"id": new_id(), **body.model_dump(exclude={"key"}), "recorded_by": s.actor, "recorded_at": stamp(at)}, "internal", None))


@router.post("", status_code=201)
def write(body: Sequence, s=Depends(writer)):
    def make(at):
        if out := barred(_rows(s), body.contacts, body.channel, body.purpose):
            conflict("Without a consent in force for this purpose and channel: " + ", ".join(b["contact"] for b in out[:10]))
        sequence = {"id": new_id(), **body.model_dump(exclude={"key"}), "author": s.actor, "written_at": stamp(at)}
        sequence["digest"] = digest(canonical(sequence))
        return sequence, "internal", None
    return s.command(WRITE, body, make)


@router.post("/{sequence_id}/decisions")
def decide(sequence_id: str, body: Decision, s=Depends(writer)):
    if not s.approver:
        missing()

    def make(at):
        rows = _rows(s)
        sequence = _find(rows, sequence_id, body.digest)
        state = _state(rows, sequence)[0]
        if state != "draft" and (body.decision == "approve" or state != "approved"):
            conflict("The sequence is already " + state)
        if body.decision == "approve" and sequence["author"] == s.actor:
            conflict("The approver is another person than the author")
        return {"sequence_id": sequence_id, "digest": body.digest, "decision": body.decision, "by": s.actor, "at": stamp(at)}, "internal", None
    return s.command(DECIDE, body, make, target=sequence_id)


@router.post("/{sequence_id}/steps", status_code=201)
def run(sequence_id: str, body: Run, s=Depends(writer)):
    def make(at):
        rows = _rows(s)
        sequence = _find(rows, sequence_id, body.digest)
        state, approval, steps, still = _state(rows, sequence)
        if state != "approved":
            conflict("Only an approved sequence runs; this one is " + state)
        if body.step != len(steps) + 1:
            conflict(f"The next step is {len(steps) + 1}")
        step = sequence["steps"][body.step - 1]
        if parse_time(approval["at"]) + timedelta(days=step["after_days"]) > at:
            conflict(f"Step {body.step} is due {step['after_days']} days after the approval")
        out = barred(rows, still, sequence["channel"], sequence["purpose"], sequence["written_at"])
        names = {b["contact"] for b in out}
        return {"sequence_id": sequence_id, "digest": body.digest, "step": body.step, "text": step["text"] + "\n" + sequence["opt_out_line"],
                "recipients": [c for c in still if c not in names], "left_out": out, "run_by": s.actor, "run_at": stamp(at), "sent": False}, "internal", None
    return s.command(STEP, body, make, target=sequence_id)
