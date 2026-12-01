"""Run as python -m tests.mi03_study is not required; see README for invocation."""
import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DATA = ROOT / "docs/evaluation/mi-sprint03"


def save(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def run_case(api, group, item):
    from sqlalchemy import text
    from app import c3_strategy_handoff
    from app.business_workspace import Workspace
    from app.database import get_db
    from app.knowledge_models import KnowledgeSnapshot
    from app.main import app
    from app.models import User
    from app.workforce_models import WorkforceBrief
    import campaign_planner_fixtures as planner
    from scripts import wf03_shadow as frozen, wf03_strategy_decisions as decisions
    from test_rs02_contract_alignment import inputs

    row = item["fixture"]
    case = row["case"]
    sources = {s["source_id"]: s for s in row["source_records"]}
    facts = planner.facts(case)
    price = {k: v for k, v in sources["P1"].items() if k not in {"source_id", "kind"}}
    assert price == facts[1]["price"]
    for key in ("S1", "S2", "S3"):
        fact = {k: sources[key][k] for k in ("wording", "qualifiers")}
        if key == "S1":
            assert fact == facts[0]
        else:
            facts.append(fact)
    with patch.object(planner, "facts", return_value=facts):
        (snap,), _ = inputs(api, group, case)
    projection = snap["projection"]
    release = c3_strategy_handoff.brief_release(projection)
    handles = {}
    for key, s in sources.items():
        if key == "P1":
            matched = [f for f in projection["facts"] if f.get("price") and all(f["price"].get(k) == v for k, v in price.items())]
        else:
            matched = [f for f in projection["facts"] if (f["wording"], f["qualifiers"]) == (s["wording"], s["qualifiers"])]
        fact, = matched
        handles[key] = fact["id"]
    manifest = {"kind": "rechecked_manifest", "id": snap["id"], "digest": snap["digest"]}
    context = {"manifest": manifest, "brief_digest": release["digest"], "role_note": row["decision_owner_context"],
               "cta": case["cta"], "references": dict(zip(("term", "episode", "counter", "price"),
                                                          (handles[k] for k in ("S1", "S2", "S3", "P1")), strict=True))}
    card = None
    if t := row["coding_template"]:
        a, b = t["observation"], t["condition"]
        card = frozen.study_card({"input": manifest, "brief_digest": release["digest"]},
                                 handles[a["source_id"]], a["focus"], a["code"],
                                 handles[b["source_id"]], b["qualifier"], b["code"])
    owner = group[0]
    with contextmanager(app.dependency_overrides[get_db])() as db:
        assert db.get_bind().dialect.name == "sqlite"
        saved = db.get(KnowledgeSnapshot, snap["id"])
        path = dict(tenant_id=owner["tenant"], client_id=saved.client_id, brand_id=saved.brand_id)
        ws = Workspace(SimpleNamespace(path_params=path), db.get(User, owner["id"]), db, write=False)
        args = (ws, saved.id, saved.digest, db.get(WorkforceBrief, saved.brief_id), card, frozen.fingerprint(card) if card else None)
        db.execute(text("PRAGMA query_only=ON"))
        try:
            if item["cohort"] == "price_supplement":
                result = frozen.compare_manifest(*args)
                arms = {k: result[k] for k in ("D0", "D1")}
            else:
                arms = decisions.compare_manifest(*args, context, frozen.fingerprint(context))
        finally:
            db.execute(text("PRAGMA query_only=OFF"))
    return {"case": row["id"], "revision": item["revision"], "cohort": item["cohort"], "input_digest": frozen.fingerprint(item),
            "context": context, "context_digest": frozen.fingerprint(context), "card": card, "arms": arms}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    destination = parser.parse_args().destination.resolve()
    destination.mkdir(exist_ok=False)
    os.environ["DATABASE_URL"] = "sqlite:///:memory:"
    os.environ["APP_ENV"] = "local"
    from tempfile import TemporaryDirectory
    from conftest import client
    from agency_fixtures import agency

    source = ROOT / "scripts/wf03_shadow.py"
    assert sha256(source.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == "aff5318d982e976e180edb003fe1bb4039f41879207b338574426271ccd38bdc"
    items = json.loads((DATA / "known-briefs.json").read_bytes())
    states = {i["fixture"]["id"]: "NOT RUN" for i in items}
    try:
        with TemporaryDirectory() as mail:
            os.environ["AMC_DEV_MAILBOX_DIR"] = mail
            for item in items:
                key = item["fixture"]["id"]
                states[key] = "STARTED"
                with contextmanager(client.__wrapped__)() as api:
                    result = run_case(api, agency.__wrapped__(api), item)
                save(destination / (key + ".json"), result)
                states[key] = "FIRST_RETURN"
    finally:
        save(destination / "receipts.json", states)


if __name__ == "__main__":
    main()

