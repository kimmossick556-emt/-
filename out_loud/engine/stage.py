"""stage.py - the paper theatre: shapes, nodes (puppets), sheets, lights, lens. Pixels come from hanji.cpp.
Stage coordinates: x right, z up, d toward the audience. Angles in degrees, counter-clockwise as the audience sees it."""
import ctypes as C, math, os, zlib, functools
import numpy as np, cv2
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from shapely.geometry import Polygon, Point, LineString, box
from shapely import affinity
from shapely.ops import unary_union
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
CACHE=os.environ.get('HANJI_CACHE',os.path.join(ROOT,'build')); os.makedirs(CACHE,exist_ok=True)

# ================= colour =================
def lin(h):
    if isinstance(h,(tuple,list,np.ndarray)): return tuple(float(x) for x in h[:3])
    h=h.lstrip('#'); return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in (int(h[i:i+2],16)/255 for i in (0,2,4)))
def mix(a,b,t): a,b=lin(a),lin(b); return tuple(x+(y-x)*t for x,y in zip(a,b))

# ================= shapes =================
def curve(pts,n=14,tension=.5,closed=True):
    P=np.array([(p[0],p[1]) for p in pts],float); S=[len(p)>2 for p in pts]; m=len(P); out=[]
    for i in range(m if closed else m-1):
        a,b=(i-1)%m if closed else max(i-1,0),(i+2)%m if closed else min(i+2,m-1); p1,p2=P[i],P[(i+1)%m]
        t1=np.zeros(2) if S[i] else (p2-P[a])*tension; t2=np.zeros(2) if S[(i+1)%m] else (P[b]-p1)*tension
        for t in np.linspace(0,1,n,endpoint=False): out.append((2*t**3-3*t*t+1)*p1+(t**3-2*t*t+t)*t1+(3*t*t-2*t**3)*p2+(t**3-t*t)*t2)
    if not closed: out.append(P[-1])
    return np.array(out)
def blob(pts,n=14,tension=.5): return Polygon(curve(pts,n,tension)).buffer(0)
def stroke(pts,w,n=14,tension=.5):
    L=curve(pts,n,tension,False)
    if not isinstance(w,(list,tuple)): return LineString(L).buffer(w/2,quad_segs=8)
    ws=np.interp(np.linspace(0,1,len(L)),np.linspace(0,1,len(w)),w); c=[Point(p).buffer(max(q,1e-4)/2,quad_segs=8) for p,q in zip(L,ws)]
    return unary_union([a.union(b).convex_hull for a,b in zip(c[:-1],c[1:])])
def ell(cx,cz,rx,rz=None,rot=0): return affinity.translate(affinity.rotate(affinity.scale(Point(0,0).buffer(1,quad_segs=24),rx,rz or rx,origin=(0,0)),rot,origin=(0,0)),cx,cz)
def rrect(x,z,w,h,r=.02): return box(x+r,z+r,x+w-r,z+h-r).buffer(r,quad_segs=6) if r>0 else box(x,z,x+w,z+h)
def poly(pts): return Polygon(pts).buffer(0)
def cloud(cx,cz,rx,rz,n=11,amp=.26,rot=0.,seed=0,core=.86):
    rng=np.random.default_rng(seed); g=[ell(cx,cz,rx*core,rz*core)]
    for i in range(n):
        a=rot+2*math.pi*(i+rng.uniform(-.12,.12))/n; r=amp*min(rx,rz)*rng.uniform(.95,1.2); g.append(ell(cx+math.cos(a)*rx*.8,cz+math.sin(a)*rz*.8,r*1.25,r*1.2))
    return unary_union(g)
def union(*g): return unary_union([x for x in g if x is not None])
def cut(a,*b): return a.difference(unary_union(b))
def clip(a,b): return a.intersection(b)
def move(g,x=0,z=0,rot=0,s=1,o=(0,0)): return affinity.translate(affinity.scale(affinity.rotate(g,rot,origin=o),*(s if isinstance(s,tuple) else (s,s)),origin=o),x,z)
def handcut(g,wob=.004,step=.03,seed=0):
    """the slight wander of scissors"""
    if wob<=0 or g.is_empty: return g
    rng=np.random.default_rng(seed); ph=rng.uniform(0,6.28,(2,5)); fr=rng.uniform(3,24,(2,5))
    def ring(c):
        L=LineString(c); n=max(10,int(L.length/step)); s=np.unique(np.concatenate([np.linspace(0,L.length,n,endpoint=False),np.cumsum([0]+[math.dist(a,b) for a,b in zip(c.coords[:-1],c.coords[1:])])[:-1]])); q=np.array([L.interpolate(t).coords[0] for t in s])
        dx=np.sin(q[:,1:2]*fr[0]+q[:,0:1]*fr[1]+ph[0]).mean(1); dz=np.sin(q[:,0:1]*fr[0]-q[:,1:2]*fr[1]+ph[1]).mean(1); return q+np.stack([dx,dz],1)*wob*1.8
    return unary_union([Polygon(ring(p.exterior),[ring(h) for h in p.interiors]).buffer(0) for p in polys(g)])
def polys(g): return [p for p in (g.geoms if hasattr(g,'geoms') else [g]) if p.geom_type=='Polygon' and p.area>1e-8]

# ================= native side =================
_so=os.path.join(HERE,'hanji.so')
if not os.path.exists(_so) or os.path.getmtime(_so)<os.path.getmtime(os.path.join(HERE,'hanji.cpp')): os.system(f'"{HERE}/build.sh" >/dev/null')
F=C.c_float; I=C.c_int; lib=C.CDLL(_so)
class CS(C.Structure): _fields_=[('o',F*3),('u',F*3),('v',F*3)]+[(k,F) for k in ('x0','z0','x1','z1')]+[(k,I) for k in ('alpha','color','ink','grain')]+[(k,F*3) for k in ('rgb','inkrgb','emi','ergb')]+[(k,F) for k in ('glowlo','trans','gscale','gox','goz','grot','gcon','gbump','bevel','warp','th','lm')]+[('flags',I),('seed',I),('gain',F),('pad',F),('front',F)]
class CL(C.Structure): _fields_=[('p',F*3),('n',F*3),('rgb',F*3),('r',F),('type',I),('cosp',F),('range',F),('amb',F)]
class CC(C.Structure): _fields_=[('pos',F*3),('right',F*3),('up',F*3),('fwd',F*3),('tx',F),('ty',F),('ap',F),('focus',F)]
class CG(C.Structure): _fields_=[('W',I),('H',I),('smin',I),('smax',I),('var',F),('ambf',F*3),('ambt',F*3),('ao',F),('aor',F),('fog',F*3),('fogk',F),('fog0',F),('bg',F*3),('frame',I),('clampv',F)]
lib.tex_new.argtypes=[C.c_void_p,I,I,I,I]; lib.hanji_render.argtypes=[C.c_void_p,I,C.c_void_p,I,C.c_void_p,C.c_void_p,C.c_void_p,I]; assert lib.sizeof_sheet()==C.sizeof(CS)
class Tex:
    """native texture; freed with the Python object"""
    def __init__(s,a,mips=True):
        a=np.ascontiguousarray(a if a.ndim==3 else a[...,None]); s.w,s.h,s.c=a.shape[1],a.shape[0],a.shape[2]; s.id=lib.tex_new(a.ctypes.data,s.w,s.h,s.c,int(mips))
    def __del__(s):
        try: lib.tex_free(s.id)
        except Exception: pass
def mask_tex(m): return Tex((np.clip(m,0,1)*65535).astype(np.uint16))
def color_tex(rgb): return Tex((np.sqrt(np.clip(rgb,0,1))*65535).astype(np.uint16))
@functools.lru_cache(None)
def grain(k):
    p=f'{CACHE}/grain{k}.npy'
    if not os.path.exists(p): from hanjitex import build; build(CACHE)
    return Tex(np.load(p))

# ================= sheets and nodes =================
def raster(g,ppu,ss=3):
    x0,z0,x1,z1=g.bounds; pad=5/ppu; x0-=pad;z0-=pad;x1+=pad;z1+=pad; w=max(4,int(round((x1-x0)*ppu)));h=max(4,int(round((z1-z0)*ppu))); im=Image.new('L',(w*ss,h*ss),0); d=ImageDraw.Draw(im); kx=w*ss/(x1-x0); kz=h*ss/(z1-z0)
    T=lambda c:[((x-x0)*kx,(z1-z)*kz) for x,z in c]
    for p in sorted(polys(g),key=lambda p:-p.area):
        if p.interiors:
            t=Image.new('L',im.size,0); e=ImageDraw.Draw(t); e.polygon(T(p.exterior.coords),fill=255)
            for q in p.interiors: e.polygon(T(q.coords),fill=0)
            im.paste(255,mask=t)
        else: d.polygon(T(p.exterior.coords),fill=255)
    return cv2.resize(np.asarray(im),(w,h),interpolation=cv2.INTER_AREA).astype(np.float32)/255,(x0,z0,x1,z1)
_shape={}
def shape_tex(g,ppu,round_=.012):
    k=(g.wkb,ppu,round_)
    if k not in _shape:
        a,b=raster(g,ppu); h=.65*gaussian_filter(a,max(.7,round_*ppu*.55))+.35*gaussian_filter(a,max(1.,round_*ppu*2.6)); gx=np.gradient(h,axis=1)*round_*ppu*1.5; gz=-np.gradient(h,axis=0)*round_*ppu*1.5
        _shape[k]=(Tex((np.clip(np.stack([a,.5-gx*.5,.5-gz*.5],-1),0,1)*65535).astype(np.uint16)),b)
    return _shape[k]
CAST,UNLIT,ADD,NOAO,NOFOG,NOSHADOW,PUPPET,SHARP=1,2,4,8,16,32,64,128
class Sheet:
    def __init__(s,g,color='#cccccc',d=0.,x=0.,z=0.,rot=0.,ppu=300,wob=.004,th=.012,grain=None,gscale=.42,gcon=.16,gbump=.55,bevel=.9,round=.012,trans=0.,emi=None,glow=1.,glowlo=.35,edge=None,lm=44,flags=CAST,ink=None,inkcolor='#17110f',tex=None,warp=.0,seed=None,step=.03,gain=1.,rect=None,yaw=0.,pitch=0.,name='',node=None,reach=None):
        s.seed=zlib.crc32(repr((name,color,d,x,z)).encode())%9973 if seed is None else seed; s.name=name; s.node=node; s.d,s.x,s.z,s.rot,s.yaw,s.pitch=d,x,z,rot,yaw,pitch; s.visible=True; s.sx=s.sz=1.
        if rect is not None: s.alpha,s.b=None,rect
        else: s.g=handcut(g,wob,step,s.seed); s.alpha,s.b=shape_tex(s.g,ppu,round)
        s.color=lin(color); s.trans,s.emi,s.glow,s.glowlo=trans,lin(emi) if emi else (0,0,0),glow if emi else 0.,glowlo; s.edge=lin(edge) if edge else mix(color,'#efe6d2',.42); s.grain=s.seed%3 if grain is None else grain
        s.gscale,s.gcon,s.gbump,s.bevel,s.th,s.lm,s.flags,s.warp,s.gain=gscale,gcon,gbump,bevel,th,lm,flags,warp,gain; s.ink,s.inkcolor,s.tex=ink,lin(inkcolor),tex; s.reach=(.22 if th<=.0065 else 0.) if reach is None else reach; s.front=0.; r=np.random.default_rng(s.seed); s.go=(r.random(),r.random(),r.uniform(0,6.28))
def _rot(x=0,z=0,d=0,rot=0,yaw=0,pitch=0,sx=1,sz=1):
    r,y,p=map(math.radians,(rot,yaw,pitch)); cr,sr,cy,sy,cp,sp=math.cos(r),math.sin(r),math.cos(y),math.sin(y),math.cos(p),math.sin(p)
    R=np.array([[cr,-sr,0],[sr,cr,0],[0,0,1.]]); P=np.array([[1,0,0],[0,cp,-sp],[0,sp,cp]]); Y=np.array([[cy,0,-sy],[0,1,0],[sy,0,cy]]); M=np.eye(4); M[:3,:3]=Y@P@R@np.diag([sx,sz,1]); M[:3,3]=(x,z,d); return M
class Node:
    """a joint: moves everything attached to it. Attributes can be set every frame."""
    def __init__(s,parent=None,x=0.,z=0.,d=0.,rot=0.,yaw=0.,pitch=0.,sx=1.,sz=1.,name=''):
        s.parent,s.x,s.z,s.d,s.rot,s.yaw,s.pitch,s.sx,s.sz,s.name=parent,x,z,d,rot,yaw,pitch,sx,sz,name; s.kids=[]; s.sheets=[]; s.lights=[]; s.visible=True
        if parent is not None: parent.kids.append(s)
    def node(s,**k): return Node(s,**k)
    def sheet(s,g,color='#cccccc',d=0.,**k): q=Sheet(g,color,d,node=s,**k); s.sheets.append(q); return q
    def light(s,l): s.lights.append(l); return l
    def walk(s,M=None):
        if not s.visible: return
        M=(np.eye(4) if M is None else M)@_rot(s.x,s.z,s.d,s.rot,s.yaw,s.pitch,s.sx,s.sz); yield s,M
        for k in s.kids: yield from k.walk(M)
class Light:
    """soft area light. facing: None = shines all round, or a direction (x,z,d)."""
    def __init__(s,x=0,z=0,d=1,power=1.,color='#ffffff',r=.3,facing=None,wide=.25,range=0.,wrap=0.,sun=False): s.x,s.z,s.d,s.power,s.color,s.r,s.facing,s.wide,s.range,s.wrap,s.sun=x,z,d,power,color,r,facing,wide,range,wrap,sun
def _w(v): return (v[0],-v[2],v[1])
class Stage(Node):
    def __init__(s):
        super().__init__(); s.cam=dict(x=0,z=1,d=8,tx=0,tz=1,td=0,fov=26,ap=.0,focus=None,roll=0); s.amb='#ffffff'; s.ambk=.12; s.top='#ffffff'; s.topk=.05; s.ao=.75; s.aor=.5; s.fog='#000000'; s.fogk=0.; s.fog0=0.; s.bg='#000000'; s.bgk=1.; s.clamp=12.
    def render(s,W=960,H=540,smin=6,smax=16,frame=0,var=.0006,threads=0):
        Q=[];LL=[];keep=[]
        for nd,M in s.walk():
            for q in nd.sheets:
                if not q.visible: continue
                K=M@_rot(q.x,q.z,q.d,q.rot,q.yaw,q.pitch,q.sx,q.sz); U,V,o=K[:3,0],K[:3,1],K[:3,3]; c=CS(); c.o[:]=_w(o);c.u[:]=_w(U);c.v[:]=_w(V); c.x0,c.z0,c.x1,c.z1=q.b; c.alpha=q.alpha.id if q.alpha else -1; c.color=q.tex.id if q.tex else -1; c.ink=q.ink.id if q.ink else -1; c.grain=grain(q.grain).id if q.grain>=0 else -1
                c.rgb[:]=q.color;c.inkrgb[:]=q.inkcolor;c.ergb[:]=q.edge;c.emi[:]=[e*q.glow for e in q.emi]; c.glowlo,c.trans,c.gscale,c.gcon,c.gbump,c.bevel,c.warp,c.th,c.lm,c.gain=q.glowlo,q.trans,q.gscale,q.gcon,q.gbump,q.bevel,q.warp,q.th,q.lm,q.gain; c.gox,c.goz,c.grot=q.go; c.flags,c.seed,c.pad,c.front=q.flags,q.seed,q.reach,q.front; Q.append(c); keep.append(q)
            for l in nd.lights:
                if l.power<=1e-5: continue
                c=CL(); p=M@np.array([l.x,l.z,l.d,1.]); 
                if l.sun: v=np.array(_w((l.x,l.z,l.d)),float); v/=np.linalg.norm(v); c.p[:]=v; c.type=1
                else: c.p[:]=_w(p[:3]); c.type=0
                if l.facing is not None: f=M[:3,:3]@np.array(l.facing,float); f/=np.linalg.norm(f); c.n[:]=_w(f)
                c.rgb[:]=[x*l.power for x in lin(l.color)]; c.r=l.r; c.cosp=l.wide; c.range=l.range; c.amb=l.wrap; LL.append(c)
        k=s.cam; pos=np.array(_w((k['x'],k['z'],k['d'])),float); tg=np.array(_w((k['tx'],k['tz'],k['td'])),float); f=tg-pos; dist=np.linalg.norm(f); f/=dist; r=np.cross(f,(0,0,1.)); r/=np.linalg.norm(r); u=np.cross(r,f); a=math.radians(k.get('roll',0)); r,u=r*math.cos(a)+u*math.sin(a),u*math.cos(a)-r*math.sin(a)
        c=CC(); c.pos[:]=pos;c.right[:]=r;c.up[:]=u;c.fwd[:]=f; c.tx=math.tan(math.radians(k['fov']/2)); c.ty=c.tx*H/W; c.ap=k.get('ap',0) or 0; c.focus=k.get('focus') or dist
        g=CG(); g.W,g.H,g.smin,g.smax,g.var=W,H,smin,smax,var; g.ambf[:]=[x*s.ambk for x in lin(s.amb)]; g.ambt[:]=[x*s.topk for x in lin(s.top)]; g.ao,g.aor=s.ao,s.aor; g.fog[:]=lin(s.fog); g.fogk,g.fog0=s.fogk,s.fog0; g.bg[:]=[x*s.bgk for x in lin(s.bg)]; g.frame=frame; g.clampv=s.clamp
        out=np.empty((H,W,3),np.float32); A=(CS*max(1,len(Q)))(*Q); B=(CL*max(1,len(LL)))(*LL); lib.hanji_render(A,len(Q),B,len(LL),C.byref(c),C.byref(g),out.ctypes.data,threads); return out
def look(st,x,z,d,tx=None,tz=None,td=0,**k): st.cam.update(x=x,z=z,d=d,tx=x if tx is None else tx,tz=z if tz is None else tz,td=td,**k)
