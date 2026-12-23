#!/bin/bash
# Install or upgrade the current user's AU and Codex skill from a prepared folder.
set -euo pipefail
cd "$(dirname "$0")"
fail() { echo "$*" >&2; exit 1; }
[[ $# -le 1 ]] || fail "Choose one installation mode."
source ./au-install.sh
au="$HOME/Library/Audio/Plug-Ins/Components/Virtual Guitar.component"
plugin=1
tools=1
case "${1:---all}" in
    --check) check_registered_au "$au"; logic_instructions; exit 0 ;;
    --plugin) tools=0 ;;
    --tools) plugin=0 ;;
    --all) ;;
    *) fail "Usage: bash Install.command [--check | --plugin | --tools]" ;;
esac
[[ -f architecture ]] || fail "From a source checkout, run bash install.sh."
[[ "$(cat architecture)" == "$(uname -m)" ]] || fail "This package is for $(cat architecture). Use a $(uname -m) build."
skill="${CODEX_HOME:-$HOME/.codex}/skills/virtual-guitar"
if ((tools)); then
    [[ -f skill/SKILL.md && -f skill/scripts/engine && -f skill/scripts/host ]] || fail "Incomplete player package."
    [[ ! -L "$skill" && ( ! -e "$skill" || -f "$skill/.virtual-guitar-install" ) ]] || fail "Unmanaged skill preserved at $skill."
fi
if ((plugin)); then
    require_logic_closed
    [[ -f VirtualGuitar-AU.zip ]] || fail "Missing Audio Unit archive."
    if [[ -e "$au" || -L "$au" ]]; then
        [[ ! -L "$au" && "$(plutil -extract CFBundleIdentifier raw "$au/Contents/Info.plist")" == com.bowzheng.VirtualGuitar ]] ||
            fail "Unrecognized component preserved at $au."
    fi
fi

# Prepare complete replacements beside their destinations. Never write into a
# binary that Logic may still have mapped. Roll back both parts on failure.
au_stage=
skill_stage=
committed=0
cleanup() {
    local rc=$?
    trap - EXIT
    set +e
    if (( ! committed )) && [[ -n "$au_stage" && -f "$au_stage/replacing" ]]; then
        echo "Installation stopped. Rolling back the Audio Unit." >&2
    fi
    finish_stage "$skill_stage" "$skill"
    finish_stage "$au_stage" "$au"
    exit "$rc"
}
finish_stage() {
    local stage="$1" target="$2"
    [[ -n "$stage" ]] || return 0
    if (( ! committed )); then
        if [[ -f "$stage/replacing" && ! -e "$stage/new" && -e "$target" ]]; then
            mv "$target" "$stage/new" || { echo "Check $stage for the previous installation." >&2; return 1; }
        fi
        if [[ -e "$stage/previous" ]]; then
            mv "$stage/previous" "$target" || { echo "Previous installation kept at $stage/previous." >&2; return 1; }
        fi
    fi
    rm -rf "$stage"
}
replace() {
    local stage="$1" target="$2"
    if [[ -e "$target" ]]; then mv "$target" "$stage/previous"; fi
    touch "$stage/replacing"
    mv "$stage/new" "$target"
}
trap cleanup EXIT
trap 'exit 1' INT TERM HUP
if ((plugin)); then
    mkdir -p "$(dirname "$au")"
    au_stage=$(mktemp -d "$(dirname "$au")/.vg-au.XXXXXXXX")
    /usr/bin/ditto -xk --norsrc VirtualGuitar-AU.zip "$au_stage"
    bundle="$au_stage/Virtual Guitar.component"
    check_component "$bundle"
    mv "$bundle" "$au_stage/new"
fi
if ((tools)); then
    mkdir -p "$(dirname "$skill")"
    skill_stage=$(mktemp -d "$(dirname "$skill")/.vg-skill.XXXXXXXX")
    new="$skill_stage/new"
    mkdir -p "$new"
    if [[ -d "$skill" ]]; then
        /usr/bin/ditto "$skill" "$new"
        [[ ! -L "$new/scripts" ]] || fail "Custom scripts symlink preserved. Update it manually."
    fi
    /usr/bin/ditto --norsrc skill "$new"
    if [[ -f "$skill/scripts/preferences.json" ]]; then
        cp -p "$skill/scripts/preferences.json" "$new/scripts/preferences.json"
    fi
    chmod +x "$new/scripts/engine" "$new/scripts/host"
    touch "$new/.virtual-guitar-install"
fi
if ((plugin)); then
    require_logic_closed
    replace "$au_stage" "$au"
    check_registered_au "$au"
fi
if ((tools)); then replace "$skill_stage" "$skill"; fi
committed=1
if ((plugin)); then
    logic_instructions
fi
if ((tools)); then echo "Codex skill installed at $skill. Use Python 3.9 or later to run the player."; fi
