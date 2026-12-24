"""Run 60 debug helper, not part of the repo: print the knowledge sources and the top-level keys of each request the
registry-bound path sends for a brief with a hostile source. Read-only for the product code."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.environ["AMC_PROBE_REPO"], "tests"))
import pool_lab  # noqa: E402
from app.main import app  # noqa: E402
from pool_lab import Lab, lab_client  # noqa: E402
from test_dynamic_plan import node  # noqa: E402
from test_registry import policy, registry_brief  # noqa: E402
from test_research_page_injection_authority import HOSTILE  # noqa: E402
from test_workforce import call_model  # noqa: E402


@pytest.fixture
def pool():
    with lab_client(app) as api:
        lab = Lab(api, os.environ["AMC_MIGRATION_DSN"], workflow="dynamic-v1")
        try:
            yield lab
        finally:
            lab.close()


def test_debug(pool, monkeypatch):
    pool.owner.execute("update workforce_runs set ready_at=now()+interval '1 day' where id=any(%s)", (pool.runs,))
    policy(pool, "activate").raise_for_status()
    bodies = []

    def model(config, body):
        bodies.append(body)
        if body["response_format"]["json_schema"]["name"] == "planner":
            return [{"nodes": [node("copy", "content"), node("meta", "seo", ["copy"])]}, 100, 30]
        reply = call_model(config, body)
        return {key: value for key, value in reply[0].items() if key != "text"}, *reply[1:]

    path, terms = registry_brief(pool, sources=HOSTILE["sources"])
    monkeypatch.setattr(pool_lab, "call_model", model)
    rid = pool.api.post(path, headers=pool.x["headers"], json=terms).json()["id"]
    report = pool.api.get(pool.cases[0][0] + "/workforce/runs/" + rid, headers=pool.x["headers"]).json()
    lines = ["after the start: %s" % json.dumps({key: report.get(key) for key in ("state", "ready_at", "last_error", "reserved_microusd", "budget_microusd")}, default=str)]
    lines.append("report keys: %s" % sorted(report))
    lines.append("consume x3: %s" % [pool.consume() for _ in range(3)])
    lines.append("dispatch: %s" % pool.dispatch())
    lines.append("takes: %s" % [type(job.take()).__name__ for job in pool.workers])
    lines.append("db row: %s" % (pool.owner.execute("select state,ready_at::text,reserved_microusd,budget_microusd from workforce_runs where id=%s", (rid,)).fetchone(),))
    lines.append("dag nodes: %s" % pool.owner.execute("select node_id,skill_type,ready_at::text from amc_ops.dag_nodes where run=%s", (rid,)).fetchall())
    lines.append("bodies: %d" % len(bodies))
    for body in bodies:
        context = json.loads(body["messages"][1]["content"])
        knowledge = context.get("knowledge", {})
        lines.append("name=%s | body keys=%s | context keys=%s | knowledge keys=%s" % (body["response_format"]["json_schema"]["name"], sorted(body), sorted(context), sorted(knowledge)))
        lines.append("sources=%s" % json.dumps(knowledge.get("sources"), ensure_ascii=False))
        lines.append("system[:200]=%s" % body["messages"][0]["content"][:200])
    with open(os.environ["AMC_PROBE_TRACE"], "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
