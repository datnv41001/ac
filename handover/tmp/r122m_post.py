"""Run 122: the post-release checks and evidence, in the order of the runs before (token scan, spot check, its nine seeds, the
labels, the evidence copies and hashes). Each tool keeps its own exit code; the driver stops at the first red one.
The token itself is never printed (the scan tool reads it from the run-begin record and prints counts only).
Usage: r122m_post.py <repo> <W>"""
import subprocess
import sys
from pathlib import Path

R, W = Path(sys.argv[1]), Path(sys.argv[2])
T, L, E = W / "tmp", W / "logs", W / "evidence" / "AD-59"
PY = sys.executable


def run(tool, args, out):
    with open(out, "wb") as handle:
        code = subprocess.run([PY, "-X", "utf8", str(T / tool), *args], stdout=handle, stderr=subprocess.STDOUT).returncode
    return code, Path(out).read_text(encoding="utf-8", errors="replace")


assert not (W / "lab" / "RUN.lock").exists(), "the lock must be released before the post-release steps"
code, text = run("r52_token_scan.py", [str(W), str(L / "AD-59h-run-begin.out")], E / "token-scan-122.txt")
print("token scan exit", code, "|", text.strip().replace("\n", " || ")[:200])
assert code == 0 and "SCAN clean" in text, "token scan not clean"
code, text = run("r122_spotcheck.py", [str(R), str(W)], T / "r122-spotcheck-stdout.txt")
print("spot check exit", code, "|", text.strip().splitlines()[-1][:120])
print("\n".join(line[:230] for line in text.splitlines() if line.startswith("RED")))
assert code == 0 and " 0 red" in text, "spot check red"
seeded = []
for seed in range(1, 10):  # patch 5: seed 9 drops the words of the lab-rebuild sentence
    code, text = run("r122_spotcheck.py", [str(R), str(W), f"--seed={seed}"], T / f"r122-seed-{seed}.txt")
    last = text.strip().splitlines()[-1] if text.strip() else "(no output)"
    print(f"seed {seed}: exit {code} | {last[:150]}")
    seeded += [last, f"seed {seed} exit {code}"]
    assert code == 0 and " RED" in last, f"seed {seed} was not caught"
(E / "spotcheck-122-seeded.txt").write_text("\n".join(seeded) + "\n", encoding="utf-8", newline="\n")
code, text = run("r122_labels.py", [str(R / "docs" / "AMC-AUTO-DEV-LEDGER.md"), str(L / "AD-59h-release.log"), str(L / "AD-59h-lock.txt")], T / "r122-labels-stdout.txt")
print("labels exit", code, "|", text.strip().replace("\n", " | ")[:200])
assert code == 0
code, text = run("r122_evidence.py", [str(R), str(W)], T / "r122-evidence-stdout.txt")
print("evidence exit", code, "|", text.strip().replace("\n", " || ")[:700])
assert code == 0
print("post-release steps done")
