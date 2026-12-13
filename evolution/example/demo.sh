#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
project=$(mktemp -d)
cp "$here"/*.py "$here"/*.json "$here"/*.jsonl "$project/"
run() { python3 "$here/../evolve.py" "$project/project.json" "$@"; }
id=$(run log claude-code "$project/failure.json" --events "$project/events.jsonl" | python3 -c 'import json,sys; print(json.load(sys.stdin))')
run diagnose "$id"
key=$(run propose "$id" label.trim | python3 -c 'import json,sys; print(json.load(sys.stdin)["id"])')
run validate "$key"
run ablate "$key"
run test "$key"
run apply "$key" --dry-run
printf 'Project: %s/project.json\nProposal: %s\n' "$project" "$key"
