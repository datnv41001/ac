---
name: amc-stop-state-resume-signals
description: AMC — in a stop state the arriving prompt text is identical whether
  the owner resumed or a flood keeps sending; CronList (enabled, runCount
  advanced, lastRunAt = this arrival) plus a repaired environment is the resume
  signal; how each stop-state arrival behaves and what the closing must record
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

Learned in AMC run 122 (16–17/12/2026), the first stop state of the loop.

**The situation.** Three arrivals in a row ended with the same environment error (Docker Desktop broken, the lab wiped by a factory reset — [[amc-lab-down-docker-desktop-backend]]), which is the stop condition of the schedule prompt. `CronPauseSelf` (called once) answered `paused:false`: the automation was already paused (`CronList`: `enabled:false`, `lifecycleStatus:paused`, `runCount` 221, last run 08:02) while the identical prompt kept arriving 40 seconds to 3 minutes after each turn end — 15 times between 14:31 and 14:47. So the pause was **not confirmed**: the report said «CẦN CHỦ DỰ ÁN TẠM DỪNG LỊCH», never «đã tạm dừng lịch».

**How each stop-state arrival behaves (it worked):** read-only checks; ONE tally line + ONE short shared note (`$W/logs/run-tally.log`, `$W/tmp/r122-lockless.json`; model `tmp/r122m_stopstate.sh`); then the report. No lock, no test, no lab step, no development — even if Docker runs again — and no ledger line (no lock = no write right; a lock-taking run only to write the stop line would burn the run number and force every tool to be relabelled). Never call `CronPauseSelf` a second time after `paused:false`. I cannot stop the arrivals from inside the session: say that the owner must stop the session or the schedule in the app, and that every arrival forces a re-read of the whole history ([[amc-lockless-run-tally]]).

**The resume signal (17/12 13:41, again an identical prompt without «tiếp tục»):** `CronList` showed the automation `enabled:true`, `lifecycleStatus:active`, `runCount` 222 (it was 221) and `lastRunAt` 13:41:16 — equal to that arrival — and the Docker engine answered again. That is the owner's act read from the application's own counters; during the flood those counters stood still. I resumed run 122 under its old number and label, rebuilt the lab first, and wrote the reading into the ledger as an **assumption** («giả định ghi ở đây» in «Lượt trước» and the journal row, plus a risk row in section 11) and into the report, asking the owner to say so if it was wrong.

- **Why:** the prompt text carries no information about who sent it; acting on a flood would develop without the owner's go-ahead, waiting on a resumed schedule would stall the loop for nothing.
- **How to apply:** at every arrival during a stop state run `CronList` (read-only) and one engine check BEFORE anything else; resume only when the automation's own counters moved and the environment is back; record the reading as an assumption in three places (the closing texts, the report, the risk table); never call `CronPauseSelf` again after `paused:false`; keep the state note (`$W/tmp/r122m-state.txt` was the model) with a head that a later session reads first. Related: [[amc-run-122-closed]], [[amc-schedule-arrivals-stall-a-running-turn]].

Clauses moved from the index line on 2026-12-17:
- resume only when the automation's own counters moved (enabled true, runCount advanced, lastRunAt = this arrival) and record the reading as an assumption in the closing, the report and the risk table
- each stop-state arrival = one tally line + one note + the report, no ledger write, never `CronPauseSelf` again after `paused:false`
