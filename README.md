# AI Dev Toolkit

Linux launcher for Claude Code and GitHub Copilot CLI. Requires Bash, GNU coreutils, and an authenticated CLI in `../install/node_modules/.bin` or on `PATH`.

## Start a session

Run from the project root. Use the full path to `start.sh` if it lives elsewhere.

```bash
bash start.sh claude dev
bash start.sh copilot review
```

| Mode | Available tools |
| --- | --- |
| `review` (default) | Read and search files |
| `html` | Edit files, run shell commands, and use skills, for HTML pages with `visual-explainer` (rendering needs Node.js) |
| `dev` | Edit files, run shell commands, use skills, and start subagents |

## Parallel review

```bash
bash start.sh claude parallel --send < review.txt
```

Use `claude` or `copilot`. Two independent sessions review code quality and test coverage. Send only approved text (1-65,536 bytes). Each session has a five-minute timeout. Claude runs without tools. Copilot keeps the read-only `view` tool and is only instructed not to use it.

## Sandbox

Requires Bubblewrap, Python 3, and Linux user namespaces.

```bash
bash sandbox.sh --check
bash sandbox.sh COMMAND [ARG ...]
```

Expect five PASS lines. Only commands run through `sandbox.sh` are isolated. The entire current directory is readable at `/work`, including hidden files. Writes to `/work` are blocked. The sandbox uses temporary storage and a separate network namespace.

### Fix the sandbox on Ubuntu 24.04

If `--check` fails because AppArmor restricts user namespaces, run the diagnostics from the directory containing `sandbox.sh`:

```bash
bash fix-sandbox.sh --check
bash fix-sandbox.sh --apply
```

`--check` (default) changes no settings. Run `--apply` as a regular user; it may ask for `sudo`. It can install the `apparmor-profiles` package, which stays installed even if the fix fails, and load Ubuntu's `bwrap` profile, linking it into `/etc/apparmor.d/` so it persists after a reboot. If it needs to update `sandbox.sh`, it keeps a `sandbox.sh.bak.*` copy.

## Skills

Run `bash /path/to/ai-dev-toolkit/add-skills.sh` from another project root to install the bundled skills. A skill whose directory already exists is skipped and left unchanged; the others are installed. See [Third-party software](#third-party-software) for sources and licenses.

| Skill | What it does | Invocation | Source |
| --- | --- | --- | --- |
| `systematic-debugging` | Find the root cause of a bug or test failure before fixing it | automatic or `/name` | superpowers |
| `test-driven-development` | Write a failing test before implementing a feature or fix | automatic or `/name` | superpowers |
| `verification-before-completion` | Run checks and read the output before claiming work is done | automatic or `/name` | superpowers |
| `cascade` | Track dependencies, verify task outputs, and resume large projects | automatic or by name | Parcha Labs |
| `writing-plans` | Write a step-by-step plan before a multi-step task | automatic or `/name` | superpowers |
| `requesting-code-review` | Ask a fresh reviewer to check finished work | automatic or `/name` | superpowers |
| `how` | Explain how a part of a codebase works | `/name` only | pstack |
| `benchmark-checklist` | Vet a performance measurement before reporting it | `/name` only | pstack |
| `principle-explain-the-number` | Find what limits a measured number before trusting it | `/name` only | pstack |
| `visual-explainer` | Make HTML pages with diagrams that explain systems, changes, and plans | automatic or `/name` | visual-explainer |
| `simulation-verification` | Check conventions, convergence, conservation, and reference cases of physics simulations (optics, electromagnetics, depth sensors) | automatic or `/name` | this toolkit (draft) |
| `optics-plotting` | Choose colormaps, ranges, axes, and export for optical data plots | automatic or `/name` | this toolkit (draft) |
| `data-viewer-ux` | Design and test interactive HTML data viewers | automatic or `/name` | this toolkit (draft) |
| `gpu-profiling` | Time and profile PyTorch, JAX, and CUDA code | automatic or `/name` | this toolkit (draft) |
| `slurm-jobs` | Write, submit, and debug Slurm jobs, with approval before submitting or canceling | automatic or `/name` | this toolkit (draft) |
| `research-survey` | Search and read papers and research code without leaking confidential details; check evidence and licenses | automatic or `/name` | this toolkit (draft) |
| `token-efficiency` | Keep context small with large files, logs, results, and long loops | automatic or `/name` | this toolkit (draft) |

Automatic means the agent can load the skill when the task matches. Replace `name` with the skill name, for example `/how`.

The skills marked draft have not yet been tried on real work: no real simulation, GPU workload, or Slurm cluster. The Matplotlib example in `optics-plotting` has not been run.

`visual-explainer` needs Node.js to render pages. Its page check also needs `playwright-core` and Chrome or Chromium; video export also needs `ffmpeg`.

### Cascade

From the target project, run `bash /path/to/ai-dev-toolkit/add-skills.sh claude` or replace `claude` with `codex`. Start a session and ask “Use Cascade to split this migration into verifiable tasks.” In a writable session, the agent records dependencies, owners, exit checks, evidence and next actions in `.cascade/<project>.md` or an existing project plan. Resume by pointing the agent to that file.

The skill is Markdown only and requires no packages, administrator privileges or network access of its own. Offline execution requires a locally available agent backend. Independent tasks can run in parallel when the session permits delegation, or sequentially otherwise. On Slurm, use the existing `slurm-jobs` workflow for job submission approval.

## Optional development tools

Use `bash /path/to/ai-dev-toolkit/add-skills.sh claude`, `codex` or `copilot` from the destination project. The corresponding project directories are `.claude/skills`, `.agents/skills` and `.github/skills`. The default is Claude. All three use the same source skills. Keep the toolkit checkout available for scripts referenced by installed skills.

The [optional tool guide](tools/README.md) covers oss-license-audit, structural-code-search, agent-evaluation, experiment-tracking and performance-regression. It includes offline examples, prerequisites and failure behavior. The [tool manifest](licenses/tools-manifest.json) pins all six upstream revisions and their license evidence.

## Skill evolution

Use the [skill evolution CLI](evolution/README.md) to import Claude Code or Codex execution evidence, propose category-scoped rule changes, run controlled experiments, and review adoption or rollback. An offline example and tests are included.

## Third-party software

Copies of these projects are included in this repository, so installation downloads nothing from them. Some skill files are modified.

| Project | Included | License |
| --- | --- | --- |
| [parcha-skills](https://github.com/Parcha-ai/parcha-skills/tree/9d6c749e9f90a3bff3aaa1cb1a9bbd6829f40b79/cascade) | Cascade skill instructions | [MIT](.claude/skills/cascade/LICENSE), Parcha Labs, Inc. |
| [pstack](https://github.com/amcclosky/pstack) (`ea4d0ac`) | `how`, `benchmark-checklist`, `principle-explain-the-number` | [MIT](licenses/pstack), Lauren Tan |
| [superpowers](https://github.com/obra/superpowers) (`522986d`) | `systematic-debugging`, `test-driven-development`, `verification-before-completion`, `writing-plans`, `requesting-code-review` | [MIT](licenses/superpowers), Jesse Vincent |
| [visual-explainer](https://github.com/nicobailon/visual-explainer) (`916b212`) | `visual-explainer` | [MIT](licenses/visual-explainer), Nico Bailon |
| [Pele](https://github.com/obsidianmd/pele) 1.6.0 | Bundled in `visual-explainer` | [MIT](.claude/skills/visual-explainer/kit/vendor/PELE-LICENSE), kepano |
| [Lucide](https://lucide.dev) 1.14.0 | One icon, used with Pele | [ISC](.claude/skills/visual-explainer/kit/vendor/PELE-LICENSE), Lucide Icons and Contributors |

## License

This toolkit is released under the [MIT License](LICENSE). Third-party software listed above remains under its own license.
