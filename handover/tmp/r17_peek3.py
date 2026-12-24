import sys
led = open(sys.argv[1], encoding="utf-8", newline="").read().replace("\r\n", "\n").split("\n")
for prefix in ("| Sàn test |", "| Lịch |", "| Lượt trước |", "| Hạng mục đang làm |", "| Việc kế |", "| Milestone |", "| Lượt có tiến triển từ review 8"):
    line = next(x for x in led if x.startswith(prefix))
    print("==", prefix, len(line)); print(line[:1500]); print()
