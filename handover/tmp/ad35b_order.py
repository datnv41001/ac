"""Why the direct replay of AD-48 got another return than the journey for a request that is the same by canonical digest, both with the cache off.

Reading the saved evidence: every return lists the schema's properties in the order the request listed them. The application's requests come out of
PostgreSQL jsonb, which orders keys by length; the rebuilt request bodies of AD-48 kept the order the skill packs declare. With ``--send`` this
script makes two calls with the cache off and keeps every answer: the saved research request and the saved strategy request, each in the
application's key order. A third call (the research request in the rebuilt order) was made by an earlier version of this script and its answer
was not kept; the server's log of it is read from call-28-server-log.txt.

Usage: AMC_LOCAL_MODEL_URL=... ad35b_order.py <evidence AD-35> <evidence AD-48> <out key-order-test.json> [--send]
"""
import hashlib
import json
import os
import sys
from pathlib import Path
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "main"))
from scripts.model_replay import send, server_state  # noqa: E402

folder, ad48, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
SEND = "--send" in sys.argv[4:]
BLOCKS = {"A-verbatim": "seller-01-research-1", "B-no-cache": "seller-01-research-1", "F-cold-again": "seller-01-research-1",
          "D-strategy-verbatim": "seller-01-strategy-1", "D-strategy-no-cache": "seller-01-strategy-1",
          "E-research2-verbatim": "seller-01-research-2", "E-research2-no-cache": "seller-01-research-2"}
TESTS = (("research request, application key order", "seller-01-research-1", True),
         ("strategy request, application key order", "seller-01-strategy-1", True))
text_of = lambda value: json.dumps(value, sort_keys=True, ensure_ascii=False)  # noqa: E731
short = lambda text: hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]  # noqa: E402


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def in_jsonb_order(value):
    """Object keys in the order PostgreSQL jsonb returns them: shorter keys first, then by bytes. Arrays keep their order."""
    if isinstance(value, dict):
        return {key: in_jsonb_order(value[key]) for key in sorted(value, key=lambda key: (len(key.encode("utf-8")), key.encode("utf-8")))}
    return [in_jsonb_order(item) for item in value] if isinstance(value, list) else value


def properties(body):
    return list(body["response_format"]["json_schema"]["schema"]["properties"])


saved = {item["key"]: item for item in load(ad48 / "bodies" / "rebuilt.json")["bodies"]}
# Every return of the seller-01 requests measured so far: where it was made, with which property order in the request, and which field order came back.
rows = []
for state, where in (("default", folder), ("cold", folder / "cold")):
    for number in (1, 2, 3):
        for attempt in load(where / f"run-seller-01-{number}.json")["attempts"]:
            if attempt.get("raw_output"):
                rows.append({"state": state, "where": f"journey {state} run {number}", "key": f"seller-01-{attempt['skill'].rsplit('_', 1)[-1]}-{number}", "output": attempt["raw_output"]})
for call in load(ad48 / "replay.json"):
    if call.get("content"):
        rows.append({"state": "cache off" if call["no_cache"] else "cache on", "where": f"replay {call['block']} #{call['index']}",
                     "key": call.get("body") or BLOCKS[call["block"]], "output": json.loads(call["content"])})
known = {}
for row in rows:
    item = saved[row["key"]]
    order = in_jsonb_order(item["body"]) if row["where"].startswith("journey") else item["sent"]
    entry = {"role": item["skill"], "key": row["key"], "state": row["state"], "return": short(text_of(row["output"])), "field_order": list(row["output"]),
             "request_property_order": properties(order), "where": row["where"]}
    known.setdefault((entry["key"], entry["state"], entry["return"]), []).append(entry)
table = [{**group[0], "where": sorted({entry["where"] for entry in group}), "times": len(group)} for group in known.values()]
assert all(entry["field_order"] == entry["request_property_order"] for entry in rows for entry in [known[(entry["key"], entry["state"], short(text_of(entry["output"])))][0]])
# Reordering keys must not change the request: the application's order and the rebuilt order are one request by canonical digest.
result = {"same_request_by_canonical_digest": all(text_of(in_jsonb_order(item["sent"])) == text_of(item["sent"]) for item in saved.values()),
          "property_order_as_the_application_sends_it": {role.rsplit("_", 1)[-1]: properties(in_jsonb_order(saved[f"seller-01-{role.rsplit('_', 1)[-1]}-1"]["body"])) for role in ("director", "research", "strategy")},
          "property_order_in_the_rebuilt_bodies": {role.rsplit("_", 1)[-1]: properties(saved[f"seller-01-{role.rsplit('_', 1)[-1]}-1"]["sent"]) for role in ("director", "research", "strategy")},
          "rebuilt_bodies_with_another_property_order_than_the_application": f"{sum(properties(item['sent']) != properties(in_jsonb_order(item['body'])) for item in saved.values())} of {len(saved)}",
          "field_order_equals_request_order_in_every_known_return": True, "known_returns": table, "calls": []}
for entry in table:
    print(f"{entry['role'].rsplit('_', 1)[-1]:9} {entry['state']:9} {entry['return']} field order {entry['field_order']} times {entry['times']}: {entry['where'][:3]}")
print("rebuilt bodies with another property order than the application:", result["rebuilt_bodies_with_another_property_order_than_the_application"],
      "| same request by canonical digest:", result["same_request_by_canonical_digest"])
# The first attempt at this test sent one call (the research request in the rebuilt order) and stopped on a script error before writing
# the answer down. The call was made and is part of the budget; what the server logged about it is kept next to this file.
lost = folder / "cold" / "call-28-server-log.txt"
result["call_without_a_kept_answer"] = None
if lost.exists():
    lines = lost.read_text(encoding="utf-8").splitlines()

    def numbers(word):
        """Token counts of the timing lines named by ``word``: "prompt" for the prompt, "" for the generation."""
        found = []
        for text in lines:
            timed = "prompt eval time" in text if word == "prompt" else " eval time" in text and "prompt eval time" not in text
            if timed:
                found.append(int(text.split("tokens")[0].rsplit("/", 1)[1].strip()))
        return found
    result["call_without_a_kept_answer"] = {"name": "research request, rebuilt key order, a control for the replay", "server_log": lost.name,
                                            "prompt_tokens_evaluated": numbers("prompt"), "tokens_generated": numbers(""), "answer_kept": False,
                                            "reason": "script error after the call and before the write; the budget counts the call"}
if not SEND:
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.exit(0)
if out.exists() and any(not call.get("skipped") for call in load(out)["calls"]):
    sys.exit("the evidence file already holds calls; refusing to spend them twice")
url = os.environ["AMC_LOCAL_MODEL_URL"]
for name, key, application_order in TESTS:
    body = saved[key]["body"]
    payload = {**(in_jsonb_order(body) if application_order else body), "seed": 42, "cache_prompt": False}
    assert text_of(payload) == text_of({**saved[key]["sent"], "cache_prompt": False}), name
    # The journey's first cold run must have sent this very request; otherwise its return is not something this call can be held against.
    journey = next(attempt for attempt in load(folder / "cold" / "run-seller-01-1.json")["attempts"] if attempt["skill"] == saved[key]["skill"])
    if (journey["input_digest"], journey["request_digest"]) != (saved[key]["input_digest"], saved[key]["request_digest"]):
        result["calls"].append({"name": name, "key": key, "skipped": "the journey's cold request differs from the saved one"})
        print(f"SKIP {name}: the journey's cold request differs from the saved one")
        continue
    started = monotonic()
    answer = send(url, payload)
    content = answer["choices"][0]["message"]["content"]
    output = json.loads(content)
    tag = short(text_of(output))
    call = {"name": name, "key": key, "no_cache": True, "request_property_order": properties(payload), "return": tag, "field_order": list(output), "content": content,
            "finish_reason": answer["choices"][0]["finish_reason"], "usage": answer["usage"], "timings": answer["timings"], **server_state(answer),
            "seconds": round(monotonic() - started, 3), "known_places_of_this_return": sorted({place for entry in table if entry["return"] == tag for place in entry["where"]})}
    result["calls"].append(call)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"CALL {name}: return {tag} | field order {call['field_order']} | prompt_n {call['prompt_n']} cached {call['cached_tokens']} "
          f"tokens {call['prompt_tokens']}/{call['output_tokens']} | known places {call['known_places_of_this_return'][:4]} ({len(call['known_places_of_this_return'])})")
