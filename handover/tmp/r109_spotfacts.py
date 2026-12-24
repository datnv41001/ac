"""Run 109: print the facts behind the failed checks of the spot check (archive layout, lesson number). Read-only.
Usage: r109_spotfacts.py <repo> <out>"""
import re
import subprocess
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
L = []


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def rows(text):
    return text.replace("\r\n", "\n").split("\n")


head_arc, prev_arc = rows(git("show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md")), rows(git("show", "HEAD~1:docs/AMC-AUTO-DEV-ARCHIVE.md"))
head_les, prev_les = rows(git("show", "HEAD:docs/AMC-AUTO-DEV-LESSONS.md")), rows(git("show", "HEAD~1:docs/AMC-AUTO-DEV-LESSONS.md"))
added = [r for r in head_arc if r not in set(prev_arc)]
L.append(f"added {len(added)}; lens {[len(r) for r in added]}")
for r in added:
    i = head_arc.index(r)
    L.append(f"--- at {i}: {r[:50]!r}")
    for j in (i - 2, i - 1, i + 1):
        L.append(f"   [{j}] {head_arc[j][:70]!r}")
num = lambda rs: [r for r in rs if re.match(r"^\d+\. ", r)]  # noqa: E731
L.append(f"lessons numbered: head {len(num(head_les))}, prev {len(num(prev_les))}; last head: {num(head_les)[-1][:90]!r} … {num(head_les)[-1][-40:]!r}")
L.append(f"prev last: {num(prev_les)[-1][:60]!r}; head[:-1] == prev: {num(head_les)[:-1] == num(prev_les)}")
L.append(f"lines of the lessons file: head {len(head_les)}, prev {len(prev_les)}; changed lines: {[i for i, (a, b) in enumerate(zip(head_les, prev_les)) if a != b][:5]}")
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print("written", len(L), "lines")
