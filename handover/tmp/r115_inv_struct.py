import sys, io, re
path = sys.argv[1]
out = io.open(sys.argv[2], "w", encoding="utf-8")
with io.open(path, "r", encoding="utf-8") as f:
    for i, line in enumerate(f, 1):
        r = line.rstrip("\n")
        if re.match(r"^#{1,3} ", r) or re.match(r"^\| (AD-|Kiểm thử|Sàn test|Hành trình)", r):
            out.write("L%d: %s\n" % (i, r[:300]))
out.close()
print("done")
