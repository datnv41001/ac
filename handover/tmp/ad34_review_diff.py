"""Print the added lines of a git diff in readable UTF-8. Read-only. Usage: ad34_review_diff.py <repo> <file> [limit]"""
import subprocess, sys
repo, name = sys.argv[1], sys.argv[2]
limit = int(sys.argv[3]) if len(sys.argv) > 3 else 520
diff = subprocess.run(["git", "-C", repo, "diff", "-U0", "--no-color", "--", name], capture_output=True, check=True).stdout.decode("utf-8").replace("\r", "")
added = [line for line in diff.split("\n") if line.startswith("+") and not line.startswith("+++")]
print(f"{name}: {len(added)} added lines")
for line in added:
    body = line[1:]
    print(f"[{len(body)}] {body[:limit]}{' …' if len(body) > limit else ''}")
