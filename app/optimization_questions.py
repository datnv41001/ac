"""Recommendations that resist noise (WF-19): keep, change, stop or test, or HOLD with what is missing.

A question compares two sandbox actions of the approved plan. It is registered before its data exists: the server shows the visitors and
days it needs, sets the window itself (from tomorrow, whole weeks) and reads it only on the planned days, each reading with a corrected
share of the 5% error (Bonferroni), whatever the number of looks. There is no route that changes a question: other terms are another
question with its own future window, shown as not comparable. People who did not get their group by chance never lead to a change."""
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import Field
from sqlalchemy.orm import Session

from . import campaign_operations as operations
from .campaign_planner import active_plan, campaign_store, history
from .database import get_db
from .knowledge_contracts import Input, Key, Name
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import aware, canonical, conflict, digest, missing, stamp
from .models import User, new_id
from .optimization_rules import MAX_WEEKS, METRICS, ZONE, Definition, count, judge, midnight, planned
from .security import current_user

router = APIRouter(prefix="/api/tenants/{tenant_id}/campaigns/{campaign_id}/optimization-questions", tags=["Optimization questions"])
OPS = QUESTION, LOOK, WITHDRAW = "opt_question", "opt_look", "opt_withdraw"
HOLD = {"verdict": "hold", "missing": [{"code": "registered_question"}]}  # what is said without a question asked beforehand
COMPARED = ("metric", "follow_up_days", "baseline_bp", "lift_bp", "looks", "assignment", "action_a", "action_b")
Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class Registration(Definition):
    key: Key
    expected_digest: Digest  # of the estimate that was read


class Reading(Input):
    key: Key
    expected_digest: Digest  # of the question


class Withdrawal(Reading):
    reason: Name


def questions_of(s, campaign_id):
    """Every question of the campaign, the newest first; the state follows from its looks."""
    found = {op: [] for op in OPS}
    for row in s.db.scalars(s.query(Record).where(Record.operation.in_(OPS), Record.result["campaign_id"].as_string() == campaign_id)):
        found[row.operation].append(row.result)
    gone = {row["question_id"]: row for row in found[WITHDRAW]}
    listed = []
    for asked in sorted(found[QUESTION], key=lambda q: -q["number"]):
        looks = sorted((row for row in found[LOOK] if row["question_id"] == asked["id"]), key=lambda row: row["number"])
        ended = looks and (looks[-1]["verdict"] != "hold" or looks[-1]["number"] == asked["looks"])
        ahead = [] if ended or asked["id"] in gone else asked["schedule"][looks[-1]["number"] if looks else 0:]
        listed.append({**asked, "looks_taken": looks, "next_look": ahead[0] if ahead else None, "withdrawn": gone.get(asked["id"]),
                       "state": "withdrawn" if asked["id"] in gone else "concluded" if ended else "open"})
    return listed


def standing(listed, plan):
    """What may be said now about the plan in force: the answer of its newest question, or HOLD."""
    asked = next((q for q in listed if plan and q["plan_id"] == plan["id"] and q["state"] != "withdrawn"), None)
    if not asked:
        return {**HOLD, "question_id": None}
    last = asked["looks_taken"][-1] if asked["looks_taken"] else {"verdict": "hold", "missing": []}
    wait = [{"code": "look_day", "opens_on": asked["next_look"]["opens_on"]}] if asked["next_look"] else []
    return {"verdict": last["verdict"], "question_id": asked["id"], "missing": last["missing"] + wait}


def approved_recommendations(s, campaign_id):
    """For the next step: what a second approver accepted, with the question it answers."""
    return [{k: p[k] for k in ("id", "plan_id", "verdict", "recommendation", "question", "author", "approved_by")}
            for p in operations.state_of(operations.entries(s, campaign_id))["proposals"].values() if p.get("question") and p["status"] == "approved"]


def command(cmd, state, plan, store):
    """propose_optimization / approve_optimization for the answer of a look; None for a proposal that does not come from one."""
    old = state["proposals"].get(cmd.proposal_id)
    if cmd.kind == "approve_optimization":
        if not old or not old.get("question"):
            return None
        if old["plan_id"] != plan["id"] or old["status"] != "proposed" or old["author"] == store.actor:
            conflict("A different approver must review the proposed optimization package")
        return "proposals", cmd.proposal_id, {**old, "status": "approved", "approved_by": store.actor, "work_package": {
            "id": cmd.proposal_id, "role": "marketing_analyst", "outcome": old["recommendation"], "criteria": "Áp dụng xong thì đo lại bằng một câu hỏi mới.", "budget_vnd": 0}}
    asked, look = next(((q, k) for q in questions_of(store, plan["campaign_id"]) for k in q["looks_taken"] if k["id"] == cmd.proposal_id), (None, None))
    if not look:
        return None
    if old or asked["plan_id"] != plan["id"]:
        conflict("This answer was already proposed, or belongs to an earlier plan")
    if look["verdict"] == "hold":
        conflict("The question is on HOLD: there is no recommendation to propose")
    b, day = look["counts"]["b"], asked["schedule"][look["number"] - 1]
    again = f". Có {asked['earlier']['count']} câu hỏi trước về các việc này, không so được với câu hỏi này" if asked["earlier"] else ""
    return "proposals", cmd.proposal_id, {
        "id": cmd.proposal_id, "plan_id": plan["id"], "status": "proposed", "author": store.actor, "basis": "registered_question",
        "verdict": look["verdict"], "recommendation": look["recommendation"], "missing": [],
        "question": {"id": asked["id"], "digest": asked["digest"], "look_id": look["id"], "look_digest": look["digest"], "earlier": asked["earlier"]},
        "evidence": {"version": "plan-optimization/2", "campaign_id": plan["campaign_id"], "plan_id": plan["id"], "plan_digest": plan["digest"],
                     "buyer_action": plan["buyer_action"], "kpi": plan["measurement_plan"]["kpi"], "period": "registered_window", "as_of_inclusive": look["closed_at"],
                     "source": f"sandbox_{METRICS[asked['metric']]}_receipts", "primary_measurement": {
                         "window_start_exclusive": stamp(midnight(asked["starts_on"])), "numerator": b["reached"], "denominator": b["visitors"],
                         "definition": f"Nhóm xem phương án mới «{asked['action_b']}», khách vào lần đầu từ {asked['starts_on']} đến {day['ends_on']}{again}"}}}


def _store(write):
    def store(tenant_id: str, campaign_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
        s = campaign_store(db, user, tenant_id, campaign_id, write=write)
        if not s.approver:  # the receipts are restricted to the approvers of the tenant
            missing()
        return s
    return store


def prepare(s, campaign_id, body):
    plan, listed = active_plan(s, campaign_id, revalidate=False), questions_of(s, campaign_id)
    if plan["id"] != body.plan_id:
        conflict("Campaign revision is no longer active")
    if METRICS[body.metric] not in (plan["buyer_action"], *plan.get("secondary_conversions", [])):
        conflict("This plan records no receipts for that measure")
    actions = operations.state_of(operations.entries(s, campaign_id))["actions"]
    if any(name not in actions or actions[name]["plan_id"] != plan["id"] or actions[name]["state"] == "cancelled" for name in (body.action_a, body.action_b)):
        conflict("Compare two actions of the approved plan that were not cancelled")
    pair, documents = {body.action_a, body.action_b}, {actions[name]["deliverable_id"] for name in (body.action_a, body.action_b)}
    if any(q["state"] == "open" and pair & {q["action_a"], q["action_b"]} for q in listed):
        conflict("There is an open question about one of these actions; its terms and window stay as registered")
    # the same document under a new action name, or in a new plan, is still an earlier question
    near = [q for q in listed if documents & {actions[q[k]]["deliverable_id"] for k in ("action_a", "action_b")}]
    asked = planned(body, aware(s.now()).astimezone(ZONE).date())
    earlier = {"count": len(near), "id": near[0]["id"], "comparable": False,
               "changed": [*(k for k in COMPARED if near[0][k] != asked[k]), "window"]} if near else None
    asked |= {"campaign_id": campaign_id, "number": len(listed) + 1, "earlier": earlier}
    return asked | {"digest": digest(canonical(asked))}


def find(s, campaign_id, question_id, body):
    asked = next((q for q in questions_of(s, campaign_id) if q["id"] == question_id), None)
    if not asked:
        missing()
    if asked["digest"] != body.expected_digest:
        conflict("The question differs from the one you read")
    if asked["state"] != "open":
        conflict("This question has ended; ask a new one with its own window")
    return asked


@router.get("")
def listed(campaign_id: str, s=Depends(_store(False))):
    rows, plan = questions_of(s, campaign_id), next((p for p in history(s, campaign_id) if p["status"] == "approved"), None)
    ways = (plan["buyer_action"], *plan.get("secondary_conversions", [])) if plan else ()
    state = operations.state_of(operations.entries(s, campaign_id))
    return {"questions": rows, "standing": standing(rows, plan), "approved": approved_recommendations(s, campaign_id), "plan_id": plan and plan["id"],
            "today": aware(s.now()).astimezone(ZONE).date().isoformat(),
            "proposals": {p["id"]: {k: p[k] for k in ("status", "author")} for p in state["proposals"].values() if p.get("question")},
            "metrics": [m for m, way in METRICS.items() if way in ways],
            "actions": [a["id"] for a in state["actions"].values() if plan and a["plan_id"] == plan["id"] and a["state"] != "cancelled"]}


@router.post("/estimate")
def estimate(campaign_id: str, body: Definition, s=Depends(_store(False))):
    return prepare(s, campaign_id, body)


@router.post("", status_code=201)
def register(campaign_id: str, body: Registration, s=Depends(_store(True))):
    def make(at):
        asked = prepare(s, campaign_id, body)
        if asked.pop("digest") != body.expected_digest:
            conflict("The size or the days changed; read the estimate again")
        if not asked["registrable"]:
            conflict(f"This test needs {asked['days']} days, more than {7 * MAX_WEEKS}")
        made = asked | {"id": new_id(), "registered_by": s.actor, "registered_at": stamp(at)}
        return made | {"digest": digest(canonical(made))}, "restricted", None
    return s.command(QUESTION, body, make, target=campaign_id)


@router.post("/{question_id}/looks", status_code=201)
def take_look(campaign_id: str, question_id: str, body: Reading, s=Depends(_store(True))):
    def make(at):
        asked = find(s, campaign_id, question_id, body)
        due = [k for k in asked["schedule"] if k["number"] >= asked["next_look"]["number"] and aware(at) >= midnight(k["opens_on"])]
        if not due:
            conflict(f"Only the planned days are read; the next one is {asked['next_look']['opens_on']}")
        look, rows = due[-1], operations.entries(s, campaign_id)
        closed = midnight(look["opens_on"])
        counts = count(asked, look, operations.state_of([r for r in rows if aware(r.effective_at) < closed]))
        now = count(asked, look, operations.state_of(rows))  # receipts typed in after the count was closed are named, not counted
        late = {key: max(0, sum(now[g][key] - counts[g][key] for g in ("a", "b"))) for key in ("visitors", "reached")}
        made = {"id": new_id(), "campaign_id": campaign_id, "question_id": question_id, "question_digest": asked["digest"], "number": look["number"],
                "counts": counts, "late": late, **judge(asked, look, counts), "closed_at": stamp(closed), "taken_by": s.actor, "taken_at": stamp(at)}
        return made | {"digest": digest(canonical(made))}, "restricted", None
    return s.command(LOOK, body, make, target=[campaign_id, question_id])


@router.post("/{question_id}/withdrawal", status_code=201)
def withdraw(campaign_id: str, question_id: str, body: Withdrawal, s=Depends(_store(True))):
    def make(at):
        find(s, campaign_id, question_id, body)
        return {"campaign_id": campaign_id, "question_id": question_id, "reason": body.reason, "withdrawn_by": s.actor, "withdrawn_at": stamp(at)}, "restricted", None
    return s.command(WITHDRAW, body, make, target=[campaign_id, question_id])
