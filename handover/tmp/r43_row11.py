"""The section 11 blocker row in the ledger and in the preview: first 160 chars, cells and pipe count."""
import sys
ledger, preview = sys.argv[1], sys.argv[2]
for name, path in (("LEDGER", ledger), ("PREVIEW", preview)):
    for line in open(path, encoding="utf-8", newline="").read().replace("\r\n", "\n").split("\n"):
        if line.startswith("| Chín dòng thiếu"):
            cells = line.split("|")
            print(name, "pipes", line.count("|"), "cells", len(cells), "chars", len(line))
            for cell in cells[:3]:
                print("   cell:", cell[:150])
