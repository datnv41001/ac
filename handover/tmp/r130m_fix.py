"""Run 130 (main session): the exact-match corrections of the generated tools that need more than names (each old string must be
found EXACTLY ONCE in the generated file; nothing else changes). After this tool the difference model -> tool is read with
tmp/r130m_gencmp.py: every pair «MORE THAN NAMES» must be one of these corrections.
  r130m_usage_evidence.py  the labels of the run before stay in the folder of ITS item (evidence/AD-59/labels-129.txt);
                           the evidence folder of AD-61 is created (run 130 opens it); the sentence on the model calls is MEASURED
                           from the facts file of the records tool (closing-facts-130.json: calls.before / calls.after), not typed
  r130m_evidence_agents.py roles reader/facts/records (no documents agent in run 130); the plan copies also the final messages
  r130m_scan.sh            the evidence folder of AD-61 is created before the scan's output is written
  r130m_release.sh         comments only (run 130 makes no item commit)
Usage: r130m_fix.py            (idempotent: a correction already applied is reported and skipped)"""
from pathlib import Path

T = Path(__file__).resolve().parent

FIXES = {
    "r130m_usage_evidence.py": [
        ('prev = dict(line.split("=", 1) for line in (W / "evidence" / "AD-61" / "labels-129.txt").read_text(encoding="utf-8").split("\\n") if "=" in line)',
         'prev = dict(line.split("=", 1) for line in (W / "evidence" / "AD-59" / "labels-129.txt").read_text(encoding="utf-8").split("\\n") if "=" in line)  # the labels of the run before stay in the folder of ITS item'),
        ('TARGET = W / "evidence" / "AD-61" / "agents-usage-130.txt"\n',
         'TARGET = W / "evidence" / "AD-61" / "agents-usage-130.txt"\n'
         'TARGET.parent.mkdir(parents=True, exist_ok=True)  # run 130 opens the folder of its item\n'
         'FACTS = sorted(TARGET.parent.glob("*facts-130.json"))\n'
         'assert len(FACTS) == 1, FACTS  # the facts file of the records tool (run 115 and run 129 wrote closing-facts-<run>.json)\n'
         'CALLS = json.loads(FACTS[0].read_bytes().decode("utf-8"))["calls"]  # before, after, used: measured by part A, never typed\n'),
        ('          "Model calls of the PRODUCT (amc-auto-model): none in this run (closing-facts-130.json)."]',
         '          f"Model calls of the PRODUCT (amc-auto-model) measured by the records tool before and after the write: {CALLS[\'before\']} before, "\n'
         '          f"{CALLS[\'after\']} after, difference {CALLS[\'after\'] - CALLS[\'before\']} ({FACTS[0]})."]'),
    ],
    "r130m_evidence_agents.py": [
        ('E = W / "evidence" / "AD-61"\n',
         'E = W / "evidence" / "AD-61"\nE.mkdir(parents=True, exist_ok=True)  # run 130 opens the folder of its item\n'),
        ('assert set(ROLES) == {"reader", "facts", "docs", "records"}, list(ROLES)',
         'assert set(ROLES) == {"reader", "facts", "records"}, list(ROLES)  # run 130 has no documents agent'),
        ('        ("agent-130-docs.txt", "tmp/agent-130-docs.txt", "docs"), ("agent-130-records.txt", "tmp/agent-130-records.txt", "records")]\n'
         'for role, target in (("docs", "agent-130-docs-2.txt"), ("records", "agent-130-records-2.txt")):  # a resumed agent\'s second report, when there is one\n'
         '    if (W / "tmp" / target).exists():\n'
         '        PLAN.append((target, f"tmp/{target}", role))\n',
         '        ("agent-130-records.txt", "tmp/agent-130-records.txt", "records")]\n'
         'for role in sorted(ROLES):  # a resumed agent\'s second report and the final message the main session saved, when there is one\n'
         '    for target in (f"agent-130-{role}-2.txt", f"agent-130-{role}-final.txt"):\n'
         '        if (W / "tmp" / target).exists():\n'
         '            PLAN.append((target, f"tmp/{target}", role))\n'),
    ],
    "r130m_scan.sh": [
        ("date '+SCAN start %H:%M:%S'\n",
         "date '+SCAN start %H:%M:%S'\nmkdir -p \"$W/evidence/AD-61\"  # run 130 opens the folder of its item\n"),
    ],
    "r130m_release.sh": [
        ("# printed). The release tool requires backup/HEAD.txt == HEAD: when the item commit was already made, run with\n"
         "# AFTER_ITEM_COMMIT=1 so that the backup is taken first (the same backup step part C runs before its release).\n",
         "# printed). The release tool requires backup/HEAD.txt == HEAD: when the records commit was already made (part C stopped\n"
         "# after its commit), run with AFTER_ITEM_COMMIT=1 so that the backup is taken first (the backup step part C runs before\n"
         "# its release). Run 130 makes no item commit.\n"),
        ('# Usage: bash tmp/r130m_release.sh "<what stopped, one line>"      (AFTER_ITEM_COMMIT=1 after the item commit)',
         '# Usage: bash tmp/r130m_release.sh "<what stopped, one line>"      (AFTER_ITEM_COMMIT=1 after the records commit)'),
    ],
    "r130m_readpreview.py": [  # docstring only: run 130 makes no item commit
        ('against the row it replaces in Git HEAD (the item commit of run 130, whose parent is\nthe records commit of run 129): the changed regions',
         'against the row it replaces in Git HEAD (7dbd3be, the records commit of run 129;\nrun 130 makes no item commit): the changed regions'),
    ],
    "r130m_focus_read.py": [  # docstring and the default base commit: run 130 writes a NEW sheet (read in full), no moved sheet
        ('"""Run 130 (main session): the READING aid for a preview of the closing (model of the reading: tmp/r130m_readpreview.py, whose output\n'
         'this tool takes as input). The moved sheet of AD-61 appears in the archive part of the readpreview output as whole NEW ROWS, although\n'
         'only its fields 5, 6, 10, 11, 13, 14 and 15 changed: for every numbered sheet row this tool prints only the regions that differ from\n'
         'the SAME numbered row of the committed sheet (ledger <base rev>, section 8) with CONTEXT characters on both sides, and states the\n'
         'length of the equal rest; every other line of the readpreview output is printed as it is. Every output line is wrapped at WRAP\n'
         'characters. Nothing is judged here: the main session reads every printed line before the lock.\n'
         'Usage: r130m_focus_read.py <repo> <readpreview output file> <out file> [base rev, default 253e07b]"""',
         '"""Run 130 (main session): the READING aid for a preview of the records (model of the reading: tmp/r130m_readpreview.py, whose output\n'
         'this tool takes as input). Run 129 used it for the moved sheet of a closing; run 130 has a NEW sheet in section 8, which the\n'
         'readpreview prints as whole NEW rows and which the main session reads in full, so this tool is needed only when a numbered sheet\n'
         'row of the preview has a counterpart with the same number in the committed sheet (ledger <base rev>, section 8): then it prints\n'
         'only the regions that differ, with CONTEXT characters on both sides, and states the length of the equal rest; every other line of\n'
         'the readpreview output is printed as it is. Every output line is wrapped at WRAP characters. Nothing is judged here.\n'
         'Usage: r130m_focus_read.py <repo> <readpreview output file> <out file> [base rev, default 7dbd3be]"""'),
        ('BASE = sys.argv[4] if len(sys.argv) > 4 else "253e07b"', 'BASE = sys.argv[4] if len(sys.argv) > 4 else "7dbd3be"'),
        ('start = next(i for i, line in enumerate(old_rows) if line.startswith("### AD-61 · "))\n',
         'STARTS = [i for i, line in enumerate(old_rows) if line.startswith("### AD-61 · ")]\n'
         'if not STARTS:  # the sheet is NEW in this preview (run 130): there is no committed counterpart to focus on\n'
         '    target.write_text("\\n".join(line[:WRAP] for line in source.read_text(encoding="utf-8").split("\\n")) + "\\n", encoding="utf-8", newline="\\n")\n'
         '    print(f"no sheet of AD-61 in the ledger at {BASE}: nothing to focus on (the sheet is new); the input was copied to {target.name}")\n'
         '    sys.exit(0)\n'
         'start = STARTS[0]\n'),
    ],
    "r130m_state_close.py": [  # three roles (no documents agent); the records commit is HEAD; run 130 opens an item, it closes none
        ('Model: tmp/r129m_state_close.py (four roles in this run: reader, facts, docs, records).',
         'Model: tmp/r129m_state_close.py (three roles in this run: reader, facts, records; run 130 has no documents agent).'),
        ('assert labels["RUN"] == "130" and labels["LABEL"] == "AD-61a" and labels["ITEM_COMMIT"] != HEAD, (labels.get("RUN"), labels.get("LABEL"), labels.get("ITEM_COMMIT"))  # the item commit sits under the records commit HEAD',
         'assert labels["RUN"] == "130" and labels["LABEL"] == "AD-61a" and labels["ITEM"] == "AD-61" and labels["HEAD"] == HEAD, (labels.get("RUN"), labels.get("LABEL"), labels.get("ITEM"), labels.get("HEAD"), HEAD)  # the records commit of run 130 is HEAD: the run makes no item commit'),
        ('assert HASHED == REPORTS + 1 and 4 <= REPORTS <= 6, (HASHED, REPORTS)',
         'assert HASHED == REPORTS + 1 and 3 <= REPORTS <= 9, (HASHED, REPORTS)  # three reports, plus a second report and a saved final message per role at most'),
        ('ROLES = ("READER", "FACTS", "DOCS", "RECORDS")', 'ROLES = ("READER", "FACTS", "RECORDS")'),
        ('    f"{role_uses(\'FACTS\')} tool uses; docs {role_tokens(\'DOCS\')} tokens / {role_uses(\'DOCS\')} tool uses; records agent {role_tokens(\'RECORDS\')} tokens / "\n',
         '    f"{role_uses(\'FACTS\')} tool uses; records agent {role_tokens(\'RECORDS\')} tokens / "\n'),
        ('AD-61 is DONE at L3 in lab; next run 130 opens AD-61 by a "\n'
         '    "15-field sheet in section 8 before any code; «từ chối phải có ghi chú» stays the owner\'s question.")',
         'AD-61 is IN_PROGRESS with its 15-field sheet in section 8 (opened, no code "\n'
         '    "yet); next: run 131 opens with review 8 no. 16 and rà 32 no. 4, then part one of AD-61 by the sheet; part five waits for the owner\'s G-9; "\n'
         '    "«từ chối phải có ghi chú» stays the owner\'s question.")'),
    ],
}

for name, fixes in FIXES.items():
    path = T / name
    text = path.read_text(encoding="utf-8")
    applied = kept = 0
    for old, new in fixes:
        if new in text:  # already applied (a new string may contain its old one as a prefix)
            kept += 1
            continue
        count = text.count(old)
        assert count == 1, (name, count, old[:70])
        assert new not in text, (name, "the new string is already there", new[:70])
        text = text.replace(old, new)
        applied += 1
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"{name}: {applied} correction(s) applied, {kept} already there")
