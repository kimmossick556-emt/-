"""props_kit.py - the machines of the prop box: textures computed from real structures (the path of the yarn, flakes of paint,
crumpled foil), a few more materials, a cloth press (props_cloth.cpp) and small helpers for seams, turned shapes and floor contact."""
import ctypes, hashlib, inspect, shapely, shapely.ops
import felt
from felt import *
from toys import Puppet, bead, seam, cross

# ================= textures (same channels as in felt.py: tone, height, mottling) =================
def _knit(face,n=16,m=20,a=1.35,h=.80,d=.15,r=.215,seed=3,ply=3,jit=.05):
    """height map of a knitted fabric drawn from the path of the yarn itself: n stitches wide, m rows high. face: the smooth side with V's, else the back with its ripples"""
    q=np.random.default_rng(seed); W=N/n; C=N/m; k=int(2*np.pi/.05); t=np.arange(k*n)*2*np.pi/k; P=[]; tone=np.zeros((N,N),np.float32)
    for j in range(m):
        jx,jy,jr=q.normal(0,jit,(3,n)); f=lambda v:np.interp(t/(2*np.pi),np.arange(n+1),np.append(v,v[0]))
        x=W/(2*np.pi)*(t+a*np.sin(2*t))+f(jx)*W*.6; y=j*C-C*h*np.cos(t)*(1+f(jy))+f(jy)*C*.4; z=d*W*np.cos(2*t); T=np.stack([np.gradient(x),np.gradient(y),np.gradient(z)],1); l=np.linalg.norm(T,axis=1); s=np.cumsum(l); T/=l[:,None]
        u=np.stack([-T[:,1],T[:,0],0*T[:,0]],1); u/=np.linalg.norm(u,axis=1)[:,None]+1e-9; v=np.cross(T,u); R=r*W*(1+f(jr)*.5); lum=q.normal(0,1)+f(q.normal(0,.6,n))
        for p in range(ply): w=2*np.pi*p/ply+2*np.pi*np.round(s[-1]/(W*.62))*s/s[-1]; o=.46*R; c=np.stack([x,y,z],1)+(o*np.cos(w))[:,None]*u+(o*np.sin(w))[:,None]*v; P.append(np.column_stack([c,R*.62,lum]))
    P=np.concatenate(P); g=-1 if face else 1; im=np.full(N*N,-9.,np.float32); ix,iy=np.floor(P[:,0]).astype(int),np.floor(P[:,1]).astype(int); fx,fy=P[:,0]-ix,P[:,1]-iy; R=int(P[:,3].max())+1; row=np.zeros(N*N,np.float32)
    for dy in range(-R,R+2):
        for dx in range(-R,R+2):
            e=P[:,3]**2-(dx-fx)**2-(dy-fy)**2; i=np.flatnonzero(e>0)
            if len(i): at=((iy[i]+dy)%N)*N+(ix[i]+dx)%N; z=(g*P[i,2]+np.sqrt(e[i])).astype(np.float32); np.maximum.at(im,at,z); b=im[at]==z; row[at[b]]=P[i[b],4]
    lo=(-d-r*.8)*W; h=felt._nm(np.maximum(im,lo).reshape(N,N)); row=cv2.GaussianBlur(row.reshape(N,N),(0,0),1.5); f=felt._fibres(q,2600,20,90,1,.25); f=cv2.GaussianBlur(f,(0,0),.7)
    return felt._nm(.95*h**.8+.10*row+.22*f+.05*felt._noise(q,1.)),felt._nm(h+.05*f),felt._nm(felt._noise(q,60)+.7*felt._noise(q,26))
def _paint():
    """tone = brush strokes and dirt, height = where the paint flakes first (angular flakes), mottling = fine scratches"""
    from scipy.spatial import cKDTree
    q=np.random.default_rng(31); big=felt._noise(q,34)+.7*felt._noise(q,13); K=9000; c=q.uniform(0,N,(K,2)); y,x=np.mgrid[0:N,0:N]; p=np.stack([x,y],-1).reshape(-1,2)+.5; w=np.stack([felt._noise(q,3.),felt._noise(q,3.)],-1).reshape(-1,2)*1.6
    i=cKDTree(c,boxsize=N).query((p+w)%N)[1]; i2=cKDTree(c[:900],boxsize=N).query((p+w)%N)[1]; val=big[c[:,1].astype(int)%N,c[:,0].astype(int)%N]+q.normal(0,.55,K); f=val[i]+.55*val[:900][i2]; f=cv2.GaussianBlur(f.reshape(N,N).astype(np.float32),(0,0),.8)
    r=q.standard_normal((N,N)).astype(np.float32); s=cv2.GaussianBlur(np.pad(r,((0,0),(200,200)),mode='wrap'),(0,0),sigmaX=60,sigmaY=1.1)[:,200:-200]; s=s/s.std(); L=felt._fibres(q,260,30,200,1,.03,.3)
    g=np.argsort(np.argsort(f.ravel())).reshape(N,N)/(N*N-1.)     # rank: a threshold t then means exactly "this share of the paint is gone"
    return felt._nm(s+.5*felt._noise(q,2.)+.9*felt._noise(q,40)),g.astype(np.float32),np.clip(cv2.GaussianBlur(L,(0,0),.6),0,1)
def _crumple():
    """crumpled foil or film: every small facet is a plane with its own tilt. height; tone = brightness of the facet"""
    from scipy.spatial import cKDTree
    q=np.random.default_rng(12); y,x=np.mgrid[0:N,0:N]; p=np.stack([x,y],-1).reshape(-1,2)+.5; h=np.zeros(N*N); t=np.zeros(N*N)
    for K,a in ((60,1.),(330,.5),(1500,.12)):
        c=q.uniform(0,N,(K,2)); s=N/math.sqrt(K); i=cKDTree(c,boxsize=N).query(p)[1]; d=(p-c[i]+N/2)%N-N/2; g=q.normal(0,1,(K,2)); h+=a*((d*g[i]).sum(1)/s+q.normal(0,.35,K)[i]); t+=a*q.normal(0,1,K)[i]
    h=cv2.GaussianBlur(h.reshape(N,N).astype(np.float32),(0,0),2.6); return felt._nm(t.reshape(N,N).astype(np.float32)),felt._nm(h),felt._nm(felt._noise(q,30))
TEX=dict(p_face=lambda:_knit(True,a=1.5,h=.72,d=.17,r=.225),p_back=lambda:_knit(False),p_paint=_paint,p_crumple=_crumple)
def ptex(name):
    """picture of a texture; computed once, then kept in build/tex like the others"""
    p=f'{CACHE}/tex/{name}.png'
    if name in TEX and not os.path.exists(p): t,h,m=TEX[name](); q=p+f'.{os.getpid()}.png'; cv2.imwrite(q,(np.clip(np.stack([m,h,t],-1),0,1)*65535).astype(np.uint16)); os.replace(q,p)
    return tex(name)

# ================= materials =================
class Nodes:
    """short hand for shader networks: every method returns a socket that can be fed into the next one"""
    def __init__(s,name): s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.n=s.t.nodes; s.b=s.n['Principled BSDF']
    def put(s,v,i):
        if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,i)
        elif hasattr(v,'__len__'): i.default_value=(*v,1.) if len(i.default_value)==4 else v
        else: i.default_value=v
    def node(s,kind,**k):
        q=s.n.new('ShaderNode'+kind)
        for a,v in k.items(): setattr(q,a,v)
        return q
    def math(s,op,a,b=None,c=None,clamp=False):
        q=s.node('Math',operation=op,use_clamp=clamp)
        for v,i in zip((a,b,c),q.inputs):
            if v is not None: s.put(v,i)
        return q.outputs[0]
    def lerp(s,f,a,b):
        q=s.node('Mix',data_type='RGBA'); s.put(f,q.inputs['Factor']); s.put(a,q.inputs[6]); s.put(b,q.inputs[7]); return q.outputs[2]
    def dim(s,c,f): q=s.node('VectorMath',operation='SCALE'); s.put(c,q.inputs[0]); s.put(f,q.inputs['Scale']); return q.outputs[0]
    def attr(s,name): return s.node('Attribute',attribute_name=name).outputs['Fac']
    def tex(s,name,scale=1.,uv=False,rot=(0,0,0),blend=.3,move=0.):
        """-> tone, height, mottling. move: another place of the texture"""
        tc=s.node('TexCoord'); mp=s.node('Mapping'); mp.inputs['Scale'].default_value=(scale,)*3 if not hasattr(scale,'__len__') else scale; mp.inputs['Rotation'].default_value=[math.radians(a) for a in rot]; mp.inputs['Location'].default_value=(move*.37,move*.61,move*.23); ti=s.node('TexImage',image=ptex(name)); s.t.links.new(tc.outputs['UV' if uv else 'Object'],mp.inputs[0]); s.t.links.new(mp.outputs[0],ti.inputs[0])
        if not uv: ti.projection='BOX'; ti.projection_blend=blend
        sp=s.node('SeparateColor'); s.t.links.new(ti.outputs[0],sp.inputs[0]); return sp.outputs[0],sp.outputs[1],sp.outputs[2]
    def bump(s,h,dist,strength=1.,normal=None):
        q=s.node('Bump'); q.inputs['Strength'].default_value=strength; q.inputs['Distance'].default_value=dist; s.put(h,q.inputs['Height'])
        if normal is not None: s.put(normal,q.inputs['Normal'])
        return q.outputs[0]
    def skin(s,**k):
        """inputs of the main surface, for example skin(Base_Color=socket, Roughness=.9)"""
        for a,v in k.items(): s.put(v,s.b.inputs[a.replace('_',' ')])
        return s.m
    def out(s,shader): s.t.links.new(shader,s.n['Material Output'].inputs[0]); return s.m
def once(f):
    """a material is made once per scene and shared. Its colour stands in the key as numbers: there the quick preview looks for it"""
    sig=inspect.signature(f)
    def g(*a,**k):
        b=sig.bind(*a,**k); b.apply_defaults(); c=b.arguments.get('color'); key=(f.__name__,)+((tuple(lin(c)),) if c is not None else ())+(repr(a),repr(sorted(k.items())))
        if key not in felt._M: felt._M[key]=f(*a,**k)
        return felt._M[key]
    g.__doc__=f.__doc__; g.__name__=f.__name__; return g
@once
def knitted(color,face=True,uv=True,stitch=.0045,tone=.75,rough=.95,sheen=.45,color2=None,relief=.85,trans=0.):
    """knitted yarn. face: smooth side with V's, False: the back (inside) with ripples. uv: the mesh has coordinates in tiles of 16 stitches x 20 rows; else the pattern is projected in object space, stitch = width of a stitch in metres. color2 is painted on by the vertex attribute 'paint'"""
    q=Nodes('knitted'); t,h,m=q.tex('p_face' if face else 'p_back',1. if uv else 1/(16*stitch),uv); c=q.node('RGB').outputs[0]; c.default_value=(*lin(color),1)
    if color2 is not None: c=q.lerp(q.attr('paint'),c,lin(color2))
    f=q.math('MULTIPLY_ADD',t,tone,1.08-tone*.62); f=q.math('MULTIPLY_ADD',m,.16,q.math('ADD',f,-.08)); d=q.dim(c,f); q.skin(Base_Color=d,Roughness=rough,Sheen_Weight=sheen,Sheen_Roughness=.45,Sheen_Tint=mix(color,'#ffffff',.4),Specular_IOR_Level=.1,Normal=q.bump(h,stitch*.42*relief))
    if trans: b=q.node('BsdfTranslucent'); q.put(d,b.inputs[0]); x=q.node('MixShader'); x.inputs[0].default_value=trans; q.t.links.new(q.b.outputs[0],x.inputs[1]); q.t.links.new(b.outputs[0],x.inputs[2]); return q.out(x.outputs[0])
    return q.m
@once
def painted(color,chip=.12,wear=.55,wood='#a07a50',under=None,scale=5.,grain=1.4,dirt=.25,rough=.62,rot=(0,0,0),seed=0):
    """old paint on wood. chip: share of the paint that is gone everywhere, wear: how much more on edges (vertex attribute 'wear', see worn()), under: colour of the first coat that shows around the flakes, seed: another place of the paint"""
    q=Nodes('painted'); t,f,s=q.tex('p_paint',scale,move=seed); g,gh,_=q.tex('wood',grain,rot=rot,blend=.12,move=seed); x=q.math('MULTIPLY_ADD',q.attr('wear'),wear,f); cut=lambda a:q.math('MULTIPLY',q.math('SUBTRACT',x,1-a),40.,clamp=True)
    bare=cut(chip); w=q.dim(lin(wood),q.math('MULTIPLY_ADD',g,.75,.55)); w=q.dim(w,q.math('MULTIPLY_ADD',q.attr('wear'),-.25,1.)); p=q.dim(lin(color),q.math('MULTIPLY_ADD',t,dirt,1.-dirt*.6)); p=q.dim(p,q.math('MULTIPLY_ADD',s,-.35,1.))
    if under: p=q.lerp(cut(chip+.045),p,q.dim(lin(under),q.math('MULTIPLY_ADD',t,.2,.85)))
    n=q.bump(q.math('MULTIPLY_ADD',gh,.35,q.math('MULTIPLY_ADD',bare,-1.,q.math('MULTIPLY',t,.25))),.0006); q.skin(Base_Color=q.lerp(bare,p,w),Roughness=q.math('MULTIPLY_ADD',bare,.9-rough,rough),Specular_IOR_Level=.3,Normal=n); return q.m
@once
def foil(color='#b9bcc0',scale=9.,rough=.36,crease=.0022):
    """kitchen foil, crumpled and smoothed again"""
    q=Nodes('foil'); t,h,_=q.tex('p_crumple',scale); return q.skin(Base_Color=q.dim(lin(color),q.math('MULTIPLY_ADD',t,.45,.7)),Metallic=1.,Roughness=rough,Normal=q.bump(h,crease*5/scale))
@once
def tin(color='#8e8f8c',rough=.42,dark=.5,scale=14.,metal=1.):
    """dull metal: springs, wire, caps, zips"""
    q=Nodes('tin'); t,h,m=q.tex('wool',scale); return q.skin(Base_Color=q.dim(lin(color),q.math('MULTIPLY_ADD',t,dark,1-dark*.6)),Metallic=metal,Roughness=q.math('MULTIPLY_ADD',m,.25,rough-.1),Normal=q.bump(h,.0002))
@once
def rubber(color,rough=.6,scale=9.,dirt=.22,sss=.12,dust=.25):
    """soft matt rubber or an old household plastic: dull, a little dusty, finely scratched"""
    q=Nodes('rubber'); t,_,s=q.tex('p_paint',scale); _,b,_=q.tex('wool',scale*1.7); d=q.dim(lin(color),q.math('MULTIPLY_ADD',t,dirt,1-dirt*.55)); d=q.dim(d,q.math('MULTIPLY_ADD',q.attr('wear'),-dust,1.)); return q.skin(Base_Color=d,Roughness=q.math('MULTIPLY_ADD',s,.2,rough),Specular_IOR_Level=.32,Subsurface_Weight=sss,Subsurface_Radius=(.006,.004,.002),Sheen_Weight=.12,Normal=q.bump(q.math('MULTIPLY_ADD',s,-.6,b),.00016))

# ================= the cloth press =================
_L=None
def _press():
    global _L
    if _L is None:
        so,src=CACHE+'/libpropscloth.so',HERE+'/props_cloth.cpp'
        if not os.path.exists(so) or os.path.getmtime(so)<os.path.getmtime(src): os.system(f'g++ -O3 -march=native -ffast-math -shared -fPIC {src} -o {so}.{os.getpid()} && mv {so}.{os.getpid()} {so}')
        _L=ctypes.CDLL(so)
    return _L
def weave(lu,lv,d1,d2,closed=True,pull=2e-7,push=2e-6,shear=2e-6,bend=4e-5,round_=None):
    """threads of a cloth, n points around and m along: (pairs, lengths, softness pulled, softness pushed). lu (k,m): lengths around, lv (n,m-1): along, d1,d2 (k,m-1): the diagonals; round_: softness around, if the knitting gives more in this direction"""
    k,n,m=len(lu),len(lv),lu.shape[1]; I=np.arange(n*m).reshape(n,m); E=[]; q=lambda a,b,l,s,c:E.append((a.ravel(),b.ravel(),l.ravel(),np.full(a.size,s),np.full(a.size,c))); i=np.arange(k); up=(i+1)%n; j=np.arange(k if closed else k-1)
    q(I[i],I[up],lu,round_ or pull,push); q(I[:,:-1],I[:,1:],lv,pull,push); q(I[i][:,:-1],I[up][:,1:],d1,shear,shear); q(I[i][:,1:],I[up][:,:-1],d2,shear,shear); q(I[j],I[(j+2)%n],lu[j]+lu[(j+1)%k],-1.,bend); q(I[:,:-2],I[:,2:],lv[:,:-1]+lv[:,1:],-1.,bend)
    a,b,l,s,c=(np.concatenate(x) for x in zip(*E)); return np.stack([a,b],1).astype(np.int32),l,s,c
def warp_weft(R,closed=True,**k):
    """threads of a cloth from its cutting pattern R (n around, m along, 3); see weave()"""
    i=np.arange(len(R) if closed else len(R)-1); A,B=R[i],R[(i+1)%len(R)]; D=lambda a,b:np.linalg.norm(a-b,axis=-1); return weave(D(A,B),D(R[:,1:],R[:,:-1]),D(A[:,:-1],B[:,1:]),D(A[:,1:],B[:,:-1]),closed,**k)
class Press:
    """the cloth P (n,m,3) under weight, friction and pins. planes: (normal, distance, friction); body: a shape of petforge.sdf it lies on (move it with .o, the corner of its grid);
    wire: (points (m,3), rest distance (m), softness (m)): a bent wire inside the tube, as animators use it; every ring is tied loosely to its point.
    .p the points and .w their inverse weights (0 = held fast) may be changed between two calls of run(seconds)"""
    def __init__(s,P,threads,fixed=None,planes=(),body=None,cell=.004,body_mu=.6,thick=.0034,rub=.3,dt=1/1500,g=(0,0,-9.81),damp=1.2,skip=2,closed=True,vmax=1.5,wire=None):
        n,m=P.shape[:2]; K=n*m; e,l,cs,cc=threads; p=np.asarray(P,float).reshape(-1,3).copy(); w=np.ones(K)
        if fixed is not None: w[np.asarray(fixed).ravel()]=0
        if wire is not None:
            q,r,f=(np.asarray(x,float) for x in wire); i,j=np.meshgrid(np.arange(n),np.arange(m),indexing='ij'); ok=(f[j]>=0).ravel(); k=np.stack([(i*m+j).ravel(),K+j.ravel()],1)[ok]; p=np.vstack([p,q]); w=np.append(w,np.zeros(m)); e=np.concatenate([e,k]); l=np.append(l,r[j].ravel()[ok]); cs=np.append(cs,f[j].ravel()[ok]*3); cc=np.append(cc,f[j].ravel()[ok])
        D=lambda a:np.array(a,np.float64,order='C'); s.n,s.m,s.K=n,m,K; s.p,s.w,s.l,s.cs,s.cc=(D(a) for a in (p,w,l,cs,cc)); s.e=np.array(e,np.int32,order='C'); s.pl=D([[*np.asarray(a,float)/np.linalg.norm(a),b,f] for a,b,f in planes]).reshape(-1,5); s.gi,s.gj=(np.array(a.ravel(),np.int32) for a in np.meshgrid(np.arange(n),np.arange(m),indexing='ij')); s.g=D(g); s.grid=None; s.shape_=np.zeros(3,np.int32); s.o=np.zeros(3); s.cell=cell; s.opt=(body_mu,n if closed else 0,skip,thick,rub,dt,damp,vmax); s.touch(body)
    def touch(s,body):
        """the body it lies on, None: nothing"""
        s.grid=None
        if body is not None: lo,hi=body.bounds(); lo=lo-.03; hi=hi+.03; k=np.ceil((hi-lo)/s.cell).astype(int)+1; ax=[lo[a]+np.arange(k[a])*s.cell for a in range(3)]; s.grid=body(np.stack(np.meshgrid(*ax,indexing='ij'),-1).reshape(-1,3)).astype(np.float32); s.shape_=k.astype(np.int32); s.o=np.array(lo,float)
    def run(s,time_):
        c=ctypes; f=c.c_double; D=lambda a:a.ctypes.data_as(c.POINTER(f)); I=lambda a:a.ctypes.data_as(c.POINTER(c.c_int)); mu,ni,skip,thick,rub,dt,damp,vmax=s.opt
        _press().cloth(len(s.p),s.K,D(s.p),D(s.w),len(s.l),I(s.e),D(s.l),D(s.cs),D(s.cc),len(s.pl),D(s.pl),s.grid.ctypes.data_as(c.POINTER(c.c_float)) if s.grid is not None else None,I(s.shape_),D(s.o),f(s.cell),f(mu),I(s.gi),I(s.gj),ni,skip,f(thick),f(rub),int(time_/dt),f(dt),D(s.g),f(damp),f(vmax)); return s.p[:s.K].reshape(s.n,s.m,3).copy()
def press(P,threads,time_=1.,**k):
    """let the cloth P (n,m,3) fall and fold for time_ seconds; options: see Press"""
    return Press(P,threads,**k).run(time_)
def baked(name,make,*key):
    """result of a longer calculation, kept in build/; make() -> dict of arrays. The key must hold every number that matters"""
    h=hashlib.sha1((repr(key)+open(HERE+'/props_cloth.cpp').read()).encode()).hexdigest()[:12]; p=f'{CACHE}/props_{name}_{h}.npz'
    if not os.path.exists(p): d=make(); q=p+f'.{os.getpid()}.npz'; np.savez_compressed(q,**d); os.replace(q,p)
    with np.load(p) as f: return {k:f[k] for k in f}

# ================= shapes =================
def refine(P,ku=2,kv=2,closed=True):
    """smooth finer grid through the points P (n,m,3)"""
    from scipy.interpolate import CubicSpline
    n,m=P.shape[:2]; Q=np.concatenate([P,P[:1]]) if closed else P; P=CubicSpline(np.arange(len(Q)),Q,bc_type='periodic' if closed else 'natural')(np.arange(0,n if closed else n-1+1e-9,1/ku)); return CubicSpline(np.arange(m),P,axis=1,bc_type='natural')(np.linspace(0,m-1,(m-1)*kv+1))
def grid_faces(n,m,closed=False,flip=False,o=0):
    """quads of an n x m grid of points; closed: the first index runs around"""
    i,j=np.meshgrid(np.arange(n if closed else n-1),np.arange(m-1),indexing='ij'); i,j=i.ravel(),j.ravel(); k=(i+1)%n; F=np.stack([i*m+j,k*m+j,k*m+j+1,i*m+j+1],1)+o; return F[:,::-1] if flip else F
def grid_normals(P,closed=True):
    a=np.roll(P,-1,0)-np.roll(P,1,0) if closed else np.gradient(P,axis=0); b=np.gradient(P,axis=1); N_=np.cross(a,b); return N_/(np.linalg.norm(N_,axis=-1,keepdims=True)+1e-12)
def sheet(name,P,material,parent=None,uv=None,closed=False,flip=False,attrs=None,**k):
    """mesh of a grid of points (n,m,3); uv (n,m,2). A closed grid gets a doubled first line so that the coordinates do not tear"""
    if closed: P=np.concatenate([P,P[:1]])
    n,m=P.shape[:2]; return mesh(name,P.reshape(-1,3),grid_faces(n,m,False,flip),material,parent,uv=None if uv is None else np.asarray(uv).reshape(-1,2),attrs={a:np.asarray(v).ravel() for a,v in (attrs or {}).items()},**k)
def turned(name,prof,material,parent=None,seg=48,loc=(0,0,0),rot=(0,0,0),attrs=None,axis='z'):
    """a shape from the lathe: prof = [(radius, height), ...] from bottom to top"""
    q=np.asarray(prof,float); a=np.arange(seg)*2*np.pi/seg; r,z=q[:,0],q[:,1]; P=np.stack([np.cos(a)[:,None]*r,np.sin(a)[:,None]*r,np.broadcast_to(z,(seg,len(z)))],-1).reshape(-1,3); P=P if axis=='z' else P[:,[2,0,1]] if axis=='x' else P[:,[1,2,0]]
    return mesh(name,P,grid_faces(seg,len(z),True),material,parent,loc=loc,rot=rot,attrs=attrs)
def round_profile(pts,r=.002,k=4):
    """rounds the corners of a lathe profile"""
    P=np.asarray(pts,float); out=[P[0]]
    for a,b,c in zip(P[:-2],P[1:-1],P[2:]):
        u,v=a-b,c-b; lu,lv=np.linalg.norm(u),np.linalg.norm(v); d=min(r,lu*.45,lv*.45); u,v=b+u/lu*d,b+v/lv*d; out+=[(1-t)**2*u+2*t*(1-t)*b+t*t*v for t in np.linspace(0,1,k)]
    return np.array(out+[P[-1]])
def set_attr(o,name,val):
    a=o.data.attributes.get(name) or o.data.attributes.new(name,'FLOAT','POINT'); a.data.foreach_set('value',np.asarray(val,np.float32)); return o
def worn(o,gain=1.,smooth=3,extra=None,floor=0.):
    """vertex attribute 'wear': 1 on edges and corners that hands and floors have rubbed. extra: function(points)->0..1 that adds more"""
    V,T,Nn=surface(o); E=np.unique(np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1),axis=0); n=len(V); c=np.bincount(E.ravel(),minlength=n)+1e-9; avg=lambda x:np.stack([(np.bincount(E[:,0],x[E[:,1],k],n)+np.bincount(E[:,1],x[E[:,0],k],n))/c for k in range(x.shape[1])],1)
    e=np.bincount(E.ravel(),np.repeat(np.linalg.norm(V[E[:,0]]-V[E[:,1]],axis=1),2),n)/c; k=-((avg(V)-V)*Nn).sum(1)/(e+1e-9)
    for _ in range(smooth): k=.5*k+.5*avg(k[:,None])[:,0]
    k=np.clip(k*5*gain,0,1)+floor
    if extra is not None: k=k+extra(V)
    return set_attr(o,'wear',np.clip(k,0,1))
def stitches(name,P,Nn,r,color,parent,size=.005,gap=.004,lift=.6,across=None,jit=.15,seed=0,ply=2):
    """a line of hand stitches along the points P lying on a surface with normals Nn. across: None = running stitch along the line, else length of whip stitches that go across it"""
    P=np.asarray(P,float); Nn=np.broadcast_to(np.asarray(Nn,float),P.shape); L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]); q=rng(name,seed); at=lambda s,A:np.array([np.interp(s,L,A[:,k]) for k in range(3)]); parts=[]; s=gap*.5; step=(size if across is None else 0)+gap
    while s+(size if across is None else 0)<L[-1]:
        a=s+q.normal(0,jit*gap*.5); l=size*(1+q.normal(0,jit)); n=at(a,Nn); n/=np.linalg.norm(n)+1e-9
        if across is None: p0,p1=at(a,P),at(a+l,P)
        else: t=at(min(a+1e-3,L[-1]),P)-at(max(a-1e-3,0),P); t/=np.linalg.norm(t)+1e-9; b=np.cross(n,t); w=across*(1+q.normal(0,jit))*.5; sl=across*.18*(1+q.normal(0,jit)); c=at(a,P); p0,p1=c-b*w-t*sl,c+b*w+t*sl
        u=(p1-p0); parts.append(thread(None,bez([p0-n*r*1.2,p0+u*.18+n*r*lift,p0+u*.5+n*r*(lift+.5),p1-u*.18+n*r*lift,p1-n*r*1.2],8),r,None,ply=ply,seg=5,n=max(6,int(np.linalg.norm(u)/(r*1.6))))); s+=step
    if not parts: return None
    V,F=join(parts); return mesh(name,V,F,mat('wool',color,scale=30.,bump=.3,tone=.3),parent)
def ends(name,at,dirs,L,r,material,parent,seed=0,curl=.5,ply=2,floor=None):
    """loose ends of yarn hanging from the points at; dirs: start directions; L: length"""
    q=rng(name,seed); parts=[]
    for p,d in zip(np.asarray(at,float),np.asarray(dirs,float)):
        l=L*q.uniform(.6,1.3); d=d/(np.linalg.norm(d)+1e-9); C=[p]; w=q.normal(size=3)*curl
        for k in range(7): d=d+w*.35+np.array([0,0,-.22]); d/=np.linalg.norm(d); w=w*.75+q.normal(size=3)*curl*.45; C.append(C[-1]+d*l/7)
        C=np.array(C)
        if floor is not None: C[:,2]=np.maximum(C[:,2],floor)
        parts.append(thread(None,bez(C,26),r,None,ply=ply,seg=5))
    V,F=join(parts); return mesh(name,V,F,material,parent)

# ================= points, lines that carry something: straps, arms =================
def unit(v): return v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
def points_of(o):
    """points (n,3) of a mesh or of a set of fibres, in its own coordinates"""
    a,k=(o.data.vertices,'co') if o.type=='MESH' else (o.data.position_data,'vector'); P=np.empty(len(a)*3,np.float32); a.foreach_get(k,P); return P.reshape(-1,3)
def set_points(o,P):
    a,k=(o.data.vertices,'co') if o.type=='MESH' else (o.data.position_data,'vector'); a.foreach_set(k,np.asarray(P,np.float32).ravel()); o.data.update() if o.type=='MESH' else o.data.update_tag(); return o
def along(P,n,*more):
    """n points at equal distances along a line of points; more: other things given per point, taken at the same places"""
    P=np.asarray(P,float); L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]); s=np.linspace(0,L[-1],n); f=lambda A:np.stack([np.interp(s,L,np.asarray(A,float)[:,k]) for k in range(3)],1); return (f(P),*map(f,more)) if more else f(P)
def length(P): return float(np.linalg.norm(np.diff(np.asarray(P,float),axis=0),axis=1).sum())
def ways(C,up):
    """directions along the line C: T along it, S to its side, U up. up: one vector at the start (from there it does not twist) or one for every point"""
    T=unit(np.gradient(C,axis=0)); u=np.asarray(up,float)
    if u.ndim==1:
        U=[]
        for t in T: u=u-t*(u@t); u=u/(np.linalg.norm(u)+1e-12); U.append(u)
        U=np.array(U)
    else: U=unit(u-T*(u*T).sum(1,keepdims=True))
    return T,np.cross(T,U),U
class Rail:
    """meshes and fibres bound to a line: they bend with it. base: the object in whose coordinates the lines are given, objs: what is bound (below base, in rest pose), C, up: the line at rest, see ways()"""
    def __init__(s,base,objs,C,up,n=400):
        from scipy.spatial import cKDTree
        bpy.context.view_layer.update(); inv=np.array(base.matrix_world.inverted()); s.n=n; s.C,s.up=s._line(C,up); T,S,U=ways(s.C,s.up); near=cKDTree(s.C); s.parts=[]
        for o in objs:
            M=inv@np.array(o.matrix_world); V=points_of(o)@M[:3,:3].T+M[:3,3]
            if o.type=='MESH': k=near.query(V)[1]
            else: m=o.data.curves[0].points_length; k=np.repeat(near.query(V[::m])[1],m)      # a hair stays stiff
            d=V-s.C[k]; s.parts.append((o,np.linalg.inv(M),k,*((d*x[k]).sum(1)[:,None] for x in (T,S,U))))
    def _line(s,C,up): return along(C,s.n,up) if np.ndim(up)==2 else (along(C,s.n),np.asarray(up,float))
    def bend(s,C,up=None):
        """lay everything along the new line C"""
        C,up=s._line(C,s.up if up is None else up); T,S,U=ways(C,up)
        for o,I,k,a,b,c in s.parts: set_points(o,(C[k]+T[k]*a+S[k]*b+U[k]*c)@I[:3,:3].T+I[:3,3])
        return s
class Skin:
    """fibres, seams and loose threads that ride on a moving grid of points (n,m,3) with normals: every one keeps its place beside the nearest point of the grid (all objects in the same coordinates)"""
    def __init__(s,P,Nn,objs):
        from scipy.spatial import cKDTree
        near=cKDTree(P.reshape(-1,3)); F=s._ways(P,Nn); s.parts=[]
        for o in objs: V=points_of(o); c=1 if o.type=='MESH' else o.data.curves[0].points_length; k=np.repeat(near.query(V[::c])[1],c); s.parts.append((o,k,np.einsum('nk,njk->nj',V-P.reshape(-1,3)[k],F[k])))
    def _ways(s,P,Nn): a=np.roll(P,-1,0)-np.roll(P,1,0); a=unit(a-Nn*(a*Nn).sum(-1,keepdims=True)); return np.stack([a,Nn,np.cross(a,Nn)],-2).reshape(-1,3,3)
    def move(s,P,Nn,size=None):
        """size: {beginning of a name: factor for every point of the grid (n,m)}: these things shrink toward the grid"""
        F=s._ways(P,Nn); Q=P.reshape(-1,3)
        for o,k,d in s.parts: z=next((f.ravel()[k,None] for a,f in (size or {}).items() if o.name.startswith(a)),1.); set_points(o,Q[k]+np.einsum('nj,njk->nk',d*z,F[k]))
def dot(p,n,r,h,seg=10):
    """(points, faces) of a small round knob with radius r and height h that sits at p on a surface with normal n"""
    a=np.arange(seg)*2*np.pi/seg; u=unit(np.cross(n,[0,0,1.] if abs(n[2])<.9 else [1.,0,0])); v=np.cross(n,u); V=[p+(u*math.cos(t)+v*math.sin(t))*r*x+n*h*y for x,y in ((1,-.3),(.94,.4),(.58,.86)) for t in a]+[p+n*h]; return np.array(V),[(k*seg+i,k*seg+(i+1)%seg,(k+1)*seg+(i+1)%seg,(k+1)*seg+i) for k in (0,1) for i in range(seg)]+[(2*seg+i,2*seg+(i+1)%seg,3*seg) for i in range(seg)]
def hang(P,L=None,pin=None,floor=None,near=None,lift=.005,stiff=.95,g=.0008,steps=170,rounds=10):
    """a strap or string of the length L between two fixed ends finds its place: P: start line (n,3), pin: (index, point) where a hand holds it, floor: height it lies on, near: as in tight(), a body it may not enter, lift: half its thickness, stiff: 0 string .. 1 bends hardly"""
    Q=along(P,len(P)); n=len(Q); l=(L or length(P))/(n-1); w=np.ones(n); w[[0,-1]]=0; old=Q.copy(); at=lambda k,j:(slice(k,n-j,2*j),slice(k+j,n,2*j))
    links=[(at(k,1),l,0) for k in (0,1)]+[(at(k,3),3*l*stiff,1) for k in range(6)]
    for i in range(steps):
        if pin is not None: w[pin[0]]=0; Q[pin[0]]+=(np.asarray(pin[1])-Q[pin[0]])*min(1.,(i+1)/(steps*.4)); old[pin[0]]=Q[pin[0]]
        v=(Q-old)*.93; old=Q.copy(); Q=Q+v*w[:,None]; Q[:,2]-=g*w
        for _ in range(rounds):
            for (a,b),d0,more in links:
                d=Q[b]-Q[a]; r=np.linalg.norm(d,axis=1)+1e-9; c=(r-d0)/r; c=np.minimum(c,0) if more else c; ws=w[a]+w[b]+1e-9; Q[a]+=d*(c*w[a]/ws)[:,None]; Q[b]-=d*(c*w[b]/ws)[:,None]
            if floor is not None: low=(Q[:,2]<floor+lift)&(w>0); Q[low,2]=floor+lift; old[low,:2]=Q[low,:2]
        if near is not None: d,m=near(Q); Q+=m*(np.maximum(lift-d,0)*(w>0))[:,None]
    return Q
def tight(C,near,lift,steps=160,hold=.05):
    """pulls the line C tight round a body. near(P)->(distance to the body, normal), lift: distance that is kept, hold: how much it stays where it was"""
    G=C.copy()
    for _ in range(steps):
        C=C.copy(); C[1:-1]+=.5*((C[2:]+C[:-2])/2-C[1:-1])+hold*(G[1:-1]-C[1:-1]); d,n=near(C); k=np.maximum(lift-d,0); k[[0,-1]]=0; C+=n*k[:,None]
    return C
def nearest_on(objs,base):
    """near() for tight(): distance and normal to the meshes objs, in the coordinates of base"""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update(); inv=base.matrix_world.inverted(); trees=[]
    for o in objs: M=np.array(inv@o.matrix_world); V=points_of(o)@M[:3,:3].T+M[:3,3]; trees.append(BVHTree.FromPolygons(V.tolist(),[tuple(f.vertices) for f in o.data.polygons]))
    def near(P):
        D,N_=[],[]
        for p in P: h=min((t.find_nearest(Vector(p)) for t in trees),key=lambda h:h[3]); D.append((Vector(p)-h[0]).dot(h[1])); N_.append(h[1])
        return np.array(D),np.array(N_)
    return near
def topple(P,c,R):
    """a stiff body with the corner points P and the centre of weight c lies on the floor in the attitude R (3x3): it tips over its lowest corners until it lies still. returns the new R"""
    high=lambda R:(R@c)[2]-(P@R.T)[:,2].min(); step=2.; h=high(R)
    while step>.02:
        Q=P@R.T; m=(R@c)[:2]; foot=shapely.MultiPoint(Q[Q[:,2]<Q[:,2].min()+.08*math.radians(step)+1e-5][:,:2]).convex_hull; p=shapely.ops.nearest_points(foot,shapely.Point(m))[0]; t=m-[p.x,p.y]; d=np.linalg.norm(t)
        if d<1e-4: step/=2; continue
        R2=np.array(Matrix.Rotation(math.radians(step),3,Vector((-t[1]/d,t[0]/d,0))))@R; h2=high(R2)
        if h2<h-1e-9: R,h=R2,h2
        else: step/=2
    return R

# ================= puppets that stand on a floor =================
class Prop(Puppet):
    """a Puppet with extra functions; attributes and functions are added by its maker"""
    def points(s):
        """all vertices of the meshes, in the coordinates of the root in rest pose"""
        bpy.context.view_layer.update(); inv=s.root.matrix_world.inverted(); out=[]
        def go(o):
            if o.type=='MESH' and len(o.data.vertices): M=np.array(inv@o.matrix_world); out.append(points_of(o)@M[:3,:3].T+M[:3,3])
            for c in o.children: go(c)
        go(s.root); return np.vstack(out)
def flat(P,grid=0.):
    """a flat shape with the outline P (n,2) as triangles: (points, triangles), counter-clockwise, the outline first. grid: distance of extra points inside, for shapes that have to bend"""
    P=np.asarray(P,float); P=P if np.sum(P[:,0]*np.roll(P[:,1],-1)-np.roll(P[:,0],-1)*P[:,1])>0 else P[::-1]
    if grid:
        from scipy.spatial import Delaunay
        S=shapely.Polygon(P); x0,y0,x1,y1=S.bounds; q=np.stack(np.meshgrid(np.arange(x0,x1,grid),np.arange(y0,y1,grid)),-1).reshape(-1,2); A=np.concatenate([P,q[shapely.contains_xy(S.buffer(-grid*.7),q[:,0],q[:,1])]]); T=Delaunay(A).simplices; m=A[T].mean(1); T=T[shapely.contains_xy(S,m[:,0],m[:,1])]
    else:
        from mapbox_earcut import triangulate_float64 as ear
        A=P; T=ear(P,np.array([len(P)])).reshape(-1,3).astype(int)
    a,b=A[T[:,1]]-A[T[:,0]],A[T[:,2]]-A[T[:,0]]; return A,[tuple(t) for t in np.where((a[:,0]*b[:,1]-a[:,1]*b[:,0]>0)[:,None],T,T[:,::-1])]
def hull(P):
    """corner points of the convex hull (they are all that can touch the floor)"""
    from scipy.spatial import ConvexHull
    P=np.asarray(P,float); return P[ConvexHull(P,qhull_options='QJ').vertices]
@once
def film(gain=.12,base=.006,rough=.19,haze=.05,scale=5.,crease=.0007,tint='#f3f7f4',shade=.88,bend=1.,glint=.30):
    """clear plastic film that has been folded and used: transparent, with broken highlights and a little dust. gain, base: how much it mirrors at a flat angle and from the front (low values: fewer speckles from mirrored floors), haze: how milky it is, shade: how much light passes to the floor, bend: above 1 (1.05 .. 1.35) things behind it are seen distorted, glint: single facets that flash when they meet the lamp; they come and go while the bag turns"""
    q=Nodes('film'); t,h,m=q.tex('p_crumple',scale,uv=True); a,f,s=q.tex('p_paint',3.,uv=True); n=q.bump(h,crease*5/scale); put=lambda x,i:q.t.links.new(x.outputs[0],i)
    g=q.node('BsdfGlossy'); g.inputs['Color'].default_value=(1,1,1,1); g.inputs['Roughness'].default_value=rough; q.put(n,g.inputs['Normal']); p=q.node('BsdfRefraction' if bend>1 else 'BsdfTransparent'); p.inputs[0].default_value=(*lin(tint),1)
    if bend>1: p.inputs['Roughness'].default_value=0.; p.inputs['IOR'].default_value=bend; q.put(n,p.inputs['Normal'])
    d=q.node('BsdfDiffuse'); d.inputs[0].default_value=(.9,.92,.9,1); u=q.node('BsdfTranslucent'); u.inputs[0].default_value=(.9,.92,.9,1); w=q.node('MixShader'); w.inputs[0].default_value=.5; put(d,w.inputs[1]); put(u,w.inputs[2])
    r=q.node('LayerWeight'); r.inputs['Blend'].default_value=.18; q.put(n,r.inputs['Normal']); x=q.node('MixShader'); q.put(q.math('MULTIPLY',q.math('MULTIPLY_ADD',s,1.6,q.math('MULTIPLY_ADD',a,.5,.7)),haze),x.inputs[0]); put(p,x.inputs[1]); put(w,x.inputs[2])
    y=q.node('MixShader'); q.put(q.math('MULTIPLY_ADD',q.math('MULTIPLY',q.math('MULTIPLY_ADD',t,8.,-5.1,clamp=True),q.math('MULTIPLY_ADD',s,3.,-.6,clamp=True)),glint,q.math('MULTIPLY_ADD',r.outputs['Fresnel'],gain,base),clamp=True),y.inputs[0]); put(x,y.inputs[1]); put(g,y.inputs[2])
    c=q.node('BsdfTransparent'); c.inputs[0].default_value=(shade,)*3+(1,); z=q.node('MixShader'); q.t.links.new(q.node('LightPath').outputs['Is Shadow Ray'],z.inputs[0]); put(y,z.inputs[1]); put(c,z.inputs[2]); return q.out(z.outputs[0])
def picture(name,channel=1):
    """one of the texture pictures as an array 0..1 (0 mottling, 1 height, 2 tone)"""
    ptex(name); return cv2.imread(f'{CACHE}/tex/{name}.png',cv2.IMREAD_UNCHANGED)[...,channel].astype(np.float32)/65535
def sample(im,u,v):
    """smooth lookup in a tileable picture at u,v (in tiles)"""
    from scipy.ndimage import map_coordinates as mc
    return mc(im,[np.mod(np.asarray(v,float)*N,N),np.mod(np.asarray(u,float)*N,N)],order=1,mode='grid-wrap')
def on(shape,p,out=0.):
    """nearest place on the surface of a petforge.sdf shape: (point lifted by out along the normal, normal)"""
    q=shape.project(np.atleast_2d(np.asarray(p,float)),iterations=12); n=shape.normal(q); r=q+n*np.asarray(out)[...,None] if np.ndim(out) else q+n*out; return (r[0],n[0]) if np.ndim(p)==1 else (r,n)
def lay(n,up='Y',axis='Z'): e=Vector(n).to_track_quat(axis,up).to_euler(); return tuple(math.degrees(a) for a in e)      # angles that turn the local axis to n
def ripple(o,amp,size,seed=0,normal=True):
    """uneven surface of handmade things: moves the points of a mesh by a smooth random field. amp and size in metres"""
    V,T,Nn=surface(o); q=np.random.default_rng(seed); K=q.normal(size=(9,3))/size*2.2; ph=q.uniform(0,6.28,(9,3)); f=np.stack([np.sin(V@K[3*k:3*k+3].T+ph[3*k:3*k+3,0]).sum(1)/2 for k in range(3)],1); return set_points(o,V+(Nn*f[:,:1] if normal else f)*amp)
def rolling(P):
    """a stiff body that tips over on the floor z=0. P: points (sideways h, height z) of its outline at rest. -> f(angle in degrees): (dh, dz) to add to the turned body so that it rolls on its corners without slipping or sinking; angle > 0: the top goes toward +h"""
    H=hull(P); c=H.mean(0); a=np.arctan2(H[:,1]-c[1],H[:,0]-c[0]); H=H[np.argsort(a)]
    def f(deg):
        s=1 if deg>=0 else -1; Q=H*[s,1]; Q=Q if s>0 else Q[::-1]; t=math.radians(abs(deg)); n=len(Q); z=lambda q,t:-q[0]*math.sin(t)+q[1]*math.cos(t); lo=Q[:,1].min(); k=max((i for i in range(n) if Q[i,1]<lo+1e-5),key=lambda i:Q[i,0]); X=Q[k,0]
        for _ in range(n):       # go on to the next corner as soon as it is lower than the present one
            i=(k+1)%n
            if z(Q[i],t)>=z(Q[k],t)-1e-9: break
            X+=np.linalg.norm(Q[i]-Q[k]); k=i
        h=Q[k,0]*math.cos(t)+Q[k,1]*math.sin(t); return s*(X-h),-z(Q[k],t)
    return f
class Toy(Prop):
    """a spectator of the gallery. look(turn,up,tilt) in degrees: turn>0 to its left hand side (+X), up>0 looks up, tilt>0 the head leans to its left. look_at(point): the same toward a point of the world"""
    eyes=(0,0,.15); limits=(75,45)
    def look(s,turn=0.,up=0.,tilt=0.): raise NotImplementedError
    def fallen(s,x=0.,y=0.,z=0.,floor=0.):
        """a dead thing on the floor: thrown down, turned by the angles x,y,z (degrees), it tips over until it lies still. Changes rotation and height of the root; pose it before (limp arms ...). floor: height of the ground in the coordinates of its parent"""
        from scipy.spatial import ConvexHull
        P=s.points(); h=ConvexHull(P,qhull_options='QJ'); a,b,c=(P[h.simplices[:,k]] for k in range(3)); o=P[h.vertices].mean(0); v=np.abs(np.einsum('ij,ij->i',a-o,np.cross(b-o,c-o))); com=((a+b+c+o)/4*v[:,None]).sum(0)/v.sum(); P=P[h.vertices]
        R=topple(P,com,np.array(Euler([math.radians(v) for v in (x,y,z)],'XYZ').to_matrix())); s.root.rotation_euler=Matrix(R.tolist()).to_euler(); s.root.location.z=floor-(P@R.T)[:,2].min()*s.root.scale[0]; return s
    def look_at(s,point,k=1.,tilt=0.):
        """k: 0..1 how far it turns toward the point"""
        bpy.context.view_layer.update(); q=s.root.matrix_world.inverted()@Vector(point)-Vector(s.eyes); a,b=s.limits; t=max(-a,min(a,math.degrees(math.atan2(q.x,-q.y)))); u=max(-b,min(b,math.degrees(math.atan2(q.z,math.hypot(q.x,q.y))))); return s.look(t*k,u*k,tilt)
def board(name,w,h,t,material,parent=None,loc=(0,0,0),rot=(0,0,0),corner=.003,edge=.0007):
    """a thin flat board or cover, w x h in x,y, thickness t in z, with rounded corners and softened edges; the middle of its volume is at loc"""
    a=np.linspace(0,np.pi/2,6); Q=lambda r,d:np.concatenate([np.stack([sx*(w/2-corner)+(r-d)*np.cos(b),sy*(h/2-corner)+(r-d)*np.sin(b)],1) for sx,sy,b in ((1,1,a),(-1,1,a+np.pi/2),(-1,-1,a+np.pi),(1,-1,a+1.5*np.pi))]); L=[(edge,-t/2),(edge*.3,-t/2+edge*.3),(0,-t/2+edge),(0,t/2-edge),(edge*.3,t/2-edge*.3),(edge,t/2)]; V=[];n=24
    for d,z in L: p=Q(corner,d); V.append(np.c_[p,np.full(n,z)])
    F=[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(len(L)-1) for i in range(n)]; V+=[V[0],V[-1]]; m=len(L); F+=[tuple(m*n+i for i in range(n))[::-1],tuple((m+1)*n+i for i in range(n))]; return mesh(name,np.concatenate(V),F,material,parent,loc=loc,rot=rot)
