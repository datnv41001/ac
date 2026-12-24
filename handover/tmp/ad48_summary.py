"""Summarise the replay of AD-48 from the evidence files: per block, per request, and against the benchmark's saved returns. No model call.

Usage: ad48_summary.py <evidence AD-48> <out summary.json>
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "main"))  # the tool lives in <W>/main/scripts
from scripts.model_replay import summarise  # noqa: E402

folder, out = Path(sys.argv[1]), Path(sys.argv[2])
saved = json.loads((folder / "bodies" / "rebuilt.json").read_text(encoding="utf-8"))
bodies = {item["key"]: item for item in saved["bodies"]}
calls = json.loads((folder / "replay.json").read_text(encoding="utf-8"))
text_of = lambda value: json.dumps(value, sort_keys=True, ensure_ascii=False)  # noqa: E731
short = lambda value: hashlib.sha256(value.encode("utf-8")).hexdigest()[:12]  # noqa: E402
BODY = {"A-verbatim": "seller-01-research-1", "B-no-cache": "seller-01-research-1", "F-cold-again": "seller-01-research-1",
        "D-strategy-verbatim": "v2-05-strategy-1", "D-strategy-no-cache": "v2-05-strategy-1", "E-research2-verbatim": "agency-01-research-1",
        "E-research2-no-cache": "agency-01-research-1"}
for call in calls:
    call["body"] = call.get("body") or BODY[call["block"]]
summary = summarise(calls)
blocks = {name: {key: value for key, value in part.items() if key in ("calls", "returned", "failed", "returns", "seconds", "prompt_n", "cached_tokens", "output_tokens")}
          for name, part in summary["blocks"].items()}
assert summary["calls"] == 30 and summary["failed"] == 0, (summary["calls"], summary["failed"])

requests = {}
for key in ("seller-01-research-1", "v2-05-strategy-1", "agency-01-research-1", "seller-01-director-1"):
    item = bodies[key]
    made = [call for call in calls if call["body"] == key]
    benchmark = [other for other in saved["bodies"] if (other["case"], other["skill"], other["input_digest"]) == (item["case"], item["skill"], item["input_digest"])]
    benchmark_returns = {}
    for other in benchmark:
        benchmark_returns.setdefault(short(text_of(other["saved_return"])), []).append(other["number"])
    replay_returns = {}
    for call in made:
        replay_returns.setdefault(call["variant"], []).append(call["block"])
    warm = [call for call in made if not call["no_cache"]]
    cold = [call for call in made if call["no_cache"]]
    fields = sorted(item["saved_return"])
    differs = None
    if warm and cold and {call["variant"] for call in warm} == {warm[0]["variant"]} and {call["variant"] for call in cold} == {cold[0]["variant"]}:
        first, second = json.loads(warm[0]["content"]), json.loads(cold[0]["content"])
        differs = sorted(field for field in set(first) | set(second) if first.get(field) != second.get(field))
    requests[key] = {
        "request_digest": item["request_digest"][:12], "prompt_tokens": made[0]["usage"]["prompt_tokens"],
        "benchmark_returns": benchmark_returns, "replay_returns": replay_returns,
        "replay_return_equals_benchmark_run": {call["block"] + " #" + str(call["index"]): benchmark_returns.get(short(text_of(json.loads(call["content"]))), []) for call in made},
        "warm_return": warm[0]["variant"] if warm else None, "warm_calls": len(warm),
        "cold_return": cold[0]["variant"] if cold else None, "cold_calls": len(cold),
        "warm_and_cold_differ": bool(warm and cold and warm[0]["variant"] != cold[0]["variant"]), "fields_that_differ": differs,
        "fields": fields,
    }
result = {"calls": summary["calls"], "returned": summary["returned"], "failed": summary["failed"], "blocks": blocks, "requests": requests,
          "distinct_returns_seen_for_seller_01_research": len(set(requests["seller-01-research-1"]["benchmark_returns"]) | set(requests["seller-01-research-1"]["replay_returns"])),
          "total_tokens_in": sum(call["usage"]["prompt_tokens"] for call in calls), "total_tokens_out": sum(call["output_tokens"] for call in calls)}
out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
print("calls", result["calls"], "| failed", result["failed"], "| tokens in", result["total_tokens_in"], "out", result["total_tokens_out"])
for name, block in blocks.items():
    print(f"{name:21} calls {block['calls']} returns {block['returns']} | evaluated {block['prompt_n']} | cached {block['cached_tokens']} | seconds {block['seconds']} | out tokens {block['output_tokens']}")
for key, item in requests.items():
    print(f"{key}: warm {item['warm_return']} x{item['warm_calls']} | cold {item['cold_return']} x{item['cold_calls']} | differ {item['warm_and_cold_differ']} fields {item['fields_that_differ']}")
    print(f"{'':24} benchmark returns {item['benchmark_returns']} | replay equals benchmark run {item['replay_return_equals_benchmark_run']}")
print("distinct returns seen for seller-01 research request:", result["distinct_returns_seen_for_seller_01_research"])
