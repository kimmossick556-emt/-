"""parents_body.py - the bodies of father and mother: felt dolls in real cloth, and feet() for pictures in which only feet are seen.
    F=father(father_head); F.root.location=(0,.2,0); F.crawl(0.,look=(0,-.9,1.)); F.foot_up(1.)      M=mother(mother_head); M.kneel(raise_='R')      S=feet('child'); S.wiggle(.3)
In act(t) always begin with a whole pose (rest_pose, crawl, kneel, lie), then change it: foot_up, school, reach, grasp, look, pose, hand. Points are given as seen from the root; F.here(p) turns a point of the stage into one.
The clothes are sewn from flat pattern pieces and fall by gravity: a small model of threads and weight (numba) lays them on the
body again for every pose, so the folds at elbows, knees and waist are true folds. All that belongs to a cloth (fuzz, yarn,
seams, buttons) rides on it. This happens by itself before every picture; P.settle() does it at once. A new pose costs about half a second of
computing per person, then it is on disk (build/parents); turning the head, walking and turning round cost nothing."""
from toys import *
import felt, hashlib
import scipy.sparse as sp
from scipy.spatial import cKDTree
from numba import njit

# ================= the model of threads and weight =================
@njit(cache=True,error_model='numpy')
def _fall(x,x0,pin,I,L,kt,kc,sh,msk,off,mu,g,floor,steps,damp,lc,ln,lg,s0,total,amp):
    """x: points (n,3), moved in place. x0: where the skeleton alone would carry them, pin: how strongly each point is tied to that.
    I,L,kt,kc: threads (pairs of points), their length, resistance to pulling and to pushing. sh: body shapes in this pose
    (ax ay az bx by bz ra rb bit), msk: which of them a point feels, off: distance it keeps. mu: friction, g: weight per step, floor: plane.
    lc,ln,lg: point, normal and distance of another cloth under this one (lg<=0: none). s0,total: steps already done and planned, amp: 1 = heavy at first, so that it falls quickly, 0 = light all the time, so that it only gives way"""
    n=len(x); p=x.copy(); m=len(I); K=len(sh); D=np.empty((K,3)); inv=np.empty(K); dr=np.empty(K); on=np.zeros((n,K),np.int32); cn=np.zeros(n,np.int32)
    for j in range(K):
        for c in range(3): D[j,c]=sh[j,3+c]-sh[j,c]
        inv[j]=1/(D[j,0]*D[j,0]+D[j,1]*D[j,1]+D[j,2]*D[j,2]+1e-12); dr[j]=sh[j,7]-sh[j,6]; b=int(sh[j,8])
        for i in range(n):
            if (msk[i]>>b)&1: on[i,cn[i]]=j; cn[i]+=1
    for s in range(steps):
        w=max(0.,1-(s+s0)/total)**2*amp; w=w+(1-w)*.05      # at the end it is always light, so that the threads get their length back
        for i in range(n):
            for c in range(3): v=(x[i,c]-p[i,c])*damp; p[i,c]=x[i,c]; x[i,c]+=v+g[c]*w
        for q in range(2*m):      # there and back: this keeps the model calm
            e=q if q<m else 2*m-1-q; a=I[e,0]; b=I[e,1]; ax=x[a,0]; ay=x[a,1]; az=x[a,2]; bx=x[b,0]; by=x[b,1]; bz=x[b,2]; dx=ax-bx; dy=ay-by; dz=az-bz; d=(dx*dx+dy*dy+dz*dz)**.5+1e-9; k=kt[e] if d>L[e] else kc[e]; r=.5*k*(d-L[e])/d
            dx*=r; dy*=r; dz*=r; x[a,0]=ax-dx; x[a,1]=ay-dy; x[a,2]=az-dz; x[b,0]=bx+dx; x[b,1]=by+dy; x[b,2]=bz+dz
        for i in range(n):
            X=x[i,0]; Y=x[i,1]; Z=x[i,2]; f=pin[i]
            if f>0: X+=(x0[i,0]-X)*f; Y+=(x0[i,1]-Y)*f; Z+=(x0[i,2]-Z)*f
            hit=False; nx=ny=nz=0.
            for u in range(cn[i]):
                j=on[i,u]; qx=X-sh[j,0]; qy=Y-sh[j,1]; qz=Z-sh[j,2]; t=min(1.,max(0.,(qx*D[j,0]+qy*D[j,1]+qz*D[j,2])*inv[j])); qx-=t*D[j,0]; qy-=t*D[j,1]; qz-=t*D[j,2]; r=sh[j,6]+dr[j]*t+off[i]; d=qx*qx+qy*qy+qz*qz
                if d<r*r: d=d**.5+1e-9; r=(r-d)/d; X+=qx*r; Y+=qy*r; Z+=qz*r; hit=True; nx,ny,nz=qx/d,qy/d,qz/d
            if hit: dx,dy,dz=X-p[i,0],Y-p[i,1],Z-p[i,2]; d=dx*nx+dy*ny+dz*nz; X-=mu*(dx-d*nx); Y-=mu*(dy-d*ny); Z-=mu*(dz-d*nz)      # friction: cloth that lies on the body does not glide away
            if lg[i]>0:
                h=(X-lc[i,0])*ln[i,0]+(Y-lc[i,1])*ln[i,1]+(Z-lc[i,2])*ln[i,2]-lg[i]
                if h<0: X-=h*ln[i,0]; Y-=h*ln[i,1]; Z-=h*ln[i,2]
            h=X*floor[0]+Y*floor[1]+Z*floor[2]-floor[3]-off[i]*.6
            if h<0: dx,dy,dz=X-p[i,0],Y-p[i,1],Z-p[i,2]; d=dx*floor[0]+dy*floor[1]+dz*floor[2]; X-=h*floor[0]+.6*(dx-d*floor[0]); Y-=h*floor[1]+.6*(dy-d*floor[1]); Z-=h*floor[2]+.6*(dz-d*floor[2])
            x[i,0]=X; x[i,1]=Y; x[i,2]=Z
    r=0.
    for i in range(n):
        for c in range(3): r+=(x[i,c]-p[i,c])**2
    return (r/max(1,n))**.5

@njit(cache=True,error_model='numpy')
def _carry(W,T,x):
    """points x moved by the matrices T (joints,3,4) with the weights W (points,joints)"""
    n,J=W.shape; o=np.zeros((n,3))
    for i in range(n):
        for j in range(J):
            w=W[i,j]
            if w!=0.:
                for a in range(3): o[i,a]+=w*(T[j,a,0]*x[i,0]+T[j,a,1]*x[i,1]+T[j,a,2]*x[i,2]+T[j,a,3])
    return o

@njit(cache=True,error_model='numpy')
def _out(x,sh,msk,off):
    """points that lie inside the body shapes come out to the distance off (the visible surface is finer than the threads: between two threads a knee could look through)"""
    for i in range(len(x)):
        for j in range(len(sh)):
            if not (msk[i]>>int(sh[j,8]))&1: continue
            bx,by,bz=sh[j,3]-sh[j,0],sh[j,4]-sh[j,1],sh[j,5]-sh[j,2]; qx,qy,qz=x[i,0]-sh[j,0],x[i,1]-sh[j,1],x[i,2]-sh[j,2]; t=min(1.,max(0.,(qx*bx+qy*by+qz*bz)/(bx*bx+by*by+bz*bz+1e-12))); qx-=t*bx; qy-=t*by; qz-=t*bz; d=(qx*qx+qy*qy+qz*qz)**.5+1e-9; r=sh[j,6]+(sh[j,7]-sh[j,6])*t+off[i]
            if d<r: r=(r-d)/d; x[i,0]+=qx*r; x[i,1]+=qy*r; x[i,2]+=qz*r

# ================= little helpers =================
def _unit(v): return v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
def _step(x,a=0.,b=1.): x=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return x*x*(3-2*x)
def _bits(*b): return sum(1<<i for i in b)
def _keep(name,key,make):
    """results that take long to make are kept in the build folder. key: arrays or numbers they depend on, make(): dict of arrays"""
    h=0
    for a in key: h=zlib.crc32(np.ascontiguousarray(np.asarray(a)).tobytes() if not isinstance(a,str) else a.encode(),h)
    d=CACHE+'/parents'; os.makedirs(d,exist_ok=True); f=f'{d}/{name}_{h:08x}.npz'
    if not os.path.exists(f): r=make(); np.savez(f+f'.{os.getpid()}.npz',**r); os.replace(f+f'.{os.getpid()}.npz',f)
    with np.load(f) as z: return {k:z[k] for k in z.files}
def _mark(*a):
    """fingerprint of arrays, numbers and words: exact, nothing is rounded"""
    h=hashlib.sha1()
    for q in a: h.update(q.encode() if isinstance(q,str) else np.ascontiguousarray(np.asarray(q)).tobytes())
    return h.hexdigest()[:20]
def _once(mark,make,most=6000):
    """the cloth of one pose, from the build folder if it has ever been there: shoot.py looks at every pose several times (quick, sheet, lo, hi). The oldest files go when there are too many"""
    d=CACHE+'/parents/poses'; f=f'{d}/{mark}.npy'
    try: return np.load(f).astype(float)
    except (OSError,ValueError,EOFError): pass
    if not _once.__dict__.get('swept'):
        os.makedirs(d,exist_ok=True); _once.swept=True; q=[e for e in os.scandir(d) if e.name.endswith('.npy')]
        if len(q)>most:
            for e in sorted(q,key=lambda e:e.stat().st_mtime)[:len(q)-most*2//3]:
                try: os.remove(e.path)
                except OSError: pass
    x=np.float32(make()); t=f'{f[:-4]}.{os.getpid()}.tmp'
    with open(t,'wb') as o: np.save(o,x)
    os.replace(t,f); return x.astype(float)
def _refine(F,n):
    """one Catmull-Clark step of a quad mesh as a sparse matrix S (fine points = S @ points) and the fine faces; fine face 4f+k belongs to corner k of face f"""
    F=np.asarray(F); nf=len(F); a=F.ravel(); b=np.roll(F,-1,1).ravel(); f=np.repeat(np.arange(nf),4); key=np.minimum(a,b).astype(np.int64)*n+np.maximum(a,b); u,e=np.unique(key,return_inverse=True); ne=len(u); A,B=u//n,u%n; edge=np.bincount(e,minlength=ne)==1
    R,C,W=[],[],[]; add=lambda r,q,w:(R.append(np.asarray(r)),C.append(np.asarray(q)),W.append(np.broadcast_to(np.asarray(w,float),np.shape(r))))
    add(n+ne+f,a,.25); w=np.where(edge,.5,.25); add(n+np.arange(ne),A,w); add(n+np.arange(ne),B,w); i=~edge[e]      # new points in the faces and on the edges
    for k in range(4): add(n+e[i],F[f[i],k],.0625)
    val=np.bincount(a,minlength=n).astype(float); bd=np.zeros(n,bool); bd[A[edge]]=bd[B[edge]]=True; v=val[a]; i=~bd[a]
    for k in range(4): add(a[i],F[f[i],k],.25/v[i]**2)      # old points: (F+2R+(n-3)P)/n, on an edge (1,6,1)/8
    i=~bd[A]; add(A[i],A[i],1/val[A[i]]**2); add(A[i],B[i],1/val[A[i]]**2); i=~bd[B]; add(B[i],B[i],1/val[B[i]]**2); add(B[i],A[i],1/val[B[i]]**2)
    i=np.flatnonzero(~bd&(val>0)); add(i,i,(val[i]-3)/val[i]); i=np.flatnonzero(bd); add(i,i,.75); add(A[edge],B[edge],.125); add(B[edge],A[edge],.125); i=np.flatnonzero(val==0); add(i,i,1.)
    S=sp.csr_matrix((np.concatenate(W),(np.concatenate(R),np.concatenate(C))),shape=(n+ne+nf,n)); e=e.reshape(nf,4)+n; c=np.arange(nf)+n+ne
    return S,np.stack([np.stack([F[:,k],e[:,k],c,e[:,(k+3)%4]],1) for k in range(4)],1).reshape(-1,4)
def _threads(F,Q,n,kt,kc,kd,kb,uneven=0.,seed=1):
    """warp, weft, diagonals and stiffness against folding as pairs of points with a length. Q: flat pattern coordinates of the face corners"""
    nf=len(F); a=F.ravel(); b=np.roll(F,-1,1).ravel(); L=np.linalg.norm(Q-np.roll(Q,-1,1),axis=2).ravel(); key=np.minimum(a,b).astype(np.int64)*n+np.maximum(a,b); u,e=np.unique(key,return_inverse=True); c=np.bincount(e); l=np.bincount(e,L)/c; I=[np.stack([u//n,u%n],1)]; LL=[l]; KT=[np.full(len(u),kt)]; KC=[np.full(len(u),kc)]
    for i,j in ((0,2),(1,3)): I.append(F[:,[i,j]]); LL.append(np.linalg.norm(Q[:,i]-Q[:,j],axis=1)); KT.append(np.full(nf,kd)); KC.append(np.full(nf,kd*.6))
    val=np.bincount(np.concatenate([u//n,u%n]),minlength=n); bd=np.zeros(n,bool); q=c==1; bd[u[q]//n]=bd[u[q]%n]=True; o=np.lexsort((np.arange(len(e)),e)); two=e[o][1:]==e[o][:-1]; g,h=o[np.r_[two,False]],o[np.r_[False,two]]      # half edges g,h: the same edge in two faces
    for x,y in ((g,h),(h,g)):
        f,k=x//4,x%4; f2,m=y//4,y%4; A=F[f,k]; d=F[f,(k+3)%4]; z=F[f2,(m+2)%4]; ok=(F[f2,(m+1)%4]==A)&((val[A]==4)&~bd[A]|(val[A]==3)&bd[A])&(d!=z); r=(l[e[f*4+(k+3)%4]]+l[e[f2*4+(m+1)%4]])[ok]; I.append(np.stack([np.minimum(d,z),np.maximum(d,z)],1)[ok]); LL.append(r); KT.append(np.zeros(len(r))); KC.append(np.full(len(r),kb))
    I,LL,KT,KC=(np.concatenate(q) for q in (I,LL,KT,KC)); _,i=np.unique(I[:,0]*n+I[:,1]+(KT==0)*n*n,return_index=True); i.sort(); return I[i].astype(np.int32),LL[i],KT[i],KC[i]
_PLY={1:(0,1.),2:(.5,.62),3:(.56,.54)}      # threads twisted together: distance from the middle and thickness, in radii of the yarn
def _ply(C,n,N,r,ply=3,turn=6.5):
    """the single threads of twisted yarn. C: middle lines one after the other with n[i] points each, N: any direction beside the line"""
    n=np.asarray(n); e=np.r_[0,np.cumsum(n)]; own=np.repeat(np.arange(len(n)),n); a,b=e[:-1],e[1:]-1; T=np.gradient(C,axis=0); T[a]=C[a+1]-C[a]; T[b]=C[b]-C[b-1]; T=_unit(T); d=np.linalg.norm(np.diff(C,axis=0,prepend=C[:1]),axis=1); d[a]=0; l=np.cumsum(d); l=l-l[a][own]; X=_unit(N-T*(N*T).sum(1)[:,None]); Y=np.cross(T,X); w=l/(r*turn)*2*np.pi+own*2.4
    return np.concatenate([C+(X*np.cos(w+2*np.pi*k/ply)[:,None]+Y*np.sin(w+2*np.pi*k/ply)[:,None])*r*_PLY[ply][0] for k in range(ply)])
class Sew:
    """pieces of cloth as grids of points. u,v: flat pattern in metres; p: how much a piece is gathered along u"""
    def __init__(s): s.X=[]; s.n=0; s.F=[]; s.U=[]; s.Q=[]; s.patch={}; s.stay=[]
    def points(s,P): P=np.asarray(P,float); sh=P.shape[:-1]; s.X.append(P.reshape(-1,3)); i=s.n+np.arange(np.prod(sh)).reshape(sh); s.n+=i.size; return i
    def grid(s,name,ids,u,v,flip=False,p=1.,pv=None,shaped=0.):
        """ids: rows x columns of points. pv: pattern lengths along v if they differ from v (a piece with more cloth in one place). shaped: take the lengths from the points themselves, this much longer or shorter (knitted in shape, not cut)"""
        ids=np.asarray(ids); R,C=ids.shape; u,v,p,pv=(np.broadcast_to(np.asarray(a,float),(R,C)) for a in (u,v,p,v if pv is None else pv)); f0=sum(len(f) for f in s.F)
        c=[(slice(0,R-1),slice(0,C-1)),(slice(0,R-1),slice(1,C)),(slice(1,R),slice(1,C)),(slice(1,R),slice(0,C-1))]; c=c[::-1] if flip else c
        s.F.append(np.stack([ids[a].ravel() for a in c],1)); s.U.append(np.stack([np.stack([u[a].ravel(),v[a].ravel()],1) for a in c],1)); s.Q.append(np.stack([np.stack([(u*p)[a].ravel(),pv[a].ravel()],1) for a in c],1)); s.patch[name]=dict(f0=f0,R=R,C=C,u=np.array(u),v=np.array(v),flip=flip,ids=ids)
        if shaped: q=np.vstack(s.X)[s.F[-1]]; m=q.mean(1,keepdims=True); a=_unit(q[:,1]+q[:,2]-q[:,0]-q[:,3]); n=_unit(np.cross(q[:,2]-q[:,0],q[:,3]-q[:,1])); b=np.cross(n,a); s.Q[-1]=np.stack([((q-m)*a[:,None]).sum(2),((q-m)*b[:,None]).sum(2)],2)*shaped
    def stays(s,ids,k,L,stiff=.3):
        """rows of a tube that are k apart may not come closer than L: folds stay open instead of falling into each other"""
        ids=np.asarray(ids); a,b=ids[:-k].ravel(),ids[k:].ravel(); s.stay.append((np.stack([a,b],1),np.broadcast_to(np.asarray(L,float).reshape(-1,1) if np.ndim(L) else L,ids[k:].shape).ravel(),np.full(len(a),stiff)))
    def done(s): return np.vstack(s.X),np.vstack(s.F),np.vstack(s.U),np.vstack(s.Q)

# ================= soft things: a skin of points carried by joints, and what rides on it =================
class Ride:
    """things that sit on a soft surface c. f: fine face under each of n anchors, st: place inside it (0..1), P: points (n,k,3) that go with the anchor, as they are in the pattern pose; or h: height above the surface"""
    def __init__(s,c,f,st,P=None,h=None):
        s.i=c.f[f]; a,b=np.asarray(st,float).T; s.w=np.stack([(1-a)*(1-b),a*(1-b),a*b,(1-a)*b],1); s.d=np.stack([b-1,1-b,b,-b],1); s.h=h
        if P is not None: O,T,B,N=s.frame(c); D=P-O[:,None]; s.o=np.stack([np.einsum('nkj,nj->nk',D,A) for A in (T,B,N)],2)
    def frame(s,c): Q=c.V[s.i]; O=np.einsum('nk,nkj->nj',s.w,Q); T=np.einsum('nk,nkj->nj',s.d,Q); N=_unit(np.einsum('nk,nkj->nj',s.w,c.N[s.i])); T=_unit(T-N*(T*N).sum(1)[:,None]); return O,T,np.cross(N,T),N
    def at(s,c):
        O,T,B,N=s.frame(c)
        if s.h is not None: return O+N*s.h[:,None]
        o=s.o; return O[:,None]+o[:,:,:1]*T[:,None]+o[:,:,1:2]*B[:,None]+o[:,:,2:]*N[:,None]
class Soft:
    """X: points in the pattern pose, F: quads (a triangle repeats its last corner), U: flat coordinates of the face corners, W: {joint: weight}, bind: angles of the pattern pose"""
    def __init__(s,P,name,X,F,U,W,bind={},fine=True):
        s.P=P; s.name=name; n=len(X); s.J=[k for k in W if np.max(W[k])>0]; w=np.stack([np.broadcast_to(np.asarray(W[k],float),(n,)) for k in s.J],1); s.W=w/w.sum(1,keepdims=True); s.bind=bind; M=P.fk(bind); s.inv=np.stack([np.linalg.inv(M[k]) for k in s.J]); s.X=np.asarray(X,float); s.x=s.X; s.rider=[]; s.patch={}; s.down=np.array([0,0,-1.]); s.ground=np.array([0,0,1.,-1e3]); F=np.asarray(F)
        if fine:
            s.S,s.f=_refine(F,n); c=U; m1=lambda a,b:(c[:,a]+c[:,b])/2; mid=c.mean(1); s.u=np.stack([np.stack([c[:,k],m1(k,(k+1)%4),mid,m1(k,(k+3)%4)],1) for k in range(4)],1).reshape(-1,4,2)
        else: s.S,s.f,s.u=None,F,U
        m=s.S.shape[0] if fine else n; s.inc=sp.csr_matrix((np.ones(s.f.size),(s.f.ravel(),np.repeat(np.arange(len(s.f)),4))),shape=(m,len(s.f))); s.fine(); P.soft.append(s)
    def fine(s):
        s.V=s.S@s.x if s.S is not None else s.x; a,b,c,d=(s.V[s.f[:,k]] for k in range(4)); s.Nf=np.cross(c-a,d-b); s.N=_unit(s.inc@s.Nf)
    def carried(s,M,x=None,inv=None):
        """where the skeleton alone brings the points"""
        x=s.X if x is None else x; T=np.stack([M[k] for k in s.J])@(s.inv if inv is None else inv); return _carry(np.ascontiguousarray(s.W),np.ascontiguousarray(T[:,:3]),np.ascontiguousarray(x))
    def follow(s,M,B,down,fl): s.x=s.carried(M); s.fine(); s.redress()
    def redress(s):
        for r in s.rider: r(s)
    # ---- what one sees
    def skin(s,material,thick=.004,name=None,hide=()):
        """the visible surface and a rolled edge at every opening. hide: pieces that are not drawn"""
        F=s.f; n=len(s.V); a=F.ravel(); b=np.roll(F,-1,1).ravel(); ok=a!=b; key=np.where(ok,np.minimum(a,b).astype(np.int64)*n+np.maximum(a,b),-1-np.arange(len(a))); _,k,c=np.unique(key,return_index=True,return_counts=True); h=k[(c==1)&ok[k]]; uv=s.u.reshape(-1,2); keep=np.ones(len(F),bool); G=[]; Ug=[]; s.rim=np.zeros(0,int); s.th=thick
        if len(h):
            A,B=a[h],b[h]; v=np.unique(np.r_[A,B]); s.rim=v; pos=np.full(n,-1); m=len(v); pos[v]=np.arange(m); s.rin=sp.csr_matrix((np.ones(2*len(h)),(np.r_[pos[A],pos[B]],np.r_[h//4,h//4])),shape=(m,len(F))); s.rs=np.asarray(s.rin.sum(1)); r=lambda k,q:pos[q]+n+m*(k-1) if k else q; G=[np.stack([r(k+1,A),r(k,A),r(k,B),r(k+1,B)],1) for k in range(3)]; ua,ub=uv[h],uv[(h//4)*4+(h%4+1)%4]; Ug=[np.stack([ua,ua,ub,ub],1)]*3
        for q in hide: p=s.patch[q]; keep[p['f0']*4:(p['f0']+(p['R']-1)*(p['C']-1))*4]=False
        F_=np.vstack([F[keep]]+G); U=np.vstack([s.u[keep]]+Ug); t=F_[:,3]==F_[:,2]; s.o=mesh(name or s.name,s.points(),(F_[~t],F_[t][:,:3]),material,s.P.root); q=s.o.data.uv_layers.new(name='UVMap'); q.data.foreach_set('uv',np.vstack([U[~t].reshape(-1,2),U[t][:,:3].reshape(-1,2)]).astype(np.float32).ravel()); s.rider.append(s.redraw); return s.o
    def points(s):
        v=s.rim
        if not len(v): return s.V
        o=s.V[v]-(s.rin@s.V[s.f].mean(1))/s.rs; n=s.N[v]; o=_unit(o-n*(o*n).sum(1)[:,None]); t=s.th; return np.vstack([s.V,s.V[v]+o*t*.45-n*t*.35,s.V[v]+o*t*.25-n*t*.95,s.V[v]-o*t*3.-n*t*1.05])
    def redraw(s,c): s.o.data.vertices.foreach_set('co',s.points().astype(np.float32).ravel()); s.o.data['alive']=1; s.o.data.update()
    # ---- finding places
    def near(s,P):
        """the places that are closest to points P: fine face and position inside it"""
        if not hasattr(s,'tree') or s.tree[0] is not s.V: s.tree=(s.V,cKDTree(s.V[s.f].mean(1)))
        P=np.asarray(P,float); _,k=s.tree[1].query(P,k=6); best=np.full(len(P),1e9); f=np.zeros(len(P),int); st=np.zeros((len(P),2)); at=lambda q,x,y:q[:,0]*(1-x)*(1-y)+q[:,1]*x*(1-y)+q[:,2]*x*y+q[:,3]*(1-x)*y
        for j in range(6):
            q=s.V[s.f[k[:,j]]]; a=np.full((len(P),2),.5)
            for _ in range(4):      # Newton steps on the bent little square
                x,y=a[:,:1],a[:,1:]; X=(q[:,1]-q[:,0])*(1-y)+(q[:,2]-q[:,3])*y; Y=(q[:,3]-q[:,0])*(1-x)+(q[:,2]-q[:,1])*x; D=P-at(q,x,y); A,B,C=(X*X).sum(1),(X*Y).sum(1),(Y*Y).sum(1); g,h=(D*X).sum(1),(D*Y).sum(1); d=A*C-B*B+1e-18; a=np.clip(a+np.stack([(g*C-h*B)/d,(h*A-g*B)/d],1),0,1)
            d=np.linalg.norm(P-at(q,a[:,:1],a[:,1:]),axis=1); m=d<best; best[m]=d[m]; f[m]=k[m,j]; st[m]=a[m]
        return f,st
    def on_pattern(s,piece,u,v):
        """places given by the flat coordinates (metres) of one piece. returns face, position, inside?"""
        p=s.patch[piece]; U,V_=p['u'],p['v']; R,C=p['R'],p['C']; u=np.asarray(u,float); v=np.asarray(v,float); i=np.full(len(u),(R-1)//2); up=V_[-1,0]>V_[0,0]
        for _ in range(3):      # rows and columns are nearly straight: go back and forth between them
            j=np.clip((U[i]<=u[:,None]).sum(1)-1,0,C-2); x=(u-U[i,j])/(U[i,j+1]-U[i,j]+1e-12); col=V_[:,j].T*(1-x)[:,None]+V_[:,j+1].T*x[:,None]; i=np.clip(((col<=v[:,None]) if up else (col>=v[:,None])).sum(1)-1,0,R-2)
        k=np.arange(len(u)); y=(v-col[k,i])/(col[k,i+1]-col[k,i]+(1e-12 if up else -1e-12)); return (*s.on_grid(piece,i+np.clip(y,0,1),j+np.clip(x,0,1)),(x>-.02)&(x<1.02)&(y>-.02)&(y<1.02))
    def on_grid(s,piece,i,j):
        """places given by row and column (broken numbers) of one piece. returns face, position"""
        p=s.patch[piece]; R,C=p['R'],p['C']; i,j=np.asarray(i,float),np.asarray(j,float); a=np.clip(np.floor(i).astype(int),0,R-2); b=np.clip(np.floor(j).astype(int),0,C-2); y,x=np.clip(i-a,0,1),np.clip(j-b,0,1); f=p['f0']+a*(C-1)+b; y=1-y if p['flip'] else y
        c=np.where(y<.5,np.where(x<.5,0,1),np.where(x<.5,3,2)); return f*4+c,np.stack([np.choose(c,[2*x,2*y,2-2*x,2-2*y]),np.choose(c,[2*y,2-2*x,2-2*y,2*x])],1)
    def pat(s,piece,u,v,h=0.):
        """points in the pattern pose above given pattern coordinates"""
        f,st,ok=s.on_pattern(piece,np.atleast_1d(u),np.atleast_1d(v)); return Ride(s,f,st,h=np.broadcast_to(np.asarray(h,float),(len(f),)).copy()).at(s)
    # ---- riders
    def fuzz(s,n,L,r,color,seed=0,spread=.6,curl=.9,lift=1.,flow=(0,0,0),pts=4,vary=.35,clump=0.,trans=.25,parts=None,keep=None,h=0.,name='fuzz'):
        """short fibres that ride on the surface (as felt.fluff). parts: only on these pattern pieces, keep: function(points)->bool in the pattern pose"""
        q=np.random.default_rng(seed); A=np.linalg.norm(s.Nf,axis=1)
        if parts is not None:
            k=np.zeros(len(A),bool)
            for a in parts: p=s.patch[a]; k[p['f0']*4:(p['f0']+(p['R']-1)*(p['C']-1))*4]=True
            A=A*k
        if keep is not None: A=A*keep(s.V[s.f].mean(1))
        f=q.choice(len(A),n,p=A/A.sum()); f.sort(); R=Ride(s,f,q.random((n,2))); O,T,B,N=R.frame(s); O=O+N*h; d=N*lift+q.normal(size=(n,3))*spread+np.asarray(flow(O) if callable(flow) else flow,float); d=_unit(d); b=q.normal(size=(n,3))*curl; b-=d*(b*d).sum(1)[:,None]*.6; l=L*q.uniform(.45,1.25,(n,1)); t=np.linspace(0,1,pts)[None,:,None]; P=O[:,None]-N[:,None]*L*.06+(d*l)[:,None]*t+(b*l)[:,None]*t*t*.55
        if clump>0: m=max(1,n//14); c=q.choice(n,m,replace=False); _,j=cKDTree(O[c]).query(O); G=P[c][j]; t=t**1.3*clump; P=P*(1-t)+(G+(O-O[c][j])[:,None]*.35)*t
        s.P.fibres+=n; return s.hairs(Ride(s,f,np.stack([R.w[:,1]+R.w[:,2],R.w[:,2]+R.w[:,3]],1),P),np.tile(np.linspace(r,r*.35,pts),n),pts,fibre(color,vary,trans),name,True)
    def hairs(s,R,rad,pts,material,name,nap=False):
        """curves that follow the ride R. pts: points per curve (one number, or one per curve). nap: soft fuzz, see _soft"""
        at=(lambda c:np.vstack([(q:=R.at(c).reshape(-1,3)),q[:2]])) if nap else (lambda c:R.at(c).reshape(-1,3)); P=at(s); k=[pts]*(len(P)//pts)+[2]*nap if np.isscalar(pts) else [int(q) for q in pts]; rad=np.r_[rad,rad[:2]] if nap else rad; h=bpy.data.hair_curves.new(s.name+'_'+name); h.add_curves(k); h.position_data.foreach_set('vector',P.astype(np.float32).ravel()); a=h.attributes.get('radius') or h.attributes.new('radius','FLOAT','POINT'); a.data.foreach_set('value',np.broadcast_to(np.asarray(rad,np.float32),(len(P),)).copy()); h.materials.append(material); o=link(bpy.data.objects.new(s.name+'_'+name,h),s.P.root)
        h['alive']=1
        def go(c): h.position_data.foreach_set('vector',at(c).astype(np.float32).ravel()); h.update_tag()
        s.rider.append(go); return o
    def yarn(s,runs,r,material,ply=3,turn=6.5,name='yarn',piece=None):
        """twisted yarn lying on the surface. runs: list of (faces, places, heights) along one length of yarn; with piece: (rows, columns, heights) in the grid of that piece. r: radius of the yarn, turn: length of one twist in radii"""
        if not runs: return
        if piece: runs=[(*s.on_grid(piece,i,j),h) for i,j,h in runs]
        n=[len(q[0]) for q in runs]; F,A=(np.concatenate([q[k] for q in runs]) for k in (0,1)); H=np.concatenate([np.broadcast_to(np.asarray(q[2],float),(len(q[0]),)) for q in runs]); P=_ply(Ride(s,F,A,h=H).at(s),n,Ride(s,F,A).frame(s)[3],r,ply,turn)
        return s.hairs(Ride(s,np.tile(F,ply),np.tile(A,(ply,1)),P[:,None]),r*_PLY[ply][1],n*ply,material,name)
    def hang(s,f,st,out,L,r,material,ply=3,turn=6.5,crimp=.0,wave=.0095,stiff=1.,k=40,seed=0,over=None,knot=0.,name='ends'):
        """loose ends and cords: fixed at places f,st of the surface, they first go in the direction out (seen from the surface: along it, across it, away from it) and then hang down in every pose.
        L: lengths, crimp, wave: how curly yarn is that was knitted once, stiff: how long it keeps its direction, over: a Soft on which it lies, knot: size of a knot at the end"""
        q=np.random.default_rng(seed); m=len(f); R=Ride(s,f,st); out=np.asarray(out,float); L=np.broadcast_to(np.asarray(L,float),(m,)); t=np.linspace(0,1,k); ph=q.uniform(0,6.28,(m,1)); wob=q.normal(0,.35,(m,3)); w=t*L[:,None]/wave*2*np.pi*(1+.25*np.sin(t*5+ph))+ph; am=crimp*np.minimum(1,t*4)*(.65+.35*np.sin(t*9+ph*2)); K=[]
        def points(c):
            O,T,B,N=R.frame(c); o=T*out[:,:1]+B*out[:,1:2]+N*out[:,2:]; g=(1-t)**2*stiff+.04; D=_unit(o[:,None]*g[None,:,None]+(c.down+wob*.35)[:,None]*(t*1.5+.02)[None,:,None]); P=O[:,None]+N[:,None]*r+np.cumsum(D,1)*(L/k)[:,None,None]; x=_unit(np.cross(D,[.31,.2,.93])); y=np.cross(D,x); P=P+x*(am*np.cos(w))[...,None]+y*(am*np.sin(w))[...,None]
            if over is not None:
                for _ in range(2): d,j=over.near_points(P.reshape(-1,3)); h=((P.reshape(-1,3)-over.V[j])*over.N[j]).sum(1); lie=1-_step(over.N[j]@c.down,.05,.45); P=P+(over.N[j]*((np.clip(r*1.6-h,0,.03)-np.clip(h-r*1.6,0,.06)*lie)*(d<.07))[:,None]).reshape(P.shape); P[:,1:-1]=(P[:,:-2]+2*P[:,1:-1]+P[:,2:])/4
            h=P@c.ground[:3]-c.ground[3]; return P+c.ground[:3]*np.clip(r-h,0,None)[...,None]
        def plies(c): P=points(c); s.tips=P[:,-1]; return _ply(P.reshape(-1,3),[k]*m,np.tile([.31,.2,.93],(m*k,1)),r,ply,turn)
        class Hang: at=staticmethod(plies)
        o=s.hairs(Hang,r*_PLY[ply][1],k,material,name)
        if knot:
            for i in range(m): n=ball(name+'_knot',(knot,knot,knot*1.25),mat('wool',mix('#8f8a80','#ffffff',.5),scale=30.,bump=.5),s.P.root,tuple(s.tips[i]),seg=16); K.append(n)
            def go(c):
                for i,n in enumerate(K): n.location=s.tips[i]
            s.rider.append(go)
        return o
    def stitches(s,piece,i,j,color,size=.0050,gap=.0030,r=.00065,h=.0010,wild=.25,seed=0,cross=0.,name='stitch'):
        """a row of hand stitches along a line i,j (rows and columns of one piece). size, gap: length of a stitch and distance to the next, wild: how uneven, cross: they lie across the line with this length (metres) instead of along it"""
        q=np.random.default_rng(seed); i,j=(np.asarray(a,float) for a in np.broadcast_arrays(i,j)); t=np.linspace(0,1,max(60,len(i)*6)); g=np.linspace(0,1,len(i)); i,j=np.interp(t,g,i),np.interp(t,g,j); C=s.patch[piece]['C']-1; w=lambda j:np.mod(j,C) if s.ring(piece) else np.clip(j,0,C-1e-3); f,st=s.on_grid(piece,i,w(j)); X=Ride(s,f,st,h=0*i).at(s); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X,axis=0),axis=1))]; out=[]; x=size*.3
        while x<l[-1]-size*.8:
            z=size*q.uniform(1-wild,1+wild); u=np.linspace(0,1,6)
            if cross: m=np.interp(x,l,t); a,b=np.interp(m,t,i),np.interp(m,t,j); k=np.interp([m-.01,m+.01],t,l); di,dj=np.gradient(i,l),np.gradient(j,l); ci,cj=s.across(piece,a,b); lean=q.normal(0,wild*.5); e=(u-.5)*cross*q.uniform(1-wild,1+wild); out.append((a+e*ci+(u-.5)*lean*size*np.interp(m,t,di),w(b+e*cj+(u-.5)*lean*size*np.interp(m,t,dj)),h*(.35+np.sin(np.pi*u)))); x+=gap*q.uniform(1-wild,1+wild)
            else: v=np.interp(x+u*z,l,t); o=q.normal(0,wild*.0012,2); ci,cj=s.across(piece,np.interp(v[0],t,i),np.interp(v[0],t,j)); e=o[0]+(o[1]-o[0])*u; out.append((np.interp(v,t,i)+e*ci,w(np.interp(v,t,j)+e*cj),h*(.25+np.sin(np.pi*u)))); x+=z+gap*q.uniform(1-wild,1+wild)
        for k,(a,b,c) in enumerate(out): out[k]=(np.clip(a,0,s.patch[piece]['R']-1.001),b,c)
        if s.ring(piece): out=[(a,b,c) for a,b,c in out if np.ptp(b)<C/2]
        return s.yarn(out,r,fibre(color,.25,.1),ply=2,turn=7.,name=name,piece=piece)
    def ring(s,piece): i=s.patch[piece]['ids']; return bool((i[:,0]==i[:,-1]).all())
    def across(s,piece,i,j,along=None):
        """rows and columns per metre straight up the piece (a line round the body is crossed by this)"""
        p=s.patch[piece]; a,b=int(np.clip(i,0,p['R']-2)),int(np.clip(j,0,p['C']-2)); return (1/max(1e-4,np.linalg.norm(s.x[p['ids'][a+1,b]]-s.x[p['ids'][a,b]])),0.) if along is None else (0.,1/max(1e-4,np.linalg.norm(s.x[p['ids'][a,b+1]]-s.x[p['ids'][a,b]])))
    def ribs(s,piece,n,r,color,h=.0004,rows=None,name='rib'):
        """n cords side by side up and down a piece: ribbing"""
        p=s.patch[piece]; a,b=rows or (0,p['R']-1.001); t=np.linspace(a,b,max(4,int(b-a)*2+2)); return s.yarn([(t,np.full(len(t),x),h) for x in (np.arange(n)+.5)/n*(p['C']-1)],r,fibre(color,.12,.12),ply=1,name=name,piece=piece)
    def applique(s,piece,i,j,a,b,turn_,material,color,thread_,h=.0032,n=16,seed=0,fuzz=500,sq=4.):
        """a mended spot: a piece of cloth sewn on with large stitches. i,j: its middle (row, column), a,b: half width and half height in metres, turn_: degrees, sq: 2 = oval ... 8 = square"""
        q=np.random.default_rng(seed); t=np.linspace(-1,1,n); x,y=np.meshgrid(t,t); f=(np.abs(x)**sq+np.abs(y)**sq)**(1/sq); g=np.maximum(np.abs(x),np.abs(y))/np.maximum(f,1e-9); x,y=x*g,y*g; r=np.maximum(np.abs(t)[None],np.abs(t)[:,None]); w=math.radians(turn_); ci=s.across(piece,i,j)[0]; cj=s.across(piece,i,j,1)[1]; rough=1+.05*np.sin(np.arctan2(y,x)*3+seed)+.03*np.sin(np.arctan2(y,x)*7+2*seed)
        def at(x,y): X,Y=x*a,y*b; return i+(X*math.sin(w)+Y*math.cos(w))*ci,j+(X*math.cos(w)-Y*math.sin(w))*cj
        I,J=at(x*rough,y*rough); H=h*np.clip((1-r)*7,0,1)**.4-.0006; F_,S_=s.on_grid(piece,I.ravel(),J.ravel()); R=Ride(s,F_,S_,h=H.ravel()); k=np.arange(n*n).reshape(n,n); V=R.at(s); c=n//2*n+n//2; k=k if np.cross(V[c+1]-V[c-1],V[c+n]-V[c-n])@R.frame(s)[3][c]>0 else k[::-1]; o=mesh(s.name+'_mend',V,np.stack([k[:-1,:-1],k[:-1,1:],k[1:,1:],k[1:,:-1]],-1).reshape(-1,4),material,s.P.root,uv=np.c_[x.ravel()*a,y.ravel()*b])
        o.data['alive']=1
        def go(c): o.data.vertices.foreach_set('co',R.at(c).astype(np.float32).ravel()); o.data.update()
        s.rider.append(go); m=int(4*(a+b)/.0098); th=(np.arange(m)+q.uniform(-.18,.18,m))/m*2*np.pi; Y=[]
        for v in th:
            e=(np.abs(np.cos(v))**sq+np.abs(np.sin(v))**sq)**(-1/sq); u=np.linspace(0,1,6); k_=q.uniform(.68,.84); z=(k_+(1+.0035/min(a,b)*q.uniform(.6,1.3)-k_)*u)*e; v_=v+q.normal(0,.03)*(u-.5); ii,jj=at(z*np.cos(v_),z*np.sin(v_)); Y.append((ii,jj,np.where(z<e,h+.0004,.0004)+.0008*np.sin(np.pi*u)))
        s.yarn(Y,.00085,fibre(thread_,.2,.1),ply=2,name='mendstitch',piece=piece)
        if fuzz: xx,yy=q.uniform(-1,1,(2,fuzz*2)); ok=(np.abs(xx)**sq+np.abs(yy)**sq)<.95; ii,jj=at(xx[ok],yy[ok]); f,st=s.on_grid(piece,ii,jj); R2=Ride(s,f,st); O,T,B,N=R2.frame(s); d=_unit(N*.7+q.normal(size=O.shape)*.8); t=np.linspace(0,1,4)[None,:,None]; s.hairs(Ride(s,f,st,O[:,None]+N[:,None]*h*.9+d[:,None]*t*.004+q.normal(size=O.shape)[:,None]*t*t*.0022),np.tile(np.linspace(.00017,.00006,4),len(O)),4,fibre(color,.35,.2),'mendfuzz'); s.P.fibres+=len(O)
        return o
    def near_points(s,P):
        if getattr(s,'vt',(None,))[0] is not s.V: s.vt=(s.V,cKDTree(s.V))
        return s.vt[1].query(P)
    def wear(s,V,F,material,name='seam',stiff=False):
        """any mesh (V,F) made in the pattern pose that shall ride on the surface. stiff: as one piece (a button), otherwise it bends with it (a seam)"""
        V=np.asarray(V,float)
        if stiff: f,st=s.near(V.mean(0)[None]); R=Ride(s,f,st,V[None])
        else: f,st=s.near(V); R=Ride(s,f,st,V[:,None])
        o=mesh(s.name+'_'+name,V,F,material,s.P.root); o.data['alive']=1
        def go(c): o.data.vertices.foreach_set('co',R.at(c).reshape(-1,3).astype(np.float32).ravel()); o.data.update()
        s.rider.append(go); return o
class Felt(Soft):
    """stuffed felt that bends at the joints: keeps its thickness because it lies on the body shapes. msk: bits of these shapes"""
    def __init__(s,P,name,X,F,U,W,msk,bind={},fine=False): s.msk=msk; Soft.__init__(s,P,name,X,F,U,W,bind,fine)
    def follow(s,M,B,down,fl):
        x=s.carried(M); n=len(x); z=np.zeros(n); _fall(x,x.copy(),z,np.zeros((0,2),np.int32),z[:0],z[:0],z[:0],B,np.full(n,s.msk,np.int64),z,0.,np.zeros(3),np.array([0,0,1.,-1e3]),3,0.,x,x,z,0,3,1.); s.x=x; s.fine(); s.redress()
class Cloth(Soft):
    """a garment. sew: the pieces, msk: bits of the body shapes under it, off: distance to them, pin: 0..1 tied to the skeleton; kt,kc: threads pulled and pushed, kd: diagonals, kb: stiffness against folding; uneven: how irregular the cloth has become with wear; over: cloths that lie under this one, gap: distance to them"""
    def __init__(s,P,name,sew,W,msk,off,pin,bind,kt=1.,kc=.6,kd=.25,kb=.12,mu=.35,damp=.88,g=.0004,fit=700,uneven=.03,over=(),gap=.006):
        X,F,U,Q=sew.done(); n=len(X); s.msk=np.broadcast_to(np.asarray(msk,np.int64),(n,)).copy(); s.off=np.broadcast_to(np.asarray(off,float),(n,)).copy(); s.pin=np.broadcast_to(np.asarray(pin,float),(n,)).copy(); s.par=(mu,g,damp); s.over=over; s.gap=gap; s.seen=None
        I,L,a,b=_threads(F,Q,n,kt,kc,kd,kb)
        if uneven: r=np.random.default_rng(zlib.crc32(name.encode())); c=np.stack([np.sin((X@r.normal(size=(3,))*q)*1.+r.uniform(0,6.28)) for q in (18,27,41,60,33,52,75,95)],1)@r.normal(size=8)/2.8; L=L*(1+uneven*(c[I[:,0]]+c[I[:,1]])/2)
        for i,l,k in sew.stay: I=np.vstack([I,i.astype(np.int32)]); L=np.r_[L,l]; a=np.r_[a,0*k]; b=np.r_[b,k]
        s.I,s.L,s.kt,s.kc=np.ascontiguousarray(I),L,a,b; B=P.body(P.fk(bind)); up=np.array([0,0,1.,-1e3])
        s.look_under()
        def fit_():      # first fitting: it hangs on the body for a long time, the result is kept
            x=X+np.random.default_rng(3).normal(0,.0008,X.shape); r=s.fall(x,X.copy(),B,mu*.5,np.array([0,0,-g]),up,fit); print(f'fitted {P.name} {name}: {n} points, still moving {r*1000:.3f} mm',flush=True); return dict(x=x)
        x=_keep(f'{P.name}_{name}',(X,s.I,s.L,s.kt,s.kc,s.msk,s.off,s.pin,B,np.array(s.par),fit,gap,*[o.V for o in over]),fit_)['x']; Soft.__init__(s,P,name,x,F,U,W,bind); s.patch=sew.patch
    def fall(s,x,x0,B,mu,g,fl,steps,s0=0,total=None,amp=1.):
        n=len(x); lc,ln,lg=np.zeros((n,3)),np.zeros((n,3)),np.zeros(n); k=min(max(1,steps//12),60) if s.over else 1; q=steps//k; r=0
        for i in range(k):
            if s.over: d,j=s.under.query(x); lc[:]=s.uV[j]; ln[:]=s.uN[j]; h=((x-lc)*ln).sum(1); lg[:]=np.where((d<.04)&(d*d-h*h<1e-4),s.gap,0)      # only where the lower cloth really is
            r=_fall(x,x0,s.pin,s.I,s.L,s.kt,s.kc,B,s.msk,s.off,mu,g,fl,q,s.par[2],lc,ln,lg,s0+i*q,total or k*q,amp)
        return r
    def look_under(s):
        """the points of the cloths below"""
        if s.over: s.uV=np.vstack([o.V for o in s.over]); s.uN=np.vstack([o.N for o in s.over]); s.under=cKDTree(s.uV)
    def felt(s):
        """which of the body shapes this cloth can feel"""
        if not hasattr(s,'feels'): b=int(np.bitwise_or.reduce(s.msk)); s.feels=np.array([bool(b>>int(q[5])&1) for q in s.P.shapes])
        return s.feels
    def reach_(s):
        """the joints that matter for this cloth"""
        if not hasattr(s,'own'):
            s.own=set(s.J)
            for q in s.J:
                while s.P.up[q]: q=s.P.up[q]; s.own.add(q)
        return s.own
    def cares(s,J):
        """how much the angle of each joint in the list J matters for each point: 1 = the point hangs on it, .5 = it may touch it; neighbours have nearly the same numbers"""
        if getattr(s,'care',(0,))[0]!=J:
            P=s.P; n=len(s.X); below=lambda q,j:q==j or (P.up[q] is not None and below(P.up[q],j)); bits=lambda j:sum(1<<b for b in {int(q[5]) for q in P.shapes if q[0]==j})
            S=np.stack([sum([s.W[:,i] for i,q in enumerate(s.J) if below(q,j)],np.zeros(n)) if j in s.reach_() else .5*((s.msk&bits(j))!=0) for j in J],1); a,b=s.I.T; A=sp.csr_matrix((np.ones(2*len(a)),(np.r_[a,b],np.r_[b,a])),shape=(n,n)); A=sp.diags(1/np.maximum(1,np.asarray(A.sum(1)).ravel()))@A
            for _ in range(30): S=(S+A@S)/2
            s.care=(J,S)
        return s.care[1]
    def lay(s,A,down,fl,old=None):
        """into the base pose A: long and thorough, until it hangs still. It comes from the sewing pattern, or from another base pose old=(state, points), whose folds it then keeps as far as possible"""
        P=s.P; way=P.path(old[0] if old else P.pattern(s.bind),A); mu,g,_=s.par; x=(old[1] if old else s.X).copy(); m=way(0.); inv=np.stack([np.linalg.inv(m[q]) for q in s.J]); s.look_under(); n,b,a=10,4,40; air=fl if old else np.array([0,0,1.,-1e3]); amp=float(_step(P.turn(old[0],A,s.reach_()),12,60)) if old else 1.
        for i in range(n):      # the ground only counts at the end, because on the way there the legs may pass through it
            m=way((i+1)/n); last=i==n-1; x=s.carried(m,x,inv); inv=np.stack([np.linalg.inv(m[q]) for q in s.J])
            if last and not old: x=x+fl[:3]*np.clip(fl[3]+s.off*.6-x@fl[:3],0,None)[:,None]      # lift it gently above the ground before it starts to move, or it would be thrown up
            s.fall(x,s.carried(m),P.body(m),mu,down*g,fl if last else air,a+b if last else b,i*b,n*b+a,amp)
        s.moving=s.fall(x,s.carried(m),P.body(m),mu,down*g,fl,170,1,1,0.); s.x=x; s.seen=None; s.fine(P.body(m)); return x
    def follow(s,M,B,down,fl):
        """from the nearest base poses (P.mix) into the present one: a little change of the pose is a little change of the folds. Nothing happens if nothing has moved that this cloth can feel (only the head turns: the shirt stays as it is)"""
        P=s.P
        if not hasattr(s,'id'): s.id=_mark(s.X,s.I,s.L,s.kt,s.kc,s.msk,s.off,s.pin,s.W,np.array([*s.par,s.gap,LAID]))
        k=_mark(s.id,*[M[j] for j in sorted(s.reach_())],B[s.felt()],down,fl,P.steps,*[q for n,w in P.mix[s.name] for q in (n,w,P.laid[n][s.name],np.array([[*a,*v] for a,v in P.bases[n].values()]))],*[o.seen for o in s.over])
        if k==s.seen: return
        s.x=_once(k,lambda:s.hang_(M,B,down,fl)); s.seen=k; s.fine(B); s.redress()
    def hang_(s,M,B,down,fl):
        P=s.P; mu,g,_=s.par; s.look_under(); end=P.state(); k=10; a=P.steps//2; b=max(2,a//k); out=0.
        for name,share in P.mix[s.name]:
            A=P.bases[name]; way=P.path(A,end); amp=float(_step(P.turn(A,end,s.reach_()),12,60)); x=P.laid[name][s.name].copy(); m=way(0.); inv=np.stack([np.linalg.inv(m[q]) for q in s.J])
            for i in range(k): m=way((i+1)/k); x=s.carried(m,x,inv); inv=np.stack([np.linalg.inv(m[q]) for q in s.J]); s.fall(x,s.carried(m),P.body(m),mu,down*g,fl,a+b if i==k-1 else b,i*b,k*b+a,amp)
            out=out+share[:,None]*x
        if len(P.mix[s.name])>1: s.fall(out,s.carried(M),B,mu,down*g,fl,16,1,1,0.)
        return out
    def fine(s,B=None):
        Soft.fine(s)
        if B is None: return
        if not hasattr(s,'fm'): s.fm=np.zeros(len(s.V),np.int64); q=abs(s.S); [np.bitwise_or.at(s.fm,np.flatnonzero(q@((s.msk>>k)&1).astype(float)>1e-6),1<<k) for k in range(14)]; s.fo=(s.S@s.off)*.8
        _out(s.V,B,s.fm,s.fo); a,b,c,d=(s.V[s.f[:,k]] for k in range(4)); s.Nf=np.cross(c-a,d-b); s.N=_unit(s.inc@s.Nf)
def fabric(kind,color,**k):
    """a material of felt.mat whose pattern sticks to the cloth (flat coordinates in metres) instead of to space"""
    m=mat(kind,color,**k); q=('fabric',m.name,lin(color))
    if q not in felt._M:
        m=m.copy(); T=m.node_tree; T.links.new([n for n in T.nodes if n.type=='TEX_COORD'][0].outputs['UV'],[n for n in T.nodes if n.type=='MAPPING'][0].inputs[0])
        for n in T.nodes:
            if n.type=='TEX_IMAGE': n.projection='FLAT'
        felt._M[q]=m
    return felt._M[q]

# ================= a person: joints + soft things that follow them =================
_LIVE=[]; _BUSY=[]; LAID=3      # change the number if Cloth.lay changes: everything is laid out again
def _pre(*_):
    """runs before every picture and whenever the scene is brought up to date: whoever has moved is dressed again"""
    if _BUSY: return
    _BUSY.append(1)
    try:
        for p in list(_LIVE):
            try: p.settle()
            except ReferenceError: _LIVE.remove(p)
    finally: _BUSY.clear()
class Person(Puppet):
    """a Puppet that wears cloth.
    floor: height of the ground (world z) that cloth cannot pass, None = no ground. steps: how long the cloth falls for each picture.
    short: metres that an arm or leg was too short at the last reach(), grasp(), step(), e.g. short['armR'] (0 = it has arrived)"""
    def __init__(s,name,spec,parent=None,loc=(0,0,0),rot=(0,0,0)):
        Puppet.__init__(s,name,parent,loc,rot); s.spec=spec; s.up={'root':None}; s.soft=[]; s.shapes=[]; s.floor=0.; s.kinds={}; s._key=None; s.steps=80; s.fibres=0; s.sole={'L':0.,'R':0.}; s.short={}; s.bases={}; s.laid={}; s.kin=dict(up='crawl'); _LIVE.append(s)
        for h in (bpy.app.handlers.render_pre,bpy.app.handlers.depsgraph_update_post):
            if _pre not in h: h.append(_pre)
    def joint(s,k,parent='root',loc=(0,0,0),rot=(0,0,0)): s.up[k]=parent; return Puppet.joint(s,k,parent,loc,rot)
    def fk(s,bind=None):
        """matrices of all joints seen from the root. bind: dict of angles instead of the present pose"""
        M={'root':np.eye(4)}
        for k,p in s.up.items():
            if p is None: continue
            if bind is None: L=np.array(s.j[k].matrix_basis)
            else: L=np.eye(4); L[:3,:3]=sdf.euler_matrix(bind.get(k,(0,0,0))); L[:3,3]=s.rest[k][0]
            M[k]=M[p]@L
        return M
    # ---- where the clothes start from: a few base poses in which they have been laid out once and for all
    def state(s): return {k:(o.rotation_euler.to_quaternion(),Vector(o.location)) for k,o in s.j.items() if k!='root'}
    def pattern(s,bind): return {k:(Euler([math.radians(v) for v in bind.get(k,(0,0,0))]).to_quaternion(),Vector(s.rest[k][0])) for k in s.up if k!='root'}
    def path(s,A,B):
        """a function t -> matrices of all joints on the way from the state A (t=0) to the state B (t=1)"""
        def at(t):
            M={'root':np.eye(4)}
            for k,p in s.up.items():
                if p is not None: (a,u),(b,v)=A[k],B[k]; M[k]=M[p]@np.array(Matrix.LocRotScale(u.lerp(v,t),a.slerp(b,t),None))
            return M
        return at
    def angle(s,k,A,B):
        """how much joint k differs in two states, in degrees; for a joint on the root only its slope counts, not where it looks"""
        a,b=A[k][0],B[k][0]
        if s.up[k]=='root': d=Vector((0,0,-1)); return math.degrees((a.inverted()@d).angle(b.inverted()@d))
        w=math.degrees(a.rotation_difference(b).angle); return min(w,360-w)
    def turn(s,A,B,joints): return max([s.angle(k,A,B) for k in joints if k!='root'],default=0.)
    def nearest(s,B,cloth=None):
        """the base poses from which the clothes come into the state B, with their shares: one if it is near, two or three on the way between them. cloth: the shares are given for every point of this cloth and only the joints count that this point can feel: an arm goes up, and only its own sleeve takes notice; a shirt does not care about a raised foot"""
        J=[k for k in s.up if k!='root' and not k.startswith(('neck','hand','toe','grip'))]; T=s.bases; S=np.ones((1,len(J)))
        if cloth:
            own=cloth.reach_(); near_={q[0] for q,a in zip(s.shapes,cloth.felt()) if a}-own; J=[k for k in J if k in own or k in near_]; T={}; O=[k for k in J if k in own]
            for n,A in s.bases.items():      # poses that are the same for this cloth count once
                if not any(s.turn(A,Q,O)<5 and s.turn(A,Q,J)<45 for Q in T.values()): T[n]=A
            S=cloth.cares(J)
        E=np.array([[s.angle(k,A,B) for k in J] for A in T.values()]); E=E**2-np.maximum(0,E.min(0)-30)**2      # what no base pose explains (an arm that is far from all of them) must not decide between them
        D=np.sqrt(sum(E[:,j,None]*(.09 if k.startswith('foot') else 1.)*(S[None,:,j]**2+.06*S[:,j].max()**2) for j,k in enumerate(J)))+1.; W=np.maximum(0,_step(D.min(0)/D,.40,1.)**2-.35); W=W/W.sum(0); return [(n,w if cloth else float(w[0])) for n,w in sorted(zip(T,W),key=lambda q:q[0]) if w.max()>0]
    def lay(s,name):
        """the clothes in one base pose; made once, kept in the build folder"""
        if name not in s.laid:
            A=s.bases[name]; M=s.path(A,A)(0.); C=[o for o in s.soft if isinstance(o,Cloth)]; q=s.kin.get(name); old=(s.bases[q],s.lay(q)) if q else None; key=[np.array([LAID]),s.body(M)]+([old[1][o.name] for o in C] if q else [])+[a for o in C for a in (o.X,o.I,o.L,o.kt,o.kc,o.msk,o.off,o.pin,np.array([*o.par,o.gap]),o.W)]
            def make():
                print(f'{s.name}: the clothes are laid out for the pose {name} (only once)',flush=True); return {o.name:o.lay(A,np.array([0,0,-1.]),np.array([0,0,1.,0.]),old and (old[0],old[1][o.name])) for o in C}
            s.laid[name]=_keep(f'{s.name}_in_{name}',key,make)
        return s.laid[name]
    def keep(s,name):
        """call it in build() if a shot stays for a while in a pose that is far from the known ones: the present pose becomes one more starting point of the clothes, and everything near it is a calm variation of the same folds.
        Known from the beginning: stand, crawl, up (crawl with the foot raised), kneel, heels (sitting on the heels), lie, mother also school (kneeling, right hand raised). Takes about 3 s the first time, then it is on disk"""
        s.bases.pop(name,None); B=s.state(); D=s.nearest(B); s.kin[name]=max(D,key=lambda q:q[1])[0]; s.bases[name]=B; s.laid.pop(name,None); s._key=None; return s
    def _basis(s,**poses):
        for n,f in poses.items(): s.rest_pose(); f(); s.bases[n]=s.state()
        return s.rest_pose()
    def world(s):
        o=s.root; M=np.eye(4)
        while o is not None: M=np.array(o.matrix_parent_inverse@o.matrix_basis if o.parent else o.matrix_basis)@M; o=o.parent
        return M
    def shape(s,j,a,b,ra,rb,bit): s.shapes.append((j,np.array(a,float),np.array(b,float),ra,rb,bit))
    def body(s,M): return np.array([[*(M[j][:3,:3]@a+M[j][:3,3]),*(M[j][:3,:3]@b+M[j][:3,3]),ra,rb,bit] for j,a,b,ra,rb,bit in s.shapes])
    def settle(s,force=False):
        """let skin, clothes and all that rides on them follow the present pose (done by itself before every picture)"""
        if s.root.hide_render and not force: return s
        M=s.fk(); G=np.round(s.world(),6); k=round(float(np.linalg.norm(G[:3,0])),4); down=np.round(-G[2,:3]/k,5)+0.; fl=np.array([*(0.-down),((s.floor if s.floor is not None else -1e3)-G[2,3])/k]); key=_mark(*M.values(),fl)      # walking over the floor and turning round change nothing in the cloth
        if key==s._key and not force: return s
        s._key=key; B=s.body(M); E=s.state(); s.mix={o.name:s.nearest(E,o) for o in s.soft if isinstance(o,Cloth)}; [s.lay(n) for n in sorted({n for m in s.mix.values() for n,_ in m})]
        for o in s.soft: o.down=down; o.ground=fl; o.follow(M,B,down,fl)
        return s
    # ---- acting: all points are given as seen from the root (metres), angles in degrees
    def aim(s,k,R):
        """turn joint k so that its axes stand as the matrix R (seen from the root)"""
        p=s.fk()[s.up[k]]; s.j[k].rotation_euler=Matrix(p[:3,:3].T@np.asarray(R)).to_euler('XYZ'); return s
    def pose(s,at=None,**k):
        """angles of the joints in degrees; at: place of the hips joint in metres, seen from the root (standing: (0,0,.80), mother .763)"""
        if at is not None: s.j['hips'].location=at
        return Puppet.pose(s,**k)
    def now(s):
        """the whole present pose as a dict for pose(**...), also for poses() and pose_mix() of shoot.py: A=F.crawl().now(); B=F.kneel(y=.2).now(); F.pose(**poses(t,(0,A),(.5,B,'over'))). Kinds of hands are not in it"""
        o={}
        for k,j in s.j.items():
            if k=='root': continue
            a=[math.degrees(v) for v in j.rotation_euler]; w=lambda v:(v+180)%360-180; a,b=[w(v) for v in a],[w(a[0]+180),w(180-a[1]),w(a[2]+180)]; o[k]=tuple(min(a,b,key=lambda q:sum(abs(v) for v in q)))
        if 'hips' in s.j: o['at']=tuple(s.j['hips'].location)
        return o
    def angles(s): return {k:tuple(round(math.degrees(a),1) for a in o.rotation_euler) for k,o in s.j.items() if k!='root' and any(abs(a)>1e-4 for a in o.rotation_euler)}
    def _limb(s,a,b,to,la,lb,bow,sign):
        """two bones a,b of length la,lb so that the end of b comes to the point to. bow: direction in which the elbow or knee points"""
        S_=s.fk()[a][:3,3]; to=np.asarray(to,float); e=to-S_; d=np.linalg.norm(e); e=e/d; s.short[a]=round(max(0.,float(d)-la-lb),3); d=min(d,(la+lb)*.9995); d=max(d,abs(la-lb)+.02); c=(la*la+d*d-lb*lb)/(2*la*d); al=math.acos(np.clip(c,-1,1)); be=math.pi-math.acos(np.clip((la*la+lb*lb-d*d)/(2*la*lb),-1,1)); bow=np.asarray(bow,float); p=_unit(bow-e*(bow@e)); u=e*math.cos(al)+p*math.sin(al); y=_unit(p-u*(p@u))*sign; z=-u; s.aim(a,np.stack([np.cross(y,z),y,z],1)); s.j[b].rotation_euler=(-sign*be,0,0)
    def reach(s,side,to,bow=None,kind=None,yaw=0.,flat=None):
        """put the wrist of arm 'L' or 'R' on the point to (it stays there when you call this again after moving the body). bow: where the elbow points (default: back, a little out), kind: kind of hand,
        flat: palm on the ground (default for the kind 'floor', then to=(x,y) is enough), yaw: turn of the fingers, + = inward"""
        g=1 if side=='L' else -1; d=s.spec; flat=kind=='floor' if flat is None else flat
        if kind: s.hand(side,kind)
        if len(to)==2: to=(*to,.040*d['hand'])
        s._limb('arm'+side,'fore'+side,to,d['up'],d['fo'],bow or (g*.35,1.,.15),1)
        if flat: w=math.radians(-g*yaw); s.aim('hand'+side,[[math.cos(w),-math.sin(w),0],[math.sin(w),math.cos(w),0],[0,0,1]])
        return s
    def here(s,p):
        """a point of the stage as seen from the root of this person, for reach(), grasp() and look() when he has been moved or turned"""
        return tuple(float(v) for v in (np.linalg.inv(s.world())@np.array([*p,1.]))[:3])
    def grasp(s,side,to,fingers=(0,-1,0),thumb=(0,0,1),kind='pinch',bow=None):
        """the hand takes hold of the point to: arm, wrist and hand are turned so that the grip (see hand()) lies exactly there. fingers: where the fingers point, thumb: where the thumb side points, kind: 'pinch' or 'hold', bow: where the elbow points.
        Whatever is held may hang on P.j['gripL'] or P.j['gripR']"""
        g=1 if side=='L' else -1; d=s.spec; s.hand(side,kind); f=_unit(np.asarray(fingers,float)); t=np.asarray(thumb,float); t=_unit(t-f*(t@f)); n=np.cross(f,t)*g; R=np.stack([-g*n,-t,-f],1); s._limb('arm'+side,'fore'+side,np.asarray(to,float)-R@np.array(_grip(g,d,kind)),d['up'],d['fo'],bow or (g*.55,.8,-.25),1); return s.aim('hand'+side,R)
    def step(s,side,to,bow=None,yaw=0.,pitch=0.):
        """put the ankle of leg 'L' or 'R' on the point to; (x,y) = the foot stands on the ground. bow: where the knee points, yaw: toes outward, pitch: heel up"""
        g=1 if side=='L' else -1; d=s.spec; to=(*to,.0695*d['foot']+s.sole[side]) if len(to)==2 else to; s._limb('thigh'+side,'shin'+side,to,d['th'],d['sh'],bow or (g*.15,-1.,0),-1); s.aim('foot'+side,sdf.euler_matrix((pitch,0,g*yaw))); return s
    def sidestep(s,t,d=.10,up=.028,wide=None,yaw=4.):
        """standing: one small step to the side. t: 0..1, first the foot that is nearer, then the other one; d: how far (metres, + = to its own left), up: how high the feet are lifted, wide: distance of the feet from the middle. The root stays where it is"""
        q=s.spec; w=wide or q['tx']+.004; z=.0695*q['foot']; h=s.rest['hips'][0][2]+max(s.sole.values())-(.0105 if 'slipperL' in s.p else 0.); s.j['hips'].location=(d*(.45*_step(t,.10,.50)+.55*_step(t,.50,.95)),0,h-.008-.004*math.sin(math.pi*np.clip(t,0,1)))
        for k,a,b in (('L',0.,.46),('R',.52,1.)) if d>0 else (('R',0.,.46),('L',.52,1.)): g=1 if k=='L' else -1; u=np.clip((t-a)/(b-a),0,1); s.step(k,(g*w+d*_step(u,.1,.9),0.,z+s.sole[k]+up*math.sin(math.pi*u)),yaw=yaw,pitch=14*math.sin(math.pi*u)*(1-u))
        return s
    def knee(s,side,x,y,foot=80.,out=0.,lift=0.):
        """kneel: the knee of leg 'L' or 'R' goes to (x,y) under or before the hip, the shin lies behind it on the ground. foot: how far the foot is stretched, out: shin turned outward, lift: height of the knee above the ground"""
        g=1 if side=='L' else -1; d=s.spec; H=s.fk()['thigh'+side][:3,3]; k=np.array([x,y,0.])-H; k[2]=0; l=np.linalg.norm(k); l2=min(l,d['th']*.98); k=k/(l+1e-9)*l2; k[2]=-math.sqrt(d['th']**2-l2**2); K=H+k; z=-_unit(k); w=math.radians(-g*out); back=np.array([math.sin(-w),math.cos(w),0.]); drop=np.clip((K[2]-(.062*d['foot']+lift*.6))/d['sh'],-.5,.9); f=back*math.sqrt(1-drop**2)-np.array([0,0,drop]); y_=_unit(f-z*(f@z)); s.aim('thigh'+side,np.stack([np.cross(y_,z),y_,z],1)); c=np.clip(-(f@z),-1,1); s.j['shin'+side].rotation_euler=(math.acos(c),0,0); s.pose(**{'foot'+side:(foot,0,0)}); return s
    def look(s,to,amount=1.,roll=0.,most=(62,50,86)):
        """turn the head toward a point (seen from the root). amount: 0..1, roll: head tilted (+ = toward its left shoulder), most: how far the neck lets it go up, down and sideways from where the body faces.
        Upright and on all fours the head stays upright, on the back it rolls on the pillow"""
        z=s.spec['head'][0]; M=s.fk(); C=M[s.up['neck']][:3,:3]; n=M['neck'][:3,3]; flat=C[2,1]<-.55; to=np.asarray(to,float)
        if flat: base=C      # on the back
        else: f=C[:,2]-C[:,1]; f=_unit(np.array([f[0],f[1],0.])); base=np.stack([[-f[1],f[0],0.],-f,[0,0,1.]],1)
        c=n+base[:,2]*z; ya=pi_=0.
        for _ in range(4): d=base.T@(to-c); ya=float(np.clip(math.degrees(math.atan2(d[0],-d[1])),-most[2],most[2])); pi_=float(np.clip(math.degrees(math.atan2(d[2],math.hypot(d[0],d[1]))),-most[1],most[0])); R=base@sdf.euler_matrix((0,0,ya))@sdf.euler_matrix((-pi_,roll,0)); c=n+R@np.array([0,0,z])
        o=s.j['neck']; q=Matrix(C.T@R).to_quaternion(); o.rotation_euler=(Euler((0,0,0)).to_quaternion().slerp(q,amount) if amount<1 else q).to_euler('XYZ'); return s
    def rest_pose(s):
        """all joints back to standing, toes too"""
        for k,o in s.j.items():
            if k!='root': o.rotation_euler=(0,0,0); o.location=s.rest[k][0]
        s.pose(armL=(0,-8,0),armR=(0,8,0)); [s.hand(q,'relaxed') for q in 'LR']; s.shift(hips=(0,0,max(s.sole.values())-(.0105 if 'slipperL' in s.p else 0.))); return s
    def crawl(s,d=0.,stride=.24,look=None,trunk=(77,3,0),low=.0,wide=0.,sway=1.):
        """on all fours, facing -Y; the root is the point on the ground under the belly. d: distance crawled so far (metres): hands and knees step in turn and stay where they are on the ground while you move the root by d along its -Y axis.
        look: point to look at, trunk: bend of hips, spine and chest, low: hips lower by this much, wide: hands and knees further apart"""
        q=s.spec; s.rest_pose(); kr=.066*q['thick']; h=kr+q['th']*.978-low; ph=d/stride*2*math.pi; s.j['hips'].location=(.010*sway*math.sin(ph),.215*q['up']/.245,h+.004*sway*math.cos(2*ph)); s.pose(hips=(trunk[0],2.*sway*math.sin(ph),1.5*sway*math.cos(ph)),spine=(trunk[1],0,0),chest=(trunk[2],-1.5*sway*math.sin(ph),-3*sway*math.cos(ph)))
        def way(off): u=(d/stride+off)%1.; return ((u/.6-.5)*.6*stride,0.) if u<.6 else ((.5-_step(u,.6,1.))*.6*stride,math.sin((u-.6)/.4*math.pi)*.028)
        M=s.fk()
        for g,k,a,b in ((1,'L',0.,.5),(-1,'R',.5,0.)):
            y,l=way(a); H=M['arm'+k][:3,3]; s.reach(k,(g*(q['sx']+.012+wide),H[1]-.030+y,.040*q['hand']+l),kind='floor',yaw=6); y,l=way(b); H=M['thigh'+k][:3,3]; s.knee(k,g*(q['tx']+.010+wide),H[1]-.02+y,lift=l,out=4)
        if look is not None: s.look(look)
        return s
    def kneel(s,sit=0.,lean=4.,raise_=None,up=1.,look=None,turn_=0.,y=0.,hands=1.):
        """on the knees, facing -Y; the root is on the ground under the hips. sit: 0 = upright on the knees, 1 = sitting on the heels like scolded pupils, the hands on the thighs (hands=0: they hang), lean: trunk bent forward, raise_: 'L' or 'R' = this hand is raised as in school, up: how far (0..1), turn_: trunk twisted, y: hips and knees so far behind the root (.20: the knees are where they are in crawl(), to rise from all fours)"""
        q=s.spec; s.rest_pose(); kr=.066*q['thick']; a=math.radians(4+66*sit); s.j['hips'].location=(0,.02+y,kr+q['th']*math.cos(a)-q['tz']); s.pose(hips=(lean*.4,0,turn_*.3),spine=(lean*.3,0,turn_*.3),chest=(lean*.3,0,turn_*.4))
        for g,k in ((1,'L'),(-1,'R')): s.knee(k,g*(q['tx']+.022+.03*sit),.02+y-q['th']*math.sin(a),foot=80-8*sit,out=3); s.pose(**{'arm'+k:(-14,-g*9,0),'fore'+k:(-24,0,g*14)})
        u=float(_step(sit,.25,.9))*hands
        if u>0:      # the hands come to lie on the thighs
            M=s.fk()
            for g,k in ((1,'L'),(-1,'R')):
                H,K,W=M['thigh'+k][:3,3],M['shin'+k][:3,3],M['hand'+k][:3,3]; f=_unit(K-H); n=_unit(np.array([0,0,1.])-f*f[2]); on=H+(K-H)*.50+n*(.072*q['thick']+.012+.034*q['hand']); s.hand(k,'floor' if u>.5 else 'relaxed'); A=M['hand'+k][:3,:3]; s.reach(k,tuple(W+(on-W)*u+np.array([g*.05*math.sin(math.pi*u),0,0])),bow=(g*.8,.7,-.1),flat=False)
                if u>.5: y_=-f; x_=_unit(np.cross(y_,n)); s.aim('hand'+k,np.stack([x_,y_,n],1)@sdf.euler_matrix((0,0,-g*10)))
                else: s.pose(**{'hand'+k:(0,0,0)})
        if raise_: s.school(raise_,up)
        if look is not None: s.look(look)
        return s
    def school(s,side='R',up=1.,bend=16.):
        """raise a hand as in school: arm beside the ear, flat hand, palm forward. up: 0 = hanging, 1 = high; bend: elbow"""
        g=1 if side=='L' else -1; u=_step(up,0,1); s.hand(side,'flat' if up>.45 else 'relaxed'); s.pose(**{'arm'+side:(-4*u,-g*(8+157*u),0),'fore'+side:(-bend*math.sin(math.pi*min(1,up*.72)),0,0),'hand'+side:(0,0,g*(88*_step(up,.2,.9)))}); return s
    def lie(s,head=10.,arms=14.,apart=6.,turn_=(8.,8.),hands='relaxed'):
        """on the back, feet toward -Y, face up; the root is on the ground under the hips. head: how far it is raised as by a pillow, arms: distance of the arms from the body, apart: legs, turn_: toes outward (left, right)"""
        q=s.spec; s.rest_pose(); z=.112*q['belly']**.5*q['sx']/.140*.94+.012; s.j['hips'].location=(0,0,z); f=.058*q['foot']; a=math.degrees(math.asin((z-f-.006)/(q['th']+q['sh']))); s.pose(hips=(-90,0,0),neck=(head,0,0))
        for g,k,t in ((1,'L',turn_[0]),(-1,'R',turn_[1])): s.pose(**{'thigh'+k:(a+2,-g*apart*.5,0),'shin'+k:(1.,0,0),'foot'+k:(12,0,0),'arm'+k:(5,-g*arms,0),'fore'+k:(-6,0,g*30)}); s.j['thigh'+k].rotation_euler.z=math.radians(-g*-t); s.hand(k,hands)
        return s
    def feet_pose(s,lying=None,roll=(12.,12.),spread=0.,nod=(0.,0.)):
        """for feet(): lying on the back or standing. roll: how far the feet (left, right) fall outward, spread: legs apart (degrees), nod: + = toes away from the shin"""
        s.lying=s.lying if lying is None else lying; L=s.spec['sh']
        for i,(g,k) in enumerate(((1,'L'),(-1,'R'))):
            x=s.rest['shin'+k][0][0]; s.j['shin'+k].location=(x,L,s.back+.004) if s.lying else (x,0,s.home); s.pose(**{'shin'+k:(-90+.8,g*roll[i],g*spread) if s.lying else (0,0,0),'foot'+k:(nod[i],0,0 if s.lying else g*roll[i]*.6)})
        return s
    def wiggle(s,t,amount=16.,side='LR',seed=0):
        """toes play. t: time in seconds, amount: degrees; the big toe leads, the others follow; in the sock the big toe moves and the tip nods a little"""
        for q in side:
            f=1. if q=='L' else 1.13; ph=(0. if q=='L' else 1.7)+seed
            if f'toe2{q}' in s.j: [s.pose(**{f'toe{i}{q}':(amount*(1.15 if i==1 else .85)*math.sin(2*math.pi*1.1*f*t-.55*i+ph),0,(3-i)*amount*.10*math.sin(2*math.pi*.55*f*t+ph))}) for i in range(1,6)]
            else: s.pose(**{'toes'+q:(amount*.35*math.sin(2*math.pi*1.1*f*t+ph),0,amount*.2*math.sin(2*math.pi*.6*f*t+ph)),'toe1'+q:(amount*1.5*math.sin(2*math.pi*1.1*f*t+ph+.5)-amount*.4,0,0)})
        return s
    def foot_up(s,t,side='L',turn_=48.,high=1.,nod=0.,toe=0.,out=0.,point=-24.):
        """call it after crawl(): the foot rises slowly behind him. t: 0 = on the ground, 1 = up. turn_: 0 = heel first, sole and toes toward a camera behind him, 48 = half profile (sole, darned spot and loose ends to be seen), 75 = profile like a periscope; high: .6 ... 1.4, nod: the tip of the sock nods (degrees), toe: the big toe alone lifts (-) or curls (+); a pair (lift, spread) also moves it away from the other toes: that is what a camera sees that looks at the sole, out: leg away from the body, so that a camera in front sees the foot beside him, point: angle of the ankle, -24 = sole up, 70 = toes to the ceiling, sole toward a camera in front"""
        u=_step(t,0,1); g=1 if side=='L' else -1; a=s.angles(); th=a.get('thigh'+side,(0,0,0)); sh=a.get('shin'+side,(0,0,0)); f=a.get('foot'+side,(0,0,0)); v=_step(t,.35,1); s.pose(**{'thigh'+side:(th[0]+32*u*high,th[1]-g*out*u,th[2]),'shin'+side:(sh[0]+(122-sh[0])*u,sh[1],sh[2]),'foot'+side:(f[0]+(point-f[0])*_step(t,.1,.9),0,g*turn_*v),'toes'+side:(nod,0,0),'toe1'+side:(toe[0],0,-g*toe[1]) if np.ndim(toe) else (toe,0,0)}); return s
    def show(s,on=True):
        Puppet.show(s,on)
        if on:
            for side in s.kinds: s.hand(side,s.kinds[side])
            if 'slipperL' in s.p: [s.slippers(s.sole[q]>0,q) for q in 'LR']
        return s
    def slippers(s,on=True,side='LR'):
        """mother only: slippers on or off; without them her bare feet stand .0105 lower (see P.sole)"""
        for q in side:
            for o in s.p['slipper'+q].children_recursive: o.hide_render=not on
            for i in range(1,6):
                for o in s.j[f'toe{i}{q}'].children_recursive: o.hide_render=on      # the toes are not needed inside
            s.sole[q]=.0105 if on else 0.
        return s
    def hand(s,side,kind):
        """side 'L' or 'R'; kind: flat (stretched, as in school), relaxed, floor (palm on the ground), hold (closed round a handle of radius .010), pinch (thumb and forefinger hold cloth or paper).
        Things that are held hang on the joint gripL/R: with 'hold' it is the middle of the handle, which lies along Y (-Y = side of the thumb, as in the girl's hands), with 'pinch' the point between the two finger tips"""
        s.kinds[side]=kind; s.j['grip'+side].location=_grip(1 if side=='L' else -1,s.spec,kind)
        for k in KINDS:
            o=s.p.get(f'hand{side}_{k}')
            if o is not None:
                for q in [o,*o.children_recursive]: q.hide_render=k!=kind
        return s

# ================= measures =================
KINDS=('flat','relaxed','floor','hold','pinch')
GRIP=dict(hold=(.0460,0.,.0275),pinch=(.0700,.0245,.0455))      # where things are held, in a hand of size 1: toward the fingers, toward the thumb, out of the palm
TRUNK,ARML,ARMR,FOREL,FORER,THIL,THIR,SHIL,SHIR,FOOL,FOOR,SEAT,CUFL,CUFR=range(14)      # bits of the body shapes
DAD=dict(sock='L',skin='#dcb394',blush='#c9775c',hip=.800,spine=.085,chest=.150,neck=.300,sx=.140,sz=.222,up=.245,fo=.225,tx=.074,tz=-.030,th=.355,sh=.345,wr=.0275,thick=1.,belly=1.06,hand=1.,foot=1.,head=(.160,(.125,.125,.155)),hair='#17120f')
MOM=dict(skin='#e6c0a4',blush='#d4836a',hip=.763,spine=.080,chest=.140,neck=.283,sx=.121,sz=.206,up=.230,fo=.212,tx=.072,tz=-.028,th=.337,sh=.324,wr=.0245,thick=.92,belly=.94,hand=.90,foot=.87,head=(.150,(.122,.120,.148)),hair='#33211a')
def _grip(s,d,kind): f,t,n=np.array(GRIP.get(kind,GRIP['hold']))*d['hand']; return (-s*n,-t,-f)
def _bones(P):
    d=P.spec; P.joint('hips','root',(0,0,d['hip'])); P.joint('spine','hips',(0,0,d['spine'])); P.joint('chest','spine',(0,0,d['chest'])); P.joint('neck','chest',(0,0,d['neck']))
    for s,q in ((1,'L'),(-1,'R')):
        P.joint('arm'+q,'chest',(s*d['sx'],.004,d['sz'])); P.joint('fore'+q,'arm'+q,(0,0,-d['up'])); P.joint('hand'+q,'fore'+q,(0,0,-d['fo'])); P.joint('grip'+q,'hand'+q,_grip(s,d,'hold')); P.joint('thigh'+q,'hips',(s*d['tx'],0,d['tz'])); _leg(P,s,q,'thigh'+q,(0,0,-d['th']))
def _leg(P,s,q,parent,loc): d=P.spec; k=d['foot']; P.joint('shin'+q,parent,loc); P.joint('foot'+q,'shin'+q,(0,0,-d['sh'])); P.joint('toes'+q,'foot'+q,(0,-.108*k,-.052*k)); d.get('sock')==q and P.joint('toe1'+q,'toes'+q,(-s*.0262*k,-.012*k,.001*k))
def _legshapes(P,s,q,thigh=True):
    """shapes of one leg; the foot in a sock is a little slimmer, so that the sock stands on the ground"""
    d=P.spec; so=.0032 if d.get('sock')==q else 0.; k=d['thick']; L=s>0; S=P.shape; a,b,c=(THIL,SHIL,FOOL) if L else (THIR,SHIR,FOOR); f=d['foot']
    if thigh: S('thigh'+q,(0,0,0),(0,0,-d['th']),.086*k,.059*k,a)
    S('shin'+q,(0,0,0),(0,0,-d['sh']),.057*k,.036*f,b); S('shin'+q,(0,.014,-.09),(0,.010,-.16),.050*k,.044*k,b)
    for u,v,r0,r1 in _INSOCK if so else _FOOT: S('foot'+q,(-s*u[0]*f,u[1]*f,u[2]*f+so),(-s*v[0]*f,v[1]*f,v[2]*f+so),r0*f-so,r1*f-so,c)
    if so:
        for i,(u,v,r0,r1) in enumerate(_TOES): o=(0,-.108,-.052) if i else (.0262,-.120,-.051); S('toes'+q if i else 'toe1'+q,*[(-s*(p[0]-o[0])*f,(p[1]-o[1])*f,(p[2]-o[2])*f+so) for p in (u,v)],r0*f-so*.5,r1*f-so*.5,c)
def _flesh(P):
    """the shapes of the stuffed body on which the clothes lie"""
    d=P.spec; S=P.shape; n=d['neck']; b=d['belly']; w=d['sx']/.140
    S('hips',(-.045*w,.006,-.005),(.045*w,.006,-.005),.100,.100,TRUNK); S('spine',(-.045*w,.000,.030),(.045*w,.000,.030),.103,.103,TRUNK); S('spine',(0,-.022*b,.030),(0,-.018*b,.085),.106*b,.103*b,TRUNK); S('chest',(-.046*w,0,.03),(.046*w,0,.03),.102*w,.102*w,TRUNK); S('chest',(-.045*w,.004,n*.46),(.045*w,.004,n*.46),.094*w,.094*w,TRUNK)
    z=d['sz']-.002; S('chest',(0,.006,z+.014),(d['sx'],.004,z),.060*w,.047*w,TRUNK); S('chest',(0,.006,z+.014),(-d['sx'],.004,z),.060*w,.047*w,TRUNK); S('chest',(0,.004,n*.70),(0,0,n+.02),.060*w,.050*w,TRUNK)
    for s,q in ((1,'L'),(-1,'R')):
        L=s>0; k=d['thick']; S('hips',(s*.056,.036,-.030),(s*.056,.034,-.031),.080,.080,SEAT); S('arm'+q,(0,0,0),(0,0,-d['up']),.047*k,.038*k,ARML if L else ARMR); S('fore'+q,(0,0,0),(0,0,-d['fo']),.038*k,d['wr'],FOREL if L else FORER); _legshapes(P,s,q)

# ================= felt parts =================
def _solid(name,node,material,cell,parent=None,loc=(0,0,0),rot=(0,0,0),mirror=False,attrs=None):
    """felt.solid, but the shape is kept in the build folder. mirror: turn it into the part of the other side"""
    lo,hi=node.bounds(); q=np.random.default_rng(1).uniform(lo,hi,(300,3)); m=lambda d:dict(v=d.vertices,f=d.tris); r=_keep('solid_'+name,(node(q).round(8),cell),lambda:m(meshing.mesh_sdf(node,cell=cell))); V,F=r['v'],r['f']
    if mirror: V=V*[-1,1,1]; F=F[:,::-1].copy()
    return mesh(name,V,(F,),material,parent,attrs={k:f(V) for k,f in (attrs or {}).items()},loc=loc,rot=rot)
def _nap(P,o,n,L,color,seed,r=.00017,keep=None,**k):
    """the fine nap of needle felt on a part that does not bend"""
    P.fibres+=n; k={**dict(spread=.75,curl=1.,lift=.55,clump=.2,vary=.3),**k}; return _soft(fluff(o,n,L,r,color,seed,keep=keep,**k))
def _soft(f):
    """a double of the beginning of the first fibre. It cannot be seen, but because its number of points is different the quick preview (quick.py) knows that this is a nap and does not draw it as single dark hairs"""
    c=f.data; n=len(c.points); P=np.empty(n*3,np.float32); c.position_data.foreach_get('vector',P); r=np.empty(n,np.float32); c.attributes['radius'].data.foreach_get('value',r); c.add_curves([2]); c.position_data.foreach_set('vector',np.r_[P,P[:6]]); c.attributes['radius'].data.foreach_set('value',np.r_[r,r[:2]]); return f
def _tube(C,RX,RY,n,caps=(1,1)):
    """rings round a line of centres C (from top to bottom) with half widths RX,RY -> points, quads, flat coordinates. caps: round off the ends"""
    C=np.asarray(C,float); RX,RY=(np.broadcast_to(np.asarray(r,float),(len(C),)) for r in (RX,RY)); K=[(c,a,b) for c,a,b in zip(C,RX,RY)]; q=np.linspace(0,np.pi/2,6)[1:]
    if caps[0]: d=_unit(C[0]-C[1]); c,a,b=K[0]; K=[(c+d*(a+b)/2*np.sin(t),max(a*np.cos(t),2e-4),max(b*np.cos(t),2e-4)) for t in q[::-1]]+K
    if caps[1]: d=_unit(C[-1]-C[-2]); c,a,b=K[-1]; K=K+[(c+d*(a+b)/2*np.sin(t),max(a*np.cos(t),2e-4),max(b*np.cos(t),2e-4)) for t in q]
    t=np.arange(n)/n*2*np.pi; X=np.array([np.c_[c[0]+a*np.sin(t),c[1]-b*np.cos(t),np.full(n,c[2])] for c,a,b in K]); i=np.arange(len(K)*n).reshape(len(K),n); i=np.c_[i,i[:,:1]]; F=np.stack([i[1:,:-1],i[1:,1:],i[:-1,1:],i[:-1,:-1]],-1).reshape(-1,4)
    l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.array([c for c,_,_ in K]),axis=0),axis=1)+1e-4)]; u=np.broadcast_to(np.arange(n+1)/n*2*np.pi*np.mean(RX),i.shape); v=np.broadcast_to(-l[:,None],i.shape); g=lambda a:np.stack([a[1:,:-1],a[1:,1:],a[:-1,1:],a[:-1,:-1]],-1).reshape(-1,4); return X.reshape(-1,3),F,np.stack([g(u),g(v)],-1)
def _dark(c,k=.13): return mix(c,'#3a1408',k)
def _arm(P,s,q,start=.02,n=26,nap=4200):
    """upper arm and forearm of one piece of stuffed felt"""
    d=P.spec; k=d['thick']; o=P.fk({})['arm'+q][:3,3]; T=d['up']+d['fo']; l=np.linspace(start,T,44); r=np.interp(l,[0,d['up']-.02,d['up'],d['up']+.05,T-.05,T],np.array([.047*k,.039*k,.038*k,.0405*k,d['wr']*1.06,d['wr']])); X,F,U=_tube(o-np.outer(l,[0,0,1.]),r,r,n); f=_step(o[2]-X[:,2],d['up']-.045,d['up']+.045)
    a=Felt(P,'arm'+q,X,F,U,{'arm'+q:1-f,'fore'+q:f},_bits(ARML,FOREL) if s>0 else _bits(ARMR,FORER)); a.skin(fabric('wool',_dark(d['skin']),scale=8.,bump=.4)); a.fuzz(nap,.0040,.00017,d['skin'],31+s,spread=.75,curl=1.,lift=.5,flow=(0,0,-.35),vary=.3); return a
def _bust(P,nap=2600,n=30):
    """neck and the part of the chest that one sees in the neck hole"""
    d=P.spec; w=d['sx']/.140; h=P.fk({})['chest'][:3,3]; z=d['neck']; t=np.array([z-.135,z-.115,z-.095,z-.078,z-.062,z-.048,z-.036,z-.024,z-.010,z+.004,z+.018,z+.032,z+.046]); t2=np.linspace(t[0],t[-1],30); g=lambda *a:np.interp(t2,t,a)*w
    X,F,U=_tube(h+np.c_[0*t2,np.interp(t2,[z-.135,z-.05,z+.046],[.004,.004,0]),t2][::-1],g(.120,.120,.118,.108,.092,.074,.060,.054,.051,.050,.049,.049,.048)[::-1],g(.074,.066,.060,.058,.057,.056,.054,.052,.050,.049,.048,.048,.047)[::-1],n,(0,0)); f=_step(X[:,2]-h[2],z-.045,z+.035)
    b=Soft(P,'bust',X,F,U,{'chest':1-f,'neck':f},fine=False); b.skin(fabric('wool',_dark(d['skin']),scale=8.,bump=.4),.003); b.fuzz(nap,.0040,.00017,d['skin'],35,spread=.75,curl=1.,lift=.5,vary=.3,keep=lambda p:p[:,2]<h[2]+z+.02); return b
def _hand(kind,k=1.):
    """a small felt hand (left): wrist at the origin, fingers down -z, palm toward the body (-x), thumb in front (-y); floor: palm down, fingers forward, the wrist .040 k above the ground"""
    ef,et,en=np.array([0,0,-1.]),np.array([0,-1.,0]),np.array([-1.,0,0]); o=np.zeros(3)
    if kind=='floor': ef,et,en=np.array([0,-1.,0]),np.array([-1.,0,0]),np.array([0,0,-1.]); o=np.array([0,.004,-.0265])
    A=lambda f,t,n=0.:(o+f*ef+t*et+n*en)*k; cone=lambda a,b,r0,r1:sdf.round_cone(a,b,r0*k,r1*k); kt=np.array([.0245,.0082,-.0082,-.0235]); kf=np.array([.068,.071,.068,.061]); Ls=np.array([.052,.059,.054,.043]); R=np.array([.0100,.0102,.0098,.0088])
    spread,curl=dict(flat=((5,1,-3,-8),((2,3,3),(2,3,3),(2,3,4),(3,4,4))),relaxed=((3,1,-1,-3),((16,22,14),(20,26,16),(24,30,18),(28,32,20))),floor=((13,3,-7,-18),((-3,3,3),)*4),hold=((2,0,-1,-3),((56,66,34),(56,64,34),(58,66,36),(64,72,44))),pinch=((1,1,-1,-3),((38,48,28),(46,56,32),(54,62,36),(62,66,38))))[kind]
    palm=[cone(A(.012,t*.45,.001),A(f-.004,t*.97,.001),.0145,.0128) for t,f in zip(kt,kf)]+[cone(A(-.002,0),A(.016,0),.0262 if kind!='floor' else .021,.0215)]
    if kind=='floor': palm+=[cone(np.zeros(3),A(.006,0,.0),.0275,.0205)]
    F=[]
    for t,f,L,r,sp_,cu in zip(kt,kf,Ls,R,spread,curl):
        p=np.array([f-.010,t,0.]); a=0.; c=[]
        for g,(l,b) in enumerate(zip((.45,.30,.25),cu)): a+=math.radians(b); q=math.radians(sp_); e=np.array([math.cos(a)*math.cos(q),math.cos(a)*math.sin(q),math.sin(a)]); L_=L*l+(.010 if g==0 else 0); c.append(cone(A(*p),A(*(p+e*L_)),r*(1-.03*g),r*(.97-.03*g))); p=p+e*L_
        F.append(sdf.blend(*c,k=.003*k))
    T=dict(flat=[(.016,.014,.003),(.044,.035,.004),(.064,.043,.004),(.082,.0455,.004)],relaxed=[(.016,.014,.004),(.042,.032,.012),(.061,.038,.019),(.077,.038,.024)],floor=[(.014,.014,.002),(.034,.038,.0045),(.050,.054,.006),(.063,.065,.007)],hold=[(.014,.016,.005),(.021,.037,.024),(.034,.037,.046),(.049,.026,.0625)],pinch=[(.016,.014,.005),(.036,.034,.020),(.051,.033,.035),(.0605,.0255,.0435)])[kind]
    th=sdf.blend(*[cone(A(*a),A(*b),r0,r1) for a,b,r0,r1 in zip(T,T[1:],(.0155,.0125,.0112),(.0125,.0112,.0108))],k=.004*k); return sdf.blend(sdf.blend(*F,k=.0012*k),sdf.blend(*palm,th,k=.010*k),k=(.0035 if kind in GRIP else .007)*k)
def _hands(P,nap=1500,kinds=KINDS):
    d=P.spec; m=mat('wool',_dark(d['skin']),scale=8.,bump=.4)
    for kind in kinds:
        N=_hand(kind,d['hand'])
        for s,q in ((1,'L'),(-1,'R')): o=P.add(f'hand{q}_{kind}',_solid(f'hand_{kind}',N,m,.0030*d['hand'],P.j['hand'+q],mirror=s<0)); fl=(0,-.4,0) if kind=='floor' else (0,0,-.4); _nap(P,o,nap,.0032,d['skin'],41+s,flow=fl)
    P.fibres-=nap*2*(len(kinds)-1); [P.hand(q,'relaxed') for q in 'LR']
# the bare foot, for a foot .233 long: (toward the big toe, y, height from the ankle)
_FOOT=[((0,0,0),(0,-.008,-.030),.0355,.0350),((0,.026,-.040),(0,.018,-.041),.0300,.0300),((.003,-.012,-.016),(.006,-.085,-.0435),.0310,.0240),((.010,-.020,-.046),(.0235,-.110,-.0465),.0220,.0232),((-.010,.004,-.049),(-.0265,-.094,-.0505),.0205,.0190),((0,-.050,-.046),(-.001,-.112,-.0478),.0225,.0215)]
_INSOCK=[((0,0,0),(0,-.008,-.030),.0355,.0340),((0,.026,-.040),(0,.018,-.041),.0300,.0290),((0,-.012,-.016),(.004,-.085,-.0435),.0300,.0240),((-.002,-.010,-.047),(-.004,-.060,-.047),.0215,.0190),((.004,-.062,-.047),(.0235,-.110,-.0465),.0190,.0232),((-.010,.004,-.049),(-.0265,-.094,-.0505),.0205,.0190),((0,-.080,-.046),(-.001,-.112,-.0478),.0225,.0215)]
_TOES=[((.0262,-.120,-.0510),(.0295,-.1550,-.0500),.0165,.0192),((.0060,-.121,-.0540),(.0072,-.1565,-.0552),.0110,.0126),((-.0100,-.117,-.0550),(-.0108,-.1475,-.0570),.0106,.0117),((-.0236,-.110,-.0560),(-.0262,-.1365,-.0580),.0100,.0110),((-.0352,-.101,-.0575),(-.0396,-.1225,-.0590),.0094,.0104)]
def _barefoot(P,s,q,toes=True,nap=2600,shin=.20):
    """a bare felt foot with five toes on joints (toe1..toe5, 1 = the big one) and the lower part of the shin"""
    d=P.spec; k=d['foot']; f='foot'+q; m=mat('wool',_dark(d['skin']),scale=8.,bump=.4); A=lambda p:(-p[0]*k,p[1]*k,p[2]*k)
    core=sdf.blend(*[sdf.round_cone(A(a),A(b),r0*k,r1*k) for a,b,r0,r1 in _FOOT],k=.018*k); core=sdf.intersect(core,sdf.rounded_box((.2,.3,.2),0,(0,-.05,.2-.0695*k)),k=.010*k)
    sole=lambda V:np.clip((-V[:,2]-.052*k)/(.012*k),0,1)*np.maximum(np.exp(-(((V[:,1]-.028*k)/(.028*k))**2+(V[:,0]/(.022*k))**2)**2),np.exp(-(((V[:,1]+.105*k)/(.020*k))**2+(V[:,0]/(.040*k))**2)**2)); pink=mix(d['skin'],d['blush'],.74); u=np.random.default_rng(5)
    o=P.add(f,_solid('foot',core,m,.0036*k,P.j[f],mirror=s<0)); fl=lambda V:np.c_[V[:,0]*0,-.35+0*V[:,0],-.15+0*V[:,0]]; _nap(P,o,nap,.0036*k**.5,d['skin'],51+s,flow=fl,keep=lambda V:u.random(len(V))>.75*sole(V)); _nap(P,o,int(nap*.9),.0034*k**.5,pink,53+s,keep=lambda V:u.random(len(V))<.75*sole(V))
    if toes:
        for i,(a,b,r0,r1) in enumerate(_TOES):
            a,b=np.array(A(a)),np.array(A(b)); t=f'toe{i+1}{q}'; o=np.array([0,-.108*k,-.052*k]); w=np.array([1 if s>0 else -1,1,1.]); P.joint(t,'toes'+q,tuple((a-o)*w)); D=b-a; n=sdf.blend(sdf.round_cone((0,0,0),tuple(D*.55),r0*k,(r0*.35+r1*.60)*k),sdf.round_cone(tuple(D*.55),tuple(D),(r0*.35+r1*.60)*k,r1*k),k=.004*k)
            z=_solid(f'toe{i+1}',n,m,.0022*k,P.j[t],mirror=s<0); nail=lambda V,D=D,r=r1*k:~((V[:,2]>D[2]+r*.62)&(V[:,1]<D[1]+r*.30)&(np.abs(V[:,0]-D[0]*(1 if s>0 else -1))<r*.55)); low=lambda V,D=D,r=r1*k:np.clip((D[2]-V[:,2])/r*1.4-.35,0,1)*(V[:,1]<D[1]+r*.8); N=int(nap*(.20 if i==0 else .10)); _nap(P,z,N,.0032*k**.5,d['skin'],55+s+i*3,flow=(0,-.3,0),keep=lambda V,nail=nail,low=low:nail(V)&(u.random(len(V))>.6*low(V))); _nap(P,z,N//2,.0030*k**.5,pink,56+s+i*3,keep=lambda V,low=low:u.random(len(V))<.8*low(V))
            r=r1*k; ball('nail',(r*.52,r*.44,r*.17),mat('wool',mix(d['skin'],'#fff0e2',.34),scale=20.,bump=.25,mottle=.1),P.j[t],((D[0])*(1 if s>0 else -1),D[1]-r*.30,D[2]+r*.87),(27,0,0),seg=18)
    _shin(P,s,q,shin,nap)
def _shin(P,s,q,shin=.20,nap=2600):
    """the lower part of the leg as far as the ankle; in a sock only as far as one can see into it, so that no skin comes through when the foot is stretched"""
    d=P.spec; k=d['foot']; L=d['sh']; inside=d.get('sock')==q; low=.090*k if inside else 0.; C=np.array([[0,.004*t,-L+low+(shin-low)*(1-t)] for t in np.linspace(0,1,16)]); R=np.interp(np.linspace(0,1,16),[0,.6,1],[.047*d['thick'],.0375*k,.0360*k]); X,F,U=_tube(C,R,R,28,(0,1)); o=mesh('ankle',X,F,mat('wool',_dark(d['skin']),scale=8.,bump=.4),P.j['shin'+q]); _nap(P,o,int(nap*.45*(1-low/shin)),.0036,d['skin'],58+s,flow=(0,0,-.35))
    if inside: return
    u=np.random.default_rng(9); t=np.arange(17)/17*2*np.pi; r=.0368*k; S_=[]      # the foot is sewn to the leg
    for a in t: b=a+u.normal(0,.05); h=np.linspace(-1,1,7); w=r*(1+.050*np.cos(h*1.5)); S_.append(np.c_[np.sin(b+h*.07)*w,.004-np.cos(b+h*.07)*w,-L+.006+h*.0062*u.uniform(.8,1.2)])
    for q_ in S_: thread('ankleseam',q_,.00075,mat('wool',mix(d['skin'],'#7a4632',.55),scale=30.,bump=.3),P.j['shin'+q],n=8)
def _standin(P):
    """a plain head, only until the real one is there"""
    d=P.spec; z,r=d['head']; m=mat('wool',_dark(d['skin'],.12),scale=6.,bump=.4); h=P.j['neck']; o=ball('head',r,m,h,(0,0,z),seg=48); keep=lambda V:~((V[:,2]>.20*r[2]-V[:,1]*-.35)&(V[:,1]>-.92*r[1])|(V[:,1]>.35*r[1])&(V[:,2]>-.55*r[2])); fluff(o,5000,.004,.00018,d['skin'],1,keep=keep,spread=.7,lift=.5); fluff(o,11000,.030,.00034,d['hair'],2,keep=lambda V:~keep(V),lift=.35,spread=.25,flow=lambda V:np.c_[V[:,0]*3,V[:,1]*2+.2,-.6+0*V[:,0]],curl=.35,clump=.5)
    for x in (-.36,.36): bead('eye',.0105,h,(x*r[0],-r[1]*.945,z+.05*r[2]))
    ball('nose',(.013,.012,.014),m,h,(0,-r[1]*1.02,z-.16*r[2])); thread('mouth',bez([(-.018,-r[1]*.955,z-.42*r[2]),(0,-r[1]*.97,z-.425*r[2]),(.018,-r[1]*.955,z-.42*r[2])],16),.0016,mat('wool','#7a2f24',scale=30.),h)
    if P.name=='mother': b=ball('bun',(.050,.040,.045),mat('wool',d['hair'],scale=8.),h,(0,r[1]*.95,z-.55*r[2])); fluff(b,2500,.02,.0003,d['hair'],3,lift=.3,spread=.3,curl=.6)

# ================= patterns =================
def _oval(a,b,n):
    """n points at equal distances on an ellipse, from the front (0,-b) over the left side (+x) round"""
    t=np.linspace(0,2*np.pi,2001); q=np.stack([a*np.sin(t),-b*np.cos(t)],1); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; return np.stack([np.interp(np.arange(n)/n*l[-1],l,q[:,k]) for k in (0,1)],1)
def _cuffring(P,s,q,end,cuffs,high,msk,off,rows):
    """the cuff as a solid ring for the cloth above it: the leg can fall over the cuff but not into it"""
    if high<.04: return
    i=0 if s>0 else 1; z=P.spec['sh']-end[i]; bit=CUFL if s>0 else CUFR; P.shape('shin'+q,(0,0,-z+.004),(0,0,-z+high),cuffs[i]/2/np.pi+.0015,cuffs[i]/2/np.pi+.0015,bit); msk[rows.ravel()]|=1<<bit; off[rows[:-8].ravel()]+=.0050      # the outer layer of the fold a little further out
def _trousers(P,waist=.068,girth=.94,wgirth=.82,M=80,c=8,crotch=-.140,ab=6.,thigh=.565,knee=.47,ankle=.35,cuff=.25,slack=1.02,drow=.0112,band=4,cuffrows=5,off=.006,bag=.10,end=(.022,.022),cuffs=None,grip=.10):
    """loose trousers: rings round the pelvis, then two tubes. waist, crotch: heights above the hips joint; girth, wgirth, thigh, knee, ankle, cuff: lengths round; ab: how far the legs are apart in the pattern (degrees);
    slack: length of the legs compared with the way they cover, bag: extra cloth over the knees, end: distance of the lower edge from the ankle joint, left and right (a leg that is pushed up falls in folds), cuffs: length round the cuffs if they differ, grip: how firmly the cuffs hold on to the leg"""
    d=P.spec; S=Sew(); m=M//2; N=m+c; bind=dict(thighL=(0,-ab,0),thighR=(0,ab,0)); K=P.fk(bind); h=K['hips'][:3,3]; w=d['sx']/.140; du=girth/M; Rp=int(round((waist-crotch)/drow)); z=np.linspace(waist,crotch,Rp+1); pe=[]
    for zz in z: t=_step(waist-zz,0,waist-crotch); e=_oval((.150+.030*t)*w,.112*w+.016*t,M); pe.append(np.c_[e[:,0],e[:,1]+.003+.006*t,np.full(M,zz)])
    T=S.points(np.array(pe)+h); y0,y1=pe[-1][m,1],pe[-1][0,1]; t=np.arange(1,c)/c; br=S.points(np.c_[0*t,y0+(y1-y0)*t,crotch-.012*np.sin(np.pi*t)]+h)      # the bridge between the legs, back to front
    u=np.arange(M+1)*du; p=np.ones((Rp+1,1)); p[:band+1]=wgirth/girth; p[band+1]=(1+wgirth/girth)/2; ring=np.c_[T,T[:,:1]]; zz=z[:,None]+d['hip']; S.grid('band',ring[:band+1],u,zz[:band+1],flip=True,p=p[:band+1]); S.grid('seat',ring[band:],u,zz[band:],flip=True,p=p[band:]); legs={}
    for s,q in ((1,'L'),(-1,'R')):      # points of a ring: front, outside, back, inside for the left leg; back, outside, front, inside for the right one
        J=K['thigh'+q]; ax=-J[:3,2]; o=J[:3,3]; top=np.r_[T[-1,:m+1],br] if s>0 else np.r_[T[-1,m:],T[-1,0],br[::-1]]; W=np.vstack(S.X)[top]; s0=(h[2]+crotch-o[2])/ax[2]; e_=end[0 if s>0 else 1]; s1=d['th']+d['sh']-e_; long=(d['th']+d['sh']-min(end)-s0)*slack; n=int(round(long/drow)); cuff=(cuffs or (cuff,cuff))[0 if s>0 else 1]; ankle_=max(ankle,cuff+.05); a=(np.arange(N)-m/2)/N*2*np.pi; ex=J[:3,0]*s; ey=np.array([0,s*1.,0]); P_=[]; g=[N*du]
        for r in range(1,n+1):
            l=s0+(s1-s0)*r/n; gi=np.interp(l,[s0,d['th']-.03,max(d['th'],s1-.06),s1],[thigh,knee,ankle_,ankle_]); g.append(gi+(N*du-gi)*(1-_step(r,0,7))); R=(gi+(cuff-gi)*_step(r,n-cuffrows-3,n-cuffrows+1))/2/np.pi; b=_step(r,0,7); P_.append((W+ax*(l-s0))*(1-b)+(o+ax*l+np.outer(np.cos(a),ex)*R+np.outer(np.sin(a),ey)*R)*b)
        ids=np.vstack([top[None],S.points(P_)]); g=np.array(g); u=np.outer(g/N,np.arange(N+1)); row=long/n; v=-np.arange(n+1)[:,None]*row; full=np.c_[ids,ids[:,:1]]; k=n-cuffrows; front=np.clip(-np.sin(np.r_[a,a[0]])*s,0,1); l=s0+(s1-s0)*np.arange(n+1)/n; more=np.cumsum(np.exp(-((l-d['th'])/.055)**2))[:,None]*row*front*bag*2.2; p=np.ones((n+1,1)); p[k:]=cuff/ankle_
        S.grid('leg'+q,full[:k+1],u[:k+1],v[:k+1],flip=True,pv=(v-more)[:k+1]); S.grid('cuff'+q,full[k:],u[k:],v[k:],flip=True,p=p[k:]); S.stays(ids[6:k+2],5,row*5*.62); legs[q]=ids
    X=np.vstack(S.X); n=len(X); W={k:np.zeros(n) for k in ('hips','thighL','thighR','shinL','shinR')}; msk=np.full(n,_bits(TRUNK,SEAT,THIL,THIR)); pin=np.zeros(n); off=np.full(n,off)
    for s,q in ((1,'L'),(-1,'R')):
        J=K['thigh'+q]; l=(X-J[:3,3])@-J[:3,2]; side=_step(s*X[:,0],-.03,.05); own=legs[q][1:]; oth=legs['R' if s>0 else 'L'][1:]; r=_step(np.arange(1,len(own)+1),0,5)[:,None]; side[own]=np.maximum(side[own],r); side[oth]=np.minimum(side[oth],1-r)
        t=_step(l,-.055,.050)*side; k=_step(l,d['th']-.06,d['th']+.06); W['thigh'+q]=t*(1-k); W['shin'+q]=t*k; L=s>0; msk[legs[q][2:].ravel()]=_bits(THIL,SHIL) if L else _bits(THIR,SHIR); msk[legs[q][1:14].ravel()]|=_bits(TRUNK,SEAT); pin[legs[q][-cuffrows:].ravel()]=grip; _cuffring(P,s,q,end,(cuffs or (cuff,cuff)),cuffrows*drow,msk,off,legs[q][-cuffrows-21:-cuffrows-2])
    W['hips']=np.clip(1-sum(W.values()),0,1); pin[T[:band+1].ravel()]=.25; return S,W,msk,off,pin,bind
def _top(P,C=.96,M=88,hem=-.050,arm=.115,nx=.078,fd=.080,bd=.018,slope=.034,p=4,sleeve=.135,send=.36,wrist=None,ab=48.,drow=.0108,collar=3,crow=.0072,off=.006,neckfit=.95,cols=.92,cuffrows=0,hemrows=0,hemg=1.,vneck=False):
    """shirt or cardigan: a tube round the body, above the armpits a front and a back piece sewn together on the shoulders, two sleeves.
    C: length round the chest, hem: lower edge above the hips joint, arm: depth of the armhole, nx,fd,bd: half width of the neck hole, how far it goes down in front and behind, slope: fall of the shoulder,
    sleeve: its length, send: length round its end, wrist: length round the cuff, ab: angle of the arms in the pattern, collar, cuffrows, hemrows: rows of ribbing, hemg: how much the lower ribbing is drawn together, vneck: pointed neck hole"""
    d=P.spec; w=d['sx']/.140; S=Sew(); du=C/M; bind=dict(armL=(0,-ab,0),armR=(0,ab,0)); K=P.fk(bind); h=K['hips'][:3,3]; ch=K['chest'][:3,3]; zn=ch[2]+d['neck']-.028; q4=M//4; nc=2*(q4-p)+1; xe=(nc-1)/2*du; x=(np.arange(nc)-(nc-1)/2)*du; za=zn-slope-arm; z0=h[2]+hem; Rt=int(round((za-z0)/drow)); Ry=int(round((arm+slope*.5)/drow))
    z=np.linspace(z0,za,Rt+1); e,f=_oval(.178*C/.96,.128*C/.96,M),_oval(.182*C/.96,.118*C/.96,M); pt=np.array([np.c_[(e*(1-t)+f*t)+[0,-.006*(1-t)],np.full(M,zz)] for zz,t in zip(z,_step(z,z0,za))]); T=S.points(pt); u=np.arange(M+1)*du; ring=np.c_[T,T[:,:1]]; pp=np.ones((Rt+1,1)); pp[:hemrows+1]=hemg
    if hemrows: S.grid('hem',ring[:hemrows+1],u,z[:hemrows+1,None],p=pp[:hemrows+1])
    S.grid('body',ring[hemrows:],u,z[hemrows:,None])
    ax=np.abs(x); inn=ax<nx-1e-6; sh=np.where(inn,zn,zn-slope*(ax-nx)/(xe-nx)); r=np.sqrt(np.clip(1-(ax/nx)**2,0,1)); tf=np.where(inn,zn-fd*(np.clip(1-ax/nx,0,1) if vneck else r**.9),sh); tb=np.where(inn,zn-bd*r,sh); cf=(np.arange(nc)-(nc-1)//2)%M; cb=(3*q4-p-np.arange(nc))%M; t=np.arange(1,Ry+1)/Ry; g=[]
    for c_,top in ((cf,tf),(cb,tb)):      # front and back above the armpits; the outer columns meet on the shoulder, the inner ones end at the neck hole
        b=pt[-1][c_]; k=t[:,None]; q=np.zeros((Ry,nc,3)); q[:,:,0]=b[None,:,0]*(1-k)+x*k*.98; q[:,:,1]=b[None,:,1]*(1-k**2.2*np.where(inn,.45,1.))+.004*k; q[:,:,2]=za+(top-za)*k; g.append(q)
    fi=S.points(g[0]); bi=S.points(g[1][:-1]); last=np.where(inn,-1,fi[-1]); nb=S.points(g[1][-1][inn]); last[inn]=nb; F_=np.vstack([T[-1][cf],fi]); B_=np.vstack([T[-1][cb],bi,last]); tt=np.r_[0,t][:,None]; S.grid('front',F_,x,za+(tf-za)*tt); S.grid('back',B_,x+2*du*q4,za+(tb-za)*tt,flip=True); rows={}
    for s,q in ((1,'L'),(-1,'R')):      # sleeves: a ring starts under the arm and goes over the front to the shoulder and down the back
        e=nc-1 if s>0 else 0; b0=T[-1][[(s*q4-s*i)%M for i in range(p)]]; b1=T[-1][[(s*q4+s*i)%M for i in range(p-1,0,-1)]]; ring=np.r_[b0,F_[:,e],B_[-2::-1,e],b1]; N=len(ring); W=np.vstack(S.X)[ring]; J=K['arm'+q]; ax_=-J[:3,2]; o=J[:3,3]; a0=np.radians(ab); dn=np.array([-s*np.cos(a0),0,-np.sin(a0)]); s0=float(((W-o)@ax_).mean()); n=int(round(sleeve/drow)); a=np.arange(N)/N*2*np.pi; g0=2*p*du+2*(arm+slope*.5); P_=[]; g=[g0]
        for r in range(1,n+1): l=s0+sleeve*r/n; g_=g0+(send-g0)*min(1,r/n*1.05); R=(g_+((wrist or g_)-g_)*_step(r,n-cuffrows-3,n-cuffrows+1))/2/np.pi; b=_step(r,-1,5); P_.append((W+ax_*(l-s0))*(1-b)+(o+ax_*l+R*(np.outer(np.cos(a),dn)+np.outer(np.sin(a),[0,-1.,0])))*b); g.append(g_)
        ids=np.vstack([ring[None],S.points(P_)]); uu=np.outer(np.array(g)/N,np.arange(N+1)); vv=-np.arange(n+1)[:,None]*(sleeve/n); k=n-cuffrows; full=np.c_[ids,ids[:,:1]]; S.grid('sleeve'+q,full[:k+1],uu[:k+1],vv[:k+1],flip=s>0); rows[q]=ids
        if cuffrows: S.grid('cuff'+q,full[k:],uu[k:],vv[k:],flip=s>0,p=wrist/send)
        if n>16: S.stays(ids[4:k+2],5,sleeve/n*5*.6)
    c0=(nc-1)//2; k=int(inn.sum()-1)//2; ring=np.r_[fi[-1][c0:c0+k+2],last[c0+k:c0-k-1:-1],fi[-1][c0-k-1:c0]]; W=np.vstack(S.X)[ring]; out=_unit((W-[0,0,zn])*[1,1,0]); l=np.r_[0,np.cumsum(np.linalg.norm(W-np.roll(W,-1,0),axis=1))]
    if collar and vneck:      # the band runs along the V: its rows go toward the middle in front and up behind
        t=_step(W[:,2],zn-.030,zn-.002)[:,None]*(W[:,1]<=.02)[:,None]+(W[:,1]>.02)[:,None]; di=_unit(np.c_[-np.sign(np.round(W[:,0],6))*fd,0*W[:,0],0*W[:,0]+nx])*(1-t)+_unit(np.c_[-out[:,:2]*.35,1+0*W[:,0]])*t; ci=np.vstack([ring[None],S.points([W+_unit(di)*crow*r+[0,-.0015*r,0]*(1-t) for r in range(1,collar+1)])]); S.grid('collar',np.c_[ci,ci[:,:1]],l,np.arange(collar+1)[:,None]*crow,shaped=.99)
    elif collar: ci=np.vstack([ring[None],S.points([W-out*.0035*r+[0,0,crow*r] for r in range(1,collar+1)])]); S.grid('collar',np.c_[ci,ci[:,:1]],l,np.arange(collar+1)[:,None]*crow,p=np.linspace(neckfit,neckfit*cols,collar+1)[:,None])
    else: ci=ring[None]
    X=np.vstack(S.X); n=len(X); z=X[:,2]; a=_step(z,h[2]+.02,h[2]+d['spine']+.055); b=_step(z,ch[2]-.06,ch[2]+.09); W={'hips':1-a,'spine':a*(1-b),'chest':a*b}; msk=np.full(n,_bits(TRUNK,SEAT)); msk[T[:len(T)//3].ravel()]|=_bits(THIL,THIR); pin=np.zeros(n); off=off+.007*(1-_step(z,h[2]+.07,h[2]+.12)); i=np.r_[fi.ravel(),bi.ravel(),nb]
    for s,q in ((1,'L'),(-1,'R')):
        J=K['arm'+q]; l=(X-J[:3,3])@-J[:3,2]; w_=np.zeros(n); w_[i]=.55*_step(s*X[i,0],d['sx']-.055,xe+.03); r=rows[q]; w_[r[1:]]=np.maximum(_step(np.arange(1,len(r)),-3,5)[:,None],.5); w_[r[0]]=np.maximum(w_[r[0]],.42*_step(X[r[0],2],za-.02,za+.05)+.12); f=_step(l,d['up']-.05,d['up']+.05)*(w_>.6)
        for k in ('hips','spine','chest'): W[k]=W[k]*(1-w_)
        W['arm'+q]=w_*(1-f); W['fore'+q]=w_*f; m=_bits(ARML,FOREL) if s>0 else _bits(ARMR,FORER); msk[r[1:].ravel()]=m; msk[r[:7].ravel()]|=_bits(TRUNK); msk[i[s*X[i,0]>0]]|=m
        if cuffrows: pin[r[-cuffrows:].ravel()]=.12
    pin[ci.ravel()]=.10; return S,W,msk,off,pin,bind

# ================= the sock =================
MUSTARD='#d9a11e'
def _loops(t,wide=.115,high=.80):
    """the way of the yarn in plain knitting; t: stitches. returns shift along the row (in stitches), up (in rows) and out (-1..1, purl side)"""
    a=2*np.pi*t; return wide*np.sin(2*a),-high*np.cos(a),np.cos(2*a)
def _sockrings(k,shaft=.135,tip=.020):
    """the sock as rings: top/front point, sole/back point (y,z), half width, shift toward the little toe; three parts: leg, turn of the heel, foot"""
    n=int(round(shaft/.0088)); z=np.linspace(shaft,.018,n); g=np.clip(z-.045,0,1); leg=list(zip(-.0425-.05*g,z,.0435+.05*g,z,.0425+.04*g,0*g))
    g=np.linspace(0,1,9)[1:-1]; f=lambda q:np.interp(g,np.linspace(0,1,len(q)),q); turn_=list(zip(f([-.0425,-.0440,-.0480,-.0540,-.0620]),f([.018,.008,.001,-.005,-.011]),f([.0435,.0510,.0570,.0510,.0290]),f([.018,-.012,-.040,-.0620,-.0695]),f([.0425,.0415,.0400,.0385,.0370]),0*g))
    m=21; y=np.linspace(0,1,m); q=lambda *v:np.interp(y,[0,.15,.35,.55,.70,.82,.92,1.],v); e=-.174-tip; foot=list(zip(np.interp(y,[0,1],[-.062,e]),q(-.0125,-.0185,-.0265,-.0315,-.0340,-.0375,-.0440,-.0550),np.interp(y,[0,.12,1],[.029,-.004,e]),q(-.0695,-.0700,-.0700,-.0700,-.0700,-.0700,-.0670,-.0565),q(.0370,.0360,.0390,.0490,.0530,.0490,.0385,.0235),q(0,.001,.0045,.003,.000,-.003,-.006,-.009)))
    return np.array(leg+turn_+foot)*k,n,len(turn_)
def _sock(P,s,q,color=MUSTARD,N=40,Nst=48,H=.0042,yr=.00125):
    """a hand-knitted sock worn inside out: the purl side with its ripples is outside, so are the ridges of heel and toe and the loose ends of the yarn. One spot of the sole is darned.
    N: columns of the cloth, Nst: stitches round, H: height of a row, yr: radius of the yarn"""
    d=P.spec; k=d['foot']; O=P.fk({})['foot'+q][:3,3]; R,nl,nt=_sockrings(k); a=np.arange(N)/N*2*np.pi; S=Sew(); X=[]; rnd=np.random.default_rng(77+s)
    for y0,z0,y1,z1,w,cx in R: c=np.array([(y0+y1)/2,(z0+z1)/2]); v=np.array([y0,z0])-c; X.append(np.c_[np.sin(a)*w+s*cx,c[0]+v[0]*np.cos(a),c[1]+v[1]*np.cos(a)])
    ids=S.points(np.array(X)+O); j=np.arange(1-N//4,N//4); ids[-1,N//2-j]=ids[-1,j%N]; n=len(R); S.grid('sock',np.c_[ids,ids[:,:1]],np.arange(N+1)*.0082,-np.arange(n)[:,None]*.0085,flip=True,shaped=1.035); S.stays(ids[3:nl+2],4,.0085*4*.60)      # the toe is closed flat: top and sole are sewn together
    V=np.vstack(S.X)-O; f=_step(-V[:,2]-.35*V[:,1],-.025*k,.030*k); f[ids[:nl-2]]=0; t=_step(-V[:,1],.090*k,.125*k)*f; big=_step(-s*V[:,0],.004*k,.022*k)*_step(-V[:,1],.112*k,.142*k)*t; pin=.05*f; pin[ids[:5]]=.25; pin[ids[5:8]]=.05
    c=Cloth(P,'sock'+q,S,{'shin'+q:1-f,'foot'+q:f-t,'toes'+q:t-big,'toe1'+q:big},_bits(SHIL,FOOL) if s>0 else _bits(SHIR,FOOR),.0032,pin,{},kb=.30,kd=.3,mu=.3,uneven=.06,g=.0001,fit=260); dark=mix(color,'#6b3f06',.46); c.skin(fabric('wool',mix(color,'#4a2c05',.62),scale=12.),.003)
    # the knitting: rows round the leg and the foot; on the heel they meet along a slanting line, as in a sock with a turned heel
    L=np.linalg.norm(np.diff(c.X[np.c_[ids,ids[:,:1]]],axis=0),axis=2); m=9; T=np.arange(Nst*m+1)/m; col=T/Nst*N; J=np.arange(N+1); u=np.arange(len(T)); base=.0014; A,B=[],[]; ia,ib=nl-1,nl+nt; cuff=.030*k
    def row(i,w=slice(None),sp_=None,rib=0.):      # one length of yarn at row position i (rows of the cloth) over the stitches T[w]
        t=T[w]; x,y,z=_loops(t); i=np.broadcast_to(i,t.shape); sp_=np.interp(col[w],J,L[min(int(i.mean()),n-2)]) if sp_ is None else sp_; g=np.where(np.floor(t)%2<1,1,-1)*rib; return np.clip(i+y*H/sp_*(1+.12*np.sin(t*2.3+i)),0,n-1.001),(col[w]+x*N/Nst)%N,base+yr*z*(1-rib+rib*g)+g*yr*.9
    way=np.r_[0,np.cumsum(L.mean(1))]; at=lambda l:np.interp(l,way,np.arange(n)); l0,l1,l2,l3=.0022,way[ia]-H*.5,way[ib]+H*.5,way[-1]-.0030
    for l in np.linspace(l0,l1,int(round((l1-l0)/H))+1): A.append(row(at(l),rib=float(l<cuff)))
    for l in np.linspace(l2,l3,int(round((l3-l2)/H))+1): (A if l<l3-.046*k else B).append(row(at(l)))
    cum=np.vstack([np.zeros(N+1),np.cumsum(L[ia:ib],0)]); ci=np.stack([np.interp(col,J,g) for g in cum]); tot=ci[-1]; mid=[]
    def place(want): g=np.clip((ci<=want).sum(0)-1,0,len(cum)-2); return ia+g+np.clip((want-ci[g,u])/(ci[g+1,u]-ci[g,u]+1e-9),0,1),(ci[g+1,u]-ci[g,u])
    for b in range(60):
        D=(b+.6)*H; ok=D<tot/2-.1*H
        if not ok.any(): break
        for want in (D,tot-D):
            pos,sp_=place(want); e=np.flatnonzero(np.diff(np.r_[False,ok,False].astype(int)))
            for a0,a1 in zip(e[::2],e[1::2]):
                if a1-a0>m: w=slice(a0,a1); (B if b>1 else A).append(row(pos[w],w,sp_[w]))
    c.yarn(A,yr,fibre(color,.22,.12),name='knit',piece='sock'); c.yarn(B,yr,fibre(dark,.22,.12),name='knit2',piece='sock'); c.stitches=sum(len(r[0]) for r in A+B)//m
    # ridges: a thick overcast seam across the toe, crossed stitches along the turn of the heel
    e=np.linspace(-N/4+.3,N/4-.3,60); c.yarn([(np.full(60,n-1.05),e%N,.0016)],.0020,fibre(mix(color,'#6a3f08',.35),.2,.1),name='ridge',piece='sock'); O_=[]
    for j in np.linspace(-N/4+.6,N/4-.6,26)+rnd.normal(0,.22,26): t=np.linspace(0,1,7); r=n-1.05-.95*np.abs(1-2*t)*rnd.uniform(.5,1.15); up=(j-.45+.9*t)%N; dn=(N/2-(j-.45+.9*t))%N; O_.append((r,np.where(t<=.5,up,dn),.0030+.0012*np.sin(np.pi*t)))
    pos,_=place(tot/2); i0=np.flatnonzero(tot>5*H)
    for w in i0[::max(1,int(m*1.05))]:
        for g in (-1,1): t=np.linspace(-1,1,5); O_.append((pos[w]+t*.55*rnd.uniform(.8,1.2),(col[w]+g*t*.62)%N,.0026+.0010*(1-t*t)))
    c.yarn(O_,.00100,fibre(mix(color,'#fff0c8',.05),.35,.12),ply=2,name='seam',piece='sock')
    # the darned spot under the ball of the foot, woven with wool from mother's cardigan
    D_=[]; jc=N/2+s*3.0
    for g in range(13): t=np.linspace(-1,1,44); x=(g-6)/6.; l=np.sqrt(max(.10,1-.9*x*x))*rnd.uniform(.94,1.06); w=t*l*6*np.pi+g*np.pi; D_.append((n-10.2+x*2.7+.05*np.sin(t*9+g),jc+t*3.6*l,.0034+.0008*np.sin(w))); D_.append((n-10.2+t*2.9*l,jc+x*3.3+.05*np.sin(t*8+g),.0034-.0008*np.sin(w)))
    c.yarn(D_,.00105,fibre(OAT,.2,.15),ply=2,name='darn',piece='sock')
    # loose ends at the corners of the toe, on the heel, at the cuff and in the middle of the foot
    on=lambda x:pos[np.argmin(np.abs(col-N*x))]; e=np.array([[n-1.1,-N/4+.4],[n-1.1,N/4-.4],[on(.29),N*.29],[on(.71),N*.71],[.6,N*.46],[n-14.,N*.36]]); out=[[-.5,.6,.8],[.7,.5,.7],[.3,.5,.8],[-.5,.2,.8],[.5,.8,.6],[.2,.9,.5]]
    c.hang(*c.on_grid('sock',e[:,0],e[:,1]%N),out,[.060,.034,.030,.044,.050,.022],yr*.92,fibre(color,.2,.15),crimp=.0019,wave=.0088,stiff=1.1,seed=5+s)
    for co,m_ in ((color,1),(dark,0)): tip=lambda p:p[:,1]<O[1]-.150*k; heel=lambda p:(p[:,2]<O[2]+.004*k-(p[:,1]-O[1])*.2)&(p[:,1]>O[1]-.012*k); c.fuzz(5600 if m_ else 2200,.0055,.00014,mix(co,'#fff0c0',.08),7+m_,h=.0022,lift=.8,spread=.9,vary=.3,name='halo',keep=(lambda p:~(tip(p)|heel(p))) if m_ else (lambda p:tip(p)|heel(p)))
    return c

# ================= the clothes of father =================
GREY='#75767c'
def _grey_legs(c,sides='LR',n=9000):
    """cuffs, side seams and fuzz of the sweatpants. n: fibres"""
    g=GREY; c.skin(fabric('wool',g,scale=7.,bump=.5,tone=.5,mottle=.35),.006); dark=mix(g,'#33343a',.45); light=mix(g,'#ffffff',.35)
    for q in sides:
        c.ribs('cuff'+q,34,.0021,mix(g,'#5c5d63',.35)); R=c.patch['leg'+q]['R']; i=np.linspace(0,R-1.6,40); c.yarn([(i,np.full(40,20.),-.0002)],.0011,fibre(dark,.2,.1),ply=1,name='side',piece='leg'+q)
        for e in (-.38,.38): c.stitches('leg'+q,i,20+e,light,size=.0048,gap=.0036,r=.00048,h=.0006,seed=3+int(e*10))
        c.stitches('leg'+q,np.full(50,R-1.5),np.linspace(0,c.patch['leg'+q]['C']-1.01,50),light,size=.0046,gap=.0034,r=.00048,h=.0006,seed=8)
    c.fuzz(n,.0046,.00021,mix(g,'#ffffff',.10),71,spread=.8,curl=1.,lift=.55,vary=.35,clump=.25); return c
def _sweatpants(P):
    """grey sweatpants: ribbed cuffs (the left one pushed up, so that the sock shows), drawstring, side seams, a patch on the seat"""
    c=_grey_legs(Cloth(P,'trousers',*_trousers(P,end=(.150,.026),cuffs=(.335,.25),cuffrows=6,slack=.975,bag=.07,grip=.20)),n=15000); c.applique('seat',8.0,46.6,.034,.030,-9,fabric('wool','#6b6660',scale=9.,bump=.5),'#7d776f','#d9cdb4',seed=4)
    f,st=c.on_grid('band',[2.4,2.4],[1.3,78.7]); c.hang(f,st,[[.25,0,.9],[-.2,0,.9]],[.205,.178],.0021,fibre('#d8d3c6',.15,.12),stiff=.30,seed=3,over=c,knot=.0048,name='string'); return c
def _tshirt(P,under):
    """a white T-shirt, washed many times: ribbed collar, double hems, a tear on the shoulder closed by hand"""
    w='#ebe7dd'; c=Cloth(P,'shirt',*_top(P),over=[under]); c.skin(fabric('cloth',w,scale=7.),.004); sh=mix(w,'#a59d8c',.45); n=c.patch['collar']['C']-1; e=np.linspace(0,n-.01,60); c.ribs('collar',74,.00125,mix(w,'#b9b2a2',.12),h=.0002); c.yarn([(np.full(60,.15),e,.0004)],.0011,fibre(mix(w,'#b9b2a2',.3),.1,.1),ply=1,name='seam',piece='collar')
    M=c.patch['body']['C']-1; e=np.linspace(0,M-.01,90)
    for k in (1.35,1.95): c.stitches('body',np.full(90,k),e,sh,size=.0036,gap=.0022,r=.0004,h=.0005,wild=.12,seed=int(k*9))
    for q in 'LR':
        R,C=c.patch['sleeve'+q]['R'],c.patch['sleeve'+q]['C']-1; e=np.linspace(0,C-.01,60); c.yarn([(np.full(60,.25),e,-.0003)],.0010,fibre(sh,.1,.1),ply=1,name='arm',piece='sleeve'+q); c.stitches('sleeve'+q,np.full(60,.85),e,sh,size=.0036,gap=.0022,r=.0004,h=.0005,wild=.12,seed=5)
        for k in (R-2.35,R-2.9): c.stitches('sleeve'+q,np.full(60,k),e,sh,size=.0036,gap=.0022,r=.0004,h=.0005,wild=.12,seed=6)
    b=c.patch['back']; i=np.linspace(b['R']*.50,b['R']*.50+2.6,20); c.stitches('back',i,np.linspace(b['C']*.27,b['C']*.27+1.6,20),'#4c5a4a',size=.0060,gap=.0046,r=.0008,h=.0012,cross=.0085,wild=.35,seed=12,name='mend')
    c.fuzz(9000,.0038,.00016,'#f6f3ec',72,spread=.9,curl=1.1,lift=.5,vary=.2,clump=.2); return c

# ================= the clothes of mother =================
OAT='#cdb894'; GREEN='#2f4a3a'; CREAM='#f0e6d0'; SLIP='#8a7b6c'      # her wool, trousers, shirt, slippers
def _knit(c,pieces,color,W=.0112,H=.0084,r=.0024,face=1,rib=(),ply=2,base=.0016,name='knit',seed=0):
    """real knitting on a garment: every stitch is a loop of twisted yarn. pieces: names, one after the other with rows that go on; W,H: size of a stitch in the flat pattern, r: radius of the yarn, face: 1 the smooth side with its V, -1 the purl side; rib: pieces with ribbing"""
    m=9; runs=[]
    for g in pieces:
        p=c.patch[g]; U,V=p['u'],p['v']; v0,v1=sorted((V.min(),V.max())); k0=int(math.ceil(v0/H-.5)); 
        for k in range(k0,int(math.floor(v1/H-.5))+1):
            v=(k+.5)*H; a=V[:,V.shape[1]//2]; i=int(np.argmin(np.abs(a-v))); w=U[i,-1]-U[i,0]; mid=(U[i,0]+U[i,-1])/2; n=int(math.ceil(w/W/2))*2; t=np.arange(n*m+1)/m; x,y,z=_loops(t); q=np.where(np.floor(t)%2<1,1.,-1.) if g in rib else 1.; u=mid+(t-n/2+x*.95)*W; vv=np.clip(v+y*H*(1+.10*np.sin(t*2.1+k*1.7+seed)),v0+1e-5,v1-1e-5 if c.ring(g) else 9.); f,st,ok=c.on_pattern(g,np.clip(u,U[i,0]+1e-5,U[i,-1]-1e-5) if c.ring(g) else u,vv)      # rows go on from one piece to the next without a gap
            h=base-r*.95*z*face*q+(r*.55*q if g in rib else 0.)+0*t; ok=ok|(c.ring(g)&(u>U[i,0]-W)&(u<U[i,-1]+W)); e=np.flatnonzero(np.diff(np.r_[False,ok,False].astype(int)))
            for a0,a1 in zip(e[::2],e[1::2]):
                if a1-a0>m//2: runs.append((f[a0:a1],st[a0:a1],h[a0:a1]))
    c.yarn(runs,r,fibre(color,.30,.12),ply=ply,turn=7.5,name=name); return sum(len(q[0]) for q in runs)//m
def _buttons(c,piece,i,j,color,r=.0105,thick=.0042,h=.004,thread_='#e9dfc8'):
    """sewn-on buttons with four holes. i,j: rows and columns on the piece"""
    f,st=c.on_grid(piece,np.asarray(i,float),np.asarray(j,float)); n=len(f); R=Ride(c,f,st); O,T,B,N=R.frame(c); a=np.arange(28)/28*2*np.pi; ring=lambda q,z:np.c_[q*np.cos(a),q*np.sin(a),np.full(28,z)]; t=thick; V=np.vstack([ring(r*.9,0),ring(r,t*.3),ring(r,t*.7),ring(r*.93,t),ring(r*.78,t),ring(r*.70,t*.72),ring(r*.02,t*.70)]); k=np.arange(28); k1=(k+1)%28; F=np.vstack([np.stack([k+28*q,k1+28*q,k1+28*(q+1),k+28*(q+1)],1) for q in range(6)])
    P=O[:,None]+T[:,None]*V[None,:,:1]+B[:,None]*V[None,:,1:2]+N[:,None]*(V[None,:,2:]+h); RP=Ride(c,f,st,P); o=mesh(c.name+'_buttons',P.reshape(-1,3),np.vstack([F+q*len(V) for q in range(n)]),mat('wood',color,scale=16.,bump=.3),c.P.root)
    def go(c): o.data.vertices.foreach_set('co',RP.at(c).astype(np.float32).ravel()); o.data.update()
    c.rider.append(go); S_=[]
    for g in (-1,1): x=np.linspace(-1,1,8)*r*.30; S_.append(np.c_[x,g*x,h+t*.72+.0016*np.cos(np.linspace(-1.4,1.4,8))])
    L=np.array(S_); P=(O[:,None,None]+T[:,None,None]*L[None,...,:1]+B[:,None,None]*L[None,...,1:2]+N[:,None,None]*L[None,...,2:]).reshape(n*2,8,3); c.hairs(Ride(c,np.repeat(f,2),np.repeat(st,2,0),P),.00085,8,fibre(thread_,.1,.1),'buttonthread'); return o
class Flap(Soft):
    """a stiff piece (collar) carried by the skeleton that always lies on top of other cloths"""
    def __init__(s,P,name,X,F,U,W,over,gap=.004): s.over=over; s.gap=gap; Soft.__init__(s,P,name,X,F,U,W); s.nb=sp.csr_matrix((np.ones(F.size),(F.ravel(),np.roll(F,-1,1).ravel())),shape=(len(X),)*2); s.nb=s.nb+s.nb.T; s.nb=sp.diags(1/np.maximum(1,np.asarray(s.nb.sum(1)).ravel()))@s.nb
    def follow(s,M,B,down,fl):
        x=s.carried(M); x0=x.copy()
        for o in s.over:
            for _ in range(3): d,j=o.near_points(x); h=((x-o.V[j])*o.N[j]).sum(1); u=np.clip(s.gap-h,0,.05)*(d<.06); u=np.maximum(u,(s.nb@u)*.9); x=x+o.N[j]*u[:,None]
        s.x=x; s.fine(); s.redress()
def _blouse(P,over=()):
    """what one sees of the cream shirt: its front in the neck hole with a button border, and the pointed collar that lies on the cardigan"""
    d=P.spec; w=d['sx']/.140; h=P.fk({})['chest'][:3,3]; z=d['neck']; t2=np.linspace(z-.185,z+.006,26); g=lambda *a:np.interp(t2,[z-.185,z-.135,z-.095,z-.062,z-.036,z-.012,z+.006],a)*w
    X,F,U=_tube(h+np.c_[0*t2,np.interp(t2,[z-.185,z-.04,z],[.004,.004,.001]),t2][::-1],g(.120,.122,.120,.096,.066,.057,.0555)[::-1],g(.088,.086,.078,.068,.061,.0565,.055)[::-1],40,(0,0)); m=fabric('cloth',CREAM,scale=7.,mottle=.12); b=Soft(P,'blouse',X,F,U,{'chest':1.}); b.skin(m,.003); b.fuzz(1600,.0034,.00014,'#fbf5e6',81,spread=.9,lift=.5,keep=lambda p:p[:,1]<h[1])
    sh=mix(CREAM,'#a3977c',.5); q=lambda x,z_:np.array([x,h[1]-.2,h[2]+z_])
    for x in (-.0105,.0105): zz=np.linspace(z-.020,z-.165,30); f,st=b.near(np.c_[np.full(30,x),np.interp(zz,t2,h[1]-g(.088,.086,.078,.068,.061,.0565,.055)),h[2]+zz]); b.yarn([(f,st,.0002)],.0006,fibre(sh,.1,.1),ply=1,name='border')
    n,k=46,9; phi=np.linspace(-math.radians(171),math.radians(171),n); T=np.linspace(0,1,k); fr=_step(np.abs(phi),math.radians(95),math.radians(168)); Y=[]      # the collar: up from the neck, over, and down to two points
    for a,q_ in zip(phi,fr):
        r0=.0545*w; dr=np.array([math.sin(a),math.cos(a),0.]); wide=.026+.020*q_; out=np.array([.004,.0075,.0105,.0150,.0215,.0290,.0370,.0445,.0520])*wide/.034; up=np.array([.004,.0135,.0175,.0170,.0125,.0070,.0010,-.0050,-.0110])*np.r_[1,1,1,1,1,np.full(4,1.)]-np.array([0,0,0,0,.002,.006,.012,.019,.027])*q_*1.15; side=np.array([math.cos(a),-math.sin(a),0.])*np.sign(a)*q_*np.linspace(0,.010,k)[:,None]*-.4; Y.append(h+[0,.002,z-.006]+dr*(r0+out[:,None])+np.outer(up,[0,0,1.])+side)
    Y=np.array(Y); i=np.arange(n*k).reshape(n,k); F=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4); u=np.broadcast_to(np.linspace(0,.36,n)[:,None],(n,k)); v=np.broadcast_to(np.linspace(0,.055,k)[None],(n,k)); G=lambda a:np.stack([a[:-1,:-1],a[1:,:-1],a[1:,1:],a[:-1,1:]],-1).reshape(-1,4)
    c=Flap(P,'collar',Y.reshape(-1,3),F,np.stack([G(u),G(v)],-1),{'chest':1.},[b,*over]); c.skin(fabric('cloth',mix(CREAM,'#ffffff',.25),scale=7.,mottle=.12),.0026); c.follow(P.fk({}),None,None,None); f=lambda P_:c.near(P_)
    e=np.vstack([c.x.reshape(n,k,3)[1,1:-1],c.x.reshape(n,k,3)[1:-1,-1]*.88+c.x.reshape(n,k,3)[1:-1,-2]*.12,c.x.reshape(n,k,3)[-2,1:-1][::-1]]); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(e,axis=0),axis=1))]; S_=[]; x=.003
    while x<l[-1]-.006: tt=np.linspace(x,x+.0036,5); a,st=c.near(np.stack([np.interp(tt,l,e[:,q]) for q in range(3)],1)); S_.append((a,st,.0002+.0006*np.sin(np.linspace(0,np.pi,5)))); x+=.0060
    c.yarn(S_,.00045,fibre(sh,.15,.1),ply=1,name='edge'); c.fuzz(1500,.0032,.00014,'#fbf5e6',82,spread=.9,lift=.5); return b,c
def _cardigan(P,under):
    """oatmeal cardigan, knitted: ribbed hem and cuffs, a button border along the V, wooden buttons, a felt patch on one elbow"""
    c=Cloth(P,'cardigan',*_top(P,C=.90,M=82,hem=-.080,arm=.116,nx=.052,fd=.130,bd=.012,slope=.030,p=4,sleeve=.372,send=.215,wrist=.165,ab=48.,collar=4,crow=.0075,off=.010,cuffrows=5,hemrows=5,hemg=.90,vneck=True),over=[under],kb=.22,uneven=.04,gap=.008); c.skin(fabric('wool',mix(OAT,'#4a3a26',.50),scale=9.),.005)
    k='body','front','back','sleeveL','sleeveR'; n=_knit(c,k,OAT); n+=_knit(c,('hem','cuffL','cuffR'),OAT,rib=('hem','cuffL','cuffR'),name='ribs'); c.knots=n; b=c.patch['body']; R=b['R']-1; L=[]; M=b['C']-1
    for q in range(6): x=(q-2.5)*.62; L.append((np.linspace(0,R+.0,60),np.full(60,x%M),.0050+.0010*(q%2)))
    c.yarn(L,.0028,fibre(mix(OAT,'#ffffff',.10),.12,.12),ply=2,turn=5.,name='border',piece='body'); h=c.patch['hem']; c.yarn([(np.linspace(0,h['R']-1.01,20),y,z) for _,y,z in [(0,a[1][:20],a[2]) for a in L]],.0028,fibre(mix(OAT,'#ffffff',.10),.12,.12),ply=2,turn=5.,name='border2',piece='hem')
    q=c.patch['collar']; e=np.linspace(0,q['C']-1.001,170); c.yarn([(np.full(170,x),e,.0040+.0010*(i%2)) for i,x in enumerate((.35,1.05,1.75,2.45,3.15,3.75))],.0028,fibre(mix(OAT,'#ffffff',.10),.12,.12),ply=2,turn=5.,name='band',piece='collar')
    _buttons(c,'body',np.linspace(2.2,R-1.2,4),np.full(4,.0+.2),'#6d4a30',r=.0125,h=.0085); _buttons(c,'hem',[2.6],[.2],'#6d4a30',r=.0125,h=.0085)
    s_=c.patch['sleeveR']; c.applique('sleeveR',17.,s_['C']*.70,.030,.037,6,fabric('wool','#5b4a3c',scale=9.,bump=.5),'#665546','#e4d6b8',h=.0075,seed=9,sq=2.5); c.fuzz(9500,.0075,.00015,mix(OAT,'#ffffff',.22),83,spread=.9,curl=1.2,lift=.7,vary=.2,h=.003); return c
def _green_legs(c,sides='LR',n=7000):
    """seams, hems and fuzz of the green trousers"""
    c.skin(fabric('wool',GREEN,scale=9.,bump=.45,tone=.35),.005); dark=mix(GREEN,'#0c1410',.4); light=mix(GREEN,'#c9d6bf',.35)
    for q in sides: R=c.patch['leg'+q]['R']; i=np.linspace(0,R-1.1,40); c.yarn([(i,np.full(40,20.),-.0002)],.0010,fibre(dark,.2,.1),ply=1,name='side',piece='leg'+q); c.stitches('leg'+q,i,20.42,light,size=.0046,gap=.0036,r=.00045,h=.0006,seed=3); e=np.linspace(0,c.patch['cuff'+q]['C']-1.01,60); c.stitches('cuff'+q,np.full(60,.35),e,light,size=.0046,gap=.0040,r=.00045,h=.0006,seed=5)
    c.fuzz(n,.0042,.00019,mix(GREEN,'#8fa58f',.22),84,spread=.8,curl=1.,lift=.5,vary=.35,clump=.25); return c
def _slacks(P):
    """dark green trousers with plain hems"""
    return _green_legs(Cloth(P,'trousers',*_trousers(P,waist=.062,girth=.84,wgirth=.74,M=76,crotch=-.130,thigh=.51,knee=.43,ankle=.37,cuff=.365,slack=1.0,cuffrows=2,bag=.08,end=(.030,.030),grip=0.),kb=.16),n=12000)
def _slipper(P,s,q,t=.0105):
    """a flat slipper of grey-brown felt, open at the heel, sewn with blanket stitches. t: thickness of the sole"""
    k=P.spec['foot']; o=P.add('slipper'+q,link(bpy.data.objects.new('slipper'+q,None),P.j['foot'+q])); z=-.0695*k; f=lambda *v:np.array(v); C=[(.000,.068),(.030,.058),(.043,.026),(.0425,-.020),(.050,-.070),(.056,-.115),(.045,-.158),(.016,-.183),(-.018,-.188),(-.046,-.170),(-.055,-.125),(-.0455,-.075),(-.0385,-.025),(-.041,.028),(-.029,.059)]      # outline, + = little toe
    E=bez([(s*x*k,y*k,0) for x,y in C],96,closed=True)[:,:2]; E=E[:-1] if np.allclose(E[0],E[-1]) else E; n=len(E); T=np.roll(E,-1,0)-np.roll(E,1,0); T=_unit(T); N_=np.c_[T[:,1],-T[:,0]]; N_=N_ if ((E-E.mean(0))*N_).sum()>0 else -N_; ccw=np.sign((T[:,0]*N_[:,1]-T[:,1]*N_[:,0]).mean())
    ring=lambda d,zz:np.c_[E+N_*d,np.full(n,zz)]; V=np.vstack([ring(-.034*k,z-t),ring(-.002,z-t),ring(.001,z-t*.75),ring(.001,z-t*.25),ring(-.002,z),ring(-.034*k,z+.0005)]); i=np.arange(n); j=(i+1)%n; F=np.vstack([np.stack([i+n*a,j+n*a,j+n*(a+1),i+n*(a+1)],1) for a in range(5)]); F=F if ccw<0 else F[:,::-1]
    cap=[list(range(n)),list(range(5*n,6*n))]; cap=[cap[0] if ccw>0 else cap[0][::-1],cap[1][::-1] if ccw>0 else cap[1]]; F=[list(a) for a in F]+cap; dark=mix(SLIP,'#3a2f27',.42); so=mesh('sole',V,F,mat('wool',dark,scale=8.,bump=.5),o); _nap(P,so,1500,.0036,mix(dark,'#ffffff',.08),91+s,keep=lambda p:p[:,2]<z-.001)
    # the upper: ribs go from the edge of the sole up to a ridge in the middle; in front they all meet, so the toe is closed
    y0,m,h=-.034*k,56,13; g0=np.flatnonzero(E[:,1]<y0); r0=np.flatnonzero(np.diff(g0)>1); g0=np.r_[g0[r0[0]+1:],g0[:r0[0]+1]] if len(r0) else g0; U=E[g0]-N_[g0]*.001; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(U,axis=0),axis=1))]; U=np.stack([np.interp(np.linspace(0,l[-1],m),l,U[:,g]) for g in (0,1)],1); hi=m//2+1; lo=E[np.argsort(E[:,1])]; mid=lambda y:.5*(np.interp(y,*lo[(lo[:,0]>-.012*k)][:,::-1].T)+np.interp(y,*lo[(lo[:,0]<-.012*k)][:,::-1].T))
    top=lambda y:np.interp(y/k,[-.165,-.145,-.110,-.075,-.055],[.0315,.0400,.0520,.0600,.0640])*k; ys=np.interp(U[:,1]/k,[-.155,-.034],[-.148,-.062])*k; R_=np.c_[mid(ys),ys,z+top(ys)]; t_=np.linspace(0,np.pi/2,h); P_=np.array([np.c_[U[:,0]+(R_[:,0]-U[:,0])*(1-math.cos(q)**.85),U[:,1]+(R_[:,1]-U[:,1])*(1-math.cos(q)**.85),z+.0005+(R_[:,2]-z)*math.sin(q)**.78] for q in t_])
    flat=P_.reshape(-1,3); _,first,w=np.unique(np.round(flat/4e-4).astype(int),axis=0,return_index=True,return_inverse=True); w=w.ravel(); X=flat[first]; g=w[np.arange(h*m).reshape(h,m)]; Q=np.stack([g[:-1,:-1],g[:-1,1:],g[1:,1:],g[1:,:-1]],-1).reshape(-1,4); Q=[[int(v) for i_,v in enumerate(q) if v!=q[i_-1]] for q in Q]; Q=[q for q in Q if len(set(q))==len(q)>2]
    nn=np.zeros_like(X)
    for q in Q:
        c_=np.cross(X[q[1]]-X[q[0]],X[q[2]]-X[q[0]])
        for v in q: nn[v]+=c_
    out=np.sign((nn*(X-[X[:,0].mean(),X[:,1].mean(),z])).sum()); Q=Q if out>0 else [q[::-1] for q in Q]; nn=_unit(nn*out); th=.0038; I=X-nn*th*.2; O_=X+nn*th*.8; N2=len(X); m_=mat('wool',SLIP,scale=8.,bump=.5,tone=.4)
    rim=np.r_[g[:,0],g[::-1,-1][1:]]; ed=[[int(a_),int(b_),int(b_)+N2,int(a_)+N2] for a_,b_ in zip(rim[:-1],rim[1:]) if a_!=b_]; u=mesh('upper',np.vstack([O_,I]),Q+[[v+N2 for v in q[::-1]] for q in Q]+ed,m_,o); _nap(P,u,3800,.0042,mix(SLIP,'#ffffff',.14),93+s,keep=lambda p:p[:,2]>z+.003); in_=np.r_[g[:,3],g[::-1,-4][1:]]
    ra=np.random.default_rng(6); yarn=mat('wool','#d9cbb0',scale=30.,bump=.3,tone=.3); rim=[v for i_,v in enumerate(rim) if i_==0 or v!=rim[i_-1]]; thread('hem',O_[rim]+nn[rim]*.0004,.0019,mat('wool',mix(SLIP,'#ffffff',.25),scale=30.,bump=.4),o)      # blanket stitches round the opening and round the sole
    from_=O_[rim]; ll=np.r_[0,np.cumsum(np.linalg.norm(np.diff(from_,axis=0),axis=1))]; tr=cKDTree(O_)
    for x in np.arange(.004,ll[-1]-.003,.0078): e=np.array([np.interp(x,ll,from_[:,q]) for q in range(3)]); d_,j_=tr.query(e+np.array([0,-.0078,0])); b1=O_[j_]; w=nn[tr.query(e)[1]]; thread('blanket',np.array([b1+nn[j_]*.0006,(b1+e)/2+w*.0014,e+w*.0020,e-w*.0030]),.00085,yarn,o,n=8)
    l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.vstack([E,E[:1]]),axis=0),axis=1))]; Q=np.vstack([E,E[:1]]); Nq=np.vstack([N_,N_[:1]]); x=0.
    while x<l[-1]-.004: x+=.0088*ra.uniform(.85,1.15); e=np.array([np.interp(x,l,Q[:,g]) for g in (0,1)]); w=np.array([np.interp(x,l,Nq[:,g]) for g in (0,1)]); w/=np.linalg.norm(w); thread('blanket',np.array([[*(e-w*.001),z+.0062],[*(e+w*.0022),z+.0030],[*(e+w*.0024),z-t*.5],[*(e+w*.0008),z-t*.86]]),.00085,yarn,o,n=8)
    rl=np.c_[Q+Nq*.0020,np.full(len(Q),z+.0004)]; thread('welt',rl,.0013,yarn,o); return o

# ================= only the feet =================
KID=dict(skin='#e9bd9c',blush='#d0705a',sx=.095,tx=.047,th=.24,sh=.215,wr=.018,thick=.64,hand=.6,foot=.655,hair='#0c0a0b',head=(.145,(.12,.12,.14)))
PYJAMA='#efe6d2'; SPRIG='#7f9481'
def _legging(P,sides,top,girth,ankle,cuff,end,slack=1.,cuffrows=3,off=.006,grip=.12,drow=.0105,m=40,N=48):
    """the lower part of trouser legs, from top metres above the ankle down to end (left, right); the same pieces and columns as in _trousers"""
    d=P.spec; S=Sew(); K=P.fk({}); own={}
    for s,q in sides:
        J=K['shin'+q][:3,3]; e_=end[0 if s>0 else 1]; cu=cuff[0 if s>0 else 1]; l0=d['sh']-top; l1=d['sh']-e_; long=(top-min(end))*slack; n=int(round(long/drow)); a=(np.arange(N)-m/2)/N*2*np.pi; an=max(ankle,cu+.03); X=[]; g=[]
        for r in range(n+1): l=l0+(l1-l0)*r/n; gi=np.interp(r/n,[0,.8,1],[girth,an,an]); g.append(gi); R=(gi+(cu-gi)*_step(r,n-cuffrows-3,n-cuffrows+1))/2/np.pi; X.append(J+[0,0,-l]+np.c_[s*np.cos(a)*R,s*np.sin(a)*R,0*a])
        ids=S.points(np.array(X)); full=np.c_[ids,ids[:,:1]]; u=np.outer(np.array(g)/N,np.arange(N+1)); v=-np.arange(n+1)[:,None]*long/n; k=n-cuffrows; S.grid('leg'+q,full[:k+1],u[:k+1],v[:k+1],flip=True); S.grid('cuff'+q,full[k:],u[k:],v[k:],flip=True,p=cu/an); S.stays(ids[2:k+2],5,long/n*5*.62); own[q]=ids
    X=np.vstack(S.X); n=len(X); W={}; msk=np.zeros(n,np.int64); pin=np.zeros(n); off=np.full(n,off)
    for s,q in sides: w=np.zeros(n); i=own[q]; w[i]=1.; W['shin'+q]=w; msk[i]=_bits(THIL,SHIL) if s>0 else _bits(THIR,SHIR); pin[i[:3]]=[[.6],[.3],[.1]]; pin[i[-cuffrows:]]=grip; _cuffring(P,s,q,end,cuff,cuffrows*drow,msk,off,i[-cuffrows-19:-cuffrows-2])
    return S,W,msk,off,pin,{}
def _pyjama_legs(c,sides='LR',n=2600):
    """hems of cream pyjamas with little embroidered sprigs"""
    c.skin(fabric('cloth',PYJAMA,scale=9.,mottle=.18),.0032); sh=mix(PYJAMA,'#a3977c',.5); q_=np.random.default_rng(12); Y=[]
    for q in sides:
        p=c.patch['leg'+q]; R,C=p['R']-1,p['C']-1; e=np.linspace(0,C-.01,60); [c.stitches('cuff'+q,np.full(60,k),e,sh,size=.0036,gap=.0028,r=.0004,h=.0005,seed=int(k*7),wild=.15) for k in (.25,.75)]
        for k in range(46):      # a sprig: a stem and three leaves of a few satin stitches
            i,j=1+(R-2)*((k*.6180)%1),C*((k*.7549+.2)%1); w=q_.uniform(0,6.28); ci,cj=c.across('leg'+q,i,j)[0],c.across('leg'+q,i,j,1)[1]
            for dx,dy,a in ((0,0,w),(.0034,.0030,w+.9),(-.0030,.0028,w-.9),(0,.0068,w)):
                x,y=dx*math.cos(w)-dy*math.sin(w),dx*math.sin(w)+dy*math.cos(w); t=np.linspace(-1,1,5)*q_.uniform(.0024,.0034); Y.append((q,np.clip(i+(y+t*math.cos(a))*ci,0,R-.01),np.mod(j+(x-t*math.sin(a))*cj,C-.001),.0003+.0007*np.cos(np.linspace(-1.4,1.4,5))))
        c.yarn([(i,j,h) for g,i,j,h in Y if g==q and np.ptp(j)<C/2],.00080,fibre(SPRIG,.25,.1),ply=2,name='sprig',piece='leg'+q)
    c.fuzz(n,.0034,.00014,'#fbf6ea',85,spread=.9,curl=1.1,lift=.5,vary=.2); return c
def feet(who='father',lying=True,slippers=False,parent=None,loc=(0,0,0),rot=(0,0,0)):
    """only the lower legs and feet, for the pictures in which nothing else is seen. who: 'father' (left foot in the mustard sock, right one bare), 'mother', 'child' (seven years old, bare, pyjama hems).
    lying: on the back, feet toward -Y, heels on the ground, soles to a camera at -Y; the root is on the ground under the heels, the legs go back to y=+0.3. Otherwise standing, facing -Y, the root between the ankles. slippers: mother's.
    Joints: shinL/R (lying: x -90, y = roll of the whole leg, + = toes toward +X, z = leg to the side), footL/R (x + = toes away from the shin, z + = toes toward +X, y = tilt), toesL/R (all toes together, or the tip of the sock), toe1L..toe5R (1 = big toe; x + = curled down). P.wiggle(...) moves the toes"""
    d=dict(father=DAD,mother=MOM,child=KID)[who]; P=Person('feet_'+who,d,parent,loc,rot); k=d['foot']; so=.0105 if slippers and who=='mother' else 0.; sides=((1,'L'),(-1,'R')); P.lying=lying; P.home=d['sh']+.0695*k+so; P.back=.0575*k+.0035
    for s,q in sides: _leg(P,s,q,'root',(s*(d['tx']+(.012 if lying else 0)),0,P.home)); _legshapes(P,s,q,False)
    for s,q in sides:
        if who=='father' and s>0: _shin(P,s,q); _sock(P,s,q)
        else: _barefoot(P,s,q,shin=min(.20,d['sh']*.8))
        if so: _slipper(P,s,q)
    if who=='father': _grey_legs(Cloth(P,'trousers',*_legging(P,sides,.300,.44,.35,(.335,.25),(.150,.026),slack=1.06,cuffrows=6,grip=.16)))
    elif who=='mother': _green_legs(Cloth(P,'trousers',*_legging(P,sides,.280,.42,.37,(.365,.365),(.030,.030),cuffrows=2,grip=0.),kb=.16))
    else: _pyjama_legs(Cloth(P,'pyjamas',*_legging(P,sides,.185,.30,.27,(.262,.262),(.022,.016),slack=1.03,cuffrows=2,grip=0.,off=.005,drow=.0085)))
    if so: P.slippers(True)
    P.feet_pose(not lying); P.bases['standing' if lying else 'lying']=P.state(); P.feet_pose(lying); P.bases['lying' if lying else 'standing']=P.state(); return P
def _doll(name,spec,head,parent,loc,rot):
    P=Person(name,spec,parent,loc,rot); _bones(P); _flesh(P); P.head=(head or (lambda h:_standin(P)))(P.j['neck']); return P
def father(head=None,parent=None,loc=(0,0,0),rot=(0,0,0)):
    """the father, 1.66 m standing, facing -Y, soles on z=0: white T-shirt, grey sweatpants, right foot bare, mustard sock inside out on the left foot. returns a Person (a Puppet).
    head: function head(parent) that builds the head at the neck joint; without it a plain stand-in is made. What it returns is kept in P.head.
    Joints (angles in degrees, all 0 = standing straight, limbs hang along -Z; limbs: x- = forward, x+ = backward, z = turn about their own length):
      hips (also moves the whole body: shift(hips=(dx,dy,dz))), spine, chest: x+ = bent forward, z+ = turned to his left; neck: x- = up, x+ = down, z+ = to his left
      armL/R: x -90 = forward, left y- and right y+ = to the side; foreL/R: x 0 ... -140 = elbow bends; handL/R: x- = fingers up, z = turn
      thighL/R: x- = forward; shinL/R: x 0 ... 150 = knee bends; footL/R: x+ = toes down; toesL/R: x- = toes up; toe1R ... toe5R (1 = big toe): x+ = curls
    Hands: hand(side,kind) with 'flat', 'relaxed', 'floor' (the wrist .040 above the ground), 'hold' (round a handle), 'pinch' (thumb and forefinger). What he holds hangs on the joints gripL/R.
    Ready poses: rest_pose, crawl, kneel, lie; then foot_up, school, sidestep, reach (wrist to a point), grasp (the grip to a point), step, knee, look, wiggle, pose (single angles), see there. now() gives the present pose for poses() and pose_mix() of shoot.py, here(p) a point of the stage as seen from him.
    floor: world height of the ground for the cloth (None = none). keep(name) in build() if a shot stays in an unusual pose"""
    P=_doll('father',DAD,head,parent,loc,rot); _bust(P); _arm(P,1,'L'); _arm(P,-1,'R'); _hands(P); _barefoot(P,-1,'R'); _shin(P,1,'L'); _sock(P,1,'L'); u=_sweatpants(P); _tshirt(P,u); return P._basis(stand=P.rest_pose,crawl=P.crawl,up=lambda:P.crawl().foot_up(1.),kneel=P.kneel,heels=lambda:P.kneel(sit=1.),lie=P.lie)
def mother(head=None,parent=None,loc=(0,0,0),rot=(0,0,0)):
    """the mother, 1.56 m standing: hand-knitted oatmeal cardigan over a cream shirt, dark green trousers, open felt slippers (P.slippers(False) takes them off, her feet are bare). Joints, hands and acting as in father(); both feet have toes toe1L ... toe5R"""
    P=_doll('mother',MOM,head,parent,loc,rot); _bust(P); up=P.spec['up']+.10
    for s,q in ((1,'L'),(-1,'R')): _arm(P,s,q,start=up,nap=1100); _barefoot(P,s,q); _slipper(P,s,q)
    _hands(P); u=_slacks(P); c=_cardigan(P,u); _blouse(P,[c]); P.slippers(True); return P._basis(stand=P.rest_pose,crawl=P.crawl,kneel=P.kneel,school=lambda:P.kneel(raise_='R'),heels=lambda:P.kneel(sit=1.),lie=P.lie)
