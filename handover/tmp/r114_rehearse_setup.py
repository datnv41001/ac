"""Run 114: build the temporary W of the rehearsal (tmp/r114-w): the tools the closing script imports or names, copies of the logs it
reads, a masked lock copy with a fictitious start after the release of run 113, the two model files, the evidence files, the backup
head and a fictitious lock file for the guard. Nothing of the real lab, lock or token is read except the public logs.
Usage: r114_rehearse_setup.py <W>"""
import shutil
import sys
import time
from pathlib import Path

W = Path(sys.argv[1])
T, L, R = W / "tmp", W / "logs", W / "tmp" / "r114-w"
assert "r114-w" in str(R)
for sub in ("tmp", "logs", "evidence/AD-60", "backup", "lab"):
    (R / sub).mkdir(parents=True, exist_ok=True)
TOOLS = ["run_close.py", "run_docs_lib.py", "r42_wrap_generic.py", "r72_guard.py", "doc_shape_check.py", "release_text.py", "run_release.py", "r114.py", "r114_prewrite.py", "r114_messages.py",
         "r107.py", "r90.py", "r82.py", "r76.py", "r79.py", "r86.py", "r112.py", "r113.py", "r114-agent-meta.json", "r114-agent-meta-first.json", "r114-helper-meta.json", "r114-remarks.json",
         "r114-ledger-read.txt", "r114-ledger-w.txt"]
for name in TOOLS:
    if (T / name).exists():
        shutil.copy2(T / name, R / "tmp" / name)
shutil.copy2(T / "r114-doc-patch.out", R / "tmp" / "r114-patch-write.out")
LOGS = ["AD-60t-release.log", "AD-60t-pg-full-1.log", "AD-60t-journeys-lab-1.log", "AD-60b-lab-4.log", "AD-60c-lab-final.log", "AD-60d-lab-final.log", "AD-60e-lab-final.log", "AD-60f-lab-final.log", "AD-60p-lab-2.log",
        "AD-60b-mutate.log", "AD-60c-mutate.log", "AD-60d-mutate.log", "AD-60e-mutations.log", "AD-60f-mutations.log", "AD-60p-mutations.log", "AD-60t-automation.log", "run-tally.log", "run-tally.folded"]
for name in LOGS:
    shutil.copy2(L / name, R / "logs" / name)
shutil.copy2(R / "logs" / "AD-60t-automation.log", R / "logs" / "AD-60u-automation.log")  # its mtime is the «checked» time of the rehearsal
started = sys.argv[2] if len(sys.argv) > 2 else "2026-12-15T16:05:00"
mask = f"item=AD-60\nstarted={started}\ntoken=<masked 43 chars>\n"
FAKE = "a1b2c3d4e5f60718293a4b5c6d7e8f90"  # a fictitious hex string for the rehearsal lock only (the guard's token pattern needs hex); it is not a token of any run
(R / "logs" / "AD-60u-lock.txt").write_text(f"item=AD-60\nstarted={started}\ntoken=<masked 43 chars>\n", encoding="utf-8", newline="\n")
(R / "lab" / "RUN.lock").write_text(f"item=AD-60\nstarted={started}\ntoken={FAKE}\n", encoding="utf-8", newline="\n")
(R / "logs" / "AD-60u-run-begin.out").write_text(f"item=AD-60\nstarted={started}\ntoken={FAKE}\nexit 0\n", encoding="utf-8", newline="\n")
for role in ("before", "after"):
    (R / "logs" / f"AD-60u-model-{role}.txt").write_text(f"model calls {role}: 0 (rehearsal file)\n", encoding="utf-8", newline="\n")
for run in (92, 93, 94, 95, 96, 97, 100, 101, 102, 105, 106, 108, 109, 110, 111, 112, 113):
    shutil.copy2(W / "evidence" / "AD-60" / f"closing-facts-{run}.json", R / "evidence" / "AD-60" / f"closing-facts-{run}.json")
shutil.copy2(T / "r114-doc-after.out", R / "evidence" / "AD-60" / "doccheck-114.txt")
shutil.copy2(W / "backup" / "HEAD.txt", R / "backup" / "HEAD.txt")
print(f"rehearsal W ready at {R} | tools {len(list((R / 'tmp').iterdir()))} | logs {len(list((R / 'logs').iterdir()))} | evidence {len(list((R / 'evidence' / 'AD-60').iterdir()))} | fictitious lock start {started} | now {time.strftime('%H:%M:%S')}")
