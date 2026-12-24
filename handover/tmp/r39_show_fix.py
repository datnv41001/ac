import sys
text = open(sys.argv[1], encoding="utf-8").read() + open(sys.argv[2], encoding="utf-8").read()
checks = [("(5,21 s; 200 thay cho 404)", 1), ("(5,00 s; 409 thay cho 404", 1), ("vẫn từ chối ở lớp thứ hai", 1), ("hộp thư của hai vai đều không có phản hồi", 1),
          ("(giữa hai dấu nhỏ hơn và lớn hơn), không dùng ngoặc nhọn;", 1), ("giữ IN_PROGRESS. Route quyết định", 1),
          ("(không dùng ngoặc nhọn);", 0), ("5.21", 0), ("5.0 s", 0), ("giữ IN_PROGRESS. route", 0), ("vẫn cản", 0), ("người ngoài tenant", 0)]
for needle, want in checks:
    print("ok " if text.count(needle) == want else "BAD", "|", want, "|", text.count(needle), "|", needle)
