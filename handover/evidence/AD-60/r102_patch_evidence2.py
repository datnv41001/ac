"""Run 102: pytest printed the fixture accounts (with their random passwords of the throwaway SQLite database) in the header of the
failed test of the default suite. The evidence copy of that log withholds those values; the log in $W/logs keeps them.
Usage: r102_patch_evidence2.py <r102_evidence.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8")


def sub(old, new):
    global text
    assert text.count(old) == 1, (text.count(old), old[:80])
    text = text.replace(old, new)


sub('    if name == "preview-102.txt":\n        assert f"ghi lúc {LABELS[\'AT\']} ngày".encode("utf-8") in data, name\n',
    '    if name == "preview-102.txt":\n        assert f"ghi lúc {LABELS[\'AT\']} ngày".encode("utf-8") in data, name\n'
    '    if name == "default-102.log":\n'
    '        data, WITHHELD[0] = re.subn(rb"\'password\': \'[0-9a-f]+\'", b"\'password\': \'<synthetic fixture value withheld>\'", data)\n'
    '        assert WITHHELD[0] >= 1, WITHHELD\n')
sub("copied = 0\nfor name, data in copies.items():", "copied = 0\nWITHHELD = [0]\nfor name, data in copies.items():")
sub('    "NOT run in this run: the PostgreSQL lab suite and mutations (no Python change);',
    '    f"the evidence copy of the default-suite log withholds {WITHHELD[0]} password values that pytest printed in the header of the failed test (random values of the fixture accounts in the throwaway SQLite database, not real credentials); the log in $W/logs keeps them; a later run of the suite should print tracebacks short.",\n'
    '    "NOT run in this run: the PostgreSQL lab suite and mutations (no Python change);')
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print("evidence tool patched: fixture passwords of the suite log are withheld in the copy")
