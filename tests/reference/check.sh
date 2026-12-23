#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
root="$PWD"
out="${1:-$root/build/reference}"
[[ "$out" == /* ]] || exit 2
python3 -c 'import numpy'
mkdir -p "$out/raw" "$out/Audio"
export TMPDIR="$out"
clang++ -std=c++20 -O3 -Ivendor -Ivendor/cppgrm tests/reference/render.cpp -o "$out/render"
cd "$out"
python3 "$root/tests/reference/score.py" | ./render
python3 "$root/tests/reference/pack.py"
