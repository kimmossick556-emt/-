"""heads_a.py - the girl, design A: a needle-felted head with a home-cut bob of black yarn.
The skin is one piece of felt: its rings begin inside the mouth, form the lips and run on to the back of the head. So a mouth is
never a sticker, it is an opening in the wool, and the peach fuzz stays rooted in the skin when face(...) moves it."""
from toys import *
import felt
from scipy.interpolate import RectBivariateSpline

SKIN,BLUSH,LIP,DARK,HAIR='#ecbd9a','#d4685a','#b05f58','#2a1110','#141317'
EX,EZ,ER,EF=.0505,.1240,.0116,.76      # eyes: distance from the middle, height, radius and flatness of the bead
MZ,MR=.0680,.0320               # mouth: height, radius of the skin that moves with it
NB,NL=128,33                    # points around every ring of the skin, across a lid

# ================= small tools =================
def waves(P,L,seed,n=24):
    """soft random hills, about L metres from hill to hill, about -1..1"""
    q=np.random.default_rng(seed); k=q.normal(size=(n,3)); k*=2*np.pi/L*q.uniform(.6,1.4,(n,1))/np.linalg.norm(k,axis=1)[:,None]; return np.sin(np.asarray(P)@k.T+q.uniform(0,6.283,n)).sum(1)*math.sqrt(2/n)*.6
def step(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def bump(P,c,r): return np.exp(-(((np.asarray(P)-c)/r)**2).sum(-1))
def unit(v): return v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
def blendc(a,b,t): t=np.asarray(t)[...,None]; return a*(1-t)+b*t
def normals(V,T):
    n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); return unit(np.stack([np.bincount(T.ravel(),np.repeat(n[:,k],3),len(V)) for k in range(3)],1))
def swing(a,b,v):
    """turn the vectors v (n,m,3) by the rotation that takes the unit vectors a to b"""
    c=np.cross(a,b); d=(a*b).sum(1); c=c[:,None]; return v*d[:,None,None]+np.cross(np.broadcast_to(c,v.shape),v)+c*(c*v).sum(2,keepdims=True)/(1+np.maximum(d,-.95))[:,None,None]

# ================= materials with painted colours =================
def painted(kind='wool',scale=10.,bump_=.15,tone=.36,mottle=.05,sheen=.30,hint=SKIN):
    """wool whose colour is painted on the points (attribute 'col', linear rgb). hint: the plain colour that the preview renderer (quick.py) shows instead"""
    k=('painted',kind,lin(hint),scale,bump_,tone,mottle,sheen)
    if k not in felt._M:
        m=mat(kind,'#010203',scale=scale,bump=bump_,tone=tone,mottle=mottle,sheen=sheen,key=k).copy(); n=m.node_tree.nodes; l=m.node_tree.links; a=n.new('ShaderNodeAttribute'); a.attribute_name='col'; q=next(x for x in n if x.type=='VECT_MATH'); l.new(a.outputs['Color'],q.inputs[0]); n['Principled BSDF'].inputs['Sheen Tint'].default_value=(1,.86,.74,1); felt._M[k]=m
    return felt._M[k]
def painted_fibre(vary=.3,trans=.08,own=.10,least=1.,clear=.5):
    """fibres with a painted colour ('col') that are lit like the skin they grow from (its normal is stored in 'nrm'); own: how much each fibre keeps of its own shading; brightness: least .. least+vary times the colour; clear: how much one sees through a fibre, so that down stays soft in every light"""
    k=('painted fibre',lin(SKIN),vary,trans,own,least,clear)
    if k not in felt._M:
        m=fibre('#030201',vary,trans).copy(); n=m.node_tree.nodes; l=m.node_tree.links; next(x for x in n if x.type=='MATH').inputs[2].default_value=least; a=n.new('ShaderNodeAttribute'); a.attribute_name='col'; q=next(x for x in n if x.type=='VECT_MATH'); l.new(a.outputs['Color'],q.inputs[0]); a=n.new('ShaderNodeAttribute'); a.attribute_name='nrm'; w=n.new('ShaderNodeVectorTransform'); w.vector_type='NORMAL'; w.convert_from='OBJECT'; w.convert_to='WORLD'; l.new(a.outputs['Vector'],w.inputs[0]); g=n.new('ShaderNodeNewGeometry'); x=n.new('ShaderNodeMix'); x.data_type='VECTOR'; x.inputs['Factor'].default_value=own; l.new(w.outputs[0],x.inputs[4]); l.new(g.outputs['Normal'],x.inputs[5]); z=n.new('ShaderNodeVectorMath'); z.operation='NORMALIZE'; l.new(x.outputs[1],z.inputs[0])
        for d in n:
            if d.type in('BSDF_DIFFUSE','BSDF_TRANSLUCENT'): l.new(z.outputs[0],d.inputs['Normal'])
        if clear: o=next(d for d in n if d.type=='OUTPUT_MATERIAL'); y=n.new('ShaderNodeMixShader'); y.inputs[0].default_value=clear; e=o.inputs[0].links[0].from_socket; l.new(e,y.inputs[1]); l.new(n.new('ShaderNodeBsdfTransparent').outputs[0],y.inputs[2]); l.new(y.outputs[0],o.inputs[0])
        felt._M[k]=m
    return felt._M[k]
def comb(o,nrm): a=o.data.attributes.get('nrm') or o.data.attributes.new('nrm','FLOAT_VECTOR','CURVE'); a.data.foreach_set('vector',np.asarray(nrm,np.float32).ravel())
def paint(o,col,domain='POINT'):
    a=o.data.attributes.get('col') or o.data.attributes.new('col','FLOAT_COLOR',domain); a.data.foreach_set('color',np.concatenate([col,np.ones((len(col),1))],1).astype(np.float32).ravel())
def airy(o): o.visible_shadow=o.visible_diffuse=False; return o      # fine down is lit but takes no light away; otherwise it looks like stubble
def move(o,V): o.data.vertices.foreach_set('co',np.asarray(V,np.float32).ravel()); o.data.update()

class Fuzz:
    """fibres rooted in a skin (points V, triangles T, colours col) that can move. dens and L: one number or one per point"""
    def __init__(s,name,V,T,col,n,L,r,parent,seed=0,dens=1.,lift=1.,spread=.5,curl=.8,flow=None,pts=4,clump=.25,vary=.3,trans=.08):
        q=np.random.default_rng(seed); N=normals(V,T); dens=np.broadcast_to(np.asarray(dens,float),(len(V),)); L=np.broadcast_to(np.asarray(L,float),(len(V),)); A=np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1)*dens[T].mean(1)
        i=q.choice(len(T),n,p=A/A.sum()); u=q.random((n,2)); u=np.where(u.sum(1,keepdims=True)>1,1-u,u); s.w=np.stack([1-u.sum(1),u[:,0],u[:,1]],1)[:,:,None]; s.t=T[i]; P=(V[s.t]*s.w).sum(1); s.n=unit((N[s.t]*s.w).sum(1)); l=(L[s.t]*s.w[:,:,0]).sum(1)[:,None]*q.uniform(.45,1.25,(n,1))
        d=s.n*lift+q.normal(size=(n,3))*spread
        if flow is not None: d=d+flow(P)
        h=(d*s.n).sum(1,keepdims=True); d=unit(d+s.n*np.maximum(0,.12-h)); b=q.normal(size=(n,3))*curl; b-=d*(b*d).sum(1)[:,None]*.6; b-=s.n*np.minimum(0,(b*s.n).sum(1,keepdims=True)); D=np.zeros((n,pts,3),np.float32)
        for k in range(pts): t=k/(pts-1); D[:,k]=-s.n*l*.06+d*l*t+b*l*t*t*.5
        if clump:
            from scipy.spatial import cKDTree; c=q.choice(n,max(1,n//12),replace=False); j=c[cKDTree(P[c]).query(P)[1]]
            for k in range(1,pts): t=(k/(pts-1))**1.3*clump; D[:,k]=D[:,k]*(1-t)+(D[j,k]+(P[j]-P)*.6)*t
        s.D=D; s.odd=int(n<5000); c=bpy.data.hair_curves.new(name); c.add_curves([pts]*(n-1)+[pts+s.odd]); a=c.attributes.new('radius','FLOAT','POINT'); a.data.foreach_set('value',np.append(np.tile(np.linspace(r,r*.35,pts),n),[r*.35]*s.odd).astype(np.float32)); c.materials.append(painted_fibre(vary,trans)); s.o=airy(link(bpy.data.objects.new(name,c),parent)); s._put(P[:,None]+D); s.paint(col); comb(s.o,s.n); s.count=n; s.root0=P
    def _put(s,C): a=C.astype(np.float32).ravel(); s.o.data.position_data.foreach_set('vector',np.append(a,a[-3:]) if s.odd else a)      # odd: one fibre with one point more makes the preview renderer (quick.py) leave out these few short hairs
    def paint(s,col): c=(col[s.t]*s.w).sum(1); paint(s.o,c+(np.array([1,.86,.74])-c)*.20*np.clip(c.mean(1,keepdims=True)*3,0,1),'CURVE')      # down is a little lighter than its skin, and warm
    def move(s,V,N,wet=None): n=unit((N[s.t]*s.w).sum(1)); D=swing(s.n,n,s.D); D=D if wet is None else D*(1-.93*wet)[:,None,None]; s._put((V[s.t]*s.w).sum(1)[:,None]+D); comb(s.o,n); s.o.data.update_tag()

# ================= yarn =================
def _yarn_tile():
    """one ply of yarn as a tile: across = one ply from crease to crease, up = along the ply. R tone, G height"""
    p=f'{CACHE}/tex/yarn_a.png'
    if not os.path.exists(p):
        q=np.random.default_rng(12); n=512; h=np.zeros((n,n),np.float32); y=np.arange(-20,n+21,8.)
        for _ in range(420):
            x=q.uniform(0,n)+q.normal(0,.10)*(y-n/2)+np.cumsum(q.normal(0,1.1,len(y))); v=float(q.uniform(.25,1)); w=int(q.integers(4,11))
            for dx in (-n,0,n):
                for dy in (-n,0,n): cv2.polylines(h,[np.round(np.stack([x+dx,y+dy],1)*16).astype(np.int32)],False,v,w,cv2.LINE_AA,4)
        h=cv2.GaussianBlur(np.tile(h,(3,3)),(0,0),1.6)[n:2*n,n:2*n]; u=(np.arange(n)+.5)/n; c=np.sqrt(1-(2*u-1)**2)[None]; g=c*.8+.2*h*c; r=(.30+.70*c**.7)*(.45+.55*h); cv2.imwrite(p+f'.{os.getpid()}.png',(np.clip(np.stack([r*0,g,r],-1),0,1)*65535).astype(np.uint16)); os.replace(p+f'.{os.getpid()}.png',p)
    return p
def yarn_wool(sheen=.22,bump_=.75):
    """material for yarns(): twisted plies from the tile, colour from the painted attribute 'col'"""
    k=('yarn wool',lin(HAIR),sheen,bump_)
    if k not in felt._M:
        m=bpy.data.materials.new('yarn'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; b=felt._principled(m,Roughness=.9,Sheen_Weight=sheen,Sheen_Roughness=.35,Specular_IOR_Level=.05); felt._principled(m,Sheen_Tint='#a9a6b0'); im=bpy.data.images.load(_yarn_tile()); im.colorspace_settings.name='Non-Color'; i=n.new('ShaderNodeTexImage'); i.image=im; uv=n.new('ShaderNodeUVMap'); l.new(uv.outputs[0],i.inputs[0]); s=n.new('ShaderNodeSeparateColor'); l.new(i.outputs[0],s.inputs[0])
        a=n.new('ShaderNodeAttribute'); a.attribute_name='col'; q=n.new('ShaderNodeMath'); q.operation='MULTIPLY_ADD'; l.new(s.outputs[0],q.inputs[0]); q.inputs[1].default_value=1.5; q.inputs[2].default_value=.15; v=n.new('ShaderNodeVectorMath'); v.operation='SCALE'; l.new(a.outputs['Color'],v.inputs[0]); l.new(q.outputs[0],v.inputs['Scale']); l.new(v.outputs[0],b.inputs['Base Color']); h=n.new('ShaderNodeBump'); h.inputs['Strength'].default_value=bump_; h.inputs['Distance'].default_value=.0011; l.new(s.outputs[1],h.inputs['Height']); l.new(h.outputs[0],b.inputs['Normal']); felt._M[k]=m
    return felt._M[k]
def frames(P):
    """tangents and two normals along many lines P (strands, points, 3), without twist"""
    T=unit(np.gradient(P,axis=1)); a=np.where(np.abs(T[:,:1,2:])<.9,[[[0,0,1.]]],[[[1.,0,0]]])[:,0]; X=np.empty_like(P); X[:,0]=unit(a-T[:,0]*(a*T[:,0]).sum(1,keepdims=True))
    for i in range(1,P.shape[1]): X[:,i]=unit(X[:,i-1]-T[:,i]*(X[:,i-1]*T[:,i]).sum(1,keepdims=True))
    return T,X,np.cross(T,X)
def yarns(name,P,r,col,parent=None,seg=7,plies=3,pitch=.0105,material=None,build=True):
    """many yarns in one object. P: (strands, points, 3), r: radius of each strand, col: linear colour of each strand (strands,3); the ends are cut blunt"""
    S,K=P.shape[:2]; T,X,Y=frames(P); r=np.broadcast_to(np.asarray(r,float),(S,)); L=np.concatenate([np.zeros((S,1)),np.cumsum(np.linalg.norm(np.diff(P,axis=1),axis=2),1)],1); e=P[:,-1:]+T[:,-1:]*r[:,None,None]*.35; P=np.concatenate([P,e,e+T[:,-1:]*r[:,None,None]*.1],1); X,Y=[np.concatenate([a,a[:,-1:],a[:,-1:]],1) for a in (X,Y)]; R=np.ones((S,K+2))*r[:,None]; R[:,0]*=.3; R[:,-2]*=.8; R[:,-1]*=.05; L=np.concatenate([L,L[:,-1:],L[:,-1:]],1); K+=2
    a=np.arange(seg)*2*np.pi/seg; V=P[:,:,None]+R[:,:,None,None]*(X[:,:,None]*np.cos(a)[:,None]+Y[:,:,None]*np.sin(a)[:,None])
    if not build: return V.reshape(-1,3)
    b=(np.arange(S)[:,None,None]*K+np.arange(K-1)[None,:,None])*seg; k=np.arange(seg); k1=(k+1)%seg; F=np.stack([b+k,b+k1,b+seg+k1,b+seg+k],-1).reshape(-1,4); o=mesh(name,V.reshape(-1,3),(F,),material or yarn_wool(),parent); u0=np.broadcast_to(plies*k/seg,(S,K-1,seg)); u1=u0+plies/seg; q=np.random.default_rng(S).uniform(0,1,(S,1,1)); a0,a1=L[:,:-1,None],L[:,1:,None]; UV=np.stack([np.stack([u0+a0/pitch+q,np.broadcast_to(a0/.020+q*7,u0.shape)],-1),np.stack([u1+a0/pitch+q,np.broadcast_to(a0/.020+q*7,u0.shape)],-1),np.stack([u1+a1/pitch+q,np.broadcast_to(a1/.020+q*7,u0.shape)],-1),np.stack([u0+a1/pitch+q,np.broadcast_to(a1/.020+q*7,u0.shape)],-1)],3)
    w=o.data.uv_layers.new(name='UVMap'); w.data.foreach_set('uv',UV.astype(np.float32).ravel()); paint(o,np.repeat(col,K*seg,0)); return o
class Strays:
    """loose fibres of yarns: n along the strands, some at every cut end. move(P) takes them along when the strands have moved"""
    def __init__(s,name,P,r,col,n,L,rr,parent,seed,ends=9,weight=None):
        q=np.random.default_rng(seed); S,K=P.shape[:2]; T,X,Y=frames(P); r=np.broadcast_to(np.asarray(r,float),(S,)); i=q.choice(S,n,p=None if weight is None else weight/weight.sum()); k=(q.random(n)**.8*(K-1)).astype(int); i=np.concatenate([i,np.repeat(np.arange(S),ends)]); k=np.concatenate([k,np.full(S*ends,K-1)]); N=len(i); e=np.arange(N)>=n; a=q.uniform(0,6.283,N); u=X[i,k]*np.cos(a)[:,None]+Y[i,k]*np.sin(a)[:,None]; t=T[i,k]; root=u*(r[i]*np.where(e,q.uniform(0,.9,N),.85))[:,None]
        d=unit(np.where(e[:,None],t*1.+u*.35+q.normal(size=(N,3))*.22,u*q.uniform(.1,.9,(N,1))+t*q.choice([-1,1],(N,1),p=[.3,.7])*q.uniform(.3,1.,(N,1))+q.normal(size=(N,3))*.25)); l=np.where(e,q.uniform(.5,1.1,N)*.0062,L*q.uniform(.35,1.3,N))[:,None]; b=q.normal(size=(N,3))*.8; pts=4; s.D=np.stack([root+d*l*x+b*l*x*x*.5 for x in np.linspace(0,1,pts)],1); s.i,s.k,s.t=i,k,t; s.count=N
        c=bpy.data.hair_curves.new(name); c.add_curves([pts]*N); a=c.attributes.new('radius','FLOAT','POINT'); a.data.foreach_set('value',np.tile(np.linspace(rr,rr*.4,pts),N).astype(np.float32)); c.materials.append(painted_fibre(.5,.25,.5,.75,0)); s.o=airy(link(bpy.data.objects.new(name,c),parent)); s.u=u; paint(s.o,np.asarray(col)[i],'CURVE'); s.move(P)
    def move(s,P): t=unit(np.gradient(P,axis=1))[s.i,s.k]; s.o.data.position_data.foreach_set('vector',(P[s.i,s.k][:,None]+swing(s.t,t,s.D)).astype(np.float32).ravel()); comb(s.o,swing(s.t,t,s.u[:,None])[:,0]); s.o.data.update_tag()

# ================= the shape of the head =================
class Head(sdf.SDF):
    """skull, chubby cheeks, small chin, a button nose, shallow hollows for the eyes, and the unevenness of a thing made by hand"""
    def __init__(s):
        e=sdf.ellipsoid; b=sdf.blend; a=b(e((.121,.117,.119),(0,.006,.165)),e((.086,.078,.073),(0,-.018,.087)),k=.045)      # skull, jaw
        a=b(a,e((.050,.050,.043),(.0700,-.0400,.0960)),e((.051,.050,.044),(-.0700,-.0400,.0945)),k=.050); a=b(a,e((.041,.042,.0315),(.0400,-.0320,.0600)),e((.041,.042,.0315),(-.0400,-.0320,.0594)),k=.050)      # cheeks
        a=b(a,e((.024,.012,.018),(0,-.0825,.0700)),e((.0258,.0172,.0156),(.0012,-.0735,.0318)),k=.045); s.base=b(a,e((.060,.034,.040),(0,-.0670,.170)),k=.050); s.nose=b(e((.0080,.0092,.0068),(.0006,-.1098,.1003)),sdf.round_cone((.0006,-.1085,.1035),(0,-.1040,.1220),.0064,.0050),k=.008)      # lips and chin sit back, the forehead is round; the nose has a short soft bridge, otherwise a torch from below paints a black spot on it
    def bounds(s): return np.array([-.14,-.14,0.]),np.array([.14,.14,.30])
    def distance(s,p): d=s.base.distance(p); d=sdf.smin_mix(d,s.nose.distance(p),.010)[0]; return d-.0005*waves(p,.060,3)-.00015*waves(p,.021,4)-.0011*sum(np.exp(-((np.hypot(p[:,0]-k*EX,p[:,2]-EZ)-.0180)/.0085)**2)*(p[:,1]<0) for k in (-1,1))

VOWEL=dict(         # half width, how far the upper and the lower lip go, how far the lips come forward, how pointed the corners are, how round the lips are
    M=(17.0, .0, .0,0.,1.0,0.), A=(15.0,7.5,16.5,.5,1.0,.6), E=(18.0,4.6,9.4,.2,1.15,.2), I=(20.0,2.7,4.0,-.3,1.25,0.), O=(10.2,7.0,10.6,3.4,.95,1.), U=(6.6,3.7,5.0,5.2,.95,1.))
def lips(mouth='M',open=1.,mood=0.):
    """the edge of the mouth as seen from the front: (NB,2) points in metres around the middle of the mouth, how far the lips come forward, the drop of the jaw"""
    w,u,l,out,e,_=VOWEL[mouth]; k=min(1,max(0,open))**.6; w=w*k+(17+(w-17)*.55)*(1-k); out=out*(.35+.65*k); u,l=.70+u*open,.70+l*open; m=mood; a=np.arange(NB)*2*np.pi/NB; c,s=np.cos(a),np.sin(a)
    if m<0: w*=1+.10*m; l*=1+.22*m*min(1,open)*(l>1); u*=1+.10*m*(u>1)
    else: w*=1+.09*m
    x=w*np.sign(c)*np.abs(c)**.96; q=np.abs(x)/w; z=np.where(s>0,u,l)*np.sign(s)*np.abs(s)**e; z+=(7.2*m*(q**2-.38) if m<0 else 4.4*m*(q**2.1-.34))*min(1,(w/16)**1.1); z-=.55*np.exp(-(x/4.2)**2)*(s>0)*(1 if l<3 else .4); z+=.35*x/w; return np.stack([x+.5,z],1)*.001,out*.001,l*.001*.24

class Girl(Puppet):
    """see girl_head()"""
    def __init__(s,parent=None,loc=(0,0,0),rot=(0,0,0),fuzz=1.):
        super().__init__('girl',parent,loc,rot); s.f=Head(); s.fuzz=[]; s._front(); s._skin(fuzz); s._inside(); s._eyes(fuzz); s._tears(); s._ears(fuzz); s._hair(fuzz); s.face()
    # ---- the front of the face as a height map: y=Y(x,z)
    def _front(s):
        x=np.linspace(-.112,.112,86); z=np.linspace(.012,.232,86); X,Z=[a.ravel() for a in np.meshgrid(x,z,indexing='ij')]; a=np.full(len(X),-.17); b=np.full(len(X),.02)
        for _ in range(17): m=(a+b)/2; i=s.f.distance(np.stack([X,m,Z],1))>0; a=np.where(i,m,a); b=np.where(i,b,m)
        s._map=RectBivariateSpline(x,z,((a+b)/2).reshape(86,86))
    def _y(s,x,z): return s._map.ev(np.clip(x,-.112,.112),np.clip(z,.012,.232))
    def _n(s,x,z): x,z=np.clip(x,-.112,.112),np.clip(z,.012,.232); g=s._map.ev(x,z,dx=1),s._map.ev(x,z,dy=1); return unit(np.stack([g[0],-np.ones_like(g[0]),g[1]],-1))
    def _on(s,x,z,h=0.):
        """points on the face at x,z, h above the skin"""
        x,z=np.broadcast_arrays(np.asarray(x,float),np.asarray(z,float)); return np.stack([x,s._y(x,z),z],-1)+s._n(x,z)*np.asarray(h)[...,None]
    def _beside(s,a,z,h=0.):
        """a point h above the skin at the angle a (0 = front, 90 = her left side) and the height z"""
        d=np.array([math.sin(math.radians(a)),-math.cos(math.radians(a)),0]); o=np.array([0,.006,z]); lo,hi=.03,.20
        for _ in range(18): m=(lo+hi)/2; lo,hi=(m,hi) if s.f.distance((o+d*m)[None])[0]<h else (lo,m)
        return o+d*lo
    # ---- the skin
    def _skin(s,fuzz):
        a=np.arange(NB)*2*np.pi/NB; s.C=MR*np.stack([np.cos(a),np.sin(a)],1); s.S=(np.arange(25)/24.)**1.55; O=np.array([0,-.004,.120]); p=np.stack([s.C[:,0],s._y(s.C[:,0],MZ+s.C[:,1]),MZ+s.C[:,1]],1); m=unit(np.array([0,s._y(0,MZ),MZ])-O); d=unit(p-O); a0=np.arccos(np.clip(d@m,-1,1)); e=unit(d-m*(d@m)[:,None])
        g=np.concatenate([np.full(44,1.15),np.linspace(1.3,5.5,34)]); g=np.cumsum(g)/g.sum()*.985; A=a0+(np.pi-a0)*g[:,None]; D=(np.cos(A)[...,None]*m+np.sin(A)[...,None]*e).reshape(-1,3); D=np.vstack([D,-m]); lo=np.full(len(D),.03); hi=np.full(len(D),.21)
        for _ in range(17): c=(lo+hi)/2; i=s.f.distance(O+D*c[:,None])<0; lo=np.where(i,c,lo); hi=np.where(i,hi,c)
        s.outer=O+D*lo[:,None]; s.nin=8*NB; s.nm=25*NB; R=8+25+len(g); s.R=R; n=1+R*NB+1; k=np.arange(NB); k1=(k+1)%NB; f=[np.stack([np.zeros(NB,int),1+k,1+k1],1)]; q=[]
        for r in range(R-1): b=1+r*NB; q.append(np.stack([b+k,b+NB+k,b+NB+k1,b+k1],1))
        b=1+(R-1)*NB; f.append(np.stack([b+k,np.full(NB,n-1),b+k1],1)); q=np.vstack(q); f=np.vstack(f); s.T=np.vstack([f,q[:,[0,1,2]],q[:,[0,2,3]]]); V,col=s._shape(); s.V0=V
        s.skin=s.add('skin',mesh('girl_skin',V,(q,f),painted(),s.root)); paint(s.skin,col)
        [s.skin.data.materials.append(painted(hint=h)) for h in (LIP,DARK,HAIR)]; r=np.arange(len(q))//NB; i=np.where(r<8,2,np.where(r<11,1,np.where(s._scalp(V[q].mean(1))>.5,3,0))); s.skin.data.polygons.foreach_set('material_index',np.concatenate([i,np.full(NB,2),np.full(NB,3)]).astype(np.int32))      # the same wool four times; only the preview sees a difference
        d=np.linalg.norm(V-[0,s._y(0,MZ),MZ],axis=1); out=np.zeros(n); out[1+s.nin+2*NB:]=1.; vis=out*(V[:,1]<.055)*(V[:,2]>.004)*(np.minimum(np.hypot(V[:,0]-EX,V[:,2]-EZ),np.hypot(V[:,0]+EX,V[:,2]-EZ))+9*(V[:,1]>0)>.0165)
        vis*=1-.75*s._scalp(V); L=.0042*(.45+.55*step(.010,.034,d)); s.fuzz+=[Fuzz('girl_down',V,s.T,col,int(18000*fuzz),L,.00006,s.root,1,vis*(1+1.2*np.exp(-(d/.030)**2)),lift=.55,spread=.62,curl=.9,flow=lambda P:np.stack([P[:,0]*3,P[:,1]*0,P[:,2]*0-.35],1),vary=.2)]
        s.fuzz+=[Fuzz('girl_matted',V,s.T,col,int(9000*fuzz),.0060*(.35+.65*step(.008,.034,d)),.00007,s.root,2,vis*(1+1.*np.exp(-(d/.030)**2)),lift=.03,spread=.8,curl=1.0,pts=5,clump=0,vary=.25)]
        near=vis*np.exp(-(d/.030)**4)*(V[:,1]<-.06); s.fuzz+=[Fuzz('girl_mouthwool',V,s.T,col,int(7000*fuzz),.0034*(.40+.60*step(.006,.026,d)),.00005,s.root,3,near,lift=.15,spread=.75,curl=1.4,clump=.15,vary=.25)]
    def _shape(s,mouth='M',open=1.,mood=0.,blush=.5):
        """points and colours of the whole skin for one expression"""
        L,out,jaw=lips(mouth,open,mood); a=np.arange(NB)*2*np.pi/NB; sn=np.sin(a); S=s.S[:,None,None]; P=L[None]*(1-S)+s.C[None]*S; d=np.linalg.norm(P-L[None],axis=2); x,z=P[...,0],MZ+P[...,1]; rd=VOWEL[mouth][5]*min(1,open); big=rd; q0=rd+(1-rd)*np.abs(sn)**.55; soft=lambda v,k:np.mean([np.roll(v,i) for i in range(-k,k+1)],0); q0=soft(q0,2); q=q0+(soft(soft(q0,14),8)-q0)*step(0,.0050,d); up=.5+.5*np.tanh(sn*3.5)
        h,d0=(.0021-.0005*up)*q*(1+.25*big),.0029-.0006*up; r=np.clip(d/d0,0,1); lip=h*np.where(d<d0,np.sqrt(np.clip(1-(1-r)**2,0,1)),np.exp(-((d-d0)/(1.7*d0))**2)); w=out*np.exp(-(d/.0125)**2); press=.0012*max(0,-mood)*np.exp(-(d/.006)**2)*(1 if mouth=='M' else .3)
        dim=.0011*sum(np.exp(-((x-L[k,0])**2+(z-MZ-L[k,1])**2)/.0036**2) for k in (0,NB//2))      # little hollows at the corners
        n=s._n(x,z); Q=np.stack([x,s._y(x,z),z],-1)+n*(lip+w-press-dim)[...,None]
        c=L.mean(0); K=np.array([(1.,.0007),(1.0,.0018),(1.02,.0038),(1.05,.0070),(1.05,.0115),(.9,.0165),(.55,.0205),(.15,.0220)])[::-1]; op=min(1,(np.ptp(L[:,1])*1000)/9); I=[]
        for k,dy in K: k=1+(k-1)*(op if k>1 else 1); p=(L-c)*k+c; I.append(np.stack([p[:,0],Q[0,:,1]+dy-w[0]*.3,MZ+p[:,1]],1))
        I=np.array(I); mid=I[0].mean(0)[None]; V=np.vstack([mid,I.reshape(-1,3),Q.reshape(-1,3),s.outer])
        # what the rest of the face does with the mouth: the jaw drops, the cheeks lift or hang
        y=V[:,1]; w1=step(.072,.046,V[:,2])*step(-.010,-.070,y)*np.exp(-(V[:,0]/.062)**2); V=V+np.stack([0*w1,.25*jaw*w1,-jaw*w1],1); ch=sum(bump(V,(k*.058,-.088,.092),.026) for k in (-1,1)); wide={'I':.5,'E':.35}.get(mouth,0)*min(1,open); V=V+np.stack([np.sign(V[:,0])*ch*.0014*(max(0,mood)+wide),-ch*.0014*(max(0,mood)+wide),ch*(.0026*max(0,mood)-.0012*max(0,-mood))],1)
        if mood<0:      # the chin is pulled up and puckers
            q=(-mood)**1.4*(1. if mouth=='M' else .55); c=bump(V,(.001,-.100,.042),(.0165,.030,.0115)); pit=sum(k*np.exp(-((V[:,0]-x)**2+(V[:,2]-z)**2)/.0036**2) for x,z,k in ((-.0092,.0455,.8),(-.0012,.0492,1.),(.0084,.0462,.9),(-.0052,.0398,1.),(.0046,.0388,.9)))*(V[:,1]<-.05); V=V+np.stack([0*c,-.0014*q*c+.0011*q*pit,.0022*q*c],1)
        return V,s._colour(V,L,d,blush,mood)
    def _scalp(s,P):
        """0 = skin, 1 = under the hair"""
        a=np.degrees(np.arctan2(P[:,0],-P[:,1]+.006)); return step(-.004,.005,P[:,2]-np.interp(a,[-180,-130,-102,-90,-78,-66,-54,-44,-27,-23,-6,-1,30,44,54,66,78,90,102,130,180],[.048,.064,.118,.157,.173,.187,.198,.198,.200,.210,.208,.200,.200,.199,.198,.187,.173,.157,.118,.064,.048])+.004*waves(P,.013,33))
    def _tone(s,P,blush=.5):
        """colour of the wool at the points P: warm skin, uneven, with blush worked into cheeks, nose and chin"""
        l=lambda c:np.array(lin(c)); C=np.tile(l(SKIN),(len(P),1)); C*=(1+.035*waves(P,.030,21))[:,None]; b=sum(bump(P,(k*.066,-.078,.0935),(.027,.05,.0215)) for k in (-1,1)); b=np.clip(b*(1+.35*waves(P,.012,22)),0,1)*blush*.92; b=b+.45*(.4+blush)*bump(P,(0,-.1195,.0985),.0105)+.18*blush*bump(P,(0,-.100,.036),.016); C=blendc(C,l(BLUSH),np.clip(b,0,.8))
        t=sum(bump(P,(k*EX,-.100,EZ-.0165),(.017,.03,.0075)) for k in (-1,1)); C=blendc(C,l('#a9746c'),.28*np.clip(t,0,1)); return blendc(C,l(HAIR),s._scalp(P))      # tired: a shade under the eyes; black wool under the hair
    def _colour(s,V,L,d,blush,mood):
        l=lambda c:np.array(lin(c)); C=s._tone(V,blush); i=1+s.nin; r=np.exp(-(d.ravel()/.0036)**2); C[i:i+s.nm]=blendc(C[i:i+s.nm],l(LIP),np.clip(.72*r,0,1)); k=np.repeat([1.,1.,1.,1.,1.,.97,.85,.45],NB)[:s.nin]; C[1:i]=blendc(np.tile(l(LIP),(s.nin,1)),l(DARK),k); C[0]=l(DARK); return C
    def _inside(s):
        """milk teeth (one is missing) and a tongue, both of felt; they sit behind the lips and only show when the mouth is open"""
        s.joint('teeth'); s.joint('tongue'); w=mat('wool','#f4ede0',scale=22.,bump=.3,tone=.16)
        for x,rx,rz,dz in ((-.0099,.0025,.0036,.0004),(.0031,.0031,.0046,0.),(.0092,.0026,.0038,.0005),(-.0042,.0021,.0020,.0032)): s.add(f'tooth{x}',ball('tooth',(rx,.0017,rz),w,s.j['teeth'],(x,s._y(x,MZ)+.0062+x*x*9,MZ+rz+dz),(0,0,math.degrees(x*8)),seg=18,power=.62))
        s.add('tongue',solid('tongue',sdf.blend(sdf.ellipsoid((.0060,.0120,.0050),(.0045,.013,0)),sdf.ellipsoid((.0060,.0120,.0050),(-.0045,.013,0)),k=.004),mat('wool','#925a5a',scale=16.,bump=.5),.0016,s.j['tongue'],(0,s._y(0,MZ),MZ)))
    # ---- the eyes
    def _eyes(s,fuzz):
        s.eye={}
        for k,sx in (('L',1),('R',-1)):
            n=s._n(sx*EX,EZ); yaw=math.degrees(math.atan2(n[0],-n[1]))*.85; pit=math.degrees(math.asin(n[2]))*.4; c=np.array([sx*EX,s._y(sx*EX,EZ),EZ])-n*.0043; j=s.joint('eye'+k,'root',c,(-pit,0,yaw)); M=sdf.euler_matrix((-pit,0,yaw)); g=s.joint('bead'+k,'eye'+k); s.add('bead'+k,ball('bead',(ER,ER*EF,ER),plastic('#0b0807',.05,.6),g,seg=36))
            x=np.linspace(-.026,.026,27); zz=np.linspace(-.085,.026,56); X,Z=[a.ravel() for a in np.meshgrid(x,zz,indexing='ij')]; lo=np.full(len(X),-.045); hi=np.full(len(X),.045)      # the skin around the eye, seen from the eye: how far it stands out
            for _ in range(14): m=(lo+hi)/2; i=s.f.distance(c+np.stack([X,-m,Z],1)@M.T)<0; lo=np.where(i,m,lo); hi=np.where(i,hi,m)
            e=s.eye[k]=dict(sx=sx,j=j,c=c,M=M,skin=RectBivariateSpline(x,zz,lo.reshape(27,56))); T=None
            for key,low,nf in (('lid',False,900),('low',True,600)):
                V,F=s._lid(e,0,low=low); T=np.vstack([F[:,[0,1,2]],F[:,[0,2,3]]]); col=s._lidcol(e,V,.5,low); o=s.add(key+k,mesh(key,V,F,painted(),j)); paint(o,col); d=np.ones(len(V)); d[17*NL:]=0; e[key]=(o,T,Fuzz(key+'fuzz',V,T,col,int(nf*fuzz),.0024,.00006,j,31+sx+10*low,d,lift=.7,spread=.6,flow=lambda P:np.array([0,0,-.4])))
            hair=mat('wool','#2c2321',scale=30.,bump=.3,tone=.3); v,f=s._lash(e,0); e['lash']=s.add('lash'+k,mesh('lash',v,f,hair,j)); v,f=s._brow(sx,0,0); e['brow']=s.add('brow'+k,mesh('brow',v,f,hair,s.root))
            # a torch from below would draw long black triangles over the eyes. So bead, lids, lash and brow throw no shadow; a flatter body that nobody sees throws a short one
            for q in ('bead','lid','low','lash','brow'): s.p[q+k].visible_shadow=False
            q=s.add('shade'+k,ball('shade',(ER+.0005,ER*EF,ER+.0005),hair,j,(0,.0020,0),seg=20)); q.visible_camera=q.visible_diffuse=q.visible_glossy=q.visible_transmission=False
    @staticmethod
    def _edge(mu,close,slant,sx,low):
        """where a lid ends, as an angle on the bead (90 = top, 0 = straight ahead) for the angles mu from corner to corner"""
        R=ER+.0025; x=R*np.sin(mu); q=np.clip(1-np.abs(x/.0126)**2.3,0,1)**.62; top=-56+17*np.clip(close,0,1) if low else 28-66*close; z=-.0008+(R*math.sin(math.radians(top))+.0008)*q-(0 if low else slant*sx*.0034*x/.0126*q**.5); return np.degrees(np.arcsin(np.clip(z/(R*np.cos(mu)),-1,1)))
    def _lid(s,e,close,slant=0.,flat=EF,off=(0.,0.),low=False):
        """a lid of felt. It flows out of the skin, runs over the bead and ends in a soft round edge. rows: skin -> edge -> inside"""
        th=.0019 if not low else .0014; r=ER+.0006; rm=r+th/2; ro=r+th; mu=np.radians(np.linspace(-88,88,NL)); sm,cm=np.sin(mu),np.cos(mu); g=-1 if low else 1; E=np.radians(s._edge(mu,close,slant,e['sx'],low)); ox,oz=off
        dome=lambda x,z,R:flat*R*np.where(x*x+z*z<R*R,np.sqrt(np.clip(1-(x*x+z*z)/R**2,0,1)),-2*(np.sqrt(x*x+z*z)/R-1)); skin=lambda x,z:e['skin'].ev(np.clip(x+ox,-.026,.026),np.clip(z+oz,-.026,.026)); k=.0055+.0045*float(np.clip(close,0,1)) if not low else .0042
        out=lambda x,z:sdf.smax_mix(dome(x,z,ro),skin(x,z)-.00022,k)[0]; X=[]; bx,bz=.0225*np.sin(mu*1.02),g*.0225*np.cos(mu*1.02); ex,ez=ro*sm,ro*cm*np.sin(E); H0=out(ex,ez); D0=flat*ro*cm*np.cos(E)
        for t in np.linspace(0,1,17)**.8: x,z=bx+(ex-bx)*t,bz+(ez-bz)*t; X.append((x,out(x,z),z))
        for a in np.radians(np.linspace(20,170,7)): R=rm+th/2*math.cos(a); l=E-g*th/2/rm*math.sin(a); X.append((R*sm,flat*R*cm*np.cos(l)+(H0-D0)*(1+math.cos(a))/2,R*cm*np.sin(l)))
        for t in (.10,.25,.45): l=E+(np.radians(g*110.)-E)*t; X.append((r*sm,flat*r*cm*np.cos(l),r*cm*np.sin(l)))
        V=np.array([np.stack([x+ox,-h,z+oz],1) for x,h,z in X]); m=len(V); i=(np.arange(m-1)[:,None]*NL+np.arange(NL-1)[None]).ravel(); return V.reshape(-1,3),(np.stack([i,i+NL,i+NL+1,i+1],1) if not low else np.stack([i,i+1,i+NL+1,i+NL],1))
    def _lidcol(s,e,V,blush,low): P=V@e['M'].T+e['c']; t=np.clip(np.arange(len(V))//NL/16.,0,1); return blendc(s._tone(P,blush),np.array(lin('#b5695f')),(.10+.18*blush+.16*low)*t)
    def _lash(s,e,close,slant=0.,flat=EF,off=(0.,0.)):
        w=float(step(.90,.99,close)); mu=np.radians(np.linspace(-72,72,24)*(1-.08*w)); E=np.radians(s._edge(mu,close,slant,e['sx'],False))-.055*(1-w); r=ER+.0024+.0016*w; k=np.cos(mu)*np.cos(E); y=r*k*(flat+.02)      # w: the eye is shut; the lashes no longer sink into the felt, they lie on it as one clear dark line
        return thread(None,np.stack([r*np.sin(mu)+off[0],-y-w*((ER*EF-.0058+.0040)*k+.0006-y),r*np.cos(mu)*np.sin(E)+off[1]],1),.00074+.00056*w,None,ply=2,seg=5,n=40)
    def _brow(s,sx,up,ang):
        t=np.linspace(-1,1,15); x=t*.0135; z=.0026*(1-t*t)*(1+.35*up)-.0004*t; a=math.radians(-20*ang-3); X,Z=x*math.cos(a)-z*math.sin(a),x*math.sin(a)+z*math.cos(a); h=.0010-.0024*np.abs(t)**8; return thread(None,s._on(sx*(EX+.0015+X),EZ+.0285+.0070*up+Z,h),.00132,None,ply=2,seg=6,n=52)
    # ---- tears
    def _ground(s,e,X,Z,lo,flat,off):
        """what a tear lies on, seen from the eye: the bead above the edge of the lower lid, felt below it"""
        ro=ER+.0020; x,z=X-off[0],Z-off[1]; c=np.sqrt(np.clip(1-(x/ro)**2,1e-4,1)); sk=e['skin'].ev(np.clip(X,-.026,.026),np.clip(Z,-.085,.026)); q=(x*x+z*z)/ro**2; dome=flat*ro*np.where(q<1,np.sqrt(np.clip(1-q,0,1)),-2*(np.sqrt(q)-1)); felt_=np.maximum(sk,sdf.smax_mix(dome,sk-.0004,.0042)[0]); bead_=flat*ER*np.sqrt(np.clip(1-(x*x+z*z)/ER**2,0,1)); k=1/(1+np.exp(-(np.degrees(np.arcsin(np.clip(z/(ro*c),-1,1)))-(-56+17*np.clip(lo,0,1)))/2.2)); return felt_*(1-k)+bead_*k
    def _run(s,e,u,off): u=np.asarray(u,float); return off[0]*(1-np.clip(u*4,0,1))+e['sx']*(.0010+.0052*np.sin(np.clip(u,0,1)*2.6)-.0035*u)+.0007*np.sin(u*9),-.0118+off[1]*(1-np.clip(u*4,0,1))-.056*u      # the way down the cheek
    def _tear(s,e,t,lo,flat,off):
        """rim, drop and trail for t in 0..1"""
        a=step(0,.28,t); b=step(.18,.60,t); c=np.clip((t-.62)/.38,0,1); u=c**1.25; g=lambda X,Z:s._ground(e,X,Z,lo,flat,off); n=26; mu=np.radians(np.linspace(-70,70,n)); El=np.radians(s._edge(mu,lo,0,1,True)+6.); r=ER+.0006; w=(.00035+.00105*a)*np.sqrt(np.clip(1-(mu/1.24)**4,0,1)); C=np.stack([r*np.sin(mu)+off[0],-flat*r*np.cos(mu)*np.cos(El)-.0002,r*np.cos(mu)*np.sin(El)+off[1]],1); rim,_=tube(None,C,w+1e-5,None,seg=8)
        th=np.linspace(0,np.pi,15); ph=np.arange(18)*2*np.pi/18; R=.0001+.0050*b*(1-.10*c); k=np.cos(th)[:,None]; sn=np.sin(th)[:,None]; du=.004; x0,z0=s._run(e,u,off); x1,z1=s._run(e,u+du,off); d=unit(np.array([x1-x0,z1-z0])); z0=z0+.0010*(1-c); L=R*(1.0+.35*step(.62,.8,t)); W=R*sn*(.70+.30*k)*np.ones_like(ph); fall=k*L*(1-.10*k); X=x0+d[0]*fall-d[1]*W*np.sin(ph); Z=z0+d[1]*fall+d[0]*W*np.sin(ph); H=g(X.ravel(),Z.ravel()).reshape(X.shape)+W*.98*np.maximum(np.cos(ph),-.10); drop=np.stack([X,-H,Z],-1).reshape(-1,3)
        m=30; uu=np.linspace(0,max(u,1e-4),m); X,Z=s._run(e,uu,off); y=np.linspace(-1,1,7); ww=.0021*step(0,.05,c)*(.62+.38*uu/max(u,1e-4))*(1+.16*np.sin(uu*31+.6)); X=X[:,None]+y*ww[:,None]; Z=np.repeat(Z[:,None],7,1); H=g(X.ravel(),Z.ravel()).reshape(X.shape)+.00085*(1-y*y)+.00003; return rim,drop,np.stack([X,-H,Z],-1).reshape(-1,3)
    def _tears(s):
        """clear glass that lets the light of the lamps pass (no black shadow under a drop)"""
        k,k2=('wet',),('drop',)
        if k not in felt._M:
            def new(nm): m=bpy.data.materials.new(nm); m.use_nodes=True; n=m.node_tree.nodes; n.clear(); return m,n,m.node_tree.links,n.new('ShaderNodeOutputMaterial')
            m,n,l,o=new('wet'); a=n.new('ShaderNodeBsdfTransparent'); a.inputs[0].default_value=(.74,.64,.60,1); b=n.new('ShaderNodeBsdfGlossy'); b.inputs['Roughness'].default_value=.16; f=n.new('ShaderNodeFresnel'); f.inputs[0].default_value=1.5; q=n.new('ShaderNodeMixShader'); l.new(f.outputs[0],q.inputs[0]); l.new(a.outputs[0],q.inputs[1]); l.new(b.outputs[0],q.inputs[2]); l.new(q.outputs[0],o.inputs[0]); felt._M[k]=m
            # a drop: glass for the camera; for the light of the lamps a lens, bright in the middle and dark at the edge
            m,n,l,o=new('drop'); a=n.new('ShaderNodeBsdfPrincipled'); [setattr(a.inputs[i],'default_value',v) for i,v in (('Base Color',(1,1,1,1)),('Roughness',.03),('IOR',1.42),('Transmission Weight',1.),('Coat Weight',.6),('Coat Roughness',.12))]; c=n.new('ShaderNodeBsdfTransparent'); w=n.new('ShaderNodeLayerWeight'); w.inputs[0].default_value=.5; r=n.new('ShaderNodeMapRange'); [setattr(r.inputs[i],'default_value',v) for i,v in ((1,.15),(2,.95),(3,1.25),(4,.25))]; l.new(w.outputs['Facing'],r.inputs[0]); l.new(r.outputs[0],c.inputs[0]); p=n.new('ShaderNodeLightPath'); q=n.new('ShaderNodeMixShader'); l.new(p.outputs['Is Shadow Ray'],q.inputs[0]); l.new(a.outputs[0],q.inputs[1]); l.new(c.outputs[0],q.inputs[2]); l.new(q.outputs[0],o.inputs[0]); felt._M[k2]=m
            # the drop that runs and its trail: a lens pasted on felt. Dark at the upper edge, bright below, where a real drop gathers the light, and one clear glint of the lamp that also lights the beads (eyelight() sets it)
            for nm,edge,low,lo_,hi_,wide in (('tear',(.58,.45,.40),(1.34,1.24,1.16),.968,.993,1.),('trail',(.90,.81,.77),(1.,.96,.94),.93,.992,.11)):
                m,n,l,o=new(nm); N=n.new('ShaderNodeNewGeometry').outputs['Normal']; z=n.new('ShaderNodeSeparateXYZ'); l.new(N,z.inputs[0]); r=n.new('ShaderNodeMapRange'); [setattr(r.inputs[i],'default_value',v) for i,v in ((1,-.62),(2,.48),(3,1.),(4,0.))]; l.new(z.outputs[2],r.inputs[0]); c=n.new('ShaderNodeMix'); c.data_type='RGBA'; c.inputs[6].default_value=(*edge,1); c.inputs[7].default_value=(*low,1); l.new(r.outputs[0],c.inputs[0])
                a=n.new('ShaderNodeBsdfTransparent'); l.new(c.outputs[2],a.inputs[0]); h=n.new('ShaderNodeVectorMath'); h.operation='DOT_PRODUCT'; h.name='half'; h.inputs[1].default_value=(0,-1,0); l.new(N,h.inputs[0]); q=n.new('ShaderNodeMapRange'); q.interpolation_type='SMOOTHSTEP'; [setattr(q.inputs[i],'default_value',v) for i,v in ((1,lo_),(2,hi_),(3,0.),(4,1.))]; l.new(h.outputs['Value'],q.inputs[0])
                v=n.new('ShaderNodeValue'); v.name='glint'; v.outputs[0].default_value=0.; w=n.new('ShaderNodeMath'); w.operation='MULTIPLY'; l.new(q.outputs[0],w.inputs[0]); l.new(v.outputs[0],w.inputs[1]); w2=n.new('ShaderNodeMath'); w2.operation='MULTIPLY'; w2.inputs[1].default_value=wide; l.new(w.outputs[0],w2.inputs[0]); e_=n.new('ShaderNodeEmission'); e_.inputs[0].default_value=(1,.97,.93,1); l.new(w2.outputs[0],e_.inputs[1]); add=n.new('ShaderNodeAddShader'); l.new(a.outputs[0],add.inputs[0]); l.new(e_.outputs[0],add.inputs[1]); l.new(add.outputs[0],o.inputs[0]); felt._M[(nm,)]=m
        g=felt._M[k2]
        for k,e in s.eye.items():
            V=s._tear(e,.5,0,EF,(0,0)); _,f0=tube(None,np.random.default_rng(0).random((26,3)),.001,None,seg=8); gr=lambda a,b,w:[(i*b+j,(i+1)*b+j,(i+1)*b+(j+1)%b,i*b+(j+1)%b) for i in range(a-1) for j in range(b if w else b-1)]
            for nm,v,f,m in (('rim',V[0],f0,g),('drop',V[1],[f[::-1] for f in gr(15,18,True)],felt._M[('tear',)]),('trail',V[2],gr(30,7,False),felt._M[('trail',)])): o=s.add(nm+k,mesh(nm,v,f,m,e['j'])); o.visible_shadow=False; e[nm]=o
            uu=np.linspace(0,1,60); X,Z=s._run(e,uu,(0,0)); Q=np.stack([X,-e['skin'].ev(X,Z),Z],1)@e['M'].T+e['c']; from scipy.spatial import cKDTree; e['way']=[(lambda d,i:(1-step(.0016,.0034,d),uu[i]))(*cKDTree(Q).query(f.root0)) for f in s.fuzz]
    # ---- ears and neck
    def _ears(s,fuzz):
        for k,sx in (('L',1),('R',-1)):
            e=sdf.ellipsoid; n=sdf.blend(sdf.subtract(sdf.blend(e((.0058,.0148,.0185),(0,0,.002)),e((.0052,.0080,.0080),(0,-.0045,-.0150)),k=.008),e((.0062,.0088,.0125),(.0062,-.0015,.0020)),k=.004),e((.0036,.0042,.0050),(.0012,-.0120,-.0020)),k=.004); d=meshing.mesh_sdf(n,cell=.0019); V=d.vertices*[sx,1,1]; T=d.tris if sx>0 else d.tris[:,::-1]; j=s.joint('ear'+k,'root',(sx*.1275,.010,.110),(-10,0,-sx*(24 if sx>0 else 8))); P=V+[sx*.1275,.010,.110]
            C=blendc(s._tone(P,.0),np.array(lin(BLUSH)),np.clip(.20+.22*waves(P,.02,5)+.25*step(.004,-.002,d.vertices[:,0]),0,.6)); o=s.add('ear'+k,mesh('ear',V,(T,),painted(),j)); paint(o,C); s.add('earfuzz'+k,Fuzz('earfuzz',V,T,C,int(800*fuzz),.0034,.00007,j,51+sx,lift=.8,spread=.6).o)
        n=sdf.round_cone((0,.018,.045),(0,.016,-.030),.038,.035); d=meshing.mesh_sdf(n,cell=.005); V,T=d.vertices,d.tris; C=s._tone(V+[0,0,-.02],0.); o=s.add('neck',mesh('neck',V,(T,),painted(),s.root)); paint(o,C); s.add('neckfuzz',Fuzz('neckfuzz',V,T,C,int(900*fuzz),.0040,.00007,s.root,61,dens=(V[:,2]<.03)*1.,lift=.7,spread=.7).o)
    # ---- the hair
    def _hair(s,fuzz,n=600):
        """a bob of black yarn: every strand grows out of the scalp, runs over the skull, falls, and is cut. The fringe she has cut herself"""
        q=np.random.default_rng(77); i=np.arange(n)+.5; ct=1-i/n*(1-math.cos(math.radians(84))); th0=np.arccos(ct); ph=(i*137.508+q.normal(0,3.,n)+180)%360-180; front=np.abs(ph)<47; keep=~(front&(th0>np.radians(56)))&~((np.abs(ph)<95)&(th0>np.radians(74))); th0,ph=np.concatenate([th0[keep],np.radians(q.uniform(12,50,64))]),np.concatenate([ph[keep],(np.arange(64)+q.uniform(.2,.8,64))/64*94-47]); n=len(ph); th0=np.where(th0<np.radians(13),th0-np.radians(17),th0); r=.00208*q.uniform(.86,1.10,n)
        F=lambda a:(1-np.cos(np.minimum(a,np.pi/2))); K=96; u=np.linspace(0,1,K)[None]; dome=.56; a=np.where(u<dome,th0[:,None]+(np.pi/2-th0[:,None])*np.minimum(u/dome,1),np.pi/2); v=np.clip((u-dome)/(1-dome),0,1)
        # directions: a whorl at the crown, locks that lean together, one side tucked behind the ear
        nc=66; cl=np.round((ph+q.normal(0,2.,n))/360*nc)/nc*360; cj=q.normal(0,1.,(nc*2,3)); ci=(np.round(cl/360*nc).astype(int)+nc)%(nc*2); lean=np.clip(a/(np.pi/2),0,1)**2*.35+v*.30; lean=lean*np.where(np.abs(ph)<47,.25,1)[:,None]; p=ph[:,None]+34*np.exp(-np.abs(np.degrees(a))/17)+(cl-ph)[:,None]*lean+cj[ci,0][:,None]*3.2*v**1.3
        z0=.1580; H=.1290; zt=.018; zz=np.where(u<dome,z0+H*np.cos(a),z0-(z0-zt)*v); tuck=(ph>47)[:,None]; w=step(.215,.128,zz); p=np.where(tuck,p+(104+(ph[:,None]-47)*.57-ph[:,None])*w,p)
        back=step(70,150,np.abs(p)); g=1+.045*np.sin(np.pi*np.minimum(1,v*1.15))-(.085+.12*back)*v**2.6; off=.0024+.0078*(F(a)-F(th0)[:,None])*np.where(tuck,1+.35*w,1)+q.uniform(-.0006,.0010,n)[:,None]+.0035*v*cj[ci,1][:,None]*(~tuck)+.0022*step(.21,.18,zz)*(np.abs(ph)<47)[:,None]
        P=np.stack([np.sin(a)*g*(.1212+off)*np.sin(np.radians(p)),.006+.010*np.cos(a)-np.sin(a)*g*(.1172+off)*np.cos(np.radians(p)),zz+off*np.cos(a)],-1)
        f=q.uniform(0,6.283,(n,4,1)); s_=u*.25; wob=lambda k,A,l:A*np.sin(s_*6.283/l+f[:,k]); side=np.stack([np.cos(np.radians(p)),np.sin(np.radians(p)),0*p],-1); outw=unit(P-[0,.006,.13]); P=P+side*(wob(0,.0013,.075)+wob(1,.0006,.031))[...,None]*np.minimum(1,u*5)[...,None]+outw*(wob(2,.0007,.062)+wob(3,.0004,.027))[...,None]
        P[:,0]-=outw[:,0]*.006      # the root sits in the wool
        # the scissors
        x18=np.array([np.interp(-.180,-P[i,:,2],P[i,:,0]) for i in range(n)]); fr=np.abs(ph)<47; snips=((-.130,-.082,.166,.178),(-.082,-.045,.180,.191),(-.045,-.012,.206,.202),(-.012,.024,.184,.197),(.024,.060,.193,.183),(.060,.130,.176,.158)); cut=np.full(n,.04)
        for x0,x1,za,zb in snips: m=fr&(x18>=x0)&(x18<x1); cut[m]=za+(zb-za)*(x18[m]-x0)/(x1-x0)
        b=~fr; pt=p[:,-1]; cut[b]=np.interp(np.abs(pt[b]),[40,70,100,140,180],[.047,.043,.039,.033,.030]); cut+=np.where(fr,q.normal(0,.0010,n),q.normal(0,.0022,n)+cj[ci,2]*.0034); lone=q.choice(np.flatnonzero(fr&(np.abs(x18)<.075)),3,replace=False); cut[lone]-=(.012,.009,.007)
        out=[]; M=40
        for i in range(n):
            z=P[i,:,2]; j=np.flatnonzero((z<cut[i])&(np.arange(K)>4)); e=j[0] if len(j) else K-1; t_=e-1+(z[e-1]-cut[i])/(z[e-1]-z[e]+1e-9) if len(j) else e; c=np.concatenate([np.arange(int(t_)+1),[t_]]); q_=np.stack([np.interp(c,np.arange(K),P[i,:,k]) for k in range(3)],1); l=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(q_,axis=0),axis=1))]); out.append(np.stack([np.interp(np.linspace(0,l[-1],M),l,q_[:,k]) for k in range(3)],1))
        P=np.array(out); need=np.minimum(np.linspace(0,8,M),1)[None]*(r[:,None]+.0004)
        for _ in range(2): d=s.f.distance(P.reshape(-1,3)).reshape(n,M); P=P+unit(P-[0,.004,.13])*np.maximum(0,need-d)[...,None]
        loose=(((.004,.034,.286),(.009,.042,.299),(.022,.051,.307),(.037,.057,.304)),((-.002,.037,.286),(.001,.048,.299),(.010,.060,.306),(.023,.071,.303)),((.008,.041,.285),(.016,.052,.294),(.028,.062,.295)),      # the cowlick
            *[[s._beside(a0+d,z0,.005),s._beside(a0+9+d*1.05,.192,.0065+e),s._beside(a0+12+d,.158,.0035+e),s._beside(a0+7+d*.8,.128,.0028+e),s._beside(a0-3+d*.35,z1,.0040+e)] for a0,z0,d,e,z1 in ((62,.230,-3.6,0,.106),(62,.232,-1.8,.0006,.097),(62,.230,0,0,.101),(62,.228,1.8,.0004,.112),(62,.226,3.5,0,.108))],      # a lock in front of the ear, bent along the cheek
            ((-.110,.010,.210),(-.137,.004,.130),(-.143,.002,.075),(-.156,.000,.046)),((-.112,.017,.208),(-.137,.012,.130),(-.144,.010,.078),(-.161,.009,.051)),((-.108,.026,.208),(-.134,.024,.130),(-.139,.023,.072),(-.148,.026,.040)),      # a lock that flips out
            ((.034,.116,.210),(.040,.141,.130),(.043,.144,.075),(.050,.153,.041)),((.042,.114,.208),(.048,.139,.130),(.052,.141,.078),(.061,.151,.047)),((-.114,.003,.210),(-.138,-.004,.130),(-.142,-.006,.078),(-.150,-.008,.049)),((-.106,.033,.206),(-.133,.033,.130),(-.139,.033,.076),(-.151,.036,.045)))
        def even(c): c=bez(c,60); l=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]); return np.stack([np.interp(np.linspace(0,l[-1],M),l,c[:,k]) for k in range(3)],1)
        W=np.array([even(c) for c in loose]); m=len(W); d=s.f.distance(W.reshape(-1,3)).reshape(m,M); W=W+unit(W-[0,.004,.13])*np.maximum(0,.0030*np.minimum(np.linspace(0,8,M),1)-d)[...,None]; P=np.concatenate([P,W]); r=np.concatenate([r,np.full(m,.0018)]); th0=np.concatenate([th0,np.zeros(m)]); n+=m
        s.strand=P; s.strand_r=r; s.loose=n-m; s._bed(ci); k=q.random((n,1)); col=np.array(lin(HAIR))*(1-k)+np.array(lin('#211e23'))*k; s.add('hair',yarns('girl_hair',P,r,col,s.root)); top=np.exp(-th0/np.radians(40)); s.strays=Strays('girl_strays',P,r,col*1.1,int(6500*fuzz),.0070,.00010,s.root,78,weight=.25+top); s.add('strays',s.strays.o); s._h=dict(dx=0.,dy=0.,wild=0.,flat=False)
    def _bed(s,ci):
        """hair after a night in a tent: a few tufts stand up, the rest is only ruffled. tuft: direction and polar angle of its middle on the skull (0 = front, 90 = her left; 0 = crown), size in degrees, where it points, how it bends over, its length (1 = as combed)"""
        P=s.strand; n=len(P); R=unit(P[:,0]-[0,.006,.150]); q=np.random.default_rng(5); w=np.zeros(n); D,A,C=np.zeros((3,n,3)); S=np.ones(n)
        for az,po,size,d,arch,short,k in ((165,17,17,(.20,.30,1.),(.75,.35,-.80),.37,1.),(97,57,15,(1.,.05,.50),(.10,.15,-1.1),.50,1.),(-128,60,15,(-.85,.45,.05),(-.15,.05,1.),.80,1.),(16,40,7.5,(.25,-.70,.90),(.9,-.2,-.5),.52,1.),(-75,27,9,(-.75,-.10,1.),(-.8,0,-.7),.38,1.)):
            az,po=math.radians(az),math.radians(po); c=np.array([math.sin(po)*math.sin(az),-math.sin(po)*math.cos(az),math.cos(po)]); g=k*np.exp(-(np.degrees(np.arccos(np.clip(R@c,-1,1)))/size)**10); i=g>w; i[s.loose:]=False; w[i]=g[i]; D[i]=unit(np.array(d)); A[i]=arch; C[i]=-(R-c*(R@c)[:,None])[i]*2.1; S[i]=short*q.uniform(.86,1.1,i.sum())
        r=q.normal(size=(ci.max()+1,3))[ci]*.006; s._tuft=w[:,None,None],D[:,None],A[:,None],C[:,None],S[:,None,None],np.concatenate([r,np.zeros((n-len(r),3))])[:,None]
    def _hang(s):
        """strands for the present state of the hair"""
        h=s._h; P=s.strand; M=P.shape[1]; n=s.loose; k=h['wild']
        if k>0:
            w,D,A,C,S,r=s._tuft; w=w*k; T=np.diff(P,axis=1); l=np.linalg.norm(T,axis=2,keepdims=True); u=np.linspace(0,1,M-1)[None,:,None]; g=w*step(-.02,.20,u); T=unit(unit(T)*(1-g)+g*(D+A*u*u*1.3+C*(1-u)*1.1))*l*(1-w*(1-S)); P=np.concatenate([P[:,:1],P[:,:1]+np.cumsum(T,1)],1)+r*k*np.linspace(0,1,M)[None,:,None]**1.5
        if h['dx'] or h['dy']: w=step(.185,.020,P[...,2])**1.2; dx,dy=h['dx'],h['dy']; P=P+np.stack([w*dx,w*dy,w*w*(dx*dx+dy*dy)/.16],-1)
        if P is not s.strand:
            need=np.minimum(np.linspace(0,8,M),1)[None]*(s.strand_r[:,None]+.0004)
            for _ in range(2): d=s.f.distance(P.reshape(-1,3)).reshape(P.shape[:2]); P=P+unit(P-[0,.004,.13])*np.maximum(0,need-d)[...,None]
        if h['flat']: P=P.copy(); P[n:]=np.array([0,.02,.20])+np.linspace(0,.004,M)[None,:,None]*[1,0,0]      # cowlick and wisps are pressed down: they hide inside the head
        return P
    def _comb(s): P=s._hang(); move(s.p['hair'],yarns(None,P,s.strand_r,None,build=False)); s.strays.move(P); return s
    def sway(s,dx=0.,dy=0.):
        """the hanging hair swings or lags behind: dx, dy = how far the tips move (metres, useful up to .025) along the axes of the head"""
        s._h.update(dx=dx,dy=dy); return s._comb()
    def hair(s,wild=0.,flat=None):
        """wild 0..1: combed .. hair on end, as in the morning; flat True: cowlick and loose wisps are gone, for the scarf"""
        s._h.update(wild=wild,**({} if flat is None else dict(flat=flat))); return s._comb()
    # ---- acting
    def face(s,mouth='M',open=1.,mood=0.,lids=(0.,0.),brow=(0.,0.),gaze=(0.,0.),tear=0.,blush=.5):
        """the whole expression at once; whatever is left out goes back to neutral.
        mouth: 'M' closed, 'A' (ㅏ), 'E' (ㅐ ㅔ), 'I' (ㅣ ㅡ), 'O' (ㅗ ㅓ), 'U' (ㅜ); open: 0 lips closed in the width of that vowel, 1 normal, 1.2 loud;
        mood: -1 corners down, the chin puckers, close to tears .. 0 .. 1 a very small smile; works for every mouth;
        lids: (her left eye, her right eye), -.3 wide open, 0 calm, .3 tired, .5 half closed, 1 closed; the edges slant by themselves with brow and mood;
        brow: (raise, angle), each -1..1; angle 1 = inner ends up (worried), -1 = inner ends down (strict); or ((raise, angle) left, (raise, angle) right);
        gaze: (side, up), each -1..1, side 1 = to her left; the lids follow a little;
        tear: 0 dry, .1-.25 wet rims, .3-.6 a drop grows on the lower lid, .62-1 it runs down the cheek and leaves a wet trail; one number = her left eye leads and the right one only fills; or (left, right);
        blush: 0 pale .. .5 normal .. 1 warm, just cried or ashamed. returns the head"""
        s._now=dict(mouth=mouth,open=open,mood=mood,lids=lids,brow=brow,gaze=gaze,tear=tear,blush=blush); V,col=s._shape(mouth,open,mood,blush); L=lips(mouth,open,mood)[0]; hi,lo_=L[NB//4,1],L[3*NB//4,1]; gap=hi-lo_; N=normals(V,s.T); move(s.skin,V); paint(s.skin,col)
        s.shift(teeth=(0,0,hi-min(.0036,.40*gap)),tongue=(0,.0015,lo_+.0012))
        for k,o in s.p.items():
            if k[:5]=='tooth': o.hide_render=bool(gap<.0035 or mouth=='U')
            if k=='tongue': o.hide_render=bool(gap<.0085)
        tr=tear if hasattr(tear,'__len__') else (tear,.9*min(tear,.62)); run=lambda t:np.clip((t-.62)/.38,0,1)**1.25+.03 if t>.62 else -1
        for i,f in enumerate(s.fuzz): f.move(V,N,np.clip(sum(e['way'][i][0]*(e['way'][i][1]<run(t)) for t,e in zip(tr,s.eye.values())),0,1)); f.paint(col)      # the down lies flat where the tear has run
        br=brow if hasattr(brow[0],'__len__') else (brow,brow); gx,gz=gaze
        for i,k in enumerate('LR'):
            e=s.eye[k]; up,an=br[i]; c=min(1,lids[i]); c+=(-.10*max(0,gz)+.16*max(0,-gz))*(1-c); sl=.55*an+.25*max(0,-mood); lo=.35*max(0,c)+.45*max(0,mood)+.35*max(0,-mood); sink=.0058*np.clip(c,0,1)**1.5; flat=(ER*EF-sink+.0005)/(ER+.0006); off=(gx*.0020,gz*.0017); s.shift(**{'bead'+k:(gx*.0028,sink,gz*.0024)}); s.p['shade'+k].location.y=.0020+.0045*float(step(.90,.99,c))      # shut: the body that throws the shadow of the bead stays below the lid, too
            for key,a in (('lid',(c,sl)),('low',(lo,0.))): o,T,f=e[key]; low=key=='low'; v,_=s._lid(e,*a,flat=flat,off=off,low=low); move(o,v); C=s._lidcol(e,v,blush+1.1*tr[i],low); paint(o,C); f.move(v,normals(v,T)); f.paint(C)
            for o,v,t0 in zip((e['rim'],e['drop'],e['trail']),s._tear(e,tr[i],lo,flat,off),(.02,.19,.635)): move(o,v); o.hide_render=bool(tr[i]<t0)
            move(e['lash'],s._lash(e,c,sl,flat,off)[0]); move(e['brow'],s._brow(e['sx'],up,an)[0])
        return s
    def eyelight(s,camera,k=1.,side=-1,up=.32):
        """a catch-light, as on every film set: a small lamp beside the camera that only her beads and tears can see, so that the eyes stay alive when the torch stands low. camera: place of the camera in metres (world); call it again when the camera or the girl has moved; k: strength, 0 = off; side: -1 left, 1 right of the camera as it sees her; up: height above the camera, both in parts of the distance"""
        bpy.context.view_layer.update(); c=np.array((s.root.matrix_world@Matrix.Translation((0,-.10,EZ))).translation); e=np.array(camera,float); f=c-e; d=np.linalg.norm(f); r=unit(np.cross(f,[0,0,1.])); at=e+r*side*d*.24+np.array([0,0,1.])*d*up
        if not hasattr(s,'_catch'):
            s._catch=lamp('AREA',(0,0,0),(0,0,1),1.,'#ffffff',.1); s._catch.data.diffuse_factor=0.; s._catch.data.use_nodes=True; next(n for n in s._catch.data.node_tree.nodes if n.type=='EMISSION').inputs['Strength'].default_value=1000.; q=bpy.data.collections.new('eyes of the girl'); [q.objects.link(o) for k_,o in s.p.items() if k_[:4] in('bead','drop') or k_[:3]=='rim']; s._catch.light_linking.receiver_collection=q
        s._catch.location=at; aim(s._catch,tuple(c)); s._catch.data.size=.16*d; s._catch.data.energy=.009*k*d*d;      # the strength sits in the node, so that quick.py does not light the whole face with it
        h=unit(unit(at-c)+unit(e-c))
        for q in ('tear','trail'): n=felt._M[(q,)].node_tree.nodes; n['half'].inputs[1].default_value=tuple(h); n['glint'].outputs[0].default_value=2.4*min(1.,k)
        s._catch.hide_render=k<=0; return s
    def show(s,on=True):
        """hide the head (False) or bring it back as it was (True)"""
        super().show(on)
        if on: s.face(**s._now); s._bare()
        return s
    def _bare(s): [setattr(s.p[k],'hide_render',True) for k in ('neck','neckfuzz') if not s.neck]
    def say(s,open,wide,**k):
        """speak: open 0..1 and wide -1 (round) .. 1 (broad) as lips(line,u) of shoot.py gives them; picks the replacement mouth. k: everything else that face() takes, e.g. G.head.say(*lips('g1',u),mood=-.3,lids=(.2,.2))"""
        m='M' if open<.05 else 'I' if wide>=.35 and open<.31 else 'E' if wide>=.35 else 'A' if wide>.05 or (wide>-.35 and open>.75) else 'U' if wide<-.9 or (-.6<wide<-.2 and open<.45) else 'O'      # also right for rounded values, on(open,5), on(wide,3)
        return s.face(m,1. if m=='M' else min(1.15,open/dict(A=.95,E=.62,I=.27,O=.66,U=.34)[m]),**k)

def girl_head(parent=None,loc=(0,0,0),rot=(0,0,0),flat=False,fuzz=1.,neck=True):
    """the head of the girl, design A: needle-felted wool, a bob of black yarn with a fringe she has cut herself. returns a Puppet with .root (joint at the top of the neck), looks toward -Y; about 0.27 wide, 0.29 high.
    turn it with .root.rotation_euler or .pose(root=(x,y,z)) in degrees: x > 0 nods down, x < 0 looks up, y > 0 tilts toward her left shoulder, z > 0 turns to her left.
    flat: cowlick and loose wisps are pressed down from the beginning; use it when she wears the scarf: girl(head=lambda p:girl_head(p,flat=True)). fuzz: part of the fibres (.05 for quick tests). neck: False if the body has its own neck.
    acting: .face(...), .say(open,wide,...), .hair(wild,flat), .sway(dx,dy)"""
    s=Girl(parent,loc,rot,fuzz)
    if flat: s.hair(flat=True)
    s.neck=neck; s._bare(); return s
