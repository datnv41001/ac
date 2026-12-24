"""Run 132 (main session): the post-release driver (no lock held): token scan, spot check, every seed of the spot check, evidence
(with the labels). The seed count is READ from the spot-check tool (the keys of its seed table), never copied from a
previous run. Model: tmp/r126m_post.py.
Usage: r132m_post.py <repo> <W> [after-scan]     («after-scan» skips the token scan ONLY when its output file of this run
exists and ends with SCAN clean — for a second run of a repaired driver, or after a background scan)"""
import json
import re
import subprocess
import sys
from pathlib import Path

R, W = Path(sys.argv[1]), Path(sys.argv[2])
AFTER_SCAN = len(sys.argv) > 3 and sys.argv[3] == "after-scan"
T, L, E = W / "tmp", W / "logs", W / "evidence" / "AD-61"
PY = sys.executable
PREFIX = "AD-61c"


def run(tool, args, out):
    with open(out, "wb") as handle:
        code = subprocess.run([PY, "-X", "utf8", str(T / tool), *args], stdout=handle, stderr=subprocess.STDOUT).returncode
    return code, Path(out).read_text(encoding="utf-8", errors="replace")


assert not (W / "lab" / "RUN.lock").exists(), "the lock must be released before the post-release steps"
SPOT = (T / "r132_spotcheck.py").read_text(encoding="utf-8")
SEEDS = sorted({int(n) for n in re.findall(r"^[ ]+(\d+): lambda ", SPOT, re.M)})  # any indentation: the seed table sits inside «if SEED:» (run 132: eight spaces)
assert SEEDS == list(range(1, len(SEEDS) + 1)) and SEEDS, f"the seeds of r132_spotcheck.py do not read 1..N in the expected shape: {SEEDS}"
print("seeds read from r132_spotcheck.py:", SEEDS)
scan = E / "token-scan-132.txt"
if AFTER_SCAN:
    text = scan.read_text(encoding="utf-8")
    assert text.rstrip().endswith("SCAN clean") and "files scanned" in text, "the token scan of this run is not on disk as clean"
    print("token scan already done this run (its file on disk):", text.strip().replace("\n", " || ")[:200])
else:
    code, text = run("r52_token_scan.py", [str(W), str(L / f"{PREFIX}-run-begin.out")], scan)
    print("token scan exit", code, "|", text.strip().replace("\n", " || ")[:200])
    assert code == 0 and "SCAN clean" in text, "token scan not clean"
code, text = run("r132_spotcheck.py", [str(R), str(W)], T / "r132-spotcheck-stdout.txt")
print("spot check exit", code, "|", text.strip().splitlines()[-1][:120])
print("\n".join(line[:230] for line in text.splitlines() if line.startswith("RED")))
assert code == 0 and " 0 red" in text, "spot check red"
# seeds bound to ONE shape are read from the tool's plantable table («"<n>": lambda: not HI and …» / «… HI and …»), never copied from a previous run
SHAPE_ONLY = {int(n): cond for n, cond in re.findall(r'^\s+"(\d+)": lambda: (not HI|HI) and ', SPOT, re.M)}
HAS_ITEM = json.loads((E / "closing-facts-132.json").read_text(encoding="utf-8"))["has_item"]
print("seeds bound to one shape:", SHAPE_ONLY, "| the real run has an item commit:", HAS_ITEM)
seeded = []
for seed in SEEDS:
    code, text = run("r132_spotcheck.py", [str(R), str(W), f"--seed={seed}"], T / f"r132-seed-{seed}.txt")
    last = text.strip().splitlines()[-1] if text.strip() else "(no output)"
    print(f"seed {seed}: exit {code} | {last[:150]}")
    if (SHAPE_ONLY.get(seed) == "not HI" and HAS_ITEM) or (SHAPE_ONLY.get(seed) == "HI" and not HAS_ITEM):
        # the seed belongs to the other shape: the tool must REFUSE it (non-zero exit and its «not plantable» message), never run green
        assert code != 0 and "not plantable" in text, f"seed {seed} is bound to the other shape but was not refused (exit {code})"
        seeded += [last, f"seed {seed} exit {code} — bound to the other shape: the spot check refuses to plant it"]
        continue
    seeded += [last, f"seed {seed} exit {code}"]
    assert code == 0 and last.startswith("RED"), f"seed {seed} was not caught"  # run 132: the seeded output's last line is a RED line that starts at column 0
(E / "spotcheck-132-seeded.txt").write_text("\n".join(seeded) + "\n", encoding="utf-8", newline="\n")
code, text = run("r132_evidence.py", [str(R), str(W)], T / "r132-evidence-stdout.txt")
print("evidence exit", code, "|", text.strip().replace("\n", " || ")[:700])
assert code == 0
print("post-release steps done")
