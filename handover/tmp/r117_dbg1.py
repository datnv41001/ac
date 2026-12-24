import re, sys
t = open(sys.argv[1], encoding="utf-8", newline="").read()
for pat in [r'RUNNING_NOTE if RUNNING else ""\)\n', r'RUNNING_NOTE if RUNNING else ""\)\n[ \t]*\+ f"; bảng điều khiển',
            r'/operator/\*`', r'lưu trữ phần E\."\),\n', r'phần E\."\),\n', r'phần E\."', r'lưu trữ phần E\)']:
    print(len(re.findall(pat, t)), repr(pat))
i = t.index("lưu trữ phần E")
print(repr(t[i-10:i+20]))
