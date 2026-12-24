import sys
from pathlib import Path

t = Path(sys.argv[1]).read_bytes().decode("utf-8")
old = "nối «Trước đó» của «Sàn test» sửa lại\")\")"
i = t.find("của «Sàn test» sửa lại")
seg = t[i - 20:i + 30]
print("file", ascii(seg))
print("old ", ascii(old))
# first index where the two differ when old is aligned on its tail
j = seg.find(old[-18:])
print("tail found at", j, "prefix equal:", seg[:j].endswith(old[:-18]), ascii(seg[:j][-14:]), ascii(old[:-18][-14:]))
print("count tail", t.count(old[-18:]), "count full", t.count(old))
