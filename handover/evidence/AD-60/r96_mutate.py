"""Run 96: five mutations of app/influence_execution.py, each compile-checked and reverted by code_mutate_pg.py. Four are the
single except branch of the add route (twice: not caught at all, and the two messages swapped) and of the two change routes
of AD-60 part four; one is the staff-role lookup of the assignee on PostgreSQL. The rival-write test and the isolation test of
this part must go red for them.
Usage (with the lab environment loaded and AMC_TEST_PG=1): r96_mutate.py <repo> <W>"""
import json
import os
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
LABEL, MODULE = "AD-60e", "app/influence_execution.py"
RIVAL = "tests/test_influence_execution.py::test_rival_writes_reach_every_refusal_of_the_event_task_paths_and_the_sqlite_guards_hold"
ISOLATION = "tests/test_influence_execution.py::test_only_this_tenant_and_this_client_see_or_change_event_tasks_and_the_database_keeps_the_rules"
LOOKUP = 'found = db.scalar(text("SELECT amc_acl.influence_staff(:t, :u)"), {"t": tenant_id, "u": assignee_id})'
assert os.environ.get("AMC_TEST_PG") == "1", "a lab mutation needs AMC_TEST_PG=1"
SPECS = [
    ("1", "def add_task(", "    except DBAPIError as error:", "    except ValueError as error:", RIVAL, "the rival request key before add_task is no longer caught"),
    ("2", "def add_task(", "isinstance(error, IntegrityError)", "not isinstance(error, IntegrityError)", RIVAL, "the taken request key of add_task falls to the other message"),
    ("3", "def reassign_task(", "    except DBAPIError:", "    except ValueError:", RIVAL, "the rival reassignment before reassign_task is no longer caught"),
    ("4", "def finish_task(", "    except DBAPIError:", "    except ValueError:", RIVAL, "the rival finish before finish_task is no longer caught"),
    ("5", "def assignee_of(", LOOKUP, "found = True", ISOLATION, "the scope of the staff member in charge is no longer checked on PostgreSQL"),
]


def tree():
    return [line for line in subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True, encoding="utf-8").stdout.split("\n") if line.strip()]


before = tree()
assert not before, before
results = []
for number, after, old, new, TEST, meaning in SPECS:
    spec = W / "tmp" / f"r96-mut-{number}.json"
    spec.write_text(json.dumps({"file": MODULE, "after": after, "old": old, "new": new}), encoding="utf-8")
    source = (repo / MODULE).read_text(encoding="utf-8")
    start = source.index(after)
    marks = [source.find(mark, start + 1) for mark in ("\ndef ", "\nasync def ", "\nclass ", "\n@router.")]
    end = min([found for found in marks if found != -1] or [len(source)])
    assert source[start:end].count(old) == 1, (number, source[start:end].count(old))
    at = source.index(old, start)
    compile(source[:at] + new + source[at + len(old):], MODULE, "exec")
    log = W / "logs" / f"{LABEL}-mut-{number}.log"
    run = subprocess.run([sys.executable, "-X", "utf8", str(W / "tmp" / "code_mutate_pg.py"), str(repo), TEST, str(spec), str(log)],
                         capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, PYTEST_ADDOPTS="--tb=short"))
    out = run.stdout + run.stderr
    verdict = next((line for line in reversed(out.split("\n")) if line.startswith("reverted:")), "")
    exit_line = next((line for line in out.split("\n") if " exit " in line), "")
    code = int(exit_line.split(" exit ")[1].split()[0]) if " exit " in exit_line else -1
    red = code not in (0, -1) and "reverted: True" in verdict
    results.append(red)
    print(f"mutation {number} ({after}): {meaning}: pytest exit {code} | {verdict[:40]} | {'KILLED' if red else 'SURVIVED OR NOT REVERTED'}")
    print("   " + " | ".join(line[:150] for line in out.split("\n") if line.startswith("E  "))[:480])
after = tree()
print("tree after the mutations:", after)
print(f"RESULT: {sum(results)} of {len(results)} mutations killed")
sys.exit(0 if all(results) and after == before else 1)
