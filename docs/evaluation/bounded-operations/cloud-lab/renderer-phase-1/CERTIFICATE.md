# R60-03 · Bounded renderer qualification certificate

**Decision on 2026-12-01.** The Independent Technical Reviewer accepted phase 1 at concurrency 1 and 2. The marketing editor can request a preview of an approved synthetic storyboard while a second tenant edits and performs QA within the measured limits. The decision covers one run on the standard GitHub-hosted Ubuntu 24.04 runner, PostgreSQL 16.16, core schema v26, synthetic fixtures and one attempt. [Run 46565638356](https://github.com/datnv41001/ac/actions/runs/46565638356) · [Original ZIP](artifacts/46565638356.zip)

| Identity | Verified value |
|---|---|
| Workflow merge | 92bf91dda63b53af35e2109fae9ddc14d25a3a1d |
| Workflow tree / harness subtree | 041819f51369010daafe4649178b3558bffe500a / 2d5b4282fc1623b38d60626c0864ff6a959f5202 |
| Runtime commit / tree | 7695565d16591dd367d392e8fa1c34655aaefcd7 / 96857a2e908bf8daaaf1db6f12b04edaf551c25a |
| Run / attempt / artifact ID | 46565638356 / 1 / 15448905191 |
| Original ZIP SHA-256 | 887b797b0ad8e11c628bdcbe51bb18b99825cb484727c91b6d14eac5ed3d1a36 |

The reviewer independently downloaded and verified the ZIP, its five payload checksums, batch and request receipts, probes and telemetry. The environment approval was by the repository owner under the recorded single-owner exception. Both approval variables were revoked after the authorization guard passed. Each historical verdict is retained in the [manifest](MANIFEST.json) and the [run index](../README.md).

| Measure | Observed result |
|---|---|
| Matrix | 24/24 PASS. Two clip lengths (18 and 32 seconds), three topologies, concurrency 1/2, cold/warm. |
| Request and access receipts | 36 issued, 36 started, 36 committed. All 36 preview requests returned HTTP 200; all 36 foreign media reads returned HTTP 404. |
| Edit and QA | 56/56 probes overlapped the foreign renderer. Maximum delta over baseline 109.942 ms, below the 500 ms ceiling. |
| Request latency | Median 1241.878 ms; maximum 2515.849 ms. |
| Resources | Preflight 21.003 s; minimum available RAM 14.20 GiB; minimum free disk 83.94 GiB; peak CPU 68.02%. Maximum observed combined DB/WAL/temp counter 60.57 MiB. |
| Observation and cleanup | 136 host and 116 PostgreSQL samples; maximum successive gaps 1.002 and 1.001 s respectively. Isolation 8/8 and cleanup 9/9. Supervisor 140.815 s, recovery 0.608 s. |

## What the concurrency evidence establishes

All 12 concurrency-2 batches have intersecting request intervals. In those same 12 batches the two render_bytes intervals never intersected. These are separate measurements from the 56 cross-tenant Edit/QA probes. To reproduce, compare the later start with the earlier end in each pair, first for request start/end and then for render_start/render_end. Matching the request-backend PIDs in batch windows to PostgreSQL telemetry yields 14 advisory-lock blocker observations involving recorded request backends on both ends. Sampling and connection reuse limit attribution. These observations do not establish a global lock or its cause.

All 12 cold/warm pairs matched API PID and process generation. For 21 batches, a PostgreSQL sample in the request window included the expected API PID in required_pids and process metrics. The windows of batches 2, 4 and 6 fell between samples. Their PID/generation evidence comes from batch receipts. No retired_backends entry or concurrent STOP occurred on this runner. The SQL exit-confirmation path and first/secondary diagnostic ordering have offline coverage only for those cases.

## Remaining decisions

R60-03 production qualification **OPEN**. Concurrency 4/8, fault injection, production SLO and full actual cost remain unqualified. This synthetic preview supplies no practitioner acceptance or business outcome. R71-01 **OPEN**. Restore **BLOCKED**. Production and Commercial GA **NO-GO**. The next decisions are independent of a fifth renderer run. [Roadmap](ROADMAP.md)
