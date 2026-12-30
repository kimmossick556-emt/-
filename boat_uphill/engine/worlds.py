"""worlds.py - the five backgrounds. The boat, its stroke, the camera: always the same. Only what lies around it changes.
    python worlds.py sea|paddy|pines|ridge|clouds OUT.jpg [scale] [t t t]     test pictures
A world: build() once, act(t) for every picture, sky(D) the light from direction D, air = what hangs in the air (air.py), grade."""
from kit import *; import air as A, develop as D, land, water
from boat import Boat,STROKE
CAM=dict(eye=(-9.2,-17.0,2.45),to=(-.10,0,1.72),fov=30.); SPEED=.9      # metres per second
def smooth(a,b,x): x=np.clip((x-a)/(b-a),0,1); return x*x*(3-2*x)
class World:
    half=8; air={}; grade={}; sun=(60,20); suncol='#fff1dc'; sunk=3.; cam=CAM; kind='mist'; boat=True; shadow=0      # shadow: half width in metres of the shadow picture for light shafts
    def __init__(s,scale=1.,half=None,threads=0,W=1920,H=1080,clear=False):
        s.W,s.H=int(W*scale),int(H*scale); s.k=scale; scene(W,H,half or s.half,threads=threads,scale=scale,clear=clear); s.c=Cam(); s.c.look(**s.cam); d=s.dir=A.sun_dir(*s.sun); s.B=Boat() if s.boat else None
        h=180; th=(np.arange(h)+.5)/h*np.pi; ph=(.5-(np.arange(2*h)+.5)/(2*h))*2*np.pi; P,T=np.meshgrid(ph,th); s.dome=np.stack([np.sin(T)*np.cos(P),np.sin(T)*np.sin(P),np.cos(T)],-1); sky(s.sky(s.dome).astype(np.float32))
        if s.sunk: s.lamp=lamp('SUN',tuple(100*q for q in d),(0,0,0),s.sunk,s.suncol,1.2)
        s.build(); s.shade=None
    def build(s): ...
    def act(s,t): ...
    def sky(s,D): return np.full(D.shape,.5)
    def rays(s,cam=None):
        c=cam or s.c.air(s.W,s.H); x=((np.arange(s.W)+.5)/s.W*2-1)*c['tx']; y=(1-(np.arange(s.H)+.5)/s.H*2)*c['ty']; X,Y=np.meshgrid(x,y); R=np.array(c['fwd'])+X[...,None]*np.array(c['right'])+Y[...,None]*np.array(c['up']); return R/np.linalg.norm(R,axis=-1)[...,None]
    def look(s,t):
        """linear light of the whole picture at time t (seconds)"""
        if s.B: s.B.stroke(t)
        s.act(t); p=photo(seed=1+int(round(t*FPS))); x=p['rgb']; z=s.zz=p['z']; back=p['a']<.999
        if back.any() and bpy.context.scene.render.film_transparent: x=x+(1-p['a'])[...,None]*s.sky(s.rays()).astype(np.float32)
        q={**(A.CLOUD if s.kind=='cloud' else A.MIST),**s.air,'t':t,'sun':s.dir,'grain':float(int(round(t*FPS))%64),'shift':(SPEED*t,0.)}; q.update(s.breath(t)); sh=sundepth(s.dir,(0,2,0),s.shadow,1024) if s.shadow else None; L,T,Z=A.march(s.W,s.H,s.c.air(s.W,s.H),q,z,sh); s.T=T; return x*T[...,None]+L
    def breath(s,t): return {}
    def frame(s,t): return D.tone(s.look(t),**s.grade)
class sea(World):
    """grey morning, hardly any wind"""
    sun=(48,9); suncol='#ffe9d0'; sunk=.55; half=8; air=dict(z0=5.,soft=7.,dens=.0042,big=5.,bigs=95.,mid=.9,mids=30.,haze=.0010,hz=60.,near=70.,far_=1600.,sunc=(1.75,1.46,1.16),zen=(.62,.70,.80),hor=(.72,.76,.81),gnd=(.5,.55,.6),drift=(.5,.1,.02),g=.6); grade=dict(exposure=.10,sat=.95,bloom=.06)
    def sky(s,D):
        d=np.array(s.dir); c=np.clip((D*d).sum(-1),0,1); z=np.clip(D[...,2],0,1); b=np.stack([.60-.16*z,.665-.13*z,.735-.07*z],-1); return b*1.0+(c**9*.38+c**70*.45)[...,None]*np.array([1.04,.90,.72])+np.where(D[...,2:]<0,-.25,0)
    def build(s):
        s.w=water.Sea(); s.m=Net('water'); N=s.m; N.set(Base_Color=(.010,.022,.028),Roughness=.045,IOR=1.333,Specular_IOR_Level=.5); s.o=None; s.cam_=s.c.air(s.W,s.H); s.X,s.Y,s.foot,s.F=water.net(s.cam_,s.W,s.H,step=2.6*s.k if s.k<1 else 2.6); s.src=[]
        rock=flat('#39423f',.95,.1,noise=.4,scale=.05)
        for i,(x,y,w,h,q) in enumerate(((70,420,190,30,1),(330,560,300,52,2),(-160,700,330,40,3),(480,900,420,95,4),(60,1150,520,80,5))):
            f=lambda X,Y,x=x,y=y,w=w,h=h,q=q:np.maximum(-4,h*(np.clip(1-((X-x)/w*2)**2,0,1)**.8*(.62+.75*land.fbm(X/w*5+q*9,Y/w*5,5,q))*np.clip(1-((Y-y)/(w*.35))**2,0,1)**.6)-1.5); mesh('island',*land.field(f,x-w*.6,x+w*.6,y-w*.36,y+w*.36,260,70),rock)
    def act(s,t):
        s.w.at(20+t); x=s.X+SPEED*t; h,dx,dy=s.w.look(x,s.Y,s.foot); near=np.clip(1.6-s.foot*8,0,1); V=SPEED; src=[]      # rings: from the blade twice per stroke, from bow and stern
        for i in range(-12,40):
            t0=i*.5; d=t-t0
            if 0<d<5.5:
                p=2*math.pi*t0/STROKE; src.append((t0,-3.95-V*d,.05-.62*math.sin(p),.030 if i%2==0 else .021)); src.append((t0,-2.6-V*d,.0,.010)); src.append((t0,2.5-V*d,.0,.011))
        r=water.rings(s.X,s.Y,src,t)*near; bl=np.array(s.B.dip); q=np.hypot(s.X-bl[0],(s.Y-bl[1])); r+=np.exp(-(q/.20)**2)*.022*near; P=np.stack([s.X+dx,s.Y+dy,h+r],-1).reshape(-1,3)
        if s.o is None: s.o=mesh('water',P,(s.F,),s.m.m)
        else: move(s.o,P)
def peaks(places,material,near=0.,step=300,base=.16):
    """summits: places = [(x, y, width, height, seed, how craggy)]"""
    out=[]
    for x,y,w,h,q,c in places:
        def f(X,Y): u,v=(X-x)/w*2,(Y-y)/(w*.62)*2; r=np.sqrt(u*u+v*v); d=land.fbm(X/w*2.2+q*3,Y/w*2.2,3,q)*.35; e=np.clip(1-(r+d),-1.,1); rr=land.ridged(X/w*3.1+q*7,Y/w*3.1,6,q); return h*(np.sign(e)*np.abs(e)**1.25*(1-.45*c+.9*c*rr)+.05*(rr-.5))-h*.02
        V,F=land.field(f,x-w*.62,x+w*.62,y-w*.42,y+w*.42,step,int(step*.66)); keep=V[:,2]>-h*base; F=F[keep[F].any(1)]; out.append(mesh('peak',V,F,material))
    return out
def rockmat(dark='#1d2628',light='#48514d',tree='#141d17'):
    N=Net('rock'); g=N.node('NewGeometry',out=1); u=N.node('SeparateXYZ',{0:g},out=2); n=N.noise(N.coord((.09,)*3),1.,6.,.62); m=N.noise(N.coord((.5,)*3),1.,4.,.6); c=N.mixc(N.step(n,.38,.66),lin(dark),lin(light)); c=N.mixc(N.math('MULTIPLY',N.step(N.math('ADD',u,N.math('MULTIPLY_ADD',m,.8,-.4)),.42,.70),.92),c,lin(tree)); N.set(Base_Color=c,Roughness=.95,Specular_IOR_Level=.1); N.bump(N.math('ADD',n,N.math('MULTIPLY',m,.4)),.9,3.); return N.m
class clouds(World):
    """above the clouds, first sun. The islands of the sea are now summits"""
    kind='cloud'; nosun=(); sun=(47,8.5); suncol='#ffc98c'; sunk=5.2; half=8; calm=1.; grade=dict(exposure=-.50,bloom=.24,sat=1.32)
    air=dict(z0=.40,soft=.42,dens=2.1,big=9.,bigs=430.,mid=1.75,mids=15.,fine=1.05,fines=2.5,sunc=(9.4,5.4,2.5),zen=(.11,.22,.56),hor=(.52,.44,.52),gnd=(.035,.070,.20),g=.60,back=.40,mult=.62,drift=(.35,.12,.02),steps=240,lsteps=7,calm=8.,calm2=200.); hazed=1900.
    def __init__(s,*a,**k): k['clear']=True; super().__init__(*a,**k)
    def sky(s,D):
        d=np.array(s.dir); c=np.clip((D*d).sum(-1),0,1); z=np.clip(D[...,2],0,1)[...,None]; up=1-np.exp(-z*8.5); b=(1-up)*np.array([.98,.74,.64])+up*np.array([.16,.34,.78]); b=b*(1-.0*z); az=np.clip(c,0,1)[...,None]; b=b+(az**6*.30+az**40*.9+az**300*3.)*np.array([1.,.66,.34])*1.25
        q=D[...,:2]/np.maximum(D[...,2:],.03); n=land.fbm(q[...,0]*.32+q[...,1]*.10,q[...,1]*.9-q[...,0]*.25,6,5); m=smooth(.02,.62,n+.10)*np.clip(D[...,2]*9,0,1)*np.exp(-np.clip(.09-D[...,2],0,1)*20); b=b*(1-.45*m[...,None])+m[...,None]*.55*(np.array([1.25,.92,.74])+az**12*np.array([1.2,.8,.45])); lo=np.where(D[...,2:]<0,1.,0.); return b*(1-lo)+lo*np.array([1.05,.86,.74])*.85
    def build(s):
        s.rock=rockmat(); e=s.cam['eye']; az0=math.atan2(-e[1],-.1-e[0]); P=[]      # (place across the picture 0..1, distance, width in degrees, height in degrees, seed, craggy)
        for f,R,w,h,q,c in ((.93,640,9.,3.3,1,.8),(.70,1250,11.,4.9,2,.95),(.47,1900,9.,2.7,3,.9),(.13,900,10.,2.6,4,.85),(-.03,1500,9.,3.9,5,.95),(.30,2900,10.,2.0,6,.9),(.84,2600,14.,4.3,8,.95),(.58,3900,22.,2.5,9,.9)):
            a=az0-math.atan((2*f-1)*math.tan(math.radians(15))); r=math.radians; P.append((e[0]+R*math.cos(a),e[1]+R*math.sin(a),R*r(w),R*math.tan(r(h)),q,c))
        peaks(P,s.rock)
    def breath(s,t): d=s.B.dip; p=2*math.pi*t/STROKE; return dict(wake=.42,wx=-2.7,wy=0.,wdir=0.,wlen=15.,wwid=.60,boat=(.05,0,.1,2.7,.60,.34),oar=(d.x,d.y,.10+.16*abs(math.cos(p)),.45))
    def look(s,t):
        if s.B: s.B.stroke(t)
        s.act(t); p=photo(seed=1+int(round(t*FPS))); cam=s.c.air(s.W,s.H); R=s.rays(cam); S=s.sky(R).astype(np.float32); a=p['a'][...,None]; z=p['z']; q={**A.CLOUD,**s.air,'t':t,'sun':s.dir,'grain':float(int(round(t*FPS))%64),'shift':(SPEED*t,0.)}; q.update(s.breath(t)); sh=sundepth(s.dir,(0,0,1),s.shadow,1024,hide=s.nosun) if s.shadow else None
        L,T,Z=A.march(s.W,s.H,cam,q,z,sh); T=T[...,None]; hz=s.hazecol(R); far=lambda z:(1-np.exp(-np.clip(z,0,2e4)/s.hazed))[...,None]; h=far(np.where(p['a']>.5,z,0.)); x=p['rgb']*(1-h)+a*hz*h+(1-a)*S; hc=far(np.where(Z<1e8,Z,0.)); return x*T+L*(1-hc)+(1-T)*hz*hc
    def hazecol(s,R):
        d=np.array(s.dir); c=np.clip((R*d).sum(-1),0,1)[...,None]; return (np.array([.60,.58,.70])+c**8*np.array([.62,.30,.02])).astype(np.float32)
def shot(w,out,scale=.5,ts=(0.,),half=None):
    t0=time.time(); X=globals()[w](scale,half); print(w,'built',round(time.time()-t0,1),flush=True); P=[]
    for t in ts: t0=time.time(); P.append(X.frame(t)); print(t,round(time.time()-t0,1),'s',flush=True)
    cv2.imwrite(out,np.vstack(P),[1,93]); return X
if __name__=='__main__': a=sys.argv; shot(a[1],a[2],float(a[3]) if len(a)>3 else .5,[float(q) for q in a[4:]] or [0.])
