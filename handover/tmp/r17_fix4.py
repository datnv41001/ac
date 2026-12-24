import sys
path = sys.argv[1]
text = open(path, encoding="utf-8", newline="").read()
old = 'LEDGER, ARCHIVE = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md"'
assert text.count(old) == 1
text = text.replace(old, 'LEDGER, ARCHIVE = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md"\nLESSONS = "docs/AMC-AUTO-DEV-LESSONS.md"  # the lessons file may be new or changed since run 17')
old = "assert sorted(changed) == sorted([LEDGER, ARCHIVE]), changed"
assert text.count(old) == 1
text = text.replace(old, "assert sorted(changed) in (sorted([LEDGER, ARCHIVE]), sorted([LEDGER, ARCHIVE, LESSONS])), changed")
open(path, "w", encoding="utf-8", newline="").write(text)
print("guard patched")
