---
name: amc-browser-journey-import-file-client-fixture
description: AMC browser journeys — import the file-based `client` fixture from tests/browser_c3_content_gate.py (else the local server fails at random); a journey can set the clock a module reads; get_by_label with exact=True misses a select wrapped in its label
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

In an AMC browser journey (`tests/browser_*.py`) keep the line `from browser_c3_content_gate import client, local_api  # noqa: F401` even when the test never uses `client` directly.

A journey may set the clock a module reads: `monkeypatch.setattr(app.<module>, "clock", fake)` holds for the pages too, because the local uvicorn server of `local_api()` runs in a thread of the test process (run 69, 2026-12-13: the billing journey moves a thirty-day period with a fake `now`). Login tokens and sessions keep the real clock.

`page.get_by_label("…", exact=True)` does not find a `<select>` wrapped in its `<label>`: the label's text includes the option texts (run 69: one journey attempt). Look the control up inside its form (`form.get_by_label("Gói")`), or set the value with `select_option`.

**Why:** fixture `api` resolves `request.getfixturevalue("client")`. Without the module-level import it picks the `client` of `tests/conftest.py` (in-memory SQLite, StaticPool), so every request of the local uvicorn server shares one connection across threads: `InterfaceError`, rows of the wrong width, `now()` returning None, `MultipleResultsFound` on a primary-key lookup — random 500s (run 64, 2026-12-13: 10 of 27 attempts logged such exceptions). With the import, `api` gets the file database of `browser_c3_content_gate.py`, one connection per request.

**How to apply:** when a journey logs `Exception in ASGI` in session or membership lookups, find out which fixture `api` resolved (print the pool class of the session's bind) before touching any shared fixture. This is my own diagnosis, recorded with the debug hooks `r64_member_debug.py` and `r64_pool_check.py` copied in `$W/evidence/AD-06/`. Related: [[amc-project-location-and-env-caveats]], [[amc-browser-journey-reduced-motion-measurement]].
