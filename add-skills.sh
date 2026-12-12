#!/usr/bin/env bash
set -euo pipefail
umask 077
dir=$(cd -- "$(dirname -- "$0")" && pwd -P)
[[ ! -L .claude ]] || { echo '.claude is a symlink' >&2; exit 1; }
[[ ! -L .claude/skills ]] || { echo '.claude/skills is a symlink' >&2; exit 1; }
mkdir -p .claude/skills
for src in "$dir"/.claude/skills/*/; do
  src=${src%/}
  dest=.claude/skills/${src##*/}
  if [[ -e "$dest" || -L "$dest" ]]; then
    echo "既存の $dest は変更せずスキップ"
  else
    cp -R "$src" "$dest"
  fi
done
licenses=.claude/ai-dev-toolkit-licenses
if [[ ! -e "$licenses" && ! -L "$licenses" ]]; then
  mkdir "$licenses"
  cp -R "$dir/licenses/." "$licenses/"
fi
