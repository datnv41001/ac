"""Run 21: the mutation check turned red the six variants of the failed-request test, not six of nine; say so exactly."""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "r21b.py"
text = path.read_text(encoding="utf-8")


def swap(old, new):
    global text
    assert text.count(old) == 1, (old[:70], text.count(old))
    text = text.replace(old, new)


swap('HEAD = "### AD-05 · Viết phép thử âm còn thiếu theo ma trận của AD-04, sửa lỗi lộ ra"',
     'source = flat(TEST)\n'
     'first = len(re.findall(r\'"(\\w+)"\', re.search(r"ROUTES = \\(([^)]*)\\)", source).group(1))) * len(re.findall(r\'"(\\w+)"\', re.search(r\'@pytest\\.mark\\.parametrize\\("kind", \\[([^\\]]*)\\]\', source).group(1)))\n'
     'RED["variants"] = c.fact(first=first)["first"]\n'
     'assert first == RED["failed"] == 6, (first, RED)\n'
     'HEAD = "### AD-05 · Viết phép thử âm còn thiếu theo ma trận của AD-04, sửa lỗi lộ ra"')
swap("thì {RED['failed']}/{S['variants']} biến thể đỏ, đã hoàn nguyên. Phát hiện:",
     "thì {RED['failed']}/{RED['variants']} biến thể của phép thử lỗi bất ngờ đỏ, hai phép thử kia vẫn đạt ở nhánh SQLite, đã hoàn nguyên. Phát hiện:")
swap("làm {RED['failed']}/{S['variants']} biến thể đỏ).\")", "làm {RED['failed']}/{RED['variants']} biến thể của phép thử đó đỏ).\")")
path.write_text(text, encoding="utf-8")
print("patched r21b.py")
