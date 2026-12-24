import json, sys
rows = open(sys.argv[1], encoding="utf-8", newline="").read().replace("\r\n", "\n").split("\n")
start = next(n for n, r in enumerate(rows) if r.startswith("## ") and "AD-05" in r) if any(r.startswith("## ") and "AD-05" in r for r in rows) else next(n for n, r in enumerate(rows) if "Dòng thêm bởi AD-05" in r)
end = next(n for n, r in enumerate(rows) if r.startswith("## Kiểm lại"))
print("matrix section lines", start, "to", end)
table = [n for n in range(start, end) if rows[n].startswith("|")]
print("table lines in section:", len(table), "| first table line:", rows[table[0]][:160] if table else None)
print("table separator:", rows[table[0] + 1][:120] if table else None)
for n in range(max(table[-1] - 6, start), end):
    print("  ", n + 1, "|", rows[n][:150])
spec = json.load(open(sys.argv[2], encoding="utf-8"))
print("spec keys:", list(spec))
for key in ("tag", "log_prefix", "item", "run", "test_file", "brief_heading", "numbers_below", "codes", "matrix_names_test"):
    print("  ", key, "=", json.dumps(spec.get(key), ensure_ascii=False)[:160])
print("matrix entries:", len(spec["matrix"]), "| first starts:", spec["matrix"][0][:60])
print("brief keys:", list(spec["brief"]), "| lessons:", len(spec["lessons"]))
