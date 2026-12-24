---
name: amc-browser-journey-reduced-motion-measurement
description: AMC browser journeys under prefers-reduced-motion — wait until no
  animation is running before reading computed styles; an empty getAnimations()
  list never comes
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

In AMC browser journeys, after `page.emulate_media(color_scheme=…, reduced_motion="reduce")` wait with
`page.wait_for_function("() => !document.getAnimations().some(a => a.playState !== 'finished')")` before calling `contrast(...)`.

**Why:** the design system sets `transition-duration: .01ms !important` on every element under reduced motion. A computed style read right after a theme flip still shows the old background (run 64, 2026-12-13: white behind dark-theme text, ratio 1.1), and finished transitions stay listed when the headless page draws no frame, so waiting for an empty list times out (4 of 5 attempts).

**How to apply:** wait for "nothing running", not for "empty list", and keep a diagnostic that prints the animations left when the wait times out. The model is `tests/browser_support_desk.py` (function `settled`). Two more journey rules from run 67 (2026-12-13, page of AD-07): (1) a new workspace section that is a grid must declare `grid-template-columns:minmax(0,1fr)` and a grid form must use `min(…,100%)` track minimums — an implicit column takes the widest form's min-content and the page scrolls sideways at 390 px (caught by the `scrollWidth<=innerWidth+1` check; add a diagnostic listing offenders); (2) audit every screen a user acts from, one stage per role — three audits of the staff screen and the after-signing screen left the client's signing form unmeasured until the screenshots were read.


Run 129 (18/12/2026): a journey can be red on the TRANSITION, not on the page — `tests/browser_product_guide.py::test_guide_in_live_studio` (red since run 113, red in the run-128 arm) audits contrast right after `page.emulate_media(color_scheme=…)` while the theme transition still runs: of 18 instrumented captures (3 runs × 3 widths × 2 themes) 6 failed when audited at once (every one at light → dark: 390 px 3 of 3, 820 px 1 of 3, 1280 px 2 of 3; always the same element, «Đối chiếu nguồn của hướng dẫn») and 18 of 18 passed when audited after 1.5 s. Before recording a journey as a contrast fault of the page, re-measure it with a settled page (the rule of run 67 applies to the accessibility audit helper too: wait until no animation is running BEFORE the first audit after a theme switch).

Related: [[amc-browser-journey-import-file-client-fixture]], [[amc-project-location-and-env-caveats]], [[amc-closing-library-gotchas]].
