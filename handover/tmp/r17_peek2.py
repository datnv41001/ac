import json, sys
W, repo = sys.argv[1], sys.argv[2]
b = json.load(open(W + "/evidence/AD-35/cold/comparison.json", encoding="utf-8"))
print("== all_totals.default"); print(json.dumps(b["all_totals"]["default"], ensure_ascii=False)[:900])
print("== keys", list(b), len(b["briefs"]), len(b["frozen_briefs"]))
text = open(repo + "/docs/AMC-DECISION-PACKAGES.md", encoding="utf-8", newline="").read().replace("\r\n", "\n")
xd = text[text.index("## XD-02 ·"):text.index("## Số đo máy phát triển")]
print("== XD-02 table")
for line in xd.split("\n"):
    if line.startswith("|"):
        print("  ", line[:150].replace("\n", " "))
led = open(repo + "/docs/AMC-AUTO-DEV-LEDGER.md", encoding="utf-8", newline="").read().replace("\r\n", "\n")
ck = next(line for line in led.split("\n") if line.startswith("**Checkpoint cho lượt kế (ghi lúc "))
print("== checkpoint len", len(ck)); print("HEAD:", ck[:620]); print("TAIL:", ck[-380:])
