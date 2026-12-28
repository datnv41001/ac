"""WF-02. Document-specific rights for synthetic illustrations in approved channel editions.

The working-copy lock serializes withdrawals with edits, decisions and downloads.
The journal holds receipts only. A replay is evidence, never a new authorization.
"""
from base64 import b64encode
from hashlib import sha256
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import Field, model_validator
from sqlalchemy.orm import Session

from . import c3_assets, campaign_channels, production_creative
from .c3_reviewer import active_approver
from .database import get_db
from .knowledge_contracts import Input, Key
from .knowledge_models import KnowledgeCommand
from .knowledge_store import Store, canonical, conflict, digest, missing, stamp
from .security import current_user
from .workforce_models import WorkforceBrief

router = APIRouter()
OP = "studio_brand_kit"
Signature = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
DESIGNS = {
    "lagoon": ("arches", ("#10364B", "#65E0CC", "#F7F4E9")),
    "orchid": ("planes", ("#462758", "#F5BDE7", "#F9F3FC")),
}


class Change(Input):
    key: Key
    action: Literal["propose", "approve", "withdraw"]
    expected_revision: Annotated[int, Field(strict=True, ge=0)]
    expected_digest: Signature | None = None
    design: Literal["lagoon", "orchid"] | None = None

    @model_validator(mode="after")
    def exact_input(self):
        if self.action == "propose":
            if not self.design or self.expected_digest is not None:
                raise ValueError("Choose an illustration for the proposed revision")
        elif self.design is not None or not self.expected_digest:
            raise ValueError("Decide on the exact existing revision")
        return self


# Materialize the two fixed previews once at startup. Reading a draft or checking
# rights cannot invoke the renderer. Full creative exports retain their work quota.
_IMAGES = {
    design: production_creative.encoded(production_creative.illustration(colors, motif), "PNG", compress_level=6)
    for design, (motif, colors) in DESIGNS.items()
}


def source(design):
    return _IMAGES[design]


def build(run, design):
    guide = run.knowledge["c3_projection"].get("brand_guidelines")
    if not guide:
        conflict("Brand Kit needs a pinned brand guideline")
    return {
        "manifest": run.knowledge["c3_manifest"],
        "guidelines": {k: guide[k] for k in ("revision", "digest")},
        "image_sha256": sha256(source(design)).hexdigest(),
        "design": design,
        "usage": "synthetic_studio_only",
    }


def latest(store, did):
    col = KnowledgeCommand.result
    query = store.query(KnowledgeCommand).filter_by(operation=OP).where(col["document"].as_string() == did)
    row = store.db.scalar(query.order_by(col["revision"].as_integer().desc()).limit(1))
    return row.result if row else dict(revision=0, state="empty", kit=None, digest=None)


def attachment(doc):
    return (doc.content.get("studio") or {}).get("brand_image")


def require_image(store, doc, run, pin):
    event = latest(store, doc.id)
    if event["state"] != "approved" or pin != event["digest"]:
        conflict("Quyền dùng ảnh đã bị rút hoặc thay đổi. Gỡ ảnh khỏi bản nháp hoặc chọn bản đã duyệt.")
    # Only administrators can inspect other staff memberships. Recheck the approver
    # on every administrative use, including replay, file approval and download.
    if store.approver and not active_approver(store.db, run.tenant_id, event["actor"], lock=True):
        conflict("Người duyệt ảnh không còn quyền. Rút phiên bản này và xin duyệt lại.")
    kit = event["kit"]
    if kit != build(run, kit["design"]):
        conflict("Ảnh hoặc nguồn Brand Kit đã thay đổi. Cần duyệt lại.")
    return kit


def check_document(db, user, doc, run=None):
    if pin := attachment(doc):
        if run is None:
            from .c3_boundaries import run_for
            run = run_for(db, doc)
        if not run:
            missing()
        return require_image(Store(db, user, run.tenant_id, run.client_id, run.brand_id, write=False), doc, run, pin)


def scope(db, user, tenant, did, write):
    from .c3_studio_routes import scoped
    from .c3_boundaries import context
    doc, run = scoped(db, user, tenant, did, "admin" if write else "editor")
    if run.knowledge["registry"]["workflow"] != c3_assets.LANDING:
        missing()
    _, store = context(db, user, db.get(WorkforceBrief, run.brief_id), write=write)
    if (write and not store.approver) or store.scope != dict(tenant_id=tenant, client_id=run.client_id, brand_id=run.brand_id):
        missing()
    return doc, run, store


@router.get("/brand-kit")
def read(tenant_id: str, did: str, response: Response, user=Depends(current_user), db: Session = Depends(get_db)):
    doc, run, store = scope(db, user, tenant_id, did, False)
    response.headers["Cache-Control"] = "private, no-store"
    event = latest(store, did)
    preview = None
    valid = event["state"] == "approved" and (not store.approver or active_approver(db, tenant_id, event["actor"]))
    if valid or (store.approver and event["state"] == "proposed"):
        kit = event["kit"]
        if kit == build(run, kit["design"]):
            preview = b64encode(source(kit["design"])).decode("ascii")
    return {**event, "preview": preview, "attached": attachment(doc), "can_approve": bool(
        store.approver and event["state"] == "proposed" and event["actor"] != store.actor and preview)}


@router.post("/brand-kit", status_code=201)
def change(tenant_id: str, did: str, body: Change, user=Depends(current_user), db: Session = Depends(get_db)):
    doc, run, store = scope(db, user, tenant_id, did, True)

    def record(at):
        current = latest(store, did)
        if current["revision"] != body.expected_revision:
            conflict("Tải lại quyền ảnh trước khi thay đổi.")
        if body.action != "withdraw":
            from .campaign_planner import active_plan
            if not campaign_channels.context(store, run):
                conflict("Brand Kit requires the active commissioned channel edition")
            active_plan(store, run.campaign_id)
        if body.action == "propose":
            if current["state"] not in ("empty", "withdrawn"):
                conflict("Rút phiên bản trước khi đề xuất ảnh thay thế.")
            state, kit = "proposed", build(run, body.design)
        else:
            if current["digest"] != body.expected_digest or current["state"] not in ("approved", "proposed"):
                conflict("Quyền ảnh đã thay đổi.")
            kit = current["kit"]
            state = "withdrawn"
            if body.action == "approve":
                if current["state"] != "proposed" or kit != build(run, kit["design"]):
                    conflict("Kiểm lại ảnh và hướng dẫn thương hiệu.")
                if store.actor == current["actor"]:
                    raise HTTPException(403, "Cần quản trị viên khác duyệt ảnh.")
                if not active_approver(db, tenant_id, current["actor"], lock=True):
                    conflict("Người đề xuất không còn quyền quản trị.")
                state = "approved"
        event = dict(document=doc.id, revision=current["revision"] + 1, previous=current["digest"],
                     actor=store.actor, at=stamp(at), state=state, kit=kit)
        event["digest"] = digest(canonical([store.scope, event]))
        return event, "internal", None

    return store.command(OP, body.model_copy(update={"key": "kit:" + digest(body.key)}), record, target=did)


def creative_options(store, doc, run, body, options):
    if pin := attachment(doc):
        kit = require_image(store, doc, run, pin)
        if body.model_fields_set & {"colors", "palette", "motif"}:
            conflict("Gỡ ảnh Brand Kit trước khi đổi màu hoặc hình minh họa.")
        motif, colors = DESIGNS[kit["design"]]
        return {**options, "motif": motif, "colors": colors}
    return options


def check_export(store, doc, run, item):
    """Check the package's own grant, even after detachment or reapproval in Studio."""
    if item["kind"] != "creative":
        return
    signature = item["files"]["source.png"]["sha256"]
    if pin := item.get("brand_image"):
        if require_image(store, doc, run, pin)["image_sha256"] != signature:
            conflict("Ảnh kết xuất không khớp Brand Kit.")
    elif any(sha256(source(d)).hexdigest() == signature for d in DESIGNS):
        # Custom palettes can reproduce an illustration. Only restrict exact images
        # entered in this document's rights history, including earlier versions.
        col = KnowledgeCommand.result
        matching = store.query(KnowledgeCommand).filter_by(operation=OP).where(
            col["document"].as_string() == doc.id, col["kit"]["image_sha256"].as_string() == signature
        )
        if store.db.scalar(matching.limit(1)):
            conflict("Hãy chọn ảnh Brand Kit đã được duyệt cho tài liệu này.")
