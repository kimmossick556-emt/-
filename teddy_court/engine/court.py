"""court.py - the court. One set: under one light a noir courtroom, under another a child's blanket tent.
Metres, z up; origin = centre of the plate of light, the tent opens at y=-0.80, the back wall hangs at y=+1.45, walls x=+-1.0, ridge z=1.65,
the tower of quilts fills x=-0.42..0.42, y=0.70..1.35, z=0..0.80; the table on it is 0.22 high.
    C=court(); C.noir(1); C.slit(.05,.02); C.hide('front')           # see class Court for everything that can be done with it
Cloth, puffs and wrinkles are simulated once (about a minute) and kept in build/court/; afterwards the set is built in a few seconds."""
from felt import *
from felt import _M,_T
import inspect
DIR=CACHE+'/court'; os.makedirs(DIR,exist_ok=True)

# ================= small helpers =================
def smooth(a,b,x): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)
def kept(name,make,*a,src=()):
    """make(*a) -> dict of arrays, computed once and kept in build/court/. A changed recipe (its source or numbers) makes a new file"""
    key=zlib.crc32((''.join(inspect.getsource(f) for f in (make,*src))+repr(a)).encode()); p=f'{DIR}/{name}_{key:08x}.npz'
    if not os.path.exists(p):
        import glob; d=make(*a); q=f'{p}.{os.getpid()}.npz'; [os.remove(o) for o in glob.glob(f'{DIR}/{name}_????????.npz')]; np.savez_compressed(q,**d); os.replace(q,p)
    with np.load(p) as f: return {k:f[k] for k in f}
def waves(seed,n,l0,l1,dim=3):
    """a calm random landscape: function(points)->about -1..1 with bumps between l0 and l1 metres long"""
    r=rng('waves',seed); k=r.normal(size=(n,dim)); k*=2*np.pi/r.uniform(l0,l1,(n,1))/np.linalg.norm(k,axis=1,keepdims=True); f=r.uniform(0,6.283,n); return lambda P:np.sin(np.asarray(P,float)@k.T+f).sum(-1)*math.sqrt(2/n)*.62
def look_up(A,u,v):
    """soft reading of a tileable picture; u,v in tiles"""
    H,W=A.shape[:2]; x,y=(np.asarray(u)%1)*W,(np.asarray(v)%1)*H; i,j=np.floor(x).astype(int),np.floor(y).astype(int); a,b=x-i,y-j; i%=W; j%=H; k,l=(i+1)%W,(j+1)%H; return (A[j,i]*(1-a)+A[j,k]*a)*(1-b)+(A[l,i]*(1-a)+A[l,k]*a)*b
def grid(n,m,o=0,close=False):
    """quads of an n x m net of points; close: the second direction is a ring"""
    i,j=np.mgrid[0:n-1,0:m if close else m-1]; k=(j+1)%m; return np.stack([i*m+j,i*m+k,(i+1)*m+k,(i+1)*m+j],-1).reshape(-1,4).astype(np.int32)+o
def strands(name,C,r,material,parent=None,uv=None):
    """many loose threads at once. C (n,points,3); r: radius (a number, per point or per thread and point); uv: colour position of each thread in a print"""
    n,m=C.shape[:2]; c=bpy.data.hair_curves.new(name); c.add_curves([m]*n); c.position_data.foreach_set('vector',np.ascontiguousarray(C,np.float32).ravel()); a=c.attributes.get('radius') or c.attributes.new('radius','FLOAT','POINT'); a.data.foreach_set('value',np.broadcast_to(np.asarray(r,np.float32),(n,m)).astype(np.float32).ravel())
    if uv is not None: a=c.attributes.new('UVMap','FLOAT_VECTOR','CURVE'); a.data.foreach_set('vector',np.concatenate([uv,np.zeros((n,1))],1).astype(np.float32).ravel())
    c.materials.append(material); return link(bpy.data.objects.new(name,c),parent)
def dashes(P,N,step=.009,length=.0055,lift=.0009,seed=0):
    """a running stitch along a line on a surface (points P, normals N) -> threads (n,3,3)"""
    P,N=np.asarray(P,float),np.asarray(N,float); L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]); n=int((L[-1]-length)/step)
    if n<1: return np.zeros((0,3,3))
    q=rng('dash',seed,n); a=np.arange(n)*step+q.uniform(0,.0012,n); f=lambda s,A:np.stack([np.interp(s,L,A[:,k]) for k in range(3)],1); l=length*q.uniform(.85,1.1,n); return np.stack([f(a,P)-f(a,N)*.0006,f(a+l/2,P)+f(a+l/2,N)*lift,f(a+l,P)-f(a+l,N)*.0006],1)

# ================= relief: puffs of a quilt and wrinkles, simulated as a sheet of cloth =================
def _sheet():
    import numba
    @numba.njit(fastmath=True)
    def run(Z,U,V,pin,E,a,h,push,back,bend,n,damp):
        N,M=Z.shape; z0=Z.copy();u0=U.copy();v0=V.copy(); ex,ey=E[0],E[1]
        for it in range(n):
            for i in range(N):
                for j in range(M):
                    if pin[i,j]: continue
                    dz=(Z[i,j]-z0[i,j])*damp; du=(U[i,j]-u0[i,j])*damp; dv=(V[i,j]-v0[i,j])*damp; z0[i,j]=Z[i,j]; u0[i,j]=U[i,j]; v0[i,j]=V[i,j]
                    Z[i,j]+=dz+push*(1-Z[i,j]/h[i,j]); U[i,j]+=du-back*U[i,j]; V[i,j]+=dv-back*V[i,j]
            for k in range(6):
                di,dj,S=((1,0,1.),(0,1,1.),(1,1,.35),(1,-1,.35),(2,0,bend),(0,2,bend))[k]
                for i in range(N):
                    ii=(i+di)%N
                    for j in range(M):
                        jj=(j+dj)%M; lx=di*a*(1+ex[i,j]); ly=dj*a*(1+ey[i,j]); L=np.sqrt(lx*lx+ly*ly); x=di*a+U[ii,jj]-U[i,j]; y=dj*a+V[ii,jj]-V[i,j]; z=Z[ii,jj]-Z[i,j]; l=np.sqrt(x*x+y*y+z*z)
                        if k>3 and l>L: continue
                        w1=0. if pin[i,j] else 1.; w2=0. if pin[ii,jj] else 1.
                        if w1+w2==0: continue
                        c=(l-L)/l*S/(w1+w2); U[i,j]+=w1*c*x; V[i,j]+=w1*c*y; Z[i,j]+=w1*c*z; U[ii,jj]-=w2*c*x; V[ii,jj]-=w2*c*y; Z[ii,jj]-=w2*c*z
            for i in range(N):
                for j in range(M):
                    if Z[i,j]<0: Z[i,j]=0.
    return run
def _soft(r,N,s): a=r.standard_normal((N,N)).astype(np.float32); k=int(s*4)|1; a=cv2.GaussianBlur(np.pad(a,k,mode='wrap'),(0,0),s)[k:-k,k:-k]; return (a-a.mean())/a.std()
def _finer(Z,k): r=8; q=np.pad(Z,r,mode='wrap'); return cv2.resize(q,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC)[r*k:-r*k,r*k:-r*k]
def _relief():
    """quilt: 4x4 stitched squares with real puckers along the seams; crease: cloth pushed together from the sides. Both 0..1, tileable"""
    run=_sheet(); o={}; F=lambda *A:[np.ascontiguousarray(x,np.float64) for x in A]
    N,b,a=144,36,.36/144; r=np.random.default_rng(3); i,j=np.mgrid[0:N,0:N]; pin=(i%b==0)|(j%b==0); H=.0125*(1+.20*_soft(r,N,b*.45)).clip(.5,1.6); E=np.stack([.055*(1+.75*_soft(r,N,9)),.055*(1+.75*_soft(r,N,9))]).clip(.004,.16)
    Z,U,V=F(np.abs(_soft(r,N,2))*2e-4*(~pin),_soft(r,N,3)*6e-5,_soft(r,N,3)*6e-5); run(Z,U,V,pin,*F(E),a,*F(H),3e-6,0.,.45,1900,.985); o['quilt']=(_finer(Z,2)/np.percentile(Z,99)).clip(0,1.15).astype(np.float32)
    N,a=128,.70/128; r=np.random.default_rng(4); pin=np.zeros((N,N),bool); H=.010*(1+.55*_soft(r,N,11)).clip(.15,3); E=np.stack([.050*(1+.9*_soft(r,N,13)),.012*(1+.9*_soft(r,N,13))]).clip(0,.16)
    Z,U,V=F(.010+_soft(r,N,3)*4e-4,_soft(r,N,6)*1e-4,_soft(r,N,6)*1e-4); run(Z,U,V,pin,*F(E),a,*F(H),1.1e-6,1e-4,.5,1500,.985); Z=_finer(Z,2); o['crease']=((Z-np.percentile(Z,1))/(np.percentile(Z,99)-np.percentile(Z,1))).clip(0,1).T.astype(np.float32); return o   # ridges run along v
_R={}
def relief(k):
    if not _R: _R.update(kept('relief',_relief,src=(_sheet,)))
    return _R[k]

# ================= printed textiles, drawn with polygons =================
S=1200      # pixels of one print; it repeats every 0.6 m
def _shape(im,P,c):
    P=np.asarray(P,float); lo,hi=P.min(0),P.max(0)
    for ox in (-S,0,S):
        for oy in (-S,0,S):
            if hi[0]+ox<0 or lo[0]+ox>S or hi[1]+oy<0 or lo[1]+oy>S: continue
            cv2.fillPoly(im,[np.round((P+[ox,oy])*16).astype(np.int32)],_bgr(c),cv2.LINE_AA,4)
def _bgr(c): c=c.lstrip('#'); return tuple(int(c[i:i+2],16) for i in (4,2,0))
def _line(im,P,w,c): P=np.asarray(P,float); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-9; n=np.stack([-T[:,1],T[:,0]],1); w=np.broadcast_to(np.asarray(w,float),(len(P),))[:,None]/2; _shape(im,np.vstack([P+n*w,(P-n*w)[::-1]]),c)
def _arc(p,a,L,bend=0.,n=14): s=np.linspace(0,1,n); t=a+bend*s; d=np.stack([np.cos(t),np.sin(t)],1); return np.asarray(p,float)+np.vstack([[0,0],np.cumsum((d[1:]+d[:-1])/2*L/(n-1),0)])
def _petal(im,p,a,L,W,c,notch=.10,r=None):
    t=np.linspace(0,2*np.pi,40,endpoint=False); x=.5-.5*np.cos(t); y=np.sin(t)*(.42+.62*x); x=x-notch*np.exp(-(y/.22)**2)*(x>.6)+(r.normal(0,.012,40) if r is not None else 0); u=np.array([math.cos(a),math.sin(a)]); _shape(im,np.asarray(p)+x[:,None]*L*u+y[:,None]*W*np.array([-u[1],u[0]]),c)
def _leaf(im,p,a,L,W,c,c2,bend=.3):
    M=_arc(p,a-bend/2,L,bend); T=np.gradient(M,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; n=np.stack([-T[:,1],T[:,0]],1); s=np.linspace(0,1,len(M)); w=(W*np.sin(np.pi*s**.8)**1.1*(1.05-.35*s))[:,None]/2
    _shape(im,np.vstack([M+n*w,(M-n*w)[::-1]]),c); _shape(im,np.vstack([M+n*w*.9,M[::-1]]),c2); _line(im,M,2.2,c); [_line(im,[M[i],M[i]+(n[i]*k+T[i]*1.1)*w[i]*.72],1.5,c) for i in range(3,11,2) for k in (-1,1)]
def _peony(im,p,R,C,r,rot=0.):
    """a big round peony in four tones C (dark .. light)"""
    p=np.asarray(p,float)
    for n,l,w,a,b in ((9,1.,.50,0,1),(8,.80,.46,0,1),(7,.62,.42,1,2),(6,.44,.36,1,3),(5,.28,.28,2,3)):
        o=rot+r.uniform(0,6.28)
        for i in range(n): t=o+i*2*np.pi/n+r.normal(0,.09); L=R*l*r.uniform(.92,1.06); _petal(im,p,t,L,R*w,C[a],.10,r); _petal(im,p+np.array([math.cos(t),math.sin(t)])*L*.03,t,L*.90,R*w*.84,C[b],.10,r); [_line(im,_arc(p+np.array([math.cos(t),math.sin(t)])*L*.42,t+k,L*.30,k*.5,6),[2.2,2,1.8,1.5,1.2,.8],C[a]) for k in (-.22,0,.22)]
    _petal(im,p,0,R*.10,R*.10,C[0]); [_petal(im,p+R*.13*np.array([math.cos(t),math.sin(t)])*r.uniform(.6,1.25),t,R*.045,R*.04,'#f1e3b4',0) for t in np.arange(13)*.4833]
def _plum(im,p,R,c,c2,core,r):
    """a small five-petalled blossom"""
    o=r.uniform(0,6.28); p=np.asarray(p,float)
    for i in range(5): t=o+i*1.2566; _petal(im,p,t,R,R*.80,c2,.07,r); _petal(im,p,t,R*.88,R*.66,c,.07,r)
    for i in range(10): t=o+i*.6283; _line(im,_arc(p,t,R*.42,0,4),1.6,core); _petal(im,p+R*.42*np.array([math.cos(t),math.sin(t)]),t,R*.09,R*.08,core,0)
def _sprig(im,p,a,L,c,c2,r,bud=None):
    M=_arc(p,a,L,r.uniform(-.8,.8)); _line(im,M,np.linspace(4.5,2,len(M)),c)
    for i in range(3,14,2): t=math.atan2(*(M[i]-M[i-1])[::-1]); _leaf(im,M[i],t+(1 if i%4<2 else -1)*r.uniform(.7,1.),L*.22,L*.11,c,c2)
    if bud: _plum(im,M[-1],L*.13,bud[0],bud[1],bud[2],r)
def _spots(r,n,d):
    """n places in the tile, at least d apart (over the edges too)"""
    P=[]
    for _ in range(6000):
        q=r.uniform(0,S,2)
        if all(np.hypot(*np.minimum(abs(q-o),S-abs(q-o)))>d for o in P): P.append(q)
        if len(P)==n: break
    return P
def _draw(name):
    r=rng('print',name); F=lambda c:np.full((S,S,3),_bgr(c),np.uint8); G,G2='#4d7761','#86ad8d'; pink=('#c4607f','#dc8da5','#efbcc7','#fae3e4'); lila=('#7864a0','#a08fc4','#c9bce0','#ece5f3'); ivory=('#d9a9a0','#f0d3c4','#fbeadb','#fffaf0'); core='#f1e3b4'
    if name=='peony':      # the big one: a plush blanket full of peonies
        im=F('#f3dcd9'); P=_spots(r,5,470)
        for i,p in enumerate(P):
            for k in range(6): t=r.uniform(0,6.28); _leaf(im,p+150*np.array([math.cos(t),math.sin(t)]),t,r.uniform(110,165),r.uniform(60,85),G,G2,r.uniform(-.6,.6))
        for i,p in enumerate(P): _peony(im,p,r.uniform(185,215),(pink,lila,pink,ivory,pink)[i%5],r)
        for q in _spots(r,26,150):
            if all(np.hypot(*np.minimum(abs(q-o),S-abs(q-o)))>262 for o in P): _plum(im,q,36,pink[3],pink[1],core,r)
    elif name=='maehwa':      # plum blossoms on jade
        im=F('#5d9782')
        for p in _spots(r,7,330):
            a=r.uniform(0,6.28); M=_arc(p,a,430,r.uniform(-1,1),20); _line(im,M,np.linspace(15,4,20),'#5b4a42');
            for i in (6,11,15): N_=_arc(M[i],a+r.choice([-1,1])*r.uniform(.6,1.),170,.5); _line(im,N_,np.linspace(8,3,14),'#5b4a42'); _plum(im,N_[-1],r.uniform(44,58),'#fdf6ec','#efc3cb',pink[0],r); _plum(im,N_[7],r.uniform(26,34),pink[2],pink[1],core,r)
            for i in (3,9,13,19): _plum(im,M[i]+r.normal(0,12,2),r.uniform(48,66),'#fdf6ec','#efc3cb',pink[0],r)
    elif name=='jogak':      # patchwork of ramie scraps
        im=F('#f6ecd8'); C=['#f7eedc','#efd2cf','#dc8da5','#a9cbb2','#6ea18c','#c9bce0','#9381b8','#f3cdb2','#e59f86','#d7e4d2','#f4e6c4','#e6b4c0']; B=[(0,0,S,S)]; last=None
        for _ in range(34):
            B.sort(key=lambda b:-(b[2]*b[3])); x,y,w,h=B.pop(0); f=r.uniform(.32,.68); B+=[(x,y,int(w*f),h),(x+int(w*f),y,w-int(w*f),h)] if w*r.uniform(.8,1.2)>h else [(x,y,w,int(h*f)),(x,y+int(h*f),w,h-int(h*f))]
        for x,y,w,h in B:
            c=C[int(r.integers(len(C)))]; c=C[int(r.integers(len(C)))] if c==last else c; last=c; im[y:y+h,x:x+w]=_bgr(c)
        q=im.astype(np.float32)
        for x,y,w,h in B:      # flat-felled seams: a double ridge and small stitches
            q[y:y+h,x:x+13]*=.90; q[y:y+13,x:x+w]*=.90; q[y:y+h,x:x+2]*=.80; q[y:y+2,x:x+w]*=.80
            for s in range(0,h,17): q[y+s:y+min(s+8,h),x+15:x+17]*=.72
            for s in range(0,w,17): q[y+15:y+17,x+s:x+min(s+8,w)]*=.72
        im=q.clip(0,255).astype(np.uint8)
    elif name=='rose':      # cream and pink roses on lilac
        im=F('#9a89bf')
        P=_spots(r,8,360)
        for p in P: [_leaf(im,p+95*np.array([math.cos(t),math.sin(t)]),t,120,64,G,G2,.4) for t in r.uniform(0,6.28)+np.arange(3)*2.1]
        for i,p in enumerate(P): _peony(im,p,r.uniform(118,142),(ivory,pink)[i%2],r)
        for q in _spots(r,60,95):
            if all(np.hypot(*np.minimum(abs(q-o),S-abs(q-o)))>185 for o in P): _petal(im,q,0,17,15,'#ece5f3',0)
    elif name=='sprig':      # small sprigs on ivory
        im=F('#fbf2e2')
        for i,p in enumerate(_spots(r,26,205)): _sprig(im,p,r.uniform(0,6.28),r.uniform(130,165),G,G2,r,[(pink[2],pink[0],core),(lila[2],lila[0],core),('#f3cdb2','#e08f74',core)][i%3])
    elif name=='saekdong':      # soft rainbow stripes with flowers
        im=F('#f6ecd8'); C=['#e8aebb','#f8efdf','#9cc4a8','#f8efdf','#b9a9d8','#f3c4a6','#f8efdf','#6fa392','#efd0d2','#8f7fb6']; y=0; W=[110,40,130,34,120,130,40,140,130,96]; W[-1]+=S-sum(W); k=0
        for c,w in zip(C,W):
            im[y:y+w]=_bgr(c)
            if w>90: [_plum(im,(x+k*70+r.normal(0,5),y+w/2+r.normal(0,4)),w*.30,'#fffaf0','#fae3e4',pink[0],r) for x in range(60,S,150)]; k^=1
            y+=w
    elif name=='daisy':      # big white daisies on peach
        im=F('#f0b394')
        for i,p in enumerate(_spots(r,13,265)):
            R=r.uniform(88,118); o=r.uniform(0,6.28); [_leaf(im,p+R*.6*np.array([math.cos(t),math.sin(t)]),t,R*1.05,R*.42,G,G2,.3) for t in o+np.arange(3)*2.2]; [_petal(im,p,o+j*.4833,R,R*.40,('#f3dccb','#fffaf0')[k],.02,r) if not k else _petal(im,p,o+j*.4833,R*.93,R*.31,'#fffaf0',.02,r) for j in range(13) for k in (0,1)]; _petal(im,p-[R*.2,0],0,R*.40,R*.40,'#e8a37c',0); [_petal(im,p+R*.13*np.array([math.cos(t),math.sin(t)]),t,R*.05,R*.05,'#f7d9b8',0) for t in np.arange(8)*.785]
        for q in _spots(r,70,80): _petal(im,q,0,11,10,'#fbe3d2',0)
    elif name=='check':      # a woven check
        im=F('#eee3cc'); q=im.astype(np.float32); t=np.arange(S); a=((t%200)<100).astype(np.float32)+.55*((t%200>140)&(t%200<152)); m=(a[:,None]+a[None])/2; q=q*(1-m[...,None])+np.array(_bgr('#8fa389'),np.float32)*m[...,None]; im=q.clip(0,255).astype(np.uint8)
    elif name=='star':      # night blanket with little stars and moons
        im=F('#6d6b94')
        for i,p in enumerate(_spots(r,40,150)):
            R=r.choice([13,19,27]); o=r.uniform(0,6.28)
            if i%9==4: t=np.linspace(.35,5.93,30); a=np.stack([np.cos(t),np.sin(t)],1)*R*1.6; b=a[::-1]*[.80,.80]+[R*.62,0]; c,s_=math.cos(o),math.sin(o); _shape(im,p+np.vstack([a,b])@np.array([[c,-s_],[s_,c]]),'#e9dcc0')
            else: t=o+np.arange(10)*np.pi/5; _shape(im,p+np.stack([np.cos(t),np.sin(t)],1)*(R*np.where(np.arange(10)%2,.44,1.))[:,None],'#e9dcc0')
    elif name=='dots':      # hand-printed dots
        im=F('#cfa39b'); [_petal(im,np.array([x+(y//75%2)*37.5,y])+r.normal(0,3,2)-[9,0],0,20,19,'#f0ddd0',0) for y in range(0,S,75) for x in range(0,S,75)]
    elif name=='stripe':      # thin woven stripes
        im=F('#dccbab'); q=im.astype(np.float32); t=np.arange(S)%150; a=((t<26)|((t>38)&(t<46))).astype(np.float32); q=q*(1-a[None,:,None]*.75)+np.array(_bgr('#b98f7d'),np.float32)*a[None,:,None]*.75; im=q.clip(0,255).astype(np.uint8)
    q=im.astype(np.float32); n=np.random.default_rng(11); dx,dy=_soft(n,S,5)*1.1+_soft(n,S,40)*2,_soft(n,S,5)*1.1+_soft(n,S,40)*2; y,x=np.mgrid[0:S,0:S].astype(np.float32); q=np.pad(q,((8,8),(8,8),(0,0)),mode='wrap')      # ink spreads a little in cloth
    q=cv2.remap(q,(x+dx+8).clip(0,S+14),(y+dy+8).clip(0,S+14),cv2.INTER_LINEAR); q*=(1+.030*_soft(n,S,1.2)+.035*_soft(n,S,60))[...,None]; return q.clip(0,255).astype(np.uint8)
def printed(name):
    """the print as a Blender picture (drawn once, kept in build/court/)"""
    if ('print',name) not in _T:
        key=zlib.crc32(''.join(inspect.getsource(f) for f in (_draw,_shape,_line,_arc,_petal,_leaf,_peony,_plum,_sprig,_spots)).encode()); p=f'{DIR}/print_{name}_{key:08x}.png'
        if not os.path.exists(p): cv2.imwrite(p+f'.{os.getpid()}.png',_draw(name)); os.replace(p+f'.{os.getpid()}.png',p)
        _T[('print',name)]=bpy.data.images.load(p)
    return _T[('print',name)]

# ================= fabrics: colour = quiet tone in the dark, print in the light =================
def _mood():
    """one number for all prints of the set: 0 = the pattern is hardly there (noir), 1 = fresh from the wash (morning)"""
    g=bpy.data.node_groups.get('court_mood')
    if g is None: g=bpy.data.node_groups.new('court_mood','ShaderNodeTree'); g.interface.new_socket('print',in_out='OUTPUT',socket_type='NodeSocketFloat'); v=g.nodes.new('ShaderNodeValue'); v.name='v'; o=g.nodes.new('NodeGroupOutput'); g.links.new(v.outputs[0],o.inputs[0])
    return g
def set_mood(x): _mood().nodes['v'].outputs[0].default_value=x
def _ops(T):
    n,l=T.nodes,T.links
    def put(q,i,v):
        if v is None: return
        if hasattr(v,'links'): l.new(v,q.inputs[i])
        else: q.inputs[i].default_value=(*v,1) if isinstance(v,tuple) and len(v)==3 and len(q.inputs[i].default_value)==4 else v
    def m(op,a,b=None,c=None): q=n.new('ShaderNodeMath'); q.operation=op; [put(q,i,v) for i,v in enumerate((a,b,c))]; return q.outputs[0]
    def mx(f,a,b): q=n.new('ShaderNodeMix'); q.data_type='RGBA'; put(q,0,f); put(q,6,a); put(q,7,b); return q.outputs[2]
    def attr(k,out='Fac'): q=n.new('ShaderNodeAttribute'); q.attribute_name=k; return q.outputs[out]
    def pic(image,vec,scale,flip=False): p=n.new('ShaderNodeMapping'); p.inputs['Scale'].default_value=(scale,scale,1); p.inputs['Rotation'].default_value=(0,0,math.pi/2 if flip else 0); l.new(vec,p.inputs[0]); t=n.new('ShaderNodeTexImage'); t.image=image; l.new(p.outputs[0],t.inputs[0]); return t.outputs[0]
    return m,mx,attr,pic,put
def _ink(T,dull,name,uv,share=1.,size=.6):
    """colour of a printed cloth: dull tone -> print, by the mood of the light"""
    m,mx,attr,pic,put=_ops(T); g=T.nodes.new('ShaderNodeGroup'); g.node_tree=_mood()
    return mx(m('MULTIPLY',g.outputs[0],share),lin(dull),lin(name) if name[0]=='#' else pic(printed(name),uv,1/size))
def fabric(dull,name=None,kind='cloth',scale=None,trans=0.,hem=None,share=1.,bump=None,size=.6,flip=False,sheen=.35,shade=None):
    """cloth that is measured along its own surface (UV in metres), so a pattern stays on it when it moves.
    dull: its tone in the dark; name: a print, or the plain colour it has in the light; kind: weave (cloth wool knit); trans: how much light shines through; hem: colour of the border (attribute 'hem'), or two colours (dark, light); shade: attribute that darkens"""
    k=('fabric',dull,name,kind,scale,trans,hem,share,bump,size,flip,sheen,shade)
    if k in _M: return _M[k]
    D=dict(cloth=(6.5,.35,.16,.14),wool=(5.,.55,.35,.22),knit=(6.,.9,.5,.12),wood=(1.1,.12,.75,.3),card=(4.,.2,.16,.14))[kind]; scale=scale or D[0]; bump=D[1] if bump is None else bump
    M=bpy.data.materials.new('fabric'); M.use_nodes=True; T=M.node_tree; n,l=T.nodes,T.links; b=n['Principled BSDF']; m,mx,attr,pic,put=_ops(T); uv=attr('UVMap','Vector')
    for a,v in dict(Roughness=.95,Specular_IOR_Level=.1,Sheen_Weight=sheen,Sheen_Roughness=.45).items(): b.inputs[a.replace('_',' ')].default_value=v
    b.inputs['Sheen Tint'].default_value=(*mix(dull,'#ffffff',.5),1)
    q=n.new('ShaderNodeSeparateColor'); l.new(pic(tex(kind),uv,scale,flip),q.inputs[0]); f=m('MULTIPLY_ADD',q.outputs[0],D[2],1-D[2]*.5); f=m('MULTIPLY_ADD',q.outputs[2],D[3],m('ADD',f,-D[3]*.5))
    if shade: f=m('MULTIPLY',f,attr(shade))
    c=_ink(T,dull,name,uv,share,size) if name else lin(dull)
    if hem: c=mx(attr('hem'),c,_ink(T,*hem,None) if isinstance(hem,tuple) else lin(hem))
    v=n.new('ShaderNodeVectorMath'); v.operation='SCALE'; put(v,0,c) if hasattr(c,'links') else setattr(v.inputs[0],'default_value',c); l.new(f,v.inputs['Scale']); l.new(v.outputs[0],b.inputs['Base Color'])
    if bump: u=n.new('ShaderNodeBump'); u.inputs['Strength'].default_value=min(1,bump); u.inputs['Distance'].default_value=.06*bump/scale; l.new(q.outputs[1],u.inputs['Height']); l.new(u.outputs[0],b.inputs['Normal'])
    if trans: t=n.new('ShaderNodeBsdfTranslucent'); l.new(v.outputs[0],t.inputs[0]); s=n.new('ShaderNodeMixShader'); s.inputs[0].default_value=trans; l.new(b.outputs[0],s.inputs[1]); l.new(t.outputs[0],s.inputs[2]); l.new(s.outputs[0],n['Material Output'].inputs[0])
    _M[k]=M; return M
def pile(dull,name=None,share=1.,vary=.35,size=.6):
    """fibres of a printed plush blanket: every fibre has the colour of the print at its root"""
    k=('pile',dull,name,share,vary,size)
    if k not in _M:
        M=bpy.data.materials.new('pile'); M.use_nodes=True; T=M.node_tree; n,l=T.nodes,T.links; n.clear(); m,mx,attr,pic,put=_ops(T); h=n.new('ShaderNodeHairInfo'); f=m('MULTIPLY_ADD',h.outputs['Random'],vary,1.06-vary*.5); v=n.new('ShaderNodeVectorMath'); v.operation='SCALE'
        if name: l.new(_ink(T,dull,name,attr('UVMap','Vector'),share,size),v.inputs[0])
        else: v.inputs[0].default_value=lin(dull)
        l.new(f,v.inputs['Scale']); d,t,s,o=[n.new('ShaderNode'+x) for x in ('BsdfDiffuse','BsdfTranslucent','MixShader','OutputMaterial')]; l.new(v.outputs[0],d.inputs[0]); l.new(v.outputs[0],t.inputs[0]); s.inputs[0].default_value=.25; l.new(d.outputs[0],s.inputs[1]); l.new(t.outputs[0],s.inputs[2]); l.new(s.outputs[0],o.inputs[0]); _M[k]=M
    return _M[k]
def nap(V,F,UV,n,L,r,seed=0,keep=None,flow=(0,0,-.5),spread=.6,curl=.8,pts=3):
    """roots and shapes of short fibres on a net (V points, F quads, UV per point) -> strands (n,pts,3), uv of the roots"""
    q=np.random.default_rng(seed); a,b,c,d=(V[F[:,i]] for i in range(4)); N=np.cross(c-a,d-b); A=np.linalg.norm(N,axis=1); N/=A[:,None]+1e-12
    if keep is not None: A=A*keep((a+c)/2)
    i=q.choice(len(F),n,p=A/A.sum()); s,t=q.random((2,n,1)); w=lambda X:(X[F[i,0]]*(1-s)+X[F[i,1]]*s)*(1-t)+(X[F[i,3]]*(1-s)+X[F[i,2]]*s)*t; P,U,M=w(V),w(UV),N[i]
    e=M+q.normal(size=(n,3))*spread+np.asarray(flow); e/=np.linalg.norm(e,axis=1)[:,None]; g=q.normal(size=(n,3))*curl; l=L*q.uniform(.5,1.25,(n,1)); k=np.linspace(0,1,pts)[None,:,None]; return P[:,None]-M[:,None]*L*.06+(e*l)[:,None]*k+(g*l)[:,None]*k*k*.5,U

# ================= the tower of folded quilts =================
# T thickness, R folds seen from the front, n plies per fold, w width, d depth, dy how far it sticks out, rz turned, block: (width, depth of the stitched squares) or None,
# print, dull tone, hem colour, lining, weave, fluff: number of fibres
QUILTS=[dict(T=.130,R=1,n=3,w=.862,dx=.004,dy=-.006,rz=.4, block=(.172,.024),name='maehwa', dull='#6f7a72',hem='#e6d9c3',back='#d9cdb8',kind='cloth',fluff=0),
        dict(T=.080,R=1,n=2,w=.828,dx=-.012,dy=.010,rz=-1.2,block=None,          name='peony',  dull='#8b7576',hem='#a88088',back='#b9a5a0',kind='wool', fluff=26000),
        dict(T=.118,R=1,n=3,w=.846,dx=.010,dy=-.004,rz=.8, block=(.141,.021),name='sprig',  dull='#8d8474',hem='#8fae97',back='#a9bfa9',kind='cloth',fluff=0),
        dict(T=.074,R=2,n=1,w=.806,dx=-.006,dy=.014,rz=-.5,block=None,          name='check',  dull='#767a66',hem='#6d7f6a',back='#8b9179',kind='wool', fluff=9000),
        dict(T=.120,R=1,n=3,w=.852,dx=.006,dy=-.008,rz=-1.0,block=(.213,.024),name='jogak',  dull='#83747c',hem='#f0e4cd',back='#e4d6bd',kind='cloth',fluff=0),
        dict(T=.086,R=1,n=2,w=.820,dx=.014,dy=.008,rz=1.4, block=None,          name='rose',   dull='#6e6880',hem='#7d6da6',back='#a79bc0',kind='wool', fluff=26000),
        dict(T=.098,R=2,n=1,w=.838,dx=-.010,dy=.000,rz=-.6,block=(.105,.012),name='saekdong',dull='#8f7f74',hem='#e3bcae',back='#e8d5c2',kind='cloth',fluff=0),
        dict(T=.094,R=1,n=2,w=.830,dx=.002,dy=.004,rz=.7, block=(.166,.019),name='daisy',  dull='#8f7566',hem='#f3e7d2',back='#f0e2cc',kind='cloth',fluff=0)]
TOP=.80; FRONT=.70
def _fold(H,B,d,p=2.35,ds=.0046,dc=.019,near=.05,top=False):
    """outline of one fold seen from the side: from the back along the bottom, round the front, back along the top. -> points (y,z), normals, way s (0 = very front)"""
    a=np.radians(np.linspace(-90,90,241)); c,q=np.cos(a),np.sin(a); P=np.vstack([[d,-H],np.stack([-B*np.abs(c)**(2/p),H*np.sign(q)*np.abs(q)**(2/p)],1),[d,H]]); L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]); L-=L[121]; e=L[-2]+near
    s=np.concatenate([np.arange(L[0],-e,dc),np.arange(-e,e,ds),np.linspace(e,L[-1],int((L[-1]-e)/(ds*1.4 if top else dc)))]); Q=np.stack([np.interp(s,L,P[:,k]) for k in (0,1)],1); T=np.gradient(Q,s,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; return Q,np.stack([-T[:,1],T[:,0]],1),s
def _settle(P):
    """a heap is never exact: it sinks a little at the ends and at the front edge, and leans here and there. The same for every point, so that nothing collides"""
    P=np.array(P,float); f=np.clip(P[:,2]/TOP,0,1.1); a=waves('lean',5,.45,1.1); b=waves('sag',6,.35,.8); edge=smooth(.29,.45,np.abs(P[:,0])); P[:,1]+=.010*f*a(P*[.6,0,1.6]); P[:,0]+=.007*f*a(P*[0,.5,1.4]+3); P[:,2]-=f*(.026*edge+.010*(1-smooth(.68,.80,P[:,1])))-f*(1-f*.8)*.010*b(P); return P
def _tower(ds,QUILTS):
    """all quilts as nets: V, F, UV, hem, piece number; plus stitches and the roots of the fluff"""
    A=dict(V=[],F=[],U=[],h=[],q=[]); O=0; TH=[]; Tq=[]; NP=[]; NU=[]; Nq=[]; z=0.; Rq,Rc=relief('quilt'),relief('crease')
    for k,q in enumerate(QUILTS):
        r=rng('quilt',k); T,R,n,w=q['T']/q['R'],q['R'],q['n'],q['w']; t=T/(2*n); c,s_=math.cos(math.radians(q['rz'])),math.sin(math.radians(q['rz'])); squash=1+.22*(1-z/TOP); uo,vo=r.uniform(0,1,2); place=lambda P:_settle(np.stack([P[:,0]*c-(P[:,1]-.33)*s_+q['dx'],P[:,0]*s_+(P[:,1]-.33)*c+.33+FRONT+q['dy'],P[:,2]],1)); first=len(A['V'])
        for f in range(R):
            zc=z+T*(f+.5); B=T*.5*1.02*squash; j1=waves(('f',k,f),5,.14,.5,1); j2=waves(('g',k,f),6,.06,.16,1); shift=0. if f==0 else r.normal(0,.008); top=k==len(QUILTS)-1 and f==R-1; bw,amp=q['block'] or (0,0); row=int(r.integers(4)); ox=r.uniform(.25,.75)
            for p in range(n):
                H=T/2-(p+.5)*t; Q,N,s=_fold(H,B-(p+.5)*t*1.02,.655+r.normal(0,.006),ds=ds if p==0 else ds*1.5,top=top and p==0); m=len(s); W=[w/2-r.uniform(0,.004+.010*(p>0))-.004*(f>0) for _ in 'lr']; g=t*.47; a=np.radians(np.linspace(-90,90,7))[1:-1]
                L=[(-W[0]+.07,-g),(-W[0]+.035,-g)]+[(-W[0]+g-g*math.cos(b),g*math.sin(b)) for b in a]; X=[(x,g) for x in np.linspace(-W[0]+g,W[1]-g,int((W[0]+W[1])/ds))]; Z=[(W[1]-g+g*math.cos(b),g*math.sin(b)) for b in a[::-1]]+[(W[1]-.035,-g),(W[1]-.07,-g)]
                strips=[L+X+Z] if p==0 else [L+[(x,g) for x in np.linspace(-W[0]+g,-W[0]+.05,5)],[(x,g) for x in np.linspace(W[1]-.05,W[1]-g,5)]+Z]
                def surf(x,o,Q_,N_,s_v):
                    """the outside of this ply at x with offset o from its middle"""
                    fr=np.exp(-(s_v/(T*.62))**4); ed=np.minimum(x+W[0],W[1]-x); d=np.zeros_like(x)
                    if p==0:
                        if bw: bh=2*(np.pi/2*T*.5+.012); d-=amp*(1.02-look_up(Rq,(x/bw+ox)/4,(s_v/bh+.5+row)/4))*(.35+.65*fr)*smooth(.0,.03,ed)
                        d+=(.0052 if not bw else .0026)*(look_up(Rc,x/.62+uo,s_v/.9+vo)-.5)*(.3+.7*fr)*smooth(0,.05,ed)
                    d=np.where(o>0,d,0); y=Q_[:,0]+N_[:,0]*(o+d)+(.0105*j1(x[:,None]*1.)+.0036*j2(x[:,None]*1.))*np.exp(-np.maximum(0,Q_[:,0]+.02)/.10)+shift+.030*smooth(.065,-.01,ed)**2*np.exp(-np.maximum(0,Q_[:,0])/.12); zz=Q_[:,1]+N_[:,1]*(o+d); zz=zz*(1-.10*smooth(.06,0.,ed)*fr); return np.stack([x,y,zc+zz],1)
                for C in strips:
                    C=np.array(C); M=len(C); x=np.tile(C[:,0],m); o=np.tile(C[:,1],m); i=np.repeat(np.arange(m),M); ragged=.0035*waves(('e',k,f,p),4,.05,.2,1)(s[i][:,None]); x=x+np.where(np.abs(x)>w/2-.09,ragged*np.sign(x)*smooth(w/2-.09,w/2-.02,np.abs(x)),0)
                    P=surf(x,o,Q[i],N[i],s[i]); A['V'].append(place(P)); A['F'].append(grid(m,M,O)); O+=m*M; way=np.tile(np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]),m); A['U'].append(np.stack([x+uo,s[i]+vo+.13*p],1)); ed=np.minimum(x+W[0],W[1]-x); A['h'].append(np.where(o>-g*.5,1-smooth(.015,.0165,ed),2.)); A['q'].append(np.full(m*M,k))
                if p==0 and bw:      # running stitches in the seams of the squares
                    for x0 in np.arange(-8,9)*bw-ox*bw:
                        if -W[0]+.02<x0<W[1]-.02:
                            u=np.arange(-T*.62,T*.62,.003); I=np.stack([np.interp(u,s,Q[:,v]) for v in (0,1)],1); J=np.stack([np.interp(u,s,N[:,v]) for v in (0,1)],1); G=place(surf(np.full(len(u),x0),np.full(len(u),g),I,J,u)); H_=np.stack([np.zeros(len(u)),J[:,0],J[:,1]],1); TH.append(dashes(G,H_,.0085,.0056,.0012,seed=k*100+int(x0*1000))); Tq.append(np.full(len(TH[-1]),k))
        if q['fluff']:
            V=np.concatenate(A['V'][first:]); F=np.concatenate(A['F'][first:]); o0=F.min(); C,u=nap(V,F-o0,np.concatenate(A['U'][first:]),q['fluff'],.0056,.0002,seed=k,keep=lambda P:(P[:,1]<FRONT+.075)|(np.abs(P[:,0])>.37)); NP.append(C); NU.append(u); Nq.append(np.full(len(C),k))
        z+=q['T']
    c=lambda L:np.concatenate(L); return dict(V=c(A['V']).astype(np.float32),F=c(A['F']),U=c(A['U']).astype(np.float32),h=c(A['h']).astype(np.float32),q=c(A['q']).astype(np.int8),S=c(TH).astype(np.float32),Sq=c(Tq).astype(np.int8),N=c(NP).astype(np.float32),NU=c(NU).astype(np.float32),Nq=c(Nq).astype(np.int8))
def tower(parent=None,fluff=1.,ds=.0046):
    """the tower as one group: every quilt is an object named quilt0 (bottom) .. quilt7 (top). returns (joint, list of objects)"""
    D=kept('tower',_tower,ds,QUILTS,src=(_fold,_settle,_relief,_sheet)); J=joint(parent,name='tower'); out=[]
    for k,q in enumerate(QUILTS):
        i=np.flatnonzero(D['q']==k); a,b=i[0],i[-1]+1; F=D['F'][(D['F'][:,0]>=a)&(D['F'][:,0]<b)]-a; h=D['h'][a:b]; st=stone(q['dull']); M=[fabric(st,q['name'],q['kind'],hem=(stone(mixhex(q['hem'],q['dull'],.55)),q['hem'])),fabric(stone(mixhex(q['back'],q['dull'],.6)),q['back'],'cloth')]
        o=mesh(f'quilt{k}',D['V'][a:b],F,M[0],J,attrs=dict(hem=np.minimum(h,1)),uv=D['U'][a:b]); o.data.materials.append(M[1]); o.data.polygons.foreach_set('material_index',(h[F].min(1)>1.5).astype(np.int32)); o.data.update(); out.append(o)
        if q['fluff'] and fluff: j=np.flatnonzero(D['Nq']==k)[:int(q['fluff']*fluff)]; strands(f'quilt{k}_f',D['N'][j],np.linspace(.00021,.00009,3),pile(st,q['name']),o,D['NU'][j])
    strands('stitches',D['S'],.00055,mat('wool','#e9dfca',scale=30.,bump=.2),J)
    mesh('core',*_box((-.35,.775,.01),(.35,1.31,TOP-.05)),mat('wool','#14110f'),J); return J,out
def stone(h,k=.62): """a colour as it looks in her court: nearly grey"""; g=sum(int(h[i:i+2],16)*w for i,w in ((1,.3),(3,.59),(5,.11))); return mixhex(h,'#%02x%02x%02x'%((int(round(g)),)*3),k)
def mixhex(a,b,t): return '#%02x%02x%02x'%tuple(int(round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t)) for i in (1,3,5))
def _box(a,b): (x,y,z),(X,Y,Z)=a,b; return [(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]

# ================= the tent: blankets hung over bars, a cloth simulation of our own =================
FAR=2.12      # how far back the curtain of the imagined court hangs
EAVE,EZ,RZ,Y0,Y1=.985,.945,1.632,-.80,1.45      # side bars, their height, height of the ridge bar, front and back of the tent
def bars():
    """the clothes rack that carries the tent: name -> (from, to, radius)"""
    B=dict(ridge=((0,Y0-.05,RZ),(0,Y1+.05,RZ),.0135)); s=RZ-EZ
    for k,x in (('L',-EAVE),('R',EAVE)):
        B['eave'+k]=((x,Y0-.05,EZ),(x,Y1+.05,EZ),.0115)
        for i,f in enumerate((.27,.52,.77)): B[f'bar{k}{i}']=((x*f,Y0-.02,RZ-s*f-.020),(x*f,Y1+.02,RZ-s*f-.020),.0085)
    B['cross']=((-.225,-.15,1.497),(.225,-.15,1.497),.008); return B
def _drape():
    import numba
    @numba.njit(fastmath=True)
    def run(P,lu,lv,pin,cap,n,g,damp,bend,floor,mu,skin,side,slab,lo,hi):
        """P (nu,nv,3) moves in place. lu, lv: lengths of the cloth between neighbours, pin: held points, cap: round bars (a,b,radius), skin: distance kept from them, side: +-1 = may not cross the middle x=0; along axis slab (0 x, 1 y, -1 none) the folds stay between lo and hi"""
        nu,nv,_=P.shape; Q=P.copy(); d=np.zeros(3)
        for it in range(n):
            for i in range(nu):
                for j in range(nv):
                    if pin[i,j]: continue
                    for k in range(3): v=(P[i,j,k]-Q[i,j,k])*damp; Q[i,j,k]=P[i,j,k]; P[i,j,k]+=v
                    P[i,j,2]-=g
            for kind in range(6):
                di,dj,S=((1,0,1.),(0,1,1.),(1,1,.30),(1,-1,.30),(2,0,bend),(0,2,bend))[kind]
                for a_ in range(nu-di):
                    i=a_ if it%2==0 else nu-di-1-a_
                    for b_ in range(nv):
                        j=b_ if it%4<2 else nv-1-b_; jj=j+dj; ii=i+di
                        if jj<0 or jj>=nv: continue
                        if kind==0: L=lu[i,j]
                        elif kind==1: L=lv[i,j]
                        elif kind==2: L=np.sqrt(lu[i,j]**2+lv[i,j]**2)
                        elif kind==3: L=np.sqrt(lu[i,j]**2+lv[i,j-1]**2)
                        elif kind==4: L=lu[i,j]+lu[i+1,j]
                        else: L=lv[i,j]+lv[i,j+1]
                        for k in range(3): d[k]=P[ii,jj,k]-P[i,j,k]
                        l=np.sqrt(d[0]**2+d[1]**2+d[2]**2)
                        if kind>3 and l>L: continue
                        w1=0. if pin[i,j] else 1.; w2=0. if pin[ii,jj] else 1.
                        if w1+w2==0: continue
                        c=(l-L)/l*S/(w1+w2)
                        for k in range(3): P[i,j,k]+=w1*c*d[k]; P[ii,jj,k]-=w2*c*d[k]
            for i in range(nu):
                for j in range(nv):
                    if pin[i,j]: continue
                    x,y,z=P[i,j,0],P[i,j,1],P[i,j,2]
                    for c in range(cap.shape[0]):
                        ax,ay,az=cap[c,3]-cap[c,0],cap[c,4]-cap[c,1],cap[c,5]-cap[c,2]; t=((x-cap[c,0])*ax+(y-cap[c,1])*ay+(z-cap[c,2])*az)/(ax*ax+ay*ay+az*az)
                        if t<0: t=0.
                        if t>1: t=1.
                        ex,ey,ez=x-cap[c,0]-t*ax,y-cap[c,1]-t*ay,z-cap[c,2]-t*az; l=np.sqrt(ex*ex+ey*ey+ez*ez); r=cap[c,6]+skin
                        if l<r:
                            f=r/max(l,1e-6); x+=ex*(f-1); y+=ey*(f-1); z+=ez*(f-1); Q[i,j,0]+=(x-Q[i,j,0])*mu; Q[i,j,1]+=(y-Q[i,j,1])*mu; Q[i,j,2]+=(z-Q[i,j,2])*mu
                    if z<floor: z=floor; Q[i,j,0]+=(x-Q[i,j,0])*mu; Q[i,j,1]+=(y-Q[i,j,1])*mu; Q[i,j,2]=z
                    if side*x<0: x=0.; Q[i,j,0]=0.
                    P[i,j,0]=x; P[i,j,1]=y; P[i,j,2]=z
                    if slab>=0: a=P[i,j,slab]; b=min(hi,max(lo,a)); P[i,j,slab]=b; Q[i,j,slab]+=b-a
    return run
def _double(A):
    """one step finer: a new point between any two"""
    n,m=A.shape[:2]; B=np.zeros((2*n-1,m)+A.shape[2:]); B[::2]=A; B[1::2]=(A[1:]+A[:-1])/2; C=np.zeros((2*n-1,2*m-1)+A.shape[2:]); C[:,::2]=B; C[:,1::2]=(B[:,1:]+B[:,:-1])/2; return C
def _hang(start,cloth,pegs,cap,seed,levels=3,cell=.0125,n=(1500,1300,900),bend=.10,floor=-.004,fold=.012,wave=(.12,.40),side=0,slab=(-1,0,0)):
    """hang one blanket. start(u,v)->points of the first shape, cloth(u,v)->position of the thread cross in the flat blanket (metres), pegs: [(u,v,point)]; u,v in 0..1"""
    run=_drape(); f=lambda A:np.ascontiguousarray(A,np.float64); U=lambda a,b:np.meshgrid(np.linspace(0,1,a),np.linspace(0,1,b),indexing='ij'); q=cloth(np.array([[0.],[1.]]),np.array([[0.],[0.]])),cloth(np.array([[0.],[0.]]),np.array([[0.],[1.]])); w,h=np.linalg.norm(q[0][1]-q[0][0]),np.linalg.norm(q[1][1]-q[1][0]); k=2**(levels-1); a,b=int(round(w/cell/k))+1,int(round(h/cell/k))+1; P=None
    for lv in range(levels):
        u,v=U(a,b); C=cloth(u,v)
        if P is None: P=start(u,v); z=waves(seed,9,*wave)(P); q=np.cross(np.gradient(P,axis=0),np.gradient(P,axis=1)); P=P+fold*z[...,None]*q/(np.linalg.norm(q,axis=-1)[...,None]+1e-9)
        else: P=_double(P)
        pin=np.zeros((a,b),bool)
        for pu,pv,at in pegs:
            i,j=int(round(pu*(a-1))),int(round(pv*(b-1))); at=np.asarray(at,float)
            pin[i,j]=True; P[i,j]=at
            if lv==levels-1: e=min(max(i,1),a-2); [(pin.__setitem__((i+s,j),True),P.__setitem__((i+s,j),at+(P[e+1,j]-P[e-1,j])/max(1e-9,np.linalg.norm(P[e+1,j]-P[e-1,j]))*s*cell*.55)) for s in (-1,1) if 0<=i+s<a]
        P=f(P); run(P,f(np.linalg.norm(np.diff(C,axis=0),axis=-1)),f(np.linalg.norm(np.diff(C,axis=1),axis=-1)),pin,f(cap),n[lv],3.2e-6*(.5**lv)*1.6,.988,bend,floor,.6,.0028+.5*cell*(2**(levels-1-lv)-1),side,*slab); a,b=2*a-1,2*b-1
    return P,C
def _between(a,b,n,r,slack,jit=.018):
    """n pegs from a to b, a little uneven; the cloth between two pegs is longer than the way"""
    y=np.linspace(a,b,n); y[1:-1]+=r.normal(0,jit,n-2); g=np.diff(y)*(1+slack*r.uniform(.6,1.4,n-1)); u=np.concatenate([[0],np.cumsum(g)]); return y,u/u[-1],u[-1]
def _tent():
    """all blankets of the tent: name_P (nu,nv,3), name_C (nu,nv,2) place in the flat cloth; pegs (n,4): where, and which kind"""
    B=bars(); cap=np.array([(*a,*b,r) for a,b,r in B.values()]+[(s*.962,y,.40,s*.975,y,.945,.013) for s in (-1,1) for y in (.445,.795)]+[(s*.968,.43,.915,s*.968,.81,.915,.020) for s in (-1,1)]); o={}; pg=[]; s_=RZ-EZ; slope=math.hypot(EAVE,s_)
    for k,sd in (('L',-1),('R',1)):      # side walls
        r=rng('wall',k); y,u,W=_between(Y0+.02,Y1-.02,(8,7)[sd>0],r,.095); H=1.045; pin=[(a,0,(sd*(EAVE+.004),b,EZ+.0165)) for a,b in zip(u,y)]+[(e,v,(sd*(EAVE+.002),b,(EZ+.0165-v*H)*.985)) for e,b in ((0,Y0-.004),(1,Y1+.004)) for v in (.33,.66,.915)]
        def start(U,V): z=EZ+.0165-V*H; low=np.clip(-z,0,None); return np.stack([sd*(EAVE+.012-low*.85),np.interp(U,u,y),np.maximum(z,0)],-1)
        o['wall'+k+'_P'],o['wall'+k+'_C']=_hang(start,lambda U,V:np.stack([U*W,V*H],-1),pin,cap,'wall'+k,bend=.12,fold=.02,wave=(.10,.26),slab=(0,min(sd*.94,sd*1.065),max(sd*.94,sd*1.065))); pg+=[(*p[2],0+(sd>0)) for p in pin[1:len(u)-1]]+[(*p[2],5) for p in pin[len(u):] if p[1]<.7]
    for k,sd in (('L',-1),('R',1)):      # the two halves of the roof, pegged together on the ridge
        r=rng('roof',k); y,u,W=_between(Y0-.07,Y1+.06,8,r,.045); over,edge=.055,.150; H=over+slope*1.030+edge; v0,v1=over/H,(over+slope*1.030)/H; y2,u2,_=_between(Y0+.05,Y1-.05,7,r,.03); u2=np.interp(y2,y,u); lift=.0165+.004*(sd>0)
        pin=[(a,v0,(0+sd*.004,b,RZ+lift)) for a,b in zip(u,y)]+[(a,v1,(sd*(EAVE+.002),b,EZ+.019)) for a,b in zip(u2,y2)]
        def start(U,V):
            y_=np.interp(U,u,y); t=(V-v0)/(v1-v0); m=np.clip(t,0,1); x=sd*EAVE*m; z=RZ+lift-s_*m+.004; x=np.where(t<0,sd*V*0-sd*(v0-V)*H*.8,x); z=np.where(t<0,z-(v0-V)*H*.55,z); return np.stack([np.where(t>1,sd*(EAVE+.02+.0*V),x),y_,np.where(t>1,EZ+.019-(V-v1)*H,z)],-1)
        o['roof'+k+'_P'],o['roof'+k+'_C']=_hang(start,lambda U,V:np.stack([U*W,V*H],-1),pin,cap,'roof'+k,bend=.10,fold=.008); pg+=[(*p[2],2 if p[1]<.5 else 0+(sd>0)) for p in pin if sd>0 or p[1]>.5]
    r=rng('back'); x,u,W=_between(-EAVE+.01,EAVE-.01,9,r,.15); top=lambda X:RZ-.006-s_*np.abs(X)/EAVE; yb=Y1+.012      # the back wall, cut like a gable
    def start(U,V): X=np.interp(U,u,x); T=top(X)+.055; return np.stack([X,np.full_like(X,yb),np.maximum(T-V*(T+.0),-.002)],-1)
    pin=[(a,0,(b,yb,top(b)+.02)) for a,b in zip(u,x)]+[(a,v,(b,yb,(top(b)+.055)*(1-v)*.99)) for a,b in ((0,-EAVE),(1,EAVE)) for v in (.34,.70,1.)]+[(a,1.,(b,yb+.01*(-1)**i,0.)) for i,(a,b) in enumerate(zip(u[1:-1:2],x[1:-1:2]))]; o['back_P'],o['back_C']=_hang(start,lambda U,V:np.stack([U*W,-(top(np.interp(U,u,x))+.055)*1.012*(1-V)],-1),pin,cap,'back',bend=.12,fold=.03,wave=(.10,.24),slab=(1,yb-.075,yb+.075)); pg+=[(*p[2],3) for p in pin[:len(u)]]
    for k,sd in (('L',-1),('R',1)):      # the two front curtains; the free edge hangs in the middle
        r=rng('front',k); x,u,W=_between(.004,EAVE-.01,5,r,.125,.01); yf=Y0-.012
        def start(U,V): X=np.interp(U,u,x); T=top(X)+.03; return np.stack([sd*X,np.full_like(X,yf)-.004*sd,np.maximum(T-V*(T+.0),-.002)],-1)
        pin=[(a,0,(sd*b,yf,top(b)+.014)) for a,b in zip(u,x)]+[(1,v,(sd*EAVE,yf,(top(EAVE)+.03)*(1-v)*.99)) for v in (.34,.70,1.)]+[(a,1.,(sd*b,yf-.012,0.)) for a,b in zip(u[:-1],x[:-1])]; o['front'+k+'_P'],o['front'+k+'_C']=_hang(start,lambda U,V:np.stack([sd*U*W,-(top(np.interp(U,u,x))+.03)*1.020*(1-V)],-1),pin,cap,'front'+k,bend=.12,side=sd,fold=.03,wave=(.10,.24),slab=(1,yf-.070,yf+.070)); pg+=[(*p[2],4) for p in pin[(sd>0):len(u)]]
    o['pegs']=np.array(pg); return {k:v.astype(np.float32) for k,v in o.items()}
def _curtain():
    """a heavy curtain, 4 m wide and 2.6 m high, gathered at the top; it hangs behind the tower of the imagined court (stretched to twice its height)"""
    r=rng('curtain'); H=2.6; x=[-2.]; 
    while x[-1]<2.: x.append(x[-1]+r.uniform(.050,.078))      # half folds: front, back, front ...
    x=np.array(x)*2/x[-1]; n=len(x); y=1.555+np.where(np.arange(n)%2,1,-1)*r.uniform(.030,.060,n); u=np.concatenate([[0],np.cumsum(np.hypot(np.diff(x),np.diff(y))*1.10)]); W=u[-1]; u/=W; low=waves('low',7,.35,.9,2); mid=waves('mid',6,.5,1.6,2)
    def start(U,V): f=np.interp(U,u,np.arange(n)); q=f+.55*V*low(np.stack([U*W*.5,V*.6],-1)); a=np.interp(q,np.arange(n),x); b=1.555-np.cos(np.pi*q)*.045*(1+.35*mid(np.stack([U*W*.5,V],-1))); return np.stack([np.interp(U,u,x)*.6+a*.4,b,H-V*H],-1)
    P,C=_hang(start,lambda U,V:np.stack([U*W,-V*H],-1),[(a,0,(b,c,H)) for a,b,c in zip(u,x,y)],np.zeros((0,7)),'curtain',cell=.0155,n=(900,700,420),bend=.16,floor=-.02,fold=.004,wave=(.2,.7),slab=(1,1.485,1.640)); return dict(P=P.astype(np.float32),C=C.astype(np.float32))
def hemmed(P,C,r=.0019,w=.015):
    """a net of cloth with folded hems on all four sides. P (nu,nv,3) shape, C (nu,nv,2) flat cloth -> points, colour places, hem 0..1 (all as nets of the same size)"""
    P,C=np.asarray(P,float),np.asarray(C,float); N=np.cross(np.gradient(P,axis=0),np.gradient(P,axis=1)); N/=np.linalg.norm(N,axis=-1,keepdims=True)+1e-12; h=np.zeros(P.shape[:2]); a=np.radians([50,100,150,180]); 
    for ax in (0,1):
        A=lambda X:np.moveaxis(X,ax,0); p,n,c,g=A(P),A(N),A(C),A(h); out=[]
        for i,j,m in ((0,1,2),(-1,-2,-3)):
            e=p[i]-p[j]; l=np.linalg.norm(e,axis=-1,keepdims=True)+1e-12; e=e/l; dc=(c[i]-c[j])/l; S=[(p[i]+r*(np.sin(t)*e+(1-np.cos(t))*n[i]),n[i],c[i]+dc*r*t) for t in a]+[(p[i]+2*r*n[i]-e*w*f+(p[j]-p[i]+e*l)*0,n[i],c[i]+dc*(r*3.14+w*f)) for f in (.5,1.)]+[(p[i]-e*(w+.0004)+r*.2*n[i],n[i],c[i]+dc*(r*3.14+w))]; out.append(S)
        k=len(out[0]); st=lambda q:np.stack([s[q] for s in out[0]][::-1]); en=lambda q:np.stack([s[q] for s in out[1]]); B=lambda X:np.moveaxis(X,0,ax); one=np.ones((k,)+g.shape[1:]); g=g.copy(); g[0]=g[-1]=1; P,N,C,h=B(np.concatenate([st(0),p,en(0)])),B(np.concatenate([st(1),n,en(1)])),B(np.concatenate([st(2),c,en(2)])),B(np.concatenate([one,g,one]))
    return P,C,h
CLOTHS=dict(wallL=('stripe','#6d655a','#b99c86',.30),wallR=('sprig','#6f7466','#a9bfa0',.30),roofL=('sprig','#7b7568','#cdbfa3',.36),roofR=('dots','#77696a','#b98d88',.34),back=('star','#56546c','#7a7896',.28),frontL=('stripe','#6d655a','#b99c86',.30),frontR=('dots','#77696a','#b98d88',.30))
class Tent:
    """the blankets; .o name -> object. slit() moves the two front curtains"""
    def __init__(s,parent):
        s.D=kept('tent',_tent,src=(_drape,_hang,_between,bars,_double)); s.j=joint(parent,name='tent'); s.o={}
        for k,(pr,dull,hem,tr) in CLOTHS.items():
            P,C,h=hemmed(s.D[k+'_P'],s.D[k+'_C']); n,m=h.shape; s.o[k]=mesh(k,P.reshape(-1,3),grid(n,m),fabric(dull,pr,'cloth',scale=6.5,trans=tr,hem=hem,share=.9),s.j,attrs=dict(hem=h.ravel()*.6),uv=C.reshape(-1,2))

# ================= wood, card, metal: the furniture of the court =================
PINE,OAK,DARK='#b98f5c','#7a5030','#4b3222'
def plank(name,size,material,parent=None,loc=(0,0,0),rot=(0,0,0),r=.002,k=3,seed=None,uv=None):
    """a board with rounded edges, its grain along x. size (x,y,z), r: radius of the edges. The grain differs from board to board"""
    a=np.radians(np.linspace(0,90,k)); h=np.asarray(size,float)/2-r; V=[]
    for up in (1,-1):
        for t in (a[::-1] if up>0 else a):
            for q,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
                for f in a+q*np.pi/2: V.append((sx*h[0]+r*np.cos(t)*np.cos(f),sy*h[1]+r*np.cos(t)*np.sin(f),up*(h[2]+r*np.sin(t))))
    n,m=2*k,4*k; F=[tuple(int(i) for i in reversed(q)) for q in grid(n,m,close=True)]; flat=[j%k==k-1 or i==k-1 for i in range(n-1) for j in range(m)]; big=[(j%k==k-1 and i==k-1) for i in range(n-1) for j in range(m)]; c=[q*k for q in range(4)]; F+=[tuple(c),tuple((n-1)*m+q for q in c[::-1])]; big+=[True,True]
    V=np.array(V); off=rng('plank',name,seed,*np.round(loc,3)).uniform(-2,2,3); R=np.array(Euler([math.radians(x) for x in rot]).to_matrix()); o=mesh(name,V+off,F,material,parent,loc=np.asarray(loc,float)-R@off,rot=rot); o.data.polygons.foreach_set('use_smooth',~np.array(big)); o.data.update(); return o
def lathe(name,prof,material,parent=None,loc=(0,0,0),rot=(0,-90,0),seg=30,flutes=0,span=None,depth=.10,step=.004):
    """turned wood. prof: [(height, radius)], it stands upright (grain along it). flutes: grooves between the heights span, like a column"""
    p=np.asarray(prof,float); x=np.unique(np.concatenate([p[:,0],np.arange(p[0,0],p[-1,0],step)])); q=np.interp(x,p[:,0],p[:,1]); a=np.arange(seg if not flutes else flutes*6)*2*np.pi/(seg if not flutes else flutes*6); w=np.zeros_like(x) if not flutes else smooth(span[0],span[0]+.010,x)*(1-smooth(span[1]-.010,span[1],x))
    g=q[:,None]*(1-depth*w[:,None]*np.abs(np.sin(a*flutes/2))[None]**.7*1.) if flutes else np.repeat(q[:,None],len(a),1); V=np.stack([np.repeat(x[:,None],len(a),1),g*np.cos(a),g*np.sin(a)],-1).reshape(-1,3); F=[tuple(int(i) for i in f) for f in grid(len(x),len(a),close=True)]; V=np.vstack([V,[x[0],0,0],[x[-1],0,0]]); n,m=len(x),len(a); F+=[(n*m,(j+1)%m,j) for j in range(m)]+[(n*m+1,(n-1)*m+j,(n-1)*m+(j+1)%m) for j in range(m)]
    return mesh(name,V,F,material,parent,loc=loc,rot=rot)
def rod(name,a,b,r,material,parent=None,seg=14):
    """a straight round bar from a to b with the grain along it"""
    a,b=Vector(a),Vector(b); o=lathe(name,[(0,r*.8),(.002,r),((b-a).length-.002,r),((b-a).length,r*.8)],material,parent,a,seg=seg,step=.2); o.rotation_mode='QUATERNION'; o.rotation_quaternion=(b-a).to_track_quat('X','Z'); return o
def column(name,h,material,parent,loc):
    """a chair leg turned like a column: plinth, ring, fluted shaft, capital"""
    s=.0205; plank(name+'p',(.026,.047,.047),material,parent,(loc[0],loc[1],loc[2]+.013),(0,-90,0),.003); plank(name+'c',(.030,.050,.050),material,parent,(loc[0],loc[1],loc[2]+h-.015),(0,-90,0),.003); z0,z1=.026,h-.030
    P=[(z0,.0215),(z0+.004,.0235),(z0+.010,.0235),(z0+.013,.0195),(z0+.017,.0195),(z0+.020,.0215),(z0+.024,.0215),(z0+.027,s-.001),(z0+.12,s-.0005),(z1-.05,s-.0038),(z1-.032,s-.0040),(z1-.030,.0205),(z1-.024,.0205),(z1-.022,.0175),(z1-.016,.0180),(z1-.006,.0232),(z1,.0235)]
    return lathe(name,P,material,parent,loc,seg=36,flutes=12,span=(z0+.030,z1-.036),depth=.24)
def chair(parent,loc,rot=0.,seed=0):
    """an old wooden chair; its legs are little columns, the frame of the seat is the beam they carry. Looks toward +x when rot=0"""
    J=joint(parent,loc,(0,0,rot),'chair'); m=mat('wood','#74492b',scale=2.2,tone=.55); w=mat('wood','#8a5a36',scale=2.0,tone=.5); h=.385
    for x in (-.18,.18):
        for y in (-.18,.18): column(f'leg{x}{y}',h,m,J,(x,y,0))
    for y in (-.18,.18): plank('apron',(.372,.026,.046),m,J,(0,y,h+.021),r=.003); plank('bead',(.392,.034,.008),m,J,(0,y,h+.003),r=.003); [plank('dentil',(.014,.034,.012),m,J,(x,y,h+.035),r=.0015,k=2) for x in np.linspace(-.165,.165,12)]
    for x in (-.18,.18): plank('apron',(.372,.026,.046),m,J,(x,0,h+.021),(0,0,90),.003); plank('bead',(.392,.034,.008),m,J,(x,0,h+.003),(0,0,90),.003); [plank('dentil',(.014,.034,.012),m,J,(x,y,h+.035),(0,0,90),.0015,k=2) for y in np.linspace(-.165,.165,12)]
    for i,y in enumerate((-.137,-.0455,.0455,.137)): plank('seat',(.424,.0895,.020),w,J,(.004,y,h+.055),(0,0,0),.006)
    for y in (-.18,.18): rod('post',(-.180,y,h+.06),(-.205,y,.900),.0135,m,J); lathe('knob',[(0,.010),(.004,.014),(.012,.0165),(.022,.014),(.028,.004)],m,J,(-.2055,y,.900))
    for z,b in ((.870,.052),(.560,.026)): plank('rail',(.350,.016,b),w,J,(-.180-.025*(z-.44)/.46,0,z),(0,0,90),.005)
    for y in (-.105,-.035,.035,.105): lathe('spindle',[(0,.006),(.05,.0075),(.13,.0092),(.145,.0105),(.16,.0092),(.24,.0070),(.285,.006)],m,J,(-.189,y,.570),(0,-92.5,0),seg=14)
    return J
def table(parent,loc):
    """a low folding table: wooden top, thin metal legs that fold under it. loc: middle of its feet; the top is 0.22 above"""
    J=joint(parent,loc,name='table'); m=mat('wood','#94623c',scale=1.6,tone=.5); e=mat('wood','#50331f',scale=2.); g=bpy.data.materials.get('steel') or bpy.data.materials.new('steel'); g.use_nodes=True; b=g.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(.42,.42,.44,1); b.inputs['Metallic'].default_value=.85; b.inputs['Roughness'].default_value=.42
    a=np.radians(np.linspace(0,90,8)); O=np.vstack([np.stack([sx*.292+.018*np.cos(a+q*np.pi/2),sy*.132+.018*np.sin(a+q*np.pi/2)],1) for q,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1)))]); n=len(O); mesh('top',np.vstack([np.c_[O,np.full(n,.2200)],np.c_[O,np.full(n,.2035)]]),[tuple(range(n)),tuple(range(2*n-1,n-1,-1))],m,J,smooth=False); tube('edge',np.c_[O*[1.003,1.006],np.full(n,.2118)],.0083,e,J,seg=10,closed=True,flat=.55,up=(0,0,1))
    for s in (-1,1):
        P=bez([(s*.235,-.118,.204),(s*.262,-.120,.12),(s*.281,-.121,.018),(s*.283,-.105,.006),(s*.283,0,.006),(s*.283,.105,.006),(s*.281,.121,.018),(s*.262,.120,.12),(s*.235,.118,.204)],80); tube('leg',P,.0058,g,J,seg=10); tube('brace',[(s*.110,0,.200),(s*.2655,0,.100)],.0035,g,J); tube('brace2',[(s*.2655,-.119,.100),(s*.2655,.119,.100)],.0040,g,J); [tube('foot',[(s*.283,y-.013,.0065),(s*.283,y+.013,.0065)],.0085,plastic('#2b2927',.6),J) for y in (-.07,.07)]
    return J
def crate(parent,loc,rot=0.):
    """the witness box: a small toy crate of thin boards. closed side up; turn(joint,x=180) opens it to the top"""
    J=joint(parent,(loc[0],loc[1],loc[2]+.09),(0,0,rot),'crate'); r=rng('crate'); W,D,H=.27,.215,.18; m=[mat('wood',c,scale=2.4,tone=.6) for c in ('#b98d59','#a97d4c','#c39a68')]; n=mat('wool','#3a332c',scale=20.); pick=lambda:m[int(r.integers(3))]
    for sx in (-1,1):
        for sy in (-1,1): plank('post',(H-.012,.020,.020),pick(),J,(sx*(W/2-.017),sy*(D/2-.017),-.004),(0,90,0),.002)
    for i,z in enumerate((-.0615,0,.0615)):
        for sy in (-1,1): plank('slat',(W+r.normal(0,.0015),.0085,.050),pick(),J,(r.normal(0,.001),sy*(D/2-.004),z+r.normal(0,.0008)),(0,r.normal(0,.35),0),.0018); [ball('nail',(.0024,.0011,.0024),n,J,(sx*(W/2-.017),sy*(D/2+.0006),z+dz),seg=10) for sx in (-1,1) for dz in (-.012,.012)]
        for sx in (-1,1): plank('slat',(D-.018,.0085,.050),pick(),J,(sx*(W/2-.004),0,z+r.normal(0,.0008)),(r.normal(0,.3),0,90),.0018)
    for i,y in enumerate(np.linspace(-D/2+.026,D/2-.026,4)): plank('lid',(W+.012,.0495,.009),pick(),J,(r.normal(0,.0015),y,H/2-.0045),(0,0,r.normal(0,.3)),.002); [ball('nail',(.0024,.0024,.0011),n,J,(sx*(W/2-.012),y+dy,H/2+.0004),seg=10) for sx in (-1,1) for dy in (-.012,.012)]
    return J
def peg(name='peg'):
    """a wooden clothes-peg, 7 cm; it bites at the origin and points up (+z). returns a mesh object to be copied"""
    if 'pegmesh' in bpy.data.meshes: return bpy.data.meshes['pegmesh']
    P=[]; prof=np.array([(-.012,.0035),(-.010,.0052),(.000,.0052),(.010,.0060),(.018,.0062),(.024,.0056),(.036,.0060),(.050,.0052),(.0585,.0036)])
    for s in (-1,1):
        V=[];z=np.linspace(prof[0,0],prof[-1,0],26); t=np.interp(z,prof[:,0],prof[:,1]); bite=.0030*np.exp(-(z/.0038)**2); inner=np.where(z<.020,.0002+bite,.0002+(z-.020)*.155); 
        for zz,tt,ii in zip(z,t,inner): q=.0012; V+=[(-.0048+q,ii,zz),(.0048-q,ii,zz),(.0048,ii+q,zz),(.0048,ii+tt-q,zz),(.0048-q,ii+tt,zz),(-.0048+q,ii+tt,zz),(-.0048,ii+tt-q,zz),(-.0048,ii+q,zz)]
        V=np.array(V)*[1,s,1]; F=[tuple(int(i) for i in (f if s<0 else f[::-1])) for f in grid(26,8,close=True)]; F+=[tuple(range(8)) if s>0 else tuple(range(7,-1,-1)),tuple(range(25*8,26*8))[::-1 if s>0 else 1]]; P.append((V,F))
    V,F=join(P); nw=len(F); a=np.linspace(0,3.5*2*np.pi,60); coil=np.stack([np.linspace(-.0042,.0042,60),.0033*np.cos(a),.0215+.0033*np.sin(a)],1); w=[tube(None,coil,.00085,None,seg=6)]+[tube(None,bez([(s*.0044,.0,.0215),(s*.0066,s2*.004,.0165),(s*.0040,s2*.0072,.0110),(-s*.0030,s2*.0074,.0108)],16),.00085,None,seg=6) for s in (-1,1) for s2 in ((1,) if s>0 else (-1,))]; W,G=join([(V,F)]+w); W=W[:,[2,1,0]]*[1,1,-1]
    o=mesh('pegmesh',W,G,mat('wood','#c9a26c',scale=7.,tone=.5)); me=o.data; me.name='pegmesh'; me.materials.append(plastic('#77777a',.4)); me.polygons.foreach_set('material_index',(np.arange(len(G))>=nw).astype(np.int32)); me.polygons.foreach_set('use_smooth',np.arange(len(G))>=nw); me.update(); bpy.data.objects.remove(o); return me
def pin(parent,loc,rot=(0,0,0)):
    """a clothes-peg that bites at loc and points up; rot turns it (degrees)"""
    o=link(bpy.data.objects.new('peg',peg()),parent,loc); o.rotation_euler=(Euler([math.radians(a) for a in rot]).to_matrix()@Euler((0,-math.pi/2,0)).to_matrix()).to_euler(); return o

# ================= the gallery: shoe boxes, picture books, building blocks =================
def _cover(k):
    """the painted cover of a picture book (440 x 520 pixels)"""
    H,W=520,440; r=rng('cover',k); im=np.zeros((H,W,3),np.uint8); im[:]=_bgr(('#2f4a55','#e8c9ae','#8fa48c','#54486b','#d7a59c')[k]); P=lambda pts,c:cv2.fillPoly(im,[(np.asarray(pts,float)*16).astype(np.int32)],_bgr(c),cv2.LINE_AA,4); O=lambda x,y,a,b,c,t=0:P(np.stack([x+np.cos(np.linspace(0,6.283,60))*a*math.cos(t)-np.sin(np.linspace(0,6.283,60))*b*math.sin(t),y+np.cos(np.linspace(0,6.283,60))*a*math.sin(t)+np.sin(np.linspace(0,6.283,60))*b*math.cos(t)],1),c); hill=lambda y,a,c,f:P(np.vstack([[0,H],np.stack([np.linspace(0,W,60),y+a*np.sin(np.linspace(0,5,60)+f)],1),[W,H]]),c)
    if k==0: O(290,150,72,72,'#f1e6c8'); O(262,138,64,64,'#2f4a55'); [O(*q,3.4,3.4,'#f1e6c8') for q in r.uniform((20,20),(W-20,300),(38,2))]; hill(360,26,'#4d6d63',0); hill(420,20,'#6f8a70',2); P([(120,372),(120,330),(150,304),(180,330),(180,372)],'#e8c9ae'); P([(110,332),(150,296),(190,332)],'#7b4b46'); P([(142,372),(142,346),(158,346),(158,372)],'#7b4b46')
    elif k==1: hill(330,14,'#5f7f7d',0); hill(380,14,'#48656a',2); O(215,280,120,62,'#f5ecda'); P([(320,270),(392,214),(372,284),(400,330)],'#f5ecda'); O(140,268,7,7,'#33302e'); P(np.stack([110+70*np.linspace(0,1,20),296+16*np.sin(np.linspace(0,3.14,20))],1).tolist()+[(180,300),(110,300)],'#c9bda6'); [O(200+18*i,190-10*abs(i),7,11,'#f5ecda') for i in (-2,-1,0,1,2)]
    elif k==2: P([(205,470),(212,250),(228,250),(240,470)],'#6b4a35'); [O(x,y,a,a*.86,c) for x,y,a,c in ((220,200,112,'#5f7a5c'),(150,250,66,'#708b67'),(292,246,70,'#6b8763'),(220,150,70,'#7d9871'))]; [O(*q,11,11,'#d98f7c') for q in ((180,170),(250,130),(290,230),(150,240),(225,215))]; hill(462,8,'#4f6650',0); O(96,420,30,24,'#f1e6c8'); P([(66,418),(40,400),(68,432)],'#f1e6c8'); O(112,404,15,14,'#f1e6c8'); O(116,401,2.5,2.5,'#33302e')
    elif k==3: [P(np.array([(x+R*(1 if i%2==0 else .45)*math.cos(i*math.pi/5-1.57),y+R*(1 if i%2==0 else .45)*math.sin(i*math.pi/5-1.57)) for i in range(10)]),'#ece0c2') for x,y,R in ((110,110,34),(330,90,22),(250,190,46),(90,260,20),(360,260,30))]; P([(120,400),(320,400),(280,456),(160,456)],'#a9775a'); P([(214,396),(214,250),(222,250),(222,396)],'#a9775a'); P([(226,256),(226,380),(320,380)],'#f1e6c8'); P([(208,276),(208,380),(136,380)],'#e0b8a4'); hill(446,10,'#3d3452',1)
    else: [O(220+110*math.cos(a),240+110*math.sin(a),58,44,'#f4e3d6',a) for a in np.arange(8)*.785]; O(220,240,56,56,'#8c5f5a'); [O(220+26*math.cos(a),240+26*math.sin(a),5,5,'#f4e3d6') for a in np.arange(6)*1.047]; P([(214,340),(226,340),(224,520),(216,520)],'#5f7a5c'); O(270,440,48,18,'#5f7a5c',-.5); O(170,460,48,18,'#5f7a5c',.5+3.14)
    q=im.astype(np.float32); q[:,:16]*=.80; q[:,16:20]*=.9; return (q*(1+.03*cv2.resize(_soft(r,256,1.5),(W,H)))[...,None]).clip(0,255).astype(np.uint8)
def painted(k):
    """material of a book cover"""
    if ('cover',k) not in _M:
        p=f"{DIR}/cover{k}_{zlib.crc32(inspect.getsource(_cover).encode()):08x}.png"
        if not os.path.exists(p): cv2.imwrite(p,_cover(k))
        m=bpy.data.materials.new('cover'); m.use_nodes=True; T=m.node_tree; b=T.nodes['Principled BSDF']; t=T.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(p); u=T.nodes.new('ShaderNodeAttribute'); u.attribute_name='UVMap'; T.links.new(u.outputs['Vector'],t.inputs[0]); T.links.new(t.outputs[0],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.7; b.inputs['Specular IOR Level'].default_value=.2; _M[('cover',k)]=m
    return _M[('cover',k)]
def book(parent,loc,rot=0.,k=0,size=(.190,.225),thick=.013):
    """a picture book lying on its back; k: which cover (0..4)"""
    J=joint(parent,loc,(0,0,rot),'book'); w,h=size; c=mat('card',('#2f4a55','#e8c9ae','#8fa48c','#54486b','#d7a59c')[k]); p=mat('card','#eee4cd',scale=12.); plank('page',(w-.010,h-.010,thick-.004),p,J,(.002,0,thick/2),r=.0012,k=2); [plank('cover',(w,h,.0022),c,J,(0,0,z),r=.001,k=2) for z in (.0012,thick-.0012)]; plank('spine',(.0035,h,thick),c,J,(-w/2,0,thick/2),r=.0016,k=2)
    q=thick+.00015; mesh('art',[(-w/2+.001,-h/2+.001,q),(w/2-.001,-h/2+.001,q),(w/2-.001,h/2-.001,q),(-w/2+.001,h/2-.001,q)],[(0,1,2,3)],painted(k),J,uv=[(0,0),(1,0),(1,1),(0,1)]); return J
def shoebox(parent,loc,rot=0.,color='#8e8674',lid='#a79c86',size=(.200,.325,.112)):
    """a closed shoe box with a lid, a little dented; its label is on the short side"""
    J=joint(parent,loc,(0,0,rot),'shoebox'); w,d,h=size; plank('body',(w,d,h-.006),mat('card',color,scale=5.),J,(0,0,(h-.006)/2),r=.0022); plank('lid',(w+.007,d+.007,.030),mat('card',lid,scale=5.),J,(.0006,-.0008,h-.015),(.25,-.3,.35),r=.0022); [plank('tape',(.022,.0012,.040),mat('card','#d8caa8',scale=6.),J,(x,-d/2-.0036,h-.028),(0,2,0),r=.0004,k=2) for x in (.055,)]
    plank('label',(.080,.0012,.044),mat('card','#efe6d2',scale=6.),J,(-.035,-d/2-.0006,.040),r=.0004,k=2); s=mat('wool','#4b433b',scale=20.); tube('shoe',bez([(-.062,-d/2-.0022,.030),(-.062,-d/2-.0022,.048),(-.050,-d/2-.0022,.047),(-.040,-d/2-.0022,.041),(-.020,-d/2-.0022,.036),(-.012,-d/2-.0022,.030)],30,closed=True),.0010,s,J,seg=6,closed=True); tube('sole',[(-.064,-d/2-.0022,.0285),(-.010,-d/2-.0022,.0285)],.0014,s,J); return J
def temple(parent,loc,rot=0.):
    """a little courthouse of wooden building blocks: steps, four columns, beam, gable"""
    J=joint(parent,loc,(0,0,rot),'temple'); c=lambda h:mat('wood',h,scale=3.,tone=.35); plank('step',(.190,.074,.016),c('#b58e60'),J,(0,0,.008),(0,0,1.2)); plank('step',(.172,.058,.016),c('#a9907c'),J,(.002,.002,.024),(0,0,-.8))
    for i,x in enumerate((-.066,-.022,.022,.066)): lathe('col',[(0,.0115),(.003,.0125),(.071,.0125),(.074,.0115)],c(('#c99f97','#dccbab','#93a388','#dccbab')[i]),J,(x+.001*(-1)**i,.001,.032),seg=20)
    plank('beam',(.176,.034,.018),c('#b58e60'),J,(.001,0,.115),(0,0,.9)); V=[(sx*.088,y,.1245) for y in (-.017,.017) for sx in (-1,1)]+[(0,y,.1245+.050) for y in (-.017,.017)]; o=mesh('gable',V,[(0,1,4),(3,2,5),(0,2,3,1),(1,3,5,4),(2,0,4,5)],c('#8d7ba0'),J,smooth=False); b=o.modifiers.new('b','BEVEL'); b.width=.0018; b.segments=2; return J
def block(parent,loc,rot,color,a=.044): return plank('block',(a,a,a),mat('wood',color,scale=3.,tone=.35),parent,(loc[0],loc[1],loc[2]+a/2),(0,0,rot),.0028)

# ================= floor =================
def _mat():
    """the quilted mat: finer near the plate of light where the camera comes close"""
    R=relief('quilt'); g=lambda a,b,c,d,f,m:np.concatenate([np.arange(a,c,m),np.arange(c,d,f),np.arange(d,b+m*.5,m)]); x=g(-.945,.945,-.44,.44,.0040,.0085); y=g(-.755,1.425,-.60,.52,.0040,.0085); X,Y=np.meshgrid(x,y,indexing='ij'); b=.088; u,v=(X+Y)/2**.5/b,(X-Y)/2**.5/b; e=np.minimum.reduce([X-x[0],x[-1]-X,Y-y[0],y[-1]-Y]); q=waves('mat',6,.15,.6,2)(np.stack([X,Y],-1)); Z=-.0100*(1-look_up(R,u/4,v/4))*smooth(.018,.045,e)+.0012*q-.0004-.0105*(1-smooth(0,.010,e))+.0010*np.exp(-((e-.012)/.006)**2); V=np.stack([X,Y,Z],-1).reshape(-1,3); T=[]
    for k in range(-26,27):      # running stitches along the seams
        for s in (1,-1):
            t=np.arange(-2.4,2.4,.004); c=k*b*2**.5/2; a=np.stack([t,s*t+c*2],1); m=(np.abs(a[:,0])<.925)&(a[:,1]>-.735)&(a[:,1]<1.405); 
            if m.sum()>8: a=a[m]; T.append(dashes(np.c_[a,np.full(len(a),-.0090)],np.tile([0,0,1.],(len(a),1)),.0078,.0050,.0012,seed=(k,s)))
    return dict(V=V.astype(np.float32),n=np.array(X.shape),h=(1-smooth(.0235,.025,e)).ravel().astype(np.float32),S=np.concatenate(T).astype(np.float32))
def floor(parent=None):
    """quilted mat (its top is z=0) on wooden boards (z=-0.012)"""
    J=joint(parent,name='floor'); D=kept('mat',_mat,src=(_relief,_sheet,dashes)); n,m=D['n']; o=mesh('mat',D['V'],grid(n,m),fabric('#5a534c',None,'cloth',scale=5.,hem='#38332f',sheen=.5),J,attrs=dict(hem=D['h']),uv=D['V'][:,:2]); strands('mat_s',D['S'],.00050,mat('wool','#8d8374',scale=30.,bump=.2),J)
    C,u=nap(D['V'],grid(n,m),D['V'][:,:2],15000,.0042,.00016,seed=2,keep=lambda P:np.exp(-((P[:,0]**2+P[:,1]**2)/.36**2)**2),flow=(0,0,-.2),spread=1.2); strands('mat_f',C,np.linspace(.00016,.00008,3),fibre('#6d655c',.6),J)
    r=rng('boards'); V=[];F=[];U=[]; w=.098
    for i in range(-32,32):
        y=-5.2+r.uniform(-.9,0)
        while y<3.4:
            L=r.uniform(1.1,2.1); x0,x1,y0,y1=i*w+.0011,(i+1)*w-.0011,y+.0009,y+L-.0009; c=.0022; o=len(V); V+=[(x0,y0,-.022),(x1,y0,-.022),(x1,y1,-.022),(x0,y1,-.022),(x0,y0,-.012-c),(x1,y0,-.012-c),(x1,y1,-.012-c),(x0,y1,-.012-c),(x0+c,y0+c,-.012),(x1-c,y0+c,-.012),(x1-c,y1-c,-.012),(x0+c,y1-c,-.012)]; F+=[(o+a,o+(a+1)%4,o+4+(a+1)%4,o+4+a) for a in range(4)]+[(o+4+a,o+4+(a+1)%4,o+8+(a+1)%4,o+8+a) for a in range(4)]+[(o+8,o+9,o+10,o+11)]; a,b=r.uniform(0,3,2); U+=[(q[1]+a,q[0]+b) for q in V[o:]]; y+=L
    mesh('boards',V,F,fabric('#6b523d',None,'wood',sheen=0.,scale=1.0),J,smooth=False,uv=U); mesh('under',[(-4,-6,-.021),(4,-6,-.021),(4,4,-.021),(-4,4,-.021)],[(0,1,2,3)],mat('wool','#17100b'),J); return J
SUN=(.60,3.15,-1.02); WINDOW=(.02-SUN[0]*(5.1+.42)/SUN[1],2.12)      # direction of the morning sun; the window lies where it has to be so that the light falls into the tent
def room(parent=None):
    """the living room around the tent: papered walls with a skirting board (no ceiling) and, behind the camera, a window through which the morning sun falls"""
    J=joint(parent,name='room'); y1,x1,h=2.35,2.75,7.; w=fabric('#a79f8c',None,'card',scale=2.,sheen=0.); b=mat('wood','#cfc4b0',scale=1.5,tone=.2)
    y0,(cx,cz),(ww,wh)=-5.1,WINDOW,(1.62,2.34); X=[-x1,cx-ww/2,cx+ww/2,x1]; Z=[-.02,cz-wh/2,cz+wh/2,16.]; [mesh('wall_s',[(X[i],y0,Z[k]),(X[i+1],y0,Z[k]),(X[i+1],y0,Z[k+1]),(X[i],y0,Z[k+1])],[(3,2,1,0)],w,J,uv=[(X[i],Z[k]),(X[i+1],Z[k]),(X[i+1],Z[k+1]),(X[i],Z[k+1])]) for i in range(3) for k in range(3) if (i,k)!=(1,1)]
    for i in (-1,0,1): plank('frame',(wh+.08,.05,.05 if i==0 else .07),b,J,(cx+i*ww/2,y0,cz),(0,90,0),.004); plank('frame',(ww+.08,.05,.05 if i==0 else .07),b,J,(cx,y0,cz+i*wh/2+(.18 if i==0 else 0)),(0,0,0),.004)
    for n,A,B in (('n',(-x1,y1),(x1,y1)),('w',(-x1,y0),(-x1,y1)),('e',(x1,y1),(x1,y0))):
        L=math.dist(A,B); h=16. if n=='w' else 7.; o=mesh('wall_'+n,[(*A,-.02),(*B,-.02),(*B,h),(*A,h)],[(0,1,2,3)],w,J,uv=[(0,0),(L,0),(L,h),(0,h)]); o.visible_shadow=o.visible_diffuse=False; m=((A[0]+B[0])/2,(A[1]+B[1])/2); plank('skirt',(L,.018,.085),b,J,(m[0]*(1-.009/x1) if n!='n' else 0,m[1]-(.009 if n=='n' else 0),.030),(0,0,0 if n=='n' else 90),.004)
    return J

# ================= light that can be seen in the air =================
def _air(name,color,k,build):
    """a surface that only adds light to the picture (haze, a beam): seen by the camera alone. build(ops)->strength"""
    M=bpy.data.materials.new(name); M.use_nodes=True; T=M.node_tree; n,l=T.nodes,T.links; n.clear(); m,mx,attr,pic,put=_ops(T); v=n.new('ShaderNodeValue'); v.name='k'; v.outputs[0].default_value=k; e=n.new('ShaderNodeEmission'); e.name='e'; e.inputs[0].default_value=(*lin(color),1); l.new(m('MULTIPLY',build(T,m),v.outputs[0]),e.inputs[1]); t=n.new('ShaderNodeBsdfTransparent'); a=n.new('ShaderNodeAddShader'); o=n.new('ShaderNodeOutputMaterial'); l.new(e.outputs[0],a.inputs[0]); l.new(t.outputs[0],a.inputs[1]); l.new(a.outputs[0],o.inputs[0]); return M
def _only_camera(o):
    for a in ('diffuse','glossy','transmission','volume_scatter','shadow'): setattr(o,'visible_'+a,False)
    return o
def haze(parent,loc,size,color):
    """a soft cloud of light on an upright card"""
    def f(T,m):
        n,l=T.nodes,T.links; c=n.new('ShaderNodeTexCoord'); g=n.new('ShaderNodeTexGradient'); g.gradient_type='SPHERICAL'; l.new(c.outputs['Object'],g.inputs[0]); q=n.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value=1.7; q.inputs['Detail'].default_value=2; l.new(c.outputs['Object'],q.inputs['Vector']); return m('MULTIPLY',m('POWER',g.outputs[1],1.9),m('MULTIPLY_ADD',q.outputs[0],.9,.55))
    return _only_camera(mesh('haze',[(-1,0,-1),(1,0,-1),(1,0,1),(-1,0,1)],[(0,1,2,3)],_air('haze',color,0.,f),parent,loc=loc,scale=(size[0],1,size[1])))
def smoothstep(m,x,a,b): t=m('MINIMUM',m('MAXIMUM',m('DIVIDE',m('SUBTRACT',x,a),b-a),0.),1.); return m('MULTIPLY',m('MULTIPLY',t,t),m('SUBTRACT',3.,m('MULTIPLY',t,2.)))
def beam(parent,color):
    """the visible cone of a spotlight: it starts at the origin as wide as the lens of the torch (see `cone`) and is 1 wide at z=-1; scale it (r,r,length). Brighter near the lamp and through its middle, as in real haze"""
    def f(T,m):
        n,l=T.nodes,T.links; g=n.new('ShaderNodeNewGeometry'); w=n.new('ShaderNodeLayerWeight'); w.inputs[0].default_value=.5; c=n.new('ShaderNodeTexCoord'); s=n.new('ShaderNodeSeparateXYZ'); l.new(c.outputs['Object'],s.inputs[0]); z=m('ABSOLUTE',s.outputs[2]); a=m('POWER',m('SUBTRACT',1.,w.outputs[1]),2.1); q=n.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value=2.3; q.inputs['Detail'].default_value=2; l.new(g.outputs['Position'],q.inputs['Vector']); return m('MULTIPLY',m('MULTIPLY',m('MULTIPLY',a,1.25),m('SUBTRACT',1.,g.outputs['Backfacing'])),m('MULTIPLY',m('MULTIPLY',m('DIVIDE',.35,m('MAXIMUM',z,.50)),m('SUBTRACT',1.,smoothstep(m,z,.93,.995))),m('MULTIPLY_ADD',q.outputs[0],1.,.5)))
    return _only_camera(mesh('beam',_cone(.1),grid(len(CONE),48,close=True),_air('beam',color,0.,f),parent))
CONE=(0,.03,.06,.1,.15,.2,.3,.4,.5,.75,.995)
def _cone(lens): a=np.arange(48)*2*np.pi/48; return np.concatenate([np.stack([np.cos(a)*r,np.sin(a)*r,np.full(48,-z)],1) for z in CONE for r in [(z**3+lens**3)**(1/3)]])
def cone(o,lens):
    """how wide the beam is where it leaves the torch, as a share of its width at the end"""
    if abs(o.get('lens',-1)-lens)>1e-3: o['lens']=float(lens); o.data.vertices.foreach_set('co',_cone(lens).astype(np.float32).ravel()); o.data.update()
def _bars_of_shadow(L,angle,gap,width):
    """turn a spot lamp into a projector of stripes, as if it shone through the bars of the clothes rack"""
    L.use_nodes=True; T=L.node_tree; n,l=T.nodes,T.links; m=_ops(T)[0]; e=next(x for x in n if x.type=='EMISSION'); c=n.new('ShaderNodeTexCoord'); s=n.new('ShaderNodeSeparateXYZ'); l.new(c.outputs['Normal'],s.inputs[0]); z=m('ABSOLUTE',s.outputs[2]); u,v=m('DIVIDE',s.outputs[0],z),m('DIVIDE',s.outputs[1],z); a=math.radians(angle); w=m('ADD',m('MULTIPLY',u,math.cos(a)),m('MULTIPLY',v,math.sin(a))); g=m('FRACT',m('DIVIDE',m('ADD',w,10.),gap)); d=m('ABSOLUTE',m('SUBTRACT',g,.5)); q=m('DIVIDE',m('SUBTRACT',d,width/2),.045); l.new(m('MINIMUM',m('MAXIMUM',q,0.),1.),e.inputs['Strength'])

def _reach(L,k,a,b):
    """a lamp k times as strong as it says whose light fades out between a and b metres (it lights the judge, not the floor far below him)"""
    L.use_nodes=True; T=L.node_tree; n,l=T.nodes,T.links; m=_ops(T)[0]; e=next(x for x in n if x.type=='EMISSION'); r=n.new('ShaderNodeLightPath'); l.new(m('MULTIPLY',m('SUBTRACT',1.,smoothstep(m,r.outputs['Ray Length'],a,b)),k),e.inputs['Strength'])
def only(o,things):
    """this lamp lights only these objects (and everything that hangs on them)"""
    c=bpy.data.collections.new(o.name+'_on'); [c.objects.link(x) for x in _family(things)]; o.light_linking.receiver_collection=c
def through(o,things):
    """the light of this lamp passes through these objects"""
    c=bpy.data.collections.new(o.name+'_thr'); [c.objects.link(x) for x in _family(things)]; [setattr(q.light_linking,'link_state','EXCLUDE') for q in c.collection_objects]; o.light_linking.blocker_collection=c
def _family(things): L=[]; [L.append(x) or L.extend(_family(x.children)) for x in things]; return [x for x in dict.fromkeys(L) if x.type!='EMPTY' and x.type!='LIGHT']

# ================= the whole court =================
class Court:
    """The set with its lamps. Parts (for hide/show): floor room front left right back roof rack chairs tower table crate gallery torch.
    Joints: .root, .pile (goes up and down with grow), .seat (where the judge sits, on the quilts), .desk (middle of the table top), .crate, .torch
    Places for actors: .places (name -> x,y,z,turn in degrees). Lights: noir climb stripes tent night morning; each has a strength and they add up."""
    LIFT=1.60      # how much higher the tower stands when grow(1)
    NAVE=(.45,1.75)      # how much wider and higher the tent is then
    def __init__(s,parent=None,loc=(0,0,0),fluff=1.):
        s.root=joint(parent,loc,name='court'); s.part={}; s.w=dict(noir=0.,tent=0.,night=0.,morning=0.,stripes=0.,glow=0.); s._off=set(); s._g=0.; s._t=None; s._open=(0.,0.); s.L={}; R=s.root; bar=mat('wood',PINE,scale=2.)
        s.part['floor']=[floor(R)]; s.part['room']=[room(R)]
        s.tent=Tent(R); D=s.tent.D; o=s.tent.o; d=kept('curtain',_curtain,src=(_drape,_hang,_double)); n,m=d['P'].shape[:2]; s.drape=mesh('drape',d['P'].reshape(-1,3),grid(n,m),fabric('#56546c',None,'wool',sheen=.5),R,loc=(0,FAR-1.555*1.6,0),scale=(1.32,1.6,3.),uv=d['C'].reshape(-1,2)*[1.32,3])
        s.part.update(front=[o['frontL'],o['frontR']],left=[o['wallL']],right=[o['wallR']],back=[o['back']],roof=[o['roofL'],o['roofR']])
        s.rack=joint(R,name='rack'); s.part['rack']=[s.rack]; [rod(k,a,b,r,bar,s.rack) for k,(a,b,r) in bars().items()]
        for y,w in ((Y0+.012,'front'),(Y1-.012,'back')):
            for sx in (-1,1): s.part[w]+=[rod('gable',(sx*.012,y,RZ-.004),(sx*EAVE,y,EZ-.004),.0080,bar,s.rack),rod('post',(sx*(EAVE-.004),y,-.004),(sx*(EAVE-.004),y,EZ+.010),.0105,bar,s.rack)]
        r=rng('pegs'); s.pegs=[]
        for x,y,z,k in D['pegs']:      # each clothes-peg bites the bar from inside the tent
            k=int(k); a=r.normal(0,7,3); sx=1 if x>0 else -1; q=dict([(0,((0,48,0),'left')),(1,((0,-48,0),'right')),(2,((0,-20,0),'roof')),(3,((52,0,0),'back')),(4,((-52,0,0),'front')),(5,((0,-sx*80,(1 if y<0 else -1)*sx*38),'left' if x<0 else 'right'))])[k]; p=pin(s.tent.j,(x,y,z-.002),[i+j for i,j in zip(q[0],a)]); s.part[q[1]].append(p); s.pegs.append(p)
        s.chairs=[chair(R,(-.765,.62,0),0),chair(R,(.765,.62,0),180)]; s.part['chairs']=s.chairs[:]; string=mat('wool','#d9ccb0',scale=24.)
        for sx in (-1,1):
            for y in (.475,.765): t=np.linspace(0,4.2*2*np.pi,90); s.part['rack'].append(thread('string',np.stack([sx*.977+.026*np.cos(t),y+np.linspace(-.011,.011,90),.921+.040*np.sin(t)],1),.0014,string,s.rack))
        s.pile=joint(R,name='pile'); s.tower,s.quilts=tower(s.pile,fluff); s.part['tower']=[s.tower]; s.more=[]
        for c in (1,2):      # two more heaps wait under the floor
            for q in [x for x in s.tower.children if x.name!='core']:
                j=link(bpy.data.objects.new(q.name+'_u',q.data),s.pile,(0,0,-TOP*c),scale=(-1 if c==1 else 1,1,1)); s.more.append(j)
                for h in q.children: s.more.append(link(bpy.data.objects.new(h.name+'_u',h.data),j))
        s.part['tower']+=s.more; [setattr(m,'hide_render',True) for m in s.more]
        s.table=table(s.pile,(0,.880,TOP-.0035)); s.part['table']=[s.table]; s.desk=joint(s.table,(0,0,.220),name='desk'); s.seat=joint(s.pile,(0,1.10,TOP-.004),name='seat')
        s.crate=crate(R,(.52,.22,0),-9.); s.part['crate']=[s.crate]; s.part['gallery']=g=[joint(R,name='gallery')]; G=g[0]
        shoebox(G,(-.845,-.245,0),4,'#7f8c80','#93a093'); shoebox(G,(-.850,-.585,0),86,'#a58e7c','#b7a28e',(.170,.26,.100)); [book(G,(-.655+dx,-.250+dy,z),a,k,sz) for dx,dy,z,a,k,sz in ((0,0,0,3,0,(.19,.235)),(.006,.004,.013,-4,1,(.18,.225)),(-.004,-.002,.026,7,2,(.17,.21)))]
        shoebox(G,(.850,-.215,0),-3,'#8d7c86','#a08f98'); shoebox(G,(.858,-.560,0),-88,'#8f8a72','#a39e86',(.165,.27,.096)); [book(G,(.660+dx,-.200+dy,z),180+a,k,sz) for dx,dy,z,a,k,sz in ((0,0,0,-3,3,(.19,.23)),(-.004,.003,.013,5,4,(.18,.22)))]
        temple(G,(-.600,-.555,0),24); block(G,(.655,-.415,0),17,'#c99f97'); block(G,(.612,-.440,0),-12,'#93a388'); block(G,(.636,-.428,.044),33,'#dccbab'); block(G,(-.560,.520,0),12,'#8d7ba0'); block(G,(.605,.015,0),40,'#c08a6e')
        s.hook=joint(R,(0,0,0),name='hook'); s.torch=joint(s.hook,(.10,-.150,1.478),name='torch'); aim(s.torch,(0,0,0)); c=plastic('#6d7a70',.55); s.part['torch']=[s.torch]
        lathe('body',[(-.140,.0225),(-.136,.0245),(-.108,.0245),(-.086,.0155),(-.080,.0145),(-.012,.0145),(-.006,.0135),(0,.009)],c,s.torch); lathe('rib',[(-.070,.0150),(-.068,.0158),(-.030,.0158),(-.028,.0150)],plastic('#4d564f',.6),s.torch,seg=30,flutes=15,span=(-.07,-.028),depth=.12); s.lens=ball('lens',(.0215,.0215,.003),glow('#ffe2b0',14.,'lens'),s.torch,(0,0,-.1405),seg=24); pin(s.torch,(0,0,.004),(180,0,0)); _only_camera(s.lens); s.part['torch'].append(pin(s.hook,(.10,-.150,1.500),(0,14,80)))
        s.places=dict(accused=(0,0,0,0),witness=(.52,.22,.18,-40),prosecutor=(-.45,.15,0,50),judge=(0,1.10,TOP,0),left1=(-.655,-.25,.039,60),left2=(-.845,-.245,.112,65),left3=(-.850,-.585,.100,75),right1=(.66,-.20,.026,-60),right2=(.85,-.215,.112,-65),right3=(.858,-.56,.096,-75),bench=(0,.90,TOP+.2165,0))
        front=s.part['front'][:2]; s._real={k:[x for o in s.part[k] if o not in front for x in (o,*o.children_recursive)] for k in ('back','roof','rack','left','right','front','room')}; s._dream=dict(back=s.drape)
        for k,x in (('left',-1),('right',1)): o=s._dream[k]=link(bpy.data.objects.new('drape_'+k,s.drape.data),R,(x*(FAR+.05),.35,0),scale=(1.32,1.6,3.)); o.rotation_euler.z=-x*math.pi/2; o.location=(x*(FAR+.05-1.555*1.6),.35,0)
        for k,o in s._dream.items(): s.part[k].append(o)
        [bpy.app.handlers.render_pre.remove(h) for h in list(bpy.app.handlers.render_pre) if getattr(h,'court',0)]; h=lambda *a:s._follow(); h.court=1; bpy.app.handlers.render_pre.append(h); s._lamps(); s.slit(0,0); s.grow(0.); s.noir(1.)
    # ----- parts -----
    def _all(s,names,f):
        def go(o): f(o); [go(c) for c in o.children]
        for k in (names or s.part): [go(o) for o in s.part[k]]
        return s
    def hide(s,*names,solid=False):
        """make parts invisible for the camera; they still stop and reflect light. solid=True takes them away completely"""
        if solid: s._off|=set(names)
        def f(o):
            if solid: o.hide_render=True
            o.visible_camera=False
        return s._all(names,f)
    def show(s,*names):
        """bring parts back (without names: everything)"""
        def f(o): o.hide_render=False; o.visible_camera=True
        s._off-=set(names or s.part); s._all(names,f); return s.grow(s._g)
    def slit(s,floor=0.,top=0.):
        """open the two blankets at the front: width of the gap in metres at the floor and at the top (0..1.2)"""
        s._open=(floor,top)
        for k,sd in (('L',-1),('R',1)):
            P=s.tent.D['front'+k+'_P'].astype(float); C=s.tent.D['front'+k+'_C']; h=np.clip(P[...,2]/1.60,0,1); w=(floor*(1-h)+top*h)/2; x=np.abs(P[...,0]); u=np.clip(x/EAVE,0,1); go=(w*(1+.13*waves(('edge',k),3,.35,.8,1)(P[...,2:3]))+.006*waves(('edg2',k),4,.18,.5,1)(P[...,2:3])*smooth(0,.03,w))*(1-u)**1.25; q=1-np.clip(w/EAVE*1.0,0,.92); P[...,0]+=sd*go; m=P[...,1].mean(1,keepdims=True)*0+(Y0-.012); P[...,1]=m+(P[...,1]-m)*(1+.9*(1/np.sqrt(q)-1)*(1-u)); V,_,_=hemmed(P,C); me=s.tent.o['front'+k].data; me.vertices.foreach_set('co',V.astype(np.float32).ravel()); me.update()
        return s
    def grow(s,k):
        """how the accused sees it: 0 = the real heap of quilts (0.80 high), 1 = a tower (2.40 high): two more heaps rise through the floor, tent and chairs stretch with it.
        From 0.4 on roof, walls and bars of the tent and the living room are gone; curtains without end hang around the court (only the two blankets at the front with their slit stay), so nobody sees yet what this place really is"""
        s._g=k; s.pile.location.z=s.LIFT*k; s.tent.j.scale=s.rack.scale=(1+s.NAVE[0]*k,1,1+s.NAVE[1]*k); [setattr(c.scale,'z',1+.7*k) for c in s.chairs]
        far=k>.4
        for m in s.more: m.hide_render='tower' in s._off or k<=.001
        for n,L in s._real.items(): [setattr(o,'hide_render',far or n in s._off) for o in L]
        for n,o in s._dream.items(): o.hide_render=not far or n in s._off
        s._place(); return s
    def open_crate(s,on=True): """the witness box with its open side up (the witness stands in it) or down (stands on it)"""; turn(s.crate,x=180 if on else 0); return s
    # ----- light -----
    def _lamps(s):
        R=s.root; l=s.L
        def add(k,g,*a,**q): o=lamp(*a,parent=R,**q); o.visible_camera=False; l[k]=[o,o.data.energy,g]; return o
        add('spot','noir','SPOT',(0,0,1),power=59.,color='#fff1dc',size=.012,angle=14,blend=.10); add('spill','noir','SPOT',(0,0,1),power=1.6,color='#f6ead8',size=.05,angle=50,blend=1.); s.beam=beam(R,'#fff0da')
        for k in ('halo','fill'): add(k,'noir','AREA',(0,0,1),power=1.,color=dict(fill='#d9d5da',halo='#9fb4e6')[k],size=dict(halo=.30,fill=.5)[k])
        for k in ('rimL','rimR','rimT'): q=add(k,'noir','SPOT',(0,0,1),power=1.,color='#b3c6f4',size=.04,angle=40,blend=.7).data; _reach(q,30.,1.05,1.45)
        add('rake','noir','SPOT',(0,0,1),power=1.,color='#b4c3ea',size=.03,angle=60,blend=1.); add('rake2','noir','SPOT',(0,0,1),power=1.,color='#a5b5e0',size=.10,angle=60,blend=1.); add('foot','noir','AREA',(0,.16,.05),(0,.70,.20),power=.85,color='#e6d3bd',size=.16)
        s.haze=haze(R,(0,1.33,1.3),(1.,.8),'#6f8fd0')
        add('stripes','stripes','SPOT',(-.74,-.66,1.00),(.02,.72,.42),power=95.,color='#c3d2ff',size=.004,angle=58,blend=.25); _bars_of_shadow(l['stripes'][0].data,62.,.066,.46)
        add('lantern','tent','POINT',(.06,-.10,1.28),power=26.,color='#ffd3a0',size=.075); add('soft','tent','AREA',(-.36,-.50,.90),(.05,.55,.42),power=29.,color='#ffe0bd',size=.36); add('back','tent','AREA',(.42,1.16,1.12),(0,.25,.45),power=9.,color='#ffcf9c',size=.30); l['soft'][0].data.spread=math.radians(105); l['back'][0].data.spread=math.radians(95); add('room','tent','AREA',(0,-2.6,2.0),(0,0,.5),power=16.,color='#ffd0a0',size=1.2)
        add('torch','night','SPOT',(.10,-.15,1.33),(0,0,0),power=46.,color='#eef2ff',size=.02,angle=78,blend=.75); add('torch2','night','POINT',(.09,-.13,1.30),power=4.2,color='#dfe6ff',size=.05); only(add('glow','glow','POINT',(.05,-.05,1.02),power=60.,color='#dbe6ff',size=.12),s.tent.o.values()); [only(l[k][0],[s.tower]+s.more) for k in ('foot','rake','rake2')]; only(add('cols','noir','AREA',(0,-.30,.80),(0,.62,.40),power=2.6,color='#aebfe6',size=.22),s.chairs); only(add('veil','noir','AREA',(0,1.4,3.),(0,FAR,3.),power=1.,color='#93aae2',size=.40),[s.drape]); [through(l[k][0],[s.tent.j,s.rack]) for k in l if l[k][2]=='noir']; add('moon','night','AREA',(-1.9,-2.6,2.3),(0,-.3,.5),power=7.,color='#8ea6ee',size=1.)
        add('sun','morning','SUN',(0,0,3),(SUN[0],SUN[1],3+SUN[2]),power=13.,color='#fff0d9',size=.7); add('ray','morning','SPOT',(-.27,-.58,1.06),(.02,.90,1.17),power=80.,color='#fff0d9',size=.010,angle=26,blend=.12); add('sky','morning','AREA',(.25,-.52,.66),(0,.8,.55),power=10.,color='#c3d4f7',size=.6); add('sky2','morning','AREA',(.35,.35,1.28),(0,.3,0),power=1.8,color='#cfdcfa',size=.5)
    def _spot(s,a,b,r):
        """light plate of radius r at b, lamp at a (None: high in the front of the tent)"""
        a=a or s._lamp()
        for k,f in (('spot',1.),('spill',3.1)): o,e,_=s.L[k]; o.location=a; aim(o,b); d=(Vector(b)-Vector(a)).length; o.data.spot_size=2*math.atan(r*f/d); s.L[k][1]=(74. if k=='spot' else 1.9)*d*d
        s.beam.location=a; s.beam.rotation_euler=o.rotation_euler; s.beam.scale=(r,r,d); cone(s.beam,min(.6,s.lensr/r)); return s
    def _lamp(s): """usual place of the spotlight: high in the front, right of the middle, above the blankets (they let it through)"""; g=s._g; return (.42+.85*g,-1.20-.15*g,2.45+1.75*g)
    def _place(s):
        """put the noir lamps where the height of the tower needs them"""
        g=s._g; h=TOP+s.LIFT*g; z=1+g; s.hook.location.z=1.497*s.NAVE[1]*g; aim(s.torch,(0,0,-1.497*s.NAVE[1]*g)); put=lambda k,a,b,e,sz=None:(setattr(s.L[k][0],'location',a),aim(s.L[k][0],b),s.L[k].__setitem__(1,e))
        q=.60+.52*g; e=s.rim*(1+1.2*g); put('rimL',(-.24-.20*g,1.33,h+q),(-.13,.99,h+.40+.12*g),5*e); put('rimR',(.24+.20*g,1.33,h+q),(.13,.99,h+.40+.12*g),5*e); put('rimT',(0,1.36,h+q+.12+.12*g),(0,1.02,h+.50+.12*g),3.7*e); put('halo',(0,1.27,h+.02),(0,1.50,h+.60+.3*g),9*(1+1.5*g)); put('rake',(-.82,.24,h*.74+.22),(.16,.74,h*.70),22*(1+g)*s.stone); put('rake2',(.44,.02,1.20*z),(0,.72,h*.80),2.4*z*z*s.stone); put('fill',(-.42,-1.5,.55),(0,0,.22),.35); put('cols',(0,-.30,.80*z),(0,.62,.40*z),1.1*z*z)
        s.L['veil'][1]=15.*g
        s.haze.location=(0,1.33,h+.45+.10*g); s.haze.scale=(1.0+.45*g,1,.75+.45*g); t=s._t
        if t is None: s._spot(*s._aimed)
        else: s.climb(t,*s._climb)
        s._update()
    _aimed=(None,(0,0,0),.19); _climb=(None,None,.19)
    lensr=.021      # radius of the lens of the torch in metres: there the visible beam begins
    def _follow(s,*_):
        """what a good gaffer does before every picture: the light on the far curtain lies right behind the judge's head as the camera sees it, and the lamps behind the judge go out when the camera itself stands behind him or at the tower"""
        try: o=s.L['veil'][0]; c=bpy.context.scene.camera
        except ReferenceError: return
        a=s.root.matrix_world.inverted()@(c.matrix_world.translation if c else Vector((0,-2,.15))); b=Vector((0,1.06,s.pile.location.z+TOP+.72)); k=(FAR-a.y)/max(.4,b.y-a.y) if a.y<b.y-.3 else 1.; q=a+(b-a)*k if k>1 else b
        o.location=(max(-1.2,min(1.2,q.x)),FAR-.74,max(b.z-.3,min(7.,q.z))); aim(o,(o.location.x,FAR,o.location.z)); s._behind=1-float(smooth(.35,.85,a.y))
        for k in ('rimL','rimR','rimT','halo'): o,e,g=s.L[k]; p=e*s.w[g]*s._behind; o.data.energy=p; o.hide_render=p<1e-4
    def _update(s):
        """strength of all lamps, sky, haze, beam and prints from the weights"""
        w=s.w
        for o,e,g in s.L.values(): p=e*w[g]; o.data.energy=p; o.hide_render=p<1e-4
        W=dict(noir=('#1b2748',.030),tent=('#6a4630',.16),night=('#1e2a4c',.10),morning=('#b9c8e8',.80),stripes=('#1b2748',.0)); c=sum(np.array(lin(a))*k*w[g] for g,(a,k) in W.items()); b=bpy.context.scene.world.node_tree.nodes['Background']; b.inputs[0].default_value=(*[float(x) for x in c],1); b.inputs[1].default_value=1.
        M=dict(noir=0.,tent=.70,night=.75,morning=1.); set_mood(sum(M[k]*w[k] for k in M)/max(sum(w[k] for k in M),1e-6))
        s.lens.data.materials[0].node_tree.nodes['Emission'].inputs[1].default_value=6*w['noir']+4*w['tent']+14*w['night']+.05
        for o,k in ((s.beam,.036*s.air[0]),(s.haze,.26*s.air[1])): v=k*w['noir']; o.data.materials[0].node_tree.nodes['k'].outputs[0].default_value=v; o.hide_render=v<1e-5
        s._follow(); return s
    air=(1.,1.); rim=1.; stone=1.; _behind=1.
    def noir(s,k=1.,spot_to=None,spot_size=None,spot_from=None,beam=None,haze=None,rim=None,stone=None):
        """hard warm plate of light on the accused, cold rim behind the judge, black around. k: strength; spot_to: point that is lit (default the origin); spot_size: radius of the plate in metres (0.19);
        spot_from: the lamp (default high in the front of the tent); beam, haze: how strongly the light is seen in the air (1 = normal, 0 = clear air);
        rim: strength of the cold lamps behind the judge (0 when the camera sits in the judge's place); stone: strength of the raking light on the front of the tower"""
        s.rim=s.rim if rim is None else rim; s.stone=s.stone if stone is None else stone
        s._aimed=(tuple(spot_from) if spot_from is not None else None,tuple(spot_to) if spot_to is not None else (0,0,0),spot_size or .19); s._t=None; s.air=(s.air[0] if beam is None else beam,s.air[1] if haze is None else haze); s.w['noir']=k; s._place(); return s
    def climb(s,t,face=None,hand=None,size=.19):
        """0..1: the plate of light leaves the accused, crosses the floor, climbs the tower quilt by quilt and stops on the judge's face. face: the point where it ends (default the seat, 0.33 above the quilts);
        hand: where the lamp is, if the judge holds it: a point, or two points it moves between (start, end). Default: high in the front, sinking to a place opposite the face; size: radius of the plate"""
        s._t=t=float(min(1,max(0,t))); g=s._g; h=TOP+s.LIFT*g; F=np.array(face if face is not None else (0,1.02,h+.37),float); n=len(QUILTS)*(1+2*(g>.4)); Z=np.cumsum([q['T'] for q in QUILTS]*(1+2*(g>.4))); Z=Z*h/Z[-1]; K=[(0,0,0),(0,.36,0),(0,.66,.05)]+[(0,.655,(Z[i]+(Z[i-1] if i else 0))/2) for i in range(1,n)]+[(0,.70,h+.16),tuple(F)]
        L=np.array([0,1.1,2.0]+list(2.0+.72*np.arange(1,n))+[2.0+.72*(n-1)+1.1,2.0+.72*(n-1)+2.4]); x=t*L[-1]; i=int(np.clip(np.searchsorted(L,x,side='right')-1,0,len(L)-2)); u=(x-L[i])/(L[i+1]-L[i]); u=u*u*(3-2*u); p=np.array(K[i])*(1-u)+np.array(K[i+1])*u; e=smooth(.25,.95,t); A,B=(s._lamp(),(.16,-.62,h+.62)) if hand is None else (hand if hasattr(hand[0],'__len__') else (hand,hand)); a=np.array(A,float)*(1-e)+np.array(B,float)*e; s._climb=(face,hand,size); s._spot(tuple(a),tuple(p),size+.05*math.sin(math.pi*min(1,t*1.15))-.02*e); return s._update()
    def stripes(s,on=1.): """hard diagonal bars of shadow and light over the tower, as if a lamp shone through the clothes rack. on: strength 0..1"""; s.w['stripes']=float(on); return s._update()
    def tent(s,k=1.): """the lamp opens: warm soft light, everything can be read. k: strength"""; s.w['tent']=float(k); return s._update()
    def night(s,k=1.,glow=0.): """the torch alone lights the tent. k: strength; glow: the blankets shine like a lantern (for pictures from outside)"""; s.w['night']=float(k); s.w['glow']=float(glow); return s._update()
    def morning(s,k=1.): """white sun through the opening and the blankets, bluish shade; the prints are fresh. k: strength"""; s.w['morning']=float(k); return s._update()
    def light(s,**k):
        """set several lights at once and all others to 0, e.g. light(noir=.3,tent=.7)"""
        for a in s.w: s.w[a]=float(k.get(a,0.))
        return s._update()
def court(parent=None,loc=(0,0,0),fluff=1.):
    """build the court. fluff: share of the fibres on the quilts (1 = all)"""
    return Court(parent,loc,fluff)
