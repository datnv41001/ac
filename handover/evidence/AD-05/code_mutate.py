"""Mutation check of one negative test: apply one temporary code change, expect the test red on SQLite, revert the
file in a `finally` block whatever happens, and print whether the tree is back to its state.
Usage: code_mutate.py <repo> <test file> <spec.json> <log>   (spec: {"file", "after": anchor or "-", "old", "new"})"""
import json
import os
import subprocess
import sys
from pathlib import Path

repo, test, spec, log = Path(sys.argv[1]), sys.argv[2], json.loads(Path(sys.argv[3]).read_text(encoding="utf-8")), Path(sys.argv[4])
name, after, old, new = spec["file"], spec["after"], spec["old"], spec["new"]
path = repo / name
with open(path, encoding="utf-8", newline="") as handle:
    source = handle.read()
start = 0 if after == "-" else source.index(after)
# With an anchor the old text must be unique inside the anchored block: a function, a route or a class.
marks = (source.find(mark, start + 1) for mark in ("\ndef ", "\nasync def ", "\n@app.", "\nclass ", "\n@dataclass"))
end = len(source) if after == "-" else min([found for found in marks if found != -1] or [len(source)])
assert source[start:end].count(old) == 1, (name, source[start:end].count(old))
at = source.index(old, start)
with open(path, "w", encoding="utf-8", newline="") as handle:
    handle.write(source[:at] + new + source[at + len(old):])
try:
    with log.open("w", encoding="utf-8") as handle:
        code = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", test],
                              cwd=repo, stdout=handle, stderr=subprocess.STDOUT, env={k: v for k, v in os.environ.items() if k != "AMC_TEST_PG"}).returncode
    lines = log.read_text(encoding="utf-8").strip().splitlines()
    print(name, "exit", code, "|", lines[-1])
    print("\n".join(line[:230] for line in lines if line.startswith("E  ") and ("assert" in line or "Error" in line))[:700])
finally:
    subprocess.run(["git", "-C", str(repo), "checkout", "--", name], check=True)
status = [line for line in subprocess.run(["git", "-C", str(repo), "status", "--short"], capture_output=True, text=True).stdout.split("\n") if line.strip()]
print("reverted:", name not in "".join(status), "| tree:", status)
