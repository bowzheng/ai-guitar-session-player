"""Generate a fresh take from chords or a JSON score."""
import argparse,json
from pathlib import Path
from player import main
prefs=json.loads(Path(__file__).with_name('preferences.json').read_text())
p=argparse.ArgumentParser()
p.add_argument('output',type=Path)
p.add_argument('chords',nargs='*')
p.add_argument('--bpm',type=float,default=prefs['bpm'])
p.add_argument('--seed',type=int,default=prefs['seed'])
p.add_argument('--style',choices=['rock','verse','chorus','funk'],default=prefs['style'])
p.add_argument('--pattern',help='one 16-slot bar, applied to each chord')
a=p.parse_args()
if not a.chords:p.error('supply at least one chord')
template=json.loads(Path(__file__).with_name('rock.json').read_text())['bars']
patterns={'verse':template[:4],'chorus':template[4:],'funk':json.loads(Path(__file__).with_name('funk.json').read_text())['bars']}
doc={'bpm':a.bpm,'seed':a.seed,'bars':[],'spreadMs':prefs['spreadMs']}
for section in (['verse','chorus'] if a.style=='rock' and not a.pattern else [a.style]):
 for i,chord in enumerate(a.chords):
  pat=a.pattern or patterns[section][i%len(patterns[section])]['pattern']
  doc['bars'].append({'chord':chord,'pattern':pat})
if a.style=='funk':doc['gateMs']=prefs['funkGateMs']
from player import arrange
arrange(doc,a.seed)
a.output.mkdir(parents=True,exist_ok=False)
src=a.output/'score.json';src.write_text(json.dumps(doc,indent=2))
main(src,a.output)
