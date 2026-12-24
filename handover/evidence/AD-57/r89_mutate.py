"""Run 89: four mutations of AD-57 part two (both except branches on PostgreSQL lab + two SQLite guards), each compile-checked
and reverted cleanly via code_mutate_pg.py; every mutation must be KILLED.
Usage: r89_mutate.py <repo> <W>"""
import json
import os
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
LABEL = "AD-57c"
SPECS = [
    ("1", "app/support_flags.py", "def create_flag(", "    except IntegrityError:", "    except ValueError:", "postgresql",
     "rival duplicate flag_key on create_flag is no longer caught"),
    ("2", "app/support_flags.py", "def update_flag(", "    except (IntegrityError, DBAPIError):", "    except ValueError:", "postgresql",
     "rival version update on update_flag is no longer caught"),
    ("3", "app/support_flags.py", "def require_staff_reader(", "    if membership.role == \"client_viewer\":", "    if membership.role == \"never_role\":", "sqlite",
     "client_viewer is no longer blocked from reading feature flags on SQLite"),
    ("4", "app/support_flags_models.py", "-", "WHEN NEW.version <> OLD.version + 1", "WHEN NEW.version < 0", "sqlite",
     "SQLite guard no longer enforces version increment by one"),
]
status = [line for line in subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True, encoding="utf-8").stdout.split("\n") if line.strip()]
assert all("AMC-AUTO-DEV-LEDGER" in line for line in status), status
results = []
for number, name, after, old, new, arm, meaning in SPECS:
    spec = W / "tmp" / f"r89-mut-{number}.json"
    spec.write_text(json.dumps({"file": name, "after": after, "old": old, "new": new}), encoding="utf-8")
    source = (repo / name).read_text(encoding="utf-8")
    start = 0 if after == "-" else source.index(after)
    marks = [source.find(mark, start + 1) for mark in ("\ndef ", "\nasync def ", "\n@router.", "\nclass ", "\n@dataclass")]
    end = len(source) if after == "-" else min([found for found in marks if found != -1] or [len(source)])
    assert source[start:end].count(old) == 1, (number, source[start:end].count(old))
    at = source.index(old, start)
    compile(source[:at] + new + source[at + len(old):], name, "exec")
    env = dict(os.environ, PYTEST_ADDOPTS="--tb=short")
    if arm == "sqlite":
        env.pop("AMC_TEST_PG", None)
    log = W / "logs" / f"{LABEL}-mut-{number}.log"
    run = subprocess.run([sys.executable, "-X", "utf8", str(W / "tmp" / "code_mutate_pg.py"), str(repo), "tests/test_support_flags.py", str(spec), str(log)],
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
print("tree after the mutations:", after, "| only ledger open:", all("AMC-AUTO-DEV-LEDGER" in line for line in after))
print(f"RESULT: {sum(results)} of {len(results)} mutations killed")
sys.exit(0 if all(results) and after == status else 1)
