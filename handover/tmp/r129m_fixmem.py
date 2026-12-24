"""Run 129 (main session): exact-match corrections of tmp/r129m_memory_patch.py after the rehearsal on the copy of the memory dir was
READ (every replacement must be found exactly once; nothing else changes the tool). Why: the first draft said «lock of 0 min» (the
hold is 35 s), «two messages» (four were sent), «26 model requests» for the documents agent (one of its sessions has only a partial
per-request record), and described the red journeys of other modules imprecisely; the scan figures, the sandbox numbers and the total of
the faults caught before the lock are now read by command.
Usage: r129m_fixmem.py     (run once; a second run refuses because nothing is left to replace)"""
from pathlib import Path

p = Path(__file__).resolve().parent / "r129m_memory_patch.py"
text = p.read_text(encoding="utf-8")
NUMBERS = '''LOCKTEST = len([p for p in HERE.glob("r129m-locktest-*") if p.is_dir()])
LOCKNUMS = sorted(int(p.name.rsplit("-", 1)[1]) for p in HERE.glob("r129m-locktest-*") if p.is_dir() and p.name.rsplit("-", 1)[1].isdigit())
assert len(LOCKNUMS) == LOCKTEST, LOCKNUMS
LOCKMIN, LOCKMAX = LOCKNUMS[0], LOCKNUMS[-1]
SCAN_LINES = (E / "token-scan-129.txt").read_text(encoding="utf-8").split("\\n")
SCAN_FILES = int(re.search(r"files scanned (\\d+)", SCAN_LINES[0]).group(1))
assert SCAN_LINES[1].strip() == "SCAN clean", SCAN_LINES
SCAN_DONE = re.search(r"^(\\d\\d):(\\d\\d):(\\d\\d) token scan exit 0$", (HERE / "r129m-scan.done").read_text(encoding="utf-8").strip())
SCAN_START = re.search(r"token scan in the background \\(started ~(\\d\\d):(\\d\\d):(\\d\\d)\\)", (HERE / "r129m-state.txt").read_text(encoding="utf-8"))
assert SCAN_DONE and SCAN_START, (SCAN_DONE, SCAN_START)
SCAN_SEC = sum(int(a) * b for a, b in zip(SCAN_DONE.groups(), (3600, 60, 1))) - sum(int(a) * b for a, b in zip(SCAN_START.groups(), (3600, 60, 1)))
SCAN_MIN = SCAN_SEC // 60
assert 0 < SCAN_MIN < 180, (SCAN_MIN,)
'''
REPL = [
    ("HOLD_MIN, HOLD_SEC = HOLD // 60, HOLD % 60\n",
     "HOLD_MIN, HOLD_SEC = HOLD // 60, HOLD % 60\nHOLDTXT = f\"{HOLD_MIN} min\" if HOLD_MIN else f\"{HOLD} s\"\n"),
    ("LOCKTEST = len([p for p in HERE.glob(\"r129m-locktest-*\") if p.is_dir()])\n", NUMBERS),
    ("  {HOLD_MIN} min, no test run); the new red journey classified as a measurement-timing fault of its own check;\n  {NF} faults caught before the lock; what run 130 does",
     "  {HOLDTXT}, no test run); the new red journey classified as a measurement-timing fault of its own check;\n  {NF + NP + 5} faults caught before the lock; what run 130 does"),
    ("sent {NF} findings into the agent's loop in two messages (none reached the repository)",
     "sent {NF} findings into the agent's loop in four messages (none reached the repository)"),
    ("(tmp/r129m_locktest.sh: 12 cases in a fake W, {LOCKTEST} sandbox runs, the last with the real tools and documents)",
     "(tmp/r129m_locktest.sh: 12 cases in a fake W; {LOCKTEST} sandbox folders under tmp, runs {LOCKMIN} to {LOCKMAX}; run {LOCKMAX} with the real tools and documents)"),
    ("the journeys of other modules: the two red ones of run 128 and the three red ones of run 113 were not made green, the classified one is a timing fault of its check (unfixed), {J['server_files']} journey files need a live server and never ran on the lab;",
     "the journeys of other modules are not fixed: two were red in the arm of run 128 (`browser_storyboard_workforce.py::test_staff_read_checked_content_handoff`, red in run 113 too, and the classified `browser_product_guide.py::test_guide_in_live_studio`), the other two of the run-113 trio passed in run 128; {J['server_files']} journey files need a live server and never ran on the lab;"),
    ("wait for the owner's OK to be removed.",
     "wait for the owner's OK to be removed. The records commit message says «archive +24» (the non-empty new lines of the preview) where `git show --numstat` gives +{ARC[0]} — a wording imprecision of that message only. "
     "The post-release token scan read {SCAN_FILES} files in {SCAN_MIN} minutes because tmp still held the rehearsal clones of this run."),
    ("(lock {HOLD} s = {HOLD_MIN} min): the WRITING run",
     "(lock {HOLDTXT}): the WRITING run"),
    ("    part = (f\" / {req} model requests\" if req else \" / no complete per-request record (the completion event of the application log, cross-checked with the folder's metadata)\")\n",
     "    partial = [k for k in U if k.startswith(f\"PARTIAL_{role}_\")]\n"
     "    part = (\" / no complete per-request record (the completion event of the application log, cross-checked with the folder's metadata)\" if not req\n"
     "            else f\" / at least {req} model requests (one session has only a partial per-request record)\" if partial else f\" / {req} model requests\")\n"),
    ("a writing run with a lock of {HOLD_MIN} minutes:", "a writing run with a lock of {HOLDTXT}:"),
    ("f\"loop in two messages; one of them", "f\"loop in four messages; one of them"),
    ("keeps the reading affordable: about 38 000 characters instead of 165 000.\"],",
     "keeps the reading affordable: about 38 000 characters instead of 165 000. The post-release token scan of this run then read {SCAN_FILES} files in {SCAN_MIN} minutes because tmp still held the "
     "rehearsal clones of this run: budget it, and ask the owner for the OK to remove the clones of closed runs.\"],"),
    ("another tool counts («three» in the ledger texts).\"],",
     "another tool counts («three» in the ledger texts); and a post-release driver must read the seed table with a pattern that accepts any indentation and accept a RED line that starts at column 0 — "
     "run 129: both checks of the main session's own driver stopped the post-release chain once (after the release, before the evidence step) until they were fixed.\"],"),
]
for old, new in REPL:
    assert text.count(old) == 1, (text.count(old), old[:70])
    text = text.replace(old, new)
p.write_text(text, encoding="utf-8", newline="\n")
print("memory tool corrected:", len(REPL), "replacements")
