#!/bin/bash
set -euo pipefail
base=$(cd "$(dirname "$0")/phase1" && pwd -P)
testdir=$(mktemp -d "${TMPDIR:-/tmp}/vg test.XXXXXXXX")
trap 'rm -rf "$testdir"' EXIT
cd "$testdir"
cp "$base"/{rock,funk,lead}.json .
for pair in rock:Rock funk:Funk lead:Lead; do
 python3 "$base/player.py" "${pair%:*}.json" "${pair#*:}"
done
python3 "$base/verify.py"
python3 "$base/player.py" "$base/demo.json" Demo
python3 "$base/test_protocol.py"
python3 "$base/test_expression.py"
python3 "$base/test_performance.py"
python3 "$base/../phase4/test_edit.py"
python3 "$base/../phase4/test_describe.py"
python3 "$base/play.py" Replay C G Am F --style rock --seed 135 --bpm 135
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
python3 "$base/player.py" Replay/score.json Same > /dev/null
cmp Replay/Stereo_DI.wav Same/Stereo_DI.wav
echo 'PASS'
