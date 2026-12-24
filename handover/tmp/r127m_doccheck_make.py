"""Run 127 (main session): makes tmp/r127m_doccheck.py from tmp/r126m_doccheck.py (the document check of the documentation run) by exact
span replacements — the run-127 document check: the handbook, the repaired SAA-05 lines of the two status documents, the page and the
fifth journey against the repository. Every old span must occur exactly once in the model; the new file compiles.
Usage: r127m_doccheck_make.py <W>"""
import py_compile
import sys
from pathlib import Path

W = Path(sys.argv[1])
src = W / "tmp" / "r126m_doccheck.py"
dst = W / "tmp" / "r127m_doccheck.py"
text = src.read_text(encoding="utf-8")
assert not dst.exists() or "--force" in sys.argv, "r127m_doccheck.py exists already (pass --force to rebuild it from the model)"

EDITS = [
    ('"""Run 126: the document check of AD-59 — docs/BILLING-OPERATIONS.md and the SAA-05 lines of the two status documents against\nthe repository, by command.\n',
     '"""Run 127: the document check of AD-59 after the page run — docs/BILLING-OPERATIONS.md, the repaired SAA-05 lines of the two status\n'
     'documents, the page and the fifth journey against the repository, by command (made from r126m_doccheck.py by r127m_doccheck_make.py).\n'),
    ("Usage: r126m_doccheck.py <repo> <W> <out>", "Usage: r127m_doccheck.py <repo> <W> <out>"),
    ('PREV = "44506d8"  # the records commit of run 125: the state of the two status documents before this run',
     'PREV = "38ab5ce"  # the records commit of run 126: the state before this run (the sheet commit of run 127 may stand on it)'),
    ("STATUS_LINES = {IMPL: (7, 85), PR9: (33,)}\n",
     "STATUS_LINES = {IMPL: (7, 85), PR9: (33,)}  # the lines naming AD-59\n"
     "CHANGED_LINES = {IMPL: (7,), PR9: (33,)}  # the lines this run repairs\n"
     'ITEM_FILES = [IMPL, PR9, DOC, "app/static/billing-desk.js", "tests/browser_billing.py"]\n'
     'def _lf(name):\n'
     '    return (repo / name).read_bytes().decode("utf-8").replace("\\r\\n", "\\n")\n'
     'PAGE, JOURNEY_FILE = _lf("app/static/billing-desk.js"), _lf("tests/browser_billing.py")\n'),
    ('say(f"tree {TREE} uncommitted={len(status)} | document check of AD-59 (docs/BILLING-OPERATIONS.md and the SAA-05 lines of the two status documents), "',
     'say(f"tree {TREE} uncommitted={len(status)} | document check of AD-59 after the page run (the handbook, the repaired SAA-05 lines, the page and the fifth journey), "'),
    ('check("test functions: 5 in tests/test_billing.py, 12 in tests/test_billing_invoicing.py, 11 in tests/test_billing_balance.py, 26 in tests/test_billing_payments.py; 4 Chromium journeys",\n'
     '      [COUNTS[f] for f in ("", "_invoicing", "_balance", "_payments")] == [5, 12, 11, 26] and JOURNEYS == 4)\n',
     'check("test functions: 5 in tests/test_billing.py, 12 in tests/test_billing_invoicing.py, 11 in tests/test_billing_balance.py, 26 in tests/test_billing_payments.py; 5 Chromium journeys",\n'
     '      [COUNTS[f] for f in ("", "_invoicing", "_balance", "_payments")] == [5, 12, 11, 26] and JOURNEYS == 5)\n'),
    ('check("the decision note stands in the API (refund_view) and in the static page NOT: the handbook\'s sentence that the page does not show it yet is true",\n'
     '      "def refund_view(" in BILL["_payments"] and "decision_note" in BILL["_payments"] and "decision_note" not in read("app/static/billing-desk.js"))\n',
     'check("the decision note stands in the API (refund_view) and since run 127 on the page: one helper writes it as text, used in the row of a request and in the line under the payment; the handbook\'s sentence that the page shows it is true",\n'
     '      "def refund_view(" in BILL["_payments"] and "decision_note" in BILL["_payments"]\n'
     '      and "const decisionNote=r=>r.decision_note ? \' · ghi chú của quyết định: \'+r.decision_note : \'\';" in PAGE and PAGE.count("decisionNote(r)") == 2\n'
     '      and "textContent" in PAGE and "innerHTML" not in PAGE)\n'
     'check("the fifth journey exists, names its three cases and asserts the words of the page and the heading that takes the focus",\n'
     '      "def test_owner_reads_the_note_of_a_refund_decision_through_the_page(" in JOURNEY_FILE and JOURNEYS == 5\n'
     '      and "The fifth journey (AD-59, the note of a decision)" in JOURNEY_FILE and \'lead = " · ghi chú của quyết định: "\' in JOURNEY_FILE\n'
     '      and "<b>ghi chú</b>" in JOURNEY_FILE and \'"x" * 48\' in JOURNEY_FILE and \'"billing-refunds-title"\' in JOURNEY_FILE\n'
     '      and \'decide(first_reason, "Duyệt", sentence, "decide_to_note_ms")\' in JOURNEY_FILE and \'decide(second_reason, "Từ chối", markup, "reject_to_note_ms")\' in JOURNEY_FILE\n'
     '      and \'decide(third_reason, "Duyệt", "", "decide_to_row_ms")\' in JOURNEY_FILE)\n'
     'check("the handbook\'s proof row of the page names the fifth journey once; the handbook and the status lines say five journeys and no sentence of the three documents says the page does not show the note",\n'
     '      doc.count("tests/browser_billing.py::test_owner_reads_the_note_of_a_refund_decision_through_the_page") == 1\n'
     '      and "| Trang hiện ghi chú của quyết định hoàn tiền:" in doc\n'
     '      and all("năm hành trình Chromium" in text and "bốn hành trình" not in text for text in (doc, doc_lines[IMPL][6], doc_lines[PR9][32]))\n'
     '      and all("trang chưa hiện ghi chú" not in text and "chưa hiện ghi chú" not in text for text in (doc, read(IMPL), read(PR9))))\n'
     'check("the dates of the status lines run to 18/12/2026 (the day of the page)",\n'
     '      "đến 18/12/2026 (mục `AD-59`)" in doc_lines[IMPL][6] and "đến 18/12/2026 (`AD-59`)" in doc_lines[PR9][32]\n'
     '      and "đến 17/12/2026 (mục `AD-59`)" not in read(IMPL) and "đến 17/12/2026 (`AD-59`)" not in read(PR9))\n'),
    ('check("the handbook says what is out of scope, that the page does not show the note yet, and what remains before closing",\n'
     '      "Không gọi mạng" in doc and "trang chưa hiện ghi chú" in doc and "Việc còn lại của `AD-59` trước khi đóng" in doc and "Chưa có nghiệm thu L4" in doc)\n',
     'check("the handbook says what is out of scope, that the page shows the note of a decision, and what remains before closing",\n'
     '      "Không gọi mạng" in doc and "trang hiện ghi chú đó" in doc and "Việc còn lại của `AD-59` trước khi đóng" in doc and "Chưa có nghiệm thu L4" in doc)\n'),
    ('    check(f"{Path(name).name}: the lines naming AD-59 are {list(numbers)} and only they differ from {PREV} (same number of lines)",\n'
     '          len(before) == len(after) and changed == list(numbers) and [i for i, line in enumerate(after, 1) if "AD-59" in line] == list(numbers), changed)\n',
     '    check(f"{Path(name).name}: the lines naming AD-59 are still {list(numbers)} (same number of lines) and only {list(CHANGED_LINES[name])} differ from {PREV}",\n'
     '          len(before) == len(after) and changed == list(CHANGED_LINES[name]) and [i for i, line in enumerate(after, 1) if "AD-59" in line] == list(numbers), changed)\n'),
    ('TREE_TEXT = "the three documents are the whole change of this run (uncommitted on the working tree; the only commit on 44506d8 when committed)"\n'
     'if status:\n'
     '    check(TREE_TEXT, sorted(status) == sorted([IMPL, PR9, DOC]), status)\n'
     'else:\n'
     '    check(TREE_TEXT,\n'
     '          sorted(git("diff", "--name-only", f"{PREV}..HEAD").split()) == sorted([IMPL, PR9, DOC]) and git("rev-list", f"{PREV}..HEAD").count("\\n") == 1)\n',
     'TREE_TEXT = ("the handbook, the two repaired status documents, the page and the journey are the whole change of this run on top of the sheet commit "\n'
     '             "(uncommitted on the working tree; the only commit on the sheet commit when committed, or on 38ab5ce in a rehearsal without the sheet)")\n'
     'BETWEEN = sorted(git("diff", "--name-only", f"{PREV}..HEAD").split())\n'
     'if status:\n'
     '    check(TREE_TEXT, sorted(status) == sorted(ITEM_FILES) and BETWEEN in ([], [LEDGER]), (status, BETWEEN))\n'
     'else:\n'
     '    COUNT = git("rev-list", f"{PREV}..HEAD").count("\\n")\n'
     '    check(TREE_TEXT, (COUNT == 2 and BETWEEN == sorted([LEDGER] + ITEM_FILES) and sorted(git("diff", "--name-only", "HEAD~1..HEAD").split()) == sorted(ITEM_FILES)\n'
     '                      and git("rev-parse", "--short", "HEAD~2").strip() == PREV)\n'
     '          or (COUNT == 1 and BETWEEN == sorted(ITEM_FILES)), (COUNT, BETWEEN))\n'),
]
for old, new in EDITS:
    assert text.count(old) == 1, ("the span was not found exactly once in the model:", old[:100], text.count(old))
    text = text.replace(old, new)
dst.write_text(text, encoding="utf-8", newline="\n")
py_compile.compile(str(dst), doraise=True)
print("written", dst.name, len(text.splitlines()), "lines |", len(EDITS), "edits | compiles")
