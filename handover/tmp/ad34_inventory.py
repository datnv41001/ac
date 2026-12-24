"""Evidence for AD-34: a mechanical listing of the evaluation assets (read-only), saved outside the repository.

Usage: ad34_inventory.py <repo> <out file>
Lists every file under docs/evaluation and tests/evaluation with its line count, and evaluation-like names under
scripts/, engineering/ and the CI workflow. Counts are computed here; nothing is interpreted.
"""

import subprocess
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
out.parent.mkdir(parents=True, exist_ok=True)
lines = []


def tracked(*prefixes):
    return subprocess.run(["git", "-C", str(repo), "ls-files", *prefixes], capture_output=True, check=True, encoding="utf-8").stdout.splitlines()


def count_lines(path):
    try:
        return sum(1 for _ in (repo / path).open("rb"))
    except OSError:
        return -1


for folder in ("docs/evaluation", "tests/evaluation"):
    files = tracked(folder)
    by_top = {}
    for name in files:
        parts = name.split("/")
        key = parts[2] if len(parts) > 3 or (len(parts) == 3 and "." not in parts[2]) else "(files at the root)"
        by_top.setdefault(key, []).append(name)
    lines.append(f"== {folder}: {len(files)} tracked files")
    for key in sorted(by_top):
        total = sum(count_lines(name) for name in by_top[key])
        lines.append(f"   {key}: {len(by_top[key])} files, {total} lines")
    lines.append("   root files: " + ", ".join(sorted(Path(name).name for name in by_top.get("(files at the root)", []))))

others = [name for name in tracked("scripts", "engineering", ".github/workflows") if any(word in name.lower() for word in ("eval", "bench", "holdout", "rubric", "compare", "score", "blind", "judge", "ci.yml"))]
lines.append(f"== evaluation-like names under scripts/, engineering/, .github/workflows: {len(others)}")
lines.extend("   " + name for name in others)
for name in ("tests/test_evaluation.py", "tests/test_c3_holdout.py", "tests/test_c3_quality.py"):
    lines.append(f"   {name}: {'exists' if (repo / name).exists() else 'absent'}")
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
