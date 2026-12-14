"""Promptfoo Python provider backed by the evolution example's local runner."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def call_api(prompt, options, context):
    rules = {}
    if prompt == "candidate":
        correction = json.loads((HERE / "failure.json").read_text())["feedback"]["correction"]
        rules["trim"] = {"text": correction}
    elif prompt != "baseline":
        raise ValueError("unknown arm")
    with tempfile.TemporaryDirectory() as work:
        request = {"input": context["vars"]["sample"], "rules": rules}
        Path(work, "request.json").write_text(json.dumps(request))
        result = subprocess.check_output([sys.executable, "-I", HERE / "runner.py"], cwd=work)
    return {"output": json.dumps({"answer": json.loads(result)["answer"]})}
