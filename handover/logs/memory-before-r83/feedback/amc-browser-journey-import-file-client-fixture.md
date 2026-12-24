---
name: amc-browser-journey-import-file-client-fixture
description: AMC browser journeys — import the file-based `client` fixture from tests/browser_c3_content_gate.py (else the local server fails at random); a journey can set the clock a module reads; get_by_label with exact=True misses a select wrapped in its label; the workspace of an invited member; a cold sign-in; no session across a reload; open the narrowest picture before a commit
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

In an AMC browser journey (`tests/browser_*.py`) keep the line `from browser_c3_content_gate import client, local_api  # noqa: F401` even when the test never uses `client` directly.

A journey may set the clock a module reads: `monkeypatch.setattr(app.<module>, "clock", fake)` holds for the pages too, because the local uvicorn server of `local_api()` runs in a thread of the test process (run 69, 2026-12-13: the billing journey moves a thirty-day period with a fake `now`). Login tokens and sessions keep the real clock.

`page.get_by_label("…", exact=True)` does not find a `<select>` wrapped in its `<label>`: the label's text includes the option texts (run 69: one journey attempt). Look the control up inside its form (`form.get_by_label("Gói")`), or set the value with `select_option`.

For a member who was invited into an agency, the workspace of the deep link is the tenant of that agency — `?workspace=<tenant of the owner>` — and not `actor["tenant"]`: every registered account owns an agency of their own, so with `actor["tenant"]` the page opens the member's own empty agency and the journey reads empty lists (run 78, 2026-12-13: one red attempt). The journey of the brief page already does it right; copy its `open_desk`, not the account dict.
The first sign-in of a cold server and browser can need more than the 5 s that `expect` waits by default: give the first `expect` after a sign-in `timeout=20000` (run 78: one red attempt). The app also keeps no session across a reload — the access token lives in memory and the refresh serves a living page only — so a step «after a reload» starts at the sign-in form: sign in again and say so in the test (run 78: one red attempt).
The reflow and contrast checks pass on a page whose column is squeezed to a few characters a line (run 78: the facts of the secret panel at 390 px, found by opening the picture). Before a commit that changes a screen, open at least one picture at the narrowest width; give each pair of term and value a track of its own (a wrapper per pair in a grid of `repeat(auto-fit,minmax(min(100%,N),1fr))`).
Write the files of a page after the red run of its journey. In run 78 the two page files were drafted first and had to be moved out of the tree so that the red run measured a tree without the page; a red run is honest only when nothing of the page is registered.

**Why:** fixture `api` resolves `request.getfixturevalue("client")`. Without the module-level import it picks the `client` of `tests/conftest.py` (in-memory SQLite, StaticPool), so every request of the local uvicorn server shares one connection across threads: `InterfaceError`, rows of the wrong width, `now()` returning None, `MultipleResultsFound` on a primary-key lookup — random 500s (run 64, 2026-12-13: 10 of 27 attempts logged such exceptions). With the import, `api` gets the file database of `browser_c3_content_gate.py`, one connection per request.

**How to apply:** when a journey logs `Exception in ASGI` in session or membership lookups, find out which fixture `api` resolved (print the pool class of the session's bind) before touching any shared fixture. This is my own diagnosis, recorded with the debug hooks `r64_member_debug.py` and `r64_pool_check.py` copied in `$W/evidence/AD-06/`. Related: [[amc-project-location-and-env-caveats]], [[amc-browser-journey-reduced-motion-measurement]].
