"""scene 6 - out loud: the first daylight. She has become the loud one."""
from sets import *
SNOWC='#f7f9fe'; BLUEP='#3d6fae'
# ------------------------------------------------------------------ snow on things
def snowcap(n,x0,x1,z,h=.06,d=0.,seed=0,drip=.012,ppu=260,color=SNOWC,step=.09,**k):
    """a soft cushion of snow lying on an edge at height z"""
    r=np.random.default_rng(seed+77); m=max(4,int((x1-x0)/step)); xs=np.linspace(x0,x1,m+1); u=np.linspace(0,1,m+1); up=[(x,z+h*(.35+.65*math.sin(math.pi*min(max(a,.0),1))**.45)*r.uniform(.82,1.1)) for x,a in zip(xs,u)]; lo=[(x,z-drip*r.uniform(.2,1.4)) for x in xs[::-1]]
    k.setdefault('th',.05); return n.sheet(blob(up+lo),color,d=d,ppu=ppu,round=.022,bevel=1.35,gcon=.07,wob=0,**k)
def mound(S,x,d,w,h,seed=0,color=SNOWC,ppu=150):
    """a drift of snow on the ground"""
    r=np.random.default_rng(seed); m=7; P=[(-w/2,-.06,1)]+[(-w/2+w*(i+.5)/m,h*(math.sin(math.pi*(i+.5)/m)**.7)*r.uniform(.75,1.1)) for i in range(m)]+[(w/2,-.06,1)]; return S.node(x=x,d=d).sheet(blob(P),color,ppu=ppu,round=.05,bevel=1.3,gcon=.07,th=.08,wob=0)
def disc_sun(S,x,z,r,k=1.):
    H=mask_tex(np.clip(1-np.hypot(*np.meshgrid(np.linspace(-1,1,256),np.linspace(-1,1,256))),0,1)**2.0); n=S.node(d=-5.85); h=n.sheet(None,'#ffffff',rect=(x-r*5.5,z-r*5.5,x+r*5.5,z+r*5.5),flags=NOFOG|UNLIT|ADD|SHARP,grain=-1); h.alpha=H; h.color=tuple(c*.62*k for c in lin('#ffdf9e')); s=n.sheet(ell(x,z,r),'#fff6dc',d=.03,emi='#ffefc2',glow=1.5*k,glowlo=.95,ppu=220,wob=.006,flags=NOFOG|SHARP,gcon=.12); n.halo=h; n.disc=s; return n
# ------------------------------------------------------------------ the lane on the morning after the snow
def lane6(c,salon=-5.55,snow=.12,ts=1.,sun=1.,stop=True):
    S=c.S
    sky(S,stops=((0,'#ffe3bd'),(.24,'#fff0dc'),(.40,'#cfe5f7'),(.75,'#86bdf0'),(1,'#5fa3e6')),moon=None,stars=0,hills=(),glow=1.55); disc_sun(S,2.62,3.88,.40)
    for i,(cl,z,d) in enumerate((('#a9c8ea',2.05,-4.6),('#c6daf0',1.50,-3.6))): S.sheet(blob([(-16,-1,1)]+[(-16+k*2.2,z+.42*math.sin(k*1.7+i*2)+.16*math.sin(k*3.1+i)) for k in range(16)]+[(17,-1,1)]),cl,d=d,ppu=70,wob=.01,bevel=1.2,round=.06,gcon=.08)
    S.amb='#b4cef6'; S.ambk=.50; S.top='#dbe8ff'; S.topk=.30; S.bg='#dbe8f4'; S.fog='#e8eff7'; S.fogk=.008; S.fog0=9; S.ao=.72
    S.sun=S.light(Light(.78,.60,.86,1.45*sun,'#ffdda6',r=.03,sun=True)); S.fillL=S.light(Light(-3.5,3.0,8.,9,'#e8efff',r=2.))
    S.gr=snowground(S,'#f4f6fc'); R=street(S,night=False,snow=snow); R['salon'].x=salon; R['soup'].visible=False
    for n in ('pharm','tofu','rice','salon','soup'):
        for q in R[n].sheets:
            if q.name[:1] in 'dw' and q.name[1:].isdigit(): q.color=lin('#f6e6c2'); q.glow=.16
    for s in R['signs'].values(): s.set(0,ts)
    # snow on lanterns, signs, sills
    for i,g in enumerate(R['signs']['행복약국'].L): g.snow=g.hang.node(z=g.h/2+.062,d=.075); g.snow.s=snowcap(g.snow,-.155,.155,0,.075,seed=i,ppu=420)
    for k,(nm,w) in enumerate((('두부',.98),('미용실',1.22),('국밥',1.02))): g=R['signs'][nm]; snowcap(g.n,-w/2-.05,w/2+.05,g.h/2+.03,.07,d=.05,seed=10+k)
    snowcap(R['pharm'],1.05,2.35,.385,.05,d=.13,seed=20); mound(S,-.35,.16,1.5,.13,3); mound(S,1.35,.30,.9,.20,4); mound(S,-1.36,.12,.7,.24,5); mound(S,3.6,.3,1.2,.2,6)
    return S,R
def pointhand(p,arm,w=.115,L=.112):
    """a pointing hand: fist, thumb, long index finger. It takes the place of the mitten; returns (mitten sheets, node) to switch between the two"""
    n=arm['hand'].node(); c=mix(p.skin,SKIN2,.18); k=dict(wob=0,bevel=1.2,round=.010); p.S(n,stroke([(.021,-.050),(.024,-.085),(.024,-.076-L)],[.042,.039,.035]),p.skin,d=-.004,**k)
    q=p.S(n,union(ell(0,-.044,.049,.047),ell(-.036,-.070,.022,.024),ell(-.012,-.083,.021,.022)),p.skin,d=.003,**k); inked(q,p.ppu,lambda line,dot:[line([(-.024,-.100),(-.022,-.080),(-.026,-.064)],.0048),line([(.004,-.099),(.004,-.080),(.000,-.064)],.0048)],'#b87f5c')
    p.S(n,stroke([(.036,-.024),(.030,-.052),(.004,-.066)],[.030,.028,.023]),c,d=.010,**k); n.visible=False; return list(arm['hand'].sheets),n
def nopots(R):
    for k in R['pharm'].kids[-2:]: k.visible=False
class Stop:
    """bus stop: board with three routes (digits readable, names not) and a round sign with a picture of a bus"""
    TR,TH=.12,.13      # air between the syllables: every letter stands free
    NAMES=('기차역','시장','은행'); COL=('#3d6fae','#4c9a68','#e9ad33')
    def __init__(s,S,x=-2.10,d=.50,t=0.):
        n=s.n=S.node(x=x,d=d); W,Z0,H=1.22,1.18,1.06; s.W=W
        for k in (-1,1): n.sheet(rrect(k*.47-.035,-.05,.07,2.32,.012),'#5d6b78',d=-.03,th=.06,ppu=160)
        n.sheet(rrect(-W/2-.035,Z0-.035,W+.07,H+.07,.05),'#34567f',d=0,th=.06,ppu=260); s.panel=n.sheet(rrect(-W/2,Z0,W,H,.03),'#fbfaf4',d=.02,th=.01,ppu=300,gcon=.10)
        s.head=n.sheet(rrect(-W/2,Z0+H-.235,W,.235,.03),BLUEP,d=.03,th=.008,ppu=420); s.header(t); s.bus=n.sheet(self_bus(.17),'#fbfaf4',d=.04,ppu=520,th=.004,z=Z0+H-.118,x=-.46)
        s.rows=[]; s.nums=[]
        for i,(nm,cl) in enumerate(zip(s.NAMES,s.COL)):
            z=Z0+H-.235-.138-.272*i; b=n.node(x=-.41,z=z,d=.032); b.sheet(ell(0,0,.105),cl,d=0,th=.014,ppu=460); q=b.sheet(rrect(-.09,-.09,.18,.18,0),cl,d=.004,th=0,ppu=300,flags=0,wob=0,bevel=0); q.visible=False; f=b.sheet(ell(0,0,.088),cl,d=.006,th=0,ppu=460,flags=0,wob=0,bevel=0); f.ink=mask_tex(glyph.text((int((f.b[2]-f.b[0])*1400),)*2,str(i+1),'black-han-sans-400',.135*1400,1)); f.inkcolor=lin('#ffffff'); s.nums.append(b)
            r=n.node(x=.13,z=z,d=.030); q=r.sheet(None,'#fbfaf4',rect=(-.42,-.125,.42,.125),d=0,flags=0,th=0,gcon=.10); r.q=q; s.rows.append(r)
            if i<2: n.sheet(rrect(-W/2+.06,z-.139,W-.12,.006,0),'#c9d2da',d=.026,th=0,ppu=200,flags=0,wob=0)
        s.set(t); snowcap(n,-W/2-.05,W/2+.05,Z0+H+.03,.10,d=.03,seed=31); s.mast=n.sheet(rrect(-.03,Z0+H,.06,.16,.01),'#5d6b78',d=-.02,th=.04,ppu=160); m=s.sign=n.node(z=Z0+H+.27,d=.05); m.sheet(ell(0,0,.20),'#f8f9fb',d=0,th=.04,ppu=300); m.sheet(ell(0,0,.176),BLUEP,d=.012,th=.004,ppu=300); m.sheet(self_bus(.23),'#fbfaf4',d=.02,th=.006,ppu=420); snowcap(m,-.12,.12,.155,.06,d=.03,seed=32)
    def header(s,t): inktext(s.head,'행복약국 앞','do-hyeon-400',.135,t,color='#fbfaf4',R=900,seed=131,x=.10,track=s.TH)
    def set(s,t):
        for i,(r,nm) in enumerate(zip(s.rows,s.NAMES)): inktext(r.q,nm,'jua-400',.205,t[i] if hasattr(t,'__len__') else t,color='#1d2230',R=900,seed=141+i,track=s.TR)
        return s
class Bus:
    """bus number 3: yellow, round, friendly. It drives to the left on the road in front of the shops, so its doors are on the far side (Korea drives on the right) and we look through its windows at the people who wait.
    b.n.x = place, b.set(travel,nod,lift); people inside stand on z=.28 at d=-.15 of b.n"""
    L=4.3; W0,WH=.90,.74; WIN=((-1.25,.88),(-.25,.88),(.75,.88)); DRV=(-1.98,.60)
    def __init__(s,S,x=0,d=2.5,col='#f5b935',top='#fdf3dc',name='은행',ppu=400):
        n=s.n=S.node(x=x,d=d); b=s.b=n.node(); L=s.L; W0,WH=s.W0,s.WH; y0,y1=.20,2.09; rim='#c98a26'; WS=[s.DRV]+list(s.WIN)
        body=union(rrect(-L/2,y0,L,y1-y0,.30),rrect(-L/2+.02,y0,L-.04,.5,.10)); H=[rrect(a,W0,w,WH,.11) for a,w in WS]; arch=[ell(k*1.32,.21,.33) for k in (-1,1)]; face_=cut(body.buffer(-.004),*H)
        b.sheet(cut(body,*H),top,d=0,th=.07,ppu=ppu,gcon=.12,bevel=1.2,round=.03); b.sheet(clip(cut(face_,*arch),box(-9,-1,9,.80)),col,d=.012,th=.012,ppu=ppu,gcon=.14); b.sheet(clip(face_,box(-9,1.70,9,3)),col,d=.012,th=.012,ppu=ppu,gcon=.14); b.sheet(clip(face_,box(-9,.755,9,.825)),'#4f86a8',d=.022,th=.006,ppu=ppu)
        for g in H: b.sheet(cut(g.buffer(.034),g.buffer(-.004)),rim,d=.028,th=.02,ppu=ppu)
        b.sheet(cut(rrect(-L/2+.05,y0-.06,L-.10,.10,.03),*arch),'#5a5148',d=-.02,th=.06,ppu=200)
        # the far side: the same windows, a floor, seats, a pole to hold on to
        b.sheet(cut(rrect(-L/2+.06,.24,L-.12,1.76,.2),*[rrect(a+.02,W0+.02,w-.04,WH-.04,.10) for a,w in WS]),'#ead2a4',d=-.34,th=.05,ppu=200); b.sheet(rrect(-L/2+.08,.22,L-.16,.06,0),'#8a6a48',d=-.10,ppu=120,th=.2); b.sheet(union(*[rrect(a,.45,.36,.62,.10) for a in (.84,1.24)]),'#5f93a2',d=-.27,ppu=200,th=.05,bevel=1.3); s.pole=b.sheet(rrect(-.33,.3,.026,1.5,.012),'#e9c25a',d=-.07,ppu=300,th=.02)
        m=b.node(x=.19,z=.50,d=.03); m.sheet(ell(0,0,.235),'#fffaf0',d=0,th=.02,ppu=600,wob=.002); q=s.three=m.sheet(ell(0,0,.205),'#fffaf0',d=.01,th=0,ppu=300,flags=0,wob=0,bevel=0); K=1100; w_=int((q.b[2]-q.b[0])*K); q.ink=mask_tex(glyph.text((w_,w_),'3','black-han-sans-400',.34*K,1)); q.inkcolor=lin('#7a3b1e')
        q=s.plate=b.sheet(rrect(-.40,1.735,1.18,.185,.05),'#fffaf0',d=.03,th=.012,ppu=600,wob=.002); inktext(q,'3 '+name,'jua-400',.155,1.,color='#7a3b1e',R=1100,seed=171)
        s.lampf=b.sheet(ell(-L/2+.11,.52,.085,.10),'#fff3cc',d=.034,th=.03,emi='#ffe9b0',glow=.9,glowlo=.8,ppu=400); b.sheet(cut(ell(-L/2+.11,.52,.105,.12),ell(-L/2+.11,.52,.082,.096)),rim,d=.04,th=.02,ppu=400); b.sheet(rrect(L/2-.14,.46,.08,.17,.03),'#c8452f',d=.03,th=.015,ppu=400); s.glow=halo(b,.5,color='#ffe0a0',d=.06,x=-L/2+.02,z=.52)
        s.snow=b.node(z=2.09,d=.03); snowcap(s.snow,-L/2+.10,L/2-.10,-.03,.17,d=0,seed=41,drip=.05,ppu=300,step=.22); [snowcap(b,a+.05,a+w-.05,W0-.035,.035,d=.05,seed=42+k,ppu=400) for k,(a,w) in enumerate(WS) if k!=1]
        s.wheels=[]
        for k in (-1,1): n.sheet(ell(k*1.32,.21,.30),'#4a4038',d=.018,th=0,ppu=200,flags=0); q=n.node(x=k*1.32,z=.235,d=.05); q.sheet(ell(0,0,.235),'#3b3a42',d=0,th=.07,ppu=400); q.sheet(cut(ell(0,0,.13),*[ell(.078*math.cos(a),.078*math.sin(a),.022) for a in np.linspace(0,2*math.pi,6)[:-1]]),'#e6eaee',d=.02,th=.02,ppu=500); s.wheels.append(q)
        s.set(0)
    def set(s,travel=0.,nod=0.,lift=0.):
        """travel: how far it has driven (units, to the left); nod: nose down when it brakes, degrees; lift: springs"""
        for q in s.wheels: q.rot=math.degrees(travel/.235)%360
        s.b.rot=nod; s.b.z=lift; s.snow.x=-.05*nod; return s
def self_bus(w):
    """pictogram of a bus seen from the front side: everybody can read it"""
    h=w*.80; return cut(union(rrect(-w/2,-h*.36,w,h*.86,w*.13),ell(-w*.27,-h*.38,w*.12),ell(w*.27,-h*.38,w*.12)),rrect(-w*.38,h*.02,w*.76,h*.30,w*.05),ell(-w*.30,-h*.17,w*.055),ell(w*.30,-h*.17,w*.055))
@functools.lru_cache(None)
def halo_mask(p=2.2): return mask_tex(np.clip(1-np.hypot(*np.meshgrid(np.linspace(-1,1,128),np.linspace(-1,1,128))),0,1)**p)
def halo(n,r,color='#ffb054',d=0.,x=0.,z=0.,rz=None):
    """soft light around a lamp, visible in daylight too; .gain = strength"""
    q=n.sheet(None,color,rect=(x-r,z-(rz or r),x+r,z+(rz or r)),d=d,flags=UNLIT|ADD|NOFOG|NOSHADOW,grain=-1,th=0,bevel=0); q.alpha=halo_mask(); q.gain=0.; q.visible=False; return q
def hsets(q,k): q.gain=k; q.visible=k>.004
def snowbranch(S,x,z,d,flip=1,s=1.,persims=((-1.75,-.62),),ppu=200,color='#4a3d44'):
    """bare branch with snow on it and the last persimmon"""
    b=S.node(x=x,z=z,d=d,sx=s*flip,sz=s); P=[(.3,.12),(-.8,-.45),(-1.6,-.4),(-2.4,-.75)]; Q=[(-1.0,-.42),(-1.3,-.75),(-1.7,-.95)]; U=[(-.5,-.30),(-.9,-.05),(-1.5,.10)]
    for L,w in ((P,[.12,.09,.06,.02]),(Q,[.05,.035,.012]),(U,[.05,.03,.012])): b.sheet(stroke(L,w),color,ppu=ppu,d=.0 if L is P else -.012,th=.03)
    for L,w in ((P,[.02,.075,.06,.015]),(U,[.02,.05,.015])): b.sheet(stroke([(a,c+.045) for a,c in L],w),SNOWC,ppu=ppu,d=.02 if L is P else .01,th=.04,bevel=1.4,round=.02,gcon=.06)
    for a,c in persims: q=persimmon(b,a,c-.14,.03,r=.105); q.sheet(stroke([(0,.06),(.004,.19)],.012),color,d=.0,ppu=ppu); snowcap(q,-.075,.075,.055,.045,d=.05,ppu=ppu)
    return b
# ------------------------------------------------------------------ acting helpers
def stretch(a,k=1.):
    """a sleeve that grows while the arm reaches out (only the cloth gets longer, the hand keeps its shape)"""
    if 'l0' not in a: a['l0']=(a['L1'],a['L2'])
    a['L1'],a['L2']=a['l0'][0]*k,a['l0'][1]*k; a['lo'].z=-a['L1']; a['hand'].z=-a['L2']
    for q in a['up'].sheets+a['lo'].sheets: q.sz=k
def steps(f,step,t0,t1):
    """[(time, x, foot 0/1)] every moment a foot lands, for a walk whose place is f(t) (fits film.walk)"""
    o=[]; x0=f(t0); T=np.arange(t0,t1+1e-6,1/96); D=[abs(f(t)-x0) for t in T]; k=0
    for t,d in zip(T,D):
        if d>=step*(k+.5): o.append((float(t),f(t),k%2)); k+=1
    return o
class Beam:
    """a shaft of winter sun with a few glittering flakes in it: the light that stands where he would stand"""
    def __init__(s,S,x,d,w=.62,h=3.3,lean=-22,n=16,color='#ffe6b4',seed=3):
        a=np.linspace(-1,1,96); g=np.exp(-(a/.60)**6)[None,:]*np.interp(np.linspace(1,0,192),[0,.02,.25,1],[.5,.95,1,.45])[:,None]; s.n=S.node(x=x,z=0,d=d,rot=lean); s.q=s.n.sheet(None,color,rect=(-w,-.05,w,h),flags=UNLIT|ADD|NOFOG|NOSHADOW,grain=-1,th=0,bevel=0); s.q.alpha=mask_tex(g.astype(np.float32)); s.q.gain=0; s.pool=S.node(x=x,z=.012,d=d,pitch=-90); s.pl=halo(s.pool,w*1.5,color=color,rz=w*.95)
        r=np.random.default_rng(seed); s.P=[]; e=ell(0,0,1,.8)
        for i in range(n): q=s.n.sheet(e,'#ffffff',ppu=26,wob=0,th=0,flags=NOSHADOW|NOFOG,grain=-1,bevel=0,round=.2,d=.02+.004*i,emi='#fff3d6',glow=1.2,glowlo=1.); s.P.append((q,*r.uniform(0,1,5)))
        s.h,s.w=h,w
    def set(s,t,k):
        s.q.gain=.40*k; s.q.visible=k>.01; hsets(s.pl,.5*k)
        for q,a,b,c,e,f in s.P: z=s.h*((b-t*(.045+.05*c))%1); u=.5+.5*math.sin(t*(2.2+2*e)+f*6.28); q.x=(a*2-1)*s.w*.62+.07*math.sin(t*(.7+c)+f*6); q.z=z; q.sx=q.sz=(.006+.013*e)*(.45+.75*u*u)*max(k,.01); q.visible=k>.05
class Prints:
    """footprints in the snow, one for every landed foot"""
    def __init__(s,S,L,d,color='#b9cbe8',w=.085,h=.06,dirx=1): s.L=[(t,S.node(x=x+(.10+(.09 if k else -.09))*dirx,z=.006+.0006*i,d=d+(.05 if k else -.05),pitch=-90)) for i,(t,x,k) in enumerate(L)]; [n.sheet(union(ell(-.02,0,w,h*.8),ell(.045,0,w*.62,h)),color,th=0,flags=0,ppu=200,wob=.002,gcon=.05,bevel=1.6,round=.02) for _,n in s.L]
    def set(s,t):
        for a,n in s.L: n.visible=t>=a
class Powder:
    """a handful of snow that is shaken loose at time t0 and trickles down"""
    def __init__(s,S,x,z,d,t0,n=7,w=.14,seed=0,floor=.02,up=.5,r=(.014,.034),side=.25):
        g=np.random.default_rng(seed+500); s.t0=t0; s.z=z; s.fl=floor; s.P=[]
        for i in range(n): q=S.sheet(ell(0,0,1,.8),'#ffffff',ppu=26,wob=0,th=0,flags=0,grain=-1,bevel=.6,d=d+.012*i,round=.2); q.sx=q.sz=g.uniform(*r); s.P.append((q,x+g.uniform(-w,w),g.uniform(-side,side),g.uniform(.1,up),g.uniform(0,.10),q.sx))
    def set(s,t):
        for q,x,vx,vz,dl,k in s.P:
            u=t-s.t0-dl; z=s.z+vz*u-2.1*u*u; q.visible=u>=0 and z>s.fl
            if q.visible: q.x=x+vx*u*(1-.3*u); q.z=z; q.sx=q.sz=k*(1-.35*clamp(u/.8))
def noshade(sh,t):
    """a letter that is just leaving her mouth must not darken her face"""
    for n,x,z,rot,i in sh.L:
        for q in n.sheets: q.flags=(q.flags|1) if t-sh.times[i]>.22 else (q.flags&~1)
def loud(p,k=1.45):
    """open her mouth wider than usual (call after act): she shouts now"""
    m=p.mouth
    if m in('shut','smile','sad'): return
    mx=p.turn*.117
    for q in p.feat.sheets[-(2 if m in('a','e') else 1):]: q.sx=q.sz=k; q.x=mx*(1-k); q.z=.062*(1-k)
def tail(p,t,k=1.,seed=0): p.scarfn.sheets[1].rot=k*(3.*math.sin(t*2.6+seed)+1.6*math.sin(t*4.3+seed*2))
def spring(u,f=9.,k=5.): return math.sin(u*f)*math.exp(-u*k) if u>0 else 0.
def backview(n,arms=True):
    """seen from behind with the hands in front of her (only the elbows show)"""
    n.back(True); 
    for q in n.backv.sheets[-4:]: q.visible=False
    for a in (n.armL,n.armR): a['up'].visible=arms
    return n
# >>> helpers
def aim(arm,ang): arm['hand'].rot=ang-arm['up'].rot-arm['lo'].rot                                 # direction of the hand on the picture: 0 down, 90 right, 180 up
def hand(p,arm,x,z,ang,d=None,s=1.,elbow=None):
    """key pose of an arm as in s1: wrist at (x,z) from the feet, hand pointing to `ang`, d = depth in front of the body, s = size of the hand"""
    p.reach(arm,x,z,0,elbow); aim(arm,ang); arm['hand'].sx=arm['hand'].sz=s
    if d is not None: arm['up'].d=d
def waist(p,rot,zp=.6,x=0.,z=0.): r=math.radians(rot); p.hip.rot=rot; p.hip.x=x+math.sin(r)*zp; p.hip.z=z+zp*(1-math.cos(r))   # bow from the waist
class Faces:
    """more faces for the two women: eyes 'warm' (his eyes in scene 5: open, two lights, the cheek lifts the lid), 'wink' (the eye on side `winks` is shut), 'down' (she looks down, lids half closed); mouth 'laugh' (open wide, s.jaw 0..1)"""
    winks=1; jaw=1.
    def draw_face(s):
        e,m=s.eyes,s.mouth; F=s.feat; t=s.turn; lx,lz=s.look; sq=1-.22*abs(t); X=lambda x:x*sq+t*.105
        if e in('warm','wink','down'): s.eyes='open'
        if m=='laugh': s.mouth='u'
        super().draw_face(); s.eyes,s.mouth=e,m
        def add(g,c,d,**k): q=s.S(F,g,c,d=d,wob=0,**k); F.sheets.remove(q); X_.append(q)
        X_=[]
        if e in('warm','wink'):
            for k in (-1,1):
                ex,ez=X(k*.092),.232; i=3 if k<0 else 7
                if e=='wink' and k==s.winks:
                    for q in F.sheets[i+1:i+4]: q.visible=False
                    F.sheets[i].z=-.012; add(stroke([(ex-.036,ez-.012),(ex,ez+.012),(ex+.036,ez-.012)],[.007,.0155,.007]),INKC,.0045,th=.002); add(stroke([(ex+k*.040,ez-.016),(ex+k*.056,ez-.024)],[.006,.003]),'#b87f5c',.0045,th=0,flags=0)
                else:
                    if e=='wink': F.sheets[i].z=.014
                    px,pz=ex+lx*.012,ez+lz*.010; add(ell(px+.0065,pz-.008,.0036),'#fff8ec',.007,th=0,emi='#ffffff',glow=.10,flags=0); add(stroke([(ex-.030,ez-.027),(ex,ez-.0335),(ex+.030,ez-.027)],[.003,.006,.003]),'#b87f5c',.0045,th=0,flags=0)
        if e=='down':
            for k in (-1,1):
                ex,ez=X(k*.092),.232; i=3 if k<0 else 7; px,pz=ex+lx*.014,ez-.012; L=[(ex-.036,ez+.002),(ex+lx*.004,ez+.008),(ex+.036,ez-.001)]
                for q in F.sheets[i+1:i+4]: q.visible=False
                add(clip(ell(px,pz,.0185,.0215),poly([(a,b) for a,b in curve(L,10,.5,False)]+[(ex+.05,ez-.1),(ex-.05,ez-.1)])),INKC,.0045,th=.002); add(stroke(L,[.006,.012,.006]),INKC,.0065,th=.002); add(ell(px-.006,pz+.002,.0050),'#fff8ec',.0075,th=0,emi='#ffffff',glow=.10,flags=0)
        if m=='laugh':
            [setattr(q,'visible',False) for q in F.sheets if q.color==lin('#7a2620')]; mx=X(0)+t*.012; j=max(.12,s.jaw); w=.050+.012*j; h=.020+.052*j; top=.074; g=blob([(mx-w,top+.006),(mx-w*.45,top-.004),(mx,top-.006),(mx+w*.45,top-.004),(mx+w,top+.006),(mx+w*.66,top-h*.66),(mx,top-h),(mx-w*.66,top-h*.66)])
            add(g,'#7a2620',.0045,th=.002); add(clip(ell(mx,top-h*1.02,w*.60,h*.46),g.buffer(-.003)),'#d86b62',.007,th=0,flags=0); add(stroke([(mx-w-.004,top+.010),(mx-w-.012,top+.002)],[.006,.003]),'#9a4a40',.0045,th=0,flags=0); add(stroke([(mx+w+.004,top+.010),(mx+w+.012,top+.002)],[.006,.003]),'#9a4a40',.0045,th=0,flags=0)
        F.sheets[1:1]=X_
class Wry(Faces,Wife): pass
class Nb(Faces,Neighbour): pass
def ear(p,side=-1,k=1.45,x=.276,z=.205,d=.012):
    """the big listening ear of s1e, now it peeps out of her curls"""
    n=p.head.node(x=side*x,z=z,d=d); q=p.S(n,ell(side*.012,0,.052*k,.066*k,side*-12),mix(SKIN,SKIN2,.35),d=0,bevel=1.4); inked(q,p.ppu,lambda line,dot:[line([(side*(.012+a)*k,b*k) for a,b in ((-.030,-.030),(-.004,-.044),(.024,-.020),(.026,.018),(.006,.040),(-.018,.026),(-.012,.004),(.004,-.006))],.010)],'#a8643f'); return n
def dots(*P):
    """the yellow centres of the flowers are smaller than one cell of the light map (lm=44): now and then one stays black. Finer cells for them"""
    for p in P:
        for q in p.hip.sheets:
            if tuple(q.color)==tuple(lin('#f6d77a')): q.lm=190
# <<< helpers
# >>> lane_a
def wallside6(S,x=0.,d=-.55,H=.90,snow=.13):
    """the other side of the lane in the morning: the same old stone wall, persimmon tree and roofs as in the night of the letter (s5r.across), now under snow"""
    a=S.node(x=x); rng=np.random.default_rng(5); w=a.wall=a.node(d=d); w.sheet(rrect(-7,-.1,14,H+.1,.01),'#a3abb8',d=0,ppu=110,th=.06); st=[]; rows=np.cumsum([0]+[q/4.62*(H-.03) for q in (1.12,.98,.92,.84,.76)])
    for r in range(5):
        x_=-6.9+rng.uniform(0,.2); h=rows[r+1]-rows[r]
        while x_<6.9:
            q=rng.uniform(.13,.31); ph=rng.uniform(0,.9); P=[]
            for i in range(7): b=ph+i*2*math.pi/7+rng.uniform(-.16,.16); cb,sb=math.cos(b),math.sin(b); k_=1/max(abs(cb),abs(sb))**.62; P.append((x_+q/2+cb*k_*q*.45*rng.uniform(.92,1.04),rows[r]+h*.5+.012+sb*k_*h*.43*rng.uniform(.90,1.04)))
            st.append((blob(P,8,.42),int(rng.integers(0,4)))); x_+=q+.012
    for k,c in enumerate(('#d3cdc6','#c6c2c1','#ddd5c9','#bcc1c8')): w.sheet(union(*[g for g,j in st if j==k]),c,d=.02+.003*k,ppu=170,th=.05,bevel=1.3,round=.022,wob=.004)
    tiles(w,-7,7,H+.06,2,color='#51658c',d=.20,seed=31,r=.09,rise=.07,snow=snow)
    for i,(x_,wd,h,c,rf) in enumerate(((-3.3,2.9,1.86,'#e3cfb9','#6f82a8'),(4.5,2.7,1.80,'#e0d2bd','#6f82a8'))):
        n=a.node(x=x_-wd/2,d=-2.2-.25*(i%2)); n.sheet(rrect(0,-.1,wd,h+.1,.01),c,d=0,ppu=100,th=.05); tiles(n,-.26,wd+.26,h-.02,3,color=rf,d=.42,seed=20+i,snow=.16)
    return a
def kaki6(S,x,d=-.95,s=1.,flip=1,ppu=200):
    """the persimmon tree behind the wall: bare, snow on every branch, the last fruits left for the magpies"""
    t=S.node(x=x,d=d,sx=s*flip,sz=s); br='#5a4a50'; L=[([(0,0),(.05,.9),(-.06,1.6),(-.32,2.25),(-.75,2.7)],[.20,.17,.13,.08,.03]),([(-.02,1.45),(.35,2.0),(.85,2.32),(1.4,2.42)],[.11,.08,.05,.015]),([(-.12,1.75),(-.6,1.95),(-1.15,1.92),(-1.5,1.76)],[.08,.055,.035,.012]),([(.5,2.12),(.62,2.5),(.95,2.85)],[.05,.035,.012]),([(-.42,2.4),(-.35,2.75),(-.1,3.05)],[.05,.035,.012])]
    for i,(P,w) in enumerate(L):
        t.sheet(stroke(P,w),br,ppu=ppu,d=.006*i,th=.03); Q=P[2:] if i==0 else P[1:]; t.sheet(stroke([(a-.01,b+.035) for a,b in Q],[.03]+[.045]*(len(Q)-2)+[.012] if len(Q)>2 else [.045,.012]),SNOWC,ppu=ppu,d=.03+.006*i,th=.03,bevel=1.4,round=.018,gcon=.06)
    for a,c in ((-1.16,1.80),(-.72,1.80),(1.12,2.22),(.72,2.08),(-.60,2.44),(.86,2.62)): q=persimmon(t,a,c,.07,r=.088); snowcap(q,-.06,.06,.050,.04,d=.05,ppu=ppu,seed=int(a*50))
    return t
def side6(n,x,z,h,front,dep,color,ppu=200,**k): return n.node(x=x,d=front,yaw=-90).sheet(rrect(0,z,dep,h,.004),color,d=0,th=.01,ppu=ppu,**k)     # the right cheek of a beam or post: closes the box when the gate is turned
class Gate6:
    """the low gate of s1g (same beam, same tag, same worn spot) on the morning after the snow. s.n turns, s.hang carries the tag, s.worn is the spot his forehead has polished"""
    def __init__(s,S,x=.62,d=1.30,yaw=40.,w=2.1,h=1.78,beam=1.54,ppu=300,R=460,snow=.26,eave=.27,seed=9,drifts=True,shade=True):
        n=s.n=S.node(x=x,d=d,yaw=yaw); s.beam=beam; q_=min(ppu,420); B=.12
        for k in (-1,1):
            i0,j0=len(n.sheets),len(n.kids); n.sheet(rrect(k*w/2-.09,-.02,.18,h+.05,.012),'#80563a',d=B/2,th=.02,ppu=q_,edge='#8d6243'); side6(n,k*w/2+.09,-.02,h+.05,B/2,B,'#a06f4c',q_); n.sheet(rrect(k*w/2-.13,-.02,.26,.13,.012),'#a09a92',d=B/2+.03,th=.02,ppu=160); side6(n,k*w/2+.13,-.02,.13,B/2+.03,B+.06,'#b9b3aa',160)
            if drifts: a=math.radians(yaw); mound(S,x+k*w/2*math.cos(a)+.02,d+k*w/2*math.sin(a)+.20,.62,.15,70+k)
            s.right=n.sheets[i0:]+n.kids[j0:]
        b=n.sheet(rrect(-w/2-.22,beam,w+.44,.20,.02),'#8f6345',d=B/2+.03,th=.02,ppu=ppu,edge='#8d6243'); inked(b,ppu,lambda line,dot:[line([(-w/2-.2,beam+z),(-.2,beam+z+.012),(w/2+.2,beam+z-.004)],.005,taper=False) for z in (.045,.10,.155)]+[line([(a,beam+z),(a+.12,beam+z+.006),(a+.27,beam+z)],.0035) for a,z in ((-.9,.07),(-.52,.13),(.28,.125),(.55,.07),(.86,.13))],'#5a3a26'); side6(n,w/2+.22,beam,.20,B/2+.03,B+.06,'#b07d57',q_)
        # the worn spot: darkened round the edge by years of hair oil, polished pale in the middle; soft edges, the grain runs through it
        s.worn=n.node(x=-.10,z=beam+.078,d=B/2+.034); K=600; yy,xx=np.mgrid[.10:-.10:-1/K,-.21:.21:1/K]; rr=np.hypot(xx/.158,yy/.062); gr=1-sum(a_*np.exp(-((yy-z_-.005*np.sin(xx*9+z_*40))/.0030)**2) for z_,a_ in ((.030,.55),(.009,.32),(-.018,.60),(-.040,.40)))
        for m,col,dd in ((.62*np.exp(-((rr-1.02)/.17)**2),'#5e3a24',0.),(np.clip((1.04-rr)/.09,0,1)*gr*.95,'#bb8b5d',.0015),(np.clip((.84-np.hypot((xx+.012)/.158,(yy-.004)/.062))/.30,0,1)*gr*.9,'#dbb084',.003)): q=s.worn.sheet(None,col,rect=(-.21,-.10,.21,.10),d=dd,th=0,flags=0,gcon=.05,gbump=.2); q.alpha=mask_tex(m.astype(np.float32))
        s.shine=s.worn.sheet(None,'#fff0cf',rect=(-.19,-.085,.19,.085),d=.006,flags=UNLIT|ADD|NOFOG|NOSHADOW,grain=-1,th=0,bevel=0); s.shine.alpha=halo_mask(2.0); s.shine.gain=0.
        X0,X1,Z=-w/2-.40,w/2+.40,h+.08; i0=len(n.sheets); tiles(n,X0,X1,Z,3,color='#6d727c',d=eave,seed=seed,snow=0); n.sheet(rrect(-w/2-.15,h-.05,w+.3,.10,.01),'#5f402c',d=.10,th=.02,ppu=q_); side6(n,w/2+.15,h-.05,.10,.10,.24,'#8a5f42',q_)
        g=n.node(x=X1+.030,yaw=-90); E=eave+.03; g.sheet(blob([(-E-.02,Z+.13),(-E+.05,Z+.23+snow*.62),(-.12,Z+.22+snow*.98),(.12,Z+.22+snow*.98),(E-.05,Z+.23+snow*.62),(E+.02,Z+.13),(E*.6,Z+.105),(0,Z+.112),(-E*.6,Z+.100)]),SNOWC,d=0,th=.03,ppu=min(ppu,300),round=.05,bevel=1.35,gcon=.07,wob=0)
        g=n.node(x=X1-.05,yaw=-90); g.sheet(poly([(-eave,Z-.03),(eave,Z-.03),(.05,Z+.27),(-.05,Z+.27)]),'#c9a27c',d=0,th=.02,ppu=q_); s.cap=[snowcap(n,X0-.05,X1-.02,Z+.20,snow*(1-.10*(j/2-1)**2),d=eave+.03-(2*eave+.03)*j/4,seed=seed+4,drip=.055,step=.26,ppu=min(ppu,300),th=.12) for j in range(5)]
        for q in s.cap[1:]: q.bevel=.12          # only the front slice is round: together they look like one cushion
        if not shade:     # low sun: it reaches under the eaves
            for q in n.sheets[i0:]: q.flags&=~CAST
        g=n.node(x=.605,z=beam+.035,d=B/2+.06); s.hang=g; g.sheet(union(rrect(-.205,-.085,.01,.09,0),rrect(.195,-.085,.01,.09,0)),'#3a2a22',d=0,ppu=min(ppu*2,600)); s.tag=Sign(g,'머리 조심','song-myung-400',0,-.205,.01,.62,.25,size=.155,seed=61,power=0.,glow=0.,fw=.022,R=R); s.tag.set(0,1.); s.tag.n.sheets[1].th=.02; s.tagsnow=snowcap(g,-.33,.33,-.062,.045,d=.045,seed=12,ppu=q_)
def openhand(p,arm,w=.115):
    """a hand with four fingers instead of the mitten, for the close-up: she feels the wood"""
    X=(-.034,-.0115,.0115,.034); Y=(-.108,-.124,-.121,-.104); g=union(ell(0,-.046,.050,.046),rrect(-.045,-.086,.090,.045,.012),*[stroke([(x,-.060),(x*1.10,y)],[.0235,.021]) for x,y in zip(X,Y)],stroke([(w*.28,-w*.12),(w*.60,-w*.40),(w*.66,-w*.66)],[w*.3,w*.27,w*.20])); arm['hand'].sheets.clear(); q=p.S(arm['hand'],g,p.skin,d=0,round=.010,bevel=1.2)
    inked(q,p.ppu,lambda line,dot:[line([(x,-.074),(x*1.08,-.104)],.0042) for x in (-.0228,0.,.0228)]+[line([(a-.006,-.088),(a+.006,-.089)],.0028,n=4) for a in X],'#b87f5c'); return q
def closecuff(p,arm,w=.115):
    """for the close-up: the sleeve ends flat in its cuff (and the cuff keeps its size when the sleeve is stretched: set arm['cuffn'].z=-arm['L2'])"""
    up,L1=arm['up'],arm['L1']; up.sheets.clear(); p.S(up,clip(stroke([(0,.02),(0,-L1*.5),(0,-L1)],[w*1.05,w,w*.92]),box(-1,-L1-1,1,.010)),'#d9a3ae',d=0)      # no round end above the shoulder: it would grow with the sleeve
    lo,L2=arm['lo'],arm['L2']; lo.sheets.clear(); p.S(lo,clip(stroke([(0,.01),(0,-L2*.5),(0,-L2-.02)],[w*.92,w*.9,w*.88]),box(-1,-L2,1,1)),'#d9a3ae',d=0); n=arm['cuffn']=lo.node(z=-L2,d=.006); p.S(n,rrect(-w*.50,-.022,w,.066,.014),'#f1dfe2',d=0,bevel=1.2); return n
def armhole(p):
    """for the raised right arm: the vest closes over the shoulder, so the sleeve comes out of it"""
    g=blob([(.158,.40,1),(.160,.62),(.158,.735),(.180,.795),(.240,.812),(.300,.790),(.338,.735),(.345,.62),(.352,.40,1)]); n=p.hip.node(d=.172); q=p.S(n,g,p.vestc,d=0); inked(q,p.ppu,lambda line,dot:[line([(.172,.750),(.200,.782),(.240,.792),(.290,.776),(.322,.735)],.005),line([(.15,.64),(.25,.622),(.35,.632)],.006,taper=False),line([(.15,.54),(.25,.522),(.35,.532)],.006,taper=False)],p.vestc2); n.visible=False; return n
class Trickle:
    """a pinch of loose snow runs off the roof: fine grains, one after the other, and a little white dust"""
    def __init__(s,S,x,z,d,t0,n=26,w=.10,seed=0,floor=.0,dur=.55):
        g=np.random.default_rng(seed+900); s.G=[]; s.D=[]; s.fl=floor; M=halo_mask(1.6)
        for i in range(n):
            r=.0035+.0075*g.uniform()**2.2; q=S.sheet(ell(0,0,1,.86),'#ffffff',ppu=22,wob=0,th=0,flags=0,grain=-1,bevel=.6,round=.2,d=d+.06*g.uniform(-1,1)); q.sx=q.sz=r; s.G.append((q,x+w*g.normal()*.62,z,t0+dur*g.uniform()**1.5,g.uniform(-.05,.05),1.5+55*r))
        for i in range(5): q=S.sheet(None,'#ffffff',rect=(-1,-1,1,1),d=d+.01*i,flags=UNLIT|ADD|NOFOG|NOSHADOW,grain=-1,th=0,bevel=0); q.alpha=M; s.D.append((q,x+w*g.uniform(-.7,.7),z,t0+.07*i,g.uniform(.05,.085)))
    def set(s,t):
        for q,x,z,t0,vx,vt in s.G: u=t-t0; y=z-vt*(u-(1-math.exp(-u*9.8/vt))*vt/9.8) if u>0 else z; q.visible=u>=0 and y>s.fl; q.x=x+vx*max(u,0); q.z=y
        for q,x,z,t0,r in s.D:
            u=(t-t0)/.80; q.visible=0<=u<1
            if q.visible: q.x=x+.03*u; q.z=z-.03-.42*u; q.sx=r*(.7+1.1*u); q.sz=r*(1.0+2.2*u); q.gain=.15*smooth(u/.15)*(1-u)**1.4
class Breath:
    """warm breath in the cold air: (time, x or x(t) for somebody who walks, z, d, size, direction) -> a soft white puff that grows, drifts and is gone after .9 s"""
    LV=8
    def __init__(s,S,L,life=.95):
        g=cloud(0,0,.10,.07,9,.34,seed=7); a,b=raster(g,260); a=gaussian_filter(np.pad(a,14),5.); x0,z0,x1,z1=b; p=14/260*(x1-x0)/(x1-x0); s.life=life; s.P=[]; s.A=[mask_tex(a*k) for k in np.linspace(.08,.72,s.LV)]
        for t0,x,z,d,k,dr in L: q=S.sheet(None,'#ffffff',rect=(x0-p,z0-p,x1+p,z1+p),d=d,flags=NOSHADOW|NOAO,grain=-1,th=0,bevel=0); q.visible=False; s.P.append((q,t0,x,z,k,dr))
    def set(s,t):
        for q,t0,x,z,k,dr in s.P:
            u=(t-t0)/s.life; q.visible=0<=u<1
            if q.visible: e=out(u,2.2); q.x=(x(t) if callable(x) else x)+dr*k*(.05+(.40 if callable(x) else .24)*e); q.z=z+k*(.02*e+.10*u*u); q.sx=q.sz=k*(.35+1.05*e); q.rot=dr*-14*u; q.alpha=s.A[int(min(s.LV-1,s.LV*(u/.18 if u<.18 else (1-(u-.18)/.82)**1.3)))]
class Trail:
    """footprints on a path d=f(x): L=[(time, x, foot 0/1)]; bigger and deeper than Prints, turned along the path"""
    def __init__(s,S,L,path,color='#93abd6',rim='#ffffff',size=1.,dirx=1):
        s.L=[]
        for i,(t,x,k) in enumerate(L):
            e=.02; a=math.degrees(math.atan2(-(path(x+e)-path(x-e)),2*e)); n=S.node(x=x+(.05 if k else -.05)*0,z=.006+.0004*(i%9),d=path(x)+(.085 if k else -.085),pitch=-90,rot=a,sx=size*dirx,sz=size); g=union(ell(-.045,0,.050,.044),ell(.040,0,.062,.052),rrect(-.05,-.030,.09,.060,.02)); n.sheet(g.buffer(.014),rim,th=0,flags=0,ppu=220,wob=.003,gcon=.05,bevel=1.5,round=.02); n.sheet(g,color,d=.0008,th=0,flags=0,ppu=220,wob=.003,gcon=.05,bevel=1.5,round=.02); s.L.append((t,n))
    def set(s,t):
        for a,n in s.L: n.visible=t>=a
class Frost:
    """crumbs of snow that sit on the worn spot; her hand wipes them off one after the other and they trickle down from there. path(t) -> place of the hand along the beam"""
    def __init__(s,S,x,z,d,yaw,path,t0,t1,n=34,seed=0,floor=.5):
        g=np.random.default_rng(seed+950); cy,sy=math.cos(math.radians(yaw)),math.sin(math.radians(yaw)); s.fl=floor; s.G=[]; s.D=[]; T=np.arange(t0,t1+.001,1/24); M=halo_mask(1.6)
        for i in range(n):
            a=2*math.pi*g.uniform(); k=g.uniform(.25,1)**.5; u,v=.150*k*math.cos(a),.056*k*math.sin(a); r=.0032+.0068*g.uniform()**1.8; early=i%5<3
            if early: tr=t0+.05+(t1-t0+.05)*(i+.5)/n; on=i%2==0; u=path(tr)+(float(g.choice([-.030,-.008,.012,.034])) if on else .060)+g.uniform(-.008,.010); v=(-.092 if on else -.050)+g.uniform(-.006,.010)      # these come out from under the hand, in front of the sleeve and to the right of it
            else: tr=max(t0+.02,next((t for t in T if path(t)>=u-.066),t1)+g.uniform(-.03,.05))        # these lie on the wood until the edge of the hand reaches them
            q=S.sheet(ell(0,0,1,.86),'#ffffff',ppu=22,wob=0,th=0,flags=0,grain=-1,bevel=.6,round=.2,d=d+u*sy+.008+(.155+.03*g.uniform() if early else .012*g.uniform())); q.sx=q.sz=r; s.G.append((q,x+u*cy,z+v,tr,g.uniform(-.03,.09),.52+34*r,early))
        for i,t in enumerate(np.linspace(t0+.05,t1,5)): q=S.sheet(None,'#ffffff',rect=(-1,-1,1,1),d=d+.05+.01*i,flags=UNLIT|ADD|NOFOG|NOSHADOW,grain=-1,th=0,bevel=0); q.alpha=M; s.D.append((q,x+path(t)*cy,z-.03,t,.055))
    def set(s,t):
        for q,x,z,t0,vx,vt,h in s.G: u=max(0,t-t0); y=z-vt*(u-(1-math.exp(-u*9.8/vt))*vt/9.8); q.visible=t>0 and y>s.fl and (u>0 or not h); q.x=x+vx*u; q.z=y
        for q,x,z,t0,r in s.D:
            u=(t-t0)/.7; q.visible=0<=u<1
            if q.visible: q.x=x+.02*u; q.z=z-.30*u; q.sx=r*(.6+1.0*u); q.sz=r*(.8+1.8*u); q.gain=.11*smooth(u/.15)*(1-u)**1.4
# <<< lane_a
# >>> s6a
@shot('s6a',exp=1.08,sat=1.16)
def s6a(c):
    """the first daylight. Three pictures: she walks to the gate (0), reads the tag and touches the place his forehead has polished (C1), goes on and ducks her head under the beam, as he always told her (C2)"""
    S,R=lane6(c,ts=1.); C1,C2=29/12-1e-6,66/12-1e-6; TT,TL_=3.64,4.88; X0,X1,X2=-1.62,.04,.27
    for k in ('pharm','tofu','salon'): R[k].visible=False
    R['rice'].x=-4.31; W=wallside6(S); tr=kaki6(S,-1.55); sun=next(k for k in S.kids if hasattr(k,'disc')); sun.x,sun.z=.75,-1.45
    for i,(x,w_,h) in enumerate(((-2.1,1.7,.26),(-.2,2.2,.20),(1.9,1.9,.24),(3.4,1.6,.30))): mound(S,x,-.18+.05*(i%2),w_,h,60+i)
    path=lambda x:1.30+(.40*((.1-x)/1.85)**1.4 if x<.1 else -.22*((x-.1)/1.8)**1.2); STP=.38
    fA=lambda t:X0+(X1-X0)*(1-(1-clamp(t/2.28))**1.25); fC=lambda t:X2+1.25*max(0,t-C2)
    # wide: the gate, a small figure, one line of footprints
    gA=Gate6(S,yaw=40.,shade=False); w=Wry(S,x=X0,d=1.7,ppu=420); w.scarfn.visible=True
    ST=steps(fA,STP,.0,2.4); SC=[(C2+STP*k/1.25,X2+STP*k,k%2) for k in range(1,5)]; old=[(-1,X0-STP*(i+.5),(i+1)%2) for i in range(6)]; tr1=Trail(S,old+ST,path,size=1.2); tr2=Trail(S,[(C2-1,X1-.01,1),(C2-1,X1+.03,0),(C2-1,X2,0)][::2]+SC,path,size=1.2)
    for t,x,k in ST: c.snd('step_snow',t,.62,clamp(x/3,-1,1),'one pair of feet in fresh snow, alone')
    c.snd('step_snow',2.29,.42,.02,'the second foot: she stops')
    for t,x,k in SC: c.snd('step_snow',t,.62,clamp(x/3,-1,1),'she goes on, a little lighter')
    c.snd('breath',.40,.55,-.4,'her breath in the cold air'); c.snd('cloth',3.28,.4,0,'she stretches up on tiptoe'); c.snd('tap',TT,.22,.05,'fingertips on the old wood, very soft'); c.snd('whoosh',TT+.20,.10,.05,'a few crumbs of snow trickle from under her hand'); c.snd('cloth',TL_,.25,0,'the arm comes down')
    # close: the same gate, turned a little more towards us
    gB=Gate6(S,x=.62,d=1.30,yaw=24.,ppu=900,R=1100,drifts=False,shade=False); b=Wry(S,x=-.05,d=1.30,ppu=900); b.scarfn.visible=True; openhand(b,b.armR); closecuff(b,b.armR); ah=armhole(b); dots(w,b)
    for q in gB.right: q.visible=False
    SW=lambda t:-.072+.150*ramp(t,TT+.14,4.76); OX,OZ,OD,CY,SY=.4904,1.618,1.345,math.cos(math.radians(24)),math.sin(math.radians(24)); pw=Frost(S,OX,OZ,OD,24,SW,TT,4.76,n=60); br=Breath(S,[(.40,lambda t:fA(t)+.12,.86,1.72,1.0,1),(1.55,lambda t:fA(t)+.12,.86,1.50,1.0,1),(2.60,.055,.872,1.45,1.05,1),(6.47,lambda t:fC(t)+.12,.86,1.30,1.0,1)])
    def hip_(X,Z): a=math.radians(-b.hip.rot); dx,dz=X-b.root.x,Z-b.hip.z; return dx*math.cos(a)-dz*math.sin(a),(dx*math.sin(a)+dz*math.cos(a))/b.hip.sz      # a place on the stage as her arms see it
    def up(t):
        p=twos(t); B=C1<=t<C2; sun.visible=R['rice'].visible=t<C2; gA.n.visible=w.root.visible=not B; gB.n.visible=b.root.visible=B; tr1.set(p if not B else -9); tr2.set(p if not B else -9); br.set(p); pw.set(p if B else -9)
        if not B:
            x=fA(p) if p<C2 else fC(p); w.root.x=x; w.root.d=path(x); stand(w); w.behind(); w.hip.sz=1; w.armR['hand'].sx=w.armR['hand'].sz=1; tail(w,p,1.); dk=0; w.neck.z=.80; w.feat.z=0
            if p<2.28: walk(w,p,x-X0,step=STP,sway=2.8,lift=.045)
            elif p>=C2: walk(w,p,x-X2+STP*.5,step=STP,sway=3.0,lift=.05); dk=ramp(x,.30,.66)*(1-ramp(x,1.12,1.42)); w.neck.rot=-7*dk; w.neck.z=.80-.060*dk; w.feat.z=-.016*dk; w.hip.rot-=4*dk
            else: breathe(w,p); w.hip.rot=1.4*spring(p-2.28,11,6)
            lk=ramp(p,2.16,2.34) if p<C2 else 0; w.neck.rot=3.5*lk if p<C2 else w.neck.rot
            if p>=C2: hand(w,w.armR,.287,.758+.004*math.sin(p*5),260,.105,1.14,elbow=-1)
            act(w,p,turn=.45+.1*lk,look=(1,.05+1.1*lk),eyes='smile' if dk>.55 else 'warm',mouth_='shut' if p<C2 else 'smile',brow=.3*lk,seed=9,blink=False)
            z=smoother(t/C1) if p<C2 else smooth((t-C2)/(c.dur-C2)); look(S,-.14+.03*z,3.10,11.-.15*z,-.14+.03*z,1.22,.9,fov=36,ap=.03,focus=9.9) if t<C2 else look(S,.38+.24*z,2.50,11.,.38+.24*z,1.20,.9,fov=31,ap=.03,focus=9.8)
        else:
            stand(b); stretch(b.armR); b.armR['cuffn'].z=-b.armR['L2']; b.armR['hand'].sx=b.armR['hand'].sz=1; an=ramp(p,3.05,3.17)*(1-ramp(p,3.19,3.30)); k=over(clamp((p-3.18)/.32),1.1)*(1-ramp(p,TL_+.02,TL_+.30))
            b.hip.z=.10*k-.022*an; b.hip.sz=1+.03*k+.003*math.sin(p*2.2); b.hip.rot=-2.2*k; b.neck.rot=kf(p,(C1,1.5),(2.62,5.),(3.10,4.5),(TT,6.5),(4.05,6.5),(4.62,3.),(TL_,3.),(TL_+.28,1.)); b.feat.z=kf(p,(C1,.0),(2.62,.012),(TL_+.2,.012),(5.42,.006)); b.behind(); tail(b,p,.6)
            # her hand: up beside the head, stops shyly under the spot, lays itself flat on it, strokes it once from end to end, comes down on his scarf
            ah.visible=3.20<p<TL_+.13; b.scarfn.x=0.
            if p>3.16:
                sw=SW(p); T_=hip_(OX+CY*sw,OZ-.084); N_=(T_[0]-.010,T_[1]-.105); m=0.; bz=lambda u,A,B_,C_:tuple((1-u)**2*q+2*u*(1-u)*r+u*u*v for q,r,v in zip(A,B_,C_))
                if p<TL_+.01: u=1-(1-clamp((p-3.16)/.30))**1.8; hx,hz=bz(u,(.33,.50),(.66,.98),N_); m=ramp(p,TT-.10,TT); hx+=(T_[0]-N_[0])*m; hz+=(T_[1]-N_[1])*m; an_=20+152*u+kf(p,(TT-.1,0.),(TT,4.),(TT+.16,4.),(TT+.45,13.),(4.50,10.),(4.76,-2.))
                else: u=ramp(p,TL_,TL_+.26); hx,hz=bz(u,T_,(.56,.93),(.287,.758)); an_=170+90*u; m=1-ramp(p,TL_,TL_+.10)
                stretch(b.armR,max(1.,math.hypot(hx-b.armR['x'],hz-b.armR['z'])*1.012/.37)); b.armR['cuffn'].z=-b.armR['L2']; hand(b,b.armR,hx,hz,an_,.146 if p<TL_+.13 else .105,1.16,elbow=1 if p<3.3 else -1); b.armR['hand'].d=-.006+(-.085+SY*sw)*m; b.armR['hand'].yaw=-24*m      # the palm lies flat on the turned beam
            lk=kf(p,(C1,(.95,.95)),(2.66,(.95,.95)),(2.90,(1.35,.85)),(3.00,(1.35,.85)),(3.10,(.85,1.55)),(5.6,(.85,1.55))); ey='shut' if 2.95<=p<3.06 else 'smile' if 4.0<=p<TL_-.04 else 'warm'
            act(b,p,turn=kf(p,(C1,.45),(2.6,.55),(3.0,.55),(3.2,.42),(5.6,.42)),look=lk,eyes=ey,mouth_='smile' if p>=3.83 else 'shut',brow=kf(p,(C1,.2),(2.6,.6),(3.8,.6),(4.1,.35),(TL_,.35),(5.1,.55)),seed=2,blink=False)
            gB.shine.gain=.04+.26*ramp(p,TT+.10,4.6)*(1-.35*ramp(p,4.95,5.45)); gB.hang.rot=2.0*spring(p-TT,7,1.8); z=smooth((t-C1)/(C2-C1)); look(S,.525+.015*z,1.28,6.2-.28*z,.525+.015*z,1.262+.012*z,1.3,fov=25.2,ap=.045,focus=4.87-.28*z)
    return up
# <<< s6a
class HeadTurn:
    """seen from behind she turns her head: on that side a cheek, the tip of her nose and her glasses come out from behind the curls. set(k): -1 to the left .. 0 straight at the board .. 1 to the right"""
    def __init__(s,p):
        s.p=p; s.N=[]; s.b0=p.backhair.x; s.h0=p.hairb.x
        for k in (-1,1):
            n=p.head.node(d=.030); m=lambda L:blob([(k*q[0],)+tuple(q[1:]) for q in L]); p.S(n,m([(.10,.02),(.24,.035),(.335,.095),(.372,.175),(.384,.205),(.366,.245),(.360,.31),(.33,.38),(.10,.40)]),p.skin,d=0,bevel=1.1)
            p.S(n,ell(k*.300,.128,.044,.040),BLUSH,d=.006,th=.003,wob=0,bevel=.3); p.S(n,blob([(k*.355,.225),(k*.398,.196),(k*.412,.172),(k*.385,.155),(k*.350,.160)]),SKIN2,d=.004,th=.008,wob=0,bevel=1.2)
            p.S(n,stroke([(k*.348,.246),(k*.356,.230),(k*.352,.214)],[.008,.016,.008]),INKC,d=.007,th=.002,wob=0); p.S(n,cut(ell(k*.350,.230,.034,.060),ell(k*.350,.230,.023,.049)),'#6a4a3a',d=.013,th=.006,wob=0); p.S(n,stroke([(k*.17,.262),(k*.322,.240)],.011),'#6a4a3a',d=.012,th=.006,wob=0)
            s.N.append((k,n))
        def curls(line,dot):
            for i,(x,z) in enumerate(((-.23,.30),(-.12,.27),(.01,.30),(.14,.27),(.25,.29),(-.26,.19),(-.16,.17),(-.04,.19),(.08,.17),(.19,.18),(.27,.18),(-.17,.07),(-.06,.08),(.05,.06),(.16,.07))): p_=i*2.1; f=1 if i%2 else -1; line([(x+f*math.cos(p_+t)*.040*(1-t/8),z+math.sin(p_+t)*.040*(1-t/8)) for t in np.linspace(0,5.4,11)],.0085)
        inked(p.backhair,p.ppu,curls,'#5a534e')       # nothing but curls: the back of a head
    def set(s,t,up=0.):
        for k,n in s.N: a=clamp(t*k); n.visible=a>.02; n.x=-k*.115*(1-a); n.z=.012*up
        s.p.backhair.x=s.b0-.040*t; s.p.hairb.x=s.h0-.052*t; s.p.cap.x=-.012*t; s.p.cap.rot=2.5*t
@shot('s6b',exp=1.04,sat=1.16)
def s6b(c):
    S,R=lane6(c,ts=0.); st=Stop(S); br=snowbranch(S,1.98,3.10,3.4,s=.62); A,B=2.45,3.60
    a=Neighbour(S,x=-2.3,d=1.45,ppu=460); backview(a); ht=HeadTurn(a); w=Wry(S,x=-4.8,d=1.02,ppu=420); w.scarfn.visible=True; b=Neighbour(S,x=-2.62,d=1.30,ppu=760); bandage(b,b.armR); R['signs']['미용실'].n.visible=False; XC=-3.02
    fx=lambda t: kf(t,(.30,-2.42),(1.00,-1.70),(1.42,-1.70),(2.15,-2.52)); ST=steps(fx,.26,.30,1.0)+steps(fx,.26,1.42,2.15); old=Prints(S,[(-1,-2.9+.21*i,i%2) for i in range(7)]+[(-1,-1.75+.17*i,i%2) for i in range(4)],1.62); pr=Prints(S,ST,1.45)
    fw=lambda t:-4.84+.66*(1-(1-clamp(t/1.30))**1.5); SW=steps(fw,.30,0,1.3); pw=Prints(S,[(-1,-5.3+.2*i,i%2) for i in range(3)]+SW,1.02)      # the wife comes along the lane and stops: somebody stands there who does not know which way
    for t,x,k in ST: c.snd('step_snow',t,.4,clamp(x/3,-1,1),'small undecided steps')
    for t,x,k in SW: c.snd('step_snow',t,.28,-.95,'other steps from the left; they stop')
    c.snd('cloth',A+.15,.5,0,'she plucks at the clean bandage'); [c.snd('step_snow',4.35+.27*i,.30+.12*i,-.9,'brisk steps coming from the left, off screen') for i in range(4)]; c.snd('cloth',4.62,.4,-.1,'the hand disappears behind her back')
    def up(t):
        p=twos(t); 
        for g in R['signs'].values(): pass
        a.root.visible=w.root.visible=t<A; b.root.visible=t>=A; old.set(p if t<A else -9); pr.set(p if t<A else -9); pw.set(p if t<A else -9)
        if t<A:     # from behind: a small woman and a big board, only the numbers can be read
            st.n.sx=st.n.sz=1.30; x=fx(p); a.root.x=x; stand(a); mv=p<1.0 and p>.3 or 1.42<p<2.15
            if mv: walk(a,p,abs(x-(-2.42 if p<1.2 else -1.70)),step=.26,sway=2.6)
            else: breathe(a,p)
            up_=kf(p,(0,.6),(.3,0),(.95,0),(1.12,1),(1.36,1),(1.5,0),(2.1,0),(2.28,1)); a.neck.rot=(-11 if .9<p<1.6 else 11)*up_; a.hip.rot+=(-2.5 if .9<p<1.6 else 2.5)*up_; a.cap.z=-.03*up_; a.head.z=.012*up_; a.behind()
            ht.set(kf(p,(0,-1.),(.17,-1.),(.42,1.),(.92,1.),(1.08,.0),(1.17,.0),(1.33,1.),(1.42,1.),(1.67,-1.),(2.00,-1.),(2.17,.75),(2.45,.75)),up_)
            if not mv:   # from one foot to the other
                q=math.sin((p-(0 if p<.35 else 1.0 if p<1.5 else 2.15))*2*math.pi/.58); a.hip.rot+=2.4*q; a.hip.x=.016*q; a.hip.z=.010*abs(q); L_=a.legs[1 if q<0 else 0]; L_.z=L_._z+.022*abs(q); L_.rot=(5 if q<0 else -5)*abs(q)
            else: a.hip.x=0
            xw=fw(p); w.root.x=xw; stand(w); w.behind(); tail(w,p,.8); lw=ramp(p,1.38,1.58)
            if p<1.30: walk(w,p,xw-fw(0),step=.30,sway=2.8); w.neck.rot=0
            else: breathe(w,p); w.hip.rot=-1.6*spring(p-1.30,11,6)-1.2*lw; w.neck.rot=5.*lw
            act(w,p,turn=.5,look=(1,.05+.25*lw),eyes='warm',mouth_='shut' if p<1.75 else 'smile',brow=.6*lw,seed=9,blink=False)
            z=t/c.dur; look(S,-1.78+.05*z,1.75,11.7-.6*z,-1.78+.05*z,1.50,.6,fov=31,ap=.03,focus=10.2-.6*z)
        else:
            st.n.sx=st.n.sz=1.; b.root.x=XC; stand(b)
            if t<B:   # the hand
                u=p-A; b.front(b.armR,True,.10); b.front(b.armL,True,.080); tug=math.sin(math.pi*clamp((u-.25)/.22))+.8*math.sin(math.pi*clamp((u-.62)/.2)); b.reach(b.armR,.085,.605+.006*tug,h=8-9*tug); b.reach(b.armL,-.115+.012*tug,.545+.012*tug,h=22-10*tug,elbow=-1)
                act(b,p,eyes='sad',turn=.05,look=(0,-1),seed=5,blink=False); b.neck.rot=0; z=(t-A)/(B-A); look(S,XC,.72,4.05-.10*z,XC,.62,1.35,fov=19,ap=.02,focus=2.7-.1*z)
            else:     # who can she ask? ... somebody is coming: hide it
                u=p-B; hide=ramp(p,4.55,4.80); st_=over(ramp(p,4.42,4.62,lambda x:x)) if p>4.42 else 0; b.armR['up'].d=.10 if hide<.5 else -.03; b.armL['up'].d=.08 if hide<.5 else -.03
                b.reach(b.armR,.085+.24*hide,.605-.12*hide,h=8) if hide<1 else b.bend(b.armR,16,-70); b.reach(b.armL,-.115-.21*hide,.545-.06*hide,h=22*(1-hide),elbow=-1) if hide<1 else b.bend(b.armL,-16,70)
                lk=kf(p,(B,.9),(B+.30,.9),(B+.42,-.9),(4.40,-.9),(4.50,-1),(5.0,-1),(5.10,.2),f=smooth); b.root.z=.05*math.sin(math.pi*clamp((p-4.42)/.16)); b.hip.sz=1+.03*hide
                act(b,p,eyes='wide' if 4.42<p<5.0 else 'open',turn=lk*.55 if p<5.02 else .15,look=(lk,.1 if p<5.02 else .9),mouth_='shut' if p<5.05 else 'smile',brow=.6 if p<5.02 else .9,seed=5,blink=p<4.2); b.neck.rot=-3*lk*(p<5.02); z=(t-B)/(c.dur-B); look(S,-2.47,1.24,7.2-.2*z,-2.47,1.30,1.1,fov=28,ap=.035,focus=5.85-.2*z)
    return up
@shot('s6c',exp=1.04,sat=1.16)
def s6c(c):
    S,R=lane6(c,ts=0.); st=Stop(S); T=c.syl('w5'); L=R['signs']['행복약국'].L; X1=-1.30
    w=Wife(S,x=X1,d=1.38); w.scarfn.visible=True; n=Neighbour(S,x=-2.50,d=1.22); bandage(n,n.armR)
    sh=Shout(S,'행복약국',T,(X1+.26,.92),[(-.38,1.00,.42,-7),(.07,.86,.44,5),(.54,.97,.42,-4),(1.00,.85,.46,8)],d=1.85)
    for g in L: g.glow0=1.9; g.power=1.15; g.halo=.38; g.aura=halo(g.hang,.62,d=-.02)
    br=snowbranch(S,1.98,3.10,3.4,s=.62)
    pw=[Powder(S,-.675+.45*i,1.98,.80,T[i]+.03,seed=i) for i in range(4)]
    fx=lambda t: -3.42+(X1+3.42)*(1-(1-clamp(t/1.40))**1.35); ST=steps(fx,.36,0,1.4); pr=Prints(S,ST,1.38)
    for t,x,k in ST: c.snd('step_snow',t,.7,clamp(x/3,-1,1),'her quick steps in the snow; the last one at 1.4, then one second of nothing')
    for i,t in enumerate(T): c.snd('pop',t,.9,-.2+.2*i,'orange letter'); c.snd('lamp_on',t,.6,-.2+.13*i); c.snd('fold',t+.06,.8,-.2+.13*i,'the lantern becomes readable'); c.snd('whoosh',t+.15,.15,-.2+.13*i,'a little snow slides off the lantern')
    def up(t):
        p=twos(t); x=fx(p); w.root.x=x; stand(w); stand(n)
        if p<1.4: walk(w,p,x-fx(0),step=.36)
        k=over(ramp(p,2.16,2.48,lambda x:x),1.5) if p>2.16 else 0; an=ramp(p,1.98,2.14)*(1-ramp(p,2.16,2.30)); pu=sum(math.exp(-(p-x)*8) for x in T if p>=x)
        stretch(w.armR,1+.85*clamp(k)); w.behind(); 
        if k>0: w.armR['up'].d=-.012; w.bend(w.armR,16+122*k+4*pu,-70+60*k)
        w.hip.sz=1+.055*clamp(k)-.05*an+.02*pu; w.hip.rot+=3.2*k-2.5*an+1.2*pu; w.neck.rot=4*k-2.5*pu-3*an; tail(w,p,1+.8*pu)
        peek=1.62<=p<2.02; act(w,p,turn=.10 if peek else .45+.2*k,look=(-1,0) if peek else (.8,.5*k),mouth_=mouth('w5',p-c.at('w5'),rest='smile' if 1.7<p else 'shut'),brow=.5*k,seed=2,blink=not(1.5<p<2.6)); loud(w); breathe(w,p) if k<=0 and an<=0 else None
        # the neighbour: follows her with her eyes, starts, then reads along from lantern to lantern
        j=sum(1 for a in T if p>=a+.12); u=p-T[0]; jump=max(0,math.sin(math.pi*clamp(u/.24)))*.10 if u>0 else 0; n.root.z=jump; dx=clamp((x+2.50)/1.2,-1,1)
        n.hip.rot=(4.5*math.exp(-u*3.2)*math.cos(u*6) if u>0 else 0); n.neck.rot=(3*math.exp(-u*4) if u>0 else 0)+(-1.5*j if j else 0)
        act(n,p,eyes='wide' if j or u>0 else 'open',turn=(.35+.10*j) if j else .30*dx,look=(.65+.08*j,.9) if j else (dx,.1),mouth_='shut' if u<0 else ('o' if p<T[1]+.35 else ('smile' if j>=4 else 'shut')),brow=.8 if u>0 else .15,seed=5,blink=not(-.3<u<.6)); breathe(n,p)
        for i,g in enumerate(L):
            v=p-T[i]; g.set(0 if v<0 else (.7 if v<.05 else 1.35-.35*clamp((v-.05)/.3)),0 if v<.04 else clamp((v-.04)/.42)); g.hang.rot=6*spring(v,8,2.2); hsets(g.aura,0 if v<0 else .55*(1.5-.5*clamp(v/.35)+.03*math.sin(p*3+i))); q=g.snow; y=v-.03; q.visible=y<.20; q.z=g.h/2+.062+(1.5*y-7*y*y if y>0 else 0); q.rot=60*y if y>0 else 0; q.d=.075+(.05 if y>0 else 0)
        for q in pw: q.set(p)
        sh.set(p); noshade(sh,p); pr.set(p); z=smoother((t-1.32)/1.22); y=smooth((t-2.3)/4.1); D=10.9-2.15*z-.20*y; X_=-.80+.14*z+.02*y; look(S,X_,1.50,D,X_,1.62-.06*z,.6,fov=33.5,ap=.045,focus=D-1.5)      # in the second of silence the camera comes closer: this is her shout
    return up

class Fly:
    """shouted letters that fly out of her mouth, knock on the board and drop: where they hit, the strokes jump into place"""
    def __init__(s,S,text,times,mouth,spots,size=.23,d0=1.62,d1=.66,font='jua-400',ppu=520,lag=.15,arc=.16):
        s.L=[]; s.arc=arc; s.T=times; s.m=mouth; s.sp=spots; s.d0,s.d1,s.lag=d0,d1,lag
        for i,ch in enumerate(text):
            g=affinity.scale(letter(ch,font),size,size,origin=(0,0)); n=S.node(); n.sheet(g.buffer(size*.06,quad_segs=8),'#fff1dc',d=0,ppu=ppu,wob=0,th=.014,round=.012); n.sheet(g,PERSIMMON,d=.02,ppu=ppu,wob=0,th=.02,round=.014,bevel=1.3,emi=PERSIMMON,glow=.14,glowlo=1.); n.visible=False; s.L.append(n)
            for q in n.sheets: q.flags|=PUPPET
    def hit(s,i): return s.T[i]+s.lag
    def set(s,t):
        for i,n in enumerate(s.L):
            u=t-s.T[i]; x1,z1=s.sp[i]; r=rnd('fly',i,round(x1*100)); n.visible=0<=u<1.5
            if not n.visible: continue
            if u<s.lag: a=u/s.lag; b=a*a*(3-2*a); n.x=s.m[0]+(x1-s.m[0])*b; n.z=s.m[1]+(z1-s.m[1])*b+s.arc*math.sin(math.pi*a); n.d=s.d0+(s.d1-s.d0)*b; n.sx=n.sz=.45+.75*a; n.rot=-50*(1-a); n.yaw=0; n.pitch=0
            else:
                v=u-s.lag; q=max(0,v-.10); n.x=x1+(r.uniform(-.05,.05))*q; n.z=z1+.55*q-2.6*q*q; n.d=s.d1+min(.5,1.9*q); n.sx=n.sz=1.2-.2*clamp(v/.08); n.rot=q*r.uniform(-90,90); n.yaw=50*math.sin(q*7+i)*min(1,q*4); n.pitch=-20*min(1,q*2)
@shot('s6d',exp=1.04,sat=1.16)
def s6d(c):
    S,R=lane6(c,ts=0.); st=Stop(S); ZB=-.33; st.n.z=ZB; st.header(1.); R['pharm'].x+=.80; st.sign.visible=False; st.mast.visible=False; R['signs']['행복약국'].set(1,1); nopots(R); L=R['signs']['행복약국'].L
    for g in L: g.snow.visible=False; g.glow0=1.7; g.power=.9; g.halo=.3; g.set(1,1); g.aura=halo(g.hang,.62,d=-.02); hsets(g.aura,.5)
    T=c.syl('w6'); X=-2.10; w=Wife(S,x=-.98,d=1.24,ppu=560); w.scarfn.visible=True; n=Nb(S,x=-3.10,d=1.20,ppu=560); bandage(n,n.armR); n.front(n.armR); dots(n); mit,pt=pointhand(w,w.armL)
    RZ=[st.rows[i].z+ZB for i in range(3)]; W3=[T[2:5],T[7:9],T[11:13]]; NM=[T[0],T[5],T[9]]; F=[]; ly=lambda nm:[a[1] for a in glyph.layout(nm,'jua-400',.205,track=st.TR)]      # each orange letter lands exactly on its written one
    for i,(nm,q) in enumerate(zip(st.NAMES,W3)): F.append(Fly(S,nm,q,(-1.12,.88),[(X+.13+a,RZ[i]) for a in ly(nm)],arc=(.16,.20,.42)[i]))
    for i in range(3): c.snd('tap',NM[i],.35,0,'finger points at the number'); [c.snd('pop',t,.6,.2,'small orange letter flies to the board') for t in W3[i]]; [c.snd('fold',f_,.9,0,'the word on the board becomes readable') for f_ in [F[i].hit(k) for k in range(len(W3[i]))]]
    c.snd('cloth',5.35,.25,-.5,'the bandaged hand slips behind her back')
    rel=T[12]+.10; st.rows[0].d+=.001
    # where the wrist has to be so that the finger tip ends right behind the word, as the camera sees it (her hand is nearer than the board)
    AN=(246.,262.,276.); TIPX=(-1.57,-1.67,-1.67); K_=1.117; LF=.196*1.30; WP=[(-2.07+(TIPX[i]+2.07)/K_+.98-LF*math.sin(math.radians(AN[i])),1.32+(RZ[i]-1.32)/K_+LF*math.cos(math.radians(AN[i]))) for i in range(3)]
    def up(t):
        p=twos(t); stand(w); stand(n); breathe(w,p)
        RT=kf(p,(.20,1.5),(.46,3.5),(NM[1]-.3,3.5),(NM[1],2.),(NM[2]-.3,2.),(NM[2],1.))
        # W points at each line, the other hand on her hip: a real market crier
        hx,hz=kf(p,(.08,(-.30,.52)),(.22,(-.40,.72)),(.48,WP[0]),(NM[1]-.30,WP[0]),(NM[1]-.02,WP[1]),(NM[2]-.30,WP[1]),(NM[2]-.02,WP[2]),(5.60,WP[2]),(5.90,(-.33,.62)),(6.1,(-.30,.55))); an=kf(p,(.08,340.),(.22,250.),(.48,AN[0]),(NM[1]-.30,AN[0]),(NM[1]-.02,AN[1]),(NM[2]-.30,AN[1]),(NM[2]-.02,AN[2]),(5.60,AN[2]),(5.90,335.),(6.1,350.)); po=.16<p<5.76; pt.visible=po
        for q in mit: q.visible=not po
        tip=.09*ramp(p,.24,.46)*(1-ramp(p,NM[1]-.3,NM[1])); w.hip.z=tip; w.root.z=0; pk=sum(math.sin(math.pi*clamp((p-a)/.16)) for a in NM); ja=math.radians(an); hx+=.034*pk*math.sin(ja); hz-=.034*pk*math.cos(ja); r_=math.radians(-RT); hz-=tip; hx,hz=hx*math.cos(r_)-hz*math.sin(r_),(hx*math.sin(r_)+hz*math.cos(r_))/w.hip.sz
        need=math.hypot(hx-w.armL['x'],hz-w.armL['z']); stretch(w.armL,max(1.,(need*1.015)/.37)); w.armL['up'].d=-.012; w.reach(w.armL,hx,hz,elbow=1); aim(w.armL,an-RT); w.armL['hand'].sx,w.armL['hand'].sz=(-1.30,1.30) if po else (1.,1.);  w.armR['up'].d=.03; w.reach(w.armR,.285,.44,h=20,elbow=1)
        pu=sum(math.exp(-(p-x)*8) for q in W3 for x in q if p>=x); w.neck.rot=3.5-2*pu; w.hip.rot=RT
        away=ramp(p,5.50,5.56); act(w,p,turn=-.45 if p<5.75 else -.15,look=(-1,.25) if p<5.42 else ((-1,-1) if p<5.80 else (-.3,.3)),mouth_=mouth('w6',p-c.at('w6'),rest='smile'),eyes='open' if p<5.88 else 'smile',brow=.35,seed=2,blink=p<5.2); loud(w,1.35); tail(w,p,.7)
        lv=[[clamp((p-F[i].hit(k))/.26) if p>F[i].hit(k) else 0. for k in range(len(W3[i]))] for i in range(3)]
        st.set(lv)
        for i in range(3): u=p-NM[i]; st.nums[i].sx=st.nums[i].sz=1+(.40*math.exp(-u*4)*abs(math.cos(u*9)) if u>=0 else 0); h=p-F[i].hit(0); st.rows[i].rot=1.6*spring(h,22,7)
        for f in F: f.set(p)
        # the neighbour reads along: her head follows the finger from line to line, and with every word that she can read her face grows brighter; on the last one her shoulders drop and the bandaged hand goes away
        k=max([-1]+[i for i in range(3) if p>=NM[i]+.12]); rd=[p>=W3[i][0]+.2 for i in range(3)]; u=p-rel; dn=ramp(p,rel+.02,rel+.34); hid=ramp(p,5.42,5.86)
        nod=sum(math.sin(math.pi*clamp((p-W3[i][-1]-.22)/.30)) for i in range(2)); ln=kf(p,(NM[0]+.05,0.),(NM[0]+.30,1.),(NM[1]+.05,1.),(NM[1]+.30,2.),(NM[2]+.05,2.),(NM[2]+.30,3.)); f=lambda *v:float(np.interp(ln,range(4),v)); hop=sum(max(0,math.sin(math.pi*clamp((p-W3[i][-1]-.20)/.24))) for i in range(2)); done=ramp(p,5.86,6.06)
        n.neck.rot=f(1.,-6.,-2.5,2.)-2.2*nod+1.5*dn-2.5*done; n.head.z=f(0,.016,.004,-.014)-.014*nod-.014*dn; n.feat.z=f(0,.012,.002,-.010)-.008*nod+.008*done; n.cap.z=-f(0,.012,.002,-.006); n.hip.rot=f(0,-1.6,-1.,-.4); n.root.z=.030*hop; n.hip.sz=1+f(-.012,.0,.010,.018)+.02*ramp(p,W3[2][0]-.35,W3[2][0])-.050*dn+.004*math.sin(p*1.8)
        a=(.13,.655); b=(.30,.50); q=(a[0]+(b[0]-a[0])*hid,a[1]+(b[1]-a[1])*hid); n.front(n.armR,hid<.55); n.armR['up'].d=.075 if hid<.55 else -.04; n.reach(n.armR,q[0]-.05*(hid>.55)*(hid-.55)/.45,q[1],h=0) if hid<.98 else (n.bend(n.armR,16,-70,0))
        got=sum(p>=W3[i][-1]+.38 for i in range(2)); wow=any(W3[i][0]+.12<=p<W3[i][-1]+.38 for i in range(3)); n.jaw=.45
        act(n,p,turn=f(.62,.52,.52,.50)-.14*done,look=(1,f(.1,1.1,.3,-.55)+.5*done),eyes='smile' if p>rel+.12 else 'wide' if wow else 'warm' if got else 'sad' if k<0 else 'open',mouth_='laugh' if rel+.1<p<rel+.62 else 'smile' if p>=rel+.62 or got>=2 and not wow else 'o' if wow else 'smile' if got and p<NM[1]+.2 else 'shut',brow=(.75 if wow else .15+.2*got) if k>=0 else -.1,seed=5,blink=not(rel-.5<p) and not wow)
        z=smoother(t/c.dur); look(S,-2.07,1.32,7.4-.25*z,-2.07,1.34,.8,fov=30,ap=.03,focus=6.1-.25*z)
    return up

# >>> s6e
@shot('s6e',exp=1.04,sat=1.16)
def s6e(c):
    """the same two-shot, the same bow and the same cupped hand as in s1e (there: bow .65 s and hand .18 s before the line), now she is the one who hears so badly.
    She sees the bandage on the healthy hand, she knows it from herself, and does what he did: she has not noticed anything, she is only hard of hearing"""
    S,R=lane6(c,ts=1.); st=Stop(S,x=-2.15,t=1.); st.n.z=-.33; st.header(1.); R['pharm'].x+=.62; st.sign.visible=False; st.mast.visible=False; nopots(R); R['salon'].z=.10
    for k in ('tofu','rice','soup'): R[k].visible=False          # far outside this picture
    NX,WX,CX=-2.68,-1.43,-2.07; T=c.syl('w7'); TO=c.syl('o1'); H=c.at('w7'); B0,B1,E=H-.65,H-.15,H-.18; WK,LA,P1=T[9],4.70,5.04
    w=Wry(S,x=WX,d=1.28,ppu=820); w.scarfn.visible=True; er=ear(w,-1); n=Nb(S,x=NX,d=1.50,ppu=820); bandage(n,n.armR); dots(w,n)
    c.snd('chuckle',LA+.02,1.,-.35,'the neighbour laughs, relieved'); c.snd('cloth',.18,.35,-.3,'she brings her hands to the front for the bow'); c.snd('cloth',P1,.6,0,'the bandaged hand pats her arm twice: there is nothing wrong with it'); c.snd('tap',P1,.25,0,'soft pat'); c.snd('cloth',P1+.29,.45,0,'second pat'); c.snd('cloth',B0+.1,.5,.3,'her sleeve: she bends and cups her ear, the same sound as his coat in s1e')
    HIP=(.285,.44,40,.03,1.); SIDE=(.275,.47,8,-.012,1.); SIDEL=(-.268,.50,0,-.012,1.); EAR=(-.408,.915,184,.150,1.22)
    BL=(-.30,.46,0,-.03,1.); OL=(-.42,.52,30,-.03,1.); OR=(.42,.52,-30,-.03,1.); FL=(-.085,.700,75,.080,1.); BR=(.30,.46,0,-.03,1.); FR=(.085,.725,-62,.100,1.); LO=(.350,.630,70,.130,1.); UP=(.455,.870,118,.130,1.05); PAT=(.520,.745,96,.130,1.05); OFF=(.470,.835,118,.130,1.05)
    def up(t):
        p=twos(t); stand(w); stand(n)
        # she: hears the thanks, sees the bandage, thinks for a moment ... and has bad ears
        an=ramp(p,B0-.14,B0)-ramp(p,B0,B0+.14); b=over(ramp(p,B0,B1),1.1)*(1-.22*ramp(p,3.12,3.42)); cu=ramp(p,E-.20,E); pu=sum(math.exp(-abs(p-q)*8) for q in T); gl=ramp(p,.92,1.02)*(1-ramp(p,1.24,1.32)); sh=math.sin((p-4.9)*17)*ramp(p,5.0,5.15); hit=sum(math.exp(-max(0,p-a)*9)*(p>=a) for a in (P1,P1+.29))
        waist(w,-2.2*an+23*b+1.6*pu-2.4*hit,.42,x=.018*hit,z=.010*sh); w.hip.sz=1+.012*an+.003*math.sin(p*2); w.neck.rot=1.5*(1-b)-2.5*an+7*b+2.5*pu+4.5*gl; w.feat.z=-.012*gl; w.hf.z=-.006*gl
        hand(w,w.armL,*kf(p,(E-.24,SIDEL),(E,EAR),f=lambda u:over(u,1.1)),elbow=1); w.armL['hand'].rot+=5*pu*cu; hand(w,w.armR,*kf(p,(B0,HIP),(B0+.35,SIDE)),elbow=1)
        er.sx=er.sz=max(.01,.62+.38*over(cu,2.4)); er.visible=p>E-.12; w.scarfn.sheets[1].rot=-.8*w.hip.rot+3*spring(p-B1,8,2.5)
        lk=kf(p,(.0,(-1,.0)),(1.22,(-1,.0)),(1.30,(-1,.35)),(3.10,(-1,.25)),(3.20,(-.1,-.1)),(3.42,(-.1,-.1)),(3.52,(-1,.2)))
        ey='shut' if .30<=p<.42 or 2.75<=p<2.87 or 3.92<=p<4.0 else 'down' if .92<=p<1.25 else 'wink' if WK+.08<=p<5.0 else 'smile' if p>=5.42 else 'warm'
        act(w,p,turn=-.35-.12*b,look=lk,eyes=ey,mouth_=mouth('w7',p-H,rest='smile') if p<T[-1]+.42 else 'smile',brow=.15+.65*b-.3*gl,seed=2,blink=False); loud(w,1.32)
        # the neighbour: thanks with a shy bow, meets a big ear, wants to say it again, understands, laughs
        bow=ramp(p,.56,.86)*(1-ramp(p,1.24,1.56)); re=ramp(p,1.62,1.80)*(1-.55*ramp(p,2.9,3.3)); lg=ramp(p,LA,LA+.14); q=max(0,p-LA); ha=abs(math.sin(q*11.5))*lg*(1-.45*clamp(q/1.2)); inh=ramp(p,4.52,4.68)*(1-ramp(p,LA,LA+.10)); again=ramp(p,2.96,3.08)*(1-ramp(p,3.38,3.50))
        waist(n,-7*bow+4.0*re*(1-lg)-3.0*again+2.2*lg-1.2*ha,.42,z=-.012*bow+.016*ha); n.hip.sz=1-.020*bow+.022*inh+.012*again+.003*math.sin(p*2.2); n.neck.rot=-9*bow+2.5*re*(1-lg)+5.0*lg-3.5*ha; n.neck.z=.80-.022*bow+.010*inh
        hand(n,n.armL,*kf(p,(.04,BL),(.165,OL),(.17,OL[:3]+(.080,1.)),(.42,FL),(LA,FL),(LA+.25,(-.090,.690,70,.080,1.)))); hand(n,n.armR,*kf(p,(.04,BR),(.165,OR),(.17,OR[:3]+(.100,1.)),(.38,FR),(LA-.04,FR),(LA+.10,LO),(LA+.25,UP),(P1,PAT),(P1+.06,PAT),(P1+.17,OFF),(P1+.29,PAT)))
        ln=kf(p,(0,(.3,-.9)),(.34,(.3,-.9)),(.44,(1,.2)),(.60,(1,.0)),(.72,(.5,-1)),(1.40,(.5,-1)),(1.60,(1,.0)),(1.95,(1,-.1)),(2.05,(1,-.45)),(2.55,(1,-.45)),(2.70,(1,.1)))
        en='shut' if .74<=p<1.34 else 'smile' if p>=LA else 'warm' if p>=4.52 else 'wide' if 1.62<=p<2.62 or 3.38<=p<3.7 else 'open'
        mn=mouth('o1',p-c.at('o1'),rest='shut'); n.jaw=clamp(.55+.45*ha+.3*math.exp(-q*4))
        if p>=LA: mn='laugh'
        elif p>=4.52: mn='smile'
        elif 3.0<=p<3.40: mn='o'
        act(n,p,turn=kf(p,(0,.10),(.36,.10),(.50,.42),(4.6,.45),(4.9,.30)),look=ln,eyes=en,mouth_=mn,brow=kf(p,(0,.7),(1.5,.7),(1.7,1.0),(2.6,.9),(3.4,1.0),(4.3,.4),(4.55,.9),(4.9,.5)),seed=5,blink=2.6<p<4.4)
        z=smoother(t/c.dur); look(S,CX,1.24,5.4-.18*z,CX,1.15-.01*z,1.40,fov=36.5,ap=.012,focus=3.8)
    return up
# <<< s6e
@shot('s6f',exp=1.06,sat=1.14)
def s6f(c):
    S,R=lane6(c,ts=1.,salon=-6.6); st=Stop(S,x=-3.62,t=1.); L=R['signs']['행복약국'].L; HX,TS,TG=-1.36,.50,1.62; WX=-1.18
    for g in L: g.snow.visible=False; g.glow0=1.7; g.power=.9; g.halo=.3; g.set(1,1); g.aura=halo(g.hang,.62,d=-.02); hsets(g.aura,.5)
    b=Bus(S,x=HX); w=Wife(S,x=WX,d=1.62,ppu=420); w.scarfn.visible=True; n=Neighbour(S,x=-2.0,d=1.45,ppu=420); bandage(n,n.armR); dr=Man2(b.b,x=-1.64,d=-.16,ppu=360); dr.root.z=.12; act(dr,0,turn=-.5,look=(-1,0),mouth_='smile'); bm=Beam(S,-.30,1.15,w=.50); sn=Snow(S,54,(-4.2,2.6,0,3.6,.7,4.2),r=(.012,.026),speed=.26,seed=9)
    bx=lambda t: HX+1.05*(1-out(t/TS,2.)) if t<TS else HX-(1.12*max(0,t-TG)**2 if t<TG+1.8 else 1.12*1.8**2+4.03*(t-TG-1.8))
    c.snd('bus_come',0.,.9,.5,'bus 3 rolls the last metre and stops: brakes hiss at .45, folding doors on the far side at .6'); c.snd('bus_go',1.25,.9,-.2,'doors close at 1.3, it drives off slowly at 1.62 and is gone to the left at 3.8'); c.snd('step_snow',.70,.4,-.4); c.snd('tap',.95,.4,-.5,'she climbs the step of the bus')
    def up(t):
        p=twos(t); X=bx(t); b.n.x=X; a=spring(t-TS+.05,10,5); b.set(HX+1.05-X,nod=(.9*ramp(t,.12,TS-.05)*(1-ramp(t,TS-.05,TS+.12))-.5*a) if t<TG else -.8*ramp(t,TG,TG+.25)*(1-ramp(t,TG+.4,TG+.9)),lift=.012*abs(spring(t-TS,16,5))+.005*math.sin(t*38)*(1 if t<TS or t>TG else .5)); hsets(b.glow,.5); b.n.visible=X>-5.6
        # the neighbour climbs in on the far side, turns round and waves with the hand she used to hide
        u=clamp((p-.62)/.55); hop=abs(math.sin(math.pi*2*clamp(u)))*.05; nx=-2.0+(HX-.95+2.0)*smooth(u) if t<TG else X-.95; n.root.x=nx; n.root.z=.28*smooth(u)+hop+b.b.z; n.root.d=1.45 if u<.5 else 2.35; stand(n); wv=ramp(p,1.20,1.40); a_=n.armR; a_['up'].d=.10; stretch(a_,1+.20*wv); n.reach(a_,.24+.165*wv+.035*math.sin(p*13)*wv,.52+.48*wv,h=(8+22*math.sin(p*13+.6))*wv,elbow=1)
        act(n,p,turn=-.2 if u<1 else .42,look=(-.5,.2) if u<1 else (1,-.3),eyes='open' if p<1.4 else 'smile',mouth_='smile',brow=.3,seed=5); n.neck.rot=-3*wv+1.5*math.sin(p*6.5)*wv
        gone=ramp(p,3.10,3.42); h=ramp(p,1.45,1.65)*(1-ramp(p,3.34,3.62)); w.behind(); w.armR['up'].d=.10 if h>.35 else -.03; w.reach(w.armR,.30+.09*h+.03*math.sin(p*11)*h,.45+.53*h,h=16*math.sin(p*11+.5)*h,elbow=1) if h>0 else None
        up_=ramp(p,4.12,4.40); act(w,p,turn=-.42*(1-gone)+(.52-.12*up_)*gone,look=(-1,.5) if gone<.5 else ((1,-.45) if p<4.16 else (.75,1)),mouth_='smile',brow=.25+.35*up_,seed=2,blink=not(3.0<p<4.6)); breathe(w,p,amt=.006); w.neck.rot=3.*(1-gone)-3.5*gone*(1-up_)+3.5*up_; tail(w,p,1.3)
        L[0].hang.rot=2.2*spring(p-4.45,5,1.2); bm.set(t,ramp(t,2.9,4.0)); sn.set(t)
        z=smoother(t/c.dur); look(S,-1.34+.86*z,1.42,11.5-2.0*z,-1.34+.86*z,1.24+.03*z,.6,fov=30,ap=.03,focus=9.9-2.0*z); c.grade=dict(exp=1.05+.09*ramp(t,2.6,4.6),warm=.10*ramp(t,2.6,4.6))
    return up
