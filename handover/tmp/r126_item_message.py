"""Run 126 (main session): the message of the item commit, built from Git, the documents and the document check (nothing typed
by hand). Runs on the working tree before the item commit (real repo under the lock, or the rehearsal clone).
Usage: r126_item_message.py <repo> <W> <doccheck-working.out> <out file>"""
import re
import subprocess
import sys
from pathlib import Path

repo, W, checklog, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
FILES = [line.strip() for line in (W / "tmp" / "r126-item-files.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
DOC, IMPL, PR9 = FILES
assert (DOC, IMPL, PR9) == ("docs/BILLING-OPERATIONS.md", "docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"), FILES


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


def read(name):
    return (repo / name).read_bytes().decode("utf-8").replace("\r\n", "\n")


text = read(DOC)
title = text.split("\n", 1)[0]
assert title.startswith("# "), title
headings = re.findall(r"^## (.+)$", text, re.M)
assert len(headings) == 5, headings
js = read("app/static/billing-desk.js")
assert "decision_note" in read("app/billing_payments.py") and "decision_note" not in js, "the sentence about the page is not true on this tree"
check = re.search(r"^RESULT: .*$", checklog.read_text(encoding="utf-8"), re.M)
assert check and "0 failed" in check.group(0) and "MISSING" not in check.group(0), check
labels = dict(line.split("=", 1) for line in (W / "evidence" / "AD-59" / "labels-125.txt").read_text(encoding="utf-8").strip().split("\n") if "=" in line)
lines = []
for name in FILES:
    row = git("diff", "--numstat", "HEAD", "--", name).strip()
    if row:
        added, removed = row.split("\t")[:2]
    else:
        added, removed = str(len(text.split("\n")) - 1) if name == DOC else "0", "0"
        assert name == DOC, f"{name} is not changed against HEAD"
    lines.append(f"- {name}: +{added} -{removed}")
status = [l[3:].strip() for l in git("status", "--porcelain").splitlines() if l.strip()]
assert sorted(status) == sorted(FILES), status
message = "\n".join([
    f"AD-59 billing operations document: {title[2:]} — and the SAA-05 lines of the two status documents at their true level",
    "",
    title[2:] + ".",
    f"Sections (the order of docs/PR16-ONBOARDING.md): {'; '.join(headings)}.",
    "Files:",
    *lines,
    "The handbook says that the page does not show the note of a refund decision yet (true at this tree: `decision_note` is "
    "absent from app/static/billing-desk.js); the page run repairs that sentence in the same run.",
    f"Document check (tmp/r126m_doccheck.py, names against the repository and statements measured again): {check.group(0)}.",
    "No code change: docs/ is outside the fingerprint scope, so no fingerprint record and no migrate; no test run in this run "
    f"(the floor stays {labels['FLOOR']} measured on tree {labels['ITEM_COMMIT']} by run 125).",
])
out.write_text(message + "\n", encoding="utf-8", newline="\n")
print(message.split("\n")[0])
print(f"item commit message -> {out.name} ({len(message)} chars)")
