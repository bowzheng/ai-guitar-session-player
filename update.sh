#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
[[ -d .git ]] || { echo 'Run from a Git clone. For ZIP updates install the new archive instead.'; exit 1; }
[[ "$(git branch --show-current)" == main ]] || { echo 'Switch to main first'; exit 1; }
[[ -z "$(git status --porcelain)" ]] || { echo 'Commit or move local edits first'; exit 1; }
git fetch origin main
git merge --ff-only FETCH_HEAD
bash install.sh
