import re, sys
raw = open(sys.argv[1], "rb").read()
text = raw.decode("utf-8")
print("bytes", len(raw), "crlf", raw.count(b"\r\n"), "bare lf", raw.count(b"\n") - raw.count(b"\r\n"), "ends with newline", raw.endswith(b"\n"))
rows = text.split("\r\n")
numbered = [line for line in rows if re.match(r"^\d+\. ", line)]
print("lines", len(rows) - 1, "numbered", len(numbered), "lower-case starts", sum(line[4].islower() for line in numbered))
print("numbers ok", [int(line.split(".")[0]) for line in numbered] == list(range(1, 35)))
print("braces", re.findall(r"\{[A-Za-z_0-9]+\}", text), "double spaces", len(re.findall(r"[^\s]  +[^\s]", text)))
print(rows[2][:420])
for n in (1, 27, 28, 29, 30):
    print(n, numbered[n - 1][:110])
