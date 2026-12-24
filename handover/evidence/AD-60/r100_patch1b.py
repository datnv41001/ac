"""Run 100: corrections of r100.py found on re-reading before the first dry run, and a provisional mode: the dry run may read a
placeholder of the default-suite log while the real suite is still running; the real write never does.
The malformed assertion is replaced as a whole line (its text could not be matched as a string).
Usage: r100_patch1b.py <r100.py> <default log of run 97> <placeholder log>"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
lines = p.read_text(encoding="utf-8").split("\n")
at = [n for n, line in enumerate(lines) if line.startswith('assert GROWN["10"] <= T["cap10"]')]
assert len(at) == 1, at
lines[at[0]] = 'assert GROWN["10"] <= T["cap10"] and GROWN["11"] <= T["cap11"] and GROWN["10"] > 0 and GROWN["11"] > 0, GROWN'
s = "\n".join(lines)


def sub(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:70])
    s = s.replace(old, new)


sub('assert D["exit"] == 0 and "ended" not in DT.split("\\n")[0][:5], D', 'assert D["exit"] == 0 and DT.rstrip().split("\\n")[-1].startswith("suite end "), D')
sub("cap10=700, cap11=500, line_cap=60,", "cap10=700, cap11=500, line_cap=60, status=[404, 409], old_reviews=[10, 11],")
sub("pg_run=73, lines=493,", "pg_run=73, lines=493, failed_run=98,")
sub('assert set(STEP) == {', 'c.fact(browser=OBS.get("browser"))\nassert set(STEP) == {')
sub('DRY = "--dry" in sys.argv[3:]', 'DRY = "--dry" in sys.argv[3:]\nPROV = "--provisional" in sys.argv[3:]  # a dry run may read a placeholder of the default-suite log\nassert not PROV or DRY, "the provisional placeholder is for dry runs only"\nDLOG = f"{PREFIX}-default-provisional.log" if PROV else f"{PREFIX}-default.log"')
sub('DT = c.log(f"{PREFIX}-default.log")', 'DT = c.log(DLOG)')
sub('D = c.pytest_log(f"{PREFIX}-default.log", tree=CODE)["pytest"]', 'D = c.pytest_log(DLOG, tree=CODE)["pytest"]')
p.write_text(s, encoding="utf-8")
print("r100.py patched")

src = Path(sys.argv[2]).read_text(encoding="utf-8").split("\n")
assert src[0].startswith("tree 26253da uncommitted=0") and any(line == "pytest exit=0" for line in src), src[:1]
body = [line for line in src if line.strip()]
out = ["tree 152d649 uncommitted=0 | PROVISIONAL PLACEHOLDER for the dry run only (copied from the log of run 97)", *body[1:], "suite end 00:00:00"]
Path(sys.argv[3]).write_text("\n".join(out) + "\n", encoding="utf-8")
print("placeholder written:", len(out), "lines")
