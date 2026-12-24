import sys
text = open(sys.argv[1], encoding="utf-8").read() + open(sys.argv[2], encoding="utf-8").read() + open(sys.argv[3], encoding="utf-8").read()
checks = [("(2,48 s; 409 thay cho 404)", 2), ("(2,58 s; 409 thay cho 404)", 2), ("4 đột biến từng lớp", 2), ("lượt kế mở đầu bằng review", 0), ("lượt kế mở đầu bằng review quản trị", 0),
          ("Review quản trị tám lượt mở ở lượt 42", 1), ("review quản trị tám lượt mở ở lượt 42", 1), ("Review quản trị 8 mở ở lượt 42", 0), ("2.48", 0), ("2.58", 0), ("{{", 0), ("{X[", 0),
          ("lượt này mở đầu", 0), ("mở đầu lượt bằng review", 1), ("kiểm kê lần ba", 4)]
for needle, want in checks:
    print("ok " if text.count(needle) == want else "BAD", "|", want, "|", text.count(needle), "|", needle)
