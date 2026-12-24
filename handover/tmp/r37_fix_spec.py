import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
old = "kết quả ghi vào `$W/evidence/AD-05/body-id-routes-v2.json`."
new = "kết quả ghi vào thư mục `$W/evidence/AD-05/` ở một tệp mới tên `body-id-routes-v2.json`."
assert text.count(old) == 1, text.count(old)
text = text.replace(old, new)
json.loads(text)
path.write_text(text, encoding="utf-8", newline="")
print("spec fixed")
