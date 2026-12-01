"""Verify the same request, transport and provider envelope at settlement and sealing."""

import hashlib
import json


APPROVED_REQUESTS = {
    "SC01": "87df37763286e574b3e32a9b205c8d0742aa45e5eaa1531ba20a76ec7ab71387",
    "SC02": "bfd23d36a28fd1fbd28995104ff9bdff95a66766c5df8af6d81049a188dfbff9",
    "SC03": "30435ad075547e6a8ce62cca6a2f7759061ba7766b3fd6fd2a37360e9d6e1a21",
    "SC04": "f9b6c11779ff4ee35cb0d28e515a9dbc0455ddf2ad6e0686abbfbd9fe7d2a004",
    "SC05": "518e1dfc9c5fef757c559613fc24a53404602a4b68d72b3bd3e18b6c7d4d147e",
    "SC06": "9b9d4490f194a8288d0535eb6bfb7cb2f5687d5ddb58669f374a730962da8573",
    "SC07": "b777ec61ed14847f443880561da3ba16283bfa239deaa532b5bafcf8c42b6ee0",
    "SC08": "a76a71faab6dc23f6f7ed823e6e42721a07e2525e90fe2f2da161c09a008e78b",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()


def verify(path, expected):
    request = json.loads(path.with_suffix(".request.json").read_bytes())
    wire = request["wire_utf8"].encode()
    payload = json.loads(wire)
    if type(payload.get("seed")) is not int or payload.pop("seed") != 42:
        raise ValueError("gateway_seed")
    if request["wire_body_sha256"] != sha(wire) or request["request_digest"] != expected or sha(encode(payload)) != expected:
        raise ValueError("request_binding")
    data = path.read_bytes()
    transport_bytes = path.with_suffix(".http.json").read_bytes()
    transport = json.loads(transport_bytes)
    if transport["complete"] is not True or transport["status"] != 200:
        raise ValueError("unverified_transport")
    if transport["sha256"] != sha(data) or type(transport["bytes"]) is not int or transport["bytes"] != len(data):
        raise ValueError("raw_integrity")
    msg = json.loads(data)
    if msg.get("model") != payload["model"] or not isinstance(msg.get("choices"), list) or len(msg["choices"]) != 1:
        raise ValueError("provider_envelope")
    choice = msg["choices"][0]
    if choice["finish_reason"] not in ("stop", "length") or choice["message"]["role"] != "assistant" or not isinstance(choice["message"]["content"], str):
        raise ValueError("provider_choice")
    usage = msg["usage"]
    inputs, outputs = usage["prompt_tokens"], usage["completion_tokens"]
    if type(inputs) is not int or type(outputs) is not int or inputs <= 0 or not 0 < outputs <= payload["max_tokens"]:
        raise ValueError("provider_usage")
    if "total_tokens" in usage and (type(usage["total_tokens"]) is not int or usage["total_tokens"] != inputs + outputs):
        raise ValueError("provider_total")
    return inputs, outputs, choice["finish_reason"], sha(data), sha(wire), sha(transport_bytes)
