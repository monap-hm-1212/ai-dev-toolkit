#!/usr/bin/env bash
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin
if (( $# == 0 )); then echo 'sandbox.sh --check | sandbox.sh COMMAND [ARG ...]' >&2; exit 2; fi
command -v bwrap >/dev/null || { echo 'bubblewrap が必要です' >&2; exit 1; }
root=$(pwd -P)
[[ "$root" != / && "$root" != "$HOME" ]] || { echo '専用の作業フォルダで実行してください' >&2; exit 2; }
args=(--unshare-pid --unshare-ipc --unshare-uts --die-with-parent --new-session --cap-drop ALL
 --ro-bind /usr /usr --proc /proc --dev /dev --tmpfs /tmp --dir /tmp/home
 --ro-bind "$root" /work --chdir /work)
for f in /bin /lib /lib64 /sbin; do
 if [[ -L "$f" ]]; then args+=(--symlink "$(readlink "$f")" "$f")
 elif [[ -d "$f" ]]; then args+=(--ro-bind "$f" "$f"); fi
done
if [[ $1 == --check ]]; then
 set -- python3 -IB -c '
import errno, os, tempfile
from pathlib import Path
def check(value, name):
    if not value: raise SystemExit("FAIL "+name)
    print("PASS "+name)
check(bool(os.statvfs("/work").f_flag & os.ST_RDONLY), "read-only /work")
check(not any(Path(x).exists() for x in ("/home","/root","/run","/dev/nvidia0","/dev/dri")), "host home, run, GPU paths absent")
check(not any(k in os.environ for k in ("SSH_AUTH_SOCK","ANTHROPIC_API_KEY","GITHUB_TOKEN","SLURM_JOB_ID")), "environment")
check(all(line.split(":")[0].strip()=="lo" for line in Path("/proc/net/dev").read_text().splitlines()[2:]), "network namespace")
with tempfile.TemporaryFile() as f: f.write(b"ok")
print("PASS temporary storage")
'
fi
exec env -i PATH=/usr/bin:/bin HOME=/tmp/home LANG=C.UTF-8 TMPDIR=/tmp PYTHONDONTWRITEBYTECODE=1 bwrap --unshare-user --unshare-net "${args[@]}" --remount-ro / -- "$@" </dev/null
