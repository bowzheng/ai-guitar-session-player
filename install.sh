#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
python3 -c 'import sys; assert sys.version_info >= (3,9), "Python 3.9+ required"'
command -v clang++ >/dev/null || { echo 'Run xcode-select --install first'; exit 1; }
target="${CODEX_HOME:-$HOME/.codex}/skills/virtual-guitar"
if [[ -e "$target" && ! -f "$target/.virtual-guitar-install" ]]; then
 echo "Refusing to replace an unmanaged skill: $target"; exit 1
fi
bash phase1/build.sh
bash test.sh
bash phase4/build.sh "$PWD/phase4/host"
mkdir -p "$target/scripts"
touch "$target/.virtual-guitar-install"
for file in voicing.py performance.py rock_b.json blues_b.json hard_b.json vg_midi.py protocol.json MIDI.md expression.json demo.json play.py player.py preferences.json funk.json lead.json rock.json README.md engine; do
 name="$file"
 if [[ "$file" == README.md ]]; then name=FORMAT.md; fi
 cp "phase1/$file" "$target/scripts/.$name.next"
 mv -f "$target/scripts/.$name.next" "$target/scripts/$name"
done
for file in check.py edit_midi.py render_midi.py host; do
 cp "phase4/$file" "$target/scripts/.$file.next"
 mv -f "$target/scripts/.$file.next" "$target/scripts/$file"
done
chmod +x "$target/scripts/engine" "$target/scripts/host"
cp skill/virtual-guitar/SKILL.md "$target/SKILL.md"
printf 'Skill installed in %s\n' "$target"
