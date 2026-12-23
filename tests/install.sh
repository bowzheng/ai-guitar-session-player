#!/bin/bash
# Run the exact packaged installer in an isolated home. The user's AU stays in place.
set -euo pipefail
archive="${1:?Provide a Virtual Guitar installer ZIP}"
work=$(mktemp -d /private/tmp/vg-install-test.XXXXXXXX)
media=$(mktemp -d "${TMPDIR:-/tmp}/vg-take.XXXXXXXX")
trap 'rm -rf "$work" "$media"' EXIT
export HOME="$work/Home With Spaces" PYTHONDONTWRITEBYTECODE=1
export CODEX_HOME="$HOME/Custom Codex"
skill="$CODEX_HOME/skills/virtual-guitar"
au="$HOME/Library/Audio/Plug-Ins/Components/Virtual Guitar.component"
pkg="$work/Virtual Guitar"
mkdir -p "$HOME"
/usr/bin/ditto -xk "$archive" "$work"
test -x "$pkg/Install.command"
"$pkg/Install.command" --plugin
test ! -e "$skill"
codesign --verify --strict --deep "$au"
mkdir -p "$skill"
if "$pkg/Install.command" --tools; then echo "Overwrote an unmanaged skill"; exit 1; fi
rmdir "$skill"
"$pkg/Install.command" --tools
test -x "$skill/scripts/engine" && test -x "$skill/scripts/host"
echo "$work" > "$skill/takes-root.txt"
echo '{"bpm":106,"style":"funk","seed":12}' > "$skill/scripts/preferences.json"
echo keep > "$skill/local.txt"
"$pkg/Install.command"
grep -Fqx "$work" "$skill/takes-root.txt"
grep -q '"bpm":106' "$skill/scripts/preferences.json"
grep -qx keep "$skill/local.txt"
codesign --verify --strict --deep "$au"
test ! -f "$skill/scripts/check.py"
test -f "$skill/scripts/FORMAT.md"
cd "$media"
python3 "$skill/scripts/player.py" "$skill/scripts/demo.json" Take
python3 "$skill/scripts/render_midi.py" Take/Left.mid Live.wav
test -s Live.wav
echo 'Package install, upgrade, preferences and standalone MIDI replay passed.'
