"""Throwaway probe of run 90 (kept here for the record; it ran as tests/_probe_window_r90.py and was removed before the commit):
where is the boundary of the timestamp window of the webhook receiver when the test sends a stamp one whole second beyond the
window, computed from a truncated time? The receiver's clock is pinned at several instants after the stamp was computed.
Result ($W/logs/AD-57d-window-probe.log): 401 at stale+0.0 .. stale+0.999, 201 from stale+1.0 on.
Usage (from the repo): python -m pytest tests/_probe_window_r90.py -s"""
from datetime import datetime, timezone
import time

import pytest

from agency_fixtures import create
from app import webhooks
from test_webhooks import PROVIDER, deliver, event


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_probe_window_boundary(api, agency, monkeypatch):
    owner, base, ((alice, _), (bob, _)) = agency
    created = create(api, base + "/webhooks" + "/endpoints", owner, {"provider": PROVIDER})
    endpoint, secret = created, created["secret"]
    stale = int(time.time())
    results = {}
    for offset in (0.0, 0.25, 0.75, 0.999, 1.0, 1.001, 1.25, 2.0):
        clock = type("Clock", (datetime,), {"now": classmethod(lambda cls, tz=None, at=stale + offset: datetime.fromtimestamp(at, tz))})
        monkeypatch.setattr(webhooks, "datetime", clock)
        results[offset] = deliver(api, event("post"), endpoint=endpoint["id"], secret=secret, timestamp=stale + 301).status_code
    print()
    print("PROBE future stamp stale+301, receiver clock at stale+offset -> status:", results)
