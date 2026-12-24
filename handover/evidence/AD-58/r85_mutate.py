"""Run 85: four mutations of app/contracts.py (every except branch on a write path disabled), each reverted via git checkout,
each with its own log; every mutation must kill tests/test_contracts.py on PostgreSQL lab (AMC_TEST_PG=1).
Usage: r85_mutate.py <repo> <W>"""
import json
import os
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
LABEL = "AD-58f"
SPECS = [
    ("1", "app/contracts.py", "def create_contract(", "    except IntegrityError:", "    except ValueError:", "create_contract race catch"),
    ("2", "app/contracts.py", "def sign_contract(", "    except DBAPIError:", "    except ValueError:", "sign_contract race catch"),
    ("3", "app/contracts.py", "def create_annex(", "    except IntegrityError:", "    except ValueError:", "create_annex race catch"),
    ("4", "app/contracts.py", "def sign_annex(", "    except DBAPIError:", "    except ValueError:", "sign_annex race catch"),
]
status = [line for line in subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True, encoding="utf-8").stdout.split("\n") if line.strip()]
assert all("AMC-AUTO-DEV-LEDGER" in line for line in status), status
results = []
for number, name, after, old, new, meaning in SPECS:
    spec = W / "tmp" / f"r85-mut-{number}.json"
    spec.write_text(json.dumps({"file": name, "after": after, "old": old, "new": new}), encoding="utf-8")
    source = (repo / name).read_text(encoding="utf-8")
    start = source.index(after)
    marks = [source.find(mark, start + 1) for mark in ("\ndef ", "\n@router.", "\nclass ")]
    end = min([found for found in marks if found != -1] or [len(source)])
    assert source[start:end].count(old) == 1, (number, source[start:end].count(old))
    at = source.index(old, start)
    compile(source[:at] + new + source[at + len(old):], name, "exec")
    env = dict(os.environ, PYTEST_ADDOPTS="--tb=short -k rival_insertion")
    log = W / "logs" / f"{LABEL}-mut-{number}.log"
    run = subprocess.run([sys.executable, "-X", "utf8", str(W / "tmp" / "code_mutate_pg.py"), str(repo), "tests/test_contracts.py", str(spec), str(log)],
                         capture_output=True, text=True, encoding="utf-8", env=env)
    out = run.stdout + run.stderr
    verdict = next((line for line in reversed(out.split("\n")) if line.startswith("reverted:")), "")
    exit_line = next((line for line in out.split("\n") if " exit " in line), "")
    code = int(exit_line.split(" exit ")[1].split()[0]) if " exit " in exit_line else -1
    red = code not in (0, -1) and "reverted: True" in verdict
    results.append(red)
    print(f"mutation {number} ({meaning}): pytest exit {code} | {verdict[:60]} | {'KILLED' if red else 'SURVIVED'}")
after = [line for line in subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True, encoding="utf-8").stdout.split("\n") if line.strip()]
print("tree after mutations:", after, "| only ledger open:", all("AMC-AUTO-DEV-LEDGER" in line for line in after))
print(f"RESULT: {sum(results)} of {len(results)} mutations killed")
sys.exit(0 if all(results) and after == status else 1)
