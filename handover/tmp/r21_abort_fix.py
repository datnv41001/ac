import sys
from pathlib import Path
path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
old1 = "        setattr(target, name, function)\n"
old2 = "        setattr(target, name, getattr(main, \"audit\") if kind == \"service\" else __import__(\"sqlalchemy.orm\", fromlist=[\"Session\"]).Session.commit.__func__)\n"
assert text.count(old1) == 1 and text.count(old2) == 1
text = text.replace(old1, "        original = getattr(target, name)\n        setattr(target, name, function)\n").replace(old2, "        setattr(target, name, original)\n")
path.write_text(text, encoding="utf-8")
print("fixed")
