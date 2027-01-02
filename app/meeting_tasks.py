"""Work that comes out of a meeting (C9): somebody pastes the notes, looks at each sentence that reads like work, and takes them one by one.

The notes are read and forgotten. What stays is a digest of them and, for a task somebody accepted, its own sentence; a sentence nobody
took is never written down. To accept one, the notes are sent again, so the quote is proven to stand in them word for word. There is no
way to accept more than one at a time.

A task about a post becomes a card of the post board (C1), which then says who, when and how far; every other task lives here."""
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import Field, model_validator
from sqlalchemy.orm import Session

from . import input_rules, meeting_reading, post_board
from .business_knowledge import reader, writer
from .database import get_db
from .knowledge_contracts import Input, Key, Ref
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import aware, canonical, conflict, digest, missing, stamp
from .models import new_id
from .period_report import ZONE
from .security import current_user
from .staff_directory import WORKERS, can_take_work, staff

router = APIRouter(prefix="/api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/meeting-tasks", tags=["Meeting tasks"])
TASK, STEP = OPS = ("meeting_task", "meeting_task_step")
Text = Annotated[str, Field(min_length=10, max_length=20000, pattern=r"^[^\x00-\x08\x0b\x0c\x0e-\x1f\x7f]*$")]
Reason = Literal["question", "undecided", "negated", "condition", "suggestion", "done", "later"]


class Notes(Input):
    text: Text
    meeting_day: input_rules.Day


class Task(Input):
    key: Key
    title: post_board.Line
    person_id: Ref | None = None
    due: input_rules.Day | None = None
    unanswered: Annotated[list[Literal["person", "due"]], Field(max_length=2)] = []  # said to be open, so nothing is forgotten in silence


class Acceptance(Task, Notes):
    quote: Annotated[str, Field(min_length=1, max_length=meeting_reading.LONGEST)]
    despite: Reason | None = None
    into: Literal["list", "post"] = "list"
    channel: post_board.Channel | None = None

    @model_validator(mode="after")
    def one_place(self):
        if (self.into == "post") != (self.channel is not None):
            raise ValueError("A post has a channel, and nothing else has one")
        return self


class Edit(Task):
    expected_revision: post_board.Revision


class Step(Input):
    key: Key
    expected_revision: post_board.Revision
    to: Literal["open", "done", "dropped"]


def _today(s):
    return aware(s.now()).astimezone(ZONE).date()


def tasks(s, task_id=None):
    """The tasks of the brand by id, or only one of them, as they stand now. The card of a post says its own name, person, day and state."""
    query, found = s.query(Record).where(Record.operation.in_(OPS)), {}
    if task_id:
        query = query.where(Record.result["task_id"].as_string() == task_id)
    for row in sorted((r.result for r in s.db.scalars(query)), key=lambda r: r["revision"]):
        found[row["task_id"]] = {**found.get(row["task_id"], {"card_state": None}), **row}
    if any(task["card_id"] for task in found.values()):
        cards = post_board.cards(s)
        for task in found.values():
            if card := cards.get(task["card_id"]):
                task |= {name: card[name] for name in ("title", "person_id", "due")} | {"card_state": card["state"]}
                task["state"] = {"idea": "open", "writing": "open", "dropped": "dropped"}.get(card["state"], "done")
    return found


def _workers(s):
    return [row for row in staff(s.db, s.scope["tenant_id"]) if row["role"] in WORKERS]


def _read(s, body):
    """(reading of the notes, the colleagues it was read with). Long notes take a while, so this never runs while the brand is locked."""
    if s.role not in WORKERS:
        missing()
    if body.meeting_day > _today(s):
        conflict("The day of the meeting lies ahead")
    people = _workers(s)
    return meeting_reading.read(body.text, body.meeting_day, people), people


def _known(s, body, page):
    """Writes on each proposal the task it already became, and returns the digest of the notes.

    A sentence may be cut in other pieces than last time, because a colleague came, left or changed a name. So a task also covers the
    sentence it is a piece of, and the pieces of the sentence it was."""
    same, notes = meeting_reading.same, digest(meeting_reading.same(body.text))
    every = list(tasks(s).values())
    known = {same(task["quote"]): task["task_id"] for task in every if task["notes_digest"] == notes or task["meeting_day"] == page["meeting_day"]}
    exact = {same(item["quote"]) for item in page["items"]}
    loose = {same(task["quote"]) for task in every if task["notes_digest"] == notes} - exact  # other notes may say more
    for item in page["items"]:
        quote, sentence = same(item["quote"]), item.pop("sentence")
        item["task_id"] = known.get(quote)
        if item["task_id"] or not loose:
            continue
        around = f" {same(sentence)} "
        item["task_id"] = next((known[old] for old in loose if f" {old} " in around and (f" {old} " in f" {quote} " or f" {quote} " in f" {old} ")
                                and meeting_reading.part_of(sentence, old)), None)
    return notes


def _settled(s, body, meeting_day):
    """What a person decided: who and when, or that it is still open."""
    open_points = [name for name, value in (("person", body.person_id), ("due", body.due)) if value is None]
    if sorted(body.unanswered) != sorted(open_points):
        conflict("Say that the person or the day is still open")
    if body.due and body.due.isoformat() < meeting_day:
        conflict("The day lies before the meeting")
    if body.person_id and not can_take_work(s.db, s.scope["tenant_id"], body.person_id):
        missing()
    return {"title": body.title, "person_id": body.person_id, "due": body.due.isoformat() if body.due else None}


@router.post("/readings")
def read_notes(body: Notes, s=Depends(reader)):
    """For staff who may accept work. POST keeps the notes out of addresses and access logs; nothing is written."""
    page, _ = _read(s, body)
    _known(s, body, page)
    return page


@router.get("")
def listed(s=Depends(reader)):
    return {"today": _today(s).isoformat(), "tasks": list(tasks(s).values())}


@router.post("", status_code=201)
def accept(tenant_id: str, client_id: str, brand_id: str, body: Acceptance, user=Depends(current_user), db: Session = Depends(get_db)):
    page, people = _read(reader(tenant_id, client_id, brand_id, user, db), body)
    s = writer(tenant_id, client_id, brand_id, user, db)  # from here on nobody else writes to the brand

    def make(at):
        if _workers(s) != people:
            conflict("The notes do not hold this sentence; read them again")
        notes = _known(s, body, page)
        item = next((item for item in page["items"] if item["quote"] == body.quote), None)
        if not item:
            conflict("The notes do not hold this sentence; read them again")
        if item["task_id"]:
            conflict("This sentence is already a task")
        if item["reason"] != body.despite:
            conflict("This sentence is no task by itself")
        settled, task_id, card = _settled(s, body, page["meeting_day"]), new_id(), None
        if body.into == "post":
            wanted = post_board.NewCard(key=body.key, channel=body.channel, **settled)
            card = post_board.new_card(s, wanted, at)
            s.insert(Record, "internal", key="meeting-task:" + task_id, operation=post_board.CARD, actor=s.actor, request_digest=digest(canonical(card)),
                     result=card, snapshot_id=None, effective_at=at, queued_at=None)
        return {"task_id": task_id, "revision": 1, "state": "open", "quote": item["quote"], "despite": body.despite, "notes_digest": notes,
                "meeting_day": page["meeting_day"], **settled, "card_id": card and card["card_id"], "accepted_by": s.actor, "by": s.actor, "at": stamp(at)}, "internal", None
    return s.command(TASK, body, make)


def _current(s, task_id, body):
    task = tasks(s, task_id).get(task_id) or missing()
    if task["card_id"]:
        conflict("This task is a card of the post board")
    if task["revision"] != body.expected_revision:
        conflict("The task changed since you read it")
    return task


@router.post("/{task_id}")
def edit(task_id: str, body: Edit, s=Depends(writer)):
    def make(at):
        task = _current(s, task_id, body)
        if task["state"] != "open":
            conflict("The task is closed")
        if body.person_id != task["person_id"] and not (s.approver or task["person_id"] in (None, s.actor)):
            conflict("Only the person in charge or an administrator hands the task over")
        return {"task_id": task_id, "revision": task["revision"] + 1, **_settled(s, body, task["meeting_day"]), "by": s.actor, "at": stamp(at)}, "internal", None
    return s.command(STEP, body, make, target=task_id)


@router.post("/{task_id}/steps")
def move(task_id: str, body: Step, s=Depends(writer)):
    """Done, dropped or open again: said by the person in charge or an administrator. The one who accepted it may drop it, and whoever
    dropped it may take that back."""
    def make(at):
        task = _current(s, task_id, body)
        if task["state"] == body.to:
            conflict("The task is already there")
        if not (s.approver or s.actor == task["person_id"] or body.to == "dropped" and s.actor == task["accepted_by"]
                or task["state"] == "dropped" and body.to == "open" and s.actor == task["by"]):
            conflict("Only the person in charge or an administrator closes a task")
        return {"task_id": task_id, "revision": task["revision"] + 1, "state": body.to, "by": s.actor, "at": stamp(at)}, "internal", None
    return s.command(STEP, body, make, target=task_id)
