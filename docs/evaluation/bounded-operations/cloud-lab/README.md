# Cloud Lab qualification records

Start with the [bounded renderer certificate](renderer-phase-1/CERTIFICATE.md), the [archive manifest](renderer-phase-1/MANIFEST.json) and the [next decisions](renderer-phase-1/ROADMAP.md). The four ZIPs are original GitHub artifacts retained here for review after Actions retention expires. Open the linked ZIP and verify its digest before checking its internal checksums.

| Run | Outcome | Evidence |
|---|---|---|
| 46552810372 | BLOCKED during fixture preparation, 0 issued | [Original ZIP](renderer-phase-1/artifacts/46552810372.zip) |
| 46558198780 | FAIL at batch 17, probe_overlap, 22 issued | [Original ZIP](renderer-phase-1/artifacts/46558198780.zip) |
| 46561316741 | FAIL after batch 16, postgres_telemetry, 20 issued. The historical exception remains undetermined. | [Original ZIP](renderer-phase-1/artifacts/46561316741.zip) · [Observer investigation](observer-reliability/REVIEW.md) |
| 46565638356 | PASS, 24 batches and 36 issued | [Original ZIP](renderer-phase-1/artifacts/46565638356.zip) |

The [harness README at the tested revision](https://github.com/datnv41001/ac/blob/92bf91dda63b53af35e2109fae9ddc14d25a3a1d/engineering/ops-cloud/README.md) describes the original proposal and execution controls. This index records subsequent qualification decisions. [Initial publication](REVIEW.md) · [Initial remediation](REMEDIATION.md)
