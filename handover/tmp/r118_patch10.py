import sys
from pathlib import Path
path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
old = '      "bốn đường ghi" not in led and said is not None and int(said.group(1)) == routes'
new = '      all("bốn đường ghi" not in r for r in led.split(chr(10)) if not r.startswith("| Lượt trước |")) and said is not None and int(said.group(1)) == routes  # the «Lượt trước» row QUOTES the repaired phrase'
assert text.count(old) == 1, text.count(old)
path.write_bytes(text.replace(old, new).encode("utf-8"))
print("spot check patched: the quoted phrase in the repair note is not counted")
