"""Run 133 (main session), post-release: the usage of this run's agents measured from the application's own records (never from
a notification text or a summary): per-request usage summed from the model-io rollout files of the subagents, cross-checked
against the completion events (`subagent.background.completed`) of the application log and against each agent folder's
metadata; the main session's own turns read from the application log. Writes evidence/AD-61/agents-usage-133.txt (key=value
lines first, then the same in words). No id is written anywhere. A role with several completion events (a stopped agent that
was resumed) is reported per session.
The main session: the application's token counter is PER TURN (it restarts at every turn.started). A run that spans several
turns (a later scheduled arrival of the same run while it was being prepared, the completion notifications of background
tasks) is the SUM of the last counter value of each of its turns. Every model request belongs to the turn whose start is the
latest before it (model: tmp/r126m_usage_evidence.py, which split on the drops of the counter and so needed every turn to
hold a request); inside one turn the counter may only grow (asserted). The first turn of the run is the first turn.started
after the release of the run before (labels-132.txt: its lock day and its release time; machine time +07:00); the turn
markers of the day before are read from the application log of that day when it exists.
Usage: r133m_usage_evidence.py <app log jsonl> <main session id> <W> <agents.json>
       agents.json: {"reader": {"rollout": "<model-io jsonl>", "meta": "<metadata.json>", "per_request": {...}, "tool_uses": n}, "facts": {...}, "records": {...}}"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

LOG, MAIN, W, AGENTS = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
TARGET = W / "evidence" / "AD-61" / "agents-usage-133.txt"
TARGET.parent.mkdir(parents=True, exist_ok=True)  # run 133 opens the folder of its item
FACTS = sorted(TARGET.parent.glob("*facts-133.json"))
assert len(FACTS) == 1, FACTS  # the facts file of the records tool (run 115 and run 132 wrote closing-facts-<run>.json)
CALLS = json.loads(FACTS[0].read_bytes().decode("utf-8"))["calls"]  # before, after, used: measured by part A, never typed
KEYS = ("inputTokens", "outputTokens", "totalTokens", "cacheReadTokens")
VOLATILE = ("MAIN_", "TURN_")


def load_json(path):
    return json.loads(path.read_bytes().decode("utf-8"))


def agent_id(rollout):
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


AGENTS = {role: {"id": agent_id(Path(spec["rollout"])) if spec.get("rollout") else load_json(Path(spec["meta"]))["agentId"], **spec}
          for role, spec in load_json(AGENTS).items()}
assert len({a["id"] for a in AGENTS.values()}) == len(AGENTS), "every agent has its own id"
SUB_IDS = {"sess_subagent_" + a["id"] for a in AGENTS.values()}
events = []
for raw in LOG.read_bytes().decode("utf-8", errors="replace").split("\n"):
    if not raw.strip():
        continue
    try:
        event = json.loads(raw)
    except ValueError:
        continue
    if event.get("sessionId") == MAIN or event.get("sessionId") in SUB_IDS or event.get("event") in ("subagent.background.completed", "subagent.background.failed"):
        events.append(event)

# the main session's turns of THIS run: the first turn.started after the release of the run before
prev = dict(line.split("=", 1) for line in (W / "evidence" / "AD-61" / "labels-132.txt").read_text(encoding="utf-8").split("\n") if "=" in line)  # the labels of the run before stay in the folder of ITS item
BOUND = datetime.fromisoformat(prev["LOCK_STARTED"][:10] + "T" + prev["RELEASE"]).replace(tzinfo=timezone(timedelta(hours=7)))
BOUND_UTC = BOUND.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
starts = [e["timestamp"] for e in events if e.get("sessionId") == MAIN and e.get("event") == "turn.started"]
DAY = datetime.strptime(LOG.stem[-10:], "%Y-%m-%d")
PREVLOG = LOG.with_name(LOG.name.replace(LOG.stem[-10:], (DAY - timedelta(days=1)).strftime("%Y-%m-%d")))
if PREVLOG.exists():  # the turn markers of the day before (the log rotates at local midnight)
    for raw in PREVLOG.read_bytes().decode("utf-8", errors="replace").split("\n"):
        if not raw.strip():
            continue
        try:
            event = json.loads(raw)
        except ValueError:
            continue
        if event.get("sessionId") == MAIN and event.get("event") == "turn.started":
            starts.append(event["timestamp"])
starts = sorted(s for s in starts if s > BOUND_UTC)
assert starts, "no turn.started of the main session after the release of run 132"
assert len(starts) == len(set(starts)), "a turn.started stamp stands twice"
TURN = starts[0]
mine = [e for e in events if e.get("sessionId") == MAIN and e.get("timestamp", "") >= TURN]
counted = [e for e in mine if e.get("event") == "model.request.completed"
           and isinstance((e.get("context") or {}).get("totalTokens"), int)]
assert all(counted[i]["timestamp"] <= counted[i + 1]["timestamp"] for i in range(len(counted) - 1)), "the requests are not in time order"
per_turn = [[] for _ in starts]
for e in counted:  # the request belongs to the turn whose start is the latest before it
    index = max(i for i, start in enumerate(starts) if start <= e["timestamp"])
    per_turn[index].append(e)
for index, part in enumerate(per_turn):
    values = [e["context"]["totalTokens"] for e in part]
    assert values == sorted(values), (index + 1, "the cumulative counter dropped inside one turn")
assert per_turn[-1], "the last turn holds no model request"
segments = per_turn
TURN_TOKENS = [part[-1]["context"]["totalTokens"] if part else 0 for part in per_turn]
TURN_LAST = [part[-1]["timestamp"] if part else "-" for part in per_turn]
MAIN_FIRST, MAIN_LAST = counted[0]["timestamp"], counted[-1]["timestamp"]
MAIN_TOKENS = sum(TURN_TOKENS)
MAIN_REQUESTS = sum(1 for e in mine if e.get("event") == "model.request.started")
MAIN_TOOLS = sum(1 for e in mine if e.get("event") == "tool.call.started")
MAIN_COMPACTIONS = sum(1 for e in mine if e.get("event") == "compact.auto.completed")
MAIN_AGENTS = sum(1 for e in mine if e.get("event") == "subagent.background.started")

out = {}
for role, spec in AGENTS.items():
    rows = requests(Path(spec["rollout"])) if spec.get("rollout") else []
    meta = load_json(Path(spec["meta"]))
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
    if not spec.get("rollout"):
        # the application keeps only its newest model-io files: when the per-request file of an agent is gone, its numbers are
        # the completion event of the application log, cross-checked with the folder's metadata; a role may carry the sums the
        # main session measured from the per-request file BEFORE it was rotated away («per_request» in the agents json)
        assert len(hits) == 1, (role, len(hits))
        hit = hits[0]
        pre = spec.get("per_request") or {}
        assert meta["totalTokens"] == hit["context"]["totalTokens"] and meta["totalToolUseCount"] == hit["context"]["totalToolUseCount"], (role, meta["totalTokens"])
        # a kept record counts as per-request record ONLY when its sums equal the completion event; otherwise it is PARTIAL (the file
        # held fewer requests than the agent made when it was measured) and is kept apart under PARTIAL_<ROLE>_* keys
        full = bool(pre) and pre["tokens"] == hit["context"]["totalTokens"]
        sessions = [dict(requests=pre.get("requests") if full else None, tokens=hit["context"]["totalTokens"], input=pre.get("input") if full else None,
                         output=pre.get("output") if full else None, cache_read=pre.get("cache_read") if full else None,
                         tools=meta["totalToolUseCount"], ms=hit["durationMs"], first=meta["createdAt"],
                         last=meta["completedAt"], per_request=full, partial=None if full or not pre else dict(pre))]
    else:
        sessions, low = [], None
        for hit in hits:
            high = hit["timestamp"]
            part = [r for r in rows if (low is None or r[0] > low) and r[0] < high]
            sums = total(part)
            assert part, (role, high, "no request of the per-request file before the completion event")
            # the per-request file may lack requests (the application rotates these files while the agent runs): its sums count
            # as the role's numbers only when they equal the completion event; otherwise the event is the number (cross-checked
            # with the folder's metadata below) and the partial sums are kept under PARTIAL_<ROLE>_*
            full = hit["context"]["totalTokens"] == sums[2]
            sessions.append(dict(requests=len(part) if full else None, tokens=hit["context"]["totalTokens"], input=sums[0] if full else None,
                                 output=sums[1] if full else None, cache_read=sums[3] if full else None,
                                 tools=hit["context"]["totalToolUseCount"], ms=hit["durationMs"], first=part[0][0], last=part[-1][0], per_request=full,
                                 partial=None if full else dict(requests=len(part), tokens=sums[2], input=sums[0], output=sums[1], cache_read=sums[3])))
            low = high
        rest = [r for r in rows if r[0] > low]
        assert not rest, (role, len(rest), "requests after the last completion event")
    last = sessions[-1]
    assert meta["totalTokens"] == last["tokens"] and meta["totalToolUseCount"] == last["tools"] and meta["totalDurationMs"] == last["ms"], (role, meta)
    assert hits[-1]["context"]["totalTokens"] == counters[-1]["context"]["totalTokens"] and last["tokens"] == counters[-1]["context"]["totalTokens"], (role, "completion event vs the token counter")
    assert last["tools"] == tool_calls, (role, "tool uses of the completion event vs the started tool calls of the application log")
    assert not spec.get("tool_uses") or spec["tool_uses"] == last["tools"], (role, "tool_uses of the agents json vs the metadata")
    out[role] = sessions

kv = [f"TURN_STARTED_UTC={TURN}", f"MAIN_TURNS={len(segments)}", f"MAIN_TOKENS={MAIN_TOKENS}", f"MAIN_AS_OF_UTC={MAIN_LAST}", f"MAIN_REQUESTS={MAIN_REQUESTS}",
      f"MAIN_TOOL_CALLS={MAIN_TOOLS}", f"MAIN_COMPACTIONS={MAIN_COMPACTIONS}", f"MAIN_SUBAGENTS_STARTED={MAIN_AGENTS}"]
for index, (tokens, last, start) in enumerate(zip(TURN_TOKENS, TURN_LAST, starts), 1):
    kv += [f"MAIN_TURN_{index}_STARTED_UTC={start}", f"MAIN_TURN_{index}_LAST_UTC={last}", f"MAIN_TURN_{index}_TOKENS={tokens}"]
words = ["Usage of the agents of AMC run 133, measured after the release from the application's own records (tool tmp/r133m_usage_evidence.py).",
         "No id is written here. «tokens» is the application's totalTokens of a model request (input + output; the input counts the cached",
         "input tokens too). The sums per request of the model-io rollout files equal the numbers of the application's completion events",
         "and of the agent folders' metadata (asserted by the tool). An agent that STOPPED before finishing (status failed in the application) has no completion event:",
         "its tokens are the application's cumulative counter at its last completed request — the same counter the completion event of a finished",
         "agent carries, asserted for every finished agent — and its requests and tool uses are the counts of those it started.", "",
         f"Main session (the application log: the cumulative token counter of its model requests; the counter RESTARTS AT EVERY TURN, so the",
         f"run is the sum of the last counter value of each of its {len(segments)} turn(s); the first turn is the arrival of the prompt at",
         "The turns of a run are counted from the first turn.started after the release of the run before; when the post-release work of the",
         "run before spilled into a turn of its own, that turn is counted HERE (the rule is stated, never corrected per run):",
         f"{stamp(TURN)}, the later turns were opened by later prompts and notifications delivered to the session while the run went on):",
         f"  {MAIN_TOKENS} tokens as of {stamp(MAIN_LAST)} (the last turn goes on while this file is written and reported),"]
words += ["  turn " + str(index) + ": " + (f"{tokens} tokens (started {stamp(start)}, last request {stamp(last)})"
                                           if last != "-" else f"{tokens} tokens (started {stamp(start)}, no model request in this turn)")
          for index, (tokens, last, start) in enumerate(zip(TURN_TOKENS, TURN_LAST, starts), 1)]
words += [f"  {MAIN_REQUESTS} model requests, {MAIN_TOOLS} tool calls ({MAIN_AGENTS} of them launched the subagents),",
          f"  {MAIN_COMPACTIONS} automatic context compactions.", ""]
SUB = REQ = TOOLS = 0
for role, sessions in out.items():
    role_tokens = sum(s["tokens"] for s in sessions)
    SUB += role_tokens
    REQ += sum((s["requests"] or 0) for s in sessions)
    TOOLS += sum(s["tools"] for s in sessions)
    kv.append(f"{role.upper()}_TOKENS={role_tokens}")
    for index, s in enumerate(sessions, 1):
        tag = role.upper() + ("" if len(sessions) == 1 else f"_S{index}")
        kv += [f"{tag}_TOOL_USES={s['tools']}", f"{tag}_MS={s['ms']}", f"{tag}_FIRST_UTC={s['first']}", f"{tag}_LAST_UTC={s['last']}"]
        if s["per_request"]:
            kv += [f"{tag}_INPUT={s['input']}", f"{tag}_CACHE_READ={s['cache_read']}", f"{tag}_OUTPUT={s['output']}", f"{tag}_REQUESTS={s['requests']}"]
        elif s.get("partial"):
            kv += [f"PARTIAL_{tag}_TOKENS={s['partial']['tokens']}", f"PARTIAL_{tag}_REQUESTS={s['partial']['requests']}",
                   f"PARTIAL_{tag}_INPUT={s['partial'].get('input')}", f"PARTIAL_{tag}_OUTPUT={s['partial'].get('output')}", f"PARTIAL_{tag}_CACHE_READ={s['partial'].get('cache_read')}"]
        which = "one session" if len(sessions) == 1 else f"session {index} of {len(sessions)}"
        if s.get("status") == "failed":
            local = datetime.fromisoformat(s["ended"].replace("Z", "+00:00")).astimezone(timezone(timedelta(hours=7))).strftime("%H:%M:%S %d/%m/%Y")
            kv += [f"{tag}_STATUS=failed", f"{tag}_ENDED_UTC={s['ended']}", f"{tag}_ENDED_LOCAL={local}", f"{tag}_ERROR={s['error']}",
                   f"{tag}_REQUESTS_STARTED={s['requests']}", f"{tag}_REQUESTS_COMPLETED={s['requests_completed']}", f"{tag}_REQUESTS_FAILED={s['requests_failed']}"]
            composition = (f" — the agent STOPPED at {local} (machine time, +07:00) on «{s['error']}»: no completion event and no totals in its metadata; "
                           f"{s['tokens']} tokens are the application's cumulative counter at its last completed request ({stamp(s['last'])}); "
                           f"{s['requests']} model requests started ({s['requests_completed']} completed, {s['requests_failed']} failed); "
                           + ("the per-request sums of its model-io file equal this counter; " if s["per_request"] else
                              "the per-request sums of its model-io file are kept apart as PARTIAL (they do not equal this counter); " if s.get("partial") else "no per-request record; "))
        else:
            kv += [f"{tag}_STATUS=completed"]
            composition = (f" = input {s['input']} (cache read {s['cache_read']}) + output {s['output']}; {s['requests']} model requests; "
                           if s["per_request"] else (" (a PARTIAL per-request record of this agent — the file held only its last request when it was measured — is kept apart; "
                                                     "this is the completion event of the application log, cross-checked with the folder's metadata); " if s.get("partial") else
                                                     " (the application keeps only its newest per-request files: no record per request of this agent exists any more, "
                                                     "so this is the completion event of the application log, cross-checked with the folder's metadata); "))
        words += [f"{role} agent, {which} ({stamp(s['first'])} to {stamp(s['last'])}): {s['tokens']} tokens" + composition + f"{s['tools']} tool uses; {s['ms']} ms."]
    if len(sessions) > 1:
        words.append(f"  The sessions of the {role} agent are separate sums (the agent folder keeps the LAST session only).")
    words.append("")
kv += [f"SUBAGENT_TOKENS={SUB}", f"SUBAGENT_REQUESTS={REQ}", f"SUBAGENT_TOOL_USES={TOOLS}"]
KNOWN = [role for role, sessions in out.items() for s in sessions if s["per_request"] or s.get("status") == "failed"]
words += [f"Subagents together: {SUB} tokens, {REQ} model requests (a request count is known only for: {', '.join(KNOWN) or 'no agent'} — the per-request "
          f"files of the others were rotated away or held only part of their requests), {TOOLS} tool uses.",
          f"Model calls of the PRODUCT (amc-auto-model) measured by the records tool before and after the write: {CALLS['before']} before, "
          f"{CALLS['after']} after, difference {CALLS['after'] - CALLS['before']} ({FACTS[0]})."]
text = "\n".join(kv + [""] + words) + "\n"
new = dict(line.split("=", 1) for line in kv)
if TARGET.exists():
    old = dict(line.split("=", 1) for line in TARGET.read_text(encoding="utf-8").split("\n\n")[0].split("\n") if "=" in line)
    for key, value in old.items():
        if not key.startswith(VOLATILE):
            assert new[key] == value, f"{key} changed on disk: {value} vs {new[key]}"
    TARGET.write_text(text, encoding="utf-8", newline="\n")
    print("rewritten, stable numbers equal:", TARGET.name, len(text), "chars")
else:
    TARGET.write_text(text, encoding="utf-8", newline="\n")
    print("written", TARGET.name, len(text), "chars")
print("\n".join(kv))
