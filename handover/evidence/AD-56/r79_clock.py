"""Run 79: how fine is the clock the webhook receiver reads on this machine? The journey went red once with two neighbouring
events swapped, which is what equal stamps and a random-id tie-break produce. Measured, not assumed: the distinct values that
`utcnow()` returns when called in a tight loop for a fifth of a second, and the smallest step between two distinct values.
Usage: r79_clock.py <repo>"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1])))
from app.models import utcnow  # noqa: E402

start = time.perf_counter()
seen = []
while time.perf_counter() - start < 0.2:
    seen.append(utcnow())
distinct = sorted(set(seen))
steps = sorted((b - a).total_seconds() for a, b in zip(distinct, distinct[1:]))
print(f"calls {len(seen)} distinct {len(distinct)} in 0.2 s")
print(f"steps between distinct values (s): smallest {steps[0]:.9f} median {steps[len(steps) // 2]:.9f} largest {steps[-1]:.9f}")
print("python", sys.version.split()[0], "| platform", sys.platform)
