"""Single-attempt Phase B study. The fixture archive is read-only and grants no product rights."""

from receipts import sha, encode, verify
from observer import admit
from contextlib import closing
import json
import os
from pathlib import Path
import signal
import sqlite3
import sys
import time
from unittest.mock import patch

import httpx
from app import workforce_gateway as gateway
from scripts import wf03_semantic_adapter as d3, wf03_semantic_evidence as semantics

HEAD = "782f2ed6115a36cbfb7945d70da26f9ab7ba9794"
TREE = "30f322e312aa308f55a8d45355603a825b84bef8"
MANIFEST = "06ee8e4ee53ecb6ff116ee1ae8d0fcce90a83f56650cc6a59c0c2c89522bc3b1"
CASES = tuple(f"SC{i:02}" for i in range(1, 9))
MODEL = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
ENGINE = "ghcr.io/ggml-org/llama.cpp:server@sha256:20db01dc9a92bff54a5b9fe4078caa52be6a0c1fa73859c6449e25b9cb67f998"


def record(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(encode(value) + b"\n")
    tmp.replace(path)


def corpus(checkout, *, historical_handoff=None):
    directory = checkout / "docs/evaluation/mi-sprint04"
    raw = (directory / "MANIFEST.json").read_bytes()
    if sha(raw) != MANIFEST:
        raise ValueError("manifest_digest")
    files = json.loads(raw)["files"]
    if len(files) != 20 or len({f["path"] for f in files}) != 20:
        raise ValueError("manifest_count")
    for f in files:
        path = historical_handoff if historical_handoff is not None and f["path"] == "HANDOFF.md" else checkout / f["path"]
        data = path.read_bytes()
        if len(data) != f["bytes"] or sha(data) != f["sha256"]:
            raise ValueError("member_digest")
    budgets = json.loads((directory / "BUDGET.json").read_bytes())["cases"]
    records = [json.loads((directory / "replay" / (key + ".json")).read_bytes()) for key in CASES]
    for key, r, budget in zip(CASES, records, budgets, strict=True):
        body = r["request"]
        source = json.loads(body["messages"][1]["content"])
        if (
            r["case"] != key
            or budget["case"] != key
            or r["arms"]["B"] != "absent"
            or body["model"] != "amc-local"
            or body["max_tokens"] != 512
            or set(source) != {"buyer", "objective", "buyer_action", "sources"}
            or gateway.reserve_tokens(body) != budget["input_token_reservation"]
        ):
            raise ValueError("request_admission")
    if sum(gateway.reserve_tokens(r["request"]) for r in records) != 32381:
        raise ValueError("total_reservation")
    return records


RULES_ONLY = object()


def projection(r):
    # The permission for this study covers fixed synthetic archive reads only. No live workspace writes.
    baseline = r["output"]["result"]
    keyed = {c["handle"]: c for field in ("facts", "observations", "unclassified_sources") for c in baseline[field]}
    context = json.loads(r["request"]["messages"][1]["content"])
    claims = []
    for source in context["sources"]:
        c = dict(keyed[source["id"]])
        if c["wording"] != source["text"] or c["complete_lines"] != source["qualified_lines"]:
            raise ValueError("source_binding")
        c["kind"] = c.pop("projection_kind")
        claims.append(c)
    sheet = dict(
        scope=dict(audience=context["buyer"], objective=context["objective"]), claims=claims, measurement=baseline["measurement"], handoff=baseline["handoff"]
    )
    if any(sheet[k]["execution_authorized"] is not False for k in ("measurement", "handoff")):
        raise ValueError("archive_authority")
    return sheet, context


def assemble(r, raw=RULES_ONLY):
    sheet, _ = projection(r)
    baseline = r["output"]["result"]
    edges = semantics.relations(sheet["claims"])
    method, reason = semantics.decide(edges)
    chosen = method
    if raw is not RULES_ONLY:
        proposal = d3.validate(raw, sheet, edges, method)
        chosen = None if proposal.method == "HOLD" else method
    if not chosen and method:
        reason = "proposal_abstained"
    result = semantics.editorial(sheet, edges, chosen, reason, baseline["strategy"]["cta"])
    for pred in semantics.METHODS.get(chosen, semantics.LABEL.keys()):
        for c in result["observations"]:
            if not any(e["handle"] == c["handle"] and e["predicate"] == pred for e in edges):
                edges.append(semantics.edge(c, c["wording"], pred, "insufficient"))
    return result


def init_db(db):
    db.execute(
        "CREATE TABLE charges(slot TEXT PRIMARY KEY, request_digest TEXT NOT NULL, state TEXT NOT NULL, input_tokens INTEGER, output_tokens INTEGER, microusd INTEGER, raw_digest TEXT, wire_digest TEXT, transport_digest TEXT)"
    )
    db.commit()


def reserve(db, key, body):
    with db:
        db.execute("INSERT INTO charges VALUES(?,?, 'HELD',NULL,NULL,NULL,NULL,NULL,NULL)", (key, sha(encode(body))))


def settle(db, key, body, cfg, path):
    inputs, outputs, finish, raw, wire, transport = verify(path, sha(encode(body)))
    price = gateway.measured_cost(cfg, body, inputs, outputs)
    with db:
        row = db.execute(
            "UPDATE charges SET state='SETTLED',input_tokens=?,output_tokens=?,microusd=?, raw_digest=?, wire_digest=?, transport_digest=? WHERE slot=? AND request_digest=? AND state='HELD'",
            (inputs, outputs, price, raw, wire, transport, key, sha(encode(body))),
        )
        if row.rowcount != 1:
            raise ValueError("duplicate_or_unreserved_usage")
    return inputs, outputs, price, finish


def first_return(cfg, body, path):
    """Tap the real HTTP response before Gateway parses status, JSON, finish reason or usage."""

    def check_request(req):
        heartbeat = admit(Path("/control"))
        if req.url != cfg.url + "/chat/completions" or req.method != "POST" or json.loads(req.content) != {**body, "seed": 42}:
            raise ValueError("wire_request_mismatch")
        record(
            path.with_suffix(".request.json"),
            {
                "admission_sequence": heartbeat["sequence"],
                "sent_mono": time.monotonic(),
                "wire_utf8": req.content.decode("utf-8"),
                "wire_body_sha256": sha(req.content),
                "request_digest": sha(encode(body)),
            },
        )

    class RecordingClient(httpx.Client):
        def send(self, request, **kwargs):
            check_request(request)
            response = super().send(request, **{**kwargs, "stream": True})
            complete = False
            try:
                with path.open("xb") as f:
                    for chunk in response.iter_bytes():
                        f.write(chunk)
                        f.flush()
                    os.fsync(f.fileno())
                complete = True
            finally:
                response.close()
                if path.exists():
                    data = path.read_bytes()
                    record(path.with_suffix(".http.json"), {"status": response.status_code, "bytes": len(data), "sha256": sha(data), "complete": complete})
            return httpx.Response(response.status_code, content=data, request=request)

    # Applies to this single-process, one-request lab client only.
    with patch.object(gateway.httpx, "Client", RecordingClient):
        return gateway.infer(cfg, body)


def wall_timeout(_signum, _frame):
    raise TimeoutError("absolute_call_deadline")


def execute(checkout, out, deadline, matched=None):
    load = corpus if matched is None else matched.corpus
    records = load(checkout)
    cfg = gateway.Gateway("local", "amc-local", "http://127.0.0.1:8080/v1", 0, 0, 90)
    with closing(sqlite3.connect(out / "usage.sqlite")) as db:
        init_db(db)
        matrix = json.loads((out / "matrix.json").read_bytes())
        for r in records:
            baseline = assemble(r)
            if baseline != r["output"]["result"]:
                raise ValueError("baseline_reconstruction")
            matrix[r["case"]].update(
                deterministic_baseline=baseline,
                manifest=r["output"]["manifest"],
                request_digest=sha(encode(r["request"])),
                prompt_digest=sha(encode(r["request"]["messages"])),
            )
        record(out / "matrix.json", matrix)
        with httpx.Client(timeout=3, trust_env=False) as client:
            for attempt in range(45):
                try:
                    if client.get("http://127.0.0.1:8080/health").status_code == 200:
                        break
                except httpx.ConnectError:
                    pass
                time.sleep(1)
            else:
                raise ValueError("engine_not_ready")
            props = client.get("http://127.0.0.1:8080/props")
            props.raise_for_status()
            config = props.json()
            context = config["default_generation_settings"]["n_ctx"]
            ids = [m["id"] for m in client.get(cfg.url + "/models").raise_for_status().json()["data"]]
            if context != 8192 or config["total_slots"] != 1 or cfg.model not in ids:
                raise ValueError("context_or_alias")
            metadata = dict(n_ctx=context, slots=1, model_alias=cfg.model)
            if matched is not None:
                metadata.update(matched.tokenizer(client, records, context))
            record(out / "context.json", metadata)
        for i, r in enumerate(records):
            key, body = r["case"], r["request"]
            if time.monotonic() + 90 >= deadline:
                raise TimeoutError("preserve_cleanup_budget")
            admit(Path("/control"))
            slot = matrix[key]
            slot.update(state="ISSUED", gateway_payload_digest=sha(encode({**body, "seed": 42})), input_reservation=gateway.reserve_tokens(body))
            reserve(db, key, body)
            record(out / "matrix.json", matrix)
            path = out / (key + ".raw")
            started = time.monotonic()
            try:
                signal.signal(signal.SIGALRM, wall_timeout)
                signal.alarm(90)
                try:
                    raw, _, _ = first_return(cfg, body, path)
                    error = None
                except gateway.GatewayError as exc:
                    error = str(exc)
                finally:
                    signal.alarm(0)
                    slot["return_mono"] = time.monotonic()
                    slot["latency_ms"] = round((slot["return_mono"] - started) * 1000, 3)
                slot["gateway"] = {"status": "REJECTED" if error else "RETURNED", "reason": error}
                if not path.exists():
                    raise ValueError("missing_first_return")
                slot["raw_sha256"] = sha(path.read_bytes())
                try:
                    inputs, outputs, price, finish = settle(db, key, body, cfg, path)
                    slot["usage"] = dict(input_tokens=inputs, output_tokens=outputs, microusd=price)
                    slot["finish_reason"] = finish
                except (KeyError, IndexError, TypeError, ValueError, gateway.GatewayError) as exc:
                    raise ValueError("usage_or_envelope_unverified") from exc
                if matched is not None and inputs != metadata["tokenizer"][key]["tokens"]:
                    raise ValueError("tokenizer_usage_mismatch")
                if error:
                    slot.update(state="FAIL", validator={"status": "NOT_RUN", "reason": error})
                    continue
                fresh = load(checkout)[i]
                if fresh != r:
                    raise ValueError("authority_changed")
                try:
                    strategy = assemble(fresh, raw) if matched is None else matched.accept(fresh, raw)
                except ValueError as exc:
                    slot.update(state="FAIL", validator={"status": "REJECTED", "reason": str(exc)})
                else:
                    slot.update(state=strategy["decision"], validator={"status": "ACCEPTED"}, strategy=strategy)
            except Exception as exc:
                slot.update(state="FAIL", stop=type(exc).__name__, detail=str(exc)[:120])
                raise
            finally:
                record(out / "matrix.json", matrix)
                entries = db.execute("SELECT * FROM charges ORDER BY slot").fetchall()
                record(
                    out / "study-ledger.json",
                    dict(
                        columns=[
                            "slot",
                            "request_digest",
                            "state",
                            "input_tokens",
                            "output_tokens",
                            "microusd",
                            "raw_digest",
                            "wire_digest",
                            "transport_digest",
                        ],
                        rows=entries,
                    ),
                )


if __name__ == "__main__":
    profile = None
    if os.environ.get("AMC_MATCHED_ARM"):
        from matched import Profile

        profile = Profile(os.environ["AMC_MATCHED_ARM"])
    execute(Path(sys.argv[1]), Path(sys.argv[2]), float(sys.argv[3]), profile)
