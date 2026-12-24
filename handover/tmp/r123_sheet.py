"""Run 123 (AD-59i, item AD-59): the sheet amendment of the PAGE of part three, committed BEFORE the page.

Appends the two texts of the page agent (W/tmp/r123-page/field8-page.txt and field11-page.txt; the rehearsal reads its own
copies from <temp W>/tmp/r123-page/) to fields 8 and 11 of the sheet of AD-59 in docs/AMC-AUTO-DEV-LEDGER.md (the ledger
only), then makes ONE commit of that one file. The placeholder HH:MM in the text of field 8 is replaced by the write time
read from the clock (the stamp the sheet commit then carries). The whole-run growth of fields 10 and 11 is measured against
the caps of review 12 (700 and 500 characters, measured from the ledger of 5e78f8f); field 10 is untouched by the sheet.
Usage: r123_sheet.py <repo> <W> [--dry]"""
import re
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, git  # noqa: E402

PREV = "5e78f8f"  # the records commit of run 122: the sheet amendment is measured against its ledger
SUBJECT = ("AD-59 run 123 sheet: the page of part three written into fields 8 and 11 before the page "
           "(payments, refunds and dunning sections, the fourth journey)")
c = Closing(repo, W, DRY, "r123s")
AT = c.clock()["at"]  # replaces the placeholder HH:MM of the field-8 text
WDAY = datetime.now().strftime("%d/%m/%Y")

# --- the amendment texts of the page agent (read from files, never retyped) -----------------------------------------------------------
PAGE = W / "tmp" / "r123-page"
AMEND8 = (PAGE / "field8-page.txt").read_text(encoding="utf-8").strip()
AMEND11 = (PAGE / "field11-page.txt").read_text(encoding="utf-8").strip()
assert AMEND8 and AMEND11 and "\n" not in AMEND8 and "\n" not in AMEND11
assert AMEND8.count("HH:MM") == 1, AMEND8.count("HH:MM")  # the literal placeholder (letters), replaced by the sheet commit's stamp
AMEND8 = AMEND8.replace("HH:MM", AT, 1)
assert "HH:MM" not in AMEND8
IDS = re.findall(r"`?(#billing-[a-z-]+)`?", AMEND8)
assert sorted(set(IDS)) == ["#billing-dunning", "#billing-payments", "#billing-refunds"], sorted(set(IDS))  # the three containers of part three
SECTIONS = c.fact(page_sections=re.findall(r"«([^»]+)» \(khối `#billing-[a-z]+`\)", AMEND8), page_ids=sorted(set(IDS)))["page_sections"]
assert len(SECTIONS) == 3, SECTIONS  # «Thanh toán giả định», «Hoàn tiền», «Nhắc nợ», one per container
from run_close import NUMBER  # noqa: E402
for text in (AMEND8, AMEND11):
    assert "{" not in text and "}" not in text, text[:80]
for text in (AMEND8, AMEND11):
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(text))

# --- the tree must be the head of the run, clean, on main, before the sheet is applied ------------------------------------------------
assert git(repo, "rev-parse", "--abbrev-ref", "HEAD").strip() == "main", "not on main"
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the sheet amendment"
assert git(repo, "rev-parse", "--short", "HEAD").strip().startswith(PREV), "the sheet goes on the records of run 122"

# --- the sheet of AD-59: the fields stand as run 122 left them, no amendment of run 123 is there yet ---------------------------------
HEADING = "### AD-59 · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
ROW8 = next(r for r in c.rows[start:end] if r.startswith("| 8. "))
ROW10 = next(r for r in c.rows[start:end] if r.startswith("| 10. "))
ROW11 = next(r for r in c.rows[start:end] if r.startswith("| 11. "))
assert "`POST /dunning/policy`" in ROW8 and "Bổ sung ở lượt 123" not in ROW8, "field 8 is unamended and names part three's routes"
assert "Chưa làm: trang phần ba, đột biến nhánh `except` của phần ba, hành trình nghiệm thu cố định của phần ba." in ROW10, "field 10 still names the page as not made"
assert "Lượt 122:" in ROW11 and "tests/test_billing_payments.py" in ROW11, "the test note of run 122 stands in field 11"
assert "Lượt 123:" not in ROW11 and "screens-123" not in ROW11, "field 11 is unamended"
assert all("Bổ sung ở lượt 123" not in r for r in c.rows[start:end]), "the amendment of this run is already there"
c.trusted.update(m.group(0).replace(" ", "") for line in (ROW8, ROW10, ROW11) for m in NUMBER.finditer(line))

# --- the caps of review 12 for the WHOLE run, measured from the ledger of 5e78f8f ------------------------------------------------------
PREV_LED = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n")
pstart = next(i for i, r in enumerate(PREV_LED) if r.startswith(HEADING))
pend = next(i for i in range(pstart + 1, len(PREV_LED)) if PREV_LED[i].startswith(("### ", "## ")))
RUN_BEFORE = {re.match(r"^\| (\d+)\. ", PREV_LED[i]).group(1): len(PREV_LED[i])
              for i in range(pstart, pend) if re.match(r"^\| \d+\. ", PREV_LED[i])}
assert sorted(RUN_BEFORE, key=int) == [str(n) for n in range(1, 16)]
AFTER = {re.match(r"^\| (\d+)\. ", r).group(1): len(r) for r in c.rows[start:end] if re.match(r"^\| \d+\. ", r)}
assert [n for n in AFTER if AFTER[n] != RUN_BEFORE[n]] == [], "no sheet field grew since 5e78f8f before this amendment"
NOTE_MIN = 140  # the smallest progress note the records can tell (journeys, readings, the floor or the running state)
assert len(AMEND11) + 1 + NOTE_MIN <= 500, f"the amendment of field 11 leaves less than {NOTE_MIN} characters for the progress note"
c.fact(sheet_amend8=len(AMEND8), sheet_amend11=len(AMEND11),
       note_budget=500 - len(AMEND11) - 1, sheet_at=AT, sheet_day=WDAY, sections=SECTIONS)

# --- the amendment itself: fields 8 and 11 only ------------------------------------------------------------------------------------------------
c.brief(HEADING, "8. Functional requirements", AMEND8)
c.brief(HEADING, "11. Test requirements", AMEND11)
AFTER = {re.match(r"^\| (\d+)\. ", r).group(1): len(r) for r in c.rows[start:end] if re.match(r"^\| \d+\. ", r)}
GROWN = {n: AFTER[n] - RUN_BEFORE[n] for n in AFTER}
assert [n for n in GROWN if GROWN[n]] == ["8", "11"], GROWN  # exactly the two amended fields grow
assert GROWN["11"] <= 500 - NOTE_MIN, GROWN
assert GROWN["10"] == 0, GROWN
print(f"sheet growth in whole-run characters: field 8 +{GROWN['8']}, field 11 +{GROWN['11']} "
      f"(cap 500, note budget left {500 - GROWN['11']}); field 10 and the rest stand at 0")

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
out = W / "tmp" / "r123-sheet-commit.txt"
out.write_text(hash_ + "\n", encoding="utf-8", newline="\n")
import subprocess  # noqa: E402
stamped = subprocess.run(["git", "-C", str(repo), "log", "-1", "--format=%ci", "HEAD"], capture_output=True, encoding="utf-8", check=True).stdout.strip()
print(f"sheet commit {hash_} ({stamped}) written to {out.name}")
