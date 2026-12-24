import sys
lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
for n, line in enumerate(lines, 1):
    if line.startswith("| Milestone |"):
        print(n, "…", line[-200:])
    if line.startswith("| Lịch |"):
        print(n, line[-190:])
    if line.startswith("| Hạng mục đang làm |") or line.startswith("| AD-05 |") or line.startswith("| 6. Scope |"):
        print(n, line[:40], "…", line[-230:])
