"""Run 131 (main session, post-release): repair of tmp/r131m_usage_evidence.py — the tool of run 130 knows only finished agents.
The records agent of run 131 STOPPED on the usage limit of the model provider (status failed: no completion event, no totals in
its metadata), so the tool would stop at its own assertion. An agent with status failed is now reported with its true state:
tokens = the application's cumulative counter at its last completed request (asserted to equal the completion event for every
finished agent), requests and tool uses = the counts it started (the application log's events of the agents' own sessions are
read too). Nothing is inferred for the request that failed.
Usage: r131m_fix_usage.py <tmp dir>"""
import ast
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "r131m_usage_evidence.py"
t = path.read_text(encoding="utf-8")
WORDS_LINE = '''        words += [f"{role} agent, {which} ({stamp(s['first'])} to {stamp(s['last'])}): {s['tokens']} tokens" + composition + f"{s['tools']} tool uses; {s['ms']} ms."]\n'''
EDITS = [
    ('''assert len({a["id"] for a in AGENTS.values()}) == len(AGENTS), "every agent has its own id"\n''',
     '''assert len({a["id"] for a in AGENTS.values()}) == len(AGENTS), "every agent has its own id"
SUB_IDS = {"sess_subagent_" + a["id"] for a in AGENTS.values()}\n'''),
    ('''    if event.get("sessionId") == MAIN or event.get("event") == "subagent.background.completed":\n''',
     '''    if event.get("sessionId") == MAIN or event.get("sessionId") in SUB_IDS or event.get("event") in ("subagent.background.completed", "subagent.background.failed"):\n'''),
    ('''    meta = load_json(Path(spec["meta"]))
    assert meta["status"] == "completed", (role, meta["status"])
    hits = [e for e in events if e.get("event") == "subagent.background.completed" and (e.get("context") or {}).get("agentId") == spec["id"]]
    assert hits, f"no completion event for the {role}"
''',
     '''    meta = load_json(Path(spec["meta"]))
    hits = [e for e in events if e.get("event") == "subagent.background.completed" and (e.get("context") or {}).get("agentId") == spec["id"]]
    own = [e for e in events if e.get("sessionId") == "sess_subagent_" + spec["id"]]
    counters = [e for e in own if e.get("event") == "model.request.completed" and isinstance((e.get("context") or {}).get("totalTokens"), int)]
    assert counters and [e["context"]["totalTokens"] for e in counters] == sorted(e["context"]["totalTokens"] for e in counters), (role, "the agent's token counter")
    started = sum(1 for e in own if e.get("event") == "model.request.started")
    tool_calls = sum(1 for e in own if e.get("event") == "tool.call.started")
    if meta["status"] == "failed":
        # an agent that STOPPED has no completion event and no totals in its metadata: its tokens are the application's cumulative
        # counter at its LAST COMPLETED request (the counter the completion event of a finished agent carries — asserted below for
        # every finished agent); its requests and tool uses are the counts it started; the failed request counts nowhere
        failed = [e for e in events if e.get("event") == "subagent.background.failed" and (e.get("context") or {}).get("agentId") == spec["id"]]
        assert len(failed) == 1 and not hits, (role, len(failed), len(hits))
        error = str(failed[0]["context"].get("errorMessage") or meta.get("error") or "")
        began = datetime.fromisoformat(meta["createdAt"].replace("Z", "+00:00"))
        ended = datetime.fromisoformat(meta["completedAt"].replace("Z", "+00:00"))
        sums = total(rows)
        full = bool(rows) and sums[2] == counters[-1]["context"]["totalTokens"]
        out[role] = [dict(requests=started, tokens=counters[-1]["context"]["totalTokens"], input=sums[0] if full else None, output=sums[1] if full else None,
                          cache_read=sums[3] if full else None, tools=tool_calls, ms=int((ended - began).total_seconds() * 1000), first=meta["createdAt"],
                          last=counters[-1]["timestamp"], per_request=full,
                          partial=None if full or not rows else dict(requests=len(rows), tokens=sums[2], input=sums[0], output=sums[1], cache_read=sums[3]),
                          status="failed", ended=meta["completedAt"], error=error.split(".")[0], requests_completed=len(counters),
                          requests_failed=sum(1 for e in own if e.get("event") == "model.request.failed"))]
        continue
    assert meta["status"] == "completed", (role, meta["status"])
    assert hits, f"no completion event for the {role}"
'''),
    ('''    last = sessions[-1]
    assert meta["totalTokens"] == last["tokens"] and meta["totalToolUseCount"] == last["tools"] and meta["totalDurationMs"] == last["ms"], (role, meta)
''',
     '''    last = sessions[-1]
    assert meta["totalTokens"] == last["tokens"] and meta["totalToolUseCount"] == last["tools"] and meta["totalDurationMs"] == last["ms"], (role, meta)
    assert hits[-1]["context"]["totalTokens"] == counters[-1]["context"]["totalTokens"] and last["tokens"] == counters[-1]["context"]["totalTokens"], (role, "completion event vs the token counter")
    assert last["tools"] == tool_calls, (role, "tool uses of the completion event vs the started tool calls of the application log")
'''),
    ('''         "and of the agent folders' metadata (asserted by the tool): cross-checked, not copied from a notification.", "",\n''',
     '''         "and of the agent folders' metadata (asserted by the tool). An agent that STOPPED before finishing (status failed in the application) has no completion event:",
         "its tokens are the application's cumulative counter at its last completed request — the same counter the completion event of a finished",
         "agent carries, asserted for every finished agent — and its requests and tool uses are the counts of those it started.", "",\n'''),
]
for n, (old, new) in enumerate(EDITS, 1):
    assert t.count(old) == 1, (n, t.count(old), old[:80])
    t = t.replace(old, new)
a = t.index('''        which = "one session" if len(sessions) == 1 else f"session {index} of {len(sessions)}"\n''') + len('''        which = "one session" if len(sessions) == 1 else f"session {index} of {len(sessions)}"\n''')
b = t.index(WORDS_LINE)
comp = t[a:b]
assert comp.startswith('''        composition = (f" = input''') and comp.count("\n") == 5, (comp.count("\n"), comp[:70])
indented = "".join(("    " + line if line.strip() else line) for line in comp.splitlines(keepends=True))
NEW = '''        if s.get("status") == "failed":
            local = datetime.fromisoformat(s["ended"].replace("Z", "+00:00")).astimezone(timezone(timedelta(hours=7))).strftime("%H:%M:%S %d/%m/%Y")
            kv += [f"{tag}_STATUS=failed", f"{tag}_ENDED_UTC={s['ended']}", f"{tag}_ENDED_LOCAL={local}", f"{tag}_ERROR={s['error']}",
                   f"{tag}_REQUESTS_COMPLETED={s['requests_completed']}", f"{tag}_REQUESTS_FAILED={s['requests_failed']}"]
            composition = (f" — the agent STOPPED at {local} (machine time, +07:00) on «{s['error']}»: no completion event and no totals in its metadata; "
                           f"{s['tokens']} tokens are the application's cumulative counter at its last completed request ({stamp(s['last'])}); "
                           f"{s['requests']} model requests started ({s['requests_completed']} completed, {s['requests_failed']} failed); "
                           + ("the per-request sums of its model-io file equal this counter; " if s["per_request"] else
                              "the per-request sums of its model-io file are kept apart as PARTIAL (they do not equal this counter); " if s.get("partial") else "no per-request record; "))
        else:
            kv += [f"{tag}_STATUS=completed"]
''' + indented + WORDS_LINE
t = t[:a] + NEW + t[b + len(WORDS_LINE):]
ast.parse(t)
path.write_text(t, encoding="utf-8", newline="\n")
print(f"r131m_usage_evidence.py repaired: {len(EDITS)} edits + the status branch in the output; {len(t.splitlines())} lines")
