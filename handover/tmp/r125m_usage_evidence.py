"""Run 125 (main session), post-release: the usage of this run's agents measured from the application's own records (never from
a notification text or a summary): per-request usage summed from the model-io rollout files of the two subagents, cross-checked
against the completion events of the application log and against the agent folder's metadata; the main session's own turn read
from the application log (the cumulative token counter of its model requests since the turn started). Writes
evidence/AD-59/agents-usage-125.txt (key=value lines first, then the same in words). No id is written anywhere.
Usage: r125m_usage_evidence.py <app log jsonl> <main session id> <records rollout> <reader rollout> <records metadata.json>
       <reader reduced metadata copy> <W>"""
import json
import sys
from pathlib import Path

LOG, MAIN = Path(sys.argv[1]), sys.argv[2]
ROLL = {"records": Path(sys.argv[3]), "reader": Path(sys.argv[4])}
META = {"records": Path(sys.argv[5]), "reader": Path(sys.argv[6])}
W = Path(sys.argv[7])
TARGET = W / "evidence" / "AD-59" / "agents-usage-125.txt"
KEYS = ("inputTokens", "outputTokens", "totalTokens", "cacheReadTokens")
VOLATILE = ("MAIN_", "TURN_")


def load_json(path):
    return json.loads(path.read_bytes().decode("utf-8"))


def agent_id(rollout):
    """The agent id stands in the session id of the first model request of the rollout file."""
    for raw in rollout.read_bytes().decode("utf-8", errors="replace").split("\n"):
        if raw.strip():
            session = json.loads(raw)["sessionId"]
            assert session.startswith("sess_subagent_agent_"), session[:24]
            return session[len("sess_subagent_"):]
    raise AssertionError(f"{rollout.name}: no request")


def requests(rollout):
    rows = []
    for raw in rollout.read_bytes().decode("utf-8", errors="replace").split("\n"):
        if raw.strip():
            event = json.loads(raw)
            if event.get("type") == "model_io":
                usage = (event.get("response") or {}).get("usage") or {}
                rows.append((event["completedAt"], tuple(usage.get(k) for k in KEYS)))
    return rows


def total(rows):
    return [sum((r[1][i] or 0) for r in rows) for i in range(len(KEYS))]


def stamp(value):
    return value.replace("T", " ").replace("Z", " Z")


IDS = {name: agent_id(path) for name, path in ROLL.items()}
assert len(set(IDS.values())) == 2, "the two rollouts must belong to two agents"
events = []
for raw in LOG.read_bytes().decode("utf-8", errors="replace").split("\n"):
    if not raw.strip():
        continue
    try:
        event = json.loads(raw)
    except ValueError:
        continue
    if event.get("sessionId") == MAIN or event.get("event") == "subagent.background.completed":
        events.append(event)

# the main session's turn: from its latest turn.started
starts = [e["timestamp"] for e in events if e.get("sessionId") == MAIN and e.get("event") == "turn.started"]
assert starts, "no turn.started for the main session"
TURN = max(starts)
mine = [e for e in events if e.get("sessionId") == MAIN and e.get("timestamp", "") >= TURN]
counted = [e for e in mine if e.get("event") == "model.request.completed"
           and isinstance((e.get("context") or {}).get("totalTokens"), int)]
values = [e["context"]["totalTokens"] for e in counted]
assert values == sorted(values), "the token counter of the main session is not cumulative (it dropped)"
MAIN_TOKENS = values[-1]
MAIN_FIRST, MAIN_LAST = counted[0]["timestamp"], counted[-1]["timestamp"]
MAIN_REQUESTS = sum(1 for e in mine if e.get("event") == "model.request.started")
MAIN_TOOLS = sum(1 for e in mine if e.get("event") == "tool.call.started")
MAIN_COMPACTS = sum(1 for e in mine if e.get("event") == "compact.auto.completed")
MAIN_AGENTS = sum(1 for e in mine if e.get("event") == "subagent.background.started")


def completed(name):
    hits = [e for e in events if e.get("event") == "subagent.background.completed"
            and (e.get("context") or {}).get("agentId") == IDS[name]]
    assert hits, f"no completion event for the {name}"
    return hits


out = {}
# the reader: one session
rows = requests(ROLL["reader"])
sums = total(rows)
hit = completed("reader")
assert len(hit) == 1, len(hit)
meta = load_json(META["reader"])
assert hit[0]["context"]["totalTokens"] == sums[2], (hit[0]["context"]["totalTokens"], sums[2])
assert meta["totalTokens"] == sums[2], meta
assert meta["totalToolUseCount"] == hit[0]["context"]["totalToolUseCount"], meta
assert meta["totalDurationMs"] == hit[0]["durationMs"], meta
out["READER"] = dict(requests=len(rows), tokens=sums[2], input=sums[0], output=sums[1], cache_read=sums[3],
                     tools=meta["totalToolUseCount"], ms=meta["totalDurationMs"], first=rows[0][0], last=rows[-1][0])

# the records agent: a first session that stopped, then the resumed session
rows = requests(ROLL["records"])
hits = completed("records")
assert len(hits) == 2, len(hits)
BOUNDARY = hits[0]["timestamp"]
before = [r for r in rows if r[0] < BOUNDARY]
after = [r for r in rows if r[0] > BOUNDARY]
assert len(before) + len(after) == len(rows), (len(before), len(after), len(rows))
b, a = total(before), total(after)
assert hits[0]["context"]["totalTokens"] == b[2], (hits[0]["context"]["totalTokens"], b[2])
meta = load_json(META["records"])
assert meta["totalTokens"] == a[2], (meta["totalTokens"], a[2])
assert meta["totalToolUseCount"] == hits[1]["context"]["totalToolUseCount"], meta
assert meta["totalDurationMs"] == hits[1]["durationMs"], meta
assert meta["createdAt"] == min(hits[1]["timestamp"], meta["createdAt"]) and meta["createdAt"] > BOUNDARY, meta["createdAt"]
out["RECORDS_FIRST"] = dict(requests=len(before), tokens=b[2], input=b[0], output=b[1], cache_read=b[3],
                            tools=hits[0]["context"]["totalToolUseCount"], ms=hits[0]["durationMs"],
                            first=before[0][0], last=before[-1][0])
out["RECORDS_RESUMED"] = dict(requests=len(after), tokens=a[2], input=a[0], output=a[1], cache_read=a[3],
                              tools=meta["totalToolUseCount"], ms=meta["totalDurationMs"],
                              first=after[0][0], last=after[-1][0])
SUB = sum(out[k]["tokens"] for k in out)
REQUESTS = sum(out[k]["requests"] for k in out)
TOOLS = sum(out[k]["tools"] for k in out)

R, F1, F2 = out["READER"], out["RECORDS_FIRST"], out["RECORDS_RESUMED"]
kv = [
    f"TURN_STARTED_UTC={TURN}",
    f"MAIN_TOKENS={MAIN_TOKENS}",
    f"MAIN_AS_OF_UTC={MAIN_LAST}",
    f"MAIN_REQUESTS={MAIN_REQUESTS}",
    f"MAIN_TOOL_CALLS={MAIN_TOOLS}",
    f"MAIN_COMPACTIONS={MAIN_COMPACTS}",
    f"MAIN_SUBAGENTS_STARTED={MAIN_AGENTS}",
    f"READER_TOKENS={R['tokens']}",
    f"READER_INPUT={R['input']}",
    f"READER_CACHE_READ={R['cache_read']}",
    f"READER_OUTPUT={R['output']}",
    f"READER_REQUESTS={R['requests']}",
    f"READER_TOOL_USES={R['tools']}",
    f"READER_MS={R['ms']}",
    f"RECORDS_FIRST_TOKENS={F1['tokens']}",
    f"RECORDS_FIRST_INPUT={F1['input']}",
    f"RECORDS_FIRST_CACHE_READ={F1['cache_read']}",
    f"RECORDS_FIRST_OUTPUT={F1['output']}",
    f"RECORDS_FIRST_REQUESTS={F1['requests']}",
    f"RECORDS_FIRST_TOOL_USES={F1['tools']}",
    f"RECORDS_FIRST_MS={F1['ms']}",
    f"RECORDS_FIRST_FIRST_UTC={F1['first']}",
    f"RECORDS_FIRST_LAST_UTC={F1['last']}",
    f"RECORDS_FIRST_COMPLETED_UTC={BOUNDARY}",
    f"RECORDS_RESUMED_TOKENS={F2['tokens']}",
    f"RECORDS_RESUMED_INPUT={F2['input']}",
    f"RECORDS_RESUMED_CACHE_READ={F2['cache_read']}",
    f"RECORDS_RESUMED_OUTPUT={F2['output']}",
    f"RECORDS_RESUMED_REQUESTS={F2['requests']}",
    f"RECORDS_RESUMED_TOOL_USES={F2['tools']}",
    f"RECORDS_RESUMED_MS={F2['ms']}",
    f"SUBAGENT_TOKENS={SUB}",
    f"SUBAGENT_REQUESTS={REQUESTS}",
    f"SUBAGENT_TOOL_USES={TOOLS}",
]
words = [
    "Usage of the agents of AMC run 125, measured after the release from the application's own records",
    "(tool tmp/r125m_usage_evidence.py). No id is written here.",
    "«tokens» is the application's totalTokens of a model request (input + output; the input counts the cached input tokens",
    "too). The sums per request of the model-io rollout files of the subagents equal the numbers of the application's",
    "completion events and of the agent folder's metadata (asserted by the tool): the numbers below are cross-checked,",
    "not copied from a notification.",
    "",
    f"Main session (the application log: cumulative token counter of its model requests since the turn started at {stamp(TURN)}):",
    f"  {MAIN_TOKENS} tokens as of {stamp(MAIN_LAST)} (the turn goes on while this file is written and reported),",
    f"  {MAIN_REQUESTS} model requests, {MAIN_TOOLS} tool calls ({MAIN_AGENTS} of them launched the subagents),",
    f"  {MAIN_COMPACTS} automatic context compactions. The counter counts this turn only (run 125 from its arrival).",
    "",
    f"Ledger reader, one session ({stamp(R['first'])} to {stamp(R['last'])}): {R['tokens']} tokens = input {R['input']}",
    f"  (cache read {R['cache_read']}) + output {R['output']}; {R['requests']} model requests; {R['tools']} tool uses; {R['ms']} ms.",
    "",
    f"Records agent, first session ({stamp(F1['first'])} to {stamp(F1['last'])}; it stopped on a wrong clock reading):",
    f"  {F1['tokens']} tokens = input {F1['input']} (cache read {F1['cache_read']}) + output {F1['output']}; {F1['requests']} model",
    f"  requests; {F1['tools']} tool uses; {F1['ms']} ms. The agent folder of the application holds the resumed session only;",
    "  this session stands in the completion event of the application log of 17/12/2026.",
    f"Records agent, resumed session ({stamp(F2['first'])} to {stamp(F2['last'])}): {F2['tokens']} tokens = input {F2['input']}",
    f"  (cache read {F2['cache_read']}) + output {F2['output']}; {F2['requests']} model requests; {F2['tools']} tool uses; {F2['ms']} ms.",
    "  The number of the resumed session does NOT include the first session (two separate sums).",
    "",
    f"Subagents together: {SUB} tokens, {REQUESTS} model requests, {TOOLS} tool uses.",
    "Model calls of the PRODUCT (amc-auto-model): none in this run (closing-facts-125.json).",
]
text = "\n".join(kv + [""] + words) + "\n"
new = dict(line.split("=", 1) for line in kv)
if TARGET.exists():
    old = dict(line.split("=", 1) for line in TARGET.read_text(encoding="utf-8").split("\n\n")[0].split("\n") if "=" in line)
    # every stable number on disk must equal the new computation; the main-session lines are an «as of» reading and may grow
    for key, value in old.items():
        if not key.startswith(VOLATILE):
            assert new[key] == value, f"{key} changed on disk: {value} vs {new[key]}"
    TARGET.write_text(text, encoding="utf-8", newline="\n")
    print("rewritten, stable numbers equal:", TARGET.name, len(text), "chars")
else:
    TARGET.write_text(text, encoding="utf-8", newline="\n")
    print("written", TARGET.name, len(text), "chars")
print("\n".join(kv))
