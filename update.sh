#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
case "${1:---all}" in
    --all|--plugin|--tools) ;;
    -h|--help) echo "Usage: bash update.sh [--plugin | --tools]"; exit 0 ;;
    *) echo "Run bash update.sh --help for supported options." >&2; exit 2 ;;
esac
[[ $# -le 1 ]] || exit 2
[[ -d .git || -f .git ]] || { echo "For a ZIP download, install the new archive to upgrade."; exit 1; }
[[ "$(git branch --show-current)" == main ]] || { echo "Switch to main before updating."; exit 1; }
[[ -z "$(git status --porcelain)" ]] || { echo "Save or commit local edits before updating."; exit 1; }
git fetch origin main
git merge --ff-only FETCH_HEAD
exec bash ./install.sh "$@"
