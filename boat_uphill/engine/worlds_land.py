"""worlds_land.py - the two worlds on land: a flooded rice paddy at the foot of the mountain (film 8-12 s) and a slope of old red pines (12-16 s).
    python worlds_land.py paddy|pines OUT.jpg [scale] [t t t]     test pictures
Boat, stroke and camera are those of worlds.py. The land is one rigid piece that moves toward -X with SPEED; only what the hull touches bends (a function of the place relative to the hull)."""
from worlds import *
from boat import hull
from scipy.spatial import cKDTree
E=np.array(CAM['eye'],float); rad=np.radians; NOT=np.zeros((0,3),int)
def dirv(a): return np.stack([np.cos(a),np.sin(a)],-1)
def unit(v): return v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
def n1(x,s): x=np.asarray(x,float); return land.grad2(x,np.full_like(x,s*3.7+.5),s)      # soft noise along a line
# ================= many copies =================
def axes(turn_,k,lean=None,h=1.):
    """the three axes of upright copies: turned by turn_, size k, leaning by the vector lean (0..1 = sine of the angle), height factor h"""
    turn_,k=np.asarray(turn_,float),np.broadcast_to(np.asarray(k,float),np.shape(turn_)); c,d,o=np.cos(turn_)*k,np.sin(turn_)*k,np.zeros(len(turn_)); l=np.zeros((len(o),2)) if lean is None else lean; q=np.linalg.norm(l,axis=1); l=l*np.minimum(1,.94/(q+1e-9))[:,None]; q=np.minimum(q,.94); return np.stack([np.stack([c,d,o],1),np.stack([-d,c,o],1),np.concatenate([l,np.sqrt(1-q*q)[:,None]],1)*(k*h)[:,None]],1)
class Herd:
    """many copies of a few models; every copy has its own free matrix, so it can also lean (shear). models: [(V,F,attrs)], P: places (n,3), v: which model, more: numbers per copy for the material. one: melted into one mesh (rays find their way much faster through a field)"""
    def __init__(s,name,models,material,P,v=None,parent=None,one=True,**more):
        c=bpy.data.collections.new(name); n=s.n=len(P); s.P=np.asarray(P,np.float32)
        for i,(V,F,a) in enumerate(models): o=mesh(f'{name}{i:02d}',V,F,material,attrs=a,smooth=False); bpy.context.scene.collection.objects.unlink(o); c.objects.link(o)
        m=s.me=bpy.data.meshes.new(name); m.vertices.add(n); m.vertices.foreach_set('co',s.P.ravel()); s.a=m.attributes.new('m','FLOAT4X4','POINT'); q=m.attributes.new('v','INT','POINT'); q.data.foreach_set('value',(rng(name).integers(0,len(models),n) if v is None else np.asarray(v)).astype(np.int32))
        for k,x in more.items(): q=m.attributes.new(k,'FLOAT','POINT'); q.data.foreach_set('value',np.asarray(x,np.float32))
        s.o=link(bpy.data.objects.new(name,m),parent); g=bpy.data.node_groups.new(name,'GeometryNodeTree'); [g.interface.new_socket('Geometry',in_out=x,socket_type='NodeSocketGeometry') for x in('INPUT','OUTPUT')]; L=g.links.new
        def N(k,**w): q=g.nodes.new(k); [setattr(q,a,b) for a,b in w.items()]; return q
        a,b,p,i,f,t,w,r=N('NodeGroupInput'),N('NodeGroupOutput'),N('GeometryNodeInstanceOnPoints'),N('GeometryNodeCollectionInfo'),N('GeometryNodeInputNamedAttribute',data_type='FLOAT4X4'),N('GeometryNodeSetInstanceTransform'),N('GeometryNodeInputNamedAttribute',data_type='INT'),N('GeometryNodeRealizeInstances')
        i.inputs[0].default_value=c; i.inputs['Separate Children'].default_value=i.inputs['Reset Children'].default_value=p.inputs['Pick Instance'].default_value=True; f.inputs[0].default_value='m'; w.inputs[0].default_value='v'; L(a.outputs[0],p.inputs['Points']); L(i.outputs[0],p.inputs['Instance']); L(w.outputs[0],p.inputs['Instance Index']); L(p.outputs[0],t.inputs[0]); L(f.outputs[0],t.inputs['Transform']); L(t.outputs[0],r.inputs[0]); L((r if one else t).outputs[0],b.inputs[0]); s.o.modifiers.new(name,'NODES').node_group=g
        s.M=np.zeros((n,4,4),np.float32); s.M[:,3,3]=1; s.M[:,3,:3]=s.P
    def set(s,A): s.M[:,:3,:3]=A; s.a.data.foreach_set('value',s.M.ravel()); s.me.update(); return s
def sow(name,models,material,P,A,parent=None,v=None,smooth=False,**more):
    """the same for what never moves: one mesh, once"""
    v=rng(name).integers(0,len(models),len(P)) if v is None else np.asarray(v); Vs,Fs,At,o=[],[],{},0
    for i,(V,F,a) in enumerate(models):
        j=np.where(v==i)[0]
        if not len(j): continue
        n,m=len(j),len(V); Vs.append((np.einsum('vk,nkc->nvc',V,A[j])+np.asarray(P)[j][:,None]).reshape(-1,3)); Fs.append((F[None]+(np.arange(n)*m)[:,None,None]).reshape(-1,F.shape[1])+o); o+=n*m; [At.setdefault(k,[]).append(np.tile(x,n)) for k,x in a.items()]; [At.setdefault(k,[]).append(np.repeat(np.asarray(x)[j],m)) for k,x in more.items()]
    return mesh(name,np.concatenate(Vs),np.concatenate(Fs),material,parent,smooth,{k:np.concatenate(x) for k,x in At.items()})
# ================= leaves =================
def tuft(seed,n=34,L=.52,w=.0055,seg=5,spread=(2,13),droop=(8,62),r0=.028,twist=55,power=1.7,low=.66):
    """a bunch of tapered, curved blades: V,F and per point h (0 foot .. 1 tip), b (chance per blade)"""
    q=rng('tuft',seed); s=np.linspace(0,1,seg+1); a=q.uniform(0,6.2832,n); l=L*q.uniform(low,1.06,n); t0=rad(q.uniform(*spread,n)); t1=t0+rad(q.uniform(*droop,n)); m=(s[1:]+s[:-1])/2; T=np.concatenate([t0[:,None],t0[:,None]+(t1-t0)[:,None]*m**power],1); z=np.cumsum(np.concatenate([0*t0[:,None],np.cos(T[:,1:])],1),1)*(l/seg)[:,None]; r=np.cumsum(np.concatenate([0*t0[:,None],np.sin(T[:,1:])],1),1)*(l/seg)[:,None]
    d,o=dirv(a),dirv(a+np.pi/2); b=dirv(q.uniform(0,6.2832,n))*(r0*np.sqrt(q.random(n)))[:,None]; C=np.concatenate([b[:,None]+d[:,None]*r[...,None],z[...,None]],-1); tw=rad(q.uniform(-twist,twist,n))[:,None]*(.35+.65*s); N=np.concatenate([d[:,None]*np.cos(T)[...,None],-np.sin(T)[...,None]],-1); O=np.concatenate([np.broadcast_to(o[:,None],(n,seg+1,2)),np.zeros((n,seg+1,1))],-1)
    W=(O*np.cos(tw)[...,None]+N*np.sin(tw)[...,None])*(w*q.uniform(.8,1.2,n)[:,None]*np.interp(s,[0,.2,.55,.85,1],[.5,.9,1.,.62,.05]))[...,None]; V=np.stack([C-W,C+W],2).reshape(-1,3); k=(seg+1)*2; I=(np.arange(n)[:,None]*k+np.arange(seg)[None]*2).reshape(-1,1); return V,(I+np.array([[0,1,3,2]])),dict(h=np.tile(np.repeat(s,2),n),b=np.repeat(q.random(n),k))
def leafmat(low,high,glow,k=.5,rough=.45,spec=.3,var=.25,rand='tone',cool=.35):
    """thin leaves: a mix of what is thrown back and what shines through. colours from the foot to the tip; `tone` per plant and b per blade make them differ"""
    N=Net('leaf'); h=N.attr('h'); v=N.math('ADD',N.math('MULTIPLY_ADD',N.attr('b'),2*var,1-var),N.attr(rand)); c=N.mixc(N.step(h,.05,.8),lin(low),lin(high)); C=lambda x:N.mixc(1.,x,N.node('CombineColor',{0:N.math('MULTIPLY_ADD',v,1.25,-.25),1:v,2:N.math('MULTIPLY_ADD',v,1-cool,cool)}),'MULTIPLY')
    N.set(Base_Color=C(c),Roughness=rough,Specular_IOR_Level=spec); g=N.node('BsdfTranslucent',{0:C(N.mixc(N.step(h,.0,.85),tuple(q*.25 for q in lin(glow)),lin(glow)))}); m=N.node('MixShader',{0:k}); s=m.node; N.t.links.new(N.b.outputs[0],s.inputs[1]); N.t.links.new(g,s.inputs[2]); N.t.links.new(m,N.out.inputs[0]); return N.m
# ================= trees =================
def grow(trunk,aims,step=.25,reach=2.5,kill=.45,up=.15,rounds=90,seed=0):
    """branches that grow from the trunk toward points in the crown (space colonisation). -> places, parent of each"""
    P=[np.asarray(p,float) for p in trunk]; pa=[-1]+list(range(len(P)-1)); aims=np.asarray(aims,float); q=rng('grow',seed)
    for _ in range(rounds):
        if not len(aims): break
        N=np.array(P); d,i=cKDTree(N).query(aims); ok=d<reach
        if not ok.any(): reach*=1.5; continue
        D=np.zeros_like(N); np.add.at(D,i[ok],unit(aims[ok]-N[i[ok]])); j=np.unique(i[ok]); new=N[j]+unit(unit(D[j])+[0,0,up]+q.normal(0,.12,(len(j),3)))*step; g=cKDTree(N).query(new)[0]>step*.55; new,j=new[g],j[g]
        if not len(new): aims=aims[d>kill*1.6]; kill*=1.05; continue
        P+=list(new); pa+=list(j); aims=aims[cKDTree(np.array(P)).query(aims)[0]>kill]
    return np.array(P),np.array(pa)
def limbs(P,pa,tip=.012,e=2.3,sides=6,root=None):
    """round wood along the grown lines; as thick as what hangs on it. -> V,F, thickness of each place, ends"""
    n=len(P); w=np.zeros(n); kids=np.bincount(pa[pa>=0],minlength=n); w[kids==0]=tip**e
    for i in range(n-1,0,-1): w[pa[i]]+=w[i]
    r=w**(1/e); r=r if root is None else r*root/r[0]; i=np.arange(1,n); a,b=P[pa[i]],P[i]; T=unit(b-a); X=unit(np.cross(T,np.where(np.abs(T[:,2:])<.9,[[0,0,1.]],[[1.,0,0]]))); Y=np.cross(T,X); t=np.arange(sides)*2*np.pi/sides; c=X[:,None]*np.cos(t)[None,:,None]+Y[:,None]*np.sin(t)[None,:,None]; ra=np.minimum(r[pa[i]],r[i]*1.35)[:,None,None]; V=np.stack([a[:,None]+c*ra,(b+T*r[i][:,None]*.4)[:,None]+c*r[i][:,None,None]],1).reshape(-1,3); k=np.arange(sides); F=(np.stack([k,(k+1)%sides,sides+(k+1)%sides,sides+k],1)[None]+(np.arange(n-1)*2*sides)[:,None,None]).reshape(-1,4); return V,F,r,np.where(kids==0)[0]
def foliage(C,q,n=14,ball=.34,size=.075,flat_=.0):
    """broad leaves around the places C: V,F,attrs"""
    m=len(C)*n; c=np.repeat(C,n,0)+unit(q.normal(size=(m,3)))*(ball*q.random(m)**.45)[:,None]*[1,1,.8]; u=unit(q.normal(size=(m,3))+[0,0,-.5]); v=unit(np.cross(u,q.normal(size=(m,3)))); s=size*q.uniform(.7,1.25,m)[:,None]; V=np.stack([c-u*s,c+v*s*.62-u*s*.1,c+u*s*1.15,c-v*s*.62-u*s*.1],1).reshape(-1,3); return V,np.arange(m*4).reshape(-1,4),dict(h=np.full(m*4,.9),b=np.repeat(q.random(m),4),tone=np.repeat(q.normal(0,.10,len(C)),n*4))
def broadtree(seed,H=5.,wide=2.1,lobes=6,lean=(.5,.1),n=420,leaves=14,size=.075,stem=.32):
    """a round-headed tree. -> wood (V,F), leaves (V,F,attrs)"""
    q=rng('tree',seed); top=np.array([lean[0],lean[1],H*.66]); a=q.uniform(0,6.28)+np.arange(lobes)*2.4; r=np.sqrt((np.arange(lobes)+.4)/lobes)*wide*.62; c=np.stack([top[0]+np.cos(a)*r,top[1]+np.sin(a)*r,H*.70+q.uniform(-.12,.14,lobes)*H-(r/wide)**2*H*.10],1); R=np.stack([wide*q.uniform(.42,.60,lobes)]*2+[H*q.uniform(.13,.19,lobes)],1); i=q.integers(0,lobes,n); aims=c[i]+unit(q.normal(size=(n,3)))*(q.random(n)**.36)[:,None]*R[i]
    z=np.linspace(0,1,9); T=np.stack([lean[0]*z**1.5+.10*np.sin(z*5+seed),lean[1]*z+.08*np.sin(z*4+2*seed),z*H*stem],1); P,pa=grow(T,aims,step=H*.045,reach=H*.5,kill=H*.075,seed=seed); V,F,r,e=limbs(P,pa,root=H*.030); e=np.where(r<np.quantile(r,.72))[0]; return (V,F),foliage(P[e],q,leaves,H*.062,size)
# ================= what the hull does to plants =================
_u=np.linspace(-.02,1.02,64); _x,_wb,_wt,_zb,_zt=hull()(_u)
def halfwidth(x,v=.45): return np.interp(x,_x,_wb+(_wt-_wb)*v,0.,0.)
def parting(x,y,oar=None,h=.5,room=.10,reach=.17,V=SPEED):
    """lean (sine, 2 numbers) and height factor of a plant that stands at x,y (space of the boat): pushed aside at the bow, held along the hull, pressed flat under it, swinging back behind the stern"""
    xs,xb=-2.62,2.86; g=np.where(y>=0,1.,-1.); s=np.abs(y); xc=np.clip(x,xs+.12,xb-.18); w=halfwidth(xc); tau=np.maximum(0,(xs-x)/V); swing=np.exp(-tau/1.25)*np.cos(2*np.pi*tau/1.30); front=smooth(xb+.62,xb-.10,x); back=np.where(x<xs,swing,1.); d=(w+room+reach-s)/.10
    out=np.where(d>30,d,np.log1p(np.exp(np.clip(d,-40,30))))*.10/h; under=smooth(w+.08,w-.10,s); L=np.stack([.80*under*front*back+.22*front*back*np.exp(-np.maximum(0,s-w)/.25)*smooth(xb-1.4,xb+.1,x),g*np.minimum(.86,out)*(1-.75*under)*front*back],1); H=1-.62*under*front*np.where(x<xs,np.exp(-tau/.95),1.)
    if oar is not None: p=np.stack([x-oar[0],y-oar[1]],1); r=np.linalg.norm(p,axis=1); L=L+p/(r+.05)[:,None]*(.75*np.exp(-(r/oar[2])**2))[:,None]
    return L,H
def gust(x,y,t,seed=0,v=(3.3,-1.1),big=6.5):
    """wind that runs over a field: 0 calm .. 1 (x,y on the land)"""
    a=land.grad2((x-v[0]*t)/big,(y-v[1]*t)/(big*.75),71+seed); b=land.grad2((x-v[0]*1.25*t)/(big*.36),(y-v[1]*1.2*t)/(big*.33),72+seed); return np.clip(.42+.62*a+.22*b,0,1)
# ================= the land =================
class Land(World):
    """common to both: the ground is one piece that slides backwards"""
    t0=10.
    def __init__(s,*a,**k): k['clear']=True; super().__init__(*a,**k)
    def off(s,t): return SPEED*(t-s.t0)
    def seen(s,x,y,near=9.5,side=1.2,slide=3.4):
        """places on the land that the camera can see at some time of the shot"""
        ok=np.zeros(len(x),bool); f=np.array(s.c.air(s.W,s.H)['fwd'])[:2]; f=f/np.linalg.norm(f)
        for o in np.linspace(-slide,slide,9): dx,dy=x-o-E[0],y-E[1]; z=dx*f[0]+dy*f[1]; l=dx*f[1]-dy*f[0]; ok|=(z>near)&(np.abs(l)<z*.270+side)
        return ok
def strip(rows):
    """ground from lines of points that run side by side: rows = [(n,3), ...]"""
    V=np.concatenate(rows); n=len(rows[0]); I=np.arange(n-1)[None]+np.arange(len(rows)-1)[:,None]*n; return V,np.stack([I,I+1,I+1+n,I+n],-1).reshape(-1,4)
def watermat(deep='#26301c',rough=.03,scale=(3.,3.,3.),bump=.12,level=False):
    """still water. level: mirrors as if it lay flat, whatever the mesh does"""
    N=Net('pond'); N.set(Base_Color=lin(deep),Roughness=rough,IOR=1.333,Specular_IOR_Level=.6); n=N.noise(N.coord(scale),1.,3.,.55); N.bump(n,bump,.02)
    if level: N.put((0,0,1.),N.b.inputs['Normal'].links[0].from_node.inputs['Normal'])
    return N.m
def ranges(places,material,parent=None):
    """mountains: places=[(x,y,width,height,seed,craggy)]"""
    for x,y,w,h,q,c in places:
        f=lambda X,Y:np.maximum(-6,h*(np.clip(1-((X-x)/w*2)**2,0,1)**.8*((1-c)*(.62+.75*land.fbm(X/w*5+q*9,Y/w*5,5,q))+c*(.25+.95*land.ridged(X/w*3.4+q*7,Y/w*3.4,6,q)))*np.clip(1-((Y-y)/(w*.35))**2,0,1)**.6)-1.5); mesh('mountain',*land.field(f,x-w*.6,x+w*.6,y-w*.36,y+w*.36,260,70),material,parent)
class paddy(Land):
    """flooded rice at the foot of the mountain, early summer morning"""
    t0=10.; sun=(48,13); suncol='#ffe9bd'; sunk=8.; half=6; level=-.42
    air=dict(z0=3.,soft=6.,dens=.0060,big=5.,bigs=80.,mid=1.,mids=24.,haze=.0012,hz=60.,near=75.,far_=1500.,sunc=(3.0,2.5,1.7),zen=(.36,.52,.76),hor=(.62,.73,.80),gnd=(.36,.46,.42),drift=(.5,.1,.02),g=.62,steps=84); grade=dict(exposure=-.05,sat=1.04,bloom=.12)
    def sky(s,D):
        d=np.array(s.dir); c=np.clip((D*d).sum(-1),0,1)[...,None]; z=np.clip(D[...,2:],0,1); up=1-np.exp(-z*5.); b=(1-up)*np.array([.74,.83,.88])+up*np.array([.22,.42,.78]); b=b+(c**6*.20+c**40*.6+c**260*2.)*np.array([1.05,.90,.64])
        return np.where(D[...,2:]<0,np.array([.14,.20,.08]),b)
    def plan(s,azv=68.,K=9,foot0=18.5,w0=4.9,seed=5,close=(110,360,75),amp=(6.5,2.4),up=1.5):
        """the valley runs away from us (direction azv), the hill climbs to its right: a along, b across. Edges, heights, rise of each field and of each wall. Painter's trick: fields rise to the back, so that they show although we stand low"""
        a=18*(480/18)**np.linspace(0,1,760); s.A,s.Bv=dirv(rad(azv)),dirv(rad(azv-90)); b=[foot0+amp[0]*n1(a/41,seed)+amp[1]*n1(a/17,seed+1)-close[2]*smooth(close[0],close[1],a)]; z=[-.10+0*a]; D=[]; J=[]
        for k in range(K):
            w=w0*(1+.03*k)*(1+.55*n1(a/36+k*.30,seed+5)+.22*n1(a/11+k*.5,seed+9)); b.append(b[-1]+np.maximum(w,1.7)); d=((.10,.34,.80)[k] if k<3 else 1.12+.05*k)*(1+(k>1)*.45*n1(a/24+k*.6,seed+20)); j=(.52+.02*k)*(1+(k>0)*.4*n1(a/19+k*.8,seed+30)); D.append(d); J.append(j); z.append(z[-1]+d+j+(k>0)*up*(n1(a/31+k*.16,seed+40)*min(1,k/3)-n1(a/31+k*.16-.16,seed+40)*min(1,(k-1)/3)))
        s.a,s.b,s.z,s.D,s.J,s.K=a,b,z,D,J,K
    def at(s,a,b,z): a,b,z=np.broadcast_arrays(np.asarray(a,float),b,z); return np.concatenate([E[:2]+a[...,None]*s.A+b[...,None]*s.Bv,z[...,None]],-1)
    def build(s):
        bpy.context.scene.cycles.max_bounces=3; s.g=joint(None,name='land'); q=rng('paddy'); s.plan(); a,b,z,D,J=s.a,s.b,s.z,s.D,s.J; near=lambda P,m=8.:s.seen(P[:,0],P[:,1],25,m)
        wet=watermat(); wet2=watermat(level=True,bump=.05); mud=flat('#33391c',.8,.2,noise=.4,scale=.6); bank=flat('#38501f',.95,.1,noise=.5,scale=.9); B=[]; rice=[]; grass=[]; seedl=[]
        mesh('pond',[(-60,-30,s.level),(60,-30,s.level),(60,30,s.level),(-60,30,s.level)],[(0,1,2,3)],wet,s.g)
        # ---- floor of the valley: fields one behind the other
        L=[47.,67.,93.,130.,178.,250.,360.]; kinds=[None,1,0,1,0,1,0]; lv=[s.level,-.30,-.22,-.12,-.05,.02,.1]; bb=np.linspace(-75,24,220); line=[l+1.6*n1(bb/11,50+i)+.7*n1(bb/4,60+i)-.10*(bb-5) for i,l in enumerate(L)]
        for i in range(len(L)):
            p=lambda o,h:s.at(line[i]+o,bb,h); z0,z1=lv[i],lv[min(i+1,len(L)-1)]; B.append(strip([p(-.55,z0-.25),p(-.22,z0+.20),p(.22,z0+.22),p(.55,z1-.25)])); m=2600 if i<3 else 1200; j=q.uniform(0,219,m); u=q.normal(0,.22,m); grass.append(np.c_[s.at(np.interp(j,range(220),line[i])+u,np.interp(j,range(220),bb),z0+.14-np.abs(u)*.5),np.full(m,L[i])])
            if i==len(L)-1: break
            mesh('floor',*strip([s.at(line[i]*(1-f)+line[i+1]*f,bb,z1) for f in(0,1)]),wet if kinds[i+1] else mud,s.g); sp=.34*(1+max(0,(L[i]-60)/70)); x,y=np.meshgrid(np.arange(0,L[i+1]-L[i]+4,sp),np.arange(-75,24,sp*.8)); x=x.ravel()+q.normal(0,.03,x.size)+L[i]-3; y=y.ravel()+q.normal(0,.03,y.size); lo,hi=np.interp(y,bb,line[i]),np.interp(y,bb,line[i+1]); ok=(x>lo+.7)&(x<hi-.6)&(y<np.interp(x,a,b[0])-.8); P=np.c_[s.at(x,y,z1),np.full(x.size,sp)][ok]; (seedl if kinds[i+1] else rice).append(P)
        # ---- steps on the hill
        for k in range(s.K):
            zp=s.level*np.ones_like(a) if k==0 else z[k-1]+D[k-1]; j=lambda m,i:m*n1(a/2.1+i*7.3,100+k*9+i); rise=z[k]-zp; at=lambda o,h:s.at(a,b[k]+o,h); B.append(strip([at(-.30-.30*rise+j(.12,0),zp-.35),at(-.12-.10*rise+j(.14,1),zp+rise*.55),at(j(.10,2),z[k]+.17+j(.05,3)),at(.36+j(.08,4),z[k]+.20+j(.05,5)),at(.56,z[k]+.02),at(.80,z[k]-.25)]))
            nx=b[k+1]-.30-.3*J[k]; t=lambda f:s.at(a,b[k]+.55+(nx-b[k]-.55)*f,z[k]+D[k]*f); V,F=strip([t(f) for f in np.linspace(0,1,7)]); cuts=[]; c=q.uniform(20,40)
            while c<300: cuts.append(c); c+=q.uniform(16,34)*(1+c/150)
            cuts=np.array(cuts); kd=q.random(len(cuts)+1)<(.62 if k<3 else .52); kd[1:][kd[1:]&kd[:-1]&(q.random(len(cuts))<.6)]=False; w=np.tile(kd[np.searchsorted(cuts,(a[1:]+a[:-1])/2)],6); [mesh('tread',V,F[w==i],m,s.g) for i,m in ((1,wet2),(0,mud)) if (w==i).any()]
            for c in cuts: i=int(np.clip(np.searchsorted(a,c),3,756)); p=np.linspace(t(0)[i],t(1)[i],20); n=np.r_[s.A,0]; B.append(strip([p-n*.45-[0,0,.2],p-n*.16+[0,0,.16],p+n*.16+[0,0,.16],p+n*.45-[0,0,.2]])); grass.append(np.c_[p+n*q.normal(0,.12,20)[:,None]+[0,0,.10],np.full(20,c)])
            x=[];sp0=.34
            c=24.
            while c<290: x.append(c); c+=sp0*.85*(1+max(0,(c-55)/50))      # rice, planted along the step, coarser far away
            x=np.array(x); sp=sp0*(1+np.maximum(0,(x-55)/50)); x=x[kd[np.searchsorted(cuts,x)]==0]; sp=sp0*(1+np.maximum(0,(x-55)/50)); w=np.interp(x,a,nx-b[k]-.8)
            for i in range(26): f=(i+.5)*sp/np.maximum(w,.1); g=f<1; y=np.interp(x[g],a,b[k])+.75+w[g]*f[g]; rice.append(np.c_[s.at(x[g]+q.normal(0,.04,g.sum()),y,np.interp(x[g],a,z[k])+np.interp(x[g],a,D[k])*f[g]),sp[g]])
            m=9000//(1+k//3); i=18*(300/18)**q.random(m); u=q.random(m); r_=np.interp(i,a,rise); grass.append(np.c_[s.at(i,np.interp(i,a,b[k])+np.where(u<.5,(-.14-.16*r_)*(1-u*2),(u-.5)*.8),np.where(u<.5,np.interp(i,a,zp)+r_*u*1.9,np.interp(i,a,z[k])+.16)),i])
        for k in range(s.K,s.K+1): V,F=strip([s.at(a,b[k]+o,z[k]+h+o*.10*n1(a/14,300)) for o,h in((-1.9,-.6),(0,.2),(4,1.6),(10,3.0),(20,3.6),(34,1.))]); mesh('top',V,F,bank,s.g)
        mesh('banks',*join([(v,(f,NOT)) for v,f in B]),bank,s.g)
        # ---- plants
        s.young=young=leafmat('#3f6f22','#93b93a','#b4d232',.55,var=.24); f3=[(0,19.5,24,.0066,4),(19.5,29,14,.0085,3),(29,99,8,.0125,2)]; b_=rad(50.); r1,r2=dirv(b_),dirv(b_+np.pi/2)
        i,j=np.meshgrid(np.arange(0,480),np.arange(-150,190)); u=i.ravel()*.172-22+(j.ravel()%2)*.08; P=E[:2]+u[:,None]*r1+(j.ravel()*.30)[:,None]*r2; P+=(.30*land.fbm(P[:,0]*.16,P[:,1]*.16,2,3))[:,None]*r2+q.normal(0,.022,P.shape); d=P-E[:2]; x,y=d@s.A,d@s.Bv; keep=s.seen(P[:,0],P[:,1])&(x<np.interp(y,bb,line[0])-.75)&(y<np.interp(x,a,b[0])-.65)&(q.random(len(P))>.035); P=P[keep]; R=np.linalg.norm(P-E[:2],axis=1)
        n=len(P); s.rp=P; s.rt=q.uniform(0,6.2832,n); s.rk=q.uniform(.86,1.14,n)*(1+.10*land.fbm(P[:,0]*.35,P[:,1]*.35,2,9)); s.rf=q.uniform(0,6.2832,n); tone=.16*land.fbm(P[:,0]*.22,P[:,1]*.22,3,15)+q.normal(0,.06,n); s.rice=[]
        for u,v,m,w,g in f3: i=np.where((R>=u)&(R<v))[0]; s.rice.append((i,Herd(f'rice{int(u)}',[tuft(int(u)*10+c,m,.55,w,g) for c in range(7)],young,np.c_[P[i],np.full(len(i),s.level)],None,s.g,tone=tone[i])))
        T=np.concatenate(rice); T=T[near(T)]; sow('terrace',[tuft(70+i,9,.55,.012,2) for i in range(5)],young,T[:,:3],axes(q.uniform(0,6.28,len(T)),(T[:,3]/.34)**.8*q.uniform(.8,1.1,len(T))),s.g,tone=.16*land.fbm(T[:,0]*.09,T[:,1]*.09,2,4)+q.normal(0,.06,len(T))-.03)
        S=np.concatenate(seedl); S=S[near(S)]; sow('seedling',[tuft(80+i,5,.30,.010,2) for i in range(4)],young,S[:,:3],axes(q.uniform(0,6.28,len(S)),(S[:,3]/.34)**.8*q.uniform(.7,1.1,len(S))),s.g,tone=q.normal(0,.06,len(S)))
        G=np.concatenate(grass); G=G[near(G)]; wild=leafmat('#2f4a1c','#6f8f36','#9db53a',.45,var=.35); sow('grass',[tuft(90+i,9,.36,.0085,3,(5,40),(10,80),.10) for i in range(6)],wild,G[:,:3],axes(q.uniform(0,6.28,len(G)),q.uniform(.5,1.15,len(G))*(1+np.maximum(0,(G[:,3]-60)/90))),s.g,tone=q.normal(0,.12,len(G)))
        print('tufts',n,len(T),len(S),len(G),flush=True)
        # ---- trees
        bark=flat('#4a3d30',.95,.1,noise=.4,scale=3.); lf=leafmat('#2f5a20','#5e8f2c','#a3c436',.5,.4,.4,.3)
        for x,y,h,w,sd,ln in ((49.,17.6,4.7,2.0,3,(-.7,.1)),(88,-9.,5.5,2.6,5,(.3,0)),(94,-13.5,4.6,2.1,6,(-.2,.2)),(133,-4,7.,3.2,7,(.2,0)),(128,3,5.,2.4,8,(.2,0))):
            (V,F),(V2,F2,at)=broadtree(sd,h,w,lean=ln); o=s.at(x,y,.0)+[0,0,np.interp(x,a,z[0]) if y>14 else -.1]; mesh('wood',V+o,F,bark,s.g); mesh('leaves',V2+o,F2,lf,s.g,False,at)
        far=flat('#33564e',.95,.1,noise=.4,scale=.05); ranges(((70,420,190,30,1,0),(330,560,300,52,2,0),(-160,700,330,40,3,0),(480,900,420,95,4,0),(60,1150,520,80,5,0),(820,1080,640,150,6,.3)),far,s.g)
    def act(s,t):
        o=s.off(t); s.g.location=(-o,0,0); X,Y=s.rp[:,0]-o,s.rp[:,1]; d=s.B.dip; L,H=parting(X,Y,(d.x-.35,d.y,.34)); w=gust(s.rp[:,0],Y,t); f=np.stack([.04+.34*w+.028*np.sin(7.9*t+s.rf),-.02-.15*w+.028*np.cos(7.1*t+s.rf*1.7)],1); L=L+f*(1-.7*np.clip(np.linalg.norm(L,axis=1),0,1))[:,None]
        for i,h in s.rice: h.set(axes(s.rt[i],s.rk[i],L[i],H[i]))
def shot(w,out,scale=.5,ts=(0.,),half=None):
    import resource; cpu=lambda:sum(resource.getrusage(resource.RUSAGE_SELF)[:2]); c0=cpu(); X=globals()[w](scale,half); print(w,'built, cpu',round(cpu()-c0,1),flush=True); P=[]
    for t in ts: t0=time.time(); c0=cpu(); P.append(X.frame(t)); print(t,round(time.time()-t0,1),'s, cpu/4',round((cpu()-c0)/4,1),flush=True)
    cv2.imwrite(out,np.vstack(P)); return X
if __name__=='__main__': a=sys.argv; shot(a[1],a[2],float(a[3]) if len(a)>3 else .5,[float(q) for q in a[4:]] or [10.])
