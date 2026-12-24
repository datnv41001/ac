"""Drive the interleaved block of AD-48 with the repository's replay tool: director and research bodies of one brief, alternately.

Also compares every replayed return with the returns the benchmark saved for the same request. No model call beyond the block.

Usage: ad48_interleave.py <repo> <evidence AD-48> <log>
"""
import hashlib
import json
import os
import sys
from pathlib import Path

repo, folder = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(repo))
from scripts.model_replay import replay, send, summarise  # noqa: E402

saved = json.loads((folder / "bodies" / "rebuilt.json").read_text(encoding="utf-8"))
bodies = {item["key"]: item for item in saved["bodies"]}
out = folder / "replay.json"
calls = json.loads(out.read_text(encoding="utf-8"))
before = len(calls)
assert before == 12, before  # blocks A and B are done; this block is the thirteenth to eighteenth call
url = os.environ["AMC_LOCAL_MODEL_URL"]
pair = ("seller-01-director-1", "seller-01-research-1")
for step in range(3):
    for key in pair:
        made = replay(bodies[key]["sent"], 1, "C-interleaved", post=lambda payload: send(url, payload))
        made[0]["body"] = key
        calls += made
        if made[0].get("error"):
            break
out.write_text(json.dumps(calls, ensure_ascii=False, indent=1), encoding="utf-8")
print("block C calls", len(calls) - before, "| total calls", len(calls))
print(json.dumps(summarise(calls[before:])["blocks"]["C-interleaved"], ensure_ascii=False))

# Which benchmark return does each replayed return equal? The journey hashed the parsed object; the tool hashes the text.
text_of = lambda value: json.dumps(value, sort_keys=True, ensure_ascii=False)  # noqa: E731
saved_returns = {}
for item in saved["bodies"]:
    saved_returns.setdefault((item["case"], item["skill"], item["input_digest"]), []).append({"run": item["number"], "text": text_of(item["saved_return"]), "seconds": item["saved_seconds"]})
for call in calls:
    key = call.get("body") or ("seller-01-research-1" if call["block"] in ("A-verbatim", "B-no-cache") else "")
    item = bodies.get(key)
    if not item:
        continue
    matches = [saved_run["run"] for saved_run in saved_returns[(item["case"], item["skill"], item["input_digest"])] if saved_run["text"] == text_of(json.loads(call["content"]))]
    call["equals_benchmark_return_of_run"] = matches
out.write_text(json.dumps(calls, ensure_ascii=False, indent=1), encoding="utf-8")
for call in calls:
    if "equals_benchmark_return_of_run" in call:
        print(f"{call['block']:13} #{call['index']} {call.get('body', 'seller-01-research-1'):24} return {call['variant']} | prompt evaluated {call['prompt_n']} | cached {call['cached_tokens']} | {call['seconds']} s | {call['output_tokens']} tokens out | equals benchmark run {call['equals_benchmark_return_of_run']}")
for (case, skill, digest), items in sorted(saved_returns.items()):
    if (case, skill) == ("seller-01", "c3_skills_research"):
        for saved_run in items:
            print(f"benchmark {case} {skill} run {saved_run['run']}: return {hashlib.sha256(saved_run['text'].encode('utf-8')).hexdigest()[:12]} | {saved_run['seconds']} s")
