#!/usr/bin/env bash
set -euo pipefail
umask 077
[[ $# -ge 2 && $# -le 3 ]] || { echo 'Usage: license-audit.sh DIRECTORY NEW-REPORT-DIR [POLICY]' >&2; exit 2; }
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
target=$(realpath -e -- "$1")
report=$(realpath -m -- "$2")
policy=$(realpath -e -- "${3:-$here/license-policy.yaml}")
[[ -d $target && $target != / && $target != "$HOME" && $report != "$target" && $report != "$target/"* ]] || { echo 'Use a project directory and a new report directory outside it.' >&2; exit 2; }
mkdir -- "$report"
# The sandbox exposes only system-installed tools, /work and temporary storage.
(cd "$target" && bash "$here/../sandbox.sh" env PATH=/usr/local/bin:/usr/bin:/bin SYFT_CHECK_FOR_APP_UPDATE=false sh -ec 'cd /tmp && exec syft scan dir:/work -o syft-json') > "$report/sbom.json" || { echo 'Syft scan failed. Check sandbox support and the system Syft installation.' >&2; exit 1; }
cp -- "$policy" "$report/policy.yaml"
rc=0
python3 -I "$here/license-report.py" "$report/sbom.json" "$report/policy.yaml" > "$report/review.json" || rc=1
(cd "$report" && bash "$here/../sandbox.sh" env PATH=/usr/local/bin:/usr/bin:/bin GRANT_CHECK_FOR_APP_UPDATE=false grant check -c /work/policy.yaml /work/sbom.json) > "$report/grant.txt" || rc=1
if (( rc )); then echo "License review or Grant failed. Inspect $report and stderr." >&2; exit 1; fi
echo "Policy checks passed. Legal approval requires separate review."
