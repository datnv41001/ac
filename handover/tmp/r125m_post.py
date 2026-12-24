"""Run 125 (main session): the post-release driver (no lock held): token scan, spot check, every seed of the spot check, labels,
evidence. The seed count is READ from the spot-check tool (the keys of its MUTATIONS dictionary), never copied from the
previous run (run 124's driver copied a nine-seed loop for a six-seed tool and stopped after an 18-minute scan).
Usage: r125m_post.py <repo> <W> [after-scan]     («after-scan» skips the token scan ONLY when its output file of this run
exists and ends with SCAN clean — for a second run of a repaired driver)"""
import re
import subprocess
import sys
from pathlib import Path

R, W = Path(sys.argv[1]), Path(sys.argv[2])
AFTER_SCAN = len(sys.argv) > 3 and sys.argv[3] == "after-scan"
T, L, E = W / "tmp", W / "logs", W / "evidence" / "AD-59"
PY = sys.executable


def run(tool, args, out):
    with open(out, "wb") as handle:
        code = subprocess.run([PY, "-X", "utf8", str(T / tool), *args], stdout=handle, stderr=subprocess.STDOUT).returncode
    return code, Path(out).read_text(encoding="utf-8", errors="replace")


assert not (W / "lab" / "RUN.lock").exists(), "the lock must be released before the post-release steps"
SEEDS = sorted({int(n) for n in re.findall(r"^    (\d+): lambda ", (T / "r125_spotcheck.py").read_text(encoding="utf-8"), re.M)})
assert SEEDS == list(range(1, len(SEEDS) + 1)) and SEEDS, f"the seeds of r125_spotcheck.py do not read 1..N: {SEEDS}"
print("seeds read from r125_spotcheck.py:", SEEDS)
scan = E / "token-scan-125.txt"
if AFTER_SCAN:
    text = scan.read_text(encoding="utf-8")
    assert text.rstrip().endswith("SCAN clean") and "files scanned" in text, "the token scan of this run is not on disk as clean"
    print("token scan already done this run (its file on disk):", text.strip().replace("\n", " || ")[:200])
else:
    code, text = run("r52_token_scan.py", [str(W), str(L / "AD-59k-run-begin.out")], scan)
    print("token scan exit", code, "|", text.strip().replace("\n", " || ")[:200])
    assert code == 0 and "SCAN clean" in text, "token scan not clean"
code, text = run("r125_spotcheck.py", [str(R), str(W)], T / "r125-spotcheck-stdout.txt")
print("spot check exit", code, "|", text.strip().splitlines()[-1][:120])
print("\n".join(line[:230] for line in text.splitlines() if line.startswith("RED")))
assert code == 0 and " 0 red" in text, "spot check red"
seeded = []
for seed in SEEDS:
    code, text = run("r125_spotcheck.py", [str(R), str(W), f"--seed={seed}"], T / f"r125-seed-{seed}.txt")
    last = text.strip().splitlines()[-1] if text.strip() else "(no output)"
    print(f"seed {seed}: exit {code} | {last[:150]}")
    seeded += [last, f"seed {seed} exit {code}"]
    assert code == 0 and " RED" in last, f"seed {seed} was not caught"
(E / "spotcheck-125-seeded.txt").write_text("\n".join(seeded) + "\n", encoding="utf-8", newline="\n")
code, text = run("r125_labels.py", [str(R / "docs" / "AMC-AUTO-DEV-LEDGER.md"), str(L / "AD-59k-release.log"), str(L / "AD-59k-lock.txt")], T / "r125-labels-stdout.txt")
print("labels exit", code, "|", text.strip().replace("\n", " | ")[:200])
assert code == 0
code, text = run("r125_evidence.py", [str(R), str(W)], T / "r125-evidence-stdout.txt")
print("evidence exit", code, "|", text.strip().replace("\n", " || ")[:700])
assert code == 0
print("post-release steps done")
