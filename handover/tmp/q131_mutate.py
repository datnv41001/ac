"""Run 131: the weakened-copy proofs of part one of AD-61 (the driver of the tests agent). It copies the lab database into a
SCRATCH copy of the same server (a name starting amc_test_r131_, created with CREATE DATABASE ... TEMPLATE; the lab database
itself is never written), installs each weakened trigger function there with CREATE OR REPLACE FUNCTION one at a time, runs
the ONE new test of part one that must catch the mutant, restores the original function, and then runs the three new tests
against the ORIGINAL functions on a fresh scratch copy (the controls). It prints for each mutant one line
«mutation <n>: <name> ... KILLED|SURVIVED|BROKEN», for each control one line «control <tag>: GREEN|NOT GREEN (<verdict>)» and at
the end ONE line
«RESULT: X of Y mutations killed; controls that stayed green: Z of 3» (exit 0 only when X = Y and Z = 3), then drops every
scratch copy it made and prints the count of databases left under amc_test_r131% (must be 0).
Verdict: KILLED when exactly one test item failed and none errored (the lab arm's own assertion caught the mutant while the
SQLite arm stayed green), SURVIVED when every item passed, BROKEN otherwise (a red from a broken spec is not evidence).
The mutations (the function bodies come from the migrations of the repo the driver runs on, never from anywhere else):
  1  amc_acl.sow_pointer() without its author clause
  2  amc_acl.influence_item_step() without its author clause
  3  amc_acl.support_incident_transition() without the overwrite of acknowledged_at
  4  amc_acl.support_incident_transition() without the overwrite of resolved_at
  5  amc_acl.sow_pointer() without the guard of the pointer step (the whole step condition disabled, so a jump to a
     revision that does not exist is accepted)
  6  amc_acl.influence_item_step() without the guard of the pointer step (the same)
Usage (cwd = the repo, with the lab environment loaded and AMC_TEST_PG=1; the values of the lab environment are read, never
printed): q131_mutate.py <repo> <W> [--control] [--label=<label>]
Each attempt has its own log under <W>/tmp/r131-w0/logs named r131-<label>-mut-<n>.log or r131-<label>-ctl-<tag>.log, first
line «tree <short hash> uncommitted=<n> | <what>, started HH:MM:SS on YYYY-MM-DD», last line «exit=<code>»."""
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
LABEL = next((arg.split("=", 1)[1] for arg in sys.argv if arg.startswith("--label=")), "r131-reh")
LOGS = W / "tmp" / "r131-w0" / "logs"
MUT, CTL = "amc_test_r131_mut", "amc_test_r131_ctl"
COMMERCIAL = "tests/test_commercial.py::test_the_pointer_moves_only_to_the_next_revision_the_actor_wrote"
INFLUENCE = "tests/test_influence.py::test_the_item_pointer_moves_only_to_the_next_revision_the_actor_wrote"
SUPPORT = "tests/test_support_desk.py::test_the_database_clock_writes_the_acknowledgement_and_resolution_times_not_the_caller"
AUTHOR = "AND r.author_id=current_setting('amc.user_id',true))) THEN"
SOW_GUARD = ("    AND (NEW.current_revision <> OLD.current_revision + 1\n"
             "         OR NOT EXISTS (SELECT 1 FROM public.sow_revisions r WHERE (r.tenant_id,r.sow_id,r.revision)=(NEW.tenant_id,NEW.id,NEW.current_revision)\n"
             "                        AND r.author_id=current_setting('amc.user_id',true))) THEN")
ITEM_GUARD = ("    AND (NEW.current_revision <> OLD.current_revision + 1\n"
              "         OR NOT EXISTS (SELECT 1 FROM public.influence_briefs b WHERE (b.tenant_id,b.id)=(NEW.tenant_id,NEW.brief_id) AND b.status='draft')\n"
              "         OR NOT EXISTS (SELECT 1 FROM public.influence_item_revisions r WHERE (r.tenant_id,r.item_id,r.revision)=(NEW.tenant_id,NEW.id,NEW.current_revision)\n"
              "                        AND r.author_id=current_setting('amc.user_id',true))) THEN")
MUTANTS = [
    ("1", "sow_pointer without its author clause", "migrations/commercial/001_sow.sql", "sow_pointer",
     AUTHOR, ")) THEN", COMMERCIAL, "the move of the pointer to an existing revision written by another actor is accepted"),
    ("2", "influence_item_step without its author clause", "migrations/influence/001_briefs.sql", "influence_item_step",
     AUTHOR, ")) THEN", INFLUENCE, "the move of the pointer to an existing revision written by another actor is accepted"),
    ("3", "support_incident_transition without the overwrite of acknowledged_at", "migrations/support_desk/001_incidents.sql", "support_incident_transition",
     "NEW.acknowledged_at := clock_timestamp();", "NULL;", SUPPORT, "the caller keeps the acknowledgement time it set"),
    ("4", "support_incident_transition without the overwrite of resolved_at", "migrations/support_desk/001_incidents.sql", "support_incident_transition",
     "NEW.resolved_at := clock_timestamp();", "NULL;", SUPPORT, "the caller keeps the resolution time it set"),
    ("5", "sow_pointer without the guard of the pointer step", "migrations/commercial/001_sow.sql", "sow_pointer",
     SOW_GUARD, "    AND (FALSE) THEN", COMMERCIAL, "a jump to a revision that does not exist is accepted"),
    ("6", "influence_item_step without the guard of the pointer step", "migrations/influence/001_briefs.sql", "influence_item_step",
     ITEM_GUARD, "    AND (FALSE) THEN", INFLUENCE, "a jump to a revision that does not exist is accepted"),
]
RESTORED = {"sow_pointer": AUTHOR, "influence_item_step": AUTHOR, "support_incident_transition": "clock_timestamp()"}


def dsn_of(database):
    return conninfo.make_conninfo(os.environ["AMC_MIGRATION_DSN"], dbname=database)


def report(exc):
    diag = getattr(exc, "diag", None)
    print("database error:", type(exc).__name__, "|", getattr(diag, "message_primary", None) or str(exc)[:300])
    context = getattr(diag, "context", None) if diag is not None else None
    if context:
        print("context:", context[:400])


def lab_name():
    lab = conninfo.conninfo_to_dict(os.environ["AMC_MIGRATION_DSN"])["dbname"]
    assert lab.startswith("amc_test"), "the lab database is not a test database"
    return lab


def body_of(path, name):
    """The body between the dollar quotes of one trigger function of the migrations of this repo."""
    text = (repo / path).read_text(encoding="utf-8")
    found = re.search(r"CREATE FUNCTION amc_acl\." + name + r"\(\)[^$]*AS \$\$(.*?)\$\$;", text, re.DOTALL)
    assert found, f"the body of amc_acl.{name} is not in {path}"
    return found.group(1)


def install(scratch, path, name, body):
    sql = f"CREATE OR REPLACE FUNCTION amc_acl.{name}() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $${body}$$;"
    with psycopg.connect(dsn_of(scratch)) as db:
        db.execute(sql)
        db.commit()


def restored(scratch, name):
    with psycopg.connect(dsn_of(scratch)) as db:
        defined = db.execute("SELECT pg_get_functiondef(to_regprocedure('amc_acl.' || %s || '()'))", (name,)).fetchone()[0]
    return RESTORED[name] in defined


def create(scratch):
    lab = lab_name()
    assert scratch.startswith("amc_test_r131_") and scratch != lab, "the name of the copy"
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


def run(tag, what, test, scratch):
    """One attempt: the test run against the scratch copy, in its own log, and its verdict parsed from the summary."""
    LOGS.mkdir(parents=True, exist_ok=True)
    log = LOGS / f"r131-{LABEL}-{tag}.log"
    env = dict(os.environ, AMC_MIGRATION_DSN=dsn_of(scratch),
               DATABASE_URL=make_url(os.environ["DATABASE_URL"]).set(database=scratch).render_as_string(hide_password=False),
               AMC_TEST_PG="1", PYTHONUTF8="1")
    stamp = time.strftime("%H:%M:%S")
    short = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    with log.open("w", encoding="utf-8", newline="\n") as held:
        held.write(f"tree {short} uncommitted={len(tree())} | {what} against {scratch}, started {stamp} on {time.strftime('%Y-%m-%d')}\n")
        held.flush()
        code = subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short", "-rs", test],
                              cwd=str(repo), env=env, stdout=held, stderr=subprocess.STDOUT).returncode
        held.write(f"exit={code}\n")
    content = log.read_text(encoding="utf-8", errors="replace")
    summaries = [line for line in content.splitlines() if re.match(r"^[0-9=]+ (failed|passed|error)", line.strip().lstrip("="))]
    counts = {kind: int(value) for value, kind in re.findall(r"(\d+) (failed|passed|error)", summaries[-1])} if summaries else {}
    lines = [line[:220] for line in content.splitlines() if line.startswith("E  ")]
    verdict = "KILLED" if counts == {"failed": 1, "passed": 1} else "SURVIVED" if counts == {"passed": 2} else "BROKEN"
    return verdict, code, lines[:2]


if "AMC_MIGRATION_DSN" not in os.environ or "DATABASE_URL" not in os.environ:
    raise SystemExit("the lab environment is not loaded (AMC_MIGRATION_DSN / DATABASE_URL missing): nothing to copy")
specs = [(number, name, fname, test, meaning, body_of(path, fname), body_of(path, fname).replace(old, new))
         for number, name, path, fname, old, new, test, meaning in MUTANTS]
for number, name, _fname, _test, _meaning, original, mutant in specs:
    assert original != mutant and original.count(MUTANTS[int(number) - 1][4]) == 1, f"the anchor of mutant {number} does not hold"
before = tree()
results, controls = [], []
create(MUT)
try:
    assert all(restored(MUT, name) for name in RESTORED), f"the scratch copy {MUT} does not hold the original functions"
    for number, name, fname, test, meaning, original, mutant in specs:
        install(MUT, MUTANTS[int(number) - 1][2], fname, mutant)
        verdict, code, lines = run(f"mut-{number}", f"mutation {number} ({name}: {meaning})", test, MUT)
        install(MUT, MUTANTS[int(number) - 1][2], fname, original)
        assert restored(MUT, fname), f"the original amc_acl.{fname} did not come back on {MUT}"
        results.append(verdict == "KILLED")
        print(f"mutation {number}: {name} ... {verdict} | pytest exit {code} | {meaning}")
        for line in lines:
            print("   " + line)
finally:
    drop(MUT)
create(CTL)
try:
    assert all(restored(CTL, name) for name in RESTORED), f"the scratch copy {CTL} does not hold the original functions"
    for tag, test in (("commercial", COMMERCIAL), ("influence", INFLUENCE), ("support", SUPPORT)):
        verdict, code, lines = run(f"ctl-{tag}", f"control ({test} against the original functions)", test, CTL)
        controls.append(verdict == "SURVIVED")
        print(f"control {tag}: {'GREEN' if verdict == 'SURVIVED' else 'NOT GREEN (' + verdict + ')'} | pytest exit {code}")  # a control stays green; it is not a mutant
        for line in lines:
            print("   " + line)
finally:
    drop(CTL)
with psycopg.connect(os.environ["AMC_MIGRATION_DSN"], autocommit=True) as owner:
    left = owner.execute("SELECT count(*) FROM pg_database WHERE datname LIKE 'amc_test_r131%'").fetchone()[0]
print(f"scratch copies left under amc_test_r131%: {left}")
print("tree before the mutations:", before, "| after:", tree())
print(f"RESULT: {sum(results)} of {len(results)} mutations killed; controls that stayed green: {sum(controls)} of {len(controls)}")
sys.exit(0 if sum(results) == len(results) and sum(controls) == len(controls) and left == 0 and before == tree() else 1)
