"""Run against the detached Phase A checkout. The loopback responder is not a model."""

from contextlib import contextmanager
import io
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import sqlite3
import tempfile
from threading import Thread
import unittest
from unittest.mock import patch
import os

import evidence
import study

CANDIDATE = Path(os.environ["AMC_MI04_CANDIDATE"])
RECORDS = study.corpus(CANDIDATE)


@contextmanager
def server(payload, status=200, extra=0):
    calls = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            calls.append(self.rfile.read(int(self.headers["Content-Length"])))
            self.send_response(status)
            self.send_header("Content-Length", str(len(payload) + extra))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args):
            pass

    with HTTPServer(("127.0.0.1", 0), Handler) as s:
        thread = Thread(target=s.serve_forever, daemon=True)
        thread.start()
        try:
            yield study.gateway.Gateway("local", "amc-local", f"http://127.0.0.1:{s.server_port}/v1", 0, 0, 90), calls
        finally:
            s.shutdown()
            thread.join()


class Study(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {k: "offline-test" for k in ("GITHUB_SHA", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "RUNNER_OS", "RUNNER_ARCH")})
        env.start()
        self.addCleanup(env.stop)

    def test_baseline_and_limits(self):
        self.assertEqual(len(RECORDS), 8)
        for r in RECORDS:
            self.assertEqual(study.assemble(r), r["output"]["result"])
            self.assertEqual(study.assemble(r, r["reference"]), r["output"]["result"])
        self.assertEqual(sum(study.gateway.reserve_tokens(r["request"]) for r in RECORDS), 32381)
        self.assertEqual(sum(r["request"]["max_tokens"] for r in RECORDS), 4096)

    def test_reviewer_findings_are_preserved(self):
        selected = [r for r in RECORDS if study.assemble(r)["method"]]
        self.assertEqual(len(selected), 4)
        for r in selected:
            self.assertEqual(study.assemble(r, {"method": "HOLD", "citations": []})["decision"], "HOLD")
            with self.assertRaisesRegex(ValueError, "unsupported_method"):
                study.assemble(r, {"method": r["reference"]["method"], "citations": []})
        with self.assertRaisesRegex(ValueError, "invalid_response_schema"):
            study.assemble(RECORDS[0], None)

    def test_first_return(self):
        body = RECORDS[0]["request"]
        for status, reason, text, err in (
            (200, "stop", '{"method":"HOLD","citations":[]}', None),
            (200, "stop", "not-json", "provider_or_format"),
            (200, "length", "partial", "incomplete_output"),
            (503, "stop", "error", "provider_or_format"),
        ):
            with self.subTest(status=status, reason=reason, text=text), tempfile.TemporaryDirectory() as folder:
                payload = json.dumps(
                    {"usage": {"prompt_tokens": 41, "completion_tokens": 9}, "choices": [{"finish_reason": reason, "message": {"content": text}}]}
                ).encode()
                path = Path(folder) / "SC01.raw"
                with server(payload, status) as (cfg, calls):
                    if err:
                        with self.assertRaisesRegex(study.gateway.GatewayError, err):
                            study.first_return(cfg, body, path)
                    else:
                        raw, inputs, outputs = study.first_return(cfg, body, path)
                        self.assertEqual(raw, json.loads(text))
                        self.assertEqual((inputs, outputs), (41, 9))
                self.assertEqual(len(calls), 1)
                self.assertEqual(json.loads(calls[0]), {**body, "seed": 42})
                self.assertEqual(json.loads(path.with_suffix(".request.json").read_bytes())["wire_body_sha256"], study.sha(calls[0]))
                self.assertEqual(path.read_bytes(), payload)

    def test_incomplete_http_entity(self):
        with tempfile.TemporaryDirectory() as folder, server(b"partial-body", extra=10) as (cfg, calls):
            path = Path(folder) / "SC01.raw"
            with self.assertRaises(study.gateway.GatewayError):
                study.first_return(cfg, RECORDS[0]["request"], path)
            self.assertEqual(len(calls), 1)
            self.assertEqual(path.read_bytes(), b"partial-body")
            self.assertFalse(json.loads(path.with_suffix(".http.json").read_bytes())["complete"])

    def test_single_settlement(self):
        with sqlite3.connect(":memory:") as db:
            study.init_db(db)
            b = RECORDS[0]["request"]
            cfg = study.gateway.Gateway("local", "amc-local", "http://127.0.0.1/v1", 0, 0, 90)
            study.reserve(db, "SC01", b)
            with self.assertRaises(sqlite3.IntegrityError):
                study.reserve(db, "SC01", b)
            with self.assertRaises(study.gateway.GatewayError):
                study.settle(db, "SC01", b, cfg, (None, 10))
            self.assertEqual(db.execute("SELECT state FROM charges").fetchone(), ("HELD",))
            study.settle(db, "SC01", b, cfg, (41, 9))
            with self.assertRaisesRegex(ValueError, "duplicate_or_unreserved"):
                study.settle(db, "SC01", b, cfg, (41, 9))
            self.assertEqual(db.execute("SELECT input_tokens,output_tokens FROM charges").fetchall(), [(41, 9)])

    def test_interrupted_slot_and_intact_denominator(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "study"
            evidence.initialize(out)
            with evidence.closing(sqlite3.connect(out / "usage.sqlite")) as db:
                study.init_db(db)
                study.reserve(db, "SC01", RECORDS[0]["request"])
            matrix = json.loads((out / "matrix.json").read_bytes())
            matrix["SC01"]["state"] = "ISSUED"
            study.record(out / "matrix.json", matrix)
            evidence.reconcile(out)
            audit = json.loads((out / "accounting.json").read_bytes())
            self.assertEqual((audit["settled"], audit["unresolved"]), (0, ["SC01"]))
            self.assertEqual(sum(s["state"] == "NOT_RUN" for s in audit["slots"].values()), 7)

    def test_evidence_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "out"
            evidence.initialize(out)
            self.assertEqual(set(json.loads((out / "matrix.json").read_bytes())), set(study.CASES))
            (out / "forbidden.txt").write_text("must not appear in the package")
            capture = io.StringIO()
            with patch("sys.stdout", capture):
                evidence.seal(out)
            log = Path(temp) / "log.txt"
            log.write_text(capture.getvalue())
            evidence.recover(log, Path(temp) / "result.zip")
            with evidence.zipfile.ZipFile(Path(temp) / "result.zip") as z:
                self.assertNotIn("forbidden.txt", z.namelist())
                self.assertEqual(len(json.loads(z.read("matrix.json"))), 8)

    def test_eight_slot_driver(self):
        # Local HTTP responder exercises the whole study without a model or production ledger.
        quotes = iter([json.dumps(r["reference"]) for r in RECORDS])
        original = study.first_return

        def exchange(cfg, body, path):
            content = next(quotes)
            if path.stem == "SC02":
                content = "invalid json"
            if path.stem == "SC03":
                content = '{"method":"operation_vs_permission","citations":[]}'
            payload = json.dumps(
                {"choices": [{"finish_reason": "stop", "message": {"content": content}}], "usage": {"prompt_tokens": 50, "completion_tokens": 9}}
            ).encode()
            with server(payload) as (local, calls):
                result = original(local, body, path)
                self.assertEqual(len(calls), 1)
                return result

        def metadata(_client, url):
            payload = {"total_slots": 1, "default_generation_settings": {"n_ctx": 8192}, "data": [{"id": "amc-local"}]}
            return study.httpx.Response(200, json=payload, request=study.httpx.Request("GET", url))

        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "public"
            evidence.initialize(out)
            with patch.object(study, "first_return", exchange), patch.object(study.httpx.Client, "get", metadata), patch.object(study, "signal") as timer:
                study.execute(CANDIDATE, out, study.time.monotonic() + 1000)
                self.assertEqual(timer.alarm.call_count, 16)
            matrix = json.loads((out / "matrix.json").read_bytes())
            self.assertEqual(matrix["SC02"]["validator"], {"status": "NOT_RUN", "reason": "provider_or_format"})
            self.assertEqual(matrix["SC03"]["validator"], {"status": "REJECTED", "reason": "unsupported_method"})
            self.assertEqual(matrix["SC01"]["strategy"]["decision"], "HOLD")
            self.assertEqual(len(list(out.glob("SC*.raw"))), 8)
            evidence.reconcile(out)
            audit = json.loads((out / "accounting.json").read_bytes())
            self.assertEqual(audit["settled"], 8)
            self.assertEqual(audit["unresolved"], [])
            self.assertTrue(all(v["matches_raw"] for v in audit["slots"].values()))


if __name__ == "__main__":
    unittest.main()
