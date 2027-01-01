"""Which way a model step goes: the pinned model on this machine, the approved template path, or it waits.

The transport refuses every address that is not loopback before a connection opens (`system_guards.receive`); a Compose container is
used only under the name the operator wrote in AMC_WORKFORCE_CONTAINER_HOST. A circuit keeps a dead model from being asked again and
again: after one transport failure it stays silent for 5 to 300 seconds, then asks for the model list and for one token, never with a
customer's text. While the model is refused, a run waits without using an attempt, or takes the template path when an approver of the
brand allowed that path. A template draft only repeats the brief and its sources; its label is part of the text. Every way leaves a
receipt in the journal of the run. The policy is pinned to a run when it is queued, because the worker holds no key to the knowledge
journal; an editor can pin a newer one to a run that waits. The pool has no template path: its runs wait."""

import ipaddress
import json
import os
import socket
import time
from typing import Annotated, Literal
from urllib.parse import urlsplit

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import Field
from sqlalchemy import func, literal, literal_column, select, text, tuple_
from sqlalchemy.orm import Session, load_only

from .business_knowledge import reader, writer
from .database import get_db
from .knowledge_contracts import Input, Key
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import canonical, digest, missing, stamp
from .models import AuditEvent, Brand, Campaign, Client, User, utcnow
from .security import current_user, require_tenant
from .workforce_gateway import SECTIONS, Gateway, GatewayError
from .workforce_models import WorkforceRun
from .workforce_worker import Scope, authorized_queue, bounded_call, close_attempt, process_one

router = APIRouter(prefix="/api/tenants/{tenant_id}", tags=["Model routing"])
POLICY, PATH = "model_route_policy", "amc.template-draft/1"
LABEL = "[Soạn theo mẫu từ brief, không dùng mô hình AI]"
OPEN = "Chưa có: cần người phụ trách bổ sung."
ADDRESS = "address_not_loopback"


class PolicyRef(Input):
    expected_revision: Annotated[int, Field(strict=True, ge=0, le=1_000_000)]
    expected_digest: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class PolicyIn(PolicyRef):
    key: Key
    when_unavailable: Literal["wait", "deterministic"]


def address_refusal(config):
    try:
        parts = urlsplit(config.url)
        host, _ = parts.hostname, parts.port  # an impossible port raises here
        if config.provider != "local" or parts.scheme not in ("http", "https") or "@" in parts.netloc or not host:
            return ADDRESS
        if host in ("model", "host.docker.internal"):
            return None if host == os.getenv("AMC_WORKFORCE_CONTAINER_HOST") else ADDRESS
        found = {row[4][0] for row in socket.getaddrinfo(host, None)} if host == "localhost" else {host}
        return None if all(ipaddress.ip_address(a).is_loopback for a in found) else ADDRESS
    except (OSError, ValueError):
        return ADDRESS


def configured():
    """A wrong address starts a worker that waits and says so, instead of a worker that stops without a trace."""
    try:
        return Gateway.configured()
    except ValueError:
        timeout = int(os.getenv("AMC_MODEL_TIMEOUT", "90"))
        config = Gateway("local", os.getenv("AMC_WORKFORCE_MODEL", "amc-local"), os.getenv("AMC_LOCAL_MODEL_URL", ""), 0, 0, timeout)
        if os.getenv("AMC_WORKFORCE_PROVIDER", "local") != "local" or not 5 <= timeout <= 300 or not address_refusal(config):
            raise
        return config


class Circuit:
    """One per worker process."""

    def __init__(self, clock=time.monotonic):
        self.clock, self.trips, self.until, self.why = clock, 0, 0.0, None

    def trip(self, why):
        self.until, self.why = self.clock() + min(5 * 2 ** min(self.trips, 6), 300), why
        self.trips += 1
        return why

    def refuse(self, config):
        """None when the pinned model may be asked, else the reason."""
        if why := address_refusal(config):
            return why
        if self.clock() < self.until:
            return self.why
        try:
            with httpx.Client(timeout=5, trust_env=False) as client:
                listed = client.get(config.url + "/models").raise_for_status().json()
                if config.model not in {entry["id"] for entry in listed["data"]}:
                    return self.trip("model_not_served")
        except (httpx.HTTPError, httpx.InvalidURL, LookupError, TypeError, ValueError):
            return self.trip("model_unreachable")
        if self.trips:
            trial = {"model": config.model, "max_tokens": 1, "messages": [{"role": "user", "content": "ok"}]}
            try:
                with httpx.Client(timeout=min(30, config.timeout), trust_env=False) as client:
                    client.post(config.url + "/chat/completions", json=trial).raise_for_status()
            except httpx.HTTPError:
                return self.trip("model_failing")
        return None

    def watch(self, call):
        def asked(config, body):
            try:
                result = call(config, body)
            except GatewayError as exc:
                if exc.usage is None and str(exc) in ("timeout", "provider_process", "provider_or_format"):
                    self.trip("model_failing")
                else:
                    self.trips = 0  # it answered; what it wrote is judged elsewhere
                raise
            self.trips = 0
            return result
        return asked


def current(db, scope):
    """The policy of the brand. The caller may read the knowledge journal of this brand."""
    row = db.scalar(select(Record).filter_by(operation=POLICY, **scope).order_by(Record.result["revision"].as_integer().desc()).limit(1))
    if row:
        return row.result
    return _default_policy()


def _default_policy():
    unset = {"revision": 0, "when_unavailable": "wait", "path": PATH, "approved_by": None, "approved_at": None}
    return unset | {"digest": digest(canonical(unset))}


def fresh(policy, body):
    if (policy["revision"], policy["digest"]) != (body.expected_revision, body.expected_digest):
        raise HTTPException(412, "The routing policy changed; reload it")


@router.get("/clients/{client_id}/brands/{brand_id}/model-routing")
def read_policy(store=Depends(reader)):
    return current(store.db, store.scope)


@router.post("/clients/{client_id}/brands/{brand_id}/model-routing", status_code=201)
def decide(body: PolicyIn, store=Depends(writer)):
    if not store.approver:
        missing()

    def approve(at):
        fresh(current(store.db, store.scope), body)
        value = {"revision": body.expected_revision + 1, "when_unavailable": body.when_unavailable, "path": PATH,
                 "approved_by": store.actor, "approved_at": stamp(at)}
        return value | {"digest": digest(canonical(value))}, "internal", None

    return store.command(POLICY, body, approve)


def entry(outcome, **fields):
    """A journal line that is not an attempt: it has no attempt number, and nothing was sent."""
    now = utcnow().isoformat()
    return {"outcome": outcome, "started_at": now, "finished_at": now, **fields}


def pin(db, scope):
    """The first journal line of a new run; nothing while nobody decided for the brand."""
    policy = current(db, scope)
    return [entry("routing_policy", policy=policy)] if policy["revision"] else []


def pinned(run):
    return next((line["policy"] for line in reversed(run.journal) if line["outcome"] == "routing_policy"), None)


@router.post("/workforce/runs/{rid}/model-routing")
def pin_to_run(tenant_id: str, rid: str, body: PolicyRef, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_tenant(db, user, tenant_id, "editor")
    query = select(WorkforceRun).filter_by(tenant_id=tenant_id, id=rid)
    run = db.scalar(query)
    if run is None or run.knowledge.get("workflow"):  # a graph runs in the pool, which has no template path
        raise HTTPException(404, "Run unavailable")
    policy = current(db, dict(tenant_id=tenant_id, client_id=run.client_id, brand_id=run.brand_id))
    fresh(policy, body)
    try:  # the database lets only an editor change a run, inside the scope of its campaign
        own = authorized_queue(db, Scope(tenant_id, run.client_id, run.brand_id, run.campaign_id, user.id))
    except PermissionError:
        raise HTTPException(403, "An editor pins the approved policy to a run") from None
    run = db.scalar(own.where(WorkforceRun.id == rid).with_for_update().execution_options(populate_existing=True))
    if run is None or run.state != "queued":
        raise HTTPException(409, "Only a waiting run takes another policy; reload it")
    if pinned(run) != policy:
        run.journal = [*run.journal, entry("routing_policy", policy=policy)]
        db.add(AuditEvent(tenant_id=tenant_id, user_id=user.id, subject_id=rid, event="workforce.routing_policy_pinned",
                          details={"revision": policy["revision"], "digest": policy["digest"], "when_unavailable": policy["when_unavailable"]}))
        db.commit()
    return policy


def template_draft(config, body):
    """The approved deterministic path: the words of the brief and of one source in the fields of the role, and open items for a person."""
    spec = body["response_format"]["json_schema"]
    given = json.loads(body["messages"][-1]["content"])["knowledge"]
    cited = next((key for key in given["sources"] if key != "brand"), "brand")
    goal, audience, offer, title = (given[key] for key in ("objective", "audience", "offer", "title"))
    fact = given["sources"][cited]["excerpt"]
    fields = dict(plan=goal, observed_fact=fact, audience_hypothesis=audience, knowledge_gap=OPEN, positioning=offer, proposed_channel=OPEN,
                  success_metric=goal, headline=title, body_copy=fact, call_to_action=offer, page_title=title, meta_description=offer,
                  search_intent=audience, visual_concept=offer, layout=OPEN, accessibility=OPEN, ad_variant_a=offer, ad_variant_b=fact,
                  test_criterion=OPEN, kpi_definition=goal, collection_event=OPEN, interpretation=OPEN)

    def cut(value):
        value = " ".join(value.split())
        return value if len(value) <= 400 else value[:399] + "…"

    raw = {name: cut(fields[name]) for name in SECTIONS[spec["name"]]} | {"source_ids": [cited]}
    if spec["name"] == "director":
        raw["assignments"] = {role: "Theo brief: " + cut(goal) for role in spec["schema"]["properties"]["assignments"]["required"]}
    return raw, 0, 0


def labelled(run, output):
    """The label belongs to the text, so it reaches the checkpoint, the draft and whoever reads them."""
    if run.journal[-1].get("route", {}).get("taken") != "deterministic":
        return output
    return {**output, "text": LABEL + "\n" + output["text"], "drafted_by": PATH}


def template_skills(run):
    return [step["skill"] for step in run.checkpoints if step["output"].get("drafted_by") == PATH]


def wait(run, why, **fields):
    """One line per outage and policy, however often the worker looks."""
    policy, last = pinned(run), run.journal[-1] if run.journal else {}
    route = {"taken": "waits", "why": why, "policy": {key: policy[key] for key in ("revision", "digest")} if policy else None}
    if last.get("outcome") != "waiting" or last["route"] != route:
        kept = {"plan_error": last["plan_error"]} if "plan_error" in last else {}  # the planner reads it from the last line
        run.journal = [*run.journal, entry("waiting", route=route, **fields, **kept)]


def turn(bind, scope, config, circuit, call=bounded_call):
    """One step of the linear worker. True when a step was processed."""
    def due(db):
        return db.scalars(authorized_queue(db, scope).where(WorkforceRun.state.in_(("queued", "running")), WorkforceRun.ready_at <= utcnow())
                          .order_by(WorkforceRun.ready_at, WorkforceRun.id).limit(100).with_for_update(skip_locked=True)).all()

    with Session(bind) as db:
        if not due(db):
            return False  # an idle worker leaves the model alone
    why = circuit.refuse(config)
    if why is None:
        return process_one(bind, scope, config, circuit.watch(call), route={"taken": "model", "why": "model_available", "address": urlsplit(config.url).hostname})
    with Session(bind) as db:
        chosen = None
        for run in due(db):
            if run.state == "running":  # its lease ended; close the attempt before another line follows it
                close_attempt(run, outcome="lease_expired")
                run.state, run.lease = "queued", None
            policy = pinned(run)
            if policy and (policy["when_unavailable"], policy["path"]) == ("deterministic", PATH):
                chosen = chosen or (run.id, {"taken": "deterministic", "why": why, "path": PATH, "policy": {k: policy[k] for k in ("revision", "digest")}})
            else:
                wait(run, why, skill=run.plan[len(run.checkpoints)])
        db.commit()
    if chosen is None:
        return False
    return process_one(bind, scope, Gateway("deterministic", PATH, "", 0, 0, config.timeout), template_draft, run_id=chosen[0], route=chosen[1])


def pool_refusal(db, worker):
    """What this pool worker last said about its model; None also when it said nothing."""
    return db.scalar(text("""select capabilities->>'model_refusal' from amc_ops.pool_heartbeats where login=cast(:w as name) and kind='worker'
        and observed_at>clock_timestamp()-interval '15 seconds' order by observed_at desc limit 1"""), {"w": worker})


def pool_wait(db, scope, rid, why, step):
    run = db.scalar(authorized_queue(db, scope).where(WorkforceRun.id == rid, WorkforceRun.state == "queued").with_for_update())
    if run:
        wait(run, why, step=step)
        db.flush()


WAIT_PAGE = 10
WAIT_REASONS = {"model_unreachable", "model_not_served", "model_failing", ADDRESS}


def _waiting(run):
    last = next((line for line in reversed(run.journal) if line["outcome"] != "routing_policy"), {})
    return last["route"]["why"] if run.state == "queued" and last.get("outcome") == "waiting" else None


def _policy_heads(db, tenant, scopes):
    if not scopes:
        return {}
    rank = func.row_number().over(partition_by=(Record.client_id, Record.brand_id), order_by=Record.result["revision"].as_integer().desc())
    policies = (select(Record.client_id, Record.brand_id, Record.result, rank.label("position"))
                .where(Record.tenant_id == tenant, Record.operation == POLICY, tuple_(Record.client_id, Record.brand_id).in_(list(scopes)))
                .subquery())
    p = policies.c
    return {(client, brand): row for client, brand, row in db.execute(select(p.client_id, p.brand_id, p.result).where(p.position == 1))}


def _policy_summary(policy):
    return {key: policy[key] for key in ("revision", "when_unavailable")} if policy else None


def _wait_page(db, user, tenant, client, offset, rid=None):
    from . import product_guide_runtime, product_guide_studio

    require_tenant(db, user, tenant, "admin")
    if db.info.get("amc_worker_scope"):
        missing()
    if client is not None and not db.scalar(select(Client.id).filter_by(tenant_id=tenant, id=client)):
        missing()

    # Filter before pagination. A new routing_policy line by itself never ends a wait.
    postgres = db.get_bind().dialect.name == "postgresql"
    if postgres:
        outcome = literal_column("""(SELECT e->>'outcome' FROM json_array_elements(workforce_runs.journal)
            WITH ORDINALITY AS j(e,n) WHERE (e->>'outcome') IS DISTINCT FROM 'routing_policy' ORDER BY n DESC LIMIT 1)""")
        mode = literal_column("workforce_runs.execution_mode")
    else:
        outcome = literal_column("""(SELECT json_extract(j.value,'$.outcome') FROM json_each(workforce_runs.journal) AS j
            WHERE json_extract(j.value,'$.outcome') IS NOT 'routing_policy' ORDER BY j.key DESC LIMIT 1)""")
        mode = literal("legacy")
    r = WorkforceRun
    query = (select(r, Campaign.name, Brand.name, mode)
             .join_from(r, Campaign, (Campaign.id == r.campaign_id) & (Campaign.tenant_id == tenant) & (Campaign.brand_id == r.brand_id))
             .join(Brand, (Brand.id == r.brand_id) & (Brand.tenant_id == tenant) & (Brand.client_id == r.client_id))
             .options(load_only(r.id, r.tenant_id, r.client_id, r.brand_id, r.campaign_id, r.brief_id, r.state, r.knowledge, r.journal))
             .where(r.tenant_id == tenant, r.state == "queued", outcome == "waiting"))
    if client is not None:
        query = query.where(r.client_id == client)
    if rid is not None:
        query = query.where(r.id == rid)
    page = db.execute(query.order_by(r.created_at, r.id).offset(offset).limit(WAIT_PAGE + 1)).all()
    visible = [(run, campaign, brand, mode) for run, campaign, brand, mode in page[:WAIT_PAGE]
               if not product_guide_runtime.is_run(run) or product_guide_studio.can_read(db, user, run)]
    heads = _policy_heads(db, tenant, {(run.client_id, run.brand_id) for run, *_ in visible})
    items = []
    for run, campaign, brand, execution in visible:
        why = _waiting(run)
        if not why:
            continue
        policy = heads.get((run.client_id, run.brand_id)) or _default_policy()
        applied = pinned(run)
        supported = execution != "pool" and not run.knowledge.get("workflow")
        changed = (applied or _default_policy())["digest"] != policy["digest"]
        items.append({"id": run.id, "client_id": run.client_id, "brand_id": run.brand_id, "campaign_id": run.campaign_id,
                      "campaign": campaign, "brand": brand, "waiting": why if why in WAIT_REASONS else "unknown",
                      "template_path": supported, "pinned": _policy_summary(applied), "policy": _policy_summary(policy),
                      "policy_changed": changed})
    result = {"total": len(items), "items": items}
    if offset:
        result["previous_offset"] = max(0, offset - WAIT_PAGE)
    if len(page) > WAIT_PAGE:
        result["next_offset"] = offset + WAIT_PAGE
    return result


@router.get("/model-waits")
def model_waits(tenant_id: str, user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)],
                client_id: str | None = None, offset: Annotated[int, Query(ge=0, le=2147483647)] = 0):
    """Current waits only. Count visible items on this page, never return the journal or model address."""
    return _wait_page(db, user, tenant_id, client_id, offset)


@router.get("/model-waits/{rid}")
def model_wait(tenant_id: str, rid: str, client_id: str, user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)]):
    rows = _wait_page(db, user, tenant_id, client_id, 0, rid)["items"]
    if not rows:
        missing()
    return rows[0]


def shown(db, run):
    """For the report of a run: what holds it now, what no model wrote, and what the brand allows today."""
    pooled = db.get_bind().dialect.name == "postgresql" and db.scalar(
        text("select execution_mode from workforce_runs where id=:r"), {"r": run.id}) == "pool"
    return {"waiting": _waiting(run),
            "template_skills": template_skills(run),
            "template_why": sorted({line["route"]["why"] for line in run.journal if line.get("route", {}).get("taken") == "deterministic"}),
            "pinned": pinned(run), "template_path": not pooled and not run.knowledge.get("workflow"),
            "client_id": run.client_id, "brand_id": run.brand_id,
            "policy": current(db, dict(tenant_id=run.tenant_id, client_id=run.client_id, brand_id=run.brand_id))}
