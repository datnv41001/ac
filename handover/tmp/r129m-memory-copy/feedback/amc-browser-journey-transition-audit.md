---
name: amc-browser-journey-transition-audit
description: AMC browser journey red at a contrast audit since run 113
  (tests/browser_product_guide.py::test_guide_in_live_studio) — measured on
  18/12/2026 in the preparation of run 129 as a measurement-timing fault of its
  own check (audit right after emulate_media while the theme transition runs),
  not a page fault; re-measure with a settled page before recording a contrast
  fault
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

In the preparation of AMC run 129 (18/12/2026, no lock, on a shared clone with one untracked probe file) the new red journey of run 128, `tests/browser_product_guide.py::test_guide_in_live_studio`, was measured: its `capture()` runs `contrast()` immediately after `page.emulate_media(color_scheme=…)` while the theme transition is still running. Instrumented rerun of the journey's steps, 3 runs × 3 widths × 2 themes = 18 captures: audited immediately 6 failed (all light → dark: 390 px 3 of 3, 820 px 1 of 3, 1280 px 2 of 3), audited after 1.5 s 0 of 18 failed (20 elements each; one failing element every time, the summary «Đối chiếu nguồn của hướng dẫn», colour rgb(244, 242, 251) on background [246, 245, 250], ratio 1.022; browser 159.0.8154.6). An exclusion probe showed it red with the three static files of `ec7f755` too, so it is not AD-59's change. The other three journeys that were red share the signature and were not re-measured.

**Why:** run 128 recorded it as a contrast audit of another module; without the settled-page re-measurement the loop would have carried a timing fault of a check as an interface fault.

**How to apply:** before recording a journey as a contrast fault of the page, re-measure it with a settled page; wait until no animation is running BEFORE the first audit after a theme switch (the run-67 rule applies to the accessibility audit helper too). In ledger and document texts say «ngay sau khi chuyển từ sáng sang tối, trước khi giao diện chuyển xong», never «theme». The journey was classified, not fixed (it is of another module, no item assigned) — the section-11 row of the ledger reads «Bốn hành trình từng đỏ …» from run 129 on.

Related: [[amc-browser-journey-reduced-motion-measurement]], [[amc-review-records-tools-in-parallel]].
