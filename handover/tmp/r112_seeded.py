"""Run 112: the seeded clone proof. Clone the local repository into a temporary folder (shared objects, no network), detach at the
records commit, seed four errors into the ledger, commit them in the clone with a temporary identity, run the spot check against
the clone and compare the failed checks with the expected ones. The clone is removed at the end.
The real repository is only read. Usage: r112_seeded.py <repo> <W> <records commit> <out file>"""
import subprocess
import sys
from pathlib import Path

repo, W, REC, OUT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
PY = [sys.executable, "-X", "utf8"]
clone = W / "tmp" / "r112-seeded-clone"
assert not clone.exists(), clone
subprocess.run(["git", "clone", "--quiet", "--shared", "--no-checkout", str(repo), str(clone)], check=True)
subprocess.run(["git", "-C", str(clone), "checkout", "--quiet", "--detach", REC], check=True)
seed = subprocess.run(PY + [str(W / "tmp" / "r112_seed.py"), str(clone)], capture_output=True, encoding="utf-8", check=True).stdout
assert seed.count("seeded:") == 4, seed
subprocess.run(["git", "-C", str(clone), "-c", "user.name=spotcheck-seed", "-c", "user.email=spotcheck-seed@example.invalid", "commit", "--quiet", "-am", "seeded: four wrong numbers for the spot check (temporary clone)"], check=True)
seeded = subprocess.run(["git", "-C", str(clone), "rev-parse", "HEAD"], capture_output=True, encoding="utf-8", check=True).stdout.strip()
result = W / "tmp" / "r112-spotcheck-seeded.txt"
run = subprocess.run(PY + [str(W / "tmp" / "r112_spotcheck.py"), str(clone), str(W), seeded, str(result)], capture_output=True, encoding="utf-8")
failed = [line[5:] for line in result.read_text(encoding="utf-8").split("\n") if line.startswith("FAIL ")]
EXPECTED_SEEDED = ["counters 112 / 110 / 2 / 27 / 5 / 13", "field 15 is the field of run 111 with the text of run 112 appended", "item row records the status line and what is left (closing at L3), IN_PROGRESS"]
EXPECTED_IDENTITY = ["records commit subject starts 'AD-60 run 112 records'", "records commit changes exactly the three record documents", "two commits since the records of run 111: the two status documents, then the records",
                     "numstat of the records commit: archive 2/0, lessons 1/0, ledger 15/15"]
ok = sorted(failed) == sorted(EXPECTED_SEEDED + EXPECTED_IDENTITY)
lines = [f"seeded clone {seeded[:7]} (temporary, removed after the check): four seeded errors, each replacement hit once", seed.strip(),
         f"spot check exit code in the clone: {run.returncode} (1 = failed checks present)", result.read_text(encoding="utf-8").strip(),
         f"failed checks: {len(failed)}", ("every failed check is one of the expected ones" if ok else "UNEXPECTED SET: " + " | ".join(failed))]
OUT.write_text("\n".join(lines) + "\n" + f"RESULT: seeded clone: {len(failed)} failed = {len(EXPECTED_SEEDED)} caused by the four seeds + {len(EXPECTED_IDENTITY)} commit identity; {ok}\n", encoding="utf-8", newline="\n")
subprocess.run(["rm", "-rf", str(clone)], check=True)
assert not clone.exists()
print(OUT.read_text(encoding="utf-8").strip().split("\n")[-1])
sys.exit(0 if ok else 1)
