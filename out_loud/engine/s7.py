"""the end of scene 6 - a hat is lifted, the title, the last card"""
from film import *; from street import *; from sets import *
def glyphs(text,size,font='jua-400',track=0.):
    """cut-paper letters of one line, set like type: [(char, polygon around its own centre, x, z)] and the width of the line (starts at x=0, z=0 is the middle of a tall letter)"""
    from fontTools.pens.boundsPen import BoundsPen
    f,gs,cm,upm=_tt(font); k=size/upm; mid=None; o=[]; x=0.; bp=BoundsPen(gs); gs[cm[ord('행')]].draw(bp); mid=(bp.bounds[1]+bp.bounds[3])/2
    for ch in text:
        g=gs[cm[ord(ch)]]
        if ch!=' ': bp=BoundsPen(gs); g.draw(bp); a,b,c_,d=bp.bounds; o.append((ch,affinity.scale(letter(ch,font),size,size,origin=(0,0)),x+(a+c_)/2*k,((b+d)/2-mid)*k))
        x+=g.width*k+track
    return o,x-track
from film import _tt
def snowcap(n,x0,x1,z,h=.12,d=.0,seed=0,drop=.05):
    r=np.random.default_rng(seed); xs=np.linspace(x0,x1,max(5,int((x1-x0)/(h*1.1)))); up=[(x,z+h*r.uniform(.72,1.12)*(math.sin(math.pi*clamp((x-x0)/(x1-x0)*.92+.04))**.35)) for x in xs]; lo=[(x,z-drop*r.uniform(.1,1.)) for x in xs[::-1]]; return n.sheet(blob(up+lo),'#f4f6fb',d=d,th=.06,ppu=260,round=.04,bevel=1.5,gcon=.08)
# ------------------------------------------------------------------ the first lantern greets
@shot('s6g',exp=1.09,sat=1.12,warm=.09,bl=.20)
def s6g(c):
    """the place she looks up to at the end of s6f, seen from close by: the same lanterns (kit.Lanterns, 4.2 times larger), the same wall, sun and lamp light. The first syllable lifts its hat to her and its lamp burns brighter while it does"""
    from s6 import halo,hsets
    S=c.S; Q=1.52/.36; w,h=1.52,.42*Q; X0,ZC=-.42,1.60; WD=.95-.62*Q; c.spp=(20,64)      # soft flakes near the lens
    S.amb='#b4cef6'; S.ambk=.45; S.top='#dbe8ff'; S.topk=.30; S.bg='#dbe8f4'; S.fog='#e8eff7'; S.fogk=0.; S.ao=.72; S.light(Light(.78,.60,.86,.92,'#ffdda6',r=.13,sun=True)); S.light(Light(-3.5,3.0,9.,9,'#e8efff',r=2.))
    S.sheet(rrect(-7.,-4.,14.,9.,.03),'#8f9c8a',d=WD,th=.2,ppu=70,warp=.04,name='wall'); L=[]
    for i,ch in enumerate('행복약'):
        q=S.node(x=X0+.45*Q*i,z=ZC+h/2+.62,d=.95-.02*i); b=q.node(z=-h/2-.62); q.sheet(rrect(-.022,-.62,.044,3.,0),'#241812',d=-.04,ppu=420,wob=.002); f=b.sheet(rrect(-w/2,-h/2,w,h,.05),'#f2dfb2',emi=AMBER,glow=1.20,trans=.35,ppu=420,gcon=.22,glowlo=.45,lm=40)
        g=rrect(-w/2,-h/2,w,h,.05); b.sheet(cut(g.buffer(.118),g.buffer(-.012)),WOODD,d=.10,th=.12,ppu=420,wob=.006,edge='#5a3a26'); b.sheet(rrect(-w*.36,h/2+.085,w*.72,.19,.04),WOODD,d=.17,th=.14,ppu=300,edge='#5a3a26'); b.sheet(rrect(-w*.30,-h/2-.275,w*.6,.17,.04),WOODD,d=.17,th=.14,ppu=300,edge='#5a3a26')
        fr=b.light(Light(0,0,.76,.45*Q*Q,LAMP,r=1.35,facing=(0,-.25,1),wide=.45)); air=b.light(Light(0,-.35,2.6,.27*Q*Q,LAMP,r=1.5,range=15.)); au=halo(b,.62*Q,d=-.08); hsets(au,.72); L.append((q,b,f,fr,air,au)); P=sorted(polys(affinity.scale(letter(ch),1.36,1.36,origin=(0,0))),key=lambda g:-g.centroid.y)
        if i: b.sheet(union(*P),'#35220a',d=.03,th=.02,ppu=420,wob=0)
        else:
            K=lambda g:affinity.scale(g,1.36,1.36,origin=(0,0)); ring=cut(ell(-.1515,.1235,.1945,.1825),ell(-.1515,.1235,.0795,.0775)); top=union(rrect(-.374,.2285,.444,.110,.054),rrect(-.210,.290,.110,.119,.05)); rest=[g for g in P if not (g.bounds[0]<-.45 and g.centroid.y>0)]
            x0,z0=-.1515*1.36,.2285*1.36; hat=b.node(x=x0,z=z0,d=.05); hat.sheet(affinity.translate(K(top),-x0,-z0),'#35220a',d=0,th=.035,ppu=560,wob=0,round=.02,bevel=1.2); b.sheet(union(K(ring),*rest),'#35220a',d=.03,th=.02,ppu=560,wob=0)
    cam=lambda t:(-.02+.05*smoother(t/c.dur),11.0-.55*smoother(t/c.dur)); sn=Snow(S,46,(-3.4,3.4,-.2,3.9,1.5,4.2),r=(.018,.040),speed=.34,seed=8)
    for q in list(sn.P):       # no flake in front of the letter that greets
        for a in np.arange(0,c.dur+.01,.1):
            sn.set(a+4); x,D=cam(a); k=(D-.95)/(D-q[0].d)
            if abs((q[0].x-x)*k+x-X0)<w/2-.10 and abs((q[0].z-1.60)*k+1.60-ZC)<h/2-.10: sn.P.remove(q); sn.n.sheets.remove(q[0]); break
    A=.55; c.snd('cloth',A-.02,gain=.35,note='two paper strokes lift'); c.snd('tap',2.05,gain=.45,note='the hat strokes settle on the paper')
    def up(t):
        p=twos(t); q,b=L[0][:2]; k=kf(p,(0,0),(A-.17,0),(A,-.10),(A+.42,1.),(1.62,1.),(2.05,0.)); tip=kf(p,(A,0),(A+.42,1.),(1.05,.9),(1.32,1.15),(1.62,.9),(2.05,0)); hat.z=z0+.29*k; hat.rot=-13*tip+1.2*spring_(p-2.05); hat.x=x0+.05*tip; hat.d=.045+.05*max(0,k); q.rot=1.0*math.sin(p*1.2+.4)*.6+1.6*math.exp(-max(0,p-A)*2)*math.sin(max(0,p-A)*7); L[1][0].rot=.7*math.sin(p*1.1+1.6); L[2][0].rot=.6*math.sin(p*1.0+2.6)
        g=ramp(t,A-.05,A+.50)*(1-.72*ramp(t,1.75,2.55)); _,_,f,fr,air,au=L[0]; f.glow=1.20*(1+.42*g); fr.power=.45*Q*Q*(1+.3*g); air.power=.27*Q*Q*(1+2.6*g); hsets(au,.80+1.15*g)
        sn.set(t+4); x,D=cam(t); look(S,x,1.60,D,x,1.60,.9,fov=28.6,ap=.10,focus=D-.98)
    return up
def spring_(u,f=2.4,k=6.): return 0. if u<=0 else math.exp(-u*k)*math.sin(u*f*2*math.pi)
# ------------------------------------------------------------------ the title: letters fall into fresh snow; small footprints stop two steps behind "you"
def hatshape(n,s=1.,ppu=420):
    q=lambda g:affinity.scale(g,s,s,origin=(0,0)); n.sheet(q(blob([(-.175,.0,1),(-.165,.12),(-.12,.185),(-.02,.165),(.02,.165),(.12,.185),(.165,.12),(.175,.0,1)])),'#4b4348',d=0,th=.06,round=.03,bevel=1.4,ppu=ppu); n.sheet(q(rrect(-.176,.0,.352,.05,.005)),'#2b2427',d=.03,th=.02,ppu=ppu); n.sheet(q(blob([(-.36,.012),(-.2,-.028),(0,-.036),(.2,-.028),(.36,.012),(.2,.026),(0,.03),(-.2,.026)])),'#544b51',d=.06,th=.04,round=.02,bevel=1.3,ppu=ppu); return n
SPOTS=[(-2.13,.80,1.46,-6),(-.66,.70,1.42,5),(.80,.82,1.46,-4),(2.20,.70,1.42,6),(.95,-.98,1.46,4),(2.38,-.92,1.46,-5)]
def titlefield(S,prints=True,sun=1.):
    """fresh snow seen from above, low sun from the upper left"""
    S.amb='#b9cdf0'; S.ambk=.46; S.top='#dbe7ff'; S.topk=.18; S.bg='#cfdcee'; S.ao=.80; S.light(Light(-8.5,6.2,4.6,150*sun,'#ffdcaa',r=.62)); S.light(Light(5,2,7,14,'#dbe8ff',r=2.))
    foot=lambda x,z,a:move(union(blob([(-.055,-.13),(-.075,.02),(-.05,.13),(.03,.145),(.068,.04),(.05,-.11),(0,-.155)])),x,z,a-90); P=[]; n=7 if prints else 0
    for i in range(n): u=i/(n-1); x=-4.55+3.95*u; z=-1.98+.86*u+.10*math.sin(u*5); a=16+8*math.cos(u*5); s=(-1)**i; P.append(foot(x-s*.115*math.sin(math.radians(a)),z+s*.115*math.cos(math.radians(a)),a))
    if prints: P=P[:-1]; P+=[foot(-.62,-1.02,6),foot(-.62,-1.27,4)]
    g=box(-6.5,-3.6,6.5,3.6); S.sheet(cut(g,*P) if P else g,'#f3f6fc',d=0,ppu=150,th=.05,wob=.006,round=.03,bevel=1.5,gcon=.10,gbump=.9,name='snow'); S.sheet(None,'#c3d2ea',rect=(-6.5,-3.6,6.5,3.6),d=-.055,gcon=.12,name='snow2')
def solid(g,w=.030):
    """when the border of a letter grows, only a slit is left of a narrow ring: close it"""
    return union(*[Polygon(p.exterior,[h for h in p.interiors if not Polygon(h).buffer(-w).is_empty]) for p in polys(g)])
def title(S,size=1.,spots=SPOTS):
    L=[]
    for i,(ch,(x,z,s,r)) in enumerate(zip('시끄러운당신',spots)):
        n=S.node(x=x,z=z,rot=r); g=affinity.scale(letter(ch),s,s,origin=(0,0)); n.sheet(solid(g.buffer(s*.050,quad_segs=8)),'#fff4e2',d=.05,th=.05,ppu=330,wob=0,round=.02); n.sheet(g,PERSIMMON,d=.13,th=.10,ppu=330,wob=0,round=.03,bevel=1.5,gcon=.22,emi=PERSIMMON,glow=.10,glowlo=1.); L.append((n,x,z,r))
    return L
def outloud(S,x=-2.50,z=-.86,size=.52,color='#7f9cc9'):
    """two small words written into the snow with a finger"""
    q=S.sheet(None,'#f3f6fc',rect=(-1.25,-.38,1.25,.38),x=x,z=z,rot=4,d=.004,th=0,flags=NOSHADOW,name='ol',gcon=.10); m=glyph.text((1500,456),'Out Loud','gaegu-700',size*600,1.); q.color=lin(color); return q,m
@shot('s6h',exp=1.16,sat=1.10)
def s6h(c):
    S=c.S; titlefield(S); L=title(S); T=c.syl('w8'); q,m=outloud(S,color='#35588a'); m=cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7))); H=S.node(d=.32); hatshape(H,1.72); xs=np.linspace(0,1,m.shape[1])[None]; land=T[5]+.62
    for i,t in enumerate(T): c.snd('pop',t,gain=1.1,pan=(-.4,-.15,.15,.4,.15,.4)[i],note='a big paper letter falls into the snow')
    c.snd('step_snow',T[3],gain=.5); c.snd('cloth',land,gain=.6,note='a hat lands softly'); c.snd('step_snow',land,gain=.4)
    puffs=[]
    for i,(n,x,z,r) in enumerate(L):
        for j in range(8): k=S.node(d=.3); rr=rnd('pf',i,j); k.sheet(ell(0,0,rr.uniform(.016,.040)),'#ffffff',th=0,wob=0,grain=-1,flags=0,ppu=200); puffs.append((k,x,z,T[i],2*math.pi*j/8+rr.uniform(-.3,.3),rr.uniform(.7,1.15)))
    def up(t):
        p=twos(t)
        for i,(n,x,z,r) in enumerate(L):
            u=p-T[i]+.085; n.visible=u>=0; f=clamp(u/.17); n.d=2.6*(1-f)**1.4; sq=spring_(u-.17,3.2,9)*.16; n.sx=1+sq; n.sz=1-sq*.8; n.rot=r+(1-f)*26*(-1)**i+2*spring_(u-.17,3,8); n.x=x; n.z=z+.35*(1-f)
        for k,x,z,a,g,v in puffs: u=p-a-.085; k.visible=0<u<.42; e=out(u/.42,2); k.x=x+math.cos(g)*(.52+.42*e*v); k.z=z+math.sin(g)*(.50+.36*e*v); k.sx=k.sz=max(.05,1-e*.75); k.d=.10+.25*math.sin(math.pi*clamp(u/.42))
        u=p-land+.62; H.visible=u>=0; f=clamp(u/.62); e=1-(1-f)**1.6; H.x=1.02+.55*(1-e)*math.cos(f*4.2); H.z=-.27+2.1*(1-e); H.d=.34+2.2*(1-e); H.rot=13+34*(1-e)*math.sin(f*7.5+.6)+3*spring_(p-land,2.6,6); L[4][0].sz*=1-.05*math.exp(-max(0,p-land)*7)*(p>=land)
        w=clamp((p-land+.30)/.50); q.visible=w>0; 
        if w>0: q.alpha=mask_tex(m*np.clip((w*1.10-xs)/.04,0,1))
        z=smoother(t/c.dur); look(S,.10,-.10,11.6-.6*z,.10,-.10,0,fov=39.5,ap=.0)
    return up
# ------------------------------------------------------------------ the last card: she reads it to us, and every word she says turns into her voice
CARD=(('이 영상은',.0),('생성형 AI 기반으로',.0),('만들어졌습니다',.0))
SMALL=('모든 그림은','AI가 쓴 코드로 그렸습니다')
def place(n,x=0.,z=0.,d=0.):
    """where a point of a joint stands on the stage: (x,z,d)"""
    from stage import _rot
    v=np.array([x,z,d,1.])
    while n is not None: v=_rot(n.x,n.z,n.d,n.rot,n.yaw,n.pitch,n.sx,n.sz)@v; n=n.parent
    return v[:3]
class Pointer:
    """a wooden pointer that lies in her closed hand: palm behind it, four fingers and the thumb around it. It keeps its length and leans towards the card, so that its tip really touches the paper"""
    L=1.47
    def __init__(s,S,p,arm,k=1.30):
        s.arm=arm; arm['hand'].visible=False; s.f=S.node(sx=k,sz=k); s.n=S.node(); P=lambda n,g,col,d,**kw:p.S(n,g,col,d=d,wob=0,**{'ppu':700,**kw})
        P(s.n,stroke([(0,-.20),(0,.5),(0,s.L)],[.036,.030,.018]),'#8a5a34',0,ppu=420,th=.003,edge='#6b4224'); s.tip=S.node(); P(s.tip,ell(0,0,.036),PERSIMMON,0,ppu=420,th=.03,edge='#b8481c')
        P(s.f,ell(-.004,0,.054,.068),mix(SKIN,SKIN2,.6),-.022,th=.02)
        for i,z in enumerate((.046,.016,-.014,-.042)): P(s.f,stroke([(-.040,z-.006),(-.004,z+.004),(.040-.004*i,z-.002)],[.032,.036,.033]),mix(SKIN,SKIN2,.12*i),.022+.003*i,th=.012,bevel=1.2,round=.010)
        P(s.f,stroke([(-.048,-.022),(-.034,.040),(-.012,.078)],[.036,.036,.030]),SKIN,.042,th=.012,bevel=1.2,round=.010)
    def aim(s,x,z,back=0.):
        """tip on the card at (x,z); back: how far it is lifted off the paper"""
        a=place(s.arm['hand'],0,-.046); v=np.array([x-a[0],z-a[1]]); r=min(math.hypot(*v),s.L-.01); dep=min(math.sqrt(s.L**2-r*r),a[2]-.13)-back; k=math.sqrt(r*r+dep*dep); v=v/math.hypot(*v)*r/k
        s.n.x,s.n.z,s.n.d=a[0],a[1],a[2]+.03; s.n.rot=math.degrees(-math.asin(v[0])); s.n.pitch=math.degrees(math.atan2(-dep/k,v[1])); s.n.sz=k/s.L; s.tip.x,s.tip.z,s.tip.d=a[0]+v[0]*k,a[1]+v[1]*k,a[2]+.045-dep; s.f.x,s.f.z,s.f.d=a[0],a[1],a[2]+.03; s.f.rot=math.degrees(math.atan2(-v[0],v[1]))
@shot('s6i',exp=1.04)
def s6i(c):
    S=c.S; S.amb='#ffe6c4'; S.ambk=.42; S.top='#fff0d8'; S.topk=.16; S.bg='#e9d3a8'; S.ao=.78; S.light(Light(-3.6,4.6,4.8,40,'#ffe0b0',r=.8)); S.light(Light(3.8,2.2,6.6,10,'#ffeed8',r=1.8))
    S.sheet(None,'#f0dcb4',rect=(-6,-2,6,5),d=0,ppu=100,gcon=.22,name='card'); S.sheet(blob([(-6,-1,1),(-6,.10),(-3,.13),(-1,.07),(2,.12),(6,.06),(6,-1,1)]),'#d9b98a',d=.42,ppu=120,gcon=.2); g=ground(S,'#dcbc8e')
    WX=-2.50; w=Wife(S,x=WX,d=1.05,ppu=440); w.scarfn.visible=True; w.root.sx=w.root.sz=1.16; face_light(S,WX+.4,1.7,3.6,2.0,'#ffe2ba')
    T=c.syl('w9'); e=c.end('w9'); size=.475; Z=(2.78,2.21,1.64); K=[]; k=0; idx=[0,1,2,3, 4,5,6,7,9,11,12,13,14, 15,16,17,18,19,20,21]; X0=-1.28; DARK,HOT=lin('#2a1c1a'),lin('#e2571d')
    for (txt,_),z in zip(CARD,Z):
        G_,W=glyphs(txt,size,track=.012)
        for ch,g_,x,dz in G_: n=S.node(x=X0+x,z=z+dz,d=.07); a=n.sheet(g_,'#2a1c1a',d=0,th=.035,ppu=520,wob=0,round=.012,bevel=1.2,emi=PERSIMMON,glow=0.,glowlo=1.); K.append((n,a,X0+x,z+dz,T[idx[k]])); k+=1
    # the small sentence: dark ink, over it the same words in orange, which run through it when she taps it
    TS=T[21]+.18; ZS=(1.04,.615); M=[]; R=420; RW,RH=4.1,.42
    for i,(txt,z) in enumerate(zip(SMALL,ZS)):
        m=glyph.text((int(RW*R),int(RH*R)),txt,'gowun-batang-700',.304*R,1.,x=.06*R,y=RH*R/2,align='l'); m=np.clip(cv2.GaussianBlur(m,(0,0),1.6)*1.7,0,1); q=[S.sheet(None,col,rect=(0,-RH/2,RW,RH/2),x=X0-.075,z=z,d=d,th=0,flags=NOSHADOW,gcon=.06,name='small%d'%i) for col,d in (('#3a2620',.010),('#d64c14',.020))]; q[0].alpha=mask_tex(m); q[1].visible=False; M.append((q,m,np.linspace(0,1,m.shape[1])[None],z,(TS,TS+.10)[i],(.13,.24)[i]))
    pt=Pointer(S,w,w.armR); taps=(T[0]-.04,T[4]-.05,T[15]-.05,TS); [c.snd('tap',a,gain=g_,pan=-.2,note='the pointer taps the card') for a,g_ in zip(taps,(.5,.5,.5,.6))]
    for i in range(0,len(K)): c.snd('fold',K[i][4],gain=.45,pan=clamp(K[i][2]/3,-.6,.6),note='a letter hops and takes her colour')
    sn=Snow(S,44,(-4,4,0,4.4,1.4,3.6),r=(.014,.026),speed=.26,seed=21); ROW=[(-1.43,Z[0]-.16),(-1.43,Z[1]-.04),(-1.43,Z[2]-.02),(-1.42,ZS[0]-.02)]; HND=[(.52,1.40),(.48,1.04),(.42,.63),(.29,.385)]; STEP=[(0.,),(-.03,),(-.08,),(-.18,)]      # the hand is always 1.05 beside the tip: the stick keeps its length
    for q in list(sn.P):       # no flake crosses the sentence or her face
        for a in np.arange(0,c.dur+.01,.1):
            sn.set(a+9); k_=13./(13.3-q[0].d)
            X_,Z_=(q[0].x+.04)*k_-.04,(q[0].z-1.66)*k_+1.66
            if X0-.15<X_<2.55 and .30<Z_<3.10 or -3.05<X_<-1.8 and Z_<1.85: sn.P.remove(q); sn.n.sheets.remove(q[0]); break
    def up(t):
        p=twos(t)
        for n,a,x,z,at in K:       # a hop, a glance to the side (never edge-on) and the colour of her voice: the sentence stays whole in every picture
            f=clamp((p-at+.03)/.27); b=math.sin(math.pi*f); n.yaw=-32*b*(1-.35*f); n.z=z+.065*b; n.d=.07+.10*b; n.sx=n.sz=1+.09*b; h=clamp((p-at+.03)/.17); a.color=tuple(u+(v-u)*h for u,v in zip(DARK,HOT)); a.glow=.02*h
        for q,m,xs,z,a,d in M:
            f=clamp((p-a+.03)/d); q[1].visible=f>0; b=.022*math.sin(math.pi*clamp((p-a+.03)/(d+.08))); q[0].z=q[1].z=z+b
            if f>0 and getattr(q[1],'_f',None)!=f: q[1]._f=f; q[1].alpha=mask_tex(m*np.clip((f*1.12-xs)/.06,0,1)); q[0].alpha=mask_tex(m*np.clip(1-(f*1.12-xs-.01)/.05,0,1))
        keys=lambda V:[(0,V[0])]+[k_ for i in (1,2,3) for k_ in ((taps[i]-.17,V[i-1]),(taps[i]-.01,V[i]))]
        tx,tz=kf(p,*keys(ROW)); wx,wz=kf(p,*keys(HND)); sx,=kf(p,*keys(STEP)); w.root.x=WX+.08+sx; w.root.z=.022*sum(math.sin(math.pi*clamp((p-a+.17)/.16)) for a in taps[1:]); lift=sum(.30*math.sin(math.pi*clamp((p-a+.20)/.20)) for a in taps)
        rd=ramp(p,T[0]-.1,T[0]+.15)*(1-ramp(p,e-.12,e+.10)); w.neck.rot=kf(p,(0,-6),(T[4]-.1,-6),(T[4]+.1,-4),(T[15],-2),(TS-.15,-1),(TS+.02,2.),(e+.28,2.),(e+.48,-1.5)); w.hip.rot=-1.2*math.sin(p*3.1)*rd; w.hip.z=.015*abs(math.sin(p*5.2))*rd; ln=sum(p>=a-.10 for a in taps[1:]); us=ramp(p,e+.28,e+.46)
        act(w,p,eyes='smile' if p>e+.36 else 'open',mouth_=mouth('w9',p-c.at('w9'),rest='smile') if T[0]-.1<p<e else 'smile',look=(.9,.55-.35*ln) if p<e+.30 else (0,0),turn=.62*(1-us),brow=.2+.1*us,seed=9); breathe(w,p,.003)
        w.bend(w.armL,-16,70,0); w.armL['up'].d=-.03; w.front(w.armR); w.reach(w.armR,wx,wz,h=0,elbow=-1); pt.aim(tx,tz,lift); sn.set(t+9)
        z=smoother(t/c.dur); look(S,-.04,1.66,13.4-.4*z,-.04,1.66,.3,fov=28.4,ap=.02,focus=12.6-.4*z); c.fade=1-smooth((t-c.dur+.42)/.40)*.985
    return up
