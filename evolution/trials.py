"""Matched interventions with isolated project-supplied executors and scorers."""
import hashlib
import json
import math
import os
import random
import signal
import subprocess
import tempfile
import time
from pathlib import Path
from statistics import mean

from records import digest, sanitize

SANDBOX = Path(__file__).resolve().parents[1] / "sandbox.sh"


def invoke(program, request, limit):
    # Expose just this program and this request through the launcher's read-only /work.
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryFile() as output:
        root = Path(tmp)
        (root / "worker.py").write_bytes(program)
        (root / "request.json").write_text(json.dumps(request))
        # Bound stdout before decoding even if the worker is faulty.
        command = ["bash", str(SANDBOX), "bash", "-c",
                   "ulimit -f 128 && exec python3 -IB /work/worker.py"]
        proc = subprocess.Popen(command, cwd=root, stdout=output, stderr=subprocess.DEVNULL,
                                start_new_session=True)
        try:
            proc.wait(timeout=limit)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            raise ValueError("Worker timed out") from None
        if proc.returncode:
            raise ValueError("Sandbox or worker failed")
        output.seek(0)
        raw = output.read(65537)
        if len(raw) > 65536:
            raise ValueError("Worker output too large")
        return json.loads(raw)


def programs(project):
    return tuple((project.root / project.config[k]).read_bytes() for k in ("runner", "evaluator"))


def fingerprint(project, workers):
    return digest([project.config, *[hashlib.sha256(w).hexdigest() for w in workers],
                   hashlib.sha256(SANDBOX.read_bytes()).hexdigest()])


def classify(deltas, minimum):
    # Descriptive labels limited to the observed panel; mixed effects stay unresolved.
    if len(deltas) < minimum:
        return "inconclusive"
    if all(d == 0 for d in deltas):
        return "neutral"
    if all(d > 0 for d in deltas):
        return "beneficial"
    if all(d < 0 for d in deltas):
        return "harmful"
    return "inconclusive"


def experiment(project, key, mode, invoke_worker=invoke):
    if mode == "attribute":
        base = project.skills()
        p = dict(rule=key, category=base[key]["category"], new=None)
        candidate = base
    else:
        p, base, candidate = project.variants(key)
    split = "test" if mode == "test" else "validation"
    tasks = [t for t in project.tasks.values() if t["split"] == split]
    target = p["category"]
    if not any(t["category"] == target for t in tasks) or not any(t["category"] != target for t in tasks):
        raise ValueError("Include target and unrelated regression cases in this split")
    variants = {"baseline": base, "candidate": candidate}
    if mode in ("ablate", "attribute"):
        present = candidate if p["new"] else base
        absent = present.copy()
        del absent[p["rule"]]
        variants = {"without": absent, "with": present}
    cfg = project.config
    repeats, budget = cfg["repeats"], cfg["max_executions"]
    minimum = cfg.get("min_pairs", 2)
    if type(repeats) != int or repeats < 2 or type(minimum) != int or minimum < 2:
        raise ValueError("Use at least two repetitions and two pairs")
    if type(budget) != int or 2 * len(tasks) * repeats > budget:
        raise ValueError("Execution budget exceeded")
    timeout, total = cfg["timeout_seconds"], cfg["total_seconds"]
    if not all(isinstance(v, (float, int)) and math.isfinite(v) and v > 0 for v in (timeout, total)):
        raise ValueError("Invalid timeout")
    workers = programs(project)
    config_hash = fingerprint(project, workers)
    if mode == "test":
        report = project.latest("validate", key)
        if not report["passed"] or report["conditions"] != config_hash:
            raise ValueError("Validate this candidate before held-out testing")
        if project.latest("test", key, optional=True):
            raise ValueError("Held-out result already recorded for this candidate")
    deadline = time.monotonic() + total

    def call(worker, request):
        left = deadline - time.monotonic()
        if left <= 0:
            raise ValueError("Experiment timed out")
        return invoke_worker(worker, request, min(left, timeout))

    rows = []
    for task in tasks:
        for index in range(repeats):
            seed = cfg.get("seed", 0) + index
            order = list(variants)
            random.Random(digest([task["id"], seed])).shuffle(order)
            pair = {}
            for arm in order:
                request = dict(input=task["input"], seed=seed, model=cfg["model"], rules=variants[arm])
                obs = call(workers[0], request)
                score = call(workers[1], dict(input=task["input"], expected=task["expected"],
                                              observation=obs))["score"]
                if type(score) not in (int, float) or not 0 <= score <= 1:
                    raise ValueError("Evaluator score must be between zero and one")
                observed = obs["actions"]
                if not isinstance(observed, list) or any(a not in cfg["actions"] for a in observed):
                    raise ValueError("Runner returned unknown behavior")
                pair[arm] = dict(score=score, actions=[cfg["actions"][a] for a in observed],
                                 version=digest(variants[arm]), rules=sorted(variants[arm]))
            rows.append(dict(task=task["id"], category=task["category"], seed=seed, order=order, arms=pair))
    result = dict(subject=key, baseline=digest(base), conditions=config_hash, model=sanitize(cfg["model"], cfg.get("redact", [])), split=split, rows=rows)
    if mode in ("ablate", "attribute"):
        deltas = [r["arms"]["with"]["score"] - r["arms"]["without"]["score"] for r in rows]
        result.update(classification=classify(deltas, minimum), paired_deltas=deltas)
        result["by_category"] = {
            cat: classify([d for d, row in zip(deltas, rows) if row["category"] == cat], minimum)
            for cat in sorted({r["category"] for r in rows})}
    else:
        checks = {}
        for task in tasks:
            samples = [r["arms"] for r in rows if r["task"] == task["id"]]
            before, after = (mean(s[arm]["score"] for s in samples) for arm in variants)
            checks[task["id"]] = after >= before and after >= cfg["min_score"]
        result.update(passed=all(checks.values()), checks=checks)
    result["id"] = digest(result)
    project.save(mode, key, result)
    return result
