import sys, io, re
src = r"C:/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01/main/docs/AMC-AUTO-DEV-LEDGER.md"
out = io.open(sys.argv[1], "w", encoding="utf-8")
lines = io.open(src, "r", encoding="utf-8").read().splitlines()

def w(tag, n, text):
    out.write("[%s] L%d: %s\n\n" % (tag, n, text))

# Full rows wanted verbatim
for n in (21, 141, 168, 191, 193, 326, 379):
    w("FULL", n, lines[n-1])

# Section 9 (L232-271): rows mentioning AD-60, Giai đoạn, M3
for i in range(232, 272):
    r = lines[i-1]
    if re.search(r"AD-60|Giai đoạn|M3", r):
        w("S9", i, r)

# Section 10 (L272-307) rows mentioning the keywords
for i in range(272, 308):
    r = lines[i-1]
    if re.search(r"AD-08|SAA-05|billing|thanh toán|hóa đơn|thuế|browser_billing", r, re.I):
        w("S10", i, r)

# Section 11 (L308-370) rows mentioning the keywords
for i in range(308, 371):
    r = lines[i-1]
    if re.search(r"AD-08|SAA-05|billing|thanh toán|hóa đơn|thuế|browser_billing", r, re.I):
        w("S11", i, r)

# Section 12 hành trình row L383 and any other Kiểm thử mentions of billing
w("S12", 383, lines[382])
out.close()
print("done")
