---
name: token-efficiency
description: Use when a task involves large files, long logs, simulation output, many search results, or a long-running loop, or when the user asks to save tokens or cost.
---

# Token Efficiency

Everything read stays in the context and is paid for again on later turns. Keep it small without skipping checks.

## Read less

- Search for the name or error first, then read only the lines around the match.
- Do not read a file again when nothing has changed it.
- Limit command output: quiet flags, `head`, `tail`, `wc`, or a count before the full list.
- From a log, take the first error and the last lines, not the whole file.

## Compute outside the context

- For arrays, sweeps, and result files, write a script that prints only the numbers needed, such as shape, range, metrics, and failures. Do not print the data.
- Make jobs write a short summary file, and read that. Open the full log only when the summary shows a problem.

## Keep sessions short

- One task per session. In a long loop, save the plan, decisions, and results to a file, and start the next step from that file.
- Use a subagent for a broad search when only the answer is needed. It costs tokens of its own, so do not use one for a small lookup.
- Run an independent review once, at the end of a unit of work.

## Write less

- Answer first. Do not repeat file contents or command output the user has seen.
- Edit the part that changes instead of rewriting the file.

## Do not save here

Do not skip tests, convergence checks, or reading the code you change. A wrong result costs more than the tokens.
