"""Run 114: write the message of the item commit (mode «item»: before that commit, from the facts file of run 113 and the output of
the document check) and the message of the records commit with the title of the release (mode «records»: after the real write, from
the write log and the facts file of this run). No hash or number is typed by hand.
Usage: r114_messages.py item <document check output after the patch>
       r114_messages.py records <repo> <write log>"""
import json
import re
import subprocess
import sys
from pathlib import Path

T = Path(__file__).resolve().parent
E = T.parent / "evidence" / "AD-60"
MODE = sys.argv[1]


def git(*args):
    return subprocess.run(["git", "-C", sys.argv[2], *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


if MODE == "item":
    F = json.loads((E / "closing-facts-113.json").read_text(encoding="utf-8"))
    P, J, L = F["pg"], F["journeys"], F["lab_journeys"]
    NEW = len(P["new"])
    OUT = Path(sys.argv[2]).read_text(encoding="utf-8")
    M = re.search(r"RESULT: names (\d+) of (\d+) names found; statement checks (\d+) ok, (\d+) failed", OUT)
    EDITS = int(re.search(r"RESULT: (\d+) edits written", (T / "r114-patch-write.out").read_text(encoding="utf-8")).group(1))
    assert M and M.group(1) == M.group(2) and M.group(4) == "0" and F["run"] == 113 and not F["provisional"] and F["item"] == "AD-60", (M and M.group(0), F["run"])
    assert P["pg_passed"] + P["pg_failed"] + P["pg_skipped"] == P["collected"] and L["jl_passed"] + L["jl_failed"] + L["jl_skipped"] == J["journey_collected"], (P["collected"], J["journey_collected"])
    subject = f"AD-60 closed at L3 in lab: module document and MKT-14 lines of the two status documents, on the two measurements of run {F['run']}"
    body = (f"Item AD-60 (the execution phase of a handed-over communication brief: research and shortlist, draft with the scope check, agreements and contracts, "
            f"event tasks, measurement and withdrawal) is closed at L3 in lab on the measurements of run {F['run']} on tree {F['code']}, whose code equals the code of this commit "
            f"(only files under docs/ differ since): full PostgreSQL suite {P['collected']} collected, {P['pg_passed']} passed, {P['pg_failed']} failed (all known failures of AD-44, {NEW} new), "
            f"{P['pg_skipped']} skipped; browser journeys on the lab branch: {J['runnable_files']} files, {L['jl_passed']} passed, {L['jl_skipped']} skipped, {L['jl_failed']} failed "
            f"(journeys of other modules, contrast audits), {J['server_files']} files need a running server.\n"
            f"docs/INFLUENCE-OPERATIONS.md (the closing sentence and the PostgreSQL floor paragraph), docs/IMPLEMENTATION_STATUS.md (the MKT-14 paragraph and its table row) and "
            f"docs/PR9-TRACEABILITY.md (the link cell and the text cell of the MKT-14 row; the in_progress and «mở» cells stay) say so: {EDITS} edits. Every number of the new text was read by "
            f"command from the facts file of run {F['run']} (r114_patch_docs.py) and measured again by r114_doccheck.py: {M.group(1)} of {M.group(2)} names found, {M.group(3)} statement checks ok, "
            f"before and after the commit. No code and no test changed; the model was not called.")
    (T / "r114-commit-msg-item.txt").write_text(subject + "\n\n" + body + "\n", encoding="utf-8", newline="\n")
    print(f"item message: subject {len(subject)} chars, body {len(body)} chars | edits {EDITS} | names {M.group(1)}/{M.group(2)} | statements {M.group(3)}")
elif MODE == "records":
    repo, WLOG = sys.argv[2], Path(sys.argv[3])
    HEAD = git("rev-parse", "--short", "HEAD")
    assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-60 closed at L3 in lab"), HEAD
    write = WLOG.read_text(encoding="utf-8")
    M = re.search(r"r114: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", write)
    assert M and M.group(4) == "0", write[-200:]
    F = json.loads((E / "closing-facts-114.json").read_text(encoding="utf-8"))
    assert F["run"] == 114 and F["code"] == HEAD, (F["run"], F["code"], HEAD)
    P, J, L, D, C, I = F["measure"]["pg"], F["measure"]["journeys"], F["measure"]["lab_journeys"], F["docs"], F["counters_after"], F["items"]
    NEW = len(P["new"])
    assert P["pg_passed"] + P["pg_failed"] + P["pg_skipped"] == P["collected"] and I["done"] == I["tally"]["DONE"] and I["tally"].get("IN_PROGRESS", 0) == 0, (P["collected"], I)
    OPEN, PROGRESS, BLOCKED = I["tally"].get("OPEN", 0), I["tally"].get("IN_PROGRESS", 0), I["tally"].get("BLOCKED-OWNER", 0)
    assert OPEN + PROGRESS + BLOCKED + I["done"] == I["total"], (OPEN, PROGRESS, BLOCKED, I)
    subject = (f"AD-60 run 114 records: AD-60 closed at L3 in lab on the measurements of run 113 (full PostgreSQL suite {P['pg_passed']} passed, {P['pg_failed']} failed with {NEW} new, "
               f"{P['pg_skipped']} skipped; lab journeys {J['runnable_files']} files {L['jl_passed']} passed, {L['jl_skipped']} skipped, {L['jl_failed']} failed), documents at {HEAD}; "
               f"item DONE ({I['done']} of {I['total']}), sheet moved to archive part E, erratum row under the journal row of run 113")
    body = (f"Ledger {M.group(1)} rows, archive +{M.group(2)}, lessons +{M.group(3)}. The item row is DONE ({D['edits']} document edits checked by command: {D['names_ok']}/{D['names_total']} names, "
            f"{D['statements_ok']} statement checks); the 15-field sheet moved from section 8 to archive part E with the closing sentence, the result and «Thách thức dành cho người phản biện»; "
            f"the item count ({I['total']} items: DONE {I['done']}, OPEN {OPEN}, IN_PROGRESS {PROGRESS}, BLOCKED-OWNER {BLOCKED}), the M3 paragraph, "
            f"the «Giai đoạn» row, three risk rows of section 11, «Hạng mục đang làm», «Việc kế», «Kế tiếp», «Lịch», «Lượt trước» and the checkpoint are updated; the counters "
            f"({C[0]} locked, {C[1]} with progress, {C[2]} failed, {C[3]} without the lock, {C[4]} since review 13, {C[5]} since ra 32 no. 3). The journal row of run 113 has five cells for six columns; "
            f"the archive only gains lines, so that row stays as committed and an erratum row is added directly below it (its repair is an open item for the owner or ra 32 no. 4).\n"
            f"No test ran in this run: the closing stands on the measurements of run 113 on tree {F['measure']['tree']}, whose code equals the code of the item commit (only documents differ). "
            f"The model was not called. The turn stood still for {F['stall']['minutes']} minutes before the lock was taken (queued scheduled prompts reached the running turn); no lock was held then.\n"
            f"Next run: review 8 no. 14 opens run 115, then AD-59 opens with a 15-field sheet in section 8 before code.")
    (T / "r114-commit-msg-records.txt").write_text(subject + "\n\n" + body + "\n", encoding="utf-8", newline="\n")
    title = (f"AD-60 closed at L3 in lab in run 114 (documents at {HEAD}; on the measurements of run 113: full PostgreSQL suite {P['pg_passed']} passed, {P['pg_failed']} failed with {NEW} new, "
             f"{P['pg_skipped']} skipped; lab journeys {L['jl_passed']} passed, {L['jl_skipped']} skipped, {L['jl_failed']} failed; no test rerun, no model call); "
             f"{I['done']} of {I['total']} items DONE, none in progress; run 115 opens with review 8 no. 14, then AD-59")
    (T / "r114-release-title.txt").write_text(title + "\n", encoding="utf-8", newline="\n")
    print(f"records subject: {subject[:96]}… | title {len(title)} chars | code {HEAD}")
else:
    raise SystemExit("mode item or records")
