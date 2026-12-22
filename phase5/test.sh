#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
out="${1:?Absolute directory for temporary builds and audition media}"
[[ "$out" == /* ]] || exit 2
mkdir -p "$out"
export TMPDIR="$out" CLANG_MODULE_CACHE_PATH="$out/modules"
work=$(mktemp -d "$out/check.XXXXXXXX")
echo "Outputs in $work"
flags=(-std=c++20 -O2 -Iphase0 -Iphase0/cppgrm)
clang++ "${flags[@]}" phase5/test_keyboard.cpp -o "$work/keyboard"
"$work/keyboard"
python3 -B phase5/preview.py "$work/Keys"
if [[ "${2:-}" == --host ]]; then
  auval -v aumu Vg04 BwZg
  clang++ "${flags[@]}" phase5/test_au.cpp -framework AudioToolbox -framework CoreFoundation -o "$work/au"
  "$work/au" "$work/Keys"
  clang++ "${flags[@]}" -fobjc-arc phase5/test_panel.mm -framework Cocoa -framework AudioToolbox -framework AudioUnit -o "$work/panel"
  "$work/panel" "$work/Panel.png"
fi
