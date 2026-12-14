---
name: agent-evaluation
description: Compare baseline and candidate skill instructions using repeatable local trials or the optional Promptfoo fixture.
---

Use evolution/ in the toolkit checkout for matched seeds, validation, ablation and held-out evaluation. To inspect a synthetic comparison with Promptfoo, run `bash evolution/promptfoo/demo.sh > results.json` there. Inspect per-case assertions for both arms and distinguish provider errors from expected baseline failures. Keep model calls offline unless the user explicitly approves a named external provider, the data and cost.
