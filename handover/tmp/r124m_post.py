"""Run 124 (main session): repair of the post-release driver. It copied the nine-seed loop of run 123, but the spot check of run 124
has six seeds: seed 7 was refused by the tool (AssertionError: 7) after the token scan (clean, 256 457 files), the spot check
(43 ok) and seeds 1-6 had run; the seeded list, the labels and the evidence did not run. The loop now takes 1..6, and a second
argument «after-scan» skips the token scan ONLY when its output file of this run exists and ends with SCAN clean.
Usage: r124m_post.py <repo> <W> [after-scan]"""
import subprocess
import sys
from pathlib import Path

R, W = Path(sys.argv[1]), Path(sys.argv[2])
AFTER_SCAN = len(sys.argv) > 3 and sys.argv[3] == "after-scan"
T, L, E = W / "tmp", W / "logs", W / "evidence" / "AD-59"
PY = sys.executable
SEEDS = 6  # the seeds r124_spotcheck.py carries (checked below by its own output)


def run(tool, args, out):
    with open(out, "wb") as handle:
        code = subprocess.run([PY, "-X", "utf8", str(T / tool), *args], stdout=handle, stderr=subprocess.STDOUT).returncode
    return code, Path(out).read_text(encoding="utf-8", errors="replace")


assert not (W / "lab" / "RUN.lock").exists(), "the lock must be released before the post-release steps"
scan = E / "token-scan-124.txt"
if AFTER_SCAN:
    text = scan.read_text(encoding="utf-8")
    assert text.rstrip().endswith("SCAN clean") and "files scanned" in text, "the token scan of this run is not on disk as clean"
    print("token scan already done this run (its file on disk):", text.strip().replace("\n", " || ")[:200])
else:
    code, text = run("r52_token_scan.py", [str(W), str(L / "AD-59j-run-begin.out")], scan)
    print("token scan exit", code, "|", text.strip().replace("\n", " || ")[:200])
    assert code == 0 and "SCAN clean" in text, "token scan not clean"
code, text = run("r124_spotcheck.py", [str(R), str(W)], T / "r124-spotcheck-stdout.txt")
print("spot check exit", code, "|", text.strip().splitlines()[-1][:120])
print("\n".join(line[:230] for line in text.splitlines() if line.startswith("RED")))
assert code == 0 and " 0 red" in text, "spot check red"
seeded = []
for seed in range(1, SEEDS + 1):
    code, text = run("r124_spotcheck.py", [str(R), str(W), f"--seed={seed}"], T / f"r124-seed-{seed}.txt")
    last = text.strip().splitlines()[-1] if text.strip() else "(no output)"
    print(f"seed {seed}: exit {code} | {last[:150]}")
    seeded += [last, f"seed {seed} exit {code}"]
    assert code == 0 and " RED" in last, f"seed {seed} was not caught"
(E / "spotcheck-124-seeded.txt").write_text("\n".join(seeded) + "\n", encoding="utf-8", newline="\n")
code, text = run("r124_labels.py", [str(R / "docs" / "AMC-AUTO-DEV-LEDGER.md"), str(L / "AD-59j-release.log"), str(L / "AD-59j-lock.txt")], T / "r124-labels-stdout.txt")
print("labels exit", code, "|", text.strip().replace("\n", " | ")[:200])
assert code == 0
code, text = run("r124_evidence.py", [str(R), str(W)], T / "r124-evidence-stdout.txt")
print("evidence exit", code, "|", text.strip().replace("\n", " || ")[:700])
assert code == 0
print("post-release steps done")
