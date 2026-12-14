---
name: experiment-tracking
description: Track configurations, metrics, artifacts and Git baselines with local DVC experiments, including Slurm runs.
---

Record the committed Git baseline, stage dependencies and parameters before running an experiment. Keep large outputs in the local DVC cache and retain metrics by revision. Use `DVC_NO_ANALYTICS=1 dvc exp show` to compare. Use independent workspaces for simultaneous jobs and record their job IDs. Follow the adjacent slurm-jobs skill for scheduler actions. See tools/README.md in the toolkit checkout for a synthetic local experiment.
