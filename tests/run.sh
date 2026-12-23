#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
tests="$PWD/tests"
cli="$PWD/src/cli"
scores="$PWD/examples/scores"
export VG_BUILD_DIR="${VG_BUILD_DIR:-$PWD/build}"
export TMPDIR="$VG_BUILD_DIR/tmp" PYTHONPATH="$cli" PYTHONDONTWRITEBYTECODE=1
bash scripts/build-tools.sh
testdir=$(mktemp -d "${TMPDIR:-/tmp}/vg test.XXXXXXXX")
trap 'rm -rf "$testdir"' EXIT
cd "$testdir"
cp "$scores"/{rock,funk,lead}.json .
for pair in rock:Rock funk:Funk lead:Lead; do
 python3 "$cli/player.py" "${pair%:*}.json" "${pair#*:}"
done
python3 "$tests/verify.py"
python3 "$cli/player.py" "$scores/demo.json" Demo
python3 "$tests/test_protocol.py"
python3 "$tests/test_expression.py"
python3 "$tests/test_performance.py"
python3 "$tests/test_edit.py"
python3 "$tests/test_describe.py"
python3 "$cli/play.py" Replay C G Am F --style rock --seed 135 --bpm 135
python3 - <<'PY'
import wave,platform,hashlib,json
from pathlib import Path
print(platform.machine(),platform.python_version())
for case in ('Rock','Funk','Lead','Replay'):
 def pcm(n):
  with wave.open(case+'/'+n+'.wav') as f:
   assert f.getsampwidth()==3 and f.getframerate()==48000
   return f.readframes(f.getnframes())
 l,r,s=map(pcm,('Left','Right','Stereo_DI'))
 assert l!=r and any(l) and any(r)
 for i in range(6):assert s[i::6]==(l,r)[i//3][i%3::3]
 print(case,hashlib.sha256(s).hexdigest()[:16])
score=json.loads(Path('Replay/score.json').read_text())
assert score['bpm']==135 and score['feel']=='rock' and score['humanize']==1
PY
python3 "$cli/player.py" Replay/score.json Same > /dev/null
cmp Replay/Stereo_DI.wav Same/Stereo_DI.wav
echo 'PASS'
