"""Run 132 (main session): build the temporary workspace ``$W/tmp/r132-rec-w`` for the rehearsal of the lock phase (a fresh copy
every time; nothing outside it and the given rehearsal clone is touched; the real repository, the real lab, W/logs and W/evidence
are only READ, never written). REAL inputs first, placeholders only for what does not exist yet:
  - the texts W/tmp/r132-texts.json (both shapes in one file; r132.py selects by its shape fact) — REAL, must exist
  - the item inputs W/tmp/r132-item-files.txt, r132-item-tests.txt, r132-doc-ready.txt, r132-matrix-row.txt — REAL, must exist;
    the item file is copied by r132_item.sh from the REAL scratch clone W/tmp/r132-clone (a git repo: the marker's clone-commit
    check and the tree equality run)
  - the reader report W/tmp/agent-132-read.txt and the usage JSON W/tmp/r132m-usage-agents.json: REAL copies when they exist
    (after the reader agent of this run), placeholders of the same shape before
  - the public inputs labels-131.txt, AD-61b-release.log, run-tally.log/.folded, the automation log of run 131 (the same
    document, the same check)
Placeholders written into the workspace: the masked lock copy (a fictitious token), the model measures, and the logs of the
three phases that never run in a rehearsal (the lab arm, the mutation driver, the default suite) — their BODIES are the REAL
pre-lock logs of the main session on the scratch clone (tmp/r132m-lab-3.log, tmp/r132m-mut-prelock-4.log,
tmp/r132m-default-prelock-2.log: the same tree content), their first lines carry tree «000000000000» until --default-tree names
the item commit of the rehearsal clone. The REAL steps (the runtime lock check, ruff, the targeted tests on SQLite, the item
commit, the tree equality, the facts step, the fill, the dry run, the write, the guard, the messages, the records commit)
produce their own logs in the workspace.
Modes (after the two positional arguments):
  (default)              build the workspace for the ITEM shape
  --noitem               build for the NO-ITEM shape (no item inputs, no phase placeholders)
  --default-tree <H>     rewrite the first line of the three phase placeholders with the item commit (7 hex)
Usage: r132_rehearse_setup.py <W> <clone> [--noitem | --default-tree H]"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

W, CLONE = Path(sys.argv[1]), Path(sys.argv[2])
REST = sys.argv[3:]
NOITEM = "--noitem" in REST
SRC, LOGS, EVID = W / "tmp", W / "logs", W / "evidence"
WS = W / "tmp" / os.environ.get("R132_WS", "r132-rec-w")  # the red paths build theirs under another name
PREV, LB = "cef150e", "AD-61c"


def git(*args):
    return subprocess.run(["git", "-C", str(CLONE), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sec(t):
    h, m, s = (int(x) for x in t.split(":"))
    return h * 3600 + m * 60 + s


def body_after_first_line(path, must_hold, finished="pytest exit=0"):
    """The real pre-lock log without its first line; the log must be a finished green one (the driver's log ends with its RESULT line)."""
    text = (SRC / path).read_text(encoding="utf-8", errors="replace")
    lines = text.split("\n")
    assert finished in text, (path, "not finished")
    assert must_hold in text, (path, must_hold)
    return "\n".join(lines[1:])


def copy_real_or(src, dst, note):
    if Path(src).exists():
        shutil.copyfile(src, dst)
        assert sha(src) == sha(dst)
        return f"{note}: REAL copy of {Path(src).name} (sha256[:16] {sha(dst)[:16]})"
    return f"{note}: NOT THERE YET (no real file)"


if "--default-tree" in REST:
    CODE7 = REST[REST.index("--default-tree") + 1]
    assert re.fullmatch(r"[0-9a-f]{7}", CODE7), CODE7
    for name, what in ((f"{LB}-lab-1.log", "AD-61 part two tests, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1)"),
                       (f"{LB}-mut-lab-1.log", "mutations of part two of AD-61 (q132_mutate.py, scratch copies only)"),
                       (f"{LB}-default-1.log", "default suite (SQLite), AMC_TEST_PG unset")):
        p = WS / "logs" / name
        lines = p.read_text(encoding="utf-8").split("\n")
        assert lines[0].startswith("tree 000000000000 uncommitted=0 | "), (name, lines[0])
        lines[0] = f"tree {CODE7} uncommitted=0 | {what}, started " + lines[0].split("started ", 1)[1]
        p.write_text("\n".join(lines), encoding="utf-8", newline="")
    print(f"phase placeholders rewritten: tree {CODE7} uncommitted=0 (lab, mutations, default)")
    sys.exit(0)

# ---------------- the build mode ----------------
out = []
if WS.exists():
    shutil.rmtree(WS)
for sub in ("logs", "backup", "evidence/AD-61", "tmp", "lab"):
    (WS / sub).mkdir(parents=True, exist_ok=True)

# 1. the tools, byte-identical (run_close imports its sibling run_docs_lib)
TOOLS = ["run_close.py", "run_docs_lib.py"] + sorted(p.name for p in SRC.iterdir()
                                                     if p.is_file() and re.match(r"^r132[a-z0-9_]*\.(py|sh)$", p.name))
for name in TOOLS:
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    assert sha(SRC / name) == sha(WS / "tmp" / name), name
out.append(f"tools copied: {len(TOOLS)} (run_close, run_docs_lib, every r132 tool, byte-identical)")

# 2. the inputs: real when they exist, placeholders of the same shape before
LEDGER_NL = len(subprocess.run(["git", "-C", str(CLONE), "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True)
                .stdout.replace("\r\n", "\n").rstrip("\n").split("\n"))
out.append(copy_real_or(SRC / "agent-132-read.txt", WS / "tmp" / "agent-132-read.txt", "reader report"))
if not (WS / "tmp" / "agent-132-read.txt").exists():
    (WS / "tmp" / "agent-132-read.txt").write_text(
        f"LINES READ: {LEDGER_NL} of {LEDGER_NL}\n"
        "OWNER REQUEST FOUND: no stop/pause request exists anywhere (REHEARSAL PLACEHOLDER of the reader report: the reader agent of run 132 has not run yet); "
        "but standing owner-imposed \"not do\" instructions: placeholder\n", encoding="utf-8", newline="")
    out.append(f"reader report: PLACEHOLDER ({LEDGER_NL} lines, counted by command from the ledger at {PREV})")
out.append(copy_real_or(SRC / "r132m-usage-agents.json", WS / "tmp" / "r132m-usage-agents.json", "usage JSON"))
if not (WS / "tmp" / "r132m-usage-agents.json").exists():
    (WS / "tmp" / "r132m-usage-agents.json").write_text(json.dumps(
        {"reader": {"spec": "REHEARSAL PLACEHOLDER", "per_request": {"requests": 0, "input": 0, "output": 0, "cache_read": 0, "tokens": 0}, "tool_uses": 0}}, indent=1) + "\n",
        encoding="utf-8", newline="")
    out.append("usage JSON: PLACEHOLDER (reader 0 token)")
assert (SRC / "r132-texts.json").exists(), "the texts file W/tmp/r132-texts.json must exist (r132m_texts_make.py write)"
out.append(copy_real_or(SRC / "r132-texts.json", WS / "tmp" / "r132-texts.json", "texts of the main session (both shapes in one file)"))
shutil.copyfile(EVID / "AD-61" / "labels-131.txt", WS / "evidence" / "AD-61" / "labels-131.txt")
out.append("labels-131.txt copied from the real evidence (public)")
shutil.copyfile(LOGS / "AD-61b-release.log", WS / "logs" / "AD-61b-release.log")
shutil.copyfile(LOGS / "run-tally.log", WS / "logs" / "run-tally.log")
shutil.copyfile(LOGS / "run-tally.folded", WS / "logs" / "run-tally.folded")
assert (LOGS / "AD-61b-automation.log").exists(), "the automation log of run 131 (the same document, the same check)"
(WS / "logs" / f"{LB}-automation.log").write_bytes((LOGS / "AD-61b-automation.log").read_bytes())
out.append("automation log: the REAL log of run 131 (same document, same check)")
rel = (WS / "logs" / "AD-61b-release.log").read_text(encoding="utf-8")
RELEASE = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", rel).group(1)

# 3. the fictitious lock of this rehearsal + backup marker + model placeholders
TODAY = datetime.now()
REL_S = sec(RELEASE)
LOCK_S = max(REL_S + 4 * 60, sec(TODAY.strftime("%H:%M:%S")) - 120)
if LOCK_S >= 24 * 3600:
    LOCK_S = REL_S + 9 * 60
LOCK_AT = f"{LOCK_S // 3600:02d}:{LOCK_S % 3600 // 60:02d}:{LOCK_S % 60:02d}"
GAP = (LOCK_S - REL_S) // 60
assert 0 < GAP <= 600, GAP
TOKEN = hashlib.sha256(b"r132 rehearsal: fictitious lock token, not a token of any run").hexdigest()[:32]
TODAY_ISO = TODAY.strftime("%Y-%m-%d")
(WS / "logs" / f"{LB}-lock.txt").write_text(f"item=AD-61\nstarted={TODAY_ISO}T{LOCK_AT}\ntoken=<masked {len(TOKEN)} chars>\n", encoding="utf-8", newline="")
(WS / "lab" / "RUN.lock").write_text(f"run lock: item=AD-61 started={TODAY_ISO}T{LOCK_AT} age=0 minutes\ntoken={TOKEN}\n", encoding="utf-8", newline="")
(WS / "backup" / "HEAD.txt").write_text(git("rev-parse", PREV) + "\n", encoding="utf-8", newline="")
(WS / "logs" / f"{LB}-model-before.txt").write_text("model calls before: 0 (rehearsal placeholder; the real run measures with r116_model.py)\n", encoding="utf-8", newline="")
(WS / "logs" / f"{LB}-model-after.txt").write_text("model calls after: 0 (rehearsal placeholder; the real run measures with r116_model.py)\n", encoding="utf-8", newline="")
out.append(f"fictitious run lock: item=AD-61 started {TODAY_ISO}T{LOCK_AT} (release of run 131 at {RELEASE}: gap {GAP} minutes); token fictitious")

# 4. the item inputs (REAL) and the three phase placeholders (REAL bodies of the pre-lock proofs, first lines to rewrite)
if not NOITEM:
    REAL = [SRC / "r132-item-files.txt", SRC / "r132-item-tests.txt", SRC / "r132-doc-ready.txt", SRC / "r132-matrix-row.txt"]
    assert all(p.exists() for p in REAL), [p.name for p in REAL if not p.exists()]
    for p in REAL:
        shutil.copyfile(p, WS / "tmp" / p.name)
        assert sha(p) == sha(WS / "tmp" / p.name)
    out.append("item inputs: the REAL r132-item-files.txt, r132-item-tests.txt, r132-doc-ready.txt and r132-matrix-row.txt")
    (WS / "logs" / f"{LB}-lab-1.log").write_text(
        f"tree 000000000000 uncommitted=0 | AD-61 part two tests, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started {LOCK_AT[:5]}:40 on {TODAY_ISO}\n"
        + body_after_first_line("r132m-lab-3.log", "4 passed") + "\n(rehearsal placeholder: the REAL pre-lock lab log of the scratch clone, tree line rewritten)\n", encoding="utf-8", newline="")
    (WS / "logs" / f"{LB}-mut-lab-1.log").write_text(
        "tree 000000000000 uncommitted=0 | mutations of part two of AD-61 (q132_mutate.py, scratch copies only), started 00:00:00 on 2000-01-01\n"
        + body_after_first_line("r132m-mut-prelock-4.log", "RESULT: 3 of 3 mutations killed; controls that stayed green: 2 of 2", finished="RESULT: 3 of 3 mutations killed; controls that stayed green: 2 of 2") + "\nexit=0\n"
        "(rehearsal placeholder: the REAL pre-lock driver log on the scratch clone, tree line rewritten)\n", encoding="utf-8", newline="")
    (WS / "logs" / f"{LB}-default-1.log").write_text(
        "tree 000000000000 uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started 00:00:00 on 2000-01-01\n"
        + body_after_first_line("r132m-default-prelock-2.log", "803 passed, 526 skipped, 43 subtests passed")
        + "(rehearsal placeholder: the REAL pre-lock default suite of the scratch clone, same tree content, tree line rewritten)\n", encoding="utf-8", newline="")
    out.append("phase placeholders written (lab, mutations, default suite): REAL pre-lock bodies, first lines to rewrite with --default-tree")
out.append(f"r132-rec-w ready under {WS} (clone {CLONE}, shape {'no-item' if NOITEM else 'item'})")
print("\n".join(out))
