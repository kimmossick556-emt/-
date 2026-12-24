"""film.py - time, acting and rendering. A shot is a function that builds its stage once and returns update(t).
Pictures run at 24 fps; puppets hold each pose for two frames (12 per second) like hand-moved paper, the camera glides on every frame."""
import sys,os,json,time,subprocess,math,importlib
import numpy as np, cv2
from stage import *; from kit import *; from cast import *; import grade as G, glyph
FPS=24; OUTD=os.path.join(CACHE,'shots'); os.makedirs(OUTD,exist_ok=True)
VOICE=ROOT+'/audio/voice'; LINES=json.load(open(VOICE+'/lines.json')) if os.path.exists(VOICE+'/lines.json') else {}
import timeline
SHOTS={}   # name -> dict(fn, dur, cues, grade)
def shot(name,**gradek):
    """@shot('s1a',exp=1.1) def f(c): ...build...; return update      length and voice cues come from timeline.py"""
    dur,cues=timeline.BY.get(name,(4.,[]))
    def deco(fn): SHOTS[name]=dict(name=name,fn=fn,dur=dur,cues=list(cues),grade=gradek); return fn
    return deco
class Ctx:
    """what a shot knows: its stage, cue times and length; it also collects the sounds that belong to visible events"""
    def __init__(s,sh): s.dur=sh['dur']; s.cues={k[0]:k[1] for k in sh['cues']}; s.S=Stage(); s.snds=[]
    def at(s,id_): return s.cues[id_]
    def end(s,id_): return s.cues[id_]+LINES[id_]['dur']
    def syl(s,id_): return [s.cues[id_]+a for _,a,_ in LINES[id_]['chars']]
    def snd(s,name,t,gain=1.,pan=0.,note=''): s.snds.append((name,round(float(t),3),float(gain),float(pan),note)); return t
# ---------- timing helpers
def clamp(x,a=0.,b=1.): return a if x<a else b if x>b else x
def smooth(t): t=clamp(t); return t*t*(3-2*t)
def smoother(t): t=clamp(t); return t*t*t*(t*(6*t-15)+10)
def out(t,p=3): return 1-(1-clamp(t))**p
def inn(t,p=2): return clamp(t)**p
def over(t,s=1.7): t=clamp(t)-1; return t*t*((s+1)*t+s)+1
def ramp(t,a,b,f=smooth): return f((t-a)/max(b-a,1e-6))
def kf(t,*keys,f=smooth):
    """kf(t,(0,1),(2,5),(3,5)) - value through keys (time, value); values may be tuples"""
    if t<=keys[0][0]: return keys[0][1]
    for (a,u),(b,v) in zip(keys[:-1],keys[1:]):
        if t<=b:
            k=f((t-a)/max(b-a,1e-6)); return tuple(p+(q-p)*k for p,q in zip(u,v)) if isinstance(u,tuple) else u+(v-u)*k
    return keys[-1][1]
def twos(t): return math.floor(t*12+1e-6)/12
def rnd(*k): return np.random.default_rng(zlib.crc32(repr(k).encode()))
def jit(t,amt,*k): return float(rnd(round(t*12),*k).normal(0,amt))   # tiny hand-placed wobble, new for every pose
# ---------- acting
V1='ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ'; VM=dict(zip(V1,'aeaeoeoeoaeoouoeiuiii')); CLOSE=set('ㅁㅂㅃㅍ'); L1='ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ'
def mouth(id_,t,rest='shut'):
    """mouth shape while clip `id_` has been playing for t seconds"""
    if t<0 or t>LINES[id_]['dur']: return rest
    best=rest
    C=LINES[id_]['chars']
    for i,(ch,a,b) in enumerate(C):
        nx=C[i+1][1] if i+1<len(C) else b+.12
        if a-.02<=t<max(min(nx,a+.42),a+.08):
            o=ord(ch)-0xAC00
            if not 0<=o<11172: return 'a'
            l,v,f=o//588,(o%588)//28,o%28
            if L1[l] in CLOSE and t<a+.05: return 'shut'
            if f in(16,17,18,26) and t>a+.7*(min(nx,a+.42)-a): return 'shut'
            return VM[V1[v]]
    return best
def blinks(t,seed=0,every=3.1):
    r=rnd('blink',seed); x=r.uniform(.6,every)
    while x<t+1:
        if x<=t<x+.13: return True
        x+=r.uniform(.6*every,1.5*every)
    return False
def act(p,t,eyes='open',mouth_='shut',look=(0,0),turn=0.,brow=0.,seed=0,blink=True):
    if blink and eyes in('open','wide','sad') and blinks(t,seed): eyes='shut'
    st=(eyes,mouth_,tuple(np.round(look,2)),round(turn,3),round(brow,2))
    if getattr(p,'_st',None)!=st: p._st=st; p.face(eyes,mouth_,look,turn,brow)
def walk(p,t,dist,step=.34,sway=3.2,lift=.05,legs=20,speed=1.):
    """waddle: `dist` is how far the puppet has walked so far (units)"""
    ph=dist/step*math.pi; s=math.sin(ph); p.hip.rot=s*sway*speed; p.hip.z=abs(s)*lift*.5*speed; p.hip.x=0
    for k,lg in zip((-1,1),p.legs): u=math.sin(ph+(0 if k<0 else math.pi)); lg.rot=u*legs*speed; lg.z=lg._z+max(0,math.cos(ph+(0 if k<0 else math.pi)))*lift*speed if hasattr(lg,'_z') else lg.z
    return ph
def stand(p):
    p.hip.rot=0; p.hip.z=0
    for lg in p.legs:
        if not hasattr(lg,'_z'): lg._z=lg.z
        lg.rot=0; lg.z=lg._z
def breathe(p,t,amt=.004,rate=.9): p.hip.sz=1+amt*math.sin(t*rate*2*math.pi/3.2)
# ---------- shouted words: cut from the same orange paper as the scarf, always readable
@functools.lru_cache(None)
def _tt(font):
    from fontTools.ttLib import TTFont; f=TTFont(f'{HERE}/fonts/{font}.ttf'); return f,f.getGlyphSet(),f.getBestCmap(),f['head'].unitsPerEm
@functools.lru_cache(None)
def letter(ch,font='jua-400'):
    """outline of a character as a polygon, about 1 unit tall, centred"""
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    f,gs,cm,upm=_tt(font); pen=DecomposingRecordingPen(gs); gs[cm[ord(ch)]].draw(pen); C=[];cur=[]
    for op,a in pen.value:
        if op=='moveTo': cur=[a[0]]
        elif op=='lineTo': cur.append(a[0])
        elif op=='qCurveTo':
            p=list(a); p0=cur[-1]
            for i in range(len(p)-1):
                c=p[i]; e=p[i+1] if i==len(p)-2 else ((p[i][0]+p[i+1][0])/2,(p[i][1]+p[i+1][1])/2)
                for u in np.linspace(0,1,7)[1:]: cur.append(((1-u)**2*p0[0]+2*u*(1-u)*c[0]+u*u*e[0],(1-u)**2*p0[1]+2*u*(1-u)*c[1]+u*u*e[1]))
                p0=e
        elif op=='curveTo':
            p0=cur[-1];b,c,e=a
            for u in np.linspace(0,1,9)[1:]: cur.append(tuple((1-u)**3*p0[k]+3*u*(1-u)**2*b[k]+3*u*u*(1-u)*c[k]+u**3*e[k] for k in (0,1)))
        elif op in('closePath','endPath'):
            if len(cur)>2: C.append(cur)
    P=[Polygon(c).buffer(0) for c in C]; g=None
    for c,p in sorted(zip(C,P),key=lambda q:-q[1].area): g=p if g is None else g.symmetric_difference(p)
    x0,z0,x1,z1=g.bounds; return affinity.scale(affinity.translate(g,-(x0+x1)/2,-(z0+z1)/2),1/upm,1/upm,origin=(0,0))
def solid(g,w=.030):
    """when the border of a letter grows, only a slit or a pin-hole is left of a narrow ring, and it looks like the pupil of an eye: close it"""
    return union(*[Polygon(p.exterior,[h for h in p.interiors if not Polygon(h).buffer(-w).is_empty]) for p in polys(g)])
class Shout:
    """letters that burst out, hang in the air until the last one is out (together) and drop like leaves.
    spots: [(x,z,size,rot)] per letter; mouth: where they come from"""
    def __init__(s,parent,text,times,mouth,spots,d=1.9,font='jua-400',color=PERSIMMON,hold=.55,fall=1.1,floor=.05,ppu=360,rim='#fff1dc',glow=.22,together=True):
        s.L=[]; s.times=times; s.m=mouth; s.holds=[(times[-1]-a if together else 0)+hold for a in times[:len(text.replace(' ',''))]]; s.fall=fall; s.floor=floor; s.d=d; k=0
        for i,ch in enumerate(text.replace(' ','')):
            x,z,sz,rot=spots[i]; g=affinity.scale(letter(ch,font),sz,sz,origin=(0,0)); n=parent.node(d=d+.01*i); n.sheet(solid(g.buffer(sz*.055,quad_segs=8),sz*.036),rim,d=0,ppu=ppu,wob=0,th=.02,round=.016,emi=rim,glow=glow*.55,glowlo=1.); n.sheet(g,color,d=.03,ppu=ppu,wob=0,th=.03,round=.02,bevel=1.3,emi=color,glow=glow,glowlo=1.)
            for q in n.sheets: q.flags|=PUPPET
            n.visible=False; s.L.append((n,x,z,rot,i))
    def set(s,t):
        for n,x,z,rot,i in s.L:
            u=t-s.times[i]; H_=s.holds[i]; r=rnd('shout',i,round(x*100)); n.visible=0<=u<H_+s.fall
            if not n.visible: continue
            a=out(u/.17,3); k=over(u/.21,2.2); px,pz=s.m[0]+(x-s.m[0])*a,s.m[1]+(z-s.m[1])*a+.10*math.sin(math.pi*clamp(u/.17)); n.sx=n.sz=max(.05,k); n.rot=rot+(1-a)*40+2.2*math.sin(u*9)*math.exp(-u*4); n.yaw=n.pitch=0
            if u>H_:
                v=(u-H_)/s.fall; fz=pz+(s.floor-pz)*inn(v,1.7); n.yaw=60*math.sin(v*7+i)*min(1,v*3); n.rot+=v*r.uniform(-80,80); px+=.16*math.sin(v*6+i*1.3)*min(1,v*2); n.pitch=-75*smooth((v-.72)/.28); pz=max(fz,s.floor); q=1-smooth((v-.86)/.14); n.sx=n.sz=max(.02,q); n.visible=q>.05
            n.x,n.z=px,pz
def syl(id_,t0): return [t0+a for _,a,_ in LINES[id_]['chars']]
# ---------- rendering
Q=dict(final=(1920,1080,6,28),half=(960,540,6,16),small=(640,360,4,10))
def prepare(name): sh=SHOTS[name]; c=Ctx(sh); up=sh['fn'](c); return sh,c,up
def frame(sh,c,up,f,q='half'):
    W,H,a,b=Q[q]; a,b=getattr(c,'spp',(a,b)) if q=='final' else (a,b); t=f/FPS; up(t); im=c.S.render(W,H,a,b,frame=f,var=.001 if q=='final' else .0006,threads=int(os.environ.get('HANJI_THREADS',0))); g=dict(sh['grade']); 
    if hasattr(c,'grade'): g.update(c.grade)
    y=G.grade(im,seed=f,**g)
    fade=getattr(c,'fade',1.); 
    if fade<1: y=y*fade
    return y
def writer(path,W,H,crf=10): return subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','veryfast','-crf',str(crf),'-pix_fmt','yuv444p',path],stdin=subprocess.PIPE)
def render(name,q='half',f0=0,f1=None,path=None):
    sh,c,up=prepare(name); W,H=Q[q][:2]; n=round(sh['dur']*FPS); f1=min(f1 or n,n); path=path or f'{OUTD}/{name}_{q}.mkv'; w=writer(path+'.tmp.mkv',W,H); t0=time.time(); last=None
    for f in range(f0,f1):
        y=frame(sh,c,up,f,q); w.stdin.write((y[...,::-1]*255+.5).astype(np.uint8).tobytes())
    w.stdin.close(); w.wait(); os.replace(path+'.tmp.mkv',path); lib.hanji_forget(); print(f'{name} {f1-f0} frames {time.time()-t0:.0f}s ({(time.time()-t0)/max(1,f1-f0):.2f} s/frame)',flush=True); return path
def stills(name,times,q='half',path=None):
    """contact sheet of a shot at the given times"""
    sh,c,up=prepare(name); im=[frame(sh,c,up,min(int(t*FPS),round(sh['dur']*FPS)-1),q) for t in times]; k=min(3,len(im)); 
    while len(im)%k: im.append(np.zeros_like(im[0]))
    s=np.vstack([np.hstack(im[i:i+k]) for i in range(0,len(im),k)]); G.save(path or f'{OUTD}/{name}.png',s); lib.hanji_forget(); return path
MODS=('s1','s2','s3','s4','s5','s5r','s6','s7','s6x')
def load(only=None):
    for m in MODS:
        if (only is None or m in only) and os.path.exists(f'{HERE}/{m}.py'): importlib.import_module(m)
if __name__=='__main__':
    import film; a=sys.argv[1:]; film.load(os.environ['FILM_MODS'].split(',') if os.environ.get('FILM_MODS') else None)
    if a[0]=='stills': film.stills(a[1],[float(x) for x in a[2].split(',')],a[3] if len(a)>3 else 'half',a[4] if len(a)>4 else None)
    elif a[0]=='render':
        for n in a[2:] or list(film.SHOTS): film.render(n,a[1])
    elif a[0]=='list':
        T=0
        for n,d,q in timeline.TL: print(f'{T:7.2f} {d:5.2f} {n:5s} {"ok " if n in film.SHOTS else "-- "}',q); T+=d
