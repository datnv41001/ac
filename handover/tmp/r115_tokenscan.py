"""Run 115: after the release, look for the token of this run in every place this run wrote (the token is read from the run-begin log
and never printed; only counts are printed).
Usage: r115_tokenscan.py <repo> <W> <memory dir>"""
import subprocess
import sys
from pathlib import Path

repo, W, MEM = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
token = next(line.split("=", 1)[1].strip() for line in (W / "logs" / "AD-59a-run-begin.out").read_text(encoding="utf-8").splitlines() if line.startswith("token="))
assert len(token) >= 16
out, hits = [], 0
diff = subprocess.run(["git", "-C", str(repo), "show", "HEAD"], capture_output=True, encoding="utf-8", check=True).stdout
out.append(f"commit HEAD (full patch): {'TOKEN FOUND' if token in diff else 'clean'}")
hits += token in diff
for folder, pattern in ((W / "evidence" / "AD-59", "*"), (W / "evidence" / "AD-60", "review14-facts.json"), (W / "tmp", "r115*"), (W / "logs", "AD-59a-*")):
    files = [p for p in folder.glob(pattern) if p.is_file()]
    bad = [p.name for p in files if p.name not in ("AD-59a-run-begin.out", "AD-59a-run-begin.err") and token in p.read_bytes().decode("utf-8", errors="replace")]
    out.append(f"{folder.name}/{pattern}: {len(files)} files scanned, {'TOKEN FOUND in ' + ', '.join(bad) if bad else 'clean'}")
    hits += len(bad)
mem = [p for p in MEM.rglob("*.md") if p.is_file()]
bad = [p.name for p in mem if token in p.read_text(encoding="utf-8", errors="replace")]
out.append(f"memory notes: {len(mem)} files scanned, {'TOKEN FOUND in ' + ', '.join(bad) if bad else 'clean'}")
hits += len(bad)
out.append(f"lock file present: {(W / 'lab' / 'RUN.lock').exists()} | the run-begin log and its error file are the only places allowed to hold the token")
out.append(f"RESULT: token scan of run 115: {'CLEAN' if hits == 0 else 'TOKEN FOUND'}")
(W / "evidence" / "AD-59" / "token-scan-115.txt").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print("\n".join(out))
sys.exit(1 if hits else 0)
