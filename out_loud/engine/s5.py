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
        if s.eyes not in('down','open','low') or (s.eyes=='open' and not s.wet): return super().draw_face()
        noeyes(s,Wife); F=s.feat; t=s.turn; lx,lz=s.look; sq=1-.22*abs(t); k0=dict(th=.002,wob=0)
        for k in (-1,1):
            ex,ez=k*.092*sq+t*.105,.232
            if s.eyes=='low':      # ashamed: heavy lids that fall to the outside, only a crescent of the eye is left, the look is on her hands
                U=[(ex-k*.036,ez+.004),(ex-k*.012,ez+.001),(ex+k*.014,ez-.007),(ex+k*.038,ez-.020)]; x=ex+lx*.012; und=blob([(q[0],q[1]-.001,1) for q in U]+[(ex+k*.05,ez-.08,1),(ex-k*.05,ez-.08,1)]); s.S(F,clip(ell(x,ez-.016,.0175,.0165),und),INKC,d=.004,**k0)
                s.S(F,stroke(U,[.006,.011,.0125,.007]),INKC,d=.006,**k0); s.S(F,stroke([(ex-k*.034,ez+.026),(ex,ez+.026),(ex+k*.036,ez+.006)],[.002,.0055,.002]),'#b87f5c',d=.004,**k0); s.S(F,stroke([(ex-k*.026,ez-.036),(ex,ez-.040),(ex+k*.028,ez-.038)],[.002,.0045,.002]),'#b87f5c',d=.003,**k0); continue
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
    r.scarfl=S.light(Light(.75,1.55,1.0,.62,'#ffcd9c',r=.3,range=1.6))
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
        lx,lz=kf(p,(.30,(-.25,.51)),(.72,(n.x-.215,n.z-.09))); q=math.radians(n.pitch+172*(1-min(o,1)))
        rx,rz,fd=kf(p,(.0,(n.x+.215,n.z+.02,.0)),(.62,(n.x+.215,n.z-.08,.0)),(.80,(n.x+.185,n.z-.13,.03)),(1.0,(n.x+.235,.655,.16)),(1.36,(n.x+.215,n.z-.09,.0)))
        fr=.20 if .79<p<.90 else 0.; hold(w,w.armL,lx,lz+.27*fr,dl=.22+.22*(1-ramp(p,.30,.72))+fr,elbow=-1,h=-28*(1-ramp(p,.30,.72))); hold(w,w.armR,rx,rz+.27*fr,dl=.22+max(fd,fr),elbow=1)      # fr: while the letter swings open both hands stay in front of it
        # body and face: a breath with closed eyes, then the first word
        w.hip.sz=1+.024*br+.012*sniff+.004*math.sin(p*1.9); w.neck.rot=-1.5+1.2*math.sin(p*1.1)+3.0*br; w.neck.z=.80+.008*br-.008*ramp(p,2.05,2.35)
        m=lips(p-t0,(.03,.52,'o'),(.52,.70,'u'),(.80,1.18,'i'),(1.98,2.30,'i'),(1.24,1.78,'smile'),(2.30,9,'smile'))
        ey='shut' if 1.32<p<1.88 or 3.62<p<3.78 else 'down' if .25<p<1.32 or p>1.95 else 'open'; lk=(kf(p,(.2,-.6),(.6,0),(2.2,-.9),(2.9,-.2),(3.3,.3),(4.2,.8)),-1.); bow(w,kf(p,(0,.7),(1.2,.8),(1.7,-.35),(2.0,-.3),(2.35,.8),(3.5,.9),(4.1,.6),(4.4,.9)))
        act(w,p,eyes=ey,mouth_=m,look=lk,turn=-.12*(1-ramp(p,.2,.7)),brow=.35*ramp(p,3.3,3.7)+.2,seed=5,blink=False)
        glow.power=.16*clamp(o)*ramp(p,.8,1.3)
        z=smoother(t/c.dur); look(S,-.14+.30*z,1.80-.10*z,6.35-1.05*z,-.14+.31*z,1.05-.10*z,.6,fov=36,ap=.03,focus=5.65-1.05*z)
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
                r=np.random.default_rng(li*31+k); a=adv*.8 if ch=='?' else adv; q=Syl(pn,ch,x+a/2+r.normal(0,.004),z-fold+r.normal(0,.006),seed=700+li*20+k,em=em,rot=r.normal(0,1.4)); q.wx,q.wz=x+a/2,z; q.n.d+=2.2*max(0.,z+.115-fold)*math.sin(math.radians(tilt)) if z<fold else 0.; row.append(q); x+=a      # tall strokes under the fold reach over it: they lie on the upper half, not under it
            s.syl[li]=row
    def syls(s,*li): return [q for l in li for q in s.syl[l]]
    def depth(s,z): return abs(z-s.fold)*math.sin(math.radians(s.tilt))
def pointing(parent,w=.082,ppu=1100,side=1):
    """her right hand from above, pointing up: the tip of the index finger is the origin, w = width of the finger"""
    n=parent.node(sx=w*side,sz=w); k=ppu*w; sk='#efc39c'; P=dict(ppu=k,bevel=1.25,wob=0)
    def f(node,pts,ws,d,col=sk,th=.35,round_=.30): q=node.sheet(stroke(pts,ws),col,d=d,th=th*w,round=round_,edge=mix(col,'#c08a66',.30),**P); q.flags|=PUPPET; return q      # (a light cut edge would look like sand out of focus)
    slv=n.sheet(blob([(-.7,-9.2,1),(3.8,-9.2,1),(4.6,-14),(5.6,-24,1),(-2.6,-24,1),(-1.3,-14)]),'#d9a3ae',d=.52*w,th=.5*w,round=.35,**P); inked(slv,k,lambda line,dot:[line([(a,-10),(a+b,-13),(a+b*.6,-17)],.07) for a,b in ((.2,.5),(2.2,-.4),(3.4,.6))],'#b97f8c')
    cf=n.sheet(rrect(-.95,-9.9,5.0,1.25,.35),'#f4e6e6',d=.66*w,th=.4*w,round=.35,**P); inked(cf,k,lambda line,dot:[line([(-.7,z),(1.5,z-.06),(3.8,z)],.05,taper=False) for z in (-9.5,-9.05)],'#d9bcc2')
    f(n,[(-.1,-7.4),(-1.25,-6.0),(-1.5,-4.9),(-1.2,-3.9)],[1.9,1.45,1.22,1.0],.10*w,mix(sk,'#c98a63',.10)); n.sheet(ell(-1.22,-3.95,.24,.34,14),'#f7dcc8',d=.125*w,th=0,round=.1,ppu=k,wob=0,flags=0)
    back=n.sheet(blob([(-.52,-4.6),(.3,-4.15),(1.3,-4.0),(2.3,-4.2),(3.35,-4.8),(3.62,-6.0),(3.2,-7.8),(3.05,-9.6,1),(-.05,-9.6,1),(-.35,-7.8),(-.72,-6.0)]),sk,d=.22*w,th=.35*w,round=.5,edge=mix(sk,'#c08a66',.30),**P); back.flags|=PUPPET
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
    c.spp=(16,64)      # blurred edges: fewer samples leave boiling sand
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
    """two evenings, one the mirror image of the other: the bandaged hand is held out on the left on the 4th, on the right on the 18th; a white strip runs down to the hand with the roll. Nobody is pleased here: she is ashamed"""
    c.spp=(16,64)      # blurred edges: fewer samples leave boiling sand
    S=c.S; r=room(S,gap=0.,cal='4',moon=False,lampk=1.,sickle_=False); r.fill.power=3.2; r.lamp.set(.62); r.cal.x,r.cal.z=.02,1.66; cam0=(0.,1.10,7.05); gap=Gap(S,cam0); lids=Lids(S,cam0); t0=c.at('l1'); B0,B1,B2,B3=t0+1.36,t0+1.56,t0+1.66,t0+1.92; EN=1.02
    w=Her(S,x=.14,d=.70,ppu=620); w.sit(); w.root.z=-.03; w.lap.visible=False; bd=dict(L=bandage(w,w.armL),R=bandage(w,w.armR)); rib=S.node(d=.98); roll=S.node(); roll.sheet(ell(0,0,.042,.036),'#fbf8ee',d=0,th=.03,ppu=700,round=.01); inked(roll.sheets[0],700,lambda line,dot:[line([(.022*math.cos(a)*(1-a/14),.019*math.sin(a)*(1-a/14)) for a in np.linspace(0,11,30)],.004,taper=False)],'#bdb5a2')
    c.snd('cloth',.25,.5,0,'bandage wound round a hand, quiet, heard through a door'); c.snd('cloth',1.2,.4,0,'bandage'); c.snd('cloth',2.55,.5,0,'bandage, another night'); st={}
    def up(t):
        p=twos(t); n2=t>=(B1+B2)/2; k=-1 if n2 else 1    # k=1: first night (she sits right of the lamp, left hand); k=-1: mirrored
        if st.get('n')!=n2: st['n']=n2; r.cal.set('18' if n2 else '4')
        lids.set(ramp(t,B0,B1)*(1-ramp(t,B2,B3))); q=p-(B2 if n2 else -.6); w.root.x=.14*k; r.lamp.x=-.50 if k>0 else 1.66; r.lamp.d=-.12      # behind the door, left on the first night, right on the other: nothing covers her face and her hands
        A,Bm=(w.armL,w.armR) if k>0 else (w.armR,w.armL); f=2*math.pi*q*1.25; end=ramp(q,EN,EN+.30) if n2 else 0.; low=ramp(q,EN+.34,EN+.74) if n2 else 0.; go=1-end      # end: the strip is used up; low: the hand comes down, she looks at it
        ax,az=w.root.x-(.352-.045*low+.018*math.cos(f)*go)*k,.690+.018*math.sin(f)*go-.055*low; bx,bz=w.root.x+(.150+.016*math.cos(f+2.6)*go-.20*math.sin(math.pi*end)*0)*k,.600+.014*math.sin(f+2.6)*go-.20*ramp(end,.45,1.)
        hold(w,A,ax,az,du=.05,dl=.19,elbow=k,h=(4+13*math.sin(f+.5)*go)*k-16*k*low); hold(w,Bm,bx,bz,du=.04,dl=.17,elbow=k); A['hand'].sx=A['hand'].sz=1.22; Bm['hand'].sx=Bm['hand'].sz=1.; bd['L'].visible,bd['R'].visible=k>0,k<0; b=bd['L' if k>0 else 'R']; g=clamp(.62+.30*q) if n2 else clamp(.50+.20*q); b.sz=b.sx=.60+.42*g
        # the strip: from the raised hand down to the roll, it sags and is pulled tight with every turn; at the end only a short tail is left
        an=math.radians(A['up'].rot+A['lo'].rot+A['hand'].rot); hx,hz=ax+.060*math.sin(an),az-.060*math.cos(an); x1,z1=(bx-.01*k,bz-.02); u=over(end,1.) if end<1 else 1.; tx,tz=hx+(.05+.030*math.sin(q*9)*math.exp(-max(0.,q-EN-.3)*3.))*k,hz-.150; x1,z1=x1+(tx-x1)*u,z1+(tz-z1)*u; sag=.030+.022*math.sin(f*1.0+1.2)*go
        rib.sheets.clear(); rib.sheet(stroke([(hx,hz),((hx*2+x1)/3,(hz*2+z1)/3-sag),((hx+2*x1)/3,(hz+2*z1)/3-sag),(x1,z1)],[.030,.031,.031,.030 if end<1 else .024]),'#fbf8ee',d=0,th=.004,ppu=620,gcon=.12,wob=0,name='ribbon'); roll.visible=end<.45; roll.sx=roll.sz=(1-.42*ramp(q,0.,EN))*(1-.72*ramp(end,.05,.45)) if n2 else 1.; roll.x,roll.z,roll.d,roll.rot=bx-.015*k,bz-.045,.98+.02,-math.degrees(f)*k
        w.neck.rot=(4.0+1.2*math.sin(f)*go+3.0*low)*k; w.hip.rot=0.; bow(w,1.0+.10*math.sin(f+.6)*go+.35*low); breathe(w,p,.006); w.hip.sz*=1-.012*low; act(w,p,eyes='shut' if n2 and EN+.86<q<EN+1.02 else 'low',mouth_='sad',look=(-.9*k,-1.),turn=(-.30-.10*low)*k,brow=.85+.25*low,seed=3 if n2 else 8,blink=False)
        cx=.010*math.sin(t*1.3); cz=.008*math.sin(t*1.9+.6); z=smooth(t/c.dur); look(S,cam0[0]+cx,cam0[1]+cz,cam0[2]-.10*z,.0+.4*cx,1.10+.4*cz,.7,fov=28,ap=.032,focus=6.30-.10*z)
    return up
# <<s5d
# ---------------------------------------------------------------- his eyes, for the first time in the film
@functools.lru_cache(None)
def him():
    """the husband of the replay (s5r.Hub) for a close-up: eyelids cut from paper, dark wet eyes that can look, ears that turn with the head, half a smile, hands that can hold a hat and cup an ear"""
    from s5r import Hub
    from shapely.ops import transform
    class Him(Hub):
        lid=0.; sq=0.; wet=1.; sm=0.; half=0.; press=0.; earl=1.; shine=1.; glad=0.; fine=230
        def build(s):
            super().build(); s.earz.visible=False; k=s.ppu; H=s.head; rg=np.random.default_rng(8)
            # a bald crown, white hair round the back of the head and a few long strands combed across it
            H.sheets.remove(s.bald); s.bald=H.node(d=0.); f=[(-.238,.300),(-.250,.342),(-.232,.376),(-.218,.408),(-.180,.424),(-.146,.446),(-.092,.449),(-.045,.461),(.012,.456),(.066,.459),(.118,.443),(.168,.430),(.208,.404),(.230,.372),(.250,.340),(.238,.300)]
            q=s.S(s.bald,blob([(-.20,.27,1)]+f+[(.20,.27,1),(0,.33)]),'#d5d0c8',d=-.012,bevel=1.4,round=.016); inked(q,k,lambda line,dot:[line([(x*.93,z-.026),(x*.98,z-.011),(x*1.0+.003,z+.000)],.0032) for x,z in ((a+(b-a)*t,c_+(e-c_)*t) for (a,c_),(b,e) in zip(f[:-1],f[1:]) for t in (.2,.7))],'#aea79d')
            for i,(pts,w) in enumerate((([(-.200,.345),(-.150,.405),(-.060,.436),(.045,.428),(.118,.398)],.0058),([(-.188,.372),(-.120,.424),(-.020,.447),(.075,.434)],.0046),([(-.206,.318),(-.176,.368),(-.120,.396),(-.050,.402)],.0042))): s.S(s.bald,stroke(pts,[w,w*1.1,w*.8,w*.3]),'#efebe4',d=.0125+.0016*i,th=.003,wob=0)
            inked(s.sideh,k,lambda line,dot:[line([(q*(.182+.011*i),.350-.012*i),(q*(.205+.012*i),.300-.010*i),(q*(.200+.013*i),.235+.004*i)],.0036) for q in (-1,1) for i in range(5)],'#b3aca2')
            s.earn=[H.node(x=q*.232,z=.195) for q in (-1,1)]
            for q,n in zip((-1,1),s.earn):
                a=s.S(n,blob([(q*-.030,.046),(q*.006,.062),(q*.036,.040),(q*.038,.004),(q*.020,-.036),(q*-.004,-.058),(q*-.026,-.040)]),SKIN2,d=0,bevel=1.5,round=.016); inked(a,k,lambda line,dot,q=q:[line([(q*-.012,.040),(q*.010,.044),(q*.023,.026),(q*.022,.002),(q*.006,-.018)],.0055),line([(q*-.010,.012),(q*.004,.016),(q*.006,.000),(q*-.004,-.012)],.0065)],'#a8623f')
            # hands: thumbs that lie over a brim, and a shell of fingers for the ear (armL)
            s.th=[]
            for a,q in ((s.armL,1),(s.armR,-1)):
                h=a['hand']; h.sheets.clear(); s.S(h,blob([(-.036,.008),(-.046,-.040),(-.040,-.085),(0,-.100),(.040,-.085),(.046,-.040),(.036,.008)]),s.skin,d=0,bevel=1.4,round=.018); n=h.node(d=.075); s.S(n,stroke([(q*-.030,-.018),(q*-.040,-.050),(q*-.020,-.082)],[.038,.034,.029]),s.skin,d=0,bevel=1.5,round=.014); s.th.append(n)
            c=s.cup=s.armL['hand'].node(rot=180); c.visible=False; c.sheets=[]
            for i,(pts,w) in enumerate((([(-.036,.075),(-.052,.130),(-.036,.172)],.036),([(-.010,.085),(-.018,.150),(.004,.190)],.037),([(.016,.080),(.016,.142),(.038,.176)],.035))): s.S(c,stroke(pts,[w,w*.98,w*.82]),mix(s.skin,'#c98a63',.10*(2-i)),d=-.012+.004*i,bevel=1.5,round=.014)
            s.S(c,blob([(-.034,-.010),(-.052,.035),(-.055,.085),(-.028,.112),(.018,.104),(.036,.060),(.032,-.010)]),s.skin,d=.002,bevel=1.4,round=.018); s.S(c,stroke([(.020,.010),(.052,.030),(.066,.060)],[.038,.034,.028]),s.skin,d=.030,bevel=1.5,round=.014)
        def cupped(s,on): s.cup.visible=on; s.armL['hand'].sheets[0].visible=not on; s.th[0].visible=not on
        def pose(s,**k):
            """set and redraw only when something changed"""
            for a,v in k.items(): setattr(s,a,v)
            st=tuple(float(x) for x in np.round([s.lid,s.sq,s.wet,s.sm,s.half,s.press,s.shine,s.glad,s.turn,s.nod,s.brow,s.earl,*s.look],3))
            if getattr(s,'_pst',None)!=st:
                s._pst=st; s.feat.sheets.clear(); s.draw_face()
                for q in s.feat.sheets: q.lm=s.fine
            return s
        def draw_face(s):
            F=s.feat; th=math.radians(s.turn*s.DEG); nu=s.nod*.050; R,ZC=s.R,s.ZC; st=math.sin(th); ct=math.cos(th); lx,lz=s.look; k0=dict(th=.002,wob=0); no=dict(th=0,wob=0,flags=0)
            def mp(x,z,up=0.):
                x,z=np.asarray(x,float),np.asarray(z,float); ro=np.sqrt(np.maximum(1e-4,R*R-(z-ZC)**2)); f=np.arcsin(np.clip(x/ro,-1,1))+th; return (ro+up)*np.sin(f),z+nu*np.cos(f)
            P=lambda pts,up=0.:[tuple(float(a) for a in mp(x,z,up))+tuple(r) for x,z,*r in pts]; W=lambda g,up=0.:transform(lambda x,z:mp(x,z,up),g).buffer(0)
            s.hat.x=st*.03
            if hasattr(s,'earn'):
                for q,n in zip((-1,1),s.earn): c=-q*st; n.x=q*.232*ct+.004*q; n.z=.195-nu*.5; n.d=.016 if c>.12 else -.004; n.sx=(1+.25*c)*(s.earl if q<0 else 1); n.sz=s.earl if q<0 else 1
                s.sideh.x=st*.012; s.sideh.z=-nu*.35; s.bald.z=nu*.25; s.bald.x=st*.012
            for q in (-1,1): s.S(F,W(ell(q*.145,.128,.046,.035+.004*s.sq)),BLUSH,d=0,th=.003,wob=0,bevel=.3)
            def lines(line,dot):
                for q in (-1,1):
                    g=.004*s.sm; line(P([(q*.068,.134),(q*.107,.104+g),(q*.110,.062+g)]),.0055)
                    for j in (0,1,2)[:3 if s.sq>.3 else 2]: line(P([(q*.139,.228-j*.014),(q*.166,.240-j*.026)]),.0045,n=5)
                    line(P([(q*.046,.187-.002*s.sq),(q*.080,.178+.004*s.sq),(q*.114,.190+.002*s.sq)]),.0048)
                for z,w in ((.346,.088),(.321,.068)): line(P([(-w,z-.004),(0,z+.004+.003*s.brow),(w,z-.004)]),.0042)
                if s.brow>.4: [line(P([(q*.012,.262),(q*.016,.284)]),.0040,n=5) for q in (-1,1)]
            base=s.S(F,ell(0,.2,.215,.205),s.skin,d=-.004,th=0,wob=0,bevel=0,flags=0); inked(base,s.ppu,lines,'#a86f4c')
            for q in (-1,1):
                cx,cz=q*.081,.2205; U=lambda u,v:(cx+q*u,cz+v); op=[(-.037,-.005),(-.021,.0150),(.000,.0225),(.021,.0160),(.040,-.009)]; L=max(0.,min(1.,s.lid)); dn=clamp((L-.40)/.25)*(lz<-.5); lo=[(-.037,-.005),(-.018,-.0170-.004*dn),(.003,-.0205-.005*dn),(.023,-.0175-.004*dn),(.040,-.009)]; sh=[(-.037,-.006),(-.020,-.0145),(.001,-.0170),(.022,-.0150),(.040,-.010)]
                if s.glad>0: ar=[(-.038,-.0125),(-.021,-.0025),(.001,.0018),(.022,-.0020),(.041,-.0135)]; sh,lo=[[(a+(c-a)*w_,b+(d-b)*w_) for (a,b),(c,d) in zip(q_,ar)] for q_,w_ in ((sh,s.glad),(lo,s.glad*L**2))]      # a smile pushes the lower lid up: the closed line bends like a hill
                e=[(a[0],a[1]+(b[1]-a[1])*min(1.,L*(1+.12*math.sin(math.pi*L)*(1 if i==2 else 0)))) for i,(a,b) in enumerate(zip(op,sh))]; b_=[(a[0],min(a[1]+(.0125*s.sq*(1 if 0<i<4 else 0)),e[i][1]+.0005)) for i,a in enumerate(lo)]
                eye=blob([U(*op[0])+(1,)]+[U(*a) for a in op[1:-1]]+[U(*op[-1])+(1,)]+[U(*a) for a in lo[-2:0:-1]]); x,z=cx+lx*.0135,cz+.001+lz*.0105; vis=L<.93
                if vis:
                    s.S(F,W(eye),mix('#f0dfc8','#7a5040',.62*dn),d=.004,gcon=.05,**k0); g=clip(ell(x,z,.0205+.008*dn,.0220+.003*dn),eye); s.S(F,W(g),'#2a1710',d=.0062,gcon=.02,**k0)
                    cr=clip(cut(ell(x,z,.0178,.0192),ell(x-.0035,z+.0050,.0165,.0180)),eye)
                    if not cr.is_empty: s.S(F,W(cr),'#8a4f22',d=.0070,emi='#ff9a45',glow=.09*s.shine,glowlo=1.,**no)
                    s.S(F,W(ell(x,z,.0098,.0106)),'#0d0706',d=.0074,gcon=.02,**no)
                # lids: paper, a little darker than the skin; the upper one carries the lashes
                top=[(-.046,.004),(-.026,.030),(.000,.0370),(.026,.0310),(.049,-.002)]; s.S(F,W(blob([U(*top[0])+(1,)]+[U(*a) for a in top[1:-1]]+[U(*top[-1])+(1,)]+[U(*a) for a in e[::-1]])),mix(s.skin,'#b9764f',.20),d=.0105,th=.004,wob=0,bevel=1.1,round=.006)
                s.S(F,W(stroke([U(*a) for a in e],[.0045,.0078,.0086,.0078,.0045])),'#2c1a15',d=.0125,**k0); bot=[(-.040,-.012),(-.020,-.031),(.004,-.036),(.026,-.031),(.044,-.014)]
                s.S(F,W(blob([U(*b_[0])+(1,)]+[U(*a) for a in b_[1:-1]]+[U(*b_[-1])+(1,)]+[U(*a) for a in bot[::-1]])),mix(s.skin,'#c77e60',.16),d=.0095,th=.003,wob=0,bevel=.8,round=.006)
                if vis:   # what makes them wet: a thin rim of water on the lower lid that gathers to a drop, and the lit gap of the door mirrored in the eye
                    roof=blob([U(e[0][0],-.09)+(1,),U(*e[0])+(1,)]+[U(*a) for a in e[1:-1]]+[U(*e[-1])+(1,),U(e[-1][0],-.09)+(1,)]); y=lambda i,o:b_[i][1]+o; wl=[(b_[1][0]-.004,y(1,.0012)),(b_[2][0],y(2,.0017)),(b_[3][0],y(3,.0015)),(.034,y(4,-.0015))]; k1=dict(emi='#ffd9ae',glowlo=1.,**no); [None if g_.is_empty else s.S(F,W(g_),col_,d=d_,glow=gl_,**k1) for g_,col_,d_,gl_ in ((clip(stroke([U(*a) for a in wl],[.0008,.0016+.0010*s.wet,.0020+.0012*s.wet,.0006]),roof),mix('#e8c7a4','#8a6450',.6*dn),.0118,.10*s.shine*(1-.8*dn)),(clip(ell(*U(.0135,y(2,.0036)),.0042*s.wet,.0027*s.wet),roof),'#fff4e6',.0121,.34*s.shine*(1-.25*dn)))]      # the lid closes over the water
                    hx=x-.0085; sees=lambda g:dn<.55 and not clip(g,eye).is_empty; g1,g2=stroke([(hx,z+.0125),(hx-.0012,z+.003),(hx,z-.0065)],[.0030,.0054,.0030]),ell(x+.0078,z-.0085,.0030); sees(g1) and s.S(F,W(clip(g1,eye)),'#fff4e0',d=.0082,emi='#ffd79c',glow=1.0*s.shine,glowlo=1.,**no); sees(g2) and s.S(F,W(clip(g2,eye)),'#fff8ec',d=.0082,emi='#ffffff',glow=.30,glowlo=1.,**no)
                br=s.brow; s.S(F,blob(P([(q*.030,.268+br*.022),(q*.052,.287+br*.018),(q*.080,.297+br*.010),(q*.131,.268-br*.014),(q*.120,.254-br*.012),(q*.078,.273+br*.010),(q*.036,.254+br*.022)],.006)),'#e9e4db',d=.016,th=.007,wob=0,bevel=1.2)
            (nx,nz),(tx,tz)=mp(0,.135,.022),mp(0,.202); s.S(F,blob([(nx-.030,nz+.022),(nx-.038,nz-.005),(nx,nz-.024),(nx+.038,nz-.005),(nx+.030,nz+.022),(float(tx),float(tz))]),SKIN2,d=.020,th=.012,wob=0,bevel=1.3)
            # moustache and mouth: half = only the corner on the side of the gap goes up
            m=s.sm; up_=lambda q:m*(1 if q<0 else 1-s.half)
            for q in (-1,1): u=up_(q); s.S(F,blob(P([(q*.003,.110),(q*.050,.106+.004*u),(q*.092,.082+.014*u),(q*.048,.083+.006*u),(q*.003,.091)],.010)),'#e9e4db',d=.022,th=.007,wob=0,bevel=1.2)
            a,b=up_(-1),up_(1); w=.034+.010*max(m,0); s.S(F,stroke(P([(-w,.0585+.0185*a),(-w*.45,.0545+.003*a),(.0,.0545-.004*m),(w*.45,.0545+.003*b),(w,.0585+.0185*b)]),[.0045,.0085-.002*s.press,.0095-.003*s.press,.0085-.002*s.press,.0045]),'#8f4338',d=.0145,**k0)
    return Him
def wrist(p,arm,x,z,ang,du,dl=.012,s=1.,elbow=None,dh=-.006):
    """wrist at (x,z) in the space of the hip, hand pointing to `ang` (0 down, 90 right, 180 up), depths of upper arm, forearm (from the upper arm) and hand (from the forearm)"""
    p.reach(arm,x,z,0,elbow); arm['hand'].rot=ang-arm['up'].rot-arm['lo'].rot; arm['up'].d,arm['lo'].d,arm['hand'].d=du,dl,dh; arm['hand'].sx=arm['hand'].sz=s
class Beam:
    """warm light through a door that is open a finger wide: a lamp far to the left in front of him behind two blinds nobody can see (black + additive). x0,x1 = edges of the strip on the plane d=pd, soft = blur of its edges"""
    def __init__(s,S,at,aim,pd,power=8.,color='#ffc27c',near=.34,soft=.05,wide=-.70,range=0.):
        s.at,s.aim,s.pd,s.near=at,aim,pd,near; v=np.array(aim,float)-np.array(at,float); D=np.linalg.norm(v); s.k=near/D; s.l=S.light(Light(*at,power,color,r=soft*s.k/2.2,facing=tuple(v/D),wide=wide,range=range)); s.p0=power; k=dict(flags=CAST|ADD|UNLIT,grain=-1,th=0,reach=0.)
        s.n=S.node(); s.A,s.B=[s.n.sheet(None,'#000000',rect=r,**k) for r in ((-1.2,-.6,0,.6),(0,-.6,1.2,.6))]; g=np.exp(-((np.linspace(-1,1,64)[None]**2+np.linspace(-1,1,64)[:,None]**2)/.22)); s.sh=s.n.sheet(None,'#000000',rect=(-.5,-.5,.5,.5),**k); s.sh.alpha=mask_tex(np.clip(g*1.15-.08,0,1)); s.sh.visible=False
    def set(s,x0,x1,level=1.,shade=None):
        """shade=(x,z,size): a soft shadow of somebody moving in the room, in the same plane as the strip"""
        s.l.power=s.p0*level; f=lambda x,z:tuple(a+(b-a)*s.k for a,b in zip(s.at,(x,z,s.pd)))
        for q,x in ((s.A,x0),(s.B,x1)): q.x,q.z,q.d=f(x,s.aim[1])
        s.sh.visible=shade is not None and shade[2]>.01
        if s.sh.visible: q=s.sh; q.x,q.z,q.d=f(shade[0],shade[1]); q.d+=.004; q.sx=q.sz=shade[2]*s.k*2
        return s
class Shade:
    """her shadow on the paper of the door: the lamp stands behind her, she winds the bandage. Written into the ink of the glowing sheet (ink = dark); (cx,cz) = middle of her head in the units of the sheet, k = her size"""
    def __init__(s,q,cx,cz,k=.125,R=260,dark=.93):
        s.q,s.R,s.k,s.c=q,R,k,(cx,cz); x0,z0,x1,z1=q.b; s.W,s.H=int((x1-x0)*R),int((z1-z0)*R); xx,zz=np.meshgrid(x0+(np.arange(s.W)+.5)/R,z1-(np.arange(s.H)+.5)/R); s.lamp=np.exp(-(((xx-cx-.5*k)/(3.3*k))**2+((zz-cz+.8*k)/(3.7*k))**2)).astype(np.float32); s.dark=dark; q.inkcolor=lin('#1a0f0c'); s.key=None
    def set(s,f,low=0.,reach=1.):
        """f = angle of the hand that goes round, low = how deep she bows, reach = arms up (1) or in the lap (0)"""
        key=(round(math.cos(f),1),round(math.sin(f),1),round(low,2),round(reach,2))
        if key==s.key: return
        s.key=key; x0,z0,x1,z1=s.q.b; k=s.k; hx,hz=s.c[0]+.10*k*low,s.c[1]-.14*k*low; bx,bz=s.c; hr=reach; a=(bx+1.42*k-.75*k*(1-hr),bz-1.55*k-1.6*k*(1-hr)); b=(a[0]+.08*k+.42*k*math.cos(f)*hr,a[1]+.10*k+.50*k*math.sin(f)*hr)
        g=union(cloud(hx,hz,1.02*k,.96*k,9,.36,seed=2,core=.80),ell(hx+.50*k,hz-.62*k,.40*k,.42*k),blob([(bx-.55*k,bz-.9*k),(bx+.45*k,bz-.9*k),(bx+.95*k,bz-1.7*k),(bx+1.15*k,bz-3.2*k),(bx+1.75*k,bz-4.7*k),(bx+2.1*k,z0-.1,1),(bx-1.9*k,z0-.1,1),(bx-1.55*k,bz-4.7*k),(bx-1.2*k,bz-3.0*k),(bx-.95*k,bz-1.6*k)]),stroke([(bx+.55*k,bz-1.45*k),(bx+1.05*k,bz-2.1*k),a],[.42*k,.36*k,.30*k]),ell(*a,.24*k,.26*k),stroke([(bx+.35*k,bz-1.35*k),(b[0]-.25*k,b[1]-.55*k),b],[.40*k,.34*k,.28*k]),ell(*b,.22*k,.24*k))
        im=Image.new('L',(s.W,s.H),0); d=ImageDraw.Draw(im); [d.polygon([((x-x0)*s.R,(z1-z)*s.R) for x,z in p.exterior.coords],fill=255) for p in polys(g)]
        m=cv2.GaussianBlur(np.asarray(im).astype(np.float32)/255,(0,0),.070*k*s.R); s.q.ink=mask_tex(1-s.lamp*(1-s.dark*m))
@shot('s5d',exp=1.12)
def s5d(c):
    """the other side of the gap: his eyes. The strip of light tells it: first it shows the eye that watches her; then, when he steps back, the good ear, the hand behind it and half a smile"""
    c.spp=(16,64)      # blurred edges: fewer samples leave boiling sand
    LOOK=.60; DUR=c.dur-LOOK      # .6 s more to look at him before he speaks: the first second runs slower, everything after it is that much later (times below are counted without it)
    S=c.S; T=[a-LOOK for a in c.syl('l2')]; GAP=.046; k=corridor(S,gap=GAP); HATON=T[10]+.27; CUP=T[16]; END=c.end('l2')-LOOK; LOW,UP=END+.72,END+1.38      # LOW..UP: the lids sink to a smiling line, once
    for n in k.panels: n.sheets[0].glow=.27; n.sheets[0].emi=lin('#ff9a48'); n.sheets[0].trans=.02; n.sheets[0].color=lin('#a8814f'); n.sheets[0].glowlo=1.; n.sheets[0].ink=mask_tex(np.full((8,8),.93,np.float32)); n.sheets[0].inkcolor=lin('#1a0f0c')
    S.sheet(rrect(-2.2,1.90,2.2+GAP,.26,0),'#3f281a',d=.055,ppu=200,wob=0)
    room_=next(q for q in S.sheets if q.name=='inroom'); room_.glow=.35; k.fill.power=.085; k.fill.x,k.fill.d=.2,2.6; k.slit.power=.8; k.slit.range=2.6; k.moon.x,k.moon.z,k.moon.d,k.moon.power,k.moon.r,k.moon.color=2.7,2.9,2.4,1.30,.5,'#a6bcff'; S.ambk=.115; S.topk=.09; S.light(Light(.98,1.92,.36,.10,'#7c97ea',r=.35,range=1.9))
    m=him()(S,x=.30,d=.62,ppu=1000,bt=-.6); m.hatoff(); hat=m.hip.node(); hat.sheets=m.hat.sheets
    for n,_ in m.root.walk():
        for q in n.sheets: q.lm=230
    for q in m.hat.sheets: q.emi,q.glow,q.glowlo=lin('#7d7484'),.035,1.
    for q in [*m.hip.sheets,*m.scarfn.sheets,m.facep]+[q for a in (m.armL,m.armR) for k_ in ('up','lo','hand') for n,_ in a[k_].walk() for q in n.sheets]: q.lm=620      # the strip of light is hard: its shadows need a fine light map, or their edges turn into stairs
    m.fine=360
    hs=[(q,q.flags) for n,_ in m.armL['hand'].walk() for q in n.sheets]; ht=[(q,q.flags) for q in m.hat.sheets]; her=Shade(k.panels[1].sheets[0],.668,1.425,k=.106); beam=Beam(S,(-1.25,1.52,2.35),(.20,1.50,.66),.66,power=17.,range=2.95)
    c.snd('cloth',LOOK+2.62,.35,0,'he lifts the hat he holds, felt and coat'); c.snd('cloth',LOOK+T[10]-.30,.6,.1,'coat sleeve, the hat swings up'); c.snd('cloth',LOOK+HATON,.45,0,'felt hat set on a head, soft and dull'); c.snd('cloth',LOOK+CUP-.12,.5,-.2,'sleeve: a hand goes up behind the ear')
    c.snd('cloth',LOOK+.0,.22,-.6,'her bandage, heard through the door'); c.snd('cloth',LOOK+1.05,.18,-.6,'her bandage, through the door'); c.snd('cloth',LOOK+T[13]-.05,.24,-.6,'her bandage again, very quiet: his ears are perfectly good')
    def up(t):
        t=t*.40 if t<1.0 else t-LOOK; p=twos(t); wind=2*math.pi*1.15*p+2*math.pi*1.15*LOOK*min(1.,p/.4); busy=1-ramp(p,2.2,3.0)
        # he: a small step back from the gap; at the end he leans to it again and his half smile comes into the light
        back=ramp(p,2.30,2.95); m.root.x=.300+.085*back-.034*ramp(p,T[18]-.02,T[20]+.30)-.010*ramp(p,END+.1,END+1.1); tilt=kf(p,(0,-1.5),(1.55,-1.),(2.3,-3.),(2.75,-1.),(3.3,-2.5),(3.6,1.),(HATON,1.),(HATON+.08,-1.5),(HATON+.22,1.),(T[13]+.10,5.),(CUP-.05,6.),(CUP+.08,9.),(T[18],8.),(T[20],9.5),(END+.30,9.3),(LOW+.34,10.8),(UP,10.8),(UP+.30,10.2),(DUR,10.1)); m.neck.rot=tilt+.35*math.sin(p*2.1); m.hip.sz=1+.005*math.sin(p*2.0)-.006*ramp(p,1.7,2.3)+.006*ramp(p,3.2,3.5)+.006*ramp(p,END+.05,END+.75)-.007*ramp(p,LOW+.1,UP+.1); m.head.pitch=kf(p,(1.5,0.),(2.2,6.),(2.6,6.),(2.9,11.),(3.3,11.),(HATON,3.),(HATON+.3,0.)); m.neck.z=1.265-.010*ramp(p,1.6,2.3)+.012*ramp(p,3.3,3.9)
        # face
        bl=max(math.exp(-((p-a)/.055)**2) for a in (1.02,)) if p<1.4 else 0.
        lid=kf(p,(0,.10),(1.50,.12),(2.05,.74),(2.45,.76),(2.66,.70),(3.30,.70),(3.46,.86),(3.58,1.),(HATON,1.),(HATON+.16,.02),(T[13],.05),(CUP-.1,.06),(CUP+.10,.12),(T[18],.10),(T[20],.10),(END+.2,.10),(LOW,.18),(LOW+.32,1.),(UP,1.),(UP+.26,.22),(DUR,.20)); glad=ramp(p,LOW-.05,LOW+.25)*(1-ramp(p,UP,UP+.24))
        lk=kf(p,(0,(-1.,0.)),(1.50,(-1.,-.05)),(1.95,(-.55,-1.)),(2.45,(-.5,-1.)),(2.60,(-.2,-1.25)),(3.45,(-.1,-1.25)),(HATON,(-.3,.2)),(HATON+.12,(-.5,.2)),(HATON+.30,(-1.05,.05)),(DUR,(-1.05,.0))); eye=(lk[0]+.10*math.cos(wind)*busy*(p<1.5),lk[1]+.16*math.sin(wind)*busy*(p<1.5))
        m.pose(turn=round(kf(p,(0,-1.),(1.5,-1.),(2.1,-.80),(2.55,-.75),(2.85,-.18),(3.4,-.10),(HATON,-.05),(HATON+.35,-.40),(CUP,-.32),(END,-.35),(LOW+.3,-.42),(DUR,-.42)),2),nod=round(kf(p,(0,.05),(1.5,0.),(2.1,-.62),(2.55,-.60),(2.85,-.90),(3.35,-.85),(HATON,.0),(HATON+.12,-.15),(T[13]+.2,.0),(LOW-.1,.02),(LOW+.34,-.16),(UP,-.16),(UP+.3,.02),(DUR,.02)),2),lid=round(max(lid,bl),2),look=tuple(round(a,2) for a in eye),sq=round(kf(p,(0,.12),(2.9,.15),(HATON,.2),(CUP,.25),(T[18],.25),(T[20]+.1,.45),(END+.2,.45),(LOW+.25,1.),(UP,1.),(UP+.3,.72),(DUR,.70)),2),brow=round(kf(p,(0,.45),(1.1,.55),(1.8,.85),(2.6,.7),(3.3,.5),(HATON+.2,.35),(CUP+.1,.55),(T[20],.55),(END+.6,.68),(LOW+.3,.80),(DUR,.72)),2),sm=round(kf(p,(0,.12),(1.1,.0),(1.8,-.45),(2.6,-.25),(3.2,.05),(HATON,.0),(T[18]-.05,.05),(T[20]+.05,.55),(END+.15,.55),(LOW+.20,1.),(DUR,.96)),2),half=round(.72-.32*ramp(p,END+.25,LOW+.3),2),glad=round(glad,2),press=round(ramp(p,1.1,1.5)*(1-ramp(p,2.5,2.8)),2),shine=round(1+.18*math.sin(p*5.3)+.08*math.sin(p*11),2),wet=round(kf(p,(0,.8),(2.2,1.15),(4.6,1.),(END,1.05),(LOW,1.3),(DUR,1.3)),2),earl=round(1+.16*ramp(p,HATON+.3,CUP),2))
        # the hat: held low, lifted to be looked at, put on
        on=p>=HATON; r=math.radians(m.neck.rot); hx=m.hat.x; tx,tz=-math.sin(r)*.385+math.cos(r)*hx,m.neck.z+math.cos(r)*.385+math.sin(r)*hx
        hat.visible=not on; m.hat.visible=on; m.bald.visible=not on; w=2.2*math.sin(p*1.7)*(1-ramp(p,3.2,3.4)); m.hat.z=.385-.010*math.exp(-max(0,p-HATON)*9)*(p<HATON+.6)
        hat.x,hat.z,hat.d,hat.rot=kf(p,(2.50,(0.,.945,.19,0.)),(2.86,(.0,1.065,.19,4.)),(3.16,(.0,1.060,.19,-1.)),(3.36,(.0,1.030,.19,-2.)),(3.62,(.02,1.40,.22,-5.)),(3.80,(.02,1.715,.16,-3.)),(HATON,(tx,tz,.085,m.neck.rot))); hat.rot+=w*(not on)
        # hands: both on the brim, the left lets go, the right one puts it on; then the left goes behind the ear
        def brim(u,z=0.):
            q=math.radians(hat.rot if not on else m.neck.rot); a,b=(hat.x,hat.z) if not on else (tx,tz); return a+u*math.cos(q)-z*math.sin(q),b+u*math.sin(q)+z*math.cos(q),math.degrees(q)
        def grip(q_,u,ang):
            x,z,ro=brim(q_*u); a=math.radians(ang+ro); return x-.052*math.sin(a),z+.052*math.cos(a),ang+ro
        gl=grip(-1,.285,140.); gr=grip(1,.285,-140.); hd=hat.d if not on else .125      # the thumbs lie over the brim
        rest=(.27,.70,-6.); free=HATON+.10; cup=p>CUP-.10; m.cupped(cup)
        for q,f0 in ht: q.flags=f0&~CAST if 3.40<p<HATON-.06 else f0
        for q,f0 in hs: q.flags=f0&~CAST if 3.40<p<CUP-.10 else f0   # no blot of shadow on the white hair while the hand passes it
        L=kf(p,(free,gl),(CUP-.12,(-.355,1.34,176.)),(CUP,(-.330,1.285,184.)),(T[18],(-.330,1.285,184.)),(T[18]+.10,(-.322,1.300,180.)),(DUR,(-.322,1.300,180.)))
        if cup: wrist(m,m.armL,*L,.085,dl=.012,dh=-.062,s=1.12,elbow=1)
        else: wrist(m,m.armL,*L,hd-.045,s=1.05,elbow=1)
        R=kf(p,(free+.10,gr),(free+.20,(.43,1.46,-158.)),(free+.32,(.44,1.10,-60.)),(free+.44,(.33,.78,-12.)),(free+.56,rest),(DUR,rest),f=lambda x:x); wrist(m,m.armR,*R,hd-.045 if p<free+.10 else kf(p,(free+.10,hd-.045),(free+.44,-.012)),s=1.05,elbow=-1)
        # light: the strip, her shadow on the door
        her.set(wind,low=.55+.12*math.sin(p*.9),reach=1-ramp(p,3.6,4.4))
        x0=kf(p,(2.2,.212),(2.9,.170),(HATON,.150),(CUP,.035),(DUR,.030)); x1=kf(p,(2.2,.362),(2.9,.372),(CUP,.352),(T[18],.352),(T[20]+.25,.392),(END+1.2,.402),(DUR,.402)); beam.set(x0,x1,1+.07*math.sin(wind)*busy,shade=(x0-.02,1.50+.22*math.sin(wind+.8),.20*busy))
        room_.glow=.35*(1-.14*busy*(.5+.5*math.sin(wind+.8)))
        # camera: close on the eyes; when they go down it draws back and finds the hat (clear of the caption), rises with it, then leans in again
        z=smoother((t-1.45)/1.75); y=smoother((t-3.6)/(DUR-3.6)); w=1.24+.46*z-.17*y; d=w/2/math.tan(math.radians(11.7)); cx=.105+.125*z; cz=1.495-.070*z+.030*y-.050*smooth((t-2.0)/.95)*(1-smooth((t-3.35)/.62)); look(S,cx,cz,.62+d,cx,cz,.62,fov=23.4,ap=.045,focus=d-.03)
    return up
# s5d>>
# <<s5j
# ---------------------------------------------------------------- the last line, seen through her tears (s5j)
class Swim:
    """a written syllable whose strokes can drift like in water and lose their edges. set(a,p): a 0 written, sharp .. 1 adrift, most of the way to the scattered places (same scatter and seed as everywhere); p = time, for the drift"""
    SIG=(0,1.4,2.8,4.4,6.4,8.8,11.5)
    def __init__(s,parent,ch,x,z,seed,em=EM,rot=0.):
        s.n=parent.node(x=x,z=z,d=.0024,rot=rot); s.ch,s.x,s.z=ch,x,z; cell=em/(1-2*glyph.PAD); u=cell/512; s.cell=cell; P,(m,x0,y0,x1,y1,cx,cy)=pieces(ch); s.whole=s.n.sheet(None,INK_,rect=((x0-cx)*u,(cy-y1)*u,(x1-cx)*u,(cy-y0)*u),d=0,th=0,flags=0,gcon=.05,name='ink'); s.whole.alpha=mask_tex(m); T=glyph.scatter(HAND,ch,seed) if ch not in glyph.PLAIN else [(0,1.,.5,.5)]*len(P); s.P=[]; B=50; rg=np.random.default_rng(seed)
        for i,((m,x0,y0,x1,y1,cx,cy),(a,f,tx,ty)) in enumerate(zip(P,T)):
            n=s.n.node(d=.0002*i); q=n.sheet(None,INK_,rect=((x0-B-cx)*u,(cy-y1-B)*u,(x1+B-cx)*u,(cy-y0+B)*u),d=0,th=0,flags=0,gcon=.05,name='ink'); M=np.pad(m,B).astype(np.float32)
            L=[mask_tex(M)]+[mask_tex(np.clip(cv2.GaussianBlur(M,(0,0),g)*(1+.03*g),0,1)) for g in s.SIG[1:]]; q.alpha=L[0]; ro=((-a if f<0 else a)+180)%360-180
            s.P.append((n,q,L,(cx-256)*u,(256-cy)*u,(tx-.5)*cell,(.5-ty)*cell,ro,rg.uniform(0,6.28,4)))
    def set(s,a,p,k=.72,far=1.42):
        b=clamp(a); w=1.9*p; s.whole.visible=still=abs(a)<.004
        for n,q,L,hx,hz,sx,sz,ro,ph in s.P:
            n.visible=not still
            if still: continue
            n.x=hx+a*k*(sx*far-hx)+b*s.cell*.060*math.sin(w+ph[0]); n.z=hz+a*k*(sz*far*.9-hz)+b*s.cell*.055*math.sin(.83*w+ph[1]); n.rot=a*.42*ro+b*9*math.sin(.7*w+ph[2]); i=int(round(clamp(b*(.86+.14*math.sin(1.3*w+ph[3])))*(len(L)-1)))
            if q.alpha is not L[i]: q.alpha=L[i]
class Tears:
    """what water in the eye does to a picture. Works on the finished linear image: slow refraction, soft edges, light that gathers in lines, and one ring that runs out from the place where the drop fell. amt 0..1; clear = how far (0..1 of the width) the picture is wiped dry"""
    WV=((.62,20,.55,.0080),(.45,115,-.7,.0070),(.33,64,.9,.0052),(.26,158,-1.15,.0038),(.19,95,1.5,.0022))   # wave length (frame widths), direction, speed, shift
    def __init__(s,S):
        s.amt=0.; s.t=0.; s.clear=-1.; s.ring=0.; s.R=0.; s.at=(0.,0.); base=S.render
        def render(*a,**k): im=base(*a,**k); return s.apply(im) if s.amt>.003 or s.ring>.003 else im
        S.render=render
    def apply(s,im):
        H,W=im.shape[:2]; h,w=H//3,W//3; Y,X=np.mgrid[0:h,0:w].astype(np.float32); x=(X+.5)/w-.5; y=((Y+.5)/h-.5)*H/W; dx=np.zeros((h,w),np.float32); dy=dx.copy(); L=dx.copy()
        for i,(lam,ang,om,dl) in enumerate(s.WV):
            k=2*math.pi/lam; c,sn=math.cos(math.radians(ang)),math.sin(math.radians(ang)); f=k*(c*x+sn*y)+om*2*math.pi*s.t*.55+i*1.9; g=dl*np.sin(f); dx+=c*g; dy+=sn*g; L+=dl*k*np.cos(f)
        m=s.amt*(.62+.38*np.clip((y/(.5*H/W)+1)/2,0,1))
        if s.clear>-1: q=np.clip((x+.5-s.clear)/.16+.5,0,1); m=m*q*q*(3-2*q)
        dx*=m; dy*=m; L*=m
        if s.ring>.003:
            rx,ry=x-s.at[0],y-s.at[1]; r=np.hypot(rx,ry)+1e-5; v=(r-s.R)/.030; e=s.ring*np.exp(-v*v*.5); g=e*np.sin(v*1.9)*.0085; dx+=g*rx/r; dy+=g*ry/r; L-=e*.34*np.cos(v*1.9)
        up=lambda a:cv2.resize(a.astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC); dx,dy,L,m=up(dx)*W,up(dy)*W,up(L),np.clip(up(m),0,1)[...,None]; gx,gy=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32))
        lo=cv2.GaussianBlur(im,(0,0),.0042*W); src=im*(1-.85*m)+lo*(.85*m); o=np.stack([cv2.remap(src[...,c],gx+dx*(1+.10*(c-1)),gy+dy*(1+.10*(c-1)),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT) for c in range(3)],-1)
        return (o*np.clip(1/(1+1.15*L),.70,1.75)[...,None]).astype(np.float32)
def world(S,n,x,z,d=0.):
    """stage point (x,z,d) of a point of node n"""
    for nd,K in S.walk():
        if nd is n: return (K@np.array([x,z,d,1.]))[:3]
def screen(S,n,x,z,d=0.):
    """where a point of node n stands in the picture: (-.5...5 across, the same unit down)"""
    P=world(S,n,x,z,d); k=S.cam; o=np.array((k['x'],k['z'],k['d']),float); f=np.array((k['tx'],k['tz'],k['td']),float)-o; f/=np.linalg.norm(f); r=np.cross(f,(0,1.,0)); r/=np.linalg.norm(r); u=np.cross(r,f); v=P-o; q=2*math.tan(math.radians(k['fov']/2))*(v@f); return (v@r)/q,-(v@u)/q
def wetspot(parent,x,z,R=.076,seed=4):
    """a tear on paper: the dark round stain (soft, a little uneven, darker rim) and the bead of water on it. .set(u,w): u size, w water still standing"""
    n=parent.node(x=x,z=z,d=.0012); N=300; g=(np.arange(N)+.5)/N*2-1; X,Z=np.meshgrid(g,-g); r=np.hypot(X,Z)*1.45*R; th=np.arctan2(Z,X); rg=np.random.default_rng(seed); r0=R*(1+sum(a*np.cos(k*th+p) for k,a,p in ((2,.030,.4),(3,.022,2.1),(5,.010,4.),(11,.005,1.),(17,.004,3.)))); f=cv2.GaussianBlur(rg.standard_normal((N,N)).astype(np.float32),(0,0),2.2); f=f/f.std()*.0016; e=np.clip((r0-r+f)/.018+.5,0,1); e=e*e*(3-2*e)
    a=e*(.50+.06*np.clip(r/R,0,1))+.12*np.exp(-((r-r0+.006+f)/.0050)**2); s_=n.sheet(None,'#7a522b',rect=(-1.45*R,)*2+(1.45*R,)*2,d=0,th=0,flags=0,gcon=.10,name='stain'); s_.alpha=mask_tex(np.clip(a,0,1).astype(np.float32))
    b=n.node(d=.0040); k=dict(th=0,wob=0,flags=0,ppu=2600); b.sheet(cut(ell(0,0,.030,.028),ell(-.004,.005,.0275,.0245)),'#5a3a1c',d=0,**k).gain=1.; b.sheet(cut(ell(.004,-.006,.0215,.0195),ell(-.004,.005,.0225,.021)),'#fff0cf',d=.0004,emi='#ffd79a',glow=.55,glowlo=1.,**k); b.sheet(ell(-.0105,.0115,.0062,.0046,30),'#fffaf0',d=.0008,emi='#fff4e0',glow=1.3,glowlo=1.,**k)
    def set_(u,w): n.visible=u>.01; n.sx=n.sz=max(u,.02); b.visible=w>.02; q=max(w,.05)/max(u,.02); b.sx=b.sz=q
    n.set=set_; set_(0,0); return n
def lens_sleeve(parent,F):
    """her sleeve right before the lens (F = width of the picture there): plum pink cloth with its folds, the pale cuff and a bit of the hand above"""
    n=parent.node(); f=lambda P:[(p[0]*F,p[1]*F,*p[2:]) for p in P]; k=dict(ppu=1100/F*.32,bevel=1.3,wob=0)
    q=n.sheet(blob(f([(-.36,.16,1),(.33,.16,1),(.39,-.05),(.43,-.45),(.47,-1.0,1),(-.47,-1.0,1),(-.44,-.45),(-.40,-.05)])),'#d9a3ae',d=0,th=.10*F,round=.10*F,gcon=.30,gscale=.10,**k)
    inked(q,k['ppu'],lambda line,dot:[line(f([(x0,.12),(x0+b,-.12),(x0+b*.4,-.42),(x0+1.4*b,-.8)]),w*F) for x0,b,w in ((-.27,.05,.012),(-.13,-.04,.016),(.02,.05,.012),(.15,-.03,.018),(.27,.04,.012))]+[line(f([(-.30,-.10-.2*i),(-.05,-.16-.2*i),(.16,-.12-.2*i)]),.010*F) for i in range(3)],'#b4768a')
    c=n.sheet(rrect(-.385*F,.14*F,.75*F,.125*F,.03*F),'#f4e6e6',d=.02*F,th=.10*F,round=.05*F,**k); inked(c,k['ppu'],lambda line,dot:[line(f([(-.37,z),(0,z-.006),(.35,z)]),.007*F,taper=False) for z in (.165,.238)],'#cfa9b2')
    n.sheet(blob(f([(-.27,.22,1),(.24,.22,1),(.30,.42),(.25,.8,1),(-.28,.8,1),(-.32,.42)])),'#efc39c',d=-.02*F,th=.10*F,round=.10*F,**k); n.visible=False; return n
class HerNear(Wife):
    """her face for the last close-up: tears stand in the open eyes (glints that tremble, the lamp in the iris, one bead on the lower lid) and a smile that is only just there. mouth = (smile 0..1, tremble x, tremble z, bead 0..1)"""
    INKSS=8
    def draw_face(s):
        P=s.S; e=s.eyes; own=e in('open','down'); drop=('#9a4a40',)+((INKC,) if own else ()); sm,qx,qz,bead=s.mouth if isinstance(s.mouth,tuple) else (0.,0.,0.,0.); mo=s.mouth
        s.S=lambda n,g,col,d=0.,**k: None if n is s.feat and col in drop else P(n,g,col,d,**k); s.mouth='shut'
        if own: s.eyes='shut'
        try: Wife.draw_face(s)
        finally: del s.S; s.eyes,s.mouth=e,mo
        F=s.feat; t=s.turn; lx,lz=s.look; sq=1-.22*abs(t); k0=dict(th=.002,wob=0); k1=dict(th=0,wob=0,flags=0); X=lambda x:x*sq+t*.105; mx=X(0)+t*.012; w=(.034+.013*sm)*sq
        s.S(F,stroke([(mx-w,.0640+.0125*sm),(mx-w*.55,.0605-.0010*sm),(mx,.0595-.0050*sm),(mx+w*.55,.0605-.0010*sm),(mx+w,.0640+.0125*sm)],[.0035,.0085,.0105,.0085,.0035]),'#9a4a40',d=.004,**k0)
        if sm>.3:
            for k in (-1,1): s.S(F,stroke([(mx+k*(w+.004),.0640+.0225*sm),(mx+k*(w+.0095),.0590+.0140*sm),(mx+k*(w+.007),.0540+.0100*sm)],[.0015,.0032*sm,.0015]),'#b87f5c',d=.003,**k0)
        if not own: return
        for k in (-1,1):
            ex,ez=X(k*.092),.232
            if e=='down':
                x=ex+lx*.012; s.S(F,clip(ell(x,ez-.014,.0195,.0205),box(x-.1,ez-.1,x+.1,ez-.002)),INKC,d=.004,**k0); s.S(F,stroke([(ex-.037,ez+.006),(ex-.018,ez-.002),(ex+.018,ez-.003),(ex+.037,ez+.004)],[.006,.012,.012,.006]),INKC,d=.006,**k0); s.S(F,stroke([(ex-.031,ez+.024),(ex,ez+.029),(ex+.031,ez+.022)],[.002,.005,.002]),'#b87f5c',d=.004,**k0); z0=ez-.0345; gl=((x-.006+.4*qx,ez-.0150+.3*qz,.0046),)
            else:
                x,z=ex+lx*.012,ez+lz*.010; s.S(F,ell(x,z,.0222,.0250),INKC,d=.004,gcon=.02,**k0); s.S(F,clip(cut(ell(x,z,.0190,.0218),ell(x-.001,z+.0085,.0215,.0200)),ell(x,z,.0190,.0218)),'#8a4a20',d=.0055,emi='#c8742c',glow=.10,glowlo=1.,**k1)
                s.S(F,stroke([(ex-.036,ez+.011),(ex-.020,ez+.0265),(ex-.002,ez+.0325),(ex+.020,ez+.0245),(ex+.036,ez+.006)],[.0045,.0095,.0115,.0095,.0045]),INKC,d=.007,**k0); s.S(F,stroke([(ex-.030,ez-.0355),(ex,ez-.0405),(ex+.030,ez-.0365)],[.0015,.0036,.0015]),'#b87f5c',d=.003,**k0); z0=ez-.0262+lz*.004; gl=((x-.0075+qx,z+.0095+qz,.0078),(x+.0085-.6*qx,z-.0105-.5*qz,.0036))
            s.S(F,stroke([(ex-.029,z0+.0110),(ex-.014,z0+.0025),(ex+.002,z0),(ex+.016,z0+.0030),(ex+.029,z0+.0105)],[.0015,.0046,.0058+.4*abs(qx),.0046,.0015]),'#ffeeda',d=.0085,emi='#ffd9a8',glow=.20,glowlo=1.,**k1)
            for a,b,r in gl: s.S(F,ell(a,b,r*.92,r),'#fffaf2',d=.009,emi='#ffffff',glow=.34,glowlo=1.,**k1)
            if k>0 and bead>.02:
                bx,bz,r=ex+.0225,z0+.0010-.004*bead,.0085*bead; s.S(F,blob([(bx,bz+1.5*r),(bx-.72*r,bz+.1*r),(bx-.55*r,bz-.75*r),(bx,bz-1.05*r),(bx+.55*r,bz-.75*r),(bx+.72*r,bz+.1*r)]),'#ffe9cf',d=.0095,emi='#ffcf98',glow=.13,glowlo=1.,**k1); s.S(F,cut(ell(bx,bz-.1*r,.72*r,.98*r),ell(bx-.10*r,bz+.12*r,.70*r,.95*r)),'#b0703c',d=.0100,**k1); s.S(F,ell(bx-.22*r,bz+.18*r,.21*r,.28*r),'#ffffff',d=.0105,emi='#ffffff',glow=.9,glowlo=1.,**k1)
@shot('s5j',exp=.98)
def s5j(c):
    glyph.LEAST=set('요끄러')      # big letters: no stroke is split along its length
    S=c.S; T3=c.syl('l3'); T3=T3+[T3[-1]+.20]; HIT=3.69; W0,W1=4.27,4.83; CUT0,CUT=4.75,5.5; tears=Tears(S)      # T3: when each of the eight signs is folded, the '?' last; HIT: the tear lands; W0..W1: the sleeve; CUT: her face
    # his last line has no caption: his voice folds it together on the paper, sign by sign (Syl, as in s5b); from the tear on the same strokes swim (Swim)
    # ---- the page: his last sentence, big
    A=S.node(); W=A.node(pitch=-20); desk(W); pg=W.node(rot=1.2); P=Page(pg,{},z0=.292,x0=-.62,fold=-.38,pitch=.210); Y=[]; V=[]
    for row,(li,ks) in enumerate(((9,(0,1)),(9,range(3,10)))):      # a line of its own, with an empty line above it
        x=-.62; z=.082-.210*row
        for k in ks:
            ch=LINES_[li][k]; r=np.random.default_rng(li*31+k); a=SPC if ch==' ' else ADV*.8 if ch=='?' else ADV
            X,Z,ro=x+a/2+r.normal(0,.004),z-P.fold+r.normal(0,.006),r.normal(0,1.4); Y.append(Swim(P.panels[0],ch,X,Z,seed=700+li*20+k,rot=ro)); V.append(Syl(P.panels[0],ch,X,Z,seed=700+li*20+k,rot=ro)); x+=a
    c0=V[-1].cell; ro=-112; co,si=math.cos(math.radians(ro)),math.sin(math.radians(ro)); QM=[(-.075*c0,-.150*c0,0.)]+[(.005*c0+co*hx-si*(hz-.066*c0),.030*c0+si*hx+co*(hz-.066*c0),ro) for _,_,hx,hz,*_ in V[-1].P[1:]]      # the '?' is folded too, last of all: the hook lies on its side, the dot next to it
    Y[-1].P=[a[:5]+(x,z,ro)+a[8:] for a,(x,z,ro) in zip(Y[-1].P,QM)]; V[-1].P=[a[:4]+(x,z,ro)+a[7:] for a,(x,z,ro) in zip(V[-1].P,QM)]
    for q in V: q.P=[a[:8]+(a[8]*1.6,) for a in q.P]      # a turning stroke stays above the paper with its longer side too
    TX,TZ=-.085,.066-P.fold; spot=wetspot(P.panels[0],TX,TZ); sat=[wetspot(P.panels[0],TX+a,TZ+b,R=q,seed=7+i) for i,(a,b,q) in enumerate(((.118,.030,.0085),(-.020,-.112,.0065),(.075,-.092,.0050)))]
    k=dict(th=0,wob=0,flags=0,ppu=1800); drop=A.node(); g=(np.arange(160)+.5)/80-1; rr=np.hypot(*np.meshgrid(g*1.06,-g)); da=np.clip((1-rr)/.06,0,1)*(.42+.50*np.clip(rr,0,1)**3); dq=drop.sheet(None,'#000000',rect=(-.0185,-.0195,.0185,.0195),d=0,th=0,flags=UNLIT,emi='#e2c08a',glow=.62,glowlo=1.); dq.alpha=mask_tex(da.astype(np.float32)); drop.sheet(cut(ell(.0,-.001,.0150,.0160),ell(-.004,.005,.0150,.0160)),'#000000',d=.0004,emi='#fff0d0',glow=.95,glowlo=1.,**k); drop.sheet(ell(-.0062,.0075,.0036,.0046,-30),'#fffaf0',d=.0008,emi='#fff8ea',glow=2.6,glowlo=1.,**k)
    rg=np.random.default_rng(6); spl=[(P.panels[0].node(),rg.uniform(0,6.28)*.15+i*6.28/8,rg.uniform(.075,.13),rg.uniform(.030,.075)) for i in range(8)]
    for n,*_ in spl: q=rg.uniform(.0035,.0062); n.sheet(ell(0,0,q,q),'#cdb48e',d=0,emi='#ffe0ae',glow=.35,glowlo=1.,**k)
    la=[W.light(Light(-1.25,1.05,.90,3.0,'#ffc27c',r=.20)),W.light(Light(.9,-.2,2.2,1.5,'#ffd3a4',r=.8)),pg.light(Light(-.25,.10,.48,.10,'#ffdcaa',r=.14,range=1.1))]
    g=(np.arange(128)+.5)/64-1; dim=pg.sheet(None,'#000000',rect=(-1.1,-.62,1.1,.62),d=.10,th=0,flags=UNLIT|NOSHADOW,name='her shadow'); dim.alpha=mask_tex(np.clip(1.05*np.exp(-2.6*(g[None]**2+g[:,None]**2))-.08,0,1).astype(np.float32)*.55)   # she bends over the page
    FOV=32; CD=2.50; SD=.55; F=2*SD*math.tan(math.radians(FOV/2)); slv=lens_sleeve(A,F); sl=S.light(Light(0,0,0,0.,'#ffe6d2',r=.12,range=1.2))
    [c.snd('fold',a,.35,q.x*.6,'strokes of one handwritten syllable settle on paper, tiny') for q,a in zip(Y,T3)]; c.snd('drop',HIT,.9,-.1,'one tear on paper, after his last word'); c.snd('cloth',W0+.02,.9,0,'her sleeve wipes over her eyes, close, from left to right')
    c.snd('cloth',CUT+.02,.4,-.2,'the sleeve once more, at her eye'); c.snd('paper',CUT+.62,.22,-.1,'her hand comes back to the letter'); c.snd('wind',CUT,.2,-.5,'soft, snow outside the window')
    ex=lambda t:-1.12+2.24*(.45*clamp((t-W0)/(W1-W0))+.55*smooth((t-W0)/(W1-W0)))    # middle of the sleeve, in picture widths
    TT=np.linspace(W0,W1,200); XX=np.array([ex(a) for a in TT]); dry=lambda u:float(np.interp(u,XX-.46,TT))   # when the back edge of the sleeve has passed the place u
    S.cam.update(x=0,z=0,d=CD,tx=0,tz=0,td=0,fov=FOV); U=[screen(S,P.panels[0],q.x,q.z)[0] for q in Y]; D=[math.hypot(q.x-TX,q.z-TZ) for q in Y]
    for i,u in enumerate(U): c.snd('fold',dry(u)+.10,.20,u,'strokes settle back on the paper, tiny')
    mA=dict(amb=S.amb,ambk=S.ambk,top=S.top,topk=S.topk,bg=S.bg,ao=S.ao,aor=S.aor,fogk=S.fogk); m0=dict(mA); mA.update(amb='#6a6fb0',ambk=.17,top='#8a90d0',topk=.06,bg='#1a0e0a',ao=.6,aor=.18)
    def page(t,p):
        tau=t-HIT; k=math.exp(-max(0,tau)*9)*(tau>=0); W.z=-.005*k*math.cos(tau*40); W.rot=.10*k   # the page gives a little under the drop
        for q,v,a in zip(Y,V,T3): v.n.visible=t<HIT; q.n.visible=not v.n.visible; v.n.visible and v.set(clamp((p-a+.12)/.42))
        for q,d,u in zip(Y,D,U):
            if t<HIT: continue
            s=HIT+.05+d*.34; a=smooth((p-s)/.52); e=dry(u); b=(p-e+.06)/.24; a*=1-out(b,3) if b>0 else 1.; q.set(a if a>.012 else 0.,p)
        z=1-clamp((t-HIT+.25)/.25)**2; drop.visible=HIT-.245<=t<HIT-.01; hx,hz=TX,TZ
        if drop.visible: H=world(S,P.panels[0],TX,TZ,.02); drop.x,drop.z,drop.d=[float(a+(b-a)*z) for a,b in zip(H,(.060,.190,CD-1.30))]
        g=1-math.exp(-max(0,p-HIT)*2.4); spot.set(.40+.60*g if t>=HIT-.01 else 0.,(1.12-.5*ramp(p,HIT+.05,HIT+1.3)) if t>=HIT-.01 else 0.)
        for i,q in enumerate(sat): q.set(1. if tau>.14+.02*i else 0.,.5*(1-ramp(p,HIT+.3,HIT+.9)) if tau>.14 else 0.)
        v=tau/.25
        for n,a,R,h in spl: n.visible=0<=v<1; n.x,n.z,n.d=TX+math.cos(a)*(.02+R*v),TZ+math.sin(a)*(.02+R*v),.004+h*4*v*(1-v)
        cz=-.036+.004*math.sin(t*1.1); z=smoother(t/5.4); look(S,.0,cz,CD-.05*z,.0,cz,0,fov=FOV,ap=.020,focus=CD-.05*z)
        lean=kf(p,(2.75,0.),(3.55,1.),(W1,1.),(W1+.35,.55),(c.dur,.55)); dim.x=.16+.012*math.sin(p*1.3); dim.z=-1.18+.62*lean
        # through the water in her eyes
        tears.t=t; tears.amt=smooth((p-HIT-.08)/.62)*(t<W1+.05); tears.clear=ex(t)+.5-.12 if t>=W0 else -1.; tears.R=.02+.70*max(0,tau); tears.ring=(math.exp(-tau*2.9) if tau>=0 else 0.)*(t<W0); tears.at=screen(S,P.panels[0],TX,TZ)
        # the sleeve
        on=W0-.01<=t<=W1+.02; slv.visible=on; u=clamp((t-W0)/(W1-W0)); slv.x,slv.z,slv.d,slv.rot=ex(t)*F,cz+F*(-.05+.05*math.cos(6.28*u)),CD-.05-SD,17-13*u; sl.power=.26 if on else 0.; sl.x,sl.z,sl.d=slv.x-.25,.28,slv.d+.32
    # ---- the room: her face, the scarf on the nail
    B=S.node(); r=nightroom(B); mB={k_:getattr(B,k_,v) for k_,v in m0.items()}; r.cal.x,r.cal.z=.32,1.27; r.fill.power=2.0; r.lamp.x-=.36; B.sheet(rrect(.80,1.84,1.75,.30,0),'#24150f',d=-.105,ppu=120,wob=0); B.sheet(rrect(.95,1.912,1.30,.06,0),'#2f1d13',d=.014,ppu=150,wob=0); B.sheet(rrect(.945,1.896,1.31,.045,0),'#3c2518',d=.060,th=0,bevel=0,flags=0,ppu=150,wob=0); r.sickle.z+=.5; w=HerNear(B,x=.16,d=.70,ppu=1000); w.sit(); w.root.z=-.03; w.lap.visible=False; L=Held(B); L.set(1.); glow=B.light(Light(.16,.66,.93,.10,'#ffc98c',r=.12,range=.8,facing=(0,.55,-1),wide=.3))
    def her(t,p):      # runs on its own clock: CUT0 = the first picture
        q=p-CUT0; r.snow.set(t); n=L.n; n.x,n.z,n.d,n.pitch,n.rot=.20,.475,.92,30,2+1.2*math.sin(p*1.6)
        turn=kf(p,(5.36,0.),(5.78,.52),(c.dur,.50)); nod=kf(p,(5.30,.75),(5.70,-.25),(5.96,-.25),(6.10,-.62),(6.32,1.55),(6.40,1.50),(6.68,-.34),(6.86,-.16),(c.dur,-.20)); bow(w,nod); yes=kf(p,(5.96,0.),(6.10,-.25),(6.32,1.),(6.40,.97),(6.68,-.08),(6.86,0.)); w.neck.rot=kf(p,(5.36,2.),(5.78,-4.),(6.10,-4.5),(6.32,-3.),(6.62,-4.5),(c.dur,-4.)); w.neck.z=.80-.012*nod-.020*yes; w.neck.d=.035+.03*max(0,yes); w.hip.sz=1+.005*math.sin(p*2.1)+.012*ramp(p,5.75,6.10)*(1-ramp(p,6.15,6.7))
        ey='shut' if p<5.02 or 5.24<p<5.34 or 6.18<p<6.50 else 'down' if p<5.3 else 'open'; lk=kf(p,(5.20,(0.,-1.)),(5.34,(1.,.75)),(5.80,(.75,.75)),(6.1,(.75,.75)),(6.45,(.8,.75))); sm=kf(p,(4.98,0.),(5.45,.45),(6.05,.55),(6.5,1.),(c.dur,.92)); act(w,p,eyes=ey,mouth_=(round(sm,1),round(.0011*math.sin(p*9.1)+.0006*math.sin(p*17),4),round(.0010*math.sin(p*7.3+1),4),1.),look=lk,turn=turn,brow=kf(p,(4.7,.35),(5.5,.6),(c.dur,.5)),seed=5,blink=False)
        x,z=kf(p,(CUT0-.06,(.045,.950)),(CUT0+.20,(-.045,.935)),(CUT0+.50,(-.10,.60)),(CUT0+.68,(-.10,.56))); hold(w,w.armL,x,z,du=.10,dl=.085,elbow=1); w.armL['hand'].d=.012; hold(w,w.armR,n.x+.215,n.z-.06,dl=.22,elbow=1)      # the wiping hand stays behind the lamp glow, so that it is lit
        e=smoother((t-5.2)/1.1); look(S,-.50+.04*e,.45,3.35,.20+.23*e,1.07+.07*e,.70,fov=31+5.6*e,ap=.03,focus=2.80)
    def up(t):
        p=twos(t); a=t<CUT; A.visible=a; B.visible=not a; sl.power=0.
        for k_,v in (mA if a else mB).items(): setattr(S,k_,v)
        c.grade=dict(exp=1.0,bl=.10,th=1.3) if a else {}
        if a: page(t,p)
        else: tears.amt=tears.ring=0.; her(t-CUT+CUT0,p-CUT+CUT0)
    return up
# s5j>>
