"""Mutation check with several code changes at once: every spec is applied, the test runs on SQLite, all touched files are
reverted in a `finally` block whatever happens, and the tree state is printed.
Usage: r40_mutate_multi.py <repo> <test file> <log> <spec.json> [<spec.json> ...]   (spec: {"file", "after", "old", "new"})"""
import json
import os
import subprocess
import sys
from pathlib import Path

repo, test, log, specs = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), [json.loads(Path(name).read_text(encoding="utf-8")) for name in sys.argv[4:]]
sources = {}


def edit(spec):
    """The same rule as code_mutate.py: the old text must be unique inside the block that follows the anchor."""
    path = repo / spec["file"]
    if spec["file"] not in sources:
        with open(path, encoding="utf-8", newline="") as handle:
            sources[spec["file"]] = handle.read()
    source = sources[spec["file"]]
    start = source.index(spec["after"])
    marks = (source.find(mark, start + 1) for mark in ("\ndef ", "\nasync def ", "\n@app.", "\nclass "))
    end = min([found for found in marks if found != -1] or [len(source)])
    assert source[start:end].count(spec["old"]) == 1, (spec["file"], source[start:end].count(spec["old"]))
    at = source.index(spec["old"], start)
    sources[spec["file"]] = source[:at] + spec["new"] + source[at + len(spec["old"]):]


try:
    for spec in specs:
        edit(spec)
    for name, source in sources.items():
        with open(repo / name, "w", encoding="utf-8", newline="") as handle:
            handle.write(source)
    with log.open("w", encoding="utf-8") as handle:
        code = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", test], cwd=repo, stdout=handle, stderr=subprocess.STDOUT,
                              env={k: v for k, v in os.environ.items() if k != "AMC_TEST_PG"}).returncode
    lines = log.read_text(encoding="utf-8").strip().splitlines()
    print("mutations:", " + ".join(spec["file"] for spec in specs), "| exit", code, "|", lines[-1])
    print("\n".join(line[:230] for line in lines if line.startswith("E  ") and ("assert" in line or "Error" in line))[:700])
finally:
    subprocess.run(["git", "-C", str(repo), "checkout", "--", *sources], check=True)
status = [line for line in subprocess.run(["git", "-C", str(repo), "status", "--short"], capture_output=True, text=True).stdout.split("\n") if line.strip()]
print("reverted:", not any(name in "".join(status) for name in sources), "| tree:", status)
