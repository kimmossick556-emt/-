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
@shot('s6g',exp=1.02)
def s6g(c):
    S=c.S; morning(S); S.light(Light(-1.0,3.2,5.0,9,'#fff0d8',r=1.0)); tiles(S.node(z=3.02,d=.55),-4.2,4.2,0,rows=3,r=.23,rise=.17,color='#4a5872',d=0,seed=4,snow=.20); S.sheet(None,'#6b4a35',rect=(-5,2.62,5,2.86),d=.30,ppu=100,th=.10)
    L=[]
    for i,(ch,x) in enumerate((('행',-.35),('복',1.72),('약',3.79))):
        q=S.node(x=x,z=2.66,d=.95-.02*i); w,h=1.52,1.72; q.sheet(rrect(-.018,-.36,.036,.42,0),'#241812',d=-.03,ppu=160); b=q.node(z=-.30-h/2); f=b.sheet(rrect(-w/2,-h/2,w,h,.05),'#f2dfb2',emi=AMBER,glow=.92,trans=.35,ppu=420,gcon=.20,glowlo=.5,lm=40); b.sheet(cut(rrect(-w/2-.10,-h/2-.10,w+.20,h+.20,.06),rrect(-w/2+.012,-h/2+.012,w-.024,h-.024,.04)),WOODD,d=.05,th=.10,ppu=420,wob=.006); b.sheet(rrect(-w*.36,h/2+.10,w*.72,.15,.03),WOODD,d=.07,th=.12,ppu=300); b.sheet(rrect(-w*.30,-h/2-.23,w*.6,.13,.03),WOODD,d=.07,th=.12,ppu=300); snowcap(b,-w*.40,w*.40,h/2+.235,.13,.10,i,.03); snowcap(b,-w/2-.10,-w*.37,h/2+.09,.07,.11,i+5,.02); snowcap(b,w*.37,w/2+.10,h/2+.09,.07,.11,i+9,.02)
        b.light(Light(0,-.1,.55,2.6,LAMP,r=.5,facing=(0,-.25,1),wide=.45)); L.append((q,b)); P=sorted(polys(affinity.scale(letter(ch),1.36,1.36,origin=(0,0))),key=lambda g:-g.centroid.y); 
        if i: b.sheet(union(*P),'#1b1210',d=.03,th=.02,ppu=420,wob=0)
        else:
            K=lambda g:affinity.scale(g,1.36,1.36,origin=(0,0)); ring=cut(ell(-.1515,.1235,.1945,.1825),ell(-.1515,.1235,.0795,.0775)); top=union(rrect(-.374,.2285,.444,.110,.054),rrect(-.210,.290,.110,.119,.05)); rest=[g for g in P if not (g.bounds[0]<-.45 and g.centroid.y>0)]
            x0,z0=-.1515*1.36,.2285*1.36; hat=b.node(x=x0,z=z0,d=.05); hat.sheet(affinity.translate(K(top),-x0,-z0),'#1b1210',d=0,th=.035,ppu=560,wob=0,round=.02,bevel=1.2); b.sheet(union(K(ring),*rest),'#1b1210',d=.03,th=.02,ppu=560,wob=0)
    br=S.node(x=-3.3,z=3.0,d=3.1,rot=-8); br.sheet(stroke([(-.6,.35),(.2,.05),(.9,.02),(1.5,-.25)],[.10,.08,.055,.02]),'#3a2a2a',ppu=200); br.sheet(stroke([(-.6,.41),(.2,.11),(.9,.075),(1.35,-.12)],[.05,.05,.04,.015]),'#f4f6fb',d=.02,ppu=200,round=.02); [persimmon(br,x,z,.05,r=.13) for x,z in ((.55,-.22),(1.18,-.36))]
    sn=Snow(S,34,(-3,3,.2,3.6,1.2,3.6),r=(.018,.036),speed=.30,seed=8); puff=[S.node(d=1.32) for _ in range(9)]; [n.sheet(ell(0,0,.018+.007*(i%3)),'#ffffff',th=0,wob=0,grain=-1,flags=0,ppu=300) for i,n in enumerate(puff)]
    A=.55; c.snd('cloth',A-.02,gain=.35,note='two paper strokes lift'); c.snd('tap',2.05,gain=.45,note='the hat strokes settle on the paper')
    def up(t):
        p=twos(t); q,b=L[0]; k=kf(p,(0,0),(A-.17,0),(A,-.10),(A+.42,1.),(1.62,1.),(2.05,0.)); tip=kf(p,(A,0),(A+.42,1.),(1.05,.9),(1.32,1.15),(1.62,.9),(2.05,0)); hat.z=z0+.29*k; hat.rot=-13*tip+1.2*spring_(p-2.05); hat.x=x0+.05*tip; hat.d=.045+.05*max(0,k); q.rot=1.0*math.sin(p*1.2+.4)*.6+1.6*math.exp(-max(0,p-A)*2)*math.sin(max(0,p-A)*7); L[1][0].rot=.7*math.sin(p*1.1+1.6); L[2][0].rot=.6*math.sin(p*1.0+2.6)
        for i,n in enumerate(puff):
            u=p-A-.10; r=rnd('puff',i); n.visible=0<u<1.1; n.x=-.35+(-.55+1.1*i/8)+r.uniform(-.12,.12)*u; n.z=2.36-.18*r.random()-(.35+r.random()*.5)*u*u*1.8; n.rot=90*u
        sn.set(t+4); z=smoother(t/c.dur); look(S,-.10+.06*z,1.62,10.4-.6*z,-.06+.06*z,1.78,.9,fov=27.2,ap=.075,focus=9.4-.6*z)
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
def title(S,size=1.,spots=SPOTS):
    L=[]
    for i,(ch,(x,z,s,r)) in enumerate(zip('시끄러운당신',spots)):
        n=S.node(x=x,z=z,rot=r); g=affinity.scale(letter(ch),s,s,origin=(0,0)); n.sheet(g.buffer(s*.050,quad_segs=8),'#fff4e2',d=.05,th=.05,ppu=330,wob=0,round=.02); n.sheet(g,PERSIMMON,d=.13,th=.10,ppu=330,wob=0,round=.03,bevel=1.5,gcon=.22,emi=PERSIMMON,glow=.10,glowlo=1.); L.append((n,x,z,r))
    return L
def outloud(S,x=-2.50,z=-.86,size=.52,color='#7f9cc9'):
    """two small words written into the snow with a finger"""
    q=S.sheet(None,'#f3f6fc',rect=(-1.25,-.38,1.25,.38),x=x,z=z,rot=4,d=.004,th=0,flags=NOSHADOW,name='ol',gcon=.10); m=glyph.text((1500,456),'Out Loud','gaegu-700',size*600,1.); q.color=lin(color); return q,m
@shot('s6h',exp=1.16,sat=1.10)
def s6h(c):
    S=c.S; titlefield(S); L=title(S); T=c.syl('w8'); q,m=outloud(S); H=S.node(d=.32); hatshape(H,1.72); xs=np.linspace(0,1,m.shape[1])[None]; land=T[5]+.62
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
        w=clamp((p-land-.10)/.62); q.visible=w>0; 
        if w>0: q.alpha=mask_tex(m*np.clip((w*1.10-xs)/.04,0,1))
        z=smoother(t/c.dur); look(S,.10,-.10,11.6-.6*z,.10,-.10,0,fov=39.5,ap=.0)
    return up
# ------------------------------------------------------------------ the last card: she reads it to us, and every word she says turns into her voice
CARD=(('이 영상은',.0),('생성형 AI 기반으로',.0),('만들어졌습니다',.0))
@shot('s6i',exp=1.04)
def s6i(c):
    S=c.S; S.amb='#ffe6c4'; S.ambk=.42; S.top='#fff0d8'; S.topk=.16; S.bg='#e9d3a8'; S.ao=.78; S.light(Light(-3.6,4.6,4.8,40,'#ffe0b0',r=.8)); S.light(Light(3.8,2.2,6.6,10,'#ffeed8',r=1.8))
    S.sheet(None,'#f0dcb4',rect=(-6,-2,6,5),d=0,ppu=100,gcon=.22,name='card'); S.sheet(blob([(-6,-1,1),(-6,.10),(-3,.13),(-1,.07),(2,.12),(6,.06),(6,-1,1)]),'#d9b98a',d=.42,ppu=120,gcon=.2); g=ground(S,'#dcbc8e')
    w=Wife(S,x=-2.30,d=1.05,scarf=True,ppu=440) if False else Wife(S,x=-2.30,d=1.05,ppu=440); w.scarfn.visible=True; w.root.sx=w.root.sz=1.16; face_light(S,-1.9,1.7,3.6,2.0,'#ffe2ba')
    T=c.syl('w9'); size=.475; Z=(2.50,1.93,1.36); K=[]; k=0; idx=[0,1,2,3, 4,5,6,7,9,11,12,13,14, 15,16,17,18,19,20,21]
    for (txt,_),z in zip(CARD,Z):
        G_,W=glyphs(txt,size,track=.012); x0=-1.28
        for ch,g_,x,dz in G_: n=S.node(x=x0+x,z=z+dz,d=.07); a=n.sheet(g_,'#2a1c1a',d=0,th=.035,ppu=520,wob=0,round=.012,bevel=1.2,emi=PERSIMMON,glow=0.,glowlo=1.); K.append((n,a,x0+x,z+dz,T[idx[k]])); k+=1
    small=S.sheet(None,'#f0dcb4',rect=(-2.2,-.17,2.2,.17),x=.80,z=.80,d=.006,th=0,flags=0,name='card'); inktext(small,'모든 그림은 AI가 쓴 코드로 그렸습니다','gowun-batang-700',.215,1.,color='#4a342c',R=420,x=-.21)
    st=S.node(d=1.22); st.sheet(rrect(-.013,-.10,.026,1.12,.010),'#8a5a34',ppu=420,th=.02); st.sheet(ell(0,1.02,.026),PERSIMMON,d=.01,ppu=420,th=.02); c.snd('tap',T[0]-.05,gain=.5,pan=-.2,note='pointer taps the card'); c.snd('tap',T[4]-.05,gain=.5,pan=-.2); c.snd('tap',T[15]-.05,gain=.5,pan=-.2); e=c.end('w9')
    for i in range(0,len(K)): c.snd('fold',K[i][4],gain=.45,pan=clamp(K[i][2]/3,-.6,.6),note='a letter turns over')
    sn=Snow(S,20,(-4,4,0,4.4,1.4,3.6),r=(.014,.026),speed=.26,seed=21)
    def up(t):
        p=twos(t)
        for n,a,x,z,at in K:
            u=(p-at+.02)/.20; f=clamp(u); n.yaw=0 if f<=0 or f>=1 else (90*f*2 if f<.5 else -90+90*(f-.5)*2); on=f>=.5; a.color=lin('#e2571d' if on else '#2a1c1a'); a.glow=.02 if on else 0.; n.z=z+.10*math.sin(math.pi*clamp((p-at+.02)/.26)); n.sx=n.sz=1+.10*math.sin(math.pi*clamp((p-at+.02)/.30))
        ln=0 if p<T[4]-.12 else 1 if p<T[15]-.12 else 2; tz=kf(p,(0,Z[0]),(T[4]-.22,Z[0]),(T[4]-.04,Z[1]),(T[15]-.22,Z[1]),(T[15]-.04,Z[2]),(e+.10,Z[2]),(e+.50,.55)); dn=ramp(p,e+.10,e+.50); tapk=sum(math.exp(-abs(p-T[i]+.04)*16) for i in (0,4,15)); tx=-1.46-.06*(1-tapk)-.38*dn
        sx=w.root.sx; wx=.47-.06*dn; wz=kf(p,(0,.98),(T[4]-.22,.98),(T[4]-.04,.86),(T[15]-.22,.86),(T[15]-.04,.76),(e+.10,.76),(e+.5,.60)); w.root.x=-2.30; w.front(w.armR); w.reach(w.armR,wx,wz,h=0,elbow=1); px,pz=w.root.x+wx*sx,wz*sx; st.x,st.z=px,pz; ang=math.degrees(math.atan2(-(tx-px),tz-pz)); st.rot=ang; st.sz=max(.55,math.hypot(tx-px,tz-pz)/1.04); w.bend(w.armL,-16,70,0); w.armL['up'].d=-.03
        rd=T[0]-.1<p<e; bow=ramp(p,e+.42,e+.62)*(1-ramp(p,e+.80,e+1.02)); w.neck.rot=kf(p,(0,-6),(T[4]-.1,-6),(T[4]+.1,-4),(T[15],-2),(e,-1),(e+.4,2))-10*bow*0; w.hip.rot=-1.2*math.sin(p*3.1)*rd; w.hip.sz=1-.06*bow; w.hip.z=.03*abs(math.sin(p*5.2))*rd*.5; w.neck.z=.80-.05*bow
        act(w,p,eyes='smile' if p>e+.30 else 'open',mouth_=mouth('w9',p-c.at('w9')) if rd else 'smile',look=(.9,.55-.35*ln) if p<e+.05 else (0,0),turn=.62 if p<e+.10 else .62*(1-ramp(p,e+.10,e+.40)),brow=.2 if rd else 0,seed=9); breathe(w,p); sn.set(t+9)
        z=smoother(t/c.dur); look(S,.15,1.66,13.4-.4*z,.15,1.66,.3,fov=28.4,ap=.02,focus=12.6-.4*z); c.fade=1-smooth((t-c.dur+.40)/.36)*.985
    return up
