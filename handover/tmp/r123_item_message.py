"""Run 123: the message of the item commit of part three's page. Every number is read from the logs of this run (the four
journeys on SQLite), from Git (the diff that is about to be committed) and from the lock record; nothing is typed by hand.
The commit carries exactly the four item files of tmp/r123-item-files.txt — NO lock record (run 123 records no fingerprint).
Usage: r123_item_message.py <repo> <W>   (after the journeys, before the item commit)"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
LB = "AD-59i"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


FILES = [line.strip() for line in (W / "tmp" / "r123-item-files.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
CHANGED = sorted(line[3:].strip().replace("\\", "/") for line in git("status", "--porcelain").splitlines() if line.strip())
assert CHANGED == sorted(FILES), CHANGED  # the tree holds exactly the four item files (no lock record: no fingerprint in this run)
journey = (W / "logs" / f"{LB}-journey-1.log").read_text(encoding="utf-8", errors="replace")
J = re.search(r"^(\d+) passed(?:, (\d+) skipped)? in ([\d.]+)s", journey, re.M)
assert J and "pytest exit=0" in journey, journey[-200:]
NO = len(json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"])
NEWEST = list(json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"])[-1]
assert NO == 221 and NEWEST.startswith("e7000ae9da77"), (NO, NEWEST[:12])
DESK = (repo / "app" / "static" / "billing-desk.js").read_text(encoding="utf-8")
INDEX = (repo / "app" / "static" / "index.html").read_text(encoding="utf-8")
SECTIONS = [s for s in ("Thanh toán giả định", "Hoàn tiền", "Nhắc nợ") if s in DESK or s in INDEX]
assert len(SECTIONS) == 3, SECTIONS
JN = len(re.findall(r"^def test_", (repo / "tests" / "browser_billing.py").read_text(encoding="utf-8"), re.M))
SHEET = (W / "tmp" / "r123-sheet-commit.txt").read_text(encoding="utf-8").strip()
text = f"""AD-59 part three page: the sections Thanh toán giả định, Hoàn tiền and Nhắc nợ of #/billing — the fourth journey of tests/browser_billing.py

The sheet of part three's page was amended and committed BEFORE this page ({SHEET}: fields 8 and 11). One commit of
{len(FILES)} item files, NO lock record (nothing under app/ or migrations/ changes: no fingerprint is recorded in this run;
the record keeps {NO} with {NEWEST[:12]} the newest):

- app/static/billing-desk.js and app/static/billing-desk.css: the three sections of part three ({", ".join(SECTIONS)})
  on the billing desk, per role (editor without them, viewer reading, admin and owner acting), every write audited.
- app/static/index.html: the containers of the three sections.
- tests/browser_billing.py: the FOURTH Chromium journey appended ({JN} journeys in the file); red on the old page first,
  then green; the two older parts' journeys stay byte-identical.

The four journeys ran on SQLite (AMC_TEST_PG unset) on this uncommitted tree: {J.group(1)} passed ({J.group(3)} s);
ruff clean. The default suite follows on the clean tree of this commit; run 123 records its numbers
(the floor is expected to keep 1310/794/516/43: the page adds no test to the default suite).
"""
out = W / "tmp" / "r123-commit-msg-item.txt"
out.write_text(text, encoding="utf-8", newline="\n")
print(f"item message written: {len(FILES)} item files (no lock record), journeys {J.group(1)} passed ({J.group(3)} s), {JN} in file, fingerprint kept {NEWEST[:12]} no. {NO}")
