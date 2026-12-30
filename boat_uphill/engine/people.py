"""people.py - the twelve in the screening room, carved from lindenwood with a knife and a gouge, then painted.
    p=Person('client',parent,loc,rot); p.act(t,...)        a person looks toward -Y; loc = the place of the chair on the floor (middle of the seat)
    act(t, sway, look, tilt, nod, lean, cup) and, if wanted: blink 0..1 (None: by itself), brow -1 worried .. +1 raised, calm 0..1 (breath),
        press 0..1 (director: right forefinger on the orange key), hood 0..1 (director: half up .. up), hand 0..1 (friend: hand before the mouth; None: comes with the lean), point 0..1 (rider: free hand shows upward)
    python people.py OUT.jpg [scale] [kinds]     test sheet"""
import inspect,glob
from figure import *; import kit
S=sdf
KINDS=['client','perm','beanie','elder','director','friend','rider','guard','mop','granny','student','office']
READY=['client','director','friend','perm','beanie','elder','rider','guard','mop','granny','student','office']
SEAT=.45      # height of the folding chairs
SIZE=dict(client=1.,perm=.95,beanie=1.,elder=.97,director=.90,friend=1.10,rider=1.01,guard=1.03,mop=.94,granny=.86,student=.93,office=.99)
class Memo:
    """what the knife has cut is kept in build/ (cast_*.npz) and is cut again only when the source changes"""
    A=None; rec=False
    def start(s,kind):
        src=open(__file__).read().split('# ===== the '+'twelve')[0]+inspect.getsource(getattr(Person,'_'+kind))+''.join(map(inspect.getsource,(Person.ring,Person.laptop,Person.line2,carve,normals,rng,tris,tube,bez,lathe)))+open(S.__file__).read()+open(meshing.__file__).read(); s.head=f'{BUILD}/cast_{os.path.splitext(os.path.basename(__file__))[0]}_{kind}_'; s.path=s.head+f'{zlib.crc32(src.encode()):08x}.npz'; s.A=[]; s.i=0
        try:
            with np.load(s.path) as z: n=z['n']; s.A=[[z[f'{i}_{j}'] for j in range(k)] for i,k in enumerate(n)]
        except Exception: s.A=[]
        s.rec=not s.A
    def __call__(s,f):
        if s.A is not None and not s.rec: s.i+=1; return s.A[s.i-1]
        r=[np.asarray(q) for q in f()]; r=[q.astype(np.float32) if q.dtype.kind=='f' else q.astype(np.int32) for q in r]
        if s.A is not None: s.A.append(r)
        return r
    def stop(s):
        if s.rec:
            tmp=f'{s.path}.{os.getpid()}.npz'; np.savez(tmp,n=np.array([len(a) for a in s.A]),**{f'{i}_{j}':q for i,a in enumerate(s.A) for j,q in enumerate(a)}); old=[p for p in glob.glob(s.head+'*.npz') if p!=s.path and p.count('.')==1]; os.replace(tmp,s.path)
            for p in old:
                try: os.remove(p)
                except OSError: pass
        s.A=None; s.rec=False
memo=Memo()
# ================= shapes =================
class Fn(S.SDF):
    """a shape from a function of the points; lo, hi: the box it lies in"""
    def __init__(s,f,lo=(-2,)*3,hi=(2,)*3): s.f,s.lo,s.hi=f,np.array(lo,float),np.array(hi,float)
    def distance(s,p): return s.f(p)
    def bounds(s): return s.lo,s.hi
def half(p,n):
    """all that lies behind the plane through p (n points out of it)"""
    p=np.array(p,float); n=np.array(n,float); n/=np.linalg.norm(n); return Fn(lambda q:(q-p)@n)
def prism(P,ax='y',both=False):
    """a flat outline, seen from the front (ax y: points x,z), the side (x: y,z) or above (z: x,y), endless in depth"""
    P=np.array(P,float); i=dict(x=[1,2],y=[0,2],z=[0,1])[ax]
    def f(p):
        q=p[:,i]; q=np.stack([np.abs(q[:,0]),q[:,1]],1) if both else q; d=np.full(len(q),1e9); s=np.ones(len(q))
        for a,b in zip(P,np.roll(P,-1,0)): e=b-a; w=q-a; v=w-np.clip(w@e/(e@e),0,1)[:,None]*e; d=np.minimum(d,(v*v).sum(1)); A,B,C=q[:,1]>=a[1],q[:,1]<b[1],e[0]*w[:,1]>e[1]*w[:,0]; s=np.where((A&B&C)|~(A|B|C),-s,s)
        return s*np.sqrt(d)
    return Fn(f)
def oval(x,z,rx,rz,n=20): a=np.arange(n)*2*np.pi/n; return np.stack([x+rx*np.cos(a),z+rz*np.sin(a)],1)
def panel(base,P,lift,both=False,side='front',k=.005,deep=.03):
    """a piece of cloth on a body: outline P as seen from the front (or back), `lift` metres proud of the body"""
    P=np.array(P,float); g=-1 if side=='front' else 1; n=S.intersect(S.intersect(S.Offset(base,lift),prism(P,'y',both),k=k),S.subtract(half((0,g*.01,0),(0,-g,0)),S.Offset(base,-deep)),k=0); lo,hi=[np.array(q) for q in base.bounds()]; m=lift+.006; x=np.abs(P[:,0]).max()
    lo=np.array([-x if both else max(lo[0]-m,P[:,0].min()),lo[1]-m if g<0 else -.012,max(lo[2]-m,P[:,1].min())]); hi=np.array([x if both else min(hi[0]+m,P[:,0].max()),hi[1]+m if g>0 else .012,min(hi[2]+m,P[:,1].max())]); return Fn(n.distance,lo-.002,hi+.002)
def groove(node,u,amp):
    """gouge marks: u(points) counts the strands, a sharp valley at every whole number"""
    lo,hi=node.bounds(); return Fn(lambda p:node.distance(p)+amp*(1-np.abs(np.sin(np.pi*u(p)))),lo,hi)
def strands(node,c,axis,n,amp,seed=0,twist=0.,fade=.035,wob=.0):
    """n strands that run out from an axis through c: hair from the crown, ribs of a cap. twist: turn per metre"""
    c=np.array(c,float); a=np.array(axis,float); a/=np.linalg.norm(a); u=np.cross(a,(0,0,1) if abs(a[2])<.9 else (1,0,0)); u/=np.linalg.norm(u); v=np.cross(a,u); w=np.concatenate([[0],np.cumsum(.55+.9*rng('strand',seed).random(n))]); w/=w[-1]; lo,hi=node.bounds()
    def f(p): q=p-c; x,y,z=q@u,q@v,q@a; h=np.hypot(x,y); g=np.interp(((np.arctan2(y,x)+twist*z+wob*np.sin(z*60))/(2*np.pi))%1.,w,np.arange(n+1)); return node.distance(p)+amp*np.clip(h/fade,0,1)*(1-np.abs(np.sin(np.pi*g)))
    return Fn(f,lo,hi)
def folds(node,L,amp=.007,w=.010):
    """folds of cloth, clear cuts across a sleeve or a leg: L = [(point, direction)]: a groove along the plane through the point, deepest there"""
    L=[(np.array(p,float),np.array(n,float)/np.linalg.norm(n)) for p,n in L]; lo,hi=node.bounds()
    def f(p):
        d=node.distance(p)
        for q,n in L: v=p-q; h=v@n; r=np.linalg.norm(v-h[:,None]*n,axis=1); d=d+amp*np.clip(1-np.abs(h)/w,0,1)*np.clip(1.25-r/.075,0,1)
        return d
    return Fn(f,lo,hi)
cone=S.round_cone
def sym(n,k=.02): return S.SymmetricX(n,k)
class Curls(S.SDF):
    """many small round knobs, each with a carved snail on it (a permanent wave)"""
    def __init__(s,C,R,N,k=.010,amp=.0045,pitch=.0088):
        from scipy.spatial import cKDTree
        s.C,s.R,s.N=np.array(C),np.array(R),np.array(N); s.t=cKDTree(s.C); s.k,s.a,s.p=k,amp,pitch; u=np.cross(s.N,(.3,.2,1.)); s.U=u/np.linalg.norm(u,axis=1)[:,None]; s.W=np.cross(s.N,s.U)
    def distance(s,p):
        d,i=s.t.query(p,4,workers=2); e=d-s.R[i]; j=np.take_along_axis(i,e.argmin(1)[:,None],1)[:,0]; m=e[:,0]
        for c in range(1,4): h=np.clip(.5+.5*(m-e[:,c])/s.k,0,1); m=m+(e[:,c]-m)*h-s.k*h*(1-h)
        n=np.flatnonzero(np.abs(m)<.018); j=j[n]; q=p[n]-s.C[j]; x,y=(q*s.U[j]).sum(1),(q*s.W[j]).sum(1); r=np.hypot(x,y); m[n]+=s.a*np.clip(r/.010,0,1)*(1-np.abs(np.sin(np.pi*(r/s.p+np.arctan2(y,x)/(2*np.pi))))); return m
    def bounds(s): m=s.R.max()+.004; return s.C.min(0)-m,s.C.max(0)+m
# ================= pieces =================
_G={}      # points and triangles of the finished pieces, for the inlays
def ridge(V,T,a=.20,b=.46):
    """sharp outer edges of a piece 0..1: there the paint is rubbed off first"""
    N=normals(V,T); i=np.concatenate([T[:,0],T[:,1],T[:,2]]); j=np.concatenate([T[:,1],T[:,2],T[:,0]]); d=V[j]-V[i]; c=-(N[i]*d).sum(1)/(np.linalg.norm(d,axis=1)+1e-12); n=np.bincount(i,minlength=len(V))+1e-9; h=np.bincount(i,c,len(V))/n; h=.5*h+.5*np.bincount(i,h[j],len(V))/n; h=np.clip((h-a)/(b-a),0,1); return h*h*(3-2*h)
GRAIN=dict(client=1.,director=1.,friend=1.08,perm=1.10,beanie=1.12,elder=1.12)      # how coarse the mesh of a figure may be: the client and the director are seen close up, the rest only from afar
_fine=[1.]
def cutmesh(node,cell,plain=True): d=meshing.mesh_sdf(node,cell=cell*(_fine[0] if plain else 1.)); return d.vertices,d.tris      # strands and ribs stay fine
def part(name,node,material,cell=.008,cut=.055,k=.96,parent=None,seed=None,worn=.9,loc=(0,0,0),rot=(0,0,0),raw=None,flip=False,amount=None):
    """a carved and painted piece (like kit.solid, but the paint also goes off at the outer edges)"""
    def make():
        V,T=raw() if raw else cutmesh(node,cell,bool(cut))
        if flip: V,T=V*np.array([-1,1,1]),T[:,::-1]
        e=np.zeros(len(V))
        if cut: V,e=carve(V,T,cut,k,seed if seed is not None else name,amount=amount); e=e if amount is None else e*amount(V)
        return V,T,np.maximum(e,worn*ridge(V,T)) if worn else e
    V,T,e=memo(make); o=mesh(name,V,T,material,parent,attrs={'edge':e},loc=loc,rot=rot); _G[o.name]=(V.astype(float),T); return o
def on(node,x,z,back=False):
    """where the line of sight from the front (back) meets a body, and which way the surface looks there"""
    def f(): X,Z=np.broadcast_arrays(np.atleast_1d(np.asarray(x,float)),np.atleast_1d(np.asarray(z,float))); g=1. if back else -1.; p,_=node.raycast(np.stack([X,np.full(len(X),g*.6),Z],1),np.tile((0,-g,0.),(len(X),1)),2.,48,1e-4); return p,node.normal(p,1e-3)
    p,n=memo(f); return p.astype(float),n.astype(float)
def studs(name,L,material,parent,seg=14):
    """buttons, pearls, dots: L = [(point, normal, radius, height)] turned discs that sit in the surface"""
    A=[]
    for p,n,r,h in L: n=np.array(n,float); n/=np.linalg.norm(n); u=np.cross(n,(0,0,1) if abs(n[2])<.9 else (1,0,0)); u/=np.linalg.norm(u); V,F=lathe(None,[(.00002,-h),(r*.96,-h),(r,h*.35),(r*.86,h),(r*.5,h*.86),(.00002,h*.8)],seg=seg); A.append((np.asarray(p)+V@np.stack([u,np.cross(n,u),n]),F))
    return mesh(name,*join(A),material,parent)
def balls(name,L,material,parent,seg=12):
    """pearls: L = [(point, radius)]"""
    a=np.linspace(-np.pi/2+.02,np.pi/2-.02,8); return mesh(name,*join([(np.asarray(p)+V,F) for p,r in L for V,F in [lathe(None,np.stack([r*np.cos(a),r*np.sin(a)],1),seg=seg)]]),material,parent)
def dots(o,r,gap,material,parent,seed=0,where=None,h=.0016,seg=10):
    """small inlaid discs all over a finished piece"""
    V,T=_G[o.name]; N=normals(V,T); q=rng('dots',seed); L=[]; C=np.zeros((0,3)); ok=np.ones(len(V),bool) if where is None else where(V)
    for i in q.permutation(len(V)):
        if ok[i]: C=np.vstack([C,V[i]]); ok&=((V-V[i])**2).sum(1)>gap*gap; L.append((V[i],N[i],r*(.8+.4*q.random()),h))
    return studs(o.name+'dots',L,material,parent,seg)
# ================= paint =================
def paint(c,wear=.34,wood_='#a88560',**k): return wood(wood_,c,wear=wear,**{**dict(tone=.26,fine=.12,rough=.66,scale=1.25,key='paint'),**k})
def hairs(c,wear=.10): return paint(c,wear,rough=.46,spec=.45,tone=.34,scale=2.)
def more(m):
    """opens a finished material again"""
    N=Net.__new__(Net); N.m=m; N.t=m.node_tree; N.n=N.t.nodes; N.b=N.n['Principled BSDF']; N.out=N.n['Material Output']; return N
def skin(c='#cfa37d',blush=.30,nose=.0,key='skin'):
    """bare oiled lindenwood with a little red rubbed into cheeks and nose (places in the space of the head)"""
    k=('skin',c,blush,nose,key)
    if k in kit._M: return kit._M[k]
    N=more(wood(c,tone=.17,fine=.08,rough=.50,scale=1.4,bump=.18,key=k)); b=N.b.inputs['Base Color'].links[0].from_socket; v=N.node('VectorMath',{0:N.n.new('ShaderNodeTexCoord').outputs['Object']},operation='ABSOLUTE')
    for p,r,a in (((.054,.083,.066),.034,blush),((.0,.128,.101),.024,nose),((.092,.0,.100),.045,blush*.6)):
        if a: b=N.mixc(N.math('MULTIPLY',N.step(N.node('VectorMath',{0:v,1:p},out='Value',operation='DISTANCE'),r,r*.25),a),b,lin('#b34a35'))
    N.t.links.new(b,N.b.inputs['Base Color']); kit._M[k]=N.m; return N.m
def shine(color,k_=.10,rough=.02,clear=False,key=None):
    """a glossy skin over a dark body (visor) or over nothing (the lens of glasses): it mirrors the screen but throws no shadow"""
    k=('shine',color,k_,rough,clear,key)
    if k in kit._M: return kit._M[k]
    N=Net('shine'); f=N.math('ADD',N.math('MULTIPLY',N.node('LayerWeight',{0:.32}),.9),k_,clamp=True); a=N.node('BsdfTransparent',{0:lin(color)}) if clear else N.node('BsdfDiffuse',{0:lin(color)}); m=N.node('MixShader',{0:f,1:a,2:N.node('BsdfGlossy',{0:(1.,1.,1.),1:rough})}); N.t.links.new(m,N.out.inputs[0]); kit._M[k]=N.m; return N.m
# ================= the puppet =================
LIMB=('up','fore','hand','thigh','shin','foot')
BODY=dict(client=dict(wide=.90,arms=(.255,.238)),director=dict(wide=.76,arms=(.232,.212)),friend=dict(wide=.80,arms=(.290,.270),legs=(.395,.385)),perm=dict(wide=.86,arms=(.245,.225)),beanie=dict(wide=.94,arms=(.262,.242)),elder=dict(wide=.84,arms=(.25,.235)),rider=dict(wide=.92,arms=(.255,.24)),guard=dict(wide=1.02,arms=(.26,.24)),mop=dict(wide=.86,arms=(.245,.228)),granny=dict(wide=.80,arms=(.235,.215)),student=dict(wide=.80,arms=(.24,.225)),office=dict(wide=.90,arms=(.258,.24)))
class Person:
    def __init__(s,kind,parent=None,loc=(0,0,0),rot=(0,0,0),sitting=True):
        s.kind,s.sitting=kind,sitting; k=s.k=SIZE[kind]; s.f=Figure(kind,parent,loc,rot,k=k,**BODY[kind]); s.lids=[]; s.brows=[]; s.hs=1.12
        s.q=dict(y=.05,hips=4.,chest=4.,neck=2.,head=-12.,feet=(.12,-.44),toe=8.,heel=0.,rest=(.0,.262),knee=(.1,-.3,1.),breath=3.4+1.3*rng(kind,'b').random(),ph=rng(kind,'p').random())
        for c,g in (('L',1),('R',-1)): s.f.sh[c]=Vector((g*.185*s.f.w,.004,.402))
        _fine[0]=GRAIN.get(kind,1.20); memo.start(kind); getattr(s,'_'+kind)(); memo.stop(); s.eyes=joint(s.f.head,(0,-.10,.115),name=kind+'eyes'); s.act(0.)
    def j(s,where): f=s.f; return getattr(f,where) if hasattr(f,where) else f.p[where]
    def put(s,where,node,material,cell=.008,cut=.055,k=.96,only='LR',**kw):
        """a carved piece on a joint; a limb without L/R: both sides"""
        if where in LIMB:
            c_=[]; raw=lambda:c_[0] if c_ else (c_.append(cutmesh(node,cell,bool(cut))) or c_[0]); return [part(f'{s.kind}_{where}{c}',None,material,cell,cut,k,s.f.p[where+c],raw=raw,flip=c=='R',**kw) for c in only]
        return part(f'{s.kind}_{where}',node,material,cell,cut,k,s.j(where),**kw)
    def line(s,where,node,P,r,material,lift=0.,n=14,back=False,seg=6):
        """a thin inlaid line over a body, P = [(x,z)] seen from the front"""
        Q=bez([(x,0,z) for x,z in P],n); p,N=on(node,Q[:,0],Q[:,2],back); return mesh(f'{s.kind}_line',*tube(None,p+N*lift,r,seg=seg),material,s.j(where))
    def buttons(s,where,node,P,r,h,material,back=False): X=np.array(P,float); p,n=on(node,X[:,0],X[:,1],back); return studs(f'{s.kind}_buttons',[(a,b,r,h) for a,b in zip(p,n)],material,s.j(where))
    # ----- head -----
    def face(s,mat,size=1.13,skull=(.087,.100,.112),jaw=(.066,.060,.056),jz=.044,cheek=.0,nose=(.0085,.0145,.036,.020),ear=(.011,.021,.030,14),eye=(.034,.116,.0100,.0120),brow=('#4a3b30',.017,.056,.146,.0064,.0042),mouth=(.047,.020,.0025),lip='#5c3626',thick=.0019,neck=.046,socket=1.,long=0.):
        """a simple head: egg, jaw, nose, ears, inlaid glossy eyes, brows on joints, a closed line for the mouth. returns the shape for hair and hats"""
        f=s.f; f.head.scale=(size,)*3; f.head.location.z=.055+long; K=S.blend(S.ellipsoid(skull,(0,-.008,.112)),S.ellipsoid(jaw,(0,-.106+jaw[1],jz)),k=.05); s.skull=S.ellipsoid(skull,(0,-.008,.112)); s.sk=skull
        if cheek: K=S.blend(K,S.ellipsoid((.024,.018,.020),(.044,-.080,.066)).symmetric_x(),k=.03*cheek)
        ex,ez,rx,rz=eye; Y=on(K,[0,ex],[.118,ez])[0][:,1]; y=Y[0]; r1,r2,L,out=nose; K=S.blend(K,S.blend(cone((0,y+.005,.122),(0,y-out+r2*.5,.120-L),r1,r2),S.sphere(r2*.62,(r2*.78,y-.002,.118-L)).symmetric_x(),k=.010),k=.012)
        if socket: K=S.subtract(K,S.ellipsoid((.024,.013*socket,.0135),(ex+.001,Y[1]-.006,ez+.003)).symmetric_x(),k=.013)
        def seat(V): d=np.clip((np.hypot(np.abs(V[:,0])-ex,V[:,2]-ez)/max(rx,rz)-1.45)/1.2,0,1); u=np.clip(np.linalg.norm(V-(0,y+.001,.116-L),axis=1)/(r2*1.25)-.75,0,1); return np.where(V[:,1]<0,d*d*(3-2*d)*(.15+.85*u*u*(3-2*u)),1.)      # round the eyes and under the nose the wood stays smooth: a clean outline, no pocket
        part(f'{s.kind}_head',K,mat,.0040,.032,.96,f.head,amount=seat)
        if ear:
            a,b,c,g=ear; e=S.subtract(S.ellipsoid((a,b,c)),S.ellipsoid((a*.8,b*.55,c*.62),(a*.95,-b*.12,.002)),k=.004).rotated((0,0,-g)).at((skull[0]+a*.35,.004,.102)); c_=[]; raw=lambda:c_[0] if c_ else (c_.append(cutmesh(e,.0036)) or c_[0])
            for fl in (0,1): part(f'{s.kind}_ear',None,mat,.0036,.020,.9,f.head,raw=raw,flip=fl)
        s.face_=K; X=[]
        if brow: c,x0,x1,z,r1,r2=brow; X+=[(g*x,z+d) for g in (1,-1) for x,d in ((x0,-.001),(.5*(x0+x1),.0035),(x1,-.003))]
        if mouth: zm,w,cv=mouth; m=np.linspace(-w,w,13); X+=[(x,zm+cv*(x/w)**2*2-cv) for x in m]
        X=[(g*ex,ez) for g in (1,-1)]+X; P,Nn=on(K,[q[0] for q in X],[q[1] for q in X]); black=flat('#130e0b',.07,.35,key='eye'); dot=flat('#f6f1e6',.4,key='eyedot')
        for i,g in enumerate((1,-1)): e=joint(f.head,P[i]+(0,.0040,0),name='eye'); part('eye',S.ellipsoid((rx*1.1,.0090,rz*1.1)),black,.0024,None,parent=e,worn=0); studs('dot',[((.0033,-.0080,.0050),(.2,-1,.35),.0024,.0010)],dot,e,8); s.lids.append(e)
        if brow:
            m_=hairs(c) if isinstance(c,str) else c
            for i,g in enumerate((1,-1)): p,n=P[2+3*i:5+3*i],Nn[2+3*i:5+3*i]; o=p.mean(0); b=joint(f.head,o,name='brow'); s.brows.append((b,g,Vector(o))); part('brow',S.spline_tube(p-o+n*.0015,[r1,(r1+r2)*.54,r2],8),m_,.0030,None,parent=b)
        if mouth: mesh('mouth',*tube(None,P[-13:],np.interp(np.abs(m)/w,[0,.75,1],[thick,thick*.9,thick*.5]),seg=6),flat(lip,.7),f.head)
        if neck: part(f'{s.kind}_neck',S.capsule((0,0,-.05),(0,0,.07+long),neck),mat,.007,.03,.96,f.neck)
        return K
    # ----- hands -----
    def fist(s,mat,c='LR',curl=(16,20,14),grip=None,thumb='side',fat=1.,index=None,skip=(),spread=3.,size=None):
        """a hand: wrist at 0, fingers along -Z, palm toward +Y, thumb of the left one toward -X. grip: radius of what it holds; index: own bend of the forefinger; skip: fingers left out"""
        P=[S.rounded_box((.0365,.0135,.038),.0128,(0,0,-.054)),cone((0,0,.012),(0,0,-.03),.025*fat,.027*fat)]; t=(.42,.32,.26)
        for i,(x,L) in enumerate(zip((-.0285,-.0095,.0095,.0275),(.060,.066,.062,.050))):
            if i in skip: continue
            b=curl if i or index is None else index
            if grip is not None and (i or index is None): th=[math.degrees(L*q/(grip+.0105*fat)) for q in t]; b=(th[0]*.62,(th[0]+th[1])/2,(th[1]+th[2])/2)
            p=np.array((x,.0,-.086)); a=0.; r=.0104*fat
            for q,g in zip(t,b): a+=math.radians(g); w=math.radians(spread*(i-1.5)); e=p+L*q*np.array((math.sin(w),math.sin(a),-math.cos(a)*math.cos(w))); P.append(cone(p,e,r,r*.95)); p=e; r*=.95
        T=dict(side=[(-.024,.004,-.028),(-.047,.011,-.054),(-.050,.015,-.082)],grip=[(-.026,.008,-.030),(-.043,.030,-.046),(-.034,.054 if grip is None else .018+grip*1.2,-.064)],over=[(-.026,.008,-.034),(-.038,.034,-.058),(-.012,.042 if grip is None else .022+grip*1.6,-.082)],tuck=[(-.024,.006,-.030),(-.034,.018,-.058),(-.028,.024,-.084)])[thumb]; P+=[cone(T[0],T[1],.0135*fat,.0120*fat),cone(T[1],T[2],.0120*fat,.0105*fat)]
        n=S.blend(*P,k=.0050); c_=[]; raw=lambda:c_[0] if c_ else (c_.append(cutmesh(n,.0040)) or c_[0]); out=[]
        for g in c: s.f.p['hand'+g].scale=(size or s.hs,)*3; out.append(part(f'{s.kind}_hand{g}',None,mat,.0040,.028,.55,s.f.p['hand'+g],raw=raw,flip=g=='R',worn=0))
        return out
    def shoes(s,c,sole='#d8cdb8',high=0.):
        f=S.blend(S.ellipsoid((.042,.104,.042),(0,-.058,-.030)),S.ellipsoid((.040,.058,.052),(0,.004,-.016)),k=.03)
        if high: f=S.blend(f,cone((0,.004,0),(0,.002,high),.046,.050),k=.02)
        s.put('foot',S.intersect(f,half((0,0,-.062),(0,0,-1)),k=.004),c if not isinstance(c,str) else paint(c),.007,.040); s.put('foot',S.intersect(S.intersect(S.Offset(f,.006),half((0,0,-.075),(0,0,-1)),k=.004),half((0,0,-.056),(0,0,1)),k=.004),paint(sole,.3),.0065,.05)
    def legs(s,c,r=(.090,.070,.064,.052),hem=-.335):
        a,b,d,e=r; m=paint(c) if isinstance(c,str) else c; A,D=s.f.L; o=s.put('thigh',folds(cone((0,0,0),(0,0,-A+.005),a,b),[((-.03,.03,-.31),(.25,.2,1)),((.03,.03,-.34),(-.2,.3,1))]),m,.0095); s.put('shin',folds(S.intersect(cone((0,0,0),(0,0,-D+.025),d,e),half((0,0,hem),(0,0,-1)),k=.006),[((0,.04,-.045),(.1,-.3,1)),((.01,-.05,-.29),(.2,.15,1))]),m,.0095); s.rt=(a,b); return o
    def sleeves(s,m,a=(.062,.054),b=(.054,.045),end=-.205,cell=.008,amp=.007):
        """upper and lower sleeve with a few folds round the elbow"""
        U,F=s.f.A; s.put('up',folds(cone((0,.0,-.002),(0,0,-U),*a),[((.0,.05,-U+.075),(.2,.4,1)),((.02,.05,-U+.038),(-.2,.5,1)),((-.045,0,-.06),(1,0,.6))],amp),m,cell); s.put('fore',folds(S.intersect(cone((0,0,0),(0,0,end-.02),*b),half((0,0,end),(0,0,-1)),k=.005),[((0,-.045,-.03),(.1,.5,1)),((.02,-.04,-.075),(-.2,.3,1)),((-.02,-.04,end+.05),(.25,.2,1))],amp),m,cell)
    def cuff(s,m,r,z,rib=0,cell=.0050):
        n=S.intersect(cone((0,0,z[0]+.04),(0,0,z[1]-.04),r,r*.97),S.intersect(half((0,0,z[1]),(0,0,-1)),half((0,0,z[0]),(0,0,1)),k=0),k=.005); s.put('fore',groove(n,lambda p:np.arctan2(p[:,1],p[:,0])*rib/(2*np.pi),.003) if rib else n,m,cell,None if rib else .04)
    # ----- things several of them wear -----
    def glasses(s,K,c,r,x,z,wire,square=0.,lens=.07,wrap=9.,out=.0185,tall=1.):
        """glasses with bulging lenses that mirror the screen"""
        f=s.f; m=paint(c,.2,rough=.35,spec=.6) if isinstance(c,str) else c; y=on(K,x,z)[0][0,1]-out; a=np.linspace(0,2*np.pi,41)[:-1]; G=joint(f.head,(0,0,0),name='glasses')
        for g in (1,-1):
            j=joint(G,(g*x,y,z),(0,0,g*wrap),name='rim'); co,si=np.cos(a),np.sin(a); e=2./(2+square*5); X=np.sign(co)*np.abs(co)**e; Z=tall*np.sign(si)*np.abs(si)**e; mesh('rim',*tube(None,np.stack([r*X,0*a,r*Z],1),wire,seg=8,closed=True),m,j); n=9; t=np.linspace(0,1,n); Rs=r*1.75; R2=lambda q:np.minimum((r*q)**2*(X*X+Z*Z)/2.,Rs*Rs*.9) if square else np.full(40,(r*q)**2); V=np.stack([np.stack([r*q*X,-(np.sqrt(Rs*Rs-R2(q))-np.sqrt(Rs*Rs-R2(1.))),r*q*Z],1) for q in t]).reshape(-1,3); I=np.arange(n-1)[:,None]*40; k=np.arange(40)[None]; mesh('lens',V,np.stack([I+k,I+40+k,I+40+(k+1)%40,I+(k+1)%40],-1).reshape(-1,4),shine('#f4f8f6',lens,.015,True),j)
            w=s.sk[0]; mesh('temple',*tube(None,bez([(g*(x+r*.98),y+.004,z+.008),(g*(w+.002),y+.045,z+.007),(g*(w+.002),.004,z+.003),(g*(w-.006),.030,z-.018)],16),wire*.8,seg=6),m,G)
        p=(x-r*.95); mesh('bridge',*tube(None,bez([(-p,y-.001,z+.006),(0,y-.004,z+.011),(p,y-.001,z+.006)],10),wire*.9,seg=6),m,G); return G
    def lanyard(s,B,c,card,z=.17,x=.062,photo='#8c6a50'):
        """a name tag on a ribbon (no name on it), it hangs straight down"""
        for g in (1,-1): s.line('chest',B,[(g*x,.462),(g*x*.80,.36),(g*.006,z+.045)],.0048,paint(c,.2),lift=.001,seg=5)
        p=on(B,0,z+.04)[0][0]; j=s.tag=joint(s.f.chest,p-(0,.008,0),name='tag'); part('card',S.rounded_box((.031,.0030,.041),.0028,(0,-.002,-.046)),paint(card,.2),.0036,None,parent=j); studs('clip',[((0,-.004,-.002),(0,-1,0),.006,.004)],flat('#b9b4a8',.35,.6),j); studs('photo',[((0,-.0045,-.034),(0,-1,0),.0125,.0010)],paint(photo,.1),j,16); part('stripe',S.rounded_box((.0215,.0016,.0040),.0014,(0,-.0046,-.066)),paint(c,.1),.0026,None,parent=j)
    def shirtcollar(s,K,m,cut_=.508,wing=((.005,.462),(.024,.503),(.060,.505),(.056,.452),(.028,.424)),lift=.007):
        """collar of a shirt round the neck cone K"""
        s.put('chest',S.intersect(S.subtract(K,cone((0,.004,.44),(0,-.002,.60),.060,.046),k=.002),half((0,0,cut_),(0,.35,1)),k=.003),m,.0055,.04); s.put('chest',panel(K,wing,lift,both=True),m,.0045,.03)
    # ----- moving -----
    def frame(s,c,q,d,n):
        """hand c to a point (space of the chest): fingers along d, palm toward n (space of the root)"""
        o=s.f.p['hand'+c]; z=-(s.I3@Vector(d)).normalized(); y=s.I3@Vector(n); y=(y-z*y.dot(z)).normalized(); x=y.cross(z); o.location=q; o.rotation_mode='QUATERNION'; o.rotation_quaternion=Matrix((x,y,z)).transposed().to_quaternion(); return o
    def arm(s,c,q,d,n,pole=None):
        """the wrist to q, fingers along d, palm toward n, all in the space of the root; the elbow goes toward pole (space of the chest)"""
        f=s.f; g=1 if c=='L' else -1; pole=Vector(pole or (g*.80,.28,-.62)); Q=s.I@Vector(q); e,w=two(f.sh[c],Q,*f.A,pole); span(f.p['up'+c],f.sh[c],e,-pole); span(f.p['fore'+c],e,w,-pole); s.frame(c,w,d,n); return w
    def hold(s,c,C,axis,n,grip,turn=0.,pole=None):
        """closes hand c round a bar: C a point of the bar, axis: where the thumb points, n: from the palm to the bar; turn: hand tilted against the bar in degrees"""
        a=Vector(axis).normalized(); n=Vector(n); n=(n-a*n.dot(a)).normalized(); d=n.cross(a) if c=='R' else a.cross(n); w=math.radians(turn); d,a=d*math.cos(w)+a*math.sin(w),a*math.cos(w)-d*math.sin(w); X=a if c=='R' else -a; k=s.f.p['hand'+c].scale.x; M=Matrix((X,n,-d)).transposed(); return s.arm(c,Vector(C)-M@Vector((0,grip+.0105,-.078))*k,d,n,pole)
    def room(s,y,z,d,gap): return min(y,(s.C@Vector((0,-d,z))).y-gap)      # a thing on the lap moves out when the trunk comes down on it (trunk: depth d at height z)
    def knee(s,c,inn=None,at=None,turn=-14.):
        """a hand laid on its own thigh. inn: shifted inward, at: how far down the thigh (0 hip .. .38 knee)"""
        g=1 if c=='L' else -1; i,a=s.q['rest']; inn=i if inn is None else inn; a=at or a; T=s.f.p['thigh'+c].matrix_basis; r=np.interp(a,[0,.375],s.rt)+.0135*s.f.p['hand'+c].scale.x+.005; w=math.radians(turn)*g; R=T.to_3x3(); return s.arm(c,T@Vector((-g*inn,-r-.006,-a)),R@Vector((math.sin(w),-.10,-math.cos(w))),R@Vector((0,1,0)),s.q.get('elbow') and (g*s.q['elbow'][0],*s.q['elbow'][1:]))
    def act(s,t=0.,sway=0.,look=(0.,0.),tilt=0.,nod=0.,lean=(0.,0.),cup=0.,blink=None,brow=None,calm=1.,**k):
        """sway -1..1: goes along with the oar, forward and back; look: head (round: + = to its own left, up: +) in degrees; tilt: head to the side; nod 0..1; lean: trunk (forward, to its left) in degrees; cup 0: hands rest, 1: right hand at the mouth"""
        f,q=s.f,s.q; h=s.h=(SEAT+.09)/s.k-f.hipz if s.sitting else q.get('stand',-.012); b=calm*math.sin(2*math.pi*(t/q['breath']+q['ph'])); b2=calm*math.sin(2*math.pi*(t/q['breath']*.37+q['ph']*3)); L,U=look; hx,hz=(0,0) if s.sitting else q.get('side',(0,0))
        f.trunk((hx,q['y'],h),hips=(q['hips']+lean[0]*.4+5*sway,hz+lean[1]*.4,.06*L),chest=(q['chest']+lean[0]*.6+8*sway-.35*b,-hz*1.2+lean[1]*.6,.16*L),neck=(q['neck']-.3*U+.2*b,tilt*.4-.10*lean[1],.28*L+.4*b2),head=(q['head']-.7*U+12*nod-6*sway,tilt*.6-.12*lean[1]+.4*b2,.50*L)); s.feet(sway)
        H=f.hips.matrix_basis; s.C=H@f.chest.matrix_basis; s.I=s.C.inverted(); s.I3=s.I.to_3x3(); s.N=s.C@f.neck.matrix_basis; s.K=s.N@f.head.matrix_basis; s.hands(dict(t=t,sway=sway,look=look,lean=lean,cup=cup,**k)); s.mimic(t,blink,brow if brow is not None else q.get('brow',0.))
        if hasattr(s,'tag'): e=s.C.to_euler(); s.tag.rotation_euler=(max(0,-e.x)*.0-max(-.06,e.x)*.75,-e.y*.8,0)
        return s
    def feet(s,sway):
        f,q=s.f,s.q
        for c,g in (('L',1),('R',-1)): x,y=q['feet'] if c=='L' or 'feetR' not in q else q['feetR']; f.leg(c,(g*x,y,.075+q['heel']*.09),pole=(g*q['knee'][0],q['knee'][1],q['knee'][2]),toe=q['toe']); f.p['foot'+c].rotation_euler.x=math.radians(40*q['heel'])
    def hands(s,a): s.knee('L'); s.knee('R')
    def mimic(s,t,blink,brow):
        if blink is None: T=4.6; i=math.floor(t/T); u=t-i*T-(.6+3.2*rng(s.kind,'bl',i).random()); blink=max(0.,1-abs(u/.085-1)) if 0<u<.17 else 0.
        for e in s.lids: e.scale=(1+.10*blink,1,1-.86*blink)
        for b,g,o in s.brows: b.location=o+Vector((0,-.001*max(0,brow),.0095*max(0,brow)-.0015*max(0,-brow))); b.rotation_euler=(0,math.radians(g*(13*max(0,-brow)+3*max(0,brow))),0)
    def trunk(s,c,b,sh,k=.08,more=()):
        """shape of a trunk: c (radii, height, forward) chest, b the same for the belly, sh (radius at the neck, at the shoulder)"""
        x,y,z=s.f.sh['L']; return S.blend(S.ellipsoid(c[0],(0,c[2],c[1])),S.ellipsoid(b[0],(0,b[2],b[1])),sym(cone((.045,.012,.424),(x-.010,y+.004,z-.001),*sh)),*more,k=k)
    # ===== the twelve =====
    def _client(s):
        """fifty, polite, grey suit, the paper cup"""
        f=s.f; suit,shirt,tie,hair,grey,sk=paint('#7b8792'),paint('#e6e1d4',.25),paint('#a84a3a'),hairs('#54453b'),hairs('#aaa49a'),skin(blush=.32,nose=.12); dk=paint('#555f69',.25)
        B=s.trunk(((.172,.126,.21),.27,.008),((.162,.138,.165),.09,-.004),(.060,.060)); fr=half((0,-.02,0),(0,1,0)); V=[(-.050,.57),(.050,.57),(.044,.44),(.003,.192),(-.044,.44)]; J=S.Offset(B,.012)
        s.put('chest',S.subtract(J,S.intersect(prism(V),fr),k=.004),suit); s.put('chest',panel(B,[(x*1.25,z-.012) for x,z in V],.0),shirt,.0065,.05); s.put('chest',panel(B,[(.042,.452),(.062,.480),(.095,.414),(.080,.398),(.114,.378),(.072,.272),(.004,.176),(.001,.189),(.035,.40)],.022,both=True),suit,.0055,.045)
        s.put('chest',S.subtract(S.subtract(cone((0,.018,.42),(0,.012,.505),.098,.070),cone((0,.014,.42),(0,.004,.60),.082,.048),k=.004),S.intersect(prism([(-.16,.60),(.16,.60),(.030,.41),(-.030,.41)]),half((0,.0,0),(0,1,0))),k=.006),suit,.006,.045)      # collar of the jacket
        K=cone((0,.004,.42),(0,.0,.520),.082,.053); s.shirtcollar(K,shirt); s.put('chest',panel(B,[(-.011,.442),(.011,.442),(.031,.250),(.004,.168),(-.004,.168),(-.031,.250)],.013),tie,.0042,.024,.6); s.put('chest',panel(K,[(-.017,.472),(.017,.472),(.011,.432),(-.011,.432)],.018,k=.008),tie,.0040,.020,.6)
        s.buttons('chest',J,[(.006,.142),(.008,.060)],.0100,.004,dk); s.line('chest',J,[(.006,.168),(.012,.10),(.018,.03),(.034,-.03)],.0020,dk); s.line('chest',J,[(.072,.302),(.096,.308),(.122,.312)],.0050,suit,lift=.001); s.put('chest',panel(J,[(.079,.306),(.089,.334),(.100,.318),(.112,.338),(.117,.311)],.006),shirt,.0042,.02); s.put('chest',panel(J,[(.076,.056),(.076,.028),(.136,.034),(.136,.062)],.006,both=True),suit,.0050,.04)
        s.put('hips',S.blend(S.ellipsoid((.172,.150,.115),(0,.0,.015)),S.ellipsoid((.155,.128,.07),(0,-.05,.0)),k=.05),suit); s.sleeves(suit,(.0585,.052),(.052,.045),-.198); s.cuff(shirt,.0385,(-.19,-.217))
        s.face(sk,1.15,nose=(.0088,.0152,.040,.021),ear=(.012,.023,.033,18),brow=('#5f5045',.016,.057,.147,.0066,.0044),mouth=(.047,.021,.002))
        H=S.blend(S.ellipsoid((.0965,.108,.115),(0,-.002,.117)),S.ellipsoid((.070,.060,.034),(-.018,-.040,.200)),k=.03); y=[-.13,-.080,-.060,-.046,-.034,-.018,.03,.075,.12]; z=[.176,.170,.150,.118,.082,.126,.108,.055,.030]; R=Fn(lambda p:(np.interp(p[:,1],y,z)-p[:,2]+.05*np.maximum(0,-p[:,0])*(p[:,1]<-.06))*.75)
        top=strands(S.intersect(H,S.intersect(R,Fn(lambda p:(.150-.25*np.abs(p[:,1]+.01)*(p[:,1]>0)-p[:,2])*.9)),k=.006),(.046,.030,.20),(.25,.15,1),40,.0048,1,twist=-9.); part('client_hair',top,hair,.0038,None,parent=f.head,worn=.25)
        side=strands(S.intersect(S.Offset(H,-.0030),S.intersect(R,Fn(lambda p:(p[:,2]-.158)*.9)),k=.005),(0,.03,.24),(0,0,1),46,.0038,2); part('client_hairside',side,grey,.0038,None,parent=f.head,worn=.2)
        s.fist(sk,'L'); s.fist(sk,'R',grip=.0400,thumb='grip'); s.legs('#747f8a',(.084,.066,.060,.049)); s.shoes('#7a5238','#4a3a30')
        c=s.cup=joint(f.root,name='cup'); c.scale=(1.2,)*3; w=paint('#f1ede2',.1,tone=.08,rough=.5); lathe('cup',[(.0005,.0),(.0285,.0),(.0292,.003),(.0400,.094),(.0428,.0955),(.0432,.0985),(.0418,.101),(.0392,.0985),(.0365,.080),(.0005,.079)],w,c,40); lathe('coffee',[(.0005,.0835),(.0372,.0835)],flat('#2a1a10',.08,.6),c,32)
        a=np.linspace(0,2*np.pi,193)[:-1]; rr=lambda z,d:np.stack([(.0292+.1187*(z-.003)+d+.0007*np.abs(np.sin(a*30)))*np.cos(a),(.0292+.1187*(z-.003)+d+.0007*np.abs(np.sin(a*30)))*np.sin(a),np.full(192,z)],1); W=np.concatenate([rr(z,d) for z,d in ((.026,.0),(.026,.0020),(.062,.0020),(.062,.0))]); I=np.arange(3)[:,None]*192; q=np.arange(192)[None]; mesh('sleeve',W,np.stack([I+q,I+(q+1)%192,I+192+(q+1)%192,I+192+q],-1).reshape(-1,4),paint('#b88d5e',.1),c)
        s.q.update(brow=.15,feet=(.125,-.43)); s.hands=s.h_client
    def h_client(s,a):
        s.knee('L'); u=a['cup']; u=u*u*(3-2*u); T=s.f.p['thighR'].matrix_basis; q0=T@Vector((.010,-s.rt[1]-.023,-.300)); q1=s.K@Vector((.004,-.174,-.038)); up0=Vector((.03,.10,1)); up1=(s.K.to_3x3()@Vector((.02,.33,1))).normalized(); q=q0.lerp(q1,u)+Vector((-.02,-.085,.02))*math.sin(math.pi*u); up=up0.lerp(up1,u).normalized()      # the bottom of the cup and its axis
        y=Vector((0,1,0)); y=(y-up*y.dot(up)).normalized(); s.cup.location=q; s.cup.rotation_mode='QUATERNION'; s.cup.rotation_quaternion=Matrix((y.cross(up),y,up)).transposed().to_quaternion(); s.hold('R',q+up*(.066-.012*u),up,Vector((.95,-.30,0)).lerp(Vector((.80,-.62,.10)),u),.0400,14+26*u,Vector((-.95,.28,-.55)).lerp(Vector((-.42,.05,-1.)),u))
    def ring(s,c,a,r,rot=(0,0,0),m=2.5):
        """a flat band round the neck: half axes a of the ring, r = half thickness and half height"""
        A,Bb=a; q=max(A,Bb)+r[0]+.004; n=Fn(lambda p:(lambda h,R:((np.abs((h-1)*R/r[0])**m+np.abs(p[:,2]/r[1])**m)**(1/m)-1)*min(r))(np.hypot(p[:,0]/A,p[:,1]/Bb)+1e-9,np.hypot(p[:,0],p[:,1])/(np.hypot(p[:,0]/A,p[:,1]/Bb)+1e-9)),(-q,-q,-r[1]-.003),(q,q,r[1]+.003)); return S.Transform(n,S.euler_matrix(rot),c)
    def _director(s):
        """thirty, small, a parka that is too big, scarf up to the nose, round glasses, laptop on her knees"""
        f=s.f; park,fur,red,hair,sk=paint('#5b7350',.26),paint('#ddcfae',.12,rough=.85),paint('#c9633c',.26),hairs('#43372f'),skin('#dbb38e',blush=.42,nose=.34); s.hs=1.04; cream=paint('#e2d5b6',.2)
        B=s.trunk(((.156,.136,.205),.255,.012),((.184,.162,.175),.06,.002),(.060,.063),.09); lo,hi=B.bounds(); C=Fn(lambda p:B.distance(p)+.011*np.exp(-((p[:,2]-.150+.010*np.cos(p[:,0]*26))/.010)**2),lo,hi)      # drawstring at the waist
        s.put('chest',C,park,.0080,.060); s.put('chest',panel(C,[(-.022,.455),(.022,.455),(.022,-.10),(-.022,-.10)],.010),park,.0060,.05); s.buttons('chest',S.Offset(C,.0125),[(0,.300),(0,.225),(0,.100),(0,.030)],.0098,.0058,cream)
        s.put('chest',panel(C,[(.054,.108),(.148,.108),(.144,-.03),(.058,-.03)],.006,both=True),park,.0065,.05); s.put('chest',panel(C,[(.050,.128),(.152,.128),(.148,.080),(.101,.068),(.054,.080)],.013,both=True),park,.0060,.045); s.buttons('chest',S.Offset(C,.0150),[(.101,.087),(-.101,.087)],.0078,.0050,cream)
        s.put('hips',S.blend(S.ellipsoid((.188,.166,.12),(0,.004,.02)),S.ellipsoid((.176,.150,.066),(0,-.080,.028)),k=.06),park); s.sleeves(park,(.064,.063),(.064,.057),-.172,amp=.009); s.cuff(fur,.0385,(-.166,-.196),16)
        # hood: a deep shell that turns on a joint, fur round the rim
        h=s.hood=joint(f.chest,(0,.0,.50),name='hood'); O=S.blend(S.ellipsoid((.184,.172,.205),(0,.045,.140)),S.ellipsoid((.150,.135,.075),(0,.015,-.045)),k=.06); I=S.ellipsoid((.154,.146,.186),(0,.022,.152)); p0=np.array((0,-.140,-.052)); n=np.array((0,-.77,.64)); n/=np.linalg.norm(n); part('director_hood',S.intersect(S.subtract(O,I,k=.01),half(p0,n),k=.008),park,.0080,.060,parent=h)
        def rim(): M=S.ellipsoid((.171,.160,.197),(0,.034,.143)); e1=np.array((1.,0,0)); e2=np.cross(n,e1); e2*=np.sign(e2[2]); a=np.linspace(0,2*np.pi,49)[:-1]; D=np.cos(a)[:,None]*e1+np.sin(a)[:,None]*e2; P,_=M.raycast(np.tile(p0+e2*.165,(48,1)),D,1.); return P+n*.004,
        P=memo(rim)[0].astype(float); F=S.spline_tube(np.vstack([P,P[:2]]),.0225,48); W=rng('fur').normal(size=(5,3))*95; part('director_fur',Fn(lambda p:F.distance(p)+.0060*sum(np.abs(np.sin(p@w+i)) for i,w in enumerate(W))/2.2-.004,*F.bounds()),fur,.0050,None,parent=h,worn=.3)
        # the scarf: striped, wound twice, one end hangs down
        def knit(n,L,m,h,b):
            """wool wound round the neck: L = folds (height at the front, slope, depth, half width), stitches m round and h high"""
            lo,hi=n.bounds()
            def f(p):
                w=np.arctan2(p[:,0],-p[:,1]); d=n.distance(p)
                for z0,k,a,r in L: d=d+a*np.clip(1-np.abs(p[:,2]-z0-k*p[:,0]-.004*np.sin(w*2.3+z0*90))/r,0,1)**1.4
                v=p[:,2]/h; u=w*m/(2*np.pi)+.5*(np.floor(v)%2); return d+b*(1-np.sqrt(np.abs(np.sin(np.pi*u)*np.sin(np.pi*v))+1e-9))
            return Fn(f,lo,hi)
        wedge=lambda a,w:Fn(lambda p:(np.abs((np.arctan2(p[:,0],-p[:,1])-a+np.pi)%(2*np.pi)-np.pi)-w)*.09); R1=s.ring((0,-.012,.460),(.112,.138),(.031,.053),(10,-6,0),3.2); R2=s.ring((0,-.016,.032),(.082,.0915),(.0200,.0400),(-3,5,0),3.4)
        W1=lambda o=0.:knit(S.Offset(R1,o) if o else R1,((.483,.17,.011,.013),(.430,-.12,.008,.011)),54,.0140,.0034); W2=lambda o=0.:knit(S.Offset(R2,o) if o else R2,((.0535,-.17,.0085,.0100),(.0120,.20,.0060,.0085)),50,.0112,.0028); s.put('chest',W1(),red,.0044,None,worn=.5); part('director_scarf',W2(),red,.0032,None,parent=f.head,worn=.5)
        for a_,w in ((-.95,.13),(.62,.13),(1.9,.13)): s.put('chest',S.intersect(W1(.0016),wedge(a_,w),k=.002),cream,.0044,None,worn=.2)
        for a_,w in ((-.62,.12),(1.02,.12)): part('director_scarf',S.intersect(W2(.0014),wedge(a_,w),k=.002),cream,.0032,None,parent=f.head,worn=.2)
        E=S.blend(C,S.ellipsoid((.10,.13,.10),(0,.0,.40)),k=.05); T=lambda l,P:(lambda n:Fn(lambda p:n.distance(p)+.0030*(1-np.sqrt(np.abs(np.sin(np.pi*((p[:,0]-.10*p[:,2])/.0130+.5*(np.floor((p[:,2]-.16*p[:,0])/.0130)%2)))*np.sin(np.pi*(p[:,2]-.16*p[:,0])/.0130))+1e-9)),*n.bounds()))(panel(E,P,l,k=.008)); s.put('chest',T(.028,[(.024,.450),(.086,.436),(.094,.222),(.034,.212)]),red,.0042,None,worn=.5); s.put('chest',T(.0292,[(.0325,.252),(.0935,.262),(.0945,.236),(.0335,.226)]),cream,.0042,None,worn=.2); s.put('chest',T(.0292,[(.029,.325),(.0905,.335),(.0917,.309),(.030,.299)]),cream,.0042,None,worn=.2); s.put('chest',S.subtract(panel(E,[(.035,.216),(.093,.226),(.095,.180),(.037,.170)],.021,k=.004),Fn(lambda p:.0040-np.abs((p[:,0]+.002)%.0135-.00675)),k=.002),cream,.0034,None,worn=.2)
        K=s.face(sk,1.17,skull=(.086,.098,.108),jaw=(.064,.058,.056),jz=.046,cheek=1.,nose=(.0072,.0118,.030,.0165),ear=None,eye=(.0345,.112,.0104,.0130),brow=('#43362f',.020,.053,.146,.0046,.0034),mouth=None,neck=None); part('director_neck',knit(S.capsule((0,0,-.05),(0,-.004,.075),.054),(),34,.0128,.0030),red,.0050,None,parent=f.neck,worn=.4)
        # bob: strands from the crown, straight edge at the jaw, fringe over the brows
        H=S.blend(S.ellipsoid((.106,.113,.116),(0,.003,.120)),S.ellipsoid((.110,.100,.070),(0,.014,.062)),k=.05); face=prism([(-.071,-.10),(.071,-.10),(.074,.07),(.070,.120),(.052,.1385),(-.052,.1385),(-.070,.120),(-.074,.07)]); w=S.intersect(face,half((0,-.040,0),(0,1,0)),k=.012); H=S.subtract(S.intersect(H,half((0,0,.018),(0,.10,-1)),k=.004),w,k=.007); H=S.subtract(H,S.ellipsoid((.086,.098,.100),(0,-.004,.072)),k=.004); part('director_hair',strands(H,(.012,.030,.20),(.05,.10,1),46,.0050,3,twist=2.),hair,.0036,None,parent=f.head,worn=.2)
        s.glasses(K,'#33261f',.0305,.0375,.114,.0036); s.legs('#8794a0',(.080,.064,.058,.048)); s.shoes('#b98a50',high=.05); s.laptop(sk); s.q.update(y=.04,feet=(.080,-.315),heel=.75,toe=2.,knee=(.02,-.3,1.),chest=7.,head=-10.,neck=3.); s.hands=s.h_director
    def laptop(s,sk):
        """thin and dark, no name on it; its light falls on her. The orange key changes the world"""
        L=s.lap=joint(s.f.root,name='laptop'); b=paint('#4a4b4d',.2,rough=.45,spec=.5); W,D_=.160,.108; part('base',S.rounded_box((W,D_,.0070),.0055),b,.0055,None,parent=L); K=[]; V,T=memo(lambda:cutmesh(S.rounded_box((.0078,.0076,.0030),.0022),.0021))
        for j in range(5):
            for i in range(14):
                if (j,i) not in ((3,12),(3,13),(4,4),(4,5),(4,6),(4,7),(4,8)): K.append((V+(-(i-6.5)*.0208,-.066+j*.0208,.0082),(np.zeros((0,4),int),T)))
        key=paint('#cfc8b8',.1); mesh('keys',*join(K),key,L); part('space',S.rounded_box((.050,.0076,.0030),.0022,(0,.0172,.0082)),key,.0024,None,parent=L); s.key=joint(L,(-.1258,-.0036,.0082),name='key'); part('key',S.rounded_box((.0182,.0078,.0034),.0024),paint('#de7a3c',.2),.0022,None,parent=s.key); part('pad',S.rounded_box((.045,.026,.0040),.0022,(0,.064,.0040)),paint('#5d5f63',.2),.0026,None,parent=L)
        l=joint(L,(0,-D_+.004,.004),(-20,0,0),name='lid'); part('lid',S.rounded_box((W,.0045,.100),.0040,(0,0,.102)),b,.0050,None,parent=l); g=joint(l,(0,.0052,.102)); F=lambda x0,x1,z0,z1,e,m:mesh('sc',[(x0,e,z0),(x0,e,z1),(x1,e,z1),(x1,e,z0)],[(0,1,2,3)],m,g,smooth=False); F(-W+.008,W-.008,-.090,.090,.0,glow('#2c3a48',.9)); c=glow('#cfe0ea',1.6); o=glow('#e59a55',1.8)      # a little node canvas
        for x,z,w,h,m in ((.105,.040,.030,.020,c),(.105,-.034,.030,.020,c),(.020,.004,.034,.024,c),(-.082,.004,.046,.036,o)): F(x-w,x+w,z-h,z+h,.0006,m)
        for a,b_ in (((.075,.040),(.054,.010)),((.075,-.034),(.054,-.002)),((-.014,.004),(-.036,.004))): mesh('wire',*tube(None,[(a[0],.0008,a[1]),(b_[0],.0008,b_[1])],.0011,seg=5),c,g)
        s.fist(sk,'L',curl=(14,18,12),thumb='side'); s.fist(sk,'R',curl=(58,78,48),thumb='tuck',skip=(0,)); j=s.finger=joint(s.f.p['handR'],(.0285,0,-.086),name='finger'); P=[]; p=np.zeros(3); a=0.; r=.0104
        for q_,g_ in zip((.027,.020,.017),(10,26,16)): a+=math.radians(g_); e=p+q_*np.array((0,math.sin(a),-math.cos(a))); P.append(cone(p,e,r,r*.93)); p=e; r*=.93
        part('forefinger',S.blend(*P,k=.004),sk,.0036,.020,.5,j,worn=0)
    def h_director(s,a):
        p=a.get('press',0.); p=p*p*(3-2*p); TL,TR=[s.f.p['thigh'+c].matrix_basis for c in 'LR']; z=max((T@Vector((0,-np.interp(d,[0,.375],s.rt)-.004,-d))).z for T in (TL,TR) for d in (.16,.33)); s.lap.location=(0,-.262,z+.010); s.lap.rotation_euler=(math.radians(-3),0,0); M=s.lap.matrix_basis; s.key.location.z=.0082-.0026*max(0,(p-.55)/.45)
        s.arm('L',M@Vector((.096,.096,.060)),Vector((-.20,-1,-.10)),(0,-.1,-1),pole=(.95,.15,-.5)); s.arm('R',M@Vector((-.166,.092,.071-.008*p)),Vector((.10,-1,-.32+.04*p)),(0,-.3,-1),pole=(-.75,.25,-.6)); s.finger.rotation_euler.x=math.radians(-22+30*p); s.hood.rotation_euler.x=math.radians(37*a.get('hood',0.))
    def _friend(s):
        """tall and thin, a long neck, hoodie, name tag, headphones round the neck; worried by nature"""
        f=s.f; oat,cord,hair,sk=paint('#c9bb9c',.28),paint('#efe6d0',.15),hairs('#6d5140'),skin('#d3a882',blush=.25,nose=.2); s.hs=1.18
        B=s.trunk(((.148,.112,.215),.262,.006),((.146,.124,.165),.075,.0),(.055,.055),.07); s.put('chest',B,oat); s.put('chest',panel(B,[(.066,.150),(.100,.030),(.100,-.03),(-.100,-.03),(-.100,.030),(-.066,.150)],.009),oat,.0065,.05); s.put('hips',S.blend(S.ellipsoid((.152,.132,.10),(0,.0,.02)),S.ellipsoid((.142,.118,.06),(0,-.04,.0)),k=.05),oat); s.put('hips',groove(s.ring((0,-.004,.045),(.142,.124),(.017,.028)),lambda p:np.arctan2(p[:,0],-p[:,1])*34/(2*np.pi),.0035),oat,.0055,None)
        R=S.blend(S.torus(.082,.030).rotated((-13,0,0)).at((0,.018,.458)),S.ellipsoid((.098,.062,.105),(0,.104,.372)),k=.05); s.put('chest',S.subtract(R,S.ellipsoid((.052,.030,.060),(0,.070,.455)),k=.02),oat,.0065,.045)      # hood on his back
        for g in (1,-1): mesh('cord',*tube(None,bez([(g*.030,-.076,.440),(g*.034,-.112,.395),(g*.031,-.118,.335),(g*.034,-.119,.282)],12),.0042,seg=7),cord,f.chest); balls('knot',[((g*.034,-.119,.279),.0078)],cord,f.chest)
        s.lanyard(B,'#4f8f8c','#f0ebde',.13,.050)
        # headphones
        blk,pad=paint('#4b4a4c',.15,rough=.45,spec=.5),paint('#b9804a',.15); mesh('band',*tube(None,bez([(.079,-.060,.470),(.098,.012,.500),(.070,.090,.512),(0,.118,.514),(-.070,.090,.512),(-.098,.012,.500),(-.079,-.060,.470)],30),.0085,seg=10,flat=1.7,up=(0,0,1)),blk,f.chest)
        for g in (1,-1): j=joint(f.chest,(g*.074,-.082,.448),(28,0,g*-22),name='cup'); part('ear',S.blend(S.ellipsoid((.034,.016,.038)),S.ellipsoid((.026,.021,.030)),k=.01),blk,.0052,.03,parent=j); part('pad',S.torus(.022,.0095,(0,0,0),'y').at((0,.014,0)),pad,.0042,None,parent=j,worn=0); studs('disc',[((0,-.0205,0),(0,-1,0),.018,.0030)],pad,j,20)
        s.sleeves(oat,(.054,.048),(.048,.044),-.222); s.cuff(oat,.0385,(-.214,-.244),16)
        K=s.face(sk,1.10,skull=(.078,.096,.118),jaw=(.055,.056,.062),jz=.036,nose=(.0085,.0140,.045,.026),ear=(.012,.024,.034,34),eye=(.031,.115,.0095,.0112),brow=('#5f4636',.015,.050,.148,.0052,.0038),mouth=(.038,.015,-.0015),neck=.041,long=.050); part('friend_apple',S.ellipsoid((.012,.012,.014),(0,-.040,.040)),sk,.0045,.02,parent=f.neck)
        saw=lambda p:.1645+.012*np.abs(((p[:,0]+.004)/.026)%2-1)+.10*np.maximum(0,p[:,0])*(p[:,1]<-.05); y=[-.05,-.030,-.012,.03,.08,.12]; z=[.110,.095,.120,.100,.055,.035]; H=S.blend(S.ellipsoid((.092,.110,.106),(0,.000,.130)),S.ellipsoid((.075,.050,.040),(.012,-.052,.198)),k=.03); H=S.blend(S.intersect(H,Fn(lambda p:(np.where(p[:,1]<-.05,saw(p),np.interp(p[:,1],y,z))-p[:,2])*.7),k=.005),cone((.006,.052,.225),(-.022,.078,.268),.017,.005),cone((-.010,.050,.225),(.024,.070,.262),.015,.0045),k=.012); part('friend_hair',strands(H,(-.006,.050,.21),(0,.30,1),34,.0055,7,twist=6.),hair,.0040,None,parent=f.head,worn=.25)
        s.fist(sk,curl=(12,16,12)); s.legs('#76808c',(.076,.060,.055,.046),hem=-.345); s.shoes('#d9d2c4','#b9b2a4'); s.q.update(brow=-.45,feet=(.13,-.52),chest=6.,neck=6.,head=-17.,toe=12.); s.hands=s.h_friend
    def h_friend(s,a):
        s.knee('L'); u=a.get('hand'); l=a['lean'][1]; u=float(np.clip((l-11)/11,0,1)) if u is None else u; u=u*u*(3-2*u); w=s.knee('R')
        if u>0:
            f=s.f; q0=s.C@w; q1=s.K@Vector((-.052,-.150,-.062)); q=q0.lerp(q1,u)+Vector((-.03,-.10,.0))*math.sin(math.pi*u); R=s.K.to_3x3(); T=f.p['thighR'].matrix_basis.to_3x3(); d=(T@Vector((.24,-.1,-1))).normalized().lerp((R@Vector((.16,.02,1))).normalized(),u); n=(T@Vector((0,1,0))).lerp((R@Vector((.55,.84,0))).normalized(),u); s.arm('R',q,d,n,Vector((-.6,.35,-.7)).lerp(Vector((-.55,-.25,-1)),u))
    def _perm(s):
        """fifty, delighted, a big permanent wave, plum blouse with dots, pearls"""
        f=s.f; plum,cream,sk=paint('#8f5a72',.28),paint('#e9dcc4',.2),skin('#d4aa84',blush=.50,nose=.15)
        B=s.trunk(((.160,.130,.20),.262,.006),((.176,.158,.165),.070,-.012),(.058,.057),.08,(S.ellipsoid((.066,.060,.062),(.062,-.082,.262)).symmetric_x(.03),)); b=s.put('chest',B,plum); s.put('hips',S.blend(S.ellipsoid((.184,.162,.115),(0,.0,.015)),S.ellipsoid((.165,.140,.07),(0,-.05,.0)),k=.05),plum); d=[paint('#ead9b8',.1),paint('#d98f86',.1)]
        dots(b,.0080,.046,d[0],f.chest,1,lambda V:V[:,2]<.40); dots(b,.0052,.043,d[1],f.chest,5,lambda V:V[:,2]<.40)
        for i,o in enumerate(s.put('up',folds(cone((0,0,-.002),(0,0,-.243),.060,.057),[((0,.05,-.17),(.2,.4,1)),((.02,.05,-.207),(-.2,.5,1))]),plum)+s.put('fore',folds(S.intersect(cone((0,0,0),(0,0,-.20),.057,.054),half((0,0,-.175),(0,0,-1)),k=.005),[((0,-.045,-.03),(.1,.5,1)),((.02,-.04,-.08),(-.2,.3,1))]),plum)): dots(o,.0080,.046,d[0],s.f.p[('upL','upR','foreL','foreR')[i]],i+9); dots(o,.0052,.043,d[1],s.f.p[('upL','upR','foreL','foreR')[i]],i+19)
        s.cuff(cream,.041,(-.170,-.196)); K=S.blend(cone((0,.004,.415),(0,.0,.50),.098,.052),B,k=.03); s.put('chest',S.intersect(S.Offset(K,.0045),S.subtract(prism(oval(0,.500,.082,.078)),prism(oval(0,.500,.070,.066))),k=.003),cream,.0048,None,worn=.2); s.put('chest',S.intersect(S.Offset(K,.0015),S.intersect(prism(oval(0,.500,.074,.070)),half((0,0,0),(0,1,0)),k=0),k=.002),sk,.0060,.03)
        for q0,z0,n0,r0 in ((.086,.076,17,.0088),(.108,.112,23,.0098)): a=np.linspace(-1.25,1.25,n0); x=q0*np.sin(a); p,n=on(S.Offset(K,.0015),x,.478-z0*np.cos(a)); balls('pearls',[(q+m*r0*.55,r0) for q,m in zip(p,n)],flat('#f3ead8',.22,.6),f.chest)
        s.face(sk,1.13,skull=(.089,.098,.106),jaw=(.070,.060,.056),cheek=1.2,nose=(.0078,.0132,.031,.017),ear=None,eye=(.036,.113,.0100,.0112),brow=('#5b3d30',.021,.056,.1415,.0042,.0030),mouth=(.045,.0165,.0045),lip='#a63f3a',thick=.0034,neck=.041)
        c=np.array((0,.014,.134)); R=np.array((.136,.124,.122)); N=170; i=np.arange(N)+.5; ph=i*np.pi*(3-5**.5); zz=1-2*i/N; D=np.stack([np.sqrt(1-zz*zz)*np.cos(ph),np.sqrt(1-zz*zz)*np.sin(ph),zz],1); P=c+D*R; keep=~((P[:,1]<-.040)&(P[:,2]<.183)&(np.abs(P[:,0])<.084))&(P[:,2]>.036)&~((P[:,1]<-.02)&(P[:,2]<.075)); P,D=P[keep],D[keep]; q=rng('curls'); hair=hairs('#7a5644',.18)
        part('perm_hair',Curls(P+q.normal(size=P.shape)*.0045,.0290+.0085*q.random(len(P)),D/np.linalg.norm(D,axis=1)[:,None],pitch=.0100,amp=.0052),hair,.0046,None,parent=f.head,worn=.22); part('perm_under',S.subtract(S.ellipsoid((.122,.118,.116),(0,.013,.134)),S.intersect(prism([(-.078,.0),(.078,.0),(.076,.14),(.05,.172),(-.05,.172),(-.076,.14)]),half((0,-.03,0),(0,1,0))),k=.01),hair,.0065,None,parent=f.head)
        for g in (1,-1): balls('earring',[((g*.097,-.030,.028),.0130)],flat('#5f9f86',.2,.6),f.head)
        s.fist(sk,curl=(20,26,20),thumb='tuck'); s.legs('#7d7384',(.092,.072,.064,.050)); s.shoes('#9a5b4e')
        # handbag on her lap, both hands on it
        g=s.bag=joint(f.root,name='bag'); t=paint('#c08a4c',.4); part('bag',S.blend(S.rounded_box((.118,.046,.074),.026,(0,0,.074)),S.rounded_box((.095,.050,.040),.025,(0,0,.045)),k=.03),t,.0070,.05,parent=g); part('flap',S.intersect(S.rounded_box((.122,.051,.079),.026,(0,0,.074)),prism([(-.13,.16),(.13,.16),(.105,.085),(0,.066),(-.105,.085)]),k=.004),paint('#a86f3a',.4),.0062,.045,parent=g); mesh('handle',*tube(None,bez([(.062,0,.142),(.058,0,.186),(0,0,.206),(-.058,0,.186),(-.062,0,.142)],20),.0068,seg=8),paint('#8a5a30',.2),g); studs('clasp',[((0,-.050,.080),(0,-1,0),.012,.006)],flat('#d8b765',.3,.6,metal=.6),g)
        s.q.update(brow=.25,feet=(.085,-.40),toe=2.,knee=(.03,-.3,1.),chest=5.); s.hands=s.h_perm
    def h_perm(s,a):
        z=max((s.f.p['thigh'+c].matrix_basis@Vector((0,-np.interp(.24,[0,.375],s.rt)-.004,-.24))).z for c in 'LR'); s.bag.location=(0,s.room(-.225,.100,.150,.145),z-.004); s.bag.rotation_euler.x=math.radians(-4); M=s.bag.matrix_basis
        s.arm('L',M@Vector((.100,.052,.176)),Vector((-.55,-1,-.28)),(0,-.25,-1),pole=(.8,.2,-.6)); s.arm('R',M@Vector((-.100,.052,.176)),Vector((.55,-1,-.28)),(0,-.25,-1),pole=(-.8,.2,-.6))
    def _beanie(s):
        """a young designer: slouchy beanie, beard, a sweatshirt two sizes too big, arms folded"""
        f=s.f; sage,must,hair,sk=paint('#96a294',.28),paint('#cf9d3b',.26),hairs('#54402f'),skin('#cc9f78',blush=.22,nose=.15); cream=paint('#e8dfc8',.2)
        B=s.trunk(((.176,.136,.205),.255,.010),((.184,.156,.17),.062,-.006),(.060,.064),.09); s.put('chest',B,sage,.0085,.062); s.put('chest',panel(B,oval(0,.292,.050,.050),.0030),cream,.0055,None,worn=.6); s.put('chest',panel(B,[(-.046,.269),(.046,.269),(.021,.306),(.011,.296),(-.012,.335)],.0062,k=.002),paint('#3f7079',.2),.0045,None,worn=.6)
        s.put('chest',groove(s.ring((0,.004,.470),(.066,.066),(.013,.020),(5,0,0)),lambda p:np.arctan2(p[:,0],-p[:,1])*30/(2*np.pi),.0030),sage,.0050,None); s.put('hips',S.blend(S.ellipsoid((.188,.160,.115),(0,.0,.02)),S.ellipsoid((.170,.140,.07),(0,-.045,.0)),k=.05),sage)
        s.sleeves(sage,(.064,.064),(.063,.054),-.190,amp=.010); s.cuff(sage,.0375,(-.186,-.226),18)
        K=s.face(sk,1.13,nose=(.0095,.0160,.036,.023),ear=(.011,.021,.028,16),eye=(.034,.113,.0095,.0105),brow=('#5d4636',.017,.054,.1385,.0058,.0040),mouth=None)
        L=lambda p:np.interp(np.abs(p[:,0]),[0,.012,.030,.052,.074,.084],[.058,.060,.050,.052,.080,.112]); Q=S.blend(S.Offset(K,.0105),S.ellipsoid((.056,.046,.046),(0,-.064,.004)),k=.03); part('beanie_beard',strands(S.intersect(S.intersect(Q,Fn(lambda p:(p[:,2]-L(p))*.75),k=.006),half((0,-.012,0),(0,1,-.35)),k=.010),(0,-.02,.075),(0,-.9,.45),44,.0050,4,fade=.02),hair,.0040,None,parent=f.head,worn=.25)
        m=S.blend(cone((.008,-.118,.064),(.040,-.100,.046),.0115,.0055).symmetric_x(),S.ellipsoid((.016,.010,.009),(0,-.116,.064)),k=.012); part('beanie_tache',strands(m,(0,-.10,.085),(0,1,.2),40,.0030,5,fade=.01),hair,.0032,None,parent=f.head,worn=.25)
        C=S.blend(S.ellipsoid((.104,.112,.112),(0,.006,.150)),S.ellipsoid((.070,.074,.060),(.006,.034,.246)),k=.06); C=S.intersect(C,half((0,0,.138),(0,-.20,-1)),k=.004); lo,hi=C.bounds(); D=Fn(lambda p:C.distance(p)+.007*np.exp(-((p[:,2]-.232-.25*p[:,1])/.009)**2)+.006*np.exp(-((p[:,2]-.262+.30*p[:,0]-.15*p[:,1])/.007)**2),lo,hi); part('beanie_cap',strands(D,(.004,.030,.26),(0,.10,1),38,.0052,6),must,.0046,None,parent=f.head,worn=.45)
        z0=lambda p:.162-.20*(p[:,1]+.10); O=S.ellipsoid((.115,.123,.123),(0,.006,.150)); part('beanie_brim',groove(S.intersect(O,Fn(lambda p:np.abs(p[:,2]-z0(p)-.012)-.0235,(-1,)*3,(1,)*3),k=.010),lambda p:np.arctan2(p[:,0],-p[:,1])*46/(2*np.pi),.0040),must,.0042,None,parent=f.head,worn=.45)
        part('beanie_hair',strands(S.intersect(S.intersect(S.ellipsoid((.0945,.107,.112),(0,.002,.112)),half((0,0,.145),(0,-.2,1)),k=.004),S.intersect(half((0,.004,0),(0,-1,0)),half((0,0,.045),(0,0,-1)),k=0),k=.006),(0,.02,.24),(0,0,1),40,.0040,8),hair,.0044,None,parent=f.head,worn=.2)
        s.fist(sk,'L',curl=(14,18,14)); s.fist(sk,'R',curl=(20,24,16),thumb='tuck'); s.legs('#8b8378',(.092,.074,.066,.056)); s.shoes('#c9c2b2','#8f897d'); s.q.update(brow=.25,hips=-1.,chest=2.,neck=7.,head=-13.,feet=(.19,-.50),toe=20.,knee=(.35,-.3,1.),y=.03); s.hands=s.h_beanie
    def h_beanie(s,a):
        """arms folded: the right forearm over the left, left hand under the right arm (places in the space of the chest)"""
        C=s.C; R=C.to_3x3(); s.arm('L',C@Vector((-.075,-.185,.175)),R@Vector((-1,.10,.05)),R@Vector((.1,1,0)),(.75,-.25,-.75)); s.arm('R',C@Vector((.060,-.212,.205)),R@Vector((1,.28,.10)),R@Vector((-.25,1,-.12)),(-.75,-.25,-.75))
    def _elder(s):
        """seventy: bald crown, white hair at the sides, thick white brows and moustache, cardigan, both hands on his stick"""
        f=s.f; card,shirt,white,sk=paint('#b48b58',.30),paint('#e2dac9',.2),hairs('#f0ebdf',.2),skin('#cd9f78',blush=.35,nose=.35); brown=paint('#6d4a32',.2)
        B=s.trunk(((.156,.120,.205),.258,.014),((.156,.138,.155),.078,-.004),(.055,.055),.08); J=S.Offset(B,.012); V=[(-.040,.56),(.040,.56),(.040,.44),(.004,.232),(-.040,.44)]; fr=half((0,-.02,0),(0,1,0)); s.put('chest',S.subtract(J,S.intersect(prism(V),fr),k=.004),card); s.put('chest',panel(B,[(x*1.3,z-.012) for x,z in V],.0),shirt,.0065,.05)
        band=[(.050,.462),(.068,.470),(.058,.43),(.022,.232),(.018,.10),(.018,-.06),(-.006,-.06),(-.006,.215),(.004,.228),(.038,.43)]; s.put('chest',panel(B,band,.019),card,.0055,.045); s.put('chest',panel(B,[(-x,z) for x,z in band[:4]]+[(-.004,.190),(-.003,.225),(-.036,.43)],.0185),card,.0055,.045); s.buttons('chest',S.Offset(B,.019),[(.006,.195),(.006,.135),(.006,.075),(.006,.015)],.0088,.004,brown); s.buttons('chest',B,[(0,.41),(0,.36),(0,.31),(0,.262)],.0052,.003,paint('#b9ad98',.1)); s.put('chest',panel(J,[(.056,.095),(.128,.095),(.126,.0),(.058,.0)],.006,both=True),card,.0065,.045); s.put('chest',panel(J,[(.054,.100),(.130,.100),(.130,.082),(.054,.082)],.011,both=True),card,.0050,.04)
        K=cone((0,.008,.42),(0,.002,.515),.078,.050); s.shirtcollar(K,shirt,.504,((.004,.470),(.022,.498),(.054,.500),(.052,.452),(.022,.436)),.006); s.put('hips',S.blend(S.ellipsoid((.164,.148,.10),(0,.0,.02)),S.ellipsoid((.150,.126,.065),(0,-.045,.0)),k=.05),card); s.sleeves(card,(.055,.050),(.050,.043),-.196,amp=.008); s.cuff(card,.0385,(-.188,-.214),16)
        s.face(sk,1.14,skull=(.089,.102,.117),jaw=(.060,.057,.054),nose=(.0098,.0172,.041,.024),ear=(.012,.025,.039,22),eye=(.033,.109,.0088,.0090),brow=None,mouth=None,neck=.042)
        for i,g in enumerate((1,-1)): o=np.array((g*.038,-.104,.141)); b=joint(f.head,o,name='brow'); s.brows.append((b,g,Vector(o))); part('elder_brow',strands(S.spline_tube(np.array([(g*.013,-.110,.138),(g*.034,-.108,.146),(g*.056,-.094,.141),(g*.071,-.082,.128)])-o,[.0075,.0098,.0082,.0030],10),(-g*.04,.02,-.02),(0,1,.1),30,.0040,i,fade=.01),white,.0034,None,parent=b,worn=.2)
        m=S.blend(cone((.010,-.119,.060),(.040,-.104,.040),.0135,.0095).symmetric_x(),cone((.040,-.104,.040),(.056,-.088,.016),.0095,.0035).symmetric_x(),k=.012); part('elder_tache',strands(m,(0,-.09,.095),(0,1,.15),44,.0040,5,fade=.01),white,.0034,None,parent=f.head,worn=.2)
        H=S.intersect(S.Offset(s.skull,.0085),S.intersect(Fn(lambda p:(p[:,2]-np.interp(p[:,1],[-.02,.03,.09],[.150,.138,.118]))*.8),S.intersect(half((0,0,.052),(0,.0,-1)),half((0,-.022,0),(0,-1,.25)),k=.004),k=.006),k=.006); H=S.blend(H,S.ellipsoid((.021,.040,.030),(.093,.036,.112)).symmetric_x(),S.ellipsoid((.013,.022,.018),(.104,.050,.130)).symmetric_x(),k=.016); part('elder_hair',strands(H,(0,-.02,.19),(0,.15,1),46,.0052,6,twist=3.),white,.0040,None,parent=f.head,worn=.2)
        s.fist(sk,'R',grip=.0135,thumb='over'); s.fist(sk,'L',curl=(20,34,26),thumb='tuck'); s.legs('#8d867b',(.078,.062,.056,.048)); s.shoes('#6f4b35','#4a3a30')
        t=s.stick=joint(f.root,name='stick'); w=wood('#7a4e30',tone=.4,fine=.25,rough=.45,scale=1.6,key='stick'); P=bez([(0,0,0),(.004,0,.30),(-.003,0,.58),(0,0,.735),(0,-.012,.778),(0,-.040,.790),(0,-.066,.778),(0,-.074,.752)],40); mesh('stick',*tube(None,P,np.interp(np.linspace(0,1,len(P)),[0,.7,1],[.0095,.0120,.0125]),seg=9),w,t); mesh('ferrule',*tube(None,[(0,0,-.002),(.0005,0,.035)],.0125,seg=10),flat('#b7a98d',.4,.5),t)
        s.q.update(hips=7.,chest=9.,neck=10.,head=-24.,feet=(.15,-.36),toe=16.,knee=(.25,-.3,1.),brow=.05); s.hands=s.h_elder
    def h_elder(s,a):
        """the stick stands on the floor and rocks like an oar"""
        w=a['sway']; o=Vector((0,-.43,.012)); s.stick.location=o; s.stick.rotation_euler=(math.radians(-7.5+4.5*w),0,0); M=s.stick.matrix_basis; R=M.to_3x3(); C=M@Vector((0,-.026,.787)); s.hold('R',C,R@Vector((0,1,.05)),R@Vector((.10,0,-1)),.0125,0,(-.8,.1,-.7)); s.arm('L',C+Vector((.062,.050,.058)),Vector((-.80,-.62,-.26)),(-.1,-.1,-1),(.8,.1,-.7))

    def _rider(s):
        """the delivery rider: full helmet, dark visor, lime vest with bright bands, a bag in one hand; he has no face, so his body talks"""
        f=s.f; jac,lime,refl,orange=paint('#7c8794',.26),paint('#c3d24a',.22),paint('#e3e6e6',.12,rough=.35,spec=.6,tone=.08),paint('#dc7b3a',.25); white=paint('#e9e3d4',.3,rough=.45,spec=.5,tone=.12); dark=paint('#4c4f55',.2)
        B=s.trunk(((.168,.128,.21),.262,.006),((.158,.134,.165),.080,.0),(.060,.060),.08); J=S.Offset(B,.006); s.put('chest',J,jac); s.put('hips',S.blend(S.ellipsoid((.165,.142,.10),(0,.0,.03)),S.ellipsoid((.152,.128,.07),(0,-.01,-.02)),k=.05),jac)
        arm_=S.ellipsoid((.062,.16,.115),(.205,.0,.385)).symmetric_x(); cut_=lambda n:S.subtract(S.subtract(S.intersect(n,S.intersect(half((0,0,-.045),(0,0,-1)),half((0,0,.475),(0,0,1)),k=0),k=.005),arm_,k=.006),S.intersect(prism([(-.050,.60),(.050,.60),(.050,.45),(.010,.34),(.003,-.2),(-.003,-.2),(-.010,.34),(-.050,.45)]),half((0,-.0,0),(0,1,0)),k=0),k=.004)
        s.put('chest',cut_(S.Offset(B,.017)),lime,.0072,.060); N_=S.Offset(B,.0202); slab=lambda a,b:Fn(lambda p:np.abs(p[:,2]-(a+b)/2)-(b-a)/2); s.put('chest',cut_(S.intersect(N_,slab(.098,.132),k=.002)),refl,.0055,.06,worn=.2); s.put('chest',cut_(S.intersect(N_,slab(.204,.238),k=.002)),refl,.0055,.06,worn=.2); s.put('chest',cut_(S.intersect(N_,Fn(lambda p:np.maximum(np.abs(np.abs(p[:,0])-.084)-.0165,.236-p[:,2])),k=.002)),refl,.0055,.06,worn=.2)
        s.put('chest',S.subtract(cone((0,.012,.41),(0,.004,.520),.092,.066),cone((0,.0,.46),(0,-.004,.62),.060,.056),k=.004),jac,.0065,.045); part('rider_buff',S.capsule((0,0,-.05),(0,0,.06),.052),dark,.0070,.03,parent=f.neck); f.head.scale=(1.05,)*3
        E=S.blend(S.ellipsoid((.126,.146,.130),(0,.006,.122)),S.ellipsoid((.094,.074,.058),(0,-.076,.034)),k=.055); E=S.intersect(E,half((0,0,-.012),(0,.12,-1)),k=.012); s.face_=E; s.sk=(.126,.146,.13); rr=lambda x,z0,z1,r:[(sx*(x-r)+r*math.cos(a),(z0+r if q>1 else z1-r)+r*math.sin(a)) for q,sx in ((0,1),(1,-1),(2,-1),(3,1)) for a in np.radians(np.linspace(q*90,q*90+90,5))]
        part('rider_helmet',E,white,.0055,.055,.6,f.head,worn=.7); part('rider_seal',panel(E,rr(.112,.062,.176,.036),.0035),paint('#5a5d63',.1),.0048,None,parent=f.head,worn=.2); vis=prism(rr(.106,.066,.172,.034)); part('rider_visor',S.intersect(Fn(lambda p:np.maximum((-.1535+2.4*p[:,0]**2+260*p[:,0]**4+2.4*(p[:,2]-.119)**2-p[:,1])*.72,p[:,1]+.055),(-.11,-.16,.060),(.11,-.05,.178)),vis,k=.007),shine('#15181c',.10,.02),.0036,None,parent=f.head,worn=0)
        st=S.intersect(S.intersect(S.Offset(E,.0025),Fn(lambda p:np.abs(p[:,0])-.021),k=.002),Fn(lambda p:np.maximum(.176-p[:,2],0)*(p[:,1]<0)-.002+np.maximum(.010-p[:,2],0)*(p[:,1]>=0)),k=0); part('rider_stripe',S.intersect(S.intersect(S.Offset(E,.0025),Fn(lambda p:np.abs(p[:,0])-.021),k=.002),Fn(lambda p:np.where(p[:,1]<.0,.178-p[:,2],.012-p[:,2])),k=.002),orange,.0050,None,parent=f.head,worn=.7)
        for g in (1,-1): studs('hinge',[((g*.1235,-.022,.122),(g,-.25,0),.017,.006)],orange,f.head,18)
        for x in (-.021,0,.021): s.line('head',E,[(x,.008),(x,.020),(x,.032)],.0040,dark,lift=-.0008)
        s.sleeves(jac,(.0585,.053),(.053,.047),-.196); s.cuff(dark,.0400,(-.188,-.212),14); g_=paint('#6a625a',.3)
        s.fist(g_,'R',grip=.012,thumb='over',fat=1.08); s.fist(g_,'L',curl=(52,66,44),index=(5,8,6),thumb='tuck',fat=1.08); s.legs('#6d737b',(.088,.068,.064,.054)); s.shoes('#e0d9ca','#d9793f')
        b=s.bag=joint(f.root,name='bag'); w=paint('#f0ede6',.0,rough=.30,spec=.6,tone=.10); lo=S.blend(S.rounded_box((.112,.074,.088),.030,(0,0,-.318)),S.ellipsoid((.062,.036,.060),(0,0,-.205)),k=.07); part('bag',strands(lo,(0,0,-.17),(0,0,1),22,.0050,2,twist=3.,fade=.05),w,.0065,.045,.6,parent=b,worn=0); part('box',S.rounded_box((.094,.058,.030),.008,(.0,-.022,-.345)),paint('#d9b184',.1),.007,None,parent=b,worn=.2)
        for y in (-.013,.013): mesh('strap',*tube(None,bez([(-.036,y*1.6,-.185),(-.052,y*1.3,-.105),(-.050,y,-.030),(-.026,y*.8,.0),(.026,y*.8,.0),(.050,y,-.030),(.052,y*1.3,-.105),(.036,y*1.6,-.185)],30),.0072,seg=8,flat=.55),w,b)
        if s.sitting: s.q.update(feet=(.13,-.43))
        else: s.q.update(y=.0,hips=2.,chest=1.,neck=2.,head=-6.,stand=-.022,side=(-.028,4.5),feet=(.150,-.085),feetR=(.062,.020),toe=16.,knee=(.18,-1.,.1))
        s.hands=s.h_rider
    def h_rider(s,a):
        t=a['t']; b=s.bag
        if s.sitting: z=max((s.f.p['thigh'+c].matrix_basis@Vector((0,-np.interp(.24,[0,.375],s.rt)-.004,-.24))).z for c in 'LR'); y=s.room(-.225,.10,.150,.062); b.location=(0,y,z+.402); b.rotation_euler=(0,0,0); [s.arm(c,Vector((g*.125,y+.075,z+.215)),Vector((-g*.55,-1,-.45)),(-g*.6,.1,-.75),(g*.8,.2,-.6)) for c,g in (('L',1),('R',-1))]; return
        w=math.sin(2*math.pi*t/2.9); C=s.C@Vector((-.165,-.285,.150))+Vector((0,.002*w,.003*w)); b.location=C; b.rotation_euler=(math.radians(1.6*math.sin(2*math.pi*t/1.45+.4)),math.radians(2.2*w),math.radians(12)); s.hold('R',C,(-1,.18,.0),(0,.10,1),.0100,0,(-.55,.55,-.8))
        p=a.get('point',0.); p=p*p*(3-2*p); q0=Vector((.262,-.055,.800)); q1=s.C@Vector((.318,-.170,.560)); q=q0.lerp(q1,p)+Vector((.05,-.12,0))*math.sin(math.pi*p); d=Vector((-.05,-.25,-1)).lerp(Vector((.03,-.16,1.)),p); n=Vector((-1,.05,.0)).lerp(Vector((-.45,-.85,0.)),p); s.arm('L',q,d,n,Vector((.55,.6,-.7)).lerp(Vector((1.,.10,-1.)),p))
    def _guard(s):
        """the guard: a barrel in navy, peaked cap, brass buttons; very correct, very moved"""
        f=s.f; navy,dk,gold,sk=paint('#4d5b75',.24),paint('#414b5e',.2),flat('#d9b25a',.32,.6,metal=.55),skin('#c6956e',blush=.40,nose=.32); shirt=paint('#c9d5dd',.15); cream=paint('#eadfc4',.1)
        B=s.trunk(((.190,.150,.215),.262,.004),((.188,.172,.17),.074,-.018),(.064,.063),.09); s.put('chest',B,navy,.0085,.062); s.put('hips',S.blend(S.ellipsoid((.192,.172,.115),(0,-.004,.02)),S.ellipsoid((.172,.140,.07),(0,-.05,.0)),k=.05),navy); V=[(-.034,.56),(.034,.56),(.030,.45),(.0,.352),(-.030,.45)]
        K=cone((0,.004,.42),(0,.0,.520),.088,.058); s.put('chest',S.subtract(S.subtract(cone((0,.012,.42),(0,.008,.500),.100,.074),cone((0,.008,.43),(0,.0,.60),.084,.054),k=.004),prism([(-.10,.60),(.10,.60),(.022,.42),(-.022,.42)]),k=.006),navy,.0062,.045); s.shirtcollar(K,shirt,.506); s.put('chest',panel(B,[(-.040,.47),(.040,.47),(.0,.352)],.0035),shirt,.0060,.05); s.put('chest',panel(B,[(.030,.462),(.052,.486),(.092,.425),(.060,.385),(.006,.338),(.001,.350)],.012,both=True),navy,.0055,.045); s.put('chest',panel(K,[(-.017,.472),(.017,.472),(.012,.432),(-.012,.432)],.016,k=.008),dk,.0040,.020,.6); s.put('chest',panel(B,[(-.012,.445),(.012,.445),(.013,.352),(-.013,.352)],.0115),dk,.0042,.022,.6)
        s.line('chest',B,[(.004,.345),(.006,.22),(.004,.10),(.0,-.02)],.0024,dk); s.buttons('chest',B,[(.006,.300),(.007,.220),(.006,.140),(.004,.062)],.0112,.0050,gold); s.put('chest',panel(B,[(.066,.292),(.140,.292),(.136,.198),(.070,.198)],.006,both=True),navy,.0062,.05); s.put('chest',panel(B,[(.063,.298),(.143,.298),(.140,.266),(.103,.254),(.066,.266)],.0115,both=True),navy,.0052,.04); s.buttons('chest',S.Offset(B,.0115),[(.103,.270),(-.103,.270)],.0072,.0035,gold)
        s.put('chest',S.intersect(S.Offset(B,.007),Fn(lambda p:np.maximum(np.hypot(np.maximum(np.abs(np.abs(p[:,0])-.125)-.030,0),np.maximum(np.abs(p[:,1]-.006)-.016,0))-.012,.40-p[:,2])),k=.003),dk,.0052,.05)
        for g in (1,-1): p=S.Offset(B,.007).raycast([(g*.092,.006,.7),(g*.128,.006,.7),(g*.158,.006,.7)],[(0,0,-1.)]*3,1.,48,1e-4)[0]; studs('bar',[(q,(0,0,1),.0068,.0035) for q in p[:2]],gold,f.chest,10)
        mesh('cord',*tube(None,np.concatenate([(lambda p,n:p+n*.005)(*on(B,x,z)) for x,z in [bez([(-.150,0,.432),(-.128,0,.36),(-.118,0,.300),(-.106,0,.268)],14)[:,[0,2]].T]]),.0052,seg=7),cream,f.chest)
        p,n=on(B,[.103],[.332]); part('badge',S.blend(S.ellipsoid((.017,.0045,.017)),S.ellipsoid((.010,.0045,.012),(0,0,-.016)),k=.01),gold,.0036,None,parent=joint(f.chest,p[0]+n[0]*.002,(-8,0,8)),worn=0)
        s.sleeves(navy,(.0625,.056),(.056,.049),-.196); s.cuff(dk,.0480,(-.168,-.180)); s.cuff(shirt,.0400,(-.19,-.214))
        K=s.face(sk,1.13,skull=(.090,.101,.110),jaw=(.077,.065,.060),jz=.040,cheek=.6,nose=(.0108,.0178,.034,.022),ear=(.012,.022,.031,16),eye=(.035,.110,.0092,.0102),brow=('#4b4039',.015,.058,.1330,.0080,.0058),mouth=(.042,.024,-.0010),thick=.0021,neck=.052)
        part('guard_hair',strands(S.intersect(S.ellipsoid((.0965,.108,.112),(0,.0,.114)),S.intersect(half((0,0,.166),(0,0,1)),Fn(lambda p:(np.interp(p[:,1],[-.050,-.030,-.016,.03,.09],[.164,.088,.118,.100,.060])-p[:,2])*.75),k=0),k=.005),(0,.02,.24),(0,0,1),46,.0038,9),hairs('#8b857d'),.0042,None,parent=f.head,worn=.2)
        part('guard_cap',S.blend(S.ellipsoid((.142,.148,.031)).rotated((-13,0,0)).at((0,-.002,.246)),S.ellipsoid((.104,.115,.052),(0,.001,.204)),k=.035),navy,.0058,.055,parent=f.head,worn=.5); part('guard_band',s.ring((0,-.001,.180),(.0985,.1115),(.0105,.0215),(-5,0,0),4.),dk,.0050,.05,parent=f.head); part('guard_cordel',s.ring((0,-.002,.1625),(.1075,.1210),(.0042,.0045),(-5,0,0),2.),gold,.0036,None,parent=f.head,worn=0)
        part('guard_peak',S.intersect(S.ellipsoid((.094,.086,.0080)).rotated((9,0,0)).at((0,-.108,.160)),half((0,-.090,0),(0,1,0)),k=.004),paint('#3f444d',.12,rough=.12,spec=.7,tone=.05),.0046,None,parent=f.head,worn=.3); part('guard_star',S.blend(S.ellipsoid((.017,.0055,.0135)),S.ellipsoid((.0065,.0055,.022)),k=.006),gold,.0034,None,parent=joint(f.head,(0,-.139,.228),(-20,0,0)),worn=0)
        s.fist(sk,curl=(14,20,14)); s.legs('#5d6a80',(.094,.074,.066,.054)); s.shoes('#4f4642','#3a3532'); s.q.update(hips=2.,chest=2.,neck=1.,head=-8.,feet=(.150,-.42),toe=14.,knee=(.22,-.3,1.),rest=(.0,.268),elbow=(.95,.25,-.55),brow=-.12)
    def _mop(s):
        """the cleaning lady: head cloth with a knot, coral rubber gloves, the mop held upright like an oar"""
        f=s.f; mint,coral,cloth,sk=paint('#94b3ad',.30),paint('#e58273',.08,rough=.38,spec=.5,tone=.08),paint('#ece2cb',.2),skin('#cc9e77',blush=.55,nose=.25); cream=paint('#efe6d2',.15); blue=paint('#5e86a8',.1); red=paint('#cf5f52',.1)
        B=s.trunk(((.162,.132,.20),.260,.008),((.178,.160,.17),.068,-.010),(.058,.058),.08,(S.ellipsoid((.062,.052,.056),(.058,-.080,.258)).symmetric_x(.03),)); s.put('chest',B,mint); s.put('hips',S.blend(S.ellipsoid((.184,.164,.115),(0,.0,.02)),S.ellipsoid((.166,.140,.07),(0,-.055,.0)),k=.05),mint); K=cone((0,.004,.42),(0,.0,.515),.082,.050); s.shirtcollar(K,cream,.500,((.004,.460),(.024,.498),(.066,.502),(.074,.440),(.034,.414)),.007); s.line('chest',B,[(.0,.41),(.004,.30),(.004,.15),(0,.0)],.0022,paint('#6d8d88',.1)); s.buttons('chest',B,[(.002,.385),(.004,.305),(.004,.225),(.003,.145),(.002,.065)],.0092,.0040,cream); s.put('chest',panel(B,[(.054,.110),(.132,.110),(.128,.005),(.058,.005)],.007,both=True),mint,.0065,.05); s.put('chest',panel(B,[(.052,.114),(.134,.114),(.134,.094),(.052,.094)],.011,both=True),cream,.0050,.04)
        s.sleeves(mint,(.060,.056),(.055,.046),-.112); G=S.intersect(S.blend(cone((0,0,-.112),(0,0,-.235),.0490,.0345),cone((0,0,-.080),(0,0,-.116),.0625,.0530),k=.014),half((0,0,-.080),(0,0,1)),k=.004); s.put('fore',G,coral,.0055,.030,.6,worn=0); s.put('fore',S.torus(.0595,.0042,(0,0,-.082)),coral,.0036,None,worn=0)
        K=s.face(sk,1.13,skull=(.087,.098,.106),jaw=(.068,.060,.056),cheek=1.3,nose=(.0082,.0142,.031,.018),ear=None,eye=(.035,.112,.0098,.0105),brow=('#5b463a',.019,.054,.143,.0046,.0034),mouth=(.045,.021,.0055),thick=.0021,neck=.041)
        H=S.ellipsoid((.099,.112,.110),(0,.004,.120)); front=lambda p:np.interp(p[:,1],[-.12,-.075,-.045,-.010,.05,.11],[.170,.158,.118,.062,.042,.030]); part('mop_hair',strands(S.intersect(S.Offset(H,-.004),Fn(lambda p:(front(p)-.012-p[:,2])*.75),k=.006),(0,-.02,.24),(0,-.2,1),40,.0045,2),hairs('#5a463c'),.0044,None,parent=f.head,worn=.2)
        C=S.intersect(S.blend(H,S.ellipsoid((.060,.040,.045),(0,.092,.072)),k=.05),Fn(lambda p:(front(p)-p[:,2])*.75),k=.006); o=part('mop_cloth',strands(C,(0,.122,.066),(0,.85,-.35),26,.0046,3,fade=.05),cloth,.0046,.05,.5,f.head); dots(o,.0078,.034,red,f.head,3); o=part('mop_brim',S.intersect(S.Offset(C,.0060),Fn(lambda p:np.abs(front(p)+.011+.10*np.abs(p[:,0])*(p[:,1]<-.05)-p[:,2])*.72-.0110),k=.006),cloth,.0046,.03,parent=f.head,worn=.3); dots(o,.0060,.030,red,f.head,6)
        part('mop_knot',S.blend(S.ellipsoid((.028,.020,.023),(0,.140,.062)),cone((.014,.142,.062),(.104,.138,.064),.010,.026).symmetric_x(),cone((.010,.144,.052),(.040,.160,-.040),.009,.022).symmetric_x(),k=.012),cloth,.0046,.030,parent=f.head)
        s.fist(coral,'LR',grip=.0155,thumb='over',fat=1.12,size=1.10); o=s.legs('#8b7a94',(.092,.072,.066,.056)); [dots(q,.0075,.048,paint('#d9b9a6',.1),s.f.p['thigh'+c],7+i) for i,(q,c) in enumerate(zip(o,'LR'))]; s.shoes('#e07b6d','#efe6d2')
        m=s.pole=joint(f.root,name='mop'); w=wood('#c39a62',tone=.35,fine=.25,rough=.6,scale=1.6,key='mopstick'); L=1.80; mesh('shaft',*tube(None,bez([(0,0,0),(.005,0,.5),(-.004,0,1.1),(0,0,L)],24),.0150,seg=10),w,m); part('clamp',S.blend(S.rounded_box((.052,.022,.024),.012,(0,0,L+.010)),cone((0,0,L-.07),(0,0,L),.021,.024),k=.02),blue,.0052,.03,parent=m); q=rng('mop'); A=[]
        for i in range(64): a=2*np.pi*(i*.618034%1); u=(i+.5)/64; r=.055+.075*u**.7+.008*q.normal(); z=L+.030; l=.20+.13*q.random()+.05*u; A.append(tube(None,bez([(.030*math.cos(a)*u,.014*math.sin(a)*u,z-.01),(r*.55*math.cos(a),r*.50*math.sin(a),z+.040-.020*u),(r*1.02*math.cos(a+.1),r*.92*math.sin(a+.1),z-.030),(r*(1.12+.1*q.normal())*math.cos(a+.18),r*math.sin(a+.18),z-.55*l),(r*(1.10+.18*q.normal())*math.cos(a+.15+.2*q.normal()),r*1.02*math.sin(a+.2*q.normal()),z-l)],14),np.interp(np.linspace(0,1,13),[0,.3,.9,1],[.0085,.0110,.0105,.0070]),seg=7))
        mesh('yarn',*join(A),paint('#efe8d8',.0,tone=.25,scale=3.),m); s.q.update(brow=.15,feet=(.155,-.40),toe=10.,knee=(.24,-.3,1.),chest=5.); s.hands=s.h_mop
    def h_mop(s,a):
        """the mop stands on the floor and goes along like an oar"""
        w=a['sway']; m=s.pole; b=math.sin(2*math.pi*a['t']/5.3)*.006; ax=Vector((-.138-.030*w+b,.145-.105*w,1.)).normalized(); O=Vector((.045,-.430,.012)); m.location=O; m.rotation_mode='QUATERNION'; m.rotation_quaternion=ax.to_track_quat('Z','Y'); hz=s.h+s.f.hipz; P=lambda z:O+ax*((hz+z-.012)/ax.z); s.hold('R',P(.425),ax,Vector((.80,-.60,0)),.0150,18,(-.85,.1,-.7)); s.hold('L',P(.245),ax,Vector((-1,-.55,0)),.0150,16,(1.,-.85,-.35))
    def _granny(s):
        """very small: silver bun with a jade pin, quilted vest, a tied bundle on her lap, white rubber shoes"""
        f=s.f; jade,blouse,rasp,sk=paint('#86a791',.28),paint('#eadfca',.2),paint('#bb5a72',.22),skin('#d0a37e',blush=.50,nose=.2); cream=paint('#efe4cb',.15); hair=hairs('#d8d2c5',.15)
        B=s.trunk(((.152,.128,.19),.250,.014),((.172,.158,.165),.068,-.004),(.057,.056),.09); s.put('chest',B,blouse); arm_=S.ellipsoid((.058,.15,.105),(.180,.0,.375)).symmetric_x(); V=prism([(-.052,.60),(.052,.60),(.046,.44),(.004,.300),(-.046,.44)]); q=S.subtract(S.subtract(S.intersect(S.Offset(B,.017),S.intersect(half((0,0,-.03),(0,0,-1)),half((0,0,.462),(0,0,1)),k=0),k=.006),arm_,k=.006),S.intersect(V,half((0,-.0,0),(0,1,0)),k=0),k=.005); s.put('chest',groove(q,lambda p:np.arctan2(p[:,0],-p[:,1])*50/(2*np.pi),.0042),jade,.0056,.06,.5)
        for g in (1,-1): s.line('chest',S.Offset(B,.017),[(g*.050,.462),(g*.044,.43),(g*.004,.296)],.0052,cream)
        s.line('chest',S.Offset(B,.017),[(.0,.296),(.002,.18),(0,.0)],.0048,cream); s.put('chest',S.intersect(cone((0,.004,.41),(0,.0,.500),.076,.047),half((0,0,.488),(0,.3,1)),k=.004),blouse,.0060,.04); s.line('chest',cone((0,.004,.41),(0,.0,.500),.076,.047),[(.030,.486),(.010,.452),(-.014,.420)],.0048,cream,lift=.001); s.line('chest',cone((0,.004,.41),(0,.0,.500),.076,.047),[(-.030,.486),(-.010,.456),(-.004,.446)],.0048,cream,lift=.001)
        s.put('hips',S.blend(S.ellipsoid((.180,.164,.115),(0,.0,.02)),S.ellipsoid((.170,.145,.075),(0,-.07,.005)),k=.05),paint('#8d93a6')); s.sleeves(blouse,(.058,.056),(.056,.048),-.166); s.cuff(jade,.0400,(-.162,-.178))
        K=s.face(sk,1.15,skull=(.086,.098,.104),jaw=(.066,.058,.052),cheek=1.3,nose=(.0082,.0142,.030,.018),ear=(.010,.021,.032,10),eye=(.034,.108,.0088,.0088),brow=('#b9b0a3',.018,.053,.138,.0044,.0032),mouth=(.042,.018,.0060),neck=.038); wr=flat('#94694a',.7)
        for g in (1,-1): s.line('head',K,[(g*.030,.082),(g*.043,.060),(g*.042,.036)],.0011,wr,lift=-.0002); s.line('head',K,[(g*.054,.106),(g*.064,.100),(g*.070,.101)],.0010,wr); s.line('head',K,[(g*.054,.112),(g*.064,.114),(g*.071,.119)],.0010,wr)
        s.line('head',K,[(-.026,.158),(0,.161),(.026,.158)],.0009,wr); y=[-.12,-.085,-.055,-.030,-.010,.05,.11]; z=[.182,.172,.138,.100,.082,.052,.036]; H=S.intersect(S.ellipsoid((.0990,.1120,.1165),(0,.003,.1155)),Fn(lambda p:(np.interp(p[:,1],y,z)-.30*np.minimum(np.abs(p[:,0]),.055)*np.clip((-.040-p[:,1])/.02,0,1)-p[:,2])*.70),k=.006); lo,hi=H.bounds(); H2=Fn(lambda p:H.distance(p)+.0075*np.exp(-(p[:,0]/.0042)**2)*(p[:,2]>.12),lo,hi)
        part('granny_hair',strands(H2,(0,.115,.075),(0,1,-.28),54,.0034,4,fade=.05),hair,.0038,None,parent=f.head,worn=.15); part('granny_bun',strands(S.ellipsoid((.050,.036,.041),(0,.126,.056)),(0,.126,.056),(0,1,-.1),16,.0048,5,twist=40.,fade=.012),hair,.0038,None,parent=f.head,worn=.15); pj=joint(f.head,(0,.137,.060),(0,-9,0),name='pin'); mesh('pin',*tube(None,[(-.128,0,0),(0,0,0),(.120,0,0)],[.0050,.0066,.0078],seg=9),flat('#6fb79c',.16,.7),pj); balls('pinhead',[((.127,0,0),.0150)],flat('#6fb79c',.16,.7),pj)
        s.fist(sk,curl=(22,28,20),thumb='tuck'); s.legs('#8d93a6',(.090,.074,.068,.060),hem=-.325); s.shoes('#f0ebdf','#f0ebdf')
        b=s.bag=joint(f.root,name='bundle'); W=S.blend(S.ellipsoid((.138,.108,.082),(0,0,.078)),S.rounded_box((.095,.070,.050),.030,(0,0,.060)),k=.05); o=part('bundle',strands(W,(0,0,.17),(0,0,1),20,.0065,1,twist=2.5,fade=.03),rasp,.0060,.045,.7,parent=b); dots(o,.0085,.050,paint('#e9c98f',.1),b,2,lambda V:V[:,2]>.02); part('tie',S.blend(S.ellipsoid((.024,.022,.018),(0,0,.168)),cone((.010,0,.170),(.066,-.014,.206),.009,.022).symmetric_x(),cone((.008,-.008,.166),(.044,-.052,.166),.009,.019).symmetric_x(),k=.010),rasp,.0050,.03,parent=b)
        s.q.update(hips=6.,chest=10.,neck=8.,head=-19.,feet=(.080,-.36),toe=3.,knee=(.03,-.3,1.),heel=.35,brow=.2); s.hands=s.h_lap
    def h_lap(s,a):
        z=max((s.f.p['thigh'+c].matrix_basis@Vector((0,-np.interp(.22,[0,.375],s.rt)-.004,-.22))).z for c in 'LR'); s.bag.location=(0,s.room(-.235,.110,.160,.108),z-.006); s.bag.rotation_euler.x=math.radians(-5); M=s.bag.matrix_basis
        for c,g in (('L',1),('R',-1)): s.arm(c,M@Vector((g*.128,.020,.148)),Vector((-g*.62,-1,-.42)),(-g*.45,-.05,-1),pole=(g*.85,.2,-.6))
    def _student(s):
        """the student: straight bob with a yellow clip, wine red school track suit, a big blue backpack worn in front and hugged"""
        f=s.f; wine,stripe,blue,sk=paint('#93474c',.28),paint('#efe5cf',.12),paint('#6f9dbd',.28),skin('#dab28d',blush=.50,nose=.15); hair=hairs('#3f3430'); web=paint('#4f7391',.2)
        B=s.trunk(((.150,.118,.20),.260,.008),((.150,.132,.16),.075,.0),(.056,.055),.08); s.put('chest',B,wine); s.put('hips',S.blend(S.ellipsoid((.160,.142,.105),(0,.0,.02)),S.ellipsoid((.148,.124,.065),(0,-.045,.0)),k=.05),wine); s.put('chest',S.subtract(cone((0,.010,.41),(0,.004,.510),.082,.058),cone((0,.0,.44),(0,-.004,.60),.052,.048),k=.004),wine,.0060,.045); s.line('chest',S.Offset(cone((0,.010,.41),(0,.004,.510),.082,.058),.0),[(0,.500),(0,.45),(0,.41)],.0040,stripe)
        U,F_=s.f.A; s.sleeves(wine,(.056,.052),(.052,.044),-.184); s.cuff(wine,.0365,(-.178,-.206),16)
        for g,c in ((1,'L'),(-1,'R')):
            for k in (-.0085,.0085): mesh('stripe',*tube(None,[(g*(.0545),k-.002,-.02),(g*.0535,k,-.10),(g*.0505,k,-U+.006)],.0040,seg=6),stripe,f.p['up'+c]); mesh('stripe',*tube(None,[(g*.0510,k,-.004),(g*.0480,k,-.09),(g*.0430,k,-.176)],.0040,seg=6),stripe,f.p['fore'+c])
        K=s.face(sk,1.15,skull=(.087,.097,.106),jaw=(.063,.057,.054),jz=.046,cheek=1.,nose=(.0068,.0112,.028,.0155),ear=None,eye=(.0355,.108,.0108,.0135),brow=('#4b3c34',.021,.053,.140,.0040,.0030),mouth=(.043,.0135,.0040),thick=.0018,neck=.037)
        H=S.blend(S.ellipsoid((.105,.112,.114),(0,.003,.121)),S.ellipsoid((.118,.106,.080),(0,.010,.048)),k=.06); w=S.intersect(prism([(-.069,-.20),(.069,-.20),(.073,.05),(.068,.130),(.052,.158),(-.052,.158),(-.068,.130),(-.073,.05)]),half((0,-.036,0),(0,1,0)),k=.010); H=S.subtract(S.intersect(H,half((0,0,-.012),(0,0,-1)),k=.004),w,k=.006); H=S.subtract(H,S.ellipsoid((.090,.092,.115),(0,.0,.050)),k=.004); part('student_hair',strands(H,(0,.030,.22),(.0,.10,1),56,.0036,3),hair,.0046,None,parent=f.head,worn=.12)
        part('clip',S.rounded_box((.0045,.024,.0085),.0040).rotated((18,0,-34)).at((.0905,-.056,.142)),paint('#e3b23f',.1),.0028,None,parent=f.head)
        # the backpack in front
        b=s.bag=joint(f.chest,(0,-.205,.045),(7,0,0),name='backpack'); P=S.blend(S.rounded_box((.122,.072,.150),.052,(0,0,.165)),S.ellipsoid((.105,.060,.060),(0,0,.265)),k=.04); part('pack',P,blue,.0075,.058,parent=b); part('pocket',S.rounded_box((.088,.032,.066),.026,(0,-.066,.098)),blue,.0065,.05,parent=b); L=paint('#e9dfca',.1); s.line2(b,S.rounded_box((.088,.032,.066),.026,(0,-.066,.098)),[(-.062,.136),(0,.142),(.062,.136)],.0036,L); s.line2(b,P,[(-.098,.200),(-.088,.262),(0,.300),(.088,.262),(.098,.200)],.0042,web)
        mesh('loop',*tube(None,bez([(-.026,.030,.318),(-.022,.034,.350),(.022,.034,.350),(.026,.030,.318)],12),.0060,seg=7),web,b)
        for g in (1,-1): mesh('strap',*tube(None,bez([(g*.070,-.140,.330),(g*.082,-.090,.425),(g*.090,-.012,.480),(g*.096,.076,.452),(g*.104,.128,.360),(g*.122,.134,.240),(g*.152,.096,.150),(g*.160,.010,.110),(g*.120,-.130,.095)],44),.0200,seg=12,flat=.26,up=(0,0,1)),web,f.chest)
        # a tiny wooden boat hangs from the zip
        c=s.charm=joint(b,(.052,-.108,.130),name='charm'); mesh('string',*tube(None,[(0,0,0),(0,-.002,-.026)],.0014,seg=5),L,c); part('boat',S.subtract(S.ellipsoid((.021,.0085,.0095),(0,-.004,-.034)),S.ellipsoid((.024,.0060,.0085),(0,-.004,-.0262)),k=.002),paint('#8a5f3c',.1),.0024,None,parent=c); mesh('mast',*tube(None,[(-.004,-.004,-.036),(-.004,-.004,-.014)],.0012,seg=5),L,c)
        s.fist(sk,curl=(24,30,20),thumb='side'); s.legs(wine,(.080,.062,.056,.046)); [mesh('stripe',*tube(None,[(g*(.056),k-.004,-.02),(g*.051,k-.002,-.17),(g*.0465,k,-.330)],.0038,seg=6),stripe,f.p['shin'+c]) for g,c in ((1,'L'),(-1,'R')) for k in (-.008,.008)]; s.shoes('#efe9dc','#c9c2b4'); s.q.update(brow=.25,feet=(.070,-.40),toe=-9.,knee=(-.02,-.3,1.),chest=3.); s.hands=s.h_student
    def line2(s,j,node,P,r,m): Q=bez([(x,0,z) for x,z in P],16); p,N=on(node,Q[:,0],Q[:,2]); return mesh('line',*tube(None,p,r,seg=6),m,j)
    def h_student(s,a):
        M=s.C@s.bag.matrix_basis; R=M.to_3x3(); s.charm.rotation_euler=(-s.C.to_euler().x-math.radians(7),math.radians(4*math.sin(a['t']*2.1)),0)
        s.arm('L',M@Vector((.112,-.082,.190)),R@Vector((-1,-.20,-.10)),R@Vector((-.15,1,0)),(.85,-.1,-.7)); s.arm('R',M@Vector((-.108,-.090,.150)),R@Vector((1,-.20,-.04)),R@Vector((.15,1,0)),(-.85,-.1,-.7))
    def _office(s):
        """the office worker: sleeves rolled up, tie loosened, square glasses, hair that has had a long day; leans on his knees"""
        f=s.f; shirt,tie,hair,sk=paint('#dbe1e4',.26),paint('#4f837f',.28),hairs('#4d4038'),skin('#d0a57f',blush=.28,nose=.15); dk=paint('#a7b1b6',.1)
        B=s.trunk(((.166,.126,.21),.264,.006),((.158,.134,.16),.082,.0),(.059,.059),.08); s.put('chest',B,shirt); s.put('hips',S.blend(S.ellipsoid((.166,.146,.10),(0,.0,.02)),S.ellipsoid((.150,.124,.065),(0,-.04,.0)),k=.05),shirt); K=cone((0,.004,.42),(0,.0,.520),.082,.053); s.shirtcollar(K,shirt,.506,((.010,.448),(.030,.500),(.066,.502),(.070,.440),(.044,.408)),.008)
        s.line('chest',B,[(.0,.40),(.003,.30),(.003,.15),(0,-.02)],.0020,dk); s.buttons('chest',B,[(.003,.165),(.003,.085)],.0062,.0030,dk); s.put('chest',panel(B,[(.060,.310),(.122,.310),(.120,.235),(.091,.222),(.062,.235)],.006),shirt,.0055,.04); s.put('chest',panel(B,[(-.012,.408),(.012,.408),(.034,.205),(.006,.120),(-.024,.200)],.014),tie,.0042,.024,.6); s.put('chest',panel(B,[(-.019,.440),(.019,.440),(.013,.396),(-.013,.396)],.023,k=.009),tie,.0040,.020,.6); s.lanyard(S.Offset(B,.004),'#c9843c','#f1ece0',.155,.056)
        U,F_=s.f.A; s.put('up',folds(cone((0,0,-.002),(0,0,-U),.059,.055),[((0,.05,-U+.095),(.2,.4,1)),((.02,.05,-U+.055),(-.2,.5,1))]),shirt); s.put('fore',S.blend(S.sphere(.0555),S.torus(.046,.0135,(0,0,-.040)),S.torus(.045,.0120,(0,0,-.056)),k=.008),shirt,.0062,.045); s.put('fore',S.blend(cone((0,0,-.02),(0,0,-.11),.041,.040),cone((0,0,-.11),(0,0,-F_),.040,.028),k=.02),sk,.0062,.035); part('watch',S.torus(.0315,.0055,(0,0,-F_+.018)),paint('#6d4a34',.1),.0040,None,parent=f.p['foreL']); studs('dial',[((0,-.034,-F_+.018),(0,-1,0),.0135,.005)],flat('#e8e4d8',.2,.6),f.p['foreL'],16)
        K=s.face(sk,1.13,skull=(.085,.099,.113),jaw=(.064,.059,.057),nose=(.0086,.0145,.037,.021),ear=(.011,.022,.031,20),eye=(.034,.114,.0098,.0112),brow=('#4d4038',.016,.055,.149,.0062,.0044),mouth=(.045,.019,.0015),neck=.046)
        H=S.blend(S.ellipsoid((.0965,.109,.112),(0,.000,.121)),S.ellipsoid((.066,.052,.034),(.016,-.046,.202)),k=.03); y=[-.13,-.080,-.058,-.044,-.034,-.018,.03,.075,.12]; z=[.170,.162,.146,.118,.090,.124,.106,.058,.034]; H=S.blend(S.intersect(H,Fn(lambda p:(np.interp(p[:,1],y,z)+.010*np.sin(p[:,0]*95+1)*(p[:,1]<-.055)-p[:,2])*.72),k=.005),cone((-.020,.062,.214),(-.050,.088,.262),.017,.0045),cone((-.002,.070,.212),(-.012,.112,.252),.015,.0040),cone((.030,.050,.216),(.050,.066,.246),.013,.0040),k=.012); part('office_hair',strands(H,(-.012,.046,.21),(-.1,.25,1),36,.0055,11,twist=7.),hair,.0046,None,parent=f.head,worn=.2)
        s.glasses(K,'#3a302a',.0255,.0355,.113,.0034,square=.55,wrap=8.,tall=.80); s.fist(sk,'L',curl=(24,40,30),thumb='tuck'); s.fist(sk,'R',curl=(30,46,34),thumb='tuck'); s.legs('#a3998a',(.086,.068,.062,.051)); s.shoes('#6b4c39','#4a3a30'); s.q.update(hips=13.,chest=12.,neck=6.,head=-34.,feet=(.165,-.42),toe=12.,knee=(.30,-.3,1.),y=.07); s.hands=s.h_office
    def h_office(s,a):
        """elbows on the knees, hands folded between them"""
        T={c:s.f.p['thigh'+c].matrix_basis for c in 'LR'}; m=(T['L']@Vector((0,0,-.36))+T['R']@Vector((0,0,-.36)))/2; m=m+Vector((0,-.055,.115+.012*a['sway'])); s.arm('L',m+Vector((.062,.050,-.004)),Vector((-.80,-.62,-.10)),(-.55,.70,-.2),(.75,.25,-1.)); s.arm('R',m+Vector((-.062,.046,.012)),Vector((.80,-.66,.04)),(.55,.70,-.2),(-.75,.25,-1.))
# ================= test sheet =================
def stage(scale=.5,half_=3,W=1920,H=1080,screen='#c6d3e0',power=1.,room=.02):
    """a dark room lit by the screen: a lamp as big as the screen at (0,-4.6,1.85), and a bright picture there that only mirrors see"""
    scene(W,H,half_,scale=scale); world('#2b323c',room); c=Cam(); l=lamp('AREA',(0,-4.6,1.85),(0,0,1.45),620*power,screen,4.4,sizey=2.475); l.visible_glossy=False; N=Net('pic'); t=N.coord((1,1,1),'UV'); y=N.node('SeparateXYZ',{0:t},out=1); g=N.mixc(N.step(y,.30,.62),lin('#5c6f86'),lin('#e4eef8')); N.t.links.new(N.node('Emission',{0:g,1:8.*power}),N.out.inputs[0]); q=mesh('screen',[(-2.2,-4.65,.61),(2.2,-4.65,.61),(2.2,-4.65,3.09),(-2.2,-4.65,3.09)],[(0,1,2,3)],N.m,uv=[(0,0),(1,0),(1,1),(0,1)],smooth=False); q.visible_camera=q.visible_diffuse=q.visible_shadow=False; return c
def stool(x,y=0.): m=flat('#3a3532',.6); return mesh('stool',*tube(None,[(x-.2,y,.434),(x+.2,y,.434)],.016,seg=8,flat=1.),m),mesh('seat',[(x-.21,y-.2,.449),(x+.21,y-.2,.449),(x+.21,y+.2,.449),(x-.21,y+.2,.449)],[(0,1,2,3)],m,smooth=False)
def sheet(out,scale=.5,kinds=KINDS,half_=3,views='fb',pose=None):
    """all twelve, six to a row: from the front in the light of the screen, then from behind as dark shapes against a bright wall. pose(kind) -> more arguments for act"""
    import develop as D
    c=stage(scale,half_,1920,880); A=[]; V=[]; t0=time.time(); X=lambda i:(i%6-2.5)*.78
    for i,k in enumerate(kinds): p=Person(k,None,(X(i),0,0),sitting=k!='rider'); A.append(p); p.act(1.,**{**dict(cup=.9*(k=='client'),blink=0.),**(pose(k) if pose else {})})
    print('built',round(time.time()-t0,1),'s',flush=True); w=mesh('wall',[(-9,-1.9,-1),(9,-1.9,-1),(9,-1.9,4),(-9,-1.9,4)],[(0,1,2,3)],glow('#cfdbe6',1.5),smooth=False); mesh('floor',[(-9,-4,0),(9,-4,0),(9,6,0),(-9,6,0)],[(0,1,2,3)],flat('#37322f',.85),smooth=False); mesh('back',[(-9,1.6,0),(-9,1.6,5),(9,1.6,5),(9,1.6,0)],[(0,1,2,3)],flat('#3a3634',.9),smooth=False); back=bpy.context.scene.objects['back']; S_=[stool(X(i)) for i in range(6)]
    for v in views:
        for g in range(0,len(A),6):
            for i,p in enumerate(A): p.f.root.location.x=X(i)+(0 if g<=i<g+6 else 200)
            for i,q in enumerate(S_):
                for o in q: o.hide_render=g+i>=len(A) or not A[g+i].sitting
            f=v=='f'; w.location.z=50 if f else 0; back.location.z=0 if f else 50; [setattr(o,'hide_render',not f) for o in bpy.data.objects if o.type=='LIGHT' or o.name=='screen']; world('#2b323c',.02 if f else .05); c.look((0,-7.4,1.42) if f else (0,7.4,1.5),(0,0,.93),2*math.degrees(math.atan(2.40/7.4))); t0=time.time(); V.append(D.tone(photo()['rgb'],bloom=.05)); print(v,g,round(time.time()-t0,1),'s',flush=True)
    cv2.imwrite(out,np.vstack(V),[1,93]); return A
if __name__=='__main__': a=sys.argv; sheet(a[1],float(a[2]) if len(a)>2 else .5,a[3].split(',') if len(a)>3 else KINDS)
