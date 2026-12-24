import json, sys
for path in sys.argv[1:]:
    heading = json.load(open(path, encoding="utf-8"))["brief_heading"]
    print(len(path) > 70 and "..." + path[-34:] or path, "| long:", "ma trận của AD-04" in heading, "| len:", len(heading))
