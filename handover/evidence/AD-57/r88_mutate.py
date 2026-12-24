"""Run 88: seven mutations of AD-57 part one (all five except branches on PostgreSQL lab + two SQLite guards), each compile-checked
and reverted cleanly via code_mutate_pg.py; every mutation must be KILLED.
Usage: r88_mutate.py <repo> <W>"""
import json
import os
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
LABEL = "AD-57b"
SPECS = [
    ("1", "app/support_ops.py", "def create_article(", "    except IntegrityError:", "    except ValueError:", "postgresql",
     "rival duplicate slug on create_article is no longer caught"),
    ("2", "app/support_ops.py", "def create_ticket(", "    except IntegrityError:", "    except ValueError:", "postgresql",
     "rival duplicate request_key on create_ticket is no longer caught"),
    ("3", "app/support_ops.py", "def add_reply(", "    except IntegrityError:", "    except ValueError:", "postgresql",
     "rival concurrent reply seq on add_reply is no longer caught"),
    ("4", "app/support_ops.py", "def reopen_ticket(", "    except DBAPIError:", "    except ValueError:", "postgresql",
     "rival close before client reopen_ticket is no longer caught"),
    ("5", "app/support_ops.py", "def escalate_ticket(", "    except IntegrityError:", "    except ValueError:", "postgresql",
     "rival incident insert on escalate_ticket is no longer caught"),
    ("6", "app/support_ops.py", "def visible_articles(",
     "stmt = stmt.where(Article.state == \"published\", Article.audience == \"client_visible\", Article.published_at.is_not(None))",
     "stmt = stmt.where(Article.audience == \"client_visible\")", "sqlite",
     "client_viewer article filter no longer hides drafts/archived articles"),
    ("7", "app/support_ops_models.py", "-",
     "WHEN (OLD.status = 'closed')",
     "WHEN (OLD.status = 'never_closed')", "sqlite",
     "SQLite guard no longer locks closed tickets"),
]
status = [line for line in subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True, encoding="utf-8").stdout.split("\n") if line.strip()]
assert not status, status
results = []
for number, name, after, old, new, arm, meaning in SPECS:
    spec = W / "tmp" / f"r88-mut-{number}.json"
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
    run = subprocess.run([sys.executable, "-X", "utf8", str(W / "tmp" / "code_mutate_pg.py"), str(repo), "tests/test_support_ops.py", str(spec), str(log)],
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
print("tree after the mutations:", after)
print(f"RESULT: {sum(results)} of {len(results)} mutations killed")
sys.exit(0 if all(results) and after == status else 1)
