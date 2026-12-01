"""Run against the detached Phase A checkout. The loopback responder is not a model."""

from contextlib import contextmanager
import io
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import sqlite3
import tempfile
import subprocess
import sys
import time
from contextlib import ExitStack
from threading import Thread
import unittest
from unittest.mock import patch
import os

import observer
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
        live_gate = patch.object(study, "admit")
        self.admission = live_gate.start()
        self.admission.return_value = {"sequence": 3}
        self.addCleanup(live_gate.stop)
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

    def test_verified_settlement_and_valid_json_on_broken_transport(self):
        body = RECORDS[0]["request"]
        payload = json.dumps(
            {
                "model": "amc-local",
                "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": "{}"}}],
                "usage": {"prompt_tokens": 41, "completion_tokens": 9},
            }
        ).encode()
        for extra in (10, 0):
            with (
                self.subTest(extra=extra),
                tempfile.TemporaryDirectory() as folder,
                server(payload, extra=extra) as (cfg, calls),
                sqlite3.connect(":memory:") as db,
            ):
                path = Path(folder) / "SC01.raw"
                study.init_db(db)
                study.reserve(db, "SC01", body)
                if extra:
                    with self.assertRaises(study.gateway.GatewayError):
                        study.first_return(cfg, body, path)
                    self.assertEqual(json.loads(path.read_bytes()), json.loads(payload))
                    with self.assertRaisesRegex(ValueError, "unverified_transport"):
                        study.settle(db, "SC01", body, cfg, path)
                    self.assertEqual(db.execute("SELECT state,input_tokens FROM charges").fetchone(), ("HELD", None))
                else:
                    study.first_return(cfg, body, path)
                    self.assertEqual(study.settle(db, "SC01", body, cfg, path), (41, 9, 0, "stop"))
                    with self.assertRaisesRegex(ValueError, "duplicate_or_unreserved"):
                        study.settle(db, "SC01", body, cfg, path)
                self.assertEqual(len(calls), 1)

    def test_truncated_first_call_stops_the_matrix(self):
        body = json.dumps(
            {
                "model": "amc-local",
                "usage": {"prompt_tokens": 7, "completion_tokens": 2},
                "choices": [{"message": {"role": "assistant", "content": "{}"}, "finish_reason": "stop"}],
            }
        ).encode()
        original = study.first_return

        def metadata(_client, url):
            return study.httpx.Response(
                200,
                json={"total_slots": 1, "default_generation_settings": {"n_ctx": 8192}, "data": [{"id": "amc-local"}]},
                request=study.httpx.Request("GET", url),
            )

        with tempfile.TemporaryDirectory() as temp, server(body, extra=1) as (cfg, calls):
            out = Path(temp) / "out"
            evidence.initialize(out)
            with (
                patch.object(study, "signal"),
                patch.object(study.httpx.Client, "get", metadata),
                patch.object(study, "first_return", side_effect=lambda _, b, p: original(cfg, b, p)),
            ):
                with self.assertRaisesRegex(ValueError, "usage_or_envelope_unverified"):
                    study.execute(CANDIDATE, out, time.monotonic() + 1000)
            self.assertEqual(len(calls), 1)
            audit = evidence.reconcile(out)
            self.assertEqual((audit["settled"], audit["unresolved"]), (0, ["SC01"]))
            self.assertEqual(audit["slots"]["SC01"]["ledger"], "HELD")
            self.assertEqual(sum(s["state"] == "NOT_RUN" for s in audit["slots"].values()), 7)
            self.assertEqual(audit["execution_verdict"], "INCOMPLETE")

    def test_invalid_envelope_cannot_settle(self):
        base = {
            "model": "amc-local",
            "usage": {"prompt_tokens": 7, "completion_tokens": 2},
            "choices": [{"message": {"role": "assistant", "content": "{}"}, "finish_reason": "stop"}],
        }
        for delta in (
            {"choices": []},
            {"model": "foreign"},
            {"usage": {"prompt_tokens": True, "completion_tokens": 2}},
            {"usage": {"prompt_tokens": 7, "completion_tokens": 2, "total_tokens": 50}},
        ):
            with (
                self.subTest(delta=delta),
                tempfile.TemporaryDirectory() as folder,
                server(json.dumps({**base, **delta}).encode()) as (cfg, _),
                sqlite3.connect(":memory:") as db,
            ):
                b = RECORDS[0]["request"]
                path = Path(folder) / "SC01.raw"
                study.init_db(db)
                study.reserve(db, "SC01", b)
                try:
                    study.first_return(cfg, b, path)
                except study.gateway.GatewayError:
                    pass
                with self.assertRaises(ValueError):
                    study.settle(db, "SC01", b, cfg, path)
                self.assertEqual(db.execute("SELECT state FROM charges").fetchone(), ("HELD",))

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

    def test_seal_unreadable_ledger_retains_eight_slots_and_raw(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "out"
            evidence.initialize(out)
            (out / "usage.sqlite").write_bytes(b"not a SQLite database")
            (out / "SC01.raw").write_bytes(b"first return")
            capture = io.StringIO()
            with patch("sys.stdout", capture):
                report = evidence.seal(out)
            self.assertEqual(report["execution_verdict"], "INCOMPLETE")
            self.assertEqual(set(report["slots"]), set(study.CASES))
            log = Path(temp) / "log"
            log.write_text(capture.getvalue())
            archive = Path(temp) / "sealed.zip"
            evidence.recover(log, archive)
            with evidence.zipfile.ZipFile(archive) as z:
                self.assertEqual(z.read("SC01.raw"), b"first return")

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
                {
                    "model": "amc-local",
                    "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": content}}],
                    "usage": {"prompt_tokens": 50, "completion_tokens": 9},
                }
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
            self.assertEqual(audit["execution_verdict"], "INCOMPLETE")
            study.record(
                out / "cleanup.json",
                dict(
                    live="success",
                    lab_containers_removed=True,
                    dependencies_removed=True,
                    weights_removed=True,
                    removed=dict.fromkeys(("prep", "engine", "client"), "offline-test-id"),
                ),
            )
            with patch.object(evidence, "coverage", return_value=True):
                verdict = evidence.reconcile(out)
                self.assertEqual(verdict["execution_verdict"], "COMPLETE")
                self.assertEqual(verdict["model_quality_verdict"], "PENDING_INDEPENDENT_REVIEW")

            for filename, field, value in (
                ("SC01.http.json", "complete", False),
                ("SC01.http.json", "bytes", 1),
                ("SC01.http.json", "status", 503),
                ("SC01.request.json", "request_digest", "0" * 64),
                ("SC01.request.json", "wire_body_sha256", "0" * 64),
            ):
                p = out / filename
                orig = p.read_bytes()
                with self.subTest(receipt=filename, field=field):
                    study.record(p, {**json.loads(orig), field: value})
                    self.assertIn("SC01", evidence.reconcile(out)["unresolved"])
                p.write_bytes(orig)
            with evidence.closing(sqlite3.connect(out / "usage.sqlite")) as db:
                db.execute("UPDATE charges SET raw_digest='invalid' WHERE slot='SC01'")
                db.commit()
            self.assertIn("SC01", evidence.reconcile(out)["unresolved"])


class Watchdog(unittest.TestCase):
    def row(self, t=100):
        return dict(
            sequence=3,
            monotonic=t,
            available_kib=3 * 1024**2,
            disk_free=5 * observer.GIB,
            volumes=dict.fromkeys(("lab", "workspace", "docker"), 5 * observer.GIB),
            engine_rss_kib=200,
            engine_pid=20,
            engine_generation=12,
            observer_pid=34,
            cpu_ticks=[100, 0, 0, 100, 0, 0, 0, 0],
        )

    def test_resources_and_continuity(self):
        prev = self.row()
        for delta in (
            dict(available_kib=2 * 1024**2 - 1),
            dict(disk_free=observer.GIB, volumes=dict.fromkeys(prev["volumes"], observer.GIB)),
            dict(engine_rss_kib=0),
            dict(cpu_ticks=[]),
            dict(volumes={}),
            dict(monotonic=104),
            dict(cpu_ticks=[0] * 8),
        ):
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                observer.assess({**prev, "monotonic": 101, **delta}, prev, None)
        since = None
        with self.assertRaisesRegex(ValueError, "host_cpu_saturated"):
            for i in range(1, 17):
                row = {**prev, "monotonic": 100 + i, "cpu_ticks": [100 + 20 * i, 0, 0, 100, 0, 0, 0, 0]}
                since = observer.assess(row, prev, since)
                prev = row

    def test_admission(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            for delta in (dict(sequence=2), dict(monotonic=95), dict(monotonic=101)):
                with self.subTest(delta=delta), self.assertRaises(ValueError):
                    observer.write(folder / "beat.json", {**self.row(), **delta})
                    observer.admit(folder, 100)
            observer.write(folder / "beat.json", self.row())
            self.assertEqual(observer.admit(folder, 100)["sequence"], 3)
            observer.write(folder / "stop.json", {})
            with self.assertRaisesRegex(ValueError, "observer_stop"):
                observer.admit(folder, 100)

    def test_observer_exit_stops_inflight_children(self):
        # Real local child processes exercise watchdog interruption. Docker ownership/readback is a test double.
        popen = subprocess.Popen
        with tempfile.TemporaryDirectory() as temp, ExitStack() as stack:
            lab = Path(temp)
            (lab / "control").mkdir()
            (lab / "out").mkdir()
            children = {}

            def spawn(role):
                child = popen([sys.executable, "-c", "import time; time.sleep(60)"])
                children[role] = child
                stack.callback(child.wait)
                stack.callback(child.kill)
                return child

            engine = spawn("engine")
            ids = {"engine": "a" * 64, "client": "b" * 64}

            def start(args):
                if args[0] == "docker":
                    child = spawn("client")
                    children["sampler"].terminate()
                    children["sampler"].wait(3)
                    return child
                child = spawn("sampler")
                observer.write(lab / "control/beat.json", {**self.row(time.monotonic()), "observer_pid": child.pid, "engine_pid": engine.pid})
                return child

            kills = []

            def docker(cmd, *args):
                role = next(r for r, v in ids.items() if v == args[-1])
                if cmd == "kill":
                    kills.append(role)
                    children[role].kill()
                    children[role].wait(3)
                    return ids[role]
                return str(engine.pid) if "Pid" in args[-2] else "true"

            with (
                patch.object(observer, "resource", side_effect=lambda lab, role: ids[role]),
                patch.object(observer, "process_generation", return_value=12),
                patch.object(observer, "docker", side_effect=docker),
                patch.object(observer.subprocess, "Popen", side_effect=start),
            ):
                with self.assertRaisesRegex(ValueError, "observer_exit"):
                    observer.supervise(lab, time.monotonic() + 6)
            self.assertEqual(kills, ["engine", "client"])
            self.assertIsNotNone(children["client"].poll())
            self.assertEqual(json.loads((lab / "out/observer-stop.json").read_bytes())["reason"], "observer_exit")

    def test_foreign_identity_blocks_cleanup(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, {"LIVE": "failure", "GITHUB_RUN_ID": "1", "GITHUB_RUN_ATTEMPT": "1"}):
            lab = Path(temp)
            (lab / "out").mkdir()
            (lab / "client.cid").write_text("a" * 64)
            with patch.object(observer, "docker", return_value="a" * 64 + " 2-1-client") as cli, self.assertRaisesRegex(ValueError, "foreign_resource"):
                observer.cleanup(lab)
            self.assertEqual([c.args[0] for c in cli.call_args_list], ["inspect"])
            self.assertNotIn("lab_containers_removed", json.loads((lab / "out/cleanup.json").read_bytes()))

    def test_sealer_checks_request_window(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            rows = [{**self.row(100 + i), "sequence": i + 1, "cpu_ticks": [100 + i, 0, 0, 100 + i, 0, 0, 0, 0]} for i in range(5)]
            (out / "resources.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
            study.record(out / "SC01.request.json", {"sent_mono": 102.4, "admission_sequence": 3})
            matrix = {"SC01": {"state": "HOLD", "return_mono": 104.1}}
            self.assertTrue(evidence.coverage(out, matrix))
            matrix["SC01"]["return_mono"] = 109
            self.assertFalse(evidence.coverage(out, matrix))
            rows[2]["sequence"] = 9
            (out / "resources.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
            self.assertFalse(evidence.coverage(out, {"SC01": {"state": "NOT_RUN"}}))

    def test_cleanup_removes_only_verified_ids_and_files(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {"GITHUB_RUN_ID": "77", "GITHUB_RUN_ATTEMPT": "1", "LIVE": "success"}):
            lab = Path(folder)
            (lab / "out").mkdir()
            owned = dict(client="1" * 64, engine="2" * 64, prep="3" * 64)
            for role, cid in owned.items():
                (lab / (role + ".cid")).write_text(cid)
            survivors = set(owned.values()) | {"4" * 64}

            def docker(command, *args):
                if command == "ps":
                    return "\n".join(survivors)
                cid = args[-1]
                role = next(k for k, v in owned.items() if v == cid)
                if command == "inspect":
                    if "Labels" in args[-2]:
                        return f"{cid} 77-1-{role}"
                    return json.dumps(dict(OOMKilled=False, Running=False, ExitCode=0))
                self.assertEqual(command, "rm")
                survivors.remove(cid)
                return cid

            deps = lab / "deps"
            deps.mkdir()
            weights = lab / "model.gguf"
            weights.write_bytes(b"offline")
            for path, key in ((deps, "deps"), (weights, "model")):
                st = path.stat()
                (lab / (key + ".identity")).write_text(f"{st.st_dev}:{st.st_ino}")
            with patch.object(observer, "docker", side_effect=docker):
                observer.cleanup(lab)
            self.assertEqual(survivors, {"4" * 64})
            self.assertFalse(weights.exists() or deps.exists())
            self.assertEqual(json.loads((lab / "out/cleanup.json").read_bytes())["removed"], owned)

    def test_engine_generation_changes_during_watch(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(observer, "process_generation", return_value=99):
            from unittest.mock import Mock

            sampler = Mock()
            sampler.poll.return_value = None
            start = Mock()
            with self.assertRaisesRegex(ValueError, "engine_identity_changed"):
                observer.watch(Path(temp), sampler, None, 20, 12, start, time.monotonic() + 4)
            start.assert_not_called()


if __name__ == "__main__":
    unittest.main()
