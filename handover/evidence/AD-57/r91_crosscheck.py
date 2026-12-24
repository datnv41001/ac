"""Run 91: cross-check every criterion of the AD-57 sheet's field 10 against the test files by command, before the item is marked DONE
(review-10 rule: verify each claimed criterion against test code by command; the behavioural proof is the re-run of the same files).
Usage: r91_crosscheck.py <repo> <W> <out>"""
import re
import sys
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
read = lambda name: (repo / name).read_text(encoding="utf-8")
OPS, FLAGS, DESK, BROWSER = (read(n) for n in ("tests/test_support_ops.py", "tests/test_support_flags.py", "tests/test_support_desk.py", "tests/browser_support_ops.py"))
REPORT, ok = [], 0


def exact(label, needle, source, count=1):
    """The needle must occur exactly `count` times in the test file."""
    global ok
    hits = source.count(needle)
    good = hits == count
    ok += good
    REPORT.append(f"{'ok' if good else 'FAIL'} | {label} | x{hits} (want {count})")


def at_least(label, needle, source, least):
    global ok
    hits = source.count(needle)
    good = hits >= least
    ok += good
    REPORT.append(f"{'ok' if good else 'FAIL'} | {label} | x{hits} (at least {least})")


def log_has(label, name, needle, count=1):
    global ok
    text = (W / "logs" / name).read_text(encoding="utf-8", errors="replace")
    hits = sum(1 for line in text.split("\n") if needle in line)
    good = hits == count
    ok += good
    REPORT.append(f"{'ok' if good else 'FAIL'} | {label} | log {name} x{hits} (want {count})")


# --- Field 10, part one: the acceptance chain
exact("1 staff writes a client_visible draft; the client does not see it (404 + empty list, draft and archived-published)",
      'assert api.get(url, headers=alice["headers"]).status_code == 404\n    assert api.get(path, headers=alice["headers"]).json() == []', OPS, 2)
exact("2 publish: the client sees it in the list (also after the internal article and the archived draft)", '[row["id"] for row in api.get(path, headers=alice["headers"]).json()] == [art["id"]]', OPS, 3)
exact("3 a never-published draft is archived; the client does not see it", 'arch_unpub.json()["state"] == "archived" and arch_unpub.json()["published_at"] is None', OPS)
exact("3b the archived draft answers 404 to the client", 'api.get(f"{path}/{unpub[\'id\']}", headers=alice["headers"]).status_code == 404', OPS)
exact("4 the client opens a support ticket for its own client", '(ticket["status"], ticket["client_id"], ticket["reporter_id"], ticket["assignee_id"], ticket["escalated_incident_id"]) == (', OPS)
exact("5 a staff_only note is hidden from the client at the API", 'assert api.get(turl, headers=alice["headers"]).json()["replies"] == []', OPS)
exact("6 a public reply is visible to the client", 'assert [r["seq"] for r in api.get(turl, headers=alice["headers"]).json()["replies"]] == [2]', OPS)
exact("7 staff resolves", 'assert resolved.status_code == 200 and resolved.json()["status"] == "resolved" and resolved.json()["resolved_at"] is not None', OPS)
exact("8 the client reopens", 'reopened = api.post(turl + "/reopen", headers=alice["headers"])', OPS)
exact("8b staff resolves again and closes", 'assert closed.status_code == 200 and closed.json()["status"] == "closed" and closed.json()["closed_at"] is not None', OPS)
exact("9 another ticket is escalated into an AD-06 incident, idempotent", 'assert esc_again.status_code == 200 and esc_again.json()["incident"]["id"] == inc["id"]', OPS)
# --- Field 10, part one: negative tests
exact("10 cross-tenant: the stranger reads an empty list", 'headers=stranger["headers"]).json() == []', OPS)
exact("11 cross-client sent twice with nothing written", 'for _ in range(2):', OPS, 2)
exact("11b the other client's list is empty", 'assert api.get(tpath, headers=bob["headers"]).json() == []', OPS)
at_least("11c positive controls present", "# Positive control", OPS, 2)
exact("12 raw SQL: wanted='nobody' transitions raise 42501", "# 3) Raw-SQL BEFORE UPDATE triggers: wanted='nobody' transitions MUST raise 42501.", OPS)
at_least("12b raw SQL refusals raising 42501 (INSERT, UPDATE, DELETE)", '== "42501"', OPS, 10)
exact("13 audit: staff one event per write, the client none", "# Client ticket writes leave 0 audit events; staff writes leave 1 each.", OPS)
exact("13b the client's ticket has no audit event", 'assert audit_of(t1["id"]) == []', OPS)
exact("14 rival insertion on every except branch + SQLite guards", "def test_rival_insertions_and_sqlite_guards_on_every_except_branch(", OPS)
log_has("14b mutations part one: 6 of 7 killed (the seventh held by the transition clause)", "AD-57b-mutate.log", "RESULT: 6 of 7 mutations killed")
log_has("14c mutations part two: 4 of 4 killed", "AD-57c-mutate.log", "RESULT: 4 of 4 mutations killed")
exact("15 whitespace-only bodies refused 422", 'reply_body(body="   ")', OPS)
at_least("15b 422 assertions", "== 422", OPS, 2)
exact("16 startup gate support_versions (part one)", "def test_startup_refuses_a_partial_support_desk_v2_line(", OPS)
at_least("16b the AD-06 gate test follows the version line", "support_versions", DESK, 1)
exact("17 UI: 1440, 820 and 390 px", "VIEWPORTS = ((1440, 900), (820, 1000), (390, 844))", BROWSER)
exact("17b UI: light and dark under reduced motion", 'for mode in ("light", "dark"):', BROWSER)
exact("17c UI: a picture per stage, width and theme", 'desk.screenshot(path=out / f"{stage}-{width}-{mode}.png", animations="disabled")', BROWSER)
at_least("17d UI: keyboard presses", "press(page, ", BROWSER, 5)
# --- Field 10, part two (criteria written when part two began)
exact("18 admin/owner toggle a flag with a reason; version +1", 'assert (f2["enabled"], f2["version"], f2["updated_by"]) == (True, 2, owner["id"])', FLAGS)
exact("18b viewer/editor read; the client gets 404 on list and detail", 'assert api.get(url, headers=alice["headers"]).status_code == 404', FLAGS)
exact("18c history append-only: raw UPDATE refused (PostgreSQL arm) and the SQLite guard arm", "UPDATE support_feature_flag_events SET reason='Tampered' WHERE flag_id=:id", FLAGS, 2)
exact("18d cross-tenant twice", "for _ in range(2):", FLAGS)
exact("18e a reason of spaces alone is 422", 'json=upd | {"reason": "   "}).status_code == 422', FLAGS)
exact("18f startup gate support_versions (part two)", "def test_startup_refuses_a_partial_support_desk_v3_line(", FLAGS)
exact("18g roles below admin get 404 on create and update", 'headers=refused["headers"]', FLAGS, 2)
# --- Field 10, closing criteria (documents)
doc = read("docs/SUPPORT-OPERATIONS.md")
HEADINGS = ["## Hành trình và trạng thái", "## Lưu trữ và nâng cấp", "## API, giao diện và ma trận quyền", "## Mô hình đe dọa và ranh giới vận hành", "## Nghiệm thu và bằng chứng"]
found = [line for line in doc.split("\n") if line.startswith("## ")]
good = found == HEADINGS
ok += good
REPORT.append(f"{'ok' if good else 'FAIL'} | 20 module document with the five sections of the template | {len(found)} h2 headings")
good = "L3 trong lab" in doc
ok += good
REPORT.append(f"{'ok' if good else 'FAIL'} | 20b the document names the level L3 in lab")
for name in ("docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"):
    hits = sum(1 for line in read(name).split("\n") if "AD-57" in line)
    good = hits >= 1
    ok += good
    REPORT.append(f"{'ok' if good else 'FAIL'} | 21 SAA-09 row updated | {name}: {hits} line(s) name AD-57")

# --- Re-run logs of this run (filled by the shell before this script is called)
def verdict(label, name, want):
    text = (W / "logs" / name).read_text(encoding="utf-8", errors="replace")
    found = re.findall(r"^(.*? passed.*?) in ([\d.]+)s(?: .*)?$", text, re.M)
    m = found[-1] if found else None
    good = m is not None and m[0] == want
    globals()["ok"] += good
    REPORT.append(f"{'ok' if good else 'FAIL'} | {label} | {m[0] + ' in ' + m[1] + 's' if m else 'no verdict'} (want: {want})")


verdict("R1 re-run on SQLite: three support files", "AD-57e-sqlite.log", "12 passed, 14 skipped")
verdict("R2 re-run on the PostgreSQL lab: three support files", "AD-57e-lab.log", "26 passed")
verdict("R3 re-run Chromium: AD-57 journey", "AD-57e-journey.log", "2 passed")
verdict("R4 re-run Chromium: the neighbouring AD-06 journey", "AD-57e-journey-desk.log", "1 passed")
log_has("R5 ruff on app, tests, migrations and scripts", "AD-57e-ruff.log", "All checks passed!")
import json
import subprocess
FLOOR = json.loads((W / "evidence" / "AD-57" / "closing-facts-90.json").read_text(encoding="utf-8"))["fix"]
same = subprocess.run(["git", "-C", str(repo), "diff", "--quiet", FLOOR, "HEAD", "--", "app", "tests", "migrations", "catalog", "scripts",
                       "requirements.txt", "requirements-dev.txt", "pyproject.toml"]).returncode == 0
ok += same
REPORT.append(f"{'ok' if same else 'FAIL'} | R6 code identical to the commit of the recorded default-suite floor ({FLOOR}): the default suite is not re-run for a documents-only change")

total = len(REPORT)
out.write_text("\n".join(REPORT) + f"\nRESULT: {ok} of {total} checks ok\n", encoding="utf-8")
print(f"RESULT: {ok} of {total} checks ok")
for line in REPORT:
    if line.startswith("FAIL"):
        print(line)
