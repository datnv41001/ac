"""Evidence for one persisted client-facing revision. All callers hold the document lock or create it."""

import hashlib
import json
import unicodedata

from fastapi import HTTPException
from sqlalchemy import select

from . import text_hygiene
from .models import AuditEvent, utcnow
from .workforce_evidence import RULESET, assess
from .workforce_models import WorkforceRun


def content_digest(title, preview):
    payload = json.dumps({"title": title, "preview": preview}, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _claims(sections, excerpts):
    """The rules read cleaned copies of the text and of the cited sources; the digest and the stored text stay as written.
    A hidden character may split a word or stand between two words, so both readings are checked."""
    def read(gap):
        clean = {field: text_hygiene.comparable(value, gap) for field, value in sections.items()}
        return assess({"sections": clean, "source_ids": sorted(excerpts)}, {key: {"excerpt": text_hygiene.comparable(value, gap)} for key, value in excerpts.items()})["claims"]

    def marks(claim):
        letters = unicodedata.normalize("NFC", "".join(claim["claim"].split()))
        return {(claim["field"], letters, category) for category in claim["categories"]}

    found = read("")
    known = {mark for claim in found for mark in marks(claim)}
    return found + [claim for claim in read(" ") if not marks(claim) <= known]


def evaluate(db, doc, actor):
    # The reverse FK is written by the scoped worker. Arbitrary draft JSON has no authority.
    run = db.scalar(
        select(WorkforceRun).where(WorkforceRun.tenant_id == doc.tenant_id, WorkforceRun.campaign_id == doc.campaign_id, WorkforceRun.deliverable_id == doc.id)
    )
    sources = run.knowledge["sources"] if run else {}
    cited = {key for step in (run.checkpoints if run else []) if step["skill"] != "director" for key in step["output"]["source_ids"] if key in sources}
    preview = doc.content.get("client_preview", "")
    if not isinstance(preview, str) or len(preview) > 30000:
        raise HTTPException(422, "Edit the client preview to text of at most 30000 characters")
    sections = {"title": doc.title, "client_preview": preview}
    report = {
        "qa_revision": doc.qa_revision,
        "content_digest": content_digest(doc.title, preview),
        "ruleset_version": RULESET,
        "evaluated_at": utcnow().isoformat(),
        "state": "current" if cited else "source_unavailable",
        "findings": _claims(sections, {key: sources[key]["excerpt"] for key in cited}),
    }
    concealed = {field: found for field, value in sections.items() if (found := text_hygiene.hidden(value))["total"]}
    if concealed:
        # A separate key: a screen shows a finding of an unknown status as a match with a source.
        report["hidden_characters"] = concealed
    if run and run.knowledge.get("workflow") in ("diamond-v1", "dynamic-v1"):
        report["workflow"] = {"template": run.knowledge["workflow"], "revision": run.knowledge["workflow_revision"]}
        if run.knowledge["workflow"] == "dynamic-v1":
            report["workflow"]["plan_digest"] = run.checkpoints[0]["output"]["plan_digest"]
    if run and any(step.get("quality", {}).get("role_qa", {}).get("scope") == "node_checkpoint" for step in run.checkpoints):
        # Free-form editor text has its own assessment. Original node findings stay on the run.
        report["scope"] = "delivery_revision"
    from . import c3_content_evidence
    if c3_content_evidence.marketing_run(run):
        report["content_evidence"] = c3_content_evidence.assess_document(doc, run, report["content_digest"])
        from . import c3_assets
        if run.knowledge["registry"]["workflow"] in c3_assets.ROLES:
            report["marketing_studio_available"] = True
    doc.qa_evidence = report
    db.add(AuditEvent(tenant_id=doc.tenant_id, user_id=actor, subject_id=doc.id, event="deliverable.qa_evaluated", details=report))
    return report
