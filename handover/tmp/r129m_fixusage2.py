"""Run 129 (main session): the second fix of tmp/r129m_usage_evidence.py (exact replacements, each counted): in the branch of a role
whose per-request file still exists, the sums of the file counted as the role's numbers only when they equal the completion event
of the application log (asserted equal before). In this run the per-request file of the documents agent holds 53 of its 54 requests
(6 593 653 tokens by the file, 6 862 325 by the completion event and by the folder's metadata), so the assertion would stop the
tool. Now the completion event is the number, cross-checked with the metadata, and the partial sums are kept under PARTIAL_<ROLE>_*.
Usage: r129m_fixusage2.py <tmp dir>"""
import sys
from pathlib import Path

p = Path(sys.argv[1]) / "r129m_usage_evidence.py"
text = p.read_text(encoding="utf-8")
OLD = '''            sums = total(part)
            assert part and hit["context"]["totalTokens"] == sums[2], (role, high, hit["context"]["totalTokens"], sums[2])
            sessions.append(dict(requests=len(part), tokens=sums[2], input=sums[0], output=sums[1], cache_read=sums[3],
                                 tools=hit["context"]["totalToolUseCount"], ms=hit["durationMs"], first=part[0][0], last=part[-1][0], per_request=True))
            low = high'''
NEW = '''            sums = total(part)
            assert part, (role, high, "no request of the per-request file before the completion event")
            # the per-request file may lack requests (the application rotates these files while the agent runs): its sums count
            # as the role's numbers only when they equal the completion event; otherwise the event is the number (cross-checked
            # with the folder's metadata below) and the partial sums are kept under PARTIAL_<ROLE>_*
            full = hit["context"]["totalTokens"] == sums[2]
            sessions.append(dict(requests=len(part) if full else None, tokens=hit["context"]["totalTokens"], input=sums[0] if full else None,
                                 output=sums[1] if full else None, cache_read=sums[3] if full else None,
                                 tools=hit["context"]["totalToolUseCount"], ms=hit["durationMs"], first=part[0][0], last=part[-1][0], per_request=full,
                                 partial=None if full else dict(requests=len(part), tokens=sums[2], input=sums[0], output=sums[1], cache_read=sums[3])))
            low = high'''
assert text.count(OLD) == 1, text.count(OLD)
text = text.replace(OLD, NEW)
OLD2 = '''        elif s.get("partial"):
            kv += [f"PARTIAL_{tag}_TOKENS={s['partial']['tokens']}", f"PARTIAL_{tag}_REQUESTS={s['partial']['requests']}"]'''
NEW2 = '''        elif s.get("partial"):
            kv += [f"PARTIAL_{tag}_TOKENS={s['partial']['tokens']}", f"PARTIAL_{tag}_REQUESTS={s['partial']['requests']}",
                   f"PARTIAL_{tag}_INPUT={s['partial'].get('input')}", f"PARTIAL_{tag}_OUTPUT={s['partial'].get('output')}", f"PARTIAL_{tag}_CACHE_READ={s['partial'].get('cache_read')}"]'''
assert text.count(OLD2) == 1, text.count(OLD2)
text = text.replace(OLD2, NEW2)
p.write_text(text, encoding="utf-8", newline="\n")
print("usage tool fixed a second time: 2 replacement(s)")
