"""Read the 72 saved model calls of AD-35 in server order and relate each return to the prompt the server saw just before it. No model call.

A llama.cpp slot keeps the KV cache of the prompt it processed last and reuses the longest common prefix with the next prompt.
If numerics differ between "reused" and "recomputedputed" evaluation, returns should flip together with the reuse. This script
only measures: per call, how much of its prompt it shares with the previous call, its latency, and which return variant it got.

Usage: ad48_latency.py <evidence folder of AD-35> <out json>
"""
import hashlib
import json
import sys
from pathlib import Path

folder, out = Path(sys.argv[1]), Path(sys.argv[2])
files = sorted(folder.glob("run-*.json"), key=lambda path: path.stat().st_mtime)
calls = []
for path in files:
    run = json.loads(path.read_text(encoding="utf-8"))
    for position, attempt in enumerate(run["attempts"]):
        prompt = json.dumps(attempt["messages"], ensure_ascii=False)
        calls.append({
            "file": path.name, "mtime": path.stat().st_mtime, "number": run["number"], "case": run["case"]["id"], "position": position, "skill": attempt["skill"],
            "input_digest": attempt["input_digest"], "seconds": attempt["seconds"], "input_tokens": attempt["input_tokens"], "output_tokens": attempt["output_tokens"],
            "return": hashlib.sha256(json.dumps(attempt["raw_output"], sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:12], "prompt": prompt,
        })
calls.sort(key=lambda call: (call["mtime"], call["number"], call["position"]))
rows = []
for index, call in enumerate(calls):
    previous = calls[index - 1] if index else None
    if previous is None:
        shared = 0
    else:
        limit = min(len(call["prompt"]), len(previous["prompt"]))
        shared = next((i for i in range(limit) if call["prompt"][i] != previous["prompt"][i]), limit)
    row = {key: call[key] for key in ("case", "number", "position", "skill", "input_digest", "seconds", "input_tokens", "output_tokens", "return")}
    row["order"] = index + 1
    row["previous"] = None if previous is None else f"{previous['case']} run {previous['number']} {previous['skill'].rsplit('_', 1)[-1]}"
    row["same_prompt_as_previous"] = bool(previous) and previous["input_digest"] == call["input_digest"]
    row["shared_prefix_chars"] = shared
    row["prompt_chars"] = len(call["prompt"])
    row["shared_prefix_ratio"] = round(shared / len(call["prompt"]), 3)
    rows.append(row)
groups = {}
for row in rows:
    groups.setdefault((row["case"], row["skill"], row["input_digest"]), []).append(row)
summary = []
for (case, skill, digest), items in sorted(groups.items()):
    variants = {item["return"] for item in items}
    summary.append({
        "case": case, "skill": skill, "input": digest[:12], "calls": len(items), "returns": len(variants),
        "seconds": [item["seconds"] for item in items], "shared_prefix_ratio": [item["shared_prefix_ratio"] for item in items],
        "same_prompt_as_previous": [item["same_prompt_as_previous"] for item in items], "return_of_each_call": [items.count(item) and len({other["return"] for other in items[: items.index(item) + 1]}) for item in items],
        "variant_seconds": {variant[:6]: [item["seconds"] for item in items if item["return"] == variant] for variant in sorted(variants)},
    })
out.write_text(json.dumps({"calls": rows, "groups": summary}, ensure_ascii=False, indent=1), encoding="utf-8")
print("calls", len(rows))
# What the brief of AD-48 states about the benchmark's own calls, checked here instead of read off a listing.
varying = []
for (case, skill, digest), items in sorted(groups.items()):
    ordered = sorted((row for row in rows if (row["case"], row["skill"], row["input_digest"]) == (case, skill, digest)), key=lambda row: row["order"])
    variants = {row["return"] for row in ordered}
    if len(variants) > 1:
        varying.append({"case": case, "skill": skill, "input": digest[:12], "calls": len(ordered), "returns": len(variants),
                        "first_differs_from_every_later_call": ordered[0]["return"] not in {row["return"] for row in ordered[1:]},
                        "later_calls_agree_with_each_other": len({row["return"] for row in ordered[1:]}) == 1,
                        "first_slower_than_every_later_call": ordered[0]["seconds"] > max(row["seconds"] for row in ordered[1:]),
                        "seconds": [row["seconds"] for row in ordered]})
facts = {"calls": len(rows), "groups": len(groups), "groups_with_several_returns": len(varying),
         "first_differs_in": sum(item["first_differs_from_every_later_call"] for item in varying),
         "later_calls_agree_in": sum(item["later_calls_agree_with_each_other"] for item in varying),
         "first_slower_in": sum(item["first_slower_than_every_later_call"] for item in varying),
         "groups_with_three_calls": sum(item["calls"] == 3 for item in varying),
         "briefs_with_a_varying_group": len({item["case"] for item in varying}), "varying_groups": varying}
out.write_text(json.dumps({"calls": rows, "groups": summary, "facts": facts}, ensure_ascii=False, indent=1), encoding="utf-8")
print("facts:", {key: value for key, value in facts.items() if key != "varying_groups"})
for item in summary:
    if item["returns"] > 1 or item["calls"] == 1:
        print(f"{item['case']:12} {item['skill'].rsplit('_', 1)[-1]:9} calls {item['calls']} returns {item['returns']} | seconds {item['seconds']} | shared with previous prompt {item['shared_prefix_ratio']} | same as previous {item['same_prompt_as_previous']}")
        for variant, seconds in item["variant_seconds"].items():
            print(f"{'':34} return {variant}: seconds {seconds}")
stable = [item for item in summary if item["returns"] == 1 and item["calls"] > 1]
print(f"groups with one return: {len(stable)} | seconds min/max over calls: {min(min(i['seconds']) for i in stable):.2f}/{max(max(i['seconds']) for i in stable):.2f}")
all_seconds = sorted(row["seconds"] for row in rows)
print("all calls seconds: min", all_seconds[0], "median", all_seconds[len(all_seconds) // 2], "max", all_seconds[-1])
same = [row for row in rows if row["same_prompt_as_previous"]]
other = [row for row in rows if not row["same_prompt_as_previous"]]
mean = lambda values: round(sum(values) / len(values), 2) if values else None
print("calls whose prompt equals the previous call's prompt:", len(same), "mean seconds", mean([r["seconds"] for r in same]), "| other calls:", len(other), "mean seconds", mean([r["seconds"] for r in other]))
