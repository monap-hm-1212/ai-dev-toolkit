#!/usr/bin/env bash
set -euo pipefail
umask 077
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
cp "$here/provider.py" "$here/../example/"{runner.py,project.json,failure.json} "$stage/"
cd "$stage"
python3 - <<'PY'
import json
from pathlib import Path

project = json.loads(Path("project.json").read_text())
cases = [{"description": t["id"], "vars": {"sample": t["input"]},
          "assert": [{"type": "equals", "value": {"answer": t["expected"]}}]}
         for t in project["tasks"] if t["split"] == "validation"]
config = {"prompts": ["baseline", "candidate"], "providers": ["file://provider.py"],
          "tests": cases, "sharing": False, "evaluateOptions": {"repeat": project["repeats"]}}
Path("config.json").write_text(json.dumps(config))
PY
bash "$here/../../sandbox.sh" env PROMPTFOO_DISABLE_TELEMETRY=1 PROMPTFOO_DISABLE_UPDATE=1 \
  PROMPTFOO_DISABLE_SHARING=1 PROMPTFOO_DISABLE_REMOTE_GENERATION=true \
  PROMPTFOO_DISABLE_REDTEAM_REMOTE_GENERATION=true bash -c '
    set -eu
    cd /tmp
    rc=0
    PATH=/usr/local/bin:/usr/bin:/bin promptfoo eval -c /work/config.json --no-share --no-write --no-cache -o /tmp/results.json >&2 || rc=$?
    if [[ -s /tmp/results.json ]]; then cat /tmp/results.json; fi
    exit "$rc"
  '
