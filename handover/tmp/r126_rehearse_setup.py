"""Run 126: build the temporary workspace `$W/tmp/r126-agent-w` for the records rehearsal (a fresh copy every time; nothing
outside it and the given clone is touched). It copies the tools the closing script imports and every r126 tool of the records
agent (byte-identical, hashes printed; the main session's r126_doc.sh / r126m_doccheck.py / r126_item_message.py are run from
the REAL $W/tmp by the rehearsal commands and are only hashed as inputs), the public logs the closing reads (the release log
of run 125, the run tally with its folded marker), the reader report and the usage record of run 126's agents, and writes
FICTITIOUS logs for this run: a masked lock copy with a fictitious start ten minutes before the rehearsal (after the release
of run 125 at 23:27:29), a run-begin with a fictitious token, the model measures (`before: 0`, `after: 0`), the automation log
COPIED from the real logs/AD-59k-automation.log of run 125, and the runtime check placeholders copied from the real
logs/AD-59k-fpcheck-head.out (and, for the committed check, logs/AD-59k-fp-check-committed.out — the name
AD-59k-fpcheck-committed.out named by the brief does not exist in run 125's logs; same fingerprint, both placeholders are
overwritten by the REAL checks of the rehearsal clone in part A and in the item-commit step). The doccheck logs, the dry logs
and the write log come from the REAL rehearsal steps. A documentation run runs no suite: no lab, sqlite, default, ruff or
mutation placeholder is written. Usage: r126_rehearse_setup.py <W> <clone>"""
import hashlib
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

W, CLONE = Path(sys.argv[1]), Path(sys.argv[2])
SRC, LOGS = W / "tmp", W / "logs"
WS = W / "tmp" / "r126-agent-w"
PREV = "44506d8"
LB = "AD-59l"


def git(*args):
    return subprocess.run(["git", "-C", str(CLONE), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


out = []
if WS.exists():
    shutil.rmtree(WS)
for sub in ("logs", "backup", "evidence/AD-59", "tmp", "lab"):
    (WS / sub).mkdir(parents=True, exist_ok=True)

# 1. the tools, byte-identical (run_close imports its sibling run_docs_lib)
TOOLS = ["run_close.py", "run_docs_lib.py", "r126.py", "r126_messages.py", "r126_spotcheck.py", "r126_evidence.py",
         "r126_title.py", "r126_previewdiff.py", "r126_a.sh", "r126_c.sh"]
for name in TOOLS:
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    assert sha(SRC / name) == sha(WS / "tmp" / name), name
    out.append(f"tool copy {name}: sha256[:16] {sha(WS / 'tmp' / name)}")

# 2. the inputs the tools of this run read from <W>/tmp
for name in ("r126-texts.json", "r126-item-files.txt", "agent-126-read.txt", "r126m-usage-agents.json"):
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    assert sha(SRC / name) == sha(WS / "tmp" / name), name
    out.append(f"input copy {name}: sha256[:16] {sha(SRC / name)}")

# 3. the public logs the closing reads
shutil.copyfile(LOGS / "AD-59k-release.log", WS / "logs" / "AD-59k-release.log")
shutil.copyfile(LOGS / "run-tally.log", WS / "logs" / "run-tally.log")
shutil.copyfile(LOGS / "run-tally.folded", WS / "logs" / "run-tally.folded")
rel = (WS / "logs" / "AD-59k-release.log").read_text(encoding="utf-8")
found = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", rel)
assert found, "no release time in the copied release log"
RELEASE = found.group(1)
assert RELEASE == "23:27:29", RELEASE

# 4. the automation log COPIED from the real log of run 125; the runtime check placeholders (overwritten by the real checks)
assert (LOGS / "AD-59k-automation.log").exists(), "the real automation log of run 125 is missing"
shutil.copyfile(LOGS / "AD-59k-automation.log", WS / "logs" / f"{LB}-automation.log")
out.append("automation log: COPIED from the REAL logs/AD-59k-automation.log of run 125")
shutil.copyfile(LOGS / "AD-59k-fpcheck-head.out", WS / "logs" / f"{LB}-fpcheck-head.out")
COMMITTED_SRC = LOGS / "AD-59k-fpcheck-committed.out"
if not COMMITTED_SRC.exists():
    COMMITTED_SRC = LOGS / "AD-59k-fp-check-committed.out"  # the brief's name does not exist in run 125's logs; same fingerprint
    out.append("fpcheck-committed placeholder: the brief's AD-59k-fpcheck-committed.out does not exist; copied AD-59k-fp-check-committed.out (same fingerprint)")
shutil.copyfile(COMMITTED_SRC, WS / "logs" / f"{LB}-fpcheck-committed.out")
for name in (f"{LB}-fpcheck-head.out", f"{LB}-fpcheck-committed.out"):
    assert "RESULT: APPROVED" in (WS / "logs" / name).read_text(encoding="utf-8", errors="replace"), name
out.append("runtime check placeholders copied (part A and the item-commit step overwrite them with the REAL checks of the clone)")

# 5. the fictitious logs of this run: the lock ten minutes ago on TODAY, after the release of run 125
NOW = datetime.now()
LOCK_S = max(int((NOW - timedelta(minutes=10)).timestamp()), 0)
LOCK_DT = datetime.fromtimestamp(LOCK_S)
LOCKDAY, LOCK_AT = LOCK_DT.strftime("%Y-%m-%d"), LOCK_DT.strftime("%H:%M:%S")
y, m_, d = map(int, LOCKDAY.split("-"))
gap = int((LOCK_DT - datetime(y, m_, d, *map(int, RELEASE.split(":")))).total_seconds() // 60)
if not 0 <= gap <= 600:  # past midnight: the release of run 125 was the day before
    gap = int((LOCK_DT - (datetime(y, m_, d, *map(int, RELEASE.split(":"))) - timedelta(days=1))).total_seconds() // 60)
assert 0 < gap <= 600, gap
TOKEN = hashlib.sha256(b"r126 rehearsal: fictitious lock token, not a token of any run").hexdigest()[:32]
(WS / "logs" / f"{LB}-lock.txt").write_text(f"item=AD-59\nstarted={LOCKDAY}T{LOCK_AT}\ntoken=<masked {len(TOKEN)} chars>\n", encoding="utf-8", newline="\n")
(WS / "logs" / f"{LB}-run-begin.out").write_text(f"run lock: item=AD-59\nstarted={LOCKDAY}T{LOCK_AT}\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "lab" / "RUN.lock").write_text(f"run lock: item=AD-59 started={LOCKDAY}T{LOCK_AT} age=0 minutes\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "backup" / "HEAD.txt").write_text(git("rev-parse", PREV) + "\n", encoding="utf-8", newline="\n")
assert (WS / "backup" / "HEAD.txt").read_text(encoding="utf-8").startswith(PREV)
(WS / "logs" / f"{LB}-model-before.txt").write_text("model calls before: 0 (rehearsal placeholder: the real run measures with r116_model.py, which lists Docker containers)\n", encoding="utf-8", newline="\n")
(WS / "logs" / f"{LB}-model-after.txt").write_text("model calls after: 0 (rehearsal placeholder: the real run measures with r116_model.py, which lists Docker containers)\n", encoding="utf-8", newline="\n")
for name in (f"{LB}-doccheck-working.out", f"{LB}-doccheck-committed.out"):
    assert not (WS / "logs" / name).exists(), name
out.append(f"fictitious run-begin token (32 hex, not a token of any run) {TOKEN}")
out.append(f"lock of this run: item=AD-59 started {LOCKDAY}T{LOCK_AT} (release of run 125 at {RELEASE}: gap {gap} minutes)")
out.append("model logs: placeholders `before: 0` / `after: 0`; no suite/mutation/migrate placeholder: a documentation run runs no suite")
out.append("doccheck logs, dry logs, write log, dupecheck, shape, guard come from the REAL rehearsal steps")
print("\n".join(out))
print(f"r126-agent-w ready under {WS} (documents: CURRENT from tmp/r126-clone via the main session's r126_doc.sh)")
