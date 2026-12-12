---
name: slurm-jobs
description: Use when writing, submitting, monitoring, or debugging Slurm jobs, such as sbatch scripts, job arrays for parameter sweeps, GPU requests, pending or failed jobs.
---

# Slurm Jobs

A job uses shared resources. Get the user's approval before `sbatch`, `srun`, `salloc`, `scancel`, or `scontrol update`. Show the script, the resources, the number of jobs, and the longest possible GPU-hours first. Approval for one submission does not cover the next.

## Look before you write

These only read: `sinfo -o "%P %G %l %c %m"` (partitions, GPUs, time limits), `squeue -u "$USER"`, `scontrol show job <id>`, `sacct -j <id> --format=JobID,State,ExitCode,Elapsed,MaxRSS,ReqMem`.

Partition, account, and GPU names differ between clusters. Take them from the cluster or the user. Do not guess.

## Script

```bash
#!/bin/bash
#SBATCH --job-name=sweep
#SBATCH --partition=<partition>
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --array=0-9%2
#SBATCH --output=logs/%x-%A_%a.out
set -euo pipefail

echo "host=$(hostname) job=$SLURM_JOB_ID task=$SLURM_ARRAY_TASK_ID"
nvidia-smi
python run.py --index "$SLURM_ARRAY_TASK_ID"
```

- Create `logs/` before submitting. Slurm does not create it.
- `%2` limits how many array tasks run at once.
- `sbatch --test-only job.sh` checks the request without submitting.
- Do not set `CUDA_VISIBLE_DEVICES` yourself. Slurm assigns the GPU.
- Do not put secrets in scripts or logs.

## Scale in steps

1. Run one small task and check its output.
2. Read its time and memory with `sacct`, then size `--time` and `--mem` with a margin.
3. Submit the array.

Write one output file per task. Save checkpoints for long runs, and skip tasks whose output is already complete.

## When a job does not work

| State | Check |
|---|---|
| `PENDING` | The reason column of `squeue`: resources, priority, or a limit |
| `FAILED` | The log file and `ExitCode` |
| `OUT_OF_MEMORY` | Host memory (`--mem`). GPU out-of-memory shows only in the log |
| `TIMEOUT` | Elapsed time against `--time`, and the checkpoint |

Do not run heavy work on the login node. Do not poll in a tight loop. Cancel only jobs you submitted, by job ID.
