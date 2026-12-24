"""scene 3 - the quiet world (s3a-s3d) and s4f, the first sign she reads herself"""
from sets import *
import stage as ST
from scipy.interpolate import PchipInterpolator
import glyph as ST_glyph
PAPER='#f1e6d0'                          # the blank side of the paper he is made of
DRY=('#8a5a34','#a87a3e','#6f4630','#94692f','#7a3f2c')
# ------------------------------------------------------------------ the lane
def lane3(c,moon=(1.75,2.95,.27),fill=1.,hide=('rice','soup'),gcol='#6a5a58',**k):
    """the lane of s1a; shops that never come into the frame are taken away"""
    S=c.S; night(S,fill=fill); sky(S,moon=moon); ground(S,gcol); R=street(S,**k)
    for n in hide: R[n].visible=False
    return S,R
def lamp_up(g,u,on=1.,off=0.,t=None):
    """one lantern u seconds after it was switched on (same little flicker as in s1a)"""
    g.set(off if u<0 else on*(1.45-.45*clamp(u/.25) if u>.05 else .6),t)
def paper(g,k):
    """k 0..1: how dark the paper of a lantern looks while it is off (its lit neighbours would light it up too much)"""
    g.face.color=mix('#f2dfb2','#4d567e',k)
def swing(g,a,x0=None):
    """a hanging lantern swings by a degrees round the top of its cord"""
    h=g.hang
    if not hasattr(h,'_x'): h._x=h.x
    h.rot=a; h.x=h._x+.60*math.sin(math.radians(a)); h.z=.60*(1-math.cos(math.radians(a)))
# ------------------------------------------------------------------ dry leaves
LEAF=[blob([(-.5,0,1),(-.2,.2),(.15,.22),(.5,.02,1),(.15,-.18),(-.2,-.17)]),blob([(-.45,0,1),(-.25,.13),(-.1,.36,1),(.05,.16),(.38,.30,1),(.24,.05),(.5,-.05,1),(.2,-.10),(.12,-.38,1),(-.08,-.14),(-.25,-.12)]),blob([(0,-.5,1),(-.05,-.12),(-.44,.1),(-.34,.36),(-.05,.30,1),(0,.2,1),(.05,.30,1),(.34,.36),(.44,.1),(.05,-.12)])]
class Leaves:
    """paper leaves carried by the wind to the right. way(t) = how far the wind has blown so far (units); lift(t) 0..1"""
    def __init__(s,S,n,way,lift,box_=(-4.6,4.4),d=(.95,2.6),r=(.055,.10),seed=0,colors=DRY,air=.35,calm=lambda t:0.):
        g=np.random.default_rng(seed); s.w,s.l,s.c=way,lift,calm; s.x0,s.x1=box_; s.P=[]
        for i in range(n):
            k=g.uniform(*r); dd=g.uniform(*d); q=S.sheet(LEAF[i%3],colors[i%len(colors)],ppu=260,wob=0,th=.004,trans=.25,seed=i+seed*50,lm=60,bevel=.6); q.sx=q.sz=k*1.2; q.flags|=PUPPET; s.P.append((q,g.uniform(0,1),g.uniform(.75,1.25),dd,g.random()<air,g.uniform(.5,2.1),g.uniform(0,6.28),g.uniform(.8,1.3),k))
    def set(s,t):
        W=s.x1-s.x0
        for q,a,v,d,air,h,ph,w,k in s.P:
            D=s.w(t)*v; L=s.l(t); X=(a*W+D)%W; q.x=s.x0+X; q.d=d; m=D*2.3+ph; hop=abs(math.sin(m*.9)); q.z=(h+.22*math.sin(m*.8)+.9*L*(X/W)) if air else k*.45+hop*(.05+.75*L*w); q.z=k*.45+(q.z-k*.45)*(1-s.c(t)); q.rot=math.degrees(-m*(1.1 if not air else .8)); q.yaw=50*math.sin(m*1.3+ph); q.pitch=40*math.sin(m*1.1+2*ph)
        return s
# ------------------------------------------------------------------ he turns into paper
def aff(g,M): return affinity.affine_transform(g,[M[0,0],M[0,1],M[1,0],M[1,1],M[0,3],M[1,3]])
def clone(n,parent,keep=False):
    """a frozen copy of a joint and of everything that hangs on it (the paper itself is shared)"""
    m=Node(parent) if keep else Node(parent,n.x,n.z,n.d,n.rot,n.yaw,n.pitch,n.sx,n.sz); m.sheets=[q for q in n.sheets if q.visible]; [clone(k,m) for k in n.kids if k.visible]; return m
def left_of(x,s=.22): return poly([(-9,-3),(x-4*s,-3),(x+5*s,6),(-9,6)])       # everything on the left of a slanted line through (x,1)
class Piece:
    """one part of the puppet as a loose piece of paper: turn(k) - the wind has blown the colour off up to line k, blank paper stays; fly(u) - the piece is carried away.
    n: joint of the puppet in its last pose, M: its place in the world, piv: middle of the part, lines: x of the front of the wind at every step.
    skip: joints and sheets that are not part of it; soft: joints with small details (face); pen: {joint: pencil lines on the blank side}; J: the copied joints"""
    def __init__(s,S,n,M,piv,lines,skip=(),soft=(),pen={},trim={}):
        s.small=[]; s.lines=lines; s.trim=trim      # small: details of the face with their right end, measured like the slanting front of the wind; trim: {joint: height above which its paper is cut off, because it lies behind the coat}
        sx,sz=math.hypot(M[0,0],M[1,0]),math.hypot(M[0,1],M[1,1]); P=M@np.array([piv[0],piv[1],0,1.]); s.p0=(P[0],P[1],P[2]); s.r0=math.degrees(math.atan2(M[1,0],M[0,0])); s.o=S.node(x=P[0],z=P[1],d=P[2],rot=s.r0); s.o.visible=False; s.B=[]; s.J={}; s.pen=pen
        s._copy(n,s.o.node(x=-piv[0]*sx,z=-piv[1]*sz,sx=sx,sz=sz),M,lines,skip,soft,True)
    def _copy(s,n,par,M,lines,skip,soft,first=False):
        m=Node(par) if first else Node(par,n.x,n.z,n.d,n.rot,n.yaw,n.pitch,n.sx,n.sz); own=[q for q in n.sheets if q.visible and q not in skip]; s.J[id(n)]=m
        if own:
            col=[m.node()]; col[0].sheets=own; top=max(q.d for q in own)
            for k in n.kids:
                if k in soft: e=m.node(x=k.x,z=k.z,d=k.d); e.sheets=[q for q in k.sheets if q.visible]; col.append(e); top=max(top,k.d+max(q.d for q in e.sheets)); s.small+=[(q,max((lambda P:P[0]-.22*(P[1]-1))(M@np.array([k.x+x,k.z+z,0,1.])) for x in q.g.bounds[::2] for z in q.g.bounds[1::2])) for q in e.sheets if q.g is not None]
            g=union(*[aff(q.g,ST._rot(q.x,q.z,0,q.rot)) for q in own]).buffer(.001); I=np.linalg.inv(M); st=[]
            if n in s.trim: g=clip(g,box(-9,-9,9,s.trim[n]))
            for x in list(lines)+[99.]:
                r=clip(g,aff(left_of(x),I)); f=r.area/g.area
                if f<.03: st.append(None)
                elif f>.97 and st and st[-1] is not None and st[-1].full: st.append(st[-1])
                else:
                    q=m.sheet(r if f<=.97 else g,PAPER,d=top+.003,ppu=360,wob=0,th=.012,trans=.22,gcon=.34,bevel=.8,flags=CAST|PUPPET,seed=len(s.B)*7+3); q.full=f>.97; q.visible=False; st.append(q)
                    if n in s.pen: inked(q,1080,s.pen[n],'#b7a684')
            s.B.append((col,st))
        for k in n.kids:
            if k.visible and k not in skip and k not in soft: s._copy(k,m,M@ST._rot(k.x,k.z,k.d,k.rot,k.yaw,k.pitch,k.sx,k.sz),lines,skip,soft)
    def turn(s,k):
        for col,st in s.B:
            q=st[min(k,len(st)-1)] if k>=0 else None
            for x in st:
                if x is not None: x.visible=x is q
            for e in col: e.visible=q is None or not q.full
        for q,x in s.small: q.visible=k<0 or x>(list(s.lines)+[99.])[min(k,len(s.lines))]      # nothing of the face may look out beside the blank paper
    def way(s,t0,keys,gap,ph,amp=1.,shrink=.9):
        """keys: (time, x, z, turned by) - where the wind has carried it"""
        K=[(t0,s.p0[0],s.p0[1],0.)]+keys; T=[k[0] for k in K]; s.f=[PchipInterpolator(T,[k[i] for k in K]) for i in (1,2,3)]; s.t0,s.t1,s.gap,s.ph,s.amp,s.shrink=t0,T[-1],gap,ph,amp,shrink; return s
    def fly(s,p,lean=0.,foot=0.):
        """lean: degrees the whole figure leans in the wind before it lets go"""
        t=clamp(p,s.t0,s.t1); a=math.radians(lean); dx,dz=s.p0[0]-foot,s.p0[1]; f=1-smooth((p-s.t0)/.5); s.o.x=float(s.f[0](t))+f*(dx*(math.cos(a)-1)-dz*math.sin(a)); s.o.z=float(s.f[1](t))+f*(dx*math.sin(a)+dz*(math.cos(a)-1)); s.o.d=s.p0[2]+s.gap*smooth((p-s.t0)/.25); s.o.rot=s.r0+lean+float(s.f[2](t)); a=smooth((p-s.t0)/.4)*s.amp; k=p-s.t0; s.o.yaw=30*a*math.sin(k*6+s.ph); s.o.pitch=22*a*math.sin(k*5+s.ph*1.7); s.o.sx=s.o.sz=1+(s.shrink-1)*smooth((p-s.t0)/.8)
    def ride(s,C0,C,rot,k,yaw=0.,gap=0.,dz=0.,r2=0.):
        """the piece travels with the whole figure: C0 middle of the standing figure, C where this middle is now, rot and k its turn and its size; dz, r2: what the piece does by itself"""
        a=math.radians(rot); x=(s.p0[0]-C0[0])*math.cos(math.radians(yaw)); z=s.p0[1]-C0[1]+dz; s.o.x,s.o.z=C[0]+k*(x*math.cos(a)-z*math.sin(a)),C[1]+k*(x*math.sin(a)+z*math.cos(a)); s.o.d=s.p0[2]+gap; s.o.rot=s.r0+rot+r2; s.o.yaw=yaw; s.o.pitch=0.; s.o.sx=s.o.sz=k
    def glow(s,g):
        for _,st in s.B:
            for q in st:
                if q is not None: q.emi,q.glow,q.glowlo=lin('#ffedc0'),g,1.
# ------------------------------------------------------------------ the scarf
class Ribbon:
    """the orange scarf when nobody wears it: a strip that bends and twists. set(points of the middle line, twist in degrees at those points)"""
    def __init__(s,parent,d=0.,w=.115,ppu=380,L=1.10,glow=.13): s.n=parent.node(d=d); s.w,s.ppu,s.L,s.k,s.glow=w,ppu,L,None,glow
    def set(s,pts,tw,w=None):
        key=(tuple(map(tuple,np.round(pts,4))),tuple(np.round(tw,1)),w)
        if key==s.k: return s
        s.k=key; w=w or s.w; C=curve([tuple(p) for p in pts],12,.5,False); l=np.concatenate([[0],np.cumsum(np.hypot(*np.diff(C,axis=0).T))]); C=C[0]+(C-C[0]); c0=C.mean(0); C=c0+(C-c0)*(s.L/l[-1]); u=l/l[-1]; ph=np.radians(np.interp(u*(len(pts)-1),np.arange(len(pts)),tw)); G=np.gradient(C,axis=0); G/=np.hypot(*G.T)[:,None]; N=np.stack([-G[:,1],G[:,0]],1); cs=np.cos(ph); ww=np.maximum(abs(cs),.16)*w/2; A,B=C+N*ww[:,None],C-N*ww[:,None]
        Q=[[],[]]
        for i in range(len(C)-1): Q[0 if cs[i]+cs[i+1]>=0 else 1].append(poly([A[i],B[i],B[i+1],A[i+1]]).buffer(.0012))
        for e,sg in ((0,-1),(-1,1)):   # fringes
            for f in np.linspace(-.82,.82,6): a=C[e]+N[e]*ww[e]*f; Q[0 if cs[e]>=0 else 1].append(stroke([tuple(a),tuple(a+G[e]*sg*.055+N[e]*f*.004)],w*.085))
        s.n.sheets.clear()
        for k,(q,col,d) in enumerate(zip(Q,(PERSIMMON,'#b94a18'),(.014,0.))):
            if not q: continue
            g=union(*q); sh=s.n.sheet(g,col,d=d,ppu=s.ppu,wob=0,th=.02,bevel=1.2,round=.016,trans=.15,seed=5+k,flags=CAST|PUPPET,emi=col,glow=s.glow,glowlo=1.); ST._shape.clear() if len(ST._shape)>4000 else None
            if k==0: inked(sh,s.ppu,lambda line,dot:[line([tuple(p) for p in (C+N*(ww*f)[:,None])[::4]],.006,n=3,taper=False) for f in (-.45,.05,.5)],'#c4501c')
        return s
# ================================================================== s3a  the call that stops
def blown(q,a,v=2.6,up=.7,ph=0.,spin=-200):
    """something light a seconds after the gust took it: (dx,dz,rot,yaw,pitch)"""
    a=max(a,0.); return v*a**1.5+.12*a, up*a**1.4+.10*math.sin(a*6+ph)*min(1,a*3), spin*a, 60*math.sin(a*8+ph)*min(1,a*4), 40*math.sin(a*6+2*ph)*min(1,a*4)
@shot('s3a',exp=1.12)
def s3a(c):
    S,R=lane3(c,moon=(1.95,2.62,.27)); T=c.syl('h1x'); B=c.at('h1x')+2.30; t0=c.at('h1x'); GU=50/12; L=R['signs']['행복약국'].L     # B: the beat on which 국 would come; GU: the gust
    for n,s in R['signs'].items(): s.set(0,0)
    pole(S,-3.6,1.9,color='#2a2f52'); wire(S,(-7,4.3),(-3.6,4.05)); wire(S,(-3.6,4.05),(6,4.3),.5)
    d=1.35; HX,WX=-1.42,-2.55; m=Husband(S,x=HX,d=d); m.hatz(1); w=Wif(S,x=WX,d=d+.12); w.mk=.88     # her head turns like a ball: one must see where she looks
    sh=Shout(S,'행복약국',T+[99.],(-1.2,1.52),[(-.72,1.16,.40,-7),(-.22,1.02,.42,5),(.30,1.12,.40,-4),(.80,1.0,.44,8)],d=2.0); sh.holds=[99]*4
    pool=S.light(Light(HX+.12,1.25,1.95,0.,'#ffb566',r=.22,range=1.9,facing=(0,-1,-.1),wide=.1))
    warm=face_light(S,-1.75,1.45,3.6,0.,r=.5,range=3.1,facing=(-.12,0,-1))
    def him(p):
        u=out(clamp(p/.30),1.6); x=HX-.20+.20*u; m.root.x=x; stand(m)
        if p<.30: walk(m,p,x-HX+.62)
        k=over(ramp(p,t0-.25,t0+.05,lambda x:x)) if p>t0-.25 else 0; pu=sum(math.exp(-abs(p-x)*9) for x in T+[B]); z=ramp(p,3.75,4.03); m.bend(m.armR,8+128*k+4*pu,-6-8*k); m.neck.rot=5*k-3*pu+7*z; m.hip.rot+=-1.5*k+2*z
        mo=mouth('h1x',p-t0); mo='u' if B-.02<=p<B+.20 else mo; mo='smile' if p>3.80 else mo
        act(m,p,turn=.25+.35*k-1.5*z,mouth_=mo,seed=1); m.hat.rot=2*pu
    him(GU); M={id(n):q for n,q in S.walk()}; Z=[]; STEP=[-1.76,-1.52,-1.28,-1.04]
    tr=Node(None); tr.kids=list(m.legs); up_,lo_=m.armR['up'],m.armL['up']; m.low[1].visible=False
    pen={m.hip:lambda line,dot:(line([(.012,1.0),(.016,.8),(.012,.46)],.006,taper=False),line([(-.115,1.2),(-.075,.98),(.012,1.06)],.006),line([(.115,1.2),(.095,.98),(.012,1.06)],.006),line([(-.19,.74),(-.09,.74)],.006,taper=False),line([(.13,.74),(.21,.74)],.006,taper=False),[dot(.06,z,.010) for z in (.90,.80,.66)]),m.hat:lambda line,dot:(line([(-.17,.05),(0,.044),(.17,.05)],.006,taper=False),line([(-.176,.004),(0,-.004),(.176,.004)],.006,taper=False)),m.legs[0]:lambda line,dot:line([(0,.0),(0,-.5)],.005,taper=False),m.legs[1]:lambda line,dot:line([(0,.0),(0,-.5)],.005,taper=False)}
    for n,Mn,piv,skip,soft in ((m.hat,M[id(m.hat)],(0,.06),(),()),(m.head,M[id(m.head)],(0,.215),(m.hat,),(m.feat,)),(m.hip,M[id(m.hip)],(0,.90),(m.neck,m.scarfn),()),(tr,M[id(m.root)],(0,.38),(),())): Z.append(Piece(S,n,Mn,piv,STEP,skip,soft,pen,{q:-.13 for q in m.legs}))
    m.low[1].visible=True; LEAN=-4.; LT=4.67; LO,AR,HB=5.42,6.92,8.00; C0=(HX,.95)     # LT: the scarf lets go of his neck, it lies on the ground before he leaves. LO: he leaves the ground, a blank paper doll in one piece; AR: he has become so small that the moon takes him in. His hat stays on the moon for a moment (a hat over a circle: the letter she will learn last) and HB: is blown away
    o=S.moon; S.skyn.sheets.remove(o); S.moon=S.skyn.sheet(ell(1.95*1.5,2.62*1.35,.27*1.5),'#f7efd6',d=.05,emi='#ffedc0',glow=.62,glowlo=.8,ppu=420,wob=.0012,flags=o.flags,gcon=.32,gscale=.8)      # cut more carefully than elsewhere: here the moon fills the picture and must be a clean circle
    mx,mz,mr=(S.moon.g.bounds[0]+S.moon.g.bounds[2])/2,(S.moon.g.bounds[1]+S.moon.g.bounds[3])/2,(S.moon.g.bounds[2]-S.moon.g.bounds[0])/2; MD=S.skyn.d+S.moon.d; mglow=S.moon.glow
    # under the hat the paper head is cut off flat; as soon as the hat is lifted the head is round (up to the line of the brim, the crown hides the rest)
    HDN=Z[1].J[id(m.head)]; HATX=m.hat.x; dome={}
    def lifted(p): return over(ramp(p,LO+.20,LO+.50,lambda x:x),1.2)-.35*ramp(p,LO+.62,LO+.86)      # he greets her: the hat goes up and does not come down again
    def domeof(h):
        a=math.radians(-20*h); L=affinity.translate(affinity.rotate(box(-2,-3,2,-.055),-20*h,origin=(0,0)),HATX,.295+.20*h); return clip(ell(0,.215,.225,.225),L)
    for i in range(int(LO*12),int(AR*12)+3):
        h=lifted(i/12)
        if h>.01: e=dome[i]=HDN.sheet(domeof(h) if i/12<LO+.62 else ell(0,.215,.225,.225),PAPER,d=.020,ppu=360,wob=0,th=.012,trans=.22,gcon=.34,bevel=.8,flags=CAST|PUPPET,seed=10); e.emi,e.glowlo=lin('#ffedc0'),1.; e.visible=False
    hg=union(*[q.g for _,st in Z[0].B for q in st if q is not None and q.full]).bounds; HW=(hg[2]-hg[0])*math.hypot(M[id(m.hat)][0,0],M[id(m.hat)][1,0]); FD=Z[0].p0[2]+.22
    def moonat():
        """where the moon seems to stand in the plane in which he flies, and its radius there"""
        q=S.cam; k=S.skyn; f=(q['d']-FD)/(q['d']-MD); return q['x']+(k.x+k.sx*mx-q['x'])*f,q['z']+(k.z+k.sx*mz-q['z'])*f,mr*k.sx*f
    PK=[(LO,HX+.95*math.sin(math.radians(-LEAN)),.948,LEAN,1.),(5.72,-1.26,1.16,-6.,.98),(6.02,-.78,1.72,-13.,.88),(6.32,.10,2.25,-15.,.66),(6.62,.98,2.56,-8.,.34),(AR,1.45,2.70,0.,.05)]; PF=[PchipInterpolator([q[0] for q in PK],[q[i] for q in PK]) for i in (1,2,3,4)]
    def leave(p):
        A=moonat(); w=smooth((p-5.95)/(AR-5.95)); x,z,r,k=(float(f(clamp(p,LO,AR))) for f in PF)
        C=(x+(A[0]-x)*w,z+(A[1]-z)*w); a=p-LO; on=smooth(a/.3); yaw=16*on*math.sin(a*5.2); g=.22*smooth(a/.22); r+=3.*on*math.sin(a*7); gl=smooth((p-6.05)/.8)
        for q in Z[1:]: q.o.visible=q.o.visible and p<AR-.01; q.ride(C0,C,r,k,yaw,g); q.glow(.55*gl)
        # the hat greets her once, then it is the last thing that is left of him
        h=lifted(p) if p>LO+.20 else 0.; H=Z[0]; H.ride(C0,C,r,k,yaw,g,.20*h,-20*h); H.glow(.30*gl); v=smooth((p-6.17)/.75); i=int(round(p*12))
        for n_,e in dome.items(): e.visible=n_==i; e.glow=.55*gl
        for x in Z[1].B[0][1]:
            if x is not None and i in dome: x.visible=False
        if v>0:
            k2=2.45*A[2]/HW; X,Y=A[0],A[1]+.80*A[2]+.06*k2; b=max(0.,p-HB); X+=4.4*b**1.5+.35*b; Y+=2.9*b**1.3; st=math.exp(-max(0.,p-AR)*7)*math.sin(max(0.,p-AR)*20)      # it comes to rest with one small nod
            H.o.x+=(X-H.o.x)*v; H.o.z+=(Y-H.o.z)*v; H.o.rot+=(-3+3.5*st-230*b-H.o.rot)*v; H.o.yaw=H.o.yaw*(1-v)+50*math.sin(b*9)*min(1,b*5); H.o.sx=H.o.sz=H.o.sx+(k2-H.o.sx)*v
        l1,l2=(Z[3].J[id(q)] for q in m.legs); l1.rot=-on*(7+6*math.sin(a*8)); l2.rot=on*(8+6*math.sin(a*8+1)); a1,a2=Z[2].J[id(up_)],Z[2].J[id(lo_)]; a1.rot=up_.rot+on*(22+13*math.sin(a*11)); a2.rot=lo_.rot-on*(22+10*math.sin(a*7))
    # the colours that leave him become dry leaves
    g=np.random.default_rng(8); coat=union(rrect(HX-.25,.45,.5,.80,.05),rrect(HX-.33,.65,.1,.5,.04),stroke([(HX+.25,1.2),(HX+.62,1.6)],.1),rrect(HX-.15,.1,.3,.4,.03)); SC=[]
    while len(SC)<13:
        x,z=g.uniform(HX-.4,HX+.7),g.uniform(.1,1.75)
        if coat.contains(Point(x,z)): i=len(SC); q=S.sheet(LEAF[i%3],('#a07a4e','#8f6c45','#b48c5e','#74532f','#8a5a34')[i%5],ppu=300,wob=0,th=.004,trans=.25,lm=60,seed=400+i,bevel=.6); q.flags|=PUPPET; SC.append((q,x,z,GU+.02+(x-.22*(z-1)-STEP[0]+.24)/2.88+g.uniform(0,.16),g.uniform(.11,.17),g.uniform(1.5,3.9),g.uniform(.5,1.5),g.uniform(0,6.28),g.uniform(1.42,2.2)))
    scarf=Ribbon(S,d=d+.12,w=.13,L=1.18); sx,sz=HX,1.255
    for q in m.scarfn.sheets: q.emi,q.glow,q.glowlo=lin(PERSIMMON),.13,1.
    worn=S.node(x=sx,z=sz,d=d+.03); clone(m.scarfn,worn,keep=True)      # it keeps the shape of his neck for a moment
    P0=[(-.12,-.36),(-.12,-.20),(-.10,-.04),(.02,-.05),(.14,.01),(.12,.07),(.02,.09),(-.10,.07)]
    P1=[(-.30,-.20),(-.27,-.07),(-.18,-.02),(-.03,-.08),(.11,-.08),(.22,.0),(.30,.11),(.36,.22)]
    P2=[(-.42,.12),(-.34,.00),(-.21,-.08),(-.04,-.10),(.12,-.08),(.27,-.01),(.38,.09),(.46,.19)]
    P3=[(-.47,.17),(-.37,.07),(-.21,.00),(-.03,-.02),(.14,-.01),(.29,.03),(.41,.10),(.50,.17)]
    P4=[(-.50,.045),(-.34,.075),(-.16,.135),(.04,.175),(.17,.115),(.05,.060),(.20,.055),(.46,.045)]
    TW=[[0,0,0,0,0,150,180,180],[0,0,0,0,20,100,160,180],[20,0,-10,0,20,110,170,180],[30,0,0,0,30,140,180,180],[0,0,0,0,30,170,180,180]]
    KP=[(LT,P0,TW[0]),(4.83,P1,TW[1]),(5.00,P2,TW[2]),(5.17,P3,TW[3]),(5.42,P4,TW[4])]
    low=Leaves(S,4,lambda t:.30*min(t,6.4)+4.0*smooth((t-4.1)/3.2),lambda t:.16*ramp(t,4.1,4.7)*(1-.8*ramp(t,5.9,6.9)),seed=9,d=(2.0,2.7),r=(.09,.13),air=0.)     # a few on the ground in front of them; the others fly behind them, never across a face
    lv=Leaves(S,10,lambda t:.40*min(t,6.2)+6.4*smooth((t-4.0)/2.9),lambda t:ramp(t,4.1,4.7)*(1-.8*ramp(t,5.9,6.9)),seed=3,d=(.72,1.20),r=(.09,.15),calm=lambda t:smooth((t-5.6)/1.4))
    def up(t):
        # the camera: closer while he shouts; nobody answers the fourth beat and the picture gets wider, so that the ground is seen; then, with him, softly up to the moon
        z=smoother(t/3.7); y=smoother((t-3.55)/1.75); k=smoother((t-5.36)/2.1); e=.16*smoother((t-6.9)/3.2); d0=10.6-.35*z+1.95*y; g=lambda a,b:a+(b-a)*k
        D=g(d0,11.0)-e; look(S,g(-.42,-.90),g(1.50+.05*y,1.35),D,g(-.42+.05*y,-.30),g(1.62-.19*y,2.02),.6,fov=33.5,ap=.045,focus=D-1.35); n=S.skyn; n.x,n.z=-2.151*k,-2.589*k; n.sx=n.sz=1+.866*k      # the moon comes to meet him: it grows faster than the houses
        p=twos(t); sh.set(p); lv.set(p); low.set(p); wind=.25+ramp(p,4.0,4.5)*(1-.85*ramp(p,6.2,7.3))+.35*ramp(p,HB-.04,HB+.1); go=p>=GU-1e-6; S.moon.glow=mglow*(1+.16*ramp(p,AR-.1,AR+.12)*(1-.6*ramp(p,AR+.2,AR+1.)))
        for i,(n,x,z,rot,_) in enumerate(sh.L):
            if i<3 and p>GU: a=blown(n,p-GU-.09*(2-i),4.0,1.1,i*1.7,-80); n.x,n.z,n.rot,n.yaw,n.pitch=x+a[0],z+a[1],rot+a[2],a[3],a[4]; n.visible=n.x<4
        if not go: him(p)
        m.root.visible=not go; lean=LEAN*ramp(p,GU+.1,4.75); k=int(round((p-GU)*12))
        for i,q in enumerate(Z):
            q.o.visible=go
            if go and p<LO: q.turn(k); a=math.radians(lean+1.0*math.sin(p*31)*ramp(p,GU+.2,4.8)); q.ride((HX,0.),(HX,0.),math.degrees(a),1.)
        for e in dome.values(): e.visible=False
        if p>=LO: [q.turn(k) for q in Z]; leave(p)
        for q,x,z,a0,r,v,h,ph,dd in SC:
            a=p-a0; q.visible=0<=a<1.6
            if q.visible: b=blown(q,a,v,h,ph,-300); q.x,q.z,q.rot,q.yaw,q.pitch=x+b[0],z+b[1],ph*57+b[2],b[3],b[4]; q.d=dd; q.sx=q.sz=r*1.2*min(1,.4+a*5)
        # the scarf stays, still round his neck; then it lets go and sinks
        u=ramp(p,LT-.17,LT); fx=sx-math.sin(math.radians(lean))*1.25; loose=p>=LT-1e-3; worn.visible=go and not loose; worn.d=d+.03+.12*u; worn.x,worn.z,worn.rot=fx+.03*u,sz+.05*u,lean+4*u; scarf.n.visible=loose
        if loose:
            pts=kf(p,*[(a,tuple(x for q in P for x in q)) for a,P,_ in KP]); tw=kf(p,*[(a,tuple(b)) for a,_,b in KP]); scarf.set(np.array(pts).reshape(-1,2),tw,.13-.012*ramp(p,5.14,5.42)); scarf.n.x=sx+kf(p,(LT,.09),(4.88,.25),(5.10,.20),(5.42,.18)); scarf.n.z=(sz+.05)*(1-inn((p-LT)/.52,1.45)) if p<5.18 else 0.; scarf.n.rot=kf(p,(LT,0.),(4.88,-9.),(5.06,7.),(5.18,0.))
        # she
        wx=WX-.25+.25*out(clamp(p/.30),1.6); w.root.x=wx; stand(w)
        if p<.30: walk(w,p,wx-WX+.5,step=.26)
        # she looks at him, down after the scarf, and up along his way to the moon
        nod(w,kf(p,(3.4,.15),(3.8,.30),(4.70,.30),(5.08,-.55),(5.34,-.45),(5.62,.25),(6.10,.80),(6.75,1.),(8.66,1.),(9.08,-.55))); tn=kf(p,(GU,.45),(GU+.3,.75),(4.75,.75),(5.08,.62),(5.36,.62),(5.62,.80),(6.10,1.0),(8.66,1.0),(9.08,.62)); gz=kf(p,(3.4,(.8,.6)),(3.75,(.9,.6)),(4.70,(.9,.5)),(5.02,(.7,-1.)),(5.36,(.7,-.9)),(5.55,(.9,.5)),(6.0,(1.,1.1)),(8.05,(1.,1.1)),(8.30,(1.1,1.2)),(8.58,(1.1,1.2)),(8.72,(.7,-1.)))
        act(w,p,turn=tn,look=gz,eyes='open',mouth_='sad' if p>=8.35 else 'o' if GU+.1<p<7.20 else 'shut',brow=.6*ramp(p,GU,GU+.2)+.5*ramp(p,8.20,8.50),seed=2,blink=p<4.0); breathe(w,p); w.neck.rot=kf(p,(4.7,0.),(5.08,-4.),(5.36,-3.),(5.62,1.),(6.10,6.),(6.75,9.),(8.66,9.),(9.08,-4.)); w.hip.rot-=2.*ramp(p,4.5,4.85)+2.5*ramp(p,5.44,5.95)-1.5*ramp(p,8.3,9.0)
        # her hand: a start at the gust; when he leaves it reaches out after him and stays there until the hat is gone
        A=kf(p,(4.42,(16,-70,0)),(4.58,(40,-20,0)),(4.80,(66,18,4)),(5.12,(58,16,-6)),(5.40,(60,18,-4)),(5.72,(96,20,4)),(6.02,(106,14,8)),(6.50,(110,14,6)),(8.25,(108,14,6)),(9.08,(40,16,-10))); A=(A[0]+1.2*math.sin(p*1.9)*ramp(p,6.,6.6),A[1],A[2]); w.bend(w.armR,*A); w.front(w.armR,p>=4.54)
        for i,g in enumerate(L): u=p-(T+[99])[i]; lamp_up(g,u); swing(g,(2+6*wind)*math.sin(p*4.2+i*.8)*wind*.5+(4*math.sin(u*8)*math.exp(-u*2.2) if u>0 else 0))
        for i,g in enumerate(L): on=[p>=x for x in T]+[False]; paper(g,0. if on[i] else .30*sum(on))
        pool.power=.7*ramp(p,4.75,5.35)+2.7*ramp(p,LO+.35,LO+1.); warm.power=.55+.55*sum(ramp(p,x,x+.1) for x in T)
    return up
# ================================================================== s3b  the lamps go out
def bundle(w,ppu=640):
    """the scarf folded in her arms, two ends hanging down. Returns the node (hip space)"""
    n=w.hip.node(d=.095); O=PERSIMMON; D='#c94f1c'; k=dict(ppu=ppu,wob=.002,flags=CAST|PUPPET,emi=PERSIMMON,glow=.07,glowlo=1.)
    def tail(x0,x1,z0,z1,d,c): 
        m=(x0+x1)/2; g=union(blob([(x0,z0,1),(x1,z0,1),(x1+.008,(z0+z1)/2),(x1-.004,z1,1),(x0-.004,z1,1),(x0-.010,(z0+z1)/2)]),*[stroke([(x0+.008+i*(x1-x0-.016)/5,z1+.01),(x0+.006+i*(x1-x0-.016)/5,z1-.035)],.011) for i in range(6)]); q=n.sheet(g,c,d=d,th=.014,round=.016,bevel=1.2,**k); inked(q,ppu,lambda line,dot:[line([(x0+(x1-x0)*f,z0),(x0+(x1-x0)*f+.004,(z0+z1)/2),(x0+(x1-x0)*f-.004,z1+.02)],.0045,taper=False) for f in (.25,.5,.75)],'#b5461a'); return q
    n.t1=tail(-.215,-.095,.54,.27,0,D); n.t2=tail(.075,.185,.53,.335,.004,O)
    a=n.sheet(blob([(-.25,.545),(-.215,.635),(-.07,.675),(.11,.665),(.225,.615),(.25,.53),(.18,.47),(.0,.455),(-.17,.475)]),O,d=.012,th=.03,round=.03,bevel=1.4,**k); inked(a,ppu,lambda line,dot:[line([(-.225,.56+z),(-.08,.60+z),(.10,.595+z),(.225,.55+z)],.0055) for z in (-.055,-.02,.022,.052)],'#c4501c')
    b=n.sheet(blob([(-.185,.60),(-.05,.655),(.10,.645),(.205,.585),(.12,.565),(-.04,.575)]),mix(O,'#ffb070',.18),d=.026,th=.02,round=.022,bevel=1.3,**k); inked(b,ppu,lambda line,dot:[line([(-.15,.603+z),(-.03,.632+z),(.10,.624+z),(.18,.588+z)],.0045) for z in (-.018,.004)],'#c4501c'); return n
def lamp_down(u,off=0.):
    """level of a lantern u seconds after it was switched off: a flicker, then the glow of the wire dies away"""
    return 1. if u<0 else .45 if u<.07 else .8 if u<.13 else off+.16*math.exp(-(u-.13)*7)
# ------------------------------------------------------------------ her head turns like a ball, so that nobody can miss where she looks (same head as in the replay s5f)
def ball(x,z,R,ZC,th,nu,up=0.):
    """a point of the face seen from the front -> where it sits on the turned head, and how much it faces us (1 full, 0 edge)"""
    ro=math.sqrt(max(1e-4,R*R-(z-ZC)**2)); f=math.asin(max(-1.,min(1.,x/ro)))+th; return (ro+up)*math.sin(f),z+nu*math.cos(f),math.cos(f)
def barrel(x,b,R=.25): return R*math.sin(math.asin(max(-1.,min(1.,x/R)))+math.radians(b*23.5))
class Wif(Wife):
    """the wife with the same kind of head. nod -1 (looks down at what she holds) .. 1 (looks up at a sign). more eyes: warm, laugh"""
    R=.262; ZC=.225; DEG=23.5
    def __init__(s,*a,bt=0.,**k): s.bt,s.nod=bt,0.; super().__init__(*a,**k)
    def build(s,**k):
        super().build(**k); s.hf0=list(s.hf.sheets); s.fp0=s.facep; s.hfc={}; b=s.bt; h=s.hip
        if b:
            n=len(h.sheets); body=s.body; c=barrel(0,b,.30); h.sheets=h.sheets[:1]; half=lambda k:clip(body.buffer(.006),blob([(c+k*.035,.86,1),(k*.40 if k*b<0 or 1 else 0,.86,1),(k*.40,.2,1),(c+k*.02,.2,1),(c+k*.02,.5)]))
            for k in (-1,1):
                v=s.S(h,half(k),s.vestc,d=.018); inked(v,s.ppu,lambda line,dot,k=k:[line([(c+k*.03,z),((c+k*.33)/2,z-.02),(k*.33,z+.0)],.006,taper=False) for z in (.34,.44,.54,.64,.74)],s.vestc2)
            flowers(h,union(half(-1),half(1)).buffer(-.02),.026,['#f2b8bf','#f0d9a6','#e98fa0'],r=.032,gap=.14,seed=11,ppu=s.ppu); s.S(h,move(union(blob([(-.11,.83),(-.02,.72),(-.0,.79),(-.02,.86)]),blob([(.11,.83),(.02,.72),(.0,.79),(.02,.86)])),c*.8),'#f7e9ea',d=.03)
            near,far=(s.armL,s.armR) if b>0 else (s.armR,s.armL); q=abs(b)
            for a,x,d in ((near,-.235+.05*q,.050),(far,.235-.02*q,-.034)): a['x']=a['up'].x=x*(1 if b>0 else -1); a['d0']=d
            s.behind(); near['up'].d=.050
    def headshape(s,t):
        """face and front hair for a head turned further than usual"""
        t=round(t*8)/8; 
        if t not in s.hfc:
            th=math.radians(t*s.DEG); st=math.sin(th); sg=1 if t>0 else -1; R,ZC=s.R,s.ZC; X=lambda x,z:ball(x,z,R+.004,ZC,th,0)
            def ed(x,z): f=math.asin(max(-1.,min(1.,x/(R+.004))))+th; return (R+.004)*math.sin(max(-1.57,min(1.57,f)))+(.05*sg if f*sg>1.5 else 0.)
            g=lambda z:max(0.,1-max(z,0)/.24); face=blob([(x+st*.075*g(z),z) for x,z in ((-.262,.27),(-.255,.13),(-.16,.02),(0,-.015),(.16,.02),(.255,.13),(.262,.27),(.2,.42),(0,.47),(-.2,.42))]); f=s.S(Node(),face,s.skin,d=.022)
            side=cloud(-sg*.215,.205,.135,.215,11,.33,seed=17); top=cloud(0,.45,.335,.215,12,.31,seed=9); op=blob([(ed(x,z),z) for x,z in ((-.235,.10),(-.235,.20),(-.215,.33),(-.1,.385),(.04,.36),(.13,.39),(.215,.33),(.235,.20),(.235,.10))]+[(ed(.12,-.1)+.02*sg,-.12),(ed(-.12,-.1),-.12)]); hs=s.S(Node(),cut(union(top,side),op),HAIR,d=0)
            def curls(line,dot):
                rng=np.random.default_rng(3)
                for i in range(17):
                    a=rng.uniform(.1,3.04); r=rng.uniform(.5,1.05); x,z=math.cos(a)*.30*r,.45+math.sin(a)*.19*r
                    if i>12: x,z=-sg*(.20+rng.uniform(-.05,.05)),.06+.075*(i-13)
                    q=rng.uniform(.028,.042); p=rng.uniform(0,6); line([(x+math.cos(p+u)*q*(1-u/7),z+math.sin(p+u)*q*(1-u/7)) for u in np.linspace(0,4.4,9)],.0065)
            inked(hs,s.ppu,curls,HAIR2); s.hfc[t]=(f,hs)
        return s.hfc[t]
    def draw_face(s):
        F=s.feat; th=math.radians(max(-70,min(70,s.turn*s.DEG))); nu=s.nod*.055; lx,lz=s.look; R,ZC=s.R,s.ZC; st=math.sin(th); big=abs(s.turn)>1.05; H=s.head.sheets; e=s.eyes; dn=.012 if big else 0
        sph=lambda x,z,up=0.:ball(x,z,R,ZC,th,nu,up); P=lambda pts,up=0.:[sph(x,z,up)[:2]+tuple(p) for x,z,*p in pts]
        if hasattr(s,'hf0'):
            f,hs=s.headshape(s.turn) if big else (s.fp0,s.hf0[0]); s.hf.sheets=[hs]; i=next(i for i,q in enumerate(H) if q is s.facep); H[i]=f; s.facep=f; f.visible=s.feat.visible; s.hf.x=0. if big else s.turn*.022; s.hf.z=nu*.25
            disc=f.g
        else: disc=ell(0,ZC,R,R+.02)
        for k in (-1,1):
            x,z,c=sph(k*.165,.135)
            if c>.05:
                g=clip(ell(x,z,.058*max(.35,c),.044),disc)
                if not g.is_empty: s.S(F,g,BLUSH,d=.0,th=.003,wob=0,bevel=.3,trans=.2)
        def lines(line,dot):
            for k in (-1,1):
                if sph(k*.115,.085)[2]>.25: line(P([(k*.082,.115),(k*.115,.085),(k*.118,.055)]),.0055)
                if e in('open','sad','wide') and sph(k*.09,.2)[2]>.2: line(P([(k*.06,.198),(k*.095,.19),(k*.125,.2)]),.0045)
                if e in('warm','laugh') and sph(k*.09,.2)[2]>.2: line(P([(k*.056,.194),(k*.093,.183),(k*.130,.197)]),.0055)
                if sph(k*.17,.23)[2]>.15: [line(P([(k*.158,.232-j*.017),(k*.186,.238-j*.03)]),.005,n=4) for j in (0,1)]
            line(P([(-.075,.355),(0,.364),(.075,.355)]),.0045); line(P([(-.055,.332),(0,.34),(.055,.332)]),.004)
        base=s.S(F,ell(0,.2,.25,.21),s.skin,d=-.004,th=0,wob=0,bevel=0,flags=0); inked(base,s.ppu,lines,'#b87f5c')
        for k in (-1,1):
            ex,ez,c=sph(k*.092,.232); br=s.brow; w=max(.45,c)
            if c<.10: continue
            s.S(F,stroke(P([(k*.052,.292+br*.03),(k*.095,.308+br*.012),(k*.137,.29-br*.012)],.004),[.012,.019,.010]),'#a9a099',d=.004,th=.003,wob=0)
            if e=='shut': s.S(F,stroke([(ex-.034*w,ez+.002),(ex,ez-.015),(ex+.034*w,ez+.002)],[.007,.013,.007]),INKC,d=.004,th=.002,wob=0)
            elif e=='squeeze': s.S(F,stroke([(ex+k*.032*w,ez+.020),(ex-k*.024*w,ez-.001),(ex+k*.032*w,ez-.020)],[.007,.013,.007],tension=.15),INKC,d=.004,th=.002,wob=0)
            elif e in('smile','laugh'): q=1.25 if e=='laugh' else 1.; s.S(F,stroke([(ex-.034*w*q,ez-.012*q),(ex,ez+.014*q),(ex+.034*w*q,ez-.012*q)],[.007,.014*q,.007]),INKC,d=.004,th=.002,wob=0)
            else:
                rx,rz=(.0245*.86,.0245) if e=='wide' else (.021*.86,.021); px,pz=ex+lx*.015*w,ez+lz*.014
                if e=='wide': s.S(F,clip(ell(ex,ez+.004,.040*w,.043),disc),'#fffaf0',d=.003,th=.004,wob=0,bevel=.4); rx,rz=.0155,.0180
                s.S(F,ell(px,pz,rx*max(.66,w),rz),INKC,d=.006,th=.002,wob=0,gcon=.02); s.S(F,ell(px-.006,pz+.008,.0062),'#fff8ec',d=.009,th=0,wob=0,emi='#ffffff',glow=.10,flags=0)
                if e!='wide': lid=.031 if lz>-.5 else .024; s.S(F,stroke([(ex-.034*w,ez+.012+lz*.008),(ex-.004*w,ez+lid+lz*.008),(ex+.034*w,ez+(.008 if e!='sad' else .0)+lz*.008)],[.006,.011,.006]),INKC,d=.008,th=.002,wob=0)
        nx,nz,_=sph(0,.135,.022); tx,tz,_=sph(0,.178); s.S(F,blob([(nx-.022,nz+.018),(nx-.030,nz-.007),(nx,nz-.023),(nx+.030,nz-.007),(nx+.022,nz+.018),(tx,tz)]),SKIN2,d=.018 if big else .006,th=.008,wob=0,bevel=1.2)
        mx,mz,mc=sph(0,.062); w=max(.42,mc); m=s.mouth
        if m=='shut': s.S(F,stroke([(mx-.036*w,mz+.004),(mx,mz-.002),(mx+.036*w,mz+.004)],[.005,.010,.005]),'#9a4a40',d=.004,th=.002,wob=0)
        elif m=='smile': s.S(F,stroke([(mx-.055*w,mz+.014),(mx,mz-.014),(mx+.055*w,mz+.014)],[.006,.012,.006]),'#9a4a40',d=.004,th=.002,wob=0)
        elif m=='sad': s.S(F,stroke([(mx-.036*w,mz-.010),(mx,mz+.002),(mx+.036*w,mz-.010)],[.005,.010,.005]),'#9a4a40',d=.004,th=.002,wob=0)
        else:
            rx,rz={'a':(.040,.040),'e':(.046,.022),'o':(.026,.032),'i':(.040,.013),'u':(.020,.020)}.get(m,(.03,.03)); rx*=w*getattr(s,'mk',1.); rz*=getattr(s,'mk',1.); s.S(F,clip(ell(mx,mz-.002,rx,rz),disc),'#7a2620',d=.004,th=.002,wob=0)
            if m in('a','e'):
                g=clip(clip(ell(mx,mz-.002-rz*.55,rx*.7,rz*.55),ell(mx,mz-.002,rx*.92,rz*.92)),disc)
                if not g.is_empty: s.S(F,g,'#d86b62',d=.006,th=0,wob=0,flags=0)
def nod(p,v,turn=None):
    """look down (-1) or up (+1) with the whole head"""
    v=round(v,2)
    if p.nod!=v: p.nod=v; p._st=None
def aim(arm,ang): arm['hand'].rot=ang-arm['up'].rot-arm['lo'].rot          # direction of the hand on the picture: 0 down, 90 right, 180 up
def hand_to(p,arm,x,z,ang=None,d=None,elbow=None):
    """wrist to (x,z) in the space of the hip, hand pointing to `ang`"""
    p.reach(arm,x,z,0,elbow)
    if ang is not None: aim(arm,ang)
    if d is not None: arm['up'].d=d
def spring(u,f=3.,k=6.): return 0. if u<=0 else math.exp(-u*k)*math.sin(u*f*2*math.pi)
# ================================================================== s3b  the lamps go out (it needs the head that turns like a ball)
class Grief(Wif):
    """the same head with heavy eyelids: eyes='lid' with s.lid 0 shut .. .5 tired .. 1 open; inner ends of the eyebrows and corners of the mouth can carry the sorrow"""
    lid=.5
    def draw_face(s):
        e,m,L=s.eyes,s.mouth,s.lid; F=s.feat
        if e=='lid': s.eyes='shut' if L<.12 else 'sad'
        super().draw_face(); s.eyes=e; th=math.radians(max(-70,min(70,s.turn*s.DEG))); nu=s.nod*.055; lx,lz=s.look; sph=lambda x,z,up=0.:ball(x,z,s.R,s.ZC,th,nu,up)
        if e=='lid' and L>=.12:
            gone=(lin(INKC),lin('#fff8ec')); F.sheets[:]=[q for q in F.sheets if q.color not in gone]
            for k in (-1,1):
                ex,ez,c=sph(k*.092,.232); w=max(.45,c)
                if c<.10: continue
                px,pz=ex+lx*.013*w,ez+lz*(.010 if lz>0 else .027); zl=ez+.030+(.006 if lz>0 else .013)*lz-(1-L)*.044; q=k*(1 if L<1 else .6); a,b=(ex-.037*w,zl-.017+.004*q),(ex+.037*w,zl-.017-.004*q); C=[a,(ex-.003*k,zl),b]      # the lid falls towards the temple
                g=clip(ell(px,pz,.0185*max(.66,w),.0215),poly([(x,z) for x,z in curve(C,10,.5,False)]+[(b[0],ez-.1),(a[0],ez-.1)]))
                if not g.is_empty: s.S(F,g,INKC,d=.006,th=.002,wob=0,gcon=.02)
                if lz>-.3 and pz+.004<zl-.007: s.S(F,ell(px-.006,min(pz+.007,zl-.012),.0058),'#fff8ec',d=.009,th=0,wob=0,emi='#ffffff',glow=.10,flags=0)
                s.S(F,stroke(C,[.006,.012,.006]),INKC,d=.008,th=.002,wob=0); f=ez+.040+min(0,lz)*.004; s.S(F,poly([(x,z) for x,z in curve(C,10,.5,False)]+[(x,z) for x,z in curve([b,(ex+.029*w,f-.013),(ex+.015*w,f-.003),(ex,f),(ex-.015*w,f-.003),(ex-.029*w,f-.013),a],8,.5,False)][1:-1]).buffer(0),mix(SKIN,'#c9845f',.10),d=.0045,th=0,wob=0,flags=0,bevel=0); s.S(F,stroke([(ex-.032*w,f-.011+.003*k),(ex,f),(ex+.032*w,f-.011-.003*k)],[.003,.006,.003]),'#c48a66',d=.005,th=0,wob=0,flags=0)
def heavy(p,lid,**k):
    lid=round(clamp(lid),2)
    if p.lid!=lid: p.lid=lid; p._st=None
    act(p,k.pop('t'),eyes='lid',blink=False,**k)
@shot('s3b',exp=1.12)
def s3b(c):
    """she looks down at his scarf; the lanterns go out behind her, each time she looks up a little too late; then she hides her face in the scarf. Paper crackles in its folds, an envelope slides out, and she opens her eyes and looks down at it"""
    c.spp=(16,64)      # blurred edges: fewer samples leave boiling sand
    S,R=lane3(c,moon=None,hide=('rice','soup')); T=c.syl('n7'); OFF=[T[7],T[10],T[11],-9.]; L=R['signs']['행복약국'].L
    for g in R['signs'].values(): g.set(0,0)
    for n in ('salon','tofu'):      # the neighbours have gone to bed
        for q in R[n].sheets:
            if q.name[:1] in 'dw' and q.name[1:].isdigit(): q.glow*=.05; q.color=mix(q.color,'#39406a',.75)
        for l in R[n].lights: l.power=0.
    for n in ('미용실','두부'): paper(R['signs'][n],.72)
    for x in (-1.40,1.33): S.sheet(None,'#1b2448',rect=(x-.22,-.1,x+.22,3.2),d=-.42,name='alley',gcon=.1)      # dark lanes between the houses
    w=Grief(S,x=0,d=1.35,ppu=640); sc=bundle(w); ec=sc.node(d=.006); eq=ec.sheet(rrect(-.13,-.075,.26,.15,.004),'#efe0bd',d=0,th=.010,ppu=900,wob=.001,bevel=.8,gcon=.2); eq.flags|=PUPPET; ec.sheet(poly([(-.13,.075),(.13,.075),(0,.0)]),mix('#efe0bd','#ffffff',.25),d=.006,th=.004,ppu=900,wob=0).flags|=PUPPET; w.armL['up'].d,w.armR['up'].d=.125,.150
    key=[S.light(Light(g.hang.x*1.15,1.95,2.55,0.,'#ffb566',r=.22,range=3.2,facing=(0,-.55,-1),wide=.3)) for g in L[:3]]; mo=S.light(Light(-1.9,2.5,4.6,0.,'#a9c2ff',r=.7,range=9))
    glow=[(q,q.glow) for q in R['pharm'].sheets if q.name[:1] in 'dw' and q.name[1:].isdigit()]; inn_=[(l,l.power) for l in R['pharm'].lights]
    A,B,C,E=OFF[0]+.17,OFF[1]+.22,OFF[2]+.12,OFF[2]+.36      # she looks up at the first, the second, the last one; E: she draws the scarf to her face
    c.snd('paper',E+.27,.55,.15,'paper between the folds of the scarf: an envelope slides out')
    def up(t):
        p=twos(t); lv=[lamp_down(p-x) for x in OFF]; s_=sum(lv[:3])/3
        for i,g in enumerate(L): g.set(lv[i]*1.0); paper(g,.55*(1-lv[i])*(1 if s_>.2 else .45)); swing(g,1.1*math.sin(p*1.6+i*.9))
        for l,k in zip(key,lv): l.power=1.55*k
        mo.power=4.5+5.5*(1-s_)
        for q,g in glow: q.glow=g*(.25+.75*s_)
        for l,g in inn_: l.power=g*(.2+.8*s_)
        # the eyes go first, the head follows
        nod(w,kf(p,(A+.04,-.55),(A+.42,.75),(B+.04,.75),(B+.36,.95),(E,.95),(E+.44,-.50),(E+.52,-.50),(E+.68,-.34))); turn=kf(p,(.9,-.10),(1.9,.12),(A+.04,.12),(A+.42,-.95),(B+.04,-.95),(B+.36,-.30),(C+.04,-.30),(C+.28,.50),(E,.50),(E+.40,.18),(E+.50,.18),(E+.68,.66))
        look_=kf(p,(A-.04,(0.,-1.)),(A+.20,(-1.,.9)),(B-.04,(-1.,.9)),(B+.14,(-.5,1.1)),(C-.04,(-.5,1.1)),(C+.12,(.9,1.1)),(E,(.9,1.1)),(E+.3,(0.,-.8)),(E+.46,(.4,-1.)),(E+.60,(1.05,-1.30)))
        lid=kf(p,(1.55,.28),(1.85,.02),(2.10,.02),(2.45,.26),(A-.04,.26),(A+.22,.74),(B,.70),(B+.2,.78),(C,.70),(C+.2,.80),(E,.62),(E+.30,.0),(E+.44,.0),(E+.60,.80)); q=ramp(p,E,E+.52); see=ramp(p,E+.46,E+.62)
        heavy(w,lid,t=p,look=look_,turn=turn,brow=.75+.15*q+.25*see,mouth_='sad' if see<.5 else 'shut')
        w.neck.rot=kf(p,(.4,2.),(2.2,4.),(A+.04,4.),(A+.45,3.),(B+.04,3.),(B+.4,0.),(C+.04,0.),(C+.36,-3.),(E,-3.),(E+.50,9.),(E+.56,9.),(E+.74,5.)); w.neck.z=.80-.018*q+.006*ramp(p,A,A+.4); w.neck.x=-.012*q
        s=.010*math.sin(math.pi*2*ramp(p,.6,2.6,lambda x:x))      # one thumb strokes the wool
        dz=.124+.111*q; a=1.5-13*q; P=.57; sc.rot=a; sc.x=P*math.sin(math.radians(a))-.03*q; sc.z=dz+P*(1-math.cos(math.radians(a)))
        w.reach(w.armL,.035-.05*q,.662+.093*q,10); w.reach(w.armR,-.045+s-.02*q,.627+.098*q,-10); breathe(w,p,.006)
        o_=over(ramp(p,E+.25,E+.50),1.25); ec.x=.085+.180*o_; ec.z=.545+.112*o_; ec.rot=34+9*o_; ec.visible=o_>.01
        z=smoother(t/c.dur); look(S,0,1.18,7.0-.45*z,0,1.19,1.35,fov=30,ap=.05); c.grade=dict(exp=1.12+.25*(1-s_))
    return up
# ================================================================== s3c  here the shout should come
class Tread:
    """a tired walk to the right that ends on the spot x1: lands = the moments the feet touch the ground, the last one is the small step that brings the feet together"""
    def __init__(s,lands,x1,step=.30,last=.13): s.T,s.x1,s.st,s.la=lands,x1,step,last; s.D=[x1-last-step*(len(lands)-2-i) for i in range(len(lands)-1)]+[x1]
    def x(s,t):
        T,D=s.T,s.D
        if t<=T[0]: return D[0]-s.st*(T[0]-t)/(T[1]-T[0])
        for i in range(len(T)-1):
            if t<T[i+1]: u=(t-T[i])/(T[i+1]-T[i]); return D[i]+(D[i+1]-D[i])*(.45*u+.55*smooth(u) if i<len(T)-2 else out(u,1.8))
        return s.x1
    def set(s,p,t):
        T=s.T; n=len(T); stand(p); p.root.x=s.x(t)
        if t<T[-2]:
            k=next(i for i in range(n-1) if t<T[i]); a=T[k-1] if k else T[0]-(T[1]-T[0]); walk(p,t,(k-.5+clamp((t-a)/(T[k]-a)))*s.st,step=s.st)
        elif t<T[-1]+.35:
            k=n-2; u=clamp((t-T[-2])/(T[-1]-T[-2])); f=(1 if k%2==0 else -1); ph=f*(1-smooth(u)); w=t-T[-1]; p.hip.rot=3.2*ph-(1.4*math.sin(w*18)*math.exp(-w*9) if w>0 else 0)
            for j,lg in zip((-1,1),p.legs): b=(j<0)==(k%2==1); lg.rot=20*ph*(1 if j<0 else -1); lg.z=lg._z+(.045*math.sin(math.pi*u) if b else 0)
        return p
class Puff:
    """her breath in the cold air. at(t) -> (x,z) of the mouth when it leaves; set(t) is a pure function of t"""
    def __init__(s,S,t0,x,z,d,dur=1.15,k=.30,size=.17,vx=.30,vz=.10,seed=0,color='#c9d8ff'):
        s.t0,s.x,s.z,s.dur,s.k,s.size,s.vx,s.vz=t0,x,z,dur,k,size,vx,vz; r=np.random.default_rng(seed+30); g,_=raster(cloud(0,0,1.,.72,9,.30,seed=seed+3),60); g=cv2.copyMakeBorder(g,24,24,24,24,cv2.BORDER_CONSTANT); g=gaussian_filter(g,7.); h,w=g.shape; n=gaussian_filter(r.standard_normal((h,w)),9.); g=g*np.clip(.80+.30*n/n.std(),.2,1.2); q=s.q=S.sheet(None,color,rect=(-w/120,-h/120,w/120,h/120),d=d,flags=UNLIT|ADD|NOFOG|NOSHADOW,grain=-1,th=0,bevel=0,name=f'puff{seed}'); q.alpha=mask_tex(g.astype(np.float32)); q.visible=False
    def set(s,t):
        u=(t-s.t0)/s.dur; q=s.q; q.visible=0<u<1
        if q.visible: e=1-math.exp(-2.4*u); q.x=s.x+s.vx*e; q.z=s.z+s.vz*e; q.sx=s.size*(.25+.95*e); q.sz=q.sx*.80; q.rot=14*u; q.gain=s.k*smooth(u/.16)*(1-smooth((u-.25)/.75))
def bare(S,x,z,d,s=1.,persims=((-1.75,-.62),),r=.115,ppu=220,color='#1a1c36'):
    """the bare branch with the last persimmon (same branch as in s1a and, with snow on it, in s6c)"""
    b=S.node(x=x,z=z,d=d,sx=s,sz=s); P=[(.9,.30),(-.1,-.10),(-.8,-.45),(-1.6,-.4),(-2.4,-.75)]; Q=[(-1.0,-.42),(-1.3,-.75),(-1.7,-.95)]; U=[(-.5,-.30),(-.9,-.05),(-1.5,.10)]; V=[(-1.9,-.52),(-2.12,-.38),(-2.36,-.40)]
    for L,w in ((P,[.17,.13,.10,.065,.018]),(Q,[.055,.038,.010]),(U,[.06,.035,.010]),(V,[.03,.02,.008])): b.sheet(stroke(L,w),color,ppu=ppu,d=.0 if L is P else -.012,th=.03)
    b.P=[]
    for a,c in persims:
        q=b.node(x=a,z=c+.21,d=.03); q.sheet(stroke([(0,.02),(.006,-.12)],.016),color,d=-.004,ppu=ppu); f=persimmon(q,0,-.12-r*.62,0,r=r); b.P.append(q)
        for h in f.sheets[:1]: h.emi,h.glow,h.glowlo=lin(PERSIMMON),.16,.8
    return b
class Rock:
    """one dry leaf that comes down rocking from side to side and lies still from t1 on"""
    def __init__(s,S,t0,t1,x0,z0,x1,d,r=.13,color='#b06a35',n=2.5,amp=.34,kind=1,seed=0): s.t0,s.t1,s.x0,s.z0,s.x1,s.n,s.amp,s.r=t0,t1,x0,z0,x1,n,amp,r; s.o=S.node(d=d); q=s.o.sheet(LEAF[kind],color,ppu=300,wob=0,th=.006,trans=.3,lm=70,seed=600+seed,bevel=.7,emi=color,glow=.05,glowlo=1.); q.flags|=PUPPET; s.o.sx=s.o.sz=r*1.6
    def set(s,t):
        u=clamp((t-s.t0)/(s.t1-s.t0)); s.o.visible=t>=s.t0; m=s.n*math.pi*u+.6; f=(1-u)**.6; k=smooth((u-.86)/.14); s.o.x=s.x0+(s.x1-s.x0)*u+s.amp*f*(math.sin(m)-math.sin(.6)*(1-u)); s.o.z=.020+(s.z0-.02)*(1-u)**1.05+.10*f*math.cos(2*m)*min(1,u*5)*(1-k); s.o.rot=(38*math.cos(m)*f)*(1-k)+12*k; s.o.pitch=-28*math.sin(m*.7)*(1-k)-76*k; s.o.yaw=24*math.sin(m*1.3)*(1-k); return s
def onground(S,items,colors=DRY):
    """dry leaves that have been lying there for days: (x, d, rot, size, shape)"""
    for i,(x,d,a,r,k) in enumerate(items): n=S.node(x=x,z=.010,d=d,pitch=-80,rot=a,sx=r*1.6,sz=r*1.6); n.sheet(LEAF[k%3],colors[i%len(colors)],ppu=200,wob=0,th=.006,seed=700+i,lm=50,bevel=.7)
def wintry(R):
    """the pots before the pharmacy: no flowers any more, a few dry stalks"""
    for m in R['pharm'].kids[-2:]: m.sheets[0].color=lin('#5a4a42'); [setattr(q,'visible',False) for q in m.sheets[1:-2]]
class Shaft:
    """moonlight in the cold air above the empty place: hardly there. It gets lost below the roofs"""
    def __init__(s,S,x,d,w=.46,h=3.,lean=-7.,k=.045,color='#a9c2ff'):
        a=np.linspace(-1,1,128)[None,:]; v=np.linspace(1,0,192)[:,None]; g=np.exp(-(a/(.66-.26*v))**4)*np.interp(v,[0,.03,.12,.45,1],[.3,.8,1,.75,0]); s.n=S.node(x=x,d=d,rot=lean); q=s.q=s.n.sheet(None,color,rect=(-w,0,w,h),flags=UNLIT|ADD|NOFOG|NOSHADOW,grain=-1,th=0,bevel=0,name='shaft'); q.alpha=mask_tex(g.astype(np.float32)); q.gain=k
@shot('s3c',exp=1.18)
def s3c(c):
    """same place as s1a and s3a, early winter. HX = where he always stood: only moonlight stands there now, like a theatre lamp on an actor who does not come"""
    c.spp=(16,64)      # blurred edges: fewer samples leave boiling sand
    HX,WX,d=-1.42,-2.55,1.35; S=c.S; night(S,fill=.0); sky(S,stops=((0,'#7b92da'),(.26,'#4a61b8'),(.60,'#22337f'),(1,'#111b50')),moon=(.80,2.72,.26),stars=46); ground(S,'#5d6076'); R=street(S,glow=.0,persims=False); G=R['signs']; wintry(R)
    for n,s in G.items(): s.set(0,0)
    for g in G['행복약국'].L: paper(g,.12)
    for n in ('미용실','두부','국밥','쌀'): paper(G[n],.72)
    next(k for k in R['salon'].kids if abs(k.x-1.06)<1e-6).visible=False      # the barber's pole would stand right before her face
    T=[.16,.50,.84,1.18,1.50]; tr=Tread(T,WX,step=.36); w=Wif(S,x=WX,d=d+.12); sl=slip(w,w.armR['hand'],w=.17,h=.20,word=PHARM); sl.z=-.125; sl.rot=180
    for i,a in enumerate(T): c.snd('step_rubber',a,(.75,.75,.7,.65,.5)[i],-.62+.06*i,'alone; the last one brings her feet together, then silence' if i==4 else 'her steps, slow, alone')
    S.light(Light(HX+.62,5.2,1.75,100.,'#b9cdff',r=.10,range=8,facing=(-.62,-5.2,-.40),wide=-.9880)); S.light(Light(-4.4,2.6,5.6,10.,'#a9c2ff',r=.7,range=9)); S.light(Light(WX+1.1,1.25,3.7,2.6,'#e6e6fb',r=.5,range=3.4,facing=(-.42,-.12,-1),wide=-.45))
    br=bare(S,2.12,3.02,6.2,s=.62,r=.165); S.light(Light(.85,2.75,7.2,.55,'#ffe0b8',r=.15,range=1.7)); lf=Rock(S,1.72,2.86,-.55,3.5,HX+.06,d+.02,r=.145); Shaft(S,HX,d-.35,k=.055); onground(S,((-3.3,2.2,20,.09,1),(-.35,1.9,130,.08,2),(.9,.8,40,.08,0),(2.1,1.6,75,.09,1),(-2.0,2.6,200,.08,0)))
    pf=[Puff(S,.56,0,.87,d+.225,seed=1,k=.36,size=.15,vx=.16,dur=.85),Puff(S,2.66,WX+.27,.87,d+.225,seed=0,k=.42,size=.19,dur=1.35)]
    c.snd('breath',2.66,.35,-.5,'she had braced herself and held it; now it goes, a small cloud'); c.snd('paper',2.84,.12,-.3,'one dry leaf lands on the empty place, hardly heard')
    BR=(2.32,2.66)      # the moment when he would shout (as long after her last step as in s1a): out of habit she flinches exactly as she did there, eyes squeezed, head between the shoulders. Nothing comes
    # nobody comes who reads it for her. CU: seen from where she stands. All she can do is compare shapes: she holds the slip under the dark lanterns, finds the same four signs here and there, one after the other, and lets it sink
    U0,U1,V0,V1=3.08,3.50,4.33,4.86; CU=72/24; XL,ZL=R['pharm'].x+1.25,1.72; G4=G['행복약국'].L; nl=S.light(Light(XL-.55,2.10,4.75,0.,'#e6eaff',r=.22,range=2.4))
    def four(q,PX=1500,k=.40):      # 행복 / 약국, every stroke lying exactly as it lies on the lanterns
        b=q.b; W_,H_=int((b[2]-b[0])*PX),int((b[3]-b[1])*PX); m=np.zeros((H_,W_),np.float32)
        for i,g in enumerate(G4):
            n=int(round(k*W_/(1-2*ST_glyph.PAD))); e=ST_glyph.cell('jua-400','행복약국'[i],0.,g.seed*97,n); x0,y0=int(W_*(.5+(-.225,.225)[i%2])-n/2),int(H_*(.485+(-.205,.205)[i//2])-n/2); a0,b0=max(0,x0),max(0,y0); a1,b1=min(W_,x0+n),min(H_,y0+n); m[b0:b1,a0:a1]=np.maximum(m[b0:b1,a0:a1],e[b0-y0:b1-y0,a0-x0:a1-x0])
        return m
    q=sl.sheets[0]; q.ink=mask_tex(four(q)); near=S.node(d=3.42); near.visible=False; K_=dict(ppu=1500,wob=0); hk='#efc39c'
    slv=near.sheet(blob([(-.042,-.150,1),(.052,-.156,1),(.085,-.42,1),(-.050,-.42,1)]),'#d9a3ae',d=-.022,th=.03,round=.012,bevel=1.3,**K_); near.sheet(rrect(-.052,-.172,.112,.030,.010),'#f4e6e6',d=-.014,th=.03,round=.010,bevel=1.3,**K_); near.sheet(blob([(-.052,-.150),(-.060,-.105),(-.036,-.064),(.012,-.056),(.050,-.078),(.056,-.125),(.046,-.156)]),hk,d=-.010,th=.03,round=.014,bevel=1.3,**K_)
    note=near.node(d=.0); nq=note.sheet(rrect(-.0875,-.100,.175,.205,.003),MEMO,d=0,th=.006,ppu=1500,gcon=.18,wob=.001,bevel=.4); nq.ink=mask_tex(four(nq,2600)); nq.inkcolor=lin('#25243a'); near.sheet(stroke([(-.036,-.158),(-.046,-.126),(-.040,-.098)],[.040,.036,.030]),hk,d=.012,th=.02,round=.012,bevel=1.3,**K_)
    for q in near.sheets+note.sheets: q.flags|=PUPPET
    # she finds them one after the other: this one is that one. For a moment the same sign grows bright on the slip and on its lantern
    FIND=(CU+.36,CU+.62,CU+1.06,CU+1.32); hit=lambda p,i: smooth((p-FIND[i])/.08)*(1-smooth((p-FIND[i]-.16)/.34)); W_,H_=350,410; yy,xx=np.mgrid[0:H_,0:W_]; ik=cv2.resize(four(nq,2600),(W_,H_),interpolation=cv2.INTER_AREA); MARK=[]
    for i in range(4): m=np.clip(1.25-np.maximum(abs(xx-W_*(.5+(-.225,.225)[i%2]))/(W_*.225),abs(yy-H_*(.485+(-.205,.205)[i//2]))/(H_*.205)),0,.25)*4; m[:, :9]=m[:, -9:]=0; m[:9]=m[-9:]=0; h=note.sheet(None,'#ffc56a',rect=nq.b,d=.0075,th=0,flags=UNLIT|NOFOG|NOSHADOW,grain=-1,bevel=0); h.base=(gaussian_filter(m,6.)*(1-ik)*.80).astype(np.float32); MARK.append(h)
    c.snd('paper',CU+.06,.30,-.1,'she holds the slip up to the lanterns'); c.snd('cloth',CU+1.58,.25,0,'and lets it sink')
    def up(t):
        p=twos(t); ins=t>=CU-1e-6; w.root.visible=not ins; near.visible=ins; nl.power=1.15 if ins else 0.; c.grade=dict(exp=1.34 if ins else 1.18)
        if ins:
            u=p-CU; dn=smooth((u-1.56)/.42); near.x=XL+kf(u,(.0,-.200),(.74,-.190),(1.02,.180),(1.6,.190)); fl=[hit(p,i) for i in range(4)]
            for g,h,k in zip(G4,MARK,fl): g.set(.42*k,0); paper(g,.12*(1-k)); h.visible=k>.01; h.alpha=mask_tex(h.base*k)
            near.z=1.335+.34*(out(clamp((u+.12)/.42),2.2)-1)-.46*dn+.006*math.sin(math.pi*clamp((u-.74)/.28)); near.rot=kf(u,(0,-5.),(.35,-1.5),(.74,-1.5),(1.02,2.),(1.56,1.5),(1.98,9.)); note.rot=.5*math.sin(p*3.1)
            for x in pf: x.set(-9)
            lf.set(p); z=smoother((t-CU)/(c.dur-CU)); look(S,XL,1.42,5.36-.16*z,XL,1.42,.6,fov=30,ap=.004,focus=2.5); return
        tr.set(w,p); pf[0].x=tr.x(p)+.27      # the first breath goes before her and is gone before she could walk into it
        a=ramp(p,1.62,1.80); b=ramp(p,2.08,2.30); e=ramp(p,V0,V1); j=ramp(p,U0,U1)*(1-e); g=ramp(p,3.62,3.88)*(1-ramp(p,4.10,4.33)); k=ramp(p,U0+.08,U1)*(1-g); h=ramp(p,BR[0]-.08,BR[0]+.08)*(1-ramp(p,BR[1],BR[1]+.55))
        nod(w,kf(p,(.6,-.2),(.9,-.9),(1.62,-1.),(1.80,.85),(2.08,.85),(2.30,.25),(BR[0]-.06,.25),(BR[0]+.08,-.15),(BR[1],-.15),(BR[1]+.25,.3),(U0,.3),(U1,-.30),(3.62,-.30),(3.88,.70),(4.10,.70),(4.33,-.30),(4.45,-.30),(V1,-.75)))
        act(w,p,eyes='squeeze' if BR[0]<=p<BR[1] else 'open',mouth_='sad' if p>=BR[1]+.10 else 'shut',turn=.35+.45*a+.55*b-.20*k,look=(.3,-1.) if p<1.62 else (.9,1.2) if p<2.08 else kf(p,(2.08,(1.1,.4)),(U0,(1.1,.4)),(U1-.08,(1.,-.7)),(3.58,(1.,-.7)),(3.76,(1.1,1.1)),(4.06,(1.1,1.1)),(4.24,(1.,-.7)),(4.45,(1.,-.7)),(V1,(.8,-1.))),seed=4,brow=.2+.5*a+.2*b-.9*h*(p<BR[1])-.3*e,blink=p<1.5 or p>3.7)
        w.neck.rot=3-8*a+4*b+5.*h-2*k+2.5*g-1.*e; w.neck.z=.80-.065*h; w.armL['up'].z=w.armR['up'].z=.74+.035*h; breathe(w,p,.006); w.hip.sz*=1+.012*ramp(p,2.30,BR[0])*(1-ramp(p,BR[1]+.05,BR[1]+.9))
        # the slip goes out to the side (m), never over her face
        q=ramp(p,BR[1]+.05,BR[1]+.75); hand_to(w,w.armR,.115+.020*h,.560-.085*h-.075*q,None,.085); u,v=w.armR['up'].rot,(w.armR['lo'].rot+180)%360-180; m=math.sin(math.pi*j); w.bend(w.armR,u+(44-u)*j+24*m,v+(-243-v)*j); aim(w.armR,172-14*q+13*j-48*m); hand_to(w,w.armL,-.06,.51+.012*h-.055*q,112,.02)
        for x in pf: x.set(p)
        lf.set(p); br.P[0].rot=1.6*math.sin(p*1.7)
        z=smoother(t/c.dur); look(S,-.25,2.15,13.3+.6*z,-.25,1.55,.6,fov=33.5,ap=.045,focus=11.9+.6*z)
    return up
# ================================================================== s3d  the same three shapes
def pointing(parent,w=.082,ppu=1100,side=1):
    """her right hand from above, pointing up: the tip of the index finger is the origin, w = width of the finger"""
    n=parent.node(sx=w*side,sz=w); k=ppu*w; sk='#efc39c'; P=dict(ppu=k,bevel=1.25,wob=0)
    def f(node,pts,ws,d,col=sk,th=.35,round_=.30): q=node.sheet(stroke(pts,ws),col,d=d,th=th*w,round=round_,**P); q.flags|=PUPPET; return q
    slv=n.sheet(blob([(-.7,-9.2,1),(3.8,-9.2,1),(4.6,-14),(5.6,-24,1),(-2.6,-24,1),(-1.3,-14)]),'#d9a3ae',d=.52*w,th=.5*w,round=.35,**P); inked(slv,k,lambda line,dot:[line([(a,-10),(a+b,-13),(a+b*.6,-17)],.07) for a,b in ((.2,.5),(2.2,-.4),(3.4,.6))],'#b97f8c')
    cf=n.sheet(rrect(-.95,-9.9,5.0,1.25,.35),'#f4e6e6',d=.66*w,th=.4*w,round=.35,**P); inked(cf,k,lambda line,dot:[line([(-.7,z),(1.5,z-.06),(3.8,z)],.05,taper=False) for z in (-9.5,-9.05)],'#d9bcc2')
    f(n,[(-.1,-7.4),(-1.25,-6.0),(-1.5,-4.9),(-1.2,-3.9)],[1.9,1.45,1.22,1.0],.10*w,mix(sk,'#c98a63',.10)); n.sheet(ell(-1.22,-3.95,.24,.34,14),'#f7dcc8',d=.125*w,th=0,round=.1,ppu=k,wob=0,flags=0)
    back=n.sheet(blob([(-.52,-4.6),(.3,-4.15),(1.3,-4.0),(2.3,-4.2),(3.35,-4.8),(3.62,-6.0),(3.2,-7.8),(3.05,-9.6,1),(-.05,-9.6,1),(-.35,-7.8),(-.72,-6.0)]),sk,d=.22*w,th=.35*w,round=.5,**P); back.flags|=PUPPET
    inked(back,k,lambda line,dot:([line([(a,-4.9),(b,-6.4),(c_,-7.8)],.045) for a,b,c_ in ((.2,.55,.95),(1.3,1.35,1.4),(2.3,2.1,1.85))],[line([(x-.28,z),(x,z-.13),(x+.28,z)],.05) for x,z in ((.25,-4.75),(1.3,-4.62),(2.3,-4.78))]),'#cf9670')
    for x,z,r in ((2.4,-6.1,.17),(1.8,-6.9,.12),(.6,-7.0,.10)): n.sheet(ell(x,z,r,r*.8),'#dba67e',d=.232*w,th=0,ppu=k,wob=.01,flags=0,bevel=0)
    f(n,[(3.02,-3.75),(3.0,-5.0)],[.92,1.02],.30*w); f(n,[(2.12,-3.2),(2.15,-4.9)],[1.06,1.12],.36*w); f(n,[(1.12,-2.85),(1.18,-4.8)],[1.10,1.18],.42*w)
    for x,z in ((1.13,-3.3),(2.12,-3.62),(3.02,-4.1)): n.sheet(stroke([(x-.26,z),(x,z+.10),(x+.26,z)],[.02,.055,.02]),'#cf9670',d=.445*w,th=0,ppu=k,wob=0,flags=0,bevel=0)
    n.idx=n.node(d=.50*w); q=f(n.idx,[(0,-.44),(.0,-1.0),(.02,-1.9),(.10,-3.1),(.22,-4.75)],[.84,.93,1.0,1.06,1.2],0.)
    inked(q,k,lambda line,dot:([line([(-.27,z),(.0,z-.09),(.27,z)],.05) for z in (-1.62,-1.80)],[line([(-.24,z),(.08,z-.10),(.40,z)],.055) for z in (-2.95,-3.15,-3.35)]),'#cf9670')
    n.idx.sheet(blob([(-.26,-.62),(-.25,-.28),(0,-.10),(.25,-.28),(.26,-.62),(0,-.80)]),'#f9e0cf',d=.03*w,th=.03*w,round=.08,ppu=k,wob=0,flags=0,bevel=.9); n.idx.sheet(cut(blob([(-.25,-.34),(-.2,-.16),(0,-.07),(.2,-.16),(.25,-.34),(0,-.20)]),box(-1,-3,1,-.36)),'#fff3e6',d=.045*w,th=0,ppu=k,wob=0,flags=0,bevel=0); return n
def desk(S,color='#4a3022'):
    """dark wood under the letter"""
    n=S.node(d=-.03); q=n.sheet(None,color,rect=(-2.6,-1.6,2.6,1.9),d=0,gcon=.20,gscale=.5,name='desk',lm=30); rg=np.random.default_rng(5); L=[[(-2.6,z+rg.normal(0,.01)),(-1.2,z+rg.normal(0,.03)),(0,z+rg.normal(0,.02)),(1.3,z+rg.normal(0,.03)),(2.6,z+rg.normal(0,.01))] for z in np.arange(-1.55,1.9,.085)]
    q.ink=ink_tex(q.b,220,lambda line,dot:[line(l,rg.uniform(.004,.012),taper=False,n=8) for l in L]); q.inkcolor=lin('#2c1a12'); return n
def name3(parent,size,color,track,R=1800,seed=NAMESEED,rough=0.):
    """the three letters of her name, one sheet each, scattered exactly as sets.envelope scatters them (same font, same seed). Each node can hop"""
    out=[]; rg=np.random.default_rng(8)
    for i,(ch,cx,cy,sz) in enumerate(ST_glyph.layout('김영희',NAMEF,size*R,track=track)):
        n=max(6,int(round(sz/(1-2*ST_glyph.PAD)))); m=ST_glyph.cell(NAMEF,ch,0.,seed*97+i,n); h=n/2/R
        if rough: g=gaussian_filter(rg.standard_normal((n,n)),4.); m=np.clip(m*(1.02+rough*g/g.std()),0,1)
        o=parent.node(x=cx/R,z=-cy/R); o.z0=o.z; q=o.sheet(None,color,rect=(-h,-h,h,h),th=0,bevel=0,flags=0,gcon=.05,name='name'); q.alpha=mask_tex(m.astype(np.float32)); out.append(o)
    return out
class Print:
    """what the seal leaves on the paper: a red oval with the same three shapes"""
    def __init__(s,parent,a,b,size,x=0,z=0,d=.003,color='#cb2a18',R=1500):
        n=s.n=parent.node(x=x,z=z,d=d); W,H=int(2.1*a*R),int(2.1*b*R); yy,xx=np.mgrid[0:H,0:W]; e=np.sqrt(((xx-W/2)/(a*R))**2+((yy-H/2)/(b*R))**2); px=1/(b*R); ring=np.clip((1.-e)/px/1.2,0,1)*np.clip((e-.905)/px/1.2,0,1); g=gaussian_filter(np.random.default_rng(3).standard_normal((H,W)),6.); g/=g.std(); ring=ring*np.clip(1.0+.22*g,.35,1)
        q=n.sheet(None,color,rect=(-1.05*a,-1.05*b,1.05*a,1.05*b),th=0,bevel=0,flags=0,gcon=.05,name='ring'); q.alpha=mask_tex(ring.astype(np.float32)); s.L=name3(n,size,color,.04,rough=.16); n.visible=False
def scarfpad(W,x=0,z=0,w=.86,h=.64,ppu=620):
    """his orange scarf, folded three times, as it lay in the drawer: a soft thick pad, the fringes look out at the left"""
    n=W.node(x=x,z=z); O=PERSIMMON; k=dict(ppu=ppu,emi=PERSIMMON,glow=.05,glowlo=1.,wob=.002)
    rib=lambda x0,x1,z0,z1,m:(lambda line,dot:[line([(x0,z0+(z1-z0)*j/m),((x0+x1)/2,z0+(z1-z0)*j/m+.005),(x1,z0+(z1-z0)*j/m-.003)],.0052) for j in range(1,m)])
    for j,(dz,c,dd) in enumerate(((-.035,'#b8431a',.030),(-.012,'#cf5520',.062),(.012,O,.098))):
        x0,x1,z0,z1=-w/2-.012*(j==1),w/2+.010*(j==0),-h/2+dz,h/2+dz-.02*(2-j)
        if j<2: n.sheet(union(*[stroke([(x0+.03,z0+.06+i*(z1-z0-.12)/11),(x0-.045,z0+.055+i*(z1-z0-.12)/11+.006*(i%3-1)),(x0-.095-.012*(i%2),z0+.045+i*(z1-z0-.12)/11+.012*(i%2))],[.030,.022,.012]) for i in range(12)]),mix(c,'#ff9a4a',.10*j),d=dd-.022,th=.018,round=.010,bevel=1.2,**k)
        q=n.sheet(blob([(x0,z0+.05),(x0+.05,z0),(0,z0-.006),(x1-.05,z0+.002),(x1,z0+.05),(x1+.006,(z0+z1)/2),(x1-.004,z1-.05),(x1-.05,z1),(0,z1+.005),(x0+.05,z1-.002),(x0,z1-.05),(x0-.006,(z0+z1)/2)]),c,d=dd,th=.036,round=.034,bevel=1.4,**k); inked(q,ppu,rib(x0+.02,x1-.02,z0,z1,17),'#b5461a' if j==2 else '#8f3312')
    n.top=.098; return n
class Flap:
    """the uppermost layer of the folded scarf: a real strip of cloth that is rolled back to the left. set(m): 0 lies flat over the letter .. 1 turned over; edge = where its free end is now"""
    def __init__(s,W,x0,z0,z1,L=.725,D=.134,n=20,ppu=620):
        s.x0,s.L,s.D,s.n=x0,L,D,n; dl=s.dl=L/n; O=PERSIMMON; k=dict(ppu=ppu,emi=PERSIMMON,glow=.05,glowlo=1.,wob=0); fr=union(*[stroke([(L-.02,z0+.035+i*(z1-z0-.07)/13),(L+.030,z0+.032+i*(z1-z0-.07)/13+.005*(i%3-1)),(L+.066+.008*(i%2),z0+.026+i*(z1-z0-.07)/13+.008*(i%2))],[.028,.020,.011]) for i in range(14)])
        cloth=blob([(0,z0,1),(L*.5,z0-.004),(L-.03,z0+.002),(L,z0+.03),(L+.004,(z0+z1)/2),(L-.002,z1-.03),(L-.03,z1),(L*.5,z1+.004),(0,z1,1)]); rib=lambda dx:(lambda line,dot:[line([(-dx,z0+(z1-z0)*j/17),(L*.5-dx,z0+(z1-z0)*j/17+.005),(L-dx,z0+(z1-z0)*j/17-.003)],.0052,taper=False,n=30) for j in range(1,17)])
        s.rest=W.node(x=x0,d=D); s.rest.sheet(fr,mix('#cf5520','#ff9a4a',.10),d=-.006,th=.018,round=.010,bevel=1.2,**k); inked(s.rest.sheet(cloth,O,d=0,th=.030,round=.030,bevel=1.4,**k),ppu,rib(0),'#b5461a'); s.o=W.node(); s.P=[]
        for i in range(n):
            g=clip(union(cloth,fr) if i==n-1 else cloth,box(i*dl-.0015,-9,(i+1)*dl+.0015 if i<n-1 else 9,9)); m=s.o.node(); inked(m.sheet(move(g,x=-i*dl),O,d=.0003*i,th=.006,bevel=0.,seed=77,**k),ppu,rib(i*dl),'#b5461a'); s.P.append(m)
    def at(s,a,f,r):
        th=(a-f)/r
        if th<=0: return s.x0+a,s.D
        if th<math.pi: return s.x0+f+r*math.sin(th),s.D+r*(1-math.cos(th))
        return s.x0+f-(a-f-math.pi*r),s.D+2*r
    def set(s,m):
        f=.012+(s.L-.012)*(1-m); r=max(.012,min(.016+.062*math.sin(math.pi*clamp(m))**.8,(s.L-f)/3.9)); s.rest.visible=m<=0; s.o.visible=m>0; Q=[s.at(i*s.dl,f,r) for i in range(s.n+1)]
        for i,p in enumerate(s.P): (a,b),(c,d)=Q[i],Q[i+1]; p.x,p.d,p.yaw,p.sx=a,b,math.degrees(math.atan2(d-b,c-a)),max(.2,math.hypot(c-a,d-b)/s.dl); p.sheets[0].color=lin(PERSIMMON) if p.yaw<90 else lin('#d8571f')
        s.edge=Q[-1]; return s
def sealbody(n,a,b):
    """the old wooden seal: a stout stick on a wide foot. The origin is the middle of the print, the foot covers it"""
    k=dict(ppu=900,wob=.001); w1,w2,w3='#a4673c','#cf9860','#8a5230'; h1,h2,ga,gb=.058,.365,.094,.056
    n.sheet(ell(0,-.010,a*.975,b*.98),'#b3271a',d=.012,th=.02,round=.01,**k)
    f=n.sheet(union(ell(0,0,a,b),box(-a,0,a,h1),ell(0,h1,a,b)),w1,d=.045,th=.045,round=.02,bevel=1.3,**k); inked(f,900,lambda line,dot:[line([(x,-b*math.sqrt(max(0,1-(x/a)**2))+.010),(x,-b*math.sqrt(max(0,1-(x/a)**2))+h1-.006)],.0032) for x in np.linspace(-a*.93,a*.93,15)],'#6f3f22')
    t=n.sheet(ell(0,h1,a*.97,b*.95),w2,d=.055,th=.012,round=.012,bevel=1.2,**k); inked(t,900,lambda line,dot:[line([(q*a*math.cos(u),h1+q*b*math.sin(u)) for u in np.linspace(0,2*math.pi,25)],.0026,taper=False) for q in (.62,.80)],'#a4673c')
    g=n.sheet(union(blob([(-ga-.040,h1+.012),(-.06,h1-.030),(.06,h1-.030),(ga+.040,h1+.012),(ga+.006,h1+.075),(ga,h1+.17,1),(ga,h2,1),(-ga,h2,1),(-ga,h1+.17,1),(-ga-.006,h1+.075)]),ell(0,h2,ga,gb)),w1,d=.100,th=.05,round=.035,bevel=1.5,**k)
    inked(g,900,lambda line,dot:[line([(x,h1+.05),(x+.003,.21),(x*.97,h2-.03)],.0030) for x in (-.066,-.031,.012,.05,.078)],'#7a4727'); n.sheet(stroke([(-.058,.14),(-.062,.24),(-.058,.34)],[.006,.018,.008]),'#e0ad74',d=.1015,th=0,ppu=900,wob=0,flags=0,bevel=0)
    t=n.sheet(ell(0,h2+.004,ga*.96,gb*.93),w2,d=.108,th=.012,round=.012,bevel=1.2,**k); inked(t,900,lambda line,dot:[line([(q*ga*math.cos(u),h2+.004+q*gb*math.sin(u)) for u in np.linspace(0,2*math.pi,21)],.0024,taper=False) for q in (.35,.66)],'#a4673c'); return n
def holding(parent,w=.063,ppu=1100,ga=.094):
    """her right hand round the stick of the seal, seen from her side: thumb in front, fingers behind. The arm goes down to the right"""
    n=parent.node(sx=w,sz=w); k=ppu*w; sk='#efc39c'; P=dict(ppu=k,bevel=1.25,wob=0); e=ga/w
    def f(node,pts,ws,d,col=sk,th=.35,round_=.30): q=node.sheet(stroke(pts,ws),col,d=d,th=th*w,round=round_,**P); q.flags|=PUPPET; return q
    for j,(z,r) in enumerate(((4.75,1.10),(3.72,1.14),(2.72,1.08),(1.82,.94))): f(n,[(1.6,z-.25),(0,z),(-e-.22-.10*(j in(1,2)),z+.10)],[r,r,r*.92],.052-.004*j,col=mix(sk,'#c98a63',.12+.05*j))
    arm=n.node(x=5.0,z=.15,rot=44)
    slv=arm.sheet(blob([(-2.2,-.5,1),(2.3,-.5,1),(3.0,-5),(3.9,-12),(4.8,-26,1),(-4.8,-26,1),(-3.7,-12),(-2.9,-5)]),'#d9a3ae',d=.150,th=.5*w,round=.35,**P); inked(slv,k,lambda line,dot:[line([(x,-1.4),(x+b,-4.5),(x+b*.6,-9)],.08) for x,b in ((-1.3,-.4),(.3,.4),(1.5,.3))],'#b97f8c')
    cf=arm.sheet(rrect(-2.5,-1.15,5.0,1.3,.35),'#f4e6e6',d=.160,th=.4*w,round=.35,**P); inked(cf,k,lambda line,dot:[line([(-2.2,z),(0,z-.06),(2.2,z)],.05,taper=False) for z in (-.72,-.28)],'#d9bcc2')
    back=n.sheet(blob([(e-.62,5.30),(1.55,5.95),(2.75,5.65),(3.85,4.45),(4.85,3.0),(6.35,1.55,1),(4.20,-.60,1),(3.15,.55),(2.05,1.35),(e-.45,1.75),(e-.72,3.2)]),sk,d=.134,th=.42*w,round=.55,**P); back.flags|=PUPPET
    inked(back,k,lambda line,dot:([line([(a_,b_),(c_,d_),(e_,f_)],.05) for a_,b_,c_,d_,e_,f_ in ((2.1,5.2,2.9,4.2,3.8,2.9),(1.75,4.4,2.7,3.6,3.6,2.4))],[line([(1.35+.05*j,5.42-.98*j),(1.72+.05*j,5.30-.98*j),(1.95,5.02-.98*j)],.055) for j in range(1)]),'#cf9670')
    for x,z,r in ((3.6,3.2,.17),(4.3,1.9,.13),(3.0,2.2,.10)): n.sheet(ell(x,z,r,r*.8),'#dba67e',d=.1355,th=0,ppu=k,wob=.01,flags=0,bevel=0)
    th=n.node(d=.150); q=f(th,[(3.9,1.35),(2.75,2.55),(1.45,3.30),(.10,3.62)],[1.75,1.62,1.42,1.18],0.); inked(q,k,lambda line,dot:[line([(1.55+u,2.78+v),(1.72+u,3.18+v),(1.70+u,3.62+v)],.05) for u,v in ((0,0),(.17,-.06))],'#cf9670')
    th.sheet(ell(-.12,3.68,.36,.27,-14),'#f9e0cf',d=.03*w,th=.03*w,round=.08,ppu=k,wob=0,flags=0,bevel=.9); n.thumb=th; return n
@shot('s3d',exp=1.04,bl=.10,th=1.3)
def s3d(c):
    S=c.S; W=S.node(pitch=-15); desk(W,'#5a3b2a'); S.amb='#7076b8'; S.ambk=.24; S.top='#8a90d0'; S.topk=.08; S.bg='#1a0e0a'; S.ao=.6; S.aor=.18
    W.light(Light(-1.0,1.25,1.70,4.9,'#ffc27c',r=.24)); W.light(Light(1.1,-.1,2.3,2.3,'#ffd3a4',r=.8))
    PX,PZ,A,B=.305,-.02,.208,.134; ST_=.38*.46; scarfpad(W,-.392,-.02,w=.75); ev=W.node(x=-.368,z=-.01,d=.112,rot=1.2); envelope(ev,name=False,ppu=900); E=name3(ev.node(d=.003),ST_,'#1b1a2a',.08)
    pp=W.node(x=PX,z=PZ,rot=-1.4); pp.sheet(rrect(-.250,-.205,.50,.41,.005),'#fbf6ea',d=.008,th=.006,ppu=700,gcon=.18); pr=Print(pp,A,B,ST_*.86,d=.0095)
    TX,TZ=.775,.345; tin=W.node(x=TX,z=TZ); tin.sheet(ell(0,-.016,.250,.176),'#1f3a60',d=.03,th=.03,round=.015,ppu=600,bevel=1.3); tin.sheet(cut(ell(0,0,.250,.176),ell(0,0,.222,.150)),'#3a659f',d=.045,th=.012,round=.01,ppu=600,bevel=1.2); tin.sheet(ell(0,0,.226,.154),'#7f2015',d=.036,th=.006,ppu=600,round=.02,gcon=.5,wob=.004)
    hs=W.node(); sealbody(hs.node(),A*1.02,B*1.03); grip=holding(hs); lw=W.node(); lh=pointing(lw,w=.063,side=-1)
    # D: first she folds back a layer of the scarf and finds the letter; everything else is counted from there
    D=9/12; TI,TS,TL=13/12,25/12,28/12; T1=(.25,.52,.79); T2=(3.35,3.61,3.87); fl=Flap(W,-.775,-.327,.305); G0,G1=.25,.83; turned=lambda P:ramp(P,G0+.04,G1); c.snd('cloth',.29,.34,-.35,'soft: she folds back a layer of his scarf')
    for i,a in enumerate(T1): c.snd('tap',D+a,.30,-.45+.15*i,'her fingertip under one letter of the envelope')
    c.snd('cloth',D+.74,.28,.7,'sleeve, the hand with the seal comes'); c.snd('tap',D+TI,.30,.7,'the seal dabs the red ink, soft'); c.snd('stamp',D+TS,1.,.25,'the wooden seal goes down on the paper'); c.snd('paper',D+TL+.02,.32,.25,'the seal comes off the sticky paper')
    for i,a in enumerate(T2): c.snd('tap',D+a,.34-.03*i,.05+.12*i,'fingertip under the twin of the letter')
    ex=lambda i:(ev.x+E[i].x,-.125); px=lambda i:(PX+pr.L[i].x+.004,PZ-.112)
    KL=[(T1[0],ex(0)),(T1[0]+.08,ex(0)),(T1[1],ex(1)),(T1[1]+.08,ex(1)),(T1[2],ex(2)),(1.06,ex(2)),(1.46,ex(0)),(2.90,ex(0)),(T2[0]-.02,px(0)),(T2[0]+.09,px(0)),(T2[1]-.02,px(1)),(T2[1]+.09,px(1)),(T2[2]-.02,px(2)),(c.dur,px(2))]
    KH=[(.60,(1.60,.16,.34)),(.96,(TX,TZ+.135,.20)),(TI,(TX,TZ,.040)),(TI+.10,(TX,TZ,.040)),(TI+.22,(TX-.03,TZ+.09,.15)),(1.66,(PX,PZ+.185,.18)),(1.75,(PX,PZ+.180,.17)),(1.92,(PX,PZ+.235,.21))]
    GR=.58; grip_=lambda P:(fl.set(turned(P)).edge[0]-.030,-.185+.03*ramp(P,G0,GR),fl.edge[1]-.014)      # her fingertip on the edge of the cloth; GR: she lets go, the rest falls over by itself
    REL=grip_(GR)
    def up(t):
        P0=twos(t); p=P0-D
        # right hand: dabs the seal into the ink, holds it over the paper, breathes in, presses with weight, peels it off, goes
        if p<1.92: x,z,d=kf(p,*KH); r=-6*(1-ramp(p,.70,.98))-7*math.sin(math.pi*clamp((p-1.25)/.42))
        elif p<TS: u=(p-1.92)/(TS-1.92); x,z,d=PX,PZ+.235*(1-u*u),.21*(1-u*u); r=0.
        elif p<TL: x,z,d,r=PX,PZ,.0,1.3*math.sin((p-TS)*15)
        else: u=p-TL; k=smooth(u/.17); m=smooth((u-.08)/.54); x,z,d=PX+.02*k+1.30*m,PZ+.25*k-.10*m,.17*k+.14*m; r=-8*k*(1-m)-10*m
        hs.x,hs.z,hs.d,hs.rot=x,z,.010+d,r; hs.visible=x<1.58; a=TI<=p<TI+.10; sq=(1-ramp(p,TL-.05,TL+.05)) if p>=TS else .5*a; hs.sz=1-.034*sq; hs.sx=1+.012*sq; grip.z=-.014*sq
        pr.n.visible=p>=TS
        # at first a corner of the envelope still looks out of the folded scarf, as in s3b; the cloth takes it along
        w=p-TS; j=math.exp(-w*13)*math.cos(w*45) if w>=0 else 0.; kE=1-ramp(P0,G0+.03,G0+.38); ev.x=-.368-.012*kE; ev.z=-.01+.142*kE; ev.d=.112+.012*max(0,j); ev.rot=1.2-.5*j+17.5*kE; pp.rot=-1.4+.35*j         # the table feels it
        # left hand: counts the three letters, waits, goes from the first to its twin and on
        x,z=kf(p,*KL); hop=lambda a:math.sin(math.pi*clamp((p-a+.06)/.30)); far=clamp((p-2.90)/(T2[0]-.02-2.90))
        air=math.sin(math.pi*clamp((p-1.06)/.40))+.40*math.sin(math.pi*clamp((p-2.50)/.30))+math.sin(math.pi*far)+.45*sum(math.sin(math.pi*clamp((p-b+.17)/.17)) for b in T1[1:]+T2[1:]); lw.x,lw.z=x,z+.020*air; dn=smooth((x-.0)/.13); lw.d=.128-.112*dn+.05*air; lh.pitch=-3-27*dn
        if p<T1[0]:
            if P0<G0: x,z,h=kf(P0,(0.,(-.33,-.86,.26)),(G0-.01,(-.082,-.185,.122)),f=lambda u:out(u,2))
            elif P0<GR: x,z,h=grip_(P0)
            else: (x,z),u=ex(0),smooth((P0-GR)/(D+T1[0]-.02-GR)); h=REL[2]+(.128-REL[2])*u+.05*math.sin(math.pi*u); x,z=REL[0]+(x-REL[0])*u,REL[1]+(z-REL[1])*u
            lw.x,lw.z,lw.d=x,z,h
        fl.set(turned(P0))      # over the edge of the scarf the hand stays above it and only the finger goes down to the paper
        lw.rot=-math.degrees(math.atan2(x+.95,z+2.1)); lh.idx.rot=1.2*math.sin(p*4.7)*(1-min(1,air))
        for i in range(3):
            a,b=hop(T1[i]),hop(T2[i]); o=E[i]; o.sx=o.sz=1+.12*a+.24*b; o.rot=3.5*b; o.z=o.z0+.010*b; o=pr.L[i]; o.sx=o.sz=1+.24*b; o.rot=3.5*b; o.z=o.z0+.009*b
        s=.12*t/c.dur+.88*smoother((t-D-1.6)/2.3); cx,cz=-.01-.04*s-.08*(1-smoother((t-.3)/2.)),.045-.055*s; dd=3.12-.62*s; look(S,cx,cz,dd,cx,cz,.03,fov=32,ap=.06,focus=dd-.08)
    return up
# ================================================================== s4f  the first sign she reads herself
def spring_evening(S):
    """half an hour after sunset in april: lilac air, a last pink light from the left"""
    sky(S,stops=((0,'#f4b79a'),(.18,'#dc93b0'),(.46,'#7f73c0'),(1,'#36408f')),moon=None,stars=10,hills=(('#5b569c',1.9,-4.2),('#43427c',1.5,-3.2)),glow=.9)
    S.amb='#7d79c6'; S.ambk=.30; S.top='#a893d6'; S.topk=.22; S.bg='#2a2f6a'; S.fog='#6d62a0'; S.fogk=.02; S.fog0=8; S.ao=.76
    return S.light(Light(-4.4,3.0,6.0,13,'#ffb3a6',r=1.2)),S.light(Light(2.2,2.2,7.4,5.5,'#c9b6ff',r=1.6))
def five(x,z,r,a):
    """one cherry blossom: five petals with a notch"""
    return union(*[cut(ell(x+math.cos(u)*r*.56,z+math.sin(u)*r*.56,r*.50,r*.41,math.degrees(u)),ell(x+math.cos(u)*r*1.10,z+math.sin(u)*r*1.10,r*.15)) for u in (a+i*1.2566 for i in range(5))])
def cherry(S,x,z,d,s=1.,ppu=330,bark='#4a3240',seed=5):
    """a young cherry tree that looks into the picture from the right, in full blossom. Returns the node"""
    n=S.node(x=x,z=z,d=d,sx=s,sz=s); r=np.random.default_rng(seed); k=dict(ppu=ppu,flags=CAST|PUPPET)
    TW=[([(1.00,-.90),(.72,-.52),(.54,-.24),(.32,-.10),(.06,-.05)],[.085,.062,.044,.026,.009]),([(.64,-.40),(.71,-.06),(.64,.25),(.69,.56)],[.042,.032,.020,.008]),([(.60,-.33),(.42,-.36),(.21,-.29),(.03,-.34)],[.030,.022,.013,.006]),([(.36,-.12),(.27,.0),(.15,.055)],[.018,.012,.006]),([(.70,-.10),(.57,.02),(.47,.05)],[.018,.012,.006]),([(.80,-.62),(.60,-.64),(.44,-.58)],[.026,.017,.007])]
    n.sheet(union(*[stroke(P,w) for P,w in TW]),bark,d=0,th=.03,bevel=1.2,**k)
    F=[]
    for (P,w),m,u0 in zip(TW,(17,12,11,6,5,6),(.34,.12,.25,.35,.35,.35)):
        C=np.array(curve(P,14,.5,closed=False)); L=np.r_[0,np.cumsum(np.hypot(*np.diff(C,axis=0).T))]
        for j in range(m): q=(u0+(1-u0)*(j+.5)/m)*L[-1]; F.append((np.interp(q,L,C[:,0])+r.normal(0,.034),np.interp(q,L,C[:,1])+r.normal(0,.036),r.uniform(.044,.062)*(1.08-.25*(j+.5)/m),r.uniform(0,6.28)))
    G=[]                                                 # flowers that overlap lie on different sheets, so that every one keeps its own edge and shadow
    for f in F:
        for g in G:
            if all(math.hypot(f[0]-h[0],f[1]-h[1])>(f[2]+h[2])*1.04 for h in g): g.append(f); break
        else: G.append([f])
    for j,g in enumerate(G):
        q=n.sheet(union(*[five(*f) for f in g]),mix('#f2b3c6','#fff0f0',min(1,j/3.)),d=.030+.016*j,th=.008,bevel=1.1,round=.010,trans=.45,seed=30+j,wob=.001,**k); inked(q,ppu,lambda line,dot,g=g:[line([(x+math.cos(a+v)*R*.10,z_+math.sin(a+v)*R*.10),(x+math.cos(a+v)*R*.42,z_+math.sin(a+v)*R*.42)],.0040) for x,z_,R,a in g for v in (i*1.2566+.1 for i in range(5))],'#d6688a'); n.sheet(union(*[ell(x,z_,R*.15) for x,z_,R,a in g]),'#d9567c',d=.030+.016*j+.004,th=.003,ppu=ppu,wob=0)
    n.sheet(union(*[move(ell(0,0,.016,.022),x,z_,a) for x,z_,a in ((.035,-.03,40),(.0,-.33,70),(.12,.075,30),(.70,.60,-10),(.45,.085,20),(.415,-.565,60),(-.01,-.075,75))]),'#e58aa6',d=.02,th=.012,**k); return n
class Petals:
    """single petals that sail through the picture. set(t) is a pure function of t"""
    def __init__(s,S,n,x0,x1,z0,z1,d0,d1,r=.030,seed=0,color=('#ffdfe6','#f8c3d1'),drift=-.55):
        g=np.random.default_rng(seed); s.P=[]; s.z0,s.z1,s.drift=z0,z1,drift; shape=cut(ell(0,0,.5,.36),ell(.53,0,.13))
        for i in range(n): o=S.node(d=g.uniform(d0,d1)); q=o.sheet(shape,color[i%len(color)],ppu=90,th=.008,wob=0,trans=.4,lm=30,bevel=.8,emi=color[0],glow=.06,glowlo=1.); k=r*g.uniform(.8,1.25)*2; o.sx=o.sz=k; s.P.append((o,x0+(x1-x0)*(i+g.uniform(.1,.9))/n,g.uniform(4.2,6.2),((i*.618)+g.uniform(0,.1))%1,g.uniform(.06,.13),g.uniform(1.5,2.4),g.uniform(0,6.28)))
    def set(s,t):
        for o,x,T,ph,am,w,f in s.P: u=(t/T+ph)%1; m=2*math.pi*w*u+f; o.x=x+s.drift*(u-.5)+am*math.sin(m); o.z=s.z1+(s.z0-s.z1)*u+.035*math.cos(2*m); o.rot=50*math.sin(m)+math.degrees(f); o.pitch=48*math.sin(m*1.3+f); o.yaw=50*math.cos(m*.9)
def aura(n,r,color='#ffb054',d=0.):
    """soft light in the evening air round a lantern; .gain = strength"""
    a=np.linspace(-1,1,128); q=n.sheet(None,color,rect=(-r,-r,r,r),d=d,flags=UNLIT|ADD|NOFOG|NOSHADOW,grain=-1,th=0,bevel=0,name='aura'); q.alpha=mask_tex((np.clip(1-np.hypot(*np.meshgrid(a,a)),0,1)**2.2).astype(np.float32)); q.gain=0.; q.visible=False; return q
@shot('s4f',exp=1.12)
def s4f(c):
    """she stands on the place where he always stood (s1a) and does what he did - in a whisper. The lanterns answer"""
    c.spp=(16,64)      # blurred edges: fewer samples leave boiling sand
    S=c.S; sun,fil=spring_evening(S); ground(S,'#7d7488'); R=street(S,glow=.03,persims=False); G=R['signs']; L=G['행복약국'].L; X1,D=-1.10,1.35
    for n in ('rice','soup'): R[n].visible=False
    for n,q in G.items(): q.set(0,0)
    for g in L: paper(g,.42); g.au=aura(g.hang,.70,d=-.05)
    pane=[(q,q.color) for q in R['pharm'].sheets if q.name in('d1','w1')]
    for q in R['salon'].sheets:
        if q.name in('d4','w4'): q.color=mix(q.color,'#7f74a8',.45)
    G['미용실'].n.visible=False                 # only its blank end would look into the frame
    paper(G['두부'],.55)
    TA,TK=c.at('w3')+.03,c.at('w3')+1.45; T=(TA,TK)                 # her two syllables
    ST=[.06,.34,.60]; tr=Tread(ST,X1,step=.30,last=.12); w=Wif(S,x=X1,d=D,ppu=640); w.mk=.80
    for i,a in enumerate(ST): c.snd('step_rubber',a,(.6,.6,.42)[i],-.55,'alone, light steps; the last one stops under the lanterns')
    for i,a in enumerate(T): c.snd('fold',a,.8,.12+.2*i,'the strokes of the lantern fold into a letter she can read'); c.snd('lamp_on',a+.05,.55,.12+.2*i,'and it lights up, warm, as an answer')
    key=[S.light(Light(x,1.72,2.45,0.,'#ffb566',r=.22,range=3.6,facing=(-1.1,-.62,-.85),wide=.15)) for x in (-.05,.25)]; fc=S.light(Light(X1+.75,1.30,3.6,1.75,'#ffdcd6',r=.5,range=3.2,facing=(-.5,-.15,-1),wide=-.35))
    ch=cherry(S,.0,1.17,2.55); pe=[Petals(S,8,-1.7,1.9,.2,2.6,.85,1.18,seed=245),Petals(S,3,-.1,1.4,.3,2.2,1.7,2.3,r=.027,seed=199,drift=-.35)]      # seeds whose paths keep away from the two lit letters and from her face
    def up(t):
        p=twos(t); tr.set(w,p)
        on=[0. if p<a else (.55 if p<a+.05 else 1.40-.40*clamp((p-a-.05)/.3)) for a in T]
        for j,g in enumerate(L):
            v=p-T[j-2] if j>1 else -1.; lv=on[j-2] if j>1 else 0.; g.set(lv*(1+.02*math.sin(p*7+j)),0 if v<0 else clamp((v+.04)/.40)); swing(g,(2.3*spring(v,1.5,1.7) if v>0 else 0.)+.5*math.sin(p*1.5+j*.5)); q=g.au; q.gain=.42*lv; q.visible=lv>.01
            if j<2: paper(g,.42+.36*on[0]*min(1,on[0])*(.6 if j==0 else 1.)+.08*on[1])
        for l,k in zip(key,on): l.power=1.25*k
        for q,k0 in pane: q.color=mix(k0,'#7f74a8',.55-.12*on[0]-.12*on[1])
        # where she looks: back over her shoulder, to the other side, up; the letter answers; to the next one; at both; to herself
        tn=kf(p,(.0,-.2),(.12,-1.0),(.38,-1.0),(.62,1.0),(.82,1.0),(1.02,.62),(2.0,.62),(2.25,.92),(3.10,.92),(3.30,.62),(3.50,.86),(3.75,.5),(5.0,.42)); nz=kf(p,(.0,0.),(.82,.05),(1.02,.85),(1.36,1.),(2.0,.85),(2.25,.8),(3.1,.9),(3.6,.85),(3.77,.45),(3.95,.1),(4.2,.65),(5.,.6))
        lk=kf(p,(.0,(-1.,0.)),(.40,(-1.1,.1)),(.50,(1.1,0.)),(.82,(1.1,.1)),(.92,(.9,1.1)),(1.95,(.9,1.1)),(2.10,(1.2,1.1)),(3.02,(1.2,1.1)),(3.14,(.5,1.1)),(3.34,(1.2,1.1)),(3.6,(1.,1.)),(5.,(1.,1.)))
        wow=(TA+.10<=p<TA+.62) or (TK+.10<=p<TK+.40); joy=p>=TK+.40; mth=mouth('w3',p-c.at('w3'),'smile' if joy else 'shut')
        nod(w,nz); act(w,p,turn=tn,look=lk,eyes='wide' if wow else 'smile' if p>=4.10 else 'warm' if joy else 'open',mouth_=mth,seed=3,brow=.2+.7*wow+.2*joy,blink=1.9<p<2.0 or 3.45<p<3.6)
        bob=sum(math.sin(math.pi*clamp((p-a)/.25)) for a in (4.39,4.72)); tip=ramp(p,.95,1.15)*(1-ramp(p,TA+.12,TA+.30))+ramp(p,2.35,2.58)*(1-ramp(p,TK+.12,TK+.35)); st=(spring(p-TA-.08,1.6,5) if p>TA+.08 else 0.)
        w.root.z=.022*tip+.020*bob; w.hip.rot=w.hip.rot*(p<.95)-2.6*tip+1.6*st; w.neck.rot=-3.5*tip+2.5*st+1.5*ramp(p,3.6,3.9); breathe(w,p,.006)
        # the hand beside the mouth, so that nobody hears; it forgets itself when the lantern answers; both hands find each other
        a=ramp(p,.74,.98)*(1-ramp(p,TA+.18,TA+.60)); b=ramp(p,2.85,3.30); w.front(w.armL,d=.095); w.front(w.armR,d=.085)
        hand_to(w,w.armL,-.10+.00*a+.075*b,.50+.33*a+.140*b,120+50*a+10*b,.095); hand_to(w,w.armR,.10-.065*b,.47+.170*b,-120-25*b,.085)
        ch.rot=1.1*math.sin(p*1.3); [q.set(p) for q in pe]
        z=smoother(t/4.4); look(S,-.27-.03*z,1.18-.01*z,6.55-.60*z,-.27-.03*z,1.18-.01*z,.62,fov=33.5,ap=.045,focus=6.55-.60*z-D)
    return up
