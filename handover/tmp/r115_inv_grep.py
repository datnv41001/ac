import sys, re, io

# Generic grep: args = specfile outfile
# spec format: lines; "#<comment>" skipped; "@@FILE <path>" starts a file section;
# other lines are Python regexes (case-insensitive, applied per line).
spec_path, out_path = sys.argv[1], sys.argv[2]
out = io.open(out_path, "w", encoding="utf-8")
cur_file = None
tasks = []
for raw in io.open(spec_path, "r", encoding="utf-8"):
    line = raw.rstrip("\n")
    if not line.strip() or line.startswith("#"):
        continue
    if line.startswith("@@"):
        cur_file = line[2:].strip()
        tasks.append((cur_file, []))
        continue
    tasks[-1][1].append(line)

for path, pats in tasks:
    out.write("=== %s ===\n" % path)
    try:
        with io.open(path, "r", encoding="utf-8") as f:
            for i, line in enumerate(f, 1):
                r = line.rstrip("\n")
                for p in pats:
                    if re.search(p, r, re.IGNORECASE):
                        out.write("L%d: %s\n" % (i, r))
                        break
    except Exception as e:
        out.write("ERROR: %s\n" % e)
    out.write("\n")
out.close()
print("done")
