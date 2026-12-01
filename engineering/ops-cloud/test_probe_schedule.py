"""Deterministic renderer-entry orderings; all synchronization is in the test harness."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import unittest

from contract import Stop, probe_overlap
from probe_schedule import RenderStarts


class ProbeScheduleTests(unittest.TestCase):
    def serial_entries(self, first, second):
        starts = RenderStarts([first, second])
        with ThreadPoolExecutor(max_workers=4) as pool:
            pending = {
                tenant: [pool.submit(starts.during_foreign_render, tenant, str, op)
                         for op in ("edit", "qa")] for tenant in (first, second)
            }
            starts.entered(first, first)
            self.assertEqual([f.result(timeout=2) for f in pending[second]], ["edit", "qa"])
            self.assertFalse(any(f.done() for f in pending[first]))
            starts.entered(second, second)
            self.assertEqual([f.result(timeout=2) for f in pending[first]], ["edit", "qa"])

    def test_a_starts_first(self):
        self.serial_entries("A", "B")

    def test_b_starts_first(self):
        self.serial_entries("B", "A")

    def test_overlapping_renders(self):
        starts = RenderStarts(["A", "B"])
        overlap = Barrier(4, timeout=3)
        def render(tenant):
            starts.entered(tenant, tenant)
            overlap.wait()
        with ThreadPoolExecutor(max_workers=4) as pool:
            jobs = [pool.submit(starts.during_foreign_render, tenant, overlap.wait) for tenant in ("A", "B")]
            jobs += [pool.submit(render, tenant) for tenant in ("B", "A")]
            for job in jobs:
                job.result(timeout=4)

    def test_missing_foreign_event_and_fresh_warm_batch(self):
        cold = RenderStarts(["A", "B"])
        cold.entered("A", "A")
        warm = RenderStarts(["A", "B"])
        warm.entered("B", "B")
        with self.assertRaisesRegex(Stop, "probe_event_timeout"):
            warm.during_foreign_render("B", self.fail, timeout=0)

    def test_wrong_route_does_not_signal_either_tenant(self):
        starts = RenderStarts(["A", "B"])
        with self.assertRaisesRegex(Stop, "scope_or_pin"):
            starts.entered("A", "B")
        for tenant in ("A", "B"):
            with self.assertRaisesRegex(Stop, "probe_event_timeout"):
                starts.during_foreign_render(tenant, self.fail, timeout=0)

    def test_matched_http_route_in_sync_renderer_context(self):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient
        from probe_schedule import request_ctx, trace_scope

        api = FastAPI()
        api.middleware("http")(trace_scope)
        starts = RenderStarts(["A", "B"])

        @api.post("/api/tenants/{tenant_id}/render")
        def synthetic_route(tenant_id: str):
            request = request_ctx.get()
            self.assertEqual(request.headers["x-lab-request"], "fixture-request")
            starts.entered("B", request.path_params.get("tenant_id"))
            return {"ok": True}

        with TestClient(api) as client:
            self.assertEqual(client.post("/api/tenants/B/render", headers={"x-lab-request":"fixture-request"}).status_code, 200)
        self.assertEqual(starts.during_foreign_render("A", int, "2", timeout=0), 2)
        self.assertIsNone(request_ctx.get())

    def test_single_target_has_only_a_foreign_probe(self):
        starts = RenderStarts(["A", "A"])
        starts.entered("A", "A")
        self.assertEqual(starts.during_foreign_render("B", int, "2"), 2)
        with self.assertRaisesRegex(Stop, "scope_or_pin"):
            starts.during_foreign_render("A", self.fail)

    def test_edit_and_qa_must_each_overlap_foreign_render(self):
        rows = [dict(scope=dict(tenant_id="A"), render_start=8, render_end=12),
                dict(scope=dict(tenant_id="B"), render_start=1, render_end=5)]
        pair = [dict(tenant="B", op=op, start=8, end=9) for op in ("edit", "qa")]
        probe_overlap(rows, ["B"], [pair])
        for start, end in ((1, 4), (7, 8), (12, 13)):
            with self.assertRaisesRegex(Stop, "probe_overlap"):
                probe_overlap(rows, ["B"], [[pair[0], pair[1] | dict(start=start,end=end)]])
        with self.assertRaisesRegex(Stop, "scope_or_pin"):
            probe_overlap(rows, ["B"], [[pair[0], pair[1] | dict(tenant="A")]])
        with self.assertRaisesRegex(Stop, "probe_overlap"):
            probe_overlap(rows[1:], ["B"], [pair])
