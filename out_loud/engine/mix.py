"""mix.py - voices, sounds, ambience and music on the timeline -> one stereo track. `python mix.py [quick]`"""
import os,sys,json,re,importlib,pickle; import numpy as np, soundfile as sf
from scipy.signal import butter,sosfilt,sosfiltfilt,oaconvolve
import timeline
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); CACHE=os.environ.get('HANJI_CACHE',ROOT+'/build'); SR=48000; VO=ROOT+'/audio/voice/'; FXD=ROOT+'/audio/fx/'
S,END=timeline.starts(); L=json.load(open(VO+'lines.json')); NT=int((END+.6)*SR); D={n:d for n,d,_ in timeline.TL}
db=lambda v:10**(v/20)
def bp(x,lo=None,hi=None,o=2):
    if lo: x=sosfilt(butter(o,lo,'hp',fs=SR,output='sos'),x,axis=0)
    if hi: x=sosfilt(butter(o,hi,'lp',fs=SR,output='sos'),x,axis=0)
    return x
def st(x): return x if x.ndim==2 else np.stack([x,x],1)
def pan(x,p):
    a=(np.clip(p,-1,1)+1)*np.pi/4; m=x if x.ndim==1 else x.mean(1); return np.stack([m*np.cos(a),m*np.sin(a)],1)*1.414
def put(t,x,at,g=1.):
    i=int(round(at*SR)); a=max(0,i); b=min(len(t),i+len(x))
    if b>a: t[a:b]+=(x[a-i:b-i]*g).astype(np.float32)
def fade(x,a=.01,b=.03):
    x=x.copy(); n,m=int(a*SR),int(b*SR); 
    if n: x[:n]*=np.linspace(0,1,n)[:,None] if x.ndim==2 else np.linspace(0,1,n)
    if m: x[-m:]*=np.linspace(1,0,m)[:,None] if x.ndim==2 else np.linspace(1,0,m)
    return x
def ir(rt,pre,bright,er,seed):
    r=np.random.default_rng(seed); n=int(rt*1.3*SR); t=np.arange(n)/SR; o=np.zeros((n+int(pre*SR),2))
    for c in range(2):
        y=sum(sosfilt(butter(2,[lo,hi],'bp',fs=SR,output='sos'),r.standard_normal(n))*np.exp(-6.9*t/(rt*k))*w for lo,hi,k,w in ((120,500,1.,.8),(500,2000,.95,1.),(2000,5000,.7,.8*bright),(5000,11000,.4,.45*bright))); o[int(pre*SR):,c]=y*np.minimum(1,t/.006)
        for q in range(er): o[int((.004+.05*r.random())*SR),c]+=float(r.choice([-1,1]))*(4.5-.3*q)
    return (o/np.sqrt((o**2).sum(0)).mean()).astype(np.float32)
ROOMS=dict(lane=(ir(.75,.012,.7,5,1),.17),room=(ir(.38,.004,.6,7,2),.16),bank=(ir(.9,.010,1.,6,3),.20),bath=(ir(1.7,.015,1.,6,4),.34),classr=(ir(.8,.008,.8,7,5),.22),field=(ir(.5,.02,.5,2,6),.06),snow=(ir(.45,.015,.4,3,7),.07),mind=(ir(1.9,.03,.5,3,8),.16),close=(ir(.30,.003,.5,5,9),.07))
WHERE={}   # which space a shot is in
for k,v in dict(lane='s1a s1b s1d s1e s1g s2e s3a s3b s3c s4d s4f s5e s5f s5i',bath='s1c s5g',room='s1f s2b s3d s5a s5b s5c s5d s5h s5j s4c',bank='s2c s2d s3e s3f',classr='s4a',field='s4b s4g',snow='s6a s6b s6c s6d s6e s6f s6g s6h s6i',mind='s2a s4e').items():
    for n in v.split(): WHERE[n]=k
# voice levels relative to the common -20 dB of the clips
VG=dict(n=0.,w=-.5,h=0.,c=-2.5,t=-2.,g=-6.,o=-3.,l=-.5); VX=dict(h7=-15.,n6a=-.5,n6b=-.5,w3=-3.5,w2=1.5,w4=-.5,h6=-3.,h1=1.5,w5=2.5,w6=1.5,h2=1.5,h4=1.,h5=1.,w7=.5,w9=0.,l3=.5)
SPOKEN=('n15',)      # her last line is no longer a thought: she says it aloud into the snow
# In six lines the recording runs up to a quarter of a second ahead of the picture: the alignment had put a syllable too late, and letters, lamps and mouths were drawn after it. Every one of these syllables stands between two silences,
# so it is moved as a whole to the moment its letter lights up. {clip: [(cut in the recording, how much later everything after it is heard), ...]}; the recordings themselves stay as they are
MOVE=dict(h1=[(.752,.25),(1.36,.21),(2.10,.04)],h1x=[(.752,.25),(1.36,.21)],w2=[(1.30,.22),(2.80,.07)],w3=[(1.00,.20),(2.10,0.)],w5=[(.80,.217),(1.70,.132),(2.70,.142)],w9=[(1.088,.09)])
def moved(id_,x):
    if id_ not in MOVE: return x
    c=[0.]+[a for a,_ in MOVE[id_]]+[len(x)/SR]; y=np.zeros(len(x)+int(.3*SR),x.dtype)
    for a,b,q in zip(c[:-1],c[1:],[0.]+[d for _,d in MOVE[id_]]): i,j=int(round(a*SR)),min(len(x),int(round(b*SR))); u=fade(x[i:j],.004 if i else 0,.004 if j<len(x) else 0); k=i+int(round(q*SR)); y[k:k+len(u)]+=u
    return y
def voices():
    dry=np.zeros((NT,2),np.float32); wet={k:np.zeros((NT,2),np.float32) for k in ROOMS}; key=np.zeros(NT,np.float32); keys=np.zeros(NT,np.float32)
    for n,d,q in timeline.TL:
        for c in q:
            if len(c)>2: continue
            id_=c[0]; x,sr=sf.read(VO+id_+'.wav'); assert sr==SR; k=id_[0]; g=db(VG[k]+VX.get(id_,0.)); t=S[n]+c[1]; vo=k in 'nl' and id_ not in SPOKEN; room='mind' if vo else WHERE[n]
            x=bp(x,90 if k in 'nwcgto' else 75); x=x+.16*bp(x,2500)                                   # a little presence
            if vo: x=x+.18*bp(bp(x,None,260),110)                                                  # closeness
            if id_=='h7': x=bp(x,250,3800)
            if id_=='w5': x=x*np.interp(np.arange(len(x))/SR,(2.93,2.97),(1.,1.4)).astype(np.float32)      # the last syllable was the weakest in the recording; in the picture it is the biggest
            x=moved(id_,x)
            p={'c':.30,'g1':-.4,'g2':.35,'g3':-.15,'g4':.55,'t':-.3,'o':-.25}.get(id_,{'c':.30,'t':-.3,'o':-.25}.get(k,0.)); 
            if n in('s1a','s1c','s1e'): p=.12 if k=='h' else -.12
            y=pan(x,p)*g; r,s=ROOMS[room]; put(dry,y,t); put(wet[room],y*(s*(.55 if vo else 1.)),t); e=np.abs(x)*g; put(key if vo or k in 'nwclto' else keys,e.astype(np.float32),t)
    for n,id_,t in timeline.MEMORY:      # remembered, not heard: far away, without breath or edge
        x,_=sf.read(VO+id_+'.wav'); y=pan(bp(bp(x,260,2300),320),.08)*db(-11.5); put(dry,y*.30,S[n]+t); put(wet['mind'],y*.75,S[n]+t)
    for k,(r,s) in ROOMS.items():
        if abs(wet[k]).max()>0: w=np.stack([oaconvolve(wet[k][:,c],r[:,c])[:NT] for c in range(2)],1); dry+=w.astype(np.float32)
    return dry,key,keys
def envf(key,at=.03,rl=.35):
    """smoothed voice envelope 0..1 at 200 Hz -> per sample"""
    h=SR//200; n=len(key)//h; e=key[:n*h].reshape(n,h).max(1); o=np.zeros(n); y=0.; a=np.exp(-1/(200*at)); b=np.exp(-1/(200*rl))
    for i,v in enumerate(e): y=max(v,y*b) if v<y else v+(y-v)*a; o[i]=y
    o=np.clip(o/.16,0,1); return np.interp(np.arange(len(key)),np.arange(n)*h,o).astype(np.float32)
# ---------------- sound effects: named slices of the generated recordings
from sounds import hits
_fx={}
def fxload(n):
    if n not in _fx: 
        p=next(FXD+n+e for e in ('.flac','.wav','.mp3') if os.path.exists(FXD+n+e)); x,sr=sf.read(p); _fx[n]=st(x)
    return _fx[n]
def cutouts(n,pre=.015,post=.25,mx=None,gap=.12,rel=.18):
    x=fxload(n); H=hits(x,SR,gap,rel); H=[h for h in H if h[2]>.35*max(q[2] for q in H)]; o=[]
    for a,b,_ in H: i,j=int(max(0,a-pre)*SR),int(min(len(x)/SR,(b+post) if mx is None else min(b+post,a+mx))*SR); o.append(fade(x[i:j],.004,.05))
    return o
def norm(x,peak): return x/(np.percentile(np.abs(x),99.8)+1e-9)*db(peak)
BANK={}
def bank():
    # name: (slices, level in dB of the loud part)
    B=BANK
    B['step_shoe']=([bp(q,90,5200) for q in cutouts('steps_shoe',post=.16)],-25); B['step_rubber']=([bp(q,140,5000) for q in cutouts('steps_rubber',post=.14)],-29); B['step_snow']=([bp(q,120,7500) for q in cutouts('steps_snow',post=.08,mx=.40)],-25)
    B['pop']=([q for q in cutouts('pop',post=.12)],-20); B['fold']=([q for q in cutouts('pop',post=.10)]+[q for q in cutouts('fold',post=.12,mx=.4)],-27)
    B['lamp_on']=([bp(q,120,7000) for q in cutouts('lamp_on',post=.35)],-24); B['lamp_off']=([bp(q,90,3600) for q in cutouts('lamp_on',post=.25)],-25)
    B['wind']=([fade(fxload('wind'),.8,1.5)],-22); B['flutter']=([fade(fxload('flutter')[int(1.95*SR):int(3.45*SR)],.05,.5)],-20); B['bump']=([fade(fxload('bump')[int(.90*SR):int(1.30*SR)],.003,.12)],-10)
    B['cloth']=([fade(fxload('cloth')[int(a*SR):int((a+.85)*SR)],.03,.15) for a in (.38,1.92,3.35)],-30); B['paper']=([fade(fxload('paper')[int(a*SR):int((a+b)*SR)],.02,.12) for a,b in ((.70,.55),(1.60,.4),(2.80,.35),(3.25,.4))],-26)
    B['stamp']=([fade(fxload('stamp')[int(.13*SR):int(.55*SR)],.003,.12)],-16); B['chalk']=([fade(fxload('chalk'),.03,.15)],-25); B['pen']=([fade(fxload('pen')[int(a*SR):int((a+b)*SR)],.02,.1) for a,b in ((.03,.95),(1.12,.5),(1.92,1.))],-30)
    B['door_slide']=([bp(fade(fxload('cloth')[int(1.9*SR):int(2.75*SR)],.05,.2),200,2500)],-30); B['sickle']=([fade(fxload('sickle')[:int(1.2*SR)],.01,.3)],-22); B['whoosh']=([fade(fxload('whoosh')[int(1.0*SR):int(1.75*SR)],.08,.25)],-24); B['drop']=([fade(fxload('drop')[int(.48*SR):int(.9*SR)],.003,.15)],-23)
    B['bus_come']=([fade(fxload('bus_come')[int(2.4*SR):],.9,.5)],-20); B['bus_go']=([fade(fxload('bus_go')[int(1.0*SR):],.25,1.6)],-20); B['rain']=([fade(fxload('amb_rain'),.3,.6)],-30); B['tap']=([bp(q,150,3500) for q in cutouts('stamp',post=.12)],-26)
    for k,a,b,l in (('sigh',.18,1.15,-31),('puff',.28,1.20,-31),('gasp',.0,.95,-29),('breath',.92,1.80,-34),('sniff',.78,2.35,-29),('chuckle',.70,2.10,-25)): B[k]=([fade(fxload(k)[int(a*SR):int(b*SR)],.02,.12)],l)
    g=ROOT+'/audio/voice/giggle.wav'
    if os.path.exists(g): q=st(sf.read(g)[0]); B['giggle']=([q],-22); B['titter']=([fade(q[int(2.52*SR):int(3.27*SR)],.02,.08)],-22)      # a few notes of the same laugh
    r=np.random.default_rng(3); t=np.arange(int(.9*SR))/SR; B['chime']=([st(sum(np.sin(2*np.pi*f*t)*np.exp(-t*k)*a for f,k,a in ((1760,5,.5),(2637,7,.25),(3520,9,.15))))],-28)
    t=np.arange(int(.35*SR))/SR; B['gulp']=([st(np.sin(2*np.pi*np.cumsum(180+160*np.exp(-t*30))/SR)*np.exp(-((t-.06)/.05)**2))],-30)
    t=np.arange(int(5.9*SR))/SR; hum=sum(v*np.sin(2*np.pi*f*t+.7*i)*(1+.25*np.sin(2*np.pi*(.23+.07*i)*t+i)) for i,(f,v) in enumerate(((60,.45),(120,1.),(180,.22),(240,.40),(360,.16),(480,.10)))); B['hush']=([fade(st(hum),.7,1.4)],-45)   # many old lamps humming
    for k,(q,l) in B.items(): B[k]=([norm(x,l) for x in q],l)
    return B
ALIAS=[(r'^hush|hum$','hush'),(r'sigh','sigh'),(r'puff','puff'),(r'gasp','gasp'),(r'breath|exhale','breath'),(r'sniff|sob','sniff'),(r'chuckl','chuckle'),(r'giggl|laugh','giggle'),(r'^hat','cloth'),(r'shimmer|twinkle','chime'),(r'rustle','flutter'),(r'snow','step_snow'),(r'rubber','step_rubber'),(r'shoe|step','step_shoe'),(r'fold','fold'),(r'pop|letter','pop'),(r'lamp.*off|light.*off','lamp_off'),(r'lamp|light|click','lamp_on'),(r'flutter|leaves|petal','flutter'),(r'wind|breeze','wind'),(r'bump|knock|thud','bump'),(r'cloth|sleeve|bandage|scarf|curtain|fabric','cloth'),(r'paper|envelope|page|book','paper'),(r'stamp|seal','stamp'),(r'chalk','chalk'),(r'pen|write','pen'),(r'door|slide','door_slide'),(r'sickle|cut','sickle'),(r'whoosh|fly','whoosh'),(r'drop|tear|drip','drop'),(r'bus.*(go|leave)','bus_go'),(r'bus.*door','lamp_off'),(r'bus','bus_come'),(r'rain','rain'),(r'tap|put|cup|touch','tap'),(r'chime|sparkle|bell','chime'),(r'gulp|swallow','gulp')]
def shot_sounds():
    """sound events registered while the shots are built (cached per module version)"""
    import hashlib; mods=[m for m in ('s1','s2','s3','s4','s5','s5r','s6','s6x','s7') if os.path.exists(f'{HERE}/{m}.py')]; key=hashlib.md5(b''.join(open(f'{HERE}/{m}.py','rb').read() for m in mods)+open(f'{HERE}/timeline.py','rb').read()+open(VO+'lines.json','rb').read()).hexdigest()[:12]; p=f'{CACHE}/snds_{key}.json'
    if not os.path.exists(p):
        import film; film.load(); o={}
        for n,_,_ in timeline.TL:
            if n in film.SHOTS:
                sh=film.SHOTS[n]; c=film.Ctx(sh); sh['fn'](c); o[n]=c.snds; film.lib.hanji_forget()
        json.dump(o,open(p,'w'),ensure_ascii=False)
    return json.load(open(p))
def ls_(shot,id_):
    """syllable times of a clip inside its shot"""
    t=next(c[1] for n,_,q in timeline.TL if n==shot for c in q if c[0]==id_); return [t+a for _,a,_ in L[id_]['chars']]
_t,_o=ls_('s3a','h1x'),ls_('s3b','n7')
EXTRA=[('s1a','pop',x,.9,-.1+.12*i) for i,x in enumerate(ls_('s1a','h1'))]+[('s1a','lamp_on',x+.04,.6,-.15+.12*i) for i,x in enumerate(ls_('s1a','h1'))]+[('s3a','step_shoe',.10,.6,-.1),('s3a','step_rubber',.20,.6,-.3)]+[('s3a','pop',x,1.,-.25+.2*i) for i,x in enumerate(_t[:3])]+[('s3a','lamp_on',x+.04,.6,-.2+.13*i) for i,x in enumerate(_t[:3])]+[   # (shot, name, time, gain, pan) added by hand in the mix
    ('s3a','wind',3.55,.95,-.2),('s3a','paper',4.18,.45,-.2),('s3a','paper',4.50,.4,.1),('s3a','cloth',4.67,.8,-.1),('s3a','flutter',5.46,.8,.1),('s3a','whoosh',5.66,.4,.3),('s3a','cloth',5.17,.4,-.1),('s3a','flutter',6.20,.35,.4),('s3a','whoosh',8.00,.35,.6),
    ('s3b','lamp_off',_o[7],1.,-.25),('s3b','lamp_off',_o[10],1.,0.),('s3b','lamp_off',_o[11],1.,.25),
    ('s2c','paper',2.40,.5,.15),('s2c','paper',2.86,.35,.35),('s2c','pen',3.02,.8,.35),
    ('s3b','cloth',5.0,.22,0.),('s4e','paper',7.16,.25,.3),('s6e','bus_come',4.35,.8,.3),('s1e','gasp',.02,.45,.3),('s1a','tap',4.45,.3,-.6),('s6c','cloth',7.90,.30,-.1),('s6c','titter',8.27,1.9,-.1),('s6a','bump',3.67,.55,.08)]      # the last one: the bump of long ago, under the first bass note
FXG=5.   # all effects a little louder
DIES={('s3a','wind'):(6.7,8.5),('s3a','flutter'):(6.7,8.4),('s3a','whoosh'):(8.15,8.60),('s6f','bus_go'):(1.3,2.75)}      # when he has gone, the world falls silent: (fade from, silent at), seconds in the shot
CUTS=('giggle','pen','chalk'); MUFFLED={('s1g','giggle'):700.,('s6a','bump'):650.,('s2b','step_shoe'):1500.}   # in s1g one must not know yet whether she laughs or cries; in s2b he walks behind the paper door
# corrections of single sounds: (shot, sound, from, to) seconds in the shot -> dB
TUNE={('s1a','flutter',.8,1.2):-10.,('s1a','fold',1.3,1.7):-5.,('s1a','step_rubber',.7,.8):3.,('s2b','step_shoe',2.7,3.2):11.,('s2b','step_shoe',4.5,4.7):17.,('s2b','step_shoe',4.8,5.0):19.,('s5f','step_shoe',0.,2.):8.,('s5f','step_rubber',0.,2.):8.}
CHALK=dict(s4a=.50,s4b=.38)     # how long a chalk line is drawn, where the shot does not say it
def lowpass(x,fc):
    from scipy.signal import butter,sosfiltfilt
    return sosfiltfilt(butter(3,fc,'low',fs=SR,output='sos'),x,axis=0).astype(np.float32)
def effects(log=print):
    B=bank(); t=np.zeros((NT,2),np.float32); wet={k:np.zeros((NT,2),np.float32) for k in ROOMS}; cnt={}; miss={}
    ev=[(n,*e) for n,q in shot_sounds().items() for e in q]+[(n,a,b,g,p,'') for n,a,b,g,p in EXTRA]
    for n,name,tt,g,p,note in ev:
        k=name if name in B else next((v for r,v in ALIAS if re.search(r,name.lower())),None) or next((v for r,v in ALIAS if re.search(r,(note or '').lower())),None)
        if k is None: miss[name]=note; continue
        q,_=B[k]; i=cnt.get(k,0); cnt[k]=i+1; x=q[(i*7+i//len(q))%len(q)]; x=pan(x,p)*.75+x*.25 if abs(p)>.05 else x; x=x*g*db(FXG+sum(v for (n_,k_,a_,b_),v in TUNE.items() if n_==n and k_==k and a_<=tt<=b_))
        if k in CUTS:   # a laugh or a pen must not run on into the next shot
            m=int((S[n]+D[n]-S[n]-tt)*SR); f=int(.16*SR); m=max(m,f)
            if len(x)>m: x=x[:m].copy(); x[-f:]*=np.linspace(1,0,f)[:,None]**1.5
        if (n,k) in DIES: a_,b_=DIES[(n,k)]; q_=tt+np.arange(len(x))/SR; x=x*(np.clip((b_-q_)/(b_-a_),0,1)**1.6)[:,None].astype(np.float32)
        if k=='chalk':  # the scratching stops with the line
            u=re.search(r'until ([\d.]+)',note or ''); u=(float(u.group(1))-tt) if u else CHALK.get(n,.5); m=int((u+.08)*SR); f=int(.08*SR)
            if len(x)>m>f: x=x[:m].copy(); x[-f:]*=np.linspace(1,0,f)[:,None]
        if (n,k) in MUFFLED: x=lowpass(x,MUFFLED[(n,k)])
        if k not in('wind','bus_come','bus_go','rain','hush'): 
            room=WHERE.get(n,'room'); put(wet[room],x*ROOMS[room][1]*1.2,S[n]+tt-.012)
        put(t,x,S[n]+tt-.012)
    for k,(r,s) in ROOMS.items():
        if abs(wet[k]).max()>0: t+=np.stack([oaconvolve(wet[k][:,c],r[:,c])[:NT] for c in range(2)],1).astype(np.float32)
    log('sound events:',sum(cnt.values()),cnt); 
    if miss: log('NO SOUND FOR',miss)
    return t
# ---------------- ambience beds: (from shot, to shot inclusive, file, level dB, fade in, fade out, low-pass)
AMB=[('s1a','s1b','amb_night',-43,.4,.3,None),('s1c','s1c','amb_bath',-45,.15,.2,1500),('s1c','s1e','amb_night',-45,.3,.3,None),('s1f','s1f','amb_room',-47,.15,.2,None),('s1g','s1g','amb_night',-44,.15,1.2,None),
('s2b','s2b','amb_room',-46,.5,.2,None),('s2c','s2c','amb_bank',-46,.12,.1,None),('s2d','s2d','amb_bank',-47,.1,.12,None),('s2d','s2d','amb_rain',-44,.1,.15,None),('s2e','s2e','amb_night',-48,.3,.4,None),
('s3a','s3a','amb_night',-46,.3,2.6,None),('s3c','s3c','wind',-46,.8,.8,900),('s3d','s3d','amb_room',-47,.2,.2,None),('s3e','s3f','amb_bank',-47,.1,1.8,None),
('s4a','s4a','amb_class',-42,.3,.2,None),('s4b','s4b','amb_field',-45,.3,.5,6000),('s4c','s4d','amb_night',-49,.5,.5,None),('s4f','s4f','amb_night',-47,.4,.4,None),('s4g','s4g','amb_field',-52,.4,.6,4000),
('s5a','s5d','amb_room',-46,.8,.3,None),('s5e','s5g','amb_night',-46,.2,.2,None),('s5g','s5g','amb_bath',-47,.15,.15,1500),('s5h','s5h','amb_room',-47,.1,.1,None),('s5i','s5i','amb_night',-45,.15,.5,None),('s5j','s5j','amb_room',-46,.3,.8,None),
('s6a','s6g','amb_snow',-43,1.,1.2,None)]
def ambience():
    t=np.zeros((NT,2),np.float32)
    for a,b,f,l,fi,fo,lp in AMB:
        t0=S[a]-.12; t1=S[b]+D[b]+.12; n=int((t1-t0)*SR); x=fxload(f); x=x[int(.1*SR):len(x)-int(.1*SR)]; k=int(.5*SR); y=np.zeros((n+len(x)+k,2)); p=0
        while p<n:   # overlap the loop with itself
            w=np.ones(len(x)); w[:k]=np.sqrt(np.linspace(0,1,k)); w[-k:]=np.sqrt(np.linspace(1,0,k)); y[p:p+len(x)]+=x*w[:,None]; p+=len(x)-k
        y=y[:n]; y=bp(y,60,lp); y=y/np.sqrt((y**2).mean()+1e-12)*db(l); put(t,fade(y,min(fi,n/SR/2),min(fo,n/SR/2)),t0)
    return t
def limiter(x,ceil=-1.2,look=.004,rel=.12):
    """look-ahead peak limiter on a 4x oversampled peak estimate"""
    from scipy.signal import resample_poly
    from scipy.ndimage import maximum_filter1d,uniform_filter1d
    c=db(ceil); pk=np.zeros(len(x),np.float32)
    for ch in range(2): u=np.abs(resample_poly(x[:,ch],4,1).astype(np.float32)); pk=np.maximum(pk,u[:len(x)*4].reshape(-1,4).max(1))
    g=np.minimum(1,c/np.maximum(pk,1e-9)); n=int(look*SR); g=-maximum_filter1d(-g,2*n+1); y=g.copy(); a=np.exp(-1/(rel*SR)); 
    h=48; gg=g[:len(g)//h*h].reshape(-1,h).min(1); o=np.empty_like(gg); v=1.; ah=np.exp(-h/(rel*SR))
    for i,q in enumerate(gg): v=q if q<v else 1-(1-v)*ah if q>=1 else min(q,1-(1-v)*ah); o[i]=v
    y=np.minimum(np.repeat(o,h),g[:len(o)*h]); y=np.concatenate([y,np.full(len(x)-len(y),y[-1])]); y=uniform_filter1d(y,n); return x*np.minimum(y,1)[:,None]
MUSIC=-27.   # loudness target of the music bed before ducking
RIDE=dict(s6c=-4.,s6d=-2.)   # the shouts stay in front of the full orchestra
DIPS=[('s2b',4.45,5.30,-7.),('s6c',8.20,8.72,-4.),('s4e',4.35,5.20,-4.),('s5d',2.55,3.60,-6.),('s5e',.30,2.00,-3.)]      # the music makes room: for his steps behind the door, her laugh behind the hand, the last syllable of her name, the silence between his two sentences, her whisper
def ride():
    g=np.zeros(NT//480+1)
    for n,v in RIDE.items(): g[int(S[n]*100):int((S[n]+D[n])*100)]=v
    for n,a,b,v in DIPS: g[int((S[n]+a)*100):int((S[n]+b)*100)]+=v
    k=np.hanning(61); g=np.convolve(np.pad(g,30,mode='edge'),k/k.sum(),'valid'); return db(np.interp(np.arange(NT)/480,np.arange(len(g)),g)).astype(np.float32)
def mix(path=None,parts=False,log=print):
    import pyloudnorm as pl; M=pl.Meter(SR)
    v,key,keys=voices(); fx=effects(log); am=ambience(); mu,_=sf.read(CACHE+'/music/music.wav',dtype='float32'); m=np.zeros((NT,2),np.float32); k=min(NT,len(mu)); m[:k]=mu[:k]; lm=M.integrated_loudness(m); m*=db(MUSIC+6-lm); e=envf(key); e2=envf(keys); duck=db(-7.5)**e*db(-4.5)**e2; m=m*(duck*ride())[:,None]
    y=v+fx+am+m; lo=M.integrated_loudness(y); log('before master:',round(lo,1),'LUFS | voice',round(M.integrated_loudness(v),1),'fx',round(M.integrated_loudness(fx),1),'music (ducked)',round(M.integrated_loudness(m),1),'amb',round(M.integrated_loudness(am),1))
    g=-14.-lo
    for _ in range(3): z=limiter(y*db(g)); l=M.integrated_loudness(z); g+=-14.-l
    z=z[:int(round(END*SR))]; z[-int(.5*SR):]*=np.linspace(1,0,int(.5*SR))[:,None]; path=path or CACHE+'/mix.wav'; sf.write(path,z,SR,subtype='PCM_24'); log('master',round(M.integrated_loudness(z),2),'LUFS, sample peak',round(20*np.log10(abs(z).max()),2),'dB, gain',round(g,1)); 
    if parts:
        for n,q in (('voice',v),('fx',fx),('amb',am),('music',m)): sf.write(f'{CACHE}/part_{n}.wav',q*db(g),SR,subtype='PCM_16')
    return z,(v*db(g),fx*db(g),am*db(g),m*db(g))
if __name__=='__main__':
    z,(v,fx,am,m)=mix(parts=True); r=lambda q:20*np.log10(np.sqrt((q**2).mean())+1e-9)
    print('shot   total voice  fx   amb  music')
    for n,d,_ in timeline.TL: a,b=int(S[n]*SR),int((S[n]+d)*SR); print(f'{n:5s} {r(z[a:b]):6.1f} {r(v[a:b]):6.1f} {r(fx[a:b]):6.1f} {r(am[a:b]):6.1f} {r(m[a:b]):6.1f}')
