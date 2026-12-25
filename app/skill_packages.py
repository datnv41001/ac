"""Internal marketplace (SAA-07): a campaign pins one released revision of a reviewed skill package.

An editor proposes a newer revision with one recorded fixture (sources and the reply of every role); another person with approval
rights accepts it. An approver can roll back to an earlier approved revision, but only while its old fixture still gives the recorded
result. The replay runs the pinned adapters of the build and calls no model. Every decision is an internal row of the knowledge
journal. On PostgreSQL the same transaction moves the registry grants, so new runs of the campaign follow the pin."""

import json
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from . import c3_assets, c3_marketing, c3_skill_library, research_strategy
from .c3_tasks import Line
from .campaign_operations_contracts import Id
from .campaign_planner import campaign_store
from .database import get_db
from .dynamic_plan import compile_plan
from .knowledge_contracts import Input
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import canonical, conflict, digest, missing, stamp
from .models import User, new_id
from .registry_adapters import resolve
from .registry_compatibility import required_outputs
from .security import current_user
from .workforce_gateway import GatewayError, quality

router = APIRouter(prefix="/api/tenants/{tenant_id}/campaigns/{campaign_id}/skill-packages", tags=["Skill packages"])
LINES = {"landing-seo": "WF-13/landing-seo-draft", "research-strategy": "WF-03/research-strategy-draft"}
PROPOSAL, PIN = "skill_package_proposal", "skill_package_pin"
Package = Literal["landing-seo", "research-strategy"]
Text = Annotated[str, Field(max_length=900, pattern=r"^[^\x00]*$")]
Items = Annotated[list[Text], Field(max_length=16)]
Name = Annotated[str, Field(pattern=r"^[a-z][a-z_]{0,39}$")]
Reply = Annotated[dict[Name, Text | Items | Annotated[list[dict[Name, Text | Items]], Field(max_length=8)]], Field(max_length=16)]


class Fixture(Input):
    sources: Annotated[dict[Id, Text], Field(min_length=1, max_length=8)]
    replies: Annotated[dict[Name, Reply], Field(min_length=1, max_length=5)]


class Command(Input):
    key: Id
    expected_revision: Annotated[int, Field(strict=True, ge=0)]
    note: Line


class Proposal(Command):
    version: Annotated[int, Field(strict=True, ge=1)]
    release_digest: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    fixture: Fixture


class Approval(Command):
    proposal_id: Id


class Rollback(Command):
    to_revision: Annotated[int, Field(strict=True, ge=1)]


@lru_cache(maxsize=1)
def _catalog():
    files = [json.loads(p.read_text(encoding="utf-8")) for p in (Path(__file__).resolve().parents[1] / "catalog").glob("*.json")]
    return [(digest(canonical(m)), m) for m in files if isinstance(m, dict) and "contracts" in m and m.get("workflow_id") in LINES.values()]


def releases(db, package):
    """Released manifests by version: the registry rows on PostgreSQL, the reviewed catalog of this build elsewhere."""
    rows = _catalog()
    if db.get_bind().dialect.name == "postgresql":
        rows = db.execute(text("select digest, manifest from amc_ops.registry_releases")).all()
    return {m["workflow_version"]: (d, m) for d, m in rows if m["workflow_id"] == LINES[package]}


def _installed(manifest):
    return all(resolve(manifest["contracts"][skill]) for skill in manifest["required"])


def _require_installed(release, pinned):
    if not release:
        missing()
    if release[0] != pinned:
        conflict("The release digest differs from the released revision")
    if not _installed(release[1]):
        conflict("The adapters of this revision are not installed in the running build")


def replay(release, fixture):
    """Run the recorded replies through the planner, the pinned adapters and the quality check, as the worker does with a model reply."""
    manifest_digest, manifest = release
    contracts = {skill: manifest["contracts"][skill] for skill in manifest["required"]}
    workflow, replies, raw = f"{manifest['workflow_id']}@{manifest['workflow_version']}", fixture["replies"], fixture["replies"].get("director")
    if set(replies) != set(contracts):
        raise GatewayError("invalid_fixture_roles")
    if workflow in c3_assets.ROLES:
        raw = c3_skill_library.director_proposal(workflow, raw)
    elif workflow in c3_marketing.ROLES:
        raw = c3_marketing.director_proposal(workflow, raw)
    elif contracts["director"]["adapter"] == "director@2":
        raw = research_strategy.director_proposal(raw)
    binding = {"workflow": workflow, "workflow_id": manifest["workflow_id"], "workflow_version": manifest["workflow_version"],
               "manifest_digest": manifest_digest, "skills": sorted(contracts), "contracts": contracts}
    plan, plan_digest = compile_plan(raw, required_outputs(manifest), binding)
    sources, outputs = {k: {"label": k, "excerpt": v} for k, v in fixture["sources"].items()}, []
    for node in plan["nodes"]:
        skill = node["skill_type"]
        try:
            output = resolve(contracts[skill]).validate(replies[skill], skill, manifest["required"], sources, binding)
        except GatewayError as refusal:
            raise GatewayError(f"{skill}: {refusal}") from None
        outputs.append({"node_id": node["node_id"], "skill": skill, "output": output, "quality": quality(output, sources)})
    return {"plan_digest": plan_digest, "outputs": outputs}


def _rows(store, campaign_id, package, operation):
    query = store.query(Record).filter_by(operation=operation).where(Record.result["campaign_id"].as_string() == campaign_id)
    return [row.result for row in store.db.scalars(query.order_by(Record.effective_at, Record.id)) if row.result["package"] == package]


def _pins(store, campaign_id, package):
    return sorted(_rows(store, campaign_id, package, PIN), key=lambda pin: pin["revision"])


def _checked(store, campaign_id, package, proposal_id):
    """A proposal with its fixture, its release, and whether the fixture still gives the recorded result (with the result now)."""
    proposal = next((p for p in _rows(store, campaign_id, package, PROPOSAL) if p["id"] == proposal_id), None) or missing()
    release = releases(store.db, package).get(proposal["version"])
    _require_installed(release, proposal["release_digest"])
    try:
        result = replay(release, proposal["fixture"])
    except GatewayError:
        result = None
    return proposal, release, result, result is not None and digest(canonical(result)) == proposal["result_digest"]


def _head(pins, expected):
    if expected != len(pins):
        conflict("The pinned revision changed; reload the skill package")
    return pins[-1] if pins else None


def _modes(store, campaign_id, package):
    rows = store.db.execute(text("select workflow, skill, mode from amc_ops.registry_grants where tenant=:t and campaign=:c"),
                            {"t": store.scope["tenant_id"], "c": campaign_id})
    return {(w, s): mode for w, s, mode in rows if w.rpartition("@")[0] == LINES[package]}


def _govern(store, campaign_id, package, version, required):
    """Close the other revisions for new runs and open the pinned one. A run that started keeps the revision it was queued with."""
    if not store.postgres:
        return
    chosen, closing, modes = f"{LINES[package]}@{version}", {}, _modes(store, campaign_id, package)
    if any(modes.get((chosen, skill)) == "revoke" for skill in required):
        conflict("That revision was revoked for this campaign")
    for (workflow, skill), mode in modes.items():
        # A skill outside the approved fixture is closed on the pinned revision too.
        if mode == "activate" and (workflow != chosen or skill not in required):
            closing.setdefault(workflow, []).append(skill)
    for workflow, mode, skills in [*((w, "disable", s) for w, s in sorted(closing.items())), (chosen, "activate", required)]:
        if not store.db.scalar(text("select amc_ops.change_registry(:t,:c,:w,:m,cast(:s as text[]))"),
                               {"t": store.scope["tenant_id"], "c": campaign_id, "w": workflow, "m": mode, "s": skills}):
            conflict("The workflow registry refused this revision")


def require_pinned(db, user, tenant_id, campaign_id, workflow):
    """Refuse a direct activation that would bypass the pin of a campaign."""
    package = next((p for p, line in LINES.items() if line == workflow.rpartition("@")[0]), None)
    if package:
        pins = _pins(campaign_store(db, user, tenant_id, campaign_id, write=True), campaign_id, package)
        if pins and f"{LINES[package]}@{pins[-1]['version']}" != workflow:
            conflict("This campaign pins another revision of the skill package; propose an upgrade or roll back")


def _pin(store, campaign_id, package, body, at, kind, proposal_id):
    """Replay the fixture of the chosen revision; only its recorded result lets the pin move."""
    proposal, release, _, same = _checked(store, campaign_id, package, proposal_id)
    if kind == "approve" and proposal["base_revision"] != body.expected_revision:
        conflict("The proposal was made for an earlier pin; propose again")
    if kind == "approve" and proposal["actor"] == store.actor:
        conflict("Another person with approval rights must accept this proposal")
    if not same:
        conflict("The fixture no longer gives its recorded result; the pin is unchanged")
    _govern(store, campaign_id, package, proposal["version"], release[1]["required"])
    return {"id": new_id(), "campaign_id": campaign_id, "package": package, "revision": body.expected_revision + 1, "kind": kind,
            **{k: proposal[k] for k in ("version", "release_digest", "result_digest")}, "proposal_id": proposal_id,
            "actor": store.actor, "at": stamp(at), "note": body.note}


@router.get("")
def packages(tenant_id: str, campaign_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    store = campaign_store(db, user, tenant_id, campaign_id, write=False)
    result = []
    for package, line in LINES.items():
        pins, released = _pins(store, campaign_id, package), releases(db, package)
        pin, in_force = pins[-1] if pins else None, None
        if pin and store.postgres:
            active = {key for key, mode in _modes(store, campaign_id, package).items() if mode == "activate"}
            in_force = active == {(f"{line}@{pin['version']}", skill) for skill in released[pin["version"]][1]["required"]}
        result.append({"package": package, "pin": pin, "in_force": in_force, "history": pins,
                       "releases": [{"version": v, "release_digest": d, "installed": _installed(m), "skills": {
                           s: {"adapter": m["contracts"][s]["adapter"], "reply_fields": m["contracts"][s]["outputs"]} for s in m["required"]}} for v, (d, m) in sorted(released.items())],
                       "open_proposals": [p for p in _rows(store, campaign_id, package, PROPOSAL) if p["base_revision"] == len(pins)]})
    return {"packages": result}


@router.post("/{package}/proposals")
def propose(tenant_id: str, campaign_id: str, package: Package, body: Proposal, user: User = Depends(current_user), db: Session = Depends(get_db)):
    store = campaign_store(db, user, tenant_id, campaign_id, write=True)

    def record(at):
        head = _head(_pins(store, campaign_id, package), body.expected_revision)
        if head and body.version <= head["version"]:
            conflict("Propose a newer revision, or roll back to an approved one")
        fixture = body.fixture.model_dump()
        release = releases(db, package).get(body.version)
        _require_installed(release, body.release_digest)
        try:
            result = replay(release, fixture)
        except GatewayError as refusal:
            raise HTTPException(422, f"The fixture does not pass this revision: {getattr(refusal, 'reason', refusal)}") from None
        return {"id": new_id(), "campaign_id": campaign_id, "package": package, "base_revision": body.expected_revision, "version": body.version,
                "release_digest": body.release_digest, "fixture": fixture, "result": result, "result_digest": digest(canonical(result)),
                "actor": user.id, "at": stamp(at), "note": body.note}, "internal", None

    return store.command(PROPOSAL, body, record, target=[campaign_id, package])


@router.post("/{package}/approvals")
def approve(tenant_id: str, campaign_id: str, package: Package, body: Approval, user: User = Depends(current_user), db: Session = Depends(get_db)):
    store = campaign_store(db, user, tenant_id, campaign_id, write=True)
    if not store.approver:
        missing()

    def accept(at):
        _head(_pins(store, campaign_id, package), body.expected_revision)
        return _pin(store, campaign_id, package, body, at, "approve", body.proposal_id), "internal", None

    return store.command(PIN, body, accept, target=[campaign_id, package, "approve"])


@router.post("/{package}/rollbacks")
def roll_back(tenant_id: str, campaign_id: str, package: Package, body: Rollback, user: User = Depends(current_user), db: Session = Depends(get_db)):
    store = campaign_store(db, user, tenant_id, campaign_id, write=True)
    if not store.approver:
        missing()

    def restore(at):
        pins = _pins(store, campaign_id, package)
        head, earlier = _head(pins, body.expected_revision), next((p for p in pins if p["revision"] == body.to_revision), None) or missing()
        if earlier["version"] >= head["version"]:
            conflict("Roll back to an approved revision older than the pinned one")
        pin = _pin(store, campaign_id, package, body, at, "rollback", earlier["proposal_id"])
        return {**pin, "restores": earlier["revision"]}, "internal", None

    return store.command(PIN, body, restore, target=[campaign_id, package, "rollback"])


@router.get("/{package}/replay")
def replay_pinned(tenant_id: str, campaign_id: str, package: Package, user: User = Depends(current_user), db: Session = Depends(get_db)):
    store = campaign_store(db, user, tenant_id, campaign_id, write=False)
    pins = _pins(store, campaign_id, package)
    if not pins:
        missing()
    pin = pins[-1]
    proposal, _, result, same = _checked(store, campaign_id, package, pin["proposal_id"])
    return {"revision": pin["revision"], "version": pin["version"], "fixture": proposal["fixture"], "result": result, "same_result": same,
            "result_digest": digest(canonical(result)) if result else None, "recorded_digest": pin["result_digest"]}
