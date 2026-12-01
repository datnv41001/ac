# Cloud Lab 09 · Observer failure and reliability review

**Finding.** The first unrecoverable loss of information in the reviewed harness is the observer exception handler. It discarded the exception class, operation and traceback. The exact exception that stopped hosted run 46561316741 remains undetermined. A zombie procfs record reproduces one failure mode in the pinned parser.

## Reconstruction

Base `71914e000d3fbd1bce674882a3e6b82a4f442856`. Run 46561316741 completed 16 batches; the eight remaining cells were NOT RUN. All 20 issued requests started and committed, returned HTTP 200 and denied the foreign media read with HTTP 404. The highest request latency was 2441.296 ms. The largest measured Edit/QA increase was 152.164 ms. The historical STOP occurred after warm batch 16 and before batch 17 received a PID or a request. Batches 17/18 and 23/24 therefore supply no new cross-tenant evidence. [Historical run](https://github.com/datnv41001/ac/actions/runs/46561316741)

The last PG sample included warm API PID 7441. Its monotonic timestamp precedes the STOP diagnostic by 1.014478327 s. Across 121 persisted PG samples the maximum gap was 1.042925909 s. The 152 host samples and nine successful cleanup checks survived. The last gate was recorded with the previous stage label `renderer_request`. The gate combines an empty sample list, an observer-error flag and sample age in one check. The matrix finally block replaces the reason when that flag is set. The artifact shows matrix reason `postgres_telemetry` and diagnostic code `telemetry`. It contains no stack or failing query for the missing sample. [Original gate and observer](https://github.com/datnv41001/ac/blob/71914e000d3fbd1bce674882a3e6b82a4f442856/engineering/ops-cloud/execute.py#L124)

| Hypothesis | Evidence and scope |
|---|---|
| Backend disappeared between reads | Synthetic ENOENT returned None in the original parser. Disappearance alone does not explain a thrown exception on that path. The old caller also silently omitted a missing required PID. |
| Zombie or absent RSS fields | Running the original parser with a synthetic zombie status lacking VmRSS raised KeyError. A live status lacking VmRSS produced the same exception. The last hosted sample cannot distinguish them. |
| API retirement or PID reuse | Batch 16 ended on a warm process. The old sampler consulted a mutable child twice and did not serialize retirement with procfs reads. The new interleaving tests exercise retirement and reused PIDs. The hosted artifact supplies no process-exit timestamp for the failing iteration. |
| Query timeout or connection failure | The old connection had a 1500 ms statement timeout. No SQLSTATE or query substage was retained. Injected QueryCanceled and OperationalError are distinguishable in the revised observer. |
| Sampling, file write, flush or close | The old broad handler collapsed these operations to the same flag. Injected failures now retain their own substage, exception class and sanitized location. There is no historical receipt identifying a disk failure. |

## Linux harness review

- **Process lifecycle.** PID 1, the executor, the observer backend and the registered API child are mandatory. The sampler checks process state and start ticks around the procfs reads. A disappeared, recycled or zombie SQL backend may retire only when a fresh observer query confirms its PID has left the database session set. A live process with missing or invalid RSS/HWM fails the sample. No synthetic metrics are substituted.
- **Cold/warm and synchronization.** The observer and API owner synchronize registration, sampling and explicit retirement using a lock and the actual process object. An unexpectedly exited API is a STOP. Existing PID and generation checks still apply across the cold/warm matrix.
- **PostgreSQL and freshness.** The timestamp becomes eligible for the gate only after the complete row is flushed. Freshness and consecutive sample gaps must both stay strictly below two seconds. Query, host admission, counter publication, required/optional process reads, SQL retirement confirmation and I/O have separate diagnostic substages. The host supervisor can read the private, sanitized observer STOP receipt.
- **RPC.** A failed stdout decoder/reader signals the waiting caller, stdin failures and malformed JSON receive an RPC diagnostic, and closing the child checks reader termination. Baseline and execution RPCs also check observer health while waiting. Request and stage timeouts remain in force.
- **Shutdown and seal.** The first STOP remains primary. Additional observed failures can be retained in the bounded, allowlisted secondary list. A monitor that fails to join prevents success. Host volume polling is synchronized with the start of resource removal. The seal checks the process inventories, retired session IDs and sanitized diagnostics. A disk failure that prevents all durable writes can still leave an incomplete artifact; that case requires review.

## Evidence and decision

The offline suite passed **89 tests and 27 subtests** with synthetic procfs and SQL fixtures, mocked pipe/I/O failures, deterministic thread interleavings and the existing SQLite regressions. The JUnit suite counts 116 results. The first local invocation had eight test-setup errors because Windows denied access to pytest's shared temp directory. Rerunning with a fresh workspace temp directory resolved setup. Tests did not start local PostgreSQL, invoke a provider or execute hosted qualification. [JUnit](junit.xml) · [Original parser reproduction](legacy-proc-reproduction.json) · [SHA-256 manifest](manifest.json)

The reviewed runtime is `7695565d16591dd367d392e8fa1c34655aaefcd7`, tree `96857a2e908bf8daaaf1db6f12b04edaf551c25a`. The workflow diff updates its harness-tree pin. Matrix size is 24 batches / 36 requests; the 500 ms Edit/QA ceiling, positive foreign-render overlap, resource admission and 60-minute ceiling still apply. All three historical archives were verified against GitHub digests and their five-member manifests. The previous run's revocation receipt records 02:34:17 UTC on December 1, 2026. The qualification environment contained zero variables at readback.

Independent review is requested for the harness changes. Patched hosted observer and renderer qualification: NOT RUN. R60-03 and R71-01 remain OPEN. Restore BLOCKED. Production and Commercial GA NO-GO.
