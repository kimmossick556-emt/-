"""scene 3 - the quiet world (s3a-s3d) and s4f, the first sign she reads herself"""
from sets import *
import stage as ST
from scipy.interpolate import PchipInterpolator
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
    def __init__(s,S,n,M,piv,lines,skip=(),soft=(),pen={}):
        sx,sz=math.hypot(M[0,0],M[1,0]),math.hypot(M[0,1],M[1,1]); P=M@np.array([piv[0],piv[1],0,1.]); s.p0=(P[0],P[1],P[2]); s.r0=math.degrees(math.atan2(M[1,0],M[0,0])); s.o=S.node(x=P[0],z=P[1],d=P[2],rot=s.r0); s.o.visible=False; s.B=[]; s.J={}; s.pen=pen
        s._copy(n,s.o.node(x=-piv[0]*sx,z=-piv[1]*sz,sx=sx,sz=sz),M,lines,skip,soft,True)
    def _copy(s,n,par,M,lines,skip,soft,first=False):
        m=Node(par) if first else Node(par,n.x,n.z,n.d,n.rot,n.yaw,n.pitch,n.sx,n.sz); own=[q for q in n.sheets if q.visible and q not in skip]; s.J[id(n)]=m
        if own:
            col=[m.node()]; col[0].sheets=own; top=max(q.d for q in own)
            for k in n.kids:
                if k in soft: e=m.node(x=k.x,z=k.z,d=k.d); e.sheets=[q for q in k.sheets if q.visible]; col.append(e); top=max(top,k.d+max(q.d for q in e.sheets))
            g=union(*[aff(q.g,ST._rot(q.x,q.z,0,q.rot)) for q in own]).buffer(.001); I=np.linalg.inv(M); st=[]
            for x in list(lines)+[99.]:
                r=clip(g,aff(left_of(x),I)); f=r.area/g.area
                if f<.03: st.append(None)
                elif f>.97 and st and st[-1] is not None and st[-1].full: st.append(st[-1])
                else:
                    q=m.sheet(r if f<=.97 else g,PAPER,d=top+.003,ppu=360,wob=0,th=.012,trans=.22,gcon=.34,bevel=.8,flags=CAST|PUPPET,seed=len(s.B)*7+3); q.full=f>.97; q.visible=False; st.append(q)
                    if n in s.pen: inked(q,360,s.pen[n],'#b7a684')
            s.B.append((col,st))
        for k in n.kids:
            if k.visible and k not in skip and k not in soft: s._copy(k,m,M@ST._rot(k.x,k.z,k.d,k.rot,k.yaw,k.pitch,k.sx,k.sz),lines,skip,soft)
    def turn(s,k):
        for col,st in s.B:
            q=st[min(k,len(st)-1)] if k>=0 else None
            for x in st:
                if x is not None: x.visible=x is q
            for e in col: e.visible=q is None or not q.full
    def way(s,t0,keys,gap,ph,amp=1.,shrink=.9):
        """keys: (time, x, z, turned by) - where the wind has carried it"""
        K=[(t0,s.p0[0],s.p0[1],0.)]+keys; T=[k[0] for k in K]; s.f=[PchipInterpolator(T,[k[i] for k in K]) for i in (1,2,3)]; s.t0,s.t1,s.gap,s.ph,s.amp,s.shrink=t0,T[-1],gap,ph,amp,shrink; return s
    def fly(s,p,lean=0.,foot=0.):
        """lean: degrees the whole figure leans in the wind before it lets go"""
        t=clamp(p,s.t0,s.t1); a=math.radians(lean); dx,dz=s.p0[0]-foot,s.p0[1]; f=1-smooth((p-s.t0)/.5); s.o.x=float(s.f[0](t))+f*(dx*(math.cos(a)-1)-dz*math.sin(a)); s.o.z=float(s.f[1](t))+f*(dx*math.sin(a)+dz*(math.cos(a)-1)); s.o.d=s.p0[2]+s.gap*smooth((p-s.t0)/.25); s.o.rot=s.r0+lean+float(s.f[2](t)); a=smooth((p-s.t0)/.4)*s.amp; k=p-s.t0; s.o.yaw=30*a*math.sin(k*6+s.ph); s.o.pitch=22*a*math.sin(k*5+s.ph*1.7); s.o.sx=s.o.sz=1+(s.shrink-1)*smooth((p-s.t0)/.8)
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
    d=1.35; HX,WX=-1.42,-2.55; m=Husband(S,x=HX,d=d); m.hatz(1); w=Wife(S,x=WX,d=d+.12)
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
    tr=Node(None); tr.kids=list(m.legs); up_,lo_=m.armR['up'],m.armL['up']; m.sideh.visible=False
    pen={m.hip:lambda line,dot:(line([(.012,1.0),(.016,.8),(.012,.46)],.006,taper=False),line([(-.115,1.2),(-.075,.98),(.012,1.06)],.006),line([(.115,1.2),(.095,.98),(.012,1.06)],.006),line([(-.19,.74),(-.09,.74)],.006,taper=False),line([(.13,.74),(.21,.74)],.006,taper=False),[dot(.06,z,.010) for z in (.90,.80,.66)]),m.hat:lambda line,dot:(line([(-.17,.05),(0,.044),(.17,.05)],.006,taper=False),line([(-.176,.004),(0,-.004),(.176,.004)],.006,taper=False)),m.legs[0]:lambda line,dot:line([(0,.0),(0,-.5)],.005,taper=False),m.legs[1]:lambda line,dot:line([(0,.0),(0,-.5)],.005,taper=False)}
    for n,Mn,piv,skip,soft in ((m.hat,M[id(m.hat)],(0,.06),(),()),(m.head,M[id(m.head)],(0,.215),(m.hat,),(m.feat,)),(m.hip,M[id(m.hip)],(0,.90),(m.neck,m.scarfn),()),(tr,M[id(m.root)],(0,.38),(),())): Z.append(Piece(S,n,Mn,piv,STEP,skip,soft,pen))
    m.sideh.visible=True; U=[4.67,4.71,4.80,4.88]     # hat, head, coat with its sleeves, trousers let go. They rise, linger at the moon (hat over a circle: the letter she will learn last) and are gone
    Z[0].way(U[0],[(4.92,-1.42,1.90,-3),(5.17,-.92,2.36,-10),(5.42,.45,2.78,-12),(5.62,1.38,2.915,-3),(5.79,1.55,2.94,-1),(5.96,2.15,3.22,-18),(6.17,3.6,3.75,-40)],.24,.3,.35,.88)
    Z[1].way(U[1],[(4.96,-1.41,1.62,3),(5.21,-.90,2.05,-6),(5.44,.45,2.47,-12),(5.63,1.40,2.65,-4),(5.80,1.55,2.68,-2),(5.98,2.10,2.88,-16),(6.17,3.6,3.35,-40)],.16,.9,.35,.88)
    Z[2].way(U[2],[(5.05,-1.28,1.08,2),(5.30,-.72,1.58,-10),(5.54,.35,1.98,-26),(5.74,1.02,2.10,-22),(5.92,1.45,2.28,-30),(6.06,2.3,2.60,-46),(6.20,3.7,3.0,-60)],.14,.9,.8,.88)
    Z[3].way(U[3],[(5.13,-1.34,.50,2),(5.38,-.88,1.00,-14),(5.62,-.05,1.42,-36),(5.82,.60,1.58,-34),(5.96,1.15,1.85,-46),(6.08,2.1,2.25,-62),(6.22,3.7,2.75,-80)],-.06,2.2,.8,.88)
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
    KP=[(5.33,P0,TW[0]),(5.50,P1,TW[1]),(5.72,P2,TW[2]),(5.92,P3,TW[3]),(6.12,P4,TW[4])]
    lv=Leaves(S,12,lambda t:.40*t+5.6*smooth((t-4.0)/2.3),lambda t:ramp(t,4.1,4.7)*(1-.8*ramp(t,5.4,6.3)),seed=3,r=(.09,.15),calm=lambda t:smooth((t-5.0)/1.3))
    def up(t):
        p=twos(t); sh.set(p); lv.set(p); wind=.25+ramp(p,4.0,4.5)*(1-.75*ramp(p,5.3,6.3)); go=p>=GU-1e-6
        for i,(n,x,z,rot,_) in enumerate(sh.L):
            if i<3 and p>GU: a=blown(n,p-GU-.09*(2-i),4.0,1.1,i*1.7,-80); n.x,n.z,n.rot,n.yaw,n.pitch=x+a[0],z+a[1],rot+a[2],a[3],a[4]; n.visible=n.x<4
        if not go: him(p)
        m.root.visible=not go; lean=-4*ramp(p,GU+.1,4.75); k=int(round((p-GU)*12))
        for i,q in enumerate(Z):
            q.o.visible=go and p<q.t1
            if go: q.turn(k); q.fly(p,lean+1.0*math.sin(p*31+i)*ramp(p,GU+.2,4.8),HX)
        if go: f=ramp(p,U[2],U[2]+.3); a1,a2=Z[2].J[id(up_)],Z[2].J[id(lo_)]; a1.rot=up_.rot+f*(-16+20*math.sin((p-U[2])*10)); a2.rot=lo_.rot-f*(34+14*math.sin(p*8)); l1,l2=(Z[3].J[id(q)] for q in m.legs); f=ramp(p,U[3],U[3]+.3); l1.rot=-f*(9+7*math.sin(p*9)); l2.rot=f*(12+7*math.sin(p*9+1))
        for q,x,z,a0,r,v,h,ph,dd in SC:
            a=p-a0; q.visible=0<=a<1.6
            if q.visible: b=blown(q,a,v,h,ph,-300); q.x,q.z,q.rot,q.yaw,q.pitch=x+b[0],z+b[1],ph*57+b[2],b[3],b[4]; q.d=dd; q.sx=q.sz=r*1.2*min(1,.4+a*5)
        # the scarf stays, still round his neck; then it lets go and sinks
        ln=1-ramp(p,U[2],U[2]+.3); fx=sx-ln*math.sin(math.radians(lean))*1.25; loose=p>=KP[0][0]-1e-6; worn.visible=go and not loose; worn.d=d+.03+.22*ramp(p,U[2],U[2]+.2); worn.x,worn.z,worn.rot=fx+.03*ramp(p,U[2],5.28),sz+.05*ramp(p,U[2],5.28),lean*ln+3*math.sin(p*7)*ramp(p,U[2],5.25); scarf.n.visible=loose
        if loose:
            pts=kf(p,*[(a,tuple(x for q in P for x in q)) for a,P,_ in KP]); tw=kf(p,*[(a,tuple(b)) for a,_,b in KP]); scarf.set(np.array(pts).reshape(-1,2),tw,.13-.012*ramp(p,5.88,6.12)); scarf.n.x=sx+kf(p,(5.33,.03),(5.55,.25),(5.82,.20),(6.12,.18)); scarf.n.z=(sz+.05)*(1-inn((p-5.33)/.59,1.5)) if p<5.92 else 0.; scarf.n.rot=kf(p,(5.33,0.),(5.55,-9.),(5.77,7.),(5.92,0.))
        # she
        wx=WX-.25+.25*out(clamp(p/.30),1.6); w.root.x=wx; stand(w)
        if p<.30: walk(w,p,wx-WX+.5,step=.26)
        gz=kf(p,(3.4,(.8,.6)),(3.75,(.9,.6)),(3.9,(.8,.3)),(5.0,(.8,.4)),(5.4,(.9,1.)),(5.75,(.9,.9)),(6.05,(.7,-.9))); act(w,p,turn=.45+.25*ramp(p,4.3,4.6),look=gz,eyes='wide' if p>GU+.05 else 'open',mouth_='o' if GU+.1<p<5.75 else 'shut',brow=.5*ramp(p,GU,GU+.2),seed=2,blink=p<5.7); breathe(w,p); w.neck.rot=kf(p,(4.9,0.),(5.4,5.),(5.75,5.),(6.1,-4.)); w.hip.rot-=2.5*ramp(p,4.4,4.8)
        k=over(ramp(p,4.55,4.90,lambda x:x)) if p>4.55 else 0; w.front(w.armR,k>0); w.bend(w.armR,16+72*k,-70+88*k,0) if k>0 else None
        for i,g in enumerate(L): u=p-(T+[99])[i]; lamp_up(g,u); swing(g,(2+6*wind)*math.sin(p*4.2+i*.8)*wind*.5+(4*math.sin(u*8)*math.exp(-u*2.2) if u>0 else 0))
        for i,g in enumerate(L): on=[p>=x for x in T]+[False]; paper(g,0. if on[i] else .30*sum(on))
        pool.power=3.4*ramp(p,5.2,6.0); warm.power=.55+.55*sum(ramp(p,x,x+.1) for x in T)
        z=smoother(t/4.0); y=smoother((t-4.4)/1.85); k=smoother((t-5.1)/1.25); look(S,-.42,1.50+.05*y,10.6-.35*z+1.4*y,-.42-.03*y,1.62-.33*k,.6,fov=33.5,ap=.045,focus=9.25-.35*z+1.4*y)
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
@shot('s3b',exp=1.12)
def s3b(c):
    S,R=lane3(c,moon=None,hide=('rice','soup','tofu','salon')); T=c.syl('n7'); OFF=[T[7],T[10],T[11],-9.]; L=R['signs']['행복약국'].L; R['signs']['행복약국'].set(0,0)
    w=Wife(S,x=0,d=1.35,ppu=640); sc=bundle(w); w.armL['up'].d,w.armR['up'].d=.125,.150
    key=[S.light(Light(g.hang.x*1.15,1.95,2.55,0.,'#ffb566',r=.22,range=3.2,facing=(0,-.55,-1),wide=.3)) for g in L[:3]]; mo=S.light(Light(-1.9,2.5,4.6,0.,'#a9c2ff',r=.7,range=9))
    glow=[(q,q.glow) for q in R['pharm'].sheets if q.name[:1] in 'dw' and q.name[1:].isdigit()]; inn_=[(l,l.power) for l in R['pharm'].lights]
    def up(t):
        p=twos(t); lv=[lamp_down(p-x) for x in OFF]; s_=sum(lv[:3])/3
        for i,g in enumerate(L): g.set(lv[i]*1.0); paper(g,.55*(1-lv[i])*(1 if s_>.2 else .45)); swing(g,1.1*math.sin(p*1.6+i*.9))
        for l,k in zip(key,lv): l.power=1.55*k
        mo.power=4.5+5.5*(1-s_)
        for q,g in glow: q.glow=g*(.25+.75*s_)
        for l,g in inn_: l.power=g*(.2+.8*s_)
        act(w,p,look=(0,-1),eyes='sad',seed=4); w.reach(w.armL,.02,.505,-10); w.reach(w.armR,-.03,.455,10); breathe(w,p,.006)
        z=smoother(t/c.dur); look(S,0,1.18,7.0-.45*z,0,1.19,1.35,fov=30,ap=.05); c.grade=dict(exp=1.12+.25*(1-s_))
    return up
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
            rx,rz={'a':(.040,.040),'e':(.046,.022),'o':(.026,.032),'i':(.040,.013),'u':(.020,.020)}.get(m,(.03,.03)); rx*=w; s.S(F,clip(ell(mx,mz-.002,rx,rz),disc),'#7a2620',d=.004,th=.002,wob=0)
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
@shot('s3c',exp=1.12)
def s3c(c):
    """same place as s1a and s3a, early winter. HX = where he always stood: only moonlight stands there now, like a theatre lamp on an actor who does not come"""
    HX,WX,d=-1.42,-2.55,1.35; S=c.S; night(S,fill=.20); sky(S,stops=((0,'#6f86cf'),(.26,'#4157ae'),(.60,'#1f2f78'),(1,'#101a4e')),moon=(1.55,2.70,.26),stars=46); ground(S,'#5d6076'); R=street(S,glow=.0)
    for n,s in R['signs'].items(): s.set(0,0)
    for g in R['signs']['행복약국'].L: paper(g,.35)
    T=[.16,.50,.84,1.18,1.50]; tr=Tread(T,WX,step=.31); w=Wif(S,x=WX,d=d+.12); sl=slip(w,w.armR['hand'],w=.17,h=.20); sl.z=-.125; sl.rot=180
    for i,a in enumerate(T): c.snd('step_rubber',a,(.75,.75,.7,.65,.5)[i],-.62+.06*i,'alone; the last one brings her feet together, then silence' if i==4 else 'her steps, slow, alone')
    S.light(Light(HX+.62,5.2,1.75,95.,'#b4c9ff',r=.10,range=8,facing=(-.62,-5.2,-.40),wide=-.9880)); S.light(Light(-4.4,2.6,5.6,9.,'#a9c2ff',r=.7,range=9)); face_light(S,WX+.9,1.25,3.7,.9,color='#d5deff',r=.5,range=3.2)
    br=bare(S,1.72,2.33,6.2,s=.52,r=.17); pf=[Puff(S,2.55,WX+.24,.87,d+.35,seed=0),Puff(S,3.85,WX+.24,.87,d+.35,seed=1)]; lf=Rock(S,2.30,3.45,-.55,3.6,HX+.06,d+.02); onground(S,((-3.3,2.2,20,.09,1),(-.35,1.9,130,.08,2),(.9,.8,40,.08,0),(2.1,1.6,75,.09,1),(-2.0,2.6,200,.08,0)))
    def up(t):
        p=twos(t); tr.set(w,p)
        a=ramp(p,1.62,1.80); b=ramp(p,2.08,2.30); e=ramp(p,3.40,3.75); nod(w,kf(p,(.6,-.2),(.9,-.9),(1.62,-1.),(1.80,.85),(2.08,.85),(2.30,.25),(3.40,.25),(3.75,-.55))); act(w,p,turn=.35+.45*a+.55*b,look=(.3,-1.) if p<1.62 else (.9,1.2) if p<2.08 else (1.1,.4) if p<3.42 else (1.,-.9),seed=4,brow=.2+.5*a+.2*b-.6*e,blink=p<1.5 or p>2.5); w.neck.rot=3-8*a+4*b-1*e; breathe(w,p,.006)
        q=ramp(p,2.30,2.75); hand_to(w,w.armR,.115,.560-.07*q,172-14*q,.085); hand_to(w,w.armL,-.06,.51-.05*q,112,.02)
        for x in pf: x.set(p)
        lf.set(p); br.P[0].rot=1.6*math.sin(p*1.7)
        z=smoother(t/c.dur); look(S,-.45,2.05,12.6+.55*z,-.45,1.32,.6,fov=33.5,ap=.045,focus=11.2+.55*z)
    return up
