#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
out="${1:?Supply an absolute build directory on the media drive}"
[[ "$out" == /* ]] || exit 2
mkdir -p "$out/sdkbuild"
export TMPDIR="$out" CLANG_MODULE_CACHE_PATH="$out/modules"
sdk="$out/AudioUnitSDK"
if [[ ! -d "$sdk" && -f "$out/AudioUnitSDK.tar.gz" ]]; then
 (cd "$out"; echo 'b239db6230da130d5a9576b5118f1d7e3277579d9cff8948eb0d720119fc29a1  AudioUnitSDK.tar.gz' | shasum -a 256 -c -; tar -xzf AudioUnitSDK.tar.gz)
elif [[ ! -d "$sdk" ]]; then
 git clone --depth=1 --branch AudioUnitSDK-1.4.0 https://github.com/apple/AudioUnitSDK.git "$sdk"
fi
if [[ -d "$sdk/.git" ]]; then
 [[ "$(git -C "$sdk" rev-parse HEAD)" == bd98b31feff57a15989fcfab4cd86dc63382b1ac ]] || exit 3
else
 (cd "$out"; echo 'b239db6230da130d5a9576b5118f1d7e3277579d9cff8948eb0d720119fc29a1  AudioUnitSDK.tar.gz' | shasum -a 256 -c -)
fi
flags=(-std=c++2b -O2 -mmacosx-version-min=14.0 -I"$sdk/include")
for f in "$sdk"/src/AudioUnitSDK/*.cpp;do
 obj="$out/sdkbuild/${f##*/}.o"
 if [[ ! -f "$obj" || "$obj" -ot "$f" ]];then clang++ "${flags[@]}" -c "$f" -o "$obj";fi
done
# Sign the binary on a local filesystem. exFAT creates AppleDouble files
# inside bundles that invalidate the code signature.
stage=$(mktemp -d /private/tmp/vg-au.XXXXXXXX)
trap 'rm -rf "$stage"' EXIT
dest="$stage/Virtual Guitar.component"
mkdir -p "$dest/Contents/MacOS"
clang++ "${flags[@]}" -I../../phase0 -I../../phase0/cppgrm -bundle VirtualGuitar.cpp "$out"/sdkbuild/*.o -framework AudioToolbox -framework CoreAudio -framework CoreFoundation -framework CoreMIDI -framework Accelerate -o "$dest/Contents/MacOS/VirtualGuitar"
cp Info.plist "$dest/Contents/"
COPYFILE_DISABLE=1 /usr/bin/codesign --force --sign - "$dest"
/usr/bin/ditto -c -k --keepParent --norsrc "$dest" "$out/VirtualGuitar-AU.zip"
if [[ "${2:-}" == --install ]];then
 target="$HOME/Library/Audio/Plug-Ins/Components/Virtual Guitar.component"
 mkdir -p "$target"
 mkdir -p "$target/Contents/MacOS" "$target/Contents/_CodeSignature"
 cp "$dest/Contents/MacOS/VirtualGuitar" "$target/Contents/MacOS/"
 cp "$dest/Contents/Info.plist" "$target/Contents/"
 cp "$dest/Contents/_CodeSignature/CodeResources" "$target/Contents/_CodeSignature/"
 /usr/bin/codesign --verify --strict "$target"
fi
