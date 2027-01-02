"""WF-03 lab measurement, shared by the first return, stability, QA and benchmark journeys."""
from hashlib import sha256
import json
from time import monotonic, sleep
from types import SimpleNamespace
from unittest.mock import patch

import httpx

from app import workforce_gateway
from app.pool_worker import report
from app.system_guards import receive
from app.workforce_gateway import GatewayError, infer
from scripts.field_order import field_order
from scripts.model_replay import server_state
from scripts.strategy_stability import request_digests


def output_values(attempt):
    output = attempt.get("raw_output")
    return output.values() if isinstance(output, dict) else ()


def product_call(config, body):
    """The pool worker's own call, with what left the process and the server's account of it kept beside the return.

    Nothing is added to the request: whatever state the server was started in is the state that is measured.
    """
    seen = []

    class Client(httpx.Client):
        def post(self, *args, **kwargs):
            answer = super().post(*args, **kwargs)
            seen.append(answer)
            return answer

    watched = SimpleNamespace(Client=Client, TimeoutException=httpx.TimeoutException, HTTPError=httpx.HTTPError)
    with patch.object(workforce_gateway, "httpx", watched):
        output, inputs, outputs = receive(config, body)
    (answer,) = seen
    sent = json.loads(answer.request.content)
    return output, inputs, outputs, server_state(answer.json()) | {
        "sent_digest": sha256(answer.request.content).hexdigest(), "sent_keys": sorted(sent),
        "sent_properties": list(sent["response_format"]["json_schema"]["schema"]["properties"])}


def drive(lab, run_id, attempts, call=infer):
    """Take, infer and report until the run leaves the queue; every attempt is kept, failed or not.

    ``call`` is the gateway's inference; a measuring journey may pass its own to keep the server's account of the call.
    """
    deadline = monotonic() + 300
    while monotonic() < deadline and lab.states()[0] in ("queued", "running"):
        if lab.consume() or lab.dispatch():
            continue
        job = None
        for worker in lab.workers:
            job = worker.take()
            if job:
                break
        if not job:
            sleep(0.1)
            continue
        assert job["run"] == run_id
        entry = {"attempt_id": job["id"], "skill": job["body"]["response_format"]["json_schema"]["name"], "messages": job["body"]["messages"],
                 **request_digests(job["body"])}
        started = monotonic()
        try:
            result = call(lab.config, job["body"])
            output, inputs, outputs = result[:3]
            entry.update(input_tokens=inputs, output_tokens=outputs, raw_output=output)
            if len(result) > 3:
                entry["server"] = result[3]
            assert report(worker.conn, job, [output, inputs, outputs])
            entry["reported"] = True
        except GatewayError as exc:
            entry["error"] = str(exc)
            if exc.usage:
                entry.update(input_tokens=exc.usage[1], output_tokens=exc.usage[2])
            assert report(worker.conn, job, result=exc.usage, error=str(exc))
        finally:
            entry["seconds"] = round(monotonic() - started, 3)
            # Read the effective properties after the gateway has prepared the request.
            entry["field_order"] = field_order(job["body"], entry.get("raw_output"))
            attempts.append(entry)
