import sys
path = sys.argv[1]
text = open(path, encoding="utf-8", newline="").read()
eol = "\r\n" if "\r\n" in text else "\n"
before = text
text = text.replace("        return named[next(iter(named))] if len(named) == 1 else named", "        return self._facts(**named)" + eol + eol + "    def _facts(self, **named):" + eol + "        return named")
for name in ("pytest={", "calls={", "app={", "history=", "tally=", "at=", "head="):
    old = "return self.fact(" + name
    assert text.count(old) == 1, (name, text.count(old))
    text = text.replace(old, "return self._facts(" + name)
assert text.count("return self.fact(" + name) == 0
assert text != before
open(path, "w", encoding="utf-8", newline="").write(text)
print("patched; eol", repr(eol))
