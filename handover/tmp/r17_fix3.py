import sys
path = sys.argv[1]
text = open(path, encoding="utf-8", newline="").read()
old = '            found.append("ROW WITHOUT ITS CLOSING PIPE")\n'
assert text.count(old) == 1
text = text.replace(old, old + '        if line.rstrip().endswith("| |"):\n            found.append("EMPTY LAST CELL")\n')
open(path, "w", encoding="utf-8", newline="").write(text)
print("patched")
