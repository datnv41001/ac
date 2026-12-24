import sys, io, re
src = r"C:/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01/main/docs/AMC-AUTO-DEV-ARCHIVE.md"
out = io.open(sys.argv[1], "w", encoding="utf-8")
lines = io.open(src, "r", encoding="utf-8").read().splitlines()

out.write("===== AD-08 SHEET (lines 1419-1447) =====\n")
for i in range(1419, 1448):
    out.write("L%d: %s\n" % (i, lines[i-1]))
out.write("\n===== PART B DECISION ROWS matching keywords (lines 543-688) =====\n")
for i in range(543, 689):
    r = lines[i-1]
    if re.search(r"AD-08|SAA-05|billing|thanh toán|hóa đơn|thuế", r, re.I):
        out.write("L%d: %s\n\n" % (i, r))
out.close()
print("done")
