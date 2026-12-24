"""Run 129 (records agent): the message of the item commit, built from Git, the documents, the document check and the
field-10 facts (nothing typed by hand). Runs on the working tree before the item commit (real repo under the lock, or the
rehearsal clone). The subject begins «AD-59 closed at L3 in lab».
Usage: r129_item_message.py <repo> <W> <doccheck-working.out> <field10-facts.json> <out file>"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W, checklog, f10log, out = (Path(sys.argv[i]) for i in range(1, 6))
FILES = [line.strip() for line in (W / "tmp" / "r129-item-files.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
DOC, IMPL, PR9 = FILES
assert (DOC, IMPL, PR9) == ("docs/BILLING-OPERATIONS.md", "docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"), FILES
F128 = json.loads((W / "evidence" / "AD-59" / "closing-facts-128.json").read_text(encoding="utf-8"))
assert F128["run"] == 128 and F128["head"] == "b17a914" and F128["floor"] == [1319, 798, 521, 43], (F128["run"], F128["head"])
F10 = json.loads(f10log.read_text(encoding="utf-8"))
assert F10["met"] == 14 and F10["not_met"] == [], (F10["met"], F10["not_met"])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


def read(name):
    return (repo / name).read_bytes().decode("utf-8").replace("\r\n", "\n")


text = read(DOC)
title = text.split("\n", 1)[0]
assert title.startswith("# "), title
headings = re.findall(r"^## (.+)$", text, re.M)
assert len(headings) == 5, headings
for stale in ("đang làm, chưa đóng", "chưa chạy lại", "trước khi đóng ở mức L3", "Chưa làm:"):
    for name in FILES:
        assert stale not in read(name), (name, stale)  # the three documents say closed, nothing stale
check = re.search(r"^RESULT: .*$", checklog.read_text(encoding="utf-8"), re.M)
assert check and "0 failed" in check.group(0) and "MISSING" not in check.group(0), check
muts = []
for logname in sorted(F10["mutations"]):
    m = re.match(r"(\d+) of (\d+) mutations killed", F10["mutations"][logname])
    assert m and m.group(1) == m.group(2), (logname, F10["mutations"][logname])
    muts.append(f"{m.group(1)}/{m.group(2)}")
assert len(muts) == 3, muts
lines = []
for name in FILES:
    row = git("diff", "--numstat", "HEAD", "--", name).strip()
    assert row, f"{name} is not changed against HEAD"
    added, removed = row.split("\t")[:2]
    lines.append(f"- {name}: +{added} -{removed}")
status = [l[3:].strip() for l in git("status", "--porcelain").splitlines() if l.strip()]
assert sorted(status) == sorted(FILES), status
message = "\n".join([
    f"AD-59 closed at L3 in lab: {title[2:]} — the writing run of the closing on the two measurements of run 128 (no code change, no test run, no model call)",
    "",
    title[2:] + ".",
    f"Sections (the order of docs/PR16-ONBOARDING.md): {'; '.join(headings)}.",
    "Files:",
    *lines,
    f"The handbook and the SAA-05 lines of the two status documents say closed at L3 in lab (the closing day and the run number are read "
    f"from the clock by the patch tool); no stale sentence remains («đang làm, chưa đóng», «chưa chạy lại», «trước khi đóng ở mức L3», «Chưa làm:»).",
    f"The measurements of run 128 stand (tree b17a914, whose code equals this tree: only docs/ changed since): full PostgreSQL suite "
    f"{F128['pg']['passed']} passed, {F128['pg']['failed']} failed (the three known of AD-44, 0 new), {F128['pg']['skipped']} skipped, {F128['pg']['subtests']} subtests; "
    f"journeys on the lab branch {F128['journeys']['files']} files, {F128['journeys']['collected']} collected, {F128['journeys']['passed']} passed, "
    f"{F128['journeys']['failed']} failed (both contrast audits of other modules), {F128['journeys']['skipped']} skipped.",
    f"Field 10 of the sheet checked by command (tmp/r129_field10.py): {F10['met']} of 14 criteria met, 0 not met "
    f"({F10['api_ids_named']} API test ids and {len(F10['journeys_of_item'])} journeys of the item all green in the run-128 arms; ruff; the floor "
    f"1319/798/521/43 on b850d68; mutations {', '.join(muts)}).",
    f"Document check (tmp/r129_doccheck.py, names against the repository and statements measured again): {check.group(0)}.",
    "No code change: docs/ is outside the fingerprint scope, so no fingerprint record and no migrate; no test run in this run "
    f"(the floor stays {F128['floor'][0]}/{F128['floor'][1]}/{F128['floor'][2]}/{F128['floor'][3]} measured on tree {F128['floor_tree']} by run 125).",
])
out.write_text(message + "\n", encoding="utf-8", newline="\n")
print(message.split("\n")[0])
print(f"item commit message -> {out.name} ({len(message)} chars)")
