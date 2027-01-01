"""Benchmark the Strategy workflow on evaluation briefs: several first returns per brief, each kept as it came.

Continues browser_strategy_stability.py with briefs from tests/evaluation/c3 instead of the one fixture brief: the five frozen
WF-03 briefs and one holdout WF-03 brief per persona, built through the same business APIs as the approved-plan journey.
Each run gets its own copy of its brief, and the requests sent to the model are hashed to show how far the inputs agree.
Nothing is rerun for a better result. The test is a measuring instrument: green means the measurement is sound; the
measured numbers are in the summary files and in benchmark.json.

``AMC_BENCHMARK_CACHE`` names the state of the model server the calls are made in (AD-48): ``off`` asks the server not to
reuse its prompt cache, ``default`` leaves it as the application leaves it. With either value the journey makes the gateway's
call itself, so the server's own account of each call is kept next to the return. Unset, the application's call is used as
before. Two states are two measurements and belong in two evidence folders.
"""
import json
import os
from dataclasses import replace
from pathlib import Path
from time import monotonic
from uuid import uuid4

import pytest
from agency_fixtures import account, create
from app import c3_assets
from app.workforce_gateway import GatewayError, infer
from browser_strategy_model_return import RUN, PlanLab, model_facts
from strategy_measurement import drive, output_values
from browser_strategy_provenance import commission_path, production, save, studio
from campaign_planner_fixtures import prepare_inputs
from holdout_brief import brief_case
from knowledge_fixtures import accepted
from scripts.model_replay import gateway_payload, send, server_state
from scripts.strategy_stability import aggregate, summarise

ROOT = Path(__file__).resolve().parents[1]
GROUPS = ("research", "strategy", "measurement")
BRIEF = ("id", "revision", "digest", "objective", "target_outcome", "duration_days")
FROZEN = ("v2-01", "v2-03", "v2-05", "v2-07", "v2-09")
HOLDOUT = ("seller-01", "materials-01", "service-01", "inhouse-01", "agency-01")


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
        snapshots, _ = prepare_inputs(api, owner, recipient, client_row["id"], brand["id"], campaign["id"], case, workflows=(c3_assets.RESEARCH,), fact_list=case["facts"])
        facts["projection"] = [{key: fact.get(key) for key in ("id", "category", "wording", "qualifiers")} for fact in snapshots[0]["projection"]["facts"]]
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


def gate(folder, ids):
    """What the holdout re-measurement of AD-46 asks of each brief: one input version per role, and facts numbered as the brief lists them."""
    out = {}
    for key in ids:
        runs = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(folder.glob(f"run-{key}-*.json"))]
        saved = folder / f"summary-{key}.json"
        summary = json.loads(saved.read_text(encoding="utf-8")) if saved.exists() else summarise(runs)
        expected = [run["projection"] for run in runs]
        out[key] = {
            "runs": len(runs),
            "one_input_version": summary["agreement"]["same_input_in_every_run"],
            "identical_returns": summary["agreement"]["identical_returns"],
            "facts_numbered_as_listed": bool(runs) and all(
                [(fact["id"], fact["category"]) for fact in projection] == [("F1", "description"), ("F2", "price")] for projection in expected),
            "fact_wordings": sorted({fact["wording"] for projection in expected for fact in projection if fact["id"] == "F1"}),
        }
    return {"briefs": out, "passed": bool(out) and all(part["one_input_version"] and part["identical_returns"] and part["facts_numbered_as_listed"] for part in out.values())}


@pytest.mark.skipif(not os.getenv("AMC_LOCAL_MODEL_URL") or not os.getenv("AMC_BENCHMARK_EVIDENCE"),
                    reason="needs the pinned local model at AMC_LOCAL_MODEL_URL and a folder at AMC_BENCHMARK_EVIDENCE")
@pytest.mark.parametrize("api", ["postgres"], indirect=True)
def test_strategy_workflow_is_benchmarked_on_evaluation_briefs(api):
    url, model = model_facts()
    folder = Path(os.environ["AMC_BENCHMARK_EVIDENCE"])
    chosen = os.environ.get("AMC_BENCHMARK_CASES", "").split(",")
    first, last = (int(part) for part in os.environ.get("AMC_BENCHMARK_RUNS", "1-3").split("-"))
    cache = os.environ.get("AMC_BENCHMARK_CACHE", "")
    assert cache in ("", "default", "off"), cache
    call = infer if not cache else lambda config, body: call_server(config, body, no_cache=cache == "off")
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
        if cache == "off":
            # In this state the server must have evaluated every prompt in full; a call served from its cache would not measure this state.
            for attempt in run["attempts"]:
                if attempt.get("reported"):
                    server = attempt.get("server") or {}
                    assert server.get("cached_tokens") == 0 and server.get("prompt_n") == server.get("prompt_tokens"), (path.name, server)
    summaries = {path.stem[len("summary-"):]: json.loads(path.read_text(encoding="utf-8")) for path in sorted(folder.glob("summary-*.json"))}
    # A brief that never reached the model is reported on its own: it says nothing about the model.
    not_admitted = []
    for key, summary in summaries.items():
        if not summary["attempts"]:
            first = sorted(folder.glob(f"run-{key}-*.json"))[0]
            not_admitted.append({"id": key, "error": json.loads(first.read_text(encoding="utf-8")).get("error")})
    save(folder, "benchmark.json", aggregate([summary for summary in summaries.values() if summary["attempts"]]) | {"not_admitted": not_admitted, "refused_this_time": sorted(set(refused))})
    if os.environ.get("AMC_BENCHMARK_GATE"):
        save(folder, "gate.json", gate(folder, os.environ["AMC_BENCHMARK_GATE"].split(",")))
