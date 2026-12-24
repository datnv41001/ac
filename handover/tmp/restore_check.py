"""Restore the backup bundle into a scratch folder and check that a new reader could take over from it.

Usage: restore_check.py <work folder W> <pinned interpreter>
Writes evidence/AD-33/restore-receipt.json under W and removes the scratch clone afterwards.
"""

import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

WORK = Path(sys.argv[1]).resolve()
REPO = WORK / "main"
BUNDLE = WORK / "backup" / "amc-main.bundle"
SCRATCH = WORK / "tmp" / "restore-check"
DOCS = [
    "docs/AMC-AUTO-DEV-LEDGER.md",
    "docs/AMC-AUTO-DEV-ARCHIVE.md",
    "docs/AMC-AUTO-DEV-INSTRUCTIONS.md",
    "docs/AMC-MASTER-INSTRUCTIONS.md",
    "HANDOFF.md",
    "AGENTS.md",
]


def git(folder, *args):
    done = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, encoding="utf-8")
    return done.returncode, done.stdout.strip(), done.stderr.strip()


def remove(folder):
    # Git marks its object files read-only on Windows; clear the bit so the scratch clone can go.
    def writable(function, path, excinfo):
        os.chmod(path, stat.S_IWRITE)
        function(path)

    shutil.rmtree(folder, onexc=writable)


receipt = {"bundle": BUNDLE.name, "recorded_head": (WORK / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()}
if SCRATCH.exists():
    remove(SCRATCH)
SCRATCH.mkdir(parents=True)
code, out, err = git(SCRATCH, "clone", "--quiet", str(BUNDLE), str(SCRATCH / "restored"))
receipt["clone_exit"] = code
if code != 0:
    receipt["clone_error"] = err[-400:]
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    sys.exit(1)
restored = SCRATCH / "restored"
receipt["restored_head"] = git(restored, "rev-parse", "HEAD")[1]
receipt["restored_branches"] = git(restored, "branch", "--format=%(refname:short)")[1].split()
receipt["restored_commits"] = int(git(restored, "rev-list", "--count", "HEAD")[1])
receipt["source_commits"] = int(git(REPO, "rev-list", "--count", "main")[1])
fsck = git(restored, "fsck", "--no-progress")
receipt["fsck_exit"] = fsck[0]
receipt["fsck_findings"] = fsck[1].splitlines()[:5]
receipt["restored_tree_clean"] = git(restored, "status", "--porcelain")[1] == ""
receipt["documents_equal"] = {
    doc: git(restored, "rev-parse", f"HEAD:{doc}")[1] == git(REPO, "rev-parse", f"main:{doc}")[1] and (restored / doc).exists()
    for doc in DOCS
}
check = subprocess.run(
    [sys.argv[2], "-X", "utf8", str(WORK / "tmp" / "automation_check.py"),
     "C:/Users/PC/.zcode/v2/tasks-index.sqlite", str(restored / "docs" / "AMC-AUTO-DEV-INSTRUCTIONS.md"),
     "automation-f9c20095-e65b-4316-b0b4-5ddb11318ba1"],
    capture_output=True, text=True, encoding="utf-8",
)
receipt["restored_prompt_copy_matches_schedule"] = check.stdout.strip().splitlines()[-1] == "IDENTICAL"
links = subprocess.run(
    [sys.argv[2], "-X", "utf8", str(WORK / "tmp" / "linkcheck.py"), ".", *DOCS[:4]],
    cwd=restored, capture_output=True, text=True, encoding="utf-8",
)
receipt["restored_links"] = links.stdout.strip().splitlines()
remove(SCRATCH)
receipt["scratch_removed"] = not SCRATCH.exists()
receipt["result"] = (
    "RESTORED"
    if receipt["recorded_head"] == receipt["restored_head"] == git(REPO, "rev-parse", "main")[1]
    and receipt["restored_commits"] == receipt["source_commits"]
    and receipt["fsck_exit"] == 0 and not receipt["fsck_findings"]
    and receipt["restored_branches"] == ["main"]
    and receipt["restored_tree_clean"]
    and all(receipt["documents_equal"].values())
    and receipt["restored_prompt_copy_matches_schedule"]
    else "DIFFERENT"
)
target = WORK / "evidence" / "AD-33" / "restore-receipt.json"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print(json.dumps(receipt, ensure_ascii=False, indent=2))
