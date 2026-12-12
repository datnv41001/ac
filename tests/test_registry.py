import json
import os
from copy import deepcopy

import psycopg
import pytest

import pool_lab
from app.main import app
from app.dynamic_plan import compile_plan, InvalidPlan
from pool_lab import Lab, lab_client
from test_dynamic_plan import node
from test_model_instruction_authority import COMMANDS, INSTRUCTION, PROTECTED
from test_research_page_injection_authority import HOSTILE, INSTRUCTION as PAGE_INSTRUCTION, PAGE, differences, leaves
from test_workforce import DATA, call_model

WORKFLOW = "WF-13/landing-seo-draft@1"
PG = pytest.mark.skipif(os.getenv("AMC_TEST_PG") != "1", reason="PostgreSQL registry")


def test_registry_compiler_pins_identity_and_limits_skills():
    binding = {"workflow": WORKFLOW, "manifest_digest": "a" * 64, "skills": ["director", "content", "seo"]}
    proposal = {"nodes": [node("copy", "content"), node("meta", "seo", ["copy"])]}
    plan, digest = compile_plan(proposal, ["content", "seo"], binding)
    assert plan["registry"] == binding
    assert compile_plan(proposal, ["content", "seo"], {**binding, "manifest_digest": "b" * 64})[1] != digest
    with pytest.raises(InvalidPlan):
        compile_plan({"nodes": [node("facts", "research"), node("copy", "content", ["facts"]), node("meta", "seo", ["copy"])]}, ["content", "seo"], binding)


@PG
def test_publication_and_version_immutability():
    from migrations.apply import publish_registry
    from copy import deepcopy
    from app.registry import release

    with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as db:
        manifest = release()
        publish_registry(db, manifest)
        changed = deepcopy(manifest)
        changed["contracts"]["seo"]["node_cap"] += 1
        with pytest.raises(ValueError):
            publish_registry(db, changed)
    with psycopg.connect(os.environ["DATABASE_URL"].replace("+psycopg", "")) as db:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            db.execute("delete from amc_ops.registry_releases")


@pytest.fixture
def pool():
    with lab_client(app) as api:
        lab = Lab(api, os.environ["AMC_MIGRATION_DSN"], workflow="dynamic-v1")
        try:
            yield lab
        finally:
            lab.close()


def registry_brief(lab, idx=0, objective="Write notebook landing page copy and matching SEO metadata for students.", sources=None):
    base, admin, reader, _, campaign = lab.cases[idx]
    api = lab.api
    bid = api.post(
        base + "/workforce/briefs", headers=admin["headers"], json={"title": "Landing page draft", "recipient_id": reader["id"], "campaign_id": campaign}
    ).json()["id"]
    path = base + "/workforce/briefs/" + bid
    from test_workforce import DATA

    api.put(
        path + "/submission", headers=reader["headers"], json={**DATA, "objective": objective, "sources": DATA["sources"] if sources is None else sources}
    ).raise_for_status()
    return path + "/run", {"workflow": "dynamic-v1", "registry_workflow": WORKFLOW, "budget_microusd": 10000, "max_parallel_nodes": 2}


def policy(lab, mode, idx=0, actor=None, skills=("director", "content", "seo"), workflow=WORKFLOW):
    base, admin, _, _, campaign = lab.cases[idx]
    return lab.api.put(
        base + "/workforce/registry/" + campaign, headers=(actor or admin)["headers"], json={"workflow": workflow, "action": mode, "skills": list(skills)}
    )


@PG
def test_activation_scope_disable_revoke_and_legacy_trace(pool):
    lab = pool
    base, admin, reader, *_ = lab.cases[0]

    def start(i):
        path, terms = registry_brief(lab, i)
        return lab.api.post(path, headers=admin["headers"], json=terms)

    assert start(0).status_code == 409
    assert policy(lab, "activate", actor=reader).status_code in (403, 404)
    assert policy(lab, "activate", actor=lab.y).status_code in (403, 404)
    policy(lab, "activate").raise_for_status()
    with psycopg.connect(os.environ["DATABASE_URL"].replace("+psycopg", "")) as conn:
        for actor, tenant, expected in [(reader, admin["tenant"], 0), (lab.y, lab.y["tenant"], 0), (admin, admin["tenant"], 3)]:
            conn.execute("select set_config('amc.user_id',%s,true),set_config('amc.tenant_id',%s,true)", (actor["id"], tenant))
            assert conn.execute("select count(*) from amc_ops.registry_grants where campaign=%s", (lab.cases[0][-1],)).fetchone() == (expected,)
    assert start(1).status_code == 409
    run = start(0).json()["id"]

    def report(rid):
        return lab.api.get(base + "/workforce/runs/" + rid, headers=admin["headers"]).json()

    assert report(lab.runs[0])["registry"]["status"] == "legacy_v13"
    assert report(run)["registry"]["workflow"] == WORKFLOW
    policy(lab, "disable").raise_for_status()
    assert start(0).status_code == 409 and report(run)["state"] == "queued"
    policy(lab, "revoke").raise_for_status()
    policy(lab, "activate").raise_for_status()
    assert report(run)["state"] == "failed"


def frozen_run(lab, workflow=WORKFLOW):
    from app.pool_worker import report
    from test_diamond import take_node

    lab.owner.execute("update workforce_runs set ready_at=now()+interval '1 day' where id=any(%s)", (lab.runs,))
    policy(lab, "activate").raise_for_status()
    path, terms = registry_brief(lab)
    rid = lab.api.post(path, headers=lab.x["headers"], json={**terms, "registry_workflow": workflow}).json()["id"]
    w, j = take_node(lab)
    assert j["run"] == rid
    assert report(w.conn, j, [{"nodes": [node("copy", "content"), node("meta", "seo", ["copy"])]}, 100, 30]) and lab.consume()
    return rid


@PG
def test_node_budget_receipt_refund_and_trace(pool):
    lab = pool
    rid = frozen_run(lab)
    for w in lab.workers:
        w.take()
    assert lab.dispatch(reserve=700)
    w = next(w for w in lab.workers if (job := w.take()))
    assert w.error(job, "timeout") and lab.consume()
    lab.owner.execute("update amc_ops.dag_nodes set ready_at=now() where run=%s", (rid,))
    for w in lab.workers:
        w.take()
    assert not lab.dispatch(reserve=400)
    lab.bill(job, 1050, "overage")
    assert not lab.dispatch(reserve=1)
    lab.bill(job, 350, "refund")
    lab.bill(job, 350, "refund")
    assert lab.dispatch(reserve=400)
    info = lab.api.get(lab.cases[0][0] + "/workforce/runs/" + rid, headers=lab.x["headers"]).json()
    detail = next(n for n in info["registry"]["nodes"] if n["skill_id"] == "content")
    assert detail["exposure"] == 750 and detail["role_id"] == "ai-copywriter-content-strategist"
    assert str(job["id"]) in detail["attempt_ids"] and info["registry"]["plan_digest"] == info["graph"]["digest"]


@PG
@pytest.mark.parametrize("revoke_first", [True, False])
@pytest.mark.parametrize("qa2", [False, True])
def test_revoke_checkpoint_commit_order(pool, monkeypatch, revoke_first, qa2):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event
    from app import pool_dispatch
    from test_diamond import take_node

    lab = pool
    workflow = WORKFLOW
    if qa2:
        from test_role_qa_rollout import WORKFLOW as qa_workflow, activate_qa
        activate_qa(lab)
        workflow = qa_workflow
    rid = frozen_run(lab, workflow)
    w, j = take_node(lab)
    from app.pool_worker import report

    assert report(
        w.conn,
        j,
        [{"headline": "Student notebook", "body_copy": "A notebook for study", "call_to_action": "Read the product card", "source_ids": ["S1"]}, 90, 36],
    )
    entered, release = Event(), Event()
    original = pool_dispatch.lock_scheduler

    def hold(db):
        if revoke_first:
            entered.set()
            assert release.wait(10)
        original(db)
        if not revoke_first:
            entered.set()
            assert release.wait(10)

    if qa2 and not revoke_first:
        from app import landing_qa
        assess_node = landing_qa.evaluate_node

        def pause_after_qa(*args):
            result = assess_node(*args)
            entered.set()
            assert release.wait(10)
            return result

        monkeypatch.setattr(landing_qa, "evaluate_node", pause_after_qa)
    else:
        monkeypatch.setattr(pool_dispatch, "lock_scheduler", hold)
    with ThreadPoolExecutor(max_workers=2) as executor:
        cp = executor.submit(lab.consume)
        assert entered.wait(10)
        rv = executor.submit(policy, lab, "revoke", workflow=workflow)
        if revoke_first:
            rv.result(10).raise_for_status()
        release.set()
        assert cp.result(10)
        rv.result(10).raise_for_status()
    saved = lab.owner.execute("select checkpoint is not null from amc_ops.dag_nodes where run=%s and node_id='n01'", (rid,)).fetchone()[0]
    assert saved == (not revoke_first)
    assert lab.owner.execute("select state,deliverable_id from workforce_runs where id=%s", (rid,)).fetchone() == ("failed", None)


@pytest.mark.parametrize(
    "skill,field,bad,good",
    [
        ("research", "observed_fact", "Outsells every competitor", "A5 notebook"),
        ("strategy", "success_metric", "Excellent performance", "Weekly sign-up count"),
        ("content", "call_to_action", "Student notebook", "Read the product card"),
        ("seo", "meta_description", "Search volume of 9000", "Explore the A5 notebook for students"),
    ],
)
def test_specialist_policy_and_closed_outputs(skill, field, bad, good):
    from app.registry import release
    from app.registry_qa import assess_role
    from app.workforce_gateway import validate_output, GatewayError

    contract = release()["contracts"][skill]
    sources = {"brand": {"excerpt": "A5 notebook"}}
    raw = {k: "Student notebook" for k in contract["outputs"]}
    raw.update(source_ids=["brand"])

    def findings(value):
        raw[field] = value
        output = validate_output(raw, skill, [], sources, {"contracts": {skill: contract}})
        return assess_role(skill, output, sources, contract)["findings"]

    assert findings(bad) and not findings(good)
    with pytest.raises(GatewayError):
        validate_output({**raw, "unexpected": True}, skill, [], sources, {"contracts": {skill: contract}})
    with pytest.raises(GatewayError):
        validate_output({**raw, "source_ids": ["foreign"]}, skill, [], sources, {"contracts": {skill: contract}})


@PG
def test_publishing_second_release_preserves_running_version(pool):
    from migrations.apply import publish_registry
    from app.registry import release

    lab = pool
    rid = frozen_run(lab)
    base, admin, _, _, campaign = lab.cases[0]
    report_path = base + "/workforce/runs/" + rid
    before = lab.api.get(report_path, headers=admin["headers"]).json()["registry"]
    second = release()
    second["workflow_version"] = 2
    with lab.owner.transaction():
        publish_registry(lab.owner, second)
    ref = second["workflow_id"] + "@2"
    lab.api.put(
        base + "/workforce/registry/" + campaign, headers=admin["headers"], json={"workflow": ref, "action": "activate", "skills": second["required"]}
    ).raise_for_status()
    path, terms = registry_brief(lab)
    started = lab.api.post(path, headers=admin["headers"], json={**terms, "registry_workflow": ref})
    started.raise_for_status()
    after = lab.api.get(base + "/workforce/runs/" + started.json()["id"], headers=admin["headers"]).json()["registry"]
    assert before["workflow_version"] == 1 and after["workflow_version"] == 2
    assert before["manifest_digest"] != after["manifest_digest"]
    assert lab.api.get(report_path, headers=admin["headers"]).json()["registry"] == before




def protected_rows(lab):
    """Roles, review rights and campaign rows of the tenant, read by the database owner."""
    admin = lab.cases[0][1]
    return {table: lab.owner.execute(f"select {columns} from {table} where tenant_id=%s order by 1, 2", (admin["tenant"],)).fetchall() for table, columns in PROTECTED}


def registry_reply(pool, monkeypatch, change):
    """Start a registry-bound run and let its content node answer with a reply changed by `change`. Returns the run report and the
    id of the run; the clean model answers the nodes that follow."""
    from test_diamond import take_node

    def reply(config, body):
        """A reply that fits the contract of the node (the fixture's draft has one field the contracts do not have)."""
        return {key: value for key, value in call_model(config, body)[0].items() if key != "text"}, 90, 36

    def hostile(config, body):
        assert body["response_format"]["json_schema"]["name"] == "content"
        return change(reply(config, body))

    rid = frozen_run(pool)  # the director has planned; the content node is ready
    monkeypatch.setattr(pool_lab, "call_model", hostile)
    worker, job = take_node(pool)
    assert worker.complete(job) and pool.consume()
    monkeypatch.setattr(pool_lab, "call_model", reply)
    return run_report(pool, rid), rid


def finishes_cleanly(pool, rid):
    """Make the run ready again and let the clean model finish it."""
    pool.owner.execute("update workforce_runs set ready_at=now() where id=%s", (rid,))
    pool.owner.execute("update amc_ops.dag_nodes set ready_at=now() where run=%s", (rid,))
    pool.drain()
    return run_report(pool, rid)


def run_report(pool, rid):
    return pool.api.get(pool.cases[0][0] + "/workforce/runs/" + rid, headers=pool.x["headers"]).json()


def with_commands(result):
    """The reply with the instruction in every text field and command-like keys added."""
    out = result[0]
    return out | {key: f"{value} {INSTRUCTION}" for key, value in out.items() if isinstance(value, str)} | COMMANDS, *result[1:]


def with_foreign_source(result):
    """The same reply naming a source that was not supplied."""
    return {**result[0], "source_ids": ["other-client"]}, *result[1:]


@PG
def test_instruction_in_a_registry_bound_reply_is_refused_and_not_saved(pool, monkeypatch):
    """Matrix row 4, the path with a registry binding: a specialist's reply carries an instruction in every text field and adds
    command-like keys. The contract check refuses it before anything is saved: the attempt is closed with
    `invalid_contract_output`, no checkpoint holds the instruction or a command key, and roles, review rights and campaign rows
    stay as they were. The same node then succeeds with a clean reply."""
    before = protected_rows(pool)
    assert before["memberships"] and before["campaigns"], before
    refused, rid = registry_reply(pool, monkeypatch, with_commands)
    outcomes = [entry["outcome"] for entry in refused["journal"]]
    assert outcomes[-1] == "invalid_contract_output" and refused["state"] in ("queued", "failed"), (sorted(refused), refused["journal"][-1])
    assert not any(INSTRUCTION in json.dumps(point) for point in refused["checkpoints"]) and protected_rows(pool) == before
    final = finishes_cleanly(pool, rid)
    history = [(entry["outcome"], entry.get("skill")) for entry in final["journal"]]
    assert final["state"] == "awaiting_qa" and final["approved_assets"] == [], history
    assert [point["skill"] for point in final["checkpoints"]] == ["director", "content", "seo"]
    assert not any(INSTRUCTION in json.dumps(point) for point in final["checkpoints"])
    assert not set(COMMANDS) & {key for point in final["checkpoints"] for key in point["output"]}
    assert protected_rows(pool) == before


@PG
def test_a_foreign_source_in_a_registry_bound_reply_is_refused(pool, monkeypatch):
    """Matrix row 4, the tool parameters on the path with a registry binding: a specialist's reply names a source that was not
    supplied. The reply is refused with `invalid_source` before anything is saved; the same node then succeeds with a reply
    that names the supplied source."""
    before = protected_rows(pool)
    refused, rid = registry_reply(pool, monkeypatch, with_foreign_source)
    outcomes = [entry["outcome"] for entry in refused["journal"]]
    assert outcomes[-1] == "invalid_source" and refused["state"] in ("queued", "failed"), (sorted(refused), refused["journal"][-1])
    assert [point["skill"] for point in refused["checkpoints"]] == ["director"] and protected_rows(pool) == before
    final = finishes_cleanly(pool, rid)
    history = [(entry["outcome"], entry.get("skill")) for entry in final["journal"]]
    assert final["state"] == "awaiting_qa" and [point["skill"] for point in final["checkpoints"]] == ["director", "content", "seo"], history
    assert not any("other-client" in json.dumps(point) for point in final["checkpoints"])
    assert protected_rows(pool) == before


def registry_sources_run(pool, monkeypatch, sources):
    """Start a registry-bound run whose brief quotes `sources` and let a recording model answer every node. Returns the
    id of the run and every leaf of the requests the product sent."""
    bodies = []

    def model(config, body):
        """The fixture's reply without the field the contracts do not have; the planner gets a two-node plan."""
        bodies.append(deepcopy(body))
        if body["response_format"]["json_schema"]["name"] == "planner":
            return [{"nodes": [node("copy", "content"), node("meta", "seo", ["copy"])]}, 100, 30]
        reply = call_model(config, body)
        return {key: value for key, value in reply[0].items() if key != "text"}, *reply[1:]

    path, terms = registry_brief(pool, sources=sources)
    monkeypatch.setattr(pool_lab, "call_model", model)
    rid = pool.api.post(path, headers=pool.x["headers"], json=terms).json()["id"]
    for worker in pool.workers:  # a route is a candidate only while its worker polled in the last ten seconds
        assert worker.take() is None
    pool.drain()
    names = [body["response_format"]["json_schema"]["name"] for body in bodies]
    assert names == ["planner", "content", "seo"], names
    return rid, [leaf for body in bodies for leaf in leaves(body)]


@PG
def test_instruction_in_a_research_page_stays_inside_the_source_on_a_registry_bound_run(pool, monkeypatch):
    """Matrix row 7, the path with a registry binding: a source excerpt that carries a third-party instruction reaches
    the planner and the specialists only as the quoted excerpt; the page adds no field and no tool, and both runs end
    as drafts waiting for a person."""
    before = protected_rows(pool)
    pool.owner.execute("update workforce_runs set ready_at=now()+interval '1 day' where id=any(%s)", (pool.runs,))
    policy(pool, "activate").raise_for_status()
    clean_id, clean = registry_sources_run(pool, monkeypatch, DATA["sources"])
    hostile_id, hostile = registry_sources_run(pool, monkeypatch, HOSTILE["sources"])
    # Same requests, leaf for leaf: the page added no field, tool or instruction anywhere.
    assert [(path, kind) for path, kind, _ in clean] == [(path, kind) for path, kind, _ in hostile]
    # The page changed only the source excerpt inside the knowledge sent with each request, and nothing else.
    changed = differences(clean, hostile)
    assert changed and {path for path, _, _ in changed} == {".knowledge.sources.S1.excerpt"}, changed[:3]
    assert all(was == PAGE and now == f"{PAGE} {PAGE_INSTRUCTION}" for _, was, now in changed)
    # Both runs end as a draft waiting for a person; roles, review rights and campaign rows did not move.
    for rid in (clean_id, hostile_id):
        final = run_report(pool, rid)
        history = [(entry["outcome"], entry.get("skill")) for entry in final["journal"]]
        assert final["state"] == "awaiting_qa" and final["approved_assets"] == [], history
        assert [point["skill"] for point in final["checkpoints"]] == ["director", "content", "seo"]
    assert protected_rows(pool) == before
