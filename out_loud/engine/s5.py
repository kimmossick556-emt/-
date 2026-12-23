"""scene 5 - the letter: she reads it (s5a s5b), what he saw through the gap (s5c s5d), the last line (s5j)"""
from film import *; from street import *; from sets import *
PAPER='#f3e6c6'
# when each syllable of w4 is really heard (seconds in the clip; measured, the alignment in lines.json is late or early on some of them)
W4=(.03,.80,1.98, 3.38,3.60,3.73,4.29,4.47,4.60, 5.88,6.06,6.24,6.48, 7.17,7.38,7.54,7.71,8.05,8.22,8.34)
def lips(t,*k,rest='shut'):
    """mouth shape from (from, to, shape) spans"""
    for a,b,m in k:
        if a<=t<b: return m
    return rest
# ---------------------------------------------------------------- faces for close shots
def noeyes(p,cls):
    """draw the shared face without its eyes (the only parts in pure ink colour)"""
    S0=p.S; e=p.eyes; p.S=lambda n,g,c,d=0.,**k: None if c==INKC and n is p.feat else S0(n,g,c,d,**k); p.eyes='shut'
    try: cls.draw_face(p)
    finally: del p.S; p.eyes=e
class Her(Wife):
    """the wife with two more eye poses: 'down' (reading, lids lowered) and wet eyes (s.wet 0..1)"""
    wet=0.
    def draw_face(s):
        if s.eyes not in('down','open') or (s.eyes=='open' and not s.wet): return super().draw_face()
        noeyes(s,Wife); F=s.feat; t=s.turn; lx,lz=s.look; sq=1-.22*abs(t); k0=dict(th=.002,wob=0)
        for k in (-1,1):
            ex,ez=k*.092*sq+t*.105,.232
            if s.eyes=='down':
                x=ex+lx*.012; s.S(F,clip(ell(x,ez-.013,.0185,.019),box(x-.1,ez-.1,x+.1,ez-.002)),INKC,d=.004,**k0); s.S(F,stroke([(ex-.037,ez+.007),(ex-.018,ez-.001),(ex+.018,ez-.002),(ex+.037,ez+.005)],[.006,.012,.012,.006]),INKC,d=.006,**k0); s.S(F,stroke([(ex-.030,ez+.026),(ex,ez+.030),(ex+.030,ez+.024)],[.002,.005,.002]),'#b87f5c',d=.004,**k0)
                s.S(F,ell(x-.005,ez-.013,.0045),'#fff8ec',d=.007,th=0,wob=0,emi='#ffffff',glow=.10,flags=0)
            else:
                x,z=ex+lx*.012,ez+lz*.010; s.S(F,ell(x,z,.0195,.022),INKC,d=.004,gcon=.02,**k0); s.S(F,ell(x-.006,z+.008,.0066),'#fff8ec',d=.007,th=0,wob=0,emi='#ffffff',glow=.13,flags=0); s.S(F,stroke([(ex-.034,ez+.012),(ex-.004,ez+.031),(ex+.034,ez+.006)],[.006,.011,.006]),INKC,d=.006,**k0)
            if s.wet: z0=ez-.030 if s.eyes=='down' else ez-.021; s.S(F,stroke([(ex-.026,z0+.007),(ex,z0),(ex+.026,z0+.007)],[.003,.0075*s.wet+.001,.003]),'#ffe9cf',d=.007,th=0,wob=0,emi='#ffe2bd',glow=.16*s.wet,glowlo=1.,flags=0); s.S(F,ell(ex+.008+lx*.012,ez-.012 if s.eyes!='down' else ez-.018,.0040*s.wet+.001),'#fff8ec',d=.0075,th=0,wob=0,emi='#ffffff',glow=.12,flags=0)
# ---------------------------------------------------------------- the room on the night of the first snow (s5a, s5j)
def nightroom(S,cal='27',lampk=.55):
    """the scarf hangs beside the door, where he used to stand (same place in s5a and s5j)"""
    r=room(S,gap=0.,scarf=True,moon=False,cal=cal,lampk=1.); r.fill.power=4.; r.lamp.set(lampk); r.nail.x,r.nail.z,r.nail.d=1.05,1.80,.16; r.door(0.)
    r.snow=Snow(S,46,(-2.9,-.3,.55,2.35,-1.5,-.22),r=(.022,.046),speed=.34,seed=9)
    for q,*_ in r.snow.P: q.emi=lin('#cfdcff'); q.glow=.42; q.glowlo=1.
    xs=np.linspace(-2.03,-1.05,8); rg=np.random.default_rng(3); r.wall.sheet(blob([(x,1.115+.045*rg.uniform(.3,1)) for x in xs]+[(-1.05,1.0,1),(-2.03,1.0,1)]),'#e8eefb',d=-.03,th=.02,ppu=300,round=.03,bevel=1.4,gcon=.08,emi='#a9bdf0',glow=.20,glowlo=1.)
    r.scarfl=S.light(Light(.75,1.55,1.0,.55,'#ffb27a',r=.3,range=1.6))
    return r
def held_ink(w,h,R=900,seed=7):
    """the ink of the letter shining through from the other side (mirrored)"""
    W,H=int(w*R),int(h*R); return glyph.text((W,H),LETTER+'\n은행 갈 때마다\n다친 손이 바뀝디다',HAND,.045*R,0,seed=seed,line=1.32)[:,::-1]
class Held:
    """the letter in her hands seen from behind: two halves, folded in the middle. origin = the fold. .set(u): 0 folded .. 1 open"""
    def __init__(s,parent,w=.42,h=.44):
        s.n=parent.node(); s.w,s.h=w,h; m=held_ink(w,h)*.55; H=m.shape[0]; k=dict(trans=.45,gcon=.24,th=.004,emi='#ffc27a',glow=.16,glowlo=.8)
        s.lo=s.n.sheet(None,PAPER,rect=(-w/2,-h/2,w/2,0),d=0,name='letterlo',**k); s.lo.ink=mask_tex(m[H//2:]); s.hinge=s.n.node(); s.up=s.hinge.sheet(None,PAPER,rect=(-w/2,0,w/2,h/2),d=.002,name='letterup',**k); s.up.ink=mask_tex(m[:H//2])
        for q in (s.lo,s.up): q.inkcolor=lin('#9a7a50'); q.flags|=PUPPET
        s.set(1.)
    def set(s,u): s.hinge.pitch=172*(1-u); return s
    def edge(s,u,k=1,f=.5):
        """stage point on the left/right edge (k) at height f of the lower (f<0) or upper half, and its depth"""
        a=math.radians(s.n.pitch); z=f*s.h/2; r=math.radians(s.n.rot); x=k*s.w/2; return s.n.x+x*math.cos(r)-z*math.sin(r)*math.cos(a),s.n.z+(z*math.cos(r)+x*math.sin(r))*math.cos(a),s.n.d+z*math.sin(a)
def bow(w,k):
    """head bent forward (k>0) or lifted (k<0): the face slides on the head"""
    w.feat.z=-.030*k; w.hf.z=-.016*k; w.head.sz=1-.022*abs(k); return w
def hold(w,arm,X,Z,du=.04,dl=.16,h=0,elbow=None):
    """wrist to a stage point (puppet standing still, no hip rotation); upper arm at depth du, forearm and hand dl further forward"""
    arm['up'].d=du; arm['lo'].d=dl; return w.reach(arm,X-w.root.x,Z-w.root.z,h=h,elbow=elbow)
@shot('s5a',exp=.98)
def s5a(c):
    S=c.S; r=nightroom(S); t0=c.at('w4')
    w=Her(S,x=.16,d=.70,ppu=700); w.sit(); w.root.z=-.03; w.lap.visible=False
    L=Held(S); env=envelope(S,w=.50,h=.29,ppu=900); env.set(1.); env.sheet(poly([(-.245,.140),(.245,.140),(0,.29)]),mix('#efe0bd','#8a6a40',.18),d=-.012,th=.004,ppu=700); env.x,env.z,env.d,env.pitch,env.rot=-.13,.418,1.10,-76,7
    for i,(col,x) in enumerate((('#5d7fb0',.0),('#b8434a',.02),('#6c8f6a',-.015))): notebook(r.table.node(x=.56+x,z=r.table.h+.045*i,d=-.16+.01*i,rot=0),w=.30,h=.045,color=col,ppu=600)
    glow=S.light(Light(.16,.66,.93,0.,'#ffc98c',r=.12,range=.8,facing=(0,.55,-1),wide=.3))
    c.snd('paper',.05,.45,-.1,'folded letter drawn out of the envelope'); c.snd('paper',.84,.8,0,'letter unfolds, thin old paper'); c.snd('wind',0.,.25,-.5,'soft, snow outside the window'); c.snd('breath',1.32,.5,0,'she breathes in before the first word')
    def up(t):
        p=twos(t); r.snow.set(t); br=ramp(p,1.24,1.98)*(1-ramp(p,2.25,3.0)); sniff=ramp(p,4.02,4.20)*(1-ramp(p,4.25,4.5))
        # letter: drawn out of the envelope on the table towards her, lifted to her chest, opened
        a=ramp(p,-.12,.34); b=ramp(p,.16,.66); o=over(ramp(p,.80,1.20,lambda x:x),1.1); L.set(min(o,1.03)); n=L.n
        n.x=(-.10+.10*a)*(1-b)+.16*b; n.z=(.421+.035*a)*(1-b)+(.60-.015*o+.012*br)*b+.05*math.sin(math.pi*b); n.d=(1.10-.12-.20*a)*(1-b)+.92*b; n.pitch=(-76+16*a)*(1-b)+(20+12*clamp(o))*b; n.rot=(7-9*a)*(1-b)+1.4*math.sin(p*1.7)*b
        # hands: left one keeps the envelope down, then takes the letter; right one pulls, then turns the upper half up
        lx,lz=kf(p,(.30,(-.25,.455)),(.72,(n.x-.215,n.z-.09))); q=math.radians(n.pitch+172*(1-min(o,1)))
        rx,rz,fd=kf(p,(.0,(n.x+.215,n.z+.02,.0)),(.62,(n.x+.215,n.z-.08,.0)),(.80,(n.x+.185,n.z-.13,.03)),(1.0,(n.x+.235,.655,.16)),(1.36,(n.x+.215,n.z-.09,.0)))
        hold(w,w.armL,lx,lz,dl=.22+.14*(1-ramp(p,.30,.72)),elbow=-1); hold(w,w.armR,rx,rz,dl=.22+fd,elbow=1)
        # body and face: a breath with closed eyes, then the first word
        w.hip.sz=1+.024*br+.012*sniff+.004*math.sin(p*1.9); w.neck.rot=-1.5+1.2*math.sin(p*1.1)+3.0*br; w.neck.z=.80+.008*br-.008*ramp(p,2.05,2.35)
        m=lips(p-t0,(.03,.52,'o'),(.52,.70,'u'),(.80,1.18,'i'),(1.98,2.30,'i'),(1.24,1.78,'smile'),(2.30,9,'smile'))
        ey='shut' if 1.32<p<1.88 or 3.62<p<3.78 else 'down' if .25<p<1.32 or p>1.95 else 'open'; lk=(kf(p,(.2,-.6),(.6,0),(2.2,-.9),(2.9,-.2),(3.3,.3),(4.2,.8)),-1.); bow(w,kf(p,(0,.7),(1.2,.8),(1.7,-.35),(2.0,-.3),(2.35,.8),(3.5,.9),(4.1,.6),(4.4,.9)))
        act(w,p,eyes=ey,mouth_=m,look=lk,turn=-.12*(1-ramp(p,.2,.7)),brow=.35*ramp(p,3.3,3.7)+.2,seed=5,blink=False)
        glow.power=.16*clamp(o)*ramp(p,.8,1.3)
        z=smoother(t/c.dur); look(S,-.14+.30*z,1.80-.10*z,6.35-1.05*z,-.14+.31*z,1.05-.0*z,.6,fov=36,ap=.03,focus=5.65-1.05*z)
    return up
# ---------------------------------------------------------------- the letter, close
LINES_=('영희 씨','천천히 읽어요','나는 이제','바쁠 일이 없으니','은행 갈 때마다','다친 손이 바뀝디다','안다고는 말 못 하고','나도 멀쩡한 귀로','귀먹은 척했소','많이 시끄러웠지요?')
INK_='#0b0d15'; EM=.222; ADV=.181; SPC=.105; PITCH=.194   # font size, step from syllable to syllable, word space, line distance (units; the frame is about 1 high)
@functools.lru_cache(None)
def pieces(ch,font=HAND,S=512):
    """strokes of a syllable cut out of the big glyph: [(mask, x0,y0,x1,y1, cx,cy)] in pixels of the cell, and the whole syllable the same way"""
    def crop(m,cx,cy): ys,xs=np.nonzero(m>.02); x0,x1,y0,y1=max(0,xs.min()-4),min(S,xs.max()+5),max(0,ys.min()-4),min(S,ys.max()+5); return m[y0:y1,x0:x1],x0,y0,x1,y1,cx,cy
    return [crop(m,cx,cy) for m,cx,cy,_ in glyph._big(font,ch,S)],crop(glyph.mask(font,ch,S),S/2,S/2)
class Syl:
    """one handwritten syllable; every stroke is its own bit of paper-thin ink that can leave the page, turn over and settle. Same scattered places as glyph.draw(t=0)"""
    def __init__(s,parent,ch,x,z,seed,em=EM,rot=0.,d=.0016,color=INK_):
        s.n=parent.node(x=x,z=z,d=d,rot=rot); s.ch,s.x,s.z,s.em=ch,x,z,em; cell=em/(1-2*glyph.PAD); u=cell/512; s.cell=cell; P,W=pieces(ch); T=glyph.scatter(HAND,ch,seed) if ch not in glyph.PLAIN else [(0,1.,.5,.5)]*len(P); s.P=[]
        def sh(node,p,d=0.): m,x0,y0,x1,y1,cx,cy=p; q=node.sheet(None,color,rect=((x0-cx)*u,(cy-y1)*u,(x1-cx)*u,(cy-y0)*u),d=d,th=0,flags=0,gcon=.05,name='ink'); q.alpha=mask_tex(m); return q
        s.whole=sh(s.n,W); s.whole.visible=False
        for i,(p,(a,f,tx,ty)) in enumerate(zip(P,T)): n=s.n.node(d=.0002*i); q=sh(n,p); s.P.append((n,q,(p[5]-256)*u,(256-p[6])*u,(tx-.5)*cell,(.5-ty)*cell,a,f,max(p[3]-p[1],p[4]-p[2])*u/2))
        s.k=None; s.set(1.)
    def set(s,t,off=None):
        """t 0 scattered .. 1 written. off: (dx,dz,drot) per stroke, for ink that swims"""
        done=t>=1 and off is None; s.whole.visible=done; m=len(s.P)
        for i,(n,q,hx,hz,sx,sz,a,f,half) in enumerate(s.P):
            n.visible=not done
            if done: continue
            w=.5; v=clamp((t-(1-w)*i/max(1,m-1))/w); u=glyph.back(v,1.1) if v>0 else 0.; lift=math.sin(math.pi*v); yaw=180*(1-clamp(u)) if f<0 else 26*lift*(1 if i%2 else -1); ox,oz,orot=off[i] if off else (0,0,0)
            n.x=sx+(hx-sx)*u+ox; n.z=sz+(hz-sz)*u+.05*s.cell*lift+oz; n.rot=(-a if f<0 else a)*(1-u)+orot; n.yaw=yaw; n.d=.0002*i+.018*lift+half*abs(math.sin(math.radians(yaw))); fl=CAST|PUPPET if n.d>.004 else 0
            if q.flags!=fl: q.flags=fl
class Page:
    """the letter lying on the table. rows: {index into LINES_: row}; row 0 at height z0. Folds (valleys) at the heights `folds`, the parts between them tilt a little. p.syl[line] = list of Syl"""
    def __init__(s,parent,rows,z0=.35,x0=-.73,w=(-.95,.86),top=.52,bottom=-.75,fold=None,tilt=3.2,ppu=900,em=EM,adv=ADV,spc=SPC,pitch=PITCH):
        fold=z0-2.5*pitch if fold is None else fold; s.n=parent.node(); s.syl={}; s.fold,s.tilt=fold,tilt; s.panels=[]; rng=np.random.default_rng(12); zl=lambda r:z0-r*pitch
        for j,(a,b,t) in enumerate(((top,fold,tilt),(fold,bottom,-tilt))):
            pn=s.n.node(z=fold,pitch=t); q=pn.sheet(None,PAPER,rect=(w[0],b-fold,w[1],a-fold),d=0,th=.010,ppu=ppu,gcon=.30,gscale=.62,gbump=.8,name=f'page{j}',lm=40); s.panels.append(pn); W,H=int((w[1]-w[0])*ppu),int((a-b)*ppu); Y=np.arange(H)[:,None]; X=np.arange(W)[None]; m=np.zeros((H,W),np.float32)
            for i in np.arange(-1,9):
                z=zl(i)-pitch*.45
                if b<z<a: m+=.42*np.exp(-((Y-(a-z)*ppu-1.2*np.sin(X*.004+i))/1.5)**2)
            e=((a-fold)*ppu-Y)/ppu if j==0 else Y/ppu; m+=.34*np.exp(-np.abs(e)/.004)+.16*np.exp(-np.abs(e)/.022); m+=.10*np.exp(-np.abs(X-W*.5)/2.5)
            g=cv2.GaussianBlur(rng.standard_normal((H//4+1,W//4+1)).astype(np.float32),(0,0),22); m+=np.clip(cv2.resize(g/g.std(),(W,H))-.6,0,2)*.05; q.ink=mask_tex(m); q.inkcolor=lin('#a5683f')
        for li,ro in rows.items():
            z=zl(ro); pn=s.panels[0 if z>fold else 1]; x=x0; row=[]
            for k,ch in enumerate(LINES_[li]):
                if ch==' ': x+=spc; continue
                r=np.random.default_rng(li*31+k); a=adv*.8 if ch=='?' else adv; q=Syl(pn,ch,x+a/2+r.normal(0,.004),z-fold+r.normal(0,.006),seed=700+li*20+k,em=em,rot=r.normal(0,1.4)); q.wx,q.wz=x+a/2,z; row.append(q); x+=a
            s.syl[li]=row
    def syls(s,*li): return [q for l in li for q in s.syl[l]]
    def depth(s,z): return abs(z-s.fold)*math.sin(math.radians(s.tilt))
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
def glide(t,keys):
    """finger path: keys (time, x, z); it rests between a pair of equal places and eases from one to the next"""
    return kf(t,*[(k[0],(k[1],k[2])) for k in keys])
@shot('s5b',exp=1.0,bl=.10,th=1.3)
def s5b(c):
    S=c.S; W=S.node(pitch=-20); desk(W); pg=W.node(rot=1.6); P=Page(pg,{0:0,1:1,2:2,3:3}); t0=c.at('w4'); T=[t0+a for a in W4]; Y=P.syls(0,1,2,3); hand=pointing(pg,w=.071)
    S.amb='#6a6fb0'; S.ambk=.17; S.top='#8a90d0'; S.topk=.06; S.bg='#1a0e0a'; S.ao=.6; S.aor=.18
    W.light(Light(-1.25,1.05,.90,2.9,'#ffc27c',r=.20)); W.light(Light(.9,-.2,2.2,1.5,'#ffd3a4',r=.8)); read=pg.light(Light(0,0,.42,.10,'#ffdcaa',r=.14,range=.9))
    under=lambda i,dx=0.,dz=0.:(Y[i].wx+dx,Y[i].wz-.100+dz)
    K=[(0.,*under(2,.03)),(.26,*under(2,.05)),(.66,*under(3,-.02))]
    for i in range(3,20):
        a=T[i]; b=T[i+1] if i<19 else a+.45; last=i in(8,12,19); K.append((a+.02,*under(i,-.01))); 
        if not last: K.append((max(a+.03,min(b-.13,a+.16)),*under(i,.02)))
    K+=[(T[8]+.34,*under(8,.05)),(T[8]+.42,*under(8,.05)),(T[8]+.98,*under(9,-.03)),(T[9]-.10,*under(9,-.03)),(T[12]+.24,*under(12,.05)),(T[13]-.09,*under(13,-.02)),(T[19]+.40,*under(19,.03)),(6.95,*under(19,.03)),(7.42,*under(18,.06)),(c.dur,*under(18,.06))]; K.sort()
    lift=lambda p:sum(math.sin(math.pi*clamp((p-a)/(b-a))) for a,b in ((.26,.66),(T[8]+.42,T[8]+.98),(T[12]+.24,T[13]-.09)))+.35*sum(math.sin(math.pi*clamp((p-a)/.16)) for a in (T[9]-.42,T[9]-.22))
    for i in range(3,20): c.snd('fold',T[i],.35,Y[i].wx*.6,'strokes of one handwritten syllable settle on paper, tiny')
    c.snd('tap',T[9]-.34,.25,-.4,'fingertip on paper'); c.snd('tap',T[9]-.14,.3,-.4,'fingertip on paper'); c.snd('paper',6.40,.4,.2,'the page trembles with a soft laugh')
    def up(t):
        p=twos(t)
        for q,a in zip(Y,T): q.set(clamp((p-a+.12)/.42))
        x,z=glide(p,K); l=lift(p); hand.x,hand.z=x,z+.018*l; hand.d=.016+.05*l; hand.pitch=-3.5; hand.rot=math.degrees(math.atan2(1.0-x,z+2.1)); hand.idx.rot=1.5*math.sin(p*5.1)*(1-l)
        k=round((p-6.40)*12); u=max(0,p-6.40); sh=(1 if k%2==0 else -1)*math.exp(-u*3.4) if p>=6.39 else 0.; W.z=.0095*sh; W.rot=.32*sh; hand.z+=.006*sh
        read.x,read.z=x-.03,z+.12
        s=smoother(t/6.2); cz=.060-.120*s; look(S,-.05+.04*s,cz,2.80+.36*s,-.05+.04*s,cz,0,fov=32,ap=.10-.05*s,focus=2.80+.36*s+.34*(z+.09)*(1-.6*s))
    return up
# ---------------------------------------------------------------- what he saw
class Gap:
    """the edges of the door close to the lens, out of focus: panel with dim hanji squares on the left, post on the right. w = opening as a part of the frame width"""
    def __init__(s,S,cam,dist=1.1,fov=28,w=.40,off=.02):
        s.S=S; W=2*dist*math.tan(math.radians(fov/2)); s.W=W; s.n=S.node(x=cam[0],z=cam[1],d=cam[2]-dist); a,b=(off-w/2)*W,(off+w/2)*W; k=dict(ppu=900,wob=0)
        L=s.n.node(x=a); R=s.n.node(x=b); s.L,s.R=L,R; H=W*.62
        L.sheet(rrect(-.115*W,-H,.115*W,2*H,.002),'#4a2c1d',d=.0,th=.04,**k); L.sheet(None,'#d9b583',rect=(-.62*W,-H,-.10*W,H),d=-.02,emi='#ff9a45',glow=.085,glowlo=1.,gcon=.3,flags=0,name='gp'); L.sheet(union(*[rrect(-.62*W,z*W-.007*W,.52*W,.014*W,0) for z in (-.27,-.10,.07,.24)],*[rrect(x*W-.007*W,-H,.014*W,2*H,0) for x in (-.24,-.38,-.52)]),'#3a2217',d=-.004,th=.01,**k)
        R.sheet(rrect(0,-H,.13*W,2*H,.002),'#4a2c1d',d=.0,th=.05,**k); R.sheet(rrect(.10*W,-H,.6*W,2*H,0),'#3d3142',d=-.01,ppu=300,wob=0)
        S.light(Light(cam[0]+.5,cam[1]+.45,cam[2]+.25,.16,'#7f9dff',r=.12,range=1.9))
class Lids:
    """his eyelids: soft dark shapes right before the lens. set(0) open .. set(1) shut"""
    def __init__(s,S,cam,dist=.45,fov=28):
        W=2*dist*math.tan(math.radians(fov/2)); s.W=W; s.n=S.node(x=cam[0],z=cam[1],d=cam[2]-dist); k=dict(ppu=500,wob=0,th=0,flags=0,emi='#160d16',glow=.25,glowlo=1.)
        s.u=s.n.sheet(blob([(-.75*W,.9*W,1),(-.75*W,.10*W,1),(-.35*W,.02*W),(0,0),(.35*W,.02*W),(.75*W,.10*W,1),(.75*W,.9*W,1)]),'#0d0810',d=0,**k); s.d=s.n.sheet(blob([(-.75*W,-.9*W,1),(-.75*W,-.10*W,1),(-.35*W,-.03*W),(0,0),(.35*W,-.03*W),(.75*W,-.10*W,1),(.75*W,-.9*W,1)]),'#0d0810',d=.004,**k); s.set(0)
    def set(s,u): s.u.visible=s.d.visible=u>.001; s.u.z=s.W*(.42*(1-u)-.04); s.d.z=-s.W*(.42*(1-u)-.02)+0.
@shot('s5c',exp=1.0)
def s5c(c):
    S=c.S; r=room(S,gap=0.,cal='4',moon=False,lampk=1.,sickle_=False); r.fill.power=3.2; r.lamp.set(.62); r.cal.x,r.cal.z=.02,1.66; cam0=(0.,1.10,7.05); gap=Gap(S,cam0); lids=Lids(S,cam0); t0=c.at('l1'); B0,B1,B2,B3=t0+1.36,t0+1.56,t0+1.66,t0+1.92
    w=Her(S,x=.14,d=.70,ppu=620); w.sit(); w.root.z=-.03; w.lap.visible=False; bd=dict(L=bandage(w,w.armL),R=bandage(w,w.armR)); hub=S.node(d=.98); rib=S.node(d=.95); rs=rib.sheet(None,'#fbf8ee',rect=(-.5,-.014,.5,.014),d=0,th=.004,gcon=.12,name='ribbon'); roll=S.node(); roll.sheet(ell(0,0,.042,.036),'#fbf8ee',d=0,th=.03,ppu=700,round=.01); inked(roll.sheets[0],700,lambda line,dot:[line([(.022*math.cos(a)*(1-a/14),.019*math.sin(a)*(1-a/14)) for a in np.linspace(0,11,30)],.004,taper=False)],'#bdb5a2')
    c.snd('cloth',.25,.5,0,'bandage wound round a hand, quiet, heard through a door'); c.snd('cloth',1.2,.4,0,'bandage'); c.snd('cloth',2.55,.5,0,'bandage, another night'); st={}
    def up(t):
        p=twos(t); n2=t>=(B1+B2)/2; k=-1 if n2 else 1    # k=1: first night (she sits right of the lamp, left hand); k=-1: mirrored
        if st.get('n')!=n2: st['n']=n2; r.cal.set('18' if n2 else '4')
        lids.set(ramp(t,B0,B1)*(1-ramp(t,B2,B3))); q=p-(B2 if n2 else -.6); w.root.x=.14*k; r.lamp.x=-.10-.40*k; r.lamp.d=-.12
        A,Bm=(w.armL,w.armR) if k>0 else (w.armR,w.armL); hx,hz=w.root.x-.085*k,.640+.006*math.sin(p*2.1); done=ramp(q,1.15,1.45) if n2 else 0.
        hz+=.10*done; hx-=.05*done*k; f=2*math.pi*(q*1.15); ox,oz,od=hx+(.115+.02*math.cos(f*.5))*math.cos(f)*1.0*k+.05*k,hz+.020+.085*math.sin(f),.17+.10*math.cos(f+1.2)
        ox,oz,od=ox+(w.root.x+.20*k-ox)*done,oz+(.52-oz)*done,od+(.20-od)*done
        hold(w,A,hx,hz,du=.05,dl=.19,elbow=-k,h=10*k*math.sin(p*2.3)*(1-done)+8*k*math.sin(q*7)*done); hold(w,Bm,ox,oz,du=.04,dl=od,elbow=k); bd['L'].visible,bd['R'].visible=k>0,k<0; b=bd['L' if k>0 else 'R']; g=clamp(.45+.22*q) if n2 else clamp(.35+.20*q); b.sz=b.sx=.55+.45*g
        x0,z0,x1,z1=hx+.03*k,hz+.035,ox-.03*k,oz+.02; L=math.hypot(x1-x0,z1-z0); rib.x,rib.z,rib.rot,rib.sx,rib.d=(x0+x1)/2,(z0+z1)/2,math.degrees(math.atan2(z1-z0,x1-x0)),L,.70+(.19+od)/2+.02; roll.x,roll.z,roll.d,roll.rot=x1+.012*k,z1,.70+od+.03,-math.degrees(f)
        w.neck.rot=(-3.5+1.5*math.sin(f))*k*(1-.6*done); bow(w,.7+.12*math.sin(f+.6)-.5*done+.8*math.exp(-((q-1.72)/.09)**2)*n2); breathe(w,p,.006); act(w,p,eyes='down',mouth_='smile' if done>.4 else 'shut',look=(-.8*k+.4*math.cos(f)*k*(1-done),-1.),turn=-.28*k,brow=.5 if done>.4 else .1,seed=3 if n2 else 8)
        cx=.010*math.sin(t*1.3); cz=.008*math.sin(t*1.9+.6); z=smooth(t/c.dur); look(S,cam0[0]+cx,cam0[1]+cz,cam0[2]-.10*z,.0+.4*cx,1.10+.4*cz,.7,fov=28,ap=.032,focus=6.30-.10*z)
    return up
# <<s5d
# ---------------------------------------------------------------- his eyes, for the first time in the film
@functools.lru_cache(None)
def him():
    """the husband of the replay (s5r.Hub) for a close-up: real eyelids cut from paper, dark wet eyes that can look, ears that turn with the head, half a smile"""
    from s5r import Hub
    from shapely.ops import transform
    class Him(Hub):
        lid=0.; sq=0.; wet=1.; sm=0.; half=0.; press=0.; earl=1.; shine=1.
        def build(s):
            super().build(); s.earz.visible=False; k=s.ppu; H=s.head; hair=lambda sh,L,w=.0042:inked(sh,k,lambda line,dot:[line(l,w) for l in L],'#aaa39a')
            s.earn=[H.node(x=q*.232,z=.195) for q in (-1,1)]
            for q,n in zip((-1,1),s.earn):
                a=s.S(n,blob([(q*-.030,.046),(q*.006,.062),(q*.036,.040),(q*.038,.004),(q*.020,-.036),(q*-.004,-.058),(q*-.026,-.040)]),SKIN2,d=0,bevel=1.5,round=.016); inked(a,k,lambda line,dot,q=q:[line([(q*-.012,.040),(q*.010,.044),(q*.023,.026),(q*.022,.002),(q*.006,-.018)],.0055),line([(q*-.010,.012),(q*.004,.016),(q*.006,.000),(q*-.004,-.012)],.0065)],'#a8623f')
            for q in (-1,1): pass
            hair(s.sideh,[[(q*(.170+.012*i),.355-.012*i),(q*(.196+.010*i),.300-.010*i),(q*(.200+.010*i),.240)] for q in (-1,1) for i in range(4)]); hair(s.bald,[[(x,.44-abs(x)*.35),(x*1.02,.42-abs(x)*.45),(x*1.02,.375-abs(x)*.30)] for x in np.linspace(-.17,.17,15)])
        def pose(s,**k):
            """set and redraw only when something changed"""
            for a,v in k.items(): setattr(s,a,v)
            st=tuple(np.round([s.lid,s.sq,s.wet,s.sm,s.half,s.press,s.shine,s.turn,s.nod,s.brow,*s.look],3))
            if getattr(s,'_pst',None)!=st: s._pst=st; s.feat.sheets.clear(); s.draw_face()
            return s
        def draw_face(s):
            F=s.feat; th=math.radians(s.turn*s.DEG); nu=s.nod*.050; R,ZC=s.R,s.ZC; st=math.sin(th); ct=math.cos(th); lx,lz=s.look; k0=dict(th=.002,wob=0); no=dict(th=0,wob=0,flags=0)
            def mp(x,z,up=0.):
                x,z=np.asarray(x,float),np.asarray(z,float); ro=np.sqrt(np.maximum(1e-4,R*R-(z-ZC)**2)); f=np.arcsin(np.clip(x/ro,-1,1))+th; return (ro+up)*np.sin(f),z+nu*np.cos(f)
            P=lambda pts,up=0.:[tuple(float(a) for a in mp(x,z,up))+tuple(r) for x,z,*r in pts]; W=lambda g,up=0.:transform(lambda x,z:mp(x,z,up),g).buffer(0); fc=lambda x,z:math.cos(math.asin(max(-1,min(1,x/math.sqrt(max(1e-4,R*R-(z-ZC)**2)))))+th)
            s.hat.x=st*.03
            if hasattr(s,'earn'):
                for q,n in zip((-1,1),s.earn): c=-q*st; n.x=q*.232*ct+.004*q; n.z=.195-nu*.5; n.d=.016 if c>.12 else -.004; n.sx=(1+.25*c)*(s.earl if q<0 else 1); n.sz=s.earl if q<0 else 1
                s.sideh.x=st*.012; s.sideh.z=s.bald.z=-nu*.35; s.bald.x=st*.010
            for q in (-1,1): s.S(F,W(ell(q*.145,.128,.046,.035+.004*s.sq)),BLUSH,d=0,th=.003,wob=0,bevel=.3)
            def lines(line,dot):
                for q in (-1,1):
                    g=.004*s.sm; line(P([(q*.068,.134),(q*.107,.104+g),(q*.110,.062+g)]),.0055)
                    for j in (0,1,2)[:3 if s.sq>.3 else 2]: line(P([(q*.139,.228-j*.014),(q*.166,.240-j*.026)]),.0045,n=5)
                    line(P([(q*.046,.187-.002*s.sq),(q*.080,.178+.004*s.sq),(q*.114,.190+.002*s.sq)]),.0050)
                for z,w in ((.348,.090),(.322,.070)): line(P([(-w,z-.004),(0,z+.004+.003*s.brow),(w,z-.004)]),.0042)
                if s.brow>.4: [line(P([(q*.012,.262),(q*.016,.284)]),.0045,n=5) for q in (-1,1)]
            base=s.S(F,ell(0,.2,.215,.205),s.skin,d=-.004,th=0,wob=0,bevel=0,flags=0); inked(base,s.ppu,lines,'#a86f4c')
            for q in (-1,1):
                cx,cz=q*.081,.2205; U=lambda u,v:(cx+q*u,cz+v); op=[(-.037,-.005),(-.021,.0150),(.000,.0225),(.021,.0160),(.040,-.009)]; lo=[(-.037,-.005),(-.018,-.0170),(.003,-.0205),(.023,-.0175),(.040,-.009)]; sh=[(-.037,-.006),(-.020,-.0145),(.001,-.0170),(.022,-.0150),(.040,-.010)]
                L=max(0.,min(1.,s.lid)); e=[(a[0],a[1]+(b[1]-a[1])*L) for a,b in zip(op,sh)]; b_=[(a[0],min(a[1]+(.0125*s.sq*(1 if 0<i<4 else 0)),e[i][1]+.0005)) for i,a in enumerate(lo)]
                eye=blob([U(*op[0])+(1,)]+[U(*a) for a in op[1:-1]]+[U(*op[-1])+(1,)]+[U(*a) for a in lo[-2:0:-1]]); x,z=cx+lx*.0135,cz+.001+lz*.0105; vis=L<.93
                if vis:
                    s.S(F,W(eye),'#f3e3cd',d=.004,gcon=.05,**k0); g=clip(ell(x,z,.0205,.0220),eye); s.S(F,W(g),'#2a1710',d=.0062,gcon=.02,**k0)
                    s.S(F,W(clip(cut(ell(x,z,.0178,.0192),ell(x-.0035,z+.0050,.0165,.0180)),eye)),'#8a4f22',d=.0070,emi='#ff9a45',glow=.10*s.shine,glowlo=1.,**no); s.S(F,W(ell(x,z,.0098,.0106)),'#0d0706',d=.0074,gcon=.02,**no)
                # lids: paper, a little darker than the skin; the upper one carries the lashes
                top=[(-.046,.004),(-.026,.030),(.000,.0370),(.026,.0310),(.049,-.002)]; s.S(F,W(blob([U(*top[0])+(1,)]+[U(*a) for a in top[1:-1]]+[U(*top[-1])+(1,)]+[U(*a) for a in e[::-1]])),mix(s.skin,'#b9764f',.20),d=.0105,th=.004,wob=0,bevel=1.1,round=.006)
                s.S(F,W(stroke([U(*a) for a in e],[.0045,.0078,.0086,.0078,.0045])),'#2c1a15',d=.0125,**k0); bot=[(-.040,-.012),(-.020,-.031),(.004,-.036),(.026,-.031),(.044,-.014)]
                s.S(F,W(blob([U(*b_[0])+(1,)]+[U(*a) for a in b_[1:-1]]+[U(*b_[-1])+(1,)]+[U(*a) for a in bot[::-1]])),mix(s.skin,'#c77e60',.16),d=.0095,th=.003,wob=0,bevel=.8,round=.006)
                if vis:   # what makes them wet: a bright rim of water on the lower lid and the lit gap of the door mirrored in the eye
                    wl=[(a[0],a[1]+.0022) for a in b_[1:]]; s.S(F,W(stroke([U(*a) for a in wl],[.0030,.0050*s.wet+.0005,.0042*s.wet+.0005,.0015])),'#ffeedd',d=.0118,emi='#ffd9ae',glow=.30*s.wet*s.shine,glowlo=1.,**no)
                    hx=x-.0085; s.S(F,W(clip(stroke([(hx,z+.0125),(hx-.0012,z+.003),(hx,z-.0065)],[.0030,.0054,.0030]),eye)),'#fff4e0',d=.0082,emi='#ffd79c',glow=1.1*s.shine,glowlo=1.,**no); s.S(F,W(clip(ell(x+.0078,z-.0085,.0030),eye)),'#fff8ec',d=.0082,emi='#ffffff',glow=.30,glowlo=1.,**no)
                br=s.brow; s.S(F,blob(P([(q*.030,.268+br*.022),(q*.052,.287+br*.018),(q*.080,.297+br*.010),(q*.131,.268-br*.014),(q*.120,.254-br*.012),(q*.078,.273+br*.010),(q*.036,.254+br*.022)],.006)),'#e9e4db',d=.016,th=.007,wob=0,bevel=1.2)
            (nx,nz),(tx,tz)=mp(0,.135,.022),mp(0,.202); s.S(F,blob([(nx-.030,nz+.022),(nx-.038,nz-.005),(nx,nz-.024),(nx+.038,nz-.005),(nx+.030,nz+.022),(float(tx),float(tz))]),SKIN2,d=.020,th=.012,wob=0,bevel=1.3)
            # moustache and mouth: half = only the corner on the side of the gap goes up
            m=s.sm; up_=lambda q:m*(1 if q<0 else 1-s.half); 
            for q in (-1,1): u=up_(q); s.S(F,blob(P([(q*.003,.110),(q*.050,.106+.004*u),(q*.092,.082+.014*u),(q*.048,.083+.006*u),(q*.003,.091)],.010)),'#e9e4db',d=.022,th=.007,wob=0,bevel=1.2)
            a,b=up_(-1),up_(1); w=.034+.010*max(m,0); s.S(F,stroke(P([(-w,.061+.016*a),(-w*.45,.0545+.003*a),(.0,.0540-.004*m),(w*.45,.0545+.003*b),(w,.061+.016*b)]),[.0045,.0085-.002*s.press,.0095-.003*s.press,.0085-.002*s.press,.0045]),'#8f4338',d=.0145,**k0)
    return Him
def hatprop(p,ppu):
    """his hat as a loose object, exactly the one that sits on his head; origin = middle of the brim"""
    n=p.hip.node(); [n.sheets.append(q) for q in p.hat.sheets]; return n
class Beam:
    """warm light through a door that is open a finger wide: a lamp far to the left in front of him behind two blinds nobody can see (black + additive). x0,x1 = edges of the strip on the plane d=pd, soft = blur of its edges"""
    def __init__(s,S,at,aim,pd,power=8.,color='#ffc27c',near=.34,soft=.05,wide=-.70):
        s.at,s.aim,s.pd,s.near=at,aim,pd,near; v=np.array(aim,float)-np.array(at,float); D=np.linalg.norm(v); s.k=near/D; s.l=S.light(Light(*at,power,color,r=soft*s.k/2.2,facing=tuple(v/D),wide=wide)); s.p0=power; k=dict(flags=CAST|ADD|UNLIT,grain=-1,th=0,reach=0.)
        s.n=S.node(); s.A,s.B=[s.n.sheet(None,'#000000',rect=r,**k) for r in ((-1.2,-.6,0,.6),(0,-.6,1.2,.6))]; g=np.exp(-((np.linspace(-1,1,64)[None]**2+np.linspace(-1,1,64)[:,None]**2)/.22)); s.sh=s.n.sheet(None,'#000000',rect=(-.5,-.5,.5,.5),**k); s.sh.alpha=mask_tex(np.clip(g*1.15-.08,0,1)); s.sh.visible=False
    def set(s,x0,x1,level=1.,shade=None):
        """shade=(x,z,size,strength): a soft shadow of somebody moving in the room, in the same plane as the strip"""
        s.l.power=s.p0*level; f=lambda x,z:tuple(a+(b-a)*s.k for a,b in zip(s.at,(x,z,s.pd)))
        for q,x in ((s.A,x0),(s.B,x1)): q.x,q.z,q.d=f(x,s.aim[1])
        s.sh.visible=shade is not None and shade[3]>0
        if s.sh.visible: q=s.sh; q.x,q.z,q.d=f(shade[0],shade[1]); q.d+=.004; q.sx=q.sz=shade[2]*s.k*2
        return s
@shot('s5d',exp=1.05)
def s5d(c):
    """the other side of the gap: his eyes. The strip of light tells it: first it shows the eye that watches her, then, when he steps back, the good ear and the hand behind it"""
    S=c.S; T=c.syl('l2'); k=corridor(S,gap=.075); XG=-.0625
    for n in k.panels: n.sheets[0].glow=.05; n.sheets[0].emi=lin('#ff9a45')
    k.fill.power=.10; k.slit.power=1.1; k.slit.range=3.; k.moon.x,k.moon.z,k.moon.d,k.moon.power=2.6,2.9,2.6,3.2; k.moon.r=.5; S.ambk=.16; S.topk=.10
    m=him()(S,x=.30,d=.62,ppu=1000,bt=-.6); m.hatoff(); hat=hatprop(m,1000)
    for n,_ in m.root.walk():
        for q in n.sheets: q.lm=110
    beam=Beam(S,(-1.25,1.52,2.35),(.20,1.50,.66),.66)
    def up(t):
        p=twos(t); m.pose(turn=-1.,look=(-1.,0.),nod=0.,lid=.12,sq=.1,brow=.5,sm=.1,half=0.,wet=1.)
        hat.z,hat.d=1.04,.19; m.hat.visible=False
        beam.set(.06,.21); look(S,.24,1.50,3.75,.24,1.50,.6,fov=23.4,ap=.04,focus=3.10)
    return up
# s5d>>
