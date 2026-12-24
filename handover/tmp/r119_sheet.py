"""Run 119 (AD-59e, item AD-59): the sheet amendment of part two, committed BEFORE any code.

Appends the three texts of section 0 of the design brief (W/tmp/r119-design.md) to fields 8, 9 and 11 of the sheet of
AD-59 in docs/AMC-AUTO-DEV-LEDGER.md (the ledger only), then makes ONE commit of that one file with the subject the run
order names. {TIME} in the text of field 8 is replaced by the write time read from the clock. The growth of fields 10
and 11 is measured against the caps of review 12 (700 and 500 characters for the WHOLE run, measured from the ledger of
046bb7a): the amendment of field 11 must leave room for the progress note of the records, so the whole-run growth of
field 11 after this amendment must stay at or under 360 (the design text measures 351, which leaves a note budget of
148; the design's own 330 bound is printed as a warning when the text is over it). No other field may grow here.
Usage: r119_sheet.py <repo> <W> [--dry]"""
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, git  # noqa: E402

PREV = "046bb7a"  # the records commit of run 118: the sheet amendment is measured against its ledger
SUBJECT = ("AD-59 run 119 sheet: part two written into fields 8, 9 and 11 before the code "
           "(proration preview, trial, credits, 003_balance.sql, tests)")
c = Closing(repo, W, DRY, "r119s")
AT = c.clock()["at"]  # {TIME} of the design text: the write time read from the clock
WDAY = datetime.now().strftime("%d/%m/%Y")

# --- the amendment texts of section 0 of the design (field 8 carries {TIME}; read from the design file, never retyped) ---
DESIGN = (W / "tmp" / "r119-design.md").read_text(encoding="utf-8")
FIELDS = dict((re.search(r"FIELD (\d+)", name).group(1), body) for name, body in
              re.findall(r"^(FIELD \d+)[^\n:]*: « (.*) »$", DESIGN, re.M))
assert sorted(map(int, FIELDS)) == [8, 9, 11], sorted(FIELDS)  # the three amended fields of section 0 of the design
AMEND8 = FIELDS["8"].replace("{TIME}", AT)
AMEND9, AMEND11 = FIELDS["9"], FIELDS["11"]
for text in (AMEND8, AMEND9, AMEND11):
    c.trusted.update(m.group(0).replace(" ", "") for m in re.finditer(re.compile(r"(?<!\d)(?:\d{1,3}(?: \d{3})+(?:[.,]\d+)*|\d+(?:[.,]\d+)*)(?!\d)"), text))
    assert "{TIME}" not in text and "{" not in text and "}" not in text, text[:80]

# --- the tree must be the head of the run, clean, on main, before the sheet is applied --------------------------------------------
assert git(repo, "rev-parse", "--abbrev-ref", "HEAD").strip() == "main", "not on main"
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the sheet amendment"
assert git(repo, "rev-parse", "--short", "HEAD").strip().startswith(PREV), "the sheet goes on the records of run 118"

# --- the sheet of AD-59: the fields stand as runs 115-118 left them, no amendment of run 119 is there yet ---------------------------
HEADING = "### AD-59 · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
ROW8 = next(r for r in c.rows[start:end] if r.startswith("| 8. "))
ROW9 = next(r for r in c.rows[start:end] if r.startswith("| 9. "))
ROW10 = next(r for r in c.rows[start:end] if r.startswith("| 10. "))
ROW11 = next(r for r in c.rows[start:end] if r.startswith("| 11. "))
assert "cho trang của phần một" in ROW8 and "GET /plans" in ROW8, "the amendment of run 117 stands in field 8"
assert "`003_balance.sql`" in ROW9 and "Bổ sung ở lượt 119" not in ROW9, "field 9 is unamended and names the migration file"
assert "Chưa làm: phần hai, phần ba." in ROW10, "field 10 still names part two as not made"
assert "Lượt 118:" in ROW11 and "số bỏ qua tăng bốn" in ROW11, "the test note of run 118 stands in field 11"
assert all("Bổ sung ở lượt 119" not in r for r in c.rows[start:end]), "the amendment of this run is already there"
c.trusted.update(m.group(0).replace(" ", "") for line in (ROW8, ROW9, ROW10, ROW11) for m in re.finditer(re.compile(r"(?<!\d)(?:\d{1,3}(?: \d{3})+(?:[.,]\d+)*|\d+(?:[.,]\d+)*)(?!\d)"), line))

# --- the caps of review 12 for the WHOLE run, measured from the ledger of 046bb7a ---------------------------------------------------
PREV_LED = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n")
pstart = next(i for i, r in enumerate(PREV_LED) if r.startswith(HEADING))
pend = next(i for i in range(pstart + 1, len(PREV_LED)) if PREV_LED[i].startswith(("### ", "## ")))
RUN_BEFORE = {re.match(r"^\| (\d+)\. ", PREV_LED[i]).group(1): len(PREV_LED[i])
              for i in range(pstart, pend) if re.match(r"^\| \d+\. ", PREV_LED[i])}
assert sorted(RUN_BEFORE, key=int) == [str(n) for n in range(1, 16)]
AFTER = {re.match(r"^\| (\d+)\. ", r).group(1): len(r) for r in c.rows[start:end] if re.match(r"^\| \d+\. ", r)}
assert [n for n in AFTER if AFTER[n] != RUN_BEFORE[n]] == [], "no sheet field grew since 046bb7a before this amendment"
NOTE_MIN = 140  # the smallest progress note the records can tell (test file, both arms, the floor and its reason)
assert len(AMEND11) + 1 + NOTE_MIN <= 500, f"the amendment of field 11 leaves less than {NOTE_MIN} characters for the progress note"
if len(AMEND11) > 330:
    print(f"WARNING: the design text of field 11 measures {len(AMEND11)} characters, over the 330 the design names; "
          f"the review-12 cap of the whole run still holds and the note budget is {500 - len(AMEND11) - 1} characters.")
c.fact(sheet_amend8=len(AMEND8), sheet_amend9=len(AMEND9), sheet_amend11=len(AMEND11),
       note_budget=500 - len(AMEND11) - 1, sheet_at=AT, sheet_day=WDAY)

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
out = W / "tmp" / "r119-sheet-commit.txt"
out.write_text(hash_ + "\n", encoding="utf-8", newline="\n")
stamped = subprocess.run(["git", "-C", str(repo), "log", "-1", "--format=%ci", "HEAD"], capture_output=True, encoding="utf-8", check=True).stdout.strip()
print(f"sheet commit {hash_} ({stamped}) written to {out.name}")
