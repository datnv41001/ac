"""Run 132: the weakened-copy proofs of part two of AD-61 (audit events stay inside their tenant). Model: q131_mutate.py.
Two layers keep the events apart, and each gets its mutant:
  1  the row policy audit_read of audit_events accepts every row (ALTER POLICY ... USING (true) on a SCRATCH copy of the lab
     database): the owner of another tenant then counts the audit events of this tenant -> the second test must catch it;
  2  the row policy audit_read is dropped on a scratch copy: the owner of this tenant no longer counts their own events -> the
     CONTROL of the second test must catch it (a control that cannot go red proves nothing);
  3  the listing route GET /api/tenants/{tenant_id}/audit without its filter on the tenant, changed IN MEMORY by the pytest
     plugin tmp/r132mut.py (never a file of the repo): judged on the SQLite arm, where no row policy could hide the rows
     instead; on the lab arm the policy hides them, so the same mutant is expected to survive there (stated, not counted).
The scratch copies (names starting amc_test_r132_) are created with CREATE DATABASE ... TEMPLATE; the lab database itself is
never written. Each attempt has its own log under <W>/tmp/r132-w0/logs. The driver prints for each mutant one line
«mutation <n>: <name> ... KILLED|SURVIVED|BROKEN», for each control one line «control <tag>: GREEN|NOT GREEN (<verdict>)» and at
the end ONE line «RESULT: X of Y mutations killed; controls that stayed green: Z of N» (exit 0 only when X = Y and Z = N),
then drops every scratch copy it made and prints the count of databases left under amc_test_r132% (must be 0).
Verdict: KILLED when exactly the item that must go red failed and none errored; SURVIVED when every item passed; BROKEN
otherwise (a red from a broken spec is not evidence).
Usage (cwd = the repo, with the lab environment loaded; the values of the lab environment are read, never printed):
       q132_mutate.py <repo> <W> [--label=<label>]"""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import psycopg
from psycopg import conninfo
from sqlalchemy.engine import make_url

repo, W = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
LABEL = next((arg.split("=", 1)[1] for arg in sys.argv if arg.startswith("--label=")), "r132-reh")
LOGS = W / "tmp" / "r132-w0" / "logs"
MUT, CTL = "amc_test_r132_mut", "amc_test_r132_ctl"
FILE = "tests/test_support_desk.py"  # the two tests stand in the file of the first module: the reader of the matrix accepts the four module files only
TEST1 = FILE + "::test_the_audit_listing_of_a_tenant_holds_the_events_of_that_tenant_only"
TEST2 = FILE + "::test_at_the_database_the_owner_of_another_tenant_reads_no_audit_event_of_this_tenant"
POLICY_FILE = "migrations/002_client_isolation.sql"
POLICY_USING = "amc_acl.member_role(tenant_id) IN ('admin','owner')"
POLICY_HEAD = "CREATE POLICY audit_read ON audit_events FOR SELECT TO amc_runtime"
ROUTE_FILE = "app/main.py"
ROUTE_ANCHOR = "query = select(AuditEvent).where(AuditEvent.tenant_id == tenant_id)"
policy_text = (repo / POLICY_FILE).read_text(encoding="utf-8")
assert policy_text.count(POLICY_HEAD) == 1 and policy_text.count("USING (" + POLICY_USING + ")") == 1, "the policy audit_read is not where the driver expects it"
assert (repo / ROUTE_FILE).read_text(encoding="utf-8").count(ROUTE_ANCHOR) == 1, "the filter of the listing route is not where the driver expects it"
DB_MUTANTS = [
    ("1", "audit_read accepts every row", "ALTER POLICY audit_read ON audit_events USING (true)",
     f"ALTER POLICY audit_read ON audit_events USING ({POLICY_USING})",
     "the owner of another tenant counts the audit events of this tenant"),
    ("2", "audit_read is dropped", "DROP POLICY audit_read ON audit_events",
     f"{POLICY_HEAD}\n    USING ({POLICY_USING})",
     "the owner of this tenant no longer counts their own events (the control goes red)"),
]


def dsn_of(database):
    return conninfo.make_conninfo(os.environ["AMC_MIGRATION_DSN"], dbname=database)


def report(exc):
    diag = getattr(exc, "diag", None)
    print("database error:", type(exc).__name__, "|", getattr(diag, "message_primary", None) or str(exc)[:300])


def lab_name():
    lab = conninfo.conninfo_to_dict(os.environ["AMC_MIGRATION_DSN"])["dbname"]
    assert lab.startswith("amc_test"), "the lab database is not a test database"
    return lab


def policy_state(scratch):
    """(number of policies named audit_read on audit_events, the expression of the first one's qualifying clause)."""
    with psycopg.connect(dsn_of(scratch)) as db:
        rows = db.execute("SELECT pg_get_expr(p.polqual, p.polrelid) FROM pg_policy p JOIN pg_class c ON c.oid = p.polrelid "
                          "WHERE p.polname = 'audit_read' AND c.relname = 'audit_events'").fetchall()
    return len(rows), (rows[0][0] if rows else None)


def apply(scratch, sql):
    with psycopg.connect(dsn_of(scratch), autocommit=True) as db:
        db.execute(sql)


def create(scratch):
    lab = lab_name()
    assert scratch.startswith("amc_test_r132_") and scratch != lab, "the name of the copy"
    with psycopg.connect(os.environ["AMC_MIGRATION_DSN"], autocommit=True) as owner:
        busy = owner.execute("SELECT count(*) FROM pg_stat_activity WHERE datname=%s AND pid <> pg_backend_pid()", (lab,)).fetchone()[0]
        assert busy == 0, f"the lab database has {busy} other connection(s): nothing is terminated, the copy is not made"
        owner.execute(f'DROP DATABASE IF EXISTS "{scratch}"')
        owner.execute(f'CREATE DATABASE "{scratch}" TEMPLATE "{lab}"')
    print(f'scratch copy "{scratch}" created from the lab database "{lab}"')


def drop(scratch):
    with psycopg.connect(os.environ["AMC_MIGRATION_DSN"], autocommit=True) as owner:
        owner.execute(f'DROP DATABASE IF EXISTS "{scratch}"')
    print(f'scratch copy "{scratch}" dropped')


def tree():
    status = subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True).stdout
    return [line for line in status.splitlines() if line.strip()]


def run(tag, what, tests, scratch, *, arm, mutant=False):
    """One attempt in its own log: «arm» is «lab» (against the scratch copy, both branches of the fixture) or «sqlite»
    (the default suite's branch: AMC_TEST_PG not set). Returns (verdict, exit code, first assertion lines)."""
    LOGS.mkdir(parents=True, exist_ok=True)
    log = LOGS / f"r132-{LABEL}-{tag}.log"
    env = dict(os.environ, AMC_TEST_PG="1" if arm == "lab" else "0", PYTHONUTF8="1",
               PYTHONPATH=str(W / "tmp") + os.pathsep + str(repo))
    if arm == "lab":
        env.update(AMC_MIGRATION_DSN=dsn_of(scratch), DATABASE_URL=make_url(os.environ["DATABASE_URL"]).set(database=scratch).render_as_string(hide_password=False))
    command = [sys.executable, "-X", "utf8", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short", "-rs"]
    if mutant:
        env.update(R132_MUT="route")
        command += ["-p", "r132mut"]
    command += list(tests)
    stamp, short = time.strftime("%H:%M:%S"), subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    with log.open("w", encoding="utf-8", newline="\n") as held:
        held.write(f"tree {short} uncommitted={len(tree())} | {what} ({arm} arm) against {scratch if arm == 'lab' else 'in-memory SQLite'}, started {stamp} on {time.strftime('%Y-%m-%d')}\n")
        held.flush()
        code = subprocess.run(command, cwd=str(repo), env=env, stdout=held, stderr=subprocess.STDOUT).returncode
        held.write(f"exit={code}\n")
    content = log.read_text(encoding="utf-8", errors="replace")
    summaries = [line.strip().lstrip("= ").strip() for line in content.splitlines() if re.match(r"^[0-9=]+ (failed|passed|error)", line.strip().lstrip("="))]
    counts = {kind: int(value) for value, kind in re.findall(r"(\d+) (failed|passed|error|skipped)", summaries[-1])} if summaries else {}
    errors = [line[:220] for line in content.splitlines() if line.startswith(("E  ", "ERROR"))]
    branches = sorted(set(re.findall(r"^_+ .*\[(sqlite|postgres)\] _+$", content, re.M)))  # the branches whose item failed
    if arm == "lab":  # one test, two branches: a mutant of the DATABASE must fail the lab branch while the SQLite branch passes
        verdict = "KILLED" if counts == {"failed": 1, "passed": 1} and branches == ["postgres"] else "SURVIVED" if counts == {"passed": 2} else "BROKEN"
    else:  # one test on the default suite's branch: it must fail (its lab twin is skipped there)
        verdict = "KILLED" if counts == {"failed": 1, "skipped": 1} and branches == ["sqlite"] else "SURVIVED" if counts == {"passed": 1, "skipped": 1} else "BROKEN"
    return verdict, code, errors[:2], branches


if "AMC_MIGRATION_DSN" not in os.environ or "DATABASE_URL" not in os.environ:
    raise SystemExit("the lab environment is not loaded (AMC_MIGRATION_DSN / DATABASE_URL missing): nothing to copy")
before = tree()
results, controls = [], []
create(MUT)
count, ORIGINAL = policy_state(MUT)  # as PostgreSQL itself prints the clause of the lab's policy (not the text of the migration)
assert count == 1 and "member_role" in ORIGINAL and "'admin'" in ORIGINAL and "'owner'" in ORIGINAL, ORIGINAL
try:
    for number, name, sql, restore, meaning in DB_MUTANTS:
        apply(MUT, sql)
        verdict, code, lines, _branches = run(f"mut-{number}", f"mutation {number} ({name}: {meaning})", [TEST2], MUT, arm="lab")
        apply(MUT, restore)
        assert policy_state(MUT) == (1, ORIGINAL), f"the original policy audit_read did not come back on {MUT}: {policy_state(MUT)}"
        results.append(verdict == "KILLED")
        print(f"mutation {number}: {name} ... {verdict} | pytest exit {code} | {meaning}")
        for line in lines:
            print("   " + line)
finally:
    drop(MUT)
# mutation 3: the route, in memory. Judged on the SQLite arm; the lab arm is run for the record only.
verdict, code, lines, _branches = run("mut-3-sqlite", "mutation 3 (the listing route without its filter on the tenant)", [TEST1], "none", arm="sqlite", mutant=True)
results.append(verdict == "KILLED")
print(f"mutation 3: the listing route without its filter on the tenant ... {verdict} | pytest exit {code} | judged on the SQLite arm: the other tenant's events appear in the listing")
for line in lines:
    print("   " + line)
create(CTL)
try:
    assert policy_state(CTL) == (1, ORIGINAL), f"the scratch copy {CTL} does not hold the original policy: {policy_state(CTL)}"
    verdict, code, lines, branches = run("mut-3-lab", "mutation 3 (the listing route without its filter on the tenant), for the record", [TEST1], CTL, arm="lab", mutant=True)
    print(f"   the same mutant on the lab run (for the record, not counted): the SQLite branch {'RED' if 'sqlite' in branches else 'green'}, "
          f"the lab branch {'RED' if 'postgres' in branches else 'green'} | pytest exit {code} | expected: SQLite RED (no row policy there), lab green (the row policy hides the rows)")
    for tag, what, arm, want in (("sqlite", "both new tests on the default suite's branch", "sqlite", {"passed": 2, "skipped": 2}),
                                 ("lab", "both new tests against the original policy", "lab", {"passed": 4})):
        verdict, code, lines, _branches = run(f"ctl-{tag}", f"control ({what})", [TEST1, TEST2], CTL, arm=arm)
        content = (LOGS / f"r132-{LABEL}-ctl-{tag}.log").read_text(encoding="utf-8", errors="replace")
        summaries = [line.strip().lstrip("= ").strip() for line in content.splitlines() if re.match(r"^[0-9=]+ (failed|passed|error)", line.strip().lstrip("="))]
        counts = {kind: int(value) for value, kind in re.findall(r"(\d+) (failed|passed|error|skipped)", summaries[-1])} if summaries else {}
        controls.append(counts == want)
        print(f"control {tag}: {'GREEN' if counts == want else 'NOT GREEN (' + str(counts) + ')'} | pytest exit {code}")
        for line in lines:
            print("   " + line)
finally:
    drop(CTL)
with psycopg.connect(os.environ["AMC_MIGRATION_DSN"], autocommit=True) as owner:
    left = owner.execute("SELECT count(*) FROM pg_database WHERE datname LIKE 'amc_test_r132%'").fetchone()[0]
print(f"scratch copies left under amc_test_r132%: {left}")
print("tree before the mutations:", before, "| after:", tree())
print(f"RESULT: {sum(results)} of {len(results)} mutations killed; controls that stayed green: {sum(controls)} of {len(controls)}")
sys.exit(0 if sum(results) == len(results) and sum(controls) == len(controls) and left == 0 and before == tree() else 1)
