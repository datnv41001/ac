"""Run 115: build the temporary W of the rehearsal (tmp/r115-w): the tools the closing script imports or names, copies of the public
logs it reads, a masked lock copy with a fictitious start after the release of run 114, the two model files, the evidence files, the
backup head and a fictitious lock file for the guard. Nothing of the real lab, lock or token is read.
Usage: r115_rehearse_setup.py <W> [fictitious start HH:MM:SS]"""
import shutil
import sys
import time
from pathlib import Path

W = Path(sys.argv[1])
T, L, R = W / "tmp", W / "logs", W / "tmp" / "r115-w"
assert "r115-w" in str(R)
for sub in ("tmp", "logs", "evidence/AD-60", "evidence/AD-59", "backup", "lab"):
    (R / sub).mkdir(parents=True, exist_ok=True)
TOOLS = ["run_close.py", "run_docs_lib.py", "r42_wrap_generic.py", "r72_guard.py", "doc_shape_check.py", "release_text.py", "run_release.py", "r115.py", "r115_messages.py", "r115_review_facts.py",
         "r115-ledger-read.txt", "r115-ledger-w.txt", "r115-ad59-inventory.txt", "r115-agent-meta.json", "r115-remarks.json", "r115-verify.json", "r115-inv-agent-meta.json", "r115-facts-agent-meta.json"]
copied = []
for name in TOOLS:
    if (T / name).exists():
        shutil.copy2(T / name, R / "tmp" / name)
        copied.append(name)
LOGS = ["AD-60u-release.log", "run-tally.log", "run-tally.folded"]
for name in LOGS:
    shutil.copy2(L / name, R / "logs" / name)
shutil.copy2(L / "AD-60u-automation.log", R / "logs" / "AD-59a-automation.log")  # its mtime is the «checked» time of the rehearsal
started = time.strftime("%Y-%m-%dT%H:%M:%S")
if len(sys.argv) > 2:
    started = f"{time.strftime('%Y-%m-%d')}T{sys.argv[2]}"
FAKE = "a1b2c3d4e5f60718293a4b5c6d7e8f90"  # a fictitious hex string for the rehearsal lock only (the guard's token pattern needs hex); it is not a token of any run
MASK = "item=AD-59\nstarted=" + started + "\ntoken=<masked 43 chars>\n"
(R / "logs" / "AD-59a-lock.txt").write_text(MASK, encoding="utf-8", newline="\n")
(R / "lab" / "RUN.lock").write_text(f"item=AD-59\nstarted={started}\ntoken={FAKE}\n", encoding="utf-8", newline="\n")
(R / "logs" / "AD-59a-run-begin.out").write_text(f"item=AD-59\nstarted={started}\ntoken={FAKE}\nexit 0\n", encoding="utf-8", newline="\n")
for role in ("before", "after"):
    (R / "logs" / f"AD-59a-model-{role}.txt").write_text(f"model calls {role}: 0 (rehearsal file)\n", encoding="utf-8", newline="\n")
for name in ("review13-facts.json", "review14-facts.json", "closing-facts-113.json", "closing-facts-114.json"):
    if (W / "evidence" / "AD-60" / name).exists():
        shutil.copy2(W / "evidence" / "AD-60" / name, R / "evidence" / "AD-60" / name)
shutil.copy2(W / "backup" / "HEAD.txt", R / "backup" / "HEAD.txt")
print(f"rehearsal W ready at {R} | tools {len(copied)} of {len(TOOLS)} (missing: {[n for n in TOOLS if n not in copied]}) | logs {len(list((R / 'logs').iterdir()))} | "
      f"evidence {len(list((R / 'evidence' / 'AD-60').iterdir()))} | fictitious lock start {started} | now {time.strftime('%H:%M:%S')}")
