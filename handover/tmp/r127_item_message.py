"""Run 127 (main session): the message of the item commit of the page run, built from Git (numstat of the staged files), the document check
log of the working tree and the red log of the fifth journey — nothing typed by hand. The subject starts with «AD-59 page of the decision
note:» (tmp/r127_copy.sh checks it).
Usage: r127_item_message.py <repo> <W> <doccheck-working.out> <red log> <out file>"""
import re
import subprocess
import sys
from pathlib import Path

repo, W, DC, RED, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]), Path(sys.argv[5])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def working(name):
    """A file of the working tree as Git will commit it (CRLF read as LF)."""
    return (repo / name).read_bytes().decode("utf-8").replace("\r\n", "\n")


# the message is built BEFORE the files are staged: the change set is the working tree against HEAD
staged = sorted(git("diff", "--numstat").strip().split("\n"))
assert staged and all(len(line.split("\t")) == 3 for line in staged), staged
FILES = [line.strip() for line in (W / "tmp" / "r127-item-files.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
assert sorted(line.split("\t")[2] for line in staged) == sorted(FILES), staged
JS = [line for line in staged if line.endswith("app/static/billing-desk.js")]
TEST = [line for line in staged if line.endswith("tests/browser_billing.py")]
assert len(JS) == 1 and len(TEST) == 1, staged
js_added, js_removed = (int(x) for x in JS[0].split("\t")[:2])  # numstat: added, removed, path
test_added, test_removed = (int(x) for x in TEST[0].split("\t")[:2])
assert test_removed == 0 and 200 <= test_added <= 300, (test_removed, test_added)  # the four older journeys stay byte for byte
old = git("show", "HEAD:tests/browser_billing.py").replace("\r\n", "\n").split("\n")
new = working("tests/browser_billing.py").split("\n")
NAME = "def test_owner_reads_the_note_of_a_refund_decision_through_the_page("
PARAGRAPH = [  # the lines the module docstring gains (tmp/r127m_patch_test.py, DOC_NEW)
    "The fifth journey (AD-59, the note of a decision) walks what the lists of the refunds say about a decision: the owner",
    "approves one request with a note, rejects another with a note that carries markup and a run of characters no line can",
    "break by itself, and approves a third without any note; the row of the request and its line under the payment carry the",
    "note of a decided request exactly as it was written — as text, never as markup — and say nothing about a note when the",
    "decider wrote none; after each decision from the keyboard the focus stands on the heading of the refunds, where the note",
    "is read next; the viewer reads the three rows and is offered no action, the editor is offered none of the sections, and a",
    "client contact has no way in; the page is checked at 1440 px, 820 px and 390 px, light and dark.",
]


def without_fifth(lines):
    """The file without the journey of run 127: the paragraph of the docstring and the function at its end."""
    at = next(i for i, line in enumerate(lines) if line.startswith(NAME))
    deco = at - 1
    assert lines[deco].startswith('@pytest.mark.parametrize("api", ["sqlite"], indirect=True)') and lines[deco - 1] == "" and lines[deco - 2] == "", deco
    first = lines.index(PARAGRAPH[0])
    assert lines[first:first + len(PARAGRAPH)] == PARAGRAPH, "the paragraph of the module docstring differs from the one this tool knows"
    return lines[:first] + lines[first + len(PARAGRAPH):deco - 2] + [""]


assert without_fifth(new) == old, "the four older journeys and the rest of the file must stand unchanged"
assert len(new) - len(old) == test_added, (len(new) - len(old), test_added)  # nothing but additions: the file only grew
doc = working("docs/BILLING-OPERATIONS.md")
assert "ghi chú của quyết định" in doc and "trang chưa hiện ghi chú" not in doc
page = working("app/static/billing-desk.js")
assert page.count("decisionNote(r)") == 2 and "const decisionNote=" in page
check = DC.read_text(encoding="utf-8")
RESULT = re.search(r"^RESULT: names (\d+) of (\d+) names found; statement checks (\d+) ok, (\d+) failed$", check, re.M)
assert RESULT and RESULT.group(1) == RESULT.group(2) and RESULT.group(4) == "0", RESULT and RESULT.group(0)
red = RED.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
FAILED = re.search(r"^(\d+) failed in ([\d.]+)s$", red, re.M)
ACTUAL = re.search(r"^E   Actual value: (.+)$", red, re.M)
assert FAILED and FAILED.group(1) == "1" and ACTUAL and "ghi chú của quyết định" not in ACTUAL.group(1), (FAILED and FAILED.group(0))
assert "OLD page" in red.split("\n")[0]
subject = ("AD-59 page of the decision note: the refund lists of #/billing carry the note of a decision — the fifth journey red on the old "
           "page first, the three documents repaired")
body = (f"The page (app/static/billing-desk.js, +{js_added}/-{js_removed}): one helper `decisionNote` writes the note a decider wrote with the "
        "decision of a request for a refund as text (` · ghi chú của quyết định: …`, textContent); it is used twice — in the row of a request "
        "in «Các yêu cầu hoàn tiền» (after the reference of a recording, before the moment of the decision, so a state and its reference stay "
        "next to each other) and at the end of the request's line under its payment in «Các lần thanh toán»; a decision without a note adds "
        "nothing.\n"
        f"Tests (tests/browser_billing.py, +{test_added}/-{test_removed}): the fifth journey "
        "`test_owner_reads_the_note_of_a_refund_decision_through_the_page` and its paragraph of the module docstring; the four older journeys "
        "stand unchanged byte for byte (asserted against HEAD). Red on the old page (clone, before the lock): "
        f"{FAILED.group(0)} at the first assertion of the note — the row read «{ACTUAL.group(1)[:96]}…».\n"
        "Documents: docs/BILLING-OPERATIONS.md, docs/IMPLEMENTATION_STATUS.md and docs/PR9-TRACEABILITY.md say that the page shows the note "
        "(five Chromium journeys; the proof row of the journey).\n"
        "Files:\n" + "".join(f"- {n}: +{a} -{d}\n" for a, d, n in (line.split("\t") for line in staged)) +
        f"Document check (tmp/r127m_doccheck.py): {RESULT.group(0)}.\n"
        "No Python file changed: app/static and tests/ are outside the fingerprint scope, so no fingerprint record and no migrate; the targeted "
        "Python tests of part three are not re-run (their numbers are those of run 125). The five Chromium journeys and the default suite "
        "(AMC_TEST_PG unset) run on this tree right after the commit; the floor of record is 1319/798/521/43 measured on 13eddc9.")
OUT.write_text(subject + "\n\n" + body + "\n", encoding="utf-8", newline="\n")
print(f"item commit message -> {OUT.name} ({len(subject) + len(body)} chars)")
