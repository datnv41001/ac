"""Exercise WF-03 measurement without a database, browser or model."""
import json
from types import SimpleNamespace
from unittest.mock import Mock

import strategy_measurement as journey
from app.workforce_gateway import GatewayError
from scripts.strategy_stability import request_digests, summarise


def test_drive_measures_each_worker_body_and_keeps_failed_attempts(monkeypatch):
    def job(number, *names):
        schema = {"type": "object", "required": sorted(names), "properties": {name: {"type": "string"} for name in names}}
        body = {"messages": [{"role": "user", "content": "synthetic prompt"}],
                "response_format": {"type": "json_schema", "json_schema": {"name": "c3_skills_strategy", "schema": schema}}}
        return {"id": number, "run": "run", "body": body}

    # Same canonical request, but the first worker sees properties in a different order from required.
    jobs = [job(1, "rationale", "positioning"), job(2, "positioning", "rationale"),
            job(3, "rationale", "positioning"), job(4, "positioning", "rationale"), job(5, "rationale", "positioning")]
    expected = request_digests(jobs[0]["body"])
    output = {"rationale": "synthetic value", "positioning": "synthetic copy"}
    server = {"prompt_n": 12}
    metered = (None, 14, 7)
    infer = Mock(side_effect=[(output, 12, 5), (output, 12, 5, server), ({"synthetic stray key": "other", **output}, 12, 6),
                              GatewayError("incomplete_output", metered), GatewayError("timeout")])
    worker = SimpleNamespace(conn=object(), take=Mock(side_effect=jobs))
    lab = SimpleNamespace(workers=[worker], config=object(), consume=lambda: False, dispatch=lambda: False,
                          states=Mock(side_effect=[["running"]] * len(jobs) + [["failed"]]))
    report = Mock(return_value=True)
    monkeypatch.setattr(journey, "report", report)
    attempts = []
    journey.drive(lab, "run", attempts, call=infer)

    assert [row["attempt_id"] for row in attempts] == [1, 2, 3, 4, 5]
    assert all(row[key] == value for row in attempts for key, value in expected.items())
    orders = [row["field_order"] for row in attempts]
    assert [(order["status"], order["request"], order["output"]) for order in orders] == [
        ("match", [1, 0], [1, 0]), ("mismatch", [0, 1], [1, 0]),
        ("mismatch", [1, 0], [-1, 1, 0]), ("unavailable", [0, 1], None), ("unavailable", [1, 0], None),
    ]
    assert not any(text in json.dumps(orders) for text in ("rationale", "positioning", "synthetic"))
    run = {"number": 1, "run": {"state": "awaiting_qa", "deliverable_id": "mock"}, "attempts": attempts}
    summary = summarise([run])
    assert summary["field_order"] == {"match": 1, "mismatch": 2, "unavailable": 2}
    assert "synthetic stray key" not in json.dumps(summary)
    assert summary["agreement"]["fields"] == 3
    assert attempts[1]["server"] == server and attempts[1]["raw_output"] == output and attempts[1]["reported"]
    assert (attempts[3]["error"], attempts[3]["input_tokens"], attempts[3]["output_tokens"]) == ("incomplete_output", 14, 7)
    assert attempts[4]["error"] == "timeout" and "input_tokens" not in attempts[4]
    assert all("raw_output" not in row for row in attempts[3:])
    assert infer.call_count == report.call_count == len(jobs)
    report.assert_any_call(worker.conn, jobs[1], [output, 12, 5])
    report.assert_any_call(worker.conn, jobs[3], result=metered, error="incomplete_output")
    report.assert_any_call(worker.conn, jobs[4], result=None, error="timeout")


def test_drive_retains_measured_order_when_reporting_fails(monkeypatch):
    import pytest

    schema = {"type": "object", "properties": {"primary": {}, "secondary": {}}}
    body = {"messages": [], "response_format": {"json_schema": {"name": "planner", "schema": schema}}}
    job = {"run": "run", "id": 1, "body": body}
    worker = SimpleNamespace(conn=object(), take=lambda: job)
    lab = SimpleNamespace(workers=[worker], config=object(), consume=lambda: False, dispatch=lambda: False,
                          states=lambda: ["running"])
    monkeypatch.setattr(journey, "report", Mock(return_value=False))

    def reorder(config, payload):
        schema["properties"] = {"secondary": {}, "primary": {}}
        return {"secondary": "ok", "primary": "ok"}, 10, 2

    attempts = []
    with pytest.raises(AssertionError):
        journey.drive(lab, "run", attempts, call=reorder)
    assert len(attempts) == 1 and not attempts[0].get("reported")
    assert attempts[0]["field_order"]["request"] == [1, 0]
    assert attempts[0]["field_order"]["status"] == "match"
    assert attempts[0]["output_tokens"] == 2


def test_wf03_records_order_independently_of_primitive_array_values():
    from app.c3_skill_library import request
    from scripts.field_order import field_order

    run = SimpleNamespace(knowledge={"sources": {"private-handle": {}}})
    for role in ("director", "research", "strategy"):
        body = request(run, "fake", node=SimpleNamespace(skill=role))
        props = body["response_format"]["json_schema"]["schema"]["properties"]
        result = dict.fromkeys(props, "synthetic")
        if role != "director":
            # Values are deliberately invalid for the provider. This metric measures only key order.
            result["source_ids"] = None
        assert field_order(body, result)["status"] == "match"
        assert field_order(body, dict(reversed(result.items())))["status"] == "mismatch"
        assert "private-handle" not in json.dumps(field_order(body, result))
    assert list(journey.output_values({"raw_output": ["bad"]})) == []


def test_the_product_call_is_the_workers_own_and_keeps_what_was_sent():
    """Measured through system_guards.receive: nothing is added to the request, and the server's reuse of its cache is read."""
    from http.server import BaseHTTPRequestHandler, HTTPServer
    import json
    from threading import Thread

    import pytest

    from app.workforce_gateway import Gateway, GatewayError
    from strategy_measurement import product_call

    got, text = [], ['{"b": "x", "a": "y"}']

    class Model(BaseHTTPRequestHandler):
        def do_POST(self):
            got.append(self.rfile.read(int(self.headers["Content-Length"])))
            reply = json.dumps({"choices": [{"finish_reason": "stop", "message": {"content": text[0]}}], "timings": {"prompt_n": 3},
                                "usage": {"prompt_tokens": 5, "completion_tokens": 2, "prompt_tokens_details": {"cached_tokens": 2}}}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(reply)))
            self.end_headers()
            self.wfile.write(reply)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Model)
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        config = Gateway("local", "amc-local", f"http://127.0.0.1:{server.server_port}/v1", 0, 0, 30)
        body = {"messages": [], "response_format": {"json_schema": {"name": "x", "schema": {"properties": {"b": {}, "a": {}}}}}}
        output, inputs, outputs, account = product_call(config, body)
        text[0] = '{"a": "\\u0000"}'
        with pytest.raises(GatewayError):  # the product's guard is on the measured path
            product_call(config, body)
    finally:
        server.shutdown()
        server.server_close()
    assert (output, inputs, outputs) == ({"b": "x", "a": "y"}, 5, 2)
    assert json.loads(got[0]) == body | {"seed": 42} and account["sent_keys"] == ["messages", "response_format", "seed"]
    # The body above names b before a; the product sends the order that system_guards.settled writes down (AD-51), and that is what is recorded.
    assert list(json.loads(got[0])["response_format"]["json_schema"]["schema"]["properties"]) == ["a", "b"]
    assert account["sent_properties"] == ["a", "b"] and (account["prompt_n"], account["cached_tokens"]) == (3, 2)
