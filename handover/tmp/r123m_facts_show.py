# r123m_facts_show.py — run 123 (main session): print the review facts JSON compactly. Usage: r123m_facts_show.py <json>
import json, sys
f = json.load(open(sys.argv[1], encoding="utf-8"))
for d in f["runs"]:
    print(d["run"], d["date"], d["start"], d["end"], "| lock", d["minutes"], "| gap", d["gap_before_min"], "| commits", d["commits"], "| next:", d["next_head"][:70])
print("total", f["lock_total_min"], "avg", f["lock_avg_min"], "max", f["lock_max_min"], f["lock_max_runs"], "min", f["lock_min_min"], f["lock_min_runs"])
print("gaps", f["gaps_min"])
print("git", f["base"], f["commits_in_window"], "records", f["commits_records"], "sheet", f["commits_sheet"], f["diff_all"], f["diff_code"], f["diff_docs"])
for x in f["floors_newest_first"]:
    print(x)
print("rows naming their label:", f["rows_naming_their_label"])
print("logs per label:", f["logs_naming_each_label"])
print("ledger growth chars", f["ledger_growth_chars"], "| archive growth chars", f["archive_growth_chars"])
print("lessons", f["lessons_base"], "->", f["lessons_head"], "| counters base", f["counters_base"], "| items", f["items_base"], f["items_head"])
print("subjects:")
for s in reversed(f["commit_subjects"]):
    print("  ", s[:112])
