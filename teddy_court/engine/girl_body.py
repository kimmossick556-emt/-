"""girl_body.py - the girl of seven: felt body, cream pyjamas, her father's coat, her mother's scarf.
The clothes are really sewn: flat panels, seams, hems, buttons. Whenever a joint has moved, a small cloth solver of our own
(girl_body.cpp) lets them fall and fold again on the body, on the floor and on everything that was given to around()."""
import ctypes, hashlib, inspect
from toys import *
import felt
from scipy import sparse
from scipy.sparse.csgraph import connected_components

KEEP=CACHE+'/girl'; os.makedirs(KEEP,exist_ok=True); SOURCE=b''.join(open(HERE+f,'rb').read() for f in ('/girl_body.py','/girl_body.cpp'))
SKIN,CREAM,SPRIG,COAT,LINING,RED='#e9bd9c','#efe6d2','#7f9481','#1f1f23','#3a3134','#b3262e'      # black wool is never really black: it throws back 2 to 3 % of the light
unit=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
def step(a,b,x): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)
def length(P): return float(np.linalg.norm(np.diff(np.asarray(P,float),axis=0),axis=1).sum())
def arc(P,n):
    """n points at equal distances along a line of points"""
    P=np.asarray(P,float); L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]); s=np.linspace(0,L[-1],n); return np.stack([np.interp(s,L,P[:,k]) for k in range(3)],1)
def coons(bot,top,left,right):
    """a surface between four border lines: bot and top (c points), left and right (r points) -> r x c x 3"""
    r,c=len(left),len(bot); s=np.linspace(0,1,c)[None,:,None]; t=np.linspace(0,1,r)[:,None,None]
    return (1-t)*bot[None]+t*top[None]+(1-s)*left[:,None]+s*right[:,None]-((1-s)*(1-t)*bot[0]+s*(1-t)*bot[-1]+(1-s)*t*top[0]+s*t*top[-1])
_L=None
def lib():
    global _L
    if _L is None:
        src=HERE+'/girl_body.cpp'; so=KEEP+'/libgirlbody.so'; tmp=f'{so}.{os.getpid()}'
        if not os.path.exists(so) or os.path.getmtime(so)<os.path.getmtime(src): os.system(f'g++ -O3 -march=native -ffast-math -shared -fPIC {src} -o {tmp} && mv {tmp} {so}')
        _L=ctypes.CDLL(so)
    return _L

# ================= sewing =================
def sp(r,c,v,shape): return sparse.csr_matrix((np.broadcast_to(np.asarray(v,float),np.shape(r)).ravel(),(np.ravel(r),np.ravel(c))),shape=shape)
def halve(Q,uv,grids,nv):
    """one round of smoothing subdivision (Catmull-Clark). Q: faces (k,4), uv of their corners, grids: name -> (point numbers, face numbers, flipped)
    returns the matrix from the old to the new points and the new Q, uv, grids, number of points"""
    k=len(Q); fa=np.arange(k); a,b=Q.ravel(),np.roll(Q,-1,1).ravel(); f=np.repeat(fa,4); code=lambda x,y:np.minimum(x,y).astype(np.int64)*nv+np.maximum(x,y)
    K,inv,cnt=np.unique(code(a,b),return_inverse=True,return_counts=True); inv=inv.reshape(-1); ne=len(K); lo,hi=K//nv,K%nv; ee=np.arange(ne); D=sparse.diags; I=sparse.identity(nv,format='csr')
    face=sp(f,a,.25,(k,nv)); mid=sp(np.r_[ee,ee],np.r_[lo,hi],.5,(ne,nv)); beside=sp(inv,f,.5,(ne,k)); inner=cnt==2; edge=D(1-inner*.5)@mid+D(inner*.5)@(beside@face)
    val=np.bincount(np.r_[lo,hi],minlength=nv); nf=np.bincount(a,minlength=nv); rim=np.bincount(np.r_[lo[cnt==1],hi[cnt==1]],minlength=nv); inside=(rim==0)&(nf>0); line=(rim==2)&(nf>1); n=np.maximum(val,3).astype(float); av=1/np.maximum(val,1); af=1/np.maximum(nf,1)
    allm=sp(np.r_[lo,hi],np.r_[ee,ee],1.,(nv,ne))@mid; rimm=sp(np.r_[lo,hi],np.r_[ee,ee],np.r_[cnt==1,cnt==1].astype(float),(nv,ne))@mid; F_=sp(a,f,1.,(nv,k))@face
    vert=D(inside/n)@(D(af)@F_+2*D(av)@allm+D(n-3)@I)+D(line.astype(float))@(.5*I+.25*rimm)+D((~inside&~line).astype(float))@I
    E=nv+inv.reshape(k,4); C=nv+ne+fa; q=[];w=[]; c=uv.mean(1)
    for i in range(4): j,h=(i+1)%4,i-1; q.append(np.stack([Q[:,i],E[:,i],C,E[:,h]],1)); w.append(np.stack([uv[:,i],(uv[:,i]+uv[:,j])/2,c,(uv[:,i]+uv[:,h])/2],1))
    g={}
    for name,(G,Fn,flip) in grids.items():
        r,s=G.shape; H=np.zeros((2*r-1,2*s-1),int); e=lambda x,y:nv+np.searchsorted(K,code(x,y)); H[::2,::2]=G; H[1::2,::2]=e(G[:-1],G[1:]); H[::2,1::2]=e(G[:,:-1],G[:,1:]); H[1::2,1::2]=nv+ne+Fn
        N=np.zeros((2*r-2,2*s-2),int); o=(3,2,1,0) if flip else (0,1,2,3); N[::2,::2]=Fn+k*o[0]; N[::2,1::2]=Fn+k*o[1]; N[1::2,1::2]=Fn+k*o[2]; N[1::2,::2]=Fn+k*o[3]; g[name]=(H,N,flip)
    return sparse.vstack([vert,edge,face]).tocsr(),np.vstack(q),np.vstack(w),g,nv+ne+k

class Cloth:
    """one garment: panels (grids of points) that are sewn together, solved as crossing threads, drawn as thick smooth cloth"""
    def __init__(s,name): s.name=name; s.pn={}; s.n=0; s.same=[]; s.over=[]
    def panel(s,name,P,uv=None,bones=(),flip=False,part=0,rest=None,curve=None,bend=None,loose=False):
        """P: rows x columns x 3 points. uv: metres on the cloth (default: measured along the panel). bones: joints that carry it. part: number of its material.
        rest: the same grid in the shape it wants to have. curve, bend: as in finish(), for this panel only. loose: only the lengthwise threads (fringe)"""
        P=np.asarray(P,float); r,c=P.shape[:2]; R=P if rest is None else np.asarray(rest,float); G=np.arange(r*c).reshape(r,c)+s.n; s.n+=r*c
        if uv is None: u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(R,axis=1),axis=2).mean(0))]; v=np.r_[0,np.cumsum(np.linalg.norm(np.diff(R,axis=0),axis=2).mean(1))]; uv=np.stack(np.broadcast_arrays(u[None],v[:,None]),-1)
        s.pn[name]=dict(G=G,P=P,R=R,uv=np.asarray(uv,float),bones=bones,flip=flip,part=part,curve=curve,bend=bend,loose=loose); return G
    def sew(s,a,b,a1=None,b1=None):
        """join two lines of points. a1, b1: the next lines inside, so that the seam bends like the cloth beside it"""
        s.same.append((np.ravel(a),np.ravel(b)))
        if a1 is not None: s.over.append((np.ravel(a1),np.ravel(a),np.ravel(b1)))
    def finish(s,shear=30.,bend=40.,stretch=0.,curve=0.,levels=1):
        """close the seams and lay the threads. shear, bend, stretch: softness, 0 = stiff. curve: how much of the sewn-in curvature stays"""
        P=np.vstack([p['P'].reshape(-1,3) for p in s.pn.values()]); n=len(P); a=np.concatenate([x for x,_ in s.same]+[[0]]).astype(int); b=np.concatenate([y for _,y in s.same]+[[0]]).astype(int)
        m,lab=connected_components(sp(a,b,1.,(n,n)),directed=False); cnt=np.bincount(lab,minlength=m); s.X=np.stack([np.bincount(lab,P[:,k],m) for k in range(3)],1)/cnt[:,None]; s.m=m; s.lab=lab; dist=lambda x,y:np.linalg.norm(x-y,axis=-1).ravel()
        E=[];B=[];Q=[];U=[];M=[];fo=0; grids={}; s.loose={}
        for name,p in s.pn.items():
            G,R,w=lab[p['G']],p['R'],p['uv']; r,c=G.shape
            for i,j,x,y,soft in ((G[:-1],G[1:],R[:-1],R[1:],stretch),(G[:,:-1],G[:,1:],R[:,:-1],R[:,1:],stretch),(G[:-1,:-1],G[1:,1:],R[:-1,:-1],R[1:,1:],shear),(G[1:,:-1],G[:-1,1:],R[1:,:-1],R[:-1,1:],shear))[:1 if p['loose'] else 4]: E.append(np.stack([i.ravel(),j.ravel(),dist(x,y),np.full(i.size,float(soft))],1))
            for i,j,k,x,y,z in ((G[:-2],G[1:-1],G[2:],R[:-2],R[1:-1],R[2:]),(G[:,:-2],G[:,1:-1],G[:,2:],R[:,:-2],R[:,1:-1],R[:,2:]))[:1 if p['loose'] else 2]: B.append(np.column_stack([i.ravel(),j.ravel(),k.ravel(),x.reshape(-1,3),y.reshape(-1,3),z.reshape(-1,3),np.full((i.size,1),bend if p['bend'] is None else p['bend']),np.full((i.size,1),curve if p['curve'] is None else p['curve'])]))
            if p['loose']: s.loose[name]=G; continue
            cut=lambda A:np.stack([A[:-1,:-1],A[:-1,1:],A[1:,1:],A[1:,:-1]],2); f=cut(G).reshape(-1,4); w=cut(w).reshape(-1,4,2)
            if p['flip']: f,w=f[:,::-1],w[:,::-1]
            Q.append(f); U.append(w); M.append(np.full(len(f),p['part'])); grids[name]=(G,fo+np.arange(len(f)).reshape(r-1,c-1),p['flip']); fo+=len(f)
        for i,j,k in s.over: B.append(np.column_stack([lab[i],lab[j],lab[k],P[i],P[j],P[k],np.full((len(i),1),bend),np.full((len(i),1),curve)]))
        E=np.vstack(E); ij=np.sort(E[:,:2].astype(np.int64),1); ok=(ij[:,0]!=ij[:,1])&(E[:,2]>1e-6); E,ij=E[ok],ij[ok]; _,i,inv=np.unique(ij[:,0]*m+ij[:,1],return_index=True,return_inverse=True); inv=inv.reshape(-1); s.e,s.el,s.es=ij[i],np.bincount(inv,E[:,2])/np.bincount(inv),E[i,3]
        B=np.vstack(B); t=B[:,:3].astype(int); x,y,z=B[:,3:6],B[:,6:9],B[:,9:12]; k=np.stack([dist(x,y),dist(y,z)],1); ok=(k.min(1)>1e-5)&(t[:,0]!=t[:,2])&(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2]); t,k,x,y,z,sf,cu=t[ok],k[ok],x[ok],y[ok],z[ok],B[ok,12],B[ok,13]; k=2*k[:,::-1]/k.sum(1,keepdims=True); s.b,s.bk,s.bs,s.b0=t,k,sf,np.linalg.norm(x*k[:,:1]+z*k[:,1:]-2*y,axis=1)*cu
        A=sp(np.r_[s.e[:,0],s.e[:,1]],np.r_[s.e[:,1],s.e[:,0]],1.,(m,m)); s.near=A; A=(A@A+A).tocsr(); s.xa,s.xj=A.indptr,A.indices; s.grid={k:v[0] for k,v in grids.items()}; s.v=np.zeros((m,3)); s.w=np.ones(m); s.vm=np.full(m,0xffff); s.pins=[]
        Q,U,M=np.vstack(Q),np.vstack(U),np.concatenate(M); s.Q,s.T,nv=Q,None,m
        for _ in range(levels): A,Q,U,grids,nv=halve(Q,U,grids,nv); s.T=A if s.T is None else A@s.T; M=np.tile(M,4)
        s.fq,s.fu,s.fp,s.fn=Q,U,M,nv; s.fine={k:v[0] for k,v in grids.items()}; s.cells={k:v[1] for k,v in grids.items()}; return s
    def carry(s,bones,sharp=4,smooth=6):
        """how much every joint carries every point. bones: name -> (a, b) in the sewing pose; panels name the joints they hang on"""
        s.bones=list(bones); d=np.zeros((s.m,len(bones))); W=np.zeros_like(d); done=np.zeros(s.m)
        for name,p in s.pn.items():
            i=s.lab[p['G']].ravel(); X=s.X[i]
            for k in p['bones']: a,b=map(np.asarray,bones[k]); ab=b-a; t=np.clip((X-a)@ab/(ab@ab+1e-12),0,1); W[i,s.bones.index(k)]+=1/(np.linalg.norm(X-a-t[:,None]*ab,axis=1)+.015)**sharp
        W/=W.sum(1,keepdims=True); N=sparse.diags(1/np.asarray(s.near.sum(1)).ravel())@s.near
        for _ in range(smooth): W=.5*W+.5*(N@W)
        s.W=W; return s
    def fall(s,shapes,steps=60,iters=4,dt=1/300,g=(0,0,-4.),damp=.985,d=0.,mu=.4,vmax=1.2,shell=None,pins=None,over=1.6):
        """let the cloth move for a while. shapes: table of solid shapes, d: thickness between folds, shell: (points, normals, gap, cell, side) of another cloth"""
        f=lambda a:np.ascontiguousarray(a,np.float32); i=lambda a:np.ascontiguousarray(a,np.int32); p=lambda a:a.ctypes.data_as(ctypes.c_void_p); c=ctypes.c_float; x=f(s.x).copy(); v=f(s.v).copy(); S=f(shapes).reshape(-1,24); q=pins if pins is not None else (np.zeros(0,int),np.zeros((0,7))); Q=shell or (np.zeros((0,3)),np.zeros((0,3)),0,.01,1)
        k=[f(s.w),i(s.vm),i(s.e),f(s.el),f(s.es),i(s.b),f(s.bk),f(s.bs),f(s.b0),i(q[0]),f(q[1]),S,f(Q[0]),f(Q[1]),i(s.xa),i(s.xj),f(g)]
        lib().settle(s.m,p(x),p(v),p(k[0]),p(k[1]),len(s.e),p(k[2]),p(k[3]),p(k[4]),len(s.b),p(k[5]),p(k[6]),p(k[7]),p(k[8]),len(k[9]),p(k[9]),p(k[10]),len(S),p(S),len(k[12]),p(k[12]),p(k[13]),c(Q[2]),c(Q[3]),c(Q[4]),p(k[14]),p(k[15]),c(d),c(mu),steps,iters,c(dt),p(k[16]),c(damp),c(vmax),c(over)); s.x=x.astype(float); s.v=v.astype(float); return s

# ================= what one sees of the cloth =================
def normals(V,Q): n=np.cross(V[Q[:,2]]-V[Q[:,0]],V[Q[:,3]]-V[Q[:,1]]); return unit(np.stack([np.bincount(Q.ravel(),np.repeat(n[:,k],4),len(V)) for k in range(3)],1))
def tube_faces(m,k,seg):
    """faces of m closed tubes with k rings of seg points and a point at both ends"""
    n=k*seg+2; j=np.arange(seg); j1=(j+1)%seg; i=(np.arange(k-1)*seg)[:,None]; q=np.stack([i+j,i+j1,i+seg+j1,i+seg+j],-1).reshape(-1,4); a,b=n-2,n-1; e=(k-1)*seg; t=np.vstack([np.stack([j1,j,0*j+a],1),np.stack([e+j,e+j1,0*j+b],1)]); o=(np.arange(m)*n)[:,None,None]; return (q[None]+o).reshape(-1,4),(t[None]+o).reshape(-1,3)
def tubes(P,N,r,seg):
    """points of m tubes along the lines P (m x k x 3); N: a direction that is up, r: radius (number, or m x k)"""
    T=unit(np.gradient(P,axis=1)); B=unit(np.cross(T,N)); U=np.cross(B,T); a=np.arange(seg)*2*np.pi/seg; r=np.broadcast_to(np.asarray(r,float),P.shape[:2])[:,:,None,None]; R=P[:,:,None]+r*(U[:,:,None]*np.cos(a)[None,None,:,None]+B[:,:,None]*np.sin(a)[None,None,:,None])
    return np.concatenate([R.reshape(len(P),-1,3),(P[:,0]-T[:,0]*r[:,0,0]*.6)[:,None],(P[:,-1]+T[:,-1]*r[:,-1,0]*.6)[:,None]],1).reshape(-1,3)
def set_points(o,V): o.data.vertices.foreach_set('co',np.asarray(V,np.float32).ravel()); o.data.update()
class Surface:
    """the visible side of a Cloth: thick smooth cloth, fibres, stitches, cords, buttons and patches that follow it"""
    def __init__(s,C,parent,thick,mats,inside=None,relief=None,attrs=None):
        """mats: one material per part number; inside: number of the material on the other side, per part; relief: height of the knitting, one number per smooth point"""
        s.C,s.root,s.t=C,parent,thick; s.h=0 if relief is None else relief[:,None]; Q,n=C.fq,C.fn; a,b=Q.ravel(),np.roll(Q,-1,1).ravel(); f=np.repeat(np.arange(len(Q)),4); free=~np.isin(a*n+b,b*n+a); a,b,f=a[free],b[free],f[free]; k=np.nonzero(free)[0]; s.rim=np.unique(np.r_[a,b]); s.ra,s.rb=np.searchsorted(s.rim,a),np.searchsorted(s.rim,b); s.a,s.b=a,b; r0=2*n
        F=np.vstack([Q,Q[:,::-1]+n,np.stack([b,a,r0+s.ra,r0+s.rb],1),np.stack([r0+s.rb,r0+s.ra,n+a,n+b],1)]); ua,ub=C.fu.reshape(-1,2)[k],C.fu[f,(k%4+1)%4]; e=np.stack([ub,ua,ua,ub],1); uv=np.concatenate([C.fu,C.fu[:,::-1],e,e[:,::-1]]); inside=inside or list(range(len(mats))); mi=np.r_[C.fp,np.array(inside)[C.fp],C.fp[f],C.fp[f]]
        me=bpy.data.meshes.new(C.name); me.vertices.add(2*n+len(s.rim)); me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,4,dtype=np.int32)); me.polygons.foreach_set('material_index',mi.astype(np.int32)); me.polygons.foreach_set('use_smooth',np.ones(len(F),bool)); me.uv_layers.new(name='UVMap').data.foreach_set('uv',uv.astype(np.float32).ravel())
        for m in mats: me.materials.append(m)
        for k,v in (attrs or {}).items(): me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',np.r_[v,v,v[s.rim]].astype(np.float32))
        s.o=link(bpy.data.objects.new(C.name,me),parent); s.things=[]; s.sewn={}; s.fuzzes=[]; X=C.T@C.X; s.X=X
    def spots(s,panel,r,c):
        """places on a panel, in rows and columns of its grid (fractions allowed)"""
        G=s.C.fine[panel]; L=(G.shape[0]-1)/(s.C.grid[panel].shape[0]-1); r,c=np.broadcast_arrays(np.clip(np.asarray(r,float)*L,0,G.shape[0]-1),np.clip(np.asarray(c,float)*L,0,G.shape[1]-1)); i,j=np.minimum(r.astype(int),G.shape[0]-2),np.minimum(c.astype(int),G.shape[1]-2); a,b=r-i,c-j
        return np.stack([G[i,j],G[i,j+1],G[i+1,j+1],G[i+1,j]],-1),np.stack([(1-a)*(1-b),(1-a)*b,a*b,a*(1-b)],-1)
    def line(s,panel,path,n=600):
        """a line over a panel through points (row, column): rows, columns, metres from its beginning"""
        p=np.asarray(path,float); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; t=np.linspace(0,L[-1],n); r,c=np.interp(t,L,p[:,0]),np.interp(t,L,p[:,1]); i,w=s.spots(panel,r,c); P=(s.X[i]*w[...,None]).sum(1); return r,c,np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    def _sew(s,key,ids,w,h,side): s.sewn.setdefault(key,[]).append((ids,w,h,np.full(len(ids),float(side))))
    def stitch(s,panel,path,color,size=.0065,gap=.0045,r=.0009,seed=0,side=1,jit=.22,k=6,wob=.25,up=0.):
        """a row of single stitches along a line. side=-1: on the inner side of the cloth"""
        q=np.random.default_rng(seed); R,Co,L=s.line(panel,path); n=max(1,int(L[-1]/(size+gap))); a=(np.arange(n)+.5)*L[-1]/n+q.normal(0,jit*gap,n); l=size*q.uniform(1-jit,1+jit,n); t=np.clip(a[:,None]+l[:,None]*np.linspace(-.5,.5,k),0,L[-1]); rr,cc=np.interp(t,L,R),np.interp(t,L,Co); o=q.normal(0,wob*.1,(n,1)); u=np.gradient(rr,axis=1),np.gradient(cc,axis=1); m=np.hypot(*u)+1e-9; rr,cc=rr-u[1]/m*o,cc+u[0]/m*o
        h=np.interp(np.linspace(0,1,k),[0,.2,.5,.8,1],[-.9,.55,.85,.55,-.9])*r; ids,w=s.spots(panel,rr,cc); s._sew((color,r,5),ids,w,np.tile(h+up,(n,1)),side); return s
    def cord(s,panel,path,color,r=.0013,lift=.5,step_=.004,side=1):
        """a thin cord (piping) sewn on along a line"""
        R,Co,L=s.line(panel,path); k=max(4,int(L[-1]/step_)); t=np.linspace(0,L[-1],k); ids,w=s.spots(panel,np.interp(t,L,R)[None],np.interp(t,L,Co)[None]); s._sew((color,r,8),ids,w,np.full((1,k),lift*r),side); return s
    def button(s,panel,r,c,size,color,yarn,seed=0,up=.6,side=1,holes=4):
        """a round button with holes, sewn on with yarn"""
        q=np.random.default_rng(seed); R=size; a=np.arange(28)*2*np.pi/28; prof=[(0,.10),(.55,.10),(.74,.13),(.80,.26),(.93,.27),(1.,.12),(.95,-.05),(.6,-.10)]; V=[[(0,0,prof[0][1]*R)]]+[np.stack([x*R*np.cos(a),x*R*np.sin(a),a*0+z*R],1) for x,z in prof[1:]]; V=np.vstack(V); k=len(prof)-1; j=np.arange(28); j1=(j+1)%28; F=[(0,1+i,1+(i+1)%28) for i in range(28)]
        for i in range(k-1): b=1+28*i; F+=[(b+x,b+28+x,b+28+y,b+y) for x,y in zip(j,j1)]
        f0=len(F); g=.26 if holes==4 else .30; H=[(g*x*R,g*y*R) for x,y in (((1,1),(-1,-1),(1,-1),(-1,1)) if holes==4 else ((0,1),(0,-1)))]
        for x,y in H: v,f=ball_vf(.13*R,(x,y,.085*R),8); F+=[tuple(z+len(V) for z in w) for w in f]; V=np.vstack([V,v])
        f1=len(F)
        for (x0,y0),(x1,y1) in zip(H[::2],H[1::2]): v,f=tube(None,[(x0,y0,.06*R),(x0*.7,y0*.7,.17*R),(0,0,.20*R),(x1*.7,y1*.7,.17*R),(x1,y1,.06*R)],.075*R,None,seg=5); F+=[tuple(z+len(V) for z in w) for w in f]; V=np.vstack([V,v])
        b=q.uniform(0,2*np.pi) if holes==4 else q.normal(0,.12); t=np.array([[math.cos(b),-math.sin(b),0],[math.sin(b),math.cos(b),0],[0,0,1]]); V=V@t.T; m=np.r_[np.zeros(f0),np.ones(f1-f0),np.full(len(F)-f1,2)].astype(int); o=mesh('button',V,F,mat('wool',color,scale=14.,bump=.15,tone=.25,mottle=.2,rough=.5,sheen=.1,spec=.35),s.root); o.data.materials.append(mat('wool','#070606')); o.data.materials.append(mat('wool',yarn,scale=30.,bump=.3)); o.data.polygons.foreach_set('material_index',m.astype(np.int32))
        at=[s.spots(panel,np.array([r+d]),np.array([c])) for d in (-.6,0,.6)]; tilt=q.normal(0,.07,2); s.things.append(('button',o,V,at,up*R*.3+.0004,tilt,side)); return s
    def cover(s,name,ids,w,material,h,uv0=(0.,0.),flip=False,side=1):
        """a piece of cloth sewn on top. ids, w: places (r x c x 4) as from spots(), h: height of every point over the cloth"""
        P=(s.X[ids]*w[...,None]).sum(2); r,c=P.shape[:2]; U=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=1),axis=2).mean(0))]; W=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=2).mean(1))]; i=np.arange(r*c).reshape(r,c); Q=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4)
        o=mesh(name,P.reshape(-1,3),Q[:,::-1] if flip else Q,material,s.root,uv=np.stack(np.broadcast_arrays(U[None]+uv0[0],W[:,None]+uv0[1]),-1).reshape(-1,2)); s.things.append(('patch',o,ids.reshape(-1,4),w.reshape(-1,4),np.asarray(h,float).reshape(-1,1),side)); return o
    def patch(s,name,panel,r0,r1,c0,c1,material,lift=.0014,n=(14,14),uv0=(0.,0.),slant=0.,side=1,cut=.0,free=0.,yarn=None,edge=None,every=(.0045,.0035,.0006)):
        """a patch, pocket or flap between two rows and two columns. slant: how many rows one side sits higher, cut: how much the lower corners are cut off, free: how far the lower edge stands off, yarn: colour of the stitches along the edge, edge: colour of a cord along the upper edge"""
        a,b=np.linspace(0,1,n[0]),np.linspace(0,1,n[1]); A,B=np.meshgrid(a,b,indexing='ij'); f=lambda A,B:(r0+(r1-r0)*A+slant*(B-.5),c0+(c1-c0)*(.5+(B-.5)*(1-cut*np.clip(1-A/.35,0,1)**2))); rim=(A==0)|(A==1)|(B==0)|(B==1); k=s._flipped(panel)!=((r1<r0)!=(c1<c0))
        o=s.cover(name,*s.spots(panel,*f(A,B)),material,lift*np.where(rim,-.4,1)+free*(1-A)**2*~rim,uv0,k,side)
        if yarn:
            i=.09; t=np.linspace(0,1,9); L=[(1-i,i),*[(1-i-(1-2*i)*x,i) for x in t[1:]],*[(i,i+(1-2*i)*x) for x in t[1:]],*[(i+(1-2*i)*x,1-i) for x in t[1:]]]+([] if edge else [(1-i,1-i-(1-2*i)*x) for x in t[1:]]); q=np.array(L); s.stitch(panel,np.stack(f(q[:,0],q[:,1]),1),yarn,*every,seed=int(r0*7+c0*3),side=side,up=lift+free*.3)
        if edge: x=np.linspace(0,1,12); s.cord(panel,np.stack(f(1+0*x,x),1),edge,.0011,1.6,side=side)
        return o
    def fringe(s,panel,color,yarns=4,r=.0011,wide=.0034,seed=0):
        """tassels: every column of a loose panel becomes a bundle of yarns with a knot at the top"""
        q=np.random.default_rng(seed); G=s.C.loose[panel].T; m,k=G.shape; t=np.linspace(0,1,k); a=q.uniform(0,6.28,(m,1,1))+np.arange(yarns)[None,:,None]*2*np.pi/yarns+(t*q.uniform(1.5,3.,(m,1))*q.choice([-1,1],(m,1)))[:,None]; R=wide*np.interp(t,[0,.12,.2,.5,1],[.9,.42,.5,.75,1.3])*q.uniform(.7,1.25,(m,yarns,1)); long=q.uniform(-.10,.10,(m,yarns))
        qd,tr=tube_faces(m*yarns,k,6); o=s._raw('fringe',(k*6+2)*m*yarns,qd,tr,mat('wool',color,scale=24.,bump=.5,tone=.5)); kn=s._raw('fringe',(5*10+2)*m,*tube_faces(m,5,10),mat('wool',color,scale=24.,bump=.5,tone=.5)); s.things.append(('fringe',o,kn,G,R*np.cos(a),R*np.sin(a),long,r)); return s
    def _flipped(s,panel): return s.C.pn[panel]['flip']
    def fuzz(s,n,L,r,material,seed=0,lay=-.7,lift=.8,spread=.5,curl=.8,keep=None,pts=4,inside=False,clump=.25):
        """n fibres rooted in the cloth. lay: how strongly they are brushed along the cloth (- = downwards), keep: function(uv, points, part)->bool"""
        C=s.C; q=np.random.default_rng(seed); V=s.X[C.fq]; A=np.linalg.norm(np.cross(V[:,2]-V[:,0],V[:,3]-V[:,1]),axis=1)
        if keep is not None: A=A*keep(C.fu.mean(1),V.mean(1),C.fp)
        i=q.choice(len(A),n,p=A/A.sum()); a,b=q.random(n),q.random(n); w=np.stack([(1-a)*(1-b),a*(1-b),a*b,(1-a)*b],1); u=C.fu[i]-C.fu[i].mean(1,keepdims=True); S=(u[...,0]**2).sum(1),(u[...,0]*u[...,1]).sum(1),(u[...,1]**2).sum(1); g=(-S[1][:,None]*u[...,0]+S[0][:,None]*u[...,1])/(S[0]*S[2]-S[1]**2+1e-16)[:,None]
        d=np.stack([lay+q.normal(0,spread,n),q.normal(0,spread,n),lift+q.normal(0,spread*.6,n)],1); d[:,2]=np.abs(d[:,2])+.05; d=unit(d); c=q.normal(size=(n,3))*curl; c-=d*(c*d).sum(1)[:,None]*.6; c[:,2]=np.maximum(c[:,2],-.4*d[:,2]); l=L*q.uniform(.45,1.25,(n,1)); D=np.zeros((n,pts,3))
        for k in range(pts): t=k/(pts-1); D[:,k]=d*l*t+c*l*t*t*.5; D[:,k,2]-=L*.06*(k==0)
        o=bpy.data.hair_curves.new(C.name+'_f'); o.add_curves([pts]*n); (o.attributes.get('radius') or o.attributes.new('radius','FLOAT','POINT')).data.foreach_set('value',np.tile(np.linspace(r,r*.35,pts),n).astype(np.float32)); o.materials.append(material); f=link(bpy.data.objects.new(C.name+'_f',o),s.root); s.fuzzes.append((f,C.fq[i],w,g,D,-1. if inside else 1.)); return f
    def finish(s):
        """all stitches of one kind become one mesh"""
        for (color,r,seg),L in s.sewn.items():
            for k in sorted({a[0].shape[1] for a in L}):
                M=[a for a in L if a[0].shape[1]==k]; ids,w,h,sd=[np.concatenate([a[i] for a in M]) for i in range(4)]; q,t=tube_faces(len(ids),k,seg); o=s._raw('stitches',(k*seg+2)*len(ids),q,t,mat('wool',color,scale=30.,bump=.3,tone=.3)); s.things.append(('thread',o,ids,w,h,r,seg,sd))
        s.sewn={}; return s
    def _raw(s,name,n,q,t,material):
        me=bpy.data.meshes.new(name); me.vertices.add(n); L=np.r_[q.ravel(),t.ravel()]; me.loops.add(len(L)); me.loops.foreach_set('vertex_index',L.astype(np.int32)); me.polygons.add(len(q)+len(t)); me.polygons.foreach_set('loop_start',np.r_[np.arange(len(q))*4,len(q)*4+np.arange(len(t))*3].astype(np.int32)); me.polygons.foreach_set('use_smooth',np.ones(len(q)+len(t),bool)); me.materials.append(material); return link(bpy.data.objects.new(name,me),s.root)
    def all(s): return [s.o]+[t[1] for t in s.things]+[t[2] for t in s.things if t[0]=='fringe']+[f[0] for f in s.fuzzes]
    def update(s,to_local,tag='1'):
        """put everything where the cloth is now. to_local: matrix from the world to the root of the puppet, tag: name of this state (the camera compares it, see shoot.sign)"""
        for o in s.all(): o.data['alive']=tag
        C=s.C; V=put(to_local,C.T@C.x); N=normals(V,C.fq); h=s.t*.5+s.h; out=unit(np.cross(V[s.b]-V[s.a],N[s.a])); O=np.stack([np.bincount(np.r_[s.ra,s.rb],np.r_[out[:,k],out[:,k]],len(s.rim)) for k in range(3)],1); O=unit(O); up,dn=V+N*h,V-N*h; s.V,s.N=V,N; set_points(s.o,np.vstack([up,dn,V[s.rim]+O*(s.t*.45+(0 if np.isscalar(s.h) else s.h[s.rim]*.9))]))
        for t in s.things:
            if t[0]=='thread': _,o,ids,w,hh,r,seg,sd=t; w_=w[...,None]; n=unit((N[ids]*w_).sum(2))*sd[:,None,None]; set_points(o,tubes((V[ids]*w_).sum(2)+n*(hh[...,None]+s.t*.5),n,r,seg))
            elif t[0]=='button':
                _,o,V0,at,up_,tilt,side=t; a,b,c=[(V[i]*w[...,None]).sum(1)[0] for i,w in at]; n=unit((N[at[1][0]]*at[1][1][...,None]).sum(1)[0])*side; y=unit(c-a); y=unit(y-n*(y@n)); n=unit(n+y*tilt[0]+np.cross(y,n)*tilt[1]); y=unit(y-n*(y@n)); x=np.cross(y,n); set_points(o,V0@np.stack([x,y,n],1).T+b+n*(s.t*.5+up_))
            elif t[0]=='patch': _,o,ids,w,hh,side=t; w=w[...,None]; n=unit((N[ids]*w).sum(1))*side; set_points(o,(V[ids]*w).sum(1)+n*(s.t*.5+hh))
            elif t[0]=='fringe':
                _,o,kn,G,A,B,long,r=t; P=V[G]; T=unit(np.gradient(P,axis=1)); e=np.gradient(P[:,:1],axis=0); b=unit(e-T*(e*T).sum(-1,keepdims=True)); n=np.cross(T,b); P=P[:,None]+A[...,None]*b[:,None]+B[...,None]*n[:,None]; P[:,:,-1]+=(P[:,:,-1]-P[:,:,-2])*long[...,None]*4; P=P.reshape(-1,*P.shape[2:]); set_points(o,tubes(P,np.repeat(n,A.shape[1],0),r,6))
                f=np.linspace(.06,.20,5)*(G.shape[1]-1); i=np.minimum(f.astype(int),G.shape[1]-2); f=(f-i)[:,None]; K=V[G][:,i]*(1-f)+V[G][:,i+1]*f; set_points(kn,tubes(K,n[:,i],np.array([.0030,.0046,.0050,.0044,.0028])[None],10))
        for f,ids,w,g,D,side in s.fuzzes:
            P=V[ids]; n=unit((N[ids]*w[...,None]).sum(1))*side; hh=s.h[ids][...,0]*w if not np.isscalar(s.h) else 0; p=(P*w[...,None]).sum(1)+n*((hh.sum(1) if not np.isscalar(hh) else 0)+s.t*.5)[:,None] if not np.isscalar(hh) else (P*w[...,None]).sum(1)+n*s.t*.5; t=(P*g[...,None]).sum(1); t=unit(t-n*(t*n).sum(1)[:,None]); b=np.cross(n,t); f.data.position_data.foreach_set('vector',(p[:,None]+D[...,:1]*t[:,None]+D[...,1:2]*b[:,None]+D[...,2:]*n[:,None]).astype(np.float32).ravel()); f.data.update_tag()
    def show(s,on):
        for o in s.all(): o.hide_render=not on
def ball_vf(r,c,seg):
    n,m=seg,seg//2; V=[(0,0,r)]+[(r*math.sin(np.pi*j/m)*math.cos(2*np.pi*i/n),r*math.sin(np.pi*j/m)*math.sin(2*np.pi*i/n),r*math.cos(np.pi*j/m)) for j in range(1,m) for i in range(n)]+[(0,0,-r)]; F=[(0,1+i,1+(i+1)%n) for i in range(n)]
    for j in range(m-2): a=1+j*n; F+=[(a+i,a+n+i,a+n+(i+1)%n,a+(i+1)%n) for i in range(n)]
    a=1+(m-2)*n; F+=[(a+i,len(V)-1,a+(i+1)%n) for i in range(n)]; return np.array(V)*[1,1,.6]+np.array(c),F

# ================= cutting the cloth =================
SIDES=((1,'L'),(-1,'R'))
def oval(a,b,p,x_end,n):
    """points on a quarter of a rounded oval from the side (a,0) to the middle front (x_end,-b)"""
    f=np.linspace(np.pi/2,-np.pi/2,400); X=a*np.sign(np.sin(f))*np.abs(np.sin(f))**p; Y=-b*np.abs(np.cos(f))**p; k=np.argmax(X<=x_end) if x_end>-a else len(f); return arc(np.stack([X[:k+1],Y[:k+1],X[:k+1]*0],1),n)
def jacket(C,h,neck,S,U,bf,bb,armh,hem,waist,sleeve,edge=None,over=0.,fold=lambda s,t:0*s,box=2.6,pin=()):
    """cuts a jacket for the pose with lifted arms: fronts, back, two sleeves. neck: (half width, height of the side, (y,z) in front, (y,z) at the back), S: (x,z) of the shoulder point,
    U: (x,z) under the arm, bf, bb: depth in front and at the back, armh: half depth of the armhole, hem, waist: (z, half width, front, back), sleeve: (angle from the vertical, length, radius at the elbow, radius at the cuff),
    edge(z): x of the front edge, over: distance between the two fronts, fold(s,t): deep folds from hem (t=0) to chest (t=1)"""
    rx,zs,(yf,zf),(yb,zb)=neck; S=np.array([S[0],0,S[1]]); U=np.array([U[0],0,U[1]]); N=np.array([rx,0,zs]); edge=edge or (lambda z:0.); V=lambda *p:np.array(p,float)
    seam=bez([S,(S+N)/2+V(0,0,.004),N],40); e0=edge(zf); nF=bez([N,V(rx*.88,yf*.52,zs-(zs-zf)*.40),V(rx*.5,yf*.92,zf+(zs-zf)*.10),V(e0,yf,zf)],60); nB=bez([N,V(rx*.74,yb*.72,zb+(zs-zb)*.3),V(0,yb,zb)],40); n=lambda L:max(3,int(round(L/h)))
    ns,nf,nb=n(length(seam)),n(length(nF)),n(length(nB)); topF=np.vstack([arc(seam,ns+1),arc(nF,nf+1)[1:]]); topB=np.vstack([arc(seam,ns+1),arc(nB,nb+1)[1:]]); H=S[2]-U[2]; nr=n(H*1.18); nl=n(U[2]-hem[0])
    def upper(row,top,side,mid):      # chest or shoulder blades: every column climbs like a rounded box to the seam
        q=np.linspace(0,np.pi/2,60); u=np.sin(q)**(2/box); w=np.cos(q)**(2/box); G=np.stack([arc(np.stack([a[0]+(b[0]-a[0])*u,b[1]+(a[1]-b[1])*w,a[2]+(b[2]-a[2])*u],1),nr+1) for a,b in zip(row,top)],1); s=np.linspace(0,1,len(row))[None,:,None]
        return G+(arc(side,nr+1)-G[:,0])[:,None]*(1-s)**1.6+(arc(mid,nr+1)-G[:,-1])[:,None]*s**2
    def lower(row,k,sign,end):       # from the hem up to the arm
        T=np.linspace(0,1,nl+1); G=[]; z0,a0=hem[0],hem[1]; b0=hem[2] if sign<0 else hem[3]; zw,aw=waist[0],waist[1]; bw=waist[2] if sign<0 else waist[3]; bu=bf if sign<0 else bb
        for t in T:
            z=z0+(U[2]-z0)*t; tw=(zw-z0)/(U[2]-z0); q=lambda a,b,c:a+(b-a)*step(0,1,t/tw) if t<tw else b+(c-b)*step(0,1,(t-tw)/(1-tw)); r=oval(q(a0,aw,U[0]),q(b0,bw,bu),.92,end(z),k+1); r[:,1]*=1 if sign<0 else -1; r[:,2]=z; d=unit(r*[1,1,0]); s=np.arctan2(d[:,0],-d[:,1]); G.append(r+d*np.asarray(fold(s,t))[:,None])
        G=np.array(G); G+= (row-G[-1])[None]*T[:,None,None]**4; return G
    kF,kB=ns+nf,ns+nb; out={}
    for m,side in ((1,'L'),(-1,'R')):
        e=(lambda z:edge(z)) if edge else (lambda z:0.); rowF=oval(U[0],bf,.92,e(U[2]),kF+1); rowF[:,2]=U[2]; tF=topF.copy()
        aF=bez([U,V(U[0]*.985,-armh*.80,U[2]+H*.16),V(U[0]*.985,-armh,U[2]+H*.48),V((U[0]+S[0])/2,-armh*.72,U[2]+H*.82),S],60); mid=bez([rowF[-1],V(e((U[2]+zf)/2),-(bf*.55-yf*.45)*1.03,(U[2]+zf)/2),V(e0,yf,zf)],40)
        F=np.concatenate([lower(rowF,kF,-1,e),upper(rowF,tF,aF,mid)[1:]]); y=over*m*.5*step(.6,1,np.linspace(0,1,kF+1)); F[:,:,1]-=y[None]
        if m<0: F=F*[-1,1,1]
        out['F'+side]=F
    rowB=oval(U[0],bb,.92,0.,kB+1)*[1,-1,1]; rowB[:,2]=U[2]; aB=bez([U,V(U[0]*.985,armh*.86,U[2]+H*.20),V(U[0]*.985,armh,U[2]+H*.52),V((U[0]+S[0])/2,armh*.72,U[2]+H*.84),S],60); mB=bez([rowB[-1],V(0,bb*.62+yb*.42,(U[2]+zb)/2),V(0,yb,zb)],40)
    B=np.concatenate([lower(rowB,kB,1,lambda z:0.),upper(rowB,topB,aB,mB)[1:]]); B=np.concatenate([B,(B*[-1,1,1])[:,-2::-1]],1); body=('chest','spine','hips'); g={}
    for side,fl in (('L',True),('R',False)): g['F'+side]=C.panel('front'+side,out['F'+side],bones=body,flip=fl)
    g['B']=C.panel('back',B,bones=body); g['P']=dict(out,B=B)
    for m,side in ((1,'L'),(-1,'R')):
        f=g['F'+side]; b=g['B'] if m>0 else g['B'][:,::-1]; C.sew(f[:nl+1,0],b[:nl+1,0],f[:nl+1,1],b[:nl+1,1]); C.sew(f[-1,:ns+1],b[-1,:ns+1],f[-2,:ns+1],b[-2,:ns+1])
        th,L,r0,r1=sleeve; D=V(math.sin(th),0,-math.cos(th)); e1=V(math.cos(th),0,math.sin(th)); loop=np.vstack([out['FL'][nl:,0],B[nl:,0][::-1][1:]]); A0=V(U[0],0,(U[2]+S[2])/2); nk=n(L); M=2*nr; psi=np.linspace(0,2*np.pi,M+1); R=[]
        for k in range(nk+1):
            t=k/nk; r=r0+(r1-r0)*step(0,1,t); r=r+(H*.5-r0)*(1-step(0,.45,t)); ring=A0+D*(k*L/nk)+r*(-np.cos(psi)[:,None]*e1-np.sin(psi)[:,None]*V(0,1,0)*.96); w=step(0,.16/L,t); R.append((loop+D*(k*L/nk))*(1-w)+ring*w)
        R=np.array(R)*([1,1,1] if m>0 else [-1,1,1]); u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(R,axis=1),axis=2).mean(0))]; uv=np.stack(np.broadcast_arrays(u[None]*m,-np.arange(nk+1)[:,None]*L/nk),-1)
        s=C.panel('sleeve'+side,R,uv,bones=('arm'+side,'fore'+side),flip=m>0); g['S'+side]=s; C.sew(s[:,0],s[:,-1],s[:,1],s[:,-2]); C.sew(s[0,:nr+1],f[nl:,0],s[1,:nr+1],f[nl:,1]); C.sew(s[0,nr:],b[nl:,0][::-1],s[1,nr:],b[nl:,1][::-1])
    g.update(ns=ns,nf=nf,nb=nb,nr=nr,nl=nl); return g

def turned_up(C,g,h,foot,wide,lapel=.080,stand=.095,lean=.34,lift=.011,bones=('chest',)):
    """collar and lapels in one strip along the open front and the neck; the collar stands up. foot: row of the fronts where the lapels begin, wide: columns across"""
    P=g['P']; ns=g['ns']; base=[];top=[];ids=[]; R=P['FL'].shape[0]-1; nF=P['FL'].shape[1]-1; nB=P['B'].shape[1]-1; q=np.linspace(0,1,wide+1)
    def lying(F,r,w):      # the lapel lies on the chest, folded back over the edge
        c=np.clip(nF-q*w/h,0,nF); i=np.floor(c).astype(int).clip(0,nF-1); f=(c-i)[:,None]; p=F[r,i]*(1-f)+F[r,i+1]*f; return p+np.array([0,-1,.0])*(lift*np.minimum(1,q*4))[:,None]+np.array([0,0,1.])*(q*w*.28)[:,None]
    def standing(b,w): o=unit(b*[1,1.1,0]+[0,.0,0]); a=lean*(.75+.25*np.cos(np.arctan2(b[0],b[1]))); return b+(o*math.sin(a)+[0,0,math.cos(a)])*(q*w)[:,None]
    for side,m in (('L',1),('R',-1)):
        F=P['F'+side]; col=[]; k=[]
        for r in range(foot,R): t=(r-foot)/(R-foot); w=max(lapel*step(0,.75,t),.016); u=float(step(.80,1.05,t)); col.append(lying(F,r,w)*(1-u)+standing(F[r,nF],w)*u); k.append(g['F'+side][r,nF])
        for c in range(nF,ns,-1): t=(nF-c)/(nF-ns); w=lapel+(stand-lapel)*t-.026*math.exp(-((t-.25)/.16)**2); u=.55+.45*float(step(0,.6,t)); col.append(lying(F,R,w)*(1-u)+standing(F[R,c],w)*u); k.append(g['F'+side][R,c])
        base.append(k); top.append(col)
    back=[standing(P['B'][-1,c],stand*(1+.10*math.cos((c-nB/2)/(nB-2*ns)*math.pi))) for c in range(ns,nB-ns+1)]; kb=[g['B'][-1,c] for c in range(ns,nB-ns+1)]
    G=np.array(top[0]+back+top[1][::-1]).transpose(1,0,2); ids=np.array(base[0]+kb+base[1][::-1]); s=C.panel('collar',G,bones=bones,curve=.9,bend=12.); C.sew(s[0],ids); return s

def trousers(C,h,waist,crotch,fork,legs,spread,x0=.045,top=.455,bones=('hips',)):
    """two legs and a seat. waist: (z, half width, front, back), crotch: (z of the side line, half width, front, back), fork: z between the legs,
    legs: [(z, radius)] from the thigh down to the hem, spread: angle of the lifted legs, x0, top: where the thighs hang"""
    n=lambda L:max(3,int(round(L/h))); zc,ac,fc,bc=crotch; half=lambda a,f,b,z,k:np.vstack([oval(a,f,.95,0,k+1)[::-1]*[1,1,0]+[0,0,z],(oval(a,b,.95,0,k+1)*[1,-1,0]+[0,0,z])[1:]]); k=n(length(half(ac,fc,bc,zc,20))/2); mo=2*k; low=bez([[0,bc,zc],[0,bc*.55,fork+(zc-fork)*.25],[0,0,fork],[0,-fc*.55,fork+(zc-fork)*.25],[0,-fc,zc]],60); mi=n(length(low)*.92); mi+=mi%2; M=mo+mi
    nu=n(waist[0]-zc); hip=np.array([half(ac+(waist[1]-ac)*t,fc+(waist[2]-fc)*t,bc+(waist[3]-bc)*t,zc+(waist[0]-zc)*t,k) for t in np.linspace(0,1,nu+1)]); loop=np.vstack([hip[0],arc(low,mi+1)[1:]]); zl=np.array([q[0] for q in legs]); rl=np.array([q[1] for q in legs]); nd=n(zc-zl[-1]); sp_=math.radians(spread); g={}
    F0=math.atan2(-fc,-x0*.8); ang=np.r_[np.linspace(-np.pi*.70,0,k+1),np.linspace(0,np.pi*.70,k+1)[1:],np.linspace(np.pi*.70,np.pi*1.30,mi+1)[1:]]; R=[]
    for z in np.linspace(zc,zl[-1],nd+1): r=np.interp(-z,-zl,rl); c=np.array([x0+(top-z)*math.tan(sp_),0,z]); ring=c+r*np.stack([np.cos(ang)*(.94),np.sin(ang),0*ang],1); w=float(step(0,.085,zc-z)); R.append((loop-[0,0,zc-z]+[(top-z)*math.tan(sp_)*.6*w,0,0])*(1-w)+ring*w)
    R=np.array(R)
    for m,a in SIDES:
        mir=np.array([m,1,1.]); H=C.panel('hip'+a,hip*mir,bones=bones+('thigh'+a,),flip=m<0); u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(R,axis=1),axis=2).mean(0))]; uv=np.stack(np.broadcast_arrays(u[None]*m,-np.arange(nd+1)[:,None]*(zc-zl[-1])/nd),-1); L=C.panel('leg'+a,R*mir,uv,bones=('thigh'+a,'shin'+a),flip=m>0); g['H'+a],g['L'+a]=H,L
        C.sew(L[:,0],L[:,-1],L[:,1],L[:,-2]); C.sew(L[0,:mo+1],H[0],L[1,:mo+1],H[1])
    A,B=g['HL'],g['HR']; C.sew(A[:,0],B[:,0],A[:,1],B[:,1]); C.sew(A[:,-1],B[:,-1],A[:,-2],B[:,-2]); C.sew(g['LL'][0,mo:],g['LR'][0,mo:],g['LL'][1,mo:],g['LR'][1,mo:]); g.update(mo=mo,mi=mi); return g

# ================= colours and stuffs =================
def _sprigs():
    """little sprigs embroidered with a few satin stitches, 12 on a tile, none like the other. returns cover, height, tone"""
    S=1536; q=np.random.default_rng(12); im=np.zeros((3,S,S),np.float32); u=S/.150      # pixels per metre
    def stitch(p0,p1,r,tone):
        for ox in (-S,0,S):
            for oy in (-S,0,S):
                a,b=np.array(p0)*u+[ox,oy],np.array(p1)*u+[ox,oy]
                if max(a.max(),b.max())<-9 or min(a.min(),b.min())>S+9: continue
                m=np.zeros((S,S),np.float32); lo=np.maximum(0,np.minimum(a,b)-14).astype(int); hi=np.minimum(S,np.maximum(a,b)+14).astype(int)
                if (hi<=lo).any(): continue
                k=np.zeros((hi[1]-lo[1],hi[0]-lo[0]),np.float32); w=max(1,int(round(2*r*u))); cv2.line(k,*[tuple(int(v) for v in np.round((c-lo)*16)) for c in (a,b)],1.,w,cv2.LINE_AA,4); d=cv2.GaussianBlur(k,(0,0),r*u*.45); z=(slice(lo[1],hi[1]),slice(lo[0],hi[0])); im[0][z]=np.maximum(im[0][z],k); n=k>.4; im[1][z]=np.where(n,np.maximum(im[1][z]*.75,d),im[1][z]); im[2][z]=np.where(n,tone,im[2][z])
    for i in range(12):
        c=np.array([(i%3+.5*(i//3%2)+.25)/3,(i//3+.5)/4])*.150+q.normal(0,.0022,2); t=q.choice([-1,1])*q.uniform(.15,.6); up=np.array([math.sin(t),math.cos(t)]); si=np.array([up[1],-up[0]]); L=q.uniform(.0150,.0180); bend=q.uniform(-.0016,.0016); at=lambda v:c+up*(v-.5)*L+si*bend*math.sin(v*3.1)
        for v in np.linspace(0,.8,5): stitch(at(v),at(v+.21),.00042,q.uniform(.25,.5))
        for v,k in ((.22,1),(.40,-1),(.58,1),(.74,-1),(1.0,0)):
            d=unit(up*(.75 if k else 1)+si*k*.95); n=np.array([d[1],-d[0]]); b=at(v); l=L*(.34 if k else .30)*q.uniform(.85,1.1)
            for j in range(5): f=(j-2)/2; w=l*.30*f; stitch(b+n*w*.25+d*l*(.10+.12*abs(f)),b+n*w+d*l*(1-.34*f*f),.00046,q.uniform(.45,1.))
    cv=np.clip(im[0],0,1); return cv,np.clip(im[1],0,1),im[2]
def _knit():
    """stocking stitches of thick two-ply yarn, 14 stitches x 18 rows on a tile. returns tone, height, mottling"""
    S=1024; q=np.random.default_rng(31); y,x=np.mgrid[0:S,0:S].astype(np.float32); W,H=S/14,S/18; jx=felt._noise(q,26)*2.2; jy=felt._noise(q,26)*2.2; X,Y=x+jx,y+jy; u=(X%W)/W; h=np.zeros((S,S),np.float32); ply=np.zeros_like(h)
    for side in (0,1):
        g=(u-(.26+.48*side))*(1 if side else -1)
        for k in (-1,0,1): v=((Y/H)%1)+k; a=(v-.5)-g*1.55; d=1-(g/.245)**2-(a/.66)**2; z=np.sqrt(np.clip(d,0,1)); t=np.sin((g*3.4+a*2.3)*2*np.pi)*.5+.5; m=z>h; h=np.where(m,z,h); ply=np.where(m,t,ply)
    e=felt._noise(q,1.1); n=lambda a:felt._nm(a.astype(np.float32)); return n(.35+.45*h+.22*ply*(h>.1)+.10*e),n(h+.16*ply*(h>.1)+.05*e),n(felt._noise(q,50)+.6*felt._noise(q,22))
def picture(name,make):
    """a tileable picture made once by make() -> three channels 0..1"""
    if name not in felt._T:
        p=f'{CACHE}/tex/{name}.png'
        if not os.path.exists(p): c=make(); q=p+f'.{os.getpid()}.png'; cv2.imwrite(q,(np.stack(c[::-1],-1)*65535).clip(0,65535).astype(np.uint16)); os.replace(q,p)
        im=bpy.data.images.load(p); im.colorspace_settings.name='Non-Color'; felt._T[name]=im
    return felt._T[name]
def fabric(kind,color,scale,bump=.4,tone=.3,mottle=.2,rough=.95,sheen=.5,tint=None,sheen_rough=.4,trans=0.,print_=None,nap=0.,spec=.1,big=.21):
    """like felt.mat, but the weave lies on the cloth (uv in metres) and moves with it. scale: tiles per metre, print_: (picture, tiles per metre, colour), nap: 0..1 how much the weave is hidden under brushed fluff (flannel)"""
    k=('fabric',kind,color,scale,bump,tone,mottle,rough,sheen,tint,trans,print_ and (print_[0].name,)+tuple(print_[1:]),nap,spec)
    if k in felt._M: return felt._M[k]
    m=bpy.data.materials.new('fabric'); m.use_nodes=True; T=m.node_tree; N_=T.nodes; b=felt._principled(m,Roughness=rough,Sheen_Weight=sheen,Sheen_Roughness=sheen_rough,Specular_IOR_Level=spec,Sheen_Tint=tint or mix(color,'#ffffff',.5)); j=lambda a,q:T.links.new(a,q); uv=N_.new('ShaderNodeTexCoord').outputs['UV']
    def pic(im,sc,turn=0.):
        mp=N_.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(sc,)*3; mp.inputs['Rotation'].default_value=(0,0,turn); t=N_.new('ShaderNodeTexImage'); t.image=im; j(uv,mp.inputs[0]); j(mp.outputs[0],t.inputs[0]); q=N_.new('ShaderNodeSeparateColor'); j(t.outputs[0],q.inputs[0]); return q.outputs
    def op(o,a,c,d=None):
        q=N_.new('ShaderNodeMath'); q.operation=o
        for i,v in enumerate((a,c,d)):
            if v is not None:
                if hasattr(v,'node'): j(v,q.inputs[i])
                else: q.inputs[i].default_value=v
        return q.outputs[0]
    def blend(f,a,c):
        q=N_.new('ShaderNodeMix'); q.data_type='RGBA'; j(f,q.inputs['Factor'])
        for i,v in ((6,a),(7,c)):
            if hasattr(v,'node'): j(v,q.inputs[i])
            else: q.inputs[i].default_value=(*lin(v),1)
        return q.outputs[2]
    im=picture(kind,_knit) if kind=='girl_knit' else tex(kind); w=pic(im,scale); g=pic(im,scale*big,.7); w=[w[0],w[1],w[2]]
    if nap: fl=pic(tex('wool'),scale*.8,.4); w[0],w[1]=[op('ADD',op('MULTIPLY',w[i],1-nap),op('MULTIPLY',fl[i],nap)) for i in (0,1)]
    f=op('MULTIPLY_ADD',w[0],tone,1-tone*.5); f=op('ADD',f,op('MULTIPLY_ADD',g[2],mottle,-mottle*.5)); h=op('MULTIPLY',w[1],bump*.010/scale*5); q=N_.new('ShaderNodeRGB'); q.outputs[0].default_value=(*lin(color),1); col=q.outputs[0]
    if print_: p=pic(print_[0],print_[1]); col=blend(p[0],col,print_[2]); f=op('MULTIPLY',f,op('ADD',op('MULTIPLY',p[0],op('MULTIPLY_ADD',p[2],.55,-.30)),1.)); h=op('ADD',op('MULTIPLY',h,op('MULTIPLY_ADD',p[0],-.8,1.)),op('MULTIPLY',p[1],.00055))
    v=N_.new('ShaderNodeVectorMath'); v.operation='SCALE'; j(col,v.inputs[0]); j(f,v.inputs['Scale']); j(v.outputs[0],b.inputs['Base Color']); q=N_.new('ShaderNodeBump'); q.inputs['Strength'].default_value=1.; q.inputs['Distance'].default_value=1.; j(h,q.inputs['Height']); j(q.outputs[0],b.inputs['Normal'])
    if trans: t=N_.new('ShaderNodeBsdfTranslucent'); j(v.outputs[0],t.inputs[0]); q=N_.new('ShaderNodeMixShader'); q.inputs[0].default_value=trans; j(b.outputs[0],q.inputs[1]); j(t.outputs[0],q.inputs[2]); j(q.outputs[0],N_['Material Output'].inputs[0])
    felt._M[k]=m; return m

# ================= hands and feet =================
def hand_shape(kind):
    """a small felt hand: wrist at 0, X towards the thumb, Y out of the palm, Z along the fingers -> distance shape"""
    B=np.array([[.0172,.0010,.0415],[.0058,.0004,.0440],[-.0056,.0004,.0432],[-.0166,.0012,.0398]]); L=np.array([.0335,.0372,.0345,.0275]); R=np.array([.0061,.0063,.0060,.0055])
    curl,fan,thumb=dict(flat=((3,3,3,4),(5,1,-3,-8),[(.0130,.001,.010),(.0225,.002,.020),(.0300,.003,.0315),(.0345,.003,.0410)]),relaxed=((20,26,32,38),(3,0,-2,-4),[(.0125,.003,.010),(.0205,.0075,.0205),(.0235,.0125,.0315),(.0225,.0165,.0405)]),
        press=((7,8,9,11),(12,3,-6,-15),[(.0130,.002,.010),(.0240,.004,.0185),(.0335,.0065,.0275),(.0405,.0085,.0350)]),hold=(None,(0,0,0,0),[(.0125,.003,.010),(.0165,.013,.0175),(.0135,.0275,.0255),(.0060,.0385,.0345)]))[kind]; fingers=[]
    for b,l,r,f,i in zip(B,L,R,fan,range(4)):
        if kind=='hold':      # round a stick of 12 mm radius that lies across the palm
            c=np.array([0,.0220,.0405]); q=np.radians(np.linspace(8,8+[128,136,132,120][i],7)); P=np.stack([np.full(7,b[0])*(1-.10*np.linspace(0,1,7)),c[1]-(.0120+r+.0004)*np.cos(q),c[2]+(.0120+r+.0004)*np.sin(q)],1)
        else:
            P=[b-np.array([0,0,.004]),b]; a=0.; d0=math.radians(f)
            for k,(q,w) in enumerate(((.42,.7),(.32,1.),(.26,.8))): a+=math.radians(curl[i])*w; P.append(P[-1]+l*q*np.array([math.sin(d0)*math.cos(a),math.sin(a),math.cos(d0)*math.cos(a)]))
        fingers.append(sdf.spline_tube(P,np.linspace(r*1.06,r*.90,len(P)),14))
    palm=sdf.blend(sdf.rounded_box((.0212,.0088,.0195),.0082,(.0002,.0002,.0265)),sdf.round_cone((0,0,-.012),(0,0,.012),.0125,.0140),sdf.ellipsoid((.0085,.0068,.0135),(.0135,.0045,.0165)),sdf.ellipsoid((.0070,.0060,.0130),(-.0140,.0036,.0190)),k=.008)
    return sdf.blend(sdf.blend(sdf.blend(*fingers,k=.0006),palm,k=.0060),sdf.spline_tube(thumb,[.0082,.0078,.0070,.0062],14),k=.0050)
HANDS=('flat','relaxed','hold','press'); TOES=('','_half','_claw')
def cast(name,cell,shape,*a):
    """the skin of a distance shape, shape(*a), as points and triangles; made once and kept on disk"""
    h=hashlib.md5((inspect.getsource(shape)+repr((a,cell))).encode()).hexdigest()[:12]; p=f'{KEEP}/cast_{name}_{h}.npz'
    if not os.path.exists(p): d=felt.meshing.mesh_sdf(shape(*a),cell=cell); t=p+f'.{os.getpid()}.npz'; np.savez(t,V=d.vertices.astype(np.float32),T=d.tris.astype(np.int32)); os.replace(t,p)
    z=np.load(p); return z['V'].astype(float),z['T']
def felt_part(name,shape,skin,cell,parent,R=np.eye(3),fuzz=(900,.0030),color=SKIN,seed=0,blush=None,keep=None):
    """a needle-felted part. shape: (function, its arguments); R turns the shape into the axes of its joint; blush(points): 0..1"""
    P,T=cast(name,cell,*shape); V=P@np.asarray(R).T; T=T if np.linalg.det(R)>0 else T[:,::-1]; o=mesh(name,V,(T,),skin,parent,attrs={'blush':blush(P) if blush else np.zeros(len(V))})
    if fuzz[0]: fluff(o,fuzz[0],fuzz[1],.00012,color,seed,spread=.75,curl=1.2,lift=.55,keep=keep,vary=.25)
    return o
def foot_shape(curl=0.):
    """a bare left foot: ankle at 0, toes to -Y, sole at z=-.048, big toe on the -X side. curl: 0..1 the toes claw the ground"""
    S=sdf; toes=[((-.0158,-.0760,-.0372),(-.0168,-.0905,-.0370),.0098,.0102),((-.0030,-.0770,-.0390),(-.0030,-.0925,-.0400),.0072,.0074),((.0072,-.0735,-.0393),(.0080,-.0885,-.0405),.0068,.0070),((.0160,-.0690,-.0396),(.0178,-.0825,-.0408),.0063,.0065),((.0232,-.0620,-.0400),(.0258,-.0735,-.0412),.0058,.0060)]
    foot=S.blend(S.ellipsoid((.0205,.0235,.0220),(.001,.0140,-.0262)),S.round_cone((0,.004,-.018),(.001,-.044,-.0290),.0205,.0165),S.ellipsoid((.0268,.0225,.0148),(.0030,-.0560,-.0330)),S.ellipsoid((.0135,.0300,.0120),(.0140,-.0250,-.0358)),S.round_cone((0,.002,.060),(0,.003,-.006),.0205,.0182),S.ellipsoid((.0060,.0070,.0075),(-.0165,.002,-.004)),S.ellipsoid((.0058,.0068,.0072),(.0165,.004,-.007)),k=.013)
    flat=S.rounded_box((.09,.16,.05),.001,(0,0,-.0980)); toes=S.blend(*[S.round_cone(a,b,r,t) if not curl else S.spline_tube([a,(a[0]*.5+b[0]*.5,a[1]*.45+b[1]*.55,b[2]+.0082*curl),(b[0],b[1]+.0050*curl,b[2]+.0040*curl),(b[0],b[1]+.0085*curl,b[2]-.0012*curl)],[r,r*1.02,t,t*.92],14) for a,b,r,t in toes],k=.0007); return S.subtract(S.blend(toes,foot,k=.0052),flat,k=.004)
def bone(a,b,ra,rb): return sdf.round_cone(a,b,ra,rb)
def chest_shape(): return sdf.blend(sdf.ellipsoid((.074,.050,.088),(0,0,.055)),sdf.round_cone((-.066,.002,.139),(.066,.002,.139),.025,.025),k=.02)
def belly_shape(): return sdf.blend(sdf.ellipsoid((.069,.056,.075),(0,-.006,.080)),sdf.ellipsoid((.074,.058,.066),(0,.006,-.002)),k=.03)
def calf_shape(): return sdf.blend(sdf.round_cone((0,0,0),(0,0,-.200),.0275,.0185),sdf.ellipsoid((.021,.022,.055),(0,.010,-.070)),k=.02)
def foot_blush(P): t=np.exp(-((P[:,1]+.090)/.014)**2)*.9; h=np.exp(-(((P[:,1]-.030)/.016)**2+((P[:,2]+.030)/.018)**2))*.8; b=np.exp(-(((P[:,1]+.058)/.016)**2+((P[:,2]+.046)/.008)**2))*.7; return np.clip(t+h+b,0,1)
def plain_head(parent):
    """stand-in until the real head comes: a felt ball with a bob of black hair and two beads for eyes"""
    skin=mat('wool',SKIN,scale=8.); o=solid('head',sdf.ellipsoid((.130,.122,.140),(0,0,.145)),skin,.008,parent); hair=solid('bob',sdf.subtract(sdf.ellipsoid((.150,.142,.160),(0,0,.145)),sdf.blend(sdf.ellipsoid((.098,.10,.095),(0,-.13,.110)),sdf.rounded_box((.2,.2,.05),.02,(0,-.04,-.030)),k=.02),k=.012),mat('wool','#17130f',scale=6.),.007,parent); fluff(hair,9000,.012,.00025,'#1a1613',4,spread=.15,curl=.3,flow=lambda P:np.stack([P[:,0]*0,P[:,1]*0,-np.ones(len(P))],1),lift=.35)
    for x in (-.048,.048): bead('eye',.0115,parent,(x,-.116,.122))
    seam([(x,-.121+x*x*3,.070-abs(x)*.12) for x in np.linspace(-.016,.016,7)],.0011,'#8a4a40',parent); return o
# ================= the girl =================
JOINTS=dict(hips=('root',(0,0,.475)),spine=('hips',(0,.004,.050)),chest=('spine',(0,0,.090)),neck=('chest',(0,-.004,.200)),arm=('chest',(.092,.002,.142)),fore=('arm',(0,0,-.145)),hand=('fore',(0,0,-.135)),thigh=('hips',(.045,0,-.020)),shin=('thigh',(0,0,-.205)),foot=('shin',(0,0,-.202)),pad=('chest',(.066,0,.178)),
    pack=('chest',(0,.124,.020)))      # a backpack hangs at the joint pack, its flat side at y=0
LIMBS=('arm','fore','hand','thigh','shin','foot','pad'); LIFT,SPREAD=48,9      # the sewing pose: arms lifted, legs apart (degrees)
def rot(e):
    x,y,z=e; cx,sx,cy,sy,cz,sz=math.cos(x),math.sin(x),math.cos(y),math.sin(y),math.cos(z),math.sin(z); return np.array([[cy*cz,sx*sy*cz-cx*sz,cx*sy*cz+sx*sz],[cy*sz,sx*sy*sz+cx*cz,cx*sy*sz-sx*cz],[-sy,sx*cy,cx*cy]])
def frame(loc,e,k=1.): M=np.eye(4); M[:3,:3]=rot(e)*k; M[:3,3]=loc; return M
def world_of(o):
    M=np.array(o.matrix_basis)
    while o.parent is not None: M=np.array(o.parent.matrix_basis)@np.array(o.matrix_parent_inverse)@M; o=o.parent
    return M
def put(M,P): return np.asarray(P)@M[:3,:3].T+M[:3,3]
def between(A,B,t):
    """a pose between two poses (dicts as from Girl.state()), t: 0..1; every joint takes the shortest way"""
    if t>=1: return dict(B)
    q={}
    for k,b in B.items():
        a=A.get(k,b)
        if k in ('slide','up'): q[k]=a+(b-a)*t
        else: x=Euler(a[3:]).to_quaternion(); y=Euler(b[3:]).to_quaternion(); q[k]=np.r_[a[:3]+(b[:3]-a[:3])*t,tuple(x.slerp(y,t).to_euler('XYZ',Euler(a[3:])))]
    return q
_GIRLS=[]
def _follow(*_,photo=False):
    """Blender calls this whenever something has moved and before every picture: the clothes of every girl follow her"""
    for g in _GIRLS[:]:
        try: g.root.name
        except ReferenceError: _GIRLS.remove(g); continue
        if (g.home is not None or photo) and g.away is None and not g.busy: g.drape()
def _photo(*_): _follow(photo=True)
class Girl(Puppet):
    """see girl()"""
    def __init__(s,head=None,parent=None,loc=(0,0,0),rot=(0,0,0),coat=True,scarf=True):
        s.up={'root':None}; super().__init__('girl',parent,loc,rot)
        for k,(p,l) in JOINTS.items():
            if k in LIMBS:
                for m,a in SIDES: s.joint(k+a,p+a if p in LIMBS else p,(l[0]*m,l[1],l[2]))
            else: s.joint(k,p,l)
        s.solids=[('floor',0.)]; s.slide=[0.,0.]; s.g={}; s.kind={}; s.claw={}; s.book={}; s.ice={}; s.home=s.base=s.last=s.away=None; s.busy=s.frozen=False
        b=s.state()
        for m,a in SIDES: b['arm'+a][4]=-m*math.radians(LIFT); b['thigh'+a][4]=-m*math.radians(SPREAD)
        b['root'][:]=0; s.bind=b; s.MB=s.frames(b,home=True); s._skin(); s.head=(head or plain_head)(s.j['neck']); s._measure(); s._pyjamas()
        if coat: s._coat()
        if scarf: s._scarf()
        s.hand('L','relaxed').hand('R','relaxed').toes('L',0).toes('R',0); _GIRLS.append(s)
        for h,f in ((bpy.app.handlers.depsgraph_update_post,_follow),(bpy.app.handlers.render_pre,_photo)):
            if f not in h: h.append(f)
    def joint(s,k,parent='root',loc=(0,0,0),rot=(0,0,0)): s.up[k]=parent; return super().joint(k,parent,loc,rot)
    # ---- poses as numbers, so that the cloth can travel from one to the next
    def state(s):
        """the present pose as numbers: joint -> place and turn; for tween() and set()"""
        r=s.j['root']; q={k:np.r_[tuple(o.location),tuple(o.rotation_euler)].astype(float) for k,o in s.j.items() if k in s.rest or k=='root'}; q['slide']=np.array(s.slide,float); q['up']=(np.eye(4) if r.parent is None else world_of(r.parent)@np.array(r.matrix_parent_inverse)).ravel(); return q
    def set(s,q):
        """puts all joints (not the root) where state() found them"""
        s.slide=[float(v) for v in q['slide']]
        for k,v in q.items():
            if k not in ('slide','up','root'): s.j[k].location=v[:3]; s.j[k].rotation_euler=v[3:]
        return s
    def tween(s,a,b,t):
        """the pose between a and b, t: 0..1 (beyond: overshoot is cut off). a, b: names of poses for take() or what state() has returned. The root stays where it is; the hands change at the middle"""
        A,B=(s._known(x) if isinstance(x,str) else (x,{},{}) for x in (a,b)); s.set(between(A[0],B[0],float(max(0,min(1,t))))); v=list(s.slide); _,K,C=A if t<.5 else B
        [s.hand(sd,k) for sd,k in K.items()]; [s.toes(sd,k) for sd,k in C.items()]; s.slide=v; return s
    def _known(s,name):
        """a pose from take() as numbers, without touching her"""
        if name not in s.book:
            q,k,c,h=s.state(),dict(s.kind),dict(s.claw),s.home; s.home=h or {}; s.take(name); s.book[name]=(s.state(),dict(s.kind),dict(s.claw)); s.home=h; [s.hand(a,v) for a,v in k.items()]; [s.toes(a,v) for a,v in c.items()]; s.set(q)
        return s.book[name]
    def frames(s,q,home=False):
        """world matrix of every joint for the pose q (home: without the place of the root)"""
        M={None:np.eye(4) if home else np.asarray(q['up']).reshape(4,4)}; big=s.j['root'].scale[0]
        for k in q:
            if k not in ('slide','up'): M[k]=M[s.up[k]]@frame(q[k][:3],q[k][3:],big if k=='root' and not home else 1.)
        for m,a in SIDES:      # the padded shoulder of the coat follows the arm when it goes up
            d=M['chest'][:3,:3].T@M['arm'+a][:3,:3]@np.array([0,0,-1.]); up=math.acos(max(-1,min(1,-d[2]/np.linalg.norm(d)))); v=q['pad'+a]; M['pad'+a]=M['chest']@frame(v[:3],v[3:]+[0,-m*math.radians(46)*float(step(1.0,2.9,up)),0])
        return M
    def _chain(s,o):
        """the joint of hers on which an object hangs (or None) and the object's place from there"""
        T=np.eye(4)
        while o is not None:
            for k,q in s.j.items():
                if q is o: return k,T
            T=np.array(o.matrix_parent_inverse if o.parent else Matrix())@np.array(o.matrix_basis)@T; o=o.parent
        return None,T
    def _at(s,at,M):
        """matrix of a joint name, an object or None"""
        if at is None: return np.eye(4)
        if isinstance(at,str): return M[at]
        k,T=s.ice[id(at)] if s.frozen else s._chain(at); return M[k]@T if k else T
    def shapes(s,M,gap=.003,head=False,t=1.,who=None):
        """the body and everything around it as a table of simple shapes for the solver. t: 0..1 how far the things around have arrived, who: the garment that asks"""
        T=[]; row=lambda k,mu,*d,to=0xffff:T.append(np.r_[k,mu,to,gap,d,np.zeros(20-len(d))]); big=who=='coat'; pad=.020 if big else 0.
        def cone(j,a,b,ra,rb,mu=.4): row(0,mu,*put(M[j],a),*put(M[j],b),ra,rb)
        def egg(R,c,r,mu=.4): row(1,mu,*put(R,c),*R[:3,0],*R[:3,1],*R[:3,2],*r)
        egg(M['hips'],(0,.006,-.002),(.078,.062,.070)); egg(M['spine'],(0,-.006,.030),(.073,.060,.075)); egg(M['chest'],(0,0,.055),(.078,.054,.090)); cone('chest',(-.068,.002,.140),(.068,.002,.140),.028,.028); cone('chest',(0,0,.14),(0,-.004,.215),.030,.027)
        for m,a in SIDES:
            egg(M['hips'],(.036*m,.022,-.040),(.046,.046,.046)); cone('arm'+a,(0,0,0),(0,0,-.145),.026+pad*.8,.021+pad); cone('fore'+a,(0,0,0),(0,0,-.135),.021+pad,.0155+pad*.7); c,r=dict(hold=((-.016*m,0,-.042),(.034,.026,.032)),relaxed=((-.008*m,-.004,-.046),(.024,.028,.036))).get(s.kind.get(a),((-.002*m,-.004,-.048),(.013,.029,.044))); egg(M['hand'+a],c,r); cone('hand'+a,(0,0,.004),(-.003*m,-.0095,-.021),.0165,.0195)      # the ball of the thumb
            cone('thigh'+a,(0,0,0),(0,0,-.205),.043,.031); cone('shin'+a,(0,.002,-.020),(0,0,-.202),.031,.020); cone('foot'+a,(0,.016,-.024),(-.014*m,-.084,-.034),.025,.0175); cone('foot'+a,(.004*m,.010,-.026),(.018*m,-.072,-.036),.022,.0150)
            if who=='top' and 'coat' in s.g and s.g['coat']['on']: row(4,.2,*put(M['arm'+a],(0,0,-.03)),*put(M['fore'+a],(0,0,0)),*put(M['hand'+a],(0,0,-.03)),.046,.036,.031,to=0x10000 if m>0 else 0x40000)
            if big: cone('pad'+a,(-.012*m,.004,-.032),(.176*m,.004,-.042),.037,.034)      # shoulder pads
        if big: egg(M['chest'],(0,.012,.050),(.140,.092,.125),.25); egg(M['spine'],(0,.010,.020),(.128,.096,.120),.25)      # heavy wool keeps the shape of the man who wore it
        if head: egg(M['neck'],*s.skull,.8); [egg(M['neck'],*b,.5) for b in s.bob]
        return np.array(T+s._things(M,gap,t))
    def _things(s,M,gap=.003,t=1.):
        """the rows for everything in around()"""
        T=[]; row=lambda k,mu,*d,to=0xffff:T.append(np.r_[k,mu,to,gap,d,np.zeros(20-len(d))]); low=(1-t)*.6
        for k,*d in s.solids:
            if k=='floor': row(3,.7,0,0,d[0]-low,0,0,1)
            elif k=='box': lo,hi=np.array(d[0],float),np.array(d[1],float); row(2,.7,*((lo+hi)/2-[0,0,low]),1,0,0,0,1,0,0,0,1,*((hi-lo)/2),d[2] if len(d)>2 else .012)
            elif k=='table':
                if t<.7: continue
                lo,hi=np.array(d[0],float),np.array(d[1],float); row(2,.6,*((lo+hi)/2),1,0,0,0,1,0,0,0,1,*((hi-lo)/2),d[2] if len(d)>2 else .008); row(5,.6,lo[0]-.006,lo[1]-.006,hi[2]-.16,hi[0]+.006,hi[1]+.006,hi[2],to=0x20000)
            else:
                R=s._at(d[0],M)
                if k=='ball': row(1,.6,*put(R,d[1]),*R[:3,0],*R[:3,1],*R[:3,2],*(np.broadcast_to(np.asarray(d[2],float),(3,))*max(t,.08)))
                elif k=='rod': row(0,.5,*put(R,d[1]),*put(R,d[2]),max(d[3]*t,.001),max(d[3]*t,.001))
                elif k=='slab': row(2,.6,*put(R,d[1]),*R[:3,0],*R[:3,1],*R[:3,2],*(np.array(d[2],float)*max(t,.08)),(d[3] if len(d)>3 else .01)*max(t,.08))
        return T
    def _pins(s,k,M,q):
        """where the stiffened parts of a garment want to be, and what holds the sleeves of the coat on the wrists"""
        g=s.g[k]; i,st,names,W,X=g['hold']; T=sum(W[:,[f]]*put(M[n]@np.linalg.inv(s.MB[n]),X) for f,n in enumerate(names)); I=[i]; D=[np.column_stack([st,T,np.zeros((len(i),3))])]
        for (m,a),v in zip(SIDES,q['slide']) if 'sleeve' in g else ():
            ids,along,L,A0=g['sleeve'][a]; m0=np.linalg.norm(M['hand'+a][:3,3]-put(M['pad'+a]@np.linalg.inv(s.MB['pad'+a]),A0))+.012; mw=m0+v*max(0,L+.014-m0); f=M['fore'+a][:3,:3]@np.array([0,0,-1.]); d=along-mw; w=np.clip(1-np.abs(d)/.034,0,1)*.16; n=w>.004; I.append(ids[n]); D.append(np.column_stack([w[n],M['hand'+a][:3,3]+f*d[n][:,None],np.tile(f,(n.sum(),1))]))
        return np.concatenate(I),np.vstack(D)
    def _go(s,A,B,n,s1,s2,arrive=False,still=()):
        """move the body from pose A to pose B in n steps; the clothes come along, fall and rest"""
        MA=s.frames({k:A.get(k,B[k]) for k in B}); on=[k for k,g in s.g.items() if g['on']]
        for i in range(1,n+1):
            t=min(1.,i/n/.72) if arrive else i/n; tt=max(0.,min(1.,(i/n-.30)/.66)) if arrive else 1.; q=between(A,B,t); M=s.frames(q); last=i==n
            for k in on:
                if k in still: continue
                g=s.g[k]; C=g['C']; D=np.stack([M[b]@np.linalg.inv(MA[b]) for b in C.bones]); C.x=np.einsum('pb,bij,pj->pi',C.W,D[:,:3,:3],C.x)+C.W@D[:,:3,3]; low=[s.g[z] for z in g['over'] if z in on]; sh=None
                if low: sh=(np.vstack([z['C'].x for z in low]),np.vstack([normals(z['C'].x,z['C'].Q)*z['sign'][:,None] for z in low]),g['apart'],g['reach'],1)
                if not last: C.v=C.v*.3
                C.fall(s.shapes(M,g['gap'],g['head'],tt,k),steps=s2 if last else s1,d=g['d'],pins=s._pins(k,M,q),shell=sh,mu=g['mu'],damp=g.get('damp',.985))
            MA=M
    # ---- what the director uses
    def around(s,*things):
        """everything the clothes must not go through, in world metres (at: joint name, object or None = the world):
        ('floor',z)  ('box',(x0,y0,z0),(x1,y1,z1),round)  ('table',(x0,y0,z0),(x1,y1,z1),round) = a board on which sleeves and scarf come to lie  ('ball',at,centre,radii)  ('rod',at,a,b,radius)  ('slab',at,centre,half sizes,round)"""
        if list(things)!=s.solids: s.solids=list(things); s.home is None or s._mark(s.home)
        return s
    def pair(s,**k):
        """like pose(), for both sides at once: pair(arm=(x,y,z)) sets armL to (x,y,z) and armR to its mirror image (x,-y,-z)"""
        return s.pose(**{a+'L':v for a,v in k.items()},**{a+'R':(v[0],-v[1],-v[2]) for a,v in k.items()})
    def sleeve(s,side,v):
        """0: the hand is hidden deep in the hanging sleeve of the coat .. 1: the sleeve is pushed back, the hand sticks out"""
        s.slide['LR'.index(side)]=float(v); return s
    def hand(s,side,kind):
        """kind: flat (raised as in school), relaxed, hold (round a stick of radius .012 along Y of the joint gripL/R; pushes the sleeve back to .8), press (flat against the head), or None"""
        s.kind[side]=kind; i='LR'.index(side)
        if kind=='hold': s.slide[i]=max(s.slide[i],.8)
        for k in HANDS: s._see(s.p[f'hand{side}_{k}'],k==kind)
        return s
    def toes(s,side,v):
        """the foot has three sets of toes: 0 = resting, .5 = tense, 1 = clawed into the ground"""
        s.claw[side]=float(v)
        for k,w in zip(TOES,(0,.5,1)): s._see(s.p['foot'+side+k],abs(v-w)<=.25 or (w==1 and v>1))
        return s
    def _see(s,o,on):
        o.hide_render=not on
        for c in o.children: s._see(c,on)
    def _limb(s,side,names,to,hint,at,sign):
        """bends a limb of two bones so that its end comes to the point `to`. returns what is needed to turn its end"""
        m=1 if side=='L' else -1; M=s.frames(s.state()); A=np.eye(4) if at is None else M[at]; V=lambda v:A[:3,:3]@(np.asarray(v,float)*[m,1,1.])/np.linalg.norm(A[:3,0]); P,L,E_=(n+side for n in names); C=M[s.up[P]]; k=np.linalg.norm(C[:3,0]); R=C[:3,:3]/k; S=M[P][:3,3]; T=put(A,to); a,b=(-JOINTS[n][1][2]*k for n in names[1:]); d=T-S; l=np.linalg.norm(d); u=d/l; l=min(l,(a+b)*.998); h=V(hint); h=unit(h-u*(h@u))
        c=(a*a+l*l-b*b)/(2*a*l); K=S+u*a*c+h*a*math.sqrt(max(0,1-c*c)); f=unit(S+u*l-K); z=-unit(K-S); y=(f-z*(f@z))*sign; y=unit(y) if np.linalg.norm(y)>1e-4 else unit(np.cross(z,[1,0,0])); x=np.cross(y,z); Q=np.stack([x,y,z],1); deg=lambda B:tuple(math.degrees(v) for v in Matrix(B.tolist()).to_euler('XYZ')); bend=sign*math.degrees(math.acos(max(-1,min(1,-(f@z))))); s.pose(**{P:deg(R.T@Q),L:(bend,0,0)}); return m,V,Q@rot((math.radians(bend),0,0)),deg,E_
    def reach(s,side,to,elbow=(.5,.6,-1.),fingers=None,palm=None,at=None):
        """bends the arm so that the wrist comes to the point `to` (or as near as the arm is long). at: None = points and directions are given in the axes of the world, or the name of a joint, e.g. 'root', 'neck'.
        elbow: where the elbow points, fingers, palm: where the fingers point and the palm looks; x of the three directions is always outwards (away from the middle of her body). Without fingers and palm the hand follows the forearm"""
        m,V,F,deg,E=s._limb(side,('arm','fore','hand'),to,elbow,at,-1); hz=-unit(V(fingers)) if fingers is not None else F[:,2]; p=V(palm) if palm is not None else -m*F[:,0]; hx=-m*unit(p-hz*(p@hz)); return s.pose(**{E:deg(F.T@np.stack([hx,np.cross(hz,hx),hz],1))})
    def aim(s,side,target,thumb=False):
        """turns the fist (after reach) so that what it holds points at a place in the world: with the side of the little finger (a torch held like a dagger, light falls down), thumb=True: with the side of the thumb (a torch under the chin, a hammer)"""
        M=s.frames(s.state()); F=M['fore'+side][:3,:3]; k=np.linalg.norm(F[:3,0]); F=F/k; H=M['hand'+side]; m=1 if side=='L' else -1; Q=H[:3,:3]/k; t=np.asarray(target,float)
        for _ in range(3): a=unit(t-(H[:3,3]+Q@np.array([-m*.022,0,-.0405])*k)); z=F[:,2]-a*(F[:,2]@a); z=unit(z) if np.linalg.norm(z)>.05 else unit(Q[:,2]-a*(Q[:,2]@a)); y=-a if thumb else a; Q=np.stack([np.cross(y,z),y,z],1)
        return s.pose(**{'hand'+side:tuple(math.degrees(v) for v in Matrix((F.T@Q).tolist()).to_euler('XYZ'))})
    def tread(s,side,to,knee=(.15,-1,.2),toes=None,sole=None,at=None):
        """the same for a leg: the ankle comes to the point `to` (.048 above the ground when she stands), knee: where the knee points, toes, sole: where the toes point and the sole looks"""
        m,V,F,deg,E=s._limb(side,('thigh','shin','foot'),to,knee,at,1); z=-unit(V(sole)) if sole is not None else F[:,2]; y=-V(toes) if toes is not None else F[:,1]; y=unit(y-z*(y@z)); return s.pose(**{E:deg(F.T@np.stack([np.cross(y,z),y,z],1))})
    def take(s,name):
        """sets all joints, hands and sleeves to a tested pose; afterwards change single things with pose, shift, reach, tread, hand, sleeve, toes, clasp. The clothes follow by themselves. The first take() is the home of the shot (see settle).
        root on the floor:  stand, together (feet side by side), school (standing, right hand up as in school), ears (both hands on the ears, shoulders up), hug (arms round a toy that sits at (0,-.165,-.10) from the joint chest),
                            walk (a step, left foot in front), kneel (sitting on her heels, hands on the thighs), crouch (squatting, right hand to the ground in front), wipe (the nose with the hanging right sleeve), give (right arm straight out)
        root .395 under the seat, a table .615 above the root:  sit (cross-legged), judge (both hands on the table, the right one holds the hammer), gavel (the same, hammer up), lean (far over the table), beam (lean, the left arm with the torch stretched out over the edge), tower, strike (on her knees, thighs upright, chest and shoulders wide, left arm with the torch out to the side, strike: hammer up. For cameras far below: in the other poses the table hides the shoulders),
                            loom (shoulders and elbows up: the giant), shrink (the giant loses courage), chin (left fist with the torch under the chin), me (chin, right hand up as in school)
        root .075 above the floor and turned by rot=(-90,0,0):  lie (on her back)"""
        for k in s.rest: s.pose(**{k:(0,0,0)}); s.shift(**{k:(0,0,0)})
        big='coat' in s.g and s.g['coat']['on']; r=lambda sd,p,**k:s.reach(sd,p,at='root',**k); l=lambda sd,p,**k:s.tread(sd,p,at='root',**k); s.slide=[0.,0.]
        def sit(): l('L',(.012,-.118,.426),knee=(1,-.7,.05),toes=(-1,-.55,-.05),sole=(-.35,.55,-.75)); l('R',(-.004,-.206,.424),knee=(1,-.8,.05),toes=(-1,-.45,-.05),sole=(-.30,.50,-.80))
        def table(y): r('L',(.125,y,.642),fingers=(-.5,-1,-.06),palm=(0,0,-1),elbow=(1,.3,-.4)); r('R',(-.145,y,.655),fingers=(-.25,-1,0),palm=(-1,0,-.15),elbow=(1,.3,-.4)); s.hand('R','hold')
        def up(): s.shift(armR=(-.004,0,.026)); r('R',(-.226,-.028,1.005),elbow=(1,-.5,.1),fingers=(-.02,-.05,1),palm=(0,-1,0)); s.hand('R','flat').sleeve('R',.95)
        down=dict(arm=(-4,-46,0),fore=(-8,44,0)) if big else dict(arm=(-3,-9,0),fore=(-14,2,0)); s.hand('L','relaxed').hand('R','relaxed').toes('L',0).toes('R',0)
        if name=='stand': s.pair(**down)
        elif name=='together': s.pair(thigh=(0,2.6,0),foot=(0,-2.6,0),**down)
        elif name=='sit': s.pair(arm=(-22,-26,0),fore=(-48,20,0)); sit()
        elif name in ('judge','gavel'):
            s.pose(spine=(6,0,0),chest=(4,0,0),neck=(3,0,0)); sit(); table(-.24)
            if name=='gavel': r('R',(-.250,-.110,.935),elbow=(1,.1,-.5),fingers=(-.25,-.85,.45),palm=(-1,.25,-.10))
        elif name in ('lean','beam'):
            s.pose(hips=(10,0,0),spine=(16,0,0),chest=(14,0,0),neck=(-24,0,0)); sit(); table(-.33)
            if name=='beam': s.shift(armL=(.004,-.016,.004)); r('L',(.175,-.62,.70),elbow=(1,.2,-.3),fingers=(.05,-.83,.55),palm=(-1,0,0)); s.hand('L','hold')
        elif name in ('loom','shrink'):
            sit(); q=dict(loom=((8,7,3),-5,(.050,0,.040),(.012,0,.034),(.235,-.150,.655),(1,-.05,.70)),shrink=((13,12,2),4,(-.004,-.006,.052),(-.030,-.004,.052),(.120,-.215,.650),(1,.35,-.35)))[name]
            s.pose(spine=(q[0][0],0,0),chest=(q[0][1],0,0),neck=(q[0][2],0,0)); s.pair(pad=(0,q[1],0)); m_=np.array([-1,1,1]); s.shift(armL=q[2],armR=tuple(q[2]*m_),padL=q[3],padR=tuple(q[3]*m_))
            for m,a in SIDES: r(a,(q[4][0]*m,*q[4][1:]),elbow=q[5],fingers=(-.2,-1,-.05),palm=((0,0,-1) if a=='L' or name=='shrink' else (-1,0,-.15)))
            s.hand('R','hold')
        elif name in ('tower','strike'):      # on her knees, thighs upright, chest out: the giant for cameras far below
            s.shift(hips=(0,.012,.186)); s.pose(hips=(2,0,0),spine=(5,0,0),chest=(4,0,0),neck=(9,0,0)); [l(a,(.062*m,.205,.428),knee=(.1,-1,-.6),toes=(-.1,1,-.05),sole=(0,.05,1)) for m,a in SIDES]
            s.pair(pad=(0,-7,0)); s.shift(armL=(.050,-.012,.030),armR=(-.050,-.006,.030),padL=(.052,-.012,.036),padR=(-.052,-.012,.036)); r('L',(.375,-.235,.985),elbow=(1,.3,-.5),fingers=(.55,-.60,.34),palm=(-.67,-.34,.48)); s.hand('L','hold')
            if name=='tower': r('R',(-.300,-.170,.700),elbow=(1,-.05,.25),fingers=(-.15,-1,-.05),palm=(-1,0,-.1))
            else: r('R',(-.375,-.090,1.135),elbow=(1,-.1,-.5),fingers=(.12,-.72,.62),palm=(-1,-.1,-.10))
            s.hand('R','hold')
        elif name in ('chin','me'):
            s.pose(spine=(5,0,0),chest=(3,0,0),neck=(2,0,0)); sit(); r('L',(.052,-.205,.672),elbow=(1,-.1,-.5),fingers=(-1,-.12,.03),palm=(0,1,.05)); s.hand('L','hold')
            if name=='chin': r('R',(-.140,-.215,.640),fingers=(-.6,-1,-.06),palm=(0,0,-1),elbow=(1,.3,-.4))
            else: up()
        elif name=='school': s.pair(**down); s.pose(chest=(0,3,0),neck=(0,-4,0)); up()
        elif name=='ears':
            s.pose(spine=(8,0,0),chest=(6,0,0),neck=(14,0,0)); s.shift(armL=(-.004,0,.034),armR=(.004,0,.034)); (_,y,z),(x,_,_)=s.skull
            for m,a in SIDES: s.reach(a,(m*(x+.012),y-.012,.066),elbow=(1,-.45,-.25),fingers=(-.10,.12,1),palm=(-1,0,.02),at='neck'); s.hand(a,'press')
        elif name=='hug':
            s.pose(spine=(-3,0,0),neck=(9,0,-7)); r('L',(.070,-.205,.598),fingers=(-1,-.42,.05),palm=(-.3,1,0),elbow=(1,.2,-.5)); r('R',(-.078,-.200,.560),fingers=(-1,-.42,.0),palm=(-.3,1,0),elbow=(1,.2,-.5))
        elif name=='walk':
            s.pose(thighL=(-27,0,0),shinL=(14,0,0),footL=(9,0,0),thighR=(14,0,0),shinR=(26,0,0),footR=(12,0,0),spine=(4,0,-3),chest=(1,0,-4),neck=(-3,0,6)); d=down; s.pose(armL=(16,d['arm'][1],0),foreL=(-10,d['fore'][1],0),armR=(-22,-d['arm'][1],0),foreR=(-22,-d['fore'][1],0))
        elif name=='kneel':
            s.shift(hips=(0,0,-.303)); s.pose(hips=(3,0,0),spine=(5,0,0),chest=(3,0,0),neck=(4,0,0)); [l(a,(.040*m,.036-.004*(m<0),.030),knee=(.24,-1,.15),toes=(-.18,1,-.02),sole=(0,.05,1)) for m,a in SIDES]
            [r(a,(.082*m,-.118,.178),elbow=(1,.5,-.2),fingers=(-.35,-1,-.30),palm=(-.1,0,-1)) for m,a in SIDES]
        elif name=='crouch':
            s.shift(hips=(0,.062,-.272)); s.pose(hips=(20,0,0),spine=(16,0,0),chest=(12,0,0),neck=(-22,0,0)); [l(a,(.050*m,0,.048),knee=(.42,-1,.6),toes=(.22,-1,0),sole=(0,0,-1)) for m,a in SIDES]
            r('L',(.100,-.150,.300),elbow=(1,.3,-.2),fingers=(-.6,-1,-.4),palm=(-.2,.1,-1)); r('R',(-.080,-.250,.130),elbow=(1,.2,.1),fingers=(.1,-.9,-.35),palm=(-1,0,-.1)); s.sleeve('R',.8)
        elif name=='wipe': s.pair(**down); s.pose(chest=(3,0,4),neck=(9,0,-8)); s.shift(armR=(0,-.004,.014)); s.reach('R',(-.048,-.172,.078),elbow=(1,-.35,-.75),fingers=(-1,-.02,.22),palm=(0,1,.1),at='neck')
        elif name=='give': s.pair(**down); s.pose(spine=(2,0,0),chest=(2,0,3),neck=(-2,0,-3)); s.shift(armR=(0,-.010,.004)); r('R',(-.070,-.33,.735),elbow=(.5,.2,-1),fingers=(-.05,-1,.06),palm=(-1,0,0)); s.hand('R','hold')
        elif name=='lie': s.pose(spine=(8,0,0),chest=(9,0,0),neck=(-14,0,0)); s.pair(arm=(6,-20,0),fore=(-10,16,0),thigh=(2,-4,0),foot=(28,0,10))
        else: raise ValueError(name)
        if s.home is None: s._mark()
        return s
    def clasp(s,toy,half=.080,high=.105,far=0.,sides='LR',sleeve=.75):
        """her hands take a toy at both sides and stay there wherever it goes: move the toy, then call clasp(toy) again. toy: a puppet or an object. half: from the middle of the toy to the palms, high: height of the hands over its origin,
        far: metres that the hands are already (or still) away from it, sides: which hands, sleeve: how far the sleeves are pushed back"""
        o=getattr(toy,'root',toy); W=s.frames(s.state()); R=W['root']; I=np.linalg.inv(R); p=put(I,np.array(world_of(o))[:3,3]); c=put(I,W['chest'][:3,3]); u=unit((p-c)*[1,1,0]); v=np.array([-u[1],u[0],0])
        for m,a in SIDES:
            if a in sides: w=v*m; q=p+w*(half+.012+far)+np.array([0,0,high])-u*.040; f=(u*1.-w*.10+[0,0,-.10])*[m,1,1]; s.hand(a,'relaxed').sleeve(a,sleeve).reach(a,q,elbow=(1,.25,-.45),fingers=f,palm=(-w)*[m,1,1],at='root')
        return s
    def satchel(s,B,loc=(0,-.020,.072),rot=(5,0,0)):
        """puts the backpack B = props.backpack('worn') on her back: it hangs at the joint pack; its own stiff straps are replaced by straps that are sewn on to the coat and follow every fold. Call it once, before settle()"""
        r=B.root; r.parent=s.j['pack']; r.matrix_parent_inverse=Matrix(); r.location=loc; r.rotation_euler=[math.radians(v) for v in rot]
        for k in ('strapL','strapR'): s._see(B.p[k],False)
        s.straps(); s.solids=[*s.solids,('slab',r,(0,.060,-.030),(.098,.050,.126),.035)]; s.home is None or s._mark(s.home); s.p['satchel']=B; return s
    def straps(s,color='#7fc4ea',wide=.032,half=.056,over=.128,top=.098,low=-.070):
        """two padded straps of a backpack, sewn on to the outermost garment so that they follow every fold; call it once, before settle(). half, over: distance of the straps from the middle at the backpack and on the shoulder,
        top, low: height of their ends on the back, measured from the joint pack. returns the two straps"""
        k='coat' if 'coat' in s.g and s.g['coat']['on'] else 'top'; g=s.g[k]; S,C=g['S'],g['C']; X=C.X; zp=put(s.MB['pack'],(0,0,0))[2]; out=[]; B=C.grid['back']; nB=B.shape[1]-1; q=np.linspace(-1,1,7); m_=fabric('cloth',color,7.,bump=.6,tone=.35,sheen=.35); row=lambda G,z,c:float(np.interp(z,X[G[:,int(c)],2],np.arange(len(G))));
        for m,a in SIDES:
            F=C.grid['front'+a]; R=len(F)-1; b=B if m>0 else B[:,::-1]; at_=lambda G,r,x:float(np.interp(-x,-np.abs(X[G[int(round(r)),:G.shape[1] if G is F else nB//2+1],0]),np.arange(G.shape[1] if G is F else nB//2+1))); r0=row(b,zp+top,8); lo=row(F,zp+low,2); I=[];W=[]
            t=np.linspace(0,1,9); rb=r0+(R-r0)*t; cb=np.array([at_(b,r,half+(over-half)*float(step(-.2,1.1,u))) for r,u in zip(rb,t)]); t=np.linspace(0,1,24); rf=R+(lo-R)*t; cf=np.array([at_(F,r,over+.010*u) for r,u in zip(rf,t)])*(1-step(.42,1.02,t)); rl=row(b,zp+low-.012,16); un=np.array([(lo+(rl-lo)*u,at_(b,rl,.084)*u) for u in np.linspace(0,1,14)])
            sm=lambda r,c:bez(np.stack([r,c,0*r],1)[np.linspace(0,len(r)-1,6).astype(int)],len(r))[:,:2]; back=lambda L:np.stack([L[:,0],L[:,1] if m>0 else nB-L[:,1]],1); lines=[('back',back(sm(rb,cb))),('front'+a,sm(rf,cf)),('back',back(un))]
            for n,L in lines:
                G=C.grid[n]; T=np.gradient(L,axis=0); ri=np.clip(L[:,0].astype(int),0,len(G)-2); ci=np.clip(L[:,1].astype(int),0,G.shape[1]-2); hr=np.linalg.norm(X[G[ri+1,ci]]-X[G[ri,ci]],axis=1); hc=np.linalg.norm(X[G[ri,ci+1]]-X[G[ri,ci]],axis=1)+1e-6; t=unit(np.stack([T[:,0]*hr,T[:,1]*hc],1)); sd=m if n=='back' else -1; w_=q[None]*wide/2; ids,w=S.spots(n,L[:,:1]-t[:,1:]*w_/hr[:,None]*sd,L[:,1:]+t[:,:1]*w_/hc[:,None]*sd); I.append(ids); W.append(w)
            I,W=np.concatenate(I),np.concatenate(W); h=np.where(np.abs(q)==1,-.0008,.0078-.0018*q**2)[None]*np.ones((len(I),1)); out.append(S.cover('strap',I,W,m_,h,flip=m<0)); z=len(I)//3*3
            for j_ in (1,5): S._sew((mix(color,'#ffffff',.35),.0008,5),I[:z,j_].reshape(-1,3,4),W[:z,j_].reshape(-1,3,4),np.tile(np.array([.0056,.0078,.0056]),(z//3,1)),1)
        S.finish(); s.last=None
        if 'scarf' in s.g: s.g['scarf']['apart']=.0135; s.home is None or s._mark(s.home)
        return out
    def wear(s,coat=None,scarf=None):
        """take coat or scarf off (False) or put them on (True)"""
        for k,v in (('coat',coat),('scarf',scarf)):
            if v is not None and k in s.g and s.g[k]['on']!=bool(v): s.g[k]['on']=bool(v); s.g[k]['S'].show(v); s.book={}; s.home is None or s._mark(s.home)
        return s
    def show(s,on=True):
        """hide the whole girl (False) or bring back exactly what was visible before (True)"""
        if not on and s.away is None: s.away=[o for o in [s.root,*s.root.children_recursive] if not o.hide_render]; [setattr(o,'hide_render',True) for o in s.away]
        elif on and s.away is not None: [setattr(o,'hide_render',False) for o in s.away]; s.away=None
        return s
    def _mark(s,q=None):
        """from now on all folds start from the pose q (default: the present one), at the present place, among the present things"""
        n=s.state(); s.home={**(q or n),'root':n['root'],'up':n['up']}; s.ice={id(d[0]):s._chain(d[0]) for _,*d in s.solids if isinstance(d[0],bpy.types.Object)}; s.base=s.last=None; return s
    def _file(s,kind,*a): h=hashlib.md5(SOURCE); [h.update(np.round(np.asarray(v,float),6).tobytes() if not isinstance(v,str) else v.encode()) for v in a]; h.update(repr([(k,g['on'],len(g['S'].things)) for k,g in s.g.items()]).encode()); return f'{KEEP}/{kind}_{h.hexdigest()[:20]}'
    def _numbers(s,q): return np.r_[np.concatenate([np.ravel(q[k]) for k in q]),s.shapes(s.frames(q),head=True).ravel()]
    def _load(s,f,on):
        if not os.path.exists(f+'.npz'): return False
        z=np.load(f+'.npz')
        for k in on: s.g[k]['C'].x=z[k].astype(float)
        return True
    def _save(s,f,on): t=f'{f}.{os.getpid()}.npz'; np.savez(t,**{k:s.g[k]['C'].x.astype(np.float32) for k in on}); os.replace(t,f+'.npz')
    def _dress(s,steps=220,path=18):
        """the clothes fall from the sewing pattern on to the home pose"""
        s.frozen=True; q=s.home; on=[k for k,g in s.g.items() if g['on']]; f=s._file('base',s._numbers(q),[steps,path])
        if not s._load(f,on):
            A={k:v.copy() for k,v in s.bind.items()}; A['root']=q['root'].copy(); A['up']=q['up'].copy(); A['slide']=np.zeros(2); R=s.frames(A)['root']
            for k in on: C=s.g[k]['C']; C.x=put(R,C.X); C.v=np.zeros_like(C.x)
            s._go(A,q,path,16,steps,arrive=True); s._save(f,on)
        s.base=(q,{k:s.g[k]['C'].x.copy() for k in on},f,np.array(s._things(s.frames(q)))); s.frozen=False
    def settle(s,**pose):
        """make the present pose (or pose(...)) the home of this shot: all folds of all later poses start from here. Put her in her place first, then around(), then the pose, then settle(): once per shot, in build().
        Without settle() the first take() is the home. 7 s the first time, then kept on disk"""
        if pose: s.pose(**pose)
        s._mark(); return s.drape()
    def drape(s,steps=90):
        """let the clothes follow the present pose. It happens by itself as soon as something has moved and somebody looks (render, shoot.sign, quick.picture: every view_layer.update()). 2 s for a new pose, then kept on disk:
        the folds depend only on home, pose and things, not on the pictures before"""
        if s.busy: return s
        s.busy=True
        try:
            if s.home is None: s._mark(s._known('stand')[0])
            if s.base is None: s._dress()
            q=s.state(); n=s._numbers(q)
            if s.last is not None and np.array_equal(n,s.last): return s
            q0,X,f0,T0=s.base; on=list(X); f=s._file('drape',n,f0,[steps]); same=np.array_equal(n,s._numbers(q0))
            if same or not s._load(f,on):
                for k,x in X.items(): s.g[k]['C'].x=x.copy(); s.g[k]['C'].v=np.zeros_like(x)
                if not same:
                    Ma,Mb=s.frames(q0),s.frames(q); d={j:Mb['root']@np.linalg.inv(Ma['root'])@Ma[j]-Mb[j] for j in Mb if j}; far=max(np.linalg.norm(v[:3,3]) for v in d.values()); go=np.linalg.norm(Mb['root'][:3,3]-Ma['root'][:3,3]); path=int(max(6,math.ceil(np.abs(q['slide']-q0['slide']).max()*12),min(24,math.ceil(far/.026+go/.10))))
                    calm=lambda *n_:all(np.abs(Ma[j]-Mb[j]).max()<1e-6 for j in n_); T1=np.array(s._things(Mb)); still=[]
                    if T0.shape==T1.shape and np.abs(T0-T1).max(initial=0)<1e-6 and calm('hips','spine','thighL','thighR','shinL','shinR','footL','footR'): still.append('trousers'); still+=['top'] if calm('chest','armL','armR','foreL','foreR','handL','handR') and np.array_equal(q0['slide'],q['slide']) else []
                    s._go(q0,q,path,14,steps,still=still); s._save(f,on)
            s._draw(os.path.basename(f)); s.last=n
        finally: s.busy=False
        return s
    def _draw(s,tag):
        L=np.linalg.inv(world_of(s.j['root']))
        for g in s.g.values():
            if g['on']: g['S'].update(L,tag)
    # ---- the felt body
    def _measure(s):
        """ellipsoids round the head (skull) and the lower half of its hair (bob), for collar and scarf"""
        L=np.linalg.inv(world_of(s.j['neck'])); P=[]
        for o in s.j['neck'].children_recursive:
            if o.type=='MESH' and not o.hide_render and len(o.data.vertices): V=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',V); P.append(put(L@world_of(o),V.reshape(-1,3)))
        P=np.vstack(P); s.bob=[]
        for lo,hi,z,h,t in ((.03,.12,.082,.098,99.3),(.012,.05,.040,.066,99.6)): Q=P[(P[:,2]>lo)&(P[:,2]<hi)]; a,b=np.percentile(Q[:,1],[100-t,t]); s.bob.append(((0,(a+b)/2,z),(np.percentile(np.abs(Q[:,0]),t)+.003,(b-a)/2+.003,h)))
        P=P[P[:,2]>.11]; a,b=np.percentile(P[:,1],[.2,99.8]); s.skull=((0,(a+b)/2,.145),(np.percentile(np.abs(P[:,0]),99.7)+.004,(b-a)/2+.004,P[:,2].max()-.145+.004))
    def _skin(s):
        w=mat('wool',SKIN,scale=8.,blush=.55,blushc='#d0705a',sheen=.45)
        s.add('neck',felt_part('neck',(bone,(0,.004,.120),(0,-.003,.186),.034,.0285),w,.005,s.j['chest'],fuzz=(500,.0035),seed=50))
        no=(0,0); s.add('trunk',felt_part('trunk',(chest_shape,),w,.008,s.j['chest'],fuzz=no)); s.add('belly',felt_part('belly',(belly_shape,),w,.010,s.j['hips'],fuzz=no))
        for m,a in SIDES:
            q=np.array([m,1,1.]); s.add('arm'+a,felt_part('arm',(bone,(0,0,0),(0,0,-.145),.0225,.0175),w,.006,s.j['arm'+a],fuzz=no)); s.add('fore'+a,felt_part('fore',(bone,(0,0,0),(0,0,-.137),.0175,.0128),w,.0045,s.j['fore'+a],fuzz=(600,.0032),seed=51,keep=lambda P:P[:,2]<-.085)); s.add('thigh'+a,felt_part('thigh',(bone,(0,0,0),(0,0,-.205),.038,.028),w,.009,s.j['thigh'+a],fuzz=no))
            s.add('shin'+a,felt_part('shin',(calf_shape,),w,.0045,s.j['shin'+a],fuzz=(800,.0034),seed=53,keep=lambda P:P[:,2]<-.09))
            for k,v in zip(TOES,(0.,.55,1.)): s.add('foot'+a+k,felt_part('foot',(foot_shape,v),w,.0021,s.j['foot'+a],np.diag(q),fuzz=(2000,.0030),seed=55,blush=foot_blush))
            for k in HANDS: R=np.array([[0,-m,0],[-1,0,0],[0,0,-1.]]); s.add(f'hand{a}_{k}',felt_part('hand',(hand_shape,k),w,.0015,s.j['hand'+a],R,fuzz=(900,.0024),seed=57,blush=lambda P:.75*step(.058,.076,P[:,2])+.35*step(.024,.034,P[:,0])))
            s.joint('grip'+a,'hand'+a,(-m*.0220,0,-.0405))      # middle of the stick in the closed hand; the stick lies along Y, -Y is the side of the thumb
    # ---- the clothes
    def _hang(s,C,**k):
        b=lambda j:s.MB[j][:3,3]; B=dict(hips=(b('hips')-[0,0,.35],b('hips')),spine=(b('hips'),b('chest')),chest=(b('chest'),b('neck')),neck=(b('neck'),b('neck')+[0,0,.29]))
        for m,a in SIDES: B['arm'+a]=(b('arm'+a),b('fore'+a)); B['fore'+a]=(b('fore'+a),b('hand'+a)+(b('hand'+a)-b('fore'+a))*1.5); B['thigh'+a]=(b('thigh'+a),b('shin'+a)); B['shin'+a]=(b('shin'+a),b('foot'+a))
        used=[n for n in B if any(n in p['bones'] for p in C.pn.values())]; return C.carry({n:B[n] for n in used},**k)
    def _wear(s,name,C,S,hold,gap=.002,apart=.004,reach=.018,d=.0075,over=(),head=False,mu=.4,sign=None,**k): s.g[name]=dict(C=C,S=S,hold=hold,gap=gap,apart=apart,reach=reach,d=d,over=over,head=head,mu=mu,sign=np.ones(C.m) if sign is None else sign,on=True,**k)
    def _pyjamas(s):
        h=.010; k=dict(bump=.42,tone=.30,mottle=.20,sheen=.32,trans=.12,nap=.72); f=fabric('cloth',CREAM,9.,print_=(picture('girl_sprig2',_sprigs),1/.150,SPRIG),**k); plain=fabric('cloth',CREAM,9.,**k); fz=fibre(CREAM,.2,.3); yarn='#b3ab92'; fine=(.0042,.0034,.0005)
        T=Cloth('trousers'); g=trousers(T,h,waist=(.515,.092,.078,.078),crotch=(.425,.108,.088,.092),fork=.376,legs=[(.425,.066),(.36,.062),(.25,.055),(.105,.050)],spread=SPREAD); T.finish(bend=500,shear=40); s._hang(T)
        k=np.zeros(T.m); k[T.grid['hipL'][-1]]=k[T.grid['hipR'][-1]]=.3; i=np.nonzero(k)[0]; S=Surface(T,s.root,.0016,[f,plain],inside=[1,1]); R,M=[x-1 for x in T.pn['legL']['G'].shape]; q=np.argmin(np.abs(np.linspace(-.7*np.pi,0,g['mo']//2+1)+.5*np.pi))
        for a in 'LR': S.stitch('leg'+a,[(R-1.6,0),(R-1.6,M)],yarn,*fine,seed=3); S.cord('leg'+a,[(R-.02,0),(R-.02,M)],SPRIG,.0014,.1)
        S.patch('mend','legR',20.2,14.6,q-3.4,q+4.2,fabric('cloth','#aab39b',11.,bump=.4,tone=.35,sheen=.4),slant=1.5,yarn='#5d4636',every=(.0068,.0040,.0009)); S.fuzz(2800,.0031,.00011,fz,1); S.finish(); s._wear('trousers',T,S,(i,k[i],('hips',),np.ones((len(i),1)),T.X[i]),mu=.15)
        J=Cloth('top'); g=jacket(J,h,neck=(.050,.800,(-.047,.766),(.040,.803)),S=(.124,.777),U=(.126,.640),bf=.092,bb=.082,armh=.044,hem=(.405,.136,.118,.108),waist=(.53,.124,.102,.092),sleeve=(math.radians(LIFT),.236,.047,.037),fold=lambda a,t:.009*(1-t)*np.sin(a*9+1.)); a,b=g['FL'],g['FR']; J.sew(a[:,-1],b[:,-1],a[:,-2],b[:,-2]); J.finish(bend=500,shear=40); s._hang(J)
        X=J.X; k=.05*step(.035,.0,np.abs(X[:,2]-.790))*step(.115,.085,np.abs(X[:,0])); i=np.nonzero(k>.002)[0]; S=Surface(J,s.root,.0016,[f,plain],inside=[1,1]); R,F=[x-1 for x in g['FL'].shape]; Bc=g['B'].shape[1]-1; n=J.pn['sleeveL']['G'].shape; ns,nl=g['ns'],g['nl']
        for a in 'LR': S.stitch('sleeve'+a,[(n[0]-2.7,0),(n[0]-2.7,n[1]-1)],yarn,*fine,seed=5); S.cord('sleeve'+a,[(n[0]-1.02,0),(n[0]-1.02,n[1]-1)],SPRIG,.0013,.1); S.stitch('front'+a,[(1.4,0),(1.4,F)],yarn,*fine,seed=6)
        S.stitch('back',[(1.4,0),(1.4,Bc)],yarn,*fine,seed=7); S.cord('frontL',[(0,F-1.6),(R,F-1.6)],SPRIG,.0011,.2); S.stitch('frontL',[(0,F-2.1),(R,F-2.1)],yarn,*fine,seed=8); S.cord('frontL',[(-.0,0),(-.0,F)],SPRIG,.0011,.1); S.cord('frontR',[(0,0),(0,F)],SPRIG,.0011,.1); S.cord('back',[(0,0),(0,Bc)],SPRIG,.0011,.1)
        for r in np.linspace(5,R-3.6,5): S.button('frontL',r,F-.1,.0072,'#e2d8bd','#7f9481',seed=int(r*7))
        S.patch('pocket','frontL',nl-3.5,nl+3.2,F-9.3,F-3.6,f,uv0=(.045,.02),yarn=yarn,edge=SPRIG,cut=.25,every=fine)
        q=np.linspace(0,1,7); st=[]      # the collar: a flat ring of cloth round the neck, open in front
        for p_,cs in (('frontL',np.linspace(F-.35,ns,13)),('back',np.linspace(ns,Bc-ns,27)[1:-1]),('frontR',np.linspace(ns,F-.35,13))):
            for c in cs: u=step(ns+3,F,c) if p_!='back' else 0.; w_=.033+.010*u; st.append(S.spots(p_,R-q*w_/h,c-q*1.9*step(F-2.2,F-.3,c) if p_!='back' else c+0*q))
        ids,w=np.stack([a for a,_ in st],1),np.stack([b for _,b in st],1); z=np.interp(q,[0,.2,.5,1],[.0002,.0046,.0034,.0026]); z=np.tile(z[:,None],(1,len(st))); z[:,[0,-1]]*=.8; S.cover('collar_',ids,w,f,z,(.02,.03),flip=False); e=np.r_[[(i_,0) for i_ in range(7)],[(6,j_) for j_ in range(1,len(st))],[(i_,len(st)-1) for i_ in range(5,-1,-1)]].astype(int); S._sew((SPRIG,.0012,8),ids[e[:,0],e[:,1]][None],w[e[:,0],e[:,1]][None],z[e[:,0],e[:,1]][None],1)
        S.fuzz(3700,.0031,.00011,fz,2); S.finish(); J.vm[J.grid['sleeveL'][4:]]=0x3ffff; J.vm[J.grid['sleeveR'][4:]]=0x6ffff; s._wear('top',J,S,(i,k[i],('chest',),np.ones((len(i),1)),X[i]),over=('trousers',))
    def _coat(s):
        h=.012; th=math.radians(LIFT); w=fabric('wool',COAT,5.5,bump=.75,tone=.5,mottle=.35,sheen=.75,tint='#aaacb4',rough=.9); li=fabric('cloth',LINING,8.,bump=.2,tone=.25,sheen=.3,rough=.7)
        fold=lambda a,t:.048*(1-t)**1.1*(np.sin(a*8+.6)+.45*np.sin(a*13+2.))*step(.25,.7,np.abs(a))
        C=Cloth('coat'); g=jacket(C,h,neck=(.092,.802,(-.074,.752),(.074,.808)),S=(.278,.786),U=(.258,.535),bf=.128,bb=.122,armh=.076,hem=(-.015,.290,.170,.240),waist=(.42,.248,.140,.145),sleeve=(th,.43,.076,.072),edge=lambda z:.060-.014*float(step(.78,.62,z))+.062*float(step(.45,.0,z)),fold=fold)
        foot=int(np.argmin(np.abs(g['P']['FL'][:,-1,2]-.45))); turned_up(C,g,h,foot,8,lapel=.082,stand=.098,lean=.62); C.pn['collar']['part']=1; C.finish(bend=110,shear=30); s._hang(C)
        X=C.X; d=np.abs(X[:,2]-.793)+np.maximum(0,np.abs(X[:,1])-.03)*.6; k=.25*step(.10,.02,d)*step(.322,.278,np.abs(X[:,0])); c=C.grid['collar']; k[c.ravel()]=np.maximum(k[c.ravel()],.02*step(.60,.76,X[c.ravel(),2])); k[c[0]]=np.maximum(k[c[0]],.12*step(.60,.76,X[c[0],2])); i=np.nonzero(k>.002)[0]; u=step(.05,.13,np.abs(X[i,0])); W=np.stack([1-u,u*(X[i,0]>0),u*(X[i,0]<=0)],1)
        N=normals(X,C.Q); o=unit(X*[1,1,0]-[0,.02,0]); sg=np.ones(C.m); cc=np.setdiff1d(c.ravel(),c[0]); sg[cc]=np.where((N[cc]*o[cc]).sum(1)<0,-1,1); worn=np.zeros(C.fn); S=Surface(C,s.root,.0042,[w,w,li],inside=[2,1])
        S.fuzz(17000,.0058,.00016,fibre('#2f2f35',.6,.3),11,lay=-.9,spread=.45); n=C.pn['sleeveL']['G'].shape; R=g['FL'].shape[0]-1; F=g['FL'].shape[1]-1; Bc=g['B'].shape[1]-1; K=C.pn['collar']['G'].shape
        for a in 'LR': S.stitch('sleeve'+a,[(n[0]-2.6,0),(n[0]-2.6,n[1]-1)],'#4a4a54',.0075,.0055,.0009,seed=21); S.stitch('front'+a,[(1.6,1),(1.6,F-.9),(foot,F-.9)],'#4a4a54',.0075,.0055,.0009,seed=22)
        S.stitch('back',[(1.6,0),(1.6,Bc)],'#4a4a54',.0075,.0055,.0009,seed=23); S.stitch('collar',[(1.,2),(K[0]-1.8,8),(K[0]-1.8,K[1]-9),(1.,K[1]-3)],'#4a4a54',.0075,.0055,.0009,seed=24,side=-1)
        fl=dict(yarn='#4a4a54',every=(.0070,.0055,.0009)); rw=lambda z:int(np.argmin(np.abs(g['P']['FL'][:,F//2,2]-z))); r=rw(.345)
        for a in 'LR': S.patch('flap','front'+a,r,r+4.2,F*.30,F*.30+8.2,w,lift=.0050,free=.004,slant=1.2 if a=='L' else 1.2,cut=.22,**fl)
        S.patch('belt','back',rw(.50),rw(.50)+3.0,Bc/2-9,Bc/2+9,w,lift=.0052,**fl)
        for x in (-7.4,7.4): S.button('back',rw(.50)+1.5,Bc/2+x,.0105,'#141416','#5a5a60',seed=int(x*10+90),up=2.2)
        for z,c in ((.49,'#141416'),(.385,'#6b4a30'),(.28,'#141416')): S.button('frontR',rw(z),F-3.2,.0125,c,'#5a5a60' if c=='#141416' else '#cdbb93',seed=int(z*100))
        for k_ in range(3): S.button('sleeveL',n[0]-3.6-k_*1.7,n[1]*.80,.0072,'#141416','#5a5a60',seed=70+k_); S.button('sleeveR',n[0]-3.6-k_*1.7,n[1]*.80,.0072,'#141416','#5a5a60',seed=80+k_)
        q=np.random.default_rng(9); r,c=rw(.62),6.      # a darned moth hole
        for i_ in range(9): S.stitch('frontL',[(r-1.7+q.normal(0,.12),c-1.5+i_*.36),(r+1.7+q.normal(0,.15),c-1.5+i_*.36+q.normal(0,.08))],'#5e5f70',.0085,.0008,.0008,seed=90+i_,jit=.1); S.stitch('frontL',[(r-1.4+i_*.35,c-1.8+q.normal(0,.12)),(r-1.4+i_*.35+q.normal(0,.08),c+1.7+q.normal(0,.12))],'#5e5f70',.0050,.0030,.0008,seed=110+i_,up=.0006)
        S.finish(); al=-C.pn['sleeveL']['uv'][...,1]; L=al.max(); sl={a:(C.grid['sleeve'+a][:,:-1].ravel(),al[:,:-1].ravel(),L,C.X[C.grid['sleeve'+a][0]].mean(0)) for a in 'LR'}
        for a in 'LR': C.vm[C.grid['sleeve'+a][9:].ravel()]=0x2ffff
        s._wear('coat',C,S,(i,k[i],('chest','padL','padR'),W,X[i]),gap=.0045,apart=.0055,reach=.020,d=.0095,over=('trousers','top'),head=True,sign=sg,sleeve=sl)
    def _scarf(s):
        h=.012; L,W=1.42,.206; n=int(L/h)//2*2; m=int(round(W/h)); (_,cy,cz),(rx,ry,rz)=s.skull; O=s.MB['neck'][:3,3]+[0,cy,cz]; w=np.linspace(0,1,m+1); th=np.radians(-43+82*w); P=np.zeros((n+1,m+1,3)); g=.007
        for i,l in enumerate((np.arange(n+1)-n/2)*L/n):
            k,a=np.sign(l),abs(l); f=min(a/(rz+.01),math.radians(97)); low=max(0,a-math.radians(97)*(rz+.01)); hd=O+np.stack([(rx+g)*math.sin(f)*np.cos(th)*(1-.10*step(0,.1,low)),(ry+g)*np.sin(th),(rz+g)*math.cos(f)*np.cos(th)-low],1)
            z=O[2]-.130-(a-.40); x=.152-.026*step(.38,.56,a)+(w-.5)*.165; y=-.085-.095*step(.36,.52,a)+.010*np.sin(w*4*np.pi+.8); ch=np.stack([x,y+0*x,z+0*x],1); b=step(.23,.42,a); P[i]=(hd*(1-b)+ch*b)*[k if k else 1,1,1]
        l=(np.arange(n+1)-n/2)*L/n; rest=np.stack(np.broadcast_arrays((w*W)[None],l[:,None],0.),-1); C=Cloth('scarf'); G=C.panel('scarf',P,rest[...,:2],bones=('neck','chest'),rest=rest,flip=False); k=6; q=np.arange(k+1)[:,None,None]*np.array([0,0,-.0115])
        for e,i in (('A',0),('B',n)): f=C.panel('fringe'+e,P[i][None]+q,bones=('neck','chest'),loose=True); C.sew(f[0],G[i])
        C.finish(bend=420,shear=16,levels=2); s._hang(C); at=np.full((C.m,2),9.); at[C.grid['scarf'].ravel()]=rest[...,:2].reshape(-1,2); A,B=at[C.e[:,0]],at[C.e[:,1]]; u,v=((A+B)/2).T; tt=np.radians(-43+82*u/W)      # shaped over the head like a cap: the edges are gathered, so they do not flute
        C.el*=1-(1-np.cos(tt))*.92*step(.31,.20,np.abs(v))*((A-B)[:,1]/np.maximum(np.linalg.norm(A-B,axis=1),1e-6))**2*(np.abs(v)<1); lv=np.zeros(C.fn); ct=np.bincount(C.fq.ravel(),minlength=C.fn); lv=np.bincount(C.fq.ravel(),C.fu[...,1].ravel(),C.fn)/np.maximum(ct,1); wv=np.bincount(C.fq.ravel(),C.fu[...,0].ravel(),C.fn)/np.maximum(ct,1)/W
        rl=.0030*(1+np.cos(2*np.pi*lv/.0272+.35*np.sin(wv*7+lv*9)))*step(L/2,L/2-.02,np.abs(lv)); kn=fabric('girl_knit',RED,1/.112,bump=.75,tone=.55,mottle=.25,sheen=.55,rough=.95); S=Surface(C,s.root,.0046,[kn],relief=rl)
        S.fuzz(6000,.0064,.00015,fibre('#b8303a',.35,.3),41,lay=-.3,spread=.8,lift=.7); S.fringe('fringeA',RED,seed=1); S.fringe('fringeB',RED,seed=2); C.vm[C.X[:,2]<O[2]-.16]=0x2ffff; i=G[np.abs(l)<.045].ravel(); s._wear('scarf',C,S,(i,np.full(len(i),.10),('neck',),np.ones((len(i),1)),C.X[i]),gap=.0062,apart=.0085,reach=.024,d=.0105,over=('top','coat'),head=True,mu=.55)
def soft(toy):
    """what a toy of the workshop (bear) looks like to the clothes: things for around()"""
    return [('ball',toy.j['hips'],(0,0,.085),(.080,.072,.085)),('ball',toy.j['head'],(0,0,.062),(.094,.084,.082))]
def girl(head=None,parent=None,loc=(0,0,0),rot=(0,0,0),coat=True,scarf=True):
    """the girl. head: function(parent) that builds the head at the neck joint (without it: a plain stand-in)"""
    return Girl(head,parent,loc,rot,coat,scarf)
