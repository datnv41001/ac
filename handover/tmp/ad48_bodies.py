"""Rebuild the exact request bodies of the saved AD-35 calls and prove each one against the digest the journey recorded. Read-only.

The journey saved ``messages`` and two digests per call but not the response schema. The schema is rebuilt with the
application's own ``schema_properties`` and the run's sources, read from the lab database with a read-only connection.

Usage: ad48_bodies.py <evidence folder of AD-35> <out folder>   (needs AMC_MIGRATION_DSN in the environment; it is never printed)
"""
import hashlib
import json
import os
import sys
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parent))
from app import c3_assets, c3_releases, c3_skill_library  # noqa: E402

folder, out = Path(sys.argv[1]), Path(sys.argv[2])
(out / "bodies").mkdir(parents=True, exist_ok=True)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


rows, rebuilt = [], {}
with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    conn.read_only = True
    conn.execute("SET default_transaction_read_only = on")
    for path in sorted(folder.glob("run-*.json")):
        run = json.loads(path.read_text(encoding="utf-8"))
        if not run.get("run") or not run["attempts"]:
            continue
        knowledge = conn.execute("SELECT knowledge FROM public.workforce_runs WHERE id=%s", (run["run"]["id"],)).fetchone()[0]
        for attempt in run["attempts"]:
            stage = attempt["skill"].rsplit("_", 1)[-1]
            props = c3_skill_library.schema_properties(stage)
            if stage != "director":
                sources = list(knowledge["sources"])
                props["source_ids"] = {"type": "array", "minItems": 1, "maxItems": min(4, len(sources)), "items": {"type": "string", "enum": sources}}
            schema = {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}
            body = {"model": "amc-local", "temperature": 0, "max_tokens": 640, "messages": attempt["messages"],
                    "response_format": {"type": "json_schema", "json_schema": {"name": attempt["skill"], "strict": True, "schema": schema}}}
            if stage == "director":
                # The v2 task envelope lists the assignments (c3_releases.constrain_director_assignments). The saved system
                # message already carries its last sentence, so only the schema is constrained here.
                for field, role in zip(c3_skill_library.ASSIGNMENTS, c3_assets.ROLES[knowledge["registry"]["workflow"]], strict=True):
                    props[field] = {"type": "string", "enum": list(c3_releases.DIRECTOR_ASSIGNMENTS[role])}
            match = digest(body) == attempt["request_digest"]
            rows.append({"file": path.name, "case": run["case"]["id"], "number": run["number"], "skill": attempt["skill"], "input_digest": attempt["input_digest"],
                         "request_digest": attempt["request_digest"], "rebuilt_digest_matches": match})
            if match:
                key = f"{run['case']['id']}-{stage}-{run['number']}"
                rebuilt[key] = {"key": key, "case": run["case"]["id"], "number": run["number"], "skill": attempt["skill"], "model_facts": run["model"],
                                "body": body, "sent": {**body, "seed": 42},  # the gateway adds a fixed seed for the local provider
                                "input_digest": attempt["input_digest"], "request_digest": attempt["request_digest"], "saved_return": attempt["raw_output"],
                                "saved_seconds": attempt["seconds"], "input_tokens": attempt["input_tokens"], "output_tokens": attempt["output_tokens"]}
print("calls", len(rows), "| digests matched", sum(row["rebuilt_digest_matches"] for row in rows))
for row in rows:
    if not row["rebuilt_digest_matches"]:
        print("  NO MATCH", row["case"], row["number"], row["skill"])
(out / "bodies" / "rebuilt.json").write_text(json.dumps({"checks": rows, "bodies": list(rebuilt.values())}, ensure_ascii=False, indent=1), encoding="utf-8")
print("saved rebuilt bodies:", len(rebuilt), "| model facts of one run:", next(iter(rebuilt.values()))["model_facts"] if rebuilt else None)
