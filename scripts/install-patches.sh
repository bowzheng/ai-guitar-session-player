#!/bin/bash
# Copy only the four Logic channel strips from the companion starter pack.
set -euo pipefail
source_dir="${1:?Folder containing the four .patch packages}"
target="$HOME/Music/Audio Music Apps/Patches/Instrument/Virtual Guitar"
for voice in Clean Funk British 'Hard Rock'; do
  patch="Virtual Guitar $voice.patch"
  dir="$source_dir/$patch"
  test -f "$dir/#Root.cst"
  test "$(plutil -extract channels.0.Channel_name raw "$dir/data.plist")" = "Virtual Guitar $voice"
done
mkdir -p "$target"
for voice in Clean Funk British 'Hard Rock'; do
  patch="Virtual Guitar $voice.patch"
  if [[ -e "$target/$patch" ]]; then
    echo "Preserved existing patch $patch"
  else
    mkdir "$target/$patch"
    cp "$source_dir/$patch/"{data.plist,#Root.cst} "$target/$patch/"
  fi
done
