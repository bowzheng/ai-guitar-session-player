"""Seeded performance controls. All timing here is in beats unless marked ms."""
import math
import random
import voicing

# Default voicing, maximum extra delay (ms), sixteenth-note accent offsets.
PROFILES = {
    'funk': ('compact',10,(0,-6,0,3,7,-5,1,4,0,-6,0,3,7,-5,1,5)),
    'rock': ('full',6,(7,-6,0,-4,3,-5,0,-3,6,-6,0,-4,3,-5,0,-3)),
    'blues': ('full',17,(4,-4,-2,0,0,-5,1,2,5,-5,-2,1,0,-5,0,3)),
    'hard': ('full',5,(6,-7,1,-4,4,-5,0,-5,6,-7,1,-4,4,-5,0,-5))
}

def number(doc,name,default,maximum):
    v=doc.get(name,default)
    if type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=maximum:
        raise ValueError(f'{name} must be between 0 and {maximum}')
    return v

class Performance:
    def __init__(self,doc,seed):
        self.style=doc.get('feel')
        if self.style is not None and (not isinstance(self.style,str) or self.style not in PROFILES):
            raise ValueError('invalid feel')
        if not self.style and ('humanize' in doc or 'timingMs' in doc):
            raise ValueError('humanize and timingMs require feel')
        self.mix=number(doc,'humanize',1,1) if self.style else 0
        default,delay,self.accents=PROFILES.get(self.style,('legacy',0,()))
        self.voicing=doc.get('voicing',default if self.mix else 'legacy')
        if self.voicing not in voicing.MODES:
            raise ValueError('invalid voicing')
        self.position=doc.get('position')
        if self.position is not None and (type(self.position)!=int or not 0<=self.position<=19
                                          or self.voicing=='legacy'):
            raise ValueError('position needs compact or full voicing and fret 0–19')
        self.rng=random.Random(seed+31001)
        self.delay=number(doc,'timingMs',delay,30)*self.mix*doc['bpm']/60000

    def strum(self,idx,k,symbol,velocity,gate):
        # One gesture per stroke. Individual strings retain their original variation.
        if not self.mix:
            return velocity,gate
        accent=self.accents[k]
        strong=symbol in 'DMU'
        if symbol=='x':
            delta=-13+accent*.55
        elif self.style=='hard' and symbol in 'mM':
            target=126 if k==0 else (100 if symbol=='M' else 84)
            return velocity+self.mix*(target/127-velocity),gate
        else:
            delta=accent+(3 if strong else -8)
        delta+=self.phrase[idx]
        if self.style=='funk':
            # Short ghost strokes leave room for the following backbeat.
            factor=.7 if symbol=='x' else (.98 if strong else .79)
        else:
            factor=.85 if symbol in 'mMx' else (1 if strong else .96)
        return min(1,max(.1,velocity+self.mix*delta/127)),gate*(1+self.mix*(factor-1))

    def note(self,e,k,kind):
        if not self.mix:
            return
        # A single hand direction for an attack. Legato and taps are not re-picked.
        if self.style=='hard':
            if kind in ('hammer','pull','slide'): v=75 if k%2 else 86
            elif kind=='tap': v=112
            elif kind=='pinch' or e[8] or e[10]: v=127
            elif e[0]==5 and k in (0,6) and e[3]>=1: v=97
            else: v=124 if k%4==0 else (103 if k%2==0 else 88)
        else:
            v=round(127*e[4])+self.accents[k]+self.phrase[int(e[2]//4)]
            if kind in ('hammer','pull','slide'): v-=17
            elif kind=='pinch' or e[8] or e[10]: v+=12
            elif k%4==0: v+=6
        e[4]+=self.mix*(max(1,min(v,127))/127-e[4])
        if kind=='pick' and self.mix>=.5:
            e[9]=k%2

    def prepare(self,bars):
        self.phrase=[self.rng.uniform(-3,3) for _ in bars]

    def warp(self,events,bars):
        if not self.delay:
            return
        # Map both ends through one monotonic clock. Shared boundaries remain
        # shared for chords, bends and hammer/pull/slide chains across bars.
        offsets=[0.]
        for slot in range(1,16*len(bars)):
            phase=slot%4
            bias={'funk':(.14,.68,.12,.48),'rock':(.12,.34,.14,.37),
                  'blues':(.20,.72,.30,.64),'hard':(.09,.42,.14,.38)}[self.style][phase]
            offsets.append(self.delay*(bias+self.rng.uniform(0,.26)))
        offsets.append(0.)
        def mapped(t):
            x=t*4
            i=int(x)
            if i>=len(offsets)-1:
                return t
            return t+offsets[i]+(x-i)*(offsets[i+1]-offsets[i])
        for e in events:
            start,end=e[2],e[2]+e[3]
            e[2]=mapped(start)
            e[3]=mapped(end)-e[2]
