import subprocess, sys
repo, SHEET, REC = sys.argv[1], sys.argv[2], sys.argv[3]
def at(c, p):
    return subprocess.run(["git", "-C", repo, "show", f"{c}:{p}"], capture_output=True, encoding="utf-8", check=True).stdout
for c in (SHEET, REC):
    rows = [line for line in at(c, "docs/AMC-AUTO-DEV-LEDGER.md").split("\n") if line.startswith("| 8. ")]
    print(c, len(rows), [len(r) for r in rows], [r[-70:] for r in rows])
