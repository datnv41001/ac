import sys
path = sys.argv[1]
text = open(path, encoding="utf-8", newline="").read()
assert "\r" not in text

def swap(old, new, count=1):
    global text
    assert text.count(old) == count, (old[:70], text.count(old))
    text = text.replace(old, new)

swap('re.compile(r"[a-zà-ự]\. [A-ZĐỞÀ-Ự]|[a-zà-ự]\.[A-ZĐỞÀ-Ự]")', 're.compile(r"[a-zà-ự]\.[A-ZĐỞÀ-Ự0-9]")')
swap('r"Qwen[\d.]*"]', 'r"Qwen[\d.]*", r"rà \d+", r"review \d+", r"\| \d+\. "]')
old_fact = text[text.index("    def fact(self, **named):"):text.index("    def log(self, name):")]
new_fact = '''    def fact(self, **named):
        """Register values whose numbers may appear in texts; a string, number or any nesting of them; returns them as a dict."""
        return self._facts(**named)

    def _facts(self, **named):
        def add(value):
            if isinstance(value, dict):
                for item in value.values():
                    add(item)
            elif isinstance(value, (list, tuple, set)):
                for item in value:
                    add(item)
            elif value is not None:
                self.values.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(str(value)))
                if isinstance(value, float):
                    self.values.update({f"{value:.2f}".replace(".", ","), f"{value:.1f}".replace(".", ","), num(value)})
                if isinstance(value, int):
                    self.values.add(num(value))
        for value in named.values():
            add(value)
        return named

'''
text = text.replace(old_fact, new_fact)
swap("self.values, self.lessons = set(), []", "self.values, self.trusted, self.lessons = set(), set(), []")
swap("if value not in self.values and not any(", "if value not in self.values and value not in self.trusted and not any(")
TRUST = '        self.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(self.rows[i]))\n'
swap('        body = self.rows[i].rstrip()\n        closing = " |" if prefix.startswith("|") else ""', TRUST + '        body = self.rows[i].rstrip()\n        closing = " |" if prefix.startswith("|") else ""')
swap('        body = self.rows[i].rstrip()\n        assert body.endswith(" |"), prefix', TRUST + '        body = self.rows[i].rstrip()\n        assert body.endswith(" |"), prefix')
swap('        assert not self.rows[i].startswith("|") and self.rows[i].rstrip().endswith("."), prefix\n', '        assert not self.rows[i].startswith("|") and self.rows[i].rstrip().endswith("."), prefix\n' + TRUST)
swap('        assert self.rows[i].count(old) == 1, (prefix, self.rows[i].count(old))\n', '        assert self.rows[i].count(old) == 1, (prefix, self.rows[i].count(old))\n' + TRUST)
assert text.count(TRUST) == 4
open(path, "w", encoding="utf-8", newline="").write(text)
print("patched", len(text))
