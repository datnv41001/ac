"""Run 127 (AD-59m, item AD-59): the sheet amendment of the page of the note of a refund decision, committed BEFORE any code.

Appends the two texts of tmp/r127-page/texts.json (keys field8 and field11; NO «decision» key this run; written by the
main session after the preparation, read here and never retyped) to fields 8 and 11 of the sheet of AD-59 in
docs/AMC-AUTO-DEV-LEDGER.md (the ledger only), then makes ONE commit of that one file with the subject the texts name
(key subjects.sheet). {SHEET_TIME} in the texts is replaced by the write time and the day read from the clock. The rows
must carry the state runs 124–126 left (asserted from the real ledger at 38ab5ce before the write). The growth of field
11 is measured against the cap of review 12 (500 characters for the WHOLE run, measured from the ledger of 38ab5ce, the
records commit of run 126): the amendment must leave room for the progress note of the records (NOTE_MIN characters).
No other field may grow here. The model is r125_sheet.py.
Usage: r127_sheet.py <repo> <W> [--dry]   (rehearsal: the tool of the temporary workspace)"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, git  # noqa: E402

PREV = "38ab5ce"  # the records commit of run 126: the sheet amendment is measured against its ledger
NUMBERS = re.compile(r"(?<!\d)(?:\d{1,3}(?: \d{3})+(?:[.,]\d+)*|\d+(?:[.,]\d+)*)(?!\d)")
NOTE_MIN = 220  # the progress note of this run names the page, the journey, the documents, the fingerprint and the floor
c = Closing(repo, W, DRY, "r127s")
AT = c.clock()["at"]  # the write time read from the clock
SHEET_TIME = f"{AT} ngày {datetime.now().strftime('%d/%m/%Y')}"

# --- the amendment texts (field 8 and field 11 carry {SHEET_TIME}; read from the JSON file of the workspace, never retyped) --------------
TEXTS = json.loads((W / "tmp" / "r127-page" / "texts.json").read_text(encoding="utf-8"))
assert "decision" not in TEXTS, "this run adds NO decision row: the texts hold no «decision» key"
SUBJECT = TEXTS["subjects"]["sheet"]
assert SUBJECT.startswith("AD-59 run 127 sheet:"), SUBJECT[:60]
AMEND8 = TEXTS["field8"].replace("{SHEET_TIME}", SHEET_TIME)
AMEND11 = TEXTS["field11"].replace("{SHEET_TIME}", SHEET_TIME)
for text in (AMEND8, AMEND11):
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBERS.finditer(text))
    assert "{" not in text and "}" not in text, text[:80]
assert all(text.startswith("Bổ sung ở lượt 127") for text in (AMEND8, AMEND11))

# --- the tree must be the head of the run, clean, on main, before the sheet is applied --------------------------------------------
assert git(repo, "rev-parse", "--abbrev-ref", "HEAD").strip() == "main", "not on main"
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the sheet amendment"
assert git(repo, "rev-parse", "--short", "HEAD").strip().startswith(PREV), "the sheet goes on the records of run 126"

# --- the sheet of AD-59: the fields stand as runs 124–126 left them, no amendment of run 127 is there yet ---------------------------
HEADING = "### AD-59 · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
ROW8 = next(r for r in c.rows[start:end] if r.startswith("| 8. "))
ROW10 = next(r for r in c.rows[start:end] if r.startswith("| 10. "))
ROW11 = next(r for r in c.rows[start:end] if r.startswith("| 11. "))
ROW15 = next(r for r in c.rows[start:end] if r.startswith("| 15. "))
assert ROW8.rstrip().endswith("nên có fingerprint mới, không migrate. |"), "field 8 must end as runs 124–126 left it"
assert ROW11.rstrip().endswith("fingerprint số 223, không migrate; sàn mới 1319. |"), "field 11 must end as run 125 left it"
assert "Tiến độ lượt 126 (01:04 ngày 18/12/2026, tài liệu ở `2d778ea`)" in ROW10, "field 10 carries the progress note of run 126"
assert "Bàn giao từ lượt 126: lượt 127 là một lượt trang" in ROW15, "field 15 names the handoff of run 126"
assert all("Bổ sung ở lượt 127" not in r for r in c.rows[start:end]), "the amendment of this run is already there"
c.trusted.update(m.group(0).replace(" ", "") for line in (ROW8, ROW10, ROW11, ROW15) for m in NUMBERS.finditer(line))

# --- the cap of review 12 for the WHOLE run, measured from the ledger of 38ab5ce --------------------------------------------------
PREV_LED = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n")
pstart = next(i for i, r in enumerate(PREV_LED) if r.startswith(HEADING))
pend = next(i for i in range(pstart + 1, len(PREV_LED)) if PREV_LED[i].startswith(("### ", "## ")))
RUN_BEFORE = {re.match(r"^\| (\d+)\. ", PREV_LED[i]).group(1): len(PREV_LED[i])
              for i in range(pstart, pend) if re.match(r"^\| \d+\. ", PREV_LED[i])}
assert sorted(RUN_BEFORE, key=int) == [str(n) for n in range(1, 16)]
AFTER = {re.match(r"^\| (\d+)\. ", r).group(1): len(r) for r in c.rows[start:end] if re.match(r"^\| \d+\. ", r)}
assert [n for n in AFTER if AFTER[n] != RUN_BEFORE[n]] == [], "no sheet field grew since 38ab5ce before this amendment"
assert len(AMEND11) + 1 + NOTE_MIN <= 500, f"the amendment of field 11 ({len(AMEND11)}) leaves less than {NOTE_MIN} characters for the progress note"
c.fact(sheet_amend8=len(AMEND8), sheet_amend11=len(AMEND11), note_budget=500 - len(AMEND11) - 1, note_min=NOTE_MIN,
       sheet_at=AT, sheet_time=SHEET_TIME)

# --- the amendment itself: fields 8 and 11 only ---------------------------------------------------------------------------------------
c.brief(HEADING, "8. Functional requirements", AMEND8)
c.brief(HEADING, "11. Test requirements", AMEND11)
AFTER = {re.match(r"^\| (\d+)\. ", r).group(1): len(r) for r in c.rows[start:end] if re.match(r"^\| \d+\. ", r)}
GROWN = {n: AFTER[n] - RUN_BEFORE[n] for n in AFTER}
assert [n for n in GROWN if GROWN[n]] == ["8", "11"], GROWN  # exactly the two amended fields grow
assert GROWN["11"] <= 500 - NOTE_MIN, GROWN  # the whole-run cap of review 12 for field 11, with the note room kept
assert GROWN["10"] == 0, GROWN  # field 10 is untouched by the sheet; its 700-character cap counts the records only
print(f"sheet growth in whole-run characters: field 8 +{GROWN['8']}, field 11 +{GROWN['11']} (cap 500, note budget left {500 - GROWN['11']}); fields 10 and the rest stand at 0")

print(c.write())
if DRY:
    print("dry run: no commit made")
    sys.exit(0)
files = git(repo, "status", "--porcelain").splitlines()
assert files == [" M docs/AMC-AUTO-DEV-LEDGER.md"], files  # the ledger only
git(repo, "add", "docs/AMC-AUTO-DEV-LEDGER.md")
git(repo, "commit", "-m", SUBJECT)
hash_ = git(repo, "rev-parse", "--short", "HEAD").strip()
assert git(repo, "log", "-1", "--format=%s").strip() == SUBJECT
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean after the sheet commit"
out = W / "tmp" / "r127-sheet-commit.txt"
out.write_text(hash_ + "\n", encoding="utf-8", newline="\n")
stamped = subprocess.run(["git", "-C", str(repo), "log", "-1", "--format=%ci", "HEAD"], capture_output=True, encoding="utf-8", check=True).stdout.strip()
print(f"sheet commit {hash_} ({stamped}) written to {out.name}")
