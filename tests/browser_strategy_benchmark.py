"""Benchmark the Strategy workflow on evaluation briefs: several first returns per brief, each kept as it came.

Continues browser_strategy_stability.py with briefs from tests/evaluation/c3 instead of the one fixture brief: the five frozen
WF-03 briefs and one holdout WF-03 brief per persona, built through the same business APIs as the approved-plan journey.
Each run gets its own copy of its brief, and the requests sent to the model are hashed to show how far the inputs agree.
Nothing is rerun for a better result. The test is a measuring instrument: green means the measurement is sound; the
measured numbers are in the summary files and in benchmark.json.

``AMC_BENCHMARK_CACHE`` names the state of the model server the calls are made in (AD-48): ``off`` asks the server not to
reuse its prompt cache, ``default`` leaves it as the application leaves it. With either value the journey makes the gateway's
call itself, so the server's own account of each call is kept next to the return. Unset, the application's call is used as
before. ``server-off`` measures a server that was started without a prompt cache (AD-50): the call is the pool worker's own,
nothing is added to it, and the run fails if the server reused a single token. Two states are two measurements and belong in
two evidence folders.

A brief whose price is sold by "service" first takes the product's clarification step (AD-49): the unit its price card names is
proposed and approved by a second person. The run file keeps that step, and benchmark.json lists these briefs apart.

``AMC_BENCHMARK_REPLAY`` names a folder of recorded runs. The second test answers from them instead of the model and compares
the requests the application builds today with the recorded ones. It makes no model call.
"""
import json
import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from time import monotonic
from uuid import uuid4

import pytest
from agency_fixtures import account, create
from app import c3_assets, c3_studio
from app.workforce_gateway import GatewayError, infer
from browser_strategy_model_return import RUN, PlanLab, model_facts
from evaluation.c3.recovery_fixture import resolve_unit
from strategy_measurement import drive, output_values, product_call
from browser_strategy_provenance import commission_path, production, save, studio
from campaign_planner_fixtures import prepare_inputs
from holdout_brief import brief_case
from knowledge_fixtures import accepted
from scripts.model_replay import gateway_payload, send, server_state
from scripts.strategy_stability import aggregate, gate, summarise

ROOT = Path(__file__).resolve().parents[1]
GROUPS = ("research", "strategy", "measurement")
BRIEF = ("id", "revision", "digest", "objective", "target_outcome", "duration_days")
FROZEN = ("v2-01", "v2-03", "v2-05", "v2-07", "v2-09")
HOLDOUT = ("seller-01", "materials-01", "service-01", "inhouse-01", "agency-01")


@pytest.fixture(scope="module", autouse=True)
def released_strategy_workflow():
    """A new disposable database holds only the releases the lab publishes by default; this journey needs the released WF-03@3 as well."""
    if os.getenv("AMC_TEST_PG") and os.getenv("AMC_BENCHMARK_EVIDENCE"):
        database = os.environ["AMC_MIGRATION_DSN"].rsplit("/", 1)[1]
        assert database.startswith("amc_test"), database
        subprocess.run([sys.executable, "migrations/apply.py", "--publish-registry", "catalog/research-strategy-v3.json"], cwd=ROOT, check=True)


def briefs():
    """The ten WF-03 briefs of the benchmark in a fixed order: the frozen five, then one holdout brief per persona."""
    folder = ROOT / "tests" / "evaluation" / "c3"
    rows = [case for name in ("qualification-v2.json", "holdout-v1.json") for case in json.loads((folder / name).read_text(encoding="utf-8"))["cases"]]
    found = {case["id"]: case for case in rows}
    return [found[key] for key in (*FROZEN, *HOLDOUT)]


def call_server(config, body, no_cache=False):
    """The gateway's call to the local provider, made by the journey so the server's account of it is kept.

    Same request, same reading of the answer and same errors as ``workforce_gateway.infer``; ``no_cache`` adds the one
    flag that tells the server to evaluate the whole prompt (AD-48). The gateway itself is a frozen source and is not changed.
    """
    try:
        answer = send(config.url, gateway_payload(body, no_cache))
        choice = answer["choices"][0]
        metered = (None, answer["usage"]["prompt_tokens"], answer["usage"]["completion_tokens"])
        if choice["finish_reason"] != "stop":
            raise GatewayError("incomplete_output", metered)
        try:
            output = json.loads(choice["message"]["content"])
        except (ValueError, TypeError):
            raise GatewayError("provider_or_format", metered) from None
        return output, metered[1], metered[2], server_state(answer)
    except GatewayError:
        raise
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        raise GatewayError("provider_or_format") from None


def one_return(api, url, model, source, number, folder, call=infer, cache=""):
    """One commissioned run on a fresh copy of one brief; its facts are saved whether or not the run completed."""
    case = brief_case(source)
    facts = {"number": number, "case": {key: source[key] for key in ("id", "persona", "workflow")} | {"buyer_action": case["buyer_action"], "cache": cache or "application call"},
             "model": model, "attempts": []}
    started, lab = monotonic(), None
    try:
        owner, author, recipient = [account(api, name) for name in ("BenchStudio", "BienTap", "NguoiGiao")]
        base = "/api/tenants/" + owner["tenant"]
        client_row, brand = studio(api, base, owner, author, recipient, source["company"])
        campaign = create(api, base + "/campaigns", owner, {"brand_id": brand["id"], "name": "Benchmark " + source["id"], "objective": source["objective"], "brief": source["objective"]})
        release = json.loads((ROOT / "catalog" / "research-strategy-v3.json").read_text(encoding="utf-8"))
        accepted(api.put(base + "/operations/budget", headers=owner["headers"], json={"capacity": 2, "ceiling": 100_000, "enabled": True}))
        accepted(api.put(base + "/workforce/registry/" + campaign["id"], headers=owner["headers"], json={"action": "activate", "workflow": c3_assets.RESEARCH, "skills": release["required"]}))

        def state_the_unit(prepared):
            facts["clarification"] = resolve_unit(api, source, owner, prepared)
            return facts["clarification"].pop("selection")

        vague = case["facts"][1]["price"]["unit"] == "service"
        snapshots, _ = prepare_inputs(api, owner, recipient, client_row["id"], brand["id"], campaign["id"], case, workflows=(c3_assets.RESEARCH,), fact_list=case["facts"],
                                      before_manifest=state_the_unit if vague else None)
        facts["projection"] = [{key: fact.get(key) for key in ("id", "category", "wording", "qualifiers")} for fact in snapshots[0]["projection"]["facts"]]
        # What the Studio writes for this brief with no model at all, judged by the same check as the model's draft.
        template = c3_studio.compose(c3_assets.RESEARCH, snapshots[0]["projection"])
        facts["baseline"] = {"groups": template, "quality_issues": c3_studio.quality_issues(c3_assets.RESEARCH, template, snapshots[0]["projection"])}
        root = base + "/campaigns/" + campaign["id"] + "/engine"
        plan = create(api, root + "/plans", owner, {"expected_revision": 0, "key": uuid4().hex, "duration_days": 14, "budget_vnd": 50000, "target_outcome": case["kpi"],
                                                    "manifest_ids": [snapshots[0]["id"]]})
        accepted(api.post(root + "/plans/" + plan["id"] + "/approve", headers=owner["headers"], json={"key": uuid4().hex, "expected_digest": plan["digest"]}))
        active = accepted(api.get(root + "/planner", headers=owner["headers"]))["active"]
        ref = active["manifests"]["strategy"]
        facts["brief"] = {key: active[key] for key in BRIEF} | {"brief_id": ref["brief_id"], "manifest_digest": ref["digest"]}
        lab = PlanLab(api, os.environ["AMC_MIGRATION_DSN"], (owner["tenant"], client_row["id"], brand["id"], campaign["id"], author["id"]))
        lab.config = replace(lab.config, model=os.getenv("AMC_WORKFORCE_MODEL", "amc-local"), url=url)
        response = api.post(commission_path(base, campaign, active), headers=owner["headers"])
        facts["queue_http"] = response.status_code
        assert response.is_success, response.text()
        queued = response.json()
        lab.runs = [queued["id"]]
        drive(lab, queued["id"], facts["attempts"], call=call)
        run = next((item for item in production(api, owner, base, campaign, active)["runs"] if item["id"] == queued["id"]), None)
        facts["run"] = None if run is None else {key: run.get(key) for key in RUN} | {"commission": run.get("commission")}
        if run and run["deliverable_id"]:
            path = base + "/deliverables/" + run["deliverable_id"]
            document = accepted(api.get(path, headers=owner["headers"]))
            view = accepted(api.get(path + "/studio", headers=author["headers"]))
            body = document["content"]["client_preview"]
            facts["document"] = {"id": document["id"], "title": document["title"], "status": document["status"], "qa_revision": document["qa_revision"],
                                 "digest": document["qa_evidence"]["content_digest"]}
            facts["studio"] = {"quality_issues": view["quality_issues"], "groups": {group: view["groups"][group] for group in GROUPS}}
            facts["findings"] = [{key: row.get(key) for key in ("field", "outcome")} for row in view["findings"]]
            # What the product would pass untouched, and whether any model text reached the customer preview.
            facts["editorial_fields"] = sorted(f"{group}.{field}" for group in GROUPS for field in view["groups"][group]
                                               if view["groups"][group][field] == view["suggestions"][group][field])
            facts["staff_fields"] = sum(len(view["groups"][group]) for group in GROUPS)
            facts["model_values_in_preview"] = sorted({value for attempt in facts["attempts"] for value in output_values(attempt)
                                                       if isinstance(value, str) and value in body})
    except Exception as error:
        facts["error"] = f"{type(error).__name__}: {error}"
        raise
    finally:
        if lab is not None:
            lab.close()
        facts["runtime_s"] = round(monotonic() - started, 3)
        save(folder, f"run-{source['id']}-{number}.json", facts)
    return facts


def saved_gate(folder, ids):
    """The input gate of AD-46 on the runs saved in a folder."""
    parts = {}
    for key in ids:
        runs = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(folder.glob(f"run-{key}-*.json"))]
        parts[key] = summarise(runs), [run["projection"] for run in runs]
    return gate(parts)


@pytest.mark.skipif(not os.getenv("AMC_LOCAL_MODEL_URL") or not os.getenv("AMC_BENCHMARK_EVIDENCE"),
                    reason="needs the pinned local model at AMC_LOCAL_MODEL_URL and a folder at AMC_BENCHMARK_EVIDENCE")
@pytest.mark.parametrize("api", ["postgres"], indirect=True)
def test_strategy_workflow_is_benchmarked_on_evaluation_briefs(api):
    url, model = model_facts()
    folder = Path(os.environ["AMC_BENCHMARK_EVIDENCE"])
    chosen = os.environ.get("AMC_BENCHMARK_CASES", "").split(",")
    first, last = (int(part) for part in os.environ.get("AMC_BENCHMARK_RUNS", "1-3").split("-"))
    cache = os.environ.get("AMC_BENCHMARK_CACHE", "")
    assert cache in ("", "default", "off", "server-off"), cache
    call = infer if not cache else product_call if cache == "server-off" else lambda config, body: call_server(config, body, no_cache=cache == "off")
    refused = []
    for source in briefs():
        if chosen != [""] and source["id"] not in chosen:
            continue
        for number in range(first, last + 1):
            try:
                one_return(api, url, model, source, number, folder, call=call, cache=cache)
            except AssertionError as error:
                # A brief the product refuses before any model call is a measured outcome, not a broken instrument.
                if not str(error).startswith('{"detail"'):
                    raise
                refused.append(source["id"])
                break
        # The summary is computed from the files on disk, which is all a later reader has.
        runs = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(folder.glob(f"run-{source['id']}-*.json"))]
        save(folder, f"summary-{source['id']}.json", summarise(runs))
    # Measurement integrity, not the measured outcome: a completed run is bound to its own approved brief, and
    # every call carries the digests of what was sent to the model.
    for path in sorted(folder.glob("run-*.json")):
        run = json.loads(path.read_text(encoding="utf-8"))
        assert all(attempt.get("input_digest") and attempt.get("request_digest") for attempt in run["attempts"]), path.name
        if run.get("run") and run["run"].get("state") == "awaiting_qa":
            commission, brief = run["run"]["commission"], run["brief"]
            assert (commission["plan_id"], commission["revision"], commission["plan_digest"], commission["manifest_digest"]) == (
                brief["id"], brief["revision"], brief["digest"], brief["manifest_digest"]), path.name
        if cache in ("off", "server-off"):
            # In this state the server must have evaluated every prompt in full; a call served from its cache would not measure this state.
            for attempt in run["attempts"]:
                if attempt.get("reported"):
                    server = attempt.get("server") or {}
                    assert server.get("cached_tokens") == 0 and server.get("prompt_n") == server.get("prompt_tokens"), (path.name, server)
    summaries = {path.stem[len("summary-"):]: json.loads(path.read_text(encoding="utf-8")) for path in sorted(folder.glob("summary-*.json"))}
    # A brief that never reached the model is reported on its own: it says nothing about the model.
    not_admitted, clarified = [], []
    for key, summary in summaries.items():
        first = json.loads(sorted(folder.glob(f"run-{key}-*.json"))[0].read_text(encoding="utf-8"))
        if not summary["attempts"]:
            not_admitted.append({"id": key, "error": first.get("error")})
        if first.get("clarification"):
            clarified.append({"id": key} | {field: first["clarification"][field] for field in ("unit_before", "unit_confirmed", "source_excerpt")})
    save(folder, "benchmark.json", aggregate([summary for summary in summaries.values() if summary["attempts"]]) | {
        "not_admitted": not_admitted, "needed_clarification": clarified, "refused_this_time": sorted(set(refused))})
    if os.environ.get("AMC_BENCHMARK_GATE"):
        save(folder, "gate.json", {"server_state": cache or "application call"} | saved_gate(folder, os.environ["AMC_BENCHMARK_GATE"].split(",")))


STAND_IN = {"service-01": "v2-05", "inhouse-01": "v2-07"}  # no recorded answers yet: the recorded brief of the same persona answers


@pytest.mark.skipif(not os.getenv("AMC_BENCHMARK_REPLAY") or not os.getenv("AMC_BENCHMARK_EVIDENCE"),
                    reason="needs recorded runs at AMC_BENCHMARK_REPLAY and a folder at AMC_BENCHMARK_EVIDENCE")
@pytest.mark.parametrize("api", ["postgres"], indirect=True)
def test_the_application_still_builds_the_recorded_requests(api):
    """Recorded answers stand in for the model, so a difference comes from the application and not from the model."""
    recorded, folder = Path(os.environ["AMC_BENCHMARK_REPLAY"]), Path(os.environ["AMC_BENCHMARK_EVIDENCE"])
    rows = {}
    for source in briefs():
        key = source["id"]
        past = json.loads((recorded / f"run-{STAND_IN.get(key, key)}-1.json").read_text(encoding="utf-8"))["attempts"]
        left = list(past)

        def answer(config, body):
            entry = left.pop(0)
            assert entry["skill"] == body["response_format"]["json_schema"]["name"]
            return entry["raw_output"], entry["input_tokens"], entry["output_tokens"]

        facts = one_return(api, "http://127.0.0.1:9/v1", {"provider": "recorded answers, no model"}, source, 1, folder, call=answer, cache="replay")
        rows[key] = {"answers_of": STAND_IN.get(key, key), "state": (facts["run"] or {}).get("state"), "calls": [
            {"skill": now["skill"], "same_request": now["request_digest"] == then["request_digest"], "same_input": now["input_digest"] == then["input_digest"],
             # The server writes the fields in the order of the request, so the recorded answer shows the order that was sent then.
             "same_order": now["field_order"]["status"] == "match"} for now, then in zip(facts["attempts"], past, strict=True)]}
    save(folder, "replay-check.json", rows)
    assert all(row["state"] == "awaiting_qa" for row in rows.values()), rows
    assert all(call["same_request"] and call["same_order"] for key, row in rows.items() if key not in STAND_IN for call in row["calls"]), rows
