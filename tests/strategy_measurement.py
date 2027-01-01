"""WF-03 lab measurement, shared by the first return, stability, QA and benchmark journeys."""
from time import monotonic, sleep

from app.pool_worker import report
from app.workforce_gateway import GatewayError, infer
from scripts.field_order import field_order
from scripts.strategy_stability import request_digests


def output_values(attempt):
    output = attempt.get("raw_output")
    return output.values() if isinstance(output, dict) else ()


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
