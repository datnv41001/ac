# GENERATED FILE — do not edit: tmp/r130m_gen_own.py regenerates it from the records agent's setup tool (name substitution only).
"""Run 130 (records agent): build the rehearsal material — the temporary workspace `$W/tmp/r130m-own-w` for one clone — with the
tools and inputs of the records agent, copies of the public logs the closing reads, the labels of run 129, a MASKED lock
copy with a fictitious start and a fictitious lab lock (the token in it is a rehearsal-only hex string, never a token of
any run; the guard's token shape needs hex), model placeholders (the rehearsal never measures the model), and the backup
pointer at the clone's HEAD (7dbd3be). Nothing outside the workspace is touched; the real repo, evidence and logs are only
READ. No *run-begin* file is created or read anywhere.
Usage: r130_rehearse_setup.py <W> <clone> [fictitious start HH:MM:SS]"""
import hashlib
import shutil
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

W, CLONE = Path(sys.argv[1]), Path(sys.argv[2])
SRC, LOGS = W / "tmp", W / "logs"
WS = W / "tmp" / "r130m-own-w"
PREV_RELEASE = "08:28:52"  # RELEASE of run 129, read from evidence/AD-59/labels-129.txt by the closing; here only for the fictitious gap


def git(*args):
    return subprocess.run(["git", "-C", str(CLONE), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


out = []
for base in (WS,):
    if base.exists():
        shutil.rmtree(base)
for sub in ("logs", "backup", "evidence/AD-61", "evidence/AD-59", "tmp", "lab"):
    (WS / sub).mkdir(parents=True, exist_ok=True)
# 1. the tools and inputs of the records agent, byte-identical (run_close imports its sibling run_docs_lib)
TOOLS = ["run_close.py", "run_docs_lib.py", "r130.py", "r130_sheet.py", "r130_messages.py", "r130_spotcheck.py", "r130_evidence.py",
         "r130_previewdiff.py", "r130_a.sh", "r130_c.sh", "r72_guard.py", "r117_dupecheck.py", "doc_shape_check.py", "release_text.py"]
for name in TOOLS:
    assert (SRC / name).exists(), f"tool missing: {name}"
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    assert sha(SRC / name) == sha(WS / "tmp" / name), name
    out.append(f"tool copy {name}: sha256[:16] {sha(WS / 'tmp' / name)}")
INPUTS = ["agent-130-read.txt", "agent-130-facts.txt", "r130m-usage-agents.json"]
for name in INPUTS:
    assert (SRC / name).exists(), f"input missing: {name}"
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    out.append(f"input copy {name}: sha256[:16] {sha(SRC / name)}")
for name in ("labels-129.txt",):
    assert (W / "evidence" / "AD-59" / name).exists(), name
    shutil.copyfile(W / "evidence" / "AD-59" / name, WS / "evidence" / "AD-59" / name)
    out.append(f"evidence copy AD-59/{name}")
# 2. the public logs the closing reads
for name in ("run-tally.log", "run-tally.folded"):
    shutil.copyfile(LOGS / name, WS / "logs" / name)
    out.append(f"log copy {name}")
shutil.copyfile(LOGS / "AD-59o-automation.log", WS / "logs" / "AD-61a-automation.log")
out.append("automation log of this run: COPIED from the REAL logs/AD-59o-automation.log of run 129 as the rehearsal stand-in (part A skips the automation check)")
# 3. the fictitious masked lock, the model placeholders and the workspace backup pointer at the clone's HEAD
NOW = datetime.now()
LOCK_S = max(int((NOW - timedelta(minutes=10)).timestamp()), 0)
LOCK_DT = datetime.fromtimestamp(LOCK_S)
if len(sys.argv) > 3:
    LOCK_DT = datetime.combine(NOW.date(), datetime.strptime(sys.argv[3], "%H:%M:%S").time())
LOCKDAY, LOCK_AT = LOCK_DT.strftime("%Y-%m-%d"), LOCK_DT.strftime("%H:%M:%S")
TOKEN = hashlib.sha256(b"r130 records rehearsal: fictitious lock token, not a token of any run").hexdigest()[:32]
gap = int((LOCK_DT - (datetime(int(LOCKDAY[:4]), int(LOCKDAY[5:7]), int(LOCKDAY[8:10]), *map(int, PREV_RELEASE.split(":"))))).total_seconds() // 60)
if not 0 <= gap <= 600:
    gap = int((LOCK_DT - (datetime(int(LOCKDAY[:4]), int(LOCKDAY[5:7]), int(LOCKDAY[8:10]), *map(int, PREV_RELEASE.split(":"))) - timedelta(days=1))).total_seconds() // 60)
assert 0 <= gap <= 600, gap
(WS / "logs" / "AD-61a-lock.txt").write_text(f"item=AD-61\nstarted={LOCKDAY}T{LOCK_AT}\ntoken=<masked {len(TOKEN)} chars>\n", encoding="utf-8", newline="\n")
(WS / "lab" / "RUN.lock").write_text(f"run lock: item=AD-61 started={LOCKDAY}T{LOCK_AT} age=0 minutes (REHEARSAL: token is fictitious, never a token of any run)\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "backup" / "HEAD.txt").write_text(git("rev-parse", "HEAD") + "\n", encoding="utf-8", newline="\n")
for role in ("before", "after"):
    (WS / "logs" / f"AD-61a-model-{role}.txt").write_text(f"model calls {role}: 0 (rehearsal placeholder: the real run measures with r116_model.py, which lists Docker containers)\n", encoding="utf-8", newline="\n")
out.append(f"fictitious lock {LOCKDAY}T{LOCK_AT} (release of run 129 at {PREV_RELEASE}: gap {gap} minutes); backup/HEAD.txt = {git('rev-parse', 'HEAD')[:7]}")
# 4. the fpcheck log is NOT written here: part A runs the REAL runtime-lock check on the clone (rehearsal included)
print("\n".join(out))
print(f"r130m-own-w ready under {WS}")
