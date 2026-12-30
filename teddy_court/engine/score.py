"""score.py - the music, composed for the picture (the signature of the episodes, the first three notes of the tune, is in mix.py).   python score.py -> build/sound/music.wav
One tune, as simple as a counting rhyme, on the rhythm of the words "pi-go-in gom-dol-i": A A F | G F D | E E C# | D.
In the imagined court it wears a black coat (low strings, bassoon, horns, plucked bass, a ticking clock). When she climbs down it is left over as single notes of a toy piano, and it stops on C#: the answer is missing.
From "...jeoyo" to the lawyer's foot there is no music at all. While the sock is turned, the tune is turned too, from minor to major, and the missing last note comes when the toe pops out. In the morning a toy band plays it, and the last note is the squeak.
Instruments: MuseScore_General (MIT / CC0 / public domain samples) through fluidsynth; the toy piano and the climbing string cluster are computed here."""
import os,struct,subprocess,collections,re; import numpy as np, soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from scipy.signal import butter,sosfilt,oaconvolve
import timeline
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); B=ROOT+'/build/sound'; os.makedirs(B,exist_ok=True); SF='/usr/share/sounds/sf3/MuseScore_General_Full.sf3'; SR=48000
S,END=timeline.starts(); MK=timeline.MARK; D={n:d for n,d,_ in timeline.TL}; import json; L=json.load(open(ROOT+'/audio/voice/lines.json')); AT={i:S[n]+o for n,_,c in timeline.TL for i,o in c}
def T(s,m=0.): return S[s]+(MK[s][m] if isinstance(m,str) else m)
def W(i,k): return AT[i]+L[i]['words'][k][1]      # start of word k of a line
# stem: program (-1 drums), gain dB, pan, reverb send, low-pass, high-pass
ST=dict(trem=(44,-9,.0,.45,6500,80),low=(48,-7,-.1,.42,5200,35),slow=(49,-9,.05,.5,6500,80),violin=(40,-13,.2,.5,7500,180),cello=(42,-8,-.18,.40,5000,55),pizz=(45,-5,.15,.30,7500,90),pizzL=(45,-6,-.25,.30,6500,50),bass=(43,-5,-.05,.22,3200,32),bassoon=(70,-8,-.2,.3,4200,60),clar=(71,-11,.15,.35,6500,120),horn=(60,-11,-.25,.45,4000,60),bone=(57,-13,.2,.4,3800,50),harp=(46,-7,.28,.40,9000,60),celesta=(8,-10,.22,.45,9000,200),glock=(9,-17,.3,.45,9000,400),timp=(47,-7,0,.4,3500,30),xylo=(13,-13,.3,.25,8500,200),wood=(115,-15,.25,.2,8000,200),drum=(-1,-13,0,.25,9000,30),reco=(74,-15,.18,.3,8000,300))
EV=collections.defaultdict(list); CC=collections.defaultdict(list); TOY=[]; rng=np.random.default_rng(21)
N={k:i for i,k in enumerate('C C# D D# E F F# G G# A A# B'.split())}; N.update({'Bb':10,'Eb':3,'Ab':8,'Db':1,'Gb':6})
def P(n):
    if isinstance(n,(int,np.integer)): return int(n)
    m=re.match(r'([A-G][#b]?)(-?\d)$',n); return N[m[1]]+12*(int(m[2])+1)
def note(st,t,p,d,v=70,h=.006,arp=0.):
    for i,q in enumerate(p if isinstance(p,(list,tuple)) else [p]):
        if st=='toy': TOY.append((max(0.,t+float(rng.normal(0,h))+i*arp),P(q),v/127)); continue
        EV[st].append((max(0.,t+float(rng.normal(0,h))+i*arp),max(.05,d),P(q),int(np.clip(v+rng.normal(0,2.5),8,127))))
def swell(st,*pts):
    for (a,u),(b,v) in zip(pts[:-1],pts[1:]):
        for k in np.arange(0,1,.05/max(b-a,.05)): CC[st].append((a+(b-a)*k,11,int(u+(v-u)*k)))
    CC[st].append((pts[-1][0],11,int(pts[-1][1])))
TUNE=[('A',0,.5),('A',.5,.5),('F',1,1.),('G',2,.5),('F',2.5,.5),('D',3,1.),('E',4,.5),('E',4.5,.5),('C#',5,1.),('D',6,1.5)]     # (note, beat, length)
def tune(st,t0,beat,oct_=4,v=66,major=False,upto=99,frm=0,leg=.92,shift=0):
    for n,b,l in TUNE[frm:upto]: q=P(n+str(oct_ if n!='A' and True else oct_))+shift; note(st,t0+(b-TUNE[frm][1])*beat,q+(1 if major and n=='F' else 0),l*beat*leg,v+(5 if b%2==0 else 0))
def tick(a,b,beat,v=40,p=76): 
    t=a; i=0
    while t<b-.02: note('drum',t,p if i%2==0 else 77,.08,v-(0 if i%2==0 else 10),h=.002); t+=beat/2; i+=1
def walk(t0,beat,ps,v=74,l=.8,st='bass'):
    for i,p in enumerate(ps): 
        if p is not None: note(st,t0+i*beat,p,beat*l,v+(4 if i%4==0 else 0))
def compose():
    # 1. the tower: hammer, a dark breath of strings, and down we fall
    t=0.; note('timp',t,'D2',1.8,112); note('timp',.31,'D2',2.2,104); note('low',.02,['D2','A2','D3'],3.2,78); note('trem',.35,['D4','F4','C#5'],2.9,62); note('horn',.02,['D3','A3'],1.3,86); note('bone',.02,['D2','A2'],1.2,88); swell('low',(0,112),(.9,70),(2.6,92),(3.45,30)); swell('trem',(.3,40),(2.75,112),(3.5,20))
    s=T('tower','drop'); [note('harp',s+i*.052,p,.4,72-i) for i,p in enumerate(['D6','C6','A5','G5','F5','D5','C5','A4','G4','F4','D4','C4','A3','G3'])]; note('pizzL',T('bear',.0),'D2',.5,96); note('bass',T('bear',.0),'D2',.7,92)
    # the bear: two dry little notes after his answer
    e=AT['b1']+L['b1']['words'][-1][2]+.10; note('pizz',e,'A3',.2,64); note('pizz',e+.24,'D3',.3,70); note('wood',e+.24,72,.1,40)
    # the prosecutor: a monster grows, and is a dinosaur with a necktie
    s=S['dino']; note('timp',s,'D2',1.,54); [note('timp',s+.10*i,'D2',.12,40+int(5.5*i)) for i in range(9)]; note('bone',s+.05,['D2','Ab2'],1.05,96); note('horn',s+.12,['D3','Ab3'],1.0,92); note('low',s,['D2','Ab2','D3'],1.15,96); swell('low',(s,30),(s+1.05,122),(s+1.25,60)); note('trem',s,['F4','Ab4','B4'],1.1,76); swell('trem',(s,20),(s+1.05,118),(s+1.2,10))
    b=.50; a=W('p1',1); walk(a,b,['D2','F2','A2','Bb2']); tick(a,a+2.0,b,40); tune('bassoon',a,b,3,72,upto=6); note('pizzL',a+2*b,['D3','F3'],.2,52); h=W('p1',5); note('pizz',h,['A3','C#4','E4','G4'],.22,92); note('bass',h,'A1',.5,92); note('timp',h,'A2',.5,70); note('xylo',h,'A5',.1,54)
    # "...and my lawyer?"
    t=AT['b5']+.12; note('pizz',t,'A4',.16,44); note('pizz',t+.25,'A4',.16,44); note('pizz',t+.50,'F4',.2,48)
    # order! and the title
    t=T('order','tang'); note('timp',t,'D2',1.8,112); note('bone',t,['D2','A2','D3'],.8,98); b=.27; s=AT['j2']+.50
    for st,o,v in (('low',3,96),('horn',3,92),('trem',4,78)): tune(st,s,b,o,v,upto=6,leg=.95)
    swell('low',(t,70),(s,118),(s+1.1,100),(s+1.6,20)); swell('trem',(s,110),(s+1.0,90),(s+1.5,10)); note('bass',s,'D2',.5,96); note('bass',s+2*b,'Bb1',.5,92); note('bass',s+3.*b,'A1',.6,96); note('timp',s+3*b,'D2',1.,96); note('glock',s+3*b,'D6',.8,54)
    # exhibit no. 1 comes down on its thread
    s=S['bag']; note('trem',s,['A4','Bb4','E5'],2.9,60); swell('trem',(s,14),(s+2.4,96),(W('p2',4)-.05,112),(W('p2',4)+.02,0)); [note('harp',s+.10+.22*i,p,.5,58-i) for i,p in enumerate(['A5','G5','E5','C#5','Bb4','A4','G4','E4'])]; note('cello',s+.2,'D2',2.6,60); swell('cello',(s,20),(s+2.5,96),(s+2.9,0))
    w=W('p2',4)+.27; note('pizz',w,['D3','F3','A3','D4'],.2,88); note('bass',w,'D2',.4,90); note('pizz',w+.24,['C#3','E3','A3'],.2,72); note('xylo',w,'D5',.1,44); f=T('bag','faint'); [note('xylo',f-.30+.06*i,q,.08,46+3*i) for i,q in enumerate(['A5','G5','F5','E5','D5'])]
    # flash!
    s=T('photo','flash'); note('trem',s,['D5','Eb5','A5','Bb5'],.9,104); note('pizz',s,['D3','A3','Eb4','A4'],.2,104); note('timp',s,'D2',1.2,92); note('horn',s,['D3','Eb3'],.6,92); swell('trem',(s,120),(s+.35,60),(s+.9,8)); [note('pizzL',s+.95+.35*i,q,.2,50) for i,q in enumerate(['D2','A1'])]
    # nose to nose: a pulse that gets faster, and breaks off before his answer
    s=S['nose']; t=s; k=.42
    while t<T('stitch',.55): note('timp',t,'D2',.2,int(46+20*(t-s)/2)); note('pizzL',t,['D2','D3'],.15,int(48+18*(t-s)/2)); t+=k; k*=.90
    note('violin',s,'A6',2.35,34); swell('violin',(s,10),(s+2.2,70),(s+2.36,0))
    # the next witness is called: something long hangs over him
    t=T('stitch',2.82); note('low',t,['D2','Ab2'],1.5,64); swell('low',(t,4),(t+.75,104),(t+1.5,30)); note('timp',W('p5',0),'D2',1.0,74)
    # 2. the ears: up a long, long way
    s=S['ears']; [note('harp',s+.10+.115*i,p,.9,48+i) for i,p in enumerate(['D3','A3','D4','E4','F4','A4','D5','E5','F5','A5','D6'])]; note('cello',s+.05,'D3',1.8,58); note('low',s+.35,['D2','A2'],1.7,48); swell('low',(s+.35,40),(s+1.0,72),(s+1.95,10)); swell('cello',(s,30),(s+1.0,86),(s+1.8,10))
    b=.56; a=AT['r1']+.20; tick(a,a+2.3,b,34); tune('clar',a+.62,b*.9,4,46,upto=3); note('bass',a+.62,'D2',.6,56); note('bass',a+.62+2*b*.9,'Bb1',.6,54)
    w=AT['p6']+.12; note('pizz',w,['G3','Bb3','E4'],.15,84); note('pizz',w+.34,['A3','C#4','G4'],.2,92); note('bass',w+.34,'A1',.4,84)
    # his eyes climb: three steps, then a held breath
    s=S['climb']; [note('pizz',s+o,p,.2,48+4*i) for i,(o,p) in enumerate(((1.15,'D4'),(1.45,'F4'),(1.75,'A4')))]; [note('celesta',s+o,p,.6,30) for o,p in ((1.15,'D5'),(1.45,'F5'),(1.75,'A5'))]; note('trem',s+1.90,['A4','D5','E5'],2.0,46); swell('trem',(s+1.85,6),(s+3.35,84),(S['gap']-.02,96),(S['gap']+.02,0))
    # cloth ears: the tune, slow and bare
    s=AT['r3']+.95; b=.62; tune('celesta',s,b,5,40,upto=6); note('harp',s,['Bb2','F3','D4'],1.6,40,arp=.05); note('harp',s+2*b,['G2','D3','Bb3'],1.6,38,arp=.05); note('slow',s-.4,['D3','F3','Bb3'],3.7,40); swell('slow',(s-.4,8),(s+1.5,62),(s+3.2,10)); note('violin',s+2.7,'E5',1.2,34); swell('violin',(s+2.7,8),(s+3.3,58),(s+3.8,4))
    s=S['both']; note('slow',s,['C#3','E3','G3','Bb3'],3.6,46); swell('slow',(s,8),(s+2.1,86),(T('stop',.42),104),(T('stop',.50),0)); [note('pizzL',s+.45+.55*i,p,.25,46+4*i) for i,p in enumerate(['A2','G2','F2','E2','C#2'])]
    # solved! brass, swagger, a question mark
    a=AT['p9']+.05; b=.36; walk(a,b,['D2','F2','A2','C3','Bb2','A2','G2','E2'],86); tick(a,a+8*b,b,50); [note('horn',a+k*b,c,.22,86) for k,c in ((0,['D3','F3','A3']),(1.5,['D3','F3','A3']),(3,['E3','G3','Bb3']),(4.5,['D3','G3','Bb3']),(6,['E3','G3','A3']))]; tune('bone',a,b,3,84,upto=6); h=W('p9',6); note('horn',h,['A2','E3','G3','C#4'],.45,108); note('bone',h,['A2','C#3'],.45,104); note('timp',h,'A2',.5,104); note('trem',h,['A4','C#5','G5'],.5,96); note('drum',h,49,.4,58); swell('trem',(h,112),(h+.5,30))
    # "it was me!" one jump
    h=W('b3',0); note('pizz',h,['D4','F4','B4'],.15,92); note('xylo',h,'B5',.1,50); note('pizzL',h,['D2','Ab2'],.2,84)
    # (the light climbs the tower: the cluster below, CLIMB) ... then nothing
    # 3. what is left over of the tune: a toy piano, three times three notes, and no last one
    b=.62; a=W('g2',3)+.55; tune('toy',a,b,5,40,upto=3); a=T('plate','step2')+.20; tune('toy',a-.0,b,5,36,frm=3,upto=6); a=T('leave',4.0); a=W('g4',3)+.75; tune('toy',a,b,5,33,frm=6,upto=9)
    # 4. the foot: eight careful steps up, and there it is
    s=T('foot','rise'); e=T('foot','top'); [note('bassoon',s+(e-s)*i/8,P('D2')+q,.12,52+4*i) for i,q in enumerate((0,2,3,5,7,8,11,12))]; [note('pizzL',s+(e-s)*i/8,P('D2')+q,.12,50+4*i) for i,q in enumerate((0,2,3,5,7,8,11,12))]; note('glock',e+.10,'A6',1.2,42); note('pizz',e+.10,['D4','F4','A4'],.2,60)
    t=W('f3',3)+.62; note('pizz',t,'A3',.2,50); note('pizz',t+.26,'D3',.3,56); s=S['mother']; b=.60; a=AT['m1']+1.0; note('cello',a,'D3',1.6,46); note('cello',a+1.7,'Bb2',1.7,46); swell('cello',(a,10),(a+1.4,64),(a+3.4,8)); tune('clar',a+1.75,b*.8,4,38,upto=3); a=W('g7',3)+.10; note('pizz',a,'A3',.2,58); note('pizz',a+.24,'A2',.3,60)
    # the sock and the tune are turned right side out: the first major chord of the film
    s=T('turn','start'); e=T('turn','pop'); b=(e-s)/6; CH=[(0,['D3','F#3','A3']),(2,['G2','D3','B3']),(4,['A2','E3','G3']),(6,['D3','F#3','A3','D4'])]; tune('toy',s,b,5,46,major=True); tune('violin',s,b,5,44,major=True,leg=1.0); tune('cello',s,b,3,40,major=True,leg=1.0)
    for i,(k,c) in enumerate(CH): u=b*(2 if k<6 else 2.6); note('slow',s+k*b,c,u*1.02,48+3*i); note('harp',s+k*b,[P(c[0])-12]+c,u,44+3*i,arp=.07); note('bass',s+k*b,P(c[0])-(12 if k!=2 else 0),u*.95,46+3*i)
    swell('slow',(s-.05,10),(s+1.5,58),(e,96),(e+1.6,30),(S['andme']+1.0,4)); swell('violin',(s,24),(s+3,66),(e,92),(e+1.3,6)); swell('cello',(s,24),(e,84),(e+1.3,6)); note('celesta',e+.02,'D6',1.6,40)
    # "not guilty"
    t=T('free2',.45)+.12; c=['D3','A3','D4','F#4']; note('slow',t,c,3.1,58); note('harp',t,['D2','A2','D3','F#3','A3','D4','F#4','A4'],2.6,50,arp=.075); note('bass',t,'D2',2.6,54); note('low',t,['D2','A2'],2.8,44); swell('slow',(t-.05,18),(t+1.2,88),(S['tang']+1.2,60),(S['tang']+1.8,2)); swell('low',(t-.05,18),(t+1.2,80),(S['tang']+1.2,50),(S['tang']+1.8,2)); note('violin',t+.5,'A5',2.4,40); swell('violin',(t+.5,6),(t+1.5,72),(S['tang']+1.75,2))
    # 5. morning: the toy band
    # the ribbon of the preview has just played the first three notes, the band takes up the tune where it left off, and stops on C# when the sock falls
    m=S['morning']; b=.36; a=m+timeline.HIT+.30+b; note('bass',a-b,'D2',.3,70); tick(a-b/2,T('morning','drop'),b,40); [note('pizz',a+k*b,c,.14,58) for k,c in ((-.5,['F#3','A3']),(.5,['G3','B3']),(1.5,['F#3','A3']),(2.5,['G3','A3','C#4']),(3.5,['G3','A3','C#4']))]; walk(a,b,['G2','D2','A2',None],70,.5,'bass'); tune('toy',a,b,5,46,major=True,frm=3,upto=9); tune('reco',a,b,5,40,major=True,frm=3,upto=9)
    s=T('morning','drop'); [note('harp',s+i*.045,p,.35,58-i) for i,p in enumerate(['D6','B5','A5','F#5','E5','D5','B4','A4','F#4','E4','D4'])]; note('pizz',s+.62,'D3',.3,74); note('bass',s+.62,'D2',.4,70)
    e=AT['f7']+L['f7']['words'][-1][2]+.12; note('pizz',e,'A3',.2,60); note('pizz',e+.22,'D3',.3,66); note('wood',e+.22,72,.1,36)
    q=T('morning','squeak'); b=.34; a=q-6*b; tune('toy',a,b,5,50,major=True,upto=9); tune('reco',a+2*b,b,5,44,major=True,frm=3,upto=9); walk(a,b,['D2','F#2','G2','B2','A2','C#3'],72,.6); tick(a,q-.02,b,42); [note('pizz',a+(k+.5)*b,c,.12,58) for k,c in ((0,['F#3','A3','D4']),(1,['F#3','A3','D4']),(2,['G3','B3','D4']),(3,['G3','B3','D4']),(4,['G3','A3','C#4']),(5,['G3','A3','C#4']))]
    # (the last note is the toy hammer) ... and a small nod after it
    note('toy',q+.55,'A5',1,34); note('toy',q+.80,['D5','F#5','D6'],1,40); note('pizz',q+.80,['D3','A3'],.3,58); note('bass',q+.80,'D2',.6,58)
# ------------------------------------------------------------------ playing it
def vlq(n):
    o=[n&127]; n>>=7
    while n: o.append((n&127)|128); n>>=7
    return bytes(o[::-1])
def midi(path,st):
    prog=ST[st][0]; ch=9 if prog<0 else 0; E=[(0.,0,bytes([0xB0|ch,7,110])),(0.,0,bytes([0xB0|ch,11,100]))]
    if prog>=0: E.append((0.,0,bytes([0xC0,prog])))
    for t,c,v in CC[st]: E.append((max(0,t),1,bytes([0xB0|ch,c,int(np.clip(v,0,127))])))
    for t,d,p,v in EV[st]: E.append((t,3,bytes([0x90|ch,p,v]))); E.append((t+d,2,bytes([0x80|ch,p,0])))
    E.sort(key=lambda e:(e[0],e[1])); last=0; o=b'\x00\xff\x51\x03'+(1000000).to_bytes(3,'big')
    for t,_,m in E: k=int(round(t*1000)); o+=vlq(max(0,k-last))+m; last=max(last,k)
    o+=vlq(4000)+b'\xff\x2f\x00'; open(path,'wb').write(b'MThd'+struct.pack('>IHHH',6,0,1,1000)+b'MTrk'+struct.pack('>I',len(o))+o)
def play(st):
    """one instrument; kept on disk as long as its notes do not change"""
    import hashlib; m,w=f'{B}/m_{st}.mid',f'{B}/m_{st}.flac'; midi(m,st); k=hashlib.sha1(open(m,'rb').read()+str(END).encode()).hexdigest(); n=int((END+4)*SR)
    if not(os.path.exists(w) and os.path.exists(w+'.key') and open(w+'.key').read()==k):
        t=f'{B}/m_{st}_{os.getpid()}.wav'; subprocess.run(['fluidsynth','-ni','-q','-o','synth.dynamic-sample-loading=1','-R','0','-C','0','-g','.35','-r',str(SR),'-O','float','-F',t,SF,m],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); x,_=sf.read(t,dtype='float32'); os.remove(t); y=np.zeros((n,2),np.float32); q=min(n,len(x)); y[:q]=x[:q]; sf.write(w,np.clip(y,-1,1),SR,subtype='PCM_24'); open(w+'.key','w').write(k)
    return st,sf.read(w,dtype='float32')[0]*(.6/.35)
def rods(notes,seconds,seed=5):
    """little steel rods struck by plastic hammers in a wooden box: [(time, pitch, how hard 0..1)] -> one track"""
    n=int(seconds*SR); y=np.zeros(n,np.float32); r=np.random.default_rng(seed)
    for t,p,v in notes:
        f=440*2**((p-69)/12)*(1+float(r.normal(0,.0016))); m=int(2.2*SR); u=np.arange(m)/SR; x=np.zeros(m)
        for q,a,d in ((1,1.,1.05),(1.004,.45,.8),(2.0,.16,.5),(2.756,.42,.30),(5.404,.20,.14),(8.933,.10,.07)):
            if f*q<15000: x+=a*np.sin(2*np.pi*f*q*u+r.uniform(0,6.28))*np.exp(-6.9*u/(d*(1.25-.35*(p-62)/24)))
        k=sosfilt(butter(2,[1400,5200],'bp',fs=SR,output='sos'),r.standard_normal(m))*np.exp(-u*420)*.8+np.sin(2*np.pi*310*u)*np.exp(-u*60)*.25; x=(x*np.minimum(1,u/.0007)+k)*v**1.3; i=int(t*SR); e=min(n,i+m); y[i:e]+=x[:e-i].astype(np.float32)
    return y
def toypiano(): y=rods(TOY,END+4); return 'toy',np.stack([y,y],1)*.30
def climb():
    """the light climbs the tower: sixteen strings slide from a low cluster to one single high note, thinner and thinner, and stop in front of her mouth"""
    a=T('whom','leave')+.05; b=T('whom','mouth')+.02; d=b-a; m=int((d+.02)*SR); u=np.arange(m)/SR; q=u/d; o=np.zeros((m,2)); r=np.random.default_rng(9); goal=P('A5')
    for k in range(16):
        s0=P('D2')+k*1.6; p=s0+(goal-s0)*np.clip(q,0,1)**1.5+.10*np.sin(2*np.pi*(5.1+.13*k)*u+k)*np.clip(1-q,.15,1); f=440*2**((p-69)/12); ph=2*np.pi*np.cumsum(f)/SR; x=sum(np.sin(h*ph+r.uniform(0,6))/h**1.15 for h in range(1,9)); trem=1-.35*(1-q)*(.5+.5*np.sin(2*np.pi*(11+.4*k)*u+k)); e=np.where(q<1,(.35+.65*q)*(1-.9*q*(k/15)),0); pn=(r.uniform(-.7,.7)+1)*np.pi/4; o+=np.stack([x*trem*e*np.cos(pn),x*trem*e*np.sin(pn)],1)
    o=sosfilt(butter(2,5200,'lp',fs=SR,output='sos'),o,axis=0); o*=np.minimum(1,u/.25)[:,None]*np.minimum(1,(d+.015-u).clip(0)/.03)[:,None]; y=np.zeros((int((END+4)*SR),2),np.float32); i=int(a*SR); y[i:i+m]=(o*.020).astype(np.float32); return y
def room_ir(rt=2.3,pre=.02,seed=5):
    r=np.random.default_rng(seed); n=int(rt*1.25*SR); t=np.arange(n)/SR; out=np.zeros((n+int(pre*SR),2),np.float32)
    for c in range(2):
        y=sum(sosfilt(butter(2,[lo,hi],'bp',fs=SR,output='sos'),r.standard_normal(n))*np.exp(-6.9*t/(rt*k))*w for lo,hi,k,w in ((80,400,1.05,.9),(400,1600,1.,1.),(1600,4500,.72,.75),(4500,11000,.42,.4))); out[int(pre*SR):,c]=y*np.minimum(1,t/.012)
        for q in range(9): out[int((.006+.045*r.random())*SR),c]+=float(r.choice([-1,1])*(.9-.07*q)*6)
    return out/np.sqrt((out**2).sum(0)).mean()
def build():
    EV.clear(); CC.clear(); TOY.clear(); compose()
    with ThreadPoolExecutor(3) as ex: stems=dict(ex.map(play,[s for s in ST if EV[s]]))
    k,y=toypiano(); stems[k]=y; G=dict(ST,toy=(0,-6,.08,.10,11000,150)); dry=np.zeros((int((END+4)*SR),2),np.float32); wet=np.zeros_like(dry); cut=np.ones(len(dry)); 
    for st,x in stems.items():
        _,g,pan,rev,lp,hp=G[st]; x=sosfilt(butter(2,lp,'lp',fs=SR,output='sos').astype(np.float32),x,axis=0); x=sosfilt(butter(1,hp,'hp',fs=SR,output='sos').astype(np.float32),x,axis=0); a=(pan+1)*np.pi/4; w=np.array([np.cos(a),np.sin(a)])*1.414; x=(.45*x*w+.55*x.mean(1,keepdims=True)*w)*10**(g/20); dry+=x.astype(np.float32); wet+=(x*rev).astype(np.float32)
    c=climb(); dry+=c; wet+=.25*c; ir=room_ir(); y=dry+.9*np.stack([oaconvolve(wet[:,c],ir[:,c])[:len(dry)] for c in range(2)],1)
    # silences are silences: reverb tails end where the music has to be gone
    g=np.ones(len(y)); t=np.arange(len(y))/SR
    for a,b in ((T('stitch',.55),T('stitch',2.80)),(S['gap'],S['cloth']+.2),(T('stop',.50),S['case']),(T('whom','mouth'),W('g2',3)+.5),(S['any']-.2,T('foot','rise')-.05),(T('tang',1.75),S['morning'])): g*=1-np.clip((t-a)/.22,0,1)*np.clip((b-t)/.05,0,1)
    y=(y*g[:,None]).astype(np.float32); sf.write(B+'/music.wav',y,SR,subtype='FLOAT'); return y,stems
if __name__=='__main__':
    y,stems=build(); r=lambda v:20*np.log10(np.sqrt((v**2).mean())+1e-9); print('peak',round(float(np.abs(y).max()),2),{k:round(float(r(v)),1) for k,v in stems.items()}); print('  '.join(f'{n} {r(y[int(S[n]*SR):int((S[n]+d)*SR)]):.0f}' for n,d,_ in timeline.TL))
