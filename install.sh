#!/bin/bash
# Build from a checkout. Binary packages use the same deployment code.
set -euo pipefail
cd "$(dirname "$0")"
mode="${1:---all}"
case "$mode" in
    --check) [[ $# == 1 ]] || exit 2; exec bash scripts/Install.command --check ;;
    --all|--plugin|--tools|--package) ;;
    -h|--help) echo "Usage: bash install.sh [--check | --plugin | --tools | --package]"; exit 0 ;;
    *) echo "Unknown option: $mode. Run bash install.sh --help." >&2; exit 2 ;;
esac
[[ $# -le 1 ]] || { echo "Choose one installation mode." >&2; exit 2; }
[[ "$(uname -s)" == Darwin ]] || { echo "Virtual Guitar requires macOS." >&2; exit 1; }
if [[ "$mode" == --all || "$mode" == --plugin ]]; then
    source scripts/au-install.sh
    require_logic_closed
fi
xcrun --find clang++ >/dev/null || { echo "Run xcode-select --install first." >&2; exit 1; }
export VG_BUILD_DIR="${VG_BUILD_DIR:-$PWD/build}"
[[ "$VG_BUILD_DIR" == /* ]] || { echo "Use an absolute VG_BUILD_DIR." >&2; exit 2; }
mkdir -p "$VG_BUILD_DIR"
# Stage the distribution on a local volume to preserve executable bits on exFAT.
stage=$(mktemp -d /private/tmp/vg-dist.XXXXXXXX)
trap 'rm -rf "$stage"' EXIT
payload="$stage/Virtual Guitar"
mkdir -p "$payload/Licenses"
cp scripts/Install.command scripts/au-install.sh "$payload/"
chmod +x "$payload/Install.command"
cp LICENSE "$payload/Licenses/Virtual-Guitar.txt"
cp vendor/grm/LICENSE "$payload/Licenses/GRM-Guitar.txt"
cp vendor/cppgrm/LICENSE "$payload/Licenses/cppgrm.txt"
uname -m > "$payload/architecture"
if [[ "$mode" != --tools ]]; then
    echo "Building the Audio Unit…"
    bash scripts/build-au.sh
    cp "$VG_BUILD_DIR/VirtualGuitar-AU.zip" "$payload/"
    cp "$VG_BUILD_DIR/AudioUnitSDK/LICENSE.txt" "$payload/Licenses/AudioUnitSDK.txt"
fi
if [[ "$mode" != --plugin ]]; then
    echo "Building the offline player and MIDI tools…"
    bash scripts/build-tools.sh
    scripts="$payload/skill/scripts"
    mkdir -p "$scripts"
    cp skill/virtual-guitar/SKILL.md "$payload/skill/"
    cp src/cli/*.py src/cli/*.json examples/scores/*.json docs/{MIDI,FORMAT}.md "$scripts/"
    cp "$VG_BUILD_DIR"/bin/{engine,host} "$scripts/"
    chmod +x "$scripts/engine" "$scripts/host"
fi
if [[ "$mode" == --package ]]; then
    version=$(/usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' src/au/Info.plist)
    archive="$VG_BUILD_DIR/Virtual-Guitar-$version-$(uname -m).zip"
    cp docs/Install.md "$payload/README.md"
    cp scripts/Check.command "$payload/"
    chmod +x "$payload/Check.command"
    /usr/bin/ditto -ck --norsrc --keepParent "$payload" "$archive"
    echo "Created $archive"
else
    bash "$payload/Install.command" "$mode"
fi
