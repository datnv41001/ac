---
name: amc-lab-down-docker-desktop-backend
description: AMC lab can be down with Docker Desktop's front-end still open —
  check the engine at the head of a run, read its logs, do not relaunch or reset
  Docker Desktop myself, and WARN the owner that «Reset to factory defaults»
  deletes the lab (it did on 2026-12-16); how the lab is rebuilt (done 2026-12-17 in
  37 s)
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

Found in AMC run 122 (2026-12-16): Docker Desktop's front-end processes were alive, but `com.docker.backend.exe` was gone; `%LOCALAPPDATA%\Docker\log\host\monitor.log` ended with a goroutine dump and «backend shutdown after signal» at 10:45:06 local; `docker desktop start` said "already running", `restart` changed nothing; a psycopg connect to the lab timed out. `auto_lab.py run-status --env-file <env>` still answered "run lock: none" with the lab down, so a clean lock status proves nothing about the lab.

What happened after I told the owner mid-turn (12:43 and again 13:12: "Quit Docker Desktop and open it again"): the backend came back at 13:14 but Docker Desktop 4.40.0 failed with «running com.docker.build: exit status 1» (error dialog with actions Quit / Reset to factory defaults); at 13:18:29 a **Reset to factory defaults** was run (`origin: DesktopReset`, `wslEngine: Destroying distros`, `removing data from …\Docker\wsl`). Result: every Docker image, container and volume on the machine was deleted — the AMC lab (`amc-auto-pg`, `amc-auto-model`) included — and Docker Desktop still did not start. I had not warned against that button.

- My decision (mine, not the user's rule): I do NOT kill the stale front-end, relaunch, reset or reinstall Docker Desktop — the schedule prompt allows Docker operations on the two lab containers only. After the reset Docker Desktop shows its onboarding again (its log set `DisplayedOnboarding` to false): accepting Docker's terms, a repair or a reinstall are the owner's («cam kết pháp lý», «cài phần mềm»). A mid-turn message to the owner does reach them (they acted within two minutes), but it must say what NOT to do: **«Reset to factory defaults» / «Clean / Purge data» deletes the lab and every other project's Docker data.**
- The schedule automation was already paused (`CronList`: `enabled:false`, `lifecycleStatus:paused`, last run 08:02) while prompts kept arriving a few minutes after each turn end; `CronPauseSelf` answers `paused:false` («already paused … nothing changed»). So when the three-strikes stop condition was met (run 122, 14:27) the pause could not be confirmed: I reported «CẦN CHỦ DỰ ÁN TẠM DỪNG LỊCH», changed no ledger line (no lock = no write right; a lock-taking run only for the stop line would have burned the run number), and kept a STOP STATE in memory and `$W/tmp/r122m-state.txt`.
- The lab is rebuildable from the repo: `scripts/auto_lab.py up --env-file "$W/lab/auto.env"` (container `amc-auto-pg` from `postgres:16-alpine`, secrets kept in the env file, which lives outside Docker and survived) then `auto_runtime_lock.py check` = APPROVED and `auto_lab.py migrate --env-file …`. That runs ALL migrations on an empty database in one pass — a path never exercised in this configuration — so verify the fresh lab by command (per-line versions, `tests/check_*` of lược đồ 27, the full PostgreSQL suite) before any new migration goes in. `amc-auto-model` needs its image and weights again; leave it down when no model call is planned.
- Diagnostic pitfalls: the backend log `com.docker.backend.exe.log` holds the real error text (`ErrorReportAPI … GET /error`); `run-status` needs `--env-file`; in my idle script the lines «ZCode 8381 s» are a CPU-time table — read the line «idle seconds».
- Method prepared for a big PL/pgSQL migration: iterate on a SCRATCH copy of the lab database (`CREATE DATABASE amc_test_r122_scratch TEMPLATE <lab db>`; the lab-arm fixture accepts names starting with `amc_test`; drop it at the end). Tool: `$W/tmp/r122m_scratch.py`. Proven on 2026-12-17 (`create|apply|arm|drop`; the scratch database was dropped afterwards): the two red arms of the first attempt were faults of the TESTS (a pinned policy count; an assertion made after the test's own failed payment), none of the migration.
- Outcome (17/12/2026): the owner repaired Docker Desktop and re-enabled the schedule themselves ([[amc-stop-state-resume-signals]]); the lab was rebuilt this way in 37 seconds, every line at its last version (read by SELECT), `amc-auto-pg` now on port 51500. The full PostgreSQL suite was NOT re-run on the rebuilt lab before migration 004 went in (recorded as a limit in the ledger and a follow-up); `auto_lab.py status` takes no `--env-file`.
- Three agents can work in ONE clone in parallel when their file sets are disjoint (SQL layer: `migrations/**` + the gate test; Python layer: `app/**` + the new test file).
- A sed-rule generator missed an escaped leftover: `billing_versions \[1, 2, 3\]` in a shell script was not caught by a regex looking for `[1, 2, 3]` — keep reading every generated script line by line, escaped forms included.
- I wrote «by 11:40» into notes when `date` said 11:24, and «12:48» in a message when `date` said 12:43: read `date` before writing any time.

**Why:** the lab being down looks like an ordinary lock-free run until a lab step fails, and the obvious buttons in Docker Desktop's error dialog destroy the lab.
**How to apply:** at the head of every run that needs the lab, run one `docker ps` before investing in lab-dependent steps; if the engine is gone, read the two log tails, finish lab-independent work, tell the owner what to do AND what not to do, then wait or end lockless (see [[amc-lockless-run-tally]]). Related: [[amc-run-122-closed]], [[amc-new-table-sqlite-vs-postgres]].

Clauses moved from the index line on 2026-12-17:
- backend «shutdown after signal» 10:45:06 on 16/12, then a «Reset to factory defaults» at 13:18:29 WIPED every Docker image, container and volume incl. the AMC lab (not by me) while Docker Desktop still failed (`com.docker.build: exit status 1`)
- I do not relaunch/reset Docker Desktop myself — tell the owner what to do AND what not to do
- the lab WAS rebuilt this way on 17/12/2026 in 37 seconds (`auto_lab.py up` → fingerprint APPROVED → `migrate`, every line read by SELECT)
- iterate a migration on a scratch copy `amc_test_*` of the lab database before the real rehearsal (proven with 004 on 17/12)
- generated scripts hide escaped leftovers — read them line by line
