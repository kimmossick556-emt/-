"""sounds.py - the noises of the film (ElevenLabs sound effects). Every noise is asked for once and kept (audio/takes), the raw sound lies in audio/sfx/NAME.wav.
python sounds.py [names]      make what is missing and say how it sounds (length, level, strokes)"""
import sys,os,subprocess; import numpy as np,soundfile as sf; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from eleven import *
D=ROOT+'/audio/sfx/'; os.makedirs(D,exist_ok=True); SR=48000; END=', no music, no voices'
FX={      # name: (words, seconds, how strictly the words are followed, how many attempts)
 # the oar: the red thread. The same two creaks in every world
 'creak':('An old wooden oar creaks against its wooden pin and rope lashing, one slow dry wooden creak, very close, no water',2.5,.55,4),
 'dip':('A wooden oar blade dips gently into calm water, one single soft splash, then a few drops, very close, quiet lake',3,.55,3),
 'drops':('A few single water drops fall from a wooden oar into calm water, slowing down, very close, quiet',3.5,.5,2),
 # sea
 'sea':('Calm sea at dawn, tiny waves lap against the planks of a small wooden boat, water trickles along the hull, quiet, foggy',10,.45,1),
 'gulls':('Two seagulls call once or twice very far away over a calm foggy sea',7,.45,1),
 # paddy
 'paddy':('Green rice paddy on a summer morning, light breeze in the rice leaves, a skylark sings high above, a few frogs far away, shallow water',9,.45,1),
 'frogs':('A few small frogs croak gently in a rice paddy in the morning, some distance away, open air',6,.5,1),
 'rice':('A wooden boat glides slowly through tall wet rice plants, long leaves brush and swish along the wood, very close',4,.5,2),
 # pines
 'pines':('Wind sighs softly through the needles of tall pine trees on a mountain slope, one small bird, spacious',9,.45,1),
 'twigs':('A heavy wooden hull slides slowly over dry pine needles and thin twigs, soft crunching, a few small twigs snap, very close',4,.5,2),
 'needles':('Dry pine needles and thin dry twigs crunch and snap under a heavy sliding wooden boat, crisp, close, forest floor',4,.55,2),
 'pinewind':('Soft wind in the crowns of pine trees, airy high hiss of the needles slowly swelling and fading, no rumble, no birds',9,.5,1),
 'woodpecker':('A woodpecker drums on a hollow tree trunk in a forest, one short fast roll, some distance away',2.5,.55,1),
 # ridge
 'ridge':('Wind on a foggy rocky mountain ridge, low soft gusts, cold thin air, vast',8,.45,1),
 'stones':('The hull of an old wooden boat scrapes slowly over rough stones, hollow wooden knocks and gravel, very close',4,.5,2),
 # clouds
 'clouds':('Very high quiet air above the clouds, soft airy breath of wind, vast, peaceful, almost silent',12,.4,1),
 'mist':('One slow very soft airy whoosh, like a hand stroking through mist, gentle, breathy, close',2,.5,2),
 # the screening room
 'vent':('Quiet hum of a ventilation in a small dark screening room, steady low air noise, nothing else',10,.45,1),
 'tok':('One single key press on a keyboard, deep soft satisfying thock, extremely close, dry, studio recording',.7,.6,5),
 'typing':('Quick quiet typing on a laptop keyboard, soft low keys, short confident bursts, very close, quiet room',3,.55,2),
 'chairopen':('A metal folding chair is unfolded with one quick clack, small room, close',1.4,.6,4),
 'chaircreak':('A folding chair creaks once while a person leans forward slowly, metal and plastic, close, quiet room',2,.55,4),
 'squeak':('An old folding chair squeaks once, one short dry squeak, somebody leans back, very close, quiet room',1.5,.55,5),
 'chairs':('Twelve people on folding chairs all lean forward and back together in a slow rhythm, all the chairs creak at the same time, small room',5,.5,2),
 'sit':('A person in a padded jacket sits down on a folding chair, cloth rustle and a small creak, quiet room',1.8,.5,2),
 'cup':('A paper coffee cup is lifted, tiny crinkle of paper and plastic lid, very close, quiet room',1.4,.55,2),
 'door':('A heavy door of a small quiet cinema opens, soft handle click and a low short hinge sound',1.6,.55,2),
 'bag':('A thin plastic delivery bag rustles while somebody holds it, short, close, quiet room',1.6,.55,2),
 'turn':('Ten people in thick clothes turn around on their chairs at exactly the same moment, one short burst of cloth rustle and chair creaks, then complete silence, small room',1.6,.55,3),
 'cloth':('Somebody turns the head inside a thick hooded parka, one short soft nylon and cotton rustle, very close, quiet room',1.2,.55,2)}
def names(): return [(k,n) for k,(w,s,i,c) in FX.items() for n in range(1,c+1)]
def make(k,n):
    w,s,i,c=FX[k]; o=f'{D}{k}{n}.wav'
    try: p=sfx(w+END,None,s,i,n=n,fmt='pcm_48000')
    except RuntimeError as e: return k,n,str(e)[:160]
    x=np.frombuffer(open(p,'rb').read(),np.int16).astype(np.float32)/32768; m=round(len(x)/SR/s); x=x.reshape(-1,2) if m==2 else x; sf.write(o,x,SR,subtype='PCM_24'); return k,n,None
def load(k,n=1):
    """one noise as stereo samples"""
    x=sf.read(f'{D}{k}{n}.wav',dtype='float32',always_2d=True)[0]; return np.repeat(x,2,1) if x.shape[1]==1 else x
def level(x,h=240): m=(x**2).mean(1) if x.ndim==2 else x**2; q=len(m)//h; return np.sqrt(m[:q*h].reshape(q,h).mean(1)+1e-14)
def strokes(x,gap=.10,rel=.2):
    """separate events: [(start,end,level in dB)]"""
    e=level(x); e=np.convolve(e,np.ones(3)/3,'same'); on=e>rel*np.percentile(e,99.5); o=[]; k=0
    while k<len(on):
        if on[k]:
            j=k
            while j<len(on) and on[j]: j+=1
            if o and k*.005-o[-1][1]<gap: o[-1]=[o[-1][0],j*.005,max(o[-1][2],e[k:j].max())]
            else: o.append([k*.005,j*.005,e[k:j].max()])
            k=j
        else: k+=1
    return [(round(a,2),round(b,2),round(float(20*np.log10(c)))) for a,b,c in o]
if __name__=='__main__':
    J=[(k,n) for k,n in names() if not sys.argv[1:] or k in sys.argv[1:]]
    for k,n,err in each([lambda j=j:make(*j) for j in J],3):
        if err: print(k,n,'ERROR',err); continue
        x=load(k,n); e=20*np.log10(level(x)); print(f'{k}{n:<2d} {len(x)/SR:5.2f}s peak {np.abs(x).max():.2f} level {np.percentile(e,50):4.0f} ({np.percentile(e,5):4.0f} to {np.percentile(e,99):4.0f}) width {np.std(x[:,0]-x[:,1])/(np.std(x.sum(1))+1e-9):.2f}',strokes(x)[:7])
    print(spent())
