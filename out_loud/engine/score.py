"""score.py - the music, composed for the picture. A waltz: ONE is his step (bass), TWO-THREE are her two small steps behind him.
When he is gone the ONE is missing. The four shouted syllables are four falling notes A-F#-E-D; when he vanishes the last one never comes.
Her name rises D-F#-A; its last letter (the hat) is his first note. Instruments: MuseScore_General (MIT/CC0/public domain samples) through fluidsynth."""
import os,sys,json,struct,subprocess,collections,re; import numpy as np, soundfile as sf
from concurrent.futures import ThreadPoolExecutor
import timeline
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); B=os.path.join(os.environ.get('HANJI_CACHE',ROOT+'/build'),'music'); os.makedirs(B,exist_ok=True)
SF='/usr/share/sounds/sf3/MuseScore_General_Full.sf3'; SR=48000
S,END=timeline.starts(); L=json.load(open(ROOT+'/audio/voice/lines.json')); CUE={(n,c[0]):S[n]+c[1] for n,d,q in timeline.TL for c in q}
def syl(shot,id_): return [CUE[(shot,id_)]+a for _,a,_ in L[id_]['chars']]
# stem: program, gain dB, pan, reverb send, low-pass Hz (0 = none), high-pass
ST=dict(piano=(0,-3,-.05,.30,5200,60),celesta=(8,-9,.22,.45,9000,200),glock=(9,-16,.28,.45,9000,400),box=(10,-10,.1,.4,8000,200),organ=(20,-15,-.12,.28,5200,120),bass=(32,-5,-.06,.14,2600,35),pizz=(45,-6,.16,.28,7500,90),pizzL=(45,-6,-.22,.28,7500,60),harp=(46,-6,-.26,.38,9000,60),strings=(48,-12,0,.42,8500,90),slow=(49,-12,.05,.48,6500,90),cello=(42,-9,-.14,.42,5200,60),violin=(40,-13,.12,.48,7500,180),clar=(71,-11,.10,.34,6500,120),bassoon=(70,-10,-.16,.28,4500,60),flute=(73,-14,.16,.42,8000,250),koto=(107,-9,-.18,.36,7500,80),wood=(115,-14,.2,.2,8000,200),drum=(-1,-12,0,.25,9000,30))
EV=collections.defaultdict(list); CC=collections.defaultdict(list); rng=np.random.default_rng(12)
N={k:i for i,k in enumerate('C C# D D# E F F# G G# A A# B'.split())}; N.update({'Bb':10,'Eb':3,'Ab':8,'Db':1,'Gb':6})
def P(n): 
    if isinstance(n,(int,np.integer)): return int(n)
    m=re.match(r'([A-G][#b]?)(-?\d)$',n); return N[m[1]]+12*(int(m[2])+1)
def note(st,t,p,d,v=70,h=.006,arp=0.):
    for i,q in enumerate(p if isinstance(p,(list,tuple)) else [p]): EV[st].append((max(0.,t+float(rng.normal(0,h))+i*arp),max(.05,d),P(q),int(np.clip(v+rng.normal(0,2.5),8,127))))
def swell(st,pts):
    """expression curve [(time, 0..127)]"""
    for (a,u),(b,v) in zip(pts[:-1],pts[1:]):
        for k in np.arange(0,1,.06/max(b-a,.06)): CC[st].append((a+(b-a)*k,11,int(u+(v-u)*k)))
    CC[st].append((pts[-1][0],11,int(pts[-1][1])))
# ------------------------------------------------------------------ the theme: 16 bars, (note, beat, length)
TH=[[('A4',0,3)],[('F#4',0,2),('E4',2,1)],[('D4',0,3)],[('D4',0,1),('E4',1,1),('F#4',2,1)],[('B4',0,3)],[('G4',0,2),('F#4',2,1)],[('E4',0,3)],[('E4',0,1),('F#4',1,1),('G4',2,1)],
    [('A4',0,3)],[('D5',0,2),('C#5',2,1)],[('B4',0,2),('A4',2,1)],[('G4',0,2),('F#4',2,1)],[('A4',0,3)],[('F#4',0,2),('E4',2,1)],[('D4',0,3)],[]]
CH=[('D3',['F#3','A3','D4']),('C#3',['E3','A3','C#4']),('B2',['F#3','B3','D4']),('A2',['F#3','A3','D4']),('G2',['G3','B3','D4']),('F#2',['F#3','A3','D4']),('E2',['G3','B3','D4']),('A2',['G3','A3','C#4']),
    ('D3',['F#3','A3','D4']),('A#2',['F#3','A#3','E4']),('B2',['F#3','B3','D4']),('G2',['G3','B3','D4']),('A2',['F#3','A3','D4']),('A2',['G3','A3','C#4']),('D2',['F#3','A3','D4']),('D2',['F#3','A3','D4'])]
# broad second theme over IV V iii vi ii V I
TB=[[('D5',0,2),('B4',2,1)],[('C#5',0,2),('A4',2,1)],[('A4',0,2),('C#5',2,1)],[('B4',0,3)],[('G4',0,1),('B4',1,1),('D5',2,1)],[('E5',0,2),('C#5',2,1)],[('D5',0,3)]]
CB=[('G2',['G3','B3','D4']),('G2',['G3','A3','C#4','E4']),('F#2',['F#3','A3','C#4','E4']),('B2',['F#3','B3','D4']),('E2',['G3','B3','D4']),('A2',['G3','A3','C#4']),('D3',['F#3','A3','D4'])]
def grid(t0,bar,n): return [t0+bar*i for i in range(n+1)]
def at(b,i,beat): return b[i]+(b[i+1]-b[i])*beat/3
def mel(st,b,bars,tr=0,v=66,leg=.96,shape=True):
    for i,m in enumerate(bars):
        if i+1>=len(b): break
        for p,k,l in m: note(st,at(b,i,k),P(p)+tr,(b[i+1]-b[i])*l/3*leg,v+(4 if k==0 else -3)+(3*np.sin(np.pi*i/max(1,len(bars)-1)) if shape else 0))
def acc(b,chords,one='bass',two='pizz',v1=70,v2=48,short=.5):
    """oom (him) - pah - pah (her)"""
    for i,(ba,c) in enumerate(chords):
        if i+1>=len(b): break
        u=(b[i+1]-b[i])/3
        if one: note(one,b[i],ba,u*(1.7 if one=='bass' else 1.2),v1)
        if two:
            for k in (1,2): note(two,b[i]+u*k-(.014 if k==1 else 0),c,u*short,v2-(4 if k==2 else 0),h=.004)
def pad(st,t,d,ps,v=52): note(st,t,ps,d,v,h=.01)
def hit4(ts,oct_=5,v=84,sts=('celesta','pizz'),notes=('A','F#','E','D')):
    for t,n in zip(ts,notes):
        for s in sts: note(s,t,f'{n}{oct_-(1 if s in("pizz","strings","clar","violin","piano") else 0)}',.9,v)
def compose():
    # ---- 1. the noisy man
    T=syl('s1a','h1'); hit4(T); note('harp',T[3]+.02,['D3','A3','D4','F#4','A4','D5'],2.2,62,arp=.035); note('bass',T[3],'D2',1.6,78); note('glock',T[3]+.24,'A5',1.,40)
    b=grid(CUE[('s1c','h2')]+.03-4*1.3,1.3,4); acc(b,CH[:4]); mel('clar',b,TH[:4],0,60); mel('celesta',b,TH[:4],12,34)
    T=syl('s1c','h2'); note('pizz',T[0],['G3','D4','G4'],.3,92); note('pizz',T[1],['G3','B3','G4','B4'],.3,98); note('bass',T[0],'G1',.5,88); note('glock',T[1],'B5',.8,58); note('wood',T[1],76,.1,70)
    b=grid(T[0]+1.3,1.3,4); acc(b,CH[5:9],v1=66,v2=44); mel('clar',b,TH[5:9],0,54); 
    for t,p in zip([syl('s1d','h7')[k] for k in (0,2,3)],(['D4','F#4'],['E4','G4'],['F#4','A4'])): note('pizzL',t,p,.25,78); note('wood',t,72,.1,46)
    t=CUE[('s1e','h3')]; note('pizz',t-1.05,['E4','A4'],.2,26); note('pizz',t-.62,['E4','A4'],.2,24); note('bassoon',t+.86,'E2',.20,62); note('bassoon',t+1.10,'A2',.42,66)
    t=syl('s1f','h4'); b=[t[0]-2.6,t[0]-1.3,t[0]]; acc(b,CH[10:12],v1=58,v2=40); mel('celesta',b,TH[10:12],12,44); note('pizz',t[0],['A3','E4','G4','C#5'],.25,92); note('bass',t[0],'A1',.4,84); note('pizz',t[4],['A3','E4','A4'],.25,96); note('wood',t[4],76,.1,60)
    s=S['s1g']; h=syl('s1g','h5')[0]
    for i,p in enumerate(('D2','A2','D2','A2')): note('pizzL',s+.02+i*.43,p,.3,70); note('bassoon',s+.02+i*.43,p,.18,44)
    k=s+1.75; note('bass',k,['D1','D2'],.16,84); note('drum',k,[36],.2,66); note('wood',k,60,.15,78); [note('glock',k+.10+i*.07,q,.4,30) for i,q in enumerate(('D6','B5','G5'))]
    for i,(p,q) in enumerate((('A2',0),('F#2',.45),('E2',.95))): note('bassoon',s+3.05+q,p,.34 if i<2 else .7,52-4*i); note('pizzL',s+3.05+q,p,.3,46)
    # ---- 2. the secret
    s=S['s2a']; pad('slow',s+.1,5.6,['D2','A2'],40); pad('cello',s+.1,5.4,['D2'],38); swell('slow',[(s,20),(s+2.5,84),(s+4.6,80),(s+5.8,6)]); swell('cello',[(s,20),(s+2.5,80),(s+5.4,10)]); pad('strings',s+2.6,2.9,['A3','Bb3','F4'],30); swell('strings',[(s+2.6,8),(s+4.0,64),(s+5.5,4)])
    note('piano',s+.35,'A4',2.,50); note('piano',s+2.10,'F4',2.,46); note('piano',s+4.62,'E4',1.5,42); note('piano',s+2.10,'D3',2.5,34); note('piano',s+4.62,'Bb2',1.0,32)
    for i,(q,p) in enumerate(((.8,'E6'),(1.7,'A5'),(2.5,'C6'),(3.1,'D6'),(3.8,'G5'),(4.4,'A6'))): note('celesta',s+q,p,1.5,18+2*(i%2))
    s=S['s2b']; b=grid(s+.2,1.45,4); C=[('B2',['F#3','B3','D4']),('F#2',['F#3','A#3','E4']),('B2',['F#3','B3','D4']),('G2',['G3','B3','E4'])]; acc(b[:3],C[:2],one=None,v2=40); acc(b[2:],C[2:],one='bass',v1=52,v2=40); note('cello',b[2],'B2',1.3,40); note('cello',b[3],'G2',1.3,38)   # his step comes in while he stands behind the door
    mel('clar',b,[[('F#4',0,3)],[('D4',0,2),('C#4',2,1)],[('B3',0,3)],[('D4',0,2),('E4',2,1)]],0,46)
    for sh,tr,n in (('s2c',0,3),('s2d',2,2)):
        s=S[sh]; b=grid(s+.12,1.25,n); C=[('G2',['G3','B3','D4']),('F#2',['F#3','A3','D4']),('E2',['G3','B3','E4'])][:n]
        for i,(ba,c) in enumerate(C): note('bass',b[i],P(ba)+tr,.6,52); [note('pizz',b[i]+.417*k,[P(q)+tr for q in c],.2,36) for k in (1,2)]
        for q,p in ((0,'D5'),(.417,'B4'),(1.25,'A4'),(1.667,'F#4')): note('celesta',b[0]+q,P(p)+tr,.6,30)
    # s2e: his step on ONE as always, but where her words should be there is nothing except a drop of rain (2.75)
    s=S['s2e']; note('bass',s+.15,'B2',.7,56); [note('pizz',s+.15+.47*k,['F#3','B3','D4'],.2,34) for k in (1,2)]; note('bass',s+1.57,'G2',.6,54); note('pizz',s+2.04,['G3','B3','D4'],.2,30); note('bass',s+4.38,'F#2',1.0,52); [note('pizz',s+4.38+.47*k,['F#3','A#3','C#4'],.2,32) for k in (1,2)]      # nothing from the drop until he walks on: the chord stays a question
    note('cello',s+.15,'F#3',1.40,56); note('cello',s+1.57,'D3',.88,54); note('cello',s+4.38,'C#3',1.35,50); swell('cello',[(s+.15,50),(s+1.4,96),(s+2.30,60),(s+2.48,6),(s+4.38,40),(s+4.9,84),(s+5.8,20)])
    # ---- 3. the quiet world
    s=S['s3a']; T=syl('s3a','h1x'); hit4(T,notes=('A','F#','E')); note('harp',T[2]+.02,['E3','B3','E4'],1.2,44,arp=.03)
    q=s+4.85; pad('slow',q,3.3,['G3','B3','D4','F#4'],40); swell('slow',[(q,4),(q+1.3,78),(q+2.3,58),(q+3.3,2)]); note('violin',q+.3,'A5',1.2,46); note('violin',q+1.5,'F#5',1.,42); note('violin',q+2.6,'E5',.8,36); swell('violin',[(q,10),(q+1.,86),(q+2.6,60),(q+3.35,3)])      # it ends with the gust that takes the hat: the empty moon is silent
    for i,p in enumerate(('D4','E4','F#4','A4','B4','D5','E5','F#5','A5','B5','D6')): note('harp',q+.10+i*.165,p,1.2,44-2*i)   # he rises
    note('celesta',s+6.96,'A5',1.6,40); note('glock',s+6.96,'A5',1.4,22)   # the hat on the moon: the note that will be the last letter of her name
    T=syl('s3b','n7')
    for k,p,o in ((7,'A3','A2'),(10,'F#3','F#2'),(11,'E3','E2')): note('piano',T[k]+.03,p,3.5,44); note('piano',T[k]+.03,o,3.5,34)
    s=S['s3c']+3.; [note('celesta',s+q+.03,p,1.3,27) for q,p in ((.36,'A5'),(.62,'F#5'),(1.06,'E5'))]      # she finds the four signs one after the other: three have a note, the fourth is still missing
    s=S['s3d']+.70; [note('koto',s+.30+i*.27,p,.9,46) for i,p in enumerate(('A4','D4','F#4'))]; t=s+3.35; [note('celesta',t+i*.26,p,1.2,46) for i,p in enumerate(('A5','D5','F#5'))]; [note('koto',t+i*.26,p,.9,30) for i,p in enumerate(('A4','D4','F#4'))]; pad('slow',s+1.6,3.2,['B2','F#3'],34); swell('slow',[(s+1.6,6),(s+3.2,58),(s+4.8,4)])
    s=S['s3e']; note('pizz',s+.15,['F#4'],.3,34); note('pizz',s+2.05,['E4'],.3,38); note('pizzL',s+2.35,['A2'],.4,40)
    s=S['s3f']; e=S['s4a']+.55; b=np.linspace(s+.5,e,5); pat=[0,1,2,1,3,1]
    for i,c in enumerate((['D3','A3','D4','F#4'],['B2','F#3','D4','F#4'],['G2','D3','B3','D4'],['A2','E3','C#4','E4'])):
        for k in range(6): note('piano',b[i]+(b[i+1]-b[i])*k/6,c[pat[k]],.8,38+5*i+(5 if k==0 else 0))
    pad('strings',b[1],b[2]-b[1]+.05,['B3','F#4'],44); pad('strings',b[2],b[3]-b[2]+.05,['B3','D4','G4'],50); pad('strings',b[3],b[4]-b[3],['C#4','E4','A4'],58); swell('strings',[(b[1],10),(b[3],70),(b[4],112),(b[4]+.3,20)]); note('harp',e-.42,['A3','C#4','E4','G4','A4','C#5','E5'],.6,50,arp=.055)
    # ---- 4. my name
    s=S['s4a']; g=CUE[('s4a','g1')]+.05; note('celesta',e,'D6',1.6,72); note('glock',e,'D5',1.5,60); note('bass',e,'D2',1.,70); note('organ',e,['D3','A3','D4','F#4'],.62,66); note('organ',g-.52,['A2','G3','C#4','E4'],.42,66); note('organ',g,['D3','F#3','A3','D4'],.9,76); note('pizz',g,['D4','F#4','A4'],.3,82); note('bass',g,'D2',.8,80); note('glock',g+.45,'A5',.8,44); swell('organ',[(e,96),(g+.9,100)])
    s=S['s4b']; b=grid(s,1.52,4); chords=CB[:4]
    for i,(ba,c) in enumerate(chords): note('bass',b[i],ba,1.4,64); pad('strings',b[i],1.56,[P(q)+(12 if j==0 else 0) for j,q in enumerate(c)],58); note('harp',b[i]+.02,[ba]+c,1.4,46,arp=.10)
    mel('violin',b,TB[:4],0,62,.99); mel('flute',b,TB[:4],12,44,.98); swell('strings',[(s-.3,30),(b[1],88),(b[3],108),(b[4],50)]); swell('violin',[(s,50),(b[2],110),(b[4],50)]); swell('flute',[(s,50),(b[2],100),(b[4],40)]); k=syl('s4b','n10')[12]; note('celesta',k,'D6',1.6,62); note('glock',k,'D6',1.2,44)
    s=S['s4c']; T=syl('s4c','n11'); note('celesta',T[0]+.05,'E5',1.6,60); note('harp',T[0]+.05,['E3','B3','D4','G4'],2.2,44,arp=.09); k=T[8]; note('celesta',k+.05,'F#5',1.8,62); note('harp',k+.05,['F#2','D3','A3','F#4'],2.2,46,arp=.09); pad('slow',T[0],k-T[0],['E3','G3','B3'],42); pad('slow',k,S['s4d']+.7-k,['F#3','A3','D4'],44); swell('slow',[(s,10),(k,66),(S['s4d']+.7,54)]); [note('celesta',s+q,p,1.,26) for q,p in ((1.9,'B5'),(4.15,'A5'),(4.5,'D6'))]
    s=S['s4d']; T=syl('s4d','n12'); k=T[3]; note('celesta',k+.03,'A5',2.,62); note('harp',k+.03,['G2','D3','B3','D4','A4'],2.4,46,arp=.08); m=T[5]; e2=S['s4e']; c=[k+.05,m,m+.72,m+1.15,e2+.35]
    for a,z,p in zip(c[:-1],c[1:],('A3','F#3','E3','D3')): note('cello',a,p,(z-a)*1.0,74)
    pad('slow',k,m-k,['G3','B3','D4'],46); pad('slow',m,.72,['F#3','A3','C#4'],46); pad('slow',m+.72,.43,['E3','G3','B3'],46); pad('slow',m+1.15,1.3,['D3','F#3','A3'],46); note('bass',m+1.15,'D2',1.2,50); swell('cello',[(k,50),(m,104),(c[3],92),(c[4],30)]); swell('slow',[(k,60),(m,84),(c[4],14)])
    s=S['s4e']; T=syl('s4e','w2'); [note('koto',s+.62+i*.2,p,.6,34) for i,p in enumerate(('A4','D4','F#4'))]
    for t,p,c in zip(T,('D','F#','A'),(['D3','A3'],['D3','A3','F#4'],['D3','A3','F#4','A4'])): note('piano',t,p+'4',2.,58); note('celesta',t,p+'5',1.8,60); note('harp',t+.02,c,1.0,46,arp=.05)
    pad('strings',T[2],1.1,['D4','F#4','A4'],50); n=CUE[('s4e','n13')]; b=[n-.1,n+1.10,n+2.30,n+3.45]; swell('strings',[(T[2],20),(n,72),(b[2],104),(b[3],66),(b[3]+.9,8)])
    for i,(ba,c) in enumerate(CH[9:12]): note('bass',b[i],ba,1.,54); pad('strings',b[i],b[i+1]-b[i]+.04,[P(q)+(12 if j==0 else 0) for j,q in enumerate(c)],56); note('piano',b[i],[ba]+c,1.1,42,arp=.05)
    mel('violin',b,TH[9:12],0,64,.99); swell('violin',[(b[0],70),(b[1],110),(b[3],60)]); pad('strings',b[3],1.1,['D4','F#4','A4'],46); note('celesta',S['s4e']+8.65,'A5',.8,46); note('celesta',S['s4e']+8.92,'D6',1.2,48)
    T=syl('s4f','w3'); note('celesta',T[0]+.05,'E5',1.6,60); note('harp',T[0]+.05,['A2','E3','G3'],1.6,34,arp=.05); note('celesta',T[1]+.05,'D5',2.2,64); note('harp',T[1]+.05,['D3','A3','D4','F#4'],2.4,46,arp=.06); [note('pizz',T[2]+q,['F#4','A4'],.2,36) for q in (.62,.95)]
    s=S['s4g']; b=grid(s,1.3,4); b[4]=s+5.62; C=[('G2',['G3','B3','D4']),('F#2',['F#3','A3','D4']),('E2',['G3','B3','D4']),('A2',['G3','A3','C#4'])]
    for i,(ba,c) in enumerate(C):
        LB=b[i+1]-b[i]; note('bass',b[i],ba,1.2,56); pad('strings',b[i],LB+.04,c[1:]+[P(c[0])+12],50); run=[P(ba)+12]+[P(q) for q in c]+[P(q)+12 for q in c]
        for k in range(8): note('harp',b[i]+k*LB/8,run[k%len(run)],.6,42)
    mel('flute',b,TH[4:8],12,56,.98); mel('piano',b,TH[4:8],0,48); swell('strings',[(s,50),(b[2],96),(b[4],36),(b[4]+.5,4)]); swell('flute',[(s,70),(b[2],108),(b[4],40)])
    # ---- 5. the letter
    s=S['s5a']; note('piano',s+.35,'A4',2.6,46); note('piano',s+.35,['D2','A2','F#3'],3.0,34,arp=.05); note('piano',s+1.30,'F#4',1.2,42); note('piano',s+1.85,'E4',2.,40); note('piano',s+4.55,'D4',2.,36); note('piano',s+4.55,['B2','F#3'],2.,30,arp=.04)
    T=syl('s5a','w4')[3:]; notes=['A4','F#4','E4','D4','E4','F#4','B4','G4','F#4','E4','E4','F#4','G4','A4','B4','A4','F#4']
    for i,(t,p) in enumerate(zip(T,notes)): dd=min(1.2,(T[i+1]-t+.05) if i+1<len(T) else 1.6); note('celesta',t+.02,P(p)+12,dd,38,h=.003); note('piano',t+.02,p,dd,34,h=.003)
    for k,c in ((0,['D2','A2','F#3']),(3,['B1','F#2','D3']),(6,['G2','D3','B3']),(8,['F#2','D3','A3']),(10,['E2','B2','G3']),(14,['A1','G2','C#3']),(16,['D2','A2','F#3'])): note('piano',T[k],c,2.2,34,arp=.03)
    pad('slow',T[6],T[10]-T[6],['G3','B3','D4'],34); pad('slow',T[10],T[16]-T[10],['E3','G3','B3'],34); pad('slow',T[16],2.0,['D3','F#3','A3'],34); swell('slow',[(T[6],4),(T[10],52),(T[16],56),(T[16]+2,3)])
    s=S['s5c']; b=grid(s+.25,1.38,3); acc(b,[('G2',['G3','B3','D4']),('F#2',['F#3','A3','D4']),('A2',['G3','A3','C#4'])],v1=62,v2=38); note('cello',b[0],'G2',1.3,46); note('cello',b[1],'F#2',1.3,46); note('cello',b[2],'A2',1.2,46); mel('celesta',b,[[('B4',0,2),('A4',2,1)],[('F#4',0,3)],[('G4',0,1),('F#4',1,1),('E4',2,1)]],12,30)
    s=S['s5d']; e3=S['s5e']+.38; b=[s+.55,s+2.25,s+3.85,s+5.35,s+6.25]      # after 'only pretended to be deaf' nothing is heard for more than a second
    for i,(ba,c) in enumerate(CB[:3]+[('A2',['G3','A3','C#4'])]): pad('slow',b[i],b[i+1]-b[i]+.05,c,46); note('piano',b[i],[ba]+c[:2],1.5,36,arp=.05)
    mel('cello',b,[[('D4',0,2),('B3',2,1)],[('C#4',0,2),('A3',2,1)],[('A3',0,2),('C#4',2,1)]],0,78,1.); swell('cello',[(b[0],56),(b[1],108),(b[2],112),(b[3],70),(b[3]+.6,10)]); swell('slow',[(b[0],24),(b[2],78),(b[3],60),(s+6.05,8),(s+6.3,1)])
    b=grid(e3,1.3,2)+[S['s5f']+.02]; acc(b,CH[:3],v1=72,v2=46); mel('violin',b,TH[:3],12,56,.99); mel('clar',b,TH[:3],0,58); pad('strings',b[0],1.32,['F#4','A4','D5'],44); pad('strings',b[1],1.32,['E4','A4','C#5'],44); pad('strings',b[2],.90,['F#4','B4','D5'],44); swell('strings',[(b[0],60),(b[2],92),(b[3],60)]); swell('violin',[(b[0],70),(b[2],104),(b[3],70)])
    s=S['s5f']; T=syl('s5f','h1'); pad('strings',s+2.0,T[0]-s-2.1,['A4','D5'],36); swell('strings',[(s+1.7,8),(s+2.6,64),(T[0]-.2,30)])      # the waltz has stopped with the cut: first only their steps, his two and her two; note('violin',s+2.15,'D5',.62,48); note('violin',s+2.75,'C#5',.4,46); note('violin',s+3.1,'B4',.55,44); swell('violin',[(s+2.1,40),(s+2.8,90),(T[0]-.05,30)])
    Q=[('G2',['B3','D4','A4']),('F#2',['A3','C#4','F#4']),('E2',['G3','B3','E4']),('D2',['F#3','A3','D4'])]; hit4(T,sts=('celesta','pizz')); Tn=T+[T[3]+1.0]
    for i,(ba,c) in enumerate(Q): note('bass',T[i],ba,.8,76); pad('strings',T[i],Tn[i+1]-T[i],[P(c[0]),P(c[1]),P(c[2]),P(c[2])+12],62); note('harp',T[i]+.01,[ba]+c,Tn[i+1]-T[i]-.12,52,arp=.025)
    swell('strings',[(T[0]-.05,84),(T[2],100),(T[3]+.1,112),(T[3]+1.1,30)])
    T=syl('s5g','h2'); b=[T[0]-1.3,T[0],T[0]+1.3]; acc(b[:2],[CH[3]],v1=64,v2=46); mel('clar',b[:2],[TH[3]],0,58); note('pizz',T[0],['G3','D4','G4'],.3,90); note('pizz',T[1],['G3','B3','G4','B4'],.3,96); note('bass',T[0],'G1',.5,84); note('glock',T[1],'B5',.8,54); note('violin',T[1]+.02,'B5',.9,50); swell('violin',[(T[1],96),(T[1]+.9,30)])
    t=syl('s5h','h4'); b=[t[0]-1.3,t[0]]; acc(b,[CH[7]],v1=62,v2=44); mel('clar',b,[TH[7]],0,56); note('pizz',t[0],['A3','E4','G4','C#5'],.25,88); note('bass',t[0],'A1',.4,82); note('pizz',t[4],['A3','E4','A4'],.25,94); note('harp',t[4]+.35,['A3','C#4','E4','G4'],.8,38,arp=.05)
    s=S['s5i']
    for i,p in enumerate(('D2','A2','D2')): note('pizzL',s+.02+i*.43,p,.3,70); note('bassoon',s+.02+i*.43,p,.18,42)
    note('celesta',s+1.46,'A5',.4,46); note('pizz',s+1.46,'A5',.15,34)      # his wink, where the fourth step was the first time: he does it on purpose
    k=s+1.75; note('bass',k,['D1','D2'],.16,84); note('drum',k,[36],.2,66); note('wood',k,60,.15,78)
    e4=S['s5j']; b=[s+3.45,s+4.95,e4+.35,e4+2.35,e4+4.70,e4+6.35]
    for i,(ba,c) in enumerate(CH[8:12]):
        v=60 if i<2 else 46; note('piano',b[i],[ba]+c,1.4 if i<3 else 1.0,v-14,arp=.05); pad('strings',b[i],b[i+1]-b[i]+.04,[P(q)+(12 if j==0 else 0) for j,q in enumerate(c)],v-2)
        if i<2: note('bass',b[i],ba,1.2,v); [note('pizz',b[i]+(b[i+1]-b[i])*q/3,c,.2,36) for q in (1,2)]
    mel('violin',b[:3],TH[8:10],0,66,.99); mel('celesta',b[:3],TH[8:10],12,42); mel('piano',b[2:4],TH[10:11],0,46); note('piano',b[3],'G4',1.0,46); swell('strings',[(b[0],50),(b[1],108),(b[2],84),(e4+3.05,56),(e4+3.45,8),(e4+3.85,8),(e4+4.30,34),(b[4],26),(b[4]+.6,3)])      # the tear is heard alone; swell('violin',[(b[0],80),(b[1],116),(b[2],40)])
    note('piano',b[4],'A4',2.,42); note('piano',b[4],['A2','F#3'],2.4,32,arp=.05); note('piano',e4+5.50,'F#4',1.4,38); note('piano',e4+6.35,'E4',3.,40); note('piano',e4+6.35,['A2','G3','D4'],3.,30,arp=.05)
    # ---- 6. out loud
    # the first morning: only her steps in the snow and the last chord of the letter. His ONE sounds when she touches the place his forehead has polished, the melody comes with her smile
    s=S['s6a']; b=grid(s+3.94,1.53,2); note('bass',s+3.66,'D2',2.4,58); note('cello',s+3.66,'D2',2.2,50)
    pad('strings',b[0],1.57,['D5'],26); c=CH[7][1]; pad('strings',b[1],1.57,[P(c[1])+12,P(c[2])+12],36); [note('harp',b[1]+1.53/3*k,c,.6,38) for k in (1,2)]      # one bar for her hand on the worn beam: one held note, hardly there
    mel('flute',b[1:],TH[7:8],12,52,.98); mel('celesta',b[1:],TH[7:8],12,36); swell('strings',[(b[0]-.1,4),(b[0]+.9,40),(b[1]+.2,70),(b[2],78),(b[2]+.3,8)]); swell('flute',[(b[1],66),(b[1]+.8,100),(b[2],60)])
    s=S['s6b']; b=grid(s+.2,1.45,3); acc(b,[('B2',['F#3','B3','D4']),('F#2',['F#3','A#3','E4']),('B2',['F#3','B3','D4'])],one=None,v2=36); mel('clar',b,[[('F#4',0,3)],[('D4',0,2),('C#4',2,1)],[('B3',0,3)]],0,44)
    T=syl('s6c','w5'); G=syl('s6d','w6'); [(note('celesta',T[0]-q,p,l_,34),note('harp',T[0]-q,P(p)-12,l_,24)) for q,p,l_ in ((2.75,'A5',1.1),(2.25,'F#5',1.1),(1.75,'E5',.5))]; hit4(T,v=96,sts=('celesta','pizz','glock')); Tn=T+[T[3]+1.15]
    for i,(ba,c) in enumerate(Q): note('bass',T[i],[ba,P(ba)-12] if P(ba)>40 else ba,1.,92); pad('strings',T[i],Tn[i+1]-T[i],[P(c[0]),P(c[1]),P(c[2]),P(c[2])+12],84); note('harp',T[i]+.01,[ba]+c+[P(q)+12 for q in c],Tn[i+1]-T[i]-.14,66,arp=.018); note('organ',T[i],[P(c[0]),P(c[1]),P(c[2])],Tn[i+1]-T[i]-.06,70); note('cello',T[i],ba,Tn[i+1]-T[i],84)
    note('drum',T[3],[36,49],1.5,70); note('violin',T[0],'A5',T[1]-T[0],78); note('violin',T[1],'F#5',T[2]-T[1],80); note('violin',T[2],'E5',T[3]-T[2],84); note('violin',T[3],'D5',1.1,88); swell('strings',[(T[0]-.02,92),(T[2],106),(T[3]+.05,122),(Tn[4],100)]); swell('violin',[(T[0],100),(T[3],122),(Tn[4],100)]); swell('organ',[(T[0],90),(T[3],110)]); swell('cello',[(T[0],100),(T[3],118),(Tn[4],80)])
    k=[G[2],G[7],G[12]]; b=[T[3],(T[3]+k[0])/2,k[0],(k[0]+k[1])/2,k[1],(k[1]+k[2])/2,k[2],S['s6e']+.35]; acc(b,CH[:7],v1=86,v2=60); mel('violin',b[1:],TH[1:7],12,70,.99); mel('clar',b[1:],TH[1:7],0,66); mel('celesta',b[1:],TH[1:7],12,48); swell('violin',[(Tn[4],100),(b[4],112),(b[7],50)])
    for i,(ba,c) in enumerate(CH[1:7]): pad('strings',b[i+1],b[i+2]-b[i+1]+.03,[P(c[1]),P(c[2]),P(c[0])+12],56)
    swell('strings',[(b[1],96),(b[4],104),(b[6],92),(b[7]+.2,8)]); [(note('glock',q,p,.8,60),note('drum',q,[42],.1,40)) for q,p in zip(k,('B5','D6','A5'))]
    s=S['s6e']; note('harp',s+.40,['D3','A3','D4','F#4'],1.6,36,arp=.06); note('celesta',s+.9,'A5',1.,32); t=CUE[('s6e','w7')]+L['w7']['dur']; note('bass',t+.02,'D2',.4,74); [note('pizz',t+.02+.26*q,['F#3','A3','D4'],.18,60-6*q) for q in (1,2)]
    s=S['s6f']; b=[s+.60,s+2.15,s+3.70,s+5.25,s+7.10]
    for i,(ba,c) in enumerate(CH[8:12]): note('bass',b[i],ba,1.3,56); note('piano',b[i],[ba]+c,b[i+1]-b[i]-.22,42,arp=.05); [note('piano',b[i]+(b[i+1]-b[i])*q/3,c,.28,30) for q in (1,2)]; pad('strings',b[i],b[i+1]-b[i]+.02,[P(q)+(12 if j==0 and i<3 else 0) for j,q in enumerate(c)],48)
    mel('cello',b,TH[8:12],0,66,.99); mel('piano',b,TH[8:12],12,40); swell('strings',[(b[0],40),(b[1],84),(b[3],70),(b[4]+.3,6)]); swell('cello',[(b[0],70),(b[1],108),(b[3],84),(b[4],30)])
    s=S['s6g']; q=[s+.55,s+1.15,s+1.6,s+2.05]; hit4(q,6,52,sts=('celesta',)); note('harp',q[3]+.02,['D3','A3','D4','F#4','A4'],2.,48,arp=.05); pad('slow',q[0],q[3]-q[0],['G3','B3','A4'],36); pad('slow',q[3],1.4,['D3','A3','F#4'],38); swell('slow',[(q[0],10),(q[2],62),(q[3]+.6,66),(q[3]+1.5,4)])
    T=syl('s6h','w8'); 
    for t,p in zip(T,('D4','E4','F#4','G4','A4','D5')): note('pizz',t,[p],.25,70); note('wood',t,72,.1,34)
    note('pizz',T[4],['A3','C#4'],.25,74); note('bass',T[4],'A1',.3,82); note('pizz',T[5],['D3','F#3','A3'],.3,82); note('bass',T[5],'D2',1.2,90); note('harp',T[5]+.04,['D3','A3','D4','F#4','A4','D5'],1.6,54,arp=.03); note('glock',T[5]+.25,'D6',1.,44); hq=T[5]+.62; note('celesta',hq,['A5','D6'],1.6,46); note('harp',hq+.02,['D4','F#4','A4','D5'],1.5,38,arp=.06); note('bass',hq,'D2',1.6,56); pad('slow',T[5]+.05,3.3,['D3','A3','F#4'],40); swell('slow',[(T[5],8),(hq+.2,62),(S['s6h']+3.6,40),(S['s6h']+4.7,2)])
    s=S['s6i']; t=CUE[('s6i','w9')]+L['w9']['dur']; b=list(np.linspace(s+.40,t+.02,5)); acc(b,CH[4:8],v1=54,v2=36); mel('clar',b,TH[4:8],0,42); note('bass',t+.02,'D2',.5,88); note('pizz',t+.30,['F#3','A3','D4'],.2,66); note('pizz',t+.58,['F#3','A3','D4','F#4'],.25,72); note('celesta',t+.58,'D6',1.2,48); note('harp',t+.58,['D3','A3','D4'],1.4,44,arp=.02)
# ------------------------------------------------------------------ playing it
def vlq(n):
    o=[n&127]; n>>=7
    while n: o.append((n&127)|128); n>>=7
    return bytes(o[::-1])
def midi(path,st):
    prog=ST[st][0]; ch=9 if prog<0 else 0; E=[(0.,0,bytes([0xB0|ch,7,110])),(0.,0,bytes([0xB0|ch,11,100 if not CC[st] else 60]))]
    if prog>=0: E.append((0.,0,bytes([0xC0,prog])))
    for t,c,v in CC[st]: E.append((t,1,bytes([0xB0|ch,c,int(np.clip(v,0,127))])))
    for t,d,p,v in EV[st]: E.append((t,3,bytes([0x90|ch,p,v]))); E.append((t+d,2,bytes([0x80|ch,p,0])))
    E.sort(key=lambda e:(e[0],e[1])); last=0; o=b'\x00\xff\x51\x03'+(1000000).to_bytes(3,'big')
    for t,_,m in E: k=int(round(t*1000)); o+=vlq(max(0,k-last))+m; last=max(last,k)
    o+=vlq(4000)+b'\xff\x2f\x00'; open(path,'wb').write(b'MThd'+struct.pack('>IHHH',6,0,1,1000)+b'MTrk'+struct.pack('>I',len(o))+o)
def play(st):
    m,w=f'{B}/{st}.mid',f'{B}/{st}.wav'; midi(m,st); subprocess.run(['fluidsynth','-ni','-q','-o','synth.dynamic-sample-loading=1','-R','0','-C','0','-g','.6','-r',str(SR),'-O','float','-F',w,SF,m],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); x,_=sf.read(w,dtype='float32'); n=int((END+4)*SR); y=np.zeros((n,2),np.float32); k=min(n,len(x)); y[:k]=x[:k]; return st,y
def room_ir(rt=2.1,pre=.018,seed=5):
    """a small wooden hall: early reflections and a tail that gets darker"""
    from scipy.signal import butter,sosfilt
    r=np.random.default_rng(seed); n=int(rt*1.25*SR); t=np.arange(n)/SR; out=np.zeros((n+int(pre*SR),2),np.float32)
    for c in range(2):
        y=np.zeros(n)
        for lo,hi,k in ((80,400,1.05),(400,1600,1.0),(1600,4500,.72),(4500,11000,.42)): y+=sosfilt(butter(2,[lo,hi],'bp',fs=SR,output='sos'),r.standard_normal(n))*np.exp(-6.9*t/(rt*k))*{80:.9,400:1.,1600:.75,4500:.4}[lo]
        y*=np.minimum(1,t/.012); out[int(pre*SR):,c]=y
        for q in range(9): d=int((.006+.045*r.random())*SR); out[d,c]+=float(r.choice([-1,1])*(.9-.07*q)*6)
    return out/np.sqrt((out**2).sum(0)).mean()
def mixdown(stems):
    from scipy.signal import oaconvolve,butter,sosfilt
    dry=np.zeros((int((END+4)*SR),2),np.float32); wet=np.zeros_like(dry)
    for st,x in stems.items():
        _,g,pan,rev,lp,hp=ST[st]; x=x*10**(g/20)
        x=x.astype(np.float32); 
        if lp: x=sosfilt(butter(2,lp,'lp',fs=SR,output='sos').astype(np.float32),x,axis=0)
        if hp: x=sosfilt(butter(1,hp,'hp',fs=SR,output='sos').astype(np.float32),x,axis=0)
        a=(pan+1)*np.pi/4; m=x.mean(1,keepdims=True); x=.45*x*np.array([np.cos(a),np.sin(a)])*1.414+.55*m*np.array([np.cos(a),np.sin(a)])*1.414; dry+=x.astype(np.float32); wet+=(x*rev).astype(np.float32)
    ir=room_ir(); w=np.stack([oaconvolve(wet[:,c],ir[:,c].astype(np.float32))[:len(dry)] for c in range(2)],1); return (dry+w*.9).astype(np.float32)
def build(path=None):
    EV.clear(); CC.clear(); compose()
    with ThreadPoolExecutor(3) as ex: stems=dict(ex.map(play,[s for s in ST if EV[s]]))
    y=mixdown(stems); path=path or f'{B}/music.wav'; sf.write(path,y,SR,subtype='FLOAT'); return y,stems
if __name__=='__main__':
    y,stems=build(); db=lambda v:20*np.log10(np.sqrt((v**2).mean())+1e-9)
    print('peak',abs(y).max()); print('stem levels',{k:round(db(v),1) for k,v in stems.items()})
    for n,d,_ in timeline.TL: a=int(S[n]*SR); b=int((S[n]+d)*SR); print(n,round(db(y[a:b]),1),end='  ')
    print()
