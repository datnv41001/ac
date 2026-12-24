"""Run 127 (main session): writes the fifth journey of tests/browser_billing.py — the note of a refund decision on the page — into a
repository: one paragraph of the module docstring and the journey function at the end of the file. The page itself is NOT changed
here (tmp/r127m_patch_js.py does that), so the journey can be run RED on the old page first. Every anchor must occur exactly once;
the file keeps its CRLF endings. Idempotent: a second run refuses when the journey is already there.
Usage: r127m_patch_test.py <repo>"""
import sys
from pathlib import Path

repo = Path(sys.argv[1])
path = repo / "tests" / "browser_billing.py"
raw = path.read_bytes()
assert b"\r\n" in raw and raw.count(b"\n") == raw.count(b"\r\n"), "the file must be CRLF throughout"
text = raw.decode("utf-8").replace("\r\n", "\n")
NAME = "def test_owner_reads_the_note_of_a_refund_decision_through_the_page("
assert NAME not in text, "the journey is already in the file"

DOC_OLD = "API returned and from the clock of the journey, in UTC, the zone the browser runs in.\n\"\"\"\n"
DOC_NEW = ("API returned and from the clock of the journey, in UTC, the zone the browser runs in.\n"
           "The fifth journey (AD-59, the note of a decision) walks what the lists of the refunds say about a decision: the owner\n"
           "approves one request with a note, rejects another with a note that carries markup and a run of characters no line can\n"
           "break by itself, and approves a third without any note; the row of the request and its line under the payment carry the\n"
           "note of a decided request exactly as it was written — as text, never as markup — and say nothing about a note when the\n"
           "decider wrote none; after each decision from the keyboard the focus stands on the heading of the refunds, where the note\n"
           "is read next; the viewer reads the three rows and is offered no action, the editor is offered none of the sections, and a\n"
           "client contact has no way in; the page is checked at 1440 px, 820 px and 390 px, light and dark.\n\"\"\"\n")
assert text.count(DOC_OLD) == 1, "the end of the module docstring was not found once"
text = text.replace(DOC_OLD, DOC_NEW)

JOURNEY = Path(__file__).with_name("r127m-journey.txt").read_text(encoding="utf-8")
assert JOURNEY.startswith("\n\n@pytest.mark.parametrize(\"api\", [\"sqlite\"], indirect=True)\n" + NAME) and JOURNEY.endswith("\n")
assert "\r" not in JOURNEY
text = text.rstrip("\n") + "\n" + JOURNEY
assert text.count(NAME) == 1, text.count(NAME)  # the module docstring does not name the function: its definition only
path.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))
print("written", path, len(text), "chars | journey", JOURNEY.count("\n"), "lines | CRLF kept")
