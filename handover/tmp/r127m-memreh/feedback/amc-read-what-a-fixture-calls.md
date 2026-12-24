---
name: amc-read-what-a-fixture-calls
description: In the AMC loop, before concluding that a group of tests needs the
  model container or a model budget, read the function the fixture actually
  calls; and read evidence files with the right parser instead of regex from
  memory
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

Self-derived lesson from AMC run 54 (2026-12-12), not user feedback.

Before stating that a group of negative tests "needs a real-run pipeline / model budget", read the fixture's code path. In runs 50–54 the ledger said six operations of matrix row 3 needed a model; the `pool` fixture (`tests/test_registry.py`) calls `call_model` of `tests/test_workforce.py`, which is a FAKE that calls no server, so those tests run on the PostgreSQL lab with the model container off. The wrong assumption kept that group out of reach for four runs and was written into the ledger, the matrix and the memory note.

Related slips in the same run, all caught by dry runs before writing: a regex written over a JSON evidence file as if it were the tool's printout (parse with `json.loads`, and read the real structure first), a marker assumed on a fixture, and a log assumed to carry a first line it did not have.

**Why:** an untested assumption about a dependency became a recorded fact and a planning constraint; correcting it took one reconciliation script.

**How to apply:** when a plan says some tests need a model, a server or a special fixture, open the fixture and the function it calls and confirm before writing it down as a limit. Treat evidence files by their real structure. If a run is records-only with no code change, say so and do not rerun the default suite. See also [[amc-read-a-valid-caller-first]] and [[check-existing-tools-before-writing]]; current facts are in [[amc-project-location-and-env-caveats]].
