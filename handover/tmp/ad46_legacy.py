"""Read-only: manifests stored in the lab database are still read in the order they were numbered.

Usage, from the repository root with the lab environment loaded: ad46_legacy.py <repo> <out json>
A manifest without ``claim_order`` was prepared before listed order applied; its facts must still be numbered by
revision id and ``chain()`` must pair every fact handle with a claim of the same wording. Prints counts only.
"""

import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(sys.argv[1])
sys.path.insert(0, str(ROOT))

from fastapi import HTTPException  # noqa: E402
from sqlalchemy import select, text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app import c3_projection  # noqa: E402
from app.c3_evidence_review import chain  # noqa: E402
from app.knowledge_models import KnowledgeRevision, KnowledgeSnapshot  # noqa: E402

out = {"manifests": 0, "current": 0, "legacy": 0, "legacy_numbered_by_revision_id": 0, "current_numbered_as_listed": 0,
       "chain_pairs_fact_with_claim_of_same_wording": 0, "problems": []}
url = os.environ["AMC_MIGRATION_DSN"]
engine = __import__("sqlalchemy").create_engine(url if "+" in url.split("://", 1)[0] else url.replace("://", "+psycopg://", 1))
with Session(engine) as session:
    session.execute(text("SET default_transaction_read_only = on"))  # the same guard as scripts/provenance_chain.py
    session.execute(text("SET TRANSACTION READ ONLY"))
    store = SimpleNamespace(get=lambda model, id_: session.get(model, id_))
    wording = lambda rid: session.get(KnowledgeRevision, rid).data["assertion"]["wording"]  # noqa: E731
    for snap in session.scalars(select(KnowledgeSnapshot).order_by(KnowledgeSnapshot.id)):
        payload = json.loads(snap.canonical)
        if "options" not in payload or "projection" not in payload or not payload["options"].get("claims"):
            continue
        out["manifests"] += 1
        numbered = c3_projection.numbered_claims(payload)
        facts = [fact["wording"] for fact in payload["projection"]["facts"]]
        legacy = payload.get("claim_order") != "listed"
        out["legacy" if legacy else "current"] += 1
        if facts != [wording(rid) for rid in numbered]:
            out["problems"].append({"manifest": snap.id, "problem": "facts are not in the order the reader assumes"})
            continue
        out["legacy_numbered_by_revision_id" if legacy else "current_numbered_as_listed"] += 1
        try:
            result = chain(store, payload)
        except HTTPException as exc:
            out["problems"].append({"manifest": snap.id, "problem": f"chain refused: {exc.status_code} {exc.detail}"})
            continue
        handles = [(key, entry) for key, entry in result.items() if key.startswith("F")]
        if all(wording(entry["claim_revision"]) == entry["statement"] for _, entry in handles) and len(handles) == len(facts):
            out["chain_pairs_fact_with_claim_of_same_wording"] += 1
        else:
            out["problems"].append({"manifest": snap.id, "problem": "chain paired a fact with another claim"})
Path(sys.argv[2]).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in out.items() if k != "problems"}, ensure_ascii=False), "| problems:", len(out["problems"]))
