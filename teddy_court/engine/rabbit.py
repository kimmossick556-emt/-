"""rabbit.py - the witness: an old rabbit sewn from thin washed-out cotton, with very long ears that let the light through."""
from toys import *
import felt,functools
__all__=['rabbit','cap','Rabbit']
GREY,FADE,DIRT,PINK,NOSE,YARN,DARK='#a3a2a7','#c7c6ca','#7b7678','#a99694','#a07c7e','#e6e2d8','#55514f'

# ================= cloth, threads, stitches =================
class Soft(sdf.SDF):
    """a stuffed shape with dents and lumps. f(points) -> metres outward (a few millimetres at most)"""
    def __init__(s,base,f,pad=.004): s.b,s.f,s.pad=base,f,pad
    def distance(s,p): return s.b.distance(p)-s.f(p)
    def bounds(s): lo,hi=s.b.bounds(); return lo-s.pad,hi+s.pad
def lumps(seed,wave,amp,n=6):
    """uneven stuffing: smooth bumps about `wave` metres apart"""
    q=rng('lumps',seed); d=q.normal(size=(n,3)); d/=np.linalg.norm(d,axis=1)[:,None]; d*=2*np.pi/(wave*q.uniform(.7,1.5,(n,1))); f=q.uniform(0,6.283,n)
    return lambda P:amp*np.sin(P@d.T+f).sum(1)/math.sqrt(n/2)
def hit(node,o,d):
    """rays from o along d (they may start inside) -> points on the surface, normals"""
    o,d=np.broadcast_arrays(np.atleast_2d(np.asarray(o,float)),np.atleast_2d(np.asarray(d,float))); P,_=node.raycast(o,d,max_distance=.4); return P,node.normal(P)
def yarns(C,r,N=None,ply=2,turn=2.2,seg=5,taper=.55):
    """many short threads at once. C: (threads, points, 3), N: a direction across each thread, turn: twists per centimetre -> vertices, faces"""
    C=np.asarray(C,float); S,K,_=C.shape; T=np.gradient(C,axis=1); T/=np.linalg.norm(T,axis=2,keepdims=True)+1e-12
    N=np.broadcast_to(np.array([.31,.52,.79]) if N is None else np.asarray(N,float).reshape(-1,1,3),C.shape); X=N-T*(N*T).sum(2,keepdims=True)
    X/=np.linalg.norm(X,axis=2,keepdims=True)+1e-12; Y=np.cross(T,X)
    L=np.concatenate([np.zeros((S,1)),np.cumsum(np.linalg.norm(np.diff(C,axis=1),axis=2),1)],1); a=np.arange(seg)*2*np.pi/seg
    e=1-taper*(np.abs(np.linspace(-1,1,K))**8); r=np.broadcast_to(np.asarray(r,float).reshape(-1,1),(S,1)); V=[]
    for k in range(ply):
        w=L*100*turn*2*np.pi+2*np.pi*k/ply+np.arange(S)[:,None]*1.7; o=r[...,None]*(.5 if ply>1 else 0); D=C+(X*np.cos(w)[...,None]+Y*np.sin(w)[...,None])*o
        R=(r*(.62 if ply>1 else 1.)*e)[:,:,None,None]; V.append(D[:,:,None]+R*(X[:,:,None]*np.cos(a)[None,None,:,None]+Y[:,:,None]*np.sin(a)[None,None,:,None]))
    V=np.stack(V,1).reshape(-1,3); i=np.arange(K-1)[:,None]*seg+np.arange(seg)[None]; j=np.arange(K-1)[:,None]*seg+(np.arange(seg)[None]+1)%seg
    q=np.stack([i,j,j+seg,i+seg],-1).reshape(-1,4); return V,(q[None]+np.arange(S*ply)[:,None,None]*K*seg).reshape(-1,4)
def along(P,N,step,l,slant=0.,bow=.0006,sink=.0005,seed=0,jit=.18,skip=(),on=None):
    """hand stitches along a line P with surface normals N: every `step` metres one stitch of length l, slant = degrees across the line, on = shape
    whose surface they follow -> curves (stitches, 7, 3), normals"""
    q=rng('st',seed); s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]); n=max(1,int(s[-1]/step)); c=(np.arange(n)+.5)*s[-1]/n
    keep=np.array([i for i in range(n) if i not in skip],int); c=(c+q.normal(0,step*jit*.4,n))[keep]; f=lambda A,x:np.stack([np.interp(x,s,A[:,k]) for k in range(3)],1)
    p=f(P,c); m=f(N,c); m/=np.linalg.norm(m,axis=1)[:,None]; t=f(P,np.minimum(c+.0006,s[-1]))-f(P,np.maximum(c-.0006,0)); t/=np.linalg.norm(t,axis=1)[:,None]+1e-12
    b=np.cross(m,t)
    a=np.radians(slant+q.normal(0,60*jit,len(c)))[:,None]; d=t*np.cos(a)+b*np.sin(a); L=(l*q.uniform(1-jit,1+jit,len(c)))[:,None,None]
    u=np.linspace(-.5,.5,7)[None,:,None]; C=p[:,None]+d[:,None]*u*L
    if on is not None: C=on.project(C.reshape(-1,3),6,max_step=.002).reshape(C.shape)
    return C+m[:,None]*(bow*(1-(2*u)**2)-sink*(np.abs(2*u)**3)),m
def picture(name,make,kind='Non-Color'):
    """a picture painted by make() once and then kept in the cache"""
    if name not in felt._T:
        p=f'{CACHE}/tex/{name}.png'
        if not os.path.exists(p): t=p+f'.{os.getpid()}.png'; cv2.imwrite(t,make()); os.replace(t,p)
        im=bpy.data.images.load(p); im.colorspace_settings.name=kind; felt._T[name]=im
    return felt._T[name]
def _crumple():
    """soft creases of cloth that was washed a hundred times (tileable height picture)"""
    r=rng('crumple'); n=felt._noise; line=lambda s,k:np.exp(-(n(r,s)/k)**2); m=lambda s:np.clip(n(r,s)*.6+.35,0,1)
    h=.55*line(30,.13)*m(40)+.40*line(16,.16)*m(34)+.25*line(8,.2)*m(28)+.22*n(r,14)+.10*n(r,5)
    return (felt._nm(cv2.GaussianBlur(h,(0,0),1.6))*65535).astype(np.uint16)
def cotton(color,fade=FADE,dirt=DIRT,scale=31.,crumple=.0011,key=''):
    """thin washed cotton: weave, creases, faded where hands have rubbed it (attribute paint), dull in the folds (attribute blush)"""
    m=mat('cloth',color,scale=scale,bump=.42,tone=.15,mottle=.18,rough=.92,sheen=.25,color2=fade,blush=.6,blushc=dirt,key='cotton'+key); T=m.node_tree; n=T.nodes; l=T.links
    if 'creases' not in n:
        g=next(x for x in n if x.type=='BUMP'); tc=next(x for x in n if x.type=='TEX_COORD'); mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(6.2,)*3
        mp.inputs['Rotation'].default_value=(.4,.7,.3); ti=n.new('ShaderNodeTexImage'); ti.name='creases'; ti.image=picture('rabbit_crumple',_crumple)
        ti.projection='BOX'; ti.projection_blend=.4; q=n.new('ShaderNodeBump'); q.inputs['Strength'].default_value=1.; q.inputs['Distance'].default_value=crumple
        l.new(tc.outputs['Object'],mp.inputs[0]); l.new(mp.outputs[0],ti.inputs[0]); l.new(ti.outputs[0],q.inputs['Height']); l.new(q.outputs[0],g.inputs['Normal'])
    return m
def yarn(color): return mat('wool',color,scale=30.,bump=.3,tone=.3)
def pillow(name,P,A,B,material,parent,n=30,rings=40,pleat=0.,seed=0,attrs=None,tip=(.009,.009)):
    """a limb sewn from cloth: rings along the line P with half widths A (along local x) and B (along local y); both ends are rounded over the
    lengths `tip` (metres) and gathered in pleats"""
    P=np.asarray(P,float); u=np.linspace(0,1,len(P)); t=.5-.5*np.cos(np.linspace(0,np.pi,rings)); t=t*.6+np.linspace(0,1,rings)*.4; f=lambda V:np.interp(t,u,V)
    C=bez(P,rings*2) if len(P)>2 else np.stack([f(P[:,k]) for k in range(3)],1); i=t*(len(C)-1)
    C=np.stack([np.interp(i,np.arange(len(C)),C[:,k]) for k in range(3)],1) if len(P)>2 else C
    sm=lambda V:np.interp(t,np.linspace(0,1,200),cv2.GaussianBlur(np.interp(np.linspace(0,1,200),u,V).reshape(1,-1).astype(np.float64),(0,0),6,
            borderType=cv2.BORDER_REPLICATE).ravel())
    a,b=sm(A),sm(B); L=np.linalg.norm(np.diff(C,axis=0),axis=1).sum()
    r=np.sqrt(np.clip(1-np.clip(1-t*L/tip[0],0,1)**2,.0004,1)*np.clip(1-np.clip((t-1)*L/tip[1]+1,0,1)**2,.0004,1)); a,b=a*r,b*r; T=np.gradient(C,axis=0)
    T/=np.linalg.norm(T,axis=1)[:,None]; X=np.array([1.,0,0])-T*T[:,:1]; X/=np.linalg.norm(X,axis=1)[:,None]; Y=np.cross(T,X); w=np.arange(n)*2*np.pi/n
    q=rng('pil',seed); ph=q.uniform(0,6.283,4)
    e=np.exp(-((t*L-.010)/.008)**2)+np.exp(-(((1-t)*L-.010)/.008)**2)*(tip[1]<.012)
    k=1+pleat*e[:,None]*(np.cos(9*w+ph[0])+.6*np.cos(14*w+ph[1]))[None]+.035*np.sin(2*w+ph[2]+t[:,None]*9)*np.sin(t*np.pi)[:,None]
    V=C[:,None]+k[...,None]*(X[:,None]*(a[:,None]*np.cos(w))[...,None]+Y[:,None]*(b[:,None]*np.sin(w))[...,None])
    V=np.vstack([V.reshape(-1,3),C[0]-T[0]*b[0]*.5,C[-1]+T[-1]*b[-1]*.35]); m=len(V)
    F=[(i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k) for i in range(rings-1) for k in range(n)]+[(m-2,(k+1)%n,k) for k in range(n)]+[(m-1,(rings-1)*n+k,
            (rings-1)*n+(k+1)%n) for k in range(n)]
    o=mesh(name,V,F,material,parent,attrs={k:f(V) for k,f in (attrs or {}).items()}); o['rings']=(rings,n); side=lambda s:(C+s*X*a[:,None],s*X)
    return o,dict(C=C,X=X,Y=Y,a=a,b=b,side=side,V=V)

# ================= the ears: a painted cloth that lets the light through =================
EL,EW,EH=.300,.072,.302      # length of an ear; width and height of its cloth picture in metres
EN,EM=7,35                   # joints per ear, links of the falling strip
def edge(s,side,k):
    """half width of an ear at the distance s from the root, cut by hand: the two edges (k=0,1) differ a little"""
    s=np.asarray(s,float); t=np.clip(s/.2,0,1); w=.0125+.0145*np.sin(t*np.pi/2)**1.6; q=np.clip((s-.2)/(EL-.2),0,1); w=w*(1-q**2.4)**.62; q=rng('edge',side,k)
    return w*(1+.020*np.sin(s*62+q.uniform(0,6))+.010*np.sin(s*141+q.uniform(0,6)))
def _paint_ear(side):
    """the cloth of one ear as two pictures: the colour of the light that comes through, and tone/weave/creases for the light from the front"""
    H,W=4096,1024; r=rng('ear',side); px=EW/W; B=lambda a,sx,sy:cv2.GaussianBlur(a.astype(np.float32),(0,0),sigmaX=sx,sigmaY=sy)
    n=lambda sx,sy:(lambda a:(a-a.mean())/a.std())(cv2.resize(B(r.standard_normal((H//2,W//2)),sx/2,sy/2),(W,H)))
    y,x=np.mgrid[0:H,0:W].astype(np.float32); s=(1-(y+.5)/H)*EH; X=((x+.5)/W-.5)*EW; s1=s[:,0]; M=(X>-edge(s1,side,0)[:,None])&(X<edge(s1,side,1)[:,None])&(s<EL)
    d=cv2.distanceTransform(np.pad(M,((0,1),(0,0)),mode='edge').astype(np.uint8),cv2.DIST_L2,5)[:H]*px
    def weave(p1,p2,ang,seed,gap=.40):
        q=rng('weave',side,seed); a=math.radians(ang); u=x*math.cos(a)+y*math.sin(a)+1.5*n(9,160); v=y*math.cos(a)-x*math.sin(a)+1.5*n(160,9)
        i,j=np.floor(u/p1).astype(int),np.floor(v/p2).astype(int); f,g=u/p1-i-.5,v/p2-j-.5; m=lambda k:q.lognormal(0,.16,997)[k%997]
        ta,tb=m(i)*(1+.22*n(2.5,70)),m(j)*(1+.22*n(70,2.5)); t=lambda f,w:np.sqrt(np.clip(1-(f/(gap*np.clip(w,.6,1.25)))**2,0,1))*w
        return t(f,ta),t(g,tb),((i+j)%2).astype(np.float32)
    A1,C1,over=weave(7.1,7.9,.6,1); A2,C2,_=weave(6.6,7.2,-3.4,2); A3,C3,_=weave(6.9,7.6,8.,3); thin=np.exp(-(((s-.222)/.036)**2+((X+.004)/.018)**2))
    hole=np.clip((.0046+.0009*n(16,16)-np.hypot(X+.005,(s-.226)*.9))/.0006,0,1)*(side>0)
    # two layers, the turned-in edge, the fold
    D=(.47*A1+.50*C1+.38*A2+.40*C2)*(1-.40*thin)*(1-.80*hole); al=np.clip((.0056+.0006*n(6,30)+.0005*n(3,8)-d)/.00012,0,1)
    D+=al*(.62*A3+.66*C3+.10)+np.clip((.0013-d)/.0002,0,1)*.9
    Tm=np.zeros((H,W),np.float32); e=cv2.GaussianBlur(d,(0,0),4); gx,gy=cv2.Sobel(e,cv2.CV_32F,1,0),cv2.Sobel(e,cv2.CV_32F,0,1); ys,xs=np.nonzero(np.abs(d-.0053)<.0002)
    k=r.choice(len(ys),900); draw=lambda p,v,w:cv2.polylines(Tm,[np.round(p*16).astype(np.int32)],False,float(v),int(w),cv2.LINE_AA,4)
    for a,b in zip(ys[k],xs[k]):      # frayed threads
        g=np.array([gx[a,b],gy[a,b]]); th=math.atan2(g[1],g[0])+np.cumsum(r.normal(0,.13,8))+r.normal(0,.45); L=r.gamma(2.,.0010)/px
        draw(np.array([b,a])+np.vstack([[0,0],np.cumsum(np.stack([np.cos(th),np.sin(th)],1)*L/8,0)]),r.uniform(.45,1.),r.integers(1,3))
    for i in range(20):               # long loose threads caught between the two layers
        s0=r.uniform(.02,.28) if i<8 else r.uniform(.12,.265); k=1 if r.random()<.5 else -1; m=int(r.integers(35,120))
        th=(np.pi if k>0 else 0)+r.normal(0,.7)+np.cumsum(cv2.GaussianBlur(r.normal(0,1.,(1,m)),(0,0),4.).ravel()*.62)
        draw(np.array([(k*float(edge(s0,side,int(k>0)))*.82/EW+.5)*W,(1-s0/EH)*H])+np.cumsum(np.stack([np.cos(th),np.sin(th)*1.3],1)*r.uniform(5,8),0),
                r.uniform(.8,1.5),r.integers(2,5))
    D=np.maximum(D+.80*Tm+.10*n(60,90)+.07*n(20,30),.03); c=np.exp(-D[...,None]*np.array([.50,1.02,1.30],np.float32))*np.array([1.,.82,.70],np.float32)
    c=np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
    h=np.maximum(A1*(.62+.38*(2*over-1)),C1*(.62-.38*(2*over-1))); q=lambda s,k:np.exp(-(n(s,s*1.5)/k)**2)
    cr=.5*q(46,.12)*np.clip(n(60,60)*.6+.4,0,1)+.35*q(22,.15)*np.clip(n(50,50)*.6+.3,0,1)+.25*n(24,40)+.30*np.exp(-((d-.0062)/.0011)**2)*-1+.35*np.clip(1-d/.0040,0,1)
    cr=np.clip((B(cr,2,2)+1.1)/2.6,0,1)
    t=np.clip(.55+.13*(A1*over+C1*(1-over)-.6)+.16*(m2:=n(1.5,120)*.35+n(120,1.5)*.35)+.10*n(70,90)+.20*thin,0,1); u8=lambda a:(np.clip(a,0,1)*255+.5).astype(np.uint8)
    return u8(c)[...,::-1],np.stack([u8(cr),u8(h/1.3),u8(t)],-1)
def ear_cloth(side,through=1.,core=.045):
    """material of an ear: dusty pink cotton in front, grey cotton behind, and the light that comes through both. through: strength of the soft
    glow, core: strength of the blurred lamp behind the cloth"""
    k=('ear',side,through)
    if k in felt._M: return felt._M[k]
    a,b=f'rabbit_ear{"RL"[side>0]}_through',f'rabbit_ear{"RL"[side>0]}_cloth'
    if not (os.path.exists(f'{CACHE}/tex/{a}.png') and os.path.exists(f'{CACHE}/tex/{b}.png')): p=_paint_ear(side); picture(a,lambda:p[0],'sRGB'); picture(b,lambda:p[1])
    m=bpy.data.materials.new('ear'); m.use_nodes=True; T=m.node_tree; n=T.nodes; l=T.links; bs=n['Principled BSDF']
    felt._principled(m,Roughness=.92,Sheen_Weight=.25,Sheen_Roughness=.45,Specular_IOR_Level=.12)
    im=lambda name,kind:(lambda t:(setattr(t,'image',picture(name,None,kind)),t)[1])(n.new('ShaderNodeTexImage')); A,C=im(a,'sRGB'),im(b,'Non-Color')
    sp=n.new('ShaderNodeSeparateColor'); l.new(C.outputs[0],sp.inputs[0]); ge=n.new('ShaderNodeNewGeometry')
    mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; l.new(ge.outputs['Backfacing'],mx.inputs['Factor']); mx.inputs[6].default_value=(*lin(PINK),1)
    mx.inputs[7].default_value=(*lin(GREY),1); to=n.new('ShaderNodeMath'); to.operation='MULTIPLY_ADD'; l.new(sp.outputs[0],to.inputs[0])
    to.inputs[1].default_value=.55; to.inputs[2].default_value=.70; v=n.new('ShaderNodeVectorMath'); v.operation='SCALE'; l.new(mx.outputs[2],v.inputs[0])
    l.new(to.outputs[0],v.inputs['Scale']); l.new(v.outputs[0],bs.inputs['Base Color'])
    b1=n.new('ShaderNodeBump'); b1.inputs['Strength'].default_value=1; b1.inputs['Distance'].default_value=.0022; l.new(sp.outputs[2],b1.inputs['Height'])
    b2=n.new('ShaderNodeBump'); b2.inputs['Strength'].default_value=.55; b2.inputs['Distance'].default_value=.00016; l.new(sp.outputs[1],b2.inputs['Height'])
    l.new(b1.outputs[0],b2.inputs['Normal']); l.new(b2.outputs[0],bs.inputs['Normal'])
    # core: the blurred lamp itself, seen through the threads
    g=n.new('ShaderNodeVectorMath'); g.operation='SCALE'; g.name='through'; l.new(A.outputs[0],g.inputs[0]); g.inputs['Scale'].default_value=through
    t=n.new('ShaderNodeBsdfTranslucent'); l.new(g.outputs[0],t.inputs[0]); f=n.new('ShaderNodeVectorMath'); f.operation='MULTIPLY'; f.name='core'
    f.inputs[1].default_value=(core,core*.94,core*.82); l.new(A.outputs[0],f.inputs[0]); w=n.new('ShaderNodeBsdfRefraction'); w.inputs['Roughness'].default_value=.62
    w.inputs['IOR'].default_value=1.25; l.new(f.outputs[0],w.inputs[0])
    o=bs.outputs[0]
    for z in (t,w): q=n.new('ShaderNodeAddShader'); l.new(o,q.inputs[0]); l.new(z.outputs[0],q.inputs[1]); o=q.outputs[0]
    l.new(o,n['Material Output'].inputs[0]); felt._M[k]=m; return m

class Side(sdf.SDF):
    """the half of the world on his left (q=1) or right (q=-1), at least d away from his middle: keeps the two ears apart"""
    def __init__(s,q,d): s.q,s.d=q,d
    def distance(s,p): return p[:,0]*s.q-(s.d(p[:,2]) if callable(s.d) else s.d)      # d: a distance, or a function of the height
class Ground(sdf.SDF):
    """a floor at the height z as an obstacle for the ears"""
    def __init__(s,z=0.): s.z=z
    def distance(s,p): return p[:,2]-s.z
try: import threadpoolctl; _calm=threadpoolctl.ThreadpoolController().limit      # small matrices are solved 100 times faster on one core
except ImportError: import contextlib; _calm=lambda **k:contextlib.nullcontext()
def _one_core(f):
    @functools.wraps(f)
    def g(*a,**k):
        with _calm(limits=1): return f(*a,**k)
    return g
def _wm(o):
    """world matrix of an object right now (without waiting for the scene to update)"""
    m=o.matrix_parent_inverse@o.matrix_basis; return _wm(o.parent)@m if o.parent else m.copy()
def _unit(v): return v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)

class Ear:
    """one ear: a sheet of cloth with rim, stitches and fluff that follows its chain of joints"""
    def __init__(s,R,side,fuzz=1.):
        s.R,s.side,s.c=R,side,'RL'[side>0]; head=R.j['head']; s.root=np.array([side*.0170,.0090,.1165]); s.d0=_unit(np.array([side*.90,-.04,.30]))
        s.n0=np.array([0,-1.,0]); s.seg=EL/EN; s.touch=[]; s.camber=1.; s.stretch=1.; s.flat=None; s.pinch=None; s.bound=[]
        p='head'
        for i in range(EN): k=f'ear{s.c}{i+1}'; R.joint(k,p,tuple(s.root) if i==0 else (0,0,-s.seg),(0,side*(-100,60,35,5,0,0,0)[i],0)); p=k
        t=np.linspace(0,1,122); s.S=EL*(1-(1-t)**1.5); s.lo,s.hi=-edge(s.S,side,0),edge(s.S,side,1); v=np.linspace(0,1,23); s.X=s.lo[:,None]+(s.hi-s.lo)[:,None]*v[None]
        nu,nv=s.X.shape; i=np.arange(nu-1)[:,None]*nv+np.arange(nv-1)[None]; F=np.stack([i,i+nv,i+nv+1,i+1],-1).reshape(-1,4)
        uv=np.stack([s.X/EW+.5,np.broadcast_to(s.S[:,None]/EH,s.X.shape)],-1).reshape(-1,2)
        s.sheet=R.add('ear'+s.c,mesh('ear',np.zeros((nu*nv,3)),F,ear_cloth(side),head,uv=uv)); q=(s.S/s.seg-.5); s.ki=np.clip(np.floor(q).astype(int),0,EN-2)
        s.kf=np.clip(q-s.ki,0,1)
        # rim: the rolled edge where both cloths are sewn together
        O=np.concatenate([np.stack([s.lo,s.S],1),np.stack([s.hi,s.S],1)[-2::-1]]); O=O[np.r_[True,np.linalg.norm(np.diff(O,axis=0),axis=1)>2e-4]]
        tg=_unit(np.gradient(O,axis=0)); no=np.stack([tg[:,1],-tg[:,0]],1); no*=np.sign((no*(O-[0,.12])).sum(1).mean()); a=np.radians(np.linspace(-20,200,8))
        r=.00060*(1+.25*np.sin(np.arange(len(O))*.9)+.2*np.sin(np.arange(len(O))*.37))
        P=np.stack([(O[:,None,0]+no[:,None,0]*np.cos(a)*r[:,None]),np.broadcast_to(np.sin(a),(len(O),8))*r[:,None]*1.1,(O[:,None,1]+no[:,None,1]*np.cos(a)*r[:,None])],-1)
        m=len(O); i=np.arange(m-1)[:,None]*8+np.arange(8)[None]; F=np.stack([i,i+1,i+9,i+8],-1)[:,:7].reshape(-1,4)
        s._part('rim',P.reshape(-1,3),F,mat('cloth',mix(GREY,PINK,.35),scale=21.,bump=.3,trans=.6))
        # hand stitches along the edge, on both faces of the cloth, with a few clumsy mending stitches over the rim
        In=O-no*.0034; Z=lambda h:np.stack([In[:,0],np.full(m,h),In[:,1]],1); k=(In[:,1]>.02); th=mat('wool',YARN,scale=30.,bump=.3,trans=.25); V=[]
        for h,sh in ((.0002,0.),(-.0002,.5)):
            C,N=along(Z(h)[k][int(sh*4):],np.broadcast_to(np.array([0,np.sign(h),0.]),(k.sum(),3))[int(sh*4):],.0050,.0029,bow=.00035,sink=.0003,seed=(side,h>0))
            V.append(yarns(C,.00024,N,seg=4))
        o=(O[:,1]>.128)&(O[:,1]<.166)&(O[:,0]*side>0); Q=(O-no*.0014)[o]; Q=Q if Q[0,1]<Q[-1,1] else Q[::-1]
        C=[]
        for q in np.linspace(3,len(Q)-4,8).astype(int):
            t=np.linspace(0,1,9)*np.pi; nn=_unit((Q[q]-[0,Q[q,1]])[None])[0]
            C.append(np.stack([Q[q,0]+nn[0]*(.0034*np.sin(t)-.0010),.0021*np.cos(t),Q[q,1]+.0016*np.cos(t)*(1 if q%2 else .6)],1))
        V2=yarns(np.array(C),.00036,(0,.2,1),seg=5); s._part('stitches',*join_np(V),th); s._part('mend',*V2,th)
        if side>0:      # the darn: a small net of yarn woven over a worn-out spot
            q=rng('darn'); C=[]; g=np.linspace(-1,1,33)
            for k,(cn,ln,sp) in enumerate(((9,.0088,.00165),(10,.0078,.00150))):
                for i in range(cn):
                    u=(i-(cn-1)/2)*sp+q.normal(0,.00012); w=np.sqrt(max(.15,1-(u/((cn)*sp*.62))**2)); a=g*ln*w*q.uniform(.92,1.08)
                    wv=np.sin(a/((.00150,.00165)[k])*np.pi+(i%2)*np.pi+(k*np.pi))*.00030+.00052; b=u+.00018*np.sin(a*700+i)
                    C.append(np.stack([a,wv,b],1) if k else np.stack([b,wv,a],1))
            C=np.array(C); a=math.radians(9); x,z=C[...,0]*math.cos(a)-C[...,2]*math.sin(a),C[...,2]*math.cos(a)+C[...,0]*math.sin(a)
            C=np.stack([x-.0050,C[...,1],z+.2260],-1)
            s._part('darn',*yarns(C,.00040,(.1,1,.1),turn=2.6,seg=5,taper=.8),mat('wool','#d9d6cf',scale=30.,bump=.3,trans=.20))
        # sparse fluff on both faces
        q=rng('fz',side); n=int(2600*fuzz); k=q.integers(4,m-4,n)
        a,d=O[k]-no[k]*np.abs(q.normal(0,.0011,n))[:,None],no[k]*q.uniform(.2,1.,(n,1))+tg[k]*q.normal(0,.6,(n,1)); d=np.stack([d[:,0],q.normal(0,.8,n),d[:,1]],1)
        L=.0015*q.uniform(.45,1.5,n)
        n2=int(260*fuzz); a2=q.uniform(.02,EL-.02,n2); x2=q.uniform(-.8,.8,n2)*edge(a2,side,0); d2=q.normal(size=(n2,3))*[1,.12,1]
        d2[:,1]=np.abs(d2[:,1])*np.where(q.random(n2)<.5,1,-1); a=np.vstack([a,np.stack([x2,a2],1)]); d=_unit(np.vstack([d,d2]))
        L=np.concatenate([L,.0045*q.uniform(.5,1.4,n2)]); n=len(a); b=q.normal(size=(n,3))*np.r_[np.full(len(k),1.1),np.full(n2,1.3)][:,None]*[1,.25,1]
        e_=np.cross(d,b); P=np.stack([np.stack([a[:,0],0*L,a[:,1]],1)+(d*np.sin(1.7*u)/1.7+b*u*u*.55+e_*(u**3)*.5)*L[:,None] for u in np.linspace(0,1,5)],1)
        c=bpy.data.hair_curves.new('ear_f'); c.add_curves([5]*n); at=c.attributes.get('radius') or c.attributes.new('radius','FLOAT','POINT')
        at.data.foreach_set('value',np.tile([.00010,.00009,.00008,.00006,.00003],n).astype(np.float32)); c.materials.append(fibre('#dcd7d4',.3,.6))
        f=link(bpy.data.objects.new('ear_f',c),head); s.fz=c; s.fzb=s.bind(P.reshape(-1,3)); R.add('earfuzz'+s.c,f); s.nf=n
    def _part(s,k,P,F,m): o=s.R.add(k+s.c,mesh('ear_'+k,P,F,m,s.R.j['head'])); s.bound.append((o,s.bind(P)))
    def bind(s,P):
        """remember points given in the flat cloth (x across, height above the pink side, distance from the root)"""
        x,h,z=np.asarray(P,float).T; zc=np.clip(z,0,EL); i=np.clip(np.searchsorted(s.S,zc,side='right')-1,0,len(s.S)-2); fi=(zc-s.S[i])/(s.S[i+1]-s.S[i])
        lo=s.lo[i]*(1-fi)+s.lo[i+1]*fi; hi=s.hi[i]*(1-fi)+s.hi[i+1]*fi; xc=np.clip(x,lo,hi); q=np.clip((xc-lo)/np.maximum(hi-lo,1e-6),0,1)*(s.X.shape[1]-1)
        j=np.clip(q.astype(int),0,s.X.shape[1]-2); fj=q-j; n=s.X.shape[1]; w=np.stack([(1-fi)*(1-fj),(1-fi)*fj,fi*(1-fj),fi*fj],1).astype(np.float32)
        k=np.stack([i*n+j,i*n+j+1,(i+1)*n+j,(i+1)*n+j+1],1); return k,w,(x-xc).astype(np.float32)[:,None],(z-zc).astype(np.float32)[:,None],h.astype(np.float32)[:,None]
    def frames(s):
        """orientation (across, back, up) of the cloth at every row and the middle line, in the space of the head"""
        q=[]; M=Matrix.Identity(3)
        for i in range(EN): M=M@s.R.j[f'ear{s.c}{i+1}'].rotation_euler.to_matrix(); q.append(M.to_quaternion())
        for a,b in zip(q,q[1:]):
            if a.dot(b)<0: b.negate()
        Q=np.array([q[i].slerp(q[i+1],f).to_matrix() for i,f in zip(s.ki,s.kf)]); T=-Q[:,:,2]; r=np.array(s.R.j[f'ear{s.c}1'].location)
        C=r+np.vstack([[0,0,0],np.cumsum((T[1:]+T[:-1])*.5*np.diff(s.S)[:,None]*s.stretch,0)]); return C,Q
    def refresh(s):
        """lay the cloth over the present chain of joints"""
        C,Q=s.frames(); X,N,T=Q[:,:,0],-Q[:,:,1],-Q[:,:,2]; u=s.S; fl=s.flat if s.flat is not None else np.zeros(len(u)); q=rng('wave',s.side); p=q.uniform(0,6.283,6)
        a=(1.75*np.exp(-(u/.030)**2)+(.80*np.exp(-(u/.12)**2)+.40*(1-.45*u/EL))*(1-1.35*fl))*s.camber; a=np.where(np.abs(a)<1e-3,1e-3,a)
        w=np.maximum(np.maximum(np.abs(s.lo),s.hi),1e-5); th=s.X/w[:,None]*a[:,None]; r=w/a; ac=r[:,None]*np.sin(th); up=r[:,None]*(1-np.cos(th)); v=s.X/.03
        e=np.clip(u/.09,0,1)*(1-.8*fl)
        wave=(e*.0030)[:,None]*np.abs(v)**2.2*np.where(v<0,(np.sin(u*118+p[0])+.6*np.sin(u*67+p[1]))[:,None],(np.sin(u*109+p[2])+.6*np.sin(u*61+p[3]))[:,None])
        if s.pinch:      # gathered in a paw: narrower, with pleats that run out on both sides
            z,q,sg=s.pinch; g=q*np.exp(-np.abs((u-z)/sg)**1.6); ac=ac*(1-g)[:,None]
            up=up+(w*.30*np.sqrt(np.maximum(1/(1-g)**2-1,0))/2.6)[:,None]*np.sin(s.X/w[:,None]*2.6*np.pi+p[5]+(u[:,None]-z)*14)
        G=C[:,None]+X[:,None]*ac[...,None]+N[:,None]*(up+wave+.0012*np.sin(v*2.1+u[:,None]*38+p[4])*e[:,None])[...,None]
        if s.touch:
            q=np.clip((u-.006)/.026,0,1); q=q*q*(3-2*q); G=s._lay(G,C,.0012-.018*(1-q))
        s.G=G; gx=_unit(np.gradient(G,axis=1)); gt=_unit(np.gradient(G,axis=0)); nn=_unit(np.cross(gt,gx)); s.gf=[A.reshape(-1,3).astype(np.float32) for A in (G,gx,gt,nn)]
        for o,P in [(s.sheet,s.gf[0])]+[(o,s.follow(b)) for o,b in s.bound]: o.data.vertices.foreach_set('co',P.astype(np.float32).ravel()); o.data.update()
        s.fz.position_data.foreach_set('vector',s.follow(s.fzb).astype(np.float32).ravel()); s.fz.update_tag(); return s
    def _lay(s,G,C,margin):
        """cloth that would cut into an obstacle is laid on that side of it on which the middle line runs"""
        for A,t,node,k in s.touch:
            L=C@A.T+t; lo,hi=node.bounds() if not isinstance(node,(Ground,Side)) else (np.full(3,-9.),np.full(3,9.)); r=np.flatnonzero(((L>lo-.045*k)&(L<hi+.045*k)).all(1))
            if not len(r): continue
            n=np.zeros_like(C); a,b=r[0],r[-1]+1; n[a:b]=_unit(node.normal(L[a:b])@A); n[:a],n[b:]=n[a],n[b-1]
            n=_unit(cv2.GaussianBlur(n.astype(np.float32),(1,0),0,sigmaY=2.5,borderType=cv2.BORDER_REPLICATE).reshape(-1,3).astype(float))[:,None]
            h=np.zeros(G.shape[:2])
            for _ in range(8):
                d=np.minimum(node.distance(((G[a:b]+n[a:b]*h[a:b,:,None])@A.T+t).reshape(-1,3)).reshape(b-a,-1)/k-margin[a:b,None],0); h[a:b]-=d*1.05
                if d.min()>-1e-5: break
            if h.max()>0: G=G+n*cv2.GaussianBlur(cv2.dilate(h.astype(np.float32),np.ones((5,3),np.uint8)),(3,9),0,borderType=cv2.BORDER_REPLICATE)[...,None]
        return G
    def follow(s,b): k,w,dx,ds,h=b; G,gx,gt,nn=s.gf; f=lambda A:np.einsum('nk,nkc->nc',w,A[k]); return f(G)+f(gx)*dx+f(gt)*ds+f(nn)*h
def join_np(L):
    V=[];F=[];o=0
    for v,f in L: V.append(v); F.append(f+o); o+=len(v)
    return np.vstack(V),np.vstack(F)
def _push(c,P,margin):
    """how far points must move to leave an obstacle c=(A,t,node,scale)"""
    A,t,node,k=c; L=P@A.T+t; lo,hi=node.bounds() if not isinstance(node,(Ground,Side)) else (np.full(3,-9.),np.full(3,9.)); near=((L>lo-.01)&(L<hi+.01)).all(1)
    out=np.zeros_like(P)
    if not near.any(): return out
    i=np.flatnonzero(near); d=node.distance(L[i])/k-margin[i]; j=d<0
    if j.any(): q=i[j]; out[q]=(node.normal(L[q])@A)/k*(-d[j])[:,None]
    return out

# ================= shapes of the stuffed parts =================
_b=sdf.blend; _e=sdf.ellipsoid
def _seamline(w,depth,wave,seed):
    """groove of a seam in the plane x=0 with little puckers beside it"""
    q=rng('seam',seed); a,b=q.uniform(0,6.283,2)
    def f(P):
        x=np.abs(P[:,0]); s=np.arctan2(P[:,2]-.06,P[:,1])*.05
        return -depth*np.exp(-(x/w)**2)-depth*.42*np.exp(-(x/(w*2.6))**2)*(np.cos(2*np.pi*s/wave+a)+.5*np.cos(2*np.pi*s/(wave*1.63)+b))
    return f
EX,EZ=.0325,.0715      # where the eyes sit on the head (x, z)
def _head_node():
    base=_b(_e((.0430,.0440,.0520),(0,.008,.0800)),_e((.0545,.0470,.0370),(0,.004,.0420)),_e((.0270,.0400,.0275),(0,-.030,.0500)),k=.030)
    base=_b(base,*[_e((.0150,.0140,.0125),(s*.0105,-.0575,.0365)) for s in (-1,1)],_e((.0125,.0110,.0085),(0,-.0490,.0205)),k=.008)
    for s in (-1,1): base=sdf.subtract(base,_e((.0140,.0095,.0135),(s*(EX+.003),-.0440,EZ)).rotated((0,0,0)),k=.012)
    L=lumps('head',.055,.0011); G=_seamline(.0021,.0017,.0062,'head')
    def f(P):
        return L(P)+np.where((P[:,1]<-.050)&(P[:,2]<.056),0,G(P))-.0022*np.exp(-(((P[:,0]+.036)/.016)**2+((P[:,1]+.012)/.02)**2+((P[:,
                2]-.104)/.013)**2))-.0022*np.exp(-(P[:,0]/.0022)**2)*((P[:,1]<-.055)&(P[:,2]<.047)&(P[:,2]>.018))
    return Soft(base,f)
def _body_node():
    base=_b(_e((.0560,.0460,.0560),(0,.002,.0540)),_e((.0420,.0350,.0560),(0,.003,.1080)),sdf.round_cone((0,.002,.142),(0,.002,.164),.025,.020),k=.030)
    base=sdf.intersect(base,sdf.rounded_box((.2,.2,.2),0,(0,0,.2)),k=.016)
    L=lumps('body',.06,.0016); G=_seamline(.0022,.0018,.0070,'body')
    def f(P):
        x,y,z=P.T; w=(z-.082-.10*np.abs(x)+.006*np.sin(x*70))/.0065; q=(z-.139+.25*np.abs(x))/.006
        return L(P)+G(P)-.0034*np.exp(-w*w)*np.clip(-y/.02+.2,0,1)-.0016*np.exp(-q*q)*np.clip(-y/.02+.3,0,1)
    return Soft(base,f)

# ================= the eyelids =================
HILL=(.0016,.0085)      # the closed lid: how high above the skin, how flat
class Lid:
    """both lids of one eye: soft cloth drawn over the bead and sewn to the rim of its hollow. lay(o) puts it down again for the opening o (0 closed
    .. 1 wide) and the present place of the bead"""
    U=np.linspace(-1,1,37); M=13
    def __init__(s,R,c,skin,lash,grey,fluffy):
        s.R,s.c,s.q=R,c,1 if c=='L' else -1; s.o=np.array(R.rest['eye'+c][0]); s.d=np.zeros(3); n=np.array([.56*s.q,-.828,.03]); n/=np.linalg.norm(n)
        a=_unit(np.cross([0,0,1.],n))
        s.E=E=np.stack([a,np.cross(n,a),n]); A,B=[q.ravel() for q in np.meshgrid(*[np.linspace(-.024,.024,49)]*2)]
        P,_=hit(R.nh,s.o+A[:,None]*E[0]+B[:,None]*E[1]+.05*n,-n); H=(P-s.o)@n; p=np.hypot(A,B); q=np.stack([p*0+1,A,B,A*A,A*B,B*B],1); k=(p>.0150)&(p<.0215)
        # height of the skin around the bead, and the same without the hollow
        s.H=H.reshape(49,49).astype(np.float32)
        s.G=np.maximum(H,q@np.linalg.lstsq(q[k],H[k],rcond=None)[0]*np.clip((.0215-p)/.004,0,1)+H*np.clip((p-.0175)/.004,0,1)).reshape(49,49).astype(np.float32)
        j=R.j['lid'+c]; k=len(s.U); m=s.M; F=np.array([(a*k+i,a*k+i+1,(a+1)*k+i+1,(a+1)*k+i) for a in range(m-1) for i in range(k-1)])
        v=np.repeat(np.linspace(0,1,m),k); up,low,line,_=s.shape(0.)
        s.up=R.add('lid'+c,mesh('lid',up,F,skin,j,attrs=dict(blush=.22+.45*(1-v)**2)))
        s.low=R.add('lowlid'+c,mesh('lid',low,F[:,::-1],skin,j,attrs=dict(blush=.35+.35*(1-v)**2)))
        for o in (s.up,s.low): o.modifiers.new('s','SOLIDIFY').thickness=.0008
        s.lash=R.add('lash'+c,mesh('lash',*s.sew(line),lash,j)); f=fluffy(s.up); p=np.empty(len(f.data.points)*3,np.float32)
        f.data.position_data.foreach_get('vector',p); s.fz,s.fp=f.data,p.reshape(len(f.data.curves),-1,3)
        s.fi=np.array([np.argmin(((up-q)**2).sum(1)) for q in s.fp[:,0]]); s.V0=up
        # the crease under his eyes
        u=np.linspace(-.66,.74,26)*s.q; a,b=u*.0146,-.0150*np.sqrt(1-u*u)-.0002; P,N=hit(R.nh,s.o+a[:,None]*E[0]+b[:,None]*E[1]+.05*n,-n)
        R.add('bag'+c,thread('bag',P+N*.0003,.00042,grey,R.j['head']))
    def sew(s,line): return yarns(line[None],.00062,s.E[2],turn=2.6,seg=6)
    def shape(s,o):
        """points of the upper lid, the lower lid and the lash seam around the rest place of the bead, and how far the bead has to sink. Closing,
        the bead goes back into the head and the round lid becomes a flat soft hill, so that the lash seam lies in the light"""
        g=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1)); f=lambda K,V:float(np.interp(o,K,V)); x,y,z=s.E@s.d; shut=1-g(o/.38)
        skin=float(s.G[24+int(round(y*1e3)),24+int(round(x*1e3))]); top=(z+.0097)*(1-shut)+(skin+HILL[0])*shut; r=.0097+HILL[1]*shut
        # corners; the outer ones hang a little
        u=s.U; w=np.abs(u); arc=(1-w**2.2)**.75; dome=np.sqrt(1-w*w); v=np.linspace(0,1,s.M)[:,None]; k=f((0,.35,1),(.0012,.0004,.0008)); sad=-s.q*u*(.0010+.0008*o)
        a0,a1=.0120,.0150
        def cloth(edge,rim,deep,roll):
            b=(edge+y)*(1-v)+rim*v; a=u*(a0+(a1-a0)*v)+x*(1-v); m=lambda t:((t+.024)/.001).astype(np.float32)
            H,G=(cv2.remap(q,m(a),m(b),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE) for q in (s.H,s.G)); p=np.hypot(a-x,b-y); e=.80*r
            h=top-deep-r+np.where(p<e,np.sqrt(np.maximum(r*r-p*p,0)),.6*r-(p-e)*4/3); h=np.maximum(h,G)+np.maximum(.005-np.abs(h-G),0)**2/.020+roll*(1-w**4)
            t=1-(1-g((v-.74)/.26))*(1-g((w-.84)/.16)); h=h*(1-t)+(H-.0006)*t; return a[...,None]*s.E[0]+b[...,None]*s.E[1]+h[...,None]*s.E[2]
        up=cloth(k+(f((0,.15,.35,.5,.72,.86,1),(-.0058,-.0042,-.0013,.0022,.0066,.0082,.0091))-k)*arc+sad,k+(.0160-k)*dome,0.,
                .0011*o*np.exp(-((v-.45)/.2)**2)-(.0004+.0005*o)*np.exp(-((v-.72)/.08)**2))
        low=cloth(k-.0003+(f((0,.12,.35,.6),(-.0052,-.0066,-.0092,-.0104))-k)*arc+sad,k-(.0152+k)*dome,.0004+.0003*shut,.0005*np.exp(-((v-.25)/.2)**2))
        return up.reshape(-1,3),low.reshape(-1,3),up[0]+s.E[2]*.0003,max(0.,z+.0097-top)
    def lay(s,o):
        up,low,line,sink=s.shape(o); s.R.j['eye'+s.c].location=s.o+s.d-s.E[2]*sink
        f=lambda q,V:(q.data.vertices.foreach_set('co',V.astype(np.float32).ravel()),q.data.update()); f(s.up,up); f(s.low,low); f(s.lash,s.sew(line)[0])
        s.fz.position_data.foreach_set('vector',(s.fp+(up-s.V0)[s.fi][:,None]).astype(np.float32).ravel()); s.fz.update_tag()

# ================= the puppet =================
class Rabbit(Puppet):
    """the witness as a puppet. Set the pose first; the last call of every frame is hang() (or lift, cap, limp), because the ears are heavy cloth
    and have to fall anew"""
    def pose(s,**k):
        super().pose(**k); s.b.update(k)
        for c in 'LR':
            if c in s.ear and any(a.startswith('ear'+c) for a in k): s.ear[c].refresh()
        return s
    def ground(s,z=0.,*shapes):
        """what the ears may lie on: a floor at the height z (None = no floor) and any shapes of petforge.sdf in world space, or pairs (shape,
        object) in the space of that object. At birth: a floor at z = 0"""
        s.world=([] if z is None else [Ground(z)])+list(shapes); return s
    def obstacles(s,own=True,free=()):
        """everything an ear can lie on, as seen from the head: his own body and what ground() was told"""
        H=_wm(s.j['head']); out=[]
        for j,node in (s.own if own else []):
            if j in free: continue
            A=np.array(_wm(s.j[j]).inverted()@H); out.append((A[:3,:3],A[:3,3],node,1.))
        for w in s.world: node,o=w if isinstance(w,tuple) else (w,None); A=np.array(_wm(o).inverted()@H if o else H); out.append((A[:3,:3],A[:3,3],node,np.linalg.norm(A[:3,0])))
        return out
    def fall(s,c,d0=None,pull=(0,0,-1),stiff=1.,pins=(),face=None,coll=None,its=45,start=None,gap=.0032,lie=.7,rub=2.5,step=.7):
        """statics of one ear as a heavy strip on obstacles; sets its joints. d0: direction in which it leaves the head, pull: weight (head space),
        pins: [(distance from the root, point, strength)], face: where the pink side wants to look: function(link positions 0..1) -> vectors"""
        e=s.ear[c]; m=EM; l=EL/m*e.stretch; root=np.array(s.j[f'ear{c}1'].location); d0=_unit(np.asarray(e.d0 if d0 is None else d0,float)); g=np.asarray(pull,float)
        coll=s.obstacles() if coll is None else coll; u=(np.arange(m)+.5)*l
        bend=(.021**3/EL/l)*stiff*(1+5*np.exp(-u/.014)); K=np.zeros((m,m)); i=np.arange(m-1); K[i,i]+=bend[:-1]; K[i+1,i+1]+=bend[:-1]; K[i,i+1]-=bend[:-1]
        K[i+1,i]-=bend[:-1]; kr=60*bend[0]; K[0,0]+=kr; A0=np.einsum('ij,ab->iajb',K,np.eye(3)).reshape(3*m,3*m); F=np.outer((m-np.arange(m))/m*l,g); F[0]+=kr*d0
        t=np.clip(u/.05,0,1)[:,None]; d=_unit(d0*(1-t)+_unit(g)*t) if start is None else _unit(np.asarray(start,float)); eps=.0006
        mg=gap-.020*np.exp(-((u+l*.5)/.014)**2); nc=np.zeros((m,3))
        low=np.tril(np.ones((m,m)))*l; held={}; q=np.arange(3*m)
        for it in range(its):
            x=root+np.cumsum(d,0)*l; A=A0.copy(); r=F.ravel().copy(); nc*=.0; new={}; G=[]; h=[]
            for z,o in enumerate(coll):
                P=_push(o,x,mg); p=np.linalg.norm(P,axis=1); k=np.flatnonzero(p>1e-7)
                if not len(k): continue
                n=P[k]/p[k,None]; new.update({(z,a):held.get((z,a),x[a]+P[a]) for a in k}); w=np.array([new[z,a] for a in k]); L=low[k]
                G.append((L[:,:,None]*n[:,None]).reshape(len(k),-1)*17.); h.append(((x[k]-root)*n).sum(1)*17.+p[k]*17.)
                np.add.at(nc,k,n*np.minimum(1,p[k]/.0004+.3)[:,None])
                # rubbing: a spring to the place where it first touched
                for b in range(3): t=np.eye(3)[b]-n*n[:,b:b+1]; G.append((L[:,:,None]*t[:,None]).reshape(len(k),-1)*rub); h.append(((w-root)*t).sum(1)*rub)
            held=new
            for z,p,w in pins: k=min(m-1,int(round(z*e.stretch/l))-1); G.append((low[k][None,:,None]*np.eye(3)[:,None]).reshape(3,-1)*w); h.append((np.asarray(p)-root)*w)
            if G: G=np.vstack(G); A+=G.T@G; r+=G.T@np.concatenate(h)
            A[q,q]+=np.repeat(np.maximum(((r-A@d.ravel()).reshape(m,3)*d).sum(1),0)+eps,3)       # the pull along the strip makes it straight; the links keep their length
            for b in range(3): A[q[b::3],q.reshape(m,3).T]+=.5*(d[:,b]*d.T)
            n=_unit(np.linalg.solve(A,r+(eps+.5)*d.ravel()).reshape(m,3))
            v=step if it<14 else step*.4; n=_unit(d*(1-v)+n*v); ch=np.abs(np.cumsum(n-d,0)).max()*l; d=n
            if ch<.0004: break
        s._chain(e,d,nc,face,u/e.stretch,lie); return d
    fall=_one_core(fall)
    def _chain(s,e,d,nc,face,u,lie=.7):
        """joints of an ear from the directions d of its links; twist: pink side toward `face`, away from what it lies on"""
        m=len(d); c=e.c; N=[_unit(e.n0-d[0]*(e.n0@d[0]))]
        for i in range(1,m): v=N[-1]-d[i]*(N[-1]@d[i]); N.append(_unit(v))
        N=np.array(N); B=np.cross(d,N); nc=cv2.GaussianBlur(nc.astype(np.float32),(1,0),0,sigmaY=1.2,borderType=cv2.BORDER_REPLICATE) if len(nc) else nc
        t=np.asarray(face(u/EL),float) if face is not None else N.copy(); t=t+nc*np.sign((nc*t).sum(1,keepdims=True)+1e-3)*lie; a,b=(t*N).sum(1),(t*B).sum(1)
        w=np.clip(np.hypot(a,b),0,1.5)**2*.35; ph=np.arctan2(b,a); p=0
        for i in range(m): ph[i]+=2*np.pi*round((p-ph[i])/(2*np.pi)); p=p*.6+ph[i]*.4
        K=np.diag(w)+np.eye(m)*1e-3; i=np.arange(m-1); mu=3.; K[i,i]+=mu; K[i+1,i+1]+=mu; K[i,i+1]-=mu; K[i+1,i]-=mu; K[0,0]+=40; ph=np.linalg.solve(K,w*ph)
        N=N*np.cos(ph)[:,None]+B*np.sin(ph)[:,None]
        x=np.cumsum(d,0)*u[0]*2; T=np.linalg.lstsq(np.vstack([e.fit,.004*np.eye(EN)]),np.vstack([x,.004*_unit(e.pick@d)]),rcond=None)[0]; T=_unit(T); n=e.pick@N
        n=_unit(n-T*(n*T).sum(1,keepdims=True)); Z=-T; Y=-n; X=np.cross(Y,Z); Q=np.stack([X,Y,Z],-1); P=np.eye(3)
        for i in range(EN):
            M=P.T@Q[i]; s.j[f'ear{c}{i+1}'].rotation_euler=Matrix(M.tolist()).to_euler('XYZ'); P=Q[i]
            if i: s.j[f'ear{c}{i+1}'].location=(0,0,-e.seg*e.stretch)
        q=np.clip(np.linalg.norm(nc,axis=1),0,1); e.flat=np.interp(e.S,u,q)
    def hang(s,perk=0.,sway=(0,0),turn=28.,sides='LR',stiff=1.,apart=.027,spread=1.,stretch=1.,pins=(),free=(),pinch=None,lay=None):
        """the ears fall by their own weight over head, shoulders and knees. perk 0..1: raised by the muscles that a cloth rabbit does not have (1 =
        they stand up), sway (x, y): pushed to his left / backwards, in parts of their weight, turn: the pink side looks inward by so many degrees
        at the top and outward at the tip, apart: distance they keep from his middle (0 = they may cross), spread: how far they first go outward (.2
        = they hang close together), stretch: 1.1 = ten percent longer than sewn, lay: for ears on a floor, dict(L=(a,b),R=(a,b)): laid out flat in
        the direction a (degrees around z, 0 = his left) and curving to b at the tip"""
        H=np.array(_wm(s.j['head']))[:3,:3]; H=H/np.linalg.norm(H[:,0]); Ro=np.array(_wm(s.root))[:3,:3]; Ro=Ro/np.linalg.norm(Ro[:,0])
        g=H.T@(np.array([0,0,-1.])+Ro@np.array([sway[0],sway[1],0])); f=Ro.T@H@np.array([0,-1.,0]); f=_unit(np.array([f[0],f[1],0.])+[0,-1e-3,0]); every=s.obstacles()
        coll=s.obstacles(free=free) if free else every
        for c in sides:
            e=s.ear[c]; e.pinch=pinch; e.stretch=stretch
            mid=[] if not apart else [(np.array(_wm(s.root).inverted()@_wm(s.j['head']))[:3,:3],np.array(_wm(s.root).inverted()@_wm(s.j['head']))[:3,3],Side(e.side,apart),1.)]
            v=lambda u:(lambda a:np.stack([f[0]*np.cos(a)-f[1]*np.sin(a),f[0]*np.sin(a)+f[1]*np.cos(a),a*0],1)@Ro.T@H)(-e.side*np.radians(turn*(1-2.3*u)))
            d0=_unit(e.d0*[spread,1,1]*(1-perk)+np.array([e.side*.22,.05,1.])*perk); e.touch=every
            a=np.radians(np.interp(np.linspace(0,1,EM),[0,.12,1],[lay[c][0],lay[c][0],lay[c][1]])) if lay else None
            s.fall(c,d0,g,stiff*40**perk,start=np.stack([np.cos(a),np.sin(a),0*a],1)@Ro.T@H if lay else None,
                    face=lambda u:np.clip(u/.35,.15,1)[:,None]*v(u)+np.outer(np.clip(1-u/.25,0,1),e.n0),coll=coll+mid,pins=pins)
            if s.shake:
                i,k=s.shake; q=rng('ear',c,i)
                for n in range(1,EN): o=s.j[f'ear{c}{n+1}'].rotation_euler; o.x+=math.radians(q.normal(0,.9*k)); o.z+=math.radians(q.normal(0,1.1*k))
            e.refresh()
        s.shake=None; return s

    # ---- acting
    def reach(s,c,P,palm=(0,0,-1),elbow=(.7,.25,-1.),k=1.):
        """bring a paw to the point P (space of the hips) by bending shoulder and elbow. palm: where the inside of the paw looks, elbow: where the
        elbow points (x = outward), k: 0..1 mix with the present pose"""
        q=1 if c=='L' else -1; S=np.array(s.rest['arm'+c][0]); e0=np.array(s.rest['fore'+c][0]); a=np.linalg.norm(e0); b=.0610; v=np.asarray(P,float)-S
        d=np.clip(np.linalg.norm(v),.022,a+b-.0015); v=_unit(v); h=np.array([elbow[0]*q,elbow[1],elbow[2]],float); h=_unit(h-v*(h@v)); x=(a*a+d*d-b*b)/(2*d)
        y=math.sqrt(max(0,a*a-x*x)); E=v*x+h*y; u=_unit(E); f=_unit(v*d-E)
        X=-np.cross(u,f); X=_unit(X) if np.linalg.norm(X)>1e-4 else np.array([1.,0,0]); W=np.stack([X,np.cross(-u,X),-u],1); e0=e0/a
        lx=_unit(np.array([1.,0,0])-e0*e0[0]); M=W@np.stack([lx,np.cross(-e0,lx),-e0],1).T; g=M.T@f; t=math.atan2(g[1],-g[2]); F=Matrix.Rotation(t,3,'X')
        p=np.array(F).T@M.T@np.asarray(palm,float); F=F@Matrix.Rotation(math.atan2(p[0],-p[1]),3,'Z'); new={'arm'+c:Matrix(M.tolist()),'fore'+c:F}
        for j,m in new.items():
            if k<1: m=s.j[j].rotation_euler.to_quaternion().slerp(m.to_quaternion(),k).to_matrix()
            s.pose(**{j:tuple(math.degrees(w-r) for w,r in zip(m.to_euler('XYZ'),map(math.radians,s.rest[j][1])))})
        return s
    def at(s,j,p,to='hips'):
        """a point p of the joint j seen from the joint `to` ('world' = world)"""
        m=_wm(s.j[j]); m=m if to=='world' else _wm(s.j[to]).inverted()@m; return np.array(m@Vector(p))
    def sit(s,edge=False,lean=4.,arms=True):
        """sitting: the root is the point on the seat. edge: on the rim of a box (rim 3 cm in front of the root, y = -.03), lower legs and feet
        hanging; lean: body forward in degrees; arms: paws in the lap"""
        s.shift(hips=(0,0,0))
        s.pose(hips=(lean,0,0),neck=(0,0,0),head=(0,0,0),legL=(2-lean-(0 if edge else 3),0,2),legR=(2-lean-(0 if edge else 3.6),0,-2),shinL=(87 if edge else 4,0,-6),
                shinR=(83 if edge else 4,0,6),footL=(30 if edge else -6,0,4),footR=(35 if edge else -6,0,-4))
        if arms: s.reach('L',(.007,-.066,.052),palm=(-.5,.1,-1),elbow=(1.,.3,-.7)); s.reach('R',(-.009,-.064,.038),palm=(.5,.3,-1),elbow=(1.,.3,-.7))
        return s
    def stand(s,lean=0.):
        """standing on the point of the root, arms hanging"""
        s.shift(hips=(0,0,.1005))
        return s.pose(hips=(lean,0,0),neck=(0,0,0),head=(0,0,0),legL=(89-lean,0,-3),legR=(89-lean,0,3),shinL=(1,0,0),shinR=(1,0,0),footL=(0,0,0),footR=(0,0,0),
                armL=(-6,-7,0),armR=(-6,7,0),foreL=(-14,4,0),foreR=(-14,-4,0))
    def lift(s,k=1.,c='L',hold=.125,to=(.086,-.060,.247),turn=0.,**q):
        """he takes one ear in his paw and lifts it into the light. k 0..1: from the hanging ear to the raised paw, hold: where he grips it (metres
        from the root), to: raised place of the paw (space of the hips, x = outward), turn: as in hang(), for the lifted ear"""
        z=1 if c=='L' else -1; e=s.ear[c]; P=(1-k)**2*np.array([.064,-.020,.142])+2*k*(1-k)*np.array([.088,-.070,.170])+k*k*np.asarray(to,float)
        s.reach(c,P*[z,1,1],palm=(-.25*z,-1,0),elbow=(.9,.15,-1.)); s.pose(**{'thumb'+c:(48,0,0)}); s.hang(sides='R' if c=='L' else 'L',**q)
        g=s.at('fore'+c,(0,-.003,-.0620),'hips')+np.array([z*.003*k,-.0200,.004+.006*k]); g=np.array(_wm(s.j['head']).inverted()@_wm(s.j['hips'])@Vector(g))
        return s.hang(sides=c,pins=[(hold,g,60.)],free=('arm'+c,'fore'+c),pinch=(hold,.42,.026),turn=turn,**q)
    def backlight(s,eye,c='L',power=2.7,color='#ffd9a8',dist=.17,up=.05,glow=.10):
        """the light of the key picture: a small hot spot straight behind the lifted ear as seen from the camera position `eye` (world), and a
        little of its warmth on his cheek. Call it once while he is in the pose lift(1.); the lamps then stay where they are. power, glow: watts,
        dist: distance behind the ear, up: how much higher -> [lamp, lamp]"""
        # the ears must not feel the second one
        k=s.root.scale[0]; C,_=s.ear[c].frames(); E=s.at('head',C[66],'world'); v=_unit(E-np.asarray(eye,float))
        F=s.at('head',(.02 if c=='L' else -.02,-.05,.06),'world')
        L=[lamp('SPOT',E+v*dist*k+[0,0,up*k],E,power*k*k,color,.012*k,84,.6),lamp('AREA',E+(F-E)*.12,F,glow*k*k,'#ffb888',.05*k)]; q=bpy.data.collections.new('warm')
        [q.objects.link(o) for n,o in s.p.items() if n[:-1] not in ('ear','earfuzz','rim','stitches','mend','darn')]; L[1].light_linking.receiver_collection=q
        for o in L: o.visible_camera=False
        return L
    def curtain(s,t=0.,dist=1.05):
        """the tall picture on the witness box (use it in place of hang(), after bow(.85) or so): both ears hang close together and turned a little,
        25 percent longer than sewn, down past the edge of the box. t 0..1 moves the camera from the ears alone, which run through the whole frame,
        up to his head; the ears shrink to their true length on the way -> eye, target (world), field of view in degrees across the picture"""
        g=t*t*(3-2*t); s.hang(apart=.018+.009*g,spread=.2+.5*g,turn=62-30*g,stretch=1.25-.25*g)
        A=s.at('head',np.mean([s.ear[c].frames()[0][i] for c in 'LR' for i in (66,80)],0),'world'); B=s.at('head',(0,-.02,.066),'world'); P=A+(B-A)*g
        F=np.array(_wm(s.root))[:3,:3]@np.array([0,-1.,0]); k=s.root.scale[0]; return P+F/np.linalg.norm(F)*dist*k+[0,0,.03*k*(1-g)],P,6.4+(12.-6.4)*g
    def gaze(s,side=0.,up=0.,lids=None,brow=None):
        """eyes only: the beads slide in their hollows. side, up: -1..1 (side + = his left, up + = up; 1 = 3.4 mm). The lids follow unless lids (0
        closed .. 1 wide, .72 = calm) is given; brow -1 (stern) .. 1 (anxious)"""
        s.eyes=(side,up); o=(.72+.20*up if up>0 else .72+.34*up) if lids is None else lids; w=(.35+.25*max(up,0)) if brow is None else brow
        for c,q in (('L',1),('R',-1)):
            x,z=side*.0030,up*.0034; a=EX+x*q; y=float(np.interp(a,s.eg[0],s.eg[2][:,0]*0+[np.interp(EZ+z,s.eg[1],r) for r in s.eg[2]]))-s.ey
            s.eyelid[c].d=np.array([x,y*.8,z]); s.shift(**{'brow'+c:(0,0,.0016*up+.0008*w)}); s.lid(c,o); s.pose(**{'brow'+c:(0,q*(18*w-2),0)})
        return s
    def lid(s,c,open_=.72):
        """one lid ('L' or 'R'): 0 = closed, .72 = calm, 1 = wide open"""
        s.lids[c]=open_; s.eyelid[c].lay(float(np.clip(open_,0,1))); return s
    def blink(s,k=1.):
        """close both lids by the share k (0..1) of what they are open now; call it after gaze()"""
        for c in 'LR': o=s.lids[c]; s.lid(c,o*(1-k)); s.lids[c]=o
        return s
    def look(s,up=0.,side=0.,tilt=0.,eyes=None,**k):
        """turn neck and head: up, side, tilt in degrees (up + = up, side + = to his left, tilt + = toward his left shoulder); eyes=(side, up) sets
        the beads too (see gaze)"""
        s.pose(neck=(-up*.38,tilt*.4,side*.35),head=(-up*.62,tilt*.6,side*.65)); return s.gaze(*eyes,**k) if eyes is not None else s
    def tremble(s,i,k=1.):
        """shiver on top of the present pose. i: number of the film pose (any integer gives another small shake, always the same one), k: strength
        (1 = clearly afraid, .3 = hardly to be seen). Call it before hang()"""
        q=rng('tremble',int(i)); n=lambda a:tuple(float(x) for x in q.normal(0,a*k,3)); z=1 if i%2 else -1
        for j,a in (('hips',.35),('neck',.7),('head',.8),('armL',1.1),('armR',1.1),('foreL',1.3),('foreR',1.3),('legL',.5),('legR',.5),('shinL',1.),('shinR',1.),
                ('footL',1.6),('footR',1.6)):
            r,b=s.rest[j][1],s.b.get(j,(0,0,0)); s.j[j].rotation_euler=[math.radians(x+y+w) for x,y,w in zip(r,b,n(a))]
        s.j['head'].rotation_euler.z+=math.radians(.55*k*z); s.shake=(int(i),k); return s
    def state(s):
        """remember the whole pose (all joints, lids, mouth, ears; not the place of the root); mix(a, b, t) goes from one to the other"""
        return dict(j={k:(o.location.copy(),o.rotation_euler.to_quaternion()) for k,o in s.j.items() if k!='root'},open=s.open,lids=dict(s.lids),
                eyes={c:e.d for c,e in s.eyelid.items()},ears={c:(e.flat,e.pinch,e.stretch) for c,e in s.ear.items()})
    def mix(s,a,b,t):
        """pose between two states a and b (t 0..1); ears included, so hang() is not needed for small ways"""
        for k,o in s.j.items():
            if k=='root': continue
            (l0,q0),(l1,q1)=a['j'][k],b['j'][k]; q0=q0.copy(); q0.negate() if q0.dot(q1)<0 else None; o.location=l0.lerp(l1,t); r=q0.slerp(q1,t).to_euler('XYZ')
            o.rotation_euler=r; s.b[k]=tuple(math.degrees(x)-y for x,y in zip(r,s.rest[k][1]))
        s.mouth(a['open']*(1-t)+b['open']*t); 
        for c,e in s.eyelid.items(): e.d=a['eyes'][c]*(1-t)+b['eyes'][c]*t; s.lid(c,a['lids'][c]*(1-t)+b['lids'][c]*t)
        for c,e in s.ear.items():
            (f0,p0,w0),(f1,p1,w1)=a['ears'][c],b['ears'][c]; e.flat=f0*(1-t)+f1*t; e.pinch=p1 if t>.5 else p0; e.stretch=w0*(1-t)+w1*t; e.touch=s.obstacles()
            e.refresh()
        return s
    def bow(s,k=1.):
        """on the witness box, ashamed: sitting on the edge, bent forward, head deep down, so that both ears hang freely in front of knees and box.
        k 1 = lowest, 0 = sitting up; from here his eyes and then his head can climb"""
        s.sit(edge=True,lean=5+13*k); s.pose(legL=(-3-13*k,0,2+9*k),legR=(-3-13*k,0,-2-9*k)); s.look(up=-6-48*k); s.gaze(0,-.9*k,lids=.72-.34*k); return s
    def climb(s,t,deep=.62,top=.06):
        """from the bowed head to the open face, t 0..1: first only the eyes climb (until t = .35), then the head follows and the eyes come to rest.
        Go through t in uneven steps with pauses. deep, top: first and last value of bow(). Ends with hang()"""
        g=lambda a,b:(lambda q:q*q*(3-2*q))(min(1,max(0,(t-a)/(b-a)))); e,h=g(0,.35),g(.30,1); s.bow(deep+(top-deep)*h)
        s.gaze(0,-.9*(1-e)+e*(1-.75*h),lids=(.72-.34*deep)*(1-e)+e*(.86-.08*h),brow=.35+.45*e*(1-.5*h)); return s.hang()
    def limp(s,how='sit',edge=False):
        """only a toy: nobody plays him. how: 'sit' (sunk together where he sits; edge as in sit()), 'side' (lying on his left side, face to the
        camera), 'back' (lying on his back, head away from the camera). Ends with hang()"""
        s.gaze(0,0,lids=.80,brow=.1); s.mouth(0)
        if how=='sit':
            s.sit(edge,lean=9,arms=False)
            s.pose(hips=(9,-7,3),neck=(14,-8,0),head=(20,-15,-7),armL=(-9,-4,0),armR=(5,12,0),foreL=(-16,6,0),foreR=(-10,-8,0),legL=(-5,7,9),legR=(-14.5,7,-13))
            s.shift(hips=(0,0,.004))
        else:
            side=how=='side'; s.shift(hips=(-.10,0,.0560) if side else (0,-.10,.0500))
            s.pose(**dict(hips=(0,90,0),neck=(6,-3,0),head=(12,-4,4),armL=(-62,13,0),armR=(-34,16,0),foreL=(-24,14,0),foreR=(-38,-14,0),legL=(48,-3,-6),legR=(26,-3,2),
                    shinL=(26,0,0),shinR=(44,0,0),footL=(14,0,0),footR=(10,0,0)) if side else dict(hips=(-90,0,8),neck=(11,5,6),head=(3,9,16),armL=(16,-62,0),
                    armR=(13,58,0),foreL=(-7,0,0),foreR=(-5,0,0),legL=(90,0,14),legR=(88,0,-18),shinL=(2,0,0),shinR=(4,0,0),footL=(12,0,22),footR=(10,0,-26)))
        return s.hang(apart=0,lay=None if how=='sit' else dict(L=(-12,-95),R=(28,-30)) if how=='side' else dict(L=(48,-25),R=(118,215)))
    def cap(s,centre,radii=(.150,.142,.160),yaw=0.,up=17.,ear_at=(.150,.0,-.020),gap=.0035,face_up=4.,swing=0.,stretch=1.18,press=1.,dangle=1.):
        """he hangs on the back of a child's head like a cap: face backwards, body dangling, his ears pulled round her head over both of hers.
        centre, radii: her head with the hair (an ellipsoid; she looks toward -Y) in the space of his parent, so that he follows if he is a child of
        her head joint; yaw: her turn around z in degrees; up: how high on the back of the head he sits, in degrees; ear_at: her left ear seen from
        the centre; gap: air above the hair; swing: body to his left in degrees; stretch: how much the pulled ears give; press: 1 = the ends lie
        tight on her head (her hands press them), 0 = they hang free; dangle: how much his body follows the weight when her head is tilted (it never
        swings into her back)"""
        P0=s.root.parent; k=s.root.scale[0]; c0=np.asarray(centre,float); r=np.asarray(radii,float); Y=np.array(Matrix.Rotation(math.radians(yaw),3,'Z'))
        a=math.radians(up); d=np.array([0,math.cos(a),math.sin(a)]); p=d/np.linalg.norm(d/r); n=_unit(p/r**2); q=p+n*(gap+.0385*k)
        w=np.array(Matrix.Rotation(math.radians(180+yaw),3,'Z')).T@_unit(np.linalg.inv(np.array(_wm(P0))[:3,:3])@[0,0,1.] if P0 else np.array([0,0,1.]))
        x=min(8.,-math.degrees(math.asin(np.clip(w[1],-1,1)))*dangle); y=math.degrees(math.asin(np.clip(w[0],-1,1)))*dangle+swing*.6
        s.shift(hips=(0,0,0))
        s.pose(hips=(x,y,0),neck=(4-x*.5,-y*.5,0),head=(-4-face_up-x*.5,-y*.5,0),armL=(-8,-9,0),armR=(-8,9,0),foreL=(-14,0,0),foreR=(-10,0,0),legL=(80,0,-3),
                legR=(84,0,3),shinL=(4,0,0),shinR=(9,0,0),footL=(16,0,6),footR=(20,0,-4))
        s.root.rotation_euler=(0,0,math.radians(180+yaw)); s.root.location=(0,0,0); M=(_wm(P0).inverted() if P0 else Matrix.Identity(4))@_wm(s.j['head'])
        s.root.location=Vector((c0+Y@q).tolist())-M@Vector((0,.008,.080))
        old=s.world; hair=sdf.ellipsoid(r+gap*k).rotated((0,0,yaw)).at(c0); s.world=[(hair,P0)] if P0 else [hair]; coll=s.obstacles()
        child,mine=coll[-1],[o for o in coll[:-1]]; s.world=old; H=np.array((_wm(P0).inverted() if P0 else Matrix.Identity(4))@_wm(s.j['head'])); Hi=np.linalg.inv(H)
        g=_unit(H[:3,:3].T@np.array([0,0,-1.]))
        for c in 'LR':
            e=s.ear[c]; w=np.array(ear_at,float)*[-1 if c=='L' else 1,1,1]; w=w/np.linalg.norm(w/(r+gap*k)); w=Y@w+c0; t=Hi[:3,:3]@w+Hi[:3,3]; m=48
            u=np.linspace(0,1,m)[:,None]; root=np.array(s.j[f'ear{c}1'].location); Q=root*(1-u)+t*u+np.array([e.side,0,0])*np.sin(u*np.pi)*.05
            for _ in range(260):      # pull the string tight over both heads
                Q[1:-1]=(Q[:-2]+Q[2:])*.5
                for o in (child,mine[0]): Q=Q+_push(o,Q,np.full(m,.0022 if o is child else .0015)*np.clip(np.arange(m)/5.,0,1)-.02*(np.arange(m)<4))
                Q[0],Q[-1]=root,t
            l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]; z=(np.arange(EM)+.5)*EL/EM*stretch
            D=np.stack([np.interp(np.minimum(z+.004,l[-1]),l,Q[:,i])-np.interp(np.minimum(z,l[-1])-.004,l,Q[:,i]) for i in range(3)],1); D=_unit(D)
            D[z>l[-1]-.004]=_unit(D[np.flatnonzero(z<=l[-1]-.004)[-1]]*.6+g*.8); e.pinch=None; e.stretch=stretch; e.touch=[child,mine[0]]
            y,z_=ear_at[1]-.010,ear_at[2]-.90*(EL*stretch*k-l[-1]); b=r+gap*k
            v=Y@np.array([(-1 if c=='L' else 1)*b[0]*math.sqrt(max(.02,1-(y/b[1])**2-(z_/b[2])**2)),y,z_])+c0; v=Hi[:3,:3]@v+Hi[:3,3]
            s.fall(c,D[0],g*.7,1.5,pins=[(min(l[-1]/stretch,.285),t,14.),(EL,v,3.*press)],coll=[child,mine[0]],start=D,lie=3.,gap=.0022); e.refresh()
        return s
    def _mouth(s,lip,head):
        """upper lip = the two arms of the Y; below it a small opening whose lower lip and chin sink. The skin around it is made finer, so that it
        can really open"""
        import bmesh; o=s.p['head']; b=bmesh.new(); b.from_mesh(o.data)
        E=[e for e in b.edges if all(abs(v.co.x)<.0115 and .0215<v.co.z<.0375 and v.co.y<-.04 for v in e.verts)]
        bmesh.ops.subdivide_edges(b,edges=E,cuts=3,use_grid_fill=True); n0=len(o.data.vertices); b.to_mesh(o.data); b.free()
        V=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',V); s.hv=V.reshape(-1,3).copy()
        s.hv[n0:]=s.nh.project(s.hv[n0:].astype(float),4,max_step=.002)
        n=41; s.lipx=t=np.linspace(-1,1,n); s.lipP,N=s.front(t*.0118,s.lipz(t*.0118)); s.add('lip_up',thread('lip',s.lipP+N*.0004,.00062,lip,head)); m=9
        s.gum=s.add('mouth',mesh('mouth',np.zeros((n*m,3)),np.array([(j*n+i,(j+1)*n+i,(j+1)*n+i+1,j*n+i+1) for j in range(m-1) for i in range(n-1)]),
                mat('wool','#54282a',scale=30.),head))
        s.liplow=s.add('lip_low',mesh('lip_low',*yarns(s.lipP[None],.00062,(0,1,.2),seg=6),lip,head))
        X,Z=np.linspace(-.014,.014,15),np.linspace(.0165,.0365,21); s.lipy=np.array([s.front(X,np.full(15,k))[0][:,1] for k in Z],np.float32); s.mouth(0)
    tall=1.      # height of the open mouth; the witness speaks with 1.5, so that a phone shows it
    lipz=staticmethod(lambda x:.0342-.0050*np.sin(np.minimum(np.abs(x)/.0118,1)*np.pi/2)**1.3+.0012*np.abs(x/.0118)**6)
    def mouth(s,k=0.,wide=0.):
        """speak: k 0..1 opens the little mouth under the Y (up to 7 mm), wide -1..1 makes it narrow (o, u) or broad (i, e)"""
        k=float(np.clip(k,0,1)); g=lambda q:np.clip(q,0,1)**2*(3-2*np.clip(q,0,1)); sink=lambda x,z:.0050*s.tall*np.exp(-(x/.0120)**2)*g((s.lipz(x)-z)/.0040)*g((z-.004)/.014)
        w=.0118*(.56+.14*wide-.05*k)*(.5+.5*s.tall); drop=lambda x:(g(k*1.8)*np.maximum(s.lipz(x)-s.lipz(w),0)+(.0048-.0008*wide)*s.tall*k*np.sqrt(np.clip(1-(x/w)**2,0,1)))*(np.abs(x)<w)
        m=9
        def skin(x,z):      # y of the skin after the chin has sunk
            q=z
            for _ in range(5): q=z+k*sink(x,q)
            return cv2.remap(s.lipy,((x+.014)/.002).astype(np.float32),((q-.0165)/.001).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        x=s.lipP[:,0]; u=np.linspace(0,1,m)[:,None]; X=np.broadcast_to(x,(m,len(x))); Z=s.lipz(x)-u*drop(x); Y=skin(X,Z)
        G=np.stack([X,Y+.0034*np.sqrt(np.sin(u*np.pi).clip(0))*drop(x)/.0074+(.0010 if k<.02 else 0),Z],-1)
        f=lambda o,V:(o.data.vertices.foreach_set('co',V.astype(np.float32).ravel()),o.data.update())
        f(s.gum,G.reshape(-1,3)); f(s.liplow,yarns(np.stack([x,Y[-1]-.0004,Z[-1]],1)[None],.00062,(0,1,.2),seg=6)[0]); V=s.hv.copy()
        q=np.flatnonzero((V[:,1]<-.020)&(V[:,2]<.036)); x,z=V[q,0],V[q,2]-k*sink(V[q,0],V[q,2]); V[q,2]=z
        V[q,1]+=.0060*g((np.minimum(s.lipz(x)-z,z-s.lipz(x)+drop(x))+.0003)/.0009)*(drop(x)>.0004); f(s.p['head'],V); s.open=k; return s

def rabbit(parent=None,loc=(0,0,0),rot=(0,0,0),scale=1.,fuzz=1.):
    """the witness. fuzz: amount of the short fluff (1 = as filmed)"""
    R=Rabbit('rabbit',parent,loc,rot,scale); R.b={}; R.ear={}; R.lids={}; R.eyelid={}; R.open=0.; R.shake=None; R.ground(0.); skin=cotton(GREY)
    pink=cotton(PINK,mix(PINK,'#ffffff',.35),mix(PINK,'#5a4040',.4),key='p'); white,dark,grey=yarn(YARN),yarn(DARK),yarn('#8f8c8a')
    fz=lambda o,n,L=.0019,c='#c6c9cb',seed=0,**k: fluff(o,int(n*2.2*fuzz),L,.00009,c,seed,spread=.9,curl=1.6,lift=.45,pts=4,vary=.3,**k)
    grime=lambda f:(lambda P:np.clip(-f(P)/.0030-.15,0,1)); worn=lambda seed,wave=.03,b=0.:(lambda P:np.clip(lumps(seed,wave,.6)(P)*.7+b,0,1))
    def sew(k,C,N,r,m,parent,**q): V,F=yarns(C,r,N,**q); return R.add(k,mesh(k,V,F,m,parent))
    # ---- body
    hips=R.joint('hips'); nb=_body_node(); R.nb=nb; body=R.add('body',solid('body',nb,skin,.0026,hips,attrs=dict(blush=grime(nb.f),paint=worn(3))))
    fz(body,2600,seed=1,flow=(0,0,-.8))
    a=np.radians(np.linspace(-62,68,60)); P,N=hit(nb,(0,.002,.075),np.stack([a*0,-np.cos(a),np.sin(a)],1))
    sew('seam_front',*along(P,N,.0060,.0050,72,.0008,seed=1,on=nb),.00046,white,hips)
    a=np.radians(np.linspace(118,238,60)); P,N=hit(nb,(0,.002,.075),np.stack([a*0,-np.cos(a),np.sin(a)],1))
    sew('seam_back',*along(P,N,.0068,.0054,64,.0008,seed=2,on=nb),.00046,white,hips)
    # an old tear, closed by somebody who could not sew
    t=np.linspace(0,1,24); P,N=hit(nb,np.stack([-.0165-.0170*t,t*0-.14,.0640-.0165*t+.0030*np.sin(t*3.1)],1),(0,1,0))
    sew('scar',*along(P,N,.0029,.0062,82,.0010,seed=8,jit=.22,on=nb),.00050,yarn('#d3c6b2'),hips); R.add('tear',thread('tear',P+N*.0002,.00050,dark,hips))
    tail=R.joint('tail','hips',(0,.045,.026)); o=R.add('tail',ball('tail',.0105,cotton(FADE),tail,seg=20))
    fluff(o,int(1500*fuzz),.0105,.00016,'#ebe8e0',7,spread=.45,curl=.7,vary=.25)
    # ---- neck and head
    R.joint('neck','hips',(0,.002,.150)); head=R.joint('head','neck',(0,0,.0095)); nh=_head_node(); R.nh=nh
    h=R.add('head',solid('head',nh,skin,.0022,head,attrs=dict(blush=lambda P:np.maximum(grime(nh.f)(P),.8*np.exp(-(((np.abs(P[:,0])-EX)/.0125)**2+((P[:,
            2]-EZ+.002)/.0125)**2))*(P[:,1]<0)),paint=worn(5))))
    fz(h,3000,seed=2,flow=lambda P:np.stack([P[:,0]*6,P[:,1]*0+.3,(P[:,2]-.06)*3-.3],1),keep=lambda P:~((P[:,1]<-.030)&(np.hypot((np.abs(P[:,0])-EX)/.012,(P[:,2]-EZ)/.012)<1)))
    a=np.radians(np.linspace(9,212,90)); P,N=hit(nh,(0,.006,.070),np.stack([a*0,-np.cos(a),np.sin(a)],1)); k=P[:,2]>.0560; k[45:]=True
    sew('seam_head',*along(P[k],N[k],.0056,.0050,76,.0008,seed=3,on=nh),.00046,white,head)
    front=lambda x,z:hit(nh,np.stack([np.atleast_1d(np.asarray(x,float)),np.full(np.size(x),-.16),np.broadcast_to(np.asarray(z,float),(np.size(x),))],1),(0,1,0))
    # ---- eyes: beads that can slide in soft hollows, lids of the same cloth
    for s in (-1,1):
        c='RL'[s>0]; y=front(s*EX,EZ)[0][0,1]; e=R.joint('eye'+c,'head',(s*EX,y+.0006,EZ),(0,0,s*16))
        R.add('eye'+c,ball('eye',.0088,plastic('#0b0807',.06,.6),e,seg=30)); R.joint('lid'+c,'head',(s*EX,y+.0006,EZ))
        R.eyelid[c]=Lid(R,c,skin,yarn('#3b3633'),grey,lambda o:fz(o,110,seed=9))
        bx,bz=s*(EX-.0015),EZ+.0205; b=R.joint('brow'+c,'head',(bx,front(bx,bz)[0][0,1],bz)); x=np.linspace(-.0090,.0090,18)
        P,N=front(bx+x,bz+.0020*np.cos(x/.0090*1.5)-s*x*.27-.0016*np.clip(s*x/.009,0,1)**2); P=P+N*.0004-np.array(R.rest['brow'+c][0])
        R.add('brow'+c,thread('brow',P,.00085,dark,b))
    # ---- nose of pink silk stitches, the Y, a little mouth
    y0=front(0,.0510)[0][0,1]; nose=R.joint('nose','head',(0,y0,.0510))
    R.add('nose',solid('nose',_b(_e((.0066,.0046,.0030),(0,0,.0012)),_e((.0030,.0040,.0036),(0,.0002,-.0024)),k=.005),mat('wool',NOSE,scale=28.,bump=.4),.0008,nose))
    K=9; C=[]
    for i in np.linspace(-1,1,17):
        t=np.linspace(0,1,K); X=i*.0062*(1-.74*t); Z=.0040-.0008*i*i-t*(.0086-.0046*abs(i)**1.3)
        C.append(np.stack([X,-.0052*np.sqrt(np.clip(1-(X/.0082)**2-(Z/.0068)**2,.05,1))-.0002,Z],1))
    sew('nose_silk',np.array(C),(1,0,0),.00052,yarn(NOSE),nose,turn=1.6)
    R.front=front; R.eg=(np.linspace(EX-.005,EX+.005,7),np.linspace(EZ-.005,EZ+.005,7),None)
    R.eg=R.eg[:2]+(np.array([front(np.full(7,x),R.eg[1])[0][:,1] for x in R.eg[0]]),); R.ey=float(R.eg[2][3,3]); lip=yarn('#6e4c4c')
    P,N=front(np.zeros(12),np.linspace(.0470,.0345,12)); R.add('y_line',thread('y_line',P+N*.0004,.00062,lip,nose,loc=tuple(-np.array(R.rest['nose'][0]))))
    R._mouth(lip,head)
    # ---- limbs
    for s in (-1,1):
        c='RL'[s>0]; a=R.joint('arm'+c,'hips',(s*.0385,.002,.1450))
        limb=lambda k,P,A,B,j,n,tip,seed,flow=(0,0,-.8),b=0.: fz(R.add(k+c,pillow(k,P,A,B,skin,j,pleat=.035,tip=tip,seed=seed+s,attrs=dict(paint=worn(seed+s,b=b)))[0]),
                n,seed=seed+s,flow=flow)
        limb('uparm',[(0,0,.008),(s*.003,0,-.012),(s*.008,0,-.036),(s*.009,0,-.068)],[.0095,.0130,.0152,.0118],[.0140,.0150,.0142,.0108],a,500,(.010,.010),12)
        f=R.joint('fore'+c,'arm'+c,(s*.009,0,-.0590))
        limb('forearm',[(0,0,.009),(0,-.0005,-.012),(0,-.001,-.030),(0,-.002,-.044),(0,-.003,-.060),(0,-.003,-.080)],[.0118,.0140,.0130,.0146,.0182,.0180],
                [.0108,.0136,.0120,.0122,.0132,.0130],f,600,(.010,.021),14,b=.15)
        q=R.joint('thumb'+c,'fore'+c,(-s*.0105,-.0060,-.0500))
        limb('thumb',[(0,.003,.003),(-s*.0035,-.003,-.005),(-s*.0050,-.0055,-.0125),(-s*.0050,-.0060,-.0190)],[.0062,.0066,.0062,.0060],[.0060,.0064,.0060,.0058],q,120,
                (.005,.007),40,b=.15)
        C=[]; 
        for x in (-.0058,.0002,.0062):
            t=np.linspace(-.55,1.0,11); C.append(np.stack([x*(1+.12*np.cos(t)),-.0030-.0136*np.cos(t)*np.sqrt(1-(x/.0205)**2),-.0655-.0128*np.sin(t)*(1-(x/.02)**2)],1))
        sew('toes'+c,np.array(C),(1,0,0),.00042,dark,f)
        l=R.joint('leg'+c,'hips',(s*.0330,-.0240,.0200),(0,0,s*9))
        limb('thigh',[(0,.010,0),(0,-.012,.001),(0,-.034,.001),(0,-.066,0)],[.0170,.0200,.0198,.0150],[.0160,.0182,.0178,.0135],l,700,(.012,.012),18,(0,-.8,-.3))
        k=R.joint('shin'+c,'leg'+c,(0,-.0570,0))
        limb('shin',[(0,.010,0),(0,-.014,0),(0,-.032,0),(0,-.052,0)],[.0150,.0168,.0150,.0140],[.0135,.0162,.0145,.0130],k,500,(.012,.004),20,(0,-.8,-.3))
        t=R.joint('foot'+c,'shin'+c,(0,-.0500,0))
        o=R.add('foot'+c,solid('foot',Soft(sdf.intersect(_b(_e((.0165,.0150,.0190),(0,.002,.002)),_e((.0180,.0110,.0220),(0,-.002,.034)),k=.02),
                sdf.rounded_box((.05,.05,.09),0,(0,.0385,0)),k=.006),lumps(31+s,.03,.0007)),skin,.0024,t,attrs=dict(paint=worn(25+s,b=.1))))
        fz(o,600,seed=22+s,flow=(0,0,.8))
        o=R.add('sole'+c,ball('sole',(.0128,.0030,.0270),pink,t,(0,-.0112,.0210),(4,0,0),seg=28)); a=np.linspace(0,2*np.pi,60)
        P=np.stack([.0126*np.sin(a),a*0-.0126+.0018*np.cos(a)*0,.0210+.0266*np.cos(a)],1)
        sew('sole_st'+c,*along(P,np.tile([0,-1.,0],(60,1)),.0052,.0036,68,.0009,sink=.0012,seed=50+s),.00038,white,t)
    # ---- ears
    rc=sdf.round_cone; R.own=[('head',nh.b),('hips',nb.b)]
    for s in (-1,1):
        c='RL'[s>0]
        R.own+=[('arm'+c,rc((0,0,-.006),(s*.009,0,-.055),.0155,.0158)),('fore'+c,rc((0,0,-.006),(0,-.003,-.063),.0150,.0172)),
                ('leg'+c,rc((0,-.008,0),(0,-.052,0),.0200,.0190)),('shin'+c,rc((0,-.006,0),(0,-.046,0),.0180,.0160)),('foot'+c,rc((0,0,.002),(0,-.002,.036),.0170,.0165))]
    for s in (-1,1): R.ear['RL'[s>0]]=Ear(R,s,fuzz)
    m=EM; l=EL/m; q=np.linspace(0,EL,m*20+1); w=np.zeros((len(q),EN)); k=q/(EL/EN)-.5; i=np.clip(np.floor(k).astype(int),0,EN-2); f=np.clip(k-i,0,1)
    w[np.arange(len(q)),i]=1-f; w[np.arange(len(q)),i+1]=f; fit=np.cumsum((w[1:]+w[:-1])*.5*(q[1]-q[0]),0)[19::20]
    pick=np.array([np.exp(-(((np.arange(m)+.5)*l-(j+.5)*EL/EN)/(l*1.2))**2) for j in range(EN)]); pick/=pick.sum(1,keepdims=True)
    for e in R.ear.values(): e.fit,e.pick=fit,pick
    return R.gaze().hang()
def cap(R,head_centre,**k):
    """hang the rabbit R on the back of a child's head like a cap; see Rabbit.cap for the options"""
    return R.cap(head_centre,**k)
