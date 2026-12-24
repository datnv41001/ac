"""Run 95: six mutations of app/influence_execution.py, each compile-checked and reverted by code_mutate_pg.py. Four are the
single except branch of each route of AD-60 part three; two are the except IntegrityError branches of part two that run 94
could not tell from their sibling clause (the rival test now asserts the detail text). The rival-write test of each part must
go red for every one.
Usage (with the lab environment loaded and AMC_TEST_PG=1): r95_mutate.py <repo> <W>"""
import json
import os
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
LABEL, MODULE = "AD-60d", "app/influence_execution.py"
AGREEMENTS = "tests/test_influence_execution.py::test_rival_writes_reach_every_refusal_of_the_agreement_paths_and_the_sqlite_guards_hold"
DRAFTS = "tests/test_influence_execution.py::test_rival_writes_reach_every_refusal_of_the_draft_paths_and_the_sqlite_guards_hold"
assert os.environ.get("AMC_TEST_PG") == "1", "a lab mutation needs AMC_TEST_PG=1"
SPECS = [
    ("1", "def add_agreement(", "    except DBAPIError as error:", "    except ValueError as error:", AGREEMENTS, "rival request key before add_agreement is no longer caught"),
    ("2", "def revise_agreement(", "    except DBAPIError as error:", "    except ValueError as error:", AGREEMENTS, "rival revision number before revise_agreement is no longer caught"),
    ("3", "def approve_agreement(", "    except DBAPIError as error:", "    except ValueError as error:", AGREEMENTS, "rival approval before approve_agreement is no longer caught"),
    ("4", "def record_contract(", "    except DBAPIError:", "    except ValueError:", AGREEMENTS, "rival revision before the signing step is no longer caught"),
    ("5", "def revise_draft(", "    except IntegrityError:", "    except ValueError:", DRAFTS, "the taken revision number of revise_draft falls to the sibling clause, whose text differs"),
    ("6", "def check_draft(", "    except IntegrityError:", "    except ValueError:", DRAFTS, "the taken pass of check_draft falls to the sibling clause, whose text differs"),
]


def tree():
    return [line for line in subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True, encoding="utf-8").stdout.split("\n") if line.strip()]


before = tree()
assert not before, before
results = []
for number, after, old, new, TEST, meaning in SPECS:
    spec = W / "tmp" / f"r95-mut-{number}.json"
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
