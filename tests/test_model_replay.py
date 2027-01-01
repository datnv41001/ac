"""Pure checks of the model replay tool: the summary counts returns per block and keeps failed calls; the network is replaced by a fake."""
import hashlib
import json

from scripts.model_replay import gateway_payload, replay, request_payload, server_state, summarise, variant

BODY = {"model": "amc-local", "temperature": 0, "max_tokens": 640, "seed": 42, "messages": [{"role": "user", "content": "brief"}]}
ANSWER = {"choices": [{"message": {"content": '{"a": "b"}'}, "finish_reason": "stop"}],
          "usage": {"prompt_tokens": 900, "completion_tokens": 12, "prompt_tokens_details": {"cached_tokens": 0}},
          "timings": {"prompt_n": 900, "prompt_ms": 1200.5, "predicted_n": 12, "predicted_ms": 3400.25}}
EMPTY_STATE = {"prompt_n": None, "cached_tokens": None, "prompt_ms": None, "predicted_ms": None, "prompt_tokens": None, "output_tokens": None}


def test_server_state_reads_what_the_server_evaluated_and_reused():
    assert server_state(ANSWER) == {"prompt_n": 900, "cached_tokens": 0, "prompt_ms": 1200.5, "predicted_ms": 3400.25, "prompt_tokens": 900, "output_tokens": 12}
    assert server_state({"choices": []}) == EMPTY_STATE and server_state({"usage": None, "timings": None}) == EMPTY_STATE


def test_gateway_payload_is_the_application_request_for_the_local_provider():
    body = {key: value for key, value in BODY.items() if key != "seed"}
    assert gateway_payload(body, no_cache=False) == {**body, "seed": 42} == BODY and "seed" not in body
    assert gateway_payload(body, no_cache=True) == {**body, "seed": 42, "cache_prompt": False}


def call(block, index, content, **changes):
    row = {"block": block, "index": index, "seconds": 1.0 + index / 10, "prompt_n": 900, "cached_tokens": 0, "output_tokens": 12}
    row.update(changes)
    if content is not None:
        row["content"] = content
    return row


def test_summary_counts_returns_per_block_and_sees_whether_the_first_call_stands_apart():
    calls = [call("verbatim", 1, "first"), call("verbatim", 2, "second"), call("verbatim", 3, "second"), call("cold", 1, "first"), call("cold", 2, "first")]
    summary = summarise(calls)
    assert (summary["calls"], summary["returned"], summary["failed"]) == (5, 5, 0)
    assert summary["blocks"]["verbatim"] == {"calls": 3, "returned": 3, "failed": 0, "returns": 2, "first_return": variant("first"), "returns_after_the_first": 1,
                                             "first_differs_from_the_rest": True, "seconds": [1.1, 1.2, 1.3], "prompt_n": [900, 900, 900],
                                             "cached_tokens": [0, 0, 0], "output_tokens": [12, 12, 12]}
    cold = summary["blocks"]["cold"]
    assert cold["returns"] == 1 and cold["first_differs_from_the_rest"] is False


def test_a_failed_call_is_kept_and_counted_apart_from_the_returns():
    summary = summarise([call("block", 1, None, error="OSError: HTTP 500: refused"), call("block", 2, "later")])
    block = summary["blocks"]["block"]
    assert (summary["calls"], summary["returned"], summary["failed"]) == (2, 1, 1)
    assert (block["calls"], block["returned"], block["failed"], block["returns"]) == (2, 1, 1, 1)
    assert block["first_return"] == variant("later") and block["first_differs_from_the_rest"] is False


def test_variant_separates_contents_only_by_their_text():
    assert variant("same") == variant("same") and len(variant("same")) == 12
    assert variant("same") != variant("other") and variant('{"a": 1, "b": 2}') != variant('{"b": 2, "a": 1}')


def test_the_payload_is_the_saved_request_unless_the_cache_is_switched_off():
    digest = lambda value: hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()  # noqa: E731
    assert request_payload(BODY, no_cache=False) == BODY and digest(request_payload(BODY, no_cache=False)) == digest(BODY)
    assert request_payload(BODY, no_cache=True) == {**BODY, "cache_prompt": False} and BODY == dict(BODY)


def test_replay_records_every_call_and_stops_at_a_failure():
    calls = replay(BODY, 3, "verbatim", post=lambda payload: ANSWER)
    assert [item["index"] for item in calls] == [1, 2, 3] and {item["variant"] for item in calls} == {variant('{"a": "b"}')}
    assert (calls[0]["prompt_n"], calls[0]["cached_tokens"], calls[0]["output_tokens"], calls[0]["finish_reason"]) == (900, 0, 12, "stop")
    assert calls[0]["usage"] == ANSWER["usage"] and calls[0]["timings"] == ANSWER["timings"] and "seconds" in calls[0]
    seen = []

    def refuse(payload):
        seen.append(payload)
        raise OSError("HTTP 500: refused")

    failed = replay(BODY, 3, "cold", post=refuse, no_cache=True)
    assert len(failed) == 1 and failed[0]["error"] == "OSError: HTTP 500: refused" and "content" not in failed[0]
    assert seen == [{**BODY, "cache_prompt": False}]


def _ordered_request(*fields):
    schema = {"type": "object", "required": sorted(fields),
              "properties": {key: {"type": "string", "description": "schema-value"} for key in fields}}
    return {**BODY, "response_format": {"type": "json_schema", "json_schema": {"name": "research", "schema": schema}}}


def _text_answer(text):
    return {**ANSWER, "choices": [{"message": {"content": text}, "finish_reason": "stop"}]}


def test_replay_observes_actual_schema_order_even_when_the_canonical_digest_is_identical():
    from scripts.strategy_stability import request_digests

    first = _ordered_request("z", "a")
    second = _ordered_request("a", "z")
    assert request_digests(first) == request_digests(second)
    seen = []
    content = '{"z":"sample-value","a":"other-value"}'

    def post(payload):
        seen.append(json.dumps(payload, ensure_ascii=False))
        return _text_answer(content)

    expected = [json.dumps(body, ensure_ascii=False) for body in (first, second)]
    match, mismatch = [replay(body, 1, "verbatim", post)[0] for body in (first, second)]
    assert seen == expected
    _assert_order(match, [1, 0], [1, 0], "match")
    _assert_order(mismatch, [0, 1], [1, 0], "mismatch")
    assert match["content"] == mismatch["content"] == content
    assert match["variant"] == mismatch["variant"] == variant(content)


def test_replay_records_each_return_independently_and_keeps_the_request_on_failure():
    body = _ordered_request("z", "a")
    contents = ['{"a":{"inner":"sample-value"},"z":[]}', '{"z":', '["sample-value"]', '{"z":1,"a":2}']
    pending = iter(contents)
    sent = []

    def post(payload):
        sent.append(json.dumps(payload))
        text = next(pending, None)
        if text is None:
            raise OSError("refused")
        return _text_answer(text)

    expected = json.dumps({**body, "cache_prompt": False})
    calls = replay(body, 6, "cold", post, no_cache=True)
    assert sent == [expected] * 5 and "cache_prompt" not in body
    assert [row["content"] for row in calls[:-1]] == contents
    assert [row["variant"] for row in calls[:-1]] == list(map(variant, contents))
    _assert_order(calls[0], [1, 0], [0, 1], "mismatch")
    _assert_order(calls[1], [1, 0], None, "unavailable")
    _assert_order(calls[2], [1, 0], None, "unavailable")
    _assert_order(calls[3], [1, 0], [1, 0], "match")
    _assert_order(calls[4], [1, 0], None, "unavailable")
    assert calls[-1]["error"] == "OSError: refused" and "content" not in calls[-1]
    totals = summarise(calls)["blocks"]["cold"]
    assert (totals["calls"], totals["returned"], totals["returns"], totals["failed"]) == (5, 4, 4, 1)


def test_replay_without_a_schema_cannot_infer_a_match_from_the_answer():
    row = replay(BODY, 1, "legacy", post=lambda payload: ANSWER)[0]
    assert row["field_order"]["request"] is None
    assert row["field_order"]["status"] == "unavailable"


def _assert_order(row, request, output, status):
    order = row["field_order"]
    assert (order["request"], order["output"], order["status"]) == (request, output, status)
    saved = json.dumps(order)
    for marker in ('"z"', '"a"', '"m"', "schema-value", "sample-value", "other-value", "inner", "unexpected-key", "brief"):
        assert marker not in saved


def test_replay_never_copies_unexpected_keys_or_values_into_order_metadata():
    body = _ordered_request("z", "a", "m")
    content = '{"z":"sample-value","unexpected-key":"other-value","m":0}'
    row = replay(body, 1, "verbatim", post=lambda payload: _text_answer(content))[0]
    _assert_order(row, [2, 0, 1], [2, -1, 1], "mismatch")


def test_replay_rejects_null_content_and_never_credits_a_cut_short_answer():
    body = _ordered_request("a")
    broken = replay(body, 2, "invalid", lambda _: _text_answer(None))
    assert len(broken) == 1 and "error" in broken[0]
    assert broken[0]["output_tokens"] == 12 and broken[0]["prompt_tokens"] == 900
    _assert_order(broken[0], [0], None, "unavailable")
    answer = _text_answer('{"a":"valid"}')
    answer["choices"][0]["finish_reason"] = "length"
    short = replay(body, 1, "short", lambda _: answer)
    _assert_order(short[0], [0], None, "unavailable")
    assert short[0]["output_tokens"] == 12
    assert summarise(short)["blocks"]["short"]["field_order"]["unavailable"] == 1


def test_replay_cli_appends_without_changing_legacy_or_contacting_a_model(tmp_path, monkeypatch, capsys):
    from scripts import model_replay

    request = _ordered_request("z", "a")
    saved, out = tmp_path / "saved.json", tmp_path / "calls.json"
    saved.write_text(json.dumps({"bodies": [{"key": "case", "sent": request}]}), encoding="utf8")
    old = call("block", 1, "legacy")
    out.write_text(json.dumps([old]), encoding="utf8")
    sent = []

    def send(url, payload):
        sent.append(payload)
        return _text_answer('{"z":"sample-value","a":"other-value"}')

    monkeypatch.setenv("AMC_LOCAL_MODEL_URL", "http://127.0.0.1:1")
    monkeypatch.setattr(model_replay, "send", send)
    monkeypatch.setattr(model_replay.sys, "argv", ["model_replay.py", "--bodies", str(saved), "--body", "case",
                                                   "--block", "block", "--repeats", "1", "--no-cache", "--out", str(out)])
    model_replay.main()
    rows = json.loads(out.read_text(encoding="utf8"))
    assert rows[0] == old and len(rows) == 2 and sent == [dict(request, cache_prompt=False)]
    _assert_order(rows[1], [1, 0], [1, 0], "match")
    assert summarise(rows)["field_order"] == {"match": 1, "mismatch": 0, "unavailable": 1}
    assert json.loads(capsys.readouterr().out)["field_order"] == {"match": 1, "mismatch": 0, "unavailable": 0}
