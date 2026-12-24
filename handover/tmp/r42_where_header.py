import sys
text = open(sys.argv[1], encoding="utf-8").read()
header = "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"
start = 0
while True:
    at = text.find(header, start)
    if at < 0:
        break
    line = text.count("\n", 0, at) + 1
    print("header at line", line, "| followed by:", repr(text[at + len(header):at + len(header) + 60]))
    start = at + 1
first = text.find(header)
after = text[first:].split("\n\n")[0]
print("table block lines:", len(after.splitlines()))
for row in after.splitlines()[:4]:
    print("   ", row[:110])
print("blank-line separated blocks until the review:", [len(part.splitlines()) for part in text[first:first + 200000].split("\n\n")[:4]])
