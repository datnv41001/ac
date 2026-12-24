"""Run 129 (main session): the post-release driver (no lock held): token scan, spot check, every seed of the spot check, evidence
(with the labels). The seed count is READ from the spot-check tool (the keys of its seed table), never copied from a
previous run. Model: tmp/r126m_post.py.
Usage: r129m_post.py <repo> <W> [after-scan]     («after-scan» skips the token scan ONLY when its output file of this run
exists and ends with SCAN clean — for a second run of a repaired driver, or after a background scan)"""
import re
import subprocess
import sys
from pathlib import Path

R, W = Path(sys.argv[1]), Path(sys.argv[2])
AFTER_SCAN = len(sys.argv) > 3 and sys.argv[3] == "after-scan"
T, L, E = W / "tmp", W / "logs", W / "evidence" / "AD-59"
PY = sys.executable
PREFIX = "AD-59o"


def run(tool, args, out):
    with open(out, "wb") as handle:
        code = subprocess.run([PY, "-X", "utf8", str(T / tool), *args], stdout=handle, stderr=subprocess.STDOUT).returncode
    return code, Path(out).read_text(encoding="utf-8", errors="replace")


assert not (W / "lab" / "RUN.lock").exists(), "the lock must be released before the post-release steps"
SPOT = (T / "r129_spotcheck.py").read_text(encoding="utf-8")
SEEDS = sorted({int(n) for n in re.findall(r"^[ ]+(\d+): lambda ", SPOT, re.M)})  # any indentation: the seed table sits inside «if SEED:» (run 129: eight spaces)
assert SEEDS == list(range(1, len(SEEDS) + 1)) and SEEDS, f"the seeds of r129_spotcheck.py do not read 1..N in the expected shape: {SEEDS}"
print("seeds read from r129_spotcheck.py:", SEEDS)
scan = E / "token-scan-129.txt"
if AFTER_SCAN:
    text = scan.read_text(encoding="utf-8")
    assert text.rstrip().endswith("SCAN clean") and "files scanned" in text, "the token scan of this run is not on disk as clean"
    print("token scan already done this run (its file on disk):", text.strip().replace("\n", " || ")[:200])
else:
    code, text = run("r52_token_scan.py", [str(W), str(L / f"{PREFIX}-run-begin.out")], scan)
    print("token scan exit", code, "|", text.strip().replace("\n", " || ")[:200])
    assert code == 0 and "SCAN clean" in text, "token scan not clean"
code, text = run("r129_spotcheck.py", [str(R), str(W)], T / "r129-spotcheck-stdout.txt")
print("spot check exit", code, "|", text.strip().splitlines()[-1][:120])
print("\n".join(line[:230] for line in text.splitlines() if line.startswith("RED")))
assert code == 0 and " 0 red" in text, "spot check red"
seeded = []
for seed in SEEDS:
    code, text = run("r129_spotcheck.py", [str(R), str(W), f"--seed={seed}"], T / f"r129-seed-{seed}.txt")
    last = text.strip().splitlines()[-1] if text.strip() else "(no output)"
    print(f"seed {seed}: exit {code} | {last[:150]}")
    seeded += [last, f"seed {seed} exit {code}"]
    assert code == 0 and last.startswith("RED"), f"seed {seed} was not caught"  # run 129: the seeded output's last line is a RED line that starts at column 0
(E / "spotcheck-129-seeded.txt").write_text("\n".join(seeded) + "\n", encoding="utf-8", newline="\n")
code, text = run("r129_evidence.py", [str(R), str(W)], T / "r129-evidence-stdout.txt")
print("evidence exit", code, "|", text.strip().replace("\n", " || ")[:700])
assert code == 0
print("post-release steps done")
