# Optional tools

Use Bash and Python 3 on Linux. Run `bash tools/tool-check.sh` for local executable paths and reviewed versions, or pass selected names. A missing requested executable returns a nonzero status. Compare installed versions with the [source manifest](../licenses/tools-manifest.json) before use. Obtain approval before installing dependencies. The toolkit includes no tool binaries, installer scripts, external storage configuration or model credentials.

## Package license audit

From the toolkit checkout, run the following with a local project directory and a fresh report path outside it.

```bash
bash tools/license-audit.sh ./sample-project ../audit-results
```

Syft and Grant must be available in /usr/bin or /usr/local/bin inside the sandbox. Both run inside the existing offline Bubblewrap sandbox. Read `sbom.json`, `review.json` and `grant.txt` locally. A failed scan, empty inventory, missing binary, invalid policy or finding exits nonzero. Partial files may remain on failure. Pass a copy of [license-policy.yaml](license-policy.yaml) as the third argument to change the exact allowlist. Keep its JSON-compatible YAML syntax. Both required-license checks must stay enabled.

Every detected declaration is checked, including alternatives and compound expressions. Copyleft and non-commercial signals require review even alongside an allowed declaration. Unknown, custom and other unapproved declarations also require review. Resolve exceptions against upstream text and distribution context. A package inventory can omit loose scripts, skills, assets, notices and service terms. Review those separately. A passing scan provides no legal approval.

## Structural search

Run ast-grep from a trusted checkout. Point the final argument at a source file or directory. These patterns print matches without rewriting files.

```bash
ast-grep run --lang python -p '$T.cpu()' src
ast-grep run --lang python -p 'torch.matmul($A, $B)' src
ast-grep run --lang cpp -p 'cudaDeviceSynchronize()' src
ast-grep run --lang cpp -p 'cudaMemcpy($DST, $SRC, $N, cudaMemcpyDeviceToHost)' --stdin < kernels.cu
ast-grep run --lang javascript -p 'new Buffer($$$ARGS)' src
```

The CUDA example parses host-side runtime calls using the C++ grammar. Kernel launch syntax, aliases, wrappers and macro expansion can limit coverage. Inspect the enclosing code before classifying a match.

## Offline skill evaluation

Run `bash evolution/promptfoo/demo.sh > results.json` from the toolkit. The sandbox needs a system installation of Promptfoo and its Node and Python runtimes. The fixed provider calls the existing synthetic runner with the original or corrected instruction. Both arms use the same validation cases, exact JSON assertions and repeat count from the evolution example. Inspect the per-case results. The baseline is expected to fail the padded label and Promptfoo returns 100 for failed assertions. Operational failures must also be investigated. Use the [evolution CLI](../evolution/README.md) for paired governance trials, held-out tests, ablation and adoption.

The wrapper stages only public fixture files, disables caching, sharing, telemetry and updates, and runs without network access. External evaluation requires separate explicit approval for the provider, inputs and cost before any call.

## Local experiments with DVC

In a dedicated Git experiment checkout, with the reviewed DVC available, the following example records a synthetic parameter, metric and artifact. Run in a clean directory with a committed Git baseline.

```bash
export DVC_NO_ANALYTICS=1
dvc init
printf 'size: 8\n' > params.yaml
cat > trial.py <<'PY'
import json
from pathlib import Path
size = int(Path("params.yaml").read_text().split()[1])
Path("samples.txt").write_text("\n".join(map(str, range(size))))
Path("metrics.json").write_text(json.dumps({"count": size}))
PY
dvc stage add -n sample -d trial.py -p size -o samples.txt -M metrics.json python3 trial.py
git add .dvc .dvcignore .gitignore params.yaml trial.py dvc.yaml
git commit -m "Define synthetic trial"
git rev-parse HEAD
dvc exp run
dvc exp run --force --set-param size=16
dvc exp show
```

The sample forces the second run so its metric and artifact are regenerated. Verify that the two experiments report counts of 8 and 16. DVC records parameter changes and metrics against the Git baseline and stores output contents in the local cache. Preserve the cache and experiment refs for replay. For Slurm, use a distinct checkout and output directory per concurrent job, record the Git SHA, Slurm job ID and runtime environment, and collect metrics after completion. Follow the existing slurm-jobs skill for submission approval. No remote or upload is needed.

## CPU performance comparison

Run both commands on the same idle host, CPU allocation and Python environment. Use new output paths.

```bash
python3 -m pyperf timeit --name sum -o baseline.json 'sum([x for x in range(1000)])'
python3 -m pyperf timeit --name sum -o candidate.json 'sum(range(1000))'
python3 -m pyperf compare_to baseline.json candidate.json --table
```

Retain raw results, Git revisions, interpreter version and CPU metadata. Use the benchmark-checklist skill to assess variability. CUDA launches can return before device work completes. Follow gpu-profiling for synchronized end-to-end timings or device events before reporting GPU speedups.

## Verify integrations

Run `python3 -B -m unittest discover -s tools -v` from the checkout. Set `TOOLKIT_TEST_OFFLINE_CLI=1` on a Bubblewrap-capable host with the reviewed Syft, Grant and Promptfoo installations to exercise real SBOM policies and the eight offline evaluation results. The structural search test uses ast-grep when present on PATH.
