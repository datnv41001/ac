"""Run 122 (AD-59h, item AD-59): the sheet amendment of part three, committed BEFORE any code.

Appends the three texts of section 0 of the design brief (W/tmp/r122-design.md) to fields 8, 9 and 11 of the sheet of
AD-59 in docs/AMC-AUTO-DEV-LEDGER.md (the ledger only), then makes ONE commit of that one file with the subject the run
order names. {TIME} and {DAY} in the text of field 8 are replaced by the write time and the day read from the clock (patch 5:
the design had typed 16/12/2026; the sheet is written on another day). The growth of fields 10
and 11 is measured against the caps of review 12 (700 and 500 characters for the WHOLE run, measured from the ledger of
52416d8): the amendment of field 11 must leave room for the progress note of the records, so the whole-run growth of
field 11 after this amendment must stay at or under 360 (the design text measures under 290, which the design names as
its own bound and a warning is printed when the text is over it; field 9 carries the design's 330 bound the same way).
No other field may grow here.
Usage: r122_sheet.py <repo> <W> [--dry]"""
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, git  # noqa: E402

PREV = "52416d8"  # the records commit of run 121: the sheet amendment is measured against its ledger
SUBJECT = ("AD-59 run 122 sheet: part three written into fields 8, 9 and 11 before the code "
           "(payments gateway, refunds, dunning, 004_payments.sql, tests)")
c = Closing(repo, W, DRY, "r122s")
AT = c.clock()["at"]  # {TIME} of the design text: the write time read from the clock
WDAY = datetime.now().strftime("%d/%m/%Y")  # the day of the amendment: the design text of field 8 carries {DAY}

# --- the amendment texts of section 0 of the design (field 8 carries {TIME}; read from the design file, never retyped) ---
DESIGN = (W / "tmp" / "r122-design.md").read_text(encoding="utf-8")
FIELDS = dict((re.search(r"FIELD (\d+)", name).group(1), body) for name, body in
              re.findall(r"^(FIELD \d+)[^\n:]*: « (.*) »$", DESIGN, re.M))
assert sorted(map(int, FIELDS)) == [8, 9, 11], sorted(FIELDS)  # the three amended fields of section 0 of the design
AMEND8 = FIELDS["8"].replace("{TIME}", AT).replace("{DAY}", WDAY)
AMEND9, AMEND11 = FIELDS["9"], FIELDS["11"]
for text in (AMEND8, AMEND9, AMEND11):
    c.trusted.update(m.group(0).replace(" ", "") for m in re.finditer(re.compile(r"(?<!\d)(?:\d{1,3}(?: \d{3})+(?:[.,]\d+)*|\d+(?:[.,]\d+)*)(?!\d)"), text))
    assert "{TIME}" not in text and "{" not in text and "}" not in text, text[:80]
if len(AMEND9) > 330:  # the design names 330 for field 9; its own text measures over it (as in run 119): the review-12 caps still rule
    print(f"WARNING: the design text of field 9 measures {len(AMEND9)} characters, over the 330 the design names; "
          f"the review-12 caps count fields 10 and 11 only, so the cap of the whole run still holds.")
if len(AMEND11) > 290:
    print(f"WARNING: the design text of field 11 measures {len(AMEND11)} characters, over the 290 the design names; "
          f"the review-12 cap of the whole run still holds and the note budget is {500 - len(AMEND11) - 1} characters.")

# --- the tree must be the head of the run, clean, on main, before the sheet is applied --------------------------------------------
assert git(repo, "rev-parse", "--abbrev-ref", "HEAD").strip() == "main", "not on main"
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the sheet amendment"
assert git(repo, "rev-parse", "--short", "HEAD").strip().startswith(PREV), "the sheet goes on the records of run 121"

# --- the sheet of AD-59: the fields stand as runs 115-121 left them, no amendment of run 122 is there yet ---------------------------
HEADING = "### AD-59 · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
ROW8 = next(r for r in c.rows[start:end] if r.startswith("| 8. "))
ROW9 = next(r for r in c.rows[start:end] if r.startswith("| 9. "))
ROW10 = next(r for r in c.rows[start:end] if r.startswith("| 10. "))
ROW11 = next(r for r in c.rows[start:end] if r.startswith("| 11. "))
assert "cho trang của phần hai" in ROW8 and "mục «Tín dụng»" in ROW8, "the amendment of run 120 stands in field 8"
assert "`003_balance.sql`" in ROW9 and "Bổ sung ở lượt 122" not in ROW9, "field 9 is unamended and names the migration file"
assert "Chưa làm: phần ba." in ROW10, "field 10 still names part three as not made"
assert "Lượt 121:" in ROW11 and "17 trong 17 đột biến" in ROW11, "the test note of run 121 stands in field 11"
assert all("Bổ sung ở lượt 122" not in r for r in c.rows[start:end]), "the amendment of this run is already there"
c.trusted.update(m.group(0).replace(" ", "") for line in (ROW8, ROW9, ROW10, ROW11) for m in re.finditer(re.compile(r"(?<!\d)(?:\d{1,3}(?: \d{3})+(?:[.,]\d+)*|\d+(?:[.,]\d+)*)(?!\d)"), line))

# --- the caps of review 12 for the WHOLE run, measured from the ledger of 52416d8 ---------------------------------------------------
PREV_LED = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n")
pstart = next(i for i, r in enumerate(PREV_LED) if r.startswith(HEADING))
pend = next(i for i in range(pstart + 1, len(PREV_LED)) if PREV_LED[i].startswith(("### ", "## ")))
RUN_BEFORE = {re.match(r"^\| (\d+)\. ", PREV_LED[i]).group(1): len(PREV_LED[i])
              for i in range(pstart, pend) if re.match(r"^\| \d+\. ", PREV_LED[i])}
assert sorted(RUN_BEFORE, key=int) == [str(n) for n in range(1, 16)]
AFTER = {re.match(r"^\| (\d+)\. ", r).group(1): len(r) for r in c.rows[start:end] if re.match(r"^\| \d+\. ", r)}
assert [n for n in AFTER if AFTER[n] != RUN_BEFORE[n]] == [], "no sheet field grew since 52416d8 before this amendment"
NOTE_MIN = 140  # the smallest progress note the records can tell (test file, both arms, the floor and its reason)
assert len(AMEND11) + 1 + NOTE_MIN <= 500, f"the amendment of field 11 leaves less than {NOTE_MIN} characters for the progress note"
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
out = W / "tmp" / "r122-sheet-commit.txt"
out.write_text(hash_ + "\n", encoding="utf-8", newline="\n")
stamped = subprocess.run(["git", "-C", str(repo), "log", "-1", "--format=%ci", "HEAD"], capture_output=True, encoding="utf-8", check=True).stdout.strip()
print(f"sheet commit {hash_} ({stamped}) written to {out.name}")
