"""Evidence of run 78 without the bulk of the logs: the pre-lock checks, the baseline check, the lock, the journey of the webhook
page (red before the page, every attempt, the committed tree), ruff, the runtime lock, the default suite, the closing (the dry
runs, the reading of the preview and its fixes, the real write, the guard), the release, the token scan, the time labels and the
read-back spot check (each failed attempt keeps its own log). Anything that looks like a DSN, a token, a password, a UUID or a
long hex value other than the recorded fingerprints and commit hashes is redacted before writing.
Usage: r78_lines.py <W> <out>"""
import re
import sys
from pathlib import Path

W, out = Path(sys.argv[1]), Path(sys.argv[2])
keep = []


def lines(name):
    path = W / "logs" / name
    return path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").split("\n") if path.exists() else []


def verdicts(name):
    picked = [line.strip()[:230] for line in lines(name) if re.search(r"\d+ (passed|failed|error)(?:, \d+ \w+)* in [\d.]+s", line)]
    return [f"{name}: " + " | ".join(picked[-1:])]


def verdict_without_time(name):
    return [f"{name}: " + " | ".join(line.strip()[:120] for line in lines(name) if re.search(r"^\d+ (passed|failed) in ", line))]


keep += ["PRE-LOCK CHECKS (read-only), THEN THE LOCK"]
keep += ["AD-56c-prelock.log:"] + [line[:200] for line in lines("AD-56c-prelock.log") if line.strip() and "stored chars" not in line and "copy chars" not in line and "python process" not in line]
keep += ["AD-56c-baseline.log:"] + [line[:200] for line in lines("AD-56c-baseline.log") if line.strip()]
keep += ["AD-56c-lock.txt: " + next((line[:200] for line in lines("AD-56c-lock.txt") if line.startswith("run lock")), "")]
for name in ("AD-56c-model-before.txt", "AD-56c-model-after.txt"):
    keep += [name + ": " + " | ".join(line.strip()[:90] for line in lines(name) if "model calls" in line)]
keep += ["", "THE JOURNEY OF THE WEBHOOK PAGE tests/browser_webhooks.py: RED BEFORE THE PAGE, THEN EVERY ATTEMPT"]
keep += ["AD-56c-journey-red.log: " + next((line.strip()[:160] for line in lines("AD-56c-journey-red.log") if "waiting for locator" in line), "")]
for name in ("AD-56c-journey-red.log", "AD-56c-journey-attempt1.log", "AD-56c-journey-attempt2.log", "AD-56c-journey-attempt3.log", "AD-56c-journey-worktree.log", "AD-56c-journey-worktree-2.log"):
    keep += verdict_without_time(name)
keep += ["what the journey runs showed: red on a tree without the page (the heading of the page is not found); attempt 1 red on two tests and attempt 2 red on one, all on bugs of the test itself (the sign-in opened the workspace of the invited member's own agency instead of the agency that invited them; the first sign-in of a cold server and browser needs more than five seconds; the app keeps no session across a reload, so the owner signs in anew); "
         "attempt 3 green: 2 passed; two more green runs on the uncommitted tree, the second after the layout fix found by looking at the pictures"]
keep += ["", "THE COMMITTED TREE 9fa285f: THE WEBHOOK JOURNEY WITH THE PICTURES, AND THE JOURNEY OF THE BRIEF PAGE AS A CHECK OF THE SHARED SHELL"]
keep += ["AD-56c-journeys-committed.log:"] + [line[:200] for line in lines("AD-56c-journeys-committed.log") if re.search(r"^(tree|started|ended|FAILED|ERROR|pytest exit)", line)]
keep += verdicts("AD-56c-journeys-committed.log")
keep += ["pictures in evidence/AD-56/browser-committed: " + ", ".join(sorted(p.name for p in (W / "evidence" / "AD-56" / "browser-committed").glob("*.png")))]
keep += ["", "RUFF AND THE RUNTIME LOCK"]
keep += ["AD-56c-ruff.log, AD-56c-ruff-2.log, AD-56c-ruff-3.log: " + " | ".join(next((line.strip()[:80] for line in lines(name) if "checks" in line or "Found" in line), "") for name in ("AD-56c-ruff.log", "AD-56c-ruff-2.log", "AD-56c-ruff-3.log"))]
keep += ["AD-56c-lock-check-before.log: " + " | ".join(line.strip()[:120] for line in lines("AD-56c-lock-check-before.log") if "RESULT" in line) + " (files under app/static are not part of the fingerprint, so nothing was appended)"]
keep += ["", "THE DEFAULT SUITE ON THE COMMITTED TREE (the item commit 9fa285f was made before the suite started)"]
keep += ["AD-56c-default.log:"] + [line[:260] for line in lines("AD-56c-default.log") if re.search(r"^(tree|started|ended|FAILED|ERROR|pytest exit)|\d+ (passed|failed).* in \d", line)]
keep += ["", "CLOSING"]
keep += ["AD-56c-close-dry1.log: " + next((line.strip()[:200] for line in lines("AD-56c-close-dry1.log") if "FileNotFoundError" in line), "")]
keep += ["AD-56c-close-dry2.log: " + " | ".join(line.strip()[:160] for line in lines("AD-56c-close-dry2.log") if "problems" in line)]
keep += ["AD-56c-close-dry3.log: " + " | ".join(line.strip()[:160] for line in lines("AD-56c-close-dry3.log") if "problems" in line)]
keep += ["AD-56c-fixcheck.txt: " + " | ".join(line.strip()[:230] for line in lines("AD-56c-fixcheck.txt") if line.startswith("PROVED"))]
keep += ["AD-56c-preview-delta.txt: " + " | ".join(line.strip()[:200] for line in lines("AD-56c-preview-delta.txt") if "differ with the time label" in line or "AssertionError" in line)]
keep += ["what happened, in order: the first dry run stopped on a missing file (the model counter is written after the work); the second had 0 problems, and the whole preview was read as an old/new diff of every edited row: five places were made right (the journey ran on SQLite only and says so; the model scripts named for the closing run; the wording about 513 lines in 6 files; the wording about the 477 wrapped lines; a claim about the browser's confirmation dialog that was never measured); "
         "the third dry run had 0 problems and was proved to differ from the second only by those five fixes and the time label (the first proof stopped on its own wrap artefact, the second read the raw preview); then the real write, the shape check and the guard passed"]
keep += ["AD-56c-guard.log: " + " | ".join(line.strip()[:200] for line in lines("AD-56c-guard.log") if line.strip() and "token=" not in line)]
keep += ["AD-56c-shape.log: " + " | ".join(line.strip()[:200] for line in lines("AD-56c-shape.log") if "unterminated" in line or "new A row" in line)]
keep += ["", "RELEASE WITH THE RUN'S OWN TOKEN, TOKEN SCAN, TIME LABELS"]
keep += ["AD-56c-release.log:"] + [line[:200] for line in lines("AD-56c-release.log") if re.search(r"^(xác nhận lúc|git rev-parse HEAD|backup/HEAD|trùng khít|cây sạch|backup holds|khóa trước khi nhả|--- tiến trình|nhả khóa|run-status sau|tệp lab/)", line)]
keep += ["AD-56c-token-scan.log:"] + [line[:200] for line in lines("AD-56c-token-scan.log") if line.strip()]
keep += ["AD-56c-labels.txt:"] + [line for line in lines("AD-56c-labels.txt") if line.strip()]
keep += ["", "READ-BACK SPOT CHECK FROM THE COMMITTED FILES (the first two runs failed on a needle of the check itself: the measurement row writes the fingerprint without code marks)"]
for name in ("AD-56c-spotcheck-1.log", "AD-56c-spotcheck-2.log", "AD-56c-spotcheck-3.log", "AD-56c-spotcheck.log"):
    if (W / "logs" / name).exists():
        keep += [name + ": " + " | ".join(line[:200] for line in lines(name) if line.startswith(("FAILED", "RESULT", "KeyError", "ValueError", "AssertionError")))]
keep += [f"AD-56c-spotcheck.log ok lines: {sum(1 for line in lines('AD-56c-spotcheck.log') if line.startswith('ok | '))}"]
SECRET = re.compile(r"(postgres(ql)?://)[^\s/@]+@[^\s]*|token=[^\s]+|Bearer [A-Za-z0-9_.\-]+|\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")
KNOWN = ("17de091a", "3f627c5", "c483d65", "c0a29bb", "6818319", "be31773", "9fa285f", "b2528be", "93486ec4bc28", "e620d81979d2")


def keep_line(line):
    red = SECRET.sub(lambda m: m.group(1) + "<redacted>@" if m.group(1) else "<redacted>", line)
    red = re.sub(r"\b[0-9a-f]{32,}\b", lambda m: "<redacted>" if not m.group(0).startswith(KNOWN) else m.group(0), red)
    return re.sub(r"(password['\"]?: ['\"])[^'\"]+(['\"])", r"\1<redacted>\2", red).replace("AD-56c-run-begin.out", "<the log that holds the token>")


text = "\n".join(keep_line(line) for line in keep) + "\n"
assert "<redacted>@" not in text and "token=" not in text and "AD-56c-run-begin.out" not in text, (text.count("<redacted>"),)
out.write_text(text, encoding="utf-8")
print(f"{len(keep)} lines kept | {text.count('<redacted>')} redactions | {len(text)} chars")
