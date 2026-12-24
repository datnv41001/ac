import sys
text = open(sys.argv[1], encoding="utf-8").read()
checks = [(". theo kiểm kê ba", 0), (". Theo kiểm kê ba", 3), (" Trạng thái dòng 3: theo kiểm kê ba", 1), ("của lượt {at", 0), ("结论", 0), ("{X[", 0), ("bảng ghim trong `tests/test_body_identifier_inventory.py`", 1)]
for needle, want in checks:
    print("ok " if text.count(needle) == want else "BAD", "|", want, "|", text.count(needle), "|", needle)
