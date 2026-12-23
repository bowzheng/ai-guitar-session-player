#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
case "${1:---all}" in
    --check) [[ $# == 1 ]] || exit 2; exec bash scripts/Install.command --check ;;
    --all|--plugin|--tools) ;;
    -h|--help) echo "Usage: bash update.sh [--check | --plugin | --tools]"; exit 0 ;;
    *) echo "Run bash update.sh --help for supported options." >&2; exit 2 ;;
esac
[[ $# -le 1 ]] || exit 2
[[ -d .git || -f .git ]] || { echo "For a ZIP download, install the new archive to upgrade."; exit 1; }
[[ "$(git branch --show-current)" == main ]] || { echo "Switch to main before updating."; exit 1; }
[[ -z "$(git status --porcelain)" ]] || { echo "Save or commit local edits before updating."; exit 1; }
if [[ ${1:-} != --tools ]]; then
    source scripts/au-install.sh
    require_logic_closed
fi
git fetch origin main
git merge --ff-only FETCH_HEAD
exec bash ./install.sh "$@"
