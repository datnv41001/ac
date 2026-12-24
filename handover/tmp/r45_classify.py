"""Classification of the identifier fields of the workforce group of matrix row 3, by the way each handler looks them up.
The table was read from the handlers on 2026-12-12 (commit 5135465); it must list exactly the fields the third inventory records
for the two routes, and the counts are computed here, not typed.
Usage: r45_classify.py <third inventory json> <out json>"""
import json, sys
from pathlib import Path

v3 = {(r["method"].upper() + " " + r["path"]): sorted(r["fields"]) for r in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")) if r["fields"]}


def key(tail):
    found = [k for k in v3 if k.endswith(tail)]
    assert len(found) == 1, (tail, found)
    return found[0]


RUN, EDITION = (key(tail) for tail in ("/workforce/briefs/{bid}/run", "/workforce/runs/{rid}/storyboard-edition"))
RECORD = "selects a record"
TEST = "tests/test_workforce_identifier_scope.py"
POOL = "the route-level journey needs a storyboard run with a deliverable, which only the worker-pool pipeline produces (`pool` of tests/test_registry.py, the fixture of the five Studio production routes); no test yet"
rows = [
    (RUN, "knowledge_manifest.id", RECORD, "tested",
     "app/workforce.py queue calls c3_boundaries.checked → app/c3_projection.py recheck → unpack: s.get(m.KnowledgeSnapshot, id), a Store.get scoped by tenant, client and brand (404 «Knowledge resource not found»); "
     "a manifest of the same scope but of another campaign or brief gets 409 «Manifest does not match this workflow and campaign brief» (read from the code, not observed in a probe). The lookup is reached only behind refusals that need a registry workflow "
     "with dynamic planning, which SQLite refuses with 409 before the lookup. Test: " + TEST + " (a manifest captured for another tenant, sent twice, the run list stays empty; control: the brief's own manifest "
     "passes the lookup and stops at the registry pin, 409, because a fresh lab tenant is outside the worker pool). The two throwaway probes of run 45 saw these two statuses"),
    (EDITION, "distribution.distribution_id", RECORD, "open",
     "app/workforce.py edit_storyboard → app/storyboard_distribution.py current: one query by tenant, command id, operation and the landing document and package of the body, none found → 404; then the landing and "
     "storyboard scope, the scoped store.get of the command, and in edit_storyboard the match of the run and its deliverable with the path (404 «Distribution unavailable for this storyboard»). " + POOL),
    (EDITION, "distribution.landing_did", RECORD, "open", "the same query of app/storyboard_distribution.py current (landing document id), then scope() through studio.scope; " + POOL),
    (EDITION, "distribution.landing_pid", RECORD, "open", "the same query of app/storyboard_distribution.py current (landing package id), then the landing package of scope(); " + POOL),
]
entries = [dict(route=route, field=field, kind=kind, status=status, lookup=lookup) for route, field, kind, status, lookup in rows]
group = (RUN, EDITION)
for route in group:
    listed = sorted(e["field"] for e in entries if e["route"] == route)
    assert listed == v3[route], (route, listed, v3[route])
assert len({(e["route"], e["field"]) for e in entries}) == len(entries)
by_status = {status: [e for e in entries if e["status"] == status] for status in ("tested", "reason", "open")}
tested_routes = sorted({e["route"] for e in by_status["tested"]})
reason_routes = sorted(route for route in group if route not in tested_routes and all(e["status"] == "reason" for e in entries if e["route"] == route))
open_routes = sorted({e["route"] for e in by_status["open"]})
out = {
    "read_at_commit": "5135465", "group": "workforce", "fields": entries,
    "counts": {"routes": len(group), "fields": len(entries), "tested": len(by_status["tested"]), "reason": len(by_status["reason"]), "open": len(by_status["open"]),
               "routes_tested": len(tested_routes), "routes_reasoned": len(reason_routes), "routes_open": len(open_routes)},
    "tests": TEST,
    "second_layer": "On PostgreSQL the row of another tenant is also hidden by row-level security: with the scoped get of c3_projection.unpack replaced by a get without scope, the test stays green (2 passed, 9,57 s), "
                    "and the trace written at the lookup shows the unscoped get returning None twice for the manifest of another tenant and the row for the brief's own; "
                    "pg_class reports relrowsecurity and relforcerowsecurity true for knowledge_snapshots ($W/logs/AD-05z-mutation-snapshot-trace.txt)",
}
Path(sys.argv[2]).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
print(json.dumps(out["counts"]), "| routes open:", [r.rsplit("/", 1)[-1] for r in open_routes])
