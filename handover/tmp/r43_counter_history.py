"""The two «since review» counter rows of the ledger at four commits."""
import subprocess, sys
repo = sys.argv[1]
for commit in ("3aa97b5", "a4e5764", "7cebea5", "HEAD"):
    text = subprocess.run(["git", "-C", repo, "show", commit + ":docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True).stdout.decode("utf-8").replace("\r\n", "\n")
    print("---", commit)
    for line in text.split("\n"):
        if line.startswith(("| Lượt có tiến triển từ", "| Lượt đã lấy khóa", "| Trong đó có tiến triển")):
            print("  ", line[:230])
