"""Why one role sees two inputs on one brief: per-run digests, outputs, and the differing message text. Read-only.
Usage: ad35_diff.py <evidence folder> <case id>"""
import difflib, hashlib, json, sys
folder, key = sys.argv[1], sys.argv[2]
runs = {number: json.loads(open(f"{folder}/run-{key}-{number}.json", encoding="utf-8").read()) for number in (1, 2, 3)}
for skill in ("c3_skills_director", "c3_skills_research", "c3_skills_strategy"):
    print(f"== {skill}")
    for number, run in runs.items():
        attempts = [a for a in run["attempts"] if a["skill"] == skill]
        for attempt in attempts:
            raw = json.dumps(attempt.get("raw_output"), sort_keys=True, ensure_ascii=False)
            print(f"   run {number}: input {attempt['input_digest'][:10]} | request {attempt['request_digest'][:10]} | out {attempt.get('output_tokens')} | output {hashlib.sha256(raw.encode()).hexdigest()[:10]} | error {attempt.get('error')}")
    outputs = {hashlib.sha256(json.dumps(a.get("raw_output"), sort_keys=True, ensure_ascii=False).encode()).hexdigest() for run in runs.values() for a in run["attempts"] if a["skill"] == skill}
    print("   distinct outputs:", len(outputs))
first = runs[1]["attempts"]
by_skill = {a["skill"]: a for a in first}
reference = [a for a in runs[1]["attempts"] if a["skill"] == "c3_skills_strategy"][0]
for number in (2, 3):
    other = [a for a in runs[number]["attempts"] if a["skill"] == "c3_skills_strategy"][0]
    if other["input_digest"] == reference["input_digest"]:
        continue
    left = json.dumps(reference["messages"], ensure_ascii=False, indent=1).splitlines()
    right = json.dumps(other["messages"], ensure_ascii=False, indent=1).splitlines()
    print(f"== strategy messages, run 1 against run {number}: {len(left)} vs {len(right)} lines")
    shown = 0
    for line in difflib.unified_diff(left, right, lineterm="", n=0):
        if line.startswith(("---", "+++", "@@")):
            continue
        print("   " + line[:400])
        shown += 1
        if shown >= 16:
            print("   …")
            break
