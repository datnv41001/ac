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

Related: [[amc-browser-journey-import-file-client-fixture]], [[amc-project-location-and-env-caveats]], [[amc-closing-library-gotchas]].
