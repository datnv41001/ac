"""Keep a verified copy of the local main branch outside the repository, so one folder is not the only copy.

Usage, from the repository root, with the pinned interpreter:
  python scripts/auto_backup.py --folder <folder outside the repository>
  python scripts/auto_backup.py --folder <empty folder outside the repository> --restore-from <bundle>

Writes <folder>/amc-main.bundle with `git bundle create` only when main moved since the last copy, verifies
the bundle, and records the commit in <folder>/HEAD.txt. With --restore-from it clones that bundle into the
empty folder instead, as a drill for taking over from the copy. Nothing leaves this machine and nothing is pushed.
"""

import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = "amc-main.bundle"


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def head_of(folder):
    recorded = Path(folder) / "HEAD.txt"
    return recorded.read_text(encoding="utf-8").strip() if recorded.exists() else None


def backup(folder):
    target = Path(folder).resolve()
    if target.is_relative_to(ROOT):
        raise ValueError("Keep the backup outside the repository")
    head = git("rev-parse", "main")
    if head_of(target) == head and (target / BUNDLE).exists():
        print("backup already holds", head)
        return 0
    target.mkdir(parents=True, exist_ok=True)
    staged = target / (BUNDLE + ".tmp")
    staged.unlink(missing_ok=True)
    # Verify before replacing the earlier copy, so a failed run never removes the last good one.
    # HEAD goes in beside main, so a plain clone checks out main even where the reader's default branch is master.
    subprocess.run(["git", "bundle", "create", str(staged), "HEAD", "main"], cwd=ROOT, check=True, capture_output=True)
    subprocess.run(["git", "bundle", "verify", str(staged)], cwd=ROOT, check=True, capture_output=True)
    staged.replace(target / BUNDLE)
    (target / "HEAD.txt").write_text(head + "\n", encoding="utf-8", newline="\n")
    print("backup holds", head)
    return 0


def restore(bundle, folder):
    """Clone a bundle into an empty folder outside the repository and return the commit that main points to."""
    target = Path(folder).resolve()
    if target.is_relative_to(ROOT):
        raise ValueError("Restore outside the repository")
    if target.exists() and any(target.iterdir()):
        raise ValueError("Restore into an empty folder")
    subprocess.run(["git", "bundle", "verify", str(bundle)], cwd=ROOT, check=True, capture_output=True)
    subprocess.run(["git", "clone", "--quiet", "--branch", "main", str(bundle), str(target)], check=True, capture_output=True)
    head = subprocess.run(["git", "-C", str(target), "rev-parse", "main"], capture_output=True, text=True, check=True)
    return head.stdout.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--folder", required=True, help="directory that receives the bundle or the restored copy, outside the repository")
    parser.add_argument("--restore-from", help="clone this bundle into --folder, which must be empty, and print the commit main points to")
    args = parser.parse_args()
    try:
        if not args.restore_from:
            return backup(args.folder)
        print("restored main at", restore(args.restore_from, args.folder))
        return 0
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        detail = str(exc) if isinstance(exc, (ValueError, OSError)) else f"Command failed: {' '.join(exc.cmd)}\n{exc.stderr}"
        print(detail, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
