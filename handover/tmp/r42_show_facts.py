import json, sys
f = json.load(open(sys.argv[1], encoding="utf-8"))
keep = ["runs", "first", "last", "minutes", "total", "mean", "longest", "over20", "excluded", "longest_runs", "steady_total", "steady_runs", "steady_mean", "suite_runs", "suite_seconds", "suite_total", "suite_min", "suite_max", "not_red_rows", "inventory_rows", "model_zero_runs", "commits", "kinds", "by", "test_total", "test_files", "lessons_now", "lessons_then", "previous_total", "ad05_rows", "new_routes", "called_routes", "called_in_tests", "called_tests"]
for key in keep:
    print(key, "=", json.dumps(f[key], ensure_ascii=False))
print("growth =", json.dumps(f["growth"]))
r = dict(f["row3"]); extra = r.pop("extra")
print("row3 =", json.dumps(r))
for k, v in extra.items():
    print("   extra", k, v)
print("uncalled =", json.dumps(f["uncalled_routes"]))
