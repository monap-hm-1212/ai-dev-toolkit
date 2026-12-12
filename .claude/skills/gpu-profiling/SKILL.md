---
name: gpu-profiling
description: Use when measuring or speeding up GPU code, such as a slow simulation or optimization loop, low GPU utilization, out-of-memory errors, or a reported speedup from PyTorch, JAX, or CUDA.
---

# GPU Profiling

Measure before changing code. For any speedup you report, also follow [benchmark-checklist](../benchmark-checklist/SKILL.md).

## Record the setup

GPU model and count, driver and CUDA versions, library versions, precision, problem size, and whether other processes use the GPU (`nvidia-smi`).

## Time correctly

- GPU calls return before the work ends. Synchronize before reading the clock: `torch.cuda.synchronize()` in PyTorch, `block_until_ready()` on the result in JAX.
- Report the first call (compilation, caching, allocation) apart from steady state.
- Time the whole step a user waits on as well as the kernel: data loading, host-device transfer, and saving.
- Repeat, and give the median and range.

## Find the limit

| Question | Tool |
|---|---|
| Is the GPU busy at all? | `nvidia-smi dmon` |
| CPU, transfers, or kernels, and where are the gaps? | Nsight Systems (`nsys profile`) |
| Which operation in the framework? | `torch.profiler`, `jax.profiler` |
| Why is one kernel slow: compute or memory bandwidth? | Nsight Compute (`ncu`), on a short run |

The utilization figure of `nvidia-smi` is the share of time some kernel was running. 100% does not mean the GPU is used well.

## Common causes

- Small transfers or `.item()` calls inside a loop, which force a synchronization.
- Recompilation in JAX when array shapes or static arguments change.
- Work too small to fill the GPU. Batch over wavelengths, angles, or parameters.
- `float64` or `complex128` where lower precision is enough. Compare the results before and after changing precision.

## Memory

- Use the framework's peak counter, such as `torch.cuda.max_memory_allocated()`. `nvidia-smi` also counts cached memory.
- JAX preallocates most of the GPU memory by default. Set `XLA_PYTHON_CLIENT_PREALLOCATE=false` while you measure use.
- Estimate how memory grows with problem size before scaling up.

## Report

The limiter and its evidence, before and after times with run count and range, peak memory, and a check that the numerical result did not change beyond the stated tolerance.
