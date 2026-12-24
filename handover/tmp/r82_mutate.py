"""Run 82: six mutations of the quote module, each one in the file and reverted by the tool, each with its own log; after each one the test
file must be red, or the test does not bite. The item files are committed first: the tool reverts with `git checkout -- <file>`.
Usage: r82_mutate.py <repo> <W>   (run with the lab environment loaded and AMC_TEST_PG=1 for the PostgreSQL arms; the SQLite arm drops it)"""
import json
import os
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
LABEL = "AD-58c"
SPECS = [
    ("1", "app/quotes.py", "def create_service(", "    except IntegrityError:", "    except ValueError:", "postgresql",
     "the race on the catalog entry is no longer caught"),
    ("2", "app/quotes.py", "def change_service(", "    except (IntegrityError, DBAPIError):", "    except ValueError:", "postgresql",
     "a refused change of a catalog entry is no longer caught"),
    ("3", "app/quotes.py", "def create_quote(", "    except IntegrityError:", "    except ValueError:", "postgresql",
     "the race on the quote is no longer caught"),
    ("4", "app/quotes.py", "def decline_quote(", "    except DBAPIError:", "    except ValueError:", "postgresql",
     "a decline that comes second is no longer caught"),
    ("5", "app/quotes.py", "def place_order(", "    except (IntegrityError, DBAPIError):", "    except ValueError:", "postgresql",
     "a second order on a quote is no longer caught"),
    ("6", "app/quote_models.py", "-", "CREATE TRIGGER IF NOT EXISTS quote_closed_kept BEFORE UPDATE OF closed_at, sent_at ON quotes",
     "CREATE TRIGGER IF NOT EXISTS quote_closed_kept BEFORE UPDATE OF sent_at ON quotes", "sqlite",
     "the SQLite guard that keeps a closed quote no longer fires"),
]
status = [line for line in subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True, encoding="utf-8").stdout.split("\n") if line.strip()]
assert all("AMC-AUTO-DEV-LEDGER" in line for line in status), status  # the item files are committed; only the ledger may be open
results = []
for number, name, after, old, new, arm, meaning in SPECS:
    spec = W / "tmp" / f"r82-mut-{number}.json"
    spec.write_text(json.dumps({"file": name, "after": after, "old": old, "new": new}), encoding="utf-8")
    # the mutated source must compile before it is written to the file: a red from a broken spec is not evidence
    source = (repo / name).read_text(encoding="utf-8")
    start = 0 if after == "-" else source.index(after)
    marks = [source.find(mark, start + 1) for mark in ("\ndef ", "\nasync def ", "\n@app.", "\nclass ", "\n@dataclass")]
    end = len(source) if after == "-" else min([found for found in marks if found != -1] or [len(source)])
    assert source[start:end].count(old) == 1, (number, source[start:end].count(old))
    at = source.index(old, start)
    compile(source[:at] + new + source[at + len(old):], name, "exec")
    env = dict(os.environ, PYTEST_ADDOPTS="--tb=short")
    if arm == "sqlite":
        env.pop("AMC_TEST_PG", None)
    log = W / "logs" / f"{LABEL}-mut-{number}.log"
    run = subprocess.run([sys.executable, "-X", "utf8", str(W / "tmp" / "code_mutate_pg.py"), str(repo), "tests/test_quotes.py", str(spec), str(log)],
                         capture_output=True, text=True, encoding="utf-8", env=env)
    out = run.stdout + run.stderr
    verdict = next((line for line in reversed(out.split("\n")) if line.startswith("reverted:")), "")
    exit_line = next((line for line in out.split("\n") if " exit " in line), "")
    code = int(exit_line.split(" exit ")[1].split()[0]) if " exit " in exit_line else -1
    red = code not in (0, -1) and "reverted: True" in verdict
    results.append(red)
    print(f"mutation {number} ({arm}) {meaning}: pytest exit {code} | {verdict[:60]} | {'KILLED' if red else 'SURVIVED OR NOT REVERTED'}")
    print("   " + " | ".join(line[:150] for line in out.split("\n") if line.startswith("E  "))[:400])
after = [line for line in subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True, encoding="utf-8").stdout.split("\n") if line.strip()]
print("tree after the mutations:", after, "| only the ledger open:", all("AMC-AUTO-DEV-LEDGER" in line for line in after))
print(f"RESULT: {sum(results)} of {len(results)} mutations killed")
sys.exit(0 if all(results) and after == status else 1)
