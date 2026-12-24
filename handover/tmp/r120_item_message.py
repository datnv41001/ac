"""Run 120: the message of the item commit of the PAGE of part two. Every number is read from the logs of this run (the
targeted tests on SQLite, the journey's RED log) and from Git (the diff that is about to be committed, the runtime lock
record); nothing is typed by hand. The commit carries exactly the four item files of tmp/r120-item-files.txt — the three
static files and the journey file; NO fingerprint record exists in this run (static files and tests lie outside the
fingerprint scope), so the lock record is NOT part of the change set.
Usage: r120_item_message.py <repo> <W>   (after part COPY, before the item commit)"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
LB = "AD-59f"
PREV = "24b7299"
REHEARSAL = os.environ.get("PLACEHOLDER") == "1"  # only the rehearsal with the placeholder journey file (unchanged): the real files run the real asserts


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


FILES = [line.strip() for line in (W / "tmp" / "r120-item-files.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
assert sorted(FILES) == ["app/static/billing-desk.css", "app/static/billing-desk.js", "app/static/index.html", "tests/browser_billing.py"], FILES
CHANGED = sorted(line[3:].strip().replace("\\", "/") for line in git("status", "--porcelain").splitlines() if line.strip())
assert CHANGED == sorted(FILES), CHANGED  # the tree holds exactly the four item files (nothing else, no lock record)
sql = (W / "logs" / f"{LB}-sqlite-1.log").read_text(encoding="utf-8", errors="replace")
S = re.search(r"^(\d+) passed, (\d+) skipped in ([\d.]+)s", sql, re.M)
assert S and "pytest exit=0" in sql, (S, sql[-200:])
red = (W / "logs" / f"{LB}-journey-red.log").read_text(encoding="utf-8", errors="replace")
R = next(part for part in reversed(red.split("\n")) if re.search(r"\d+ failed", part))
FAILED = int(re.search(r"(\d+) failed", R).group(1))
assert FAILED >= 1, R  # the third journey is red on the old page
DIFF = git("diff", "--numstat", "--", "tests/browser_billing.py").strip()
ADDS, DELES = (int(x) for x in DIFF.split("\t")[:2]) if DIFF else (0, 0)  # numstat: additions, deletions, path
REMOVED = [line[1:].rstrip("\r") for line in git("diff", "-U0", "--", "tests/browser_billing.py").splitlines() if line.startswith("-") and not line.startswith("---")]
OLD_J = git("show", f"{PREV}:tests/browser_billing.py").replace("\r\n", "\n")
NEW_J = (repo / "tests" / "browser_billing.py").read_text(encoding="utf-8").replace("\r\n", "\n")
MARK_J = '@pytest.mark.parametrize("api", ["sqlite"], indirect=True)'  # the decorator of the first journey: from here on nothing old may change
assert MARK_J in OLD_J and NEW_J[NEW_J.index(MARK_J):].startswith(OLD_J[OLD_J.index(MARK_J):]), "the two existing journeys stay byte-identical"
assert DELES == len(REMOVED) <= 1 and all(line.endswith('the zone of the clock of the journey."""') for line in REMOVED), (ADDS, DELES, REMOVED)  # at most the closing line of the module docstring goes
JFUNCS = len(re.findall(r"^def (test_\w+)", (repo / "tests" / "browser_billing.py").read_text(encoding="utf-8"), re.M))
if REHEARSAL:
    assert JFUNCS == 2 and ADDS >= 1, (JFUNCS, ADDS)  # the placeholder journey file is the committed one plus a comment: no third journey yet
    JOURNEY_NOTE = (f"in this rehearsal the placeholder file ({JFUNCS} journeys, {ADDS} appended comment lines): a THIRD journey is appended by the real page; "
                    "the two existing journeys stay byte-identical (no deleted line, read from the diff); the red-then-green shape of the third journey stands in "
                    f"logs/{LB}-journey-red.log (red on the old page)")
else:
    assert JFUNCS == 3 and ADDS >= 1, (JFUNCS, ADDS)  # the real page: exactly one journey appended
    JOURNEY_NOTE = (f"a THIRD journey appended ({JFUNCS} journeys in the file); the two existing journeys are byte-identical (from the first decorator on, "
                    f"the new file starts with the whole old tail, read from Git); {DELES} line removed, read from the diff: the closing line of the module "
                    f"docstring, replaced by the paragraph of the third journey; the third journey ran red against the old page ({FAILED} failed, "
                    f"logs/{LB}-journey-red.log) and green with the new page on the scratch clone before the lock; the three-journey run follows "
                    "under the lock right after this commit, screenshots in screens-120")
check = (W / "logs" / f"{LB}-fp-check.out").read_text(encoding="utf-8", errors="replace")
assert "RESULT: APPROVED" in check and "APPROVABLE" not in check and "REFUSED" not in check, check[-200:]
FP = re.search(r"fingerprint                : ([0-9a-f]{64})", check).group(1)
KEYS = list(json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"])
NO = len(KEYS)
assert NO == 220 and FP == KEYS[-1], (NO, FP)  # the record of run 119 stands: 220 fingerprints, abed… the newest
SHEET = (W / "tmp" / "r120-sheet-commit.txt").read_text(encoding="utf-8").strip()
DESK = (repo / "app" / "static" / "billing-desk.js").read_text(encoding="utf-8")
if not REHEARSAL:  # the placeholder desk of the rehearsal is the committed file plus a comment: only the real page carries the sections
    for needle in ("billing-preview", "billing-credits", "Số ngày dùng thử", "Dùng thử: đến", "Ghi một dòng tín dụng", "kỳ dùng thử không tính tiền"):
        assert needle in DESK, needle  # the three new pieces of the page are in the copied desk
    INDEX = (repo / "app" / "static" / "index.html").read_text(encoding="utf-8")
    assert 'id="billing-preview"' in INDEX and 'id="billing-credits"' in INDEX, "the two new containers of the page"
text = f"""AD-59 part two page: trial input, proration preview and credits ledger on #/billing — third Chromium journey

The sheet of the page was amended and committed BEFORE this page ({SHEET}: fields 8 and 11). One commit of the
four item files — the three static files and the journey file; static files and tests lie OUTSIDE the runtime
fingerprint, so this run records NO fingerprint ({FP[:12]} no. {NO} stays; check APPROVED on the copied tree):

- app/static/billing-desk.js: the subscribe form gains the number input «Số ngày dùng thử (0 đến 30)» sent as
  trial_days; the subscription card gains «Dùng thử: đến …» (and the no-invoice trial sentence); the new container
  #billing-preview (admin/owner, active subscription) draws the proration preview without writing anything and reads
  the page again first on a 409; the new container #billing-credits (viewer reads, admin/owner write, editor has no
  section) draws balance, expired, open invoices with credited/due and the ledger newest first, with the
  «Ghi một dòng tín dụng» form whose fields follow the chosen kind; an invoice that carries credit offers no
  «Vô hiệu» form and says why.
- app/static/billing-desk.css and app/static/index.html: the styles and the two new containers of the same sections.
- tests/browser_billing.py: {JOURNEY_NOTE}.

Targeted unit tests on SQLite {S.group(1)} passed {S.group(2)} skipped ({S.group(3)} s), AMC_TEST_PG unset, on the
tree sheet+page; ruff clean. The journey, the lab arm of the same four files and the default suite follow on the clean
tree of this commit (the floor is expected to stay 1270/776/494/43 — no default-suite test is added).
"""
out = W / "tmp" / "r120-commit-msg-item.txt"
out.write_text(text, encoding="utf-8", newline="\n")
print(f"item message written: 4 item files (three static + journey), SQLite {S.group(1)}/{S.group(2)}, red {FAILED} failed on the old page, "
      f"journeys {JFUNCS}, fingerprint {FP[:12]} no. {NO} unchanged")
