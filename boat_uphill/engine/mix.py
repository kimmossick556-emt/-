"""mix.py - the whole sound of the film.   python mix.py -> audio/mix.wav, audio/music.wav (the music alone at its places in the film, not lowered under the words; 48 kHz stereo, 59.6 s), audio/lines.json (from voices.py) and a report   (python score.py first, once)
Two spaces: the cinema (the boat film fills the screen: wide, deep, near) and the small dark room (the same sound out of two small loudspeakers; its echoes are computed from its walls, seats and speakers as in room.py).
The red thread: the oar. Every even second the blade dips, +.35 s the pin creaks at the push, +1.35 s on the way back; the same creak in every world, only what the hull touches changes.
The key: always the same "tok", exactly on the frame, in a small hole of silence; then the new world runs outward."""
import os,sys,json,re,subprocess; import numpy as np,soundfile as sf; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); import timeline as TL,sounds as FX; from scipy.signal import butter,sosfilt,sosfiltfilt,oaconvolve,resample_poly,firwin2; from scipy.ndimage import maximum_filter1d,uniform_filter1d
ROOT=os.path.dirname(HERE); A=ROOT+'/audio'; B=ROOT+'/build/sound'; os.makedirs(B,exist_ok=True); SR=48000; NT=int(round(TL.TOTAL*SR)); db=lambda v:10**(v/20); STOP=46.; LUFS=-14.; CEIL=-1.4
def bp(x,lo=None,hi=None,o=2):
    if lo: x=sosfilt(butter(o,lo,'hp',fs=SR,output='sos'),x,axis=0)
    if hi: x=sosfilt(butter(o,hi,'lp',fs=SR,output='sos'),x,axis=0)
    return x
def eq(x,*pts):
    f,g=zip(*pts); q=np.r_[0,np.geomspace(20,SR/2,160)]; h=firwin2(1023,q/(SR/2),10**(np.interp(np.log2(np.maximum(q,1)),np.log2(f),g)/20)); p=np.zeros((511,)+x.shape[1:],np.float32); return oaconvolve(np.concatenate([x,p]),h[:,None] if x.ndim==2 else h,axes=0)[511:511+len(x)].astype(np.float32)
def st(x): return np.stack([x,x],1) if x.ndim==1 else x
def pan(x,p=0.,wide=1.):
    """a stereo piece moved to p (-1 left .. 1 right), its own width kept by `wide`"""
    x=st(x); m,s=x.mean(1),(x[:,0]-x[:,1])*.5*wide; a=(np.clip(p,-1,1)+1)*np.pi/4; return np.stack([m*np.cos(a)*1.414+s,m*np.sin(a)*1.414-s],1).astype(np.float32)
def put(t,x,at,g=0.):
    i=int(round(at*SR)); a=max(0,i); b=min(len(t),i+len(x)); x=st(x)
    if b>a: t[a:b]+=(x[a-i:b-i]*db(g)).astype(np.float32)
def fade(x,a=.01,b=.03):
    x=x.copy(); n,m=min(int(a*SR),len(x)//2),min(int(b*SR),len(x)//2); k=(lambda v:v[:,None]) if x.ndim==2 else (lambda v:v)
    if n: x[:n]*=k(np.sin(np.linspace(0,np.pi/2,n))**2)
    if m: x[-m:]*=k(np.cos(np.linspace(0,np.pi/2,m))**2)
    return x
def lin(*k): x,y=zip(*k); return np.interp(np.arange(NT)/SR,x,y).astype(np.float32)      # a curve over the film: (second, value)
def steps(*k,s=.02):
    """gains in dB that change at the cuts: (second, dB); crossed as amplitudes, so that no hole opens between the screen and the small boxes"""
    p=[(0.,k[0][1])]
    for t,v in k[1:]: p+=[(t-s,p[-1][1]),(t+s,v)]
    return lin(*[(t,10**(v/20) if v>-80 else 0.) for t,v in p])
CUT={}
def cut(n,k=1,a=0.,b=None,peak=-12.,lo=None,hi=None,fi=.004,fo=.05,rate=1.):
    """a piece of a recorded noise, its loudest 5 ms at `peak` dB; rate: played faster and higher"""
    key=(n,k,a,b,peak,lo,hi,fi,fo,rate)
    if key not in CUT:
        x=FX.load(n,k); x=bp(x,lo,hi)[int(a*SR):int(b*SR) if b else None]
        if rate!=1: q=np.arange(0,len(x)-1,rate); i=q.astype(int); f=(q-i)[:,None]; x=(x[i]*(1-f)+x[i+1]*f).astype(np.float32)
        x=fade(x,fi,fo); CUT[key]=(x/(FX.level(x).max()+1e-9)*db(peak)).astype(np.float32)
    return CUT[key]
def bed(n,k,d,rms,a=.3,b=None,lo=None,hi=None,xf=.6):
    """a steady noise for d seconds, looped without a seam"""
    x=bp(FX.load(n,k),lo,hi); x=x[int(a*SR):int(b*SR) if b else len(x)-int(.4*SR)]; m=int(xf*SR); w=np.linspace(0,np.pi/2,m)[:,None]; o=x.copy()
    while len(o)<d*SR: o=np.concatenate([o[:-m],o[-m:]*np.cos(w)+x[:m]*np.sin(w),x[m:]])
    o=o[:int(d*SR)]; return (o/np.sqrt((o**2).mean())*db(rms)).astype(np.float32)
# ================= the small room =================
def room(src,ear=(0.,3.9,1.2),look=-1,rt=.30,seed=1,size=(6.8,9.6,3.1),only=False,near=1.):
    """what two ears hear of a source: way, side and loudness from the mirror images of the walls, then a short dull tail. look -1: toward the screen (then right = -x), +1: toward the people. Direct sound at 1 m = 1"""
    L=np.array(size); c=np.array([3.4,0,0]); s,e=np.array(src)+c,np.array(ear)+c; n=int(.42*SR); o=np.zeros((n,2)); d0=max(.35,np.linalg.norm(s-e)); r=np.random.default_rng(seed); al=.161*L.prod()/(rt*2*(L[0]*L[1]+L[0]*L[2]+L[1]*L[2])); be=np.sqrt(max(.1,1-al)); B_=[np.zeros((n,2)) for _ in range(4)]
    for i in range(-3,4):
        for j in range(-2,3):
            for k in range(-3,4):
                q=np.array([(1-2*(i%2))*s[0]+2*L[0]*((i+1)//2),(1-2*(j%2))*s[1]+2*L[1]*((j+1)//2),(1-2*(k%2))*s[2]+2*L[2]*((k+1)//2)]); m=abs(i)+abs(j)+abs(k); v=q-e; D=max(.35,np.linalg.norm(v)); side=v[0]/D*look      # side >0: right
                for h,g in enumerate((-1,1)):
                    a=np.sqrt(max(.04,.5+.46*g*side)); u=(D-d0)/343*SR+.00030*SR*(1-g*side)*.5+8; z=int(u); f=u-z
                    if z<n-2: w=a/D*be**m*(1 if m else near); B_[min(3,m)][z,h]+=w*(1-f); B_[min(3,m)][z+1,h]+=w*f
    o=B_[0]
    for m,hi in ((1,7000),(2,4200),(3,2600)): o=o+bp(B_[m],None,hi,1)
    t=np.arange(n)/SR; T=sum(bp(r.standard_normal((n,2)),lo,hi)*np.exp(-6.91*t/(rt*k))[:,None]*w for lo,hi,k,w in((90,400,1.25,1.),(400,1600,1.,1.),(1600,5000,.7,.6))); o=o+T*(np.clip((t-.018)/.02,0,1)*.0052)[:,None]
    if only: o[:int(.0012*SR)]=0
    return bp(o,60,None,1).astype(np.float32)
def through(x,h): x=x if x.ndim==1 else x.mean(1); return np.stack([oaconvolve(x,h[:,c]) for c in range(2)],1).astype(np.float32)
SEATS=dict(mop=(-1.25,3.30),granny=(-.64,3.44),client=(-.03,3.34),friend=(.68,3.58),director=(1.30,3.30),perm=(-1.16,4.60),beanie=(-.26,4.50),elder=(.40,4.45),student=(1.38,4.55),rider=(-.57,5.78),guard=(.10,5.90),office=(.78,5.75))      # as in room.py
def speakers(x):
    """the film sound out of the two small wooden boxes beside the screen"""
    m=x.mean(1,keepdims=True); y=m*.75+x*.25; y=eq(y,(20,-60),(90,-30),(150,-12),(230,-2),(420,1.5),(900,0),(1700,2),(2800,2.5),(4500,-2),(6500,-9),(9000,-22),(20000,-60)); y=np.tanh(y*2.2)/2.2; o=np.zeros((len(x),2),np.float32)
    for c,X in ((0,2.8),(1,-2.8)): h=room((X,.32,.95),(0.,4.6,1.2),seed=20+c)*2.9; o+=through(y[:,c],h)[:len(x)]
    return o
# ================= the key =================
def tok():
    """one key, always the same: finger, bottom of the key, wood of the table, soft release. First sound at sample 0"""
    x=FX.load('tok',5).mean(1); e=np.abs(x); i=int(np.nonzero(e[int(.08*SR):]>.10*e.max())[0][0])+int(.08*SR)-int(.0008*SR); p=x[i:i+int(.125*SR)].copy(); p=fade(p,.0006,.03)/np.abs(p).max(); q=x[i+int(.125*SR):i+int(.24*SR)].copy(); q=fade(q,.004,.04)/np.abs(q).max(); n=int(.30*SR); t=np.arange(n)/SR; o=np.zeros(n); o[:len(p)]+=eq(p,(20,0),(200,1),(1200,0),(3000,-3),(7000,-7),(20000,-16))*.62; o[int(.135*SR):int(.135*SR)+len(q)]+=eq(q,(20,-6),(300,0),(3000,-3),(20000,-14))*.10
    for f,tt,g,ph in ((118,.036,.62,0),(176,.026,.42,.3),(292,.017,.34,.8),(610,.0085,.26,.2),(1130,.0048,.18,1.)): o+=g*np.sin(2*np.pi*f*t+ph)*np.exp(-t/tt)*np.minimum(1,t/.0009)
    o=np.tanh(o*1.15); o=fade(o,.0002,.08); return st((o/np.abs(o).max()*db(-11.)).astype(np.float32))
# ================= the oar and what the hull touches =================
def creaks():
    """push and return of the oar pin, out of one recording, with the wooden hull answering"""
    n=int(.35*SR); t=np.arange(n)/SR; r=np.random.default_rng(3); h=sum(g*np.exp(-t/d)*np.sin(2*np.pi*f*t+p) for f,d,g,p in((124,.020,.45,0),(181,.019,.6,1),(268,.018,.9,2),(402,.015,.9,.5),(655,.011,.7,1.5),(930,.008,.5,2.5))); o=[]
    for a,b,pk in ((.40,1.075,-23.5),(1.25,1.63,-26.)):
        x=cut('creak',1,a,b,0.,120,None,.05 if a<1 else .012,.05); x=eq(x,(20,-20),(150,0),(500,2),(1200,0),(2000,-3),(2900,-8),(4200,-6),(7000,-10),(12000,-22),(20000,-40)); w=np.stack([oaconvolve(x[:,c],h) for c in range(2)],1); w=w/FX.level(w).max(); x=np.concatenate([x/FX.level(x).max(),np.zeros((n-1,2),np.float32)]); y=x*.78+w*.50; o.append((y/FX.level(y).max()*db(pk)).astype(np.float32))
    return o
def thud(v=1.):
    n=int(.5*SR); t=np.arange(n)/SR; return st((np.sin(2*np.pi*np.cumsum(46+30*np.exp(-t/.05))/SR)*np.exp(-t/.10)*np.minimum(1,t/.012)*v).astype(np.float32))
def world(t):
    s=[w for n,a,b,k,w in TL.SHOTS if a<=t+1e-6<b and w]; w=s[0] if s else 'clouds'; return 'clouds' if w in('far','above') else w
def contact(w,k):
    """what one stroke sounds like without the creak: (offset, piece, dB)"""
    o=k%2
    if w=='sea': return [(0.,cut('dip',3 if o else 2,.17 if o else .27,1.25,-15.,110,None,.012,.35),0),(.01,thud(),-25),(.42,cut('sea',1,1.15+2.8*o,2.35+2.8*o,-25.,160,None,.25,.4),0),(1.52,cut('dip',1,1.40,2.0,-24.,300,None,.004,.2),0),(1.78,cut('drops',2,1.0,1.35,-27.,250,None,.002,.2),0)]
    if w=='paddy': return [(-.04,cut('rice',1+o,.42,1.75,-17.,170,None,.10,.6),0),(.0,cut('dip',1,.15,.8,-24.,160,None,.01,.2),0),(.05,thud(),-30),(.86,cut('rice',2-o,1.5,2.7,-22.,220,None,.30,.5),0)]
    if w=='pines': return [(-.02,cut('needles',1,.08+1.02*o,.80+.92*o,-18.,140,None,.03,.2),0),(.0,cut('twigs',1,.55,1.75,-22.,75,2600,.10,.5),0),(.04,thud(),-27),(.90,cut('needles',2,.45,1.15,-22.,200,None,.05,.3),0),(1.18,cut('needles',2,2.40,2.80,-21.,120,None,.01,.12),0)]
    if w=='ridge': return [(-.01,cut('stones',2,2.92,3.12,-17.,90,7000,.004,.08),0),(.04,thud(),-23),(.22,cut('stones',1,1.35+.8*o,2.35+.8*o,-20.,100,6000,.20,.4),0),(1.22,cut('stones',2,3.10,3.40,-23.,120,6000,.01,.12),0)]
    return [(-.16,cut('mist',2 if o else 1,.0 if o else .37,1.25 if o else 1.75,-25.,140,None,.12,.6),0)]
AMB={'sea':[('sea',1,-37.,200,None,.45)],'paddy':[('paddy',1,-36.,900,None,.3),('frogs',1,-41.,500,5200,.1)],'pines':[('pinewind',1,-36.,300,None,2.2),('pines',1,-44.,1200,None,.3)],'ridge':[('ridge',1,-33.,120,3800,.6)],'clouds':[('clouds',1,-45.,150,6000,.5),('mist',1,-49.,200,5000,.45)]}
def clip():
    """the sound of the boat film, dry and wide, as if it ran alone"""
    t=np.zeros((NT,2),np.float32); C=creaks(); r=np.random.default_rng(8); S=[(0.,8.,'sea'),(8.,12.,'paddy'),(12.,16.,'pines'),(16.,28.,'ridge'),(28.,59.6,'clouds'),(48.,52.,'sea')]
    for a,b,w in S:
        dull=a==48.; seg=np.zeros((int((b-a+1.)*SR),2),np.float32)
        for n,k,l,lo,hi,x0 in AMB[w]: x=bed(n,k,b-a+.5,l-3-(3 if dull else 0),x0,None,lo,hi); put(seg,x,0.)
        for i in range(int(round((b-a)/2))):
            q=a+2*i
            if q>=STOP and q<48 or (w=='clouds' and 48<=q<52): continue
            for off,x,g in contact(w,int(q/2)): put(seg,pan(x,-.18,.9 if w!='clouds' else 1.2),max(0,q-a+off),g-4.5-(4 if dull else 0)+(4 if q==58. else 0)) if q<56 or q==58. else None
        f=np.ones(len(seg),np.float32); m=int((b-a)*SR); f[m:]=0; h=int(.02*SR); f[m-h:m]=np.linspace(1,0,h); on=int(.06*SR); 
        if a>0: f[:on]*=0; k=int(.62*TL.WAVE.get(a,.68)*SR); f[on:on+k]*=np.linspace(0,1,k)**1.5
        seg*=f[:,None]; mute=seg
        if w=='clouds' and a==28.: i0,i1=int((STOP-a)*SR),int((52-a)*SR); mute[i0:i1]=0; k=int(.4*SR); mute[i1:i1+int(.06*SR)]=0; mute[i1+int(.06*SR):i1+int(.06*SR)+k]*=(np.linspace(0,1,k)**1.5)[:,None]
        put(t,mute[:m],a)
    for s in range(0,60,2):      # the red thread
        if STOP-.1<s<48 or 55.9<s<57.9: continue
        far=1. if 33<=s<41 else 0.
        for x,o in zip(C,(.35,1.35)): 
            if s+o<59 and not STOP-.4<s+o<48: put(t,pan(x,-.22,.8),s+o,r.normal(0,.3)-5.5*far-(2.5 if s==58 else 0))
    # a new world runs outward: its own noise, narrow and dark first, then wide and bright
    for s,w,l in ((8.,'paddy',-21.),(12.,'pines',-21.),(16.,'ridge',-20.),(28.,'clouds',-20.),(48.,'sea',-27.),(52.,'clouds',-20.)):
        z=TL.WAVE[s]; n=int(z*SR); e=np.arange(n)/SR; src={'paddy':('rice',1,.6),'pines':('pinewind',1,3.2),'ridge':('ridge',1,3.0),'clouds':('mist',1,.40),'sea':('sea',1,1.2)}[w]; x=bp(FX.load(src[0],src[1]),180)[int(src[2]*SR):][:n]; x=np.pad(x,((0,n-len(x)),(0,0))); air=bp(np.random.default_rng(int(s)).standard_normal((n,2)),350,6500).astype(np.float32); x=x/np.sqrt((x**2).mean())+air/np.sqrt((air**2).mean())*.45; lo=bp(x,None,900); u=np.clip(e/(.48*z),0,1)[:,None]; x=lo*(1-u)+x*u; m=x.mean(1,keepdims=True); x=m+(x-m)*(u*1.5); g=np.clip((e-.05)/(.42*z-.05),0,1)**1.4*np.exp(-np.clip(e-.42*z,0,9)/(.19*z)); x=x*g[:,None]; put(t,fade(x/(FX.level(x).max()+1e-9)*db(l),0,.05),s)
    for w,p in (('sea',-.75),('paddy',-.4),('pines',0.),('ridge',.4)):      # 54.0: the same stroke in five worlds at once
        for off,x,g in contact(w,27): off<.6 and put(t,pan(x,p,.6),54.+off,g-10.)
    gl=cut('gulls',1,.95,2.4,-33.,500,3800,.08,.5); far=lambda x:oaconvolve(x,HALL,axes=0).astype(np.float32); put(t,pan(gl+far(gl)[:len(gl)]*.9,.55),2.05); put(t,pan(cut('gulls',1,2.9,4.1,-36.,500,3200,.08,.5),-.6),4.7); wp=cut('woodpecker',1,.20,.86,-24.,250,5200,.002,.12); put(t,pan(wp,-.35),12.36); put(t,far(pan(wp,.4)),12.37,-7.)
    put(t,pan(cut('dip',1,1.40,2.2,-22.,250,None,.004,.3),-.1),58.92); put(t,pan(cut('drops',2,1.0,1.4,-24.,250,None,.002,.2),.1),59.20)
    return t
def outside(rt=1.6,seed=9):
    n=int(rt*SR); t=np.arange(n)/SR; r=np.random.default_rng(seed); y=bp(r.standard_normal((n,2)),200,3500)*np.exp(-6.91*t/rt)[:,None]*np.clip(t/.05,0,1)[:,None]; return (y/np.sqrt((y**2).sum(0))*.6).astype(np.float32)
HALL=outside()
# ================= the voices in their places =================
# line -> place of the mouth, place of the ears, look, gain dB, extra
def V(who,h=1.18): x,y=SEATS[who]; return (x,y,h)
PLACE=[(V('client'),(.12,4.7,1.2),-1,0.),(V('client'),(.0,2.35,1.25),1,0.),(V('director',1.05),(1.34,3.95,1.15),-1,0.),(V('perm'),(-.35,5.75,1.2),-1,2.),(V('elder'),(-.05,5.6,1.2),-1,.5),((-1.75,7.9,1.65),(-.75,3.6,1.2),1,5.),(V('friend'),(.45,4.02,1.2),-1,1.2),
       (V('director',1.05),(1.25,2.72,1.1),1,-1.),(V('friend'),(.90,2.45,1.15),1,2.),(V('director',1.05),(1.25,2.72,1.1),1,-1.),(V('client'),(.05,1.75,1.25),1,1.),(V('director',1.05),(.25,1.75,1.25),1,0.),(V('client'),(.22,4.7,1.2),-1,0.),(V('director',1.05),(.80,4.5,1.2),-1,1.5),None,None]
def helmet(x):
    """a voice behind a visor: no highs, a boxy middle, short echoes of the shell, breath in the foam"""
    y=eq(x,(20,-40),(150,-14),(260,0),(420,5),(560,3),(800,-3),(1150,3),(1500,4),(1900,-1),(2600,-1),(3300,-8),(4500,-20),(8000,-40),(20000,-60)); z=y.copy()
    for d,g in ((.00065,.42),(.00121,-.30),(.00198,.20)): k=int(d*SR); z[k:]+=y[:-k]*g
    return np.tanh(z*2.4)/2.4
def ring(y,end,rt,g,seed,n=.12):
    """the recording stops right behind the last syllable: its last tenth of a second goes on as the faint, darker echo of a room (end: second inside y, g: dB below the syllable)"""
    j=min(int(end*SR),len(y)); a=y[j-int(n*SR):j].copy(); a*=np.sin(np.linspace(0,np.pi/2,len(a)))[:,None]**2; m=int(rt*1.1*SR); t=np.arange(m)/SR; h=bp(np.random.default_rng(seed).standard_normal((m,2)),180,3800,1)*np.exp(-6.91*t/rt)[:,None]; w=oaconvolve(a,h,axes=0); w*=np.sqrt((a**2).mean()/((w[len(a):len(a)+int(.05*SR)]**2).mean()+1e-12))*db(g); o=np.zeros((max(len(y),j-len(a)+len(w)),2),np.float32); o[:len(y)]=y; o[:j]=fade(o[:j],0,.012); k=j-len(a); u=np.clip(np.arange(len(w))/(.8*len(a)),0,1)[:,None]; o[k:k+len(w)]+=(w*u).astype(np.float32); return fade(o,0,.05)
DAB={0:[(.9715,-6.)],10:[(44.5950,-9.),(44.9095,-4.)]}      # line -> hard little pops of the lips: (second in the film, dB for everything above 2.5 kHz during a few thousandths)
HISS={10:[(44.255,44.345,-6.5)]}      # line -> a consonant that hisses far more than the others of the same voice: (from, to, dB for everything above 4 kHz)
def voices(L):
    o=np.zeros((NT,2),np.float32); key=np.zeros(NT,np.float32)
    for i,q in enumerate(L):
        x=sf.read(f"{A}/{q['file']}",dtype='float32')[0]; g=0.
        for t,d in DAB.get(i,()): h=sosfiltfilt(butter(3,2500,'hp',fs=SR,output='sos'),x); j=int((t-q['at'])*SR); w=np.zeros(len(x)); z=int(.0055*SR); w[j-z:j+z]=np.hanning(2*z); x=(x-h*w*(1-db(d))).astype(np.float32)
        for u,v,d in HISS.get(i,()): h=sosfiltfilt(butter(3,4000,'hp',fs=SR,output='sos'),x); t=q['at']+np.arange(len(x))/SR; w=np.interp(t,[u-.012,u,v,v+.012],[0,1,1,0]); x=(x-h*w*(1-db(d))).astype(np.float32)
        if q['who']=='rider': x=helmet(x); x*=db(-20)/np.sqrt((x[np.abs(x)>.02]**2).mean())*.8
        if PLACE[i] is None: y=st(eq(x,(20,-12),(70,0),(160,1.5),(400,0),(3000,1),(9000,2),(20000,0)))*1.0; g=.3
        else: s,e,l,g=PLACE[i]; h=room(s,e,l,seed=40+i); h=h/np.abs(h[:int(.004*SR)]).sum(0).max(); y=through(x,h)*1.25
        if q['who']=='voice' and q['start']<55: e=q['at']+np.arange(len(y))/SR; y=y*(10**(np.interp(e,[53.86,53.97,54.12,54.25,54.42],[0.,2.8,3.6,5.6,7.6])/20))[:,None].astype(np.float32); y=limiter(y,-9.,.002,.04)[0]      # the last word is the one that counts, down to its last syllable
        if q['who']=='voice' and q['start']>55: y=eq(y,(20,0),(110,-2.5),(260,-2.),(700,1.5),(1500,4.),(3500,5.),(7000,3.5),(20000,1))*db(.8)      # the name: said low and near, a telephone must give it too
        if i==6: y=ring(y,24.505-q['at'],.42,-9.,71)
        if q['who']=='voice' and q['start']<55: y=ring(y,54.640-q['at'],.70,-8.,72)
        put(o,y,q['at'],g); k=int(round(q['at']*SR)); m=min(len(x),NT-k); key[k:k+m]=np.maximum(key[k:k+m],np.abs(x[:m]))
    return o,key
def roomsounds(L):
    """everything that happens among the chairs"""
    o=np.zeros((NT,2),np.float32); r=np.random.default_rng(12)
    def at(x,t,src,ear=(0.,4.4,1.2),look=-1,g=0.,seed=3): h=room(src,ear,look,seed=seed); h=h/np.abs(h[:int(.004*SR)]).sum(0).max(); put(o,through(x,h),t,g)
    ty=cut('typing',1,.25,1.10,-15.5,130,9000,.004,.05); put(o,pan(ty,.12,.5),6.27); put(o,room_tail(ty),6.27,-12.)
    at(cut('cup',1,.18,.74,-26.,300,None,.004,.08),5.50,(.0,3.2,1.2),(.05,2.3,1.2),1); at(cut('cup',1,.42,.74,-31.,300,None,.004,.08),42.62,(.0,3.2,1.2),(.2,1.9,1.2),1)
    p=L[3]['at']; e=L[4]['at']
    for k,t,s,g in ((3,10.17,(1.9,6.6,.6),-14.),(1,14.12,(-1.7,6.4,.6),-14.),(2,16.90,(1.3,6.9,.6),-13.),(4,17.50,(-.9,6.8,.6),-12.)):      # folding chairs: more people come
        x=FX.load('chairopen',k); c=float(np.argmax(np.abs(x).max(1)))/SR; at(cut('chairopen',k,max(0,c-.10),c+.40,g,140,9000,.02,.2),t-min(.10,c),s,(0.,4.0,1.2),-1); at(cut('sit',1+k%2,.1,.75,g-13.,120,5000,.05,.2),t+.42,s) if t>16 else None
    at(cut('door',2,.30,1.25,-20.,70,6000,.01,.35),17.93,(-1.9,9.2,1.1),(-.3,3.6,1.2),1); at(cut('bag',1,.02,.52,-26.,400,None,.02,.15),18.16,(-1.75,8.1,.9),(-.3,3.6,1.2),1); at(cut('bag',2,.55,.95,-31.,400,None,.03,.15),19.98,(-1.75,8.1,.9),(-.3,3.6,1.2),1); at(cut('cloth',1,.1,.8,-33.,200,None,.1,.3),19.55,(0.,4.,1.),(-.3,2.6,1.2),1)
    # twelve chairs row with the boat: everybody leans at the push (all chairs squeak upward) and comes back (all downward)
    BANK=[('squeak',3,.24,.80),('squeak',4,.20,.64),('squeak',5,.25,.84),('chaircreak',1,.42,.88),('squeak',4,.80,1.02),('chaircreak',4,.02,.62),('chairs',1,1.02,1.40),('squeak',3,.40,.84),('squeak',5,.45,.83),('chairs',1,2.25,2.72),('chaircreak',3,.30,.86),('squeak',1,.64,.88)]; names=[n for n in SEATS if n!='mop']
    def bend(x,a,b): n=int(len(x)/((a+b)/2)); u=np.linspace(0,1,n); q=np.cumsum(a+(b-a)*u**1.3); q=np.minimum(q,len(x)-2.); i=q.astype(int); f=(q-i)[:,None]; return (x[i]*(1-f)+x[i+1]*f).astype(np.float32)
    swell_=lambda x: x*(np.interp(np.linspace(0,1,len(x)),[0,.10,.55,.86,1],[0,.35,1,.75,0])**1.2)[:,None].astype(np.float32)
    CH=[('granny',('squeak',3,.24,.80),.74,0.),('perm',('squeak',5,.25,.84),.92,1.),('student',('squeak',3,.30,.86),1.13,-1.),('office',('squeak',5,.27,.84),.66,0.),('elder',('creak',1,.70,1.10),1.12,1.),('guard',('creak',1,.62,1.075),.90,2.),('beanie',('chaircreak',1,.42,.88),.95,-2.),('rider',('chairs',1,1.02,1.40),.9,-6.)]
    for t,up,g in ((20.35,1,0.),(21.35,0,-1.),(22.33,1,-1.),(23.33,0,-2.)):
        for i,(n,b,k,l) in enumerate(CH):
            x=cut(*b,-20.,200,9500,.02,.06); x=bend(x,*((k*.88,k*1.22) if up else (k*1.04,k*.74))); x=swell_(x[:int(.52*SR)]); sx,sy=SEATS[n]; at(x,t+r.normal(0,.013)-.03,(sx,sy,.45),(.15,7.6,1.5),-1,g+l+3.,seed=60+i)
    at(cut('cloth',1,.1,.8,-31.,200,None,.12,.3),21.22,(.8,3.5,1.),(1.,4.4,1.2)); at(cut('cloth',2,.05,.5,-30.,200,None,.03,.15),26.02,(.68,3.5,1.1),(1.4,2.6,1.1),1)
    # ten heads turn at once
    x=cut('turn',3,.05,.42,-13.,90,None,.012,.16); put(o,pan(x,0.,1.),STOP-.095); put(o,through(x,room((0.,4.,1.1),(.2,1.8,1.25),1,seed=5,only=True)),STOP-.095,-2.)
    for i,n in enumerate(names[:10]): b=BANK[(i+3)%len(BANK)]; sx,sy=SEATS[n]; x=fade(cut(*b,-26.,220,9000,.012,.06,round(1.25+.05*(i%5),3))[:int(.15*SR)],0,.06); at(x,STOP+.015+abs(r.normal(0,.012)),(sx,sy,.5),(.2,1.75,1.25),1,1.,seed=80+i)
    return o
def room_tail(x): return through(x,room((1.3,3.0,.8),(1.42,3.95,1.15),-1,seed=7,only=True))
# ================= levels =================
def follow(key,at=.05,rl=.32,look=.07):
    """how much is being said, 0..1, a little ahead of the words"""
    n=48; e=np.abs(key[:len(key)//n*n]).reshape(-1,n).max(1); e=maximum_filter1d(e,60); e=np.clip((e-.012)/.05,0,1); o=np.empty(len(e)); q=0.; a,b=np.exp(-1/(at*1000)),np.exp(-1/(rl*1000))
    for i,v in enumerate(e): q=(a if v>q else b)*q+(1-(a if v>q else b))*v; o[i]=q
    k=int(look*1000); o=np.r_[o[k:],np.zeros(k)]; return np.interp(np.arange(len(key)),np.arange(len(o))*n,o).astype(np.float32)[:,None]
def hole(before=.16,after=.055,depth=-40.):
    """just before the key everything holds its breath, right after it the new world begins"""
    g=np.zeros(NT,np.float32); t=np.arange(NT)/SR
    for s in TL.SWAPS: g=np.maximum(g,np.clip(np.minimum((t-(s-before))/(before-.05),((s+after)-t)/.03+1),0,1))
    return 10**(g*depth/20)[:,None]
def peak4(x): return np.abs(resample_poly(x,4,1,axis=0)).reshape(-1,4,2).max((1,2))[:len(x)]
def limiter(x,ceil=CEIL,look=.004,rel=.10):
    p=np.concatenate([peak4(x[i:i+SR*10]) for i in range(0,len(x),SR*10)]); g=np.minimum(1,db(ceil)/np.maximum(p,1e-9)); n=int(look*SR); g=-maximum_filter1d(-g,2*n+1); c=48; h=g[:len(g)//c*c].reshape(-1,c).min(1); o=np.empty(len(h)); q=1.; k=np.exp(-1/(rel*1000))
    for i,v in enumerate(h): q=v if v<q else k*q+(1-k)*v; o[i]=min(q,v)
    s=np.interp(np.arange(len(x)),np.arange(len(o))*c+c/2,o); s=np.minimum(uniform_filter1d(np.minimum(s,g),n),1); return x*s[:,None].astype(np.float32),float(20*np.log10(s.min()))
def ebur(p):
    r=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',p,'-filter_complex','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr; r=r[r.rfind('Summary:'):]; return {k:float(re.search(k+r':\s+(-?[\d.]+)',r).group(1)) for k in ('I','LRA','Peak')}
def lift(x,f,a,b,g):
    """one note of the music (and its octave) louder by g dB from a to b"""
    i,j=int((a-.4)*SR),int((b+.4)*SR); s=x[i:j].copy(); y=sum(sosfiltfilt(butter(2,(q*.957,q*1.045),'bp',fs=SR,output='sos'),s,axis=0) for q in (f,2*f)); e=np.arange(i,j)/SR; x=x.copy(); x[i:j]+=(y*((10**(g/20)-1)*np.interp(e,[a-.05,a+.02,b-.08,b+.10],[0,1,1,0]))[:,None]).astype(np.float32); return x
def build(log=print):
    L=json.load(open(A+'/lines.json')); C=clip(); S=sf.read(B+'/score.wav',dtype='float32')[0]; S[int((STOP+.012)*SR):int(52*SR)]=0; S[:int(28*SR)]=0; q=int(.0015*SR); [S.__setitem__(slice(int(u*SR),int(u*SR)+q),S[int(u*SR):int(u*SR)+q]*np.linspace(0,1,q,dtype=np.float32)[:,None]) for u in(28,52)]
    v,key=voices(L); say=follow(key)*lin((0,1),(52.2,1),(52.4,.75),(53.88,.75),(53.97,1.6),(54.55,1.6),(54.85,.6),(56.,.6),(56.4,1))[:,None];      # on the summit the music holds its breath for one word, then it opens
    R=roomsounds(L); H=hole()
    # the boat film: full screen or out of the small boxes
    wide=steps((0,0),(3,-90),(8,0),(18,-90),(28,0),(33,.5),(37,1.),(41,-90),(48,0)); small=steps((0,-90),(3,-1.),(6,-6.),(8,-90),(18,-1.),(20.2,-2.),(24.2,-2.),(28,-90),(41,-6),(46,-90)); small*=lin((0,1),(24.0,1),(24.5,.05),(27.8,.05),(28,1),(59.6,1)); dead=np.ones(NT,np.float32); a,b=int(STOP*SR),int(48*SR); dead[a:b]=0; dead[a-240:a]=np.linspace(1,0,240)
    CW=C*(wide*dead)[:,None]; CR=speakers(C*(small*dead)[:,None])
    MW=S*(steps((0,0),(41,-90),(48,0))*10**(lin((28,2.),(33,1.1),(36,-1.6),(37,-6.4),(41,-6.4),(52,-5.2),(53.3,-5.),(54.,-3.8),(54.7,-3.2),(56.,-4.2),(59.6,-.5))/20))[:,None]; MR=speakers(S*(steps((0,-90),(41,-9.),(46,-90))*lin((41,1),(43,1.2),(44,2.2),(45.5,2.4),(46,3.)))[:,None])*1.
    vent=bed('vent',1,TL.TOTAL,-66.,.3,None,45,4000)*steps((0,-9),(3,0),(8,-9),(18,0),(28,-12),(41,0),(48,-9),(52,-14),(56.,-60))[:,None]
    duck=lambda x,d,pre=0.: x*10**(-say*d/20)
    def give(x):      # under words the middle of the music steps back, its ground and its shine stay
        a=np.arange(-1023,1024); w=np.blackman(2047); f=lambda c:np.sinc(2*c/SR*a)*2*c/SR*w; lo,hi=[oaconvolve(x,f(c)[:,None],axes=0,mode='same').astype(np.float32) for c in(280.,4600.)]; return lo*10**(-say*4/20)+(hi-lo)*10**(-say*10/20)+(x-hi)*10**(-say*6/20)
    M=lift(give(MW)+duck(MR,5.),1174.66,54.05,54.60,5.5); F=duck(CW,8.)+duck(CR,7.); R=duck(R,9.); K=np.zeros((NT,2),np.float32); T=tok(); [put(K,T,s) for s in TL.SWAPS]
    for i in range(4): k=1+.06*i; put(K,pan(np.interp(np.arange(int(len(T)/k))*k,np.arange(len(T)),T[:,0]).astype(np.float32),-.66+.40*i,.5),53.+(2+i)/6,-12.)
    for s in (33.,37.): put(K,pan(T,-.42,.6),s,-5.)      # World Camera: one picture goes to its place, a new view of it opens. The same finger, further away
    for i in range(3): k=1.12+.05*i; put(K,pan(np.interp(np.arange(int(len(T)/k))*k,np.arange(len(T)),T[:,0]).astype(np.float32),-.52,.5),36.625+.125*i,-12.)      # the word for the next view is written
    # above: the remarks light up on the last canvas: four light steps upward, from left to right
    bus=dict(voice=v,clip=F*H,room=R*H,music=M*np.where(np.arange(NT)<int(40*SR),1,H[:,0])[:,None].astype(np.float32),key=K,vent=vent*(1-.7*(1-H)))
    x=sum(bus.values()); x[:48]*=np.linspace(0,1,48)[:,None]; n=int(.30*SR); x[-n:]*=(np.cos(np.linspace(0,np.pi/2,n))**2)[:,None]; import pyloudnorm as pl; m=pl.Meter(SR); g=LUFS-m.integrated_loudness(x)
    for _ in range(4): y,gr=limiter(bp(x,24)*db(g)); g+=LUFS-m.integrated_loudness(y)
    y,gr=limiter(bp(x,24)*db(g)); sf.write(A+'/mix.wav',y,SR,subtype='PCM_24'); q=(MW+MR)*db(g); q[-n:]*=(np.cos(np.linspace(0,np.pi/2,n))**2)[:,None]; sf.write(A+'/music.wav',limiter(q)[0],SR,subtype='PCM_24'); np.savez(B+'/buses.npz',**{k:(b*db(g)).astype(np.float16) for k,b in bus.items()}); log(f'master gain {g:.1f} dB, limiter at most {gr:.1f} dB',ebur(A+'/mix.wav')); return y,{k:b*db(g) for k,b in bus.items()},L
def check(y,bus,L,log=print):
    """toks on the frame, silences silent, words above everything else"""
    lv=lambda x,a,b:20*np.log10(np.sqrt((x[int(a*SR):int(b*SR)]**2).mean())+1e-9); m=np.abs(y).max(1); log('length',len(y),'samples =',len(y)/SR,'s')
    for s in TL.SWAPS:
        i=int(s*SR); w=np.abs(y[i-int(.05*SR):i+int(.05*SR)]).max(1); on=np.nonzero(w>.12*w.max())[0][0]/SR-.05; log(f'tok {s:4.1f}: first sound {on*1000:+5.2f} ms, before (-.15..-.01 s) {lv(y,s-.15,s-.01):6.1f} dB, tok peak {20*np.log10(w.max()):5.1f} dB')
    for a,b,n in ((46.45,47.2,'after the turn'),(24.6,25.15,'before "...good?"'),(47.76,47.98,'before the key'),(5.75,5.88,'after "too much sea"'),(2.0,2.9,'hope')): log(f'silence {n:22s} {a:5.2f}-{b:5.2f}: {lv(y,a,b):6.1f} dB')
    import pyloudnorm as pl; M=pl.Meter(SR); log('loudness of the shots:',' '.join(f'{n} {M.integrated_loudness(y[int(a*SR):int(b*SR)]):.1f}' for n,a,b,*_ in TL.SHOTS)); o=sum(b for k,b in bus.items() if k!='voice')
    for q in L:
        a,b=q['start'],q['end']; e=FX.level(bus['voice'][int(a*SR):int(b*SR)]); on=np.repeat(e>.12*e.max(),240); f=lambda x:bp(x[int(a*SR):int(b*SR)],300,5000)[:len(on)][on]; log(f"{q['who']:9s}{a:6.2f}-{b:6.2f} voice {20*np.log10(np.sqrt((f(bus['voice'])**2).mean())+1e-9):6.1f} dB, above the rest by {20*np.log10(np.sqrt((f(bus['voice'])**2).mean()/((f(o)**2).mean()+1e-12))):5.1f} dB  {q['text']}")
if __name__=='__main__': y,b,L=build(); check(y,b,L)
