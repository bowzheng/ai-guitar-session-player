#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
out="${VG_BUILD_DIR:-$PWD/build}"
[[ "$out" == /* ]] || { echo "VG_BUILD_DIR must be an absolute path." >&2; exit 2; }
mkdir -p "$out/bin" "$out/tmp"
export TMPDIR="$out/tmp" CLANG_MODULE_CACHE_PATH="$out/modules"
for tool in engine host; do
    clang++ -std=c++20 -O3 -mmacosx-version-min=14.0 -Ivendor -Ivendor/cppgrm -Isrc/engine \
        "src/cli/$tool.cpp" -o "$out/bin/$tool"
done
