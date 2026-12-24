"""Run 106: the journey of part five was appended without `indirect=True` on its parametrization, so the test received the string
«sqlite» instead of the fixture (setup error). Counted substitution; the line ending of the file is kept.
Usage: r106_patch_test2.py <tests/browser_influence_execution.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
raw = path.read_bytes()
eol = b"\r\n" if b"\r\n" in raw else b"\n"
text = raw.decode("utf-8")
old = '@pytest.mark.parametrize("api", ["sqlite"])\n'.replace("\n", eol.decode()) + "def test_staff_declare_outcomes"
new = '@pytest.mark.parametrize("api", ["sqlite"], indirect=True)\n'.replace("\n", eol.decode()) + "def test_staff_declare_outcomes"
assert text.count(old) == 1 and text.count("def test_staff_declare_outcomes") == 1, (text.count(old),)
text = text.replace(old, new)
compile(text.replace("\r\n", "\n"), str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print("indirect=True restored on the journey of part five; EOL", "CRLF" if eol == b"\r\n" else "LF")
