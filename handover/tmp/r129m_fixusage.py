"""Run 129 (main session): the fixes of the generated copy tmp/r129m_usage_evidence.py after tmp/r129m_gen.py (exact replacements,
each counted): the run before is run 128 (its labels file bounds the first turn of this run), and a rule for a PARTIAL per-request
record — in this run the per-request file of the facts agent held only its LAST request when the main session measured it (the
application rotates these files), so the sums kept in the agents json do not equal the completion event of the application log;
the tool then reports the role WITHOUT a per-request record (the completion event cross-checked with the folder's metadata) and
keeps the partial sums under PARTIAL_<ROLE>_* keys instead of refusing.
Usage: r129m_fixusage.py <tmp dir>"""
import sys
from pathlib import Path

p = Path(sys.argv[1]) / "r129m_usage_evidence.py"
text = p.read_text(encoding="utf-8")
PAIRS = [
    ("after the release of the run before (labels-127.txt:", "after the release of the run before (labels-128.txt:"),
    ('(W / "evidence" / "AD-59" / "labels-127.txt")', '(W / "evidence" / "AD-59" / "labels-128.txt")'),
    ('"no turn.started of the main session after the release of run 127"', '"no turn.started of the main session after the release of run 128"'),
    ('''        assert not pre or pre["tokens"] == hit["context"]["totalTokens"], (role, "the sums measured before the rotation differ from the event")
        sessions = [dict(requests=pre.get("requests"), tokens=hit["context"]["totalTokens"], input=pre.get("input"), output=pre.get("output"),
                         cache_read=pre.get("cache_read"), tools=meta["totalToolUseCount"], ms=hit["durationMs"], first=meta["createdAt"],
                         last=meta["completedAt"], per_request=bool(pre))]''',
     '''        # a kept record counts as per-request record ONLY when its sums equal the completion event; otherwise it is PARTIAL (the file
        # held fewer requests than the agent made when it was measured) and is kept apart under PARTIAL_<ROLE>_* keys
        full = bool(pre) and pre["tokens"] == hit["context"]["totalTokens"]
        sessions = [dict(requests=pre.get("requests") if full else None, tokens=hit["context"]["totalTokens"], input=pre.get("input") if full else None,
                         output=pre.get("output") if full else None, cache_read=pre.get("cache_read") if full else None,
                         tools=meta["totalToolUseCount"], ms=hit["durationMs"], first=meta["createdAt"],
                         last=meta["completedAt"], per_request=full, partial=None if full or not pre else dict(pre))]'''),
    ('''        if s["per_request"]:
            kv += [f"{tag}_INPUT={s['input']}", f"{tag}_CACHE_READ={s['cache_read']}", f"{tag}_OUTPUT={s['output']}", f"{tag}_REQUESTS={s['requests']}"]''',
     '''        if s["per_request"]:
            kv += [f"{tag}_INPUT={s['input']}", f"{tag}_CACHE_READ={s['cache_read']}", f"{tag}_OUTPUT={s['output']}", f"{tag}_REQUESTS={s['requests']}"]
        elif s.get("partial"):
            kv += [f"PARTIAL_{tag}_TOKENS={s['partial']['tokens']}", f"PARTIAL_{tag}_REQUESTS={s['partial']['requests']}"]'''),
    ('''                       if s["per_request"] else " (the application keeps only its newest per-request files: no record per request of this agent exists any more, "
                                                 "so this is the completion event of the application log, cross-checked with the folder's metadata); ")''',
     '''                       if s["per_request"] else (" (a PARTIAL per-request record of this agent — the file held only its last request when it was measured — is kept apart; "
                                                 "this is the completion event of the application log, cross-checked with the folder's metadata); " if s.get("partial") else
                                                 " (the application keeps only its newest per-request files: no record per request of this agent exists any more, "
                                                 "so this is the completion event of the application log, cross-checked with the folder's metadata); "))'''),
]
for old, new in PAIRS:
    assert text.count(old) == 1, (old[:70], text.count(old))
    text = text.replace(old, new)
p.write_text(text, encoding="utf-8", newline="\n")
print("usage tool fixed:", len(PAIRS), "replacement(s)")
