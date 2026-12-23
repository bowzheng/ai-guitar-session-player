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
# The system registrar reads the real user's Library even under a temporary
# HOME. Simulate its responses here and run --check separately on the real Mac.
mkdir "$work/bin"
export PATH="$work/bin:$PATH"
cat > "$work/bin/pgrep" <<'SH'
#!/bin/bash
[[ "$*" == "-x -u $UID Logic Pro" ]] || exit 2
case "${LOGIC_STATE:-closed}" in
    open) exit 0 ;;
    unknown) exit 2 ;;
    launching) [[ -e "$HOME/started" ]] && exit 0; touch "$HOME/started" ;;
esac
exit 1
SH
cat > "$work/bin/auval" <<'SH'
#!/bin/bash
[[ "$*" == "-v aumu Vg04 BwZg" ]] || exit 2
file="$HOME/Library/Audio/Plug-Ins/Components/Virtual Guitar.component/Contents/Info.plist"
version=$(plutil -extract CFBundleShortVersionString raw "$file") || exit 3
case "${AU_STATE:-current}" in
    unavailable) exit 1 ;;
    stale) version=0.0.1 ;;
    delayed) if [[ ! -f "$HOME/retry" ]]; then touch "$HOME/retry"; version=0.0.1; fi ;;
esac
echo "Component Version: $version (test)"
[[ "${AU_STATE:-}" == incomplete ]] || echo "AU VALIDATION SUCCEEDED."
SH
chmod +x "$work/bin/"*
reject() {
    if "$pkg/Install.command" "$@" >"$work/rejection.log" 2>&1; then
        echo "Expected a rejected installation" >&2
        exit 1
    fi
}
LOGIC_STATE=open reject
grep -q 'Command-Q' "$work/rejection.log"
LOGIC_STATE=unknown reject --plugin
grep -q 'Cannot check' "$work/rejection.log"
LOGIC_STATE=launching reject --plugin
grep -q 'Command-Q' "$work/rejection.log"
AU_STATE=unavailable reject
grep -q 'Rolling back' "$work/rejection.log"
test ! -e "$au" && test ! -e "$skill" || exit 1
AU_STATE=delayed "$pkg/Install.command" --plugin
test -e "$HOME/retry"
test -x "$pkg/Check.command"
LOGIC_STATE=open "$pkg/Check.command"
test ! -e "$skill"
codesign --verify --strict --deep "$au"
mkdir -p "$skill"
if "$pkg/Install.command" --tools; then echo "Overwrote an unmanaged skill"; exit 1; fi
rmdir "$skill"
LOGIC_STATE=open "$pkg/Install.command" --tools
test -x "$skill/scripts/engine" && test -x "$skill/scripts/host"
echo "$work" > "$skill/takes-root.txt"
echo '{"bpm":106,"style":"funk","seed":12}' > "$skill/scripts/preferences.json"
echo keep > "$skill/local.txt"
before=$(stat -f '%i' "$au")
old_skill=$(stat -f '%i' "$skill")
for problem in stale incomplete; do
    AU_STATE=$problem reject
    grep -q 'validation failed' "$work/rejection.log"
    test "$(stat -f '%i' "$au")" = "$before"
    test "$(stat -f '%i' "$skill")" = "$old_skill"
    codesign --verify --strict --deep "$au"
done
LOGIC_STATE=open reject --plugin
test "$(stat -f '%i' "$au")" = "$before"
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
echo 'Logic guard, AU validation, rollback, package install, upgrade, preferences and standalone MIDI replay passed.'
