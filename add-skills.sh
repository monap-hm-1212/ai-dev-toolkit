#!/usr/bin/env bash
set -euo pipefail
umask 077
dir=$(cd -- "$(dirname -- "$0")" && pwd -P)
case ${1:-claude} in
  claude) root=.claude ;;
  codex) root=.agents ;;
  copilot) root=.github ;;
  *) echo 'Usage: add-skills.sh [claude|codex|copilot]' >&2; exit 2 ;;
esac
(( $# <= 1 )) || exit 2
for path in "$root" "$root/skills"; do
  [[ ! -L "$path" ]] || { echo "Refusing symlink: $path" >&2; exit 1; }
done
mkdir -p "$root/skills"
for src in "$dir"/.claude/skills/*/; do
  src=${src%/}
  dest=$root/skills/${src##*/}
  if [[ -e "$dest" || -L "$dest" ]]; then
    echo "Skipping existing $dest"
  else
    cp -R "$src" "$dest"
  fi
done
licenses=$root/ai-dev-toolkit-licenses
if [[ ! -e "$licenses" && ! -L "$licenses" ]]; then
  mkdir "$licenses"
  cp -R "$dir/licenses/." "$licenses/"
fi
