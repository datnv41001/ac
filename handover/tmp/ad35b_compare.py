"""Compare the benchmark briefs of AD-35 in two states of the model server: default (as measured at 20:56) and cache off
(22:15 for the three gate briefs, 23:01 for the five frozen briefs). No model call.

Also checks whether a return made with the cache off equals the return the direct replay of AD-48 got for the same request
with the cache off, which says whether that state gives the same return in another session and through the application path;
whether the benchmark's first default run stands in for the cache-off state; and whether every return lists its fields in the
order the application lists the schema's properties.

Usage: ad35b_compare.py <evidence AD-35> <evidence AD-48> <out comparison.json>
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

folder, replay_folder, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
cold = folder / "cold"
GATE = ("seller-01", "materials-01", "agency-01")
FROZEN = ("v2-01", "v2-03", "v2-05", "v2-07", "v2-09")
ROLES = ("c3_skills_director", "c3_skills_research", "c3_skills_strategy")
BRIEF_VIEW = ("runs", "completed", "input_versions", "one_input_version", "identical_returns", "returns_per_role", "needs_edit")
text_of = lambda value: json.dumps(value, sort_keys=True, ensure_ascii=False)  # noqa: E731
short = lambda text: hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]  # noqa: E402


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def jsonb_order(keys):
    """Object keys in the order PostgreSQL jsonb returns them to the application: shorter keys first, then by bytes."""
    return sorted(keys, key=lambda key: (len(key.encode("utf-8")), key.encode("utf-8")))


def properties(body):
    return list(body["response_format"]["json_schema"]["schema"]["properties"])


def spread(values):
    return {"n": len(values), "min": round(min(values), 3), "mean": round(sum(values) / len(values), 3), "max": round(max(values), 3)}


def view(where, key):
    runs = [load(path) for path in sorted(where.glob(f"run-{key}-*.json"))]
    summary = load(where / f"summary-{key}.json")
    returns = {}
    for run in runs:
        outputs = {}
        for attempt in run["attempts"]:
            if attempt.get("raw_output"):
                outputs[attempt["skill"]] = text_of(attempt["raw_output"])
        for skill, text in outputs.items():
            returns.setdefault(skill, set()).add(short(text))
    calls = [{"run": run["number"], "skill": attempt["skill"].rsplit("_", 1)[-1], "seconds": attempt["seconds"], **(attempt.get("server") or {})} for run in runs for attempt in run["attempts"]]
    measured = {"runs": len(runs), "completed": summary["completed"], "attempts": summary["attempts"], "failed_attempts": summary["failed_attempts"], "needs_edit": summary["review"]["needs_edit"],
                "input_versions": [summary["agreement"]["input_versions"].get(role) for role in ROLES], "one_input_version": summary["agreement"]["same_input_in_every_run"],
                "identical_returns": summary["agreement"]["identical_returns"],
                "returns_per_role": {role.rsplit("_", 1)[-1]: len(returns.get(role, ())) for role in ROLES}, "returns": {role: sorted(returns.get(role, ())) for role in ROLES},
                "calls": calls, "seconds_per_call": spread([call["seconds"] for call in calls]),
                "run_seconds": [round(sum(attempt["seconds"] for attempt in run["attempts"]), 3) for run in runs],
                "seconds_per_run": spread([sum(attempt["seconds"] for attempt in run["attempts"]) for run in runs]),
                "tokens_in": sum(attempt.get("input_tokens") or 0 for run in runs for attempt in run["attempts"]),
                "tokens_out": sum(attempt.get("output_tokens") or 0 for run in runs for attempt in run["attempts"]),
                "repeated_issues": sum(len((run.get("studio") or {}).get("quality_issues") or []) for run in runs),
                "issues_by_field": dict(sorted(Counter(f"{issue['group']}.{issue['field']}" for run in runs for issue in (run.get("studio") or {}).get("quality_issues") or []).items())),
                "findings_by_outcome": dict(sorted(Counter(finding.get("outcome") for run in runs for finding in run.get("findings") or []).items())),
                "fields_equal_to_studio": sum(len(run.get("editorial_fields") or []) for run in runs)}
    return measured


gates = {"default": load(folder / "gate.json"), "cold": load(cold / "gate.json")}
assert tuple(sorted(gates["cold"]["briefs"])) == tuple(sorted(GATE)) and tuple(sorted(gates["default"]["briefs"])) == tuple(sorted(GATE))
measured = {}


def side(key):
    """One brief in both states of the server, plus the server's account of every cold call."""
    default, off = view(folder, key), view(cold, key)
    measured[key] = {"default": default, "cold": off}
    off_calls = [call for call in off["calls"] if call.get("prompt_n") is not None]
    part = {
        "default": {name: default[name] for name in BRIEF_VIEW},
        "cold": {name: off[name] for name in (*BRIEF_VIEW, "returns")},
        "facts_numbered_as_listed": {state: gates[state]["briefs"].get(key, {}).get("facts_numbered_as_listed") for state in ("default", "cold")},
        "cold_calls_with_server_account": len(off_calls), "cold_calls_total": len(off["calls"]),
        "cold_cached_tokens": [call.get("cached_tokens") for call in off_calls], "cold_prompt_n": [call.get("prompt_n") for call in off_calls],
        "cold_prompt_tokens": [call.get("prompt_tokens") for call in off_calls],
        "cold_seconds_per_call": [call["seconds"] for call in off["calls"]], "default_seconds_per_call": [call["seconds"] for call in default["calls"]], "calls": off["calls"],
    }
    return default, off, part


def fully_evaluated(parts):
    """Every cold call of these briefs was evaluated in full: nothing reused, and three completed runs per brief."""
    return (all(row["cold_cached_tokens"] == [0] * len(row["cold_cached_tokens"]) and row["cold_prompt_n"] == row["cold_prompt_tokens"] for row in parts.values())
            and all(row["cold"]["completed"] == 3 and row["cold_calls_with_server_account"] == row["cold_calls_total"] == 9 for row in parts.values()))


rows, comparison = [], {}
for key in GATE:
    default, off, comparison[key] = side(key)
    rows.append((key, default, off))
assert fully_evaluated(comparison) and sum(len(row["calls"]) for row in comparison.values()) == 27

frozen_rows, frozen_comparison = [], {}
if (cold / "run-v2-01-1.json").exists():  # the five frozen briefs were measured with the cache off in a later run
    for key in FROZEN:
        default, off, frozen_comparison[key] = side(key)
        frozen_rows.append((key, default, off))
    assert fully_evaluated(frozen_comparison) and sum(len(row["calls"]) for row in frozen_comparison.values()) == 45
KEYS = GATE + FROZEN if frozen_comparison else GATE


def total(keys, state):
    """These briefs together in one state of the server."""
    parts = [measured[key][state] for key in keys]
    return {name: sum(part[name] for part in parts) for name in ("runs", "completed", "attempts", "failed_attempts", "needs_edit", "tokens_in", "tokens_out", "repeated_issues", "fields_equal_to_studio")} | {
        "seconds_per_call": spread([call["seconds"] for key in keys for call in measured[key][state]["calls"]]),
        "seconds_per_run": spread([seconds for key in keys for seconds in measured[key][state]["run_seconds"]]),
        "briefs_with_one_input_version": sum(measured[key][state]["one_input_version"] for key in keys),
        "briefs_with_identical_returns": sum(measured[key][state]["identical_returns"] for key in keys),
        "issues_by_field": dict(sorted(sum((Counter(part["issues_by_field"]) for part in parts), Counter()).items())),
        "findings_by_outcome": dict(sorted(sum((Counter(part["findings_by_outcome"]) for part in parts), Counter()).items()))}


totals = {"default": total(GATE, "default"), "cold": total(GATE, "cold")}
frozen_totals = {state: total(FROZEN, state) for state in ("default", "cold")} if frozen_comparison else None
all_totals = {state: total(KEYS, state) for state in ("default", "cold")} if frozen_comparison else None

# The same request with the cache off, measured directly in AD-48: does the journey get the same return now?
replay = load(replay_folder / "replay.json")
bodies = {item["key"]: item for item in load(replay_folder / "bodies" / "rebuilt.json")["bodies"]}
cold_runs = [load(path) for path in sorted(cold.glob("run-seller-01-*.json"))]
cross = {}
for role, wanted in (("c3_skills_director", lambda call: call["block"] == "C-interleaved" and call.get("body") == "seller-01-director-1"),
                     ("c3_skills_research", lambda call: call["block"] in ("B-no-cache", "F-cold-again"))):
    replay_returns = {short(text_of(json.loads(call["content"]))) for call in replay if wanted(call)}
    journey_returns = {short(text_of(attempt["raw_output"])) for run in cold_runs for attempt in run["attempts"] if attempt["skill"] == role}
    cross[role.rsplit("_", 1)[-1]] = {"replay_returns": sorted(replay_returns), "journey_returns": sorted(journey_returns), "same": replay_returns == journey_returns}
    # Is the request itself the same? The journey hashes the messages; the direct replay hashed the return text.
    first = next(attempt for run in cold_runs for attempt in run["attempts"] if attempt["skill"] == role)
    saved = bodies[f"seller-01-{role.rsplit('_', 1)[-1]}-1"]
    cross[role.rsplit("_", 1)[-1]]["same_request_as_default_state"] = first["input_digest"] == saved["input_digest"] and first["request_digest"] == saved["request_digest"]

# Is the benchmark's first run in the default state a stand-in for the cache-off state? Same request, compared return by return.
first_run = {}
for key in KEYS:
    for role in ROLES:
        first = next(attempt for attempt in load(folder / f"run-{key}-1.json")["attempts"] if attempt["skill"] == role)
        off = [attempt for number in (1, 2, 3) for attempt in load(cold / f"run-{key}-{number}.json")["attempts"] if attempt["skill"] == role]
        first_run[f"{key}:{role.rsplit('_', 1)[-1]}"] = {"same_request": all(attempt["request_digest"] == first["request_digest"] for attempt in off),
                                                        "same_return": all(attempt["raw_output"] == first["raw_output"] for attempt in off) if first.get("raw_output") else None}

# The order of the schema's properties in the request as the application sends it, against the order of the rebuilt bodies, and against the
# order in which every return of the journey lists its fields.
order_of = {}
for item in bodies.values():
    order_of.setdefault((item["skill"], item["input_digest"]), set()).add(tuple(jsonb_order(properties(item["body"]))))
checked = equal = 0
for state, where in (("default", folder), ("cold", cold)):
    for path in sorted(where.glob("run-*.json")):
        for attempt in load(path)["attempts"]:
            orders = order_of.get((attempt["skill"], attempt.get("input_digest"))) if attempt.get("raw_output") else None
            if orders:
                checked += 1
                equal += len(orders) == 1 and list(attempt["raw_output"]) == list(next(iter(orders)))
key_order_test = load(cold / "key-order-test.json") if (cold / "key-order-test.json").exists() else None
cold_calls = sum(len(row["calls"]) for row in comparison.values())
all_cold_calls = sum(len(part["calls"]) for group in (comparison, frozen_comparison) for part in group.values())
result = {"gate": {name: {"passed": gate["passed"], "briefs": {key: {field: part[field] for field in ("one_input_version", "identical_returns", "facts_numbered_as_listed")}
                                                                   for key, part in gate["briefs"].items()}} for name, gate in gates.items()},
          "briefs": comparison, "frozen_briefs": frozen_comparison, "cross_session_cold_returns": cross, "totals": totals, "frozen_totals": frozen_totals, "all_totals": all_totals,
          "cold_against_first_default_run": first_run,
          "field_order": {"journey_returns_checked": checked, "equal_to_the_application_property_order": equal,
                          "rebuilt_bodies_with_another_property_order": sum(properties(item["sent"]) != jsonb_order(properties(item["body"])) for item in bodies.values()),
                          "rebuilt_bodies": len(bodies), "key_order_test": key_order_test},
          "cold_calls": cold_calls, "cold_calls_all": all_cold_calls,
          "tokens_cold": {"in": sum(call.get("prompt_tokens") or 0 for row in comparison.values() for call in row["calls"]), "out": sum(call.get("output_tokens") or 0 for row in comparison.values() for call in row["calls"])},
          "cold_seconds_per_run": [round(sum(call["seconds"] for call in row["calls"] if call["run"] == number), 3) for row in comparison.values() for number in (1, 2, 3)]}
out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
print("gate default passed:", gates["default"]["passed"], "| cold passed:", gates["cold"]["passed"])
for key, default, off in rows + frozen_rows:
    part = (comparison | frozen_comparison)[key]
    print(f"{key:13} default: inputs {default['input_versions']} one version {default['one_input_version']} identical {default['identical_returns']} returns per role {default['returns_per_role']} | "
          f"cold: inputs {off['input_versions']} one version {off['one_input_version']} identical {off['identical_returns']} returns per role {off['returns_per_role']} | F labels {part['facts_numbered_as_listed']}")
print("cross-session cold returns:", json.dumps(cross, ensure_ascii=False))
print("cold calls", cold_calls, "of", all_cold_calls, "| gate tokens", result["tokens_cold"])
for name, group in (("gate", totals), ("frozen", frozen_totals), ("all", all_totals)):
    if group:
        for state in ("default", "cold"):
            print(f"totals {name:6} {state:7}:", {key: value for key, value in group[state].items() if not isinstance(value, dict)}, group[state]["seconds_per_call"])
print("field order:", {name: value for name, value in result["field_order"].items() if name != "key_order_test"})
print("cold against the first default run, same return:", sum(part["same_return"] is True for part in first_run.values()), "| different:", [name for name, part in first_run.items() if part["same_return"] is False],
      "| no default return:", [name for name, part in first_run.items() if part["same_return"] is None])
