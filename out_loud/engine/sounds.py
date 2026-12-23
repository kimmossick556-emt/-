"""sounds.py - sound effects (ElevenLabs text-to-sound). Everything is cached; `python sounds.py` makes what is missing and prints a short analysis."""
import sys,os,json,subprocess; import numpy as np, soundfile as sf
from eleven import sfx,each,V
OUT=os.path.join(os.path.dirname(V),'fx'); os.makedirs(OUT,exist_ok=True)
FX={ # name: (prompt, seconds, loop)
'steps_shoe':('slow footsteps of an old man in leather shoes on a stone alley at night, close, dry recording, no music',6,False),
'steps_rubber':('small soft footsteps in rubber slippers on stone ground, light and short steps, close, dry recording, no music',6,False),
'steps_snow':('slow footsteps in fresh dry snow, crunching softly, close, no music',6,False),
'pop':('a stiff paper pop-up card snapping open, crisp short paper pop, repeated four times with pauses',4,False),
'fold':('small pieces of stiff paper sliding and clicking into place, delicate, close, repeated four times with pauses',4,False),
'lamp_on':('an old electric lantern switched on, soft click and a faint warm hum, repeated three times with pauses',4,False),
'lamp_off':('an old lamp switched off, soft low click, the hum dies away, repeated three times with pauses',5,False),
'wind':('cold autumn wind rising in a narrow alley, dry leaves scraping over the ground, no music',9,False),
'flutter':('many large sheets of paper fluttering and flying away in the wind, soft, no music',5,False),
'bump':('a forehead bumping into a wooden beam, short dull wooden knock with a little dust falling, single',2,False),
'cloth':('a long cotton bandage being wound and unwound by hand, soft fabric rustle, close, quiet room',5,False),
'paper':('an old letter taken out of an envelope and unfolded slowly, thin paper crackle, close, quiet room',4,False),
'stamp':('a small wooden name seal pressed on paper on a wooden table, soft thud, then lifted, close',2,False),
'chalk':('chalk drawing one long line on a school blackboard, close, single stroke',2,False),
'pen':('ballpoint pen writing quickly on paper on a counter, close',3,False),
'bus_come':('an old city bus approaches slowly in snow and stops, air brakes hiss, folding doors open, no voices',6,False),
'bus_go':('folding bus doors close and an old city bus drives away slowly into the distance, no voices',6,False),
'sickle':('a sickle cutting through a bunch of dry rice stalks, one swing',2,False),
'whoosh':('paper cut-outs flying past softly, light airy whoosh, repeated three times with pauses',4,False),
'drop':('a single drop of water falling on paper, soft, close, very quiet',1.5,False),
'sigh':('one small soft sigh of an elderly woman through the nose, close, quiet room, no words, no music',1.6,False),
'puff':('a woman exhales through loosely closed lips, one long airy pfff, close, dry, no words, no music',1.5,False),
'gasp':('three people gasp softly in surprise at the same moment, very short, no words, no music',1.2,False),
'breath':('an elderly woman breathes out slowly once in cold winter air, close, quiet, no words, no music',2.2,False),
'sniff':('a woman sniffles once with a wet nose and then takes a shaky breath in, close microphone, clearly audible, no words, no music',2.4,False),
'chuckle':('an elderly woman chuckles softly and warmly, relieved, short, close, no words, no music',2.2,False),
'amb_night':('quiet autumn night in a small village alley, soft crickets, no people, no music',12,True),
'amb_bank':('small quiet bank branch, soft distant murmur and typing, no clear words, no music',8,True),
'amb_bath':('muffled water and wooden buckets echoing from inside an old public bath house, heard from the street',5,True),
'amb_class':('old village classroom, a few elderly women murmuring, wooden chairs, soft, no clear words',5,True),
'amb_field':('rice field in warm autumn wind, dry stalks rustling, soft insects, no music',8,True),
'amb_snow':('very quiet snowy morning in a small village, muffled air, a few sparrows far away, no music',12,True),
'amb_room':('quiet old room at night, a wall clock ticking softly, no music',10,True),
'amb_rain':('steady soft rain outside the window heard from inside a quiet office',5,True),
}
def make(names):
    def one(n):
        p,s,l=FX[n]; o=f'{OUT}/{n}.mp3'
        try: sfx(p,o,s,.45,l)
        except Exception as e: return n,str(e)[:160]
        w=f'{OUT}/{n}.wav'; subprocess.run(['ffmpeg','-y','-loglevel','error','-i',o,'-ar','48000',w],check=True); os.remove(o); return n,None
    return each([lambda n=n:one(n) for n in names],2)
def hits(x,sr,gap=.12,rel=.18):
    """onsets of separate events: [(start,end,peak)]"""
    m=x if x.ndim==1 else x.mean(1); n=int(.005*sr); e=np.sqrt((m[:len(m)//n*n].reshape(-1,n)**2).mean(1)); e=np.convolve(e,np.ones(3)/3,'same'); th=rel*np.percentile(e,99.5); on=e>th; o=[]; k=0
    while k<len(on):
        if on[k]:
            j=k
            while j<len(on) and on[j]: j+=1
            if o and k*.005-o[-1][1]<gap: o[-1]=(o[-1][0],j*.005,max(o[-1][2],e[k:j].max()))
            else: o.append((k*.005,j*.005,e[k:j].max()))
            k=j
        else: k+=1
    return [(round(a,3),round(b,3),round(float(p),3)) for a,b,p in o]
if __name__=='__main__':
    names=sys.argv[1:] or list(FX)
    for n,err in make(names):
        if err: print(n,'ERROR',err); continue
        x,sr=sf.read(f'{OUT}/{n}.wav'); r=20*np.log10(np.sqrt((x**2).mean())+1e-9); print(f'{n:12s} {len(x)/sr:5.2f}s rms {r:6.1f} peak {abs(x).max():.2f}',hits(x,sr)[:9])
