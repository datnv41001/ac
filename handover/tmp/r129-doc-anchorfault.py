"""Rehearsal step 6: the anchor fault. Alters line 7 of docs/BILLING-OPERATIONS.md of a pristine clone by one
character («đang làm» -> «đang lam»), then runs the patch tool with --write; the tool must stop before writing
anything: the bytes of all three documents are the same after the run as before it.
Usage: r129-doc-anchorfault.py <clone> <patch-tool> <day>"""
import hashlib
import subprocess
import sys
from pathlib import Path

clone, tool, day = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
docs = [clone / "docs" / n for n in ("BILLING-OPERATIONS.md", "IMPLEMENTATION_STATUS.md", "PR9-TRACEABILITY.md")]
bill = docs[0]
lines = bill.read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
needle = "`AD-59` đang làm, chưa đóng ở mức L3 trong lab"
assert lines[6].count(needle) == 1, "line 7 does not carry the level sentence"
lines[6] = lines[6].replace(needle, "`AD-59` đang lam, chưa đóng ở mức L3 trong lab")
bill.write_bytes("\r\n".join(lines).encode("utf-8"))
print("altered line 7 of BILLING-OPERATIONS.md by one character: «đang làm» -> «đang lam»")
before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in docs}
run = subprocess.run([sys.executable, "-X", "utf8", str(tool), str(clone), "--write", "--day", day], capture_output=True, encoding="utf-8")
print(f"patch tool exit: {run.returncode}")
print((run.stdout + run.stderr).strip().splitlines()[-1])
after = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in docs}
same = [str(p.name) for p in docs if before[p] == after[p]]
print(f"documents whose bytes are unchanged after the failed run: {same}")
status = subprocess.run(["git", "-C", str(clone), "status", "--porcelain"], capture_output=True, encoding="utf-8").stdout
print(f"git status --porcelain after the failed run:\n{status}", end="")
assert run.returncode != 0 and len(same) == 3, "the tool must stop before writing anything"
print("ANCHOR-FAULT OK: the patch tool stopped before writing anything")
