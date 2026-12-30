"""mix.py - voices, the child's whisper underneath them, sounds, silence and music -> one stereo track.   python mix.py
Up to the word "...jeoyo" (hand) everything stands in the cathedral of her imagination; from `open` on it is a dry little tent of blankets."""
import os,sys,json,subprocess; import numpy as np, soundfile as sf
from scipy.signal import butter,sosfilt,sosfiltfilt,oaconvolve,resample_poly
import timeline,score
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); B=ROOT+'/build/sound'; os.makedirs(B,exist_ok=True); SR=48000; VO=ROOT+'/audio/voice/'; FXD=ROOT+'/audio/sfx/'
S,END=timeline.starts(); MK=timeline.MARK; NT=int((END+.8)*SR); D={n:d for n,d,_ in timeline.TL}; L=json.load(open(VO+'lines.json')); AT={i:S[n]+o for n,_,c in timeline.TL for i,o in c}
db=lambda v:10**(v/20)
def T(shot,mark=0.): return S[shot]+(MK[shot][mark] if isinstance(mark,str) else mark)
def bp(x,lo=None,hi=None,o=2):
    if lo: x=sosfilt(butter(o,lo,'hp',fs=SR,output='sos'),x,axis=0)
    if hi: x=sosfilt(butter(o,hi,'lp',fs=SR,output='sos'),x,axis=0)
    return x
def pan(x,p=0.):
    a=(np.clip(p,-1,1)+1)*np.pi/4; x=x if x.ndim==1 else x.mean(1); return np.stack([x*np.cos(a),x*np.sin(a)],1)*1.414
def put(t,x,at,g=1.):
    i=int(round(at*SR)); a=max(0,i); b=min(len(t),i+len(x)); x=x if x.ndim==2 else np.stack([x,x],1)
    if b>a: t[a:b]+=(x[a-i:b-i]*g).astype(np.float32)
def fade(x,a=.01,b=.03):
    x=x.copy(); n,m=int(a*SR),int(b*SR); k=(lambda v:v[:,None]) if x.ndim==2 else (lambda v:v)
    if n: x[:n]*=k(np.linspace(0,1,n))
    if m: x[-m:]*=k(np.linspace(1,0,m))
    return x
def ir(rt,pre,bright,er,seed,low=1.):
    r=np.random.default_rng(seed); n=int(rt*1.25*SR); t=np.arange(n)/SR; o=np.zeros((n+int(pre*SR),2))
    for c in range(2):
        y=sum(sosfilt(butter(2,[lo,hi],'bp',fs=SR,output='sos'),r.standard_normal(n))*np.exp(-6.9*t/(rt*k))*w for lo,hi,k,w in ((70,500,1.1,.8*low),(500,2000,1.,1.),(2000,5000,.7,.8*bright),(5000,11000,.4,.4*bright))); o[int(pre*SR):,c]=y*np.minimum(1,t/.008)
        for q in range(er): o[int((.004+.06*r.random())*SR),c]+=float(r.choice([-1,1]))*(4.5-.3*q)
    return (o/np.sqrt((o**2).sum(0)).mean()).astype(np.float32)
ROOMS=dict(hall=ir(3.4,.045,.7,5,1,1.2),tent=ir(.17,.002,.35,7,2,.7),night=ir(.55,.012,.5,5,3),day=ir(.30,.006,.9,7,4),head=ir(.5,.0,.1,3,5,2.))
def wetten(bus):
    o=np.zeros((NT,2),np.float32)
    for k,x in bus.items():
        if np.abs(x).max()>0: o+=np.stack([oaconvolve(x[:,c],ROOMS[k][:,c])[:NT] for c in range(2)],1).astype(np.float32)
    return o
def rb(x,st,formant=False):
    """pitch shift in semitones; without `formant` the throat grows with it (kept on disk, the same shift is never computed twice)"""
    import hashlib; x=np.ascontiguousarray(x,np.float32); k=hashlib.sha1(x.tobytes()+f'{st:.4f}{formant}'.encode()).hexdigest()[:16]; c=f'{B}/rb_{k}.wav'
    if not os.path.exists(c):
        a=f'{B}/_{k}_{os.getpid()}.wav'; sf.write(a,x,SR,subtype='FLOAT'); subprocess.run(['ffmpeg','-y','-loglevel','error','-i',a,'-af',f"rubberband=pitch={2**(st/12):.6f}:pitchq=quality"+(':formant=preserved' if formant else ''),'-c:a','pcm_f32le',a+'.wav'],check=True); os.replace(a+'.wav',c); os.remove(a)
    y,_=sf.read(c,dtype='float32'); return np.pad(y,(0,max(0,len(x)-len(y))))[:len(x)]
def sat(x,k): return np.tanh(k*x)/np.tanh(k)
def clip(i): return sf.read(VO+i+'.wav',dtype='float32')[0]
def settle(x,t0,t1,to,lo=60,hi=320):      # f4 `still together` rose at its end like a question: `are we still together?`
    """the melody of the end of a sentence goes down: from t0 on the pitch falls to `to` hertz at t1 instead of rising (WORLD vocoder, only that piece; before and after it the recording is untouched)"""
    import pyworld as pw
    a=int((t0-.25)*SR); q=x[a:].astype(np.float64); P=5.; f,t=pw.harvest(q,SR,f0_floor=lo,f0_ceil=hi,frame_period=P); f=pw.stonemask(q,f,t,SR); e=pw.cheaptrick(q,f,t,SR,fft_size=4096); n=pw.d4c(q,f,t,SR,fft_size=4096); u=t+t0-.25; h=float(np.median(f[(np.abs(u-t0)<.03)&(f>0)])); g=np.where((f>0)&(u>t0),np.exp(np.interp(u,[t0,t1],np.log([h,to]))),f)
    y=pw.synthesize(g,e,n,SR,P)[:len(q)]; y=np.pad(y,(0,len(q)-len(y))); c=np.correlate(np.pad(y[int(.10*SR):int(.24*SR)],200),q[int(.10*SR):int(.24*SR)],'valid'); y=np.roll(y,-(int(np.argmax(c))-200)); v=np.arange(len(q))/SR; m=np.clip((v-.18)/.06,0,1)*np.clip((t1+.10-(t0-.25)-v)/.07,0,1); k=np.sqrt((q[int(.1*SR):int(.3*SR)]**2).mean()/(y[int(.1*SR):int(.3*SR)]**2).mean()); return np.concatenate([x[:a],(q*(1-m)+y*k*m).astype(np.float32)])
def vocode(i,curve):
    """one voice turns into another: line i from the grown-up recording (0) to the child inside it (1) along curve [(seconds, 0..1)]. Pitch, throat and breath are blended frame by frame (WORLD vocoder); at 0 and at 1 the untouched recordings are heard"""
    import pyworld as pw
    a,b=clip(i).astype(np.float64),clip(i+'_sh').astype(np.float64); b=b*np.sqrt((a**2).mean()/(b**2).mean()); P=5.; F=[]
    for x,lo,hi in ((a,60,320),(b,140,620)):
        f,t=pw.harvest(x,SR,f0_floor=lo,f0_ceil=hi,frame_period=P); f=pw.stonemask(x,f,t,SR); F.append((f,pw.cheaptrick(x,f,t,SR,fft_size=4096),pw.d4c(x,f,t,SR,fft_size=4096)))
    n=min(len(F[0][0]),len(F[1][0])); t=np.arange(n)*P/1000; m=np.interp(t,*zip(*curve)); (fa,ea,aa),(fb,eb,ab)=[[q[:n] for q in f] for f in F]; k=np.arange(ea.shape[1]); f=np.zeros(n); e=np.zeros_like(ea); ap=np.zeros_like(aa); la,lb=np.log(fa.clip(1)),np.log(fb.clip(1))
    ga,gb=fa>0,fb>0; ia=np.exp(np.interp(t,t[ga],la[ga])); ib=np.exp(np.interp(t,t[gb],lb[gb])); R=1.42      # the child's throat is about 1.42 times shorter
    for j in range(n):
        q=m[j]; v=ga[j] if q<.5 else gb[j]; f[j]=ia[j]**(1-q)*ib[j]**q if v else 0; e[j]=np.exp((1-q)*np.interp(k/R**q,k,np.log(ea[j]))+q*np.interp(k*R**(1-q),k,np.log(eb[j]))); ap[j]=(1-q)*np.interp(k/R**q,k,aa[j])+q*np.interp(k*R**(1-q),k,ab[j])
    y=pw.synthesize(f,e,np.clip(ap,0,1),SR,P); y=np.pad(y,(0,max(0,len(a)-len(y))))[:len(a)]; ts=np.arange(len(a))/SR; c=np.interp(ts,*zip(*curve)); u=np.clip(1-c/.06,0,1); w=np.clip((c-.94)/.06,0,1); return (a*np.sqrt(u)+b[:len(a)]*np.sqrt(w)+y*np.sqrt(np.clip(1-u-w,0,1))).astype(np.float32)
LIFT=dict(j2=4.5,f4=3.,g10=2.,g8=3.5)      # measured word by word against the noises and the music: `silence!` drowned in the thunder of the hammer, `still together` in the piano; `accused` and `tang` were too soft for a telephone
SWELL=dict(m5=(-1,None,7.),p9=(6,7,3.5))      # line: from this word to that word so much louder
COURT=[n for n,_,_ in timeline.TL][:22]      # the shots of the imagined court
def voices():
    dry=np.zeros((NT,2),np.float32); wet={k:np.zeros((NT,2),np.float32) for k in ROOMS}; key=np.zeros(NT,np.float32)
    for n,_,c in timeline.TL:
        for i,o in c:
            x=clip(i); x=settle(x,1.70,1.86,82.) if i=='f4' else x; t=S[n]+o; r=i[0]; g,send,p=dict(j=(1.5,.55,0.),p=(.5,.20,-.10),b=(-1.,.11,.04),r=(-1.,.15,.12),g=(-.5,.10,0.),f=(0.,.10,-.10),m=(-.5,.10,.12))[r]; room='hall' if n in COURT else 'day' if n=='morning' else 'tent'
            if r=='j':      # the giant: two semitones lower, an octave below as a floor, overtones so that a phone can play it
                y=rb(x,-2.2); lo=rb(x,-12.); y=y+.42*bp(lo,38,420); y=y+.22*bp(sat(3.*bp(y,90,500),2.2),420,2600); x=y*.8
                if i=='j3': s=clip('j3_sh'); u=np.arange(len(x))/SR; k=np.clip((u-.20)/.05,0,1); x=x*(1-k)+s*k*1.1; send=.40      # it breaks off: a small high voice is left over
            elif i=='p7': x=vocode('p7',[(0,0),(1.42,0),(2.45,.35),(3.05,.80),(3.22,1.),(9,1.)]); send=.22
            elif r in 'pbr': x=x+.10*bp(sat(3*bp(x,90,600),2.),300,2400)*(1. if r=='p' else .6)
            x=bp(x,60 if r=='j' else 80)
            if i=='f1': g,send,p=1.5,.0,0.      # dry, close, without any echo
            if i=='g8': send=.03      # a whisper at the ear
            if i in('g8',): g=-7.
            g+=LIFT.get(i,0.); send=.38 if i=='j2' else send
            if i in SWELL: w,w1,v=SWELL[i]; u0=L[i]['words'][w][1]; u1=L[i]['words'][w1][1] if w1 else 98.; u=np.arange(len(x))/SR; x=x*db(np.interp(u,[u0-.10,u0,u1,u1+.08],[0.,v,v,0.]))      # the last word falls off, and the joke with it
            y=pan(x,p)*db(g); put(dry,y,t); put(wet[room],y*send,t)
            a=int(t*SR); q=np.abs(x[:max(0,min(len(x),NT-a))])*db(g); key[a:a+len(q)]=np.maximum(key[a:a+len(q)],q)
            if r in 'jpbr' and i not in('p7','j3'):      # the secret: she speaks everything herself
                s=bp(clip(i+'_sh'),220,3600); lv=dict(r5=-13.).get(i,-25.); y=pan(s,.0)*db(lv+g); put(dry,y,t); put(wet['hall'],y*.08,t)
    # the sentence once more, before it is turned over: far away, in the cathedral that is gone, as the rabbit said it and as she whispered it herself
    for a,b,at in ((.04,1.34,.32),(2.10,3.05,1.70)):
        for i,lv in (('r5',-10.5),('r5_sh',-17.)): x=fade(bp(clip(i)[int(a*SR):int(b*SR)],260,3000),.02,.10); y=pan(x,.0); put(dry,y*db(lv+1.5),T('turn',at)); put(wet['hall'],y*db(lv+1.5)*.42,T('turn',at))
    return dry+wetten(wet),key
# ---------------- sounds
_fx={}
def fx(n):
    if n not in _fx: x,sr=sf.read(FXD+n+'.mp3',dtype='float32'); x=x if x.ndim==2 else np.stack([x,x],1); _fx[n]=resample_poly(x,SR,sr,axis=0).astype(np.float32) if sr!=SR else x
    return _fx[n]
SOFT={'cloth','footup','sleeve','coat','turnsock','thread','zipbag','plush','dust','feet'}      # quiet recordings: their noise is pushed down, the movements stay
def quiet(x):
    from scipy.ndimage import gaussian_filter1d as g
    m=x.mean(1); e=np.sqrt(g(m*m,.012*SR)+1e-12); t=np.percentile(e,85); return x*(np.clip(e/t,0,1.)[:,None]**1.7).astype(np.float32)
def cutout(n,a=0.,b=None,peak=-12.,lo=None,hi=None,fi=.004,fo=.05,st=0.):
    """a piece of a recording, its loudest moment at `peak` dB"""
    x=fx(n); x=x[int(a*SR):int(b*SR) if b else None]; x=bp(x,lo,hi)
    if n in SOFT: x=quiet(x)
    if st: x=np.stack([rb(x[:,0],st),rb(x[:,1],st)],1)
    x=fade(x,fi,min(fo,len(x)/SR/2)); return x/(np.percentile(np.abs(x),99.9)+1e-9)*db(peak)
def hit(n):
    """time of the loudest moment of a recording"""
    x=np.abs(fx(n)).max(1); return float(np.argmax(x))/SR
def gavel(big=1.):
    """the giant hammer: wood, stone, a falling sub tone, and under it a child who says 'tang'"""
    n=int(1.6*SR); t=np.arange(n)/SR; f=78*np.exp(-t*5)+34; sub=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*4.2)*np.minimum(1,t/.002); r=np.random.default_rng(3); w=sum(a*np.sin(2*np.pi*q*t)*np.exp(-t*d) for q,a,d in ((212,.8,26),(377,.7,34),(655,.5,48),(1130,.35,70),(1910,.2,95)))+.7*bp(r.standard_normal(n),700,5200)*np.exp(-t*160); y=pan(sat(1.1*sub+.75*w,1.6))*.55; put(y,cutout('gavel2',0,1.5,-9.),0); put(y,cutout('gavel',0,1.6,-12.),0); return y*big
def murmur():
    """the crowd is she alone: her 'ungseong-ungseong' many times over"""
    r=np.random.default_rng(8); o=np.zeros((int(4.2*SR),2),np.float32)
    for k in range(16): x=clip(f'w{1+k%3}'); st=float(r.uniform(-7,4)); x=rb(x,st); put(o,bp(pan(x,r.uniform(-.8,.8)),180,4200),float(r.uniform(-.7,.35)),db(-11-6*r.random()))
    put(o,cutout('crowd',0,4,-20.),0); return o
def tone(f,d,a=.01,r=.1): t=np.arange(int(d*SR))/SR; return fade(np.sin(2*np.pi*f*t),a,r)
def quarrel(d,seed=4):
    """two voices through a wall and through a rabbit's ears: rhythm and pitch are left, no word"""
    r=np.random.default_rng(seed); o=np.zeros((int(d*SR),2),np.float32)
    for role,p,st in (('f',-.35,-1.),('m',.4,-2.)):
        x=np.concatenate([clip(i)[::-1] for i in (('f3','f2','f4','f7') if role=='f' else ('m1','m5','m2'))]); q=0.
        while q<d: a=int(r.uniform(0,len(x)-1.5*SR)); u=fade(x[a:a+int(r.uniform(.35,1.0)*SR)],.03,.08); put(o,bp(pan(u,p),110,430),q,1.7*r.uniform(.7,1.2)); q+=len(u)/SR*r.uniform(.6,1.15)
    return o
def tag(p,at,room,g=0.):
    """a sewn label drops on its two threads, jerks, swings"""
    p(cutout('thread',.35,.95,-29.,fi=.03,fo=.25),at-.04,.12,room,g); p(cutout('hop',.1,.40,-22.,st=4.),at+.10,.18,room,g); p(cutout('cloth',.35,.75,-33.,fi=.05,fo=.2),at+.42,.12,room,g)
def signature(major=False):
    """the sign of an episode, always the same: the small wooden hammer, and with it the first three notes of the tune on the toy piano (pi - go - in)"""
    y=np.zeros((int(2.4*SR),2),np.float32); r=score.rods([(.0,81,.60),(.15,81,.50),(.30,78 if major else 77,.62)],2.4,3); r=r/np.abs(r).max()*db(-17.5); put(y,pan(bp(r,150,11000),.0),0); h=hit('gavel2'); g=cutout('gavel2',max(0,h-.012),h+.42,-17.,lo=120,fi=.002,fo=.25); put(y,g,0); return y
def heart(first=1.,second=.7):
    """a heart through cloth: two soft strokes, with overtones for a telephone"""
    n=int(.62*SR); u=np.arange(n)/SR; o=np.zeros(n)
    for at,a,f in ((0.,first,1.),(.25,second,1.16)):
        v=np.clip(u-at,0,None); o+=a*(u>=at)*np.minimum(1,v/.006)*(np.sin(2*np.pi*np.cumsum(f*(42+46*np.exp(-v*22)))/SR)*np.exp(-v*15)+.55*np.sin(2*np.pi*np.cumsum(f*(96+120*np.exp(-v*26)))/SR)*np.exp(-v*24)+.22*np.sin(2*np.pi*np.cumsum(f*(210+160*np.exp(-v*30)))/SR)*np.exp(-v*34))
    return pan(bp(o,34,900)/np.abs(o).max())
def crayon(d=.5,seed=2):
    """a wax crayon on cloth writes two short syllables"""
    r=np.random.default_rng(seed); o=np.zeros(int((d+.1)*SR)); q=0.
    for l in (.13,.07,.045,.05,.05,.04,.045,.07): n=int(l*.92*SR); u=np.arange(n)/n; x=r.standard_normal(n)*(.55+.45*np.sin(2*np.pi*np.cumsum(r.uniform(150,260)*(1+.3*np.sin(u*3)))/SR+r.uniform(0,6)))*np.sin(np.pi*u)**.6; i=int(q*SR); o[i:i+n]+=x*r.uniform(.7,1.); q+=l*d/.5
    return pan(bp(o,700,4200),-.05)
def fridge(d,stop=.34):
    """the refrigerator behind the wall of the kitchen: mains hum with its overtones, so that a telephone can play it too, and the recording. At the end the motor shakes itself and stands still"""
    n=int(d*SR); u=np.arange(n)/SR; e=np.clip((d-u)/stop,0,1); w=np.cumsum(120.*(1-.22*(1-e)**1.5))/SR; x=sum(a*np.sin(2*np.pi*k*w+p_)*(1+.16*np.sin(2*np.pi*f*u+k)) for k,a,p_,f in ((1,.8,0,.31),(2,1.,1.1,.43),(3,.75,2.,.57),(4,.42,.4,.71),(5,.26,2.6,.37),(7,.10,1.,.9))); x=x/np.sqrt((x**2).mean()); y=loop('hum',d+.01,60,1800)[:n]; y=y/np.sqrt((y**2).mean()+1e-12); return (pan(x)*.8+y*.6)*((e**.7)*(1-.55*(e<1)*(.5+.5*np.sin(2*np.pi*13*u))))[:,None]
def effects():
    dry=np.zeros((NT,2),np.float32); wet={k:np.zeros((NT,2),np.float32) for k in ROOMS}
    def p(x,at,send=0.,room='hall',g=0.): put(dry,x,at,db(g)); put(wet[room],x,at,send*db(g))
    G=gavel(); sh=lambda lv:pan(bp(clip('t1'),260,4200))*db(lv); v=.10      # the vowel of her 'tang' starts .10 s into the clip
    for at,g in ((T('tower','tang'),0.),(T('tower','tang2'),-1.5),(T('order','tang'),0.)): p(G,at,.50,g=g); p(sh(-22.),at-v,.1)
    p(cutout('dust',.3,3.6,-29.,lo=1500,fi=.3,fo=1.2),T('tower',.9),.15); h=hit('drop'); p(cutout('drop',0,2.2,-13.,hi=5000),T('tower','drop')+.42-h,.12); p(cutout('plushjump',.42,.8,-23.),T('tower',.52),.35); p(cutout('coat',.2,1.3,-24.,hi=2600,fi=.12,fo=.4,st=-4.),T('tower','lean'),.45); p(cutout('plushjump',.42,.75,-27.),T('tower',1.62),.3); p(cutout('plush',.35,.8,-31.),T('bear',1.34),.12); p(cutout('plushjump',.42,1.1,-20.),T('bear',2.19),.15); p(cutout('dust',.5,1.3,-33.,lo=2500),T('bear',.15),.05)
    tag(p,T('bear',.08),'hall')      # the charge without a word on it
    for n_,q_,v_ in (('order','hall',.30),('ears','hall',.30),('open','tent',.5),('enter','tent',.5),('morning','day',.4)): a=T(n_,'ep')+timeline.HIT; p(signature(n_=='morning'),a,v_,q_,dict(open=-1.5,enter=-10.).get(n_,0.)); p(cutout('thread',.35,.95,-31.,fi=.03,fo=.25),a-.13,.12,q_); p(cutout('cloth',.35,.75,-33.,fi=.05,fo=.2),a+.30,.12,q_)      # the ribbons of the episodes. The fourth comes down while her father lifts the blanket, after a long silence: there its sign is only a breath of itself
    h=hit('loom'); p(cutout('loom',0,3,-13.,fi=.2,fo=.5),T('dino',-.15)+.75-h,.12); p(cutout('plush',0,1.4,-27.),T('dino',1.62),.12); p(cutout('plush',.2,1.4,-29.),T('lawyer',.02),.1); tag(p,T('lawyer','tag'),'hall')
    p(cutout('squeak',.02,.24,-29.,hi=2600,st=-5.),T('order','tang')+.03,.10); p(cutout('squeak',.30,.56,-31.,hi=2600,st=-5.),T('order','tang')+.19,.10)      # under the thunder, for whoever listens twice: a toy
    m=murmur(); n=int((MK['order']['tang']+.10)*SR); p(fade(m[:n]*db(-1.),.05,.03),T('order',-.10),.12); [p(cutout(c,a,b,l,st=st,fo=.06),T('order',o),.15) for c,a,b,l,st,o in(('hop',.1,.30,-31.,4.,.10),('hop',.1,.24,-29.,-2.,.27),('plush',.35,.62,-31.,0.,.44),('plush',.35,.62,-31.,-3.,.60))]      # four heads come together: cardboard, wood, wool, felt
    p(cutout('thread',0,3.2,-25.,fi=.2,fo=.4),T('bag',.05),.10); p(cutout('zipbag',.1,1.2,-27.),T('bag',.75),.1); h=hit('clack'); p(cutout('clack',0,.7,-15.),T('bag','clack')-h,.18); p(cutout('duck',.9,2.3,-31.,fo=.5),T('bag','clack')+.12,.08)
    h=hit('flash'); p(cutout('flash',0,1.9,-8.,hi=8500,fo=.7),T('photo','flash')-h,.10,'night'); p(cutout('plush',0,1.,-28.),T('nose',.0),.1)
    h=hit('loom'); p(cutout('loom',0,h+.75,-16.,fi=.2,fo=.4),T('stitch',3.10)-h,.15)      # the horned shadow grows
    p(cutout('cloth',.1,1.9,-28.,fi=.2,fo=.4),T('stitch',2.75),.1); p(cutout('cloth',.1,1.9,-29.,fi=.2,fo=.4),T('ears',.75),.1)
    for k,o in enumerate((1.15,1.45,1.75)): p(cutout('plush',.35,.62,-31.+k),T('climb',o),.2)
    for k,o in enumerate((.30,1.24,2.12,2.95,3.70)): p(heart(),T('climb',o),.12,'head',-25.+2.6*k)      # a heart begins to beat, long before one sees whose ears these are
    p(fade(bp(quarrel(1.66,5),110,560)*db(-12.),1.2,.04),T('climb',2.18),.12,'head')      # and behind the heart, from far away, two voices: what she is thinking of
    # through the crack of the door: they shout, both pull, the wool snaps back, and at once nobody says a word while it falls
    d=D['gap']+D['press']; b=fx('ears'); b=bp(b,28,420); b=fade(b[int(1.3*SR):int((1.3+d)*SR)],.03,.03); b=b/np.percentile(np.abs(b),99.9)*db(-13.); u=np.arange(len(b))/SR-D['gap']; b=b*np.interp(u,[-.02,0,.92,.96,1.67,1.71],[1.,1.25,1.25,1.7,1.7,2.2])[:,None]; p(b,T('gap'),.0)
    p(cutout('plush',.36,.80,-15.,hi=1900,fi=.02),T('gap',-.10),.05,'head'); p(cutout('stamp',.10,.36,-17.,hi=420),T('gap',-.02),.05,'head'); p(fade(quarrel(1.60)*db(-4.),.03,.015),T('gap'),.10,'head'); p(cutout('cloth',1.30,1.48,-21.,hi=2400,st=-3.,fo=.06),T('gap',1.53),.12,'head'); p(cutout('hop',.1,.30,-25.,hi=1500,st=-6.),T('gap',1.50),.12,'head'); p(cutout('plushjump',.42,.9,-17.,hi=900),T('gap','plop')-.06,.1,'head')
    # under the ears: twice they shout again, twice two small hands press, and each time there is less of it left
    q=quarrel(D['press'],11); u=np.arange(len(q))/SR; near=np.interp(u,[0,.42,.50,.92,.97,1.30,1.36,1.67,1.72,2.3],[0,0,1.,1.1,.22,.22,.75,.85,.06,0.]); far=np.interp(u,[0,.92,.97,1.67,1.72,2.5],[0,0,.9,1.,.45,.2]); p(fade(q*near[:,None]*db(-3.)+bp(q,60,150)*far[:,None],.03,.05),T('press'),.08,'head')
    p(cutout('sniff',0,.55,-30.,hi=3200),T('press',.06),.10,'head')      # a child: one hears her breathe before one sees what she is
    for o,l in ((.90,-22.),(1.65,-20.)): p(cutout('plush',.36,.75,l,hi=1700,fi=.02),T('press',o),.05,'head')
    for k,o in enumerate((2.42,2.58,2.75)): p(cutout('hop',.1,.24,-29.+k,hi=3800,st=1.-2.*k),T('both',o)-.02,.25)      # his jaw sinks, tooth by tooth
    p(cutout('cloth',.1,1.9,-22.,fi=.1,fo=.5),T('cloth',2.05),.12); p(cutout('coat',.1,1.2,-27.,hi=2500,fo=.4),T('stop',.05),.35)
    for k in range(9): p(cutout('plush',.3,.75,-31.+.5*k,st=float(-3+k*.7)),T('case',2.55+.12*k),.2)
    p(cutout('plush',.2,.9,-22.),T('me',.06),.12); p(cutout('plushjump',.42,1.1,-16.),T('me','jump')+.22,.18); p(cutout('hop',.1,.45,-22.),T('whom',2.02),.15); p(cutout('coat',.2,1.8,-31.,hi=3000,fi=.2,fo=.5),T('whom','leave'),.25); p(cutout('sleeve',0,1.5,-25.,fi=.1,fo=.4),T('hand','hand')-.15,.10)
    # the lamp opens: dry
    q='tent'; p(cutout('roll',.80,1.16,-13.,fo=.10),T('open','land')-.05,.25,q); [p(cutout('roll',1.30,1.56,l,st=st,fo=.09),T('open',o),.2,q) for o,l,st in((1.64,-19.,0.),(1.82,-21.,-1.),(2.01,-23.,-2.),(2.22,-27.,-3.),(2.47,-32.,-4.))];      # it falls, lies still for half a second and then rolls away
    h=hit('tip'); p(cutout('plush',.2,.8,-29.,fo=.2),T('open',3.36),.2,q); p(cutout('tip',.5,1.2,-13.),T('open',3.92)-(h-.5),.25,q); p(cutout('feet',0,3,-24.,fo=.4),T('free',-.55),.2,q); p(cutout('blanket',.55,1.25,-25.,fi=.06,fo=.3),T('open',4.45),.2,q); p(cutout('stamp',.10,.34,-26.,hi=900),T('free',-.16),.2,q); p(cutout('stamp',.10,.34,-28.,hi=900,st=1.),T('free',.02),.2,q);      # she slides down the blankets, two bare feet land
    p(cutout('plush',0,1.2,-24.),T('free','lift'),.2,q); p(cutout('plush',.3,1.,-27.),T('free',2.0),.2,q)
    for k,(a,b) in enumerate(((.15,.27),(1.60,1.78))): p(cutout('plate',a,b,-23.,fo=.04),T('plate','step1' if k==0 else 'step2'),.2,q)
    h=hit('bagpack'); p(cutout('bagpack',.05,.95,-20.,fi=.05,fo=.25),T('leave',.38),.2,q); p(cutout('slipper',1.15,1.95,-23.),T('leave',3.49)-(hit('slipper')-1.15),.25,'night'); p(cutout('sleeve',.2,.9,-29.,fi=.05,fo=.3),T('leave',4.12),.15,'night'); p(cutout('turnsock',2.6,3.0,-34.,fi=.05,fo=.15),T('leave',2.76),.12,'night'); p(cutout('sniff',0,.55,-30.),T('any',.12),.15,q)
    p(cutout('plush',.1,1.,-25.),T('silence','stand'),.2,q); h=hit('tip'); p(cutout('tip',.5,1.2,-13.),T('silence',2.83)-(h-.5),.25,q)      # he hits the floor at 2.83
    [p(cutout('plush',.35,.62,l+2.*(m=='shake2'),fi=.02,fo=.12),T('silence',m)+o,.2,q) for m in('shake','shake2') for o,l in((0.,-30.),(.17,-33.))]; p(cutout('cloth',.45,.70,-34.,fi=.03,fo=.12),T('silence',1.90),.15,q); p(cutout('plush',.2,.8,-29.,fo=.2),T('silence',2.20),.2,q)
    p(cutout('bagpack',.02,.22,-30.,fo=.1),T('object',.66),.2,q); p(cutout('coat',.2,.8,-34.,fi=.03,fo=.3),T('object',.64),.2,q); h=hit('click'); p(cutout('click',max(0,h-.02),h+.14,-13.,lo=350,hi=5200,st=-4.),T('object','click'),.45,'night')      # the wall switch of the living room
    # a hand lands, the blanket goes aside, he crawls in, far too big; the little block goes, he kneels in its place
    p(cutout('stamp',.10,.36,-25.,hi=700),T('enter',.13),.15,q); p(cutout('blanket',.55,1.45,-18.,fi=.08,fo=.35),T('enter',.18),.15,q); p(cutout('knees',0,.6,-21.,fo=.15),T('enter',1.15),.15,q); p(cutout('knees',1.45,2.3,-22.,fo=.2),T('enter',1.42),.15,q); p(cutout('nudge',.15,.45,-29.,fi=.02,fo=.1,st=-4.),T('enter',3.0),.15,q); p(cutout('nudge',.84,1.12,-21.,hi=3000,fo=.12,st=-5.),T('enter',3.26),.2,q); p(cutout('plush',.2,1.1,-23.,fo=.3),T('enter',3.24),.15,q); p(cutout('knees',0,.6,-20.,hi=2500,fo=.15),T('enter',3.27),.15,q); p(cutout('blanket',.55,1.25,-30.,fi=.10,fo=.30),T('enter',3.16),.15,q); tag(p,T('enter','tag'),q); p(crayon()*db(-27.),T('enter','write'),.15,q)
    p(cutout('pop',0,.5,-25.,fo=.1),T('foot',1.67),.15,q); tag(p,T('foot',1.92),q,-2.); p(cutout('knees',0,.6,-22.,fo=.15),T('foot',.10),.15,q); p(cutout('cloth',.1,1.1,-27.,fi=.08,fo=.35),T('foot',-.28),.15,q); p(cutout('zipbag',.55,1.20,-26.,fi=.03,fo=.3),T('foot',3.22),.15,q); p(cutout('turnsock',2.10,2.6,-29.,fi=.03,fo=.2),T('foot',2.02),.12,q); p(cutout('turnsock',2.6,3.0,-33.,fi=.05,fo=.15),T('foot',4.54),.12,q); p(cutout('coat',.1,.85,-31.,fi=.05,fo=.25),T('foot',5.42),.15,q); p(cutout('feet',2.15,2.6,-30.,fo=.15),T('foot',5.88),.15,q); p(cutout('knees',0,.6,-24.,fo=.15),T('mother',.28),.15,q); p(cutout('sniff',0,.55,-27.),T('proof',.10),.15,q); p(cutout('footup',.1,2.2,-30.,fi=.5,fo=.5),T('foot','rise'),.15,q); p(cutout('cloth',.3,1.5,-28.),T('mother',.05),.15,q); p(cutout('breath',.02,.40,-29.,fi=.06,fo=.05,st=-1.),T('mother',.12),.1,q)      # and she draws breath before she says it
    p(cutout('zipbag',.05,1.9,-20.),T('order2',.17),.15,q); 
    p(cutout('zipbag',.55,1.35,-26.5,fi=.03,fo=.3),T('turn','give')-.12,.15,q); p(cutout('zipbag',1.0,1.9,-28.,fi=.05,fo=.4),T('turn','free')+.10,.15,q)      # two hands take the bag; it sinks
    for a,b,at,lv in ((.10,1.25,2.60,-22.),(1.5,1.95,4.62,-29.),(1.9,2.4,5.12,-25.),(2.3,3.5,5.38,-21.)): p(cutout('turnsock',a,b,lv,fi=.06,fo=.12),T('turn',at),.12,q)      # she draws; he helps, sticks, draws
    p(cutout('cloth',.10,.95,-26.,fi=.10,fo=.25),T('turn',2.52),.15,q)      # a strip of the sentence turns over like a patch of felt, slowly; the other two only open
    for at in (3.17,4.75,5.60): p(cutout('hop',.1,.32,-27.,st=7.),T('turn',at),.2,q); p(cutout('cloth',.45,.62,-29.,fi=.01,fo=.08),T('turn',at)-.14,.15,q)
    p(cutout('sleeve',.3,1.0,-31.,fi=.1,fo=.3),T('turn',7.06),.12,q); n=int(.16*SR); t=np.arange(n)/SR; y=np.sin(2*np.pi*np.cumsum(240+520*np.exp(-t*30))/SR)*np.exp(-t*34); p(pan(y)*db(-19.),T('turn','pop'),.4,q); p(cutout('plushjump',.42,.8,-21.),T('turn','pop'),.2,q)
    h=hit('click'); p(cutout('click',max(0,h-.02),h+.12,-15.),T('tang','click'),.2,q); p(cutout('click',max(0,h-.02),h+.14,-18.5,lo=300,hi=3200,st=-5.),T('tang','black'),.4,'night')      # her torch, then the light of the living room, and then nothing for half a second
    h=hit('drop'); q='day'; p(cutout('drop',0,2.2,-22.,hi=2500),T('morning','drop')+.42-h,.1,q); p(cutout('plush',.3,1.2,-27.),T('morning',3.16),.2,q); p(cutout('stamp',.12,.36,-28.,hi=800),T('morning',5.43),.2,q); tag(p,T('morning',5.75),q); p(cutout('sip',0,1.,-27.,fo=.2),T('morning',6.42),.12,q); p(cutout('sleeve',.2,.7,-31.,fi=.05,fo=.2),T('morning',8.62),.15,q)
    p(cutout('squeak',.02,.27,-11.,fo=.03),T('morning','squeak')+.01,.25,q); p(cutout('squeak',.30,.62,-19.,fo=.05),T('morning',9.42),.25,q); p(cutout('cloth',1.30,1.62,-27.,fi=.01,fo=.12),T('morning',9.50),.2,q)      # in goes the air, out comes the air, and the label flips out of the sock
    p(cutout('breath',.02,.40,-27.,fi=.06,fo=.05,st=-3.),T('morning',11.98),.1,q); p(cutout('squeak',.02,.27,-9.,fo=.03),T('morning','last')+.08,.3,q)      # he is just going to read it aloud
    return dry+wetten(wet)
def loop(n,d,lo=40,hi=None,x0=.1):
    x=fx(n); x=x[int(x0*SR):len(x)-int(.1*SR)]; k=int(.5*SR); m=int(d*SR); y=np.zeros((m+len(x)+k,2),np.float32); q=0
    while q<m: w=np.ones(len(x)); w[:k]=np.sqrt(np.linspace(0,1,k)); w[-k:]=np.sqrt(np.linspace(1,0,k)); y[q:q+len(x)]+=(x*w[:,None]).astype(np.float32); q+=len(x)-k
    return bp(y[:m],lo,hi)
def ambience():
    t=np.zeros((NT,2),np.float32); lev=lambda x,l:x/np.sqrt((x**2).mean()+1e-12)*db(l)
    def bed(n,a,b,l,fi,fo,hi=None,lo=40): put(t,fade(lev(loop(n,b-a,lo,hi),l),fi,fo),a)
    r=np.random.default_rng(6)       # the cathedral itself: a dark breath of air
    n=int((S['hand']+D['hand']+.5)*SR); x=np.stack([bp(r.standard_normal(n),45,260),bp(r.standard_normal(n),45,260)],1); g=np.interp(np.arange(n)/SR,[0,S['gap']-.02,S['gap'],S['cloth']-.02,S['cloth'],T('words','cut')-.02,T('words','cut'),S['case']-.02,S['case'],S['hand']+D['hand'],S['hand']+D['hand']+.45],[1,1,0,0,1,1,.0,.0,1,1,0]); put(t,lev(x,-50.)*g[:,None],0)
    bed('room',S['photo'],S['photo']+D['photo'],-50.,.01,.05)
    f0=T('open',.7); f1=T('silence',3.67)      # the fridge hums; the longer nobody speaks, the more one hears it. Then it shakes itself and stops: now it is really quiet
    x=fridge(f1-f0); u=f0+np.arange(len(x))/SR; put(t,fade(x*db(np.interp(u,[f0,S['any'],S['silence']+.3,S['silence']+2.2,f1],[-47.,-45.,-41.,-37.,-35.5]))[:,None],1.2,.004),f0); bed('room',f0,T('tang','black'),-56.,.8,.03)
    bed('room',S['leave']+MK['leave']['cut'],S['any'],-47.,.05,.05); bed('morning',S['morning']-.15,END+.6,-41.,.35,.6)
    return t
def limiter(x,ceil=-1.9,look=.004,rel=.12):
    """look-ahead limiter on a 4x oversampled peak estimate"""
    from scipy.ndimage import maximum_filter1d,uniform_filter1d
    c=db(ceil); pk=np.zeros(len(x),np.float32)
    for ch in range(2): u=np.abs(resample_poly(x[:,ch],4,1).astype(np.float32)); pk=np.maximum(pk,u[:len(x)*4].reshape(-1,4).max(1)); pk=np.maximum(pk,np.abs(x[:,ch]))
    g=np.minimum(1,c/np.maximum(pk,1e-9)); n=int(look*SR); g=-maximum_filter1d(-g,2*n+1); h=48; gg=g[:len(g)//h*h].reshape(-1,h).min(1); o=np.empty_like(gg); v=1.; ah=np.exp(-h/(rel*SR))
    for i,q in enumerate(gg): v=min(q,1-(1-v)*ah); o[i]=v
    y=np.minimum(np.repeat(o,h),g[:len(o)*h]); y=np.concatenate([y,np.full(len(x)-len(y),y[-1])]); y=uniform_filter1d(y,n); return x*np.minimum(y,1)[:,None]
def envf(key,at=.03,rl=.35):
    h=SR//200; n=len(key)//h; e=key[:n*h].reshape(n,h).max(1); o=np.zeros(n); y=0.; a=np.exp(-1/(200*at)); b=np.exp(-1/(200*rl))
    for i,v in enumerate(e): y=max(v,y*b) if v<y else v+(y-v)*a; o[i]=y
    return np.interp(np.arange(len(key)),np.arange(n)*h,np.clip(o/.16,0,1)).astype(np.float32)
MUSIC=-25.; TARGET=-15.
DIP=[(AT['g10']-.05,AT['g10']+L['g10']['words'][1][2],-4.),(AT['m3']-.02,AT['m3']+.62,-4.)]+[(AT['m5']+L['m5']['words'][k][1]-.04,AT['m5']+L['m5']['words'][k][2]+.02,-7.) for k in (1,4)]+[(AT['p9']+L['p9']['words'][6][1]-.06,AT['p9']+L['p9']['words'][7][2],-5.)]      # words that the music must not cover: `accused`, `not guilty`, `again`, `socks`, `hand`
def mix(path=None,music=True):
    import pyloudnorm as pl; from concurrent.futures import ThreadPoolExecutor
    M=pl.Meter(SR)
    with ThreadPoolExecutor(3) as ex: a,b,c=ex.submit(voices),ex.submit(effects),ex.submit(ambience); (v,key),f,am=a.result(),b.result(),c.result()
    m=np.zeros((NT,2),np.float32)
    if music and os.path.exists(B+'/music.wav'): mu,_=sf.read(B+'/music.wav',dtype='float32'); k=min(NT,len(mu)); m[:k]=mu[:k]; m*=db(MUSIC-M.integrated_loudness(m)); m*=(db(-5.)**envf(key))[:,None]; [m.__imul__(db(np.interp(np.arange(NT)/SR,[a-.12,a,b,b+.15],[0.,g_,g_,0.]))[:,None].astype(np.float32)) for a,b,g_ in DIP]
    y=v+f+am+m; r=lambda q:M.integrated_loudness(q) if np.abs(q).max()>0 else -99.; print('before master',round(r(y),1),'LUFS | voice',round(r(v),1),'sounds',round(r(f),1),'music',round(r(m),1),'air',round(r(am),1))
    g=TARGET-r(y)
    for _ in range(3): z=limiter(y*db(g)); g+=TARGET-r(z)
    z=z[:int(round(END*SR))]; z[-int(.12*SR):]*=np.linspace(1,0,int(.12*SR))[:,None]; sf.write(path or B+'/mix.wav',z,SR,subtype='PCM_24'); print('master',round(r(z),2),'LUFS, peak',round(20*np.log10(np.abs(z).max()),2),'dB, gain',round(g,1))
    for n,q in dict(voice=v,sounds=f,air=am,music=m).items(): sf.write(f'{B}/part_{n}.wav',q[:len(z)]*db(g),SR,subtype='PCM_16')
    return z
if __name__=='__main__': mix()
