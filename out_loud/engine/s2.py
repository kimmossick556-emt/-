"""scene 2 - the secret (s2a-s2e) and the two later visits to the bank (s3e, s3f)"""
import stage
from film import *; from street import *; from sets import *
# ------------------------------------------------------------------ small helpers
@functools.lru_cache(None)
def _soft(p=2.2,n=192): g=np.linspace(-1,1,n); return mask_tex(np.clip(1-np.hypot(*np.meshgrid(g,g)),0,1)**p)
def glowball(n,x,z,rx,rz,color,k,d=-.05,p=2.2,fog=False):
    """light hanging in the mist: an additive soft disc"""
    q=n.sheet(None,'#ffffff',rect=(x-rx,z-rz,x+rx,z+rz),d=d,flags=UNLIT|ADD|SHARP|(0 if fog else NOFOG),grain=-1); q.alpha=_soft(p); q.color=tuple(c*k for c in lin(color)); q.k0=k; q.c0=lin(color); return q
def dim(q,k): q.color=tuple(c*q.k0*k for c in q.c0)
def write(q,parts,color='#1b1210',R=420,invert=False,border=None):
    """several pieces of text on one sheet. parts: (text,font,size,x,z,seed[,vertical[,t]]), sizes in units; invert: the letters glow and the board is dark; border: (inset,width) of a painted line"""
    b=q.b; W,H=max(8,int((b[2]-b[0])*R)),max(8,int((b[3]-b[1])*R)); m=np.zeros((H,W),np.float32); cx,cz=(b[0]+b[2])/2,(b[1]+b[3])/2
    for p in parts: txt,f,sz,x,z,sd=p[:6]; v=p[6] if len(p)>6 else False; m=np.maximum(m,glyph.text((W,H),txt,f,sz*R,p[7] if len(p)>7 else 0.,seed=sd,vertical=v,x=W/2+(x-cx)*R,y=H/2-(z-cz)*R))
    if border:
        g=q.g.buffer(-border[0]); r=cut(g,g.buffer(-border[1])); im=Image.new('L',(W,H),0); d=ImageDraw.Draw(im); T=lambda c:[((x-b[0])*R,(b[3]-z)*R) for x,z in c]
        for p in polys(r): d.polygon(T(p.exterior.coords),fill=255); [d.polygon(T(h.coords),fill=0) for h in p.interiors]
        m=np.maximum(m,cv2.GaussianBlur(np.asarray(im,np.float32)/255,(0,0),.6))
    q.ink=mask_tex(1-m if invert else m); q.inkcolor=lin(color); return q
def world(n,x=0.,z=0.,d=0.):
    """where a point of a joint is on the stage: (x,z,d)"""
    L=[]
    while n is not None: L.append(n); n=n.parent
    M=np.eye(4)
    for k in L[::-1]: M=M@stage._rot(k.x,k.z,k.d,k.rot,k.yaw,k.pitch,k.sx,k.sz)
    return tuple((M@np.array([x,z,d,1.]))[:3])
def grab(p,arm,X,Z,h=0,elbow=None):
    """like p.reach, but the wrist goes to a place on the stage (the puppet may lean)"""
    r=p.root; x,z=(X-r.x)/r.sx,(Z-r.z)/r.sz; x-=p.hip.x; z-=p.hip.z; a=math.radians(-p.hip.rot); return p.reach(arm,x*math.cos(a)-z*math.sin(a),(x*math.sin(a)+z*math.cos(a))/p.hip.sz,h,elbow)
def blend(p,arm,A,B,k):
    """arm between two poses A,B=(x,z,h,elbow), turning at the joints (never through the body)"""
    q=[]
    for x,z,h,e in (A,B): p.reach(arm,x,z,h,elbow=e); q.append([arm[j].rot for j in ('up','lo','hand')])
    p.bend(arm,*[a+(((b-a+180)%360)-180)*k for a,b in zip(*q)]); return p
class Wife_(Wife):
    """the wife with one more look: eyes='down' = lids half lowered, she looks at something in her hands"""
    lid=1.
    def draw_face(s):
        super().draw_face()
        if s.eyes!='down': return
        t=s.turn; sq=1-.22*abs(t); y=-.004*s.lid
        for k in (-1,1):
            ex,ez=(k*.092)*sq+t*.105,.232+y
            s.S(s.feat,blob([(ex-.041,ez+.004),(ex-.036,ez+.036),(ex,ez+.047),(ex+.036,ez+.036),(ex+.041,ez+.004),(ex+.021,ez-.004),(ex,ez-.007),(ex-.021,ez-.004)]),s.skin,d=.0082,th=0,wob=0,bevel=0,flags=0); s.S(s.feat,stroke([(ex-.037,ez+.005),(ex,ez-.008),(ex+.037,ez+.004)],[.007,.012,.007]),INKC,d=.0095,th=.002,wob=0)
def wact(p,t,eyes='down',seed=0,**k):
    """act() that also blinks when the lids are lowered"""
    act(p,t,eyes='shut' if eyes=='down' and blinks(t,seed) else eyes,seed=seed,**k)
def bow(p,k):
    """the head sinks forward: the face slides down in the head, more hair is seen"""
    p.head.z=-.034*k; p.feat.z=-.032*k; p.hf.z=-.024*k
# ------------------------------------------------------------------ s2a: a forest of signs nobody can read
def sh_arch(w,h): return union(rrect(-w/2,-h/2,w,h*.72,.01*w),ell(0,h*.16,w/2,h*.34))
def sh_tag(w,h): return cut(poly([(-w/2,-h/2),(w/2,-h/2),(w/2,h*.30),(w*.24,h/2),(-w*.24,h/2),(-w/2,h*.30)]).buffer(-.03*w).buffer(.03*w),ell(0,h*.40,w*.055))
def sh_flag(w,h): return poly([(-w/2,h/2),(w/2,h/2),(w/2,-h/2),(0,-h/2+w*.32),(-w/2,-h/2)])
def sh_plate(w,h): return poly([(-w/2,-h/2),(w*.32,-h/2),(w/2,0),(w*.32,h/2),(-w/2,h/2)]).buffer(-.02*w).buffer(.02*w)
def sh_oct(w,h): a=.30*min(w,h); return poly([(-w/2+a,-h/2),(w/2-a,-h/2),(w/2,-h/2+a),(w/2,h/2-a),(w/2-a,h/2),(-w/2+a,h/2),(-w/2,h/2-a),(-w/2,-h/2+a)])
def sh_scroll(w,h): return union(rrect(-w/2,-h*.40,w,h*.80,0),ell(-w/2,0,h*.10,h/2),ell(w/2,0,h*.10,h/2))
class Forest:
    """signs hanging on threads at many depths; x,z,d = middle of the sign, w = width, ar = height/width. cam0,cam1: where the camera starts and ends (for the sharpness of the textures)"""
    def __init__(s,S,cam1,fov): s.S=S; s.c1=cam1; s.k=math.tan(math.radians(fov/2)); s.G=S.node(); s.L=[]; s.halos=[]; s.faces=[]
    def ppu(s,d,soft=1.): return min(430,max(60,1920/(2*s.k*max(1.6,s.c1-d))*soft))
    def hang(s,x,z,d,amp,threads,w,h):
        L=max(1.,4.9+max(0,-d*.20)-z); P=s.G.node(x=x,z=z+L,d=d); n=P.node(z=-L); s.L.append((P,amp,len(s.L)))
        for a in threads: P.sheet(rrect(a*w-.004,-L+h*.40,.008,L-h*.40,0),'#4a55a0',d=-.02,ppu=60,th=0,wob=0,flags=0,grain=-1)
        return n
    def sign(s,x,z,d,w,ar,txt,font,size=.74,seed=0,vertical=False,round_=False,lamp='#ffb566',paper='#f2dfb2',ink='#1b1210',frame=WOODD,fr=.05,glow=1.15,halo=.42,neon=None,parts=None,amp=.5,threads=(-.3,.3),hs=1.4,shape=None,border=None,name=None,foot=False,soft=1.):
        h=w*ar; n=s.hang(x,z,d,amp if not foot else 0,threads if not foot else (),w,h); g=shape(w,h) if shape else (ell(0,0,w/2,h/2) if round_ else rrect(-w/2,-h/2,w,h,min(w,h)*.06)); ppu=s.ppu(d,soft)
        q=n.sheet(g,neon or paper,emi=lamp,glow=glow,trans=.12,ppu=ppu,name=(name or txt)+str(seed),gcon=.2,lm=20,glowlo=.42,flags=0,th=.03*min(w,h)); fw_=min(w,h)*fr
        if frame: n.sheet(cut(g.buffer(fw_),g.buffer(-.003)),frame,d=.03,th=.06*min(1.,min(w,h)*1.4),wob=.003,ppu=ppu,flags=0)
        if foot: [n.sheet(rrect(a*w*.42-.025,-z,.05,z-h/2+.02,.004),frame or WOODD,d=-.02,ppu=100,flags=0) for a in ((-1,1) if foot!='pole' else (0,))]
        m=len(txt.replace('\n','')); sz=(min(w*size,h/max(1,m)*size*1.14) if vertical else min(h*size,w/max(1,m)*size*1.14)); P=[(t_,f_,s_*w,x_*w,z_*h,sd_)+tuple(e) for t_,f_,s_,x_,z_,sd_,*e in parts] if parts else [(txt,font,sz,0,0,seed,vertical)]
        write(q,P,color=neon or ink,R=ppu*1.25,invert=bool(neon),border=(border[0]*min(w,h),border[1]*min(w,h)) if border else None)
        if halo: a=max(w,h); hq=glowball(n,0,0,w*.5+a*hs*.5,h*.5+a*hs*.5,lamp,halo,d=-.06); s.halos.append(hq)
        n.face=q; n.w,n.h=w,h; q.g0=q.glow; s.faces.append(q); return n
    def far(s,x,z,d,w,ar,txt,font,seed,vertical=False,lamp='#ffb566',glow=1.3,halo=.5):
        """distant sign: one sheet, the frame is painted"""
        h=w*ar; n=s.hang(x,z,d,.35,(0,),w,h); g=rrect(-w/2,-h/2,w,h,min(w,h)*.08); ppu=s.ppu(d); q=n.sheet(g,'#e8d6b0',emi=lamp,glow=glow,ppu=ppu,name=txt+str(seed),lm=6,glowlo=.6,flags=0,th=0,wob=0)
        m=len(txt); sz=min(w*.74,h/m*.84) if vertical else min(h*.74,w/m*.84); write(q,[(txt,font,sz,0,0,seed,vertical)],R=ppu*1.2,border=(.0,min(w,h)*.09)); hq=glowball(n,0,0,w*.5+max(w,h)*.75,h*.5+max(w,h)*.75,lamp,halo,d=-.06); s.halos.append(hq); q.g0=q.glow; s.faces.append(q); return n
    def set(s,t,drift=0.,amp=1.,level=1.):
        s.G.d=drift
        for P,a,i in s.L: r=1+.17*(i%5); P.rot=a*amp*math.sin(t*.9*r+i*1.7)
        for q in s.faces: q.glow=q.g0*level
        for q in s.halos: dim(q,level)
@functools.lru_cache(None)
def _band(n=128): z=np.linspace(-1,1,n); return mask_tex(np.repeat((np.clip(1-z*z,0,1)**2)[:,None],4,1).astype(np.float32))
def mist(S,d,z,h,color,k):
    """a bank of haze across the whole picture"""
    q=S.sheet(None,color,rect=(-18,z-h,18,z+h),d=d,flags=UNLIT|SHARP|NOFOG,grain=-1); q.alpha=mask_tex(np.repeat((np.clip(1-np.linspace(-1,1,128)**2,0,1)**2*k)[:,None],4,1).astype(np.float32)); return q
def sh_fish(w,h): return union(blob([(-w*.50,.0),(-w*.36,h*.24),(-w*.08,h*.36),(w*.20,h*.20),(w*.30,.02),(w*.20,-h*.18),(-w*.08,-h*.34),(-w*.36,-h*.24)]),blob([(w*.22,.02),(w*.50,h*.34,1),(w*.42,.0),(w*.50,-h*.32,1)]),blob([(-w*.16,h*.30),(.0,h*.50),(w*.10,h*.26)]))
def sh_glasses(w,h): return union(ell(-w*.26,0,w*.24,h*.46),ell(w*.26,0,w*.24,h*.46),stroke([(-w*.08,h*.10),(0,h*.22),(w*.08,h*.10)],h*.16))
def flip(p,t0,t1,over_=9.):
    """a paper puppet turns round: it swings edge-on and comes back with its other side. -> (yaw, front?)"""
    u=clamp((p-t0)/(t1-t0))
    if u<=0: return 0.,False
    if u<.45: return 90*inn(u/.45,1.7),False
    v=(u-.45)/.55; return -90*(1-out(v,2.4))+over_*math.sin(math.pi*clamp((v-.45)/.55)),True
FOV=30
JUA,DOH,YEON,SONG,BLACK='jua-400','do-hyeon-400','yeon-sung-400','song-myung-400','black-han-sans-400'
@shot('s2a',exp=1.05,vig=.34)
def s2a(c):
    c.spp=(16,64)      # blurred edges: fewer samples leave boiling sand
    S=c.S; S.amb='#5552a4'; S.ambk=.30; S.top='#7a74c4'; S.topk=.18; S.bg='#141443'; S.fog='#34347e'; S.fogk=.05; S.fog0=12; S.ao=.7
    sky(S,stops=((0,'#312f74'),(.2,'#38367e'),(.32,'#2a2968'),(.55,'#17174a'),(1,'#0d0e38')),moon=None,stars=0,hills=(),W=16,z1=11,z0=-3); S.skysheet.d=-16
    fl=S.node(z=0,d=11,pitch=-90).sheet(None,'#1c1b4c',rect=(-14,0,14,27),name='lake',gscale=.2,gcon=.2,lm=12,flags=0); rn=np.random.default_rng(3).standard_normal((512,256)).astype(np.float32); rn=cv2.GaussianBlur(rn,(0,0),sigmaX=26,sigmaY=1.6); rn/=rn.std(); fl.alpha=mask_tex(np.clip(.80+.07*rn,.55,.95)); mist(S,-14,.3,1.6,'#403d8a',.85); mist(S,-7,.1,1.3,'#3d3a86',.35)
    K=1.5; F=Forest(S,9.4,FOV)
    # near, soft, cut by the frame
    F.sign(-2.18,1.55,5.4,.95,3.2,'전당포',BLACK,vertical=True,seed=101,halo=.25,threads=(),soft=.5,glow=1.0); F.sign(2.35,.55,5.8,.85,1.2,'배추',JUA,seed=107,shape=sh_tag,paper='#f7efdc',lamp='#ffd9a0',threads=(0,),parts=[('배추',JUA,.36,0,.12,107),('2000',BLACK,.33,0,-.24,0)],halo=.2,soft=.6)
    F.sign(1.05,3.05,4.2,1.7,.42,'대폿집',JUA,seed=102,neon='#6a1a22',lamp='#ffcf8a',frame='#2e1016',halo=.15,border=(.07,.03),soft=.7)
    # left side
    for i,ch in enumerate('행복약국'): F.sign(-2.02+.42*i,2.42,-.5,.35,1.16,ch,JUA,size=.80,seed=3+i,threads=(0,),halo=.30)
    F.sign(-2.05,2.2,2.6,.42,3.1,'이발소',DOH,seed=104,vertical=True,lamp='#a8d4ff',paper='#dfeaf4',frame='#27406e'); F.sign(-1.30,1.12,.9,.60,1.3,'대매출',BLACK,seed=105,paper='#d8432c',lamp='#ff5a34',ink='#fff0d8',glow=.9,parts=[('대매출',BLACK,.27,0,.27,105),('30%',BLACK,.42,0,-.12,0)],threads=(-.35,.35))
    F.sign(-1.95,.62,2.2,.62,1.05,'국수',SONG,seed=114,foot=True,lamp='#ffcf8a'); F.sign(-2.75,1.45,-.4,.95,.42,'국밥',SONG,seed=51,lamp='#ff8c3a'); F.sign(-2.0,1.62,-1.6,.62,.9,'다방',SONG,seed=112,shape=sh_oct,lamp='#ffcf8a')
    F.sign(-3.0,2.9,1.2,1.0,.36,'행복로 12',DOH,seed=110,shape=sh_plate,neon='#1f4a86',lamp='#e8f2ff',frame=None,halo=.2,threads=(-.3,.1))
    # right side
    F.sign(1.55,2.02,.3,.98,.43,'두부',YEON,seed=21); F.sign(1.05,2.75,-1.4,.56,1.,'쌀',BLACK,seed=33,round_=True); F.sign(1.62,.98,1.7,.62,1.2,'두부값','gaegu-700',seed=106,paper='#f7efdc',lamp='#ffdca8',shape=sh_tag,threads=(0,),parts=[('두부','gaegu-700',.40,0,.10,21),('1500',BLACK,.36,0,-.22,0)])
    F.sign(1.02,1.42,-.9,.36,1.,'7',BLACK,round_=True,paper='#f4f0e0',lamp='#cfe6ff',ink='#1f4a86',frame='#31518a',size=.8,foot='pole'); F.sign(2.62,1.72,1.0,1.10,.32,'미용실',DOH,seed=41,paper='#f6d9d2',lamp='#ff9aa0')
    f=F.sign(2.30,2.78,-.3,1.0,.52,'생선',YEON,seed=111,shape=sh_fish,lamp='#8fd0ff',paper='#cfe4f4',frame='#27406e',parts=[('생선',YEON,.22,-.03,.0,111)]); f.sheet(ell(-f.w*.36,f.h*.07,f.w*.032),'#1f3050',d=.01,ppu=300,flags=0); f.sheet(stroke([(-f.w*.24,f.h*.20),(-f.w*.20,.0),(-f.w*.24,-f.h*.18)],f.w*.018),'#4a78a8',d=.008,ppu=300,flags=0)
    F.sign(2.75,.72,-.2,.55,1.3,'솜',BLACK,seed=115,foot=True,lamp='#a6e0c0',paper='#d8efe2',frame='#1f4a3a'); F.sign(2.1,2.75,3.0,.95,.44,'만화',JUA,seed=113,neon='#23573f',lamp='#c8ffd0',frame='#123326',halo=.2)
    # far: two walls of light that run together
    r=np.random.default_rng(8); W_='국밥 미용실 사진관 만화 양복점 약방 다방 여관 철물 문방구 서점 술 떡 꽃집 고기 시계 인쇄소 솜 가구 신발 모자 국수 냉면 이불 전파사 연탄 목공소 과일 우산 도장 빵 안경'.split(); m=len(W_)
    for i,t_ in enumerate(W_):
        k=-1 if i%2 else 1; d=-2.4-11.*(i/m)**1.1; lv=(i//2)%4; v=r.random()<.35; x=k*(r.uniform(1.0,1.5)+[0,.9,1.9,.5][lv]*r.uniform(.8,1.1)); z=[.75,1.9,1.2,2.9][lv]+r.uniform(-.25,.35)+max(0,-d-6)*.05
        F.far(x,z,d,r.uniform(.62,.95) if not v else r.uniform(.30,.40),(len(t_)*1.05 if v else 1.25/len(t_)),t_,[JUA,DOH,YEON,SONG,BLACK][i%5],120+i,v,['#ffb566','#ffd9a0','#ff9a6a','#ffc080','#a8d4ff','#a6e0c0'][int(r.integers(0,6))])
    w=Wife_(S,x=0,d=K); w.back(True); w.sl=slip(w,w.armR['hand'],word=PHARM)
    mir=S.node(sz=-1.25); mir.kids+= [F.G,w.root]
    key=S.light(Light(-.8,2.0,4.4,0,'#ffd3a0',r=.5,range=4.5)); L=S.light(Light(-1.25,1.55,2.05,0,'#ffb15e',r=.25,range=3)); R=S.light(Light(1.25,1.65,2.0,0,'#ffa060',r=.25,range=3)); flo=S.light(Light(0,3.0,3.4,4.,'#b4b4ff',r=.8,range=6))
    def up(t):
        p=twos(t); low=ramp(p,3.75,4.35); F.set(p,drift=.12*t,level=1-.22*ramp(t,3.2,4.9)-.06*ramp(t,4.9,5.9)); bi=ramp(p,4.72,5.02)*(1-ramp(p,5.04,5.62)); sink=ramp(p,5.04,5.74)   # after the last word: a small breath, then the shoulders sink
        yaw,fr=flip(p,.92,1.62); w.back(not fr)
        # looking round, seen from behind
        a=kf(p,(0.,-1.),(.12,-1.),(.40,.9),(.66,.9),(.86,.2),(1.,0)); w.root.yaw=yaw+(13*a if not fr else 0); w.neck.rot=(-5*a if not fr else 0); w.head.x=.035*a if not fr else 0; w.root.z=.02*abs(math.sin(math.pi*clamp((p-.12)/.28)))+.03*math.sin(math.pi*clamp((p-.92)/.62))
        if fr:
            lk=kf(p,(1.6,(0,.1)),(2.75,(0,.1)),(2.95,(-1.,.5)),(3.45,(-1.,.5)),(3.8,(0,-1.)),f=smooth); act(w,p,eyes='shut' if low>.80 else 'down' if low>.30 else 'open',look=lk,turn=-.28*ramp(p,2.8,3.1)*(1-ramp(p,3.6,3.95)),mouth_='shut' if low<.5 else 'sad',brow=.2+.45*low+.12*sink,seed=12)
            w.neck.rot=-1.5*low-1.3*sink; w.neck.z=.80+.007*bi-.016*sink; w.head.z=-.035*low-.004*sink; w.feat.z=-.034*low-.007*sink; w.hf.z=-.026*low-.005*sink; w.front(w.armL); w.front(w.armR); up_=out(ramp(p,1.55,2.1,lambda x:x),2); w.reach(w.armL,-.20+.15*up_,.42+.10*up_-.02*low+.006*bi-.010*sink,10); w.reach(w.armR,.20-.15*up_,.42+.10*up_-.02*low+.006*bi-.010*sink,-10); w.armL['up'].z=w.armR['up'].z=.74+.006*bi-.017*sink
        else: w.head.z=w.feat.z=w.hf.z=0
        breathe(w,p); w.hip.sz+=.010*bi-.012*sink; f_=ramp(t,1.15,2.3); key.power=2.2+7.6*f_; L.power=1.5-.5*f_; R.power=1.3-.4*f_
        z=smoother(t/6.5); D=12.3-3.9*z; look(S,0,1.6-.1*z,K+D,0,1.56-.34*z,K,fov=FOV,ap=.055+.03*ramp(t,2.8,4.8),focus=D)
    c.snd('hush',0.,.5,0,'the street noise sinks away; a very soft electric hum of many lamps'); c.snd('paper',1.12,.35,0,'the puppet turns round')
    return up
# ------------------------------------------------------------------ the bank, arranged for these four shots
def umbrella(p,color='#2f7f86',ppu=420,s=1.):
    """a closed umbrella standing on its tip; the hook of the handle is at z about 1.0"""
    n=p.node(sx=s,sz=s); n.sheet(rrect(-.008,0,.016,.10,.004),'#c9ced6',d=-.004,th=.012,ppu=ppu); n.sheet(stroke([(0,.70),(0,.93),(.0,.985),(.035,1.02),(.075,1.0),(.08,.955)],.026),'#8a5a34',d=-.002,th=.03,bevel=1.4,ppu=ppu)
    n.sheet(blob([(-.012,.085,1),(-.035,.30),(-.062,.60),(-.055,.70),(-.02,.745,1),(.02,.745,1),(.055,.70),(.062,.60),(.035,.30),(.012,.085,1)]),color,d=.006,th=.05,bevel=1.5,round=.02,ppu=ppu)
    for k,q in ((-1,.06),(1,-.04)): n.sheet(blob([(k*.004,.10,1),(k*.040,.34),(k*.064,.62),(k*.040,.715,1),(k*.012,.60),(k*.006,.35)]),mix(color,'#ffffff' if k<0 else '#06222a',.16),d=.016,th=.012,bevel=1.2,ppu=ppu)
    n.sheet(rrect(-.055,.36,.11,.032,.012),mix(color,'#06222a',.35),d=.026,th=.01,ppu=ppu); n.sheet(ell(.0,.376,.010),'#e6dcc0',d=.036,th=.004,ppu=ppu); return n
def office(S,day='5',num='12',rain=False,ppu=300):
    """counter from x=.02 to the right (front d=.95, top z 1.036), clerk behind it at d=.45, customers left of it. Window at the far left, calendar in the middle, board with word + number above the clerk"""
    b=R_(); w=S.node(); hole=rrect(-2.30,.93,1.26,1.34,0); w.sheet(cut(rrect(-5,-.1,10,3.9,0),hole),'#a9bcae',d=0,ppu=150,gcon=.2,wob=0,th=.05); w.sheet(rrect(-5,-.1,10,.86,0),'#7d9488',d=.012,ppu=150,wob=0,th=.01); w.sheet(rrect(-5,.74,10,.05,0),'#e6dcc0',d=.02,ppu=150,th=.012)
    w.sheet(cut(rrect(-2.40,.85,1.46,1.50,.02),rrect(-2.28,.96,.565,1.28,.0),rrect(-1.655,.96,.565,1.28,0)),'#efe7d2',d=.05,th=.07,ppu=ppu); w.sheet(rrect(-2.46,.80,1.58,.065,.012),'#e2d7bb',d=.09,th=.16,ppu=ppu)
    # outside: weather and a ginkgo branch
    sky(S,stops=((0,'#93a5b4'),(1,'#73869e')) if rain else ((0,'#f3f3e4'),(.45,'#c8e2ee'),(1,'#93c6ea')),moon=None,stars=0,hills=(('#6d8492' if rain else '#a5c6ae',1.35,-3.2),),glow=.72 if rain else 1.35)
    o=b.out=S.node(x=-2.05,z=0,d=-1.1); g='#7d7a3e' if rain else '#eeb23c'; rg=np.random.default_rng(6); o.sheet(stroke([(-.30,.2),(-.27,1.1),(-.22,1.7)],[.17,.12,.09]),'#5a4238',d=0,ppu=160); o.sheet(stroke([(-.25,1.5),(.0,1.72),(.22,1.80)],[.07,.05,.03]),'#5a4238',d=.01,ppu=160)
    for k,(x,z,rx,rz,q) in enumerate(((-.30,2.12,.62,.40,0),(-.48,1.84,.44,.30,.10),(.10,1.90,.34,.24,.16))): o.sheet(cloud(x,z,rx,rz,12,.26,seed=31+k),mix(g,'#7a3c10' if k%2 else '#ffffff',q),d=.03+.03*k,ppu=200,th=.02,bevel=1.2,emi=mix(g,'#7a3c10' if k%2 else '#ffffff',q),glow=.10 if rain else .42,glowlo=.9)
    if not rain:
        b.leaf=[]
        for i in range(5): q=o.sheet(ell(0,0,.030,.018),g,d=.12+.03*i,ppu=300,th=.004); q._p=rg.uniform(0,1,3); b.leaf.append(q)
    b.rain=[]
    if rain:
        for i in range(30): q=S.sheet(rrect(-.0055,-.10,.011,.20,.004),'#e6eef6',d=-.35-rg.uniform(0,.9),x=rg.uniform(-2.75,-.75),z=rg.uniform(.6,2.6),rot=-8,ppu=200,th=0,flags=UNLIT,wob=0,grain=-1); q._z=q.z; q._v=rg.uniform(2.8,3.8); b.rain.append(q)
        for i in range(16): w.sheet(ell(0,0,.011,.015),'#eaf2fa',x=-2.2+1.05*rg.random(),z=1.0+1.18*rg.random(),d=-.012,ppu=300,flags=0,th=.006,wob=0)
    def weather(t):
        for q in b.rain: q.z=.6+((q._z-.6-t*q._v)%2.1)
        if not rain:
            for q in b.leaf: u=(q._p[0]+t*.16)%1; q.z=1.75-1.0*u; q.x=-.35+.9*q._p[1]+.10*math.sin(t*2.1+q._p[2]*6); q.rot=60*math.sin(t*1.7+q._p[2]*6)
    b.weather=weather; weather(0)
    # calendar and clock
    b.cal=calendar(w,day,x=.10,z=1.73,d=.03,w=.46,h=.54,ppu=560)
    k_=w.node(x=-.52,z=2.05,d=.04); k_.sheet(ell(0,0,.20),'#5a4632',d=0,th=.05,ppu=ppu); q=k_.sheet(ell(0,0,.170),'#fbf7ec',d=.02,th=.01,ppu=560); write(q,[(tx,'gowun-batang-700',.050,math.cos(a)*.125,math.sin(a)*.125,0) for tx,a in (('12',1.571),('3',0),('6',-1.571),('9',3.1416))],R=900); b.hands=[k_.sheet(stroke([(0,0),(0,l)],v),'#241812',d=.034+.004*i,th=.004,ppu=500) for i,(l,v) in enumerate(((.085,.013),(.125,.009)))]; k_.sheet(ell(0,0,.013),'#b8332a',d=.044,th=.004,ppu=500)
    def clock(h,m): b.hands[0].rot=-30*(h+m/60); b.hands[1].rot=-6*m
    b.clock=clock; clock(10,10)
    # board over the counter: a word she can not read and a number she can
    n=b.board=S.node(x=1.13,z=2.05,d=.62); [n.sheet(rrect(x-.006,.13,.012,1.2,0),'#5b6a64',d=-.01,ppu=160,th=0) for x in (-.5,.5)]; n.sheet(rrect(-.70,-.155,1.40,.31,.02),'#31518a',d=0,th=.05,ppu=ppu); q=b.word=n.sheet(rrect(-.665,-.122,.72,.244,.008),'#f4f1e6',d=.014,ppu=560,emi='#fff0cf',glow=.22,th=.006); write(q,[('예금',DOH,.20,-.305,0,81)],color='#1f4a86',R=900)
    q=b.num=n.sheet(rrect(.09,-.122,.575,.244,.008),'#141a17',d=.014,ppu=400,th=.006,flags=0); write(q,[(num,BLACK,.215,.3775,0,0)],color='#ff5a3c',R=700); g=n.sheet(rrect(.09,-.122,.575,.244,.008),'#000000',d=.0155,ppu=400,th=0,flags=ADD|UNLIT); H,W=int((g.b[3]-g.b[1])*700),int((g.b[2]-g.b[0])*700); m=glyph.text((W,H),num,BLACK,.215*700,1,x=W/2,y=H/2); g.ink=mask_tex(np.clip(m+.9*cv2.GaussianBlur(m,(0,0),9),0,1)); g.inkcolor=tuple(.55*v for v in lin('#ff4a26'))
    # poster behind the clerk: a piggy bank (picture), a rate (digits), words
    n=w.node(x=1.70,z=1.50,d=.03,rot=-1.5,sx=.84,sz=.84); q=n.sheet(rrect(-.30,-.40,.60,.80,.006),'#ddd3b2',d=0,th=.012,ppu=400); write(q,[('저축',BLACK,.15,0,.27,83),('3.5%',BLACK,.15,0,-.29,0)],color='#a8332a',R=700); pg=n.node(z=-.01,d=.012); pg.sheet(union(ell(0,0,.165,.125),ell(.15,.01,.06,.055),rrect(-.10,-.165,.05,.08,.01),rrect(.05,-.165,.05,.08,.01),poly([(.06,.09),(.12,.165),(.135,.07)])),'#c98a90',d=0,th=.02,bevel=1.4,ppu=400); pg.sheet(union(ell(.10,.045,.011),ell(.185,.02,.006),ell(.185,.0,.006)),'#5a2430',d=.012,ppu=400,th=.003); pg.sheet(ell(-.01,.185,.045),'#e8b53a',d=.006,th=.012,ppu=400)
    # counter
    c=b.counter=S.node(x=.02,d=.95); c.sheet(rrect(0,-.02,4.2,1.0,.01),'#8c6542',d=0,th=.10,ppu=ppu); [c.sheet(cut(rrect(.10+i*1.02,.12,.92,.72,.02),rrect(.135+i*1.02,.155,.85,.65,.015)),'#6f4d30',d=.012,th=.01,ppu=ppu) for i in range(3)]; c.sheet(rrect(-.07,.97,4.4,.065,.02),'#d9c7a0',d=.06,th=.14,ppu=ppu,bevel=1.2); b.top=S.node(x=.02,z=1.036,d=1.0,pitch=-90); b.top.sheet(None,'#d9c7a0',rect=(-.07,0,4.2,.62),gcon=.15,name='ctop',lm=60)
    q=S.node(x=1.27,z=1.036,d=.60); q.sheet(rrect(-.045,0,.09,.075,.012),'#3a4b46',d=0,th=.08,ppu=500); b.pencup=q; b.penrest=q.sheet(stroke([(.0,.05),(.045,.215)],.015),'#26302c',d=-.01,ppu=500); q.sheet(stroke([(-.012,.05),(-.045,.19)],.012),'#b8433a',d=-.014,ppu=500)
    q=S.node(x=1.52,z=1.036,d=.72); q.sheet(rrect(-.075,0,.15,.045,.01),'#7a2f2a',d=0,th=.10,ppu=500); q.sheet(union(rrect(-.018,.045,.036,.07,.01),ell(0,.125,.030,.022)),'#a4673c',d=.004,th=.04,ppu=500,bevel=1.4)
    # floor and light
    floor(S,'#8f948a',line='#7b8078',step=.7)
    if rain: S.amb='#b4c2d6'; S.ambk=.30; S.top='#dfe8f4'; S.topk=.20; S.light(Light(-1.2,3.4,4.8,11.,'#dfe8f8',r=1.5)); S.light(Light(1.1,3.0,3.0,6.5,'#ffd9a4',r=.7)); b.win=S.light(Light(-2.6,2.4,-1.2,4.,'#c9d8ee',r=.5))
    else:
        S.amb='#dfe6ea'; S.ambk=.30; S.top='#ffffff'; S.topk=.24; S.light(Light(.4,3.4,5.0,11.,'#fff1dc',r=1.5)); b.win=S.light(Light(-2.9,2.8,-1.2,14,'#fff0cf',r=.5))
        # sun through another window (outside the picture): its bars fall across the wall and the counter
        b.sun=S.light(Light(-7.2,5.0,6.4,120.,'#ffd48a',r=.07)); go=S.node(x=-3.30,z=3.17,d=3.1); go.sheet(cut(rrect(-3.2,-3.4,5.25,6.6,0),*[poly([(a+.42*z_,z_) for a,z_ in ((-.36+i*.245,-.31+j*.325),(-.36+i*.245+.21,-.31+j*.325),(-.36+i*.245+.21,-.31+j*.325+.285),(-.36+i*.245,-.31+j*.325+.285))]) for i in range(3) for j in range(2)]),'#8a8f86',ppu=90,wob=0,th=0)
    S.ao=.8; return b
def shortarm(arm):
    """an arm that also reaches towards us: f(s) makes its two parts shorter (s<1), cuff and hand keep their shape"""
    L1,L2=arm['L1'],arm['L2']; a,b=arm['up'],arm['lo']; m=a.node(); m.sheets,a.sheets=a.sheets,[]; n=b.node(); e=b.node(); n.sheets,e.sheets,b.sheets=b.sheets[:1],b.sheets[1:],[]
    def f(s): arm['L1'],arm['L2']=L1*s,L2*s; m.sz=n.sz=s; b.z=-L1*s; arm['hand'].z=-L2*s; e.z=L2*(1-s)
    return f
def angles(arm):
    """directions of upper arm, forearm and hand (0 down, 90 right, 180 up)"""
    u=arm['up'].rot; f=u+arm['lo'].rot; return u,f,f+arm['hand'].rot
CHEEK=(42,164,14,-.045,.085,1.2)   # the clerk's hand on her cheek: shoulder, elbow, wrist, shoulder shifted by x,z, forearm a little longer (seen from the front it leans toward us)
def bankshot(c,again):
    """s2c and s2d: the same picture, another day. Different: day, weather, number, umbrella, bandaged hand"""
    S=c.S; b=office(S,'19' if again else '5','47' if again else '12',again); cid='c2' if again else 'c1'; t0=c.at(cid); T=c.syl(cid)
    w=Wife(S,x=-.40,d=1.28,ppu=560); k=Clerk(S,x=.90,d=.45,ppu=560); bad,good=(w.armR,w.armL) if again else (w.armL,w.armR); s=1 if again else -1; bandage(w,bad); w.sl=slip(w,good['hand']); w.front(bad,d=.075); w.front(good,d=.115); k.front(k.armL); k.front(k.armR); short=None if again else shortarm(k.armL)
    if again: umbrella(S.node(x=.13,z=0,d=1.16,rot=-3)); b.clock(3,40)
    # the slip once it lies in front of the clerk, and the pen in her hand
    paper=S.node(x=.53,z=1.045,d=.86,pitch=-66,rot=4); q=paper.sheet(rrect(-.075,-.01,.15,.19,.004),'#fbf6ea',d=0,th=.004,ppu=560); inked(q,560,lambda line,dot:[line([(-.05,z),(.04 if i%2 else .02,z)],.008,taper=False) for i,z in enumerate((.14,.10,.06,.02))],'#7a746c'); paper.visible=False
    held=S.node(d=1.12); q=held.sheet(rrect(-.065,-.085,.13,.17,.004),'#fbf6ea',d=0,th=.006,ppu=560,bevel=.3); inked(q,560,lambda line,dot:[line([(-.044,z),((.044 if i%2 else .026),z)],.008,taper=False) for i,z in enumerate((.048,.014,-.020,-.051))],'#7a746c'); held.visible=False; pen=S.node(d=.84); pen.sheet(stroke([(0,0),(.075,.145)],[.004,.014]),'#26302c',d=0,th=.012,ppu=560); pen.visible=False
    TAKE=2.42; PUT=2.86; w.reach(w.armR,.46,.98,0,elbow=-1); HX,HZ,_=world(w.sl); HR=sum(w.armR[j].rot for j in ('up','lo','hand'))-180   # where the slip is when it changes hands
    def up(t):
        p=twos(t); b.weather(p)
        # --- the clerk: sees the hand, is startled, is kind
        eh=over(ramp(p,t0-.10,t0+.14,lambda x:x),2.6)*(1-ramp(p,T[3]+.05,T[3]+.45)); tilt=ramp(p,T[2]-.05,T[2]+.30); done=ramp(p,2.3,2.6) if not again else 0
        hand=over(ramp(p,t0-.08,t0+.40,lambda x:x),.9); take=(ramp(p,2.06,TAKE)-ramp(p,TAKE+.04,PUT)) if not again else 0; wr=0 if again else ramp(p,2.62,3.0)
        k.hip.z=.035*max(0,eh)-.012*tilt+.05*take; k.hip.rot=4.5*take+(2.2 if not again else -1.0)*tilt*(1-done)+1.0; k.neck.rot=(-5 if not again else -9)*tilt*(1-done)+3*wr
        if again: lk=kf(p,(.22,(-1.,-.1)),(.34,(-1.,-1.)),(.95,(-1.,-1.)),(1.12,(-1.,.1)),(1.55,(-1.,.1)),(1.72,(-1.,-1.)),(2.10,(-1.,-1.)),(2.26,(-1.,0.)))
        else: lk=kf(p,(.36,(-1.,-.1)),(.50,(-1.,-1.)),(1.5,(-1.,-1.)),(1.66,(-1.,0.)),(2.02,(-1.,0.)),(2.16,(-.9,-1.)),(2.6,(-.6,-1.2)),(2.76,(-1.,0.)),(3.02,(-1.,0.)),(3.16,(-.5,-1.2)))
        act(k,p,eyes='open',turn=-.60+.18*wr,look=lk,mouth_=mouth(cid,p-t0,rest='smile' if (p<t0 or p>2.4) else 'shut'),brow=1.1*max(0,eh)+.7*tilt*(1-done),seed=9 if not again else 16)
        # her hand goes to her cheek, the other takes the slip
        a=hand if again else hand*(1-ramp(p,1.90,2.26)); k.reach(k.armR,.30,.94,0,elbow=-1); A_=[k.armR[j].rot for j in ('up','lo','hand')]; k.bend(k.armR,*[u_+(v_-u_)*a for u_,v_ in zip(A_,CHEEK[:3])]); k.armR['up'].x=.215+CHEEK[3]*a-(0. if again else .062*(1-a)); k.armR['up'].z=1.10+CHEEK[4]*a; k.armR['lo'].sz=1+(CHEEK[5]-1)*a
        x,z=(.62,1.05) if again else kf(p,(2.06,(.62,1.05)),(TAKE,(HX+.115,HZ)),(PUT,(.62,1.065)),(3.1,(.60,1.055))); u=ramp(p,TAKE,PUT)
        if not again: z+=.05*math.sin(math.pi*u); q=world(k.armL['up']); short(1+(clamp(math.hypot(x-q[0],z-q[1])/.487,.45,1)-1)*clamp(3*take))
        grab(k,k.armL,x,z,0,elbow=1); held.visible=TAKE<=p<PUT and not again; held.x=HX+(.52-HX)*u; held.z=HZ+(1.115-HZ)*u+.05*math.sin(math.pi*u); held.rot=HR*(1-u)+4*u; held.pitch=-50*inn(u,2); held.d=1.47-.59*inn(u,2); paper.visible=p>=PUT and not again
        pen.visible=wr>0; b.penrest.visible=not wr>0
        if not again and p>1.90:      # from the cheek straight to the black pen in the cup, and with it to the paper. The elbow stays down on the counter
            g=ramp(p,1.90,2.26); A=[CHEEK[0],CHEEK[0]+CHEEK[1],sum(CHEEK[:3])]; hold(k,k.armR,1.304,1.195+.07*min(1,2*wr),172,elbow=-1); B=angles(k.armR); A=[x_+(y_-x_)*g for x_,y_ in zip(A,B)]
            if wr>0:
                v=p-3.0; wx=.012*math.sin(v*23)+.05*((v*1.25)%1) if v>0 else 0; wz=.010*abs(math.sin(v*29)) if v>0 else 0; k.armR['x']-=.062; grab(k,k.armR,.665+wx,1.105+wz,0,elbow=1); k.armR['x']+=.062; B=angles(k.armR); A=[A[0]+((B[0]-A[0]+180)%360-180)*wr,*[x_+((y_-x_)%360)*wr for x_,y_ in zip(A[1:],B[1:])]]
            k.bend(k.armR,A[0],A[1]-A[0],A[2]-A[1]); k.armR['up'].x=.215+CHEEK[3]*(1-g)-.062*wr; k.armR['up'].z=1.10+CHEEK[4]*(1-g)+.05*math.sin(math.pi*wr); k.armR['lo'].sz=1+(CHEEK[5]-1)*(1-g)
            h=world(k.armR['hand'],0,-.05); pen.x,pen.z,pen.d,pen.rot=h[0]-.032-.018*wr,h[1]-.109+.054*wr,.59+.25*wr,12*(1-wr)
        breathe(k,p,rate=1.1)
        # --- the wife
        up1=ramp(p,.85,1.15)*(1-ramp(p,2.0,2.4)); nod=(math.sin(math.pi*ramp(p,1.62,2.02)) if not again else math.sin(math.pi*ramp(p,2.02,2.42))); calm=ramp(p,2.95,3.45) if not again else 0
        blend(w,bad,(s*.40,.71+.035*up1,-s*(6+4*math.sin(p*2.1)),-s),(s*.10,.62,-s*10,s),calm)
        if again: w.reach(w.armL,-.13,.56,28); lw=kf(p,(.45,(1.,.45)),(.60,(1.,-.5)),(1.05,(1.,-.5)),(1.20,(1.,.4)),(1.36,(1.,.4)),(1.52,(-1.,-.4)),(2.35,(-1.,-.5)),(2.55,(-.3,-1.))); tw=kf(p,(1.36,.45),(1.6,-.12),(2.6,-.05))
        else:
            g=ramp(p,2.02,2.38); r_=ramp(p,TAKE+.05,3.0); blend(w,w.armR,(.40+.06*g,.77+.21*g,-14*(1-g),-1),(-.02,.63,0,1),r_); lw=kf(p,(.72,(1.,.45)),(.90,(-.9,-1.)),(1.45,(-.9,-1.)),(1.62,(.8,.3)),(2.05,(.8,.3)),(2.2,(1.,.2)),(3.0,(1.,.3)),(3.2,(.2,-1.))); tw=kf(p,(.72,.45),(.95,.05),(1.45,.05),(1.7,.42),(3.0,.45),(3.3,.25)); w.sl.visible=p<TAKE
        w.neck.rot=(-2.2*nod) if not again else 1.6*nod; w.head.z=-.030*nod-.014*calm; w.feat.z=-.024*nod-.018*calm; w.hf.z=-.018*nod-.012*calm; w.hip.z=-.010*calm
        act(w,p,eyes='shut' if nod>.55 or calm>.75 else 'open',turn=tw,look=lw,mouth_='smile' if calm>.4 else 'shut',brow=.35-.15*calm,seed=4); breathe(w,p)
        z=smoother(t/4.); look(S,.12,1.95-.03*z,7.6-.35*z,.12,1.31,.9,fov=28,ap=.03,focus=6.5-.35*z)
    return up
@shot('s2c',exp=1.0)
def s2c(c): return bankshot(c,False)
@shot('s2d',exp=1.0)
def s2d(c): return bankshot(c,True)
# ------------------------------------------------------------------ s2b: the bandage
class Ribbon(Node):
    """a strip of cloth that bends in space: a chain of small flat pieces along points (x,z,d). r.set(points, width directions)"""
    def __init__(s,parent,n=40,w=.045,color='#fdfcf7',ppu=300,flags=CAST,emi=None,glow=0.,trans=.35,lm=60,edge=True,**k):
        super().__init__(parent); s.w=w; s.n=n; s.segs=[]; s.A=[None]*n; g=np.linspace(0,1,48); ink=mask_tex(np.repeat((np.exp(-(np.minimum(g,1-g)/.055)**2)*.55+.05*(np.cos(g*2*math.pi*7)>.6))[:,None],4,1).astype(np.float32)) if edge else None
        for i in range(n): a=Node(); q=a.sheet(None,color,rect=(0,-w/2,.02,w/2),th=0,trans=trans,flags=flags,seed=17,gcon=.10,lm=lm,emi=emi,glow=glow,glowlo=1.,ink=ink,inkcolor='#b9b2a2',**k); s.segs.append((a,q))
    def set(s,P,W):
        """P (m,3) centre line, W (m,3) or (3,) direction across the strip"""
        P=np.asarray(P,float); m=len(P); W=np.broadcast_to(np.asarray(W,float),P.shape); l=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]); s.visible=l[-1]>.004
        if not s.visible: return s
        u=np.linspace(0,l[-1],s.n+1); p=np.stack([np.interp(u,l,P[:,k]) for k in range(3)],1); v=np.stack([np.interp(u,l,W[:,k]) for k in range(3)],1); s.length=l[-1]
        T_=np.diff(p,axis=0); T_/=np.maximum(np.linalg.norm(T_,axis=1),1e-9)[:,None]; c_=np.clip((T_[1:]*T_[:-1]).sum(1),-1,1); mi=np.concatenate([[0],s.w/2*np.minimum(np.sqrt((1-c_)/np.maximum(1+c_,1e-3)),1.5),[0]])      # mitred joints: where the strip bends, both pieces reach as far as the outer edge needs
        for i in range(s.n):
            a=p[i+1]-p[i]; L=np.linalg.norm(a)
            if L<1e-6: s.A[i]=None; continue
            a/=L; b=v[i]+v[i+1]; b=b-a*(b@a); q=np.linalg.norm(b)
            if q<1e-5: s.A[i]=None; continue
            b/=q; n=np.cross(a,b); M=np.eye(4); M[:3,0]=a; M[:3,1]=b; M[:3,2]=-n; M[:3,3]=p[i]-a*u[i]; s.A[i]=M; e=.05*L+.0006; s.segs[i][1].b=(u[i]-e-mi[i],-s.w/2,u[i+1]+e+mi[i+1],s.w/2)
        return s
    def walk(s,M=None):
        if not s.visible: return
        M=(np.eye(4) if M is None else M)@stage._rot(s.x,s.z,s.d,s.rot,s.yaw,s.pitch,s.sx,s.sz); yield s,M
        for (a,q),A in zip(s.segs,s.A):
            if A is not None: yield a,M@A
class Wrap:
    """bandage that grows round a hand, turn by turn: .set(u) u 0..1; the last step adds the little knot of kit bandage()"""
    def __init__(s,p,arm,w=.115,n=5):
        s.n=n; s.node=arm['hand'].node(d=.012); s.B=[]; hand=ell(0,-w*.46,w*.60,w*.66)
        for i in range(n):
            z=-w*(.02+.21*i); b=poly([(-w,z+.03*w),(w,z+.10*w),(w,z-.27*w),(-w,z-.20*w)]); g=clip(hand,b); x0,_,x1,_=g.bounds; m=s.node.node(x=x0,d=.0015*i); q=p.S(m,affinity.translate(g,-x0,0),'#fbfaf5',d=0,th=.012,bevel=1.1); inked(q,p.ppu,lambda line,dot:[line([(0,z-.17*w),(x1-x0,z-.24*w)],.005,taper=False)],'#c9c4b8'); s.B.append(m)
        s.full=bandage(p,arm,w); s.set(0)
    def set(s,u):
        s.full.visible=u>=1; s.node.visible=0<u<1
        for i,m in enumerate(s.B): k=clamp(u*s.n-i); m.visible=k>0; m.sx=max(.05,k)
        return s
@shot('s2b',exp=1.05,vig=.30)
def s2b(c):
    """the evening before the bank: she winds a bandage round a healthy hand. A shadow with a hat comes to the paper door and stands there. Now nothing else moves: her hands rest, only the paper grows a little brighter. She has not seen it. Then the last turn and the knot, and he goes away on his socks"""
    S=c.S; r=room(S,night=True,gap=.06,cal='4',sickle_=False); r.door(.065,2.3); r.corr.x,r.corr.z,r.corr.d,r.corr.r=1.90,1.74,-1.42,.035; r.back.glow=.30; r.fill.power=5.2; r.fill.x=-.4; r.cal.z=1.46; r.cal.x=.58
    r.table.x=.0; r.lamp.parent.x=-.60; r.lamp.a.power,r.lamp.b.power=.62,.30; r.lamp.shade.glow=.62
    w=Wife_(S,x=.05,d=1.02,ppu=620); w.sit(); w.root.z=-.072; w.front(w.armL,d=.10); wr=Wrap(w,w.armL); rib=Ribbon(S,64,.042); tail=Ribbon(S,8,.042)
    h=Husband(S,x=2.6,d=-.36,ppu=240); h.hatz(.8); face_light(S,.35,1.25,2.6,.9,range=3); h.root.z=-.10
    # we only see his shadow: a hat cut for the paper door (higher crown, wide and thick brim, a clear step between brim and round head), no ears, no hair
    h.head.sheets[0].visible=h.low[1].visible=False; h.hat.sheets.clear()
    h.S(h.hat,blob([(-.198,.0,1),(-.190,.13),(-.145,.222),(-.05,.205),(0,.188),(.05,.205),(.145,.222),(.190,.13),(.198,.0,1)]),'#4b4348',d=0); h.S(h.hat,rrect(-.199,.02,.398,.05,.005),'#2b2427',d=.008,th=.004); h.S(h.hat,blob([(-.435,.030),(-.40,-.022),(-.2,-.040),(0,-.044),(.2,-.040),(.40,-.022),(.435,.030),(.38,.038),(.2,.028),(0,.030),(-.2,.028),(-.38,.038)]),'#544b51',d=.02)
    A,B=.62,4.00   # the winding: three turns, a rest (3.20-3.80) while he stands at the door, the last quarter
    CP,BG,LA,LB=r.corr.power,r.back.glow,r.lamp.a.power,r.lamp.b.power
    TOP=r.table.h+.030
    # the light that falls through the gap on the floor
    sl=S.node(z=.014,d=.08,pitch=-90); st=sl.sheet(None,'#ffffff',rect=(1.10,0,1.72,2.6),flags=UNLIT|ADD|NOFOG,grain=-1); g=np.zeros((260,124),np.float32); zz,xx=np.mgrid[0:260,0:124]; v=1-zz/259.; cx_=(1.633-.155*v*2.6-1.10)*200; hw=(.030+.020*v*2.6)*200; g=np.clip((hw-np.abs(xx-cx_))/(2+9*v)+.5,0,1)*(1-v)**.7; st.alpha=mask_tex(g.astype(np.float32)); st.color=tuple(.34*c_ for c_ in lin('#ffae5a')); st0=st.color
    def up(t):
        p=twos(t); u=kf(p,(A,0.),(3.20,.925),(3.80,.925),(B,1.),f=lambda x:.55*x+.45*smooth(x)); ph=2*math.pi*3.25*u+.3; k=1-ramp(p,B,B+.25); done=ramp(p,4.42,4.84); br=ramp(t,2.80,3.35)*(1-ramp(t,4.55,5.15)); r.corr.power=CP*(1+.32*br); r.back.glow=BG*(1+.55*br); r.lamp.a.power=LA*(1-.16*br); r.lamp.b.power=LB*(1-.16*br); show=1-ramp(p,.30,.70)
        # the hand that is wound: first she turns it and looks at it, it is fine
        w.reach(w.armL,-.035-.02*done,.590+.055*done+.02*show,28+10*show*math.sin(p*9)+8*done,elbow=-1); hx,hz,hd=world(w.armL['hand'],0,-.055)
        ox,od=math.cos(ph),math.sin(ph); w.front(w.armR,d=.10+(.080 if od>=0 else -.040)); pull=math.sin(math.pi*ramp(p,B,B+.30)); X=hx+.030+.135*ox*k+(.13+.05*pull)*(1-k); Z=hz+.005+.035*ox*k-.03*(1-k)-.10*done; X+=.06*done
        X,Z=(X,Z) if p>=A else (X+(.25-X)*(1-smooth(p/A)),Z+(TOP+.05-Z)*(1-smooth(p/A)))
        grab(w,w.armR,X+.035,Z+.045,0,elbow=1); wr.set(min(u,.999) if p<B+.05 else 1)
        w.neck.rot=2.5+2*math.sin(ph)*.4*k*(p>A)-1.5*done; bow(w,.75-.30*done+.35*ramp(p,4.85,5.30)+.12*ramp(p,3.20,3.40)*(1-ramp(p,3.78,3.92)))
        wact(w,p,turn=-.10+.06*ox*k,look=(.1-.3*done,-1.),brow=.45,seed=33); breathe(w,p)
        # cloth: hand -> hand -> table
        a=np.array(world(w.armL['hand'],.045*(1 if ox>0 else -1),-.055)); b=np.array(world(w.armR['hand'],0,-.06,.02)); L=.48*clamp(1-u)**.9+.07; tail.visible=p>=A-.3 and p<B+.05; rib.visible=p<B+.05
        if tail.visible: tail.set([a,a*.5+b*.5+[0,.006,0],b],(-.2,1,0))
        if rib.visible:
            n=60; H=b[1]-TOP; pts=[]; wd=[]
            for i in range(n+1):
                q=L*i/n; f=clamp(q/max(H*1.25,1e-6)); y=max(0,q-H*1.25); x=b[0]+.085*smooth(f)+y*.93; z=b[1]-H*(1-(1-f)**2.2); d=b[2]+.02+(1.245-b[2])*out(f*1.6,2)+.036*math.sin((x+.1)*19)*clamp(y/.10); pts.append((x,z+.005*math.sin(x*37)*clamp(y/.1),d)); wd.append((.95*(1-smooth(f))+.05,.30+.70*smooth(f),.18))
            rib.set(pts,wd)
        # the visitor in the corridor: he stands between its lamp and the door
        v=kf(p,(2.62,2.72),(3.10,1.74),(4.40,1.74),(5.00,2.72),f=smooth); h.root.x=v; walk(h,p,2.72-v,step=.30,sway=1.4) if 1.74<v<2.72 else stand(h); lean=ramp(p,3.25,3.60)*(1-ramp(p,4.12,4.40)); h.neck.rot=6*lean; h.hip.rot+=2.0*lean; h.root.visible=2.62<p<5.0; cov=clamp((abs(v-1.72)-.22)/.10); st.color=tuple(c_*cov for c_ in st0)
        z=smoother(t/c.dur); look(S,.40+.10*z,2.0,6.2-.25*z,.50+.10*z,.98,.7,fov=28.5,ap=.035,focus=5.2-.2*z)
    for x in (.92,1.75,2.62): c.snd('cloth',x,.30,-.15,'one turn of the bandage')
    c.snd('cloth',4.06,.45,-.1,'the knot is pulled tight'); c.snd('step_soft',2.80,.16,.45,'socks on a wooden corridor floor, behind the door'); c.snd('step_soft',3.05,.18,.4,'behind the door'); c.snd('step_soft',4.62,.14,.45,'going away'); c.snd('step_soft',4.88,.10,.5,'going away')
    return up
# ------------------------------------------------------------------ s2e: almost said
class Wet:
    """the lane after rain. Every puddle (outline in x,d) is a hole in the ground; under it hangs the mirrored world: put a node into .mir.kids and it is reflected (its feet have to stand on z=0)"""
    def __init__(s,S,color,holes,rim,film,sheen,near=5.0,far=-4.,x0=-6.5,x1=7.,ppu=100):
        s.near=near; P=lambda q:affinity.translate(affinity.scale(q,1,-1,origin=(0,0)),0,near); s.g=g=S.node(z=0,d=near,pitch=-90); s.H=H=[P(q) for q in holes]; s.mir=S.node(sz=-1)
        g.sheet(cut(rrect(x0,0,x1-x0,near-far,0),*H),color,name='wet',gscale=.3,gcon=.3,warp=.05,lm=26,ppu=ppu,wob=0,th=0,bevel=.3)
        g.sheet(cut(union(*[q.buffer(.055) for q in H]),*H),rim,d=.004,ppu=ppu,wob=0,th=0,flags=0,bevel=.3,gscale=.3,gcon=.3)
        f=g.sheet(None,film[0],rect=(x0,0,x1,near-1.2),d=-.012,flags=UNLIT|SHARP,grain=-1); f.alpha=mask_tex(np.full((4,4),film[1],np.float32))
        r=np.random.default_rng(5).standard_normal((256,384)).astype(np.float32); r=cv2.GaussianBlur(r,(0,0),sigmaX=16,sigmaY=3.); r/=r.std(); y=np.linspace(1,0,256)[:,None]; q=g.sheet(None,sheen[0],rect=(x0,0,x1,near-far),d=.008,flags=UNLIT|ADD|SHARP,grain=-1); q.alpha=mask_tex(np.clip((.5+.16*r)*sheen[1]*(.15+.85*y**1.5),0,1))
        s.rings=[]
    def drop(s,x,d,t0,n=3,color='#ffe9e0',k=.55):
        """a drop falls into a puddle at t0: rings (they live under the ground, so the edge of the puddle cuts them)"""
        for i in range(n): m=s.g.node(x=x,z=s.near-d,d=-.004-.001*i); q=m.sheet(cut(ell(0,0,1.),ell(0,0,.935+.02*i)),color,ppu=220,wob=0,th=0,flags=UNLIT|ADD|SHARP,bevel=0,grain=-1); q.c0=q.color; s.rings.append((m,q,t0+.13*i,k*(1-.22*i)))
    def set(s,t):
        for m,q,t0,k in s.rings:
            u=t-t0; q.visible=0<=u<1.6
            if q.visible: m.sx=m.sz=.03+.62*(1-math.exp(-1.5*u)); q.color=tuple(c*k*(1-u/1.6)**1.6 for c in q.c0)
def silvergrass(S,x,d,h,seed,n=9,c=('#7a5f6e','#e9b9a6')):
    """a clump of autumn grass with silky plumes; turn the node and it sways"""
    r=np.random.default_rng(seed); q=S.node(x=x,d=d); st=[]; pl=[]
    for i in range(n):
        a=(i+.5)/n*2-1; H=h*r.uniform(.62,1.); L=a*.22*h/.6+r.normal(0,.02); P=[(a*.05,0),(a*.05+L*.35,H*.5),(L*.85+a*.05,H*.86),(L*1.25+a*.05+.05,H)]; st.append(stroke(P,[.010,.008,.006,.004])); k=r.uniform(.16,.22)*h/.7; ang=math.atan2(P[3][1]-P[2][1],P[3][0]-P[2][0]); t=[(P[2][0]+math.cos(ang-.25*u)*k*u*1.25,P[2][1]+math.sin(ang-.55*u)*k*u*1.25) for u in (0,.35,.7,1.)]; pl.append(stroke(t,[.008,.040,.034,.004]))
    for i in range(6): a=r.uniform(-1,1); H=h*r.uniform(.35,.6); st.append(stroke([(a*.06,0),(a*.16,H*.6),(a*.34,H)],[.016,.013,.002]))
    q.sheet(union(*st),c[0],d=0,ppu=240,wob=0,th=.004,seed=seed); q.sheet(union(*pl),c[1],d=.012,ppu=240,wob=.003,th=.012,trans=.5,bevel=1.2,seed=seed+20,gcon=.3); return q
@shot('s2e',exp=1.08)
def s2e(c):
    """she almost tells him. W stops at 2.05 (x .22), hand lifts 1.15-1.75, mouth opens 1.95-2.5 without a sound, a drop falls into the puddle between them 2.42-2.75, hand sinks and hides 2.6-3.2;
    HB walks on, slows down, stands from 3.10, his head turns 2.95-3.2, back 3.7-3.95, walks on"""
    from s1 import HB,WF,face,hand,steps_of
    S=c.S; key,fil=dusk(S); S.sheets.clear(); S.kids.remove(S.skyn); far=S.node()
    sky(far,stops=((0,'#ffc27a'),(.10,'#ffb06e'),(.17,'#f08f78'),(.25,'#b673a4'),(.36,'#6a5cac'),(.6,'#363f8c'),(1,'#25306f')),moon=None,stars=0,hills=(),z0=0,z1=7,glow=1.05)
    for i,(col,z,d,a) in enumerate((('#98709c',1.02,-4.6,.16),('#64508c',.80,-3.9,.12),('#463c6c',.50,-3.1,.07))): far.sheet(poly([(-14,0)]+[(x,z+a*(math.sin(x*.62+i*2.1)+.5*math.sin(x*1.37+i))) for x in np.linspace(-14,14,60)]+[(14,0)]),col,d=d,ppu=70,wob=.006,name=f'dhill{i}')
    R=street(S,glow=.62,persims=False)
    for n in ('pharm','salon','soup'): R[n].visible=False
    R['rice'].x=-1.75; R['tofu'].x=-4.0
    for k_,s in R['signs'].items(): s.set(.75,0)
    XD,DD=1.12,2.27; pud=[blob([(.42,2.40),(.62,2.12),(1.15,1.94),(1.72,2.04),(1.97,2.32),(1.57,2.60),(.87,2.66)]),blob([(-1.7,2.0),(-1.2,1.84),(-.75,1.94),(-.85,2.20),(-1.4,2.25)]),blob([(2.62,1.62),(3.0,1.48),(3.5,1.57),(3.35,1.80),(2.80,1.84)])]
    W=Wet(S,'#5b4a58',pud,'#3a2f46',('#2a2c66',.20),('#e08a90',.12)); mir=W.mir; mir.kids+=[R['rice'],R['tofu'],far]; DROP=2.75; W.drop(XD,DD,DROP)
    for q in (key,fil): mir.light(Light(q.x,q.z,q.d,q.power*.8,q.color,r=q.r))
    m=HB(S,x=0,d=1.30,ppu=460); w=WF(S,x=0,d=1.62,ppu=460); bandage(w,w.armR); mir.kids+=[m.root,w.root]
    um=umbrella(m.hip.node(d=.112),s=.86); m.front(m.armR,d=.09)
    # a wire over the lane, rain drops hang on it like beads; one of them lets go
    ZW=lambda x:1.772+.0165*(x-XD)**2; S.sheet(stroke([(x,ZW(x)) for x in np.linspace(-3.4,5.2,16)],.013),'#2a2342',d=DD,ppu=260,th=0,wob=0); bead=blob([(0,.030,1),(.0135,-.002),(0,-.018),(-.0135,-.002)])
    drops=[S.node(x=x,z=ZW(x)-.026*k_,d=DD+.02,sx=k_,sz=k_) for x,k_ in ((XD,1.),(-1.25,.8),(-.62,1.05),(-.08,.7),(.44,.9),(1.62,.8),(2.05,1.1),(2.72,.75),(3.2,1.)) ]; [n_.sheet(bead,'#fff4ea',ppu=700,wob=0,th=.006,emi='#ffe2d2',glow=.5,glowlo=1.) for n_ in drops]; dr=drops[0]
    face_light(S,.3,1.5,4.2,2.0,r=.5,range=4.); face_light(S,1.55,1.55,3.6,1.5,r=.4,range=3.4)
    gr=[silvergrass(S,x,d,h,s_) for x,d,h,s_ in ((-.02,-.35,.62,1),(1.72,-1.5,.62,2),(2.35,-1.1,.80,3),(3.05,-1.6,.70,4),(3.60,-.9,.92,5),(4.35,-1.4,.80,6))]
    W0,H0=-.72,.41; SW,SH=.375,.5
    def go(t,v,t1,t2): return v*(min(t,t1)+(0 if t<t1 else (lambda u:u-u*u/(2*(t2-t1)))(min(t,t2)-t1)))
    wd=lambda t:.1875+go(t,.62,.97,2.05)+(0 if t<4.05 else .5*(t-4.05)**2 if t<4.67 else .192+.62*(t-4.67))      # she goes on when he has gone two steps ahead
    hd=lambda t:.25+go(t,.62,2.55,3.10)+(0 if t<3.75 else .62*((t-3.75)**2/.8 if t<4.15 else (t-4.15)+.2))
    steps_of(c,hd,SH,0,c.dur,'step_shoe',.55,.35,'on wet ground'); steps_of(c,wd,SW,0,c.dur,'step_rubber',.40,-.25,'on wet ground'); c.snd('drop',DROP,.9,.05,'one drop falls from the branch into the puddle between them, in the silence where her words should be'); c.snd('cloth',3.0,.22,-.25,'the bandaged hand slips behind her back')
    A=(.36,.50,62,-.012,1.); B=(.50,.76,100,-.012,1.)
    from scipy.interpolate import PchipInterpolator as PI
    CX=PI((-.6,0.,.55,2.2,3.3,4.2,5.0,5.9,6.6),(-.14,-.14,-.09,.60,1.00,1.14,1.36,1.82,2.22))      # it walks with them, waits with them, goes on with them
    def up(t):
        p=twos(t); m.root.x=H0+hd(p)-.25; w.root.x=W0+wd(p)-.1875; stop=ramp(p,2.55,3.1)*(1-ramp(p,3.75,4.15))
        # he
        ph=walk(m,p,hd(p),step=SH,sway=2.2,lift=.05,legs=20); tl=over(ramp(p,2.93,3.22,lambda x:x),1.1)*(1-ramp(p,3.70,3.96)); m.bend(m.armL,-9+13*math.sin(ph)*(1-stop),8+4*stop)
        m.reach(m.armR,.02,.90+.008*math.sin(ph*2),8,elbow=1); um.x,um.z=.215,.035; um.rot=-m.hip.rot+3.5*math.sin(ph-.6)*(1-stop)+2.5*math.sin((p-3.0)*5)*math.exp(-max(0,p-3.0)*2)*(p>3.0)
        act(m,p,turn=.70-1.55*tl,eyes='shut',mouth_='shut',seed=1); m.neck.rot=-1.5+8.5*tl; m.head.x=-.016*tl; m.hip.rot+=-1.2+2.2*tl; breathe(m,p+1)
        # she
        walk(w,p,wd(p),step=SW,sway=3.0,lift=.045,legs=20); beh=ramp(p,2.88,3.20); lf=ramp(p,1.15,1.75)*(1-ramp(p,2.60,2.95)); br_=ramp(p,1.85,2.12)*(1-ramp(p,2.48,2.72)); low=ramp(p,2.55,3.0); gl=ramp(p,3.24,3.42)*(1-ramp(p,3.74,3.98))   # a quick look: did he hear?
        hx,hz,ha,hd_,hs=kf(p,(1.12,A),(1.75,B),(2.58,B),(2.94,A)); hand(w,w.armR,hx,hz+.012*br_,ha,hd_,hs)
        if beh>0: a=[w.armR[j].rot for j in ('up','lo','hand')]; w.bend(w.armR,*[u+(v-u)*beh for u,v in zip(a,(16,-70,0))]); w.armR['up'].d=-.012-.018*beh
        w.bend(w.armL,-16,70,0); w.armL['up'].d=-.03
        w.hip.rot+=-3.0*lf-1.2*br_+1.5*low; w.hip.sz=1+.016*br_-.014*low+.004*math.sin(p*1.8); w.neck.z=.80+.010*br_-.020*low; w.neck.rot=-2*lf+4.5*low-2*gl; bow(w,.95*low-.55*gl+.55*(1-ramp(p,.36,.60)))
        lk=kf(p,(.38,(1.0,-1.7)),(.55,(1.5,.9)),(2.52,(1.5,.9)),(2.70,(.4,-1.6)),(3.22,(.4,-1.6)),(3.34,(1.5,.7)),(3.72,(1.5,.7)),(3.95,(.5,-1.5))); tu=kf(p,(.40,.30),(.66,.62),(2.55,.62),(2.95,.12),(3.24,.12),(3.42,.45),(3.8,.45),(4.05,.2)); li=kf(p,(.38,.46),(.55,1.02),(1.9,1.02),(2.1,1.14),(2.50,1.1),(2.70,.36),(3.22,.36),(3.34,1.05),(3.74,1.05),(3.95,.40))
        face(w,p,lid=li,look=lk,turn=tu,brow=.35+.45*lf-.1*low,mouth_='u' if 1.90<p<1.99 else ('e' if 1.99<=p<2.50 else 'shut' if p<3.7 else 'sad'),seed=4)
        for q in gr: q.rot=2.2*math.sin(1.5*t-1.1*q.x)+1.0*math.sin(2.7*t-1.9*q.x)+1.5
        # drop and water
        u=p-(DROP-.33); g_=ramp(p,1.2,2.40); dr.visible=t<DROP; k_=.45+.95*g_; dr.sx=k_; dr.sz=k_*(1.55 if t>DROP-.30 else 1.); dr.z=ZW(XD)-.028*k_-((ZW(XD)-.03)*clamp((t-DROP+.33)/.33)**2 if t>DROP-.33 else 0); W.set(t); v=t-DROP; mir.x=.018*math.exp(-3*v)*math.sin(24*v) if v>0 else 0
        cx=float(CX(t)); look(S,cx,1.45,9.6,cx,.665,1.3,fov=30.,ap=.04,focus=8.3)
    return up
# ------------------------------------------------------------------ the bank again, the winter after (s3e, s3f)
def winter_office(S,ppu=300):
    """the same counter in winter: bare tree, pale low sun. calendar 11, number 33"""
    b=office(S,'11','33',False,ppu); b.clock(11,20); o=b.out; S.skysheet.tex=gradient(((0,'#f3ead9'),(.16,'#ece7e0'),(.45,'#cddbe6'),(1,'#a7bfd6'))); S.skysheet.gain=1.25
    for q in S.sheets:
        if abs(q.d+3.2)<1e-6: q.color=lin('#b9c3c9')
    for q in o.sheets: q.visible=False
    b.leaf.clear(); c1,c2='#54443f','#6a5850'
    o.sheet(stroke([(-.36,.2),(-.31,1.05),(-.22,1.62),(-.18,2.05),(-.25,2.6)],[.17,.13,.09,.06,.03]),c1,d=0,ppu=220,seed=3)
    for P,W_ in (([(-.29,1.18),(-.08,1.42),(.10,1.72),(.34,1.92)],[.07,.05,.034,.012]),([(.06,1.64),(.10,1.88),(.04,2.12)],[.032,.022,.008]),([(-.24,1.52),(-.50,1.80),(-.62,2.20)],[.06,.04,.014]),([(-.42,1.70),(-.66,1.74),(-.90,1.92)],[.034,.024,.008]),([(-.20,1.86),(.02,2.08),(.10,2.40)],[.05,.03,.01]),([(.18,1.80),(.38,1.76),(.52,1.84)],[.024,.016,.006]),([(-.12,1.38),(.10,1.36),(.30,1.46)],[.03,.02,.006])): o.sheet(stroke(P,W_),mix(c1,c2,.5),d=.012,ppu=260,seed=4)
    S.amb='#cbd9ec'; S.ambk=.33; S.top='#e6eefa'; S.topk=.26; b.win.color='#dfe9f6'; b.win.power=10.; b.sun.color='#ffe0b4'; b.sun.power=84.
    for l in S.lights:
        if l.color=='#fff1dc': l.color='#f6f2ee'
    return b
def hold(p,arm,X,Z,ang,elbow=None,off=.053,s=1.):
    """the middle of the hand lies on the stage point (X,Z); it points to ang on the picture (0 down, 90 right, 180 up, 270 left)"""
    a=math.radians(ang); grab(p,arm,X-off*math.sin(a),Z+off*math.cos(a),0,elbow); arm['hand'].rot=ang-arm['up'].rot-arm['lo'].rot-p.hip.rot; arm['hand'].sx=arm['hand'].sz=s; return p
def on(n,x,z):
    """a point of the envelope on the stage"""
    a=math.radians(n.rot); return n.x+x*math.cos(a)-z*math.sin(a),n.z+x*math.sin(a)+z*math.cos(a)
def offered(k,x,z,L,d):
    """a forearm that comes over the counter with the open hand turned up (the upper arms hang behind the counter)"""
    top,trim=k.STY['clerk'][:2]; n=k.hip.node(x=x,z=z,d=d); k.S(n,stroke([(.045,-.012),(-L*.5,0),(-L,0)],[.108,.104,.092]),top,d=0); k.S(n,rrect(-L-.026,-.048,.05,.096,.012),trim,d=.006)
    h=n.hand=n.node(x=-L-.015,d=-.006); k.S(h,union(stroke([(0,-.002),(-.055,-.014),(-.105,-.008),(-.140,.012)],[.062,.066,.056,.036]),stroke([(-.040,.005),(-.066,.040),(-.074,.066)],[.040,.032,.026])),k.skin,d=0); return n
@shot('s3e',exp=1.0)
def s3e(c):
    """the clerk offers to read the letter. The envelope moves over the counter, stops at the word 'read' (.95), W looks at it, pulls it to her chest (1.62-2.08) and shakes her head (2.02-2.75). Last pose = first pose of s3f"""
    c.spp=(16,64)      # blurred edges: fewer samples leave boiling sand
    from s1 import WF,face
    S=c.S; b=winter_office(S); t0=c.at('c3'); T=c.syl('c3'); b.board.x,b.board.z=1.27,2.035; b.cal.x,b.cal.z=.035,1.63; b.cal.parent.x=.42; b.out.x=-1.32; b.pencup.x,b.pencup.d=1.66,.62
    w=WF(S,x=-.27,d=1.28,ppu=620); k=Clerk(S,x=1.30,d=.45,ppu=620); bandage(w,w.armR); fingers(w,w.armL)(.35); w.front(w.armL,d=.135); w.front(w.armR,d=.135); k.bend(k.armL,-3,0); k.bend(k.armR,3,0); oL,oR=offered(k,-.17,1.09,.10,.33),offered(k,.16,1.02,.13,.36)
    en=S.node(d=1.385); ev=envelope(en,w=.50,h=.29,ppu=900); STOP,PULL=.95,1.62
    def up(t):
        p=twos(t); b.weather(p); pl=over(ramp(p,PULL,PULL+.46,lambda x:inn(x,1.25)),1.15); pq=pl*pl if pl<1 else pl; go=smooth(p/STOP)-.10*math.sin(math.pi*clamp((p-STOP)/.30))-.20*ramp(p,1.15,1.55)
        # the letter
        en.x=(.392+.093*go)*(1-pq)+(w.root.x+.015)*pq; en.z=(1.12+.03*go)*(1-pq)+.665*pq; en.rot=(5-2*go-3.5*ramp(p,1.15,1.55))*(1-pl)-7*pl
        # she
        breathe(w,p); sh=ramp(p,2.06,2.16)*(1-ramp(p,2.74,2.88)); q=math.sin((p-2.02)*2*math.pi/.335); w.hip.rot=-5.5*(1-pl)+1.0*pl; w.root.z=.025*(1-pl); w.neck.rot=1.5*(1-pl)+3.6*q*sh; w.head.x=-.010*q*sh; w.hf.rot=-1.8*math.sin((p-2.10)*2*math.pi/.335)*sh
        # her bandaged hand pulls at the left edge, the other one is waiting in front of her chest; when the letter is there, both lie on it and the elbows are outside
        x,z=kf(clamp((pl-.65)/.35),(0,(-.185,-.105)),(1,(.135,-.025)),f=lambda u:u); hold(w,w.armR,*on(en,x,z),130*(1-pl)+238*pl if pl<1 else 238,elbow=1 if pl>.5 else -1)
        e=on(en,-.13,-.055); hold(w,w.armL,*((min(e[0],w.root.x-.10),e[1]) if pq>.6 else (w.root.x-.10,.575+.05*pl)),96+24*clamp(pl),elbow=-1)
        lk=kf(p,(.98,(1.1,.7)),(1.12,(1.3,-.5)),(1.55,(1.3,-.5)),(1.70,(.3,-1.6))); face(w,p,lid=kf(p,(.93,1.),(1.0,1.18),(1.12,.9),(1.5,.8),(1.75,.45),(2.02,.12)),look=lk,turn=kf(p,(1.5,.48),(1.75,.10),(2.02,.05))-.62*q*sh,brow=kf(p,(.9,.25),(1.02,.8),(1.6,.55),(1.9,-.15)),mouth_='shut',seed=4,blink=p<1.5)
        # the clerk
        breathe(k,p,rate=1.1); sorry=ramp(p,2.05,2.25); back=ramp(p,2.30,2.80); of=ramp(p,.0,.45); act(k,p,eyes='open',turn=-.62,look=kf(p,(.9,(-1,-.5)),(1.1,(-1,-.1)),(1.6,(-1,-.1)),(1.85,(-1,-.7))),mouth_=mouth('c3',p-t0,rest='smile' if p<2.05 or p>2.55 else 'shut'),brow=.12+.60*sorry,seed=13)
        k.hip.rot=4.0*of*(1-.55*back); k.neck.rot=5*ramp(p,t0,t0+.3)*(1-ramp(p,2.0,2.3)); k.root.z=.045
        bob=math.sin((p-t0)*7)*(t0<p<1.7); out=ramp(p,0,.5)*(1-.62*back)
        for n,x,z,l in ((oL,-.17,1.09,0),(oR,.16,1.02,.09)): u=clamp(out-l*(1-out)); n.x=x+.115*(1-u); n.z=z-(.006 if l else .030)*(1-u)+.007*bob*(1 if l else -1); n.rot=(-9 if l else 5)*u+(1 if l else 9)*(1-u)+2.2*bob; n.hand.rot=(4 if l else -13)*u+10*(1-u)
        z=smoother((t-.5)/2.1); L=5.75-.55*z; tz=1.375-.34*z; tx=.44-.22*z; look(S,tx,tz+.0955*L,.95+L,tx,tz,.95,fov=28,ap=.03,focus=L-.35)
    c.snd('paper',.10,.30,-.05,'the envelope is held out'); c.snd('paper',PULL+.04,.75,-.2,'she pulls the envelope back to her chest')
    return up
# ------------------------------------------------------------------ the bandage comes off (s3f)
import copy
def fingers(p,arm,s=1.):
    """a hand with four short fingers instead of the mitten (close-ups). returns f(k): 0 open .. 1 closed"""
    h=arm['hand']; h.sheets.clear(); F=[]
    for x,z,l,a in ((-.031,-.068,.046,-8),(-.0105,-.077,.056,-2.5),(.0105,-.077,.055,3),(.030,-.068,.045,9)): n=h.node(x=x,z=z,d=-.0012,rot=a); p.S(n,stroke([(0,.014),(0,-l*.5),(0,-l)],[.0240,.0232,.0205]),p.skin,d=0); F.append((n,a))
    p.S(h,union(ell(0,-.045,.046,.050),stroke([(.026,-.022),(.056,-.046),(.063,-.072)],[.034,.030,.024])),p.skin,d=0)
    def f(k):
        for n,a in F: n.sz=1-.52*k; n.rot=a*(1-k)
    f(0); return f
def slack(a,b,L,n=22):
    """points of a cloth strip of length L that hangs between a and b (x,z)"""
    a,b=np.array(a,float),np.array(b,float); u=np.linspace(0,1,n)[:,None]; l=np.linalg.norm(b-a); g=math.sqrt(max(0.,L*L-l*l))*.52; return a+(b-a)*u+np.array([0,-1.])*g*4*u*(1-u)*.62
def even(P,n):
    P=np.asarray(P,float); l=np.concatenate([[0],np.cumsum(np.maximum(np.linalg.norm(np.diff(P,axis=0),axis=1),1e-7))]); u=np.linspace(0,l[-1],n); return np.stack([np.interp(u,l,P[:,k]) for k in (0,1)],1)
def between(p,arm,A,B,k,ang,s=1.):
    """arm between two hold() poses A,B=(X,Z,ang,elbow): the joints turn (the elbow may change sides), the hand points to ang"""
    q=[]
    for X,Z,a,e in (A,B): hold(p,arm,X,Z,a,elbow=e); q.append((arm['up'].rot,arm['lo'].rot))
    u,l=[a+(((b-a+180)%360)-180)*k for a,b in zip(*q)]; p.bend(arm,u,l,ang-u-l-p.hip.rot); arm['hand'].sx=arm['hand'].sz=s; return p
def fall(t,a=-.62,b=-.05):
    """time of the fall: stands still before a, runs like t from b on"""
    if t>=b: return t
    v=clamp((t-a)/(b-a)); return b-(b-a)*(.5-(v**3-v**4/2))
@shot('s3f',exp=1.05)
def s3f(c):
    """closer, and the same pose as at the end of s3e: eyes shut, both hands on the letter. Then she opens her eyes and hides the letter in her vest, unwinds the bandage, looks at the healthy hand. The strip floats up, hangs and sinks between her face and her hand; the bank goes dark, then she does; the last frame = first frame of s4a (same formula for the ribbon, seen through this camera)"""
    c.spp=(16,64)      # blurred edges: fewer samples leave boiling sand
    from s1 import WF,face; from s4 import ribbon_tex,C4A0,G4A
    class WL(WF):
        def arm(s,x,z,color,L1,L2,*a,**k): return super().arm(x,z,color,L1*1.28,L2*1.28,*a,**k)
    DUR=4.8; slow=lambda q:float(np.interp(q,(0,1.,3.9,5.2),(0,1.,3.5,4.8))); fast=lambda q:float(np.interp(q,(0,1.,3.5,4.8),(0,1.,3.9,5.2)))      # the times below were planned for 4.8 s; the unwinding is told a little slower
    S=c.S; b=winter_office(S); b.cal.visible=False; b.out.x=-1.26; X0,D0=-.27,1.28; w=WL(S,x=X0,d=D0,ppu=900); fL,fR=fingers(w,w.armL),fingers(w,w.armR); wr=Wrap(w,w.armR); w.front(w.armR,d=.100); w.front(w.armL,d=.170)
    # the letter behind the left half of the vest: that half (and its flowers) lies a little higher
    q=copy.copy(w.vest[0]); q.d=.048; w.hip.sheets.append(q); L_=Polygon([(-1,0),(.0,0),(.0,1.2),(-1,1.2)])
    for f_ in [f_ for f_ in w.hip.sheets if abs(f_.d-.026)<1e-9]:
        g=clip(f_.g,L_)
        if not g.is_empty: k=w.S(w.hip,g,'#ffffff',d=.053,th=.004,wob=0,bevel=.5); k.color,k.edge=f_.color,f_.edge
    for f_ in [f_ for f_ in w.hip.sheets if abs(f_.d-.029)<1e-9]:      # and their yellow middles
        g=clip(f_.g,L_)
        if not g.is_empty: k=w.S(w.hip,g,'#ffffff',d=.056,th=.003,wob=0,flags=0); k.color,k.edge=f_.color,f_.edge; k.lm=190
    ef=S.node(d=D0+.105); envelope(ef,w=.50,h=.29,ppu=1100); en=w.hip.node(d=.034); OP,IN,PUT=.36,.60,.96      # in front of her; behind the vest half. She opens her eyes, the lower end of the letter stands at the edge of the vest, it is inside
    def inside(x0):
        x0=round(x0,3); sl=.13*clamp((x0+.16)/.08)          # the hidden end is cut shorter and slanting, so that it never looks out on the other side
        if getattr(en,'_x0',None)!=x0: en._x0=x0; en.sheets.clear(); lt=en.sheet(cut(rrect(x0,-.145,.25-x0,.29,.006),Polygon([(x0-.01,-.145),(x0-.01,.155),(x0+sl,.155)])) if sl>0 else rrect(x0,-.145,.25-x0,.29,.006),'#efe0bd',d=0,th=.012,ppu=900,gcon=.2); en.sheet(rrect(x0,-.145,.25-x0,.004,0),'#cdb98d',d=.002,th=0,ppu=900); inktext(lt,'김영희',NAMEF,.29*.46,0.,seed=NAMESEED,R=1100,track=.08,x=-(x0+.25)/2)
    def letter_(a,ex,ez): r_=math.radians(a); return a,ex-.25*math.cos(r_),ez-.25*math.sin(r_)
    # the strip
    s_=np.linspace(0,1,64); rn=S.node(); RR=(-.82,-.48,.82,.48); rb=rn.sheet(None,'#ffffff',rect=RR,d=0,th=0,flags=CAST|NOFOG|PUPPET,emi='#fff6ea',glow=.0,glowlo=1.,gcon=.06); HW4=(C4A0['d']-G4A['d']-.432)*math.tan(math.radians(15)); W4=.085*G4A['s']/HW4
    def free(t4,z4):
        """the ribbon of s4a on the screen (unit = half the picture width). t4: time of its waves, z4: time of its fall (s4a: both = t)"""
        th=2*math.pi*(1.05*s_+.85*t4)+.9; amp=.17+.05*np.sin(3*s_+t4*5); P=np.stack([-.185+amp*np.sin(th)*(1-.25*s_),.62-1.02*s_-.85*z4*(1-.3*s_)],1); return np.stack([(G4A['x']+G4A['s']*P[:,0]-C4A0['x'])/HW4,(G4A['z']+G4A['s']*P[:,1]-C4A0['z'])/HW4],1),th*.9+.7
    # two dark veils: behind her and in front of her
    V=[S.sheet(None,'#000000',rect=(-4,-1,4,4),d=d_,th=0,flags=UNLIT|NOFOG|NOAO|NOSHADOW,grain=-1) for d_ in (D0-.12,D0+.27)]
    for v in V: v.color=(.0027,.0088,.0076)
    LL=[(l,l.power) for n_,_ in S.walk() for l in n_.lights]; A0,T0=S.ambk,S.topk
    A,B=1.70,2.95; TURN,F0=2.25,math.pi/2
    U=(.165,.738); E=(.608,.862)                                   # the bandaged hand while it is unwound, the bare hand at the end (from her feet)
    def hx(p): r=over(ramp(p,1.12,1.48,lambda x:x),1.3); e=over(ramp(p,2.98,3.42,lambda x:x),1.2); return .140+(U[0]-.140)*r+(E[0]-U[0])*e,.700+(U[1]-.700)*r+(E[1]-U[1])*e+.05*math.sin(math.pi*clamp(e))
    def pin(p):
        """where the other hand holds the strip"""
        x,z=hx(min(p,B)); u=ramp(p,A,B,lambda v:v**1.15 if v>0 else 0.); f=2*math.pi*TURN*u+F0; k=ramp(p,A,A+.18)*(1-ramp(p,B-.10,B+.10)); o=(x+.008+.106*math.cos(f)*k,z-.045+.050*k+.030*math.cos(f)*k); g=ramp(p,B-.10,3.16); return (o[0]+(.085-o[0])*g,o[1]+(.665-o[1])*g),math.sin(f),u
    def camera(t): z=smoother((t-.2)/3.2); y=smoother((t-3.3)/1.4); return X0+.11+.30*z,.915+.045*z-.09*y,.88-.08*z
    def up(t):
        b.weather(twos(t)); p=slow(twos(t)); t=slow(t); cx,cz,hw=camera(t); dc=D0+hw/math.tan(math.radians(15)); hwd=lambda d:(dc-d)*math.tan(math.radians(15))
        dark=ramp(t,3.62,4.25); gone=ramp(t,4.12,4.58)
        # the letter goes into the vest
        up_=ramp(p,OP,IN); k=smooth((p-IN)/(PUT-IN))+.04*math.sin(math.pi*clamp((p-PUT+.05)/.20)); pat=math.sin(math.pi*clamp((p-PUT-.02)/.15)); en.rot,en.x,en.z=letter_(40+22*k,.394-.419*k,.800-.055*k); ef.visible=p<IN-1e-6; en.visible=not ef.visible; inside(-.25+.18*min(1,k)); ef.rot,ef.x,ef.z=kf(up_,(0,(-7.,X0+.015,.665)),(1,(40.,X0+.2025,.639)),f=lambda v:v)
        # hands
        breathe(w,p); w.hip.rot=.8*math.sin(p*1.3); x,z=hx(p); (bx,bz),od,u=pin(p); r=over(ramp(p,1.12,1.48,lambda v:v),1.3); e=ramp(p,2.98,3.42); wig=math.sin((p-1.2)*8)*ramp(p,1.2,1.35)*(1-ramp(p,1.6,1.75))
        w.front(w.armR,d=.135 if p<IN-1e-6 else .100)
        if p<IN-1e-6: between(w,w.armR,(X0+.146,.624,238,1),(X0+.330,.752,225,-1),up_,238-13*up_)
        elif p<1.12: between(w,w.armR,(X0+.330,.752,225,-1),(X0+.140+.032*pat,.700+.012*pat,240,1),min(1,k),225+15*min(1,k))
        elif p<2.98: hold(w,w.armR,X0+x,z,240-70*r+7*wig,elbow=1)
        else: between(w,w.armR,(X0+U[0],U[1],170,1),(X0+E[0],E[1],172,-1),over(ramp(p,2.98,3.42,lambda v:v),1.2),170+2*e+3*math.sin(p*5)*e,s=1+.25*e)
        x,z,_=world(w.armR['hand'],0,-.055); x-=X0
        wr.set(1-u if p>=A else 1); fR(.9*over(ramp(p,3.62,3.84,lambda v:v),1.2))
        t1=ramp(p,1.36,1.68); dn=ramp(p,3.22,3.62)
        if p<1.0: v=1-smooth((p-OP)/.18); hold(w,w.armL,X0-.052-.0687*v,.690-.012*k-.0638*v,112+8*v,elbow=-1)
        elif p<A: hold(w,w.armL,X0-.052+(bx-.018+.052)*t1,.678+(bz-.678)*t1-.05*math.sin(math.pi*ramp(p,1.0,1.68)),112+8*t1,elbow=-1)
        else: hold(w,w.armL,X0+bx-.018-.10*dn,bz-.26*dn,120-30*dn,elbow=-1)
        fr=od>=0 or p<A or p>B-.05; w.front(w.armL,d=.170 if fr else .060); fL(.55*ramp(p,1.5,1.68)*(1-ramp(p,3.18,3.28)))
        # face
        ox=math.cos(2*math.pi*TURN*u+F0); firm=ramp(p,3.32,3.55)
        face(w,p,lid=kf(p,(OP-.02,.10),(OP+.14,.62),(.62,.62),(.78,.42),(.98,.80),(1.7,.62),(2.9,.62),(3.10,1.0),(3.34,1.05),(3.55,.80)),look=kf(p,(OP,(.4,-1.5)),(OP+.16,(.7,-1.3)),(.80,(.1,-1.6)),(1.00,(.9,-1.0)),(1.4,(.9,-1.0)),(2.9,(.8,-1.0)),(3.05,(1.2,-.4)),(3.4,(1.4,-.3))),turn=kf(p,(.9,.05),(1.2,.34),(2.95,.34),(3.25,.55))+.04*ox*(A<p<B),brow=kf(p,(OP,-.15),(.6,.1),(.8,.1),(1.1,.4),(2.9,.35),(3.2,.55),(3.50,-.22)),mouth_='shut',seed=20,blink=p<3.0)
        w.neck.rot=kf(p,(OP,0.),(.60,2.5),(.8,2.0),(1.2,-3.0),(2.9,-3.0),(3.3,-1.0),(3.55,.5))+.8*ox*(A<p<B); w.head.z=-.016*math.sin(math.pi*ramp(p,3.56,3.88))
        # the strip: hand - hand - down; then free
        dr=D0+(.150 if fr else .080); t4=t-DUR; fl=ramp(p,3.28,3.80); dr=dr+(D0+.36-dr)*ramp(p,3.28,3.5); rb.visible=p>=A-.02; rn.x,rn.z,rn.d=cx,cz,dr; h2=hwd(dr)
        if rb.visible:
            q=np.linspace(0,.62*u**.9+.05,40); lag=[pin(max(A,p-.34*v))[0] for v in q[::4]]+[pin(max(A,p-.34*q[-1]))[0]]; lx=np.interp(q,np.append(q[::4],q[-1]),[v[0] for v in lag]); tail=np.stack([lx+.012*np.sin(9*q-p*7),bz-q],1); tail[:,0]+=(bx-tail[0,0])
            a_=(x+(.047 if ox>0 else -.047)*(1-e)*1.0-.01*e,z-.030*(1-e)+.070*e); PA=even(np.concatenate([slack(a_,(bx,bz),max(.10,math.hypot(a_[0]-bx,a_[1]-bz)*1.06)),tail[1:]]),64)
            for _ in range(int(60*ramp(p,3.22,3.42))): PA[1:-1]=.25*PA[:-2]+.5*PA[1:-1]+.25*PA[2:]
            hA=hwd(D0+.14); PA=np.stack([(X0+PA[:,0]-cx)/hA,(PA[:,1]-cz)/hA],1); fa=1.0*np.sin(s_*5+p*3)*.8+.35
            tt=p-DUR; PF,ff=free(tt,fall(tt)); kk=np.array([ramp(p,3.28+.10*v,3.86+.16*v,lambda y:out(y,2.4)) for v in s_])[:,None]; P=PA*(1-kk)+PF*kk; P[:,0]+=.62*(kk*(1-kk))[:,0]*np.minimum(1,s_*2.2); ph=fa*(1-kk[:,0])+ff*kk[:,0]
            al,col=ribbon_tex(P*h2,ph,W4*h2,800,RR); rb.alpha=mask_tex(al); rb.tex=color_tex(col); rb.glow=.706*max(dark*.55,gone)
        # the dark
        for l,p0 in LL: l.power=p0*(1-.45*dark)*(1-gone)
        S.ambk,S.topk=A0*(1-.5*dark)*(1-gone),T0*(1-.6*dark)*(1-gone)
        V[0].alpha=mask_tex(np.full((4,4),.10+.90*dark,np.float32)); V[1].visible=gone>0; V[1].alpha=mask_tex(np.full((4,4),gone,np.float32))
        fo=ramp(t,3.7,4.4); look(S,cx,cz,dc,cx,cz,0.,fov=30,ap=.03,focus=dc-D0-.06-.28*fo)
    c.snd('paper',.44,.45,-.05,'she lifts the letter'); c.snd('paper',.64,.55,-.1,'the letter slides behind her vest'); c.snd('cloth',1.02,.30,-.1,'she pats the vest')
    for v,g in ((2.04,.24),(2.32,.30),(2.58,.32),(2.83,.28)): c.snd('cloth',fast(v),g,.05,'half a turn of the bandage comes off')
    c.snd('cloth',fast(2.98),.50,.1,'the last turn slips off the hand'); c.snd('flutter',fast(3.42),.25,0,'the strip floats up and sinks')
    return up
