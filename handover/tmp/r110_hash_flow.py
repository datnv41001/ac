"""Run 110: add the evidence files of this run to the hash listing through r41_hashes.py (new names, and listed names whose
content changed), then write hashes-verify-110.txt from a verification run made BEFORE that file itself is listed.
A second pass is allowed: the verify file is then already listed and only updated, so the count does not grow.
Usage: r110_hash_flow.py <evidence dir> <tmp dir>"""
import ast
import re
import subprocess
import sys
from pathlib import Path

E, T = Path(sys.argv[1]), Path(sys.argv[2])
VERIFY = "hashes-verify-110.txt"


def run(*args):
    result = subprocess.run([sys.executable, "-X", "utf8", str(T / "r41_hashes.py"), str(E), *args], capture_output=True, text=True, encoding="utf-8")
    assert result.returncode == 0, result.stderr[-500:]
    return result.stdout


def parse(output):
    hit = re.search(r"listed (\d+) \| listed but changed: (\[.*?\]) \| listed but absent: (\[.*?\])", output)
    assert hit, output[:300]
    return int(hit.group(1)), ast.literal_eval(hit.group(2)), ast.literal_eval(hit.group(3))


# the folder of AD-60 is shared by the runs of the item (its listing exists); a folder without a listing takes every file as a new name
listing = E / "tools-sha256.txt"
listed = {line.partition(" *")[2] for line in listing.read_text(encoding="utf-8").split("\n") if line} if listing.exists() else set()
if not listing.exists():
    listing.write_bytes(b"")  # the hash tool reads the listing before it writes one
verify_listed = VERIFY in listed
before = run()
count, changed, absent = parse(before)
print("before:", count, "listed | changed:", changed, "| absent:", absent, "| verify file already listed:", verify_listed)
names = sorted(p.name for p in E.iterdir() if p.is_file() and p.name != "tools-sha256.txt" and p.name != VERIFY and p.name not in listed) + [n for n in changed if n != VERIFY]
assert names and len(set(names)) == len(names) and all(" " not in n and "\r" not in n for n in names), names[:5]
assert all((E / n).is_file() for n in names)
(T / "r110-hash-names.txt").write_text("\n".join(names) + "\n", encoding="utf-8", newline="\n")
written = run("--write", *names)
kinds = {kind: sum(1 for line in written.split("\n") if line.startswith(kind)) for kind in ("added", "updated", "kept")}
print("listed now:", len(names), "names |", kinds)
assert kinds["added"] + kinds["updated"] + kinds["kept"] == len(names) and f"written: {count + kinds['added']} lines" in written, written[-300:]
verify = run()
count2, changed2, absent2 = parse(verify)
assert not changed2 and not absent2, (changed2, absent2)
(E / VERIFY).write_text(verify, encoding="utf-8", newline="\n")
run("--write", VERIFY)
final = run()
count3, changed3, absent3 = parse(final)
print("final:", count3, "listed | changed:", changed3, "| absent:", absent3)
assert count3 == count2 + (0 if verify_listed else 1) and not changed3 and not absent3, final[:300]
print(f"RESULT: listing holds {count3} files, none changed, none absent; {len(names)} names written this run")
