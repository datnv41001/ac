"""Keep a verified copy of the local main branch outside the repository, so one folder is not the only copy.

Usage, from the repository root, with the pinned interpreter:
  python scripts/auto_backup.py --folder <folder outside the repository>

Writes <folder>/amc-main.bundle with `git bundle create` only when main moved since the last copy, verifies
the bundle, and records the commit in <folder>/HEAD.txt. Nothing leaves this machine and nothing is pushed.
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
    subprocess.run(["git", "bundle", "create", str(staged), "main"], cwd=ROOT, check=True, capture_output=True)
    subprocess.run(["git", "bundle", "verify", str(staged)], cwd=ROOT, check=True, capture_output=True)
    staged.replace(target / BUNDLE)
    (target / "HEAD.txt").write_text(head + "\n", encoding="utf-8", newline="\n")
    print("backup holds", head)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--folder", required=True, help="directory that receives the bundle, outside the repository")
    args = parser.parse_args()
    try:
        return backup(args.folder)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        detail = str(exc) if isinstance(exc, (ValueError, OSError)) else f"Command failed: {' '.join(exc.cmd)}\n{exc.stderr}"
        print(detail, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
