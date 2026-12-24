"""Run 54: the six operations of matrix row 3 that the ledger still calls untested, reconciled against the tests the repository already has.
Nothing is typed by hand except the needles: every line number and text is read from the test files at the commit given, the body
identifier fields come from the third inventory, the "fake model" claim is read from the two fixture files, and the run results
come from the logs of this run.
Usage: r54_reconcile.py <repo> <inventory json> <out json> <commit> [--check-log <name> <summary needle>]..."""
import json
import re
import sys
from pathlib import Path

args = [a for a in sys.argv[1:] if not a.startswith("--")]
repo, inventory, out, commit = Path(args[0]), json.loads(Path(args[1]).read_text(encoding="utf-8")), Path(args[2]), args[3]
assert re.fullmatch(r"[0-9a-f]{7,}", commit), commit
PRODUCTION = "tests/test_production_studios.py"
STORYBOARD = "tests/test_storyboard_distribution.py"
VIDEO = "tests/test_video_storyboard.py"


def lines(name):
    return (repo / name).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")


def found(name, needle):
    """The first line of a test file that holds the needle, with its number; None when the needle is absent."""
    hits = [(number, line.strip()) for number, line in enumerate(lines(name), 1) if needle in line]
    assert len(hits) == 1, (name, needle, len(hits))
    return {"file": name, "line": hits[0][0], "text": hits[0][1][:230]}


def count(name, needle):
    return sum(needle in line for line in lines(name))


def fields_of(path):
    rows = [row for row in inventory if row.get("path") == path]
    assert len(rows) == 1, (path, len(rows))
    return sorted(rows[0]["fields"])


def summary(name, needle):
    text = (next(parent for parent in out.parents if (parent / "logs").is_dir()) / "logs" / name).read_text(encoding="utf-8", errors="replace")
    line = [line for line in text.splitlines() if needle in line][-1]
    return line.strip()


PROD = "/api/tenants/{tenant_id}/deliverables/{did}/studio/production"
PID = PROD + "/{pid}"
OPERATIONS = [
    {"operation": "POST " + PROD, "what": "create a production package", "status": "no_identifier_in_body", "existing_test": PRODUCTION + "::test_scoped_production",
     "checks": [("other tenant cannot list the productions", found(PRODUCTION, 'api.get(url, headers=other["headers"]).status_code == 404')),
                ("other tenant cannot read a file under a path rewritten to its own tenant", found(PRODUCTION, 'foreign_tenant_path + "/files/master.json", headers=other["headers"]).status_code == 404'))]},
    {"operation": "POST " + PID + "/approve", "what": "approve a production package", "status": "no_identifier_in_body", "existing_test": PRODUCTION + "::test_scoped_production",
     "checks": [("the producer cannot approve their own package", found(PRODUCTION, 'post(owner, result + "/approve", verdict).status_code == 409')),
                ("a wrong digest is refused with 412", found(PRODUCTION, 'post(decision, result + "/approve", verdict | {"expected_digest": "0" * 64}).status_code == 412'))]},
    {"operation": "POST " + PID + "/visits", "what": "record a visit of a landing package", "status": "no_identifier_in_body", "existing_test": PRODUCTION + "::test_scoped_production",
     "checks": [("a visit before the independent approval is refused", found(PRODUCTION, 'post(owner, result + "/visits", {"request_id": uuid4().hex}).status_code == 409'))]},
    {"operation": "POST " + PID + "/submissions", "what": "record a submission on a visit", "status": "open", "open_fields": ["visit_id"],
     "existing_test": PRODUCTION + "::test_scoped_production",
     "checks": [("another customer of the tenant is refused", found(PRODUCTION, 'post(buyer, result + "/submissions", form).status_code == 404')),
                ("a second decision-maker is refused with 409", found(PRODUCTION, 'post(decision, result + "/submissions", form).status_code == 409'))]},
    {"operation": "POST " + PID + "/storyboard-distributions", "what": "connect a storyboard document to a landing package", "status": "covered_by_existing_test",
     "existing_test": STORYBOARD + "::test_connected_distribution",
     "checks": [("another customer of the tenant is refused", found(STORYBOARD, 'reject("other_customer", put(root, body, lab.cases[1][2]), 404)')),
                ("a user of another tenant is refused", found(STORYBOARD, 'reject("foreign_tenant", put(root, body, lab.y), 404)')),
                ("a storyboard run and document of another case named in the body are refused", found(STORYBOARD, '"expected_run_id": foreign["id"], "storyboard_document_id": foreign_doc.rsplit("/", 1)[-1],'))]},
    {"operation": "POST /api/tenants/{tenant_id}/workforce/runs/{rid}/storyboard-edition", "what": "edit the storyboard edition of a run", "status": "open",
     "open_fields": ["distribution.distribution_id", "distribution.landing_did", "distribution.landing_pid"],
     "existing_test": STORYBOARD + "::test_connected_distribution (valid bodies only)",
     "checks": [("a valid edition with the run's own landing and distribution", found(STORYBOARD, '"distribution": {"landing_did": current_view["landing"]["document_id"], "landing_pid": landing["id"],')),
                ("a staff account without the role is refused (tests/test_video_storyboard.py)", found(VIDEO, 'assert api.post(url + "/storyboard-edition", headers=staff["headers"]'))]},
]
for operation in OPERATIONS:
    operation["body_identifier_fields"] = fields_of(operation["operation"].split(" ", 1)[1])
    operation["commit_read"] = commit
assert [o["body_identifier_fields"] for o in OPERATIONS] == [[], [], ["request_id"], ["request_id", "visit_id"], ["expected_run_id", "request_id", "storyboard_document_id"],
                                                             ["distribution.distribution_id", "distribution.landing_did", "distribution.landing_pid"]], [o["body_identifier_fields"] for o in OPERATIONS]
# The three distribution fields appear in the tests only with the run's own landing and binding: one block, no foreign object.
assert count(STORYBOARD, "landing_did") == 1 and count(STORYBOARD, "landing_pid") == 1, "distribution block count"
assert count(VIDEO, "landing_did") == 0 and count(VIDEO, "landing_pid") == 0 and count(VIDEO, "distribution_id") == 0, "video storyboard test names a distribution"
# The pool fixture answers with a fake model: no server is called.
pool = lines("tests/pool_lab.py")
worker = next(number for number, line in enumerate(pool, 1) if "return report(self.conn, job, call_model(None, job[\"body\"]))" in line)
workforce = lines("tests/test_workforce.py")
start = next(number for number, line in enumerate(workforce, 1) if line.startswith("def call_model("))
end = next(number for number in range(start + 1, len(workforce)) if workforce[number].startswith("def ") or workforce[number].startswith("class "))
body = "\n".join(workforce[start:end])
assert not any(word in body for word in ("http", "socket", "request", "urlopen", "Gateway")), "call_model talks to a server"
FAKE = {"pool_worker": {"file": "tests/pool_lab.py", "line": worker}, "call_model": {"file": "tests/test_workforce.py", "line": start + 1, "lines": end - start - 1, "calls_a_server": False}}
RUNS = {}
for name, needle in zip(args[4::2], args[5::2]):
    RUNS[name] = summary(name, needle)
result = {"read_at_commit": commit, "operations": OPERATIONS, "pool_fixture_answers_with": FAKE, "runs_of_this_run": RUNS}
out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="")
print("operations", len(OPERATIONS), "| by status", {status: sum(o["status"] == status for o in OPERATIONS) for status in ("no_identifier_in_body", "covered_by_existing_test", "open")})
print("open fields", [field for o in OPERATIONS for field in o.get("open_fields", [])])
print("fake model:", FAKE["call_model"]["file"], "line", FAKE["call_model"]["line"], "| calls a server:", FAKE["call_model"]["calls_a_server"])
for name, line in RUNS.items():
    print("run", name, "|", line)
