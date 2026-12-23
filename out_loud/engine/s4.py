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
    S=c.S; wall=S.sheet(None,'#d8c39a',rect=(-4,-.2,4,3.6),d=0,gcon=.2); S.sheet(None,'#8d6a48',rect=(-4,-.2,4,.86),d=.01,gcon=.2); S.sheet(rrect(-4,.84,8,.05,0),'#6b482e',d=.03,th=.03,ppu=140)
    bd=S.sheet(rrect(-1.98,.98,3.96,1.72,.01),'#1b473b',d=.05,th=.02,ppu=240,gcon=.10,name='board'); S.sheet(cut(rrect(-2.08,.88,4.16,1.92,.02),rrect(-1.95,1.01,3.90,1.66,.01)),'#8a5a34',d=.075,th=.06,ppu=220,bevel=1.2); S.sheet(rrect(-1.6,.90,3.2,.05,.01),'#a06c40',d=.13,th=.10,ppu=220)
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
        k=ramp(t,.10,.62); S.ambk=.17+.05*k; S.topk=.05+.07*k; key.power=1.6+11.*k; rim.power=2.0*k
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
            j=who.index(i) if i in who else 2; a=Tg[j]; hop=sum(math.sin(math.pi*clamp((p-x)/.20)) for x in a)*.5; pre=kf(p,(2.25,0),(a[0]-.03,1),(a[0]+.08,0)); b.root.z=base[i]+.055*hop-.020*pre; b.neck.rot=(1.6*math.sin(p*1.3+i*2.1)+(3.4*hop-2.2*pre)*(1 if i%2 else -1)); b.hip.rot=.6*math.sin(p*1.1+i); breathe(b,p+i*.7,.006); b.head.sz=1-.030*pre+.045*hop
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
        else: k=smoother(clamp((t-cut)/2.55)); a=dict(C4B3); a['d']+=.70*(1-k); a['x']+=.08*(1-k); a['tx']=a['x']; shoot(S,a,ap=.04); S.amb='#d98a86'; S.ambk=.25; S.topk=.12; S.fog='#cf6c48'; key.power=19; back.power=26; fill.power=8
        if not two:
            y.hip.rot=kf(p,*L); y.hip.z=kf(p,*B); y.root.x=YX; x,z,r=kf(p,*K); hx,hz=kf(p,*H); gl=-.36; done=[p>=a for a in sw]
            look_=kf(p,(0,(-1.2,.6)),(.90,(-1.2,.6)),(1.06,(-.8,-1.7)),(2.72,(-.6,-1.7)),(2.95,(-.9,.2)),(3.28,(-1.2,-.2))); up_=kf(p,(0,.1),(.95,.1),(1.25,-1),(2.72,-1),(3.05,0)); turn=kf(p,(0,-.42),(1.0,-.42),(1.2,-.22),(2.8,-.22),(3.1,-.40)); eyes='open'; m='smile'
        else:
            u=ramp(p,3.52,4.36,smoother); o=.035*math.sin(math.pi*ramp(p,4.24,4.62,lambda x:x)); q=ramp(p,3.36,3.52); y.hip.rot=kf(p,(cut,0),(3.52,1.4),(4.36,-1.2),(4.8,-.8)); y.hip.z=0; x=-.46+(SK2['x']+.46)*u; z=1.10-.03*q*(1-u)+(SK2['z']-1.10)*u+o; r=6*math.sin(math.pi*u); hx,hz=.17,.42; gl=-.36-.09*u; done=(True,True)
            # at the very end nothing may stand in the way of the cut: body straight, sickle exactly on its mark
            e=ramp(p,4.9,5.5); y.hip.rot*=1-e; eyes='wide' if T[18]-.02<p<T[20]+.10 else 'open'; m='smile'; look_=(-1.3,-.2+1.7*u); up_=1.1*u; turn=-.42-.10*u
        sk.x,sk.z,sk.rot=x,z,r; ra=math.radians(r); gx,gz=.018*.92,gl*.92; grip(y,y.armL,x+gx*math.cos(ra)-gz*math.sin(ra),z+gx*math.sin(ra)+gz*math.cos(ra),elbow=(1 if r<30 else -1)); y.front(y.armL,d=.052); grip(y,y.armR,hx,hz,elbow=1); y.front(y.armR,d=.112)
        # the sheaf stands until it is cut, then it hangs in her hand
        wh=math.radians(y.hip.rot); wx,wz=hx*math.cos(wh)-hz*math.sin(wh),hx*math.sin(wh)+hz*math.cos(wh)+y.hip.z
        for i,q in enumerate(sheaf):
            a=sw[0] if i==0 else sw[1]; b=(-.10,-.36,-.22)[i]; k=ramp(p,a,a+.12); rr=-(25+7*i)*ramp(p,a+.05,a+.42)-3*math.exp(-max(0,p-a-.40)*4)*math.sin((p-a)*11)*(p>a+.4); w0=2.2*math.sin(1.7*p+i); ang=(1-k)*(w0+5*ramp(p,a-.22,a))+k*rr; ga=math.radians(ang); hx_,hz_=wx+.42*math.sin(ga)+(.02*i-.02),wz-.42*math.cos(ga); q.x=b*(1-k)+hx_*k; q.z=0*(1-k)+hz_*k; q.rot=ang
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
    S=c.S; r=room(S,night=True,lampk=0.,moon=False,cal='11'); r.table.visible=False; r.cal.visible=False; S.skysheet.tex=gradient(((0,'#c98ab0'),(.20,'#a878bd'),(.34,'#6f63b4'),(.56,'#3a4494'),(1,'#1a2360'))); S.amb='#8176c8'; S.ambk=.34; S.top='#8a86d8'; S.topk=.14; S.bg='#1a1f4a'
    w=Wife(S,x=.10,d=.66,ppu=620); w.root.z=.20
    sky_=S.light(Light(-2.6,2.7,4.4,9,'#b9a8ff',r=1.5)); face=S.light(Light(-1.15,1.55,2.0,1.15,'#ffd9c0',r=.45,range=3.4)); beam=S.light(Light(-1.75,2.2,-1.5,6,'#b9ccff',r=.30,facing=(.1,-.25,1)))
    for q in S.sheets:
        if q.d<-3 and q is not S.skysheet: q.color=lin('#5a4f94' if q.d<-4 else '#443c7c')
    moon=disc(S,MOON['x'],MOON['z'],MOON['r'],MOON['d'],color='#f6e2ae',emi='#ffdb8e',glow=.40,halo='#8f8fe8',hk=.30,hr=3.0)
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
        k=ramp(p,1.22,2.86,lambda x:out(smooth(x),1.5)); moon.x=MOON['x']-.10*(1-k); moon.z=MOON['z']-1.42*(1-k); b=ramp(p,T[11],T[13]+.1); moon.disc.glow=.34+.10*k+.14*b; moon.halo.color=tuple(q*(.16+.14*k+.14*b) for q in lin('#9b98f0')); u=ramp(p,o0,o1,eas); ring.draw([part(RP,0,u)] if u>0 else []); ring.q.glow=1.05+.8*math.exp(-max(0,p-o1)*4)*(p>=o1); d3.set(p-o1+.18,RP); beam.power=4+20*k+8*b; S.ambk=.34+.03*k
        # she writes with her finger in the air what she sees
        f=part(P,max(0,a1+(1-a1)*h-.001),a1+(1-a1)*h+.001) if h>0 else None; hx,hz=-.47,.66
        if f is not None and len(f): hx=-.50+.13*(f[-1][0]+1.55); hz=.86+.13*(f[-1][1]-1.5)
        e=ramp(p,.02,.20)*(1-ramp(p,m1+.12,m1+.55)); hx=-.36+(hx+.36)*e; hz=.46+(hz-.46)*e; grip(w,w.armL,hx,hz,elbow=-1); w.front(w.armL,d=.09); grip(w,w.armR,.10,.40,elbow=1); w.front(w.armR,d=.08)
        up_=kf(p,(0,.35),(.35,.8),(1.2,.8),(2.4,1.)); w.feat.z=.020*up_; w.hf.z=.010*up_; w.neck.rot=3.5*up_; act(w,p,eyes='wide' if m1-.1<p<m1+.5 else 'open',mouth_='shut' if p<m1-.2 else 'smile',look=(-1.5,.4+1.0*up_),turn=-.62,brow=.5*ramp(p,.2,.5),seed=12); breathe(w,p,.006)
    return up
