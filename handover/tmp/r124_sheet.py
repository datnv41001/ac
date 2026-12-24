"""Run 124 (AD-59j, item AD-59): the sheet amendment of the refund decision note, committed BEFORE any code.

Appends the three texts of tmp/r124-page/texts.json (key field8, field9, field11; written by the main session after the
preparation, read here and never retyped) to fields 8, 9 and 11 of the sheet of AD-59 in docs/AMC-AUTO-DEV-LEDGER.md (the
ledger only), then makes ONE commit of that one file with the subject the run order names. {SHEET_TIME} in the text of
field 8 is replaced by the write time and the day read from the clock. The growth of fields 10 and 11 is measured against
the caps of review 12 (700 and 500 characters for the WHOLE run, measured from the ledger of cc8bc9c, the records commit
of run 123): the amendment of field 11 must leave room for the progress note of the records (at least 140 characters), so
the whole-run growth of field 11 after this amendment must stay at or under 360. No other field may grow here.
The model is r122_sheet.py. Usage: r124_sheet.py <repo> <W> [--dry]   (rehearsal: the tool of the temporary workspace)"""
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

PREV = "cc8bc9c"  # the records commit of run 123: the sheet amendment is measured against its ledger
SUBJECT = ("AD-59 run 124 sheet: the note of a refund decision written into fields 8, 9 and 11 before the code "
           "(decision_note, 005_refund_note.sql, tests)")
NUMBERS = re.compile(r"(?<!\d)(?:\d{1,3}(?: \d{3})+(?:[.,]\d+)*|\d+(?:[.,]\d+)*)(?!\d)")
c = Closing(repo, W, DRY, "r124s")
AT = c.clock()["at"]  # the write time read from the clock
SHEET_TIME = f"{AT} ngày {datetime.now().strftime('%d/%m/%Y')}"

# --- the amendment texts (field 8 carries {SHEET_TIME}; read from the JSON file of the workspace, never retyped) ----------------------
TEXTS = json.loads((W / "tmp" / "r124-page" / "texts.json").read_text(encoding="utf-8"))
assert sorted(TEXTS["decision"]) == ["dropped", "risk", "thing", "who", "why"], sorted(TEXTS["decision"])
AMEND8 = TEXTS["field8"].replace("{SHEET_TIME}", SHEET_TIME)
AMEND9, AMEND11 = TEXTS["field9"], TEXTS["field11"]
for text in (AMEND8, AMEND9, AMEND11):
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBERS.finditer(text))
    assert "{SHEET_TIME}" not in text and "{" not in text and "}" not in text, text[:80]
assert all(text.startswith("Bổ sung ở lượt 124") for text in (AMEND8, AMEND9, AMEND11))

# --- the tree must be the head of the run, clean, on main, before the sheet is applied --------------------------------------------
assert git(repo, "rev-parse", "--abbrev-ref", "HEAD").strip() == "main", "not on main"
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the sheet amendment"
assert git(repo, "rev-parse", "--short", "HEAD").strip().startswith(PREV), "the sheet goes on the records of run 123"

# --- the sheet of AD-59: the fields stand as runs 115-123 left them, no amendment of run 124 is there yet ---------------------------
HEADING = "### AD-59 · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
ROW8 = next(r for r in c.rows[start:end] if r.startswith("| 8. "))
ROW9 = next(r for r in c.rows[start:end] if r.startswith("| 9. "))
ROW10 = next(r for r in c.rows[start:end] if r.startswith("| 10. "))
ROW11 = next(r for r in c.rows[start:end] if r.startswith("| 11. "))
ROW15 = next(r for r in c.rows[start:end] if r.startswith("| 15. "))
assert "cho trang của phần ba" in ROW8 and "Bổ sung ở lượt 123" in ROW8 and ROW8.rstrip().endswith("không ghi tên tiền tệ nào. |"), "the amendment of run 123 stands in field 8"
assert "`004_payments.sql` tạo `billing_payments`" in ROW9 and "Bổ sung ở lượt 122:" in ROW9, "field 9 carries the amendment of run 122"
assert "Tiến độ lượt 123 (17:46 ngày 17/12/2026, trang phần ba ở `c4b02db`)" in ROW10, "field 10 carries the progress note of run 123"
assert "Lượt 123: 4 hành trình Chromium đạt (68,50 s)" in ROW11, "the test note of run 123 stands in field 11"
assert "Phát hiện của lượt 123 chưa sửa" in ROW15, "field 15 names the finding this run fixes"
assert all("Bổ sung ở lượt 124" not in r for r in c.rows[start:end]), "the amendment of this run is already there"
c.trusted.update(m.group(0).replace(" ", "") for line in (ROW8, ROW9, ROW10, ROW11, ROW15) for m in NUMBERS.finditer(line))

# --- the caps of review 12 for the WHOLE run, measured from the ledger of cc8bc9c ---------------------------------------------------
PREV_LED = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n")
pstart = next(i for i, r in enumerate(PREV_LED) if r.startswith(HEADING))
pend = next(i for i in range(pstart + 1, len(PREV_LED)) if PREV_LED[i].startswith(("### ", "## ")))
RUN_BEFORE = {re.match(r"^\| (\d+)\. ", PREV_LED[i]).group(1): len(PREV_LED[i])
              for i in range(pstart, pend) if re.match(r"^\| \d+\. ", PREV_LED[i])}
assert sorted(RUN_BEFORE, key=int) == [str(n) for n in range(1, 16)]
AFTER = {re.match(r"^\| (\d+)\. ", r).group(1): len(r) for r in c.rows[start:end] if re.match(r"^\| \d+\. ", r)}
assert [n for n in AFTER if AFTER[n] != RUN_BEFORE[n]] == [], "no sheet field grew since cc8bc9c before this amendment"
NOTE_MIN = 140  # the smallest progress note the records can tell (test file, both arms, the floor and its reason)
assert len(AMEND11) + 1 + NOTE_MIN <= 500, f"the amendment of field 11 leaves less than {NOTE_MIN} characters for the progress note"
c.fact(sheet_amend8=len(AMEND8), sheet_amend9=len(AMEND9), sheet_amend11=len(AMEND11),
       note_budget=500 - len(AMEND11) - 1, sheet_at=AT, sheet_time=SHEET_TIME)

# --- the amendment itself: fields 8, 9 and 11 only -----------------------------------------------------------------------------------
c.brief(HEADING, "8. Functional requirements", AMEND8)
c.brief(HEADING, "9. Technical constraints", AMEND9)
c.brief(HEADING, "11. Test requirements", AMEND11)
AFTER = {re.match(r"^\| (\d+)\. ", r).group(1): len(r) for r in c.rows[start:end] if re.match(r"^\| \d+\. ", r)}
GROWN = {n: AFTER[n] - RUN_BEFORE[n] for n in AFTER}
assert [n for n in GROWN if GROWN[n]] == ["8", "9", "11"], GROWN  # exactly the three amended fields grow
assert GROWN["11"] <= 500 - NOTE_MIN, GROWN  # the whole-run cap of review 12 for field 11, with the note room kept
assert GROWN["10"] == 0, GROWN  # field 10 is untouched by the sheet; its 700-character cap counts the records only
print(f"sheet growth in whole-run characters: field 8 +{GROWN['8']}, field 9 +{GROWN['9']}, field 11 +{GROWN['11']} "
      f"(cap 500, note budget left {500 - GROWN['11']}); fields 10 and the rest stand at 0")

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
out = W / "tmp" / "r124-sheet-commit.txt"
out.write_text(hash_ + "\n", encoding="utf-8", newline="\n")
stamped = subprocess.run(["git", "-C", str(repo), "log", "-1", "--format=%ci", "HEAD"], capture_output=True, encoding="utf-8", check=True).stdout.strip()
print(f"sheet commit {hash_} ({stamped}) written to {out.name}")
