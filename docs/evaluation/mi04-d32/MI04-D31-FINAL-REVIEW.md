# AMC-MI04-D31 — Final Independent Technical Review

## Decision
**Study execution: COMPLETE (negative quality result). D3.1 model qualification: FAIL / NOT QUALIFIED. A versus B superiority: INCONCLUSIVE. Production promotion: NO-GO.** Accept the study as diagnostic evidence only; neither model may replace the released WF-03 baseline. Open MI04-D31-R01–R04. Propose D3.2 as bounded offline engineering research; this review does not authorize a new live run, merge, spend, release, or external effect.

## Identity and provenance
- Repository: https://github.com/datnv41001/ac; main readback: `9d456b213f9723ae31a714e6d409cc8f49ee3f70`.
- H candidate `782f2ed6115a36cbfb7945d70da26f9ab7ba9794`, workflow `f43c34da1e4a1c352eb38397eabd6e59006a11bd`, run 46609768826.
- A/B candidate `bd7d10e48b3a2d24e59df90c5297e182cb52e669`, workflow `9d456b213f9723ae31a714e6d409cc8f49ee3f70`, runs 46618422472 and 46621552051 respectively. Live GitHub run metadata readback confirms main, workflow_dispatch, attempt 1, matching SHA, completed/success for each; that status denotes execution, not quality.
- Final evidence SHA-256 `505a07250eaeeb8a6bcdd813504680a543ae1c8c5469145d73e139b21292df46`.
- Allocation commitment `d09d19d2d84a3e34ef044ac5889b56a4437ff7e2e2d31c42dbe3bc6498f44414` equals the digest of original allocation.json and the commitments in raw, assembled and unblinding packages.
- Reviewer locks unchanged: RAW-SCORECARD.md `31fa0b28d6d2ed80c7b496cc42942bf63a29a2598c838ec55473b9e3c29eb186`; ASSEMBLED-SCORECARD.md `d27af669a8c38f715c2b2b4852b9715361226059a0b2577da5eb6209a7375322`; VALIDATOR-REVIEW.md `1e4156fe03f4720de22038f6d3db33fe73203e951a946a38119c914a0cf7f785`. Both replay annexes match the earlier local files too.
- Rechecked outer 28/28 manifest entries, raw 42/42, assembled 50/50, validator 35/35, unblinding 4/4, H/A/B run members 39/39, 40/40, 40/40. Reconstructed all three archives byte-for-byte from supplied seal logs. These are supplied log copies, not independently downloaded GitHub log bytes. Checked 24/24 original HTTP envelopes, wire/request digests, usage and accounting rows; 16/16 raw text bytes, validator diagnostics and assembled outputs match allocation. Three cleanup receipts indicate successful removal. Historical control receipts report approval-variable absence after guard; live scope permissions/variable absence were not independently read back. No model or infrastructure operation was invoked in this review.
- A/B identical request wire/body, input tokenizer/prompt digests, seed 42, temperature 0, context 8192, max output 512, engine/client pins across 8/8. H has identical user-message input but earlier combined contract and no per-case tokenizer digest. Separate hosted VMs/times; no replication, no claim of pure causal effects on latency or generalization.

## Locked raw points by actual arm
| Case | A side | A score | B side | B score |
|---|---|---:|---|---:|
| SC01 | right | 5 | left | 4 |
| SC02 | left | 2 | right | 3 |
| SC03 | left | 1 | right | 6 |
| SC04 | left | 4 | right | 4 |
| SC05 | right | 2 | left | 4 |
| SC06 | left | 2 | right | 2 |
| SC07 | right | 2 | left | 0 |
| SC08 | right | 3 | left | 0 |
| Total | | 21/80 (26.25%) | | 23/80 (28.75%) |
A wins 3, B wins 3, ties 2. B minus A = 2/80 = 2.5 percentage points. C1–C5 totals A=[14,0,4,0,3], B=[12,4,2,0,5]; each criterion max 16. C6 N/E. H not blind-scored; do not backfill it. Preserve SC01 reviewer qualification from validator review without retroactively adjusting scores. These are known regression cases, not a representative holdout; model superiority remains inconclusive.

## Observed behavior and delivery
| Measure | H: D3/0.5B | A: D3.1/0.5B | B: D3.1/7B |
|---|---:|---:|---:|
| Valid source IDs per citation | 4/42 | 32/32 | 8/8 |
| Exact source-bound citations | 3/42 | 30/32 | 6/8 |
| Returns with every citation bound | 0/8 | 6/8 | 6/8 |
| Unbound citation rejection | 8 | 2 | 2 |
| Unsupported relation rejection | 0 | 2 | 1 |
| Unsupported method rejection | 0 | 4 | 5 |
| Returned HOLD proposal | 8 | 0 | 0 |
| Citation supports / contradicts / insufficient | 7/1/34 | 0/8/24 | 1/1/6 |
| Validator accepted / Strategy delivered | 0/8 / 0/8 | 0/8 / 0/8 | 0/8 / 0/8 |
| Assembled quality | N/E | N/E | N/E |
All 24 HTTP responses are complete, status 200, parsed and finish_reason=stop. All ledgers settled. None produced Strategy. H's HOLDs are rejected outputs, not accepted editorial decisions. H→A: observed improvement in source-ID/quote grounding under changed contract, no change in delivery. A selects observed_use_vs_technical_fit eight times and emits no supports; B selects operation_vs_permission six times, emits one citation per return and never meets distinct-premise requirement. A/B both fail quality and delivery. No actual first-return false rejection identified in the locked review; synthetic controls reproduce brittle quote matching. R01–R04 remain open. Retain deterministic baseline; baseline object availability (8/8, 4 HOLD and 4 conditional drafts) is not practitioner acceptance. Keep CTA formatting defect visible in backlog.

## Resource and cost observations
| Metric | H | A | B |
|---|---:|---:|---:|
| Input/output tokens | 4139/2539 | 4627/1689 | 4627/565 |
| Sum call latency seconds | 67.274736 | 47.207690 | 206.313333 |
| Mean latency seconds | 8.409342 | 5.900961 | 25.789167 |
| Median latency seconds | 8.197934 | 5.827693 | 24.356421 |
| Max latency seconds | 11.156037 | 6.639873 | 30.961938 |
| Peak observed engine RSS GiB | 0.761 | 0.754 | 9.238 |
| Minimum available host RAM GiB | 14.277 | 14.300 | 9.329 |
| Minimum observed free disk GiB | 83.084 | 83.083 | 82.391 |
| Provider ledger USD | 0 | 0 | 0 |
| Telemetry samples | 71 | 52 | 210 |
| Diagnostic job elapsed from supplied job state (sec; excludes queue/approval) | 126 | 105 | 362 |
B vs A mean latency ~4.37x and observed peak RSS ~12.25x. The reduction in generated tokens does not translate into useful output or total cost savings. No runner invoice, electricity, staff time, or business acceptance measured; cost per accepted unit undefined. Do not call infrastructure free or extrapolate these CPU timings to other hosts.

## Reviewer disposition and required handoff
1. Close D3.1 as an executed negative diagnostic study only after PO/maintainer records the decision on the reviewed evidence. Do not mark Research or WF-03 AI qualification complete.
2. Preserve original archives, scores, receipts, negative results and manifest. Keep all four findings open. AIRC-500 and static scores do not establish practitioner acceptance.
3. Propose `AMC-MI04-D32-OFFLINE-01` (separate brief). First fix evidence addressing, semantic scope and consistent research decision, and give a separately attributed recovery work order on failure. Freeze unseen cases before any model comparison; no new live inference under this task.
4. Product status remains WF-03 released baseline; WF-06/1 baseline; Renderer Phase 1 PASS in its prior bounded scope; Restore BLOCKED; Production/Commercial GA NO-GO. No increment to static/editorial, runtime or business-accepted qualification counts on the basis of this study.

## Reproduction and limits
Run `python MI04-D31-VERIFY.py MI04-D31-FINAL-EVIDENCE.zip --output MI04-D31-AUDIT-RESULTS.json` (without Python -O, which disables assertions). Standard library, read-only evidence inspection, output JSON only. See MI04-D31-VERIFY.txt. This script checks pinned hashes and cross-file linkage; not an authentication signature or a substitute for the prior semantic replay or complete runtime tests. Direct GitHub metadata was checked separately; no independent remote seal-log download, fresh variable readback, or infrastructure billing audit. No code change or live rerun. Decisions and test targets in the proposed D3.2 task are reviewer proposals subject to PO acceptance.
