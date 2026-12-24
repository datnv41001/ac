"""Mutation check of the row 4 test (run 27): apply one temporary code change, expect the test red on SQLite,
revert the file in a `finally` block whatever happens, and print whether the tree is back to its state.
Usage: r27_mutate.py <repo> <approval|command-keys> <log>"""
import os
import subprocess
import sys
from pathlib import Path

repo, preset, log = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
OLD = 'output = validate_output(raw, stage, run.plan, run.knowledge["sources"], run.knowledge.get(\'registry\'))'
PRESETS = {
    "approval": ("app/main.py", "def review_deliverable(", 'member(db, user, tenant_id, "admin")', 'member(db, user, tenant_id, "editor")'),
    "command-keys": ("app/workforce_worker.py", "-",
                     OLD, OLD + ' | {key: value for key, value in raw.items() if key not in ("text", "sections", "source_ids")}'),
}
name, after, old, new = PRESETS[preset]
path = repo / name
with open(path, encoding="utf-8", newline="") as handle:
    source = handle.read()
start = 0 if after == "-" else source.index(after)
end = len(source) if after == "-" else source.index("\n@app.", start)
assert source[start:end].count(old) == 1, (name, source[start:end].count(old))
at = source.index(old, start)
path.write_text(source[:at] + new + source[at + len(old):], encoding="utf-8", newline="")
try:
    with log.open("w", encoding="utf-8") as handle:
        code = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_model_instruction_authority.py"],
                              cwd=repo, stdout=handle, stderr=subprocess.STDOUT, env={k: v for k, v in os.environ.items() if k != "AMC_TEST_PG"}).returncode
    lines = log.read_text(encoding="utf-8").strip().splitlines()
    print(preset, name, "exit", code, "|", lines[-1])
    print("\n".join(line[:230] for line in lines if line.startswith("E  ") and ("assert" in line or "Error" in line))[:700])
finally:
    subprocess.run(["git", "-C", str(repo), "checkout", "--", name], check=True)
status = [line for line in subprocess.run(["git", "-C", str(repo), "status", "--short"], capture_output=True, text=True).stdout.split("\n") if line.strip()]
print("reverted:", name not in "".join(status), "| tree:", status)
