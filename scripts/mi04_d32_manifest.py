"""Opt-in adapter for disposable SQLite. Each read opens a fresh session and current workspace."""

from types import SimpleNamespace
from fastapi import HTTPException

from app import c3_projection, c3_strategy_handoff
from app.business_workspace import Workspace
from app.models import User
from app.workforce_models import WorkforceBrief
from scripts import mi04_d32 as shadow, wf03_decision_candidate as knowledge


def reader(sessions, scope, manifest, digest, brief_id):
    # The caller supplies the authenticated scope, independent of the proposal.
    scope = shadow.Scope.model_validate(scope).model_dump()

    def read():
        with sessions() as db:
            engine = db.get_bind()
            if engine.dialect.name != "sqlite" or engine.url.database not in (":memory:", None, ""):
                raise shadow.AccessDenied("snapshot unavailable")
            actor = db.get(User, scope["actor"])
            if actor is None:
                raise shadow.AccessDenied("snapshot unavailable")
            try:
                path = {k + "_id": scope[k] for k in ("tenant", "client", "brand")}
                ws = Workspace(SimpleNamespace(path_params=path), actor, db, write=False)
                brief = db.get(WorkforceBrief, brief_id)
                if brief is None:
                    raise shadow.AccessDenied("snapshot unavailable")
                sheet = knowledge.from_manifest(ws, manifest, digest, brief)
                _, proj = c3_projection.recheck(
                    c3_projection.store(ws, False), ws, manifest, digest, c3_projection.TASK_RESEARCH, brief, "queue", lock_target=False
                )
                release = c3_strategy_handoff.brief_release(proj)
                if proj["locale"] != "vi-VN" or release["digest"] != sheet["brief_digest"]:
                    raise shadow.AccessDenied("snapshot unavailable")
            except HTTPException:
                raise shadow.AccessDenied("snapshot unavailable") from None
            sources = []
            terms = []
            for claim in sheet["claims"]:
                sources.append(
                    dict(
                        handle=claim["handle"],
                        text=claim["wording"],
                        episode=None,
                        lines=claim["complete_lines"],
                        qualifier=claim["qualifiers"],
                        **{k: claim["source"][k] for k in ("source_revision", "claim_revision", "source_digest")},
                    )
                )
                # Verified priced assertions supply commercial terms. All other constraints
                # remain visible on their signed source records; no episode ID is inferred.
                if any(line.startswith("Giá tham khảo:") for line in claim["complete_lines"]):
                    terms.extend(claim["complete_lines"])
            return dict(
                version=shadow.VERSION,
                scope=scope.copy(),
                manifest=manifest,
                manifest_digest=digest,
                brief_digest=release["digest"],
                buyer=proj["audience"],
                objective=proj["objective"],
                cta=[release["fields"]["cta"], *release["fields"]["requirements"]],
                terms=terms,
                measurement=sheet["measurement"],
                handoff=sheet["handoff"],
                sources=sources,
            )

    return read
