"""Run 98: copy evidence into $W/evidence/AD-60/ and write summary-lines-98.txt.
Never prints the run token: the token is read from the run-begin record only to assert that no copied text holds it.
Usage: r98_evidence.py <repo> <W>"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-60"
LABEL = "AD-60g"
F = json.loads((E / "closing-facts-98.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (E / "labels-98.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
begin = (W / "logs" / f"{LABEL}-run-begin.out").read_text(encoding="utf-8", errors="replace")
secret = re.search(r"token=(\S+)", begin).group(1)
assert len(secret) >= 12


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


copies = {
    "preview-98.txt": W / "tmp" / "r98_preview.txt", "lock-98.txt": W / "logs" / f"{LABEL}-lock.txt",
    "prelock-98.log": W / "logs" / f"{LABEL}-prelock.log", "release-98.txt": W / "tmp" / "r98-release.txt",
    "shape-records-98.log": W / "logs" / f"{LABEL}-shape.log", "model-after-98.txt": W / "logs" / f"{LABEL}-model-after.txt",
    "r98-write-98.log": W / "logs" / f"{LABEL}-r98-write.log", "review-facts-98.txt": W / "tmp" / "r98-review-facts.txt",
    # the roadmap text (ledger section 9) read in this run for the 32-run review, for the run that writes it
    "section9-read-98.txt": W / "tmp" / "r98-section9.txt",
}
copied = 0
for name, source in copies.items():
    assert source.exists(), name
    data = source.read_bytes()
    if name == "prelock-98.log":
        data = re.sub(rb"keys: [A-Z_ ]+", b"keys: <names withheld>", data)
    if name == "preview-98.txt":
        assert f"ghi lúc {LABELS['AT']} ngày".encode() in data and b"problems 0" in data, name
    assert secret.encode() not in data and not re.search(rb"token[=:\s\"']+[0-9a-f]{16,}", data), name
    assert not re.search(rb"(?i)bearer |password|postgres(ql)?://", data), name
    (E / name).write_bytes(data)
    copied += 1
TOOLS = []
for path in sorted((W / "tmp").iterdir()):
    if re.match(r"^r98[a-z0-9_]*\.py$", path.name):
        data = path.read_bytes()
        assert secret.encode() not in data, path.name
        (E / path.name).write_bytes(data)
        TOOLS.append(path.name)
        copied += 1
assert {"r98.py", "r98_hash_flow.py", "r98_memory.py", "r98_feedback.py", "r98_evidence.py"} <= set(TOOLS), TOOLS
head = git("log", "-1", "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S")
numstat = git("show", "--numstat", "--format=", "HEAD").split("\n")
SPOT = (E / "spotcheck-98.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT == "RESULT: 29 ok, 0 failed", SPOT
held = F["held_minutes"]
out = [
    f"RUN {F['run']} ({LABEL}, item {F['item']} IN_PROGRESS) FAILED BY THE CLOCK: took the lock {F['lock']} and released {LABELS['RELEASE']} ({held} minutes at the write, past the two-hour limit); no code, no test run, {F['calls']['calls']['after']} model calls; the two reviews due at the start of this run (review 8 #12 and the third 32-run review) were NOT written and move to run {F['reviews_moved_to']}. Records `{head}`.",
    f"cause: the turn stalled {F['stall_minutes']} minutes between two clock readings ({F['stall_clocks'][0]} before, {F['stall_clocks'][1]} after) while it waited for a background read-only subagent that read the whole ledger ({F['lines_read']} wrapped lines, {F['lines_nonempty']} non-empty; its own duration about 8.5 minutes); {F['arrivals']} scheduled activations arrived during the hold and were recorded as BUSY — that number was read from the prompts of the turn, not measured by a tool.",
    "pre-lock: " + " | ".join(line.strip() for line in (W / "logs" / f"{LABEL}-prelock.log").read_text(encoding="utf-8").split("\n") if any(n in line for n in ("IDENTICAL", "enabled:", "lock:", "backup "))),
    "kept for run 99: the whole-ledger read (no stop request, no new blocker; its list of stale rows is in the checkpoint), ledger section 9 read, and the review facts collected by `r98_review_facts.py` (`review-facts-98.txt`, "
    f"{F['fact_lines']} lines): runs 91 to 97 held the lock 435 minutes (mean 62, longest 131 at run 93; items AD-60 x6, AD-57 x1; +43 tests, no line under `app/static`); runs 66 to 97 held 1212 minutes (mean 38); 7 items closed at L3 in lab in that window; 0 model calls in every one of the last 40 runs (the model container is not running).",
    f"records: ledger {9} lines changed (counters, «Lịch», «Lượt trước», «Hạng mục đang làm», «Việc kế», checkpoint, one sentence in the two-hour rule row of section 11), archive 1 journal row, lesson 146 (never wait on a background agent while holding the lock without reading `date` before and after); counters {F['counters_after']} (before {F['counters_before']}); guard arguments 98 96 2 27 7 31 62 23; items {F['items']['total']}, DONE {F['items']['done']}.",
    f"records commit: {head} | numstat: " + "; ".join("\t".join(line.split("\t")[::-1]) for line in numstat if line.strip()),
    "checks: spot check " + SPOT[len("RESULT: "):] + " (two typed expectations of the check itself were corrected: 156 hold minutes measured by the write and by the release, 145 stall minutes from the facts file); guard clean; shape ok; token scan clean; NOT run in this run: the phrase count check, the seed proof of the preview, the default suite (no code changed).",
    "not done, handed to run 99 in the checkpoint: the two reviews and the stale-row fixes listed for them (the Milestone row 00:11 against 00:10 for AD-36; the AGY-03 and SAA-05 rows of section 11; old «Sàn test» sentences citing the sheets AD-57 and AD-58 «ở mục 8»; the M3 block of section 9 still naming AD-55 as remaining; the «Việc kế» tail «AD-59 theo review 8 lần thứ 11»; AD-52 OPEN although it waits for the owner). `r98_review_facts2.py` (sizes at each records commit, the floor chain, commit classes) did not run: its own line parsing fails.",
]
assert not any(secret in line for line in out)
(E / "summary-lines-98.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "summary lines;", copied, "files copied;", len(TOOLS), "tools")
