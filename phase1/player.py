"""Virtual Guitar • 4/4 performance compiler. String indices run low to high."""
import re, random, json, subprocess, sys, wave, struct
from pathlib import Path
from array import array
import math
OPEN=[40,45,50,55,59,64]
# Movable barre shapes on E and A strings, playable above the nut.
SHAPES={'':('022100','x02220'),'m':('022000','x02210'),'5':('022xxx','x022xx'),
 '7':('020100','x02020'),'m7':('020000','x02010'),'maj7':('0x110x','x02120'),
 'sus4':('022200','x02230'),'9':('0x0102','x21222'),'m9':('0x0002','x20222'),
 '13':('0x0122','x21224')}
def options(bar):
 if 'fretsLowToHigh' in bar:
  f=bar['fretsLowToHigh']
  if len(f)!=6 or not any(v!=None for v in f) or any(v!=None and (type(v)!=int or not 0<=v<=19) for v in f):raise ValueError('invalid fingering')
  return [f]
 m=re.fullmatch('([A-G])([#b]?)(.*)',bar['chord'])
 if not m or m[3] not in SHAPES:raise ValueError('unsupported chord '+bar['chord'])
 root='C D EF G A B'.index(m[1])+{'':0,'b':-1,'#':1}[m[2]]
 choices=[]
 for s,pattern in enumerate(SHAPES[m[3]]):
  for pos in range((root-OPEN[s])%12,16,12):
   offset=pos-int(pattern[s])
   v=[None if a=='x' else int(a)+offset for a in pattern]
   if all(x==None or 0<=x<=19 for x in v):choices.append(v)
 return choices
def finger(bars):
 paths=[(0,[],None)]
 for bar in bars:
  new=[]
  for v in options(bar):
   p=next(x for x in v if x!=None)
   def cost(item):
    score,h,last=item
    return score+.35*p+(abs(p-last) if last!=None else 0)
   best=min(paths,key=cost)
   new.append((cost(best),best[1]+[v],p))
  paths=new
 return min(paths,key=lambda a:a[0])[1]
def arrange(doc,seed):
 bpm=doc['bpm'];bars=doc['bars'];rng=random.Random(seed)
 if not 40<=bpm<=240 or not 1<=len(bars)<=256 or doc.get('meter','4/4')!='4/4' or doc.get('grid','1/16')!='1/16' or doc.get('tuningLowToHigh',OPEN)!=OPEN:raise ValueError('unsupported tempo, length, tuning or meter')
 shapes=finger(bars);events=[];ms=bpm/60000
 for j,(bar,f) in enumerate(zip(bars,shapes)):
  pat=''.join(bar['pattern'].split())
  if len(pat)!=16 or set(pat)-set('mMDduUx-'):raise ValueError(f'bar {j+1}: expected 16 slots')
  for k,c in enumerate(pat):
   if c=='-':continue
   until=next((i for i in range(k+1,16) if pat[i]!='-'),16)
   t=4*j+k/4+rng.uniform(0,9)*ms
   up=c in 'Uu' or (c=='x' and k%2)
   strings=[s for s,p in enumerate(f) if p!=None]
   if c in 'mM':strings=strings[:1]
   if up:strings.reverse()
   spread=bar.get('spreadMs',doc.get('spreadMs',14))*ms*rng.uniform(.82,1.18)
   end=4*j+until/4
   gate=bar.get('gateMs',doc.get('gateMs'))
   dur=min((end-t)*(.77 if c in 'mM' else .93),gate*ms if gate else 99)
   if c=='x':dur=min(dur,.065*bpm/60)
   for i,s in enumerate(strings):
    delta=spread*i/max(1,len(strings)-1)
    vel={'D':.94,'U':.87,'d':.78,'u':.69,'m':.73,'M':.92,'x':.54}[c]+rng.uniform(-.048,.048)
    events.append([s,f[s],t+delta,dur-delta,vel,int(c in 'mM'),int(c=='x'),0,0,int(bool(up)),0])
  for g in bar.get('notes',[]):
   s,p,step,length,kind=g[:5];amt=g[5] if len(g)>5 else 0
   a={'pick':0,'hammer':1,'pull':1,'slide':2,'bend':0,'vibrato':0}[kind]
   if not(0<=step<16 and 0<length<=16-step and 1<=s<=6 and 0<=p<=19 and 0<=amt<=3):raise ValueError(g)
   start=4*j+step/4
   if a:
    prev=[e for e in events if e[0]==6-s and abs(e[2]+e[3]-start)<1e-6]
    if not prev or (kind=='hammer' and p<=prev[-1][1]) or (kind=='pull' and p>=prev[-1][1]):raise ValueError('invalid legato '+str(g))
   events.append([6-s,p,start,length/4,rng.uniform(.76,.86),0,0,a,amt if kind=='bend' else 0,0,amt if kind=='vibrato' else 0])
 events.sort(key=lambda e:e[2]);last=[0]*6
 for s,p,t,d,*rest in events:
  if d<=0 or t<last[s]-1e-8:raise ValueError('overlap or impossible gate on string '+str(6-s))
  last[s]=t+d
 if not events:raise ValueError('empty')
 return shapes,events
def vlq(v):
 b=[v&127];v>>=7
 while v:b.append(128|(v&127));v>>=7
 return bytes(reversed(b))
def midi(path,bpm,ev,bars):
 q=960;msgs=[]
 def put(t,priority,*data):msgs.append((t,priority,bytes(data)))
 put(0,-2,255,81,3,*round(6e7/bpm).to_bytes(3,'big'))
 put(0,-1,255,88,4,4,2,24,8)
 for ch in range(6):
  # Declare pitch bend range as +/- 12 semitones via RPN 0.
  for i,(cc,value) in enumerate([(101,0),(100,0),(6,12),(38,0),(101,127),(100,127)]):
   put(0,-10+i,176+ch,cc,value)
 for s,p,t,d,v,m,x,a,b,u,w in ev:
  on=round(t*q);off=round((t+d)*q);key=OPEN[s]+p
  for cc,val in [(20,1 if x else a+1 if a else 0),(21,127*m),(22,127*u),(23,round(w*32))]:put(on,2,176+s,cc,val)
  put(on,3,144+s,key,round(127*v));put(off,0,128+s,key,0)
  if b:
   for i in range(32):
    val=8192+round(8191*b/12*min(1,i/11,(31-i)/10))
    put(on+int(i*(off-on)/32),4,224+s,val&127,val>>7)
   put(off,1,224+s,0,64)
 put(4*q*bars,9,255,47,0)
 buf=bytearray();last=0
 for tick,_,msg in sorted(msgs):buf+=vlq(tick-last)+msg;last=tick
 path.write_bytes(b'MThd'+struct.pack('>IHHH',6,0,1,q)+b'MTrk'+struct.pack('>I',len(buf))+buf)
def main(src,out):
 doc=json.loads(Path(src).read_text());out=Path(out);out.mkdir(exist_ok=True,parents=True)
 bpm=doc['bpm'];bars=len(doc['bars']);lines=[]
 for idx,name in enumerate(['Left','Right']):
  seed=doc.get('seed',42)+idx*719
  shapes,events=arrange(doc,seed)
  (out/(name+'.json')).write_text(json.dumps(dict(shapes=shapes,events=events),indent=1))
  midi(out/(name+'.mid'),bpm,events,bars)
  lines.append(f'{name} {bpm} {bars} {seed} {len(events)}')
  lines.extend(' '.join(map(str,e)) for e in events)
 subprocess.run([Path(__file__).resolve().with_name('engine')],cwd=out,input='\n'.join(lines)+'\n',text=True,check=True)
 tracks=[]
 for name in ['Left','Right']:
  f=out/(name+'.raw')
  x=array('d')
  with f.open('rb') as raw:
   x.fromfile(raw,f.stat().st_size//8)
  if not all(map(math.isfinite,x)) or not any(x) or abs(len(x)-round((bars+1)*240*48000/bpm))>1:
   raise ValueError('invalid engine output')
  for i in range(960):x[i-960]*=i/959
  tracks.append(x)
  f.unlink()
 gain=.68/max(max(map(abs,x)) for x in tracks)
 with wave.open(str(out/'Left.wav'),'wb') as l, wave.open(str(out/'Right.wav'),'wb') as r, wave.open(str(out/'Stereo_DI.wav'),'wb') as stereo:
  for w in (l,r,stereo):w.setparams((2 if w is stereo else 1,3,48000,0,'NONE','NONE'))
  for start in range(0,len(tracks[0]),32768):
   pair=[]
   for w,x in zip((l,r),tracks):
    pcm=b''.join(round((v*gain)*8388607).to_bytes(3,'little',signed=True) for v in x[start:start+32768])
    w.writeframesraw(pcm)
    pair.append(pcm)
   inter=bytearray(len(pair[0])*2)
   for i in range(6):inter[i::6]=pair[i//3][i%3::3]
   stereo.writeframesraw(inter)
 print(shapes)
if __name__=='__main__':main(*sys.argv[1:])
