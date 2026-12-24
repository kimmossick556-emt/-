"""scene 4 - my name. One white line runs through everything: the bandage falls on the blackboard and writes ㄱ, the ㄱ lies on her sickle,
the sickle hangs on the wall of her room, from there the line runs to the window (ㅁ), round the moon (ㅇ), the moon becomes his face and
gets a hat (ㅎ), and at the end the white line turns into the ink of her own name.
The cuts between the shots are match cuts: every shot asks the camera of the shot before where the line was on the screen."""
from sets import *
# ------------------------------------------------------------------ camera arithmetic
def cam(x,z,d,tx=None,tz=None,td=0.,fov=30.): return dict(x=x,z=z,d=d,tx=x if tx is None else tx,tz=z if tz is None else tz,td=td,fov=fov)
def front(cx,cz,hw,d=0.,fov=30.): return cam(cx,cz,d+hw/math.tan(math.radians(fov/2)),fov=fov,td=d)      # looks straight at the plane d, half the picture width there = hw
def _basis(k):
    p=np.array([k['x'],-k['d'],k['z']],float); t=np.array([k['tx'],-k['td'],k['tz']],float); f=t-p; f/=np.linalg.norm(f); r=np.cross(f,(0,0,1.)); r/=np.linalg.norm(r); return p,r,np.cross(r,f),f,math.tan(math.radians(k['fov']/2))
def scr(k,x,z,d):
    """where a point of the stage is on the screen: centre (0,0), unit = half the picture width (top edge = .5625)"""
    p,r,u,f,t=_basis(k); q=np.array([x,-d,z],float)-p; w=q@f; return q@r/w/t,q@u/w/t
def unscr(k,X,Y,d):
    """the point (x,z) at depth d that is seen at X,Y"""
    p,r,u,f,t=_basis(k); v=f+r*X*t+u*Y*t; s=(-d-p[1])/v[1]; q=p+v*s; return q[0],q[2]
def lerpc(a,b,k): return {n:a[n]+(b[n]-a[n])*k for n in a}
def shoot(S,k,**q): look(S,k['x'],k['z'],k['d'],k['tx'],k['tz'],k['td'],fov=k['fov'],**q)
# ------------------------------------------------------------------ the white line
def path(*segs,n=40):
    """one line through several strokes, evenly spaced points. A stroke is a list of points (3 or more = curved)"""
    P=[curve(s,20,.5,False) if len(s)>2 else np.linspace(s[0],s[1],24) for s in segs]; P=np.vstack([P[0]]+[p[1:] if np.hypot(*(p[0]-q[-1]))<1e-6 else p for q,p in zip(P[:-1],P[1:])]); return resample(P,n)
def resample(P,n):
    P=np.asarray(P,float); l=np.concatenate([[0],np.cumsum(np.hypot(*np.diff(P,axis=0).T))]); s=np.linspace(0,l[-1],n); return np.stack([np.interp(s,l,P[:,0]),np.interp(s,l,P[:,1])],1)
def part(P,a,b,n=None):
    """the piece of a line between a and b (0..1 of its length)"""
    P=np.asarray(P); l=np.concatenate([[0],np.cumsum(np.hypot(*np.diff(P,axis=0).T))]); a,b=max(0,a)*l[-1],min(1,b)*l[-1]
    if b-a<1e-5: return np.zeros((0,2))
    s=np.concatenate([[a],l[(l>a)&(l<b)],[b]]); return np.stack([np.interp(s,l,P[:,0]),np.interp(s,l,P[:,1])],1)
class Line:
    """chalk that can move: draw([line, line, ...]) with points in the units of `parent`. Same rect, w, R and seed = the same grain, so it survives a cut"""
    def __init__(s,parent,rect,w=.035,d=0.,R=420,color='#fffdf4',glow=.55,seed=0,grit=1.):
        s.rect,s.w,s.R,s.grit=rect,w,R,grit; W,H=int((rect[2]-rect[0])*R),int((rect[3]-rect[1])*R); n=np.random.default_rng(seed).standard_normal((H,W)).astype(np.float32); m=cv2.GaussianBlur(n,(0,0),1.1); f=cv2.GaussianBlur(n,(0,0),3.2); s.noise=.8*m/m.std()+.45*f/f.std(); s.wh=(W,H)
        s.q=parent.sheet(None,color,rect=rect,d=d,th=0,flags=NOAO|NOFOG|NOSHADOW,emi=color,glow=glow,glowlo=1.,gcon=.05,name='line'); s.key=None; s.q.visible=False
    def draw(s,polys,w=1.,thin=0.):
        """w: width factor, thin 0..1: the chalk wears off"""
        polys=[np.asarray(p) for p in polys if len(p)>1]; key=(round(w,3),round(thin,3),tuple(np.round(np.concatenate(polys),4).ravel()) if polys else ())
        s.q.visible=bool(polys) and thin<1
        if key==s.key or not s.q.visible: return s
        s.key=key; W,H=s.wh; k=s.R*2; im=np.zeros((H*2,W*2),np.uint8); r=s.w*w*k/2; o=np.array([s.rect[0],s.rect[3]])
        for p in polys: q=np.round(((p-o)*(k,-k))*8).astype(np.int32); cv2.polylines(im,[q.reshape(-1,1,2)],False,255,max(1,int(round(2*r))),cv2.LINE_AA,3); [cv2.circle(im,(int(a[0]),int(a[1])),int(r*8),255,-1,cv2.LINE_AA,3) for a in (q[0],q[-1])]
        a=cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)/255; soft=cv2.GaussianBlur(a,(0,0),max(1.,s.w*s.R*.16)); a=np.clip((soft-.32+.10*s.grit*s.noise-.9*thin+.25*thin*s.noise)*3.2,0,1)*np.clip(.92+.14*s.noise,0,1); s.q.alpha=mask_tex(a); return s
class Dust:
    """a few white specks that jump off the chalk and fall. set(u, points): u = seconds since the touch"""
    def __init__(s,parent,n=16,d=.03,seed=0,color='#fffdf4',size=.007,life=.9,speed=.35,grav=.9,glow=.4):
        r=np.random.default_rng(seed); s.L=[]; s.n=n; s.life=life
        for i in range(n): q=parent.sheet(ell(0,0,1.,.8),color,d=d+.002*(i%5),ppu=14,th=0,wob=0,grain=-1,flags=NOAO|NOSHADOW,bevel=0,emi=color,glow=glow,glowlo=1.); q.visible=False; a=r.uniform(0,2*math.pi); v=speed*r.uniform(.25,1); s.L.append((q,r.random(),math.cos(a)*v,math.sin(a)*v+.12,size*r.uniform(.45,1.3),r.uniform(.5,1.),r.uniform(0,.12)))
        s.g=grav
    def set(s,u,P):
        for q,a,vx,vz,r,l,dl in s.L:
            v=(u-dl); L=l*s.life; q.visible=0<v<L
            if not q.visible: continue
            p=P[min(len(P)-1,int(a*len(P)))]; e=(1-math.exp(-3*v))/3; q.x=p[0]+vx*e*2.2; q.z=p[1]+vz*e*2.2-.5*s.g*v*v*.6; q.sx=q.sz=r*(1-smooth((v/L-.45)/.55))+1e-4
# the letter ㄱ: exactly the blade and the handle of sets.sickle (its units), written in one go
GI=path([(-.392,-.050),(-.27,.026),(-.12,.067),(.016,.057)],[(.016,.057),(.021,-.02)],[(.021,-.02),(.019,-.26),(.018,-.50)],n=64); GRECT=(-.56,-.66,.16,.22); GW=.052; GR=900
def giyeok(parent,s=1.,d=.0,**k): n=parent.node(sx=s,sz=s,d=d); n.line=Line(n,GRECT,GW,R=GR,seed=4,**k); return n
# ------------------------------------------------------------------ s4a: the class
class Gran(Wife):
    """the other grandmothers of the class, seen from behind. hairdo: perm / bun / cloth"""
    def __init__(s,parent,do,vest,vest2,hair,hair2,sleeve,**k): s.do,s.sleeve=do,sleeve; s.col=dict(vest=vest,vest2=vest2,hair=hair,hair2=hair2); super().__init__(parent,**k); s.back(True); s.dress()
    def build(s): super().build(**s.col)
    def dress(s):
        for q in s.backv.sheets:
            if q.color==lin('#d9a3ae'): q.color=lin(s.sleeve)
        if s.do=='perm': return
        s.backhair.visible=False; h=s.head; c1,c2=s.col['hair'],s.col['hair2']
        for q in h.sheets[:2]: q.visible=False
        if s.do=='bun':     # smooth hair with a parting, a knot and a silver pin
            q=s.S(h,blob([(-.285,.30),(-.27,.12),(-.17,.015),(0,-.03),(.17,.015),(.27,.12),(.285,.30),(.22,.50),(0,.585),(-.22,.50)]),c1,d=.05,bevel=1.3,round=.02); inked(q,s.ppu,lambda line,dot:([line([(x*.95,.50-abs(x)*.5),(x*.62,.42),(x*.30,.37)],.007) for x in np.linspace(-.27,.27,8)],[line([(x,.06),(x*.75,.18),(x*.4,.27)],.007) for x in np.linspace(-.22,.22,6)]),c2)
            n=h.node(z=.17); s.S(n,rrect(-.235,.145,.47,.034,.016),'#dfe3e6',d=.075,th=.02,bevel=1.4); s.S(n,ell(.245,.162,.036,.036),'#4f9d8c',d=.085,th=.02,bevel=1.4); q=s.S(n,ell(0,.16,.145,.118),mix(c1,c2,.25),d=.098,th=.05,bevel=1.5,round=.03); inked(q,s.ppu,lambda line,dot:[line([(-.09,.19),(0,.225),(.09,.18)],.007),line([(-.10,.15),(0,.18),(.10,.14)],.007),line([(-.08,.11),(0,.135),(.08,.10)],.007)],c2)
        if s.do=='cloth':   # a flowered head cloth, knotted at the back
            for x in (-.17,0,.17): s.S(h,cloud(x,.05,.13,.10,8,.3,seed=int(9+x*50)),c1,d=.046)
            g=blob([(-.325,.24),(-.33,.40),(-.22,.60),(0,.67),(.22,.60),(.33,.40),(.325,.24),(.16,.15),(0,.11),(-.16,.15)]); q=s.S(h,g,'#e9c65a',d=.056,bevel=1.3,round=.02); inked(q,s.ppu,lambda line,dot:[line([(-.28,.26),(-.1,.24),(0,.20)],.008),line([(.28,.26),(.1,.24),(0,.20)],.008),line([(-.2,.5),(-.06,.36),(0,.22)],.006),line([(.2,.5),(.06,.36),(0,.22)],.006)],'#b98f2c'); flowers(h,g.buffer(-.05),.068,['#c8503f','#f4efe2'],r=.036,gap=.15,seed=3,ppu=s.ppu)
            for k in (-1,1): s.S(h,blob([(0,.17),(k*.09,.215),(k*.15,.16),(k*.10,.10)]),'#dcb545',d=.074); s.S(h,blob([(k*.01,.16),(k*.06,.05),(k*.12,-.06,1),(k*.03,-.05,1),(-k*.01,.05)]),'#d9b040',d=.070)
            s.S(h,ell(0,.165,.032,.036),'#c99f30',d=.082,bevel=1.4)
def ribbon_tex(P,phase,w,R,rect,cloth=1.):
    """a cloth ribbon along the points P: it twists (phase per point), so it is wide where it faces us and thin where it turns. -> alpha, colour"""
    H,W=int((rect[3]-rect[1])*R),int((rect[2]-rect[0])*R); k=2; im=np.zeros((H*k,W*k,3),np.uint8); al=np.zeros((H*k,W*k),np.uint8); T=np.gradient(P,axis=0); T/=np.maximum(np.hypot(T[:,0],T[:,1]),1e-6)[:,None]; N=np.stack([-T[:,1],T[:,0]],1); c=np.cos(phase); hw=w/2*(.22+.78*np.abs(c)); A=P+N*hw[:,None]; B=P-N*hw[:,None]; o=np.array([rect[0],rect[3]]); px=lambda p:np.round((p-o)*(R*k,-R*k)*8).astype(np.int32)
    a,b=px(A),px(B)
    for i in range(len(P)-1):
        sh=.80+.20*abs(c[i]) if c[i]>=0 else .60+.14*abs(c[i]); q=np.array([a[i],a[i+1],b[i+1],b[i]]).reshape(-1,1,2); v=int(255*sh); cv2.fillPoly(im,[q],(v,int(v*.985),int(v*.95)),cv2.LINE_AA,3); cv2.fillPoly(al,[q],255,cv2.LINE_AA,3); cv2.polylines(al,[q],True,255,2,cv2.LINE_AA,3); cv2.polylines(im,[q],True,(v,int(v*.985),int(v*.95)),2,cv2.LINE_AA,3)
    for f in (-.5,0,.5):   # the weave
        L=px(P+N*(hw*f*2*.66)[:,None]).reshape(-1,1,2); cv2.polylines(im,[L],False,(196,190,178),1,cv2.LINE_AA,3)
    return cv2.resize(al,(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)/255,(cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)/255)**2.2
G4A=dict(x=.252,z=2.11,d=.085,s=1.36)          # the ㄱ on the blackboard
C4A0,C4A1=front(.0,1.72,1.94,d=.085),front(.0,1.765,1.68,d=.085)
def cam4a(t): return lerpc(C4A0,C4A1,smoother(clamp((t-.5)/3.6)))
@shot('s4a',exp=1.05)
def s4a(c):
    c.spp=(16,64)      # blurred edges: fewer samples leave boiling sand
    S=c.S; wall=S.sheet(None,'#d8c39a',rect=(-4,-.2,4,3.6),d=0,gcon=.2); S.sheet(None,'#8d6a48',rect=(-4,-.2,4,.86),d=.01,gcon=.2); S.sheet(rrect(-4,.84,8,.05,0),'#6b482e',d=.03,th=.03,ppu=140)
    bd=S.sheet(rrect(-1.98,.98,3.96,1.72,.01),'#1b473b',d=.05,th=.02,ppu=240,gcon=.10,name='board'); bd.emi=(.0027,.0088,.0076); bd.glowlo=1.; S.sheet(cut(rrect(-2.08,.88,4.16,1.92,.02),rrect(-1.95,1.01,3.90,1.66,.01)),'#8a5a34',d=.075,th=.06,ppu=220,bevel=1.2); S.sheet(rrect(-1.6,.90,3.2,.05,.01),'#a06c40',d=.13,th=.10,ppu=220)
    # old chalk that was wiped away
    r=np.random.default_rng(5); W,H=990,430; m=np.zeros((H,W),np.float32)
    for i in range(26): p=r.uniform((60,40),(W-60,H-40)); a=r.uniform(-.5,.5); L=r.uniform(60,190); cv2.line(m,(int(p[0]-L*math.cos(a)),int(p[1]-L*math.sin(a))),(int(p[0]+L*math.cos(a)),int(p[1]+L*math.sin(a))),float(r.uniform(.2,.9)),int(r.uniform(18,46)),cv2.LINE_AA)
    m=cv2.GaussianBlur(m,(0,0),16)*(1+.5*cv2.GaussianBlur(r.standard_normal((H,W)).astype(np.float32),(0,0),3)*3); q=S.sheet(None,'#dfe9df',rect=(-1.95,1.01,1.95,2.67),d=.056,th=0,flags=NOSHADOW,grain=-1); q.alpha=mask_tex(np.clip(m*.045,0,.07))
    # two paper lamps: they are switched on while the ribbon lands
    lamps=[]
    for x,z,d in ((-1.36,2.50,1.25),(1.40,2.54,1.05)):
        n=S.node(x=x,z=z,d=d); n.sheet(rrect(-.006,.10,.012,1.2,0),'#2a1d16',d=-.01,ppu=160,th=0); sh=n.sheet(blob([(-.07,.14,1),(.07,.14,1),(.25,-.10,1),(0,-.125),(-.25,-.10,1)]),'#f3e2b8',d=0,th=.03,ppu=360,emi='#ffbe6e',glow=.9,trans=.4,glowlo=.5); n.sheet(stroke([(-.25,-.10),(0,-.125),(.25,-.10)],.016),'#a8713f',d=.006,th=.006,ppu=360); l=n.light(Light(0,-.16,.10,1.,'#ffd29a',r=.20,range=7)); lamps.append((n,sh,l))
    S.amb='#8fa0c8'; S.top='#fff0d8'; S.ao=.8; key=S.light(Light(-.4,3.6,5.2,20,'#ffe2ba',r=1.4)); rim=S.light(Light(.3,2.55,1.0,2.2,'#ffd9a4',r=.45,range=4))
    # the letter: first a ribbon, then chalk
    gn=S.node(x=G4A['x'],z=G4A['z'],d=G4A['d'],sx=G4A['s'],sz=G4A['s']); ln=Line(gn,GRECT,GW,R=GR,seed=4); BR=(-.95,-1.0,.62,.95); rb=gn.sheet(None,'#ffffff',rect=BR,d=.0,th=0,flags=CAST|NOFOG|PUPPET,emi='#fff6e6',glow=.0,glowlo=1.,gcon=.06); s_=np.linspace(0,1,len(GI)); dust=Dust(gn,26,d=.02,seed=8,size=.0075,speed=.42); tapd=Dust(gn,12,d=.02,seed=9,size=.006,speed=.30)
    def ribbon(t):
        """free: a soft S that sinks through the picture; from .10 on it is laid on the board, stroke by stroke"""
        k=np.array([smoother(clamp((t-(.10+.34*a))/.24)) for a in s_])[:,None]; th=2*math.pi*(1.05*s_+.85*t)+.9; amp=.17+.05*np.sin(3*s_+t*5); F=np.stack([-.185+amp*np.sin(th)*(1-.25*s_),.62-1.02*s_-.85*t*(1-.3*s_)],1); P=F*(1-k)+GI*k; ph=(th*.9+.7)*(1-k[:,0]); return P,ph,float(k.mean())
    # teacher
    T=Teacher(S,x=-1.21,d=.46,ppu=520); T.root.z=.14; st=T.armR['hand'].node(z=-.045,d=.03); T.S(st,stroke([(0,.13),(.003,-.22),(0,-.52)],[.026,.020,.014]),'#c98f4e',d=0,th=.02,bevel=1.3); T.S(st,ell(0,-.525,.013,.016),'#c8402f',d=.004,th=.02); T.reach(T.armL,-.12,.80,h=20); T.front(T.armL); bk=T.armL['hand'].node(z=-.05,d=.02,rot=28); T.S(bk,rrect(-.12,-.15,.24,.30,.01),'#b8443a',d=0,th=.03); T.S(bk,rrect(-.085,.02,.17,.07,.006),'#f3e6cf',d=.006,th=.004)
    # grandmothers
    me=Wife(S,x=.0,d=2.36,ppu=420); me.back(True)
    gs=[Gran(S,'bun','#5f7fa6','#466285','#8f8a88','#6d6866','#c9d3df',x=-.86,d=2.26,ppu=400),Gran(S,'cloth','#3f7f6e','#2d6153','#4b4340','#37302e','#e7d6b4',x=.86,d=2.28,ppu=400),Gran(S,'perm','#c08a35','#94681f','#5a4a48','#40332f','#e9d9c6',x=-1.64,d=2.16,ppu=300),Gran(S,'perm','#8a6fa8','#6a5287','#b9b1ab','#958d88','#dccbe6',x=1.66,d=2.14,ppu=300)]
    base=[.0,.02,.0,-.10,-.04]; row=[me]+gs
    # the four voices: W is the last one
    Tg=[c.syl(k) for k in ('g1','g2','g3','g4')]; who=[1,2,4,0]; spots=[(-.55,2.06,.44,11),(.76,1.96,.46,-7),(1.02,1.68,.42,-14),(.40,1.72,.42,7)]; sh=[]
    for i,(g,w_,p) in enumerate(zip(Tg,who,spots)): b=row[w_]; sh.append(Shout(S,'ㄱ',[g[0]],(b.root.x*.98,1.30),[p],d=1.98+.03*i,hold=.62-.03*i,fall=.62,floor=.85))
    t1=c.syl('t1'); tap=t1[1]+.02
    c.snd('cloth',.02,.6,0,'the ribbon sinks through the air'); c.snd('chalk',.14,.9,0,'the ribbon is laid down as a chalk line: two strokes, .14-.36 and .36-.62'); c.snd('lamp_on',.30,.5,-.4); c.snd('lamp_on',.40,.4,.4); c.snd('tap',tap,.8,-.1,'wooden pointer on the blackboard'); [c.snd('pop',g[0],.5,p[0]*.6) for g,p in zip(Tg,spots)]
    tipx,tipz=G4A['x']+G4A['s']*GI[0][0]-.012,G4A['z']+G4A['s']*GI[0][1]+.004
    def aim(T,lift,b,p):
        """rest: pointer low at her side; lift=1: its tip touches the beginning of the letter"""
        ax,az=T.root.x+T.armR['x'],T.root.z+T.armR['z']; dx,dz=tipx-ax,tipz-az; A=math.degrees(math.atan2(dx,-dz)); T.bend(T.armR,A*lift+46*(1-lift)-20*b,4*lift-6*(1-lift)+16*b,-4*lift+10*(1-lift))
    def up(t):
        p=twos(t); shoot(S,cam4a(t),ap=.05,focus=7.05-.9*smoother(clamp((t-.5)/3.6)))
        # light
        on=[(0 if p<a else (.55 if p<a+.09 else 1.)) for a in (.30,.40)]
        for (n,s2,l),k in zip(lamps,on): s2.glow=.95*k; l.power=4.2*k
        k=ramp(t,.10,.62); k0=ramp(t,0.,.24); S.ambk=.17*k0+.05*k; S.topk=.05*k0+.07*k; key.power=1.6*k0+11.*k; rim.power=2.0*k; bd.glow=1-k0; T.root.visible=p>0      # cut from the dark of s3f: first only the board and the ribbon, then the people come out of the dark
        # ribbon -> chalk
        land=.66
        if p<land:
            P,ph,kk=ribbon(p); a,col=ribbon_tex(P,ph,.085*(1-.42*kk),560,BR); rb.visible=True; rb.alpha=mask_tex(a); rb.tex=color_tex(col); rb.d=.42*(1-kk)**1.3+.012; rb.glow=.62; done=clamp((p-.36)/.30); ln.draw([part(GI,0,done)] if done>0 else [])
        else: rb.visible=False; ln.draw([GI])
        ln.q.glow=.55+.35*math.exp(-max(0,p-land)*5)*(p>=land)+.18*math.exp(-abs(p-tap)*7)+.25*sum(math.exp(-max(0,p-g[1])*4)*(p>=g[1]) for g in Tg)/4
        dust.set(p-.50,GI); tapd.set(p-tap,part(GI,.0,.12))
        # teacher
        u=p-t1[0]; look_=(.75,-.55) if (t1[0]-.05<p<tap-.25 or p>tap+.45) else (.9,.5); beat=kf(p,(2.12,0),(2.34,1),(2.47,-.55),(2.62,0)); lift=kf(p,(.70,0),(.98,.90),(tap-.16,.85),(tap,1.),(tap+.10,.965),(2.02,.965),(2.30,.80)); swing=0 if p<2.08 else 1
        aim(T,lift,beat*swing,p); T.neck.rot=-3*ramp(p,.8,1.0)+4*math.exp(-abs(p-tap)*8)-2*beat*swing; T.hip.rot=-1.2*lift; act(T,p,eyes='smile' if 2.62<p<3.9 else 'open',mouth_=mouth('t1',p-c.at('t1'),'smile'),look=look_,turn=.42,brow=.3*beat*swing,seed=11); breathe(T,p)
        # grandmothers
        for i,b in enumerate(row):
            b.root.visible=p>0; j=who.index(i) if i in who else 2; a=Tg[j]; hop=sum(math.sin(math.pi*clamp((p-x)/.20)) for x in a)*.5; pre=kf(p,(2.25,0),(a[0]-.03,1),(a[0]+.08,0)); b.root.z=base[i]+.055*hop-.020*pre; b.neck.rot=(1.6*math.sin(p*1.3+i*2.1)+(3.4*hop-2.2*pre)*(1 if i%2 else -1)); b.hip.rot=.6*math.sin(p*1.1+i); breathe(b,p+i*.7,.006); b.head.sz=1-.030*pre+.045*hop
        for s3 in sh: s3.set(p)
    return up
# ------------------------------------------------------------------ s4b: the rice field, long ago
def grip(p,arm,x,z,h=0.,elbow=None,off=.05):
    """the middle of the hand lies on (x,z) (hip space): the thing leads, the arm follows"""
    px,pz=x,z
    for _ in range(5): p.reach(arm,px,pz,h,elbow); a=math.radians(arm['up'].rot+arm['lo'].rot+arm['hand'].rot); px,pz=x-off*math.sin(a),z+off*math.cos(a)
    return p
class YoungW(Wife):
    """the same woman, some fifty years earlier: dark hair, white head cloth, longer arms, no wrinkles"""
    def arm(s,x,z,color,L1,L2,w,d,hand=SKIN,cuff=None): return super().arm(x,z,'#f1e4cb',L1*1.30,L2*1.30,w,d,hand='#f0c6a0',cuff='#fbf5e6')
    def build(s):
        super().build(vest='#a63d5e',vest2='#84294a',hair='#33292a',hair2='#241c1c'); s.body and None; h=s.head
        for q in s.hip.sheets:
            if q.color==lin('#e7bcc4'): q.color=lin('#f1e4cb')
        s.facep.color=lin('#f3cba4'); s.hairb.visible=False; h.sheets[1].visible=False; s.hf.sheets[0].visible=False
        q=s.S(h,blob([(-.275,.36),(-.305,.20),(-.285,.06),(-.19,-.03),(0,-.06),(.19,-.03),(.285,.06),(.305,.20),(.275,.36),(0,.52)]),'#33292a',d=-.02)
        s.S(h,blob([(.20,.02),(.31,-.02),(.335,-.12),(.27,-.17),(.19,-.10)]),'#33292a',d=-.028)      # knot of hair at the nape
        f=cut(blob([(-.285,.12),(-.30,.30),(-.21,.47),(0,.53),(.21,.47),(.30,.30),(.285,.12),(.24,.14),(0,.2),(-.24,.14)]),blob([(-.232,.06),(-.225,.24),(-.13,.335),(.03,.385),(.15,.33),(.228,.23),(.232,.06),(0,-.1)])); q=s.S(s.hf,f,'#33292a',d=0); inked(q,s.ppu,lambda line,dot:[line([(.03,.385),(-.10,.36),(-.22,.27),(-.26,.15)],.006),line([(.03,.40),(.14,.355),(.24,.26),(.265,.15)],.006),line([(.02,.43),(-.14,.40),(-.265,.28)],.006),line([(.04,.43),(.16,.39),(.275,.27)],.006)],'#5a4a48')
        c=s.S(s.hf,blob([(-.315,.33),(-.325,.46),(-.23,.61),(0,.675),(.23,.61),(.325,.46),(.315,.33),(.17,.425),(0,.455),(-.17,.425)]),'#fbf7ec',d=.018,bevel=1.3,round=.02,trans=.25); inked(c,s.ppu,lambda line,dot:[line([(-.30,.36),(-.15,.455),(0,.485),(.15,.455),(.30,.36)],.007),line([(-.27,.47),(-.12,.56),(.05,.585)],.006),line([(.29,.42),(.20,.50),(.10,.52)],.006)],'#cfc6b2')
        for g in ([(.27,.36,1),(.33,.38),(.40,.30),(.405,.20,1),(.35,.235),(.29,.30)],[(.27,.34,1),(.31,.28),(.33,.17),(.30,.08,1),(.27,.18),(.25,.28)]): s.S(s.hf,blob(g),'#efe8d6',d=.008,trans=.25)
        s.S(s.hf,ell(.285,.345,.032,.030),'#fbf7ec',d=.03,bevel=1.4)
    def draw_face(s):
        super().draw_face()
        for q in s.feat.sheets:
            if q.ink is not None: q.ink=None; q.color=lin('#f3cba4')
            if q.color==lin('#a9a099'): q.color=lin('#4a3a34')
def rice(seed,h=.80,w=.40,n=9,grains=11):
    """a clump of ripe rice, base at (0,0): (stalks and leaves, ears)"""
    r=np.random.default_rng(seed); st=[]; er=[]
    for i in range(n):
        a=(i+.5)/n*2-1; x0=a*w*.22+r.normal(0,.008); lean=a*w*.55+r.normal(0,.03); hh=h*r.uniform(.84,1.04); sd=(1 if a>=0 else -1) if r.random()<.8 else (-1 if a>=0 else 1); P=curve([(x0,0),(x0+lean*.30,hh*.45),(x0+lean*.75,hh*.86),(x0+lean+sd*.05,hh),(x0+lean+sd*.125,hh*.955),(x0+lean+sd*.165,hh*.84)],12,.5,False); st.append(stroke([tuple(p) for p in P[::6]]+[tuple(P[-1])],[.013,.010,.007,.004])); m=len(P); 
        for k in range(grains): j=int(m*(.62+.37*k/grains)); p=P[min(j,m-1)]; q=P[min(j+1,m-1)]; t=math.degrees(math.atan2(q[1]-p[1],q[0]-p[0])); o=(1 if k%2 else -1)*.011; er.append(ell(p[0]-o*math.sin(math.radians(t)),p[1]+o*math.cos(math.radians(t)),.0185,.0095,t+(22 if k%2 else -22)))
    for i in range(5): a=r.uniform(-1,1); hh=h*r.uniform(.6,.95); st.append(stroke([(a*w*.2,0),(a*w*.5,hh*.55),(a*w*.95,hh),(a*w*1.3,hh*.93)],[.016,.022,.014,.002]))
    return union(*st),union(*er)
RICE={}
def clump(parent,x,d,k,s=1.,c=('#b99a3e','#eeb94a'),ppu=300,z=0.,trans=.45,one=False,h=.80):
    """k: which of the four shapes. returns the node (turn it to let it sway)"""
    if (k,h) not in RICE: RICE[k,h]=rice(40+k,h)
    a,b=RICE[k,h]; n=parent.node(x=x,z=z,d=d,sx=s*(1 if (int(x*37)%2) else -1),sz=s)
    if one: n.sheet(union(a,b),c[1],d=0,ppu=ppu,trans=trans,wob=0,seed=k,th=.008)
    else: n.sheet(a,c[0],d=0,ppu=ppu,trans=trans,wob=0,seed=k,th=.006); n.sheet(b,c[1],d=.012,ppu=ppu,trans=trans,wob=0,seed=k+10,th=.010,bevel=1.2)
    n._x=x; n._d=d; return n
def wind(n,t,amp=3.2): n.rot=amp*(math.sin(1.7*t-1.25*n._x+.5*n._d)+.45*math.sin(2.9*t-2.1*n._x+n._d*1.7))+.8*math.sin(5.3*t+n._x*7)
def match(k,A,B):
    """a frontal camera that sees the thing B exactly where camera k saw the thing A. things: dict(x,z,d,s) in stage units"""
    X,Y=scr(k,A['x'],A['z'],A['d']); hw=B['s']/(scr(k,A['x']+A['s'],A['z'],A['d'])[0]-X); return front(B['x']-X*hw,B['z']-Y*hw,hw,d=B['d'])
C4C0=front(-.60,1.47,1.32,d=0.); G4C=dict(x=-.50,z=1.92,d=.11,s=.80)      # first camera of s4c and the ㄱ on the sickle of her room (sets.room hangs it there)
YX,YD=.62,.60; SK1=dict(x=-.47,z=1.30,s=.92); SK2=dict(x=-.50,z=1.585,s=.92)      # she stands here; the sickle at the first and at the last frame (from her feet)
G4B1=dict(x=YX+SK1['x'],z=SK1['z'],d=YD+.12,s=.92); G4B2=dict(x=YX+SK2['x'],z=SK2['z'],d=YD+.12,s=.92); C4B0=match(C4A1,G4A,G4B1); C4B3=match(C4C0,G4C,G4B2)
def mountains(S,c,z,d,amp=.35,W=9,seed=0):
    r=np.random.default_rng(seed); p=r.uniform(0,6,3); return S.sheet(blob([(-W,-1,1)]+[(x,z+amp*(.6*math.sin(x*.55+p[0])+.3*math.sin(x*1.3+p[1])+.14*math.sin(x*2.7+p[2]))) for x in np.linspace(-W,W,34)]+[(W,-1,1)]),c,d=d,ppu=70,wob=.01,name=f'mount{z}{d}')
def disc(S,x,z,r,d,color='#fff1c4',emi='#ffd98a',glow=1.6,halo='#ffb35a',hk=.8,hr=3.4):
    """sun or moon with an additive halo. a node: move it"""
    n=S.node(x=x,z=z,d=d); H=mask_tex(np.clip(1-np.hypot(*np.meshgrid(np.linspace(-1,1,256),np.linspace(-1,1,256))),0,1)**2.2); n.halo=n.sheet(None,'#ffffff',rect=(-r*hr,-r*hr,r*hr,r*hr),d=-.02,flags=NOFOG|UNLIT|ADD|SHARP,grain=-1); n.halo.alpha=H; n.halo.color=tuple(q*hk for q in lin(halo)); n.disc=n.sheet(ell(0,0,r),color,d=0,emi=emi,glow=glow,glowlo=.88,ppu=220,wob=.006,flags=NOFOG|SHARP,gcon=.18,gscale=.8); return n
def field(S):
    """rows of ripe rice around d=.6 where she stands; f.sway(t)"""
    f=R_(); ground(S,'#8f6a2c'); f.N=[]; r=np.random.default_rng(12)
    mountains(S,'#a8624e',1.34,-5.5,.30,seed=1); mountains(S,'#864a44',1.06,-5.2,.22,seed=4); mountains(S,'#6b3a3a',.86,-4.9,.09,seed=7)
    far=S.node(); 
    for i,(d,z,c) in enumerate(((-4.4,.62,'#e2a044'),(-3.7,.60,'#d99636'),(-3.0,.60,'#e0a23e'),(-2.3,.62,'#d8982f'))):   # far rows: long strips with a ragged top
        xs=np.linspace(-6,6,150); far.sheet(union(poly([(-6,-.1)]+[(x,z+.035*math.sin(x*3.1+i*2)+r.uniform(-.035,.035)) for x in xs]+[(6,-.1)])),c,d=d,ppu=110,wob=0,trans=.2,name=f'strip{i}')
    for row,(d,step,x0,x1,s,one) in enumerate(((-1.6,.40,-3.4,3.4,.98,True),(-.9,.38,-2.9,3.1,1.0,True),(-.25,.36,-2.5,2.9,1.0,True),(.25,.36,-2.1,2.6,1.02,False),(1.02,.33,-1.75,2.4,.86,False),(1.45,.32,-1.5,2.1,.78,False))):
        for i,x in enumerate(np.arange(x0,x1,step)): 
            q=clump(S,x+r.uniform(-.07,.07),d+r.uniform(-.06,.06),(i*3+row)%4,s=s*r.uniform(.93,1.07),one=one,ppu=(150 if one else 260),c=(('#c39a3a','#e8b04a') if one else ('#ad8f36','#f0bb4c'))); q._row=row; f.N.append(q)
    f.sway=lambda t,amp=3.: [wind(q,t,amp) for q in f.N if q.visible]
    return f
SKY_B1=((0,'#ffd98c'),(.17,'#fbb865'),(.31,'#e98f50'),(.50,'#bf6a5c'),(1,'#704a78')); SKY_B2=((0,'#f7a552'),(.16,'#ea7f45'),(.32,'#c75c4c'),(.52,'#8d4660'),(1,'#4a3568'))
@shot('s4b',exp=1.0)
def s4b(c):
    c.spp=(16,64)      # blurred edges: fewer samples leave boiling sand
    S=c.S; sky(S,stops=SKY_B1,moon=None,stars=0,hills=(),glow=1.0,z1=6.5); st1,st2=S.skysheet.tex,gradient(SKY_B2); f=field(S); S.top='#ffd9a0'; S.bg='#b5785a'; S.fogk=.028; S.fog0=5.5; S.ao=.72
    key=S.light(Light(-3.4,3.4,5.0,27,'#ffd096',r=1.1)); back=S.light(Light(-.4,2.2,-3.2,20,'#ff9d4a',r=.9,facing=(0,-.12,1))); fill=S.light(Light(2.8,1.7,5.4,9,'#ffc49a',r=1.6))
    y=YoungW(S,x=YX,d=YD,ppu=620); sk=y.hip.node(d=.05); sickle(sk,s=.92,ppu=700); g=giyeok(sk,s=.92,d=.09,glow=1.0)
    sun=disc(S,0,2.,1.36,-5.86,color='#ff9a4a',emi='#ff8a34',glow=.95,halo='#ff7a30',hk=.62)
    cut=3.28; T=c.syl('n10'); C1=front(.30,.80,1.70,d=YD); X,Y=scr(C4B3,G4B2['x']-.185*.92,G4B2['z']-.20*.92,G4B2['d']); sun.x,sun.z=unscr(C4B3,X-.02,Y,-5.86)
    for q in f.N:      # room for her work; the nearest row stays, but low
        if q._row==4 and -.42<q._x<1.12: q.visible=False
        if q._row==3 and -.30<q._x<1.0: q.sz*=.86
        if q._row==5 and -.45<q._x<1.15: q.sz=.40; q.sx*=.8
    # the sheaf: two clumps that she cuts; stubble stays behind
    sheaf=[clump(y.root,x,.078+.004*i,k,s=.92,ppu=420,c=('#b0923a','#f3bf52')) for i,(x,k) in enumerate(((-.10,1),(-.36,2),(-.22,3)))]
    for i,x in enumerate((-.42,-.34,-.26,-.17,-.10,-.02,.06)): y.root.sheet(union(*[stroke([(x+a,0),(x+a*1.3,.10+.02*(k%2))],[.014,.012]) for k,a in enumerate((-.03,-.01,.012,.034))]),'#a88a3a',d=.074-.004*(i%2),ppu=300,th=.004)
    chaff=Dust(y.root,18,d=.13,seed=5,color='#f2c869',size=.011,speed=.55,glow=.05,life=1.); crumb=Dust(sk,26,d=.10,seed=6,size=.0085,speed=.22,life=1.1,glow=.7); star=Dust(sk,18,d=.10,seed=16,size=.008,speed=.34,life=.9,glow=.9,grav=.5); GS=GI*.92
    sw=(1.70,2.50)                                    # the two cuts
    for a in sw: c.snd('sickle',a-.10,.8,0,'a sickle goes through dry rice stalks: short dry swish and crackle'); c.snd('rustle',a+.16,.5,.1,'the cut sheaf is lifted')
    c.snd('wind',.0,.3,0,'light evening wind in ripe rice, whole shot'); c.snd('chalk',T[18],.9,-.05,'the line is drawn again on the raised sickle, .36 s')
    # keys: sickle (x, z, turn), lean of the body, bend of the knees, left hand (x, z) and what it holds
    K=((0,(-.47,1.30,0)),(1.02,(-.47,1.30,0)),(1.16,(-.48,1.335,-4)),(1.48,(-.84,.70,58)),(1.60,(-.89,.67,68)),(1.78,(-.31,.52,80)),(1.92,(-.25,.55,72)),(2.28,(-.86,.70,58)),(2.40,(-.91,.67,68)),(2.58,(-.34,.52,80)),(2.72,(-.28,.55,70)),(3.12,(-.47,1.06,4)),(3.28,(-.46,1.10,0)))
    L=((0,0),(1.10,0),(1.48,9),(1.90,8),(2.14,1.5),(2.38,9),(2.70,8),(3.05,-1.5),(3.28,0)); B=((0,0),(1.10,0),(1.48,-.10),(1.90,-.10),(2.14,-.03),(2.38,-.10),(2.70,-.10),(3.05,0))
    H=((0,(.36,.33)),(1.10,(.36,.33)),(1.46,(-.10,.50)),(1.80,(-.08,.51)),(2.10,(.22,.47)),(2.34,(-.14,.52)),(2.60,(-.12,.53)),(2.98,(.17,.45)),(3.28,(.17,.42)))
    def up(t):
        p=twos(t); two=t>=cut; f.sway(p,2.6 if not two else 3.2); sun.visible=two; S.skysheet.tex=st2 if two else st1
        if not two: k=smoother(clamp((t-.30)/2.1)); shoot(S,lerpc(C4B0,C1,k),ap=.05); S.amb='#e8a886'; S.ambk=.27; S.topk=.16; S.fog='#e79a58'; key.power=27; back.power=16; fill.power=8
        else: k=smoother(clamp((t-cut)/2.55)); a=dict(C4B3); a['d']-=1.5*(1-k); a['x']+=.08*(1-k); a['tx']=a['x']; shoot(S,a,ap=.04); S.amb='#d98a86'; S.ambk=.25; S.topk=.12; S.fog='#cf6c48'; key.power=19; back.power=26; fill.power=8
        if not two:
            y.hip.rot=kf(p,*L); y.hip.z=kf(p,*B); y.root.x=YX; x,z,r=kf(p,*K); hx,hz=kf(p,*H); gl=-.36; done=[p>=a for a in sw]
            look_=kf(p,(0,(-1.2,.6)),(.90,(-1.2,.6)),(1.06,(-.8,-1.7)),(2.72,(-.6,-1.7)),(2.95,(-.9,.2)),(3.28,(-1.2,-.2))); up_=kf(p,(0,.1),(.95,.1),(1.25,-1),(2.72,-1),(3.05,0)); turn=kf(p,(0,-.42),(1.0,-.42),(1.2,-.22),(2.8,-.22),(3.1,-.40)); eyes='open'; m='smile'
        else:
            u=ramp(p,3.52,4.36,smoother); o=.035*math.sin(math.pi*ramp(p,4.24,4.62,lambda x:x)); q=ramp(p,3.36,3.52); y.hip.rot=kf(p,(cut,0),(3.52,1.4),(4.36,-1.2),(4.8,-.8)); y.hip.z=0; x=-.46+(SK2['x']+.46)*u; z=1.10-.03*q*(1-u)+(SK2['z']-1.10)*u+o; r=6*math.sin(math.pi*u); hx,hz=.17,.42; gl=-.36-.09*u; done=(True,True)
            # at the very end nothing may stand in the way of the cut: body straight, sickle exactly on its mark
            e=ramp(p,4.9,5.5); y.hip.rot*=1-e; eyes='wide' if T[18]-.02<p<T[20]+.10 else 'open'; m='smile'; look_=(-1.3,-.2+1.7*u); up_=1.1*u; turn=-.42-.10*u
        gx,gz=.018*.92,gl*.92; at=lambda r:(gx*math.cos(math.radians(r))-gz*math.sin(math.radians(r)),gx*math.sin(math.radians(r))+gz*math.cos(math.radians(r)))      # where the hand holds the sickle
        def held(x,z,r,e): q=at(r); grip(y,y.armL,x+q[0],z+q[1],elbow=e); return y.armL['up'].rot,y.armL['up'].rot+y.armL['lo'].rot
        if not two and 2.72<p<3.12:      # she lifts it out of the straw: the elbow stays where it is, the forearm turns up and takes the sickle along
            P0,P1=(next(k[1] for k in K if k[0]==q) for q in (2.72,3.12)); a,b=held(*P0,-1),held(*P1,1); k=ramp(p,2.72,3.12); u=a[0]+((b[0]-a[0]+180)%360-180)*k; v=a[1]+((b[1]-a[1])%360)*k; y.bend(y.armL,u,v-u,0); r=P0[2]+(P1[2]-P0[2])*k; q=y.armL; m1,m2=math.radians(u),math.radians(v); l=q['L2']+.05; x,z=q['x']+q['L1']*math.sin(m1)+l*math.sin(m2)-at(r)[0],q['z']-q['L1']*math.cos(m1)-l*math.cos(m2)-at(r)[1]
        else: held(x,z,r,1 if r<30 else -1)
        sk.x,sk.z,sk.rot=x,z,r; y.front(y.armL,d=.052); grip(y,y.armR,hx,hz,elbow=1); y.front(y.armR,d=.112)
        # the sheaf stands until it is cut, then it hangs in her hand
        wh=math.radians(y.hip.rot); wx,wz=hx*math.cos(wh)-hz*math.sin(wh),hx*math.sin(wh)+hz*math.cos(wh)+y.hip.z
        for i,q in enumerate(sheaf):
            a=sw[0] if i==0 else sw[1]; b=(-.10,-.36,-.22)[i]; k=ramp(p,a,a+.12); rr=-(42+5*i)*ramp(p,a+.05,a+.42)-3*math.exp(-max(0,p-a-.40)*4)*math.sin((p-a)*11)*(p>a+.4); w0=2.2*math.sin(1.7*p+i); ang=(1-k)*(w0+5*ramp(p,a-.22,a))+k*rr; ga=math.radians(ang); hx_,hz_=wx+.42*math.sin(ga)+(.02*i-.02),wz-.42*math.cos(ga); q.x=b*(1-k)+hx_*k; q.z=0*(1-k)+hz_*k; q.rot=ang
        act(y,p,eyes=eyes,mouth_=m,look=look_,turn=turn,seed=41); y.feat.z=.024*up_; y.hf.z=.012*up_; y.neck.rot=kf(p,(0,2),(1.0,2),(1.3,-3),(2.7,-3),(3.1,1)) if not two else 1+4.5*ramp(p,3.5,4.4); breathe(y,p,.003*(ramp(p,.2,.8) if not two else 1-e))
        if t<cut: g.line.draw([GI],thin=ramp(p,1.06,1.42)); crumb.set(p-1.06,GS)
        else: q=ramp(p,T[18],T[18]+.36,lambda x:x); g.line.draw([part(GI,0,q)] if q>0 else []); g.line.q.glow=1.15+.9*math.exp(-max(0,p-T[18]-.3)*3.2)*(p>T[18]+.2); star.set(p-T[18]-.10,GS)
        n=int(p>=sw[1]-.08); chaff.set(p-(sw[n]-.02),[(-.10-.26*n,.42),(.0-.26*n,.50),(-.2-.26*n,.36)])
    return up
# ------------------------------------------------------------------ s4c: her room at dusk
C4C1=front(-1.36,1.42,1.20,d=0.); MOON=dict(x=0.,z=0.,d=-5.2,r=.375); MOON['x'],MOON['z']=unscr(C4C1,-.158,.068,-5.2); RINGK=1.32
def eas(x): x=clamp(x); return .35*x+.65*smooth(x)
def cam4c(t): return lerpc(C4C0,C4C1,smoother(clamp((t-.22)/3.3))*.985+.015*clamp((t-3.2)/1.75))
@shot('s4c',exp=1.12)
def s4c(c):
    c.spp=(16,64)      # blurred edges: fewer samples leave boiling sand
    S=c.S; r=room(S,night=True,lampk=0.,moon=False,cal='11'); r.table.visible=False; r.cal.visible=False; S.skysheet.tex=gradient(((0,'#c98ab0'),(.20,'#a878bd'),(.34,'#6f63b4'),(.56,'#3a4494'),(1,'#1a2360'))); S.amb='#8176c8'; S.ambk=.34; S.top='#8a86d8'; S.topk=.14; S.bg='#1a1f4a'
    w=Wife(S,x=.10,d=.66,ppu=620); w.root.z=.20
    sky_=S.light(Light(-2.6,2.7,4.4,9,'#b9a8ff',r=1.5)); face=S.light(Light(-1.15,1.55,2.0,1.15,'#ffd9c0',r=.45,range=3.4)); beam=S.light(Light(-1.75,2.2,-1.5,6,'#b9ccff',r=.30,facing=(.1,-.25,1)))
    for q in S.sheets:
        if q.d<-3 and q is not S.skysheet: q.color=lin('#5a4f94' if q.d<-4 else '#443c7c')
    moon=disc(S,MOON['x'],MOON['z'],MOON['r'],MOON['d'],color='#fbe4a6',emi='#ffd684',glow=.90,halo='#ffd9a0',hk=.30,hr=3.4)
    # the line: from the handle of the sickle over the blade to the window and once round its frame
    gi=giyeok(S.node(x=G4C['x'],z=G4C['z'],d=G4C['d']),s=.80,glow=.95); A=GI[::-1]*.80+np.array([G4C['x'],G4C['z']]); q=np.array([[-1.05,2.0],[-2.05,2.0],[-2.05,1.0],[-1.05,1.0],[-1.05,2.0]]); link=curve([tuple(A[-1]),(-.92,1.885),(-1.0,1.965),(-1.05,2.0)],10,.5,False); sq=np.vstack([np.linspace(a,b,30) for a,b in zip(q[:-1],q[1:])]); jig=np.array([[.004*math.sin(i*.55),.004*math.sin(i*.41+2)] for i in range(len(sq))]); sq=sq+jig
    P=np.vstack([A,link[1:-1],sq]); l=np.concatenate([[0],np.cumsum(np.hypot(*np.diff(P,axis=0).T))]); L=l[-1]; a1=l[len(A)-1]/L; a2=l[len(A)+len(link)-2]/L; run=Line(S,(-2.18,.88,-.72,2.12),.043,d=.17,R=760,seed=3,glow=.95); d1=Dust(S.node(d=.18),22,seed=21,size=.008,speed=.16,life=1.1,glow=.8); d2=Dust(S.node(d=.18),30,seed=22,size=.008,speed=.22,life=1.0,glow=.8)
    ring=Line(moon,(-.62,-.62,.62,.62),.092,d=.08,R=420,seed=5,glow=1.05); R0=MOON['r']*RINGK; RP=np.array(ringpts(0,0,R0,a0=82,n=60)); d3=Dust(moon,24,d=.12,seed=23,size=.018,speed=.6,life=1.0,glow=.9,grav=1.6)
    T=c.syl('n11'); m0=.14; m1=T[2]+.16; o0=T[8]; o1=T[10]+.18
    c.snd('chalk',m0,.9,-.3,'the line runs from the sickle to the window and round its frame, until %.2f'%m1); c.snd('chalk',o0,.9,0,'a ring round the moon, until %.2f'%o1); c.snd('shimmer',T[11],.35,0,'the moon grows brighter, very soft')
    def up(t):
        p=twos(t); shoot(S,cam4c(t),ap=.03,focus=None)
        # line
        gi.line.draw([GI]); gi.line.q.glow=.95-.40*ramp(p,m0,m0+.5); h=ramp(p,m0,m1,eas) if p>=m0 else 0; tail=ramp(p,m1+.02,m1+.34); run.draw([part(P,a1+(a2-a1)*tail,a1+(1-a1)*h)] if h>0 else [])
        run.q.glow=.95+.9*math.exp(-max(0,p-m1)*4)*(p>=m1); d1.set(p-m1-.06,link); d2.set(p-m1+.10,sq)
        # moon
        k=ramp(p,1.22,2.86,lambda x:out(smooth(x),1.5)); moon.x=MOON['x']-.10*(1-k); moon.z=MOON['z']-1.42*(1-k); b=ramp(p,T[11],T[13]+.1); moon.disc.glow=.72+.18*k+.42*b; moon.halo.color=tuple(q*(.16+.18*k+.34*b) for q in lin('#ffd59a')); u=ramp(p,o0,o1,eas); ring.draw([part(RP,0,u)] if u>0 else []); ring.q.glow=1.05+.8*math.exp(-max(0,p-o1)*4)*(p>=o1); d3.set(p-o1+.18,RP); beam.power=4+20*k+8*b; S.ambk=.34+.03*k
        # she writes with her finger in the air what she sees; then she makes room, so that nothing of her stays at the edge of the picture
        w.root.x=.10+.16*ramp(p,2.0,3.0)
        f=part(P,max(0,a1+(1-a1)*h-.001),a1+(1-a1)*h+.001) if h>0 else None; hx,hz=-.47,.66
        if f is not None and len(f): hx=-.56+.13*(f[-1][0]+1.55); hz=.86+.13*(f[-1][1]-1.5)
        e=ramp(p,.02,.20)*(1-ramp(p,m1+.12,m1+.55)); hx=-.22+(hx+.22)*e; hz=.38+(hz-.38)*e; grip(w,w.armL,hx,hz,elbow=1); w.front(w.armL,d=.09); grip(w,w.armR,.10,.40,elbow=1); w.front(w.armR,d=.08)
        up_=kf(p,(0,.35),(.35,.8),(1.2,.8),(2.4,1.)); w.feat.z=.020*up_; w.hf.z=.010*up_; w.neck.rot=3.5*up_; act(w,p,eyes='wide' if m1-.1<p<m1+.5 else 'open',mouth_='shut' if p<m1-.2 else 'smile',look=(-1.5,.4+1.0*up_),turn=-.62,brow=.5*ramp(p,.2,.5),seed=12); breathe(w,p,.006)
    return up
# ------------------------------------------------------------------ s4d: the letter is he
class Him(Husband):
    """the husband as the letter ㅎ: the whole round face under a straight brim, the eyes stay in the shadow of the hat. s.grin 0..1"""
    HZ=.345; small=False
    def build(s):
        s.grin=0.; super().build(); h=s.head; s.hat.z=s.HZ; s.hat.d=.052; s.facep.visible=False; h.sheets[0].visible=False; s.sideh.visible=False; s.scarfn.z-=.035; HEAD=union(ell(0,.165,.236,.236),rrect(-.224,.17,.448,.20,.07),ell(0,.345,.170,.085))
        s.S(h,union(ell(-.242,.150,.038,.054),ell(.242,.150,.038,.054)),SKIN2,d=-.004); s.S(h,union(blob([(-.205,.36),(-.262,.33),(-.262,.21),(-.225,.165),(-.19,.25)]),blob([(.205,.36),(.262,.33),(.262,.21),(.225,.165),(.19,.25)])),'#d9d4cc',d=.018,bevel=1.2); s.facep=s.S(h,HEAD,s.skin,d=.01,bevel=1.2,round=.02)
        a,b=raster(clip(HEAD.buffer(-.002),box(-1,.13,1,1)),700); z=np.linspace(b[3],b[1],a.shape[0])[:,None]; x=np.linspace(b[0],b[2],a.shape[1])[None]; k=np.clip((z-(.142+.50*x*x))/.070,0,1); s.shade=h.sheet(None,'#3b2018',rect=b,d=.041,th=0,flags=PUPPET,grain=-1,name='shade'); s.shade.alpha=mask_tex(a*(k*k*(3-2*k))*np.clip(.86-5.*np.clip(z-.27,0,1),.30,1))
    def draw_face(s):
        F=s.feat; g=s.grin; s.hat.x=0
        for k in (-1,1): s.S(F,ell(k*(.150+.004*g),.098+.012*g,.049,.036+.003*g),BLUSH,d=0,th=.003,wob=0,bevel=.3,trans=.2)
        base=s.S(F,ell(0,.13,.2,.18),s.skin,d=-.004,th=0,wob=0,bevel=0,flags=0); inked(base,s.ppu,lambda line,dot:[line([(k*.080,.108+.006*g),(k*(.117+.004*g),.072+.008*g),(k*(.117+.004*g),.024+.012*g)],.0055) for k in (-1,1)],'#b07a55')
        s.S(F,blob([(-.028,.142),(-.041,.106),(0,.083),(.041,.106),(.028,.142),(0,.200)]),SKIN2,d=.008,th=.014,wob=0,bevel=1.3,round=.016)
        if s.small:      # seen from far away: a fuller moustache with its ends curled up and a clear smile below it, or the two would look like lips
            for k in (-1,1): s.S(F,blob([(k*.001,.090),(k*.040,.093),(k*.082,.084),(k*.118,.100),(k*.140,.112),(k*.132,.078),(k*.096,.054),(k*.050,.050),(k*.001,.066)]),'#f4efe6',d=.012,th=.010,wob=0,bevel=1.2)
            s.S(F,stroke([(.078*u,-.004+.036*u*u) for u in (-1,-.5,0,.5,1)],[.006,.011,.013,.011,.006]),'#7d4434',d=.004,th=0,wob=0); return
        for k in (-1,1): s.S(F,blob([(k*.003,.080),(k*.050,.081+.006*g),(k*.090,.064+.012*g),(k*(.112+.004*g),.042+.022*g),(k*.070,.042+.010*g),(k*.030,.046),(k*.003,.058)]),'#f1ece3',d=.012,th=.010,wob=0,bevel=1.2)
        w=.046+.016*g; h=.012+.010*g; s.S(F,stroke([(w*u,.014+h*u*u) for u in (-1,-.5,0,.5,1)],[.005,.009,.011+.002*g,.009,.005]),'#8f4338',d=.004,th=.002,wob=0)
def lamp_hood(p,ppu=420):
    """a street lamp: tin hood with a warm bulb. n.set(level)"""
    n=p.node(); n.sheet(rrect(-.007,.11,.014,1.6,0),'#1a1c33',d=-.01,ppu=120,th=0); n.sheet(blob([(-.035,.13,1),(.035,.13,1),(.06,.08),(.20,-.02,1),(-.20,-.02,1),(-.06,.08)]),'#33415e',d=.03,th=.05,ppu=ppu,bevel=1.4,round=.02); n.bulb=n.sheet(ell(0,-.035,.075,.062),'#ffe9b8',d=0,emi='#ffbf66',glow=1.6,glowlo=.8,ppu=ppu)
    n.halo=n.sheet(None,'#ffffff',rect=(-.95,-1.0,.95,.90),d=-.03,flags=NOFOG|UNLIT|ADD|SHARP,grain=-1); n.halo.alpha=mask_tex(np.clip(1-np.hypot(*np.meshgrid(np.linspace(-1,1,256),np.linspace(-1,1,256))),0,1)**2.4)
    def set_(k): n.bulb.glow=1.8*k; n.bulb.color=mix('#5a6080','#ffe9b8',min(1,k*1.4)); n.halo.color=tuple(q*.62*k+1e-4 for q in lin('#ff9a3c'))
    n.set=set_; set_(1.); return n
HX,HD=0.,2.2; HNZ=1.265                          # he stands here; height of his neck
FACE=dict(rx=.264,rz=.203,z=.085)                # the circle round his face, from the neck
MOONRING=dict(x=MOON['x'],z=MOON['z'],d=MOON['d']+.08,s=MOON['r']*RINGK); C4D0=match(cam4c(5.),MOONRING,dict(x=HX,z=HNZ+FACE['z'],d=HD+.16,s=FACE['rx'])); C4D1=front(HX,1.530,1.02,d=HD+.16)
def tunnel(S):
    """the lane at night, looked at along its length: house fronts left and right, one behind the other, like a tunnel book"""
    r=np.random.default_rng(6)
    for i,(d,x,h,c,rc) in enumerate(((1.0,.98,2.05,'#3a3a66','#232a4e'),(-.35,.92,1.95,'#33396a','#1f2850'),(-1.8,.74,1.90,'#2d376c','#1c2752'),(-3.4,.52,1.80,'#28346c','#1a2656'))):
        for k in (-1,1):
            n=S.node(x=k*x,d=d+.05*k); w=2.6; H=h+.10*r.uniform(-1,1); wx=.30+.12*r.random(); wz=1.05+.10*r.random(); hole=rrect(min(k*wx,k*(wx+.50)),wz,.50,.44,.01); n.sheet(cut(rrect(min(0,k*w),-.1,w,H+.1,.008),hole),c,d=0,ppu=130,th=.04)
            n.sheet(None,'#f0c27a',rect=(min(k*wx,k*(wx+.50)),wz,max(k*wx,k*(wx+.50)),wz+.44),d=-.06,emi='#ff9d3e',glow=.60,flags=0,name=f'tw{i}{k}'); n.sheet(lattice(min(k*wx,k*(wx+.50)),wz,.50,.44,3,3,.02,.035),'#241a26',d=.02,ppu=160)
            tiles(n,min(-.22*k,k*w),max(-.22*k,k*w),H-.03,3,r=.10,color=rc,d=.26,seed=i*2+(k>0))
            roof=n.sheets[-4:] if k>0 else []; n.light(Light(k*(wx+.25),wz+.2,.45,.60,'#ff9d3c',r=.3,range=2.2))
            for q in n.sheets: q.edge=tuple(.86*a+.14*b for a,b in zip(q.color,q.edge)); q.bevel*=.6
            for q in roof: q.color=q.edge=tuple(.42*x for x in q.color); q.bevel=0; q.th=.004; q.visible=q is not roof[-1] and not (i==0 and q is roof[0])      # the moon and the light behind him would draw bright lines on its edges
def held_brim(p,arm,ppu=900):
    """the hand that takes the end of the brim: palm behind it, thumb and one fingertip in front"""
    n=arm['hand']; n.sheets[0].visible=False; w=.115; k=-1 if arm is p.armL else 1
    p.S(n,union(ell(0,-w*.42,w*.47,w*.52),*[stroke([(a*w*.20,-w*.55),(a*w*.27,-w*(1.16-.10*abs(a+.3)))],[w*.25,w*.21]) for a in (-1.5,-.45,.6,1.55)]),p.skin,d=0,ppu=ppu,bevel=1.2)
    n.thumb=p.S(n,stroke([(k*w*.34,-w*.16),(k*w*.56,-w*.50),(k*w*.50,-w*.92)],[w*.32,w*.30,w*.24]),mix(p.skin,SKIN2,.35),d=.088,ppu=ppu,bevel=1.3); return n
HEUT=(path([(-.088,.208),(.0,.216),(.092,.228)]),path([(-.340,.018),(-.18,-.004),(0,-.011),(.18,-.004),(.340,.020)]),np.array(ringpts(0,FACE['z'],FACE['rx'],FACE['rz'],a0=96,n=70)))      # the chalk letter over him: short stroke, brim (both in the units of the hat), circle (in those of the head)
@shot('s4d',exp=1.08)
def s4d(c):
    S=c.S; night(S,moon=.45,fill=.30); sky(S,moon=None,stars=80,hills=(('#26397a',2.2,-5.0),)); ground(S,'#4a4560'); tunnel(S)
    c.spp=(40,96)      # narrow lit windows far behind the sharp plane: few samples would leave sand instead of a soft glow
    m=Him(S,x=HX,d=HD,ppu=820); LX,LZ,LD=-.74,1.93,HD-.62; lp=lamp_hood(S.node(x=LX,z=LZ,d=LD)); key=S.light(Light(-1.45,2.75,HD+1.7,9,'#ffb56a',r=.5)); warm=S.light(Light(LX+.12,LZ-.10,HD+.25,1.5,'#ffa24a',r=.25,range=3.2)); fill=S.light(Light(1.5,1.4,HD+3.2,3,'#ffc79a',r=1.0)); rim=S.light(Light(.95,2.35,HD-.75,2.4,'#8fb0ff',r=.3,range=2.4,facing=(-.55,-.45,.6))); cold=S.light(Light(-.6,2.1,HD+3.4,7,'#c9d6ff',r=.9))
    T=c.syl('n12'); held_brim(m,m.armL)
    old=Line(m.head.node(z=FACE['z'],d=.10,sx=FACE['rx']/(MOON['r']*RINGK),sz=FACE['rx']/(MOON['r']*RINGK)),(-.62,-.62,.62,.62),.092,R=420,seed=5,glow=1.05); OP=np.array(ringpts(0,0,MOON['r']*RINGK,a0=82,n=60))
    top=Line(m.hat,(-.42,-.08,.42,.32),.039,d=.06,R=860,seed=31,glow=.95); ring=Line(m.head,(-.36,-.19,.36,.41),.039,d=.10,R=860,seed=32,glow=.95)
    A,B,C=HEUT
    d0=Dust(m.head,56,d=.13,seed=41,size=.0046,speed=.26,life=1.0,glow=.8); d1=Dust(m.hat,20,d=.09,seed=42,size=.0046,speed=.30,life=1.0,glow=.8); d2=Dust(m.head,34,d=.13,seed=43,size=.0046,speed=.28,life=1.1,glow=.8)
    on=.22; ta,tb,tc=T[3],T[4]+.05,T[4]+.31; te=tc+.44; OPF=OP*FACE['rx']/(MOON['r']*RINGK)+np.array([0,FACE['z']])
    # the greeting: the hand takes the brim on "모자", the hat is up on "당신" and settles
    g0,g1,g2,g3,g4=2.66,2.84,T[8]-.02,T[9]+.30,4.04
    c.snd('lamp_on',on,.6,-.4,'the street lamp comes on: he is there'); c.snd('chalk',ta,.6,0,'short stroke over the hat, until %.2f'%(ta+.14)); c.snd('chalk',tb,.8,0,'long stroke along the brim, until %.2f'%(tb+.26)); c.snd('chalk',tc,.9,0,'circle round his face, until %.2f'%te); c.snd('cloth',2.12,.35,-.2,'he raises his hand'); c.snd('cloth',g1,.45,-.1,'the hat is lifted, the two chalk strokes with it'); c.snd('tap',g4-.04,.40,0,'the hat settles')
    def up(t):
        p=twos(t); k=smoother(clamp((t-.08)/2.9)); shoot(S,lerpc(C4D0,C4D1,k),ap=.055,focus=None); w=0 if p<on else (.55 if p<on+.08 else (.80 if p<on+.16 else 1.)); lp.set(w); lp.rot=.8*math.sin(p*1.1); warm.power=1.5*w; key.power=.5+7.6*w; cold.power=7.0-6.2*w; fill.power=.8+1.0*w; S.ambk=.30-.05*w
        # chalk: the ring of the moon wears off, the letter is written
        old.draw([OP],thin=ramp(p,on+.02,on+.34)); d0.set(p-on-.04,OPF); a,b,u=ramp(p,ta,ta+.09),ramp(p,tb,tb+.20),ramp(p,tc,te,eas)
        top.draw(([part(A,0,a)] if a>0 else [])+([part(B,0,b)] if b>0 else [])); ring.draw([part(C,0,u)] if u>0 else []); gl=.95+.8*math.exp(-max(0,p-te)*3.5)*(p>=te); top.q.glow=ring.q.glow=gl; d1.set(p-tb-.10,B); d2.set(p-te+.16,C)
        # greeting
        L=kf(p,(g0,0),(g1,-.16),(g2,1.),(g3-.10,.93),(g3,.98),(g4-.02,-.05),(g4+.06,0)); press=.010*math.exp(-max(0,p-ta-.02)*14)*(p>=ta+.02)+.006*math.exp(-max(0,p-tb-.18)*14)*(p>=tb+.18); m.hat.z=m.HZ+.034*L-press; m.hat.rot=-7*max(0,L); m.hat.x=.016*max(0,L)
        nod=ramp(p,g1,g2)-ramp(p,g3,g4); m.neck.rot=1.2*math.sin(p*1.15+.6)-1.6*ramp(p,ta,te)+1.0*ramp(p,te,te+.5)-6.*nod; m.hip.rot=.5*math.sin(p*.9)-.8*nod; m.head.z=.006*w-.012*nod; m.scarfn.sheets[1].rot=2.0*math.sin(p*1.7+.4)+1.0*math.sin(p*3.1)+2.5*nod; m.root.sx=m.root.sz=1+.014*nod
        # his left hand on the picture: rest, up to the brim, holds it
        q=ramp(p,2.12,g0,smoother); r=math.radians(m.hat.rot); ex,ez=-.352,.004; bx=m.hat.x+ex*math.cos(r)-ez*math.sin(r); bz=HNZ+m.head.z+m.hat.z+ex*math.sin(r)+ez*math.cos(r); 
        if q<=0: m.bend(m.armL,-7,6,0)
        else: x0,z0=-.275,.64; x=x0+(bx-.050-x0)*q-.20*math.sin(math.pi*q)*(1-.35*q); z=z0+(bz-.030-z0)*q; m.reach(m.armL,x,z,elbow=1); m.armL['hand'].rot=kf(q,(0,0),(.35,-95),(.70,-190),(1,-248))-m.armL['up'].rot-m.armL['lo'].rot
        m.front(m.armL,q>.02,d=.080); m.grin=round(.30+.20*w*ramp(p,on,on+.4)+.35*ramp(p,tc,te)+.15*nod,1); m.face(); breathe(m,p,.004)
    return up
# ------------------------------------------------------------------ s4e: her name
NSIZE=.38*.46; NLAY=glyph.layout('김영희',NAMEF,NSIZE,.08); CU=NSIZE/(1-2*glyph.PAD)/256; INKN='#11121c'; PAPER='#efe0bd'      # the same writing as on sets.envelope; CU = one step of the 256-grid in which glyph.py draws a syllable
def npos(i,px,py): return NLAY[i][1]+(px-128)*CU,-(NLAY[i][2]+(py-128)*CU)
def sdf(m): a=(m>.5).astype(np.uint8); return cv2.distanceTransform(a,cv2.DIST_L2,5)-cv2.distanceTransform(1-a,cv2.DIST_L2,5)
def rast(g,box_):
    """polygon in grid units -> mask of the crop box_=(x0,y0,x1,y1), 4 pixels per unit"""
    x0,y0,x1,y1=box_; im=np.zeros(((y1-y0)*4,(x1-x0)*4),np.uint8)
    for p in polys(g):
        cv2.fillPoly(im,[np.round((np.array(p.exterior.coords)-(x0,y0))*32).astype(np.int32)],255,cv2.LINE_AA,3)
        for h in p.interiors: cv2.fillPoly(im,[np.round((np.array(h.coords)-(x0,y0))*32).astype(np.int32)],0,cv2.LINE_AA,3)
    return im.astype(np.float32)/255
def crop(m,b): return m[b[1]*4:b[3]*4,b[0]*4:b[2]*4]
def bbox(d): y,x=np.nonzero(d>0); return np.array([x.min(),y.min(),x.max()+1,y.max()+1],float)
def onto(d,a,b):
    """distance field d moved so that its box a comes to lie on box b"""
    kx,ky=(b[2]-b[0])/(a[2]-a[0]),(b[3]-b[1])/(a[3]-a[1]); return cv2.warpAffine(d,np.float32([[kx,0,b[0]-a[0]*kx],[0,ky,b[1]-a[1]*ky]]),(d.shape[1],d.shape[0]),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
class Inks:
    """flat ink on the envelope inside the crop box_ of syllable i; .show(mask, colour)"""
    def __init__(s,parent,i,box_,d=.004): a,b=npos(i,box_[0],box_[3]),npos(i,box_[2],box_[1]); s.box=box_; s.q=parent.sheet(None,INKN,rect=(*a,*b),d=d,th=0,flags=0,gcon=.06,gbump=.2,name=f'ink{i}{box_}'); s.q.visible=False; s.key=None
    def show(s,m,key,color=INKN):
        s.q.visible=True; s.q.color=lin(color)
        if key!=s.key: s.key=key; s.q.alpha=mask_tex(m)
    def hide(s): s.q.visible=False
class Thing:
    """a paper cut-out that belongs to one stroke of her name. Shapes in grid units (y down) of syllable i; (cx,cy) = its middle"""
    def __init__(s,parent,i,cx,cy,box_,target):
        s.n=parent.node(); s.i,s.cx,s.cy,s.box=i,cx,cy,box_; s.home=npos(i,cx,cy); s.parts=[]; s.blot=Inks(parent,i,box_); s.B=sdf(target); s.bb=bbox(s.B); s.A=None
    def G(s,g): return affinity.affine_transform(g,[CU,0,0,-CU,-s.cx*CU,s.cy*CU])
    def add(s,g,color,d,to='ink',**k): k={**dict(ppu=3600,wob=.0002,step=.004,th=.012,round=.0014,bevel=1.1),**k}; q=s.n.sheet(s.G(g),color,d=d,**k); q.flags|=PUPPET; s.parts.append((q,q.color,q.edge,to)); return q
    def silhouette(s,g,color): s.A=sdf(rast(g,s.box)); s.ba=bbox(s.A); s.col=color
    def sail(s,p,t0,t1,frm,spin=60,lift=1.25,sway=.05,big=1.0,flut=38):
        """frm: where it comes from (envelope units, from its place)"""
        k=clamp((p-t0)/(t1-t0)); s.n.visible=k>0; e=1-(1-k)**2.1; e=.25*k+.75*smooth(e) if k<1 else 1.; w=1-e; s.n.x=s.home[0]+frm[0]*w+sway*math.sin(k*7)*w; s.n.z=s.home[1]+frm[1]*w+.6*sway*math.sin(k*9+1)*w; s.n.d=.012+lift*w**1.15; s.n.rot=spin*w+7*math.sin(k*8)*w; s.n.yaw=flut*math.sin(k*8.5+.6)*w; s.n.pitch=-.6*flut*math.sin(k*7+1.9)*w; s.n.sx=s.n.sz=1+big*w
    def melt(s,u):
        """u 0..1: the colours soak with ink, the outline runs into the stroke"""
        if u<=0: s.blot.hide(); return
        s.n.visible=u<.34; a=smooth(u/.30); s.n.d=.012*(1-a)+.004
        for q,c0,e0,to in s.parts:
            c=lin(INKN if to=='ink' else PAPER); q.color=tuple(x+(y-x)*a for x,y in zip(c0,c)); q.edge=tuple(x+(y-x)*a for x,y in zip(e0,c)); q.bevel=1.1*(1-a)
            if q.ink is not None: q.inkcolor=tuple(x+(y-x)*a for x,y in zip(lin('#e3c98d'),c))
            if q.emi!=(0,0,0): q.glow=.36*(1-a)
        if u>=1: s.blot.hide(); return
        if u>.22: v=round(smoother((u-.22)/.72),3); bv=s.ba+(s.bb-s.ba)*v; s.blot.show(np.clip(((1-v)*onto(s.A,s.ba,bv)+v*onto(s.B,s.bb,bv))*.8+.5,0,1) if s.blot.key!=v else None,v,mix(s.col,INKN,smooth((u-.1)/.25)))
HE,HR=(112.5,121.5),23.2      # middle and half width of his face where the cut-out lands in 희
# the clean ㅎ of 희 in grid units, written with the same brush as the rest of the name: short stroke, brim stroke, circle
HDASH=curve([(103.6,73.4),(113.5,72.6),(126.4,69.2)],16,.5,False); HBRIM=curve([(88.6,90.2),(103,87.4),(122,86.9),(142.0,84.8)],16,.5,False)
R0=(115.2,120.0,18.5,17.0,8.5); RL=(*HE,HR,HR*.203/.264,5.6); R1=(115.5,119.0,22.8,20.4,4.7)      # the circle (x, y, half width, half height, brush): as a letter, round the landed face, round him at the end
HM,HZC,HWX=95.,.10,.92                                                                             # him at the end: grid units per unit of the puppet, height of the circle's middle on his head, width of the hat
def hring_pts(q,a=1.):
    """the circle, written from the top round to the left like an ㅇ; a: how much of it is there. A hand does not close it perfectly"""
    cx,cy,rx,ry,w=q; u=np.linspace(0,a,max(4,int(120*a))); an=np.radians(74+376*u); r=1+.035*np.sin(2*an+.9)+.020*np.sin(3*an+2.)+.045*np.clip((u-.93)/.07,0,1)-.030*np.clip((.06-u)/.06,0,1); return np.stack([cx+rx*r*np.cos(an),cy-ry*r*np.sin(an)],1),w*(1+.045*np.sin(5.2*u+1.1)+.030*np.sin(13*u))
def brush(S_,box_):
    """[(points, width or widths)] -> mask of the crop, 4 pixels per unit, round ends"""
    x0,y0,x1,y1=box_; im=np.zeros(((y1-y0)*8,(x1-x0)*8),np.uint8)
    for P,w in S_:
        q=np.round((np.asarray(P)-(x0,y0))*64).astype(int); w=np.broadcast_to(w,len(q))
        for a,b,v in zip(q[:-1],q[1:],w): cv2.line(im,(int(a[0]),int(a[1])),(int(b[0]),int(b[1])),255,max(1,int(round(v*8))),cv2.LINE_AA,3)
    return cv2.resize(im,((x1-x0)*4,(y1-y0)*4),interpolation=cv2.INTER_AREA).astype(np.float32)/255
def bw(P,k): u=np.linspace(0,1,len(P)); return 8.7*(1+.04*np.sin(4.1*u+k)-.02*np.cos(2*math.pi*u))
class HatInk:
    """the two strokes over the circle that are also his hat: mask(v), v=0 the strokes, v=1 the silhouette of the hat (crown and brim)"""
    def __init__(s,box_,cx,cy,m,zc,kx=1.,hz=Him.HZ):
        g=lambda pts:affinity.affine_transform(blob(pts),[m*kx,0,0,-m,cx,cy-(hz-zc)*m])
        crown=g([(-.175,-.01,1),(-.165,.12),(-.12,.185),(-.02,.165),(.02,.165),(.12,.185),(.165,.12),(.175,-.01,1)]); brim=g([(-.36,.012),(-.2,-.028),(0,-.036),(.2,-.028),(.36,.012),(.2,.026),(0,.03),(-.2,.026)]); s.P=[]
        for P,k,h in ((HDASH,.3,crown),(HBRIM,2.,brim)): a,b=[cv2.GaussianBlur(sdf(m_),(0,0),1.3) for m_ in (brush([(P,bw(P,k))],box_),rast(h,box_))]; s.P.append((a,bbox(a),b,bbox(b)))
    def mask(s,v,vc=None,dy=0.):
        """vc: the same for the short stroke; dy: moved down (grid units)"""
        o=None
        for (a,ba,b,bb),k in zip(s.P,(v if vc is None else vc,v)): t=ba+(bb-ba)*k; t=t+np.array([0,dy*4,0,dy*4]); m=np.clip(((1-k)*onto(a,ba,t)+k*onto(b,bb,t))*.8+.5,0,1); o=m if o is None else np.maximum(o,m)
        return o
class HimInk(Him):
    """his face exactly inside the circle of the letter; hair and shadow end at the line"""
    def build(s):
        super().build(); h=s.head; s.HZ=.318; s.hat.z=s.HZ; s.skin='#dda076'      # a shade deeper: his own lamp stands close and the white moustache has to stay white on it
        for q in h.sheets: q.visible=False
        E_=ell(0,HZC,R1[2]/HM,R1[3]/HM); s.facep=s.S(h,E_,s.skin,d=.01,bevel=.5,round=.02,wob=0)
        s.S(h,clip(union(*[blob([(k*.180,.37),(k*.262,.36),(k*.262,.21),(k*.232,.150),(k*.200,.24)]) for k in (-1,1)]),E_),'#d9d4cc',d=.018,bevel=1.0,wob=0)
        a,b=raster(clip(E_.buffer(-.002),box(-1,.12,1,1)),900); z=np.linspace(b[3],b[1],a.shape[0])[:,None]; x=np.linspace(b[0],b[2],a.shape[1])[None]; k=np.clip((z-(.150+.50*x*x))/.070,0,1); s.shade=h.sheet(None,'#3b2018',rect=b,d=.041,th=0,flags=PUPPET,grain=-1,name='shade'); s.shade.alpha=mask_tex(a*(k*k*(3-2*k))*.62)
    def draw_face(s):
        super().draw_face()
        for q in s.feat.sheets: q.ink=None      # without the folds of his cheeks: so small they look like scratches beside the moustache
@shot('s4e',exp=1.0)
def s4e(c):
    CH=.50      # so long the chalk letter of the shot before still stands here, in the dark; all times below are counted from its fall
    S=c.S; K=4.; S.ao=.7; S.aor=.22; W=[a-CH for a in c.syl('w2')]; N=[a-CH for a in c.syl('n13')]; E=S.node(sx=K,sz=K)
    # the letter lies on his folded scarf, as in s3d (scarfpad there)
    pad=E.sheet(rrect(-.52,-.33,1.04,.66,.03),'#bd5f26',d=-.014,ppu=620,wob=.002,th=.02,gcon=.34,gbump=.9,name='scarf'); inked(pad,620,lambda line,dot:[line([(-.54,z),(-.42,z+.003),(-.32,z+.001),(0,z),(.32,z+.002),(.42,z-.001),(.54,z)],.0034,taper=False) for z in np.arange(-.318,.33,.0188)],'#9a4419',.55)
    e=envelope(E,ppu=700); f=e.face; R=3400; f.alpha,f.b=shape_tex(handcut(rrect(-.31,-.19,.62,.38,.004),.0006,.03,3),1100,.003); e.sheets[1].visible=False; f.th=.010; H_,W_=int((f.b[3]-f.b[1])*R),int((f.b[2]-f.b[0])*R); f.inkcolor=lin(INKN); f._key=None
    big={ch:glyph._big(NAMEF,ch,1024) for ch in '김영희'}; xx,yy=np.meshgrid(np.arange(1024)/4,np.arange(1024)/4); RING=((xx<98)|((yy>104)&(xx<112))).astype(np.float32); BAR=(((xx>95.5)&(yy<105.5))|(xx>=112)).astype(np.float32)
    # every stroke of the three syllables: (mask, middle, its number in glyph.py, does a cut-out take its place?)
    PC=[[(big['김'][0],1.,0),(big['김'][1],1.,1),(big['김'][2],1.,1)],[(big['영'][0],1.,0),(big['영'][1],RING,1),(big['영'][1],BAR,0),(big['영'][2],1.,1)],[(big['희'][0],1.,1),(big['희'][1],1.,1),(big['희'][2],1.,0)]]; NO=((0,1,2),(0,1,1,2),(0,1,2))
    def syllable(i,t,can,k=1.,kt=1.):
        """one syllable like glyph.cell draws it; k: how dark the strokes are that stay ink, kt: those that a cut-out replaces"""
        ch,x,y,s_=NLAY[i]; n=int(round(s_*R/(1-2*glyph.PAD))); q=n/1024; T_=glyph.scatter(NAMEF,ch,NAMESEED*97+i); x0,y0=int(round(W_/2+x*R-n/2)),int(round(H_/2+y*R-n/2)); o=can[y0:y0+n,x0:x0+n]
        for (P_,mk,th),j in zip(PC[i],NO[i]):
            kk=kt if th else k
            if kk<=.004: continue
            m,cx,cy=P_[0]*mk,P_[1],P_[2]; a,fl_,tx,ty=T_[j]; tx,ty=tx*1024,ty*1024; w=.45; u=glyph.back((t-(1-w)*j/2)/w,1.1) if 0<t<1 else float(t>=1); fx=fl_+(1-fl_)*clamp(u); fx=(.22 if fx>=0 else -.22) if abs(fx)<.22 else fx; A=np.vstack([glyph._aff(cx,cy,a*(1-u),fx,tx+(cx-tx)*u,ty+(cy-ty)*u-math.sin(math.pi*clamp(u))*51),[0,0,1]]); M=(np.array([[q,0,(q-1)/2],[0,q,(q-1)/2],[0,0,1]])@A)[:2].astype(np.float32); np.maximum(o,cv2.warpAffine(m,M,(n,n),flags=cv2.INTER_LINEAR)*kk,out=o)
    HB_=(66,46,162,164); r_,rw=hring_pts(R0); clean=brush([(HDASH,bw(HDASH,.3)),(HBRIM,bw(HBRIM,2.)),(r_,rw)],HB_)
    def ink(ts,ks,kt,hh=0):
        """ts: how far each syllable has come together, ks / kt: how dark its strokes are, hh=1: with the clean ㅎ"""
        key=tuple(round(float(x),3) for x in (*ts,*ks,*kt,hh))
        if f._key!=key:
            can=np.zeros((H_,W_),np.float32); [syllable(i,key[i],can,key[3+i],key[6+i]) for i in range(3)]; f._key=key
            if hh: _,x,y,s_=NLAY[2]; n=int(round(s_*R/(1-2*glyph.PAD))); q=n/1024; x0,y0=int(round(W_/2+x*R-n/2)),int(round(H_/2+y*R-n/2)); o=can[y0:y0+n,x0:x0+n]; np.maximum(o,cv2.warpAffine(clean,np.float32([[q,0,HB_[0]*4*q+(q-1)/2],[0,q,HB_[1]*4*q+(q-1)/2]]),(n,n),flags=cv2.INTER_LINEAR),out=o)
            f.ink=mask_tex(can)
    # ---- the five cut-outs
    b=(70,76,146,160); sk=Thing(E,0,108,117,b,crop(big['김'][1][0],b)); han=stroke([(121.5,98),(103.5,150)],[10.5,12]); bl=blob([(78,117,1),(90,100),(106,90),(125,88,1),(127,101,1),(112,101.5),(97,106.5)]); col=stroke([(123.5,92),(119.5,105)],[14,13])
    sk.add(han,'#9a6238',.0); sk.add(bl,'#c3cad4',.010,gcon=.08); sk.add(col,'#5b4a42',.020); sk.silhouette(union(han,bl,col),'#5a4a44')
    b=(112,114,194,186); wi=Thing(E,0,153,150,b,crop(big['김'][2][0],b)); fr=cut(rrect(125,125,56,48,1.5),rrect(134,134,38,30,.6)); sill=rrect(120,172,66,6.5,1.5); wi.add(rrect(131,131,44,36,0),'#7a70c4',.0,'paper',th=.004); wi.add(poly([(131,167),(131,156),(142,153),(156,157),(175,152),(175,167)]),'#4b4596',.005,'paper',th=.003); wi.add(fr,'#7d4b2c',.014); wi.add(sill,'#8c5a37',.022); wi.silhouette(fr,'#7d4b2c')
    def moonthing(i,cx,cy,b,target): m=Thing(E,i,cx,cy,b,target); m.add(ell(cx,cy,21.,21.),'#443f9c',.0); m.add(union(*[ell(cx+17.*math.cos(a),cy+17.*math.sin(a),s_) for a,s_ in ((2.6,1.1),(-.9,.6),(-.35,1.0))]),'#fff6da',.004,th=.0,lm=420); q=m.add(ell(cx,cy,12.6,12.6),'#f6e2ae',.012,'paper',emi='#ffdb8e',glow=.36,glowlo=.9,gcon=.1); inked(q,3600,lambda line,dot:[dot(a*CU,b*CU,r_*CU,r_*CU*.86) for a,b,r_ in ((-4.6,-1.2,4.2),(-1.2,3.4,2.4),(5.2,-6.0,1.5))],'#e3c98d'); m.silhouette(cut(ell(cx,cy,21,21),ell(cx,cy,12.4,12.4)),'#443f9c'); return m
    p1=big['영'][1][0]*RING; b=(64,88,122,148); m1=moonthing(1,92.5,117.5,b,crop(p1,b)); b=(130,122,190,184); m2=moonthing(1,159,152,b,crop(big['영'][2][0],b))
    # ---- the hat with the round face: the puppet of the shot before, only his head
    cx,cy,rr=*HE,HR; sc=1.03*rr*CU/FACE['rx']; HX_,HZ_=npos(2,cx,cy); fl=E.node(); h=Him(fl,ppu=420,scale=sc); h.root.z=-(HNZ+FACE['z'])*sc; h.scarfn.visible=False
    for q in h.hip.sheets: q.visible=False
    for a in (h.armL,h.armR): a['up'].visible=False
    for l in h.legs: l.visible=False
    h.grin=.8; h.small=True; h.face(); FL=.34
    for nd,_ in h.root.walk():
        for q in nd.sheets: q.lm=300      # tiny: with the usual light map parts of the brim would turn black
    def paper(h,fl_=FL):
        """makes the puppet flat like a drawing -> tint(u, uh): u 0 his own colours, 1 paper; uh the same for the hat (1 = ink)"""
        HP=[]
        for nd,_ in h.root.walk():
            nd.d*=fl_
            for q in nd.sheets: q.d*=fl_; q.th*=.5; HP.append((q,q.color,q.edge,q.inkcolor,'ink' if nd is h.hat else 'paper',q.bevel,q.th,q.d))
        HN=[(nd,nd.d) for nd,_ in h.root.walk()]
        def tint(u,uh):
            fa=1-.97*max(u,uh)
            for nd,d0 in HN: nd.d=d0*fa
            for q,c0,e0,i0,to,b0,t0,d0 in HP: a=uh if to=='ink' else u; q.bevel=b0*(1-a); q.th=t0*(1-a); q.d=d0*fa; g=lin(INKN if to=='ink' else PAPER); q.color=tuple(x+(y-x)*a for x,y in zip(c0,g)); q.edge=tuple(x+(y-x)*a for x,y in zip(e0,g)); q.inkcolor=tuple(x+(y-x)*a for x,y in zip(i0,g))
        return tint
    tint=paper(h)
    # at the end he stands in the circle of the letter
    s2=HM*CU; X2,Z2=npos(2,R1[0],R1[1]); f2=E.node(x=X2,z=Z2,d=.004); h2=HimInk(f2,ppu=760,scale=s2); h2.root.z=-(HNZ+HZC)*s2; h2.scarfn.visible=False; f2.visible=False; h2.hat.sx=HWX
    for q in h2.hip.sheets: q.visible=False
    for n_ in (h2.armL['up'],h2.armR['up'],*h2.legs): n_.visible=False
    h2.grin=1.; h2.small=True; h2.face(); tint2=paper(h2)
    for nd,_ in h2.root.walk():
        for q in nd.sheets: q.lm=300
    # the letter while it changes: the circle and the two strokes that are his hat, each on its own sheet of ink
    hring=Inks(E,2,HB_); hhat=Inks(E,2,HB_); hhat.q.name='hatink'; HL=HatInk(HB_,*HE,1.03*HR/FACE['rx'],FACE['z']); H2=HatInk(HB_,R1[0],R1[1],HM,HZC,HWX,h2.HZ)
    def circle(q0,q1,k,a=1.):
        key=(q0,q1,round(k,3),round(a,3)); q=tuple(x+(y-x)*k for x,y in zip(q0,q1)); hring.show(None if hring.key==key else brush([hring_pts(q,a)],HB_),key)
    def hats(L_,v,vc=None,dy=0.): key=(L_ is HL,round(v,3),vc and round(vc,3),round(dy,2)); hhat.show(None if hhat.key==key else L_.mask(v,vc,dy),key)
    # ---- light: a lamp from the upper left; at the end his own
    S.amb='#c9a77c'; S.top='#fff0d8'; key=S.light(Light(-1.9,2.3,3.4,24,'#ffdcaa',r=.42)); fill=S.light(Light(2.4,-1.2,4.4,8,'#ffe9d0',r=1.2)); his=S.light(Light(X2*K,Z2*K+.10,.5,0,'#ffb066',r=.12))
    # the glow round him lies on the paper only: the ink of her name stays dark, his face is not burnt out by it
    can=np.zeros((H_,W_),np.float32); [syllable(i,1.,can,1.,0. if i==2 else 1.) for i in range(3)]; gx,gy=np.meshgrid((np.arange(W_)+.5)/R-W_/2/R-X2,H_/2/R-(np.arange(H_)+.5)/R-Z2); rr_=np.hypot(gx,gy); halo=E.sheet(None,'#ffffff',rect=(-W_/2/R,-H_/2/R,W_/2/R,H_/2/R),d=.0015,flags=NOFOG|UNLIT|ADD|SHARP,grain=-1,name='glow'); halo.alpha=mask_tex((.62*np.exp(-(rr_/.105)**2)+.38*np.exp(-(rr_/.23)**2))*(1-np.clip(can,0,1))); halo.visible=False
    TS=[W[0],W[1],W[2]]; A1,A2,A3=(.02,.66),(.16,.82),(1.62,2.34); A4,A5=(1.86,2.58),(3.02,3.86)
    for (a,b_),x,n in ((A1,-.6,'the sickle'),(A2,.3,'the window frame'),(A3,-.4,'the first moon'),(A4,.5,'the second moon'),(A5,.6,'the hat with the round face')): c.snd('whoosh',CH+a+.05,.35,x,n+' sails in'); c.snd('paper',CH+b_-.03,.35,x*.5,n+' lands on the envelope')
    for i,x in enumerate(TS): c.snd('fold',CH+x,.9,(-.3,0,.3)[i],'the strokes slide into place')
    r0=N[5]-.12; g0,g1,g2,g3,g4=N[8]-.20,N[8]-.02,N[9]+.14,N[11]+.08,N[12]+.38; c.snd('lamp_on',CH+N[5]+.04,.35,.3,'soft: his light goes on in the last letter'); c.snd('cloth',CH+g1,.40,.3,'the hat is tipped'); c.snd('tap',CH+g4,.40,.3,'the hat settles')
    # the chalk ㅎ that was drawn over him, exactly where it stood on the last picture of s4d, with the same grain; then it crumbles, the lamp comes on and under it lies her name
    kt=1.3652; hc=S.node(x=.0183*kt,z=.0923*kt,d=.092,rot=-1.656,sx=kt,sz=kt*1.004); kr=1.3639; rc=S.node(x=.0084*kr,z=-.254*kr,d=.080,rot=-1.656,sx=kr,sz=kr*1.004); ctop=Line(hc,(-.42,-.08,.42,.32),.039,R=860,seed=31,glow=.95); cring=Line(rc,(-.36,-.19,.36,.41),.039,R=860,seed=32,glow=.95)
    cd1=Dust(hc,46,d=.02,seed=44,size=.0056,speed=.20,life=.95,glow=.9,grav=.75); cd2=Dust(rc,60,d=.02,seed=45,size=.0056,speed=.20,life=.95,glow=.9,grav=.75); c.snd('chalk',.36,.35,0,'the chalk letter crumbles, until .52'); c.snd('lamp_on',.44,.35,-.4,'soft: the lamp over the letter')
    LA=((.36,.80),(2.04,2.52),(3.46,3.86)); m0=TS[2]+.02; m1_=.52         # while the cut-outs land, the strokes they stand for fade
    def up(t):
        cr=twos(t)-.40; ctop.draw([HEUT[0],HEUT[1]],thin=ramp(cr,0,.34)); cring.draw([HEUT[2]],thin=ramp(cr,.04,.38)); cd1.set(cr,np.vstack(HEUT[:2])); cd2.set(cr-.03,HEUT[2]); lit=ramp(t,.42,.98)
        z=clamp(t/(4.8+CH)); t=t-CH; p=twos(max(t,0.)) if t<0 else twos(t); z=.45*z*(2-z)+.55*smoother(z); q=smoother(clamp((t-4.9)/3.4)); hw=1.42+(.945-1.42)*z-.075*q; shoot(S,front(.016*z+.012*q,.028*z+.010*q,hw),ap=.03,focus=None)
        live=p>=r0; u=clamp((p-m0)/m1_); rest=u>=1 and not live
        ink([ramp(p,x-.06,x+.42,lambda v:v) for x in TS],[1-.45*ramp(p,a,b_)*(1-ramp(p,x-.06,x+.10)) for (a,b_),x in zip(LA,TS)],[(1-ramp(p,a,b_)) if p<x+.55 or x==TS[2] else 1. for (a,b_),x in zip(LA,TS)],int(rest))      # from here on the ㅎ is only ever the clean one
        # the cut-outs
        sk.sail(p,*A1,(-.34,.17),spin=75,big=1.2); wi.sail(p,*A2,(-.02,-.30),spin=-50,big=1.0); m1.sail(p,*A3,(-.42,-.02),spin=-90,big=1.0); m2.sail(p,*A4,(.02,.30),spin=80,big=1.0)
        for th,x in ((sk,TS[0]),(wi,TS[0]+.06),(m1,TS[1]),(m2,TS[1]+.06)): th.melt(clamp((p-x-.10)/.50))
        # him: lands and is written down: his hat becomes the two strokes, a brush goes round his face
        hring.hide(); hhat.hide(); fl.visible=f2.visible=False
        if not live:
            k=clamp((p-A5[0])/(A5[1]-A5[0])); fl.visible=0<k and u<.50; e_=1-(1-k)**2.1; e_=.25*k+.75*smooth(e_) if k<1 else 1.; w=1-e_; fl.x=HX_+.36*w+.05*math.sin(k*7)*w; fl.z=HZ_+.19*w+.03*math.sin(k*9)*w; fl.d=.012+1.25*w**1.15; fl.rot=-42*w+6*math.sin(k*8)*w; fl.yaw=34*math.sin(k*8.5+.6)*w; fl.pitch=-20*math.sin(k*7+1.9)*w; fl.sx=fl.sz=1+1.0*w; tint(smooth(u/.45),smooth(u/.26)); h.hat.z=h.HZ; h.hat.rot=h.hat.x=0; h.hat.visible=u<.28
            if 0<u<1:
                circle(RL,R0,over((u-.45)/.50,1.2),smooth((u+.10)/.55)); hring.q.d=.036*(1-smooth(u/.45))+.004; fl.d=.012*(1-smooth(u/.45))+.0008
                if u>=.28: hats(HL,1-smoother((u-.26)/.62),1-smoother((u-.30)/.66)); hhat.q.d=hring.q.d+.001
        else:       # "당신이": the circle opens and fills with his face, the two strokes hop, swell and come down on his head as the hat
            v=p-r0; a=1-ramp(v,.14,.66); f2.visible=v>.08; b_=1-ramp(v,.44,.80); tint2(a,b_); hv=1-max(a,b_); h2.hat.visible=v>=.42
            circle(R0,R1,over(ramp(v,.02,.42,lambda x:x),1.5)); hring.q.d=.012+.0225*hv
            if v<.42: hats(H2,smoother((v-.10)/.30),smoother((v-.06)/.32),-3.2*math.sin(math.pi*clamp(v/.26))); hhat.q.d=.0125
            # "서 있었네요": he tips the hat once, a small bow of the brim, and stays
            L=kf(p,(g0,0),(g1,-.12),(g2,1.),(g2+.16,.94),(g3,1.),(g4,0)); sq=.05*math.exp(-max(0,v-.42)*9)*math.cos(max(0,v-.42)*22)*(v>=.42)
            h2.hat.z=h2.HZ+.040*L-.10*sq; h2.hat.rot=-9.5*max(0,L); h2.hat.x=.012*max(0,L); h2.hat.sz=1-sq
        # his lamp light: a small pool on his face first, then it opens over the whole paper
        g=ramp(p,r0+.10,r0+1.15); o_=smoother(clamp((p-r0-.10)/1.5)); br=1+.012*math.sin(p*2.1); his.d=.42+.40*o_; his.power=(.18+.47*o_)*ramp(p,r0+.10,r0+.55)*br; hg=ramp(p,r0+.25,r0+1.35)*br; halo.visible=hg>0; halo.color=tuple(.34*hg*q+1e-5 for q in lin('#ff9c42')); key.power=21*(1-.70*g)*(.03+.97*lit); fill.power=7*(1-.64*g)*(.10+.90*lit); S.ambk=(.30-.06*g)*(.50+.50*lit); S.topk=.10-.04*g; S.amb=mix(mix('#5468a8','#c9a77c',lit),'#9c8cb0',g)
    return up
# ------------------------------------------------------------------ s4g: one year
def seas(v,V):
    """V: four values (numbers, colours or arrays), one per season; v 0..3 = how far the year is"""
    i=min(2,int(v)); f=v-i; a,b=[lin(q) if isinstance(q,str) else q for q in V[i:i+2]]
    return tuple(x+(y-x)*f for x,y in zip(a,b)) if isinstance(a,tuple) else a+(b-a)*f
def leaf(x,z,L,a,w=.46):
    """one pointed leaf that starts at (x,z)"""
    g=blob([(0,0,1),(L*.30,L*w*.50),(L*.62,L*w*.42),(L,0,1),(L*.62,-L*w*.42),(L*.30,-L*w*.50)]); return move(g,x,z,a)
def clear(x,d=1.55):
    """what falls in front of the porch makes room for her: x at the depth d, pushed aside where it would cross her face"""
    k=(7.3-d)/6.8; c,r,R=-.07-.79*k,.45*k,1.5*k; q=x-c; return x if abs(q)>=R else c+math.copysign(r+abs(q)*(R-r)/R,q)
def seen(z,d,r=.05): return abs(z-1.285)<1.08*(7.3-d)/7.3+r      # s4g: inside the height of the picture (r = size of the thing)
class Tree:
    """the tree in front of the porch, as one flat paper tree with sprigs at the ends of its twigs"""
    LIMBS=[([(1.40,-.20),(1.36,.45),(1.43,.95),(1.34,1.34)],(.27,.15)),([(1.35,1.24),(1.06,1.62),(.66,1.88),(.16,2.03),(-.36,2.10),(-.95,2.24)],(.125,.030)),([(1.36,1.22),(1.58,1.62),(1.72,2.02),(1.98,2.45)],(.115,.05)),([(1.33,1.30),(1.24,1.76),(1.06,2.14),(.96,2.6)],(.095,.045)),([(1.52,1.52),(1.78,1.66),(2.12,1.70)],(.055,.022)),([(.86,1.75),(.60,1.64),(.40,1.66)],(.040,.014)),([(.30,1.98),(.02,1.90),(-.18,1.93)],(.032,.012)),([(1.20,1.90),(1.42,2.10),(1.50,2.40)],(.045,.02)),([(1.12,1.56),(1.02,1.53),(.955,1.485)],(.030,.012))]
    def __init__(s,S,d,T):
        r=np.random.default_rng(12); s.n=S.node(d=d); G=[]; W=[]; s.T=T; s.tips=[]
        for j,(P,(a,b)) in enumerate(s.LIMBS):
            q=curve(P,12,.5,False); n=len(q); w=a+(b-a)*(np.linspace(0,1,n)**.8); G.append(stroke([tuple(p) for p in q[::4]]+[tuple(q[-1])],list(w[::4])+[w[-1]]))
            if j in (0,8): continue
            L=np.linalg.norm(np.diff(q,axis=0),axis=1).sum(); m=int(L/.155); side=1
            for i in range(m):
                u=(i+.9)/(m+.4); u=.16+.84*u; k=min(n-2,int(u*(n-1))); p=q[k]; t=math.degrees(math.atan2(*(q[k+1]-q[k])[::-1])); side=-side; a1=t+side*r.uniform(32,62); l=r.uniform(.16,.27)*(1.1-.35*u); e=(p[0]+l*math.cos(math.radians(a1)),p[1]+l*math.sin(math.radians(a1))+.03); mid=((p[0]+e[0])/2+r.normal(0,.012),(p[1]+e[1])/2-.012); W.append(stroke([tuple(p),mid,e],[.020,.014,.007])); s.tips.append((*e,a1))
                if r.random()<.7: a2=a1-side*r.uniform(35,60); l2=l*.6; f=(mid[0]+l2*math.cos(math.radians(a2)),mid[1]+l2*math.sin(math.radians(a2))); W.append(stroke([mid,f],[.011,.005])); s.tips.append((*f,a2))
            s.tips.append((*q[-1],t))
        g=union(*G,*W); s.wood=s.n.sheet(g,'#6a4a3a',d=0,ppu=300,th=.05,bevel=1.3,gcon=.3,wob=.002); inked(s.wood,300,lambda line,dot:[line([(1.40+x+.02*math.sin(3*z+x*40),z) for z in np.linspace(a_,a_+l_,6)],.006) for x,a_,l_ in ((-.07,.0,.5),(-.02,.3,.55),(.04,.05,.42),(.06,.6,.4),(-.05,.72,.38),(.01,.95,.3))],'#3c2822')
        s.cap=s.n.sheet(move(union(*G,*[w.buffer(.004) for w in W]),0,.030),'#f7f9fd',d=-.006,ppu=300,th=.03,bevel=1.2,wob=.003,gcon=.06)
        keep=[(x,z,a) for x,z,a in s.tips if -1.75<x<2.05 and z<2.34 and ((x+.86)/.62)**2+((z-1.52)/.50)**2>1]; s.K=[]
        for i,(x,z,a) in enumerate(keep):
            n=s.n.node(x=x,z=z,d=.02+.05*r.random()+(.04 if i%2 else 0)); R=r.uniform(.115,.150); b=n.node(); l=n.node(); ph=r.random(6)
            fl=union(*[flower(R*.62*math.cos(k*2*math.pi/5+ph[0]*6)*(0 if k==5 else 1),R*.62*math.sin(k*2*math.pi/5+ph[0]*6)*(0 if k==5 else 1),R*.40,k) for k in range(6)]); q=b.sheet(fl,('#f7c6d2','#fbe0e6','#f2adc0')[i%3],ppu=230,trans=.45,wob=.002,th=.008,bevel=1.0,round=.008,flags=CAST); inked(q,230,lambda line,dot:[dot(R*.62*math.cos(k*2*math.pi/5+ph[0]*6),R*.62*math.sin(k*2*math.pi/5+ph[0]*6),.009) for k in range(5)],'#c9607c')
            A0=math.degrees(math.atan2(math.sin(math.radians(a))-.55,math.cos(math.radians(a)))); AN=[A0+q+r.normal(0,7) for q in (-88,-30,28,84)]; LN=[R*q for q in (1.34,1.72,1.62,1.26)]; p=[]
            for j in (0,1): e=l.sheet(union(*[leaf(0,0,LN[m],AN[m],.60) for m in (j,j+2)]),'#5f9a4a',d=.014*j,ppu=230,trans=.45,wob=.002,th=.010,bevel=1.1,round=.010,flags=CAST); inked(e,230,lambda line,dot,j=j:[line([(.02*math.cos(A),.02*math.sin(A)),(L*.86*math.cos(A),L*.86*math.sin(A))],.005) for A,L in ((math.radians(AN[m]),LN[m]) for m in (j,j+2))],'#3d5a34',.6); p.append(e)
            wave=clamp((1.75-x)/3.2)*.75+.25*ph[2]; s.K.append(dict(n=n,b=b,l=l,p=p,x=x,z=z,w=wave,ph=ph,g=('#5c9a48','#7fb356','#4a8745')[i%3],a=('#d8512e','#ea8a38','#f2b548','#c9402e')[(i*3+i//4)%4],y=r.uniform(-24,24)))
        # single petals, later single leaves
        s.fl=S.node(d=d+.10); s.pt=[]
        for i in range(30): k=s.K[(i*5)%len(s.K)]; h=s.fl.node(); a=h.sheet(blob([(0,-.026,1),(.020,.004),(.010,.026),(0,.020),(-.010,.026),(-.020,.004)]),('#f7c6d2','#fbe0e6','#f2adc0')[i%3],ppu=300,trans=.5,th=.003,wob=.001); b=h.sheet(leaf(-.05,0,.11,0),('#d8512e','#ea8a38','#f2b548')[i%3],ppu=300,trans=.4,th=.004,wob=.001); s.pt.append((h,a,b,k['x']+r.normal(0,.06),k['z']+r.normal(0,.05),r.random(5)))
    def set(s,t):
        T1,T2,T3=s.T; sway=lambda ph,a=1.:a*(2.6*math.sin(1.9*t+ph*6)+1.4*math.sin(3.3*t+ph*9))
        for k in s.K:
            w,ph=k['w'],k['ph']; n=k['n']; a=T1-.26+.34*w; b_=1-ramp(t,a,a+.26); k['b'].visible=b_>.02; k['b'].sx=k['b'].sz=max(.02,b_); k['b'].rot=sway(ph[3])+60*(1-b_)
            g=ramp(t,a+.10,a+.42,lambda v:v); f=ramp(t,T2-.28+.36*w,T2+.06+.36*w); d0=T3-.42+.46*(.55*w+.45*ph[4]); dt=max(0,t-d0); l=k['l']; l.visible=g>0 and (dt==0 or k['z']-3.0*dt*dt>.20); sc=over(g,2.2)*(1-.38*clamp(dt/.35)); l.sx=l.sz=max(.03,sc); l.rot=sway(ph[3])-55*(1-g)+dt*150*(1 if ph[0]>.5 else -1); l.yaw=k['y']*.6+(180*f if f<.5 else -180*(1-f))+(70*math.sin(7*dt+ph[1]*6) if dt>0 else 0); l.pitch=(40*math.sin(9*dt) if dt>0 else 0)
            for m,e in enumerate(k['p']): e.color=mix(k['g'] if f<.5 else k['a'],'#fff2c8' if f<.5 else '#ffd27a',.10*m); e.inkcolor=lin('#35522f' if f<.5 else '#8a3423')
            l.x=(-.34*dt+.10*math.sin(6*dt+ph[2]*6)) if dt>0 else 0.; q=k['x']+l.x; l.x+=(clear(q)-q)*smooth(dt/.38); l.z=-3.0*dt*dt; l.d=.25*dt
        for i,(h,a,b,x,z,ph) in enumerate(s.pt):
            late=i%3==2; t0=(T1-.24+.34*ph[0]) if not late else -1.4+2.2*ph[0]; dt=t-t0; v=.95 if not late else .55; sp=dt>0 and t<T2-.3; a.visible=sp; b.visible=False
            if t>=T2-.3: t0=T2+.10+1.05*ph[0]; dt=t-t0; v=.95; b.visible=dt>0
            q=1-ramp(t,T1+.42,T1+.80) if a.visible else 1-ramp(t,T3+.25,T3+.60); h.sx=h.sz=max(.02,q); h.visible=q>.03 and (a.visible or b.visible) and seen(z-v*dt*min(1,.5+dt),1.52); h.x=clear(x-.20*dt+.09*math.sin(3.2*dt+ph[1]*6)); h.z=z-v*dt*min(1,.5+dt); h.rot=ph[2]*360+90*dt; h.yaw=65*math.sin(4.1*dt+ph[3]*6); h.pitch=35*math.sin(3.3*dt+ph[4]*6)
        u=ramp(t,T3-.05,T3+.75); s.cap.visible=u>0; s.cap.z=-.036*(1-u)
def fan(p,r=.145):
    """the round fan with the three-coloured swirl; held at (0,0)"""
    n=p.node(); c=(0,.10+r); n.sheet(stroke([(0,-.06),(0,.13)],[.022,.018]),'#8a5a34',d=-.002,ppu=420,th=.012); n.sheet(ell(*c,r,r*1.02),'#2f5fa6',d=0,ppu=420,th=.006,trans=.3)
    sp=lambda a,q:(c[0]+(r-.008)*q*math.cos(math.radians(a+95*(1-q))),c[1]+(r-.008)*q*math.sin(math.radians(a+95*(1-q))))
    for a,col in ((0,'#cf4a38'),(120,'#e9b63e')): n.sheet(poly([sp(a,q) for q in np.linspace(0,1,12)]+[sp(a+j,1) for j in range(10,120,10)]+[sp(a+120,q) for q in np.linspace(1,0,12)]),col,d=.004,ppu=420,th=.002,wob=0,trans=.3)
    return n
BOOKC=['#5d7fb0','#c9694f','#6f9a6b','#d9a441','#8a6aa5','#b85c74','#4f8a8b','#cf8a4a','#4f6a9a','#a9564a','#7fa05a','#c9a04a','#6a6fa8']
class Pupil(Wife):
    """the wife with one more look: 'down' = lids lowered over her page"""
    def draw_face(s):
        if s.eyes!='down': return super().draw_face()
        s.eyes='shut'; super().draw_face(); s.eyes='down'; F=s.feat; t=s.turn; X=lambda x:x*(1-.22*abs(t))+t*.105
        for k in (-1,1): ex,ez=X(k*.092),.232; s.S(F,ell(ex,ez-.0150,.0130,.0125),INKC,d=.003,th=.001,wob=0); s.S(F,union(*[stroke([(ex+q*.024,ez-.006),(ex+q*.036,ez-.016)],[.006,.003]) for q in (-1,1)]),INKC,d=.003,th=.001,wob=0)
@shot('s4g',exp=1.06)
def s4g(c):
    c.spp=(16,64)      # blurred edges: fewer samples leave boiling sand
    S=c.S; T=(1.3,2.6,3.9); FZ=.45; WX=-.86
    # ---- sky, hills, yard wall
    SKY=[((0,'#fde6d8'),(.22,'#f6dde2'),(.55,'#c3dcf0'),(1,'#93c2e8')),((0,'#eef6ea'),(.22,'#c4e6f2'),(.55,'#78c0ea'),(1,'#4496dc')),((0,'#fbeacb'),(.22,'#d6e4ea'),(.55,'#7fb6e6'),(1,'#3f83cc')),((0,'#e9e9f0'),(.22,'#d8dfec'),(.55,'#b9c7de'),(1,'#98acce'))]
    sky(S,stops=SKY[0],moon=None,stars=0,hills=(('#ffffff',1.42,-4.2),('#ffffff',1.02,-3.2)),glow=1.2); hills=S.sheets[-2:]; zz=np.linspace(1,0,256); GR=[np.repeat(np.stack([np.interp(zz,[q[0] for q in st],[lin(q[1])[i] for q in st]) for i in range(3)],-1)[:,None],4,1).astype(np.float32) for st in SKY]; sk=dict(k=None)
    r=np.random.default_rng(14); hx=np.arange(15)*2.2-15.4; hh=[1.02+.42*math.sin(k*1.7+2)+.16*math.sin(k*3.1+1) for k in range(15)]; wood=[]
    for j in range(2): wood.append(S.sheet(union(*[cloud(x,z,q,q*.86,8,.25,seed=int(x*97)) for x,z,q in [(x,float(np.interp(x,hx,hh))-.10-.34*((i*2+j)%5)/5,r.uniform(.13,.19)) for i,x in enumerate(np.linspace(1.0+.12*j,3.7,11))]]),'#ffffff',d=-3.12+.05*j,ppu=110,th=.03,bevel=1.3,gcon=.2))
    g=ground(S,'#ffffff',near=5.5,far=-3.5); yard=g.sheets[-1]; wn=S.node(d=-1.1); wn.sheet(rrect(.5,-.1,4,.66,.02),'#a08f78',ppu=130,th=.08,gcon=.4); r=np.random.default_rng(3); st=[]
    for j in range(4): x=.55+.12*(j%2); [st.append(ell(x+.17*i+r.normal(0,.01),.06+.145*j,.075+.008*r.random(),.060,r.uniform(-12,12))) for i in range(17)]
    wn.sheet(union(*st),'#bdb09a',d=.02,ppu=130,th=.03,bevel=1.3); tiles(wn,.45,4.4,.60,rows=2,r=.075,color='#59636f',d=.10,rise=.05); wsnow=wn.sheet(blob([(.40,.58),(.8,.62),(1.3,.585),(1.9,.63),(2.6,.59),(3.4,.62),(4.5,.6),(4.5,.78),(3.2,.80),(2.2,.765),(1.4,.80),(.8,.77),(.40,.76)]),'#f7f9fd',d=.16,ppu=130,th=.05,bevel=1.3,round=.03,gcon=.06)
    # ---- the house: an open door, dark inside; his scarf hangs there all the year
    h=S.node(); X0,X1=-1.46,-.10; h.sheet(cut(rrect(-3.0,.40,3.78,2.2,0),rrect(X0,FZ,X1-X0,1.42,.004)),'#c3ab86',d=0,ppu=150,th=.05,gcon=.3); h.sheet(None,'#4a3430',rect=(X0-.5,.2,X1+.5,2.2),d=-.85,gcon=.2,name='inside'); sc=S.node(x=-.30,z=1.62,d=-.80); scarf_hung(sc,s=.62)
    TB='#5e3d2a'
    for x,w in ((X0-.05,.10),(X1+.05,.10),(.74,.12),(-1.98,.10)): h.sheet(rrect(x-w/2,.38,w,1.70,.008),TB,d=.05,ppu=170,th=.06,gcon=.3)
    h.sheet(rrect(-3.0,1.86,3.80,.10,.008),TB,d=.055,ppu=170,th=.06,gcon=.3); h.sheet(rrect(X0,FZ-.02,X1-X0,.06,.006),mix(TB,'#000000',.15),d=.06,ppu=170,th=.05)
    lt=h.node(x=X0-.62,d=.085); lt.sheet(None,'#e4d2aa',rect=(0,.50,.66,1.84),d=-.012,flags=0,trans=.5,gcon=.2,name='doorpaper'); lt.sheet(lattice(.0,.50,.66,1.34,4,7,.016,.035),'#6b4630',ppu=230,th=.02)
    wd=h.node(x=.30,z=1.22,d=.03); wd.sheet(None,'#d8c49a',rect=(0,0,.32,.36),d=.0,flags=0,gcon=.2,name='winpaper'); wd.sheet(lattice(0,0,.32,.36,3,3,.014,.03),'#6b4630',d=.02,ppu=240,th=.02)
    ev=S.node(d=.95); ev.sheet(union(*[ell(x,1.985,.040) for x in np.arange(-2.6,.98,.17)]),'#8a6242',d=.0,ppu=200,th=.10,bevel=1.3); ev.sheet(rrect(-3.,2.02,4.05,.05,.004),'#4a3226',d=-.03,ppu=150); tiles(ev,-2.9,1.10,2.13,rows=4,r=.092,color='#4d596b',d=.10,seed=3,rise=.082); rsnow=ev.sheet(blob([(-3,2.10),(-2.5,2.075),(-2.0,2.115),(-1.6,2.07),(-1.1,2.11),(-.65,2.065),(-.2,2.105),(.3,2.07),(.75,2.105),(1.02,2.13),(1.12,2.3),(.9,2.9),(-3,2.9)]),'#f7f9fd',d=.155,ppu=170,th=.06,round=.03,bevel=1.5,gcon=.06)
    # ---- persimmons, peeled and strung up under the eaves in autumn: they stay there in the snow
    GK=[]
    for i,(x,m) in enumerate(((.045,5),(.185,4),(.695,5))):
        n=S.node(x=x,z=1.965,d=.93); b=n.node(); b.sheet(stroke([(0,.02),(.003,-.06*m),(0,-.112*m+.02)],.007),'#efe3c8',d=-.004,ppu=300,th=.004); GK.append((n,b))
        for j in range(m): q=b.node(z=-.050-.112*j,rot=(-5,4,-2,6,1)[(i+j)%5]); q.sheet(blob([(0,.030),(.031,.022),(.040,-.008),(.022,-.040),(0,-.054,1),(-.022,-.040),(-.040,-.008),(-.031,.022)]),('#e4762b','#d9652a','#ea8a38')[(i*2+j)%3],d=.004*(j%2),ppu=420,th=.03,bevel=1.5,round=.016,wob=.001); q.sheet(union(*[ell(.013*math.cos(k*1.57+.8),.027+.006*math.sin(k*1.57+.8),.013,.008,k*90+45) for k in range(4)]),'#6a4a2c',d=.020,ppu=420,th=.004,wob=0)
    # ---- the porch
    pf=S.node(z=FZ,d=1.05,pitch=-90); pf.sheet(None,'#a3764a',rect=(-3,0,.98,1.10),name='porch',gcon=.35,gscale=.5); [pf.sheet(None,'#6b4a30',rect=(-3,.17*i,.98,.17*i+.010),d=.002,flags=0,name=f'gap{i}') for i in range(1,6)]
    S.sheet(rrect(-3,FZ-.10,3.98,.10,.006),'#8a5f3c',d=1.06,ppu=170,th=.05,gcon=.35); S.sheet(None,'#2c2124',rect=(-3,-.05,.94,FZ-.08),d=.70,name='under'); [S.sheet(rrect(x-.05,-.05,.10,FZ-.03,.006),TB,d=1.0,ppu=150,th=.06) for x in (-1.75,-.05,.88)]
    stp=S.node(x=WX+.02,d=1.22); stp.sheet(blob([(-.42,-.02,1),(-.40,.14),(-.34,.18),(.33,.185),(.40,.14),(.42,-.02,1)]),'#9a948c',ppu=180,th=.22,bevel=1.5,round=.03,gcon=.4); [stp.sheet(blob([(k*.10-.075,.185),(k*.10-.070,.235),(k*.10-.02,.262),(k*.10+.045,.255),(k*.10+.075,.215),(k*.10+.06,.183)]),'#f5f1e8',d=.05,ppu=300,th=.05,bevel=1.3) for k in (-1,1)]
    # ---- she, her low table, her notebook
    w=Pupil(S,x=WX,d=.50,ppu=340).sit(); w.root.z=FZ-.17; tb=S.node(x=WX+.03,z=FZ,d=.86); table(tb,w=.78,h=.235,color='#8a4a2c')
    for n,_ in tb.walk():
        for q in n.sheets: q.edge=tuple(x*.8 for x in q.color)
    pg=tb.node(x=.02,z=.242,d=.02,pitch=-62); page=pg.sheet(union(rrect(-.19,0,.188,.27,.004),rrect(.002,0,.188,.27,.004)),'#fbf6ea',ppu=500,th=.02); pg.sheet(rrect(-.20,-.006,.40,.282,.006),'#5d7fb0',d=-.012,ppu=300,th=.012)
    def scrib(line,dot):
        q=np.random.default_rng(8)
        for k in (0,1):
            for j in range(6):
                x=-.17+.192*k
                while x<-.17+.192*k+.13: l=q.uniform(.012,.02); z0=.235-.038*j; line([(x,z0+q.uniform(-.008,.008)),(x+l*.5,z0+q.uniform(-.01,.01)),(x+l,z0+q.uniform(-.008,.008))],.0042,n=4); x+=l+.009
    inked(page,500,scrib,'#4b4a55'); pen=w.armR['hand'].node(z=-.05,d=.012,rot=0); pen.sheet(stroke([(0,-.075),(0,.10)],[.013,.017]),'#e0a63a',d=0,ppu=420,th=.012,flags=CAST|PUPPET); pen.sheet(poly([(-.0065,-.074),(.0065,-.074),(0,-.098)]),'#3a2c28',d=.001,ppu=420,th=.004,flags=PUPPET)
    vest=[q for q in w.hip.sheets if .0165<q.d<.0295]; vn=w.hip.node(); [w.hip.sheets.remove(q) for q in vest]; vn.sheets+=vest
    fore=[a['lo'].sheets for a in (w.armL,w.armR)]; [w.S(a['lo'],stroke([(0,.0),(0,-a['L2']*.5),(0,-a['L2'])],[.094,.092,.088]),SKIN,d=-.003) for a in (w.armL,w.armR)]
    sh=w.hip.node(d=.055); SHG=union(blob([(-.20,.80),(-.33,.70),(-.40,.52),(-.33,.44),(-.16,.52),(.03,.40),(.10,.46),(.02,.62),(-.08,.82)]),blob([(.20,.80),(.33,.70),(.40,.52),(.33,.44),(.16,.52),(-.03,.36),(-.09,.42),(-.02,.60),(.08,.82)])); q=w.S(sh,SHG,'#5f918c',bevel=1.3); inked(q,w.ppu,lambda line,dot:[line([(x,.84-abs(x)*.5-z),(x+.04,.80-abs(x)*.5-z),(x+.08,.84-abs(x+.08)*.5-z)],.006,taper=False,n=5) for z in np.arange(.04,.50,.055) for x in np.arange(-.40,.40,.08)],'#48746f')
    bl=w.hip.node(d=.070); BL=lambda k:blob([(k*.10,.86),(k*.30,.78),(k*.46,.58),(k*.60,.30),(k*.66,.16,1),(k*.40,.13),(k*.05,.15,1),(k*.10,.34),(k*.16,.56),(k*.085,.76)]); q0=[]
    for k in (-1,1):
        G=BL(k); w.S(bl,G.buffer(.016),'#e8ddc6',d=-.004,bevel=1.2); w.S(bl,G,'#7a4a66',d=0,bevel=1.2)
        for j,col in enumerate(('#4a6a96','#cfa24c','#8aa488','#b9604f')): u=union(*[rrect(x*.13-.8,z*.13,.118,.118,.004) for x in range(13) for z in range(8) if (x*3+z*5+(k>0))%7==j]); u=clip(clip(u,box(min(0,k),0,max(0,k),1)),G.buffer(-.012)); w.S(bl,u,col,d=.004+.001*j,th=.004,bevel=.6) if not u.is_empty else None
    fn=w.armL['hand'].node(z=-.05,d=-.004); fan(fn)
    puff=S.node(d=.86); pq=puff.sheet(None,'#ffffff',rect=(-.13,-.10,.13,.10),flags=NOFOG|UNLIT|ADD|SHARP,grain=-1); pq.alpha=mask_tex(np.clip(1-np.hypot(*np.meshgrid(np.linspace(-1,1,128),np.linspace(-1,1,128))),0,1)**1.8)
    # ---- the notebooks
    tw=S.node(x=.20,z=FZ,d=.80); NB=[]; NH=.054; q=np.random.default_rng(6); WHEN=[-9]+[T[0]-.06+.10*i for i in range(3)]+[T[1]-.10+.085*i for i in range(4)]+[T[2]-.12+.075*i for i in range(5)]
    for i,t0 in enumerate(WHEN): n=notebook(tw,w=.30+.02*q.random(),h=NH,color=BOOKC[i]); n.X=.018*q.normal(); n.R=q.uniform(-1.4,1.4); NB.append((n,t0,i*NH))
    tree=Tree(S,1.42,T); snow=Snow(S,n=84,box_=(-2.4,2.4,-.05,2.6,-.6,2.9),r=(.009,.019),speed=.40,seed=9)
    # ---- light
    key=S.light(Light(4.6,5.6,5.4,50,'#ffffff',r=.9)); fill=S.light(Light(-3.4,2.4,6.4,13,'#ffffff',r=1.8)); fc=face_light(S,WX-.35,1.55,2.3,power=1.1,r=.4,range=2.4); ins=S.light(Light(-.42,1.95,-.30,.5,'#ffae5c',r=.12,range=2.2)); S.ao=.75
    for i,(t0,x) in enumerate(((T[0],'spring to summer'),(T[1],'summer to autumn'),(T[2],'autumn to winter'))): c.snd('tap',t0+.20,.28,.08,x+': notebooks land on the pile'); c.snd('paper',t0+.02,.30,.08,'notebooks')
    c.snd('pen',.30,.45,-.35,'she writes'); c.snd('pen',1.78,.45,-.35,'she writes'); c.snd('pen',3.02,.45,-.35,'she writes'); c.snd('flutter',T[0]-.22,.40,.3,'the petals fall'); c.snd('pop',T[0]+.02,.45,.4,'green leaves pop out'); c.snd('pop',T[0]+.20,.30,-.1,'more leaves'); c.snd('flutter',T[1]-.22,.55,.3,'the leaves turn over, red'); c.snd('pop',T[1]+.18,.35,.3,'persimmons on their strings'); c.snd('wind',T[2]-.45,.55,.2,'the leaves fall'); c.snd('flutter',T[2]-.20,.45,.2,'the leaves fall'); c.snd('cloth',T[0]+.12,.20,-.45,'she lifts her fan'); c.snd('cloth',T[1]+.02,.25,-.35,'a shawl'); c.snd('cloth',T[2]+.05,.35,-.35,'a quilt round her shoulders')
    def up(t):
        p=twos(t); z=smooth(clamp(t/c.dur)); shoot(S,front(-.02-.10*z,1.275+.02*z,1.96-.13*z),ap=.035,focus=None)
        v=sum(ramp(p,a-.28,a+.34) for a in T); key_=round(v,3)
        if sk['k']!=key_: sk['k']=key_; S.skysheet.tex=color_tex(seas(v,GR))
        hills[0].color=seas(v,('#cfd8c4','#8fbf9a','#bfae9c','#e3e9f2')); wood[0].color=seas(v,('#e8b7c4','#5fa468','#d8894a','#eef2f8')); wood[1].color=seas(v,('#f3d3da','#4a8f58','#c4553a','#dde5f0')); hills[1].color=seas(v,('#a9c096','#5f9a66','#b0986a','#cbd6e6')); yard.color=seas(v,('#a5946a','#86935a','#a88a5c','#eef2f8'))
        sn=ramp(p,T[2]-.05,T[2]+.70); wsnow.visible=rsnow.visible=sn>0; wsnow.z=-.17*(1-sn); rsnow.z=.42*(1-sn)
        S.amb=seas(v,('#d9cfd6','#cfe0ea','#cfc4c0','#c0d0ec')); S.ambk=seas(v,(.34,.36,.32,.40)); S.top=seas(v,('#fff0ea','#eaf6ff','#f4ece0','#e6f0ff')); S.topk=seas(v,(.24,.26,.20,.30)); S.bg=seas(v,('#e6dfe6','#bfe0f0','#d8dcdc','#d6deea')); S.fog=S.bg; S.fogk=.012; S.fog0=9
        key.color=seas(v,('#ffe6cf','#fff2cc','#ffd49a','#d3e0ff')); key.power=seas(v,(52.,88.,52.,32.)); key.x=seas(v,(4.4,3.0,5.4,3.6)); key.z=seas(v,(5.4,6.2,4.2,5.6)); key.r=seas(v,(.9,.30,.55,1.2)); fill.color=seas(v,('#ffeef0','#e6f6ff','#ffe6d0','#dce6ff')); fill.power=seas(v,(14.,15.,12.,13.)); ins.power=seas(v,(.45,.35,.7,1.5))
        tree.set(p); snow.n.visible=p>T[2]-.05
        for i,(n,b) in enumerate(GK): a=T[1]+.12+.09*i; g=over(ramp(p,a,a+.30,lambda q:q),1.5); n.visible=g>.03; n.sz=max(.03,g); n.sx=.5+.5*min(1,g); n.rot=1.6*math.sin(2.1*p+i*1.9)+6*math.exp(-max(0,p-a)*3.)*math.sin(max(0,p-a)*8)*(p>a)
        if snow.n.visible:
            snow.set(p)
            for q_,*_ in snow.P: q_.x=clear(q_.x,q_.d)
            for i,(q_,a,b,*_) in enumerate(snow.P): q_.visible=p>T[2]+.55*a and seen(q_.z,q_.d)
        for n,t0,z0 in NB: dt=p-t0; n.visible=dt>=0; k=clamp(dt/.17); y=.42*(1-k*k)+(.030*math.sin(math.pi*clamp((dt-.17)/.13)) if dt>.17 else 0); n.z=z0+y; n.x=n.X+.03*(1-k); n.rot=n.R+9*(1-k)
        # she
        su=ramp(p,T[0]-.10,T[0]+.24); au=over(ramp(p,T[1]-.12,T[1]+.24,lambda x:x),1.2); wi=over(ramp(p,T[2]-.10,T[2]+.30,lambda x:x),1.2); vz=su-ramp(p,T[1]-.20,T[1]+.12); vn.z=-.95*vz; vn.visible=vz<.98; sh.visible=0<au and wi<.98; sh.z=-.95*(1-au)-.0*wi; bl.visible=wi>0; bl.z=-1.05*(1-wi)
        up_=ramp(p,T[0]-.02,T[0]+.30)*(1-ramp(p,T[1]-.24,T[1]+.04)); ro=ramp(p,T[0]-.14,T[0]+.16)*(1-ramp(p,T[1]-.06,T[1]+.20))
        for f,a in zip(fore,(w.armL,w.armR)): f[0].sz=1-.80*ro; f[1].z=a['L2']*.80*ro
        fn.visible=up_>.32; fn.sx=fn.sz=clamp(over(clamp((up_-.3)/.5),1.4),.05,1.2); stop=4.20; look_up=ramp(p,stop,stop+.30); wr=(1-look_up); x_=.0+.07*math.sin(2.2*p)*wr+.010*math.sin(21*p)*wr; zw=.505+.012*math.sin(17*p)*wr
        w.armR['up'].d=.03; w.armR['lo'].d=.36; grip(w,w.armR,.10+x_,zw-.04,h=22,off=.05); pen.rot=-28-w.armR['up'].rot-w.armR['lo'].rot-w.armR['hand'].rot
        w.armL['up'].d=.03; w.armL['lo'].d=.36-.24*up_; grip(w,w.armL,-.17,.465,h=-20,off=.05)
        if up_>0:       # she picks it up from the floor beside her: the joints turn, outside round, never across her face
            a=w.armL; q=(a['up'].rot,a['lo'].rot,a['hand'].rot); w.reach(a,-.475,.775,elbow=1); q1=(a['up'].rot,-((-a['lo'].rot)%360),-8.); fl=15*math.sin(p*2*math.pi*2.4)*up_; w.bend(a,*[x+(y-x)*up_ for x,y in zip(q,q1)]); a['lo'].rot+=.35*fl; a['hand'].rot+=.65*fl; fn.rot=180
        gl=max(ramp(p,a+.02,a+.14)*(1-ramp(p,a+.52,a+.66)) for a in T[:2]); nod=.5+.5*math.sin(p*3.1); dn=wr*(1-.75*gl); w.neck.rot=(3.0+1.2*nod)*dn-3.5*look_up-1.5*gl; w.neck.z=.80-(.034+.008*nod)*dn+.006*look_up; w.head.x=.012*wr; w.head.sz=1-.035*dn
        eyes='shut' if any(a<=p<a+.09 for a in (T[0],T[0]+.56,T[1],T[1]+.56,stop,4.70)) else ('open' if gl>.4 or p>=stop else 'down'); say=('shut','u','shut','i','shut','u')[int(p*4)%6] if p<stop-.1 and gl<.2 else ('shut' if p<stop+.16 and gl<.4 else 'smile'); w.face(eyes=eyes,mouth=say,look=(.5*math.sin(2.2*p),-1.) if eyes=='down' else (.8,.9),turn=.10*wr+.18*max(look_up,.7*gl),brow=.30*max(look_up,gl)+.35*(eyes!='open')); breathe(w,p,.004)
        b=clamp((p-4.62)/.75); pq.visible=0<b<1; puff.sx=puff.sz=.35+1.25*b; puff.x=WX+.075+.36*b; puff.z=1.128+.09*b; pq.color=tuple(q_*.30*math.sin(math.pi*min(1,b*1.02))**.7+1e-4 for q_ in (1.,1.,1.))
    return up
