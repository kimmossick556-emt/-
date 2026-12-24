"""scene 5, the replay - the same sounds as in scene 1, seen from his side. Everything written can be read, and for the first time we see his eyes."""
from sets import *
# ------------------------------------------------------------------ puppets whose heads turn like a ball, so that nobody can miss where they look
def ball(x,z,R,ZC,th,nu,up=0.):
    """a point of the face seen from the front -> where it sits on the turned head, and how much it faces us (1 full, 0 edge)"""
    ro=math.sqrt(max(1e-4,R*R-(z-ZC)**2)); f=math.asin(max(-1.,min(1.,x/ro)))+th; return (ro+up)*math.sin(f),z+nu*math.cos(f),math.cos(f)
def barrel(x,b,R=.25): return R*math.sin(math.asin(max(-1.,min(1.,x/R)))+math.radians(b*23.5))
class Hub(Husband):
    """turn: 0 front, 1 as in the other scenes, 2 looks over his shoulder, 3.4 profile. nod -1 down .. 1 up. bt: the coat faces right (+) or left (-).
    more eyes: warm (open and smiling), wide (whites show), wink, squeeze; `look` moves the pupils further than in the other scenes"""
    R=.225; ZC=.215; DEG=23.5
    def __init__(s,*a,bt=0.,plain=False,**k): s.bt,s.plain,s.nod=bt,plain,0.; super().__init__(*a,**k)
    def build(s):
        super().build(); s.earz=s.head.sheets[0]; b=s.bt; h=s.hip
        if b or s.plain:
            X=lambda x:barrel(x,b,.256); body,la,lb=h.sheets[:3]; h.sheets=[body]
            if not s.plain:
                inked(body,s.ppu,lambda line,dot:(line([(X(.012),1.2),(X(.02),.85),(X(.012),.445)],.007,taper=False),[dot(X(.06),z,.014) for z in (.98,.82,.66)],line([(X(-.19),.74),(X(-.09),.74)],.008,taper=False),abs(X(.13)-X(.21))>.03 and line([(X(.13),.74),(X(.21),.74)],.008,taper=False)),'#74532f')
                for k in (-1,1): s.S(h,blob([(X(k*.02),1.24,1),(X(k*.13),1.26,1),(X(k*.17),1.05,1),(X(k*.075),.93,1),(X(k*.015),1.05,1)]),'#c49b6c',d=.014)
            else: inked(body,s.ppu,lambda line,dot:line([(X(.13),1.18),(X(.15),.8),(X(.14),.45)],.007,taper=False),'#74532f')
            s.scarfn.sheets[1].x=barrel(-.095,b,.17)+.095; near,far=(s.armL,s.armR) if b>0 else (s.armR,s.armL); q=abs(b)
            for a,x,d in ((near,-.235+.055*q,.050),(far,.235-.02*q,-.034)): a['x']=a['up'].x=x*(1 if b>0 else -1); a['up'].d=a['d0']=d
    def draw_face(s):
        F=s.feat; th=math.radians(max(-84,min(84,s.turn*s.DEG))); nu=s.nod*.050; lx,lz=s.look; R,ZC=s.R,s.ZC; ct,st=math.cos(th),math.sin(th); disc=ell(0,ZC,R-.003,R-.003); sg=1 if th>=0 else -1; big=abs(s.turn)>1.02; bare=not s.hat.visible
        sph=lambda x,z,up=0.:ball(x,z,R,ZC,th,nu,up); P=lambda pts,up=0.:[sph(x,z,up)[:2]+tuple(p) for x,z,*p in pts]; s.hat.x=st*.03; s.earz.visible=s.sideh.visible=not big; s.earz.z=s.sideh.z=-nu*.5
        if big:   # ears and white hair wander round the head
            for k in (-1,1):
                ex,ez,c=sph(k*R*.999,.205)
                if c>-.12 and k*sg<0: s.S(F,ell(ex-k*.004,.2-nu*.5,.034,.055),SKIN2,d=.016,bevel=1.3); s.S(F,ell(ex-k*.008,.2-nu*.5,.016,.033),mix(SKIN2,'#a05a3c',.35),d=.019,th=0,wob=0,bevel=0,flags=0)
                elif k*sg>0 and c>-.5: s.S(F,ell(k*.226*min(1,1.12+c*.6),.2-nu*.5,.030,.050),SKIN2,d=-.032)
            zs=np.linspace(.075,.40,13); f0=math.radians(-101)*sg; ro=lambda z:math.sqrt(max(1e-4,(R+.012)**2-(z-ZC)**2)); edge=[(ro(z)*math.sin(f0*(1 if z<.29 else 1-.10*(z-.29)/.11)+th),z) for z in zs]; rim=[(-sg*ro(z)*1.02,z) for z in zs]; edge=[(-sg*min(-sg*x_,math.sqrt(max(1e-4,R*R-(z-ZC)**2))-.012),z) for x_,z in edge]      # the hair never stands off from the head
            if abs(edge[6][0]-rim[6][0])>.012: s.S(F,poly(edge+rim[::-1]),'#d9d4cc',d=.008,bevel=1.2,th=.012)
        for k in (-1,1):
            x,z,c=sph(k*.145,.13)
            if c>.08:
                g=clip(ell(x,z,.044*max(.3,c),.034),disc)
                if not g.is_empty: s.S(F,g,BLUSH,d=0,th=.003,wob=0,bevel=.3)
        def lines(line,dot):
            for k in (-1,1):
                if sph(k*.105,.10)[2]>.25: line(P([(k*.07,.13),(k*.105,.10),(k*.108,.062)]),.0055)
                if sph(k*.15,.22)[2]>.2: [line(P([(k*.135,.225-j*.016),(k*.163,.232-j*.03)]),.005,n=4) for j in (0,1)]
                if s.eyes in('warm','wink') and sph(k*.08,.2)[2]>.25: line(P([(k*.048,.192),(k*.080,.183),(k*.114,.194)]),.0052)
                if s.eyes=='squeeze' and sph(k*.03,.25)[2]>.2: line(P([(k*.014,.262),(k*.020,.236)]),.006,n=4)
        base=s.S(F,ell(0,.2,.215,.205),s.skin,d=-.004,th=0,wob=0,bevel=0,flags=0); inked(base,s.ppu,lines,'#b07a55')
        for k in (-1,1):
            ex,ez,c=sph(k*.080,.222); br=s.brow; e=s.eyes
            if c<.10: continue
            w=max(.42,c); bx=[(k*.032,.268+br*.02),(k*.075,.294+br*.012),(k*.128,.268-br*.012),(k*.118,.252-br*.012),(k*.075,.268+br*.012),(k*.036,.254+br*.02)]; lift=.022 if e=='wide' else -.008 if e=='squeeze' else 0.; s.S(F,blob(P([(a,b+lift) for a,b in bx],.006)),'#e4dfd6',d=.026 if big else .006,th=.006,wob=0)
            if e=='wink': e='smile' if k==getattr(s,'winks',1) else 'warm'
            if e=='shut': s.S(F,stroke([(ex-.03*w,ez),(ex,ez-.013),(ex+.03*w,ez)],[.006,.012,.006]),INKC,d=.004,th=.002,wob=0)
            elif e=='smile': s.S(F,stroke([(ex-.032*w,ez-.012),(ex,ez+.013),(ex+.032*w,ez-.012)],[.006,.013,.006]),INKC,d=.004,th=.002,wob=0)
            elif e=='squeeze': s.S(F,stroke([(ex+k*.028*w,ez+.018),(ex-k*.022*w,ez),(ex+k*.028*w,ez-.018)],[.007,.013,.007],tension=.2),INKC,d=.004,th=.002,wob=0)
            else:
                rx,rz=(.0175,.021)
                if e=='wide': s.S(F,clip(ell(ex,ez+.004,.037*w,.041),disc),'#fffaf0',d=.004,th=.004,wob=0,bevel=.4); rx,rz=.0150,.0170; px,pz=ex+lx*.018*w,ez+.004+lz*.018
                else: px,pz=ex+lx*.013*w,ez+lz*.013
                s.S(F,ell(px,pz,rx*max(.62,w),rz),INKC,d=.008,th=.002,wob=0,gcon=.02); s.S(F,ell(px-.005,pz+.007,.0058),'#fff8ec',d=.011,th=0,wob=0,emi='#ffffff',glow=.12,flags=0)
                if e=='warm': s.S(F,ell(px+.005,pz-.008,.0030),'#fff8ec',d=.011,th=0,wob=0,emi='#ffffff',glow=.08,flags=0)
        nx,nz,_=sph(0,.135,.022); tx,tz,_=sph(0,.200); s.S(F,blob([(nx-.030+st*.002,nz+.022),(nx-.037,nz-.005),(nx,nz-.023),(nx+.037,nz-.005),(nx+.030+st*.002,nz+.022),(tx,tz)]),SKIN2,d=.030 if big else .008,th=.01,wob=0,bevel=1.2)
        for k in (-1,1):
            if sph(k*.05,.09)[2]>-.05: s.S(F,blob(P([(k*.004,.108),(k*.05,.104),(k*.088,.082),(k*.045,.083),(k*.004,.092)],.010)),'#e4dfd6',d=.028 if big else .012,th=.006,wob=0)
        mx,mz,mc=sph(0,.056); w=max(.38,abs(mc)); m=s.mouth; mx-=st*.012*(big and abs(st)>.75); d=.014
        if m=='shut': s.S(F,stroke([(mx-.03*w,mz+.005),(mx,mz),(mx+.03*w,mz+.005)],[.005,.009,.005]),'#8f4338',d=d,th=.002,wob=0)
        elif m=='smile': s.S(F,stroke([(mx-.045*w,mz+.013),(mx,mz-.010),(mx+.045*w,mz+.013)],[.006,.011,.006]),'#8f4338',d=d,th=.002,wob=0)
        elif m=='sad': s.S(F,stroke([(mx-.034*w,mz-.006),(mx,mz+.006),(mx+.034*w,mz-.006)],[.005,.010,.005]),'#8f4338',d=d,th=.002,wob=0)
        else:
            rx,rz={'a':(.046,.046),'e':(.05,.026),'o':(.030,.036),'i':(.044,.015),'u':(.024,.022)}.get(m,(.03,.03)); rx*=w; s.S(F,clip(ell(mx,mz-.004,rx,rz),disc),'#6f211b',d=d,th=.002,wob=0)
            if m in('a','e'):
                g=clip(clip(ell(mx,mz-.004-rz*.6,rx*.7,rz*.5),ell(mx,mz-.004,rx*.92,rz*.92)),disc)
                if not g.is_empty: s.S(F,g,'#d2655b',d=d+.002,th=0,wob=0,flags=0)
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
# ------------------------------------------------------------------ the other side of the lane: what the shops see
def across(S,fill=1.,moonk=1.,wallx=0.,tree=True,poster='불조심',houses=True,wall_h=.98):
    """same lane, same night, camera on the side of the shops: old stone wall, persimmon tree, sleeping roofs, no moon (it stands behind us)"""
    a=R_(); S.amb='#4a5fae'; S.ambk=.27; S.top='#6a86d8'; S.topk=.20; S.bg='#0b1236'; S.fog='#22316e'; S.fogk=.030; S.fog0=8; S.ao=.78
    sky(S,moon=None,stars=60,seed=7,hills=(('#26397a',2.15,-4.6),('#1b2d63',1.75,-3.8))); a.ground=ground(S,'#6a5a58')
    a.moon=S.light(Light(-4.6,5.2,3.2,20*moonk,'#9db8ff',r=1.5)); a.warm=S.light(Light(.4,1.5,7.6,11.*fill,'#ffc48a',r=1.7)); w=a.wall=S.node(x=wallx,d=-.55); rng=np.random.default_rng(5)
    a.H=S.node()
    if houses:
        for i,(x,wd,h,c,rf,wins) in enumerate(((-3.5,2.9,1.72,'#4b4a78','#2b3563',((.35,.42),(1.75,.36))),(.15,3.3,1.95,'#514b72','#30335e',((.55,.40),(2.15,.44))),(3.9,2.7,1.66,'#454a78','#2a3766',((.5,.4),)))):
            n=a.H.node(x=x-wd/2,d=-2.1-.25*(i%2)); n.sheet(rrect(0,-.1,wd,h+.1,.01),c,d=0,ppu=110,th=.05)
            for wx,ww in wins: lit(n,wx,h-.72,ww,.46,.62,name=f'aw{i}{wx}',d=.012); n.sheet(lattice(wx,h-.72,ww,.46,2,2,.026,.045),'#3a2c44',d=.03,ppu=150)
            tiles(n,-.26,wd+.26,h-.02,3,color=rf,d=.42,seed=20+i)
    # the stone wall with its little tiled roof
    H=wall_h; w.sheet(rrect(-7,-.1,14,H+.1,.01),'#4a4660',d=0,ppu=110,th=.06); st=[]; rows=np.cumsum([0]+[r_/4.62*(H-.03) for r_ in (1.12,.98,.92,.84,.76)])
    for r in range(5):
        x=-6.9+rng.uniform(0,.2); h=rows[r+1]-rows[r]
        while x<6.9:
            q=rng.uniform(.13,.31); n_=7; ph=rng.uniform(0,.9); P=[]
            for i in range(n_): b=ph+i*2*math.pi/n_+rng.uniform(-.16,.16); cb,sb=math.cos(b),math.sin(b); k_=1/max(abs(cb),abs(sb))**.62; P.append((x+q/2+cb*k_*q*.45*rng.uniform(.92,1.04),rows[r]+h*.5+.012+sb*k_*h*.43*rng.uniform(.90,1.04)))
            st.append((blob(P,8,.42),int(rng.integers(0,4)))); x+=q+.012
    for k,c in enumerate(('#7d7890','#8b8296','#6f6b86','#837a88')): w.sheet(union(*[g for g,j in st if j==k]),c,d=.02+.003*k,ppu=170,th=.05,bevel=1.3,round=.022,wob=.004)
    tiles(w,-7,7,H+.06,2,color='#414f72',d=.20,seed=31,r=.09,rise=.07)
    if tree:   # persimmon tree behind the wall, almost bare
        t=a.tree=S.node(x=1.95+wallx,d=-.95); br='#2b2540'; t.sheet(stroke([(0,0),(.05,.9),(-.06,1.6),(-.32,2.25),(-.75,2.7)],[.20,.17,.13,.08,.03]),br,ppu=150,d=0); t.sheet(stroke([(-.02,1.45),(.35,2.0),(.85,2.32),(1.4,2.42)],[.11,.08,.05,.015]),br,ppu=150,d=-.01); t.sheet(stroke([(-.12,1.75),(-.6,1.95),(-1.15,1.92),(-1.5,1.76)],[.08,.055,.035,.012]),br,ppu=150,d=.01); t.sheet(stroke([(.5,2.12),(.62,2.5),(.95,2.85)],[.05,.035,.012]),br,ppu=150,d=.012); t.sheet(stroke([(-.42,2.4),(-.35,2.75),(-.1,3.05)],[.05,.035,.012]),br,ppu=150,d=.013)
        a.fruit=[persimmon(t,x,z,.05,r=.085) for x,z in ((-1.16,1.80),(-.72,1.84),(1.12,2.27),(.72,2.14),(-.60,2.52),(.86,2.70))]; leaf=lambda x,z,r:move(blob([(-.085,0,1),(-.03,.045),(.085,0,1),(-.03,-.045)]),x,z,r)
        for k,(c,L) in enumerate((('#b5562c',((-1.4,1.70,-60),(.35,1.92,-80),(1.35,2.34,-50),(-.2,2.96,40))),('#8c3d2c',((-.9,1.98,30),(.98,2.50,70),(-.72,2.78,120))))): t.sheet(union(*[leaf(*q) for q in L]),c,d=.03+.004*k,ppu=260,th=.008)
    if poster:   # an old enamel plate on the wall: red letters, readable
        p=a.poster=w.node(x=-1.28,z=.60,d=.075); q=p.sheet(rrect(-.29,-.115,.58,.23,.012),'#f1ead8',d=0,ppu=420,th=.012); inktext(q,poster,'black-han-sans-400',.155,1.,color='#b8332a',R=560); p.sheet(cut(rrect(-.30,-.125,.60,.25,.014),rrect(-.272,-.097,.544,.194,.008)),'#b8332a',d=.004,ppu=420,th=.004)
    return a
# ------------------------------------------------------------------ feet, seen from the side, with real steps: a foot that stands does not move
class Feet:
    """two legs in profile. dirn -1 walks to the left. steps=[(lands_at, x, swing_seconds)] alternate between the two feet; x0=(x,x) where they stand before.
    set(t,hipx) -> positions; a step may bring its own timing u(t) instead of the swing length (a foot that hesitates in the air)"""
    def __init__(s,parent,kind,steps,x0,dirn=-1,ppu=620,lift=.075,d=0.):
        s.kind,s.steps,s.x0,s.g,s.lift=kind,steps,x0,dirn,lift; man=kind=='man'; s.L=[]; s.d=d; s.h=.665 if man else .345; s.ak=.095 if man else .070; fl=lambda pts:[(x*dirn,)+tuple(p) for x,*p in pts]; K=mix
        for j in (0,1):
            f=parent.node(d=d+(.075 if j==0 else -.075)); dk=0. if j==0 else .16; sh=f.node(); up=parent.node(d=d+(.066 if j==0 else -.084)); q=[]
            if man:
                q+=[sh.sheet(blob(fl([(-.092,.012,1),(.15,.010),(.196,.022),(.190,.050),(.135,.074),(.072,.090),(.040,.126),(-.088,.130),(-.100,.062)])),K('#4a3634','#0f0e20',dk),d=0,ppu=ppu,th=.03,bevel=1.6,round=.026,gcon=.08),sh.sheet(union(blob(fl([(-.098,.022,1),(-.02,.020),(.15,.018),(.202,.030,1),(.19,.004),(.02,.004),(-.012,.0,1)])),poly(fl([(-.098,-.004),(-.018,-.004),(-.014,.022),(-.098,.022)]))),K('#1a1416','#0a0a18',dk),d=.010,ppu=ppu,th=.03)]
                inked(q[0],ppu,lambda line,dot:([line([(dirn*(.050+.026*i),.100-.012*i),(dirn*(.082+.026*i),.080-.010*i)],.007,taper=False,n=3) for i in range(3)],line([(dirn*.128,.074),(dirn*.122,.045),(dirn*.130,.020)],.005)),'#8a7568'); sh.sheet(blob(fl([(.146,.052),(.170,.044),(.178,.036),(.160,.044)])),'#c7b3a8',d=.014,ppu=ppu,th=0,flags=0)
                q.append(up.sheet(rrect(-.1,0,.2,.3),K('#5a534d','#12132c',dk),d=.012,ppu=ppu,th=.03,bevel=1.3,round=.02)); up.d=0.; th=q[-1]; th.d=d+(.078 if j==0 else -.072)
            else:
                q+=[sh.sheet(blob(fl([(-.066,.020),(-.070,.095),(-.050,.150),(.040,.150),(.046,.090),(.085,.050),(.05,.02)])),K('#fbf8f0','#1a2050',dk),d=0,ppu=ppu,th=.03,bevel=1.4,round=.02),sh.sheet(blob(fl([(-.072,.004),(.03,-.001),(.105,.006),(.150,.034),(.168,.060,1),(.128,.052),(.085,.040),(.046,.050),(.0,.046),(-.046,.066),(-.086,.070,1),(-.094,.032)])),K('#f6f3ec','#1a2050',dk),d=.012,ppu=ppu,th=.03,bevel=1.5,round=.022,gcon=.05)]
                inked(q[1],ppu,lambda line,dot:(line([(dirn*-.088,.060),(dirn*-.046,.056),(dirn*.0,.037),(dirn*.046,.041),(dirn*.085,.032),(dirn*.128,.043),(dirn*.160,.055)],.0045,taper=False),line([(dirn*-.074,.011),(dirn*.03,.007),(dirn*.11,.015),(dirn*.150,.036)],.0045)),'#a9adbd'); th=None
                g=blob([(-.070,-.030),(-.105,.055),(-.120,.17),(-.105,.32,1),(.105,.32,1),(.120,.17),(.105,.055),(.070,-.030),(.0,-.045)]); q.append(up.sheet(g,K('#313a5e','#0c1030',dk),d=.012,ppu=ppu,th=.03,bevel=1.3,round=.02)); inked(q[-1],ppu,lambda line,dot:([line([(x*.55,-.028),(x*1.0,.05),(x*1.05,.12)],.005) for x in (-.07,-.025,.025,.07)],line([(-.072,-.018),(0,-.030),(.072,-.018)],.007)),'#1d2443'); flowers(up,g.buffer(-.02),.026,['#b8a7d6','#d98aa0','#f0d9a6'],r=.024,gap=.085,seed=5+j,ppu=ppu,center='#f6d77a')
            for a in q: a.flags|=PUPPET
            s.L.append((f,sh,up,th))
    def foot(s,j,t):
        """-> x, height, toe angle of foot j"""
        x=s.x0[j]; my=[(k,q) for k,q in enumerate(s.steps) if k%2==j]
        for k,(ld,xx,sw) in my:
            if callable(sw): u=sw(t)
            else: u=(t-(ld-sw))/sw
            if u<=0:
                pre=clamp(1+u*sw/.10) if not callable(sw) else 0.; return x,0.,s.g*-1*14*smooth(pre) if pre>0 else 0.
            if u<1: e=smooth(u)*.6+u*.4; return x+(xx-x)*e,s.lift*math.sin(math.pi*u**.8)*(1. if u<.9 else 1.),-s.g*kf(u,(0,14.),(.22,30.),(.55,4.),(.86,-15.),(1.,-7.))
            v=(t-ld)/.09; x=xx
            if v<1: return x,0.,s.g*7*(1-smooth(v))
        return x,0.,0.
    def set(s,t,hipx,bob=0.):
        for j,(f,sh,up,th) in enumerate(s.L):
            x,z,r=s.foot(j,t); f.x=x; sh.rot=r; toe=.17 if s.kind=='man' else .14; heel=.09; a=math.radians(r)*s.g; f.z=z+(toe*math.sin(-a) if a<0 else heel*math.sin(a)); ca,sa=math.cos(math.radians(r)),math.sin(math.radians(r)); ax,az=x-s.ak*sa,f.z+s.ak*ca; hx,hz=hipx,s.h+bob; dx,dz=hx-ax,hz-az; D=math.hypot(dx,dz)
            if th is None: up.x,up.z=ax,az; up.rot=-math.degrees(math.atan2(dx,dz)); up.sz=D/(s.h-s.ak)
            else:   # one piece of cloth from the shoe over the knee to the hip
                A=B=.292; D=min(D,A+B-.001); b=math.acos(clamp((A*A+D*D-B*B)/(2*A*D),-1,1)); w=math.atan2(dx,dz)+s.g*b; kx,kz=ax+A*math.sin(w),az+A*math.cos(w); key=tuple(np.round((ax,az,kx,kz,hx,hz),3))
                if getattr(th,'_k',None)!=key:
                    th._k=key; lw=math.atan2(kx-ax,kz-az); px,pz=ax-.060*math.sin(lw),az-.060*math.cos(lw); n=(math.cos(lw),-math.sin(lw)); L=curve([(px,pz),(ax+(kx-ax)*.55,az+(kz-az)*.55),(kx,kz),(kx+(hx-kx)*.5,kz+(hz-kz)*.5),(hx,hz)],8,.5,False); W=np.interp(np.linspace(0,1,len(L)),(0,.25,.5,.75,1),(.150,.136,.150,.156,.165)); T=np.gradient(L,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; N=np.stack([T[:,1],-T[:,0]],1)
                    g=Polygon(np.vstack([L+N*W[:,None]/2,(L-N*W[:,None]/2)[::-1]])).buffer(0).buffer(.012).buffer(-.012); th.alpha,th.b=shape_tex(g,620,.02); inked(th,360,lambda line,dot:(line([tuple(q+N[i]*W[i]*.16*(-1 if s.g>0 else -1)) for i,q in list(enumerate(L))[2:-2:4]],.006,taper=False),line([(px-n[0]*.070,pz-n[1]*.070+.014),(px+n[0]*.070,pz+n[1]*.070+.014)],.006,taper=False)),'#37322e')
# ================================================================ s5f
def wleaf(S,x,d,rot=0,c='#b5562c',s=1.):
    """a fallen persimmon leaf lying on the ground"""
    n=S.node(x=x,z=.008,d=d,pitch=-78,rot=rot,sx=s,sz=s); q=n.sheet(blob([(-.085,0,1),(-.03,.045),(.085,0,1),(-.03,-.045)]),c,ppu=420,th=.008); inked(q,420,lambda line,dot:line([(-.075,0),(.07,0)],.005),mix(c,'#000000',.4)); return n
def note(p,hand,txt='행복\n약국',w=.19,h=.215,d=.03,size=.098,font='gamja-flower-400',flip=True):
    """the slip in her hand: seen with his eyes it says what is written on the sign"""
    n=hand.node(z=-.125,d=d,rot=180 if flip else 0); q=p.S(n,rrect(-w/2,-h/2,w,h,.004),MEMO,d=0,th=.008,bevel=.4,ppu=900); inktext(q,txt,font,size,1.,color='#25243a',R=1100,line=1.02); return n
def aim(arm,ang): arm['hand'].rot=ang-arm['up'].rot-arm['lo'].rot          # direction of the hand on the picture: 0 down, 90 right, 180 up
def hand_to(p,arm,x,z,ang=None,d=None,elbow=None):
    """wrist to (x,z) in the space of the hip, hand pointing to `ang`"""
    p.reach(arm,x,z,0,elbow)
    if ang is not None: aim(arm,ang)
    if d is not None: arm['up'].d=d
def spring(u,f=3.,k=6.): return 0. if u<=0 else math.exp(-u*k)*math.sin(u*f*2*math.pi)
@shot('s5f',exp=1.12)
def s5f(c):
    """replay of s1a from the side of the shops: HB is the near one (left), W the far one (right). 0-2.0 feet: hers stop 1.2, his hesitates in the air and stops 1.6. 2.0-6.6 he looks back at her, sees that she cannot read the sign, and reads it for her"""
    c.spp=(16,64)      # blurred edges: fewer samples leave boiling sand
    S=c.S; a=across(S); CUT=2.0; T=c.syl('h1'); t0=c.at('h1'); A=S.node(); B=S.node()
    # --- feet
    hes=lambda t:kf(t,(1.17,0.),(1.31,.60),(1.45,.66),(1.60,1.)); HM=[(.17,.10,.30),(.64,-.19,.30),(1.11,-.48,.30),(1.60,-.43,hes)]; WM=[(.05,.98,.24),(.43,.78,.24),(.81,.58,.24),(1.20,.62,.24)]
    fm=Feet(A,'man',HM,(.38,.67),d=1.0); fw=Feet(A,'wife',WM,(1.36,1.18),d=.95,lift=.05); mb=Hub(A,d=1.10,ppu=420,bt=-1.1); wb=Wif(A,d=1.05,ppu=420,bt=-1.0); wb.slip=note(wb,wb.armR['hand'],flip=False)
    for q in (mb,wb):
        for l in q.legs: l.visible=False
    for x,d,r,k,s_ in ((-.72,1.52,20,0,1.),(.10,1.80,-35,1,1.1),(1.05,1.35,70,0,.9),(-1.6,1.2,10,1,1.),(.30,.45,-15,0,1.),(1.9,1.6,40,0,1.),(.62,1.62,150,0,.8)): wleaf(A,x,d,r,('#c2602f','#8f4030')[k],s_)
    A.light(Light(-.5,.75,2.9,1.5,'#ffb566',r=.22,range=5)); A.light(Light(1.0,.85,2.7,.9,'#ffb566',r=.22,range=4))
    for ld,x,_ in HM: c.snd('step_shoe',ld,.8 if ld<1.5 else .5,-.35,'' if ld<1.5 else 'his last step: he listens, then sets the foot down softly')
    for ld,x,_ in WM: c.snd('step_rubber',ld,.7,.35)
    # --- he looks back
    m=Hub(B,x=-.62,d=2.7,ppu=900,bt=-.8); w=Wif(B,x=1.09,d=1.45,ppu=700,bt=-.5); UPW=.17; w.slip=note(w,w.armR['hand']); L=Lanterns(B,'행복약국',.38,2.01,d=1.0,seed=3,cord=.40)
    # the pharmacy of the very first shot: the blue scallops of its eave, from which the lanterns hang, and behind the wall its window with the two rows of bottles
    ev=B.node(x=.38,z=2.43,d=.62); tiles(ev,-1.42,1.42,0,3,color='#43618f',d=.30,seed=1); ev.sheet(rrect(-1.32,-.13,2.64,.12,.01),'#2f3350',d=-.02,th=.10,ppu=160)
    hw=a.H.kids[1]; WX,WZ,WW,WH=2.02,1.19,.72,.56
    for q in hw.sheets:
        if q.b[0]>2. and q.b[2]<2.7: q.visible=False      # the plain window that was here
    lit(hw,WX,WZ,WW,WH,.40,name='pharm',d=.014); hw.sheet(union(lattice(WX,WZ,WW,WH,2,1,.022,.045),rrect(WX,WZ+.275,WW,.026,0)),'#3a2c44',d=.05,ppu=220); hw.sheet(rrect(WX-.08,WZ-.085,WW+.16,.05,.01),'#332a48',d=.08,th=.06,ppu=160)
    for z_,row in ((WZ+.004,('#5c8a6e','#b7613f','#4f7396','#a98a3c')),(WZ+.302,('#a98a3c','#4f7396','#b7613f','#5c8a6e'))):
        for i,c_ in enumerate(row): bottle(hw,WX+(.105,.255,.465,.615)[i],z_,c_,1.12,d=.022,tall=1+.25*(i%3==1))
    sh=Shout(B,'행복약국',T,(-.34,1.40),[(-.175,1.235,.215,-8),(.030,1.150,.235,5),(.250,1.095,.240,-5),(.500,1.055,.275,7)],d=0.,hold=.95); DL=(2.86,2.56,2.24,1.90)
    for n,*_ in sh.L:
        for q in n.sheets: q.glow*=.45
    glow=[B.light(Light(.38+(-.67+.45*i),1.78,1.62,0.,'#ffb867',r=.35,range=4.5)) for i in range(4)]; lift=face_light(B,1.0,1.65,3.3,0.,color='#ffc27a',r=.5,range=3.); key=face_light(B,.2,1.55,5.2,2.2,r=.5,range=5); fw_=face_light(B,.75,1.35,2.9,.75,r=.35,range=2.6)
    for i,x in enumerate(T): c.snd('pop',x,.9,-.1+.12*i); c.snd('lamp_on',x+.04,.6,-.15+.12*i)
    c.snd('cloth',3.40,.5,-.35,'his head and coat whip round to the front')
    def up(t):
        p=twos(t); one=t<CUT; A.visible=one; B.visible=not one; a.poster.visible=one; a.poster.x=-1.75; a.H.x=0. if one else -.62
        if one:
            for F_,P,off in ((fm,mb,-.02),(fw,wb,-.01)):
                f=[F_.foot(j,t) for j in (0,1)]; x=(f[0][0]+f[1][0])/2+off; F_.set(p,x); P.root.x=x; P.hip.z=.012*max(f[0][1],f[1][1])/.07; P.hip.rot=1.2*math.sin((x-.1)*9)*(1-ramp(p,1.2,1.6))
            sw=math.sin(p*math.pi/.47)*(1-ramp(p,1.15,1.5)); mb.bend(mb.armR,5+13*sw,-8-4*sw); mb.bend(mb.armL,-5+13*sw,6); k=ramp(p,1.28,1.62); sl=math.sin(p*math.pi/.38)*(1-ramp(p,1.0,1.25)); hand_to(wb,wb.armR,.235-.10*k,.475+.02*sl+.30*k,-10*(1-k)+175*k+8*sl,.07); wb.bend(wb.armL,-10,40)
            u=min(t,1.75); xc=.085+.62*(max(0.,.75-u)+.5*(1.75-max(u,.75))**2); look(S,xc,.20,4.45,xc,.165,1.,fov=28.,ap=.02,focus=3.4); return
        # he: her - the sign she looks at - her again; a soft smile; quickly to the front; and out loud
        k=over(ramp(p,t0-.16,t0+.06,lambda x:x),1.5) if p>t0-.16 else 0.; pu=sum(math.exp(-abs(p-x)*9) for x in T); end=ramp(p,T[3]+.32,T[3]+.55); an=ramp(p,3.20,3.32)-ramp(p,3.36,3.48)
        tu=kf(p,(2.0,1.55),(2.14,2.12),(2.30,2.0),(3.32,2.05),(3.50,-.95),(3.62,.35),(6.6,.42)); lk=kf(p,(2.0,(1.1,-.3)),(2.62,(1.1,-.3)),(2.74,(1.1,1.5)),(2.92,(1.1,1.5)),(3.04,(1.2,-.4)),(3.34,(1.2,-.4)),(3.48,(-1.,.4)),(3.6,(.5,1.4)),(T[3]+.30,(.5,1.4)),(T[3]+.42,(2.0,-.5)))
        m.nod=round(kf(p,(2.0,-.1),(2.62,-.15),(2.76,.25),(2.92,.25),(3.06,-.3),(3.34,-.2),(3.5,.1),(3.62,.95),(6.1,.85),(6.4,.45)),2)
        ey='open' if p<3.10 else 'warm' if p<3.34 else 'shut' if p<3.44 else 'open' if p<T[3]+.40 else 'warm'; act(m,p,eyes=ey,mouth_='shut' if p<3.0 else 'smile' if p<3.42 else mouth('h1',p-t0) if p<T[3]+.42 else 'smile',look=lk,turn=tu,brow=.5*ramp(p,3.0,3.15)-.5*ramp(p,3.36,3.46)+.6*k*(1-end),seed=11,blink=2.2<p<3.3)
        m.bend(m.armR,8+126*k*(1-.0*end)+4*pu,-6-8*k); m.bend(m.armL,-6-3*k,8); m.neck.rot=kf(p,(2.0,-1),(2.6,-2),(2.76,1.5),(2.92,1.5),(3.1,-5),(3.3,-5),(3.48,4),(3.62,7),(6.1,6),(6.4,1))-3*pu*(p>t0-.2); m.hip.sz=1+.016*an+.004*math.sin(p*2.); m.hip.rot=-1.2*k+1.*an; m.hat.rot=2*pu*(p>t0-.2); m.neck.z=1.265+.02*an
        # she: slip, sign, slip, lost. A word, and light with it
        st=0 if p<T[0] else spring(p-T[0],2.2,7); w.nod=round(kf(p,(2.0,-1.),(2.40,-1.),(2.56,1.),(2.96,1.),(3.12,-1.),(3.72,-.9),(3.92,.9),(5.95,1.),(6.08,-.8),(6.3,-.5)),2); wt=kf(p,(2.0,-.45),(2.40,-.45),(2.56,-1.),(2.96,-1.),(3.12,-.40),(3.72,-.4),(3.92,-1.),(5.95,-.95),(6.10,-.45))
        wl=kf(p,(2.0,(-.2,-1.2)),(2.36,(-.2,-1.2)),(2.50,(-1.2,1.3)),(2.72,(-.9,1.3)),(2.92,(-.3,1.3)),(3.06,(-.2,-1.2)),(3.68,(-.2,-1.2)),(3.86,(-1.2,1.3)),(5.92,(-.5,1.3)),(6.04,(-.2,-1.2)))
        act(w,p,eyes='open' if p<T[0]+.02 or p>T[0]+.42 and p<6.16 else 'wide' if p<6.1 else 'warm',mouth_='sad' if p<T[0] else 'u' if p<T[0]+.4 else 'shut' if p<6.12 else 'smile',look=wl,turn=wt,brow=.9 if p<T[0]+.4 else .5,blink=False) if not (2.40<=p<2.50 or 3.02<=p<3.12 or 4.40<=p<4.5 or 5.98<=p<6.08) else act(w,p,eyes='shut',mouth_='sad' if p<T[0] else 'shut',look=wl,turn=wt,brow=.6); w.neck.rot=kf(p,(2.0,5),(2.4,5),(2.56,-6),(2.96,-6),(3.12,6),(3.3,3),(3.45,8),(3.7,6),(3.92,-6),(5.95,-6),(6.1,5),(6.25,2),(6.38,6))+3*st; w.root.z=UPW+.05*max(0,math.sin(math.pi*clamp((p-T[0]-.02)/.18)))*(p>T[0]+.02); breathe(w,p)
        hand_to(w,w.armR,.115,.570+.03*ramp(p,2.95,3.12)-.02*ramp(p,2.40,2.55)+.008*math.sin(p*3),172+6*math.sin(p*2.3),.085); hand_to(w,w.armL,-.06,.52,112,.02)
        for i,g in enumerate(L.L): v=p-T[i]; j=0 if v<0 else 1.35-.35*clamp(v/.25) if v>.05 else .6; g.set(1.1*j,1.); g.hang.rot=0 if v<0 else 5*math.sin(v*8)*math.exp(-v*2.2); glow[i].power=.36*j
        lift.power=.27*sum(ramp(p,x,x+.12) for x in T); sh.set(p)
        for i,(n,*_) in enumerate(sh.L): n.d=2.95+(DL[i]-2.95)*out((p-T[i])/.17,3)
        z=smoother((t-CUT)/(c.dur-CUT)); look(S,.12+.05*z,1.32,6.25-.30*z,.12+.05*z,1.475,1.,fov=36,ap=.022,focus=3.9-.3*z)
    return up
# ================================================================ s5g
def hatjump(m,u,h=.12,T=.42,tilt=9):
    """the hat hops off his head and falls back: u seconds after the shock"""
    v=u/T; on=0<v<1; y=4*v*(1-v) if on else 0.; m.hatup=y; m.hat.z=.385+h*y+(.0 if v<1 else -.022*math.exp(-(v-1)*6)*math.cos((v-1)*14) if v<4 else 0.); m.hat.rot=tilt*math.sin(math.pi*clamp(v))*(1 if on else 0)+(0 if v<1 else -5*math.exp(-(v-1)*3)*math.sin((v-1)*9)); m.bald.visible=on
@shot('s5g',exp=1.08)
def s5g(c):
    """replay of s1c, camera at his side of the doors. She comes from the right, unsure which door it is, her hand (armL, as in s1c) is already on the curtain of 남탕; he sees her, sees the curtain, the hat jumps; 여탕! She hides her face in both hands, exactly as in s1c, and shuffles past him; he is relieved, and he sees what his shout costs her"""
    S=c.S; b=bath(S,1.); T=c.syl('h2'); t0=c.at('h2'); YAW=17.; HANDON=1.10; STOP=T[0]+.06; GO=2.02
    m=Hub(S,x=-.44,d=1.30,ppu=760,bt=.7); m.root.yaw=YAW; w=Wif(S,x=2.2,d=.62,ppu=700,bt=-.7); w.root.yaw=YAW
    sh=Shout(S,'여탕',T,(-.40,1.36),[(-1.27,1.845,.275,-7),(-.94,1.87,.275,6)],d=1.45,hold=1.2)      # over the door he points at
    key=face_light(S,-.7,1.75,3.1,1.7,r=.45,range=3.2); kw=face_light(S,1.2,1.5,2.4,1.0,r=.4,range=2.4)
    for x in T: c.snd('pop',x,1.,-.1)
    c.snd('cloth',HANDON,.4,.4,'her hand on the door curtain'); c.snd('hat',.98,.4,-.4,'his hat jumps: a small felt hop'); c.snd('cloth',GO,.35,.4,'the curtain swings back')
    # way of the wife: x(t), nearer to us when she passes him
    X=lambda t:kf(t,(0.,2.30),(1.06,1.60),(STOP,1.50),(GO,1.50),(c.dur,.10),f=lambda u:u) if t>1.06 else kf(t,(0.,2.30),(1.06,1.60),f=lambda u:u); D=lambda t:.62+.98*smooth((t-GO)/.85)
    MEGA=(.37,1.21)      # his free hand beside the mouth, never in front of the eyes
    k0=None
    for i in range(int(c.dur*24)):
        k=math.floor((2.3-X(i/24))/.20-.5)
        if k0 is not None and k!=k0: c.snd('step_rubber',i/24,.6,.3)
        k0=k
    def up(t):
        p=twos(t); x=X(p); w.root.x=x; w.root.d=D(p); mov=(p<1.10) or p>GO; dist=2.3-x
        if mov: walk(w,p,dist,step=.20 if p<GO else .17,sway=4. if p<GO else 4.8,lift=.05,legs=20)
        else: stand(w)
        j=p-T[0]; pr=ramp(p,GO-.12,GO+.15)
        # she: which one is it? this one, perhaps. Then the shout: both hands in front of her face (the same gesture as in s1c)
        HF=GO-.16; fr=smooth((p-HF+.05)/.14); w.nod=round(kf(p,(0,.30),(.70,.45),(T[0],.40),(T[0]+.10,.05),(HF,.0),(HF+.12,-.35),(c.dur,-.35)),2); sm=p<T[0]+.03
        act(w,p,eyes='open' if sm else 'wide' if p<HF else 'shut',mouth_='shut' if sm else 'u' if p<HF else 'sad',look=(-1.1,.9) if p<.62 else (-1.2,.5) if p<1.62 else (-1.0,.5),turn=-1.1 if p<HF else -1.0,brow=.55 if sm else .95,seed=3,blink=False)
        w.neck.rot=kf(p,(0,-2),(.70,-4),(T[0]+.03,-4),(T[0]+.12,3),(HF,2),(HF+.12,5),(c.dur,4)); w.root.z=.05*math.sin(math.pi*clamp((j-.02)/.18)) if 0<j<.3 else 0.; w.neck.z=.80-.035*fr; w.hip.rot+=4.5*smooth((p-GO)/.2)
        r=ramp(p,.82,HANDON,lambda u:over(u,1.2)); a=math.sin(dist/.20*math.pi); LR=(-.30+.05*a,.46+.02*abs(a),-10,-.02,1.); LC=(-.40,1.00,-160,.06,1.); RR=(.27-.07*a,.46,8-14*a,.05,1.); HL,HR=(-.215,.930,178,.215,1.42),(-.030,.925,190,.205,1.42)
        pose(w,w.armL,*kf(p,(.80,LR),(HANDON,LC),(HF,LC),(HF+.13,HL)),elbow=1 if p>HF else None); pose(w,w.armR,*kf(p,(HF-.02,RR),(HF+.13,HR)))
        for i,pn in enumerate(b.cur[1].panels): q=ramp(p,HANDON-.02,HANDON+.22)*(1-ramp(p,GO,GO+.10)); s_=p-GO-.05; pn.rot=-(9 if i else 4)*q+(0 if s_<0 else 7*(1 if i else .6)*math.exp(-s_*2.4)*math.sin(s_*8))
        # he: contented, sees her, sees the curtain, the hat jumps, points the other way, breathes out
        SH=.96; u=p-SH; k=over(ramp(p,T[0]-.18,T[0]+.04,lambda q:q),1.5) if p>T[0]-.18 else 0.; an=ramp(p,SH,SH+.14)*(1-ramp(p,T[0]-.10,T[0]+.02)); pu=sum(math.exp(-abs(p-q)*9) for q in T); rel=ramp(p,2.10,2.45); fo=kf(p,(GO,1.95),(c.dur-.1,.35))
        hatjump(m,u); tu=kf(p,(0,.4),(.30,.4),(.46,1.9),(GO,1.95)) if p<GO else fo; lk=(1,0) if p<.66 else (1.3,.3) if p<.84 else (1.2,-.1) if p<GO else (1.1,-.7)
        m.nod=round(kf(p,(0,.35),(.3,.35),(.46,-.1),(SH,-.1),(SH+.1,.25),(T[0],.2),(GO,0),(2.6,-.35)),2); act(m,p,eyes='warm' if p<.62 else 'open' if p<SH else 'wide' if p<2.06 else 'shut' if p<2.36 else 'warm',mouth_='smile' if p<.7 else 'shut' if p<SH else 'u' if p<T[0]-.06 else mouth('h2',p-t0) if p<T[1]+.4 else 'o' if p<2.36 else 'smile',look=lk,turn=tu,brow=.2+.8*(SH<p<2.06),seed=8,blink=False)
        m.root.z=.055*math.sin(math.pi*clamp(u/.16)) if 0<u<.16 else 0.; m.hip.sz=1+.03*an-.02*rel*(1-ramp(p,2.6,3.0)); m.hip.rot=-1.5*an+3.5*k*(1-rel)+.8*pu; m.neck.rot=-2*an+2.5*pu*(p>T[0]-.2)-3*rel
        m.bend(m.armL,-8-92*k*(1-rel)-5*pu*(p>T[0]-.2)*(1-rel),6-4*k*(1-rel)); hh=kf(p,(0,(.26,.66)),(SH,(.26,.66)),(SH+.14,(.30,.86)),(T[0]-.05,(.33,.94)),(T[0]+.05,MEGA),(2.1,MEGA),(2.45,(.10,.98)),(c.dur,(.10,.98))); hand_to(m,m.armR,hh[0],hh[1],kf(p,(0,5),(SH,5),(SH+.14,30),(T[0]-.05,120),(T[0]+.05,204),(2.1,204),(2.45,262)),.10,elbow=-1 if T[0]-.12<p<2.28 else None)
        sh.set(p); z=smoother(t/c.dur); cx=-1.30-.10*z; look(S,cx,1.40,4.95-.15*z,.06-.10*z,1.44,.4,fov=38.5,ap=.02,focus=4.4)
    return up
# ------------------------------------------------------------------ close shots: lids, whites, blown cheeks, a pointing finger, a big listening ear
def _is(q,d,c): return abs(q.d-d)<1e-6 and tuple(q.color)==tuple(lin(c))
def lid_eye(s,F,ex,ez,w,lx,lz,R=(.0180,.0215),a=.040,up=.0285,lo=.008,joy=1.,d=.004,lash=1.,fit=None,hl=2):
    """an almond of white between two lids; the pupil can sit in the corner, so that nobody can miss where he looks. joy 0..1: the cheek pushes the lower lid up"""
    a*=w; y0=-.006-.004*joy; lw=-lo+(lo+.002)*joy; U=[(ex-a,ez+y0),(ex-a*.45,ez+y0*.2+up*.80),(ex+a*.1,ez+up),(ex+a*.62,ez+up*.66),(ex+a,ez+y0)]; D=[(ex+a,ez+y0),(ex+a*.45,ez+lw-.004),(ex-a*.10,ez+lw),(ex-a*.5,ez+lw-.004),(ex-a,ez+y0)]
    g=clip(poly([tuple(q) for L in (U,D) for q in curve(L,8,.5,False)]),s.facep.g if hasattr(s,'hf0') else ell(0,s.ZC,s.R-.003,s.R-.003))
    if g.is_empty: return
    s.S(F,g,'#fffaf0',d=d,th=.003,wob=0,bevel=.3); px,pz=ex+lx*.0185*w,ez+.006+lz*.010; q=clip(ell(px,pz,R[0]*max(.66,w),R[1]),g.buffer(.0015))
    if not q.is_empty: s.S(F,q,INKC,d=d+.004,th=.002,wob=0,gcon=.02)
    for x,z,r,gl in ((-.0056,.0070,.0056,.14),(.0052,-.0076,.0028,.08))[:hl]:
        h=clip(ell(px+x*w,pz+z,r),g)
        if h.area>1e-6: s.S(F,h,'#fff8ec',d=d+.007,th=0,wob=0,emi='#ffffff',glow=gl,flags=0)
    trim=lambda q:clip(q,fit) if fit is not None else q      # nothing of the eye may stand out over the outline of the face
    s.S(F,trim(stroke(U,[lash*v for v in (.005,.0110,.0115,.0095,.005)])),INKC,d=d+.005,th=.002,wob=0); s.S(F,trim(stroke(D,[.003,.0055,.0055,.003])),'#9a5f42',d=d+.0055,th=.001,wob=0)
class Hus(Hub):
    """Hub for the close shots. eyes='sly': smiling lids with a white and a pupil that can sit in the corner; 'slywink': the same, but the eye s.winks (1 right, -1 left) is shut; 'peep': one eye wide open, the other (s.winks) still squeezed; 'keen': attentive, the lids do not smile.
    mouth='grin': the broad open smile"""
    def draw_face(s):
        e=s.eyes; side=e=='wide' and abs(s.turn)>1.6; own=side or e in('sly','slywink','peep','keen'); F=s.feat; mo=s.mouth; br0=s.brow
        if own: s.eyes='smile'; s.brow+=1.2*side
        if mo=='grin': s.mouth='shut'
        super().draw_face(); s.eyes=e; s.mouth=mo; s.brow=br0; th=math.radians(max(-84,min(84,s.turn*s.DEG))); nu=s.nod*.050; lx,lz=s.look
        if own: F.sheets[:]=[q for q in F.sheets if not _is(q,.004,INKC)]
        if mo=='grin':
            F.sheets[:]=[q for q in F.sheets if not _is(q,.014,'#8f4338')]; mx,mz,mc=ball(0,.056,s.R,s.ZC,th,nu); w=max(.45,abs(mc)); g=blob([(mx-.066*w,mz+.024,1),(mx-.030*w,mz+.012),(mx,mz+.010),(mx+.030*w,mz+.012),(mx+.066*w,mz+.024,1),(mx+.046*w,mz-.018),(mx,mz-.036),(mx-.046*w,mz-.018)]); disc=ell(0,s.ZC,s.R-.003,s.R-.003); g=clip(g,disc)
            s.S(F,g,'#6f211b',d=.014,th=.002,wob=0); s.S(F,clip(ell(mx,mz-.034,.036*w,.024),g.buffer(-.004)),'#d2655b',d=.016,th=0,wob=0,flags=0); s.S(F,clip(poly([(mx-.052*w,mz+.03),(mx+.052*w,mz+.03),(mx+.044*w,mz+.001),(mx,mz-.004),(mx-.044*w,mz+.001)]),g.buffer(-.003)),'#fff6e6',d=.0165,th=0,wob=0,flags=0)
        if not own: return
        for k in (-1,1):
            ex,ez,c=ball(k*.080,.222,s.R,s.ZC,th,nu); w=max(.42,c)
            if c<.10: continue
            if e=='slywink' and k==getattr(s,'winks',1): s.S(F,stroke([(ex-.034*w,ez-.012),(ex,ez+.012),(ex+.034*w,ez-.012)],[.006,.014,.006]),INKC,d=.004,th=.002,wob=0)
            elif e=='peep' and k==getattr(s,'winks',1): s.S(F,stroke([(ex+k*.028*w,ez+.018),(ex-k*.022*w,ez),(ex+k*.028*w,ez-.018)],[.007,.013,.007],tension=.2),INKC,d=.004,th=.002,wob=0)
            elif e=='peep': s.S(F,ell(ex,ez+.004,.037*w,.041),'#fffaf0',d=.004,th=.004,wob=0,bevel=.4); px,pz=ex+lx*.018*w,ez+.004+lz*.018; s.S(F,ell(px,pz,.0150*max(.62,w),.0170),INKC,d=.008,th=.002,wob=0,gcon=.02); s.S(F,ell(px-.005,pz+.006,.0050),'#fff8ec',d=.011,th=0,wob=0,emi='#ffffff',glow=.12,flags=0)
            elif side:   # wide open, seen from the side: the round of the head cuts the far eye
                disc=ell(0,s.ZC,s.R-.002,s.R-.002); wh=clip(ell(ex,ez+.004,.037*w,.041),disc); s.S(F,wh,'#fffaf0',d=.004,th=.004,wob=0,bevel=.4); px,pz=ex+lx*.018*w,ez+.004+lz*.018; g=clip(ell(px,pz,.0150*max(.62,w),.0170),wh.buffer(.002)); s.S(F,g,INKC,d=.008,th=.002,wob=0,gcon=.02); h=clip(ell(px-.004*w,pz+.006,.0050*max(.6,w)),wh); h.area>1e-6 and s.S(F,h,'#fff8ec',d=.011,th=0,wob=0,emi='#ffffff',glow=.12,flags=0)
            else: lid_eye(s,F,ex,ez,w,lx,lz,**(dict(joy=0.,up=.031) if e=='keen' else {}))
class HusP(Hus):
    """Hus for s5h and s5i, when the head is almost in profile. The far eye sits inside the round of the face, beside the bridge of the nose, with a thin lash"""
    def draw_face(s):
        e=s.eyes; own=e in('sly','keen','wide','smile','slywink') and abs(s.turn)>1.02; F=s.feat; th=math.radians(max(-84,min(84,s.turn*s.DEG))); nu=s.nod*.050; lx,lz=s.look; mo=s.mouth
        s.eyes='smile' if own else e; super().draw_face(); s.eyes=e
        disc=ell(0,s.ZC,s.R-.003,s.R-.003)
        if own: F.sheets[:]=[q for q in F.sheets if not _is(q,.004,INKC)]
        else: return
        for k in (-1,1):
            ex,ez,c=ball(k*.080,.222,s.R,s.ZC,th,nu); w=max(.42,c)
            if c<.10: continue
            far=c<.5; a=.040*w
            if far: lim=math.sqrt(s.R**2-(ez-s.ZC)**2)-.006-a; ex=max(-lim,min(lim,ex))
            l=.62 if far else .82
            if e=='smile' or e=='slywink' and k==getattr(s,'winks',1): s.S(F,clip(stroke([(ex-.032*w,ez-.012),(ex,ez+.013),(ex+.032*w,ez-.012)],[.006*l,.013*l,.006*l]),disc),INKC,d=.004,th=.002,wob=0)
            elif e=='wide': wh=clip(ell(ex,ez+.004,.037*w,.041),disc); s.S(F,wh,'#fffaf0',d=.004,th=.004,wob=0,bevel=.4); px,pz=ex+max(lx,-1.)*.018*w,ez+.004+lz*.018; s.S(F,clip(ell(px,pz,.0155*max(.62,w),.0175),wh.buffer(.001)),INKC,d=.008,th=.002,wob=0,gcon=.02); s.S(F,clip(ell(px-.003,pz+.006,.0050*max(.7,w)),wh),'#fff8ec',d=.011,th=0,wob=0,emi='#ffffff',glow=.12,flags=0)
            else: lid_eye(s,F,ex,ez,w,lx,lz,lash=l,fit=disc,hl=1 if far else 2,**(dict(joy=0.,up=.031) if e=='keen' else {}))
class Wih(Wif):
    """Wif for the close shots: s.puff 0..1 blown cheeks, more eyes: squeeze, sly"""
    def __init__(s,*a,**k): s.puff=0.; super().__init__(*a,**k)
    def draw_face(s):
        e=s.eyes; pf=s.puff; own=e in('squeeze','sly')
        if own: s.eyes='smile'
        super().draw_face(); s.eyes=e; F=s.feat; th=math.radians(max(-70,min(70,s.turn*s.DEG))); nu=s.nod*.055; lx,lz=s.look
        if own: F.sheets[:]=[q for q in F.sheets if not _is(q,.004,INKC)]
        for k in (-1,1):
            ex,ez,c=ball(k*.092,.232,s.R,s.ZC,th,nu); w=max(.45,c)
            if c>.10 and e=='squeeze': s.S(F,stroke([(ex+k*.032*w,ez+.020),(ex-k*.024*w,ez-.001),(ex+k*.032*w,ez-.020)],[.007,.013,.007],tension=.15),INKC,d=.004,th=.002,wob=0)
            if c>.10 and e=='sly': lid_eye(s,F,ex,ez,w,lx,lz,R=(.0175,.0200),a=.038,up=.026)
            if pf>.02:
                x,z,c=ball(k*.165,.112,s.R,s.ZC,th,nu)
                if c>.02: s.S(F,ell(x+k*.012*pf,z,(.082+.052*pf)*max(.45,c),.080+.030*pf),s.skin,d=-.0035,th=.006,wob=0,bevel=.8,round=.02); s.S(F,ell(x+k*.018*pf*max(.3,c),z+.018-.006*pf,(.058+.022*pf)*max(.35,c),.044+.018*pf),mix(BLUSH,'#e0503c',.25*pf),d=.0025,th=.003,wob=0,bevel=.4,round=.02,trans=.2)
def puffed(p,v):
    """blow up her cheeks"""
    v=round(max(0.,v),2)
    if p.puff!=v: p.puff=v; p._st=None
def waist(p,rot,zp=.6,x=0.,z=0.): r=math.radians(rot); p.hip.rot=rot; p.hip.x=x+math.sin(r)*zp; p.hip.z=z+zp*(1-math.cos(r))   # bow from the waist
def sink(p,y):
    """knees bend: the coat comes down over the legs, the feet stay where they are"""
    p.root.z=-y
    for l in p.legs: l.z=l._z+y
def pose(p,arm,x,z,ang,d=None,s=1.,elbow=None):
    """hand_to with the size of the hand: a key pose that kf() can blend"""
    hand_to(p,arm,x,z,ang,d,elbow); arm['hand'].sx=arm['hand'].sz=s
def finger(p,arm,L=.07,w=None):
    """raised index finger (continues the hand)"""
    w=w or (.034 if p.H<1.6 else .040); n=arm['hand'].node(d=.004); p.S(n,stroke([(-.004,-.045),(.0,-.05-L*.6),(.002,-.05-L)],[w*1.1,w,w*.86]),mix(p.skin,SKIN2,.35)); return n
def bigear(p,side=1,k=1.35):
    """a big listening ear on one side of his head"""
    n=p.head.node(x=side*.232,z=.17,d=.006); p.S(n,ell(side*.012,0,.052*k,.066*k,side*-12),SKIN2,d=0,bevel=1.4); p.S(n,ell(side*.010,-.002,.028*k,.040*k,side*-12),mix(SKIN2,'#9c5a3c',.45),d=.006,th=0,wob=0,flags=0); return n
def steps_of(c,dist,step,a,b,name,gain=.5,pan=0.,note=''):
    """a foot lands whenever the distance walked passes (k+1/2) steps"""
    k0=None
    for i in range(int(a*24),int(b*24)+1):
        k=math.floor(dist(i/24)/step-.5)
        if k0 is not None and k!=k0: c.snd(name,i/24,gain,pan,note)
        k0=k
# ================================================================ s5e
TALK5=dict(hb=(-.50,3.40),w=(.72,2.30),steps_up=.36,finger=.36,hears=.44,he_turns=.62,bend=(1.95,2.45),ear=2.42,puff=3.12,gives_up=3.5)      # TALK of s1e seen from the other side: x mirrored, he is the near one
@shot('s5e',exp=1.10)
def s5e(c):
    """replay of s1e from the other side: HB near and left, W far and right. Same gestures at the same times, but now we see his eyes: he hears every word (.44), enjoys it, plays deaf for her (2.6), shares the joke with us (3.2), and when she sighs his look falls on the slip in her hand (3.5): that leads into s5f"""
    c.spp=(16,64)      # blurred edges: fewer samples leave boiling sand
    K=TALK5; S=c.S; a=across(S,poster='불조심',wallx=.1); TW=c.syl('w1'); T3=c.syl('h3'); B0,B1=K['bend']; E=K['ear']; PF=K['puff']; GU=K['gives_up']
    m=Hus(S,x=K['hb'][0],d=K['hb'][1],ppu=900); er=bigear(m,1); finger(m,m.armL); w=Wih(S,x=K['w'][0],d=K['w'][1],ppu=900); fi=Hush(w,w.armL,side=1); slip(w,w.armR['hand'],w=.15,h=.19,word=PHARM,t=1.,flip=True)      # the slip is still in her other hand, and now it can be read
    a.tree.x=2.55; sg=Sign(S,'국밥','song-myung-400',.88,1.92,.9,1.02,.40,size=.35,seed=51,color='#ff8c3a'); sg.set(.62,1.)
    key=face_light(S,-.35,1.65,5.6,1.75,r=.5,range=4); face_light(S,1.15,1.35,3.7,1.7,r=.4,range=2.2)
    st=lambda t:.46*(1-out(t/.36,1.7)); steps_of(c,lambda t:.46-st(t),.20,0,.5,'step_rubber',.7,.3); c.snd('gasp',.02,.45,-.3,'he draws breath for the next sign, as in s1e'); c.snd('cloth',B0+.1,.5,-.3,'his coat creaks when he bows'); c.snd('puff',PF,.5,.3,'W: blows up her cheeks'); c.snd('sigh',GU,.7,.3,'W: lets the air out, gives up')
    HUSH=(-.138,.738,178,.125,1.12); SAY=(-.142,.664,180,.125,1.12); WAIT=(-.118,.734,180,.125,1.12); DOWN=(-.300,.420,4,.03,1.); ARM0=(-.445,1.625,212,-.034,1.08); SIDE=(-.268,.64,360,-.034,1.); EAR=(.345,1.330,174,.150,1.22); SIDER=(.268,.64,0,-.034,1.)
    def up(t):
        p=twos(t)
        # she: exactly as in s1e
        x=st(p); w.root.x=K['w'][0]+x; stand(w)
        if p<.36: walk(w,p,.46-x,step=.20,sway=5,legs=18)
        tip=ramp(p,.30,.42)*(1-ramp(p,1.75,2.0)); near=ramp(p,2.05,2.45); hit=(p>=T3[0])*math.exp(-max(0,p-T3[0])*2.2)*(1-ramp(p,3.05,3.2)); pf=over(ramp(p,PF,PF+.26,lambda x:x),1.5)*(1-ramp(p,GU,GU+.16)); de=ramp(p,GU+.02,GU+.30)
        w.root.z=.030*tip*(1 if p<1.0 else .7+.3*abs(math.sin((p-.93)*9))); w.hip.rot-=-4.5*tip+3.5*near*(1-de)+2.5*hit; w.hip.sz=1+.022*pf-.024*de+.003*math.sin(p*2.4); w.neck.z=.80+.012*pf-.022*de; w.neck.rot=-(-3*tip+4*near*(1-de)+3*hit+5*de)
        wag=11*math.sin((p-.98)*16)*ramp(p,.95,1.05)*(1-ramp(p,1.72,1.9)); hx,hz,ha,hd,hs=kf(p,(.10,DOWN),(.36,HUSH),(.80,HUSH),(.98,SAY),(1.82,SAY),(2.08,WAIT),(GU+.04,WAIT),(GU+.30,DOWN)); pose(w,w.armL,hx,hz,ha-wag,hd,hs); fi.set(.20<p<GU+.14); pose(w,w.armR,.300+.004*math.sin(p*2.4),.575+.012*hit-.03*de,-(176+7*hit-6*de),.085)
        ey='squeeze' if T3[0]+.04<p<3.06 else 'shut' if GU+.10<p<GU+.26 else 'wide' if 2.36<p<=T3[0]+.04 else 'open'
        nod(w,kf(p,(.0,.25),(.36,.4),(2.0,.4),(2.4,.0),(GU,.0),(GU+.26,-.55))); puffed(w,pf); act(w,p,eyes=ey,mouth_=mouth('w1',p-c.at('w1')) if p<2 else 'shut' if p<GU else ('u' if p<GU+.16 else 'sad'),look=kf(p,(.0,(-1.2,1.0)),(1.95,(-1.2,1.1)),(2.4,(-1.4,.4)),(GU,(-1.4,.3)),(GU+.24,(0,-.6))),turn=kf(p,(0,-1.0),(2.45,-1.0),(GU,-.95),(GU+.26,.05)),brow=kf(p,(0,-.2),(.36,-1.0),(1.9,-.9),(2.4,.5),(PF,-.6),(PF+.2,-1.1),(GU,-1.1),(GU+.2,.35)),seed=5,blink=.9<p<2.2)
        # he: about to shout the next sign, hears her - the eyes go to her first, then the head -, enjoys every word, then plays deaf
        up_=1-ramp(p,.60,1.0); SS=TW[0]; br_=ramp(p,-.10,SS-.02)*(1-ramp(p,.66,.98)); st_=spring(p-SS+.04,2.6,5.5)*(p<1.4); an=ramp(p,B0-.14,B0)-ramp(p,B0,B0+.14); b=over(ramp(p,B0,B1),1.1); cu=ramp(p,E-.20,E); pu=sum(math.exp(-abs(p-q)*8) for q in T3); H=K['hears']; us=ramp(p,3.10,3.24)
        stand(m); m.armL['up'].d=-.034; m.bend(m.armL,-(kf(p,(-.12,78.),(SS-.04,151.),(.66,149.),(.84,62.),(1.0,7.),(1.12,10.),(1.24,8.))-9*st_),-(kf(p,(-.12,16.),(SS-.04,-13.),(.66,-11.),(.84,26.),(1.0,2.),(1.12,-9.),(1.24,-6.))+7*st_),-kf(p,(.66,0.),(.84,-14.),(1.04,4.),(1.2,0.))); waist(m,1.5*up_+1.4*br_+2*an-23*b-1.6*pu,.55); sink(m,-.02*an+.135*b-.012*br_); m.hip.sz=1+.010*an+.020*br_-.012*max(0,st_)+.003*math.sin(p*2)      # the arm: the same move as in s1e, mirrored
        pose(m,m.armR,*kf(p,(E-.24,SIDER),(E,EAR),f=lambda u:over(u,1.1)),elbow=-1); m.neck.rot=-1.5*up_+2*an-7*b-2.5*pu+5*us-1.5*math.sin((p-3.1)*5)*(p>3.1); er.sx=er.sz=max(.01,.62+.38*over(cu,2.4)); er.visible=p>E-.12; m.hat.rot=2.5*pu
        nod(m,kf(p,(0,.5),(H+.1,.4),(.74,-.12),(1.55,-.15),(B0,.1),(B1,-.1),(3.1,-.1),(3.3,.05)))
        tu=kf(p,(H+.04,-.55),(.76,.95),(1.50,1.0),(1.64,.35),(1.86,.35),(B1,.80),(3.06,.80),(3.18,.55),(3.44,.55),(3.58,.95)); lk=kf(p,(H-.04,(-1.,.6)),(H+.05,(1.25,-.25)),(1.48,(1.25,-.45)),(1.58,(-.30,0)),(1.86,(-.30,0)),(1.98,(1.2,-.3)),(3.04,(1.2,-.3)),(3.12,(-.70,.1)),(3.42,(-.70,.1)),(3.52,(1.25,-1.1)))
        ey='open' if p<H else 'wide' if p<H+.20 else 'sly' if p<B0+.10 else 'open' if p<3.08 else 'slywink' if 3.17<=p<3.42 else 'sly' if p<3.50 else 'open'
        act(m,p,turn=tu,look=lk,eyes=ey,mouth_='smile' if p<.08 else 'u' if p<SS-.01 else 'shut' if p<.70 else 'smile' if p<B0 else 'shut' if p<c.at('h3') else mouth('h3',p-c.at('h3'),'smile') if p<3.54 else 'shut',brow=kf(p,(H,.0),(H+.08,.9),(.70,.7),(.90,.15),(1.50,.15),(1.62,.7),(B0,.4),(B1,1.),(3.03,1.),(3.16,.3),(3.44,.3),(3.60,.95)),seed=1,blink=.9<p<1.4)
        key.power=1.8-.45*b; z=smoother(t/c.dur); q=-.09+.25*smooth((t-.7)/2.2); look(S,q,1.30-.06*z,7.0-.18*z,q,1.30-.07*z,2.6,fov=32,ap=.018,focus=3.6-.18*z)
    return up
# ================================================================ s5h
def blankbag(p,ppu=760):
    """the back of the pharmacy bag: crumpled white paper. The print of the other side shines through, pale and mirrored: the capsule and "식후 30분" """
    n=medicine(p,ppu=ppu,blank=True); n.sheets.pop(1); q=n.sheets[0]; q.color=lin('#fffdf6'); n.sheet(poly([(-.249,-.318),(.249,-.318),(.196,-.246),(-.196,-.246)]),'#f8f4ea',d=.004,th=.004,ppu=ppu,wob=.001,flags=0)
    W,H,Z=500,600,1000; m=glyph.text((W,H),'식후 30분','jua-400',.125*Z,1.,seed=5,y=H/2+.01*Z)[:,::-1]; k,o=[np.zeros((H,W),np.float32) for _ in range(2)]
    for a,g in zip((k,o),capsule()):
        for q_ in polys(g): cv2.fillPoly(a,[np.round([(W/2-x*Z,H/2-z*Z) for x,z in r_.coords]).astype(np.int32) for r_ in (q_.exterior,*q_.interiors)],1)
    m=np.maximum(m,o)
    for a,cl,u in ((m,'#2b4a7c',.40),(k,'#c8402f',.42)): h=n.sheet(None,cl,rect=(-W/2/Z,-H/2/Z,W/2/Z,H/2/Z),d=.0035,th=0,flags=0); h.alpha=mask_tex(cv2.GaussianBlur(np.ascontiguousarray(a,np.float32),(0,0),4.)*u)
    inked(q,ppu,lambda line,dot:[line([(-.245,.02),(-.205,.035),(-.180,.012)],.0035),line([(-.245,-.06),(-.215,-.045)],.003),line([(.245,.03),(.205,.052)],.0035),line([(.245,-.05),(.21,-.03),(.19,-.05)],.003)],'#cfc6b4'); return n
ROOM5=dict(hb=(.83,2.50),w=(-1.02,1.25),table=(-.21,1.75),lamp=(-.245,-.66),sees=.46,pill_at_lips=.95,shout=1.10,pill_stops=1.13,pill_down=(2.45,2.85),smiles=2.66)      # ROOM1 of s1f, 2.0 s later, seen from his place: he is near and large on the right, she sits across the table
@shot('s5h',exp=1.05)
def s5h(c):
    """replay of s1f, over his shoulder. The bag he holds up shows us its back: white paper, the print shines through mirrored. He never looks at it: his eyes go over its edge to her. The pill is on its way to her lips, the rice stands untouched and steaming; he sees it (.46), breathes in, 'after the meal!' (1.10); she stops (1.13), looks at the rice, puts the pill down (2.45-2.85); his eyes smile (2.7)"""
    from s1 import meal,pill,glass_in
    SH_=.30; late=lambda q:q/1.3 if q<1.3 else q-SH_      # the times below are those of s1f; the calm beginning is told a little slower
    K=ROOM5; S=c.S; T=[q-SH_ for q in c.syl('h4')]; HIT=T[0]; PD=K['pill_down']; SE=K['sees']; SM=K['smiles']; r=room(S,cal='21',lampk=1.); r.cal.visible=False; S.skyn.x,S.skyn.z=-2.0,.22;      # (the moon stands in the window from here too)
    tn=r.table.parent; tn.x,tn.d=K['table']; ln=r.lamp.parent; ln.x,ln.d=K['lamp']
    me=meal(r.table); me.glass.visible=False; w=Wih(S,x=K['w'][0],d=K['w'][1],ppu=640,bt=.4); w.sit(); pl=pill(w,w.armR['hand'],1.9); w.S(pl,stroke([(-.031,.008),(-.020,.011),(-.007,.011)],[.004,.008,.004]),'#ffe3d6',d=.0065,th=0,wob=0,emi='#ffffff',glow=.22,flags=0); gl=glass_in(w,w.armL['hand'])
    ST=[q for q in me.sheets if tuple(q.b)==(-.07,0,.07,.28)]; me.kids[0].x=-.350      # her rice: free of her face and of the hand with the pill
    for q in ST[2:]: q.glow=.24
    STEAM=[]; hh,ww=240,120; yy,xx=np.mgrid[0:hh,0:ww]; v_=1-yy/hh      # thicker curls over her rice, in front of the dark wall between her hair and the lamp
    for k in range(3): mid=ww/2+ww*.20*np.sin(v_*5.6+k*2.1)*(.35+v_); q=me.sheet(None,'#fff6e6',rect=(-.075,0,.075,.34),d=-.02+.01*k,th=0,flags=NOAO,emi='#ffe2b4',glow=.42,glowlo=1.); q.alpha=mask_tex((np.exp(-((xx-mid)/(ww*(.050+.045*v_)))**2)*np.clip(v_/.16,0,1)*np.clip((1-v_)/.45,0,1)*.62).astype(np.float32)); STEAM.append(q)
    m=HusP(S,x=K['hb'][0],d=K['hb'][1],ppu=900,bt=-1.); m.sit(); bn=m.hip.node(d=.25); bag=blankbag(bn); aL,aR=Limb(m,-1,d=.05),Limb(m,1,d=.085); aR.up.x=.18; aR.P=(.18,1.20); m.armL['up'].visible=m.armR['up'].visible=False
    th=[bn.sheet(stroke([(k*.262,-.012),(k*.222,.004),(k*.176,.010)],[.050,.047,.036]),mix(m.skin,SKIN2,.3),d=.016,th=.02,ppu=900,bevel=1.3) for k in (-1,1)]
    for q in th+bag.sheets: q.flags|=PUPPET
    LP=(.62,.40); r.fill.power=5.2; r.lamp.a.color=r.lamp.b.color='#ffb868'; key=face_light(S,-.1,1.55,4.6,2.7,r=.45,range=4.); kw=face_light(S,-.75,1.20,3.1,1.7,r=.35,range=2.6); pap=face_light(S,-.05,1.35,4.3,1.5,color='#fff1dc',r=.4,range=2.2)
    sh=Shout(S,'식후삼십분',T,(.42,1.10),[(.005,1.535,.28,-5),(.278,1.545,.28,4),(-.318,1.175,.26,5),(-.045,1.185,.26,-4),(.222,1.170,.26,5)],d=1.7,hold=.45)
    for x in T: c.snd('pop',x+SH_,1.,.2)
    c.snd('paper',.06,.35,.3,'he holds the bag up'); c.snd('paper',HIT+.03+SH_,.9,.3,'the bag rattles with the shout'); c.snd('tap',HIT+.06+SH_,.5,-.1,'the dishes hop on the table'); c.snd('tap',PD[1]-.03+SH_,.4,-.4,'she puts the pill down on the table')
    TABLE=(.205,.672,322,.20,1.); LOW=(.225,.590,202,.125,1.); LIPS=(.176,.770,236,.135,1.); STOP=(.182,.688,207,.135,1.)
    def up(t):
        cam=smoother(t/c.dur); p=late(twos(t)); t=late(t); u=p-HIT; pu=sum(math.exp(-(p-x)*8)*(p>=x) for x in T); fl=(-1)**int(round(p*12)); inh=ramp(p,.80,1.02)*(1-ramp(p,1.06,1.14))
        # ---------- he: eyes over the edge
        see=over(ramp(p,SE-.04,SE+.20),1.5); joy=ramp(p,SM,SM+.30); ok=math.sin(math.pi*clamp((p-SM-.18)/.42))
        bx,bz,br,bs=kf(p,(0,(-.60,1.040,6.,1.10)),(.30,(-.555,1.045,3.,1.06)),f=lambda q:over(q,1.3)); bn.x=bx; bn.z=bz+.015*inh+.010*pu*fl-.018*joy; bn.yaw=-30; bn.sx=bn.sz=bs*(1+.03*pu); bn.rot=br+3.6*pu*fl-2*inh+1.5*joy
        stand(m); m.hip.sz=1+.020*inh+.004*math.sin(p*2.3); m.hip.rot=1.5*see-2.*inh+2.2*pu; m.neck.z=1.265+.022*see+.012*inh-.012*joy; m.neck.x=-.012*see; m.neck.rot=3.*see-6*inh+4.5*pu+2.*joy-5.*ok; m.hat.rot=2.*pu*fl; m.hat.z=.385+.035*spring(u,2.6,5)*(u>0); nod(m,-.10*(1-see)-.35*ok+.15*joy)
        act(m,p,turn=-2.3+.15*inh,look=(-1.25,-.15) if p<PD[0] else (-1.2,-.45) if p<PD[1]+.1 else (-1.2,-.1),eyes='keen' if p<SE else 'wide' if p<1.04 else 'keen' if p<SM else 'smile' if SM+.42<=p<SM+.60 else 'sly',mouth_='shut' if p<SE+.10 else 'u' if u<0 else mouth('h4',p-c.at('h4')+SH_,'shut') if p<SM else 'smile',brow=.15+.85*see*(1-ramp(p,SM-.05,SM+.15)*.5),blink=False)
        cy,sy=math.cos(math.radians(30)),math.cos(math.radians(bn.rot)); g=lambda k:(bn.x+k*.262*bn.sx*cy,bn.z+k*.262*bn.sx*math.sin(math.radians(bn.rot))-.012); lx,lz=g(-1); rx,rz=g(1); aL.set(-.52,1.02,lx-.030,lz+.01,-70,1.1); aR.set(-.01,.955,rx+.035,rz-.015,-82,1.12)
        # ---------- she: the pill, the shout, the rice, the pill goes down
        w_=kf(p,(-.05,(.215,.622,198,.125,1.)),(.12,LOW),(K['pill_at_lips'],LIPS)) if u<0 else kf(p,(HIT,LIPS),(HIT+.12,STOP),(PD[0],STOP),(PD[0]+.10,(.215,.735,250,.150,1.)),(PD[1],TABLE)); pose(w,w.armR,w_[0]+.004*fl*(0<u<.5),w_[1],*w_[2:]); pl.rot=38*ramp(p,PD[1]-.14,PD[1])      # it lies down flat on the table
        gz=.55-.03*ramp(p,2.4,2.8); pose(w,w.armL,-.135,gz+.02*math.exp(-max(0,u)*6)*(u>=0),84,.085); gl.rot=-84+7*spring(u,2.6,4)
        back=ramp(p,.10,.78)*(u<0); hit=0 if u<0 else math.exp(-u*3.2); rice=ramp(p,T[2],T[2]+.16)-ramp(p,T[4]+.02,T[4]+.16); dn=ramp(p,PD[0]+.02,PD[0]+.22)
        nod(w,.45*back-.45*(1-back)*(u<0) if u<0 else .25*hit-.55*rice-.6*dn)
        act(w,p,eyes='open' if p<.42 else 'shut' if u<0 else 'wide' if u<.55 else 'open',look=(.8,-1.3) if p<.42 else (1.3,.35) if p<T[2]-.04 else (.9,-1.4) if p<T[4] else (1.3,.3) if p<PD[0] else (1.0,-1.5),mouth_='shut' if p<.45 else 'o' if p<.62 else 'a' if u<.40 else 'u' if u<.78 else 'shut' if p<PD[0] else 'sad',turn=kf(p,(0,.42),(.5,.30),(HIT,.30),(HIT+.10,.75),(T[2],.75),(T[2]+.16,.85),(T[4],.85),(T[4]+.14,.75),(2.5,.75),(2.7,.80)),brow=.3+.7*hit,seed=5,blink=p>T[4]+.1)
        w.neck.rot=-5*(1-back)*(u<0)+9*back+(-7*rice-6*dn+5*hit if u>=0 else 0); w.hip.rot=4.5*hit*(u>=0)-1.5*rice+1.0*back; w.hip.z=.030*math.sin(math.pi*clamp(u/.18)); breathe(w,p); w.hf.rot=3.0*hit*(u>=0)+1.6*spring(u,3.,3.5)
        for q in (w.hairb,w.head.sheets[1]): q.rot=2.4*hit*(u>=0)
        # ---------- the lamp shade, the dishes and the steam feel the shout
        js=sum(spring(p-x,3.1,6.5) for x in T); jz=sum(math.sin(math.pi*clamp((p-x)/.17))*(p>x) for x in T)
        for q in (r.lamp.shade,r.lamp.sheets[3]): q.rot=9*js; q.x=.40*math.sin(math.radians(q.rot)); q.z=.060*jz
        r.lamp.set(1.+.16*js); r.lamp.a.power*=LP[0]/1.6; r.lamp.b.power*=LP[1]/.88; me.z=r.table.h+.006+.010*jz; bl=min(.34,.45*sum(math.exp(-(p-x)*4)*(p>=x) for x in T)); me.steam(p,bl*.5); sh.set(p)
        for q in ST[:2]: q.visible=False
        for k,q in enumerate(STEAM): u_=p*(.9+.13*k)+k*2.2; q.x=-.285+.055*(k-1)+.014*math.sin(u_*1.9)-.05*bl; q.z=.15+.012*math.sin(u_*1.3); q.sx=(1 if k%2 else -1)*(1.+.22*math.sin(u_*2.3)); q.sz=.86+.12*math.sin(u_*1.6+1)-.5*bl; q.rot=5*math.sin(u_*1.5)+30*bl
        # ---------- the focus goes along his look: from the blank paper to her, and back to his eyes
        z=cam; look(S,.55-.03*z,1.02,5.55-.18*z,.05+.02*z,1.0,1.5,fov=40,ap=.013,focus=kf(t,(0,3.05),(.35,3.05),(.72,4.25),(2.55,4.1),(3.0,3.1)))
    return up
# ================================================================ s5i
def star(r,n=5,q=.46): return poly([(math.cos(math.radians(90+i*180/n))*r*(1 if i%2==0 else q),math.sin(math.radians(90+i*180/n))*r*(1 if i%2==0 else q)) for i in range(2*n)]).buffer(-r*.05).buffer(r*.11)
class Bang:
    """scraps of paper that fly from one point at t0 and fall; a pure function of t. P: (shape, colour, angle, speed, size, spin)"""
    def __init__(s,parent,at,t0,P,d=0.,g=3.4,life=.95,ppu=520,emi=.25,drag=3.2):
        s.at,s.t0,s.g,s.k,s.L=at,t0,g,drag,[]
        for i,(sh,col,a,v,k,w) in enumerate(P): q=parent.sheet(sh,col,d=d+.006*i,ppu=ppu,wob=0,th=.012,bevel=1.2,emi=col,glow=emi,glowlo=1.,flags=CAST|PUPPET); s.L.append((q,math.cos(math.radians(a))*v,math.sin(math.radians(a))*v,k,w,life*(.82+.18*((i*7)%5)/4))); q.visible=False
    def set(s,t):
        u=t-s.t0
        for q,vx,vz,k,w,L in s.L:
            q.visible=0<=u<L
            if q.visible: f=(1-math.exp(-s.k*u))/s.k; q.x=s.at[0]+vx*f; q.z=s.at[1]+vz*f-.5*s.g*max(0,u-.10)**2; q.rot=w*f; q.sx=q.sz=k*over(min(1,(u+.03)/.10),1.6)*(1-smooth((u/L-.70)/.30))+1e-3
def squat(S,x,d,ppu=700):
    """the knees of an old man who squats in the lane (trousers and shoes), in front of the coat. n.set(k): k 0..1 how far he is down"""
    n=S.node(x=x,d=d); n.K=[]
    for k,sx in ((-1,-.255),(1,.245)):
        q=n.node(x=sx,d=.075+.012*k); a=q.sheet(blob([(-.085,-.02,1),(-.105,.16),(-.112,.36),(-.085,.49),(.0,.535),(.085,.49),(.108,.36),(.098,.16),(.085,-.02,1)]),'#5a534d',d=0,ppu=ppu,th=.04,bevel=1.5,round=.03); inked(a,ppu,lambda line,dot,k=k:[line([(k*.08,.44),(k*.02,.40),(-k*.04,.41)],.007),line([(k*.09,.33),(k*.03,.31)],.006),line([(-k*.02,.24),(-k*.01,.05)],.006)],'#37322e'); b=q.sheet(blob([(-.10,.0,1),(-.11,.05),(-.06,.105),(.05,.11),(.10,.06),(.10,.0,1)]),'#3a2a27',d=.02,ppu=ppu,th=.03,bevel=1.4); q.k=k
        for z in (a,b): z.flags|=PUPPET
        n.K.append(q)
    def set_(k):
        n.visible=k>.05
        for q in n.K: q.sz=.25+.75*k; q.x=q.k*(.16+.09*k)
    n.set=set_; return n
def swing(p,arm,k,rest,x,z,ang,d=None,s=1.,elbow=None):
    """like pose(), but the arm gets there in an arc from the shoulder. k 0..1; rest = its angles (up,lo,hand) when it hangs"""
    pose(p,arm,x,z,ang,d,1+(s-1)*clamp(k),elbow); w=lambda v:(v+180)%360-180; n=(arm['up'],arm['lo'],arm['hand']); u=n[0].rot
    if arm is p.armL and u>20: u-=360
    p.bend(arm,rest[0]+(u-rest[0])*k,rest[1]+(w(n[1].rot)-rest[1])*k,rest[2]+(w(n[2].rot)-rest[2])*k)
class Limb:
    """an arm of his with a free elbow and a free wrist (both in the space of the hip): a part that points at us simply gets shorter. For the squat, where the elbows rest on the knees"""
    def __init__(s,p,side,w=.115,L1=.30,L2=.27,color='#b48c5e',cuff='#8f6c45',d=.15):
        h=p.hip; s.L1,s.L2,s.P=L1,L2,(side*.235,1.20); s.up=h.node(x=s.P[0],z=s.P[1],d=d); p.S(s.up,stroke([(0,.02),(0,-L1*.5),(0,-L1)],[w*1.05,w,w*.92]),color,d=0)
        s.lo=h.node(d=d+.014); p.S(s.lo,stroke([(0,.01),(0,-L2*.5),(0,-L2)],[w*.92,w*.9,w*.86]),color,d=0); p.S(s.lo,rrect(-w*.47,-L2-.012,w*.94,.05,.012),cuff,d=.006); s.hand=h.node(d=d+.008); p.S(s.hand,p.hand_shape(w),p.skin,d=0)
    def set(s,ex,ez,wx,wz,ang,k=1.15):
        q=lambda n,a,b,L:(setattr(n,'rot',math.degrees(math.atan2(b[0]-a[0],a[1]-b[1]))),setattr(n,'sz',max(.25,math.hypot(b[0]-a[0],b[1]-a[1])/L)))
        q(s.up,s.P,(ex,ez),s.L1); s.lo.x,s.lo.z=ex,ez; q(s.lo,(ex,ez),(wx,wz),s.L2); s.hand.x,s.hand.z=wx,wz; s.hand.rot=ang; s.hand.sx=s.hand.sz=k
GATE5=dict(x=-.74,d=1.55,yaw=-50.,h=1.78,beam=1.54,hb=(1.00,-.42,1.55),w=(2.04,.92,1.12),walk=(1.65,1.30),shout=.50,sees_beam=1.58,bump=1.75,oikku=2.15,crouched=2.45,w_turns=(1.95,2.25),giggle=2.70,peeps=2.92,forgets=3.25)      # GATE of s1g seen from the other side; hb and w = (x at the start, x at the end, d); walk = the way they go in s1g, for the same steps at the same times
@shot('s5i',exp=1.10)
def s5i(c):
    """replay of s1g from the other side: they walk to the left, HB in front. He looks back at her, the warning is for her (.5), turns round one moment too late (1.58), bump (1.75), crouches (2.45). 2.70 the giggle: she turned to the wall, to us, and we see that she laughs; he opens one eye under his hand (2.92), sees her: in s1g she turned to the wall, and that is where we stand now. She laughs into her hands; his hand forgets the forehead and becomes a pillow for his cheek, he beams at her (3.5). Hold on both"""
    c.spp=(16,64)      # blurred edges: fewer samples leave boiling sand
    K=GATE5; S=c.S; a=across(S,poster=None,wallx=-.2); T=c.syl('h5'); T6=c.syl('h6'); BU=K['bump']; G=K['giggle']; PE=K['peeps']; FO=K['forgets']; X0,X1,HD=K['hb']; W0,W1,WD=K['w']; XC=X1+.10
    # the gate: its sign hangs left of him, so that it can be read above his head at the end; tiles a little paler, so that the hat stands out
    g=gate(S,x=K['x'],d=K['d'],h=K['h'],beam=K['beam']); g.yaw=K['yaw']; g.sign.set(1.,1.); sn=g.sign.n; hooks=g.sheets[-1]; SX=.08; SZ=sn.z+.035; sn.x=SX; hooks.x=SX-.605; hooks.z=.035
    for q in g.sheets:
        if q.d>.24: q.color=mix(q.color,'#7f8fc4',.22); q.d=.09+.10*(q.d-.33)      # the eaves do not reach out over his hat
    g.sign.front.power,g.sign.air.power=.30,.16
    # the spot his forehead has polished in all these years (drawn like the one she strokes in the last scene): between the sign and the post, over the place where he sits afterwards
    g.worn.visible=False; wo=g.node(x=.45,z=K['beam']+.079,d=.075,sx=1.25,sz=.92); PX=600; yy,xx=np.mgrid[.10:-.10:-1/PX,-.21:.21:1/PX]; rr=np.hypot(xx/.158,yy/.062); gr=1-sum(a_*np.exp(-((yy-z_-.005*np.sin(xx*9+z_*40))/.0030)**2) for z_,a_ in ((.030,.55),(.009,.32),(-.018,.60),(-.040,.40)))
    for ma,co,dd in ((.80*np.exp(-((rr-1.04)/.17)**2),'#4a2a18',0.),(np.clip((1.04-rr)/.12,0,1)*gr*.92,'#a8784c',.0015),(np.clip((.84-np.hypot((xx+.012)/.158,(yy-.004)/.062))/.55,0,1)*gr*.9,'#cfa273',.003)): q=wo.sheet(None,co,rect=(-.21,-.10,.21,.10),d=dd,th=0,flags=0,gcon=.05,gbump=.2); q.alpha=mask_tex(ma.astype(np.float32))
    shine=wo.sheet(None,'#ffdca0',rect=(-.21,-.10,.21,.10),d=.006,flags=UNLIT|ADD|NOFOG|NOSHADOW,grain=-1,th=0,bevel=0); shine.alpha=mask_tex((np.clip(1.12-rr,0,1)**1.2).astype(np.float32)); shine.gain=0.
    m=HusP(S,x=X0,d=HD,ppu=760,bt=-.8); m.winks=-1; finger(m,m.armL); h=Hus(S,x=XC,d=HD+.02,ppu=900,bt=.12); kn=squat(S,XC,HD+.02); aL,aR=Limb(h,-1),Limb(h,1,d=.158); h.armL['up'].visible=h.armR['up'].visible=False; w=Wih(S,x=W0,d=WD,ppu=760); w.back(); v=Wih(S,x=W1,d=WD-.1,ppu=900,bt=.12)      # w: from behind (in s1g we saw her face here), v: at the wall, towards us
    lump=h.head.node(d=.040); lq=h.S(lump,ell(0,0,.036,.030),'#e2735c',d=0,th=.02,bevel=1.6,round=.02); h.S(lump,ell(-.008,.009,.012,.007),'#f6b49c',d=.012,th=0,wob=0,flags=0); lump.visible=False
    key=face_light(S,-.2,1.75,4.6,2.2,r=.5,range=5); kw=face_light(S,1.0,1.55,3.9,1.3,r=.4,range=3.4); lamp=S.light(Light(.75,2.6,3.5,5.,'#ffbe78',r=.35,range=6.5)); pool=S.light(Light(.36,1.40,.44,.5,'#ff9f4a',r=.22,range=2.7))      # the lamp over her that we saw in s1g hangs behind us now
    sh=Shout(S,'머리조심',T,(.62,1.36),[(.98,2.03,.42,-6),(1.42,2.07,.42,4),(1.86,2.06,.42,-3),(2.30,2.02,.42,5)],d=-.78,hold=9.,glow=.46); [setattr(q,'flags',q.flags|NOFOG) for n,*_ in sh.L for q in n.sheets]
    FD=1.80; FR=S.node(); pt=(X1-.34,1.65); flash=FR.node(x=pt[0],z=pt[1],d=FD);      # FR brings the burst so near to us that beam and sign can not cut it; it keeps its place and size in the picture
    [flash.sheet(star(r_,n_,k_),col,d=.02*i,ppu=480,th=.02,wob=0,emi=col,glow=gl_,glowlo=1.) for i,(r_,n_,k_,col,gl_) in enumerate(((.30,11,.62,'#fff1dc',.34),(.19,9,.58,'#ffb13d',.40)))]
    for q in flash.sheets: q.flags&=~CAST      # a burst of light throws no shadow on his face
    Y,C_,O='#ffcf5a','#ffe9a8','#ff9d5c'; sta=Bang(FR,(pt[0]+.05,pt[1]+.06),BU,[(star(.085),Y,158,1.0,1.,300),(star(.06),C_,122,1.4,1.,-260),(star(.075),Y,88,1.35,1.,220),(star(.055),O,60,1.7,1.,-300),(star(.08),C_,36,2.2,1.,260),(star(.055),Y,17,2.7,1.,-200),(star(.05),O,200,.85,1.,240)],d=FD+.05,life=.78); dust=Bang(S,(pt[0]+.1,pt[1]-.10),BU+.03,[(ell(0,0,.018,.012),'#b9b0c4',-90+k*17,1.0+.2*(k%3),1.,90*k) for k in range(-3,5)],d=HD+.1,g=2.2,life=.62,emi=0,drag=4.)
    lf=[(wleaf(S,0,0,0,q,1.05),x,z,d,t0,L,ph) for q,x,z,d,t0,L,ph in (('#c2602f',.30,2.15,1.30,1.85,2.6,0.),('#a94a2c',.52,2.25,.70,3.0,3.4,2.))]
    # sounds: same as in s1g, and now we hear her laugh
    XM=lambda t:kf(t,(0.,X0),(1.19,X1+.34),(1.60,X1+.32),(BU,X1),f=lambda u:u); DV=lambda t:kf(t,(0.,0.),(1.19,1.125),(1.60,1.125),(BU,1.45),f=lambda u:u)      # three steps, he stands still, and then the last one: the feet land when they land in s1g
    XW=lambda t:kf(t,(0.,W0),(1.66,W1+.06),f=lambda u:u)
    WH,WW=K['walk']; DM=lambda t:WH*min(t,BU)/BU; DW=lambda t:WW*min(t,1.66)/1.66; steps_of(c,DM,.45,0,BU-.01,'step_shoe',.9,-.05); steps_of(c,DW,.30,0,1.66,'step_rubber',.6,.4); c.snd('step_rubber',1.66,.6,.35,'she stops')
    for x in T: c.snd('pop',x,.9,.2)
    c.snd('bump',BU,1.,-.15,'his forehead against the beam'); c.snd('paper',BU+.14,.45,-.2,'dust trickles from the roof'); c.snd('step_shoe',2.04,.7,-.1,'he staggers back one step'); c.snd('cloth',2.24,.6,-.1,'his coat folds up when he crouches'); c.snd('step_rubber',2.04,.5,.35,'she turns to the wall'); c.snd('step_rubber',2.20,.5,.35); c.snd('cloth',FO+.06,.3,-.2,'his sleeve: the hand forgets the forehead'); c.snd('giggle',G,.9,.3,'W: stifled giggling behind both hands - now we hear it')
    # how much she shakes: small and silent all the time, strong in the bursts of the recording
    burst=((G+.10,.15,1.),(G+.26,.16,.9),(G+.66,.30,.35),(G+1.28,.60,1.15),(G+2.64,.52,1.1))
    amp=lambda t:(.42*ramp(t,2.25,2.45)*(1-.55*ramp(t,G+1.95,G+2.2)*(1-ramp(t,G+2.5,G+2.64)))+sum(k*ramp(t,a_-.04,a_+.02)*(1-ramp(t,a_+.02,a_+L)) for a_,L,k in burst)); alt=lambda t:1. if int(round(t*12))%2 else -1.
    PNT=(-.47,1.62,218,.02,1.08)
    HMR=(.082,.770,205,.135,1.38); HML=(-.088,.780,157,.145,1.38)
    # his free arms: (elbow, wrist, direction of the hand, its size)
    BROW=(-.405,1.390,-.150,1.545,128,1.18); AIR=(-.52,1.36,-.42,1.66,170,1.1); TEMPLE=(-.470,1.235,-.285,1.440,150,1.18); CHEEK=(-.335,1.035,-.150,1.222,148,1.22); FLY=(.50,1.36,.62,1.62,160,1.1); SIDE=(.33,.94,.31,.70,5,1.05); KNEE=(.450,1.020,.400,.790,8,1.08)
    def up(t):
        p=twos(t); u=p-BU; after=u>=0; two=p>=2.04; sp=spring(u,1.25,1.5) if after else 0.
        # ---------- he walks: the beam (0-.17), her (.25-1.5), too late (1.58)
        x=XM(p); m.root.visible=not two; m.root.x=x+.07*out(u/.17)*(after); D=X0-x
        if not after:
            walk(m,p,DV(p),step=.45,sway=2.2,lift=.05,legs=22); still=1-ramp(p,1.15,1.30)*(1-ramp(p,1.58,1.68)); m.hip.rot*=still; m.hip.z*=still
            for l in m.legs: l.rot*=still
        else: stand(m)
        k=over(ramp(p,.24,.50,clamp),1.4)*(1-ramp(p,1.28,1.56)); pu=sum(math.exp(-abs(p-q)*9) for q in T)*(not after); hit=math.exp(-u*7) if after else 0.
        nod(m,kf(p,(0,.55),(.17,.5),(.30,-.05),(1.0,-.05),(1.12,.75),(1.27,.75),(1.42,-.05),(1.60,-.1),(BU,.1)))
        act(m,p,turn=kf(p,(0,-.7),(.12,-.7),(.33,2.05),(1.0,2.05),(1.13,-1.1),(1.25,-1.1),(1.375,.18),(1.64,.18),(1.72,-.4)) if not after else -.9,look=kf(p,(0,(-1.1,1.1)),(.10,(-1.1,1.1)),(.20,(1.25,-.4)),(1.0,(1.25,-.4)),(1.10,(-1.2,1.5)),(1.25,(-1.2,1.5)),(1.36,(.1,.05))),eyes='squeeze' if after or p>=1.63 else 'open' if p<.22 else 'sly' if p<1.05 else 'keen' if p<1.32 else 'slywink',mouth_='a' if after else mouth('h5',p-c.at('h5'),'smile'),brow=kf(p,(.24,0.),(.50,.7),(1.0,.7),(1.12,1.),(1.30,1.),(1.42,.5),(1.60,.5),(1.68,-.8)) if not after else 1.,seed=11,blink=False)
        m.armR['up'].d=.05; m.armR['hand'].sx=m.armR['hand'].sz=1.
        if not after: swing(m,m.armL,k,(-6-14*math.sin(DV(p)/.45*math.pi)*still,7,0),*PNT); sw=math.sin(DV(p)/.45*math.pi)*still; m.bend(m.armR,7+14*sw,-10-5*sw); lean=kf(p,(1.45,0.),(1.58,-4.),(BU,5.)); m.neck.rot=2.5*pu-2*k+kf(p,(1.0,0.),(1.12,-5.),(1.27,-5.),(1.42,-3.),(1.60,-3.),(BU,5.)); m.hip.rot+=2.5-1.5*k+lean
        else: r=out(u/.12); pose(m,m.armL,-.27-.24*r,.64+.86*r,190+30*r,.02,1.05); pose(m,m.armR,.27+.28*r,.64+.74*r,130,.06,1.05); m.neck.rot=5*(1-r)-15*r+4*sp; m.hip.rot=6*(1-r)-9*r
        hatjump(m,u,h=.17,T=.44,tilt=-16)
        # ---------- he is down there: both hands on the forehead; the giggle; one eye; the hands forget
        cr=over(ramp(p,2.14,2.45),.9); h.root.visible=two; kn.set(cr if two else 0.); stand(h); [setattr(l,'visible',cr<.35) for l in h.legs]; sink(h,.60*cr); h.root.x=XC-.03+.03*ramp(p,2.04,2.16); f=ramp(p,FO,FO+.42); one=PE<=p<PE+.20; joy=ramp(p,FO+.05,FO+.45); chk=(.35*amp(p-.17)*ramp(p,3.9,4.3)*alt(p)) if p>3.9 else 0.; oik=sum(math.exp(-abs(p-q)*8) for q in T6)
        h.hip.rot=-6*(1-ramp(p,2.08,2.45))+1.5*math.sin((p-2.2)*7)*math.exp(-max(0,p-2.2)*2)*(p>2.2)+1.6*f; h.hip.z=.012*chk; h.hip.sz=1+.006*math.sin(p*2.2)-.02*oik*(p<3); h.neck.z=1.265-.035*(1-f)+.010*chk; h.neck.rot=kf(p,(2.04,-9),(2.16,-2),(2.45,8),(PE,8),(PE+.20,0),(FO,-2),(FO+.14,-4),(FO+.46,9),(c.dur,11))+2.5*oik*(p<3)
        nod(h,kf(p,(2.0,-.6),(PE,-.6),(PE+.2,-.1),(FO+.4,.55),(c.dur,.65)))
        act(h,p,turn=kf(p,(2.0,-.2),(PE-.04,-.2),(PE+.14,.75),(FO,.9),(FO+.30,1.45)),look=kf(p,(PE-.02,(1.2,.4)),(FO,(1.2,.7)),(FO+.4,(1.15,.8))),eyes='squeeze' if p<PE else 'peep' if one else 'wide' if p<FO+.12 else 'smile' if 4.42<=p<4.62 or p>=5.62 else 'sly',mouth_=mouth('h6',p-c.at('h6'),'shut') if p<PE+.1 else 'shut' if p<FO else 'smile' if p<FO+.25 else 'grin',brow=kf(p,(2.0,-1.),(PE,-1.),(PE+.2,.9),(FO+.5,.45)),seed=9,blink=False)
        aL.set(*kf(p,(2.03,AIR),(2.17,BROW),(FO+.04,BROW),(FO+.24,TEMPLE),(FO+.50,CHEEK))); aR.set(*kf(p,(2.03,FLY),(2.20,SIDE),(2.45,KNEE)))
        hatjump(h,u,h=.17,T=.44,tilt=-16); h.hat.rot+=(5+4*f)*(p>=2.2); h.hat.z+=.022*(p>=2.2); lump.visible=p>FO; lx_,lz_,_=ball(-.055,.338,h.R,h.ZC,math.radians(h.turn*h.DEG),h.nod*.05); lump.x,lump.z=lx_,lz_
        # ---------- she follows two steps behind. s1g showed her face until the bump and then her back; from this side it is the other way round: her back, a start, and then she turns to the wall and we see what she hid
        xw=XW(p); ta=ramp(p,1.95,2.10,clamp); w.root.visible=ta<.5; v.root.visible=not w.root.visible; w.root.x=xw; w.root.sx=max(.40,math.cos(math.pi*ta)); v.root.sx=max(.40,-math.cos(math.pi*ta))
        if p<1.66: walk(w,p,DW(p),step=.30,sway=3.4,lift=.045,legs=18)
        else: stand(w)
        up_=ramp(p,.92,1.04)-ramp(p,1.30,1.42); hop=math.sin(math.pi*clamp((u-.02)/.18)) if after else 0.; w.root.z=.045*hop; w.neck.z=.80+.012*hop+.010*up_-.012*(p>=1.62)*(not after); w.neck.x=-.012; w.neck.rot=1.5+4.5*up_-3.*hop; w.hip.rot-=1.5
        # ---------- at the wall: hands over the mouth, eyes like two bows, shoulders that will not keep still
        A=amp(p); s_=A*alt(p); big=ramp(p,G+1.24,G+1.45)*(1-ramp(p,G+1.75,G+2.1)); inh=ramp(p,G+2.05,G+2.5)*(1-ramp(p,G+2.60,G+2.68)); tu=1-ramp(p,2.20,2.45); stand(v); v.root.x=W1+.03*(1-ramp(p,2.16,2.4))
        v.hip.z=.010*s_; v.hip.rot=1.1*s_*.5-2.0+4.5*big-1.5*inh; v.hip.sz=1+.012*s_-.030*big+.018*inh; v.neck.z=.80+.012*s_-.022-.02*big+.012*inh-.012*tu; v.neck.rot=4-2*tu+1.3*s_+7*big-4*inh+2.*math.sin(p*1.3);
        for q in (v.hairb,v.head.sheets[1]): q.rot=-1.3*s_
        nod(v,-.25-.45*big+.25*inh); puffed(v,.30+.35*min(1,A)); act(v,p,eyes='laugh',mouth_='shut',turn=-.25-.2*tu+.3*big,brow=.6+.4*big,look=(0,0),blink=False); v.hf.rot=-1.6*s_; v.hf.z=.006*s_
        for arm,P in ((v.armL,HML),(v.armR,HMR)): arm['up'].z=.74+.024*s_; pose(v,arm,P[0],P[1]+.012*s_-.02*big,*P[2:])
        # ---------- gate, stars, leaves, light
        g.rot=.7*spring(u,6.,7.)*after; j=11*spring(u,1.3,1.1)*after+.8*math.sin(p*1.7); sn.rot=j; sn.x=SX+.13*math.sin(math.radians(j)); sn.z=SZ; sh.set(min(p,BU))
        if after:
            for n,*_,i in sh.L: q=max(0.,u-.035*i); n.z+=.12*math.sin(math.pi*clamp(q/.17))-4.6*max(0,q-.10)**2; n.rot+=(60 if i%2 else -50)*q; n.pitch=-60*clamp(q/.4); n.visible=n.z>1.08
        shine.gain=.13*ramp(p,2.16,2.42)*(1-.6*ramp(p,3.2,3.9)); sta.set(p); dust.set(p); flash.visible=0<=u<.24; flash.sx=flash.sz=kf(p,(BU,.80),(BU+.083,1.12),(BU+.167,.82),(BU+.25,.4)); flash.rot=14*int(round(p*12))
        for n,x_,z_,d_,t0,L,ph in lf: q=(p-t0)/L; n.visible=0<=q<1; q=clamp(q); n.z=z_-(z_-.02)*q; n.x=x_+.16*math.sin(q*9+ph)-.10*q; n.d=d_; n.pitch=-35+30*math.sin(q*11+ph); n.rot=60*math.sin(q*9+ph+1); n.yaw=40*math.sin(q*7+ph)
        key.power=1.7+.5*joy; kw.power=1.0+.2*joy; lamp.power=4.6+2.6*joy; pool.power=.35+2.0*joy; key.x=-.2+.1*joy; key.z=1.75-.35*joy; c.grade=dict(warm=.55*joy)
        z=ramp(t,1.85,3.75,smoother); q=ramp(t,0.,1.85,lambda e:clamp(e)*(1.5-.5*clamp(e)**2)); jolt=.014*spring(t-BU,7.,9.) if t>BU else 0.; X_=.72-.36*q-.14*z; look(S,X_,1.24-.22*z,6.95-1.40*z-.05*ramp(t,3.7,c.dur),X_,1.26-.27*z+jolt,1.3,fov=33,ap=.02,focus=5.4-1.62*z)
        cm=S.cam; k_=(cm['d']-2.55)/(cm['d']-FD); FR.x,FR.z,FR.d=cm['x']*(1-k_),cm['z']*(1-k_),2.55-FD; FR.sx=FR.sz=k_
        for n,_ in m.root.walk():      # he goes through the gate, but sign and beam must not cut his pointing hand and his face in two: he is always seen in front of them
            for q in n.sheets: q.front=.85
    return up
