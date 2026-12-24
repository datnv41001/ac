"""Run 108, read-only: refusal messages of the influence line and the status codes its tests assert, by role.
Usage: r108_roles.py <repo> <out>"""
import re
import sys
from collections import Counter
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])


def read(name):
    return (repo / name).read_text(encoding="utf-8")


src, test, brief = read("app/influence_execution.py"), read("tests/test_influence_execution.py"), read("app/influence.py")
L = []
L.append(f"HTTPException occurrences: execution {src.count('HTTPException')}, brief {brief.count('HTTPException')}")
for name, text in (("app/influence_execution.py", src), ("app/influence.py", brief)):
    calls = sorted(set(m.group(0)[:170] for m in re.finditer(r"HTTPException\([^\n]*", text)))
    L.append(f"{name}: {len(calls)} distinct HTTPException calls")
    for c in calls:
        L.append("   " + c)
for name, text in (("tests/test_influence_execution.py", test), ("tests/test_influence.py", read("tests/test_influence.py"))):
    L.append(f"{name} status_code counts: {dict(Counter(re.findall(r'status_code == (\d{3})', text)))}")
for code in ("403", "404", "409", "422"):
    lines = [line.strip() for line in test.splitlines() if f"== {code}" in line]
    L.append(f"lines asserting {code} in tests/test_influence_execution.py: {len(lines)}")
    for line in lines[:40]:
        L.append("   " + line[:190])
viewer = [line.strip() for line in test.splitlines() if "viewer" in line and "client" not in line][:20]
L.append("lines naming a non-client viewer: " + str(viewer))
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print("roles lines", len(L))
