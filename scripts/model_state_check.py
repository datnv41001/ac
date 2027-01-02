"""Ask the running model server whether its answers depend on what it did before (AD-50). Four short calls, no customer data.

The same request is sent first, again, and once more after another request with the same opening. It passes when the three answers are
equal and the server computed every prompt in full each time. No request carries `cache_prompt`, so this checks the start flags of the
server and not a wish of the caller. It says nothing about another model, build or processor, nor about two calls at the same moment.

Usage, from the repository root:
  AMC_LOCAL_MODEL_URL=http://127.0.0.1:<port>/v1 python scripts/model_state_check.py
"""

import json
import os
import sys

if __package__:
    from .model_replay import gateway_payload, send, server_state, variant
else:
    from model_replay import gateway_payload, send, server_state, variant

OPENING = ("You prepare a short product note for a marketing team. Use only the supplied facts. Do not browse, publish or spend. "
           "Never invent demand, results, discounts or guarantees. Keep every condition of a price. Write one sentence per field. ") * 4


def request(product):
    fields = {name: {"type": "string", "minLength": 10, "maxLength": 120} for name in ("fact", "audience", "question")}
    schema = {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}
    return {"model": "amc-local", "temperature": 0, "max_tokens": 200,
            "messages": [{"role": "system", "content": OPENING}, {"role": "user", "content": json.dumps({"product": product, "facts": [product + " can be ordered from 50 pieces."]})}],
            "response_format": {"type": "json_schema", "json_schema": {"name": "state_check", "strict": True, "schema": schema}}}


def check(post):
    """Send the four calls with ``post`` and return their rows and the reasons the server fails, if any."""
    subject, other = request("Sample notebook"), request("Sample tote bag")
    rows = []
    for name, body in (("first", subject), ("again", subject), ("another request", other), ("after another request", subject)):
        answer = post(gateway_payload(body))
        rows.append({"call": name, "answer": variant(answer["choices"][0]["message"]["content"]), **server_state(answer)})
    reasons = []
    if len({row["answer"] for row in rows if row["call"] != "another request"}) != 1:
        reasons.append("the same request got different answers")
    if any(row["cached_tokens"] != 0 or row["prompt_n"] is None or row["prompt_n"] != row["prompt_tokens"] for row in rows):
        reasons.append("the server reused, or did not report, work of an earlier call")
    return rows, reasons


def main():
    url = os.environ.get("AMC_LOCAL_MODEL_URL")
    if not url:
        sys.exit("AMC_LOCAL_MODEL_URL is required (the pinned local model over loopback)")
    rows, reasons = check(lambda payload: send(url, payload))
    print(json.dumps({"passed": not reasons, "reasons": reasons, "calls": rows}, indent=1))
    return 1 if reasons else 0


if __name__ == "__main__":
    sys.exit(main())
