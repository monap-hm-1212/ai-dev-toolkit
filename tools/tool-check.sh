#!/usr/bin/env bash
set -eu
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
python3 -I - "$here/../licenses/tools-manifest.json" "$@" <<'PY'
import json
import shutil
import sys

tools = {t["tool"]: t for t in json.load(open(sys.argv[1]))["tools"]}
failed = False
for name in sys.argv[2:] or tools:
    if name not in tools:
        sys.exit(f"Unknown tool: {name}")
    path = shutil.which(name)
    print(f"{name}: {path or 'missing'} (reviewed {tools[name]['version']})")
    failed |= path is None
sys.exit(failed)
PY
