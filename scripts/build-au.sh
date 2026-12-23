#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
out="${VG_BUILD_DIR:-$PWD/build}"
[[ "$out" == /* ]] || { echo "VG_BUILD_DIR must be an absolute path." >&2; exit 2; }
mkdir -p "$out/sdkbuild" "$out/tmp"
export TMPDIR="$out/tmp" CLANG_MODULE_CACHE_PATH="$out/modules"

sdk="$out/AudioUnitSDK"
archive="$out/AudioUnitSDK.tar.gz"
checksum=b239db6230da130d5a9576b5118f1d7e3277579d9cff8948eb0d720119fc29a1
revision=bd98b31feff57a15989fcfab4cd86dc63382b1ac
if [[ ! -d "$sdk" && -n "${VG_SDK_ARCHIVE:-}" && ! "$VG_SDK_ARCHIVE" -ef "$archive" ]]; then
    cp "$VG_SDK_ARCHIVE" "$archive"
fi
if [[ ! -d "$sdk" && ! -f "$archive" ]]; then
    git clone --depth=1 --branch AudioUnitSDK-1.4.0 https://github.com/apple/AudioUnitSDK.git "$sdk"
fi
if [[ -d "$sdk/.git" ]]; then
    [[ "$(git -C "$sdk" rev-parse HEAD)" == "$revision" ]] || { echo "Unexpected AudioUnitSDK revision." >&2; exit 3; }
else
    (cd "$out" && echo "$checksum  AudioUnitSDK.tar.gz" | shasum -a 256 -c -)
    if [[ ! -d "$sdk" ]]; then tar -xzf "$archive" -C "$out"; fi
fi

flags=(-std=c++2b -O2 -mmacosx-version-min=14.0 -I"$sdk/include" -Isrc/engine)
objects=()
for f in "$sdk"/src/AudioUnitSDK/*.cpp; do
    obj="$out/sdkbuild/${f##*/}.o"
    if [[ ! -f "$obj" || "$obj" -ot "$f" ]]; then
        clang++ "${flags[@]}" -c "$f" -o "$obj"
    fi
    objects+=("$obj")
done

# AppleDouble files on exFAT can invalidate a bundle signature.
stage=$(mktemp -d /private/tmp/vg-au.XXXXXXXX)
trap 'rm -rf "$stage"' EXIT
dest="$stage/Virtual Guitar.component"
panel="$dest/Contents/Resources/VGPanel.bundle"
mkdir -p "$dest/Contents/MacOS" "$panel/Contents/MacOS"
cp src/au/Info.plist "$dest/Contents/"
cp src/au/Panel.plist "$panel/Contents/Info.plist"
clang++ "${flags[@]}" -Ivendor -Ivendor/cppgrm -bundle src/au/VirtualGuitar.cpp "${objects[@]}" \
    -framework AudioToolbox -framework CoreAudio -framework CoreFoundation \
    -framework CoreMIDI -framework Accelerate -o "$dest/Contents/MacOS/VirtualGuitar"
clang++ "${flags[@]}" -fobjc-arc -bundle src/au/Panel.mm \
    -framework Cocoa -framework AudioToolbox -framework AudioUnit -o "$panel/Contents/MacOS/VGPanel"
COPYFILE_DISABLE=1 /usr/bin/codesign --force --sign - "$panel"
COPYFILE_DISABLE=1 /usr/bin/codesign --force --sign - "$dest"
/usr/bin/codesign --verify --strict --deep "$dest"
/usr/bin/ditto -ck --keepParent --norsrc "$dest" "$out/VirtualGuitar-AU.zip"
