"""score.py - the music, composed for this picture.   python score.py -> build/sound/score.wav (59.6 s, wide, not yet in the room; mix.py puts it into the film and writes audio/music.wav)
One tune of one phrase, on the rhythm of the words "bae-ga sa-----n-eu-ro": two steps, a long note, two steps back. Every time it comes one step higher on the five-note scale (D E F# A B, the scale of the songs of Gyeonggi):
    A B E- D B | B D F#- E D | D E A- F# E | E F# B- A F# | F# A ...      the boat goes up the mountain step by step. At 46.0 everybody turns round, and the summit (D) is missing. In the last second the strings take a breath for it.
At 52.0 the key lets the tune go on where it was stopped (A, over the sixth degree). At 53.33 five lights climb from boat to boat, five quick notes climb with them, and at 54.0, on the word "jeong-sang" (summit, and: all right), there is the high D at last, over the warm chord of the fourth degree; then down the scale, home at 56.0, on the next dip of the oar.
60 beats a minute in twelve-eight, the time of boat songs: one wave of the piano = one stroke of the oar = 2 s. The long notes lie on the cuts (29, 33, 37, 41).
Sound: felt piano (samples played softly + strings, felt and wood computed here), string orchestra (sampled sections + 49 computed players, each with a hand, a vibrato and a chair of his own), horns, a silk string that is pressed and shakes, a skin drum; a hall computed from its walls."""
import os,sys,struct,subprocess,hashlib; import numpy as np,soundfile as sf; from numba import njit; from scipy.signal import butter,sosfilt,sosfiltfilt,oaconvolve,firwin2
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); B=ROOT+'/build/sound'; os.makedirs(B,exist_ok=True); SR=48000; TOTAL=59.6; T0=27.5; N=int(round((TOTAL-T0+2.)*SR))      # everything is computed from T0 on
SF='/usr/share/sounds/sf3/MuseScore_General_Full.sf3'; S3=1/3; db=lambda v:10**(v/20)
def P(n):
    """name of a note -> number: D3=50"""
    a={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}[n[0]]; k=1; 
    while n[k] in '#b': a+=1 if n[k]=='#' else -1; k+=1
    return a+12*(int(n[k:])+1)
def bp(x,lo=None,hi=None,o=2):
    if lo: x=sosfilt(butter(o,lo,'hp',fs=SR,output='sos'),x,axis=0)
    if hi: x=sosfilt(butter(o,hi,'lp',fs=SR,output='sos'),x,axis=0)
    return x
def eq(x,*pts):
    """linear phase equaliser: (Hz, dB),..."""
    f,g=zip(*pts); q=np.r_[0,np.geomspace(20,SR/2,200)]; h=firwin2(4095,q/(SR/2),10**(np.interp(np.log2(np.maximum(q,1)),np.log2(f),g)/20)); y=oaconvolve(np.concatenate([x,np.zeros((2047,)+x.shape[1:],x.dtype)]),h[:,None] if x.ndim==2 else h,axes=0)[2047:2047+len(x)]; return y.astype(np.float32)
# ================= the composition =================
TUNE=[(28.,.667,'A4'),(28.667,.333,'B4'),(29.,1.667,'E5'),(30.667,.333,'D5'),(31.,1.,'B4'),  (32.,.667,'B4'),(32.667,.333,'D5'),(33.,1.667,'F#5'),(34.667,.333,'E5'),(35.,1.,'D5'),
      (36.,.667,'D5'),(36.667,.333,'E5'),(37.,1.667,'A5'),(38.667,.333,'F#5'),(39.,1.,'E5'),  (40.,.667,'E5'),(40.667,.333,'F#5'),(41.,1.667,'B5'),(42.667,.333,'A5'),(43.,1.,'F#5'),
      (44.,1.,'F#5'),(45.,1.,'A5'),  (52.,1.333,'A5'),(53.333,.167,'E5'),(53.5,.167,'F#5'),(53.667,.167,'A5'),(53.833,.167,'B5'),(54.,1.,'D6'),(55.,.333,'B5'),(55.333,.333,'A5'),(55.667,.333,'E5'),(56.,3.1,'D5')]
STOP=46.
# from, to, wave of the left hand (six notes for one stroke)
WAVE=[(28.,'D3 - A3 - D4 A3'),(30.,'D3 A3 D4 E4 D4 A3'),(32.,'G2 D3 B3 D4 B3 D3'),(34.,'A2 E3 A3 D4 A3 E3'),(36.,'D3 A3 D4 F#4 D4 A3'),(38.,'B2 F#3 A3 D4 A3 F#3'),(40.,'G2 D3 B3 D4 B3 D3'),(42.,'F#2 D3 A3 D4 A3 D3'),(44.,'E2 B2 G3 - D4 -'),(45.,'A2 E3 -'),
      (52.,'B2 F#3 A3 D4 A3 F#3'),(54.,'G2 D3 B3'),(55.,'A2 E3 A3')]
CUES=(33.,36.4,52.)
# the strings: lines of (start, end, note). v1 v2 violins, va violas, vc celli, cb basses, ho horns
LINES=dict(
 v1=[(33.,34.667,'F#5'),(34.667,35.,'E5'),(35.,36.,'D5'),(36.,36.667,'D5'),(36.667,37.,'E5'),(37.,38.667,'A5'),(38.667,39.,'F#5'),(39.,40.,'E5'),(40.,40.667,'E5'),(40.667,41.,'F#5'),(41.,42.667,'B5'),(42.667,43.,'A5'),(43.,44.1,'F#5'),(45.,46.3,'A5'),
     (52.,53.667,'A5'),(53.667,54.,'B5'),(54.,55.,'D6'),(55.,55.333,'B5'),(55.333,55.667,'A5'),(55.667,56.,'E5'),(56.,59.2,'D5')],
 v2=[(33.,34.,'B4'),(34.,36.,'A4'),(36.,36.667,'D4'),(36.667,37.,'E4'),(37.,38.667,'A4'),(38.667,39.,'F#4'),(39.,40.,'E4'),(40.,40.667,'E4'),(40.667,41.,'F#4'),(41.,42.667,'B4'),(42.667,43.,'A4'),(43.,44.1,'F#4'),(45.,46.3,'D5'),
     (52.,53.667,'A4'),(53.667,54.,'B4'),(54.,55.,'D5'),(55.,55.333,'B4'),(55.333,55.667,'A4'),(55.667,56.,'E4'),(56.,59.2,'F#4')],
 v3=[(37.,38.,'D5'),(38.,40.,'D5'),(40.,42.,'D5'),(42.,43.6,'D5'),(52.,54.,'D5'),(54.,55.,'F#5'),(55.,56.,'D5'),(56.,59.2,'A4')],
 v4=[(37.,38.667,'A6'),(38.667,39.,'F#6'),(39.,40.667,'E6'),(40.667,41.,'F#6'),(41.,42.667,'B6'),(42.667,43.3,'A6'),(52.,53.667,'A6'),(53.667,54.,'B6'),(54.,55.,'D7'),(55.,55.333,'B6'),(55.333,56.,'A6'),(56.,58.4,'A6')],
 va=[(33.,34.,'D4'),(34.,35.,'D4'),(35.,36.,'E4'),(36.,37.,'F#4'),(37.,38.,'F#4'),(38.,39.,'A4'),(39.,40.,'F#4'),(40.,42.,'D4'),(42.,43.,'D4'),(43.,44.1,'A3'),(45.,46.3,'E4'),(52.,53.,'D4'),(53.,54.,'F#4'),(54.,54.5,'B4'),(54.5,55.,'A4'),(55.,55.5,'G4'),(55.5,56.,'E4'),(56.,59.2,'D4')],
 vc=[(33.,34.,'D3'),(34.,35.,'E3'),(35.,36.,'A3'),(36.,37.,'D3'),(37.,37.667,'D3'),(37.667,38.,'A3'),(38.,39.,'B3'),(39.,40.,'A3'),(40.,41.,'G3'),(41.,42.,'B3'),(42.,43.,'A3'),(43.,43.8,'D3'),(45.,46.3,'A3'),(52.,53.,'B2'),(53.,54.,'F#3'),(54.,54.5,'D3'),(54.5,55.,'G3'),(55.,55.5,'E3'),(55.5,56.,'A3'),(56.,59.2,'A3')],
 cb=[(33.,34.,'G2'),(34.,36.,'A2'),(36.,38.,'D2'),(38.,40.,'B1'),(40.,42.,'G1'),(42.,43.6,'F#1'),(52.,54.,'B1'),(54.,55.,'G1'),(55.,56.,'A1'),(56.,59.2,'D2')],
 ho=[(36.,37.,'A3'),(37.,38.,'D4'),(38.,39.,'F#4'),(39.,40.,'D4'),(40.,41.,'B3'),(41.,42.,'D4'),(42.,43.2,'A3'),(52.,54.,'A3'),(54.,55.,'D4'),(55.,56.,'A3'),(56.,58.8,'A3')])
# how loud a section is bowed (time, 0..1)
DYN=dict(
 v1=[(32.8,0.),(33.,.12),(33.6,.34),(34.6,.40),(35.6,.34),(36.2,.38),(36.7,.60),(37.,.86),(38.2,.92),(39.,.78),(40.,.74),(41.,.86),(42.4,.74),(43.,.46),(44.,.12),(44.1,0),(44.99,0),(45.2,.10),(46.,.46),(46.3,.46),(46.31,0),(51.99,0),(52.,.42),(52.35,.62),(52.8,.48),(53.3,.50),(53.8,.80),(54.,.96),(54.4,1.),(55.,.86),(55.5,.80),(56.,.86),(56.7,.46),(57.8,.17),(59.1,.0)],
 lo=[(32.8,0.),(33.,.16),(33.8,.42),(35.4,.38),(36.2,.42),(36.7,.62),(37.,.88),(38.4,.86),(40.,.74),(41.,.80),(42.4,.62),(43.2,.28),(44.,.05),(44.1,0),(44.99,0),(45.2,.10),(46.,.42),(46.3,.42),(46.31,0),(51.99,0),(52.,.46),(52.35,.60),(52.8,.48),(53.3,.50),(53.8,.78),(54.,.94),(54.4,.96),(55.,.86),(55.5,.80),(56.,.86),(56.7,.46),(57.9,.17),(59.2,.0)])
# ================= the players =================
def table():
    """one period of a bowed string (saw with the comb of the bowing point), one table per octave without aliasing"""
    K=2048; r=np.random.default_rng(3); o=[]; ph=r.uniform(-.5,.5,1024)
    for k in range(11):
        n=max(1,int(16000/(27.5*2**k))); n=min(n,1000); q=np.arange(1,n+1); a=1/q*(1-.45*np.cos(2*np.pi*q*.11)); S=np.zeros(K//2+1,complex); S[1:n+1]=-1j*a*np.exp(1j*ph[:n]*np.minimum(1,q/12)); y=np.fft.irfft(S,K)*K/2; o.append(np.append(y,y[0]))
    return np.array(o,np.float32)
@njit(fastmath=True,cache=True)
def bow(out,tab,cents,amp,vib,dr,wob,gl,gr,dl,dl2,rate,depth,ph,det,off,sr):
    """one player: cents(t), amp(t), vibrato grade(t) at 1 kHz; own drift and wobble"""
    n=out.shape[0]; K=tab.shape[1]-1; m=len(cents)-1; phase=ph; vp=ph*7.; h=sr//1000
    for i in range(n):
        u=(i-off)/h
        if u<0: u=0.
        j=int(u); 
        if j>=m: j=m-1; u=float(m-1)
        w=u-j; a=amp[j]*(1-w)+amp[j+1]*w; vp+=2*np.pi*rate*(1+.12*wob[j])/sr
        c=cents[j]*(1-w)+cents[j+1]*w+det+dr[j]*(1-w)+dr[j+1]*w+vib[j]*depth*(1+.35*wob[j])*np.sin(vp); f=8.1757989*2.**(c/1200.); phase+=f/sr
        if phase>=1.: phase-=1.
        if a<1e-6: continue
        o=np.log2(max(f,27.5)/27.5); k=int(o); 
        if k>9: k=9
        q=phase*K; p=int(q); z=q-p; s=(tab[k+1,p]*(1-z)+tab[k+1,p+1]*z)*a*(1+.10*dr[j]/6.)
        if i+dl<n: out[i+dl,0]+=s*gl
        if i+dl2<n: out[i+dl2,1]+=s*gr
def curve(pts,t): x,y=zip(*pts); return np.interp(t,x,y)
def slow(r,n,tau,sd):
    """slow wandering of a hand (1 kHz)"""
    a=np.exp(-1/(tau*1000)); x=sosfilt(np.array([[1-a,0,0,1,-a,0]]),r.standard_normal(n+3000))[3000:]; return x/x.std()*sd
SEC=dict(v1=(14,'v1',19.,5.9,-.55,.35),v2=(11,'v1',18.,5.7,-.15,.35),v3=(8,'v1',17.,5.8,-.35,.35),v4=(6,'v1',9.,5.6,-.1,.8),va=(9,'lo',15.,5.5,.25,.3),vc=(8,'lo',13.,5.3,.5,.25),cb=(5,'lo',7.,4.9,.62,.2))      # players, dynamics, vibrato in cents, its speed, place left-right, width
BODY=dict(v=[(20,-40),(150,-18),(200,-3),(280,3),(420,1),(520,4),(800,-1),(1100,-3),(1800,-1),(2600,2),(3400,0),(5000,-7),(8000,-17),(12000,-28),(20000,-44)],va=[(20,-40),(110,-14),(140,0),(220,4),(380,2),(480,3),(800,-2),(1500,-3),(2200,0),(3000,-3),(5000,-12),(8000,-23),(20000,-50)],vc=[(20,-30),(55,-6),(100,3),(180,4),(240,1),(420,3),(700,-2),(1400,-5),(2200,-3),(3500,-9),(6000,-20),(20000,-52)],cb=[(20,-20),(38,-2),(62,4),(110,4),(200,1),(400,-2),(800,-7),(1500,-12),(3000,-22),(20000,-60)])
def section(k):
    """a line played by a whole desk of strings; pitch slides between the notes, the hand begins to shake a moment after the start"""
    n,d,vb,rt,pan,wd=SEC[k]; r=np.random.default_rng(sum(map(ord,k))*7); t=T0+np.arange(int((TOTAL-T0+2)*1000)+2)/1000; c=np.full(len(t),float(P(LINES[k][0][2])*100)); v=np.zeros(len(t)); a=curve(DYN[d],t)**1.25; low=k in('vc','cb')
    for (s,e,p),pr in zip(LINES[k],[None]+LINES[k][:-1]):
        i,j=int((s-T0)*1000),int((e-T0)*1000); x=t[i:]-s; leg=pr is not None and abs(pr[1]-s)<.02; q=P(p)*100.; g=(.055 if e-s<.4 else .075)*(1.5 if low else 1); long_=e-s>1.2
        if leg:
            z=P(pr[2])*100.; g=.13 if long_ and k in('v1','v2') and q>z else g; u=np.clip((x+g*.55)/g,0,1); c[i:]=z+(q-z)*u*u*(3-2*u)
            i0=max(0,i-int(g*550)); u=np.clip((t[i0:i]-s+g*.55)/g,0,1); c[i0:i]=z+(q-z)*u*u*(3-2*u)
            if long_ and k in('v1','v2') and q>z: c[i:]+=22*np.exp(-((x-.12)/.07)**2)      # the pressed note goes a hair over and comes back
            a[max(0,i-60):i+90]*=1-(.30 if e-s>.5 else .16)*np.hanning(150)[:len(a[max(0,i-60):i+90])]
        else: c[i:]=q-(35 if k in('v1','v2') and s not in(52.,) else 0)*np.exp(-x/.05); a[max(0,i-400):i]=0; a[i:]*=1-np.exp(-x/(.035 if s>=52 else .16))
        v[i:j]=np.clip((t[i:j]-s-.16)/.45,0,1)*(1 if e-s>.5 else .45)
        if j<len(v): v[j:]=0
    a[t>LINES[k][-1][1]]=0; tab=table(); O=[np.zeros((N,2),np.float32) for _ in range(4)]
    for i in range(n):
        o=O[i%4]
        x=pan+wd*(2*(i+.5)/n-1)*.9+r.normal(0,.04); x=np.clip(x,-1,1); th=(x+1)*np.pi/4; y=slow(r,len(t),.35,4.2 if not low else 3.); w=slow(r,len(t),.25,1.); D=.004*r.random()+.0018*max(0,x); E=.004*r.random()+.0018*max(0,-x)
        bow(o,tab,c,a*r.uniform(.82,1.12)*np.clip(1+slow(r,len(t),.12,.09),.6,1.4),v,y,w,np.cos(th),np.sin(th),int(D*SR),int(E*SR),r.normal(rt,.28),vb*r.uniform(.6,1.25),r.random(),r.normal(0,4.5),int(r.normal(.012,.011)*SR),SR)
    b=BODY['v' if k[0]=='v' and k[1] in'1234' else k]; q=np.geomspace(300,9000,22); o=sum(eq(eq(z,*b),(20,0),(240,0),*zip(q,r.normal(0,3.2,22)),(12000,0),(20000,0)) for z in O); A=np.interp(np.arange(N)/SR+T0,t,a)[:,None]; dk,md,br=(eq(o,(20,0),(500,0),(1000,-5),(2000,-13),(4000,-24),(20000,-50)),eq(o,(20,0),(900,0),(2000,-4),(4000,-10),(8000,-18),(20000,-30)),o)      # soft bowing is dark, strong bowing is bright
    u=np.clip(A*2,0,1); w=np.clip(A*2-1,0,1); y=dk*(1-u)+md*u*(1-w)+br*w; g=np.random.default_rng(5).standard_normal((N,2)); g=bp(g,1200,6500)*A**1.2*.010*np.abs(o).max(); return (y+g).astype(np.float32)/np.sqrt(n)
# ================= the felt piano =================
@njit(fastmath=True,cache=True)
def ring(out,i0,f,a,d1,d2,mix,ph,gl,gr,atk,rel0,rel,sr):
    n=min(out.shape[0]-i0,int(sr*14)); w=2*np.pi*f/sr; c=2*np.cos(w); s1=np.sin(ph-w); s2=np.sin(ph-2*w); k1=np.exp(-6.91/(d1*sr)); k2=np.exp(-6.91/(d2*sr)); e1=mix; e2=1-mix; kr=np.exp(-6.91/(rel*sr)); er=1.; r0=int(rel0*sr); na=int(atk*sr)
    for i in range(n):
        s=c*s1-s2; s2=s1; s1=s; e1*=k1; e2*=k2; g=(e1+e2)*a
        if i<na: g*=.5-.5*np.cos(np.pi*i/na)
        if i>r0: er*=kr; g*=er
        if g<1e-7 and i>na: break
        out[i0+i,0]+=s*g*gl; out[i0+i,1]+=s*g*gr
def felt(notes,seed=2):
    """strings struck by a hammer with felt between: weak overtones, slow start, two strings that beat, wood and cloth of the action. notes: (time, length, number, velocity)"""
    r=np.random.default_rng(seed); o=np.zeros((N,2),np.float32); k=np.zeros((N,2),np.float32)
    for t,d,p,v in notes:
        f0=440*2**((p-69)/12)*2**(r.normal(0,.6)/1200); i=int((t-T0)*SR); Bn=2.2e-4*np.exp((p-36)*.05); fc=(400+v*10)*(f0/262)**.36; T1=np.interp(p,[28,45,57,69,81,93],[14,12,9.5,7.,4.2,2.2]); q=np.arange(1,26); f=q*f0*np.sqrt(1+Bn*q*q); a=np.exp(-(f/fc)**1.15)*(np.abs(np.sin(np.pi*q*.121))/.37)**.7*(v/64)**1.6; x=np.clip((p-62)/40,-.55,.55)
        for h in range(len(q)):
            if f[h]>9000 or a[h]<1e-5: continue
            for s in(-1,1):
                b=x+r.normal(0,.22); th=(np.clip(b,-1,1)+1)*np.pi/4; ring(o,i,f[h]*2**(s*r.uniform(.15,.55)/1200),a[h]*.5*r.uniform(.8,1.2),T1*.36/(1+.20*h),T1/(1+.30*h),.68,r.uniform(0,6.28),np.cos(th)*1.4,np.sin(th)*1.4,.0032+.004*(1-v/90),max(.05,d),.30,SR)
        m=int(.12*SR); z=r.standard_normal((m,2)); e=np.arange(m)/SR; kn=sum(bp(z,c*.8,c*1.25)*np.exp(-e/tt)[:,None]*g for c,tt,g in((105,.030,1.),(170,.024,.8),(290,.016,.5),(620,.008,.25),(1900,.005,.10))); j=i+int(r.normal(.002,.001)*SR); k[j:j+m]+=(kn*(v/60)**.8*.055).astype(np.float32)
        if d>.4: m=int(.09*SR); z=bp(r.standard_normal((m,2)),300,1600)*np.hanning(m)[:,None]*.0035; j=i+int((d+.02)*SR); k[j:j+m]+=z[:max(0,min(m,N-j))].astype(np.float32) if j<N else 0
    return o,k
def press(x,th=-26.,ratio=1.55,at=14.,rel=420.):
    """the engineer's hand on the piano: the hammer comes down, the singing of the strings comes up"""
    e=np.sqrt((x[:len(x)//48*48].reshape(-1,48,2)**2).mean((1,2))+1e-12); o=np.empty(len(e)); q=e[0]; a,b=np.exp(-1/at),np.exp(-1/rel)
    for i,v in enumerate(e): k=a if v>q else b; q=k*q+(1-k)*v; o[i]=q
    g=10**(np.minimum(0,(th-20*np.log10(o+1e-9))*(1-1/ratio))/20); return x*np.interp(np.arange(len(x)),np.arange(len(g))*48+24,g)[:,None].astype(np.float32)
def pianopart():
    """tune and waves with human hands: (time, length, note, velocity)"""
    r=np.random.default_rng(11); o=[]; h=lambda s=.006:r.normal(0,s)
    lift=[w[0] for w in WAVE]+[STOP,56.]
    def pedal(t): return min([q for q in lift if q>t+.05]+[TOTAL+2])
    for t,d,n in TUNE:
        v=np.interp(t,[28,29,31,33,36,37,39,41,43,44,45,52,53.33,53.83,54.,55.,55.667,56.],[46,60,47,62,50,72,62,64,48,46,52,66,52,66,80,60,52,66])+r.normal(0,2)+(3 if d>1 else -4 if d<.4 else 0); t2=t+(.003 if t in(28.,52.,54.,56.) else h(.003 if 53<t<54 else .006)+.006); o.append((t2,max(.3,pedal(t)-t+.12),P(n),v))
        if 37<=t<42 or 52<=t<56.: o.append((t2+.008+abs(h(.004)),max(.3,pedal(t)-t+.12),P(n)-12,v-13))      # octave below in the wide part
    sh=np.array([46,31,36,41,33,29.])
    for t,w in WAVE:
        for i,n in enumerate(w.split()):
            if n=='-': continue
            q=t+i*S3+(.012*np.sin(np.pi*i/3) if i else 0); 
            v=sh[i]*np.interp(t,[28,30,32,36,40,42,44,45,52,54,55],[.92,.96,1.,1.02,1.12,.95,.82,.78,1.0,1.22,1.])+r.normal(0,2); o.append((q+(.002+abs(h(.003)) if i==0 else h()),max(.25,pedal(t)-q+.10),P(n),v))
            if i==0 and (38<=t<43 or t>=52): o.append((q+.006,max(.25,pedal(t)-q+.1),P(n)-12,v-4))
    for i,(n,v) in enumerate((('D2',60),('D3',54),('A3',50),('D4',53),('F#4',56),('A4',54))): o.append((56.+i*.016+h(.002),5.,P(n),v))      # the last chord, slowly opened from below
    o.append((56.+.10,5.,P('D6'),42)); return [(t,d,p,float(np.clip(v,16,86))) for t,d,p,v in o]
# ================= sampled instruments (soft layers under and over the computed ones) =================
def vlq(n):
    o=[n&127]; n>>=7
    while n: o.append((n&127)|128); n>>=7
    return bytes(o[::-1])
def fluid(name,bank,prog,notes,cc=(),bend=(),gain=.4):
    """notes (time, length, number, velocity) played by a sampled instrument -> stereo; kept on disk as long as the notes do not change"""
    E=[(0.,0,bytes([0xB0,0,bank])),(0.,0,bytes([0xB0,32,0])),(0.,1,bytes([0xC0,prog])),(0.,1,bytes([0xB0,7,110])),(0.,1,bytes([0xB0,11,100])),(0.,1,bytes([0xB0,91,0])),(0.,1,bytes([0xB0,93,0]))]
    E+=[(max(.01,t-T0),2,bytes([0xB0,11,int(np.clip(v,0,127))])) for t,v in cc]+[(max(.01,t-T0),2,bytes([0xE0,int(8192+v*8191/2)&127,int(8192+v*8191/2)>>7])) for t,v in bend]      # bend in semitones (range 2)
    nx={}      # the same key again: the older note ends just before
    for i,(t,d,p,v) in reversed(list(enumerate(sorted(notes)))):
        if int(p) in nx: d=min(d,max(.02,nx[int(p)]-t-.012))
        nx[int(p)]=t; E+=[(t-T0,4,bytes([0x90,int(p),int(np.clip(v,1,127))])),(t-T0+d,3,bytes([0x80,int(p),0]))]
    E.sort(key=lambda e:(e[0],e[1])); last=0; o=b'\x00\xff\x51\x03'+(1000000).to_bytes(3,'big')
    for t,_,m in E: k=int(round(max(0,t)*1000)); o+=vlq(max(0,k-last))+m; last=max(last,k)
    o+=vlq(3000)+b'\xff\x2f\x00'; mid=b'MThd'+struct.pack('>IHHH',6,0,1,1000)+b'MTrk'+struct.pack('>I',len(o))+o; k=hashlib.sha1(mid+str((gain,N)).encode()).hexdigest()[:12]; w=f'{B}/f_{name}_{k}.flac'
    if not os.path.exists(w):
        t=f'{B}/f_{os.getpid()}_{name}'; open(t+'.mid','wb').write(mid); subprocess.run(['fluidsynth','-ni','-q','-o','synth.dynamic-sample-loading=1','-o','synth.midi-bank-select=gs','-R','0','-C','0','-g',str(gain),'-r',str(SR),'-O','float','-F',t+'.wav',SF,t+'.mid'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); x=sf.read(t+'.wav',dtype='float32')[0]; os.remove(t+'.wav'); os.remove(t+'.mid'); y=np.zeros((N,2),np.float32); q=min(N,len(x)); y[:q]=x[:q]; sf.write(w,np.clip(y,-1,1),SR,subtype='PCM_24')
    return sf.read(w,dtype='float32')[0]
def desk(k,bank,prog,seed,cents=0.,gain=.4,vel=78):
    """a line of the strings with a sampled section"""
    r=np.random.default_rng(seed); L=LINES[k]; d='v1' if k in('v1','v2','v3','v4') else 'lo'; t=np.arange(T0,TOTAL,.04); cc=[(q,24+100*v**.75) for q,v in zip(t,curve(DYN[d],t))]
    return fluid(f'{k}{bank}_{prog}_{seed}',bank,prog,[(s+(0 if s==52. else abs(r.normal(0,.010))),e-s+(.07 if e<59 else 0),P(p),vel+r.normal(0,3)) for s,e,p in L],cc,[(T0+.02,cents/100)],gain)
# ================= the silk string, the skin drum =================
@njit(fastmath=True,cache=True)
def pluck(ex,per,loss,lp,n):
    """a string: a delay line whose length changes while the hand presses it"""
    L=8192; b=np.zeros(L,np.float32); o=np.zeros(n,np.float32); z=0.; w=0
    for i in range(n):
        d=per[i]-.5; j=int(d); f=d-j; a=b[(w-j)%L]*(1-f)+b[(w-j-1)%L]*f; z=z+lp*(a-z); y=z*loss+(ex[i] if i<len(ex) else 0.); b[w]=y; o[i]=y; w=(w+1)%L
    return o
def silk(t,p,v=1.,d=2.6,start=0.,shake=30.,seed=1):
    """the pitch begins `start` cents beside the note, is pressed into it and shakes slowly and wide"""
    r=np.random.default_rng(seed+int(t*100)); n=int(d*SR); x=np.arange(n)/SR; c=start*np.exp(-(x/.085)**1.6)+shake*np.clip((x-.30)/.35,0,1)*np.exp(-x/1.5)*np.sin(2*np.pi*(4.7*x+.25*np.sin(2*np.pi*.7*x)))*(.8+.2*np.sin(9*x)); f=440*2**((p-69)/12)*2**(c/1200); m=int(SR/f[0]); e=bp(r.standard_normal(m*2),None,2600)[m:]; q=int(m*.17); e=e-np.roll(e,q)*.8; e*=np.hanning(m)**.25; y=pluck(e.astype(np.float32),(SR/f).astype(np.float32),.9965-.0016*(p-60)/12,.46,n); y=eq(y,(20,-30),(90,-8),(180,1),(260,5),(420,2),(520,4),(900,0),(1500,-2),(3000,-8),(6000,-18),(20000,-40)); th=int(.05*SR); y[:th]+=bp(r.standard_normal(th),180,700)*np.exp(-np.arange(th)/SR/.009)*.10; y*=np.minimum(1,np.arange(n)/40)*np.clip((d-x)/.4,0,1); return y/np.abs(y).max()*v
def drum(v=1.,seed=1):
    """a big skin drum touched with a soft beater"""
    n=int(1.6*SR); t=np.arange(n)/SR; r=np.random.default_rng(seed); f=50+26*np.exp(-t/.045); y=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/.34)+.35*np.sin(2*np.pi*np.cumsum(f*1.59)/SR+.4)*np.exp(-t/.16)+.12*np.sin(2*np.pi*np.cumsum(f*2.3)/SR)*np.exp(-t/.10); y+=bp(r.standard_normal(n),90,480)*np.exp(-t/.030)*.35; return y*np.minimum(1,t/.004)*v
# ================= the hall =================
def hall(src,rt=2.5,size=(24.,38.,15.),ear=(12.,13.,3.2),seed=1,wet_only=True):
    """what two ears 13 m in front of the stage hear of a chair at src=(x, y): first echoes from the walls (mirror images), then a cloud of echoes that loses its brightness"""
    r=np.random.default_rng(seed); n=int(rt*1.35*SR); o=np.zeros((n,2)); s=np.array([size[0]/2+src[0],size[1]*.55+src[1]*.35+6,1.3]); L=np.array(size); d0=np.linalg.norm(s-np.array(ear))
    for i in range(-3,4):
        for j in range(-2,3):
            for k in range(-2,3):
                q=np.array([(1-2*(i%2))*s[0]+2*L[0]*((i+1)//2),(1-2*(j%2))*s[1]+2*L[1]*((j+1)//2),(1-2*(k%2))*s[2]+2*L[2]*((k+1)//2)]); m=abs(i)+abs(j)+abs(k)
                if m==0 and wet_only: continue
                for c,e in enumerate((-.10,.10)):
                    v=q-np.array([ear[0]+e*1.6,ear[1],ear[2]]); D=np.linalg.norm(v); a=(v[0]/D)*(1 if c else -1); u=(D-d0)/343+.001; h=int(u*SR); g=d0/D*.80**m*(.72+.28*a)
                    if 0<=h<n-40: z=int(3+m*3); o[h:h+z,c]+=g*np.hanning(z+2)[1:-1]/np.hanning(z+2).sum()*(1 if m else 1)
    t=np.arange(n)/SR
    for c in range(2):
        y=sum(sosfilt(butter(2,[lo,hi],'bp',fs=SR,output='sos'),r.standard_normal(n))*np.exp(-6.91*t/(rt*k))*w for lo,hi,k,w in((45,160,1.05,.62),(160,500,1.08,.80),(500,1500,1.,.85),(1500,4000,.74,.74),(4000,9000,.46,.50),(9000,16000,.26,.25))); y*=np.clip((t-.022)/.055,0,1)**1.3; o[:,c]+=y*.0205
    return bp(o,38,None,1).astype(np.float32)
def wet(x,h): return np.stack([oaconvolve(x[:,c],h[:,c])[:N] for c in range(2)],1).astype(np.float32)
# ================= all together =================
def put(o,x,t,g=1.,pan=0.):
    i=int(round((t-T0)*SR)); th=(pan+1)*np.pi/4; x=np.stack([x*np.cos(th),x*np.sin(th)],1)*1.414 if x.ndim==1 else x; n=min(len(x),N-i); o[i:i+n]+=(x[:n]*g).astype(np.float32)
def rms(x,a,b): y=x[int((a-T0)*SR):int((b-T0)*SR)]; return np.sqrt((y**2).mean()+1e-20)
def render(log=print):
    M={}; W={}; pn=pianopart()
    # piano: samples (dark, soft) + computed strings + wood and felt
    s=fluid('piano',8,0,[(t,d,p,v*1.05) for t,d,p,v in pn],gain=.5); s=eq(s,(20,-20),(45,-3),(120,0),(400,.5),(1000,-2),(1800,-6),(3000,-12),(6000,-22),(20000,-40)); m,k=felt(pn); m=eq(m,(20,-14),(60,0),(180,2),(300,0),(700,1),(2500,0),(5000,-3),(20000,-12)); a,b=37.1,38.6
    s*=.050/rms(s,29,32); m*=.050/rms(m,29,32); k*=.050*db(-19)/rms(k,29,32); M['piano']=press(s*.62+m*.62+k)*1.12; W['piano']=(0.,2.,-4.)
    # strings: computed players and sampled sections in equal parts
    G=dict(v1=(.060,.5),v2=(.040,.5),v3=(.026,.6),v4=(.0085,1.),va=(.036,.5),vc=(.048,.5),cb=(.046,.5)); SP=dict(v1=[(20,49,1,3.),(20,48,2,-4.)],v2=[(25,49,3,-3.),(25,48,4,5.)],v3=[(25,49,5,4.)],va=[(30,49,6,3.),(30,48,7,-3.)],vc=[(40,49,8,2.),(40,48,9,-3.)],cb=[(50,49,10,0.)]); SEAT=dict(v4=(-1.,3.),v1=(-6.,2.),v2=(-2.,4.),v3=(-4.,4.),va=(2.5,4.),vc=(5.5,2.),cb=(7.,6.))
    for q in G:
        x=section(q); g,u=G[q]
        if u==1.: M[q]=x/rms(x,a,b)*g; W[q]=(*SEAT[q],6.); continue
        y=sum(desk(q,bk,pg,sd,ce)/rms(desk(q,bk,pg,sd,ce),a,b) for bk,pg,sd,ce in SP[q]); y=eq(y,(20,-10),(60,0),(2500,0),(5000,-3),(9000,-9),(20000,-20)); pan=np.clip(SEAT[q][0]/9,-1,1); th=(pan+1)*np.pi/4; y=np.stack([y[:,0]*np.cos(th)*.9+y[:,1]*.35*np.cos(th),y[:,1]*np.sin(th)*.9+y[:,0]*.35*np.sin(th)],1)*1.3
        x=x/rms(x,a,b)*u+y/rms(y,a,b)*(1-u); M[q]=(x/rms(x,a,b)*g).astype(np.float32); W[q]=(*SEAT[q],3.)
    r=np.random.default_rng(4); t=np.arange(T0,TOTAL,.04); h=fluid('horn',0,60,[(s+abs(r.normal(0,.012)),e-s+.05,P(p),52+r.normal(0,3)) for s,e,p in LINES['ho']],[(q,20+92*v) for q,v in zip(t,curve(DYN['lo'],t))]); h=eq(h,(20,-20),(90,0),(500,0),(1000,-3),(2000,-9),(4000,-20),(20000,-45)); M['horn']=h/rms(h,a,b)*.026; W['horn']=(-1.,11.,5.)
    # a harp under the piano in the wide places, rolled chords on the two great arrivals
    hp=[(t0+i*S3+.012+abs(r.normal(0,.008)),1.6,P(n)+(12 if i else 0),44+r.normal(0,4)) for t0,w in WAVE for i,n in enumerate(w.split()) if n!='-' and (37.9<t0<42 or t0>=52.)]
    for t0,C in ((37.,'D3 A3 D4 F#4 A4 D5 F#5 A5'),(52.,'B2 F#3 B3 D4 F#4 A4 D5 A5'),(54.,'G3 D4 F#4 B4 D5 F#5 B5 D6'),(56.,'D3 A3 D4 A4 D5 F#5 A5')): hp+=[(t0+.004+i*(.050 if t0>55 else .024 if t0==54. else .034),3.,P(n),50+i*2+r.normal(0,3)) for i,n in enumerate(C.split())]
    h=fluid('harp',0,46,hp,gain=.5); h=eq(h,(20,-20),(80,0),(1500,0),(4000,-5),(9000,-14),(20000,-30)); M['harp']=h*.026/rms(h,a,b); W['harp']=(-4.5,5.,3.)
    x=np.zeros((N,2),np.float32)      # the silk string an octave under the long notes
    for i,(tt,n,st,sh,v) in enumerate(((29.,'E4',-200,34,.8),(31.,'B3',0,24,.55),(33.,'F#4',-200,36,.9),(35.,'D4',0,26,.6),(37.,'A4',-300,40,1.),(39.,'E4',0,28,.6),(41.,'B4',-200,36,.8),(45.,'A4',0,30,.6),(52.,'A4',0,34,.85),(54.,'D5',-200,34,1.),(56.02,'D4',0,18,.9),(56.10,'A4',0,16,.7),(56.20,'D5',-200,22,.7))): put(x,silk(tt,P(n),v,3.6 if tt>55 else 2.4,st,sh),tt+.010*(tt not in(52.,54.)),1.,.30)
    x[int((STOP-T0)*SR):int((52-T0)*SR)]=0; M['silk']=x*.118; W['silk']=(3.,0.,-1.)
    x=np.zeros((N,2),np.float32); [put(x,drum(v,i),t) for i,(t,v) in enumerate(((33.,.45),(37.,.9),(39.,.30),(41.,.5),(52.,.62),(54.,1.),(56.,.55)))]; M['drum']=x*.16; W['drum']=(0.,9.,0.)
    tot=np.zeros((N,2),np.float32); stop=int((STOP-T0)*SR); back=int((52-T0)*SR)
    for q,x in M.items():
        H=hall(W[q][:2],seed=sum(map(ord,q))); H=H/np.sqrt((H**2).sum(0)).mean(); one=x.copy(); one[stop:]=0; two=x.copy(); two[:back]=0; y1=one+wet(one,H)*db(W[q][2])*.62; y2=two+wet(two,H)*db(W[q][2])*.62; f=np.ones(N,np.float32); n=int(.012*SR); f[stop:]=0; f[stop-n:stop]=np.cos(np.linspace(0,np.pi/2,n))**2; y=y1*f[:,None]+y2; M[q]=y; tot+=y; log(f'  {q:6s} {20*np.log10(rms(y,29,32)):6.1f} {20*np.log10(rms(y,33.2,36)):6.1f} {20*np.log10(rms(y,37,41)):6.1f} {20*np.log10(rms(y,43,46)):6.1f} {20*np.log10(rms(y,52,55)):6.1f} {20*np.log10(rms(y,57,59)):6.1f}')      # the music stops with its hall: somebody has pressed stop
    tot=eq(tot,(20,-24),(32,-3),(60,0),(250,-.8),(400,-1.),(1000,0),(3000,.3),(4500,1.6),(6500,4.),(9000,6.5),(13000,8.5),(16000,8.),(20000,2)); return tot,M
def film(x):
    """from T0 to the whole length of the film"""
    o=np.zeros((int(round(TOTAL*SR)),2),np.float32); i=int(round(T0*SR)); n=len(o)-i; o[i:]=x[:n]; return o
if __name__=='__main__':
    import time; q=time.time(); x,M=render(); print('time %.0f s, peak %.2f'%(time.time()-q,np.abs(x).max())); np.savez(B+'/stems.npz',**{k:v.astype(np.float16) for k,v in M.items()}) if 'stems' in sys.argv else None; sf.write(B+'/score.wav',film(x)/max(1,np.abs(x).max()/.95),SR,subtype='PCM_24')
