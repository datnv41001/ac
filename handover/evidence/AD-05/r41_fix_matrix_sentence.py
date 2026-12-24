"""The matrix paragraph named the third inventory twice: the same cut in the specification and in the written document."""
import json, sys
repo, before, after = sys.argv[1], sys.argv[2], sys.argv[3]
old = json.load(open(before, encoding="utf-8"))
new = json.load(open(after, encoding="utf-8"))
CUT = "kiểm kê lần ba của dòng 3 theo kiểu trường và mô hình lồng: "
rest = lambda spec: {key: value for key, value in spec.items() if key != "matrix"}
assert rest(old) == rest(new), "something other than the matrix paragraph changed"
assert old["matrix"][1:] == new["matrix"][1:] and len(new["matrix"]) == 2
assert old["matrix"][0].count(CUT) == 1, old["matrix"][0].count(CUT)
assert new["matrix"][0] == old["matrix"][0].replace(CUT, ""), "the cut in the specification is not the expected one"
path = repo + "/docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
text = open(path, encoding="utf-8", newline="").read()
assert text.count(CUT) == 1, text.count(CUT)
open(path, "w", encoding="utf-8", newline="").write(text.replace(CUT, ""))
after_text = open(path, encoding="utf-8", newline="").read()
assert after_text == text.replace(CUT, "") and len(after_text) == len(text) - len(CUT)
print("one cut in the specification, the same one cut in the document;", len(CUT), "characters removed")
