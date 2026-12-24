"""Extract verbatim quotes for the r95 report. Usage: r95_extract.py <orig_md> <wrapped_txt> <outdir>"""
import re, sys, os
orig, wrapped, outdir = sys.argv[1], sys.argv[2], sys.argv[3]
lines = open(orig, encoding="utf-8").read().split("\n")

def w(name, text):
    with open(os.path.join(outdir, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)

wlines = open(wrapped, encoding="utf-8").read().split("\n")
last = wlines[-1] if wlines[-1] != "" else wlines[-2]
w("r95-out-last100.txt", "LASTLINE_CHARS=%d\nFIRST100=%s" % (len(last), last[:100]))

hm = [l for l in lines if l.startswith("| Hạng mục đang làm |")]
w("r95-out-hangmuc.txt", "COUNT=%d\n%s" % (len(hm), hm[0]))

vk = [l for l in lines if l.startswith("| Việc kế |")]
w("r95-out-vieke.txt", "COUNT=%d\nLEN=%d\nLAST400=%s" % (len(vk), len(vk[0]), vk[0][-400:]))

pats = ["IN_PROGRESS", "BLOCKED-OWNER", "BLOCKED-TECHNICAL"]
res = []
for l in lines:
    if re.match(r"^\| AD-\d+ \|", l):
        tail = l.rstrip()
        for p in pats:
            if tail.endswith("| " + p + " |") or tail.endswith("| " + p):
                res.append("STATUS=%s\nFIRST120=%s\n" % (p, l[:120]))
w("r95-out-status.txt", "\n".join(res) if res else "NONE")

occ = [(i+1, l[:100]) for i, l in enumerate(lines) if "BLOCKED-TECHNICAL" in l]
w("r95-out-bt-occ.txt", "\n".join("orig-line %d: %s" % o for o in occ) if occ else "NONE")

ck = [l for l in lines if l.startswith("**Checkpoint cho lượt kế")]
c = ck[0]
i1 = c.find("Việc ưu tiên:")
j1 = c.find("Thứ tự:", i1)
q1 = c[i1:j1 + len("Thứ tự:")]
i2 = c.find("Còn nợ từ phần hai:")
j2 = c.find(".", i2)
q2 = c[i2:j2 + 1]
w("r95-out-checkpoint.txt", "COUNT=%d\nQ1=%s\nQ2=%s" % (len(ck), q1, q2))
print("EXTRACT_OK")
