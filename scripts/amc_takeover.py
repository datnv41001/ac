"""Read the V2.0 handoff from this checkout, offline, without opening a lab or printing URLs."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PROMPT = "docs/AMC-MASTER-PROMPT-V2.0.md"
LEDGER = "docs/AMC-AUTO-DEV-LEDGER.md"
DIGEST = "b100275f63aeca3512e6b09c48f760cea25b381e5c73d4da6856d44285ab9041"
REQUIRED = (
    PROMPT, LEDGER, "docs/AMC-AUTO-DEV-INSTRUCTIONS.md", "docs/AMC-MASTER-INSTRUCTIONS.md",
    "docs/AMC-AUTO-DEV-ARCHIVE.md", "AGENTS.md", "HANDOFF.md", "README.md", "docs/KNOWLEDGE_MAP.md",
    "docs/AMC-START-ON-ANOTHER-MACHINE.md", ".codex/INITIAL_REVIEW_PROMPT.md",
)


def read_package(root):
    for name in REQUIRED:
        path = root / name
        if not path.is_file() or not path.resolve().is_relative_to(root.resolve()):
            raise ValueError(f"Missing or external file: {name}")
        if "ARCHIVE" not in name and "V2.0" not in path.read_text(encoding="utf8"):
            raise ValueError(f"Missing V2.0 marker: {name}")
    # Universal newlines let the same tracked content work on CRLF and LF checkouts.
    prompt = (root / PROMPT).read_text(encoding="utf8")
    if hashlib.sha256(prompt.encode()).hexdigest() != DIGEST:
        raise ValueError("Unexpected owner prompt")
    ledger = (root / LEDGER).read_text(encoding="utf8")
    prefix, sep, rest = ledger.partition("\n## 0. ")
    hot, end, _ = rest.partition("\n## 1. ")
    flags = re.findall(r"^\*\*Trạng thái lịch: (ĐANG CHẠY|YÊU CẦU DỪNG)\.\*\*", prefix, re.M)
    items = re.findall(r"^\| Việc kế \| ([^|\n]+) \|$", hot, re.M)
    if not sep or not end or len(items) != 1 or not items[0].strip() or len(flags) != 1:
        raise ValueError("Missing or ambiguous checkpoint or schedule flag")
    return {"version": "V2.0", "prompt_sha256_lf": DIGEST, "next": items[0], "stop": flags[0] == "YÊU CẦU DỪNG"}


def git(*args):
    return subprocess.check_output(
        ["git", "--no-optional-locks", *args], cwd=ROOT, stderr=subprocess.DEVNULL
    ).decode("utf8", "replace").strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expect", required=True, help="Full HEAD from a trusted handoff")
    args = parser.parse_args()
    try:
        if not re.fullmatch(r"[0-9a-fA-F]{40}", args.expect) or git("rev-parse", "HEAD") != args.expect.lower():
            raise ValueError("Unexpected HEAD")
        if Path(git("rev-parse", "--show-toplevel")).resolve() != ROOT:
            raise ValueError("Wrong repository root")
        info = read_package(ROOT)
        info.update(head=args.expect.lower(), branch=git("branch", "--show-current"),
                    dirty=bool(git("status", "--porcelain", "--untracked-files=normal")),
                    python=sys.version.split()[0], mode="READ_ONLY", remote="UNVERIFIED", scheduler="UNVERIFIED")
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return 3 if info["stop"] or info["dirty"] or info["branch"] != "main" else 0
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        print("BLOCKED:", str(exc) if isinstance(exc, ValueError) else "Git or file check failed", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
