"""kit.py - set pieces: signs that can be read or not, shops, roofs, sky, snow."""
from stage import *
from cast import inked, ink_tex, flower, flowers, INKC, PERSIMMON
import glyph
WOOD='#5a3a26'; WOODD='#3a2418'; AMBER='#ffb566'; LAMP='#ff9f45'
class Sign:
    """paper sign with a lamp inside. t: 0 unreadable .. 1 readable (float, or one value per syllable); level: lamp 0..1"""
    def __init__(s,parent,txt,font='jua-400',x=0,z=0,d=.3,w=1.,h=.32,size=None,R=460,color=AMBER,paper='#f2dfb2',ink='#1b1210',glow=1.25,power=1.,frame=WOODD,fw=.035,seed=0,vertical=False,round_=False,halo=.55,rot=0,wall=.5,track=0.,shape=None):
        s.n=parent.node(x=x,z=z,d=d,rot=rot); s.txt,s.font,s.w,s.h,s.R,s.seed,s.vertical,s.track=txt,font,w,h,R,seed,vertical,track; s.size=size or (min(h*.74,w/max(1,len(txt))*.92) if not vertical else min(w*.76,h/max(1,len(txt))*.9)); s.glow0,s.power,s.halo,s.wall=glow,power,halo,wall
        g=shape or (ell(0,0,w/2,h/2) if round_ else rrect(-w/2,-h/2,w,h,.012)); s.face=s.n.sheet(g,paper,emi=color,glow=glow,trans=.35,ppu=300,name=txt+str(seed),gcon=.18,inkcolor=ink,lm=40,glowlo=.45)
        if frame: s.n.sheet(cut(g.buffer(fw),g.buffer(-.004)),frame,d=.03,th=.05,wob=.003)
        s.lampc=LAMP if color==AMBER else color; s.front=s.n.light(Light(0,0,.18,power,s.lampc,r=min(w,h)*.6+.06,facing=(0,-.25,1),wide=.45)); s.air=s.n.light(Light(0,-h*.2,.62,power*halo,s.lampc,r=.35,range=3.6)); s.level=None; s.set(1,0,0)
    def set(s,level=None,t=None,phase=0.,crawl=.9):
        if level is not None: s.level=level; s.face.glow=s.glow0*level; s.front.power=s.power*level; s.air.power=s.power*s.halo*level
        if t is not None:
            k=(tuple(np.round(t,3)) if hasattr(t,'__len__') else round(float(t),3),0 if (not hasattr(t,'__len__') and t>=1) else round(phase,3))
            if getattr(s,'_k',None)!=k:
                s._k=k; b=s.face.b; W,H=int((b[2]-b[0])*s.R),int((b[3]-b[1])*s.R); s.face.ink=mask_tex(glyph.text((W,H),s.txt,s.font,s.size*s.R,t,phase=phase,seed=s.seed,crawl=crawl,vertical=s.vertical,track=s.track))
        return s
class Lanterns:
    """one hanging box lantern per syllable"""
    def __init__(s,parent,txt,x,z,d=.3,w=.36,h=.42,gap=.09,font='jua-400',seed=0,cord=.22,**k):
        s.n=parent.node(x=x,z=z,d=d); m=len(txt); s.L=[]; tot=m*w+(m-1)*gap
        for i,c in enumerate(txt):
            q=s.n.node(x=-tot/2+w/2+i*(w+gap),z=0); q.sheet(rrect(-.006,h/2,.012,cord+.02,0),'#241812',d=-.01,ppu=200); q.sheet(rrect(-w*.36,h/2+.02,w*.72,.045,.01),WOODD,d=.05,th=.05); q.sheet(rrect(-w*.30,-h/2-.065,w*.6,.04,.01),WOODD,d=.05,th=.05); g=Sign(q,c,font,0,0,0,w,h,size=min(w,h)*.80,seed=seed+i,fw=.028,**k); g.hang=q; s.L.append(g)
    def set(s,levels,ts,phase=0.):
        for i,g in enumerate(s.L): g.set(levels[i] if hasattr(levels,'__len__') else levels,ts[i] if hasattr(ts,'__len__') else ts,phase)
        return s
def tiles(n,x0,x1,z0,rows=3,r=.10,color='#3c4a63',d=.3,seed=0,rise=.085,snow=0.):
    """giwa roof of overlapping paper scallops"""
    rng=np.random.default_rng(seed)
    for k in range(rows)[::-1]:
        z=z0+k*rise; inset=k*.05; xs=np.arange(x0+inset+(r*.8 if k%2 else 0),x1-inset+.01,r*1.6); g=union(*[ell(x,z,r*.92,r*1.05) for x in xs],rrect(x0+inset,z,x1-x0-2*inset,rise+.05,.01)); n.sheet(clip(g,box(x0+inset-.06,z-r*1.2,x1-inset+.06,z+rise+.06)),mix(color,'#ffffff' if k==rows-1 else '#101522',.05+.05*k),d=d-.035*k,th=.02,ppu=240,bevel=1.3)
    top=z0+rows*rise; n.sheet(rrect(x0+rows*.05-.05,top-.02,x1-x0-2*rows*.05+.10,.07,.025),mix(color,'#0d1220',.35),d=d-.02,th=.05)
    if snow>0:
        xs=np.linspace(x0-.03,x1+.03,max(4,int((x1-x0)/.22))); up=[(x,top+.05+snow*rng.uniform(.75,1.15)) for x in xs]; lo=[(x,z0+rise*.6+rng.uniform(-.05,.06)) for x in xs[::-1]]; n.sheet(blob(up+lo),'#f3f5fa',d=d+.02,th=.05,ppu=200,round=.03,bevel=1.4,gcon=.08)
def lattice(x,z,w,h,nx=3,nz=4,bar=.022,fr=.04): return cut(rrect(x-fr,z-fr,w+2*fr,h+2*fr,.012),*[rrect(x+i*w/nx+bar/2,z+j*h/nz+bar/2,w/nx-bar,h/nz-bar,.004) for i in range(nx) for j in range(nz)])
def lit(n,x,z,w,h,glow=.5,color='#ff9d3e',paper='#f0c27a',d=-.1,name='lit'): return n.sheet(None,paper,rect=(x,z,x+w,z+h),d=d,emi=color,glow=glow,trans=.5,name=name,gcon=.2,flags=0)
def awning(n,x,z,w,drop=.3,c1='#b8443a',c2='#f1e4cc',k=8,d=.42):
    s=w/k
    for j,c in enumerate((c1,c2)): n.sheet(union(*[union(poly([(x+i*s+.05*(1-2*i/k)*0,z+drop),(x+(i+1)*s,z+drop),(x+(i+1)*s,z),(x+i*s,z)]),ell(x+(i+.5)*s,z,s/2,.055)) for i in range(k) if i%2==j]),c,d=d+j*.004,th=.012,ppu=240,pitch=0)
def planks(n,x,z,w,h,color,k=6,d=0,seed=0,holes=()):
    for i in range(k):
        g=rrect(x+i*w/k+.004,z,w/k-.008,h,.006)
        if holes: g=cut(g,*holes)
        if not g.is_empty: n.sheet(g,mix(color,'#000000' if (i*7+seed)%3==0 else '#ffffff',.06*((i*5+seed)%3)),d=d+.004*((i+seed)%2),th=.03,ppu=160)
def gradient(stops,w=4,h=256):
    """vertical colour texture from [(height 0..1, colour)]"""
    z=np.linspace(1,0,h); c=np.stack([np.interp(z,[s[0] for s in stops],[lin(s[1])[i] for s in stops]) for i in range(3)],-1); return color_tex(np.repeat(c[:,None],w,1).astype(np.float32))
def sky(S,stops=((0,'#3a4a8c'),(.30,'#26367a'),(.62,'#141f52'),(1,'#0b1236')),moon=(2.6,3.3,.34),stars=70,hills=(('#26397a',1.9,-4.2),('#1b2d63',1.5,-3.2)),W=11,seed=1,moonglow=.62,z0=-1,z1=7,glow=1.,halo=.5):
    q=S.sheet(None,'#ffffff',rect=(-W*1.6,z0,W*1.6,z1),d=-6,flags=NOFOG|UNLIT|SHARP,name='sky',gcon=.10,gscale=.12,gain=glow,tex=gradient(stops)); S.skysheet=q; rng=np.random.default_rng(seed); n=S.node(d=-5.9); S.skyn=n
    if stars: 
        for k,(r0,r1,g,m) in enumerate(((.010,.016,.55,stars),(.018,.026,1.0,stars//4))): n.sheet(union(*[ell(*q) for q in [(rng.uniform(-W*1.3,W*1.3),rng.uniform(1.8,z1-.2),rng.uniform(r0,r1)) for _ in range(m)] if not moon or math.hypot(q[0]-moon[0]*1.5,q[1]-moon[1]*1.35)>moon[2]*1.5*1.9]),'#ffffff',emi='#dfe8ff',glow=g,glowlo=1.,ppu=130,wob=0,flags=NOFOG|SHARP,th=0,grain=-1)
    if moon:
        x,z,r=moon[0]*1.5,moon[1]*1.35,moon[2]*1.5
        if halo: H=mask_tex(np.clip(1-np.hypot(*np.meshgrid(np.linspace(-1,1,256),np.linspace(-1,1,256))),0,1)**2.2); h=n.sheet(None,'#ffffff',rect=(x-r*3.6,z-r*3.6,x+r*3.6,z+r*3.6),d=.02,flags=NOFOG|UNLIT|ADD|SHARP,grain=-1); h.alpha=H; h.color=tuple(c*halo for c in lin('#6f86d6')); S.moonhalo=h
        S.moon=n.sheet(ell(x,z,r),'#f7efd6',d=.05,emi='#ffedc0',glow=moonglow,glowlo=.8,ppu=200,wob=.006,flags=NOFOG|SHARP,gcon=.32,gscale=.8)
    for i,(c,z,d) in enumerate(hills): S.sheet(blob([(-W*1.4,-1,1)]+[(-W*1.4+k*W*.2,z+.42*math.sin(k*1.7+i*2)+.16*math.sin(k*3.1+i)) for k in range(15)]+[(W*1.5,-1,1)]),c,d=d,ppu=70,wob=.01)
def ground(S,color='#54453f',W=11,near=5.5,far=-4,rough=True):
    g=S.node(z=0,d=near,pitch=-90); g.sheet(None,color,rect=(-W,0,W,near-far),name='ground',gscale=.3,gcon=.3,warp=.05,lm=26); return g
def pole(S,x,d=1.8,h=5,w=.13,color='#1d2036'):
    n=S.node(x=x,d=d); n.sheet(rrect(-w/2,-.3,w,h,.01),color,ppu=120); n.sheet(rrect(-.42,h-1.0,.84,.06,.01),color,d=.02,ppu=120); return n
def wire(S,a,b,sag=.35,d=1.6,w=.016,color='#11142a'): S.sheet(stroke([a,((a[0]*2+b[0])/3,(a[1]*2+b[1])/3-sag*.85),((a[0]+2*b[0])/3,(a[1]+2*b[1])/3-sag*.85),b],w),color,d=d,ppu=110,th=0,wob=0)
def persimmon(S,x,z,d,r=.085,rot=0):
    n=S.node(x=x,z=z,d=d,rot=rot); n.sheet(blob([(-r,.0),(-r*.72,-r*.72),(0,-r*.86),(r*.72,-r*.72),(r,0),(r*.7,r*.66),(0,r*.72),(-r*.7,r*.66)]),PERSIMMON,th=.03,bevel=1.6,round=.03); n.sheet(union(*[ell(math.cos(a)*r*.34,r*.60+math.sin(a)*r*.12,r*.3,r*.15,math.degrees(a)) for a in (0,1.57,3.14,4.7)]),'#6c7a3f',d=.034); return n
class Snow:
    """drifting paper flakes in a box; position is a pure function of time"""
    def __init__(s,S,n=90,box_=(-5,5,0,4.6,-2,4.5),r=(.012,.03),speed=.42,seed=4):
        rng=np.random.default_rng(seed); s.n=S.node(); s.b=box_; s.P=[]; s.speed=speed; shapes=[flower(0,0,.022,0,6),ell(0,0,.02),blob([(-.02,0),(0,.016),(.02,.004),(.004,-.018)])]
        for i in range(n): k=rng.uniform(*r)/.02; q=s.n.sheet(shapes[i%3],'#ffffff',wob=0,ppu=260,th=0,seed=i,grain=-1,flags=0,bevel=0,lm=20); q.sx=q.sz=k; s.P.append((q,*rng.uniform(0,1,6),k))
    def set(s,t):
        x0,x1,z0,z1,d0,d1=s.b
        for q,a,b,c,p,w,v,k in s.P: z=z1-((b*(z1-z0)+t*s.speed*(.7+.6*v))%(z1-z0)); q.z=z; q.x=x0+(a*(x1-x0)+.22*math.sin(t*(.6+w)+p*6.3)+t*.10)%(x1-x0); q.d=d0+c*(d1-d0); q.rot=(p*360+t*50*(w-.5))%360; q.yaw=40*math.sin(t*(1+v)+p*6)

# ---------------- light rigs
def night(S,moon=1.,fill=1.):
    """moon from upper left, a warm bounce from the lamps in front"""
    S.amb='#4a5fae'; S.ambk=.26; S.top='#6a86d8'; S.topk=.20; S.bg='#0b1236'; S.fog='#22316e'; S.fogk=.028; S.fog0=8; S.ao=.78
    a=S.light(Light(-4.2,6,4.6,24*moon,'#9db8ff',r=1.5)); b=S.light(Light(.6,2.0,7.2,7.5*fill,'#ffc48a',r=1.6)); return a,b
def face_light(S,x,z,d,power=1.4,color='#ffcf9a',r=.35,range=2.6,facing=None): return S.light(Light(x,z,d,power,color,r=r,range=range,facing=facing,wide=.4))
