---
name: performance-regression
description: Compare Python CPU benchmark revisions with pyperf and the benchmark checklist.
---

Run the same named pyperf benchmark on baseline and candidate revisions with identical host, interpreter and workload. Keep both JSON files and use `python3 -m pyperf compare_to baseline.json candidate.json --table`. Apply the adjacent benchmark-checklist skill before interpreting the difference. For asynchronous device work use gpu-profiling to establish synchronized wall time or GPU event timing. CPU launch timings alone cannot establish a device speedup.
