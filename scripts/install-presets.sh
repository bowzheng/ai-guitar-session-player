#!/bin/bash
set -eu
dir="${1:?Provide the folder of exported AU presets}"
target="$HOME/Library/Audio/Presets/Bowen Zheng/Virtual Guitar"
mkdir -p "$target"
for voice in Clean Funk British 'Hard Rock'; do
 file="Virtual Guitar $voice.aupreset"
 plutil -lint "$dir/$file"
 if [[ -e "$target/$file" ]]; then
    cmp -s "$dir/$file" "$target/$file" || echo "Preserved existing preset $file"
 else
    cp "$dir/$file" "$target/$file"
 fi
done
