---
name: amc-page-run-older-journeys
description: AMC page runs — a FIXED journey asserts some spans of a row as contiguous; new page text goes outside every asserted span, and ALL older journeys run on the new page before the files are frozen
metadata:
  type: feedback
---

In an AMC page run (a change of a page under `app/static/` with a new Chromium journey in `tests/browser_*.py`) the older journeys of the same file stay byte for byte and assert spans of the rendered rows as CONTIGUOUS text (run 127: the fixed fourth journey of `tests/browser_billing.py` asserts «đã ghi · mã tham chiếu …» of a recorded refund).

**Why:** in run 127 (18/12/2026) the note of a refund decision was first placed between the state and the reference of a recorded refund: the NEW journey was green and the FIXED fourth journey went red on the new page. The note moved after the reference (before «xét lúc»); all five journeys were green again. Nothing reached the repo, but the fault would have been found under the lock.

**How to apply:** before freezing the item files of a page run, (1) grep the older journeys of the file for the text of the row being changed (`to_contain_text` with « · » chains) and put the new text outside every asserted span; (2) run the WHOLE file on the new page, not only the new journey (run 127: 5 passed in 76.85 s under the lock, 5 journeys); (3) keep the older journeys byte for byte and assert it in the commit tool (`tmp/r127_item_message.py`: the file without the new journey equals HEAD). My interpretation (main session): the rule generalises to any list row where a fixed journey pins the order of parts. Related: [[feedback/amc-browser-journey-reduced-motion-measurement]], [[amc-run-127-closed]], [[amc-run-123-closed]].
