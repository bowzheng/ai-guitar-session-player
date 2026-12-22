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
panel="$dest/Contents/Resources/VGPanel.bundle"
mkdir -p "$panel/Contents/MacOS"
cp ../../phase5/Panel.plist "$panel/Contents/Info.plist"
clang++ "${flags[@]}" -fobjc-arc -bundle ../../phase5/Panel.mm -framework Cocoa -framework AudioToolbox -framework AudioUnit -o "$panel/Contents/MacOS/VGPanel"
COPYFILE_DISABLE=1 /usr/bin/codesign --force --sign - "$panel"
COPYFILE_DISABLE=1 /usr/bin/codesign --force --sign - "$dest"
/usr/bin/ditto -c -k --keepParent --norsrc "$dest" "$out/VirtualGuitar-AU.zip"
if [[ "${2:-}" == --install ]];then
 target="$HOME/Library/Audio/Plug-Ins/Components/Virtual Guitar.component"
 mkdir -p "$target"
 mkdir -p "$target/Contents/MacOS" "$target/Contents/_CodeSignature"
 mkdir -p "$target/Contents/Resources"
 # Never truncate a binary already mapped in a host. Replace signed files
 # using a new inode to preserve old processes and the kernel signature cache.
 /usr/bin/codesign --verify --deep --strict "$dest"
 for path in Resources/VGPanel.bundle/Contents/{MacOS/VGPanel,Info.plist,_CodeSignature/CodeResources} MacOS/VirtualGuitar _CodeSignature/CodeResources Info.plist; do
   dir=$(dirname "$target/Contents/$path")
   mkdir -p "$dir"
   tmp=$(mktemp "$dir/.vg.XXXXXXXX")
   cp -p "$dest/Contents/$path" "$tmp"
   mv -f "$tmp" "$target/Contents/$path"
 done
 touch "$target"
 /usr/bin/codesign --verify --deep --strict "$target"
fi
