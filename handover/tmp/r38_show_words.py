import sys
text = open(sys.argv[1], encoding="utf-8").read()
for needle in sys.argv[2:]:
    i = text.find(needle)
    print("FOUND" if i >= 0 else "MISSING", "|", text[max(0, i-70):i+len(needle)+60].replace("\n", " ") if i >= 0 else needle)
