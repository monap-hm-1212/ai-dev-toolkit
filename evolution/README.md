# Skill evolution

Use Python 3.9+ on Linux. The CLI maintains a project-local SQLite registry of category-scoped skill rules. Render approved rules into the context your agent loads with `render` (JSON) or `render --category ID` (Markdown). Existing skill documents can supply text through the project's `initial_rules`. The registry owns only its managed rules.

## Try it

From this directory, run:

```bash
python3 -m unittest discover -v
bash example/demo.sh
```

The demo creates a temporary project, imports a synthetic Claude Code stream, proposes a whitespace rule from feedback, runs matched validation, ablation and held-out trials, and previews adoption. It prints the project path and proposal ID. To exercise governance interactively, substitute those values below:

```bash
python3 evolve.py PROJECT apply PROPOSAL
python3 evolve.py PROJECT render
python3 evolve.py PROJECT rollback PROPOSAL --dry-run
python3 evolve.py PROJECT rollback PROPOSAL
```

Both mutations display the change and require the operator to type the action and exact proposal ID at the controlling terminal. SQLite commits the version and audit entry together. Rollback restores the latest active adoption first. The audit is local history under the workstation user's control. For independent approval or tamper resistance, put the registry under a separately administered account.

See the [optional Promptfoo example](../tools/README.md#offline-skill-evaluation) to compare the validation fixture in a second local backend.

## Configure a project

Copy [the example](example/project.json) and its two worker scripts. Put only approved, public configuration in the project file. A project is one experiment with fixed task IDs, inputs, and split assignments. Create a new directory for a revised dataset. Choose distinct cases and check for semantic duplicates when preparing splits. Evolution supplies evidence, validation guides selection, and test is a final check for a frozen candidate. A completed held-out evaluation is recorded once per proposal. Reusing its findings to tune later candidates requires fresh test data.

* Each task supplies an ID, split, category, input and expected result. Each evaluation split needs cases in the target category and at least one other category. All cases in that split run.
* Optional `categories` maps stable IDs to matching phrases. Optional `initial_rules` maps public rule IDs to objects containing `category` and `text`. Both initialize a new registry. Use one independently testable instruction per ID.
* `actions` maps public provider tool names or runner actions to normalized behavior names. `model` pins the trial configuration. The project runner is responsible for honoring it and the supplied seed.
* `runner` and `evaluator` name standalone Python files. Each invocation receives only its script and a read-only `request.json` inside the existing `sandbox.sh`. Both return one JSON object on stdout (64 KiB maximum). The runner receives `input, seed, model, rules` and returns `actions` plus project-defined result fields. The evaluator receives `input, expected, observation` and returns a numeric `score` in [0, 1]. A failed sandbox launch stops the experiment. Workers must operate within the existing offline sandbox.
* `repeats`, `max_executions`, `timeout_seconds` and `total_seconds` bound each experiment. One execution comprises a runner and its scorer. Each worker also has a timeout. The minimum is two repetitions. Baseline and candidate use the same cases, seeds, model, worker bytes and sandbox, in reproducibly shuffled arm order. Validation requires every task's mean candidate score to meet `min_score` and equal or exceed its baseline.

## Import and evolve

```bash
python3 evolve.py PROJECT log claude-code metadata.json --events stream.jsonl
python3 evolve.py PROJECT log codex metadata.json --events events.jsonl
python3 evolve.py PROJECT diagnose RUN
python3 evolve.py PROJECT propose RUN RULE
python3 evolve.py PROJECT validate PROPOSAL
python3 evolve.py PROJECT ablate PROPOSAL
python3 evolve.py PROJECT test PROPOSAL
python3 evolve.py PROJECT apply PROPOSAL --dry-run
```

The adapters read Claude Code stream-JSON assistant tool uses and Codex exec JSONL completed tool items. Supply the task, effective model configuration, actually loaded skill versions and rule IDs, evaluation, and human feedback in a [metadata sidecar](example/failure.json). For other providers, use `log normalized metadata.json` and supply `actions` in the sidecar. The persisted [execution record schema](run.schema.json) is independent of the provider. Each import receives a distinct run ID and UTC audit timestamp.

Only configured action names and explicitly selected context/model fields survive projection. Tool arguments, commands, model reasoning and transcript bodies are discarded. Common credential formats, sensitive field values and email addresses are masked. Add project-specific regular expressions via `redact` for names, paths and other confidential vocabulary. Use public identifiers and reviewed summaries for free text. Pattern matching cannot recognize arbitrary confidential prose.

A diagnosis uses a human cause, evaluator cause, or the first configured `failure_patterns` match on a failed evaluation (for example `{"check":"required-field","cause":"Required field omitted"}`). Matching phrases map the cause to a category. Unmatched causes propose a deterministic new ID; creating the first rule proposal records that category. Use `category ID TERM [TERM ...]` to revise matching phrases while preserving the ID and history. Ambiguous matches require refinement.

A proposal changes one rule in one category, using a supplied correction or `--text`. It records the source run, exact old/new text, diff and baseline digest. `--remove` proposes deletion. Changes to the active baseline require a fresh proposal and validation. Use `history KIND` to inspect records, including category revisions, proposals, trial arms, decisions and version snapshots.

## Attribution and research scope

`ablate PROPOSAL` tests the proposed rule text present versus absent (the old text for a removal). `attribute RULE` performs the same intervention on an active rule. Trials record behavior sequences and outcome deltas. Across the tested pairs, uniformly positive, negative or zero effects label a rule beneficial, harmful or neutral. Mixed signs, mixed zero/nonzero effects, or fewer than `min_pairs` pairs (default 2) are inconclusive. Reports include category-specific labels. These descriptive labels apply to the tested panel; they carry no population-level significance or claim that a behavior mediates the outcome.

`prune RULE` generates a removal patch from a current neutral or harmful active-rule intervention. It links the report ID and uses the same validation and human approval path. Observational logs can motivate a proposal but cannot generate attribution labels.

SkillACE induces an error taxonomy from trajectories and maintains a fine-grained skill for each category. This implementation uses project-defined signals, phrase matching and reviewed correction text. [SkillACE, section 3](https://arxiv.org/html/2611.37670v1)

SACD learns a constrained causal graph from interventions on skill chunks and behaviors. This implementation measures paired single-rule interventions. Graph learning and behavior-mediated predictions are deferred until a project has adequate coverage of both intervention types. The implementation uses the Python standard library and the toolkit's existing sandbox. No paper code, models or datasets were incorporated. [SACD, method](https://arxiv.org/html/2612.15898v1)
