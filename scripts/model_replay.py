"""Replay one saved model request against the pinned local model and count the distinct returns.

``summarise`` is pure and judges nothing: it counts returns per block and reads how many prompt tokens the server had to
evaluate again. ``replay`` sends one request body several times and keeps every call, failed or not. Only ``send`` touches
the network, over loopback, so everything else is checked without a model.

Usage, from the repository root (the evidence file stays outside the repository):
  AMC_LOCAL_MODEL_URL=... python scripts/model_replay.py --bodies rebuilt.json --body <key> --repeats 6 --block <name> [--no-cache] --out replay.json
"""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from time import monotonic
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

if __package__:
    from .field_order import field_order, order_counts
else:
    from field_order import field_order, order_counts


def variant(content):
    """A short digest of one return, so returns are compared by their text."""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()[:12]


def request_payload(body, no_cache):
    """Preserve the saved property order, optionally disabling prompt cache reuse."""
    return {**body, "cache_prompt": False} if no_cache else body


def gateway_payload(body, no_cache=False):
    """The request as the application's gateway sends it to the local provider: the body plus its fixed seed."""
    return request_payload({**body, "seed": 42}, no_cache)


def server_state(answer):
    """The server's own account of one call: how many prompt tokens it had to evaluate, how many it reused, how long each part took."""
    usage = answer["usage"] if isinstance(answer.get("usage"), dict) else {}
    timings = answer["timings"] if isinstance(answer.get("timings"), dict) else {}
    details = usage.get("prompt_tokens_details")
    return {"prompt_n": timings.get("prompt_n"), "cached_tokens": details.get("cached_tokens") if isinstance(details, dict) else None,
            "prompt_ms": timings.get("prompt_ms"), "predicted_ms": timings.get("predicted_ms"),
            "prompt_tokens": usage.get("prompt_tokens"), "output_tokens": usage.get("completion_tokens")}


def replay(body, repeats, block, post, no_cache=False):
    """Send one request body ``repeats`` times; every call is kept, failed or not. A failed call ends the block."""
    payload = request_payload(body, no_cache)
    calls = []
    for index in range(1, repeats + 1):
        call = {"block": block, "index": index, "no_cache": no_cache}
        answer = None
        started = monotonic()
        try:
            answer = post(payload)
            content = answer["choices"][0]["message"]["content"]
            if not isinstance(content, str):
                raise TypeError("expected model text")
        except (OSError, ValueError, KeyError, IndexError, TypeError) as error:
            call["error"] = f"{type(error).__name__}: {error}"[:300]
            if isinstance(answer, dict):
                call.update(usage=answer.get("usage") or {}, timings=answer.get("timings") or {}, **server_state(answer))
            call["field_order"] = field_order(payload)
            calls.append(call)
            break
        call["seconds"] = round(monotonic() - started, 3)
        timings = answer.get("timings") or {}
        call.update(content=content, variant=variant(content), finish_reason=answer["choices"][0].get("finish_reason"), usage=answer.get("usage") or {}, timings=timings,
                    **server_state(answer))
        # Preserve malformed and truncated text in the original return count, without crediting order.
        output = None
        if call["finish_reason"] == "stop":
            try:
                output = json.loads(content)
            except (ValueError, RecursionError):
                pass
        call["field_order"] = field_order(payload, output)
        calls.append(call)
    return calls


def summarise(calls):
    """Pure summary of replayed calls: per block, how many returns, whether the first stands apart, and what the server re-evaluated."""
    blocks = {}
    for name in sorted({call["block"] for call in calls}):
        rows = sorted((call for call in calls if call["block"] == name), key=lambda call: call["index"])
        done = [call for call in rows if call.get("content")]
        first = variant(done[0]["content"]) if done else None
        rest = {variant(call["content"]) for call in done[1:]}
        blocks[name] = {
            "calls": len(rows), "returned": len(done), "failed": sum(1 for call in rows if call.get("error")),
            "returns": len({variant(call["content"]) for call in done}),
            "first_return": first, "returns_after_the_first": len(rest), "first_differs_from_the_rest": bool(done) and bool(rest) and first not in rest,
            "seconds": [call.get("seconds") for call in rows],
            "prompt_n": [call.get("prompt_n") for call in rows], "cached_tokens": [call.get("cached_tokens") for call in rows],
            "output_tokens": [call.get("output_tokens") for call in rows],
        }
        if any("field_order" in row for row in rows):
            blocks[name]["field_order"] = order_counts(rows)
    return {"field_order": order_counts(calls), "calls": len(calls),
            "returned": sum(block["returned"] for block in blocks.values()),
            "failed": sum(block["failed"] for block in blocks.values()), "blocks": blocks}


def send(url, payload, timeout=300):
    """One POST to the loopback model server, with proxies ignored; an HTTP error is raised with its status and body text."""
    request = Request(url.rstrip("/") + "/chat/completions", data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                      headers={"Content-Type": "application/json"}, method="POST")
    try:
        with build_opener(ProxyHandler({})).open(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise OSError(f"HTTP {error.code}: {error.read()[:300]!r}") from None
    except URLError as error:
        raise OSError(f"no answer from the model server: {error.reason}") from None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--bodies", type=Path, required=True, help="rebuilt request bodies, as written by the rebuild step")
    parser.add_argument("--body", required=True, help="key of one rebuilt request body")
    parser.add_argument("--repeats", type=int, required=True)
    parser.add_argument("--block", required=True, help="name of the measuring block these calls belong to")
    parser.add_argument("--no-cache", action="store_true", help="ask the server not to reuse its prompt cache")
    parser.add_argument("--out", type=Path, required=True, help="evidence file outside the repository; new calls are appended")
    args = parser.parse_args()
    url = os.environ.get("AMC_LOCAL_MODEL_URL")
    if not url:
        sys.exit("AMC_LOCAL_MODEL_URL is required (the pinned local model over loopback)")
    saved = json.loads(args.bodies.read_text(encoding="utf-8"))
    found = [item for item in saved["bodies"] if item["key"] == args.body]
    if len(found) != 1:
        sys.exit(f"expected one saved body named {args.body}, found {len(found)}")
    calls = replay(found[0]["sent"], args.repeats, args.block, post=lambda payload: send(url, payload), no_cache=args.no_cache)
    previous = json.loads(args.out.read_text(encoding="utf-8")) if args.out.exists() else []
    args.out.write_text(json.dumps(previous + calls, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summarise(calls)["blocks"][args.block], ensure_ascii=False))


if __name__ == "__main__":
    main()
