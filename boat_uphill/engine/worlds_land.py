"""worlds_land.py - the two worlds on land: a flooded rice paddy at the foot of the mountain (film 8-12 s) and a slope of old red pines (12-16 s).
    python worlds_land.py paddy|pines OUT.jpg [scale] [t t t]     test pictures
Boat, stroke and camera are those of worlds.py. The land is one rigid piece that moves toward -X with SPEED; only what the hull touches bends (a function of the place relative to the hull)."""
import functools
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
    def __init__(s,name,models,material,P,v=None,parent=None,one=True,smooth=False,**more):
        c=bpy.data.collections.new(name); n=s.n=len(P); s.P=np.asarray(P,np.float32)
        for i,(V,F,a) in enumerate(models): o=mesh(f'{name}{i:02d}',V,F,material,attrs=a,smooth=smooth); bpy.context.scene.collection.objects.unlink(o); c.objects.link(o)
        m=s.me=bpy.data.meshes.new(name); m.vertices.add(n); m.vertices.foreach_set('co',s.P.ravel()); s.a=m.attributes.new('m','FLOAT4X4','POINT'); q=m.attributes.new('v','INT','POINT'); q.data.foreach_set('value',(rng(name).integers(0,len(models),n) if v is None else np.asarray(v)).astype(np.int32))
        for k,x in more.items(): q=m.attributes.new(k,'FLOAT','POINT'); q.data.foreach_set('value',np.asarray(x,np.float32))
        s.o=link(bpy.data.objects.new(name,m),parent); g=bpy.data.node_groups.new(name,'GeometryNodeTree'); [g.interface.new_socket('Geometry',in_out=x,socket_type='NodeSocketGeometry') for x in('INPUT','OUTPUT')]; L=g.links.new
        def N(k,**w): q=g.nodes.new(k); [setattr(q,a,b) for a,b in w.items()]; return q
        a,b,p,i,f,t,w,r=N('NodeGroupInput'),N('NodeGroupOutput'),N('GeometryNodeInstanceOnPoints'),N('GeometryNodeCollectionInfo'),N('GeometryNodeInputNamedAttribute',data_type='FLOAT4X4'),N('GeometryNodeSetInstanceTransform'),N('GeometryNodeInputNamedAttribute',data_type='INT'),N('GeometryNodeRealizeInstances')
        i.inputs[0].default_value=c; i.inputs['Separate Children'].default_value=i.inputs['Reset Children'].default_value=p.inputs['Pick Instance'].default_value=True; f.inputs[0].default_value='m'; w.inputs[0].default_value='v'; L(a.outputs[0],p.inputs['Points']); L(i.outputs[0],p.inputs['Instance']); L(w.outputs[0],p.inputs['Instance Index']); L(p.outputs[0],t.inputs[0]); L(f.outputs[0],t.inputs['Transform']); L(t.outputs[0],r.inputs[0]); L((r if one else t).outputs[0],b.inputs[0]); s.o.modifiers.new(name,'NODES').node_group=g
        s.M=np.zeros((n,4,4),np.float32); s.M[:,3,3]=1; s.M[:,3,:3]=s.P
    def set(s,A,**more): s.M[:,:3,:3]=A; s.a.data.foreach_set('value',s.M.ravel()); [s.me.attributes[k].data.foreach_set('value',np.asarray(x,np.float32)) for k,x in more.items()]; s.me.update(); return s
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
    """thin leaves: a mix of what is thrown back and what shines through. colours from the foot to the tip; `tone` per plant (@tone: per copy of an instance) and b per blade make them differ"""
    N=Net('leaf'); h=N.attr('h'); v=N.math('ADD',N.math('MULTIPLY_ADD',N.attr('b'),2*var,1-var),N.node('Attribute',out=2,attribute_name=rand.strip('@'),attribute_type='INSTANCER' if rand[0]=='@' else 'GEOMETRY')); c=N.mixc(N.step(h,.05,.8),lin(low),lin(high)); C=lambda x:N.mixc(1.,x,N.node('CombineColor',{0:N.math('MULTIPLY_ADD',v,1.25,-.25),1:v,2:N.math('MULTIPLY_ADD',v,1-cool,cool)}),'MULTIPLY')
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
def broadtree(seed,H=5.,wide=2.1,lobes=8,lean=(.5,.1),n=760,leaves=16,size=.075,stem=.26):
    """a round-headed tree. -> wood (V,F), leaves (V,F,attrs)"""
    q=rng('tree',seed); top=np.array([lean[0],lean[1],H*.66]); a=q.uniform(0,6.28)+np.arange(lobes)*2.4; r=np.sqrt((np.arange(lobes)+.4)/lobes)*wide*.62; c=np.stack([top[0]+np.cos(a)*r,top[1]+np.sin(a)*r,H*.68+q.uniform(-.14,.16,lobes)*H-(r/wide)**2*H*.16],1); R=np.stack([wide*q.uniform(.44,.64,lobes)]*2+[H*q.uniform(.14,.20,lobes)],1); i=q.integers(0,lobes,n); aims=c[i]+unit(q.normal(size=(n,3)))*(q.random(n)**.36)[:,None]*R[i]
    z=np.linspace(0,1,9); T=np.stack([lean[0]*z**1.5+.10*np.sin(z*5+seed),lean[1]*z+.08*np.sin(z*4+2*seed),z*H*stem],1); P,pa=grow(T,aims,step=H*.045,reach=H*.5,kill=H*.058,seed=seed); V,F,r,e=limbs(P,pa,root=H*.028); e=np.where(r<np.quantile(r,.80))[0]; return (V,F),foliage(P[e],q,leaves,H*.075,size)
# ================= what the hull does to plants =================
_u=np.linspace(-.02,1.02,64); _x,_wb,_wt,_zb,_zt=hull()(_u)
def halfwidth(x,v=.45): return np.interp(x,_x,_wb+(_wt-_wb)*v,0.,0.)
def parting(x,y,oar=None,h=.5,room=.10,reach=.17,V=SPEED):
    """lean (sine, 2 numbers) and height factor of a plant that stands at x,y (space of the boat): pushed aside at the bow, held along the hull, pressed flat under it, swinging back behind the stern"""
    xs,xb=-2.62,2.86; g=np.where(y>=0,1.,-1.); s=np.abs(y); xc=np.clip(x,xs+.12,xb-.18); w=halfwidth(xc); tau=np.maximum(0,(xs-x)/V); swing=np.exp(-tau/1.25)*np.cos(2*np.pi*tau/1.30); front=smooth(xb+.62,xb-.10,x); back=np.where(x<xs,swing,1.); d=(w+room+reach-s)/.10
    out=np.where(d>30,d,np.log1p(np.exp(np.clip(d,-40,30))))*.10/h; under=smooth(w+.08,w-.10,s); L=np.stack([.80*under*front*back+.22*front*back*np.exp(-np.maximum(0,s-w)/.25)*smooth(xb-1.4,xb+.1,x),g*np.minimum(.86,out)*(1-.75*under)*front*back],1); H=1-.62*under*front*np.where(x<xs,np.exp(-tau/.95),1.)
    arm=(xb-x)-np.maximum(0,s-w*.8)/.40; ta=np.maximum(0,arm/V); L[:,1]+=g*(1-under)*.46*np.exp(-np.maximum(0,s-w)/1.7)*np.exp(-ta/1.5)*np.sin(2*np.pi*ta/1.25)*(1-np.exp(-ta*6))
    if oar is not None: p=np.stack([x-oar[0],y-oar[1]],1); r=np.linalg.norm(p,axis=1); L=L+p/(r+.05)[:,None]*(.75*np.exp(-(r/oar[2])**2))[:,None]
    return L,H
def gust(x,y,t,seed=0,v=(3.3,-1.1),big=6.5):
    """wind that runs over a field: 0 calm .. 1 (x,y on the land)"""
    a=land.grad2((x-v[0]*t)/big,(y-v[1]*t)/(big*.75),71+seed); b=land.grad2((x-v[0]*1.25*t)/(big*.36),(y-v[1]*1.2*t)/(big*.33),72+seed); return np.clip(.42+.62*a+.22*b,0,1)
# ================= the land =================
class Land(World):
    """common to both: the ground is one piece that slides backwards"""
    t0=10.; rise=0.
    def __init__(s,*a,**k): k['clear']=True; super().__init__(*a,**k)
    def off(s,t): return SPEED*(t-s.t0)
    def seen(s,x,y,near=9.5,side=1.2,slide=3.4):
        """places on the land that the camera can see at some time of the shot"""
        ok=np.zeros(len(x),bool); f=np.array(s.c.air(s.W,s.H)['fwd'])[:2]; f=f/np.linalg.norm(f)
        for o in np.linspace(-slide,slide,9): dx,dy=x-o-E[0],y-E[1]; z=dx*f[0]+dy*f[1]; l=dx*f[1]-dy*f[0]; ok|=(z>near)&(np.abs(l)<z*.270+side)
        return ok
    def look(s,t): sh=s.sunmap(t) if s.shadow else None; s.B.stroke(t); s.act(t); p=photo(seed=1+int(round(t*FPS)),R=3); s.zz=p['z']; return s.over(p,sh,t)      # R=3: a smaller window for the noise filter keeps the blades crisp and saves 8 s
    def sunmap(s,t):
        """what the sun sees of the land, taken once, at t0: the land is one rigid piece, so this picture only slides with it. The shafts are the same in every process, do not shimmer, and each photo is much cheaper"""
        if not hasattr(s,'sun0'): s.B.stroke(s.t0); s.act(s.t0); s.sun0=sundepth(s.dir,(2,3,2),s.shadow,1200,[o for o in s.B.root.children_recursive if o.type=='MESH'])
        o=s.off(t); return {**s.sun0,'o':tuple(np.array(s.sun0['o'])+np.array([-o,0,-s.rise*o]))}
    def open(s,p,t):
        """camera and numbers for air.march, and the raw picture with the sky behind it"""
        cam=s.c.air(s.W,s.H)
        if not hasattr(s,'heaven'): R=s.rays(cam); s.heaven=s.sky(R).astype(np.float32); s.ray=(R/(R@np.array(cam['fwd']))[...,None]).astype(np.float32)
        return cam,dict(t=t,sun=s.dir,grain=float(int(round(t*FPS))%64),shift=(SPEED*t,0.)),dots(p['rgb']+(1-p['a'])[...,None]*s.heaven)
    def fog(s,x,z,cam,t,far,top,soft,k=.94,left=(.50,.55,.60),right=(.80,.75,.66)):
        """a sea of mist that begins at far (metres): below the height top everything drowns in it"""
        m=(z>far[0])&(z<1e5); r,d=s.ray[m],z[m]; h=E[2]+d*r[:,2]; l=(r@np.float32(cam['right']))*d; f=(k*np.exp(-np.maximum(0,h-top+.6*soft*n1(l/150+.012*t,77)+.27*soft*n1(l/47-.02*t,78))/soft)*smooth(*far,d))[:,None].astype(np.float32); u=smooth(-.27,.27,l/d)[:,None].astype(np.float32); x[m]=x[m]*(1-f)+f*(np.float32(left)*(1-u)+np.float32(right)*u); return x
    def fill(s,power,key=0.):
        """lights that meet nothing but the boat: a soft one from the side of the camera, and the sun itself where trees would hide it"""
        c=bpy.data.collections.new('boatlight'); [c.objects.link(o) for o in s.B.root.children_recursive if o.type=='MESH']; L=lamp('SUN',(-40,-60,45),(0,0,0),power,'#ffe6c8',50.); L.light_linking.receiver_collection=c
        if key: L=s.key=lamp('SUN',tuple(100*q for q in s.dir),(0,0,0),key,s.suncol,1.2); L.light_linking.receiver_collection=L.light_linking.blocker_collection=c
    def day(s,col,k,scale):
        """daylight on far mountains (see ranges)"""
        return lambda V,n:np.array(lin(col)[:3])*(1+k*land.fbm(V[:,0]*scale,V[:,1]*scale,3,9))[:,None]*(np.array([.46,.56,.72])*(.7+.3*n[:,2:])+2.9*np.array(lin(s.suncol)[:3])*np.clip(n@np.array(s.dir),0,1)[:,None])
def dots(x,lo=.55,hi=1.9):
    """takes away single points that are much darker or much brighter than all but one of their neighbours: gaps between leaves smaller than a point, they would twinkle"""
    l=(x@np.float32([.3,.6,.1])).astype(np.float32)+1e-4; m=cv2.medianBlur(l,3); y,c=np.nonzero((l<m*.7)|(l>m*1.5)); O=[(j,i) for j in(0,1,2) for i in(0,1,2) if (j,i)!=(1,1)]; a=np.pad(l,1,mode='edge'); n=np.sort(np.stack([a[y+j,c+i] for j,i in O]),0); v=l[y,c]; b=(v<lo*n[1])|(v>hi*n[-2]); y,c=y[b],c[b]; X=np.pad(x,((1,1),(1,1),(0,0)),mode='edge'); x=x.copy(); x[y,c]=np.median(np.stack([X[y+j,c+i] for j,i in O]),0); return x
def half_air(cam,q,z,sh=None):
    """air.march on every second point, enlarged along the edges of things: where the depth jumps, a point takes the air of those neighbours that lie at its own depth"""
    H,W=z.shape; zl=np.ascontiguousarray(z[::2,::2]); h,w=zl.shape; L,T,_=A.march(w,h,{**cam,'tx':cam['tx']*(1-(w*2-W)/W)},q,zl,sh); C=np.concatenate([L,T[...,None]],-1).astype(np.float32); out=cv2.warpAffine(C,np.float32([[.5,0,0],[0,.5,0]]),(W,H),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
    lz,ll=np.log(np.clip(z,.01,1e5)),np.log(np.clip(zl,.01,1e5)); pad=cv2.copyMakeBorder(ll,0,1,0,1,cv2.BORDER_REPLICATE); k=np.ones((2,2),np.uint8); hi,lo=[f(pad,k,anchor=(0,0))[:h,:w].repeat(2,0).repeat(2,1)[:H,:W] for f in(cv2.dilate,cv2.erode)]; y,x=np.nonzero(np.maximum(hi,lz)-np.minimum(lo,lz)>.09); y0,x0=y//2,x//2; fy,fx=((y%2)*.5).astype(np.float32),((x%2)*.5).astype(np.float32); me=lz[y,x]; o=np.zeros((len(y),4),np.float32); s=np.zeros(len(y),np.float32)
    for j in (0,1):
        for i in (0,1): yy,xx=np.minimum(y0+j,h-1),np.minimum(x0+i,w-1); a=1e-3+np.abs(me-ll[yy,xx])*20; k=((fy if j else 1-fy)*(fx if i else 1-fx)+.02)/(a*np.sqrt(a)); o+=C[yy,xx]*k[:,None]; s+=k
    out[y,x]=o/s[:,None]; return out[...,:3],out[...,3]
def strip(rows):
    """ground from lines of points that run side by side: rows = [(n,3), ...]"""
    V=np.concatenate(rows); n=len(rows[0]); I=np.arange(n-1)[None]+np.arange(len(rows)-1)[:,None]*n; return V,np.stack([I,I+1,I+1+n,I+n],-1).reshape(-1,4)
def watermat(deep='#26301c',rough=.03,scale=(3.,3.,3.),bump=.12,ior=1.333,level=0.,fine=3.):
    """still water. level 0..1: on the fields that rise to the back the mirror is laid flatter again, so that it shows the next bank and the trees, not only empty sky"""
    N=Net('pond'); N.set(Base_Color=lin(deep),Roughness=rough,IOR=ior,Specular_IOR_Level=.6); N.bump(N.noise(N.coord(scale),1.,fine,.55),bump,.02)
    if level: g=N.node('VectorMath',{0:N.node('NewGeometry',out=1),1:(1-level,)*3},operation='MULTIPLY'); N.put(N.node('VectorMath',{0:N.node('VectorMath',{0:g,1:(0,0,level)},operation='ADD')},operation='NORMALIZE'),N.b.inputs['Normal'].links[0].from_node.inputs['Normal'])
    return N.m
def earthmat(soil='#3b3022',moss='#4d6b27',dark='#1f2314',scale=1.,green=.5):
    """banks and slopes: soil, moss and short grass, greener where it lies flat"""
    N=Net('earth'); z=N.node('SeparateXYZ',{0:N.node('NewGeometry',out=1)},out=2); a=N.noise(N.coord((scale*.9,)*3),1.,6.,.68); b=N.noise(N.coord((scale*7,scale*7,scale*4)),1.,4.,.7); c=N.mixc(N.step(b,.30,.68),lin(dark),lin(soil)); f=N.math('ADD',N.math('MULTIPLY',N.math('SUBTRACT',a,.5),2.4),N.math('MULTIPLY_ADD',z,.7,green-.45)); c=N.mixc(N.step(f,.0,.55),c,N.mixc(N.step(b,.3,.75),tuple(q*.45 for q in lin(moss)),lin(moss))); N.set(Base_Color=c,Roughness=.95,Specular_IOR_Level=.1); N.bump(N.math('MULTIPLY_ADD',b,.6,a),.9,.12/scale); return N.m
def ranges(places,material,parent=None,day=None):
    """mountains: places=[(x,y,width,height,seed,craggy)]. day: a function (points, normals) -> colour: far things carry their own daylight, which costs no light rays and has no noise"""
    for x,y,w,h,q,c in places:
        f=lambda X,Y:np.maximum(-6,h*(np.clip(1-((X-x)/w*2)**2,0,1)**.8*((1-c)*(.62+.75*land.fbm(X/w*5+q*9,Y/w*5,5,q))+c*(.25+.95*land.ridged(X/w*3.4+q*7,Y/w*3.4,6,q)))*np.clip(1-((Y-y)/(w*.35))**2,0,1)**.6)-1.5); V,F=land.field(f,x-w*.6,x+w*.6,y-w*.36,y+w*.36,260,70); mesh('mountain',V,F,material,parent,attrs=rgb(day(V,normals(V,260))) if day else None)
def normals(V,nx): P=V.reshape(-1,nx,3); return unit(np.cross(np.gradient(P,axis=1),np.gradient(P,axis=0))).reshape(-1,3)
def rgb(c): return dict(r=c[:,0],g=c[:,1],b=c[:,2])
def shine(N,c=None):
    """a surface that only shines (colour c, or the attributes r g b)"""
    c=c if c is not None else N.node('CombineColor',{0:N.attr('r'),1:N.attr('g'),2:N.attr('b')}); N.put(N.node('Emission',{0:c,1:1.}),next(n for n in N.n if n.type=='OUTPUT_MATERIAL').inputs['Surface']); return N.m
class Heron:
    """a white heron, looking to +X. standing, or flying: beat(phase) moves the wings"""
    def __init__(s,parent,loc,turn_=0.,k=1.,fly=False):
        s.o=joint(parent,loc,(0,0,turn_),'heron'); s.o.scale=(k,)*3; N=Net('feather'); N.set(Base_Color=lin('#f3f1e8'),Roughness=.7,Specular_IOR_Level=.2); g=N.node('BsdfTranslucent',{0:lin('#fbf3dc')}); m=N.node('MixShader',{0:.42}); N.t.links.new(N.b.outputs[0],m.node.inputs[1]); N.t.links.new(g,m.node.inputs[2]); N.t.links.new(m,N.out.inputs[0]); w=N.m; beak,leg=flat('#c79a35',.5),flat('#2c2c26',.7); 
        def T(P,r,m=w,n=26,seg=8): c=bez(P,n); mesh('bird',*tube(None,c,np.interp(np.linspace(0,1,len(c)),np.linspace(0,1,len(r)),r),seg=seg),m,s.o)
        if not fly:
            T([(-.34,0,.40),(-.16,0,.47),(.02,0,.56),(.14,0,.65)],[.006,.075,.092,.095,.045]); T([(.12,0,.63),(.22,0,.70),(.17,0,.82),(.13,0,.92),(.20,0,.99)],[.050,.030,.024,.021,.020]); T([(.17,0,.985),(.22,0,1.0),(.27,0,.995)],[.016,.030,.012]); T([(.26,0,.995),(.34,0,.985),(.42,0,.97)],[.012,.002],beak); [T([(.02,y,.50),(.045,y,.27),(.02,y,.0)],[.0085]*2,leg,14,5) for y in (.03,-.035)]; s.w=None; return
        T([(-.40,0,-.02),(-.18,0,.0),(.06,0,.015),(.22,0,.03)],[.010,.075,.085,.05]); T([(.18,0,.02),(.30,0,-.05),(.36,0,.02),(.32,0,.09),(.42,0,.10)],[.055,.036,.032,.026]); T([(.42,0,.10),(.52,0,.085),(.60,0,.07)],[.014,.002],beak); [T([(-.30,y,-.02),(-.52,y,-.035),(-.78,y,-.03)],[.009]*2,leg,14,5) for y in (.025,-.025)]
        s.u,s.c=np.linspace(0,1,17),np.linspace(0,1,6); I=np.arange(16)[:,None]*6+np.arange(5)[None]; F=np.stack([I,I+1,I+7,I+6],-1).reshape(-1,4); s.w=[mesh('wing',s.wing(0.,g),F,w,s.o) for g in (1,-1)]
    def wing(s,p,g):
        a,b=rad(8+30*np.sin(p)),rad(-6+34*np.sin(p-1.0)); u=s.u; ang=a+(b)*smooth(.35,.6,u); d=np.concatenate([[0],np.diff(u)])*.80; y=np.cumsum(np.cos(ang)*d); z=np.cumsum(np.sin(ang)*d); sw=.10*np.sin(np.pi*np.minimum(u/.9,1))-.16*smooth(.5,1,u); ch=np.interp(u,[0,.4,.8,1],[.30,.31,.24,.05]); x=.14+sw[:,None]-ch[:,None]*s.c[None]*(1+.05*np.cos(u*60)[:,None]*s.c[None]); return np.stack([x,g*(y[:,None]+.04)+0*x,z[:,None]+.04+.04*np.sin(s.c*np.pi)[None]*(1-u[:,None])],-1).reshape(-1,3)
    def beat(s,p): [move(o,s.wing(p,g)) for o,g in zip(s.w,(1,-1))]
def spot(px,py,z):
    """the place at depth z (metres) that is seen at px,py (0..1, from the top left)"""
    c=A.camera(**{k:CAM[k] for k in('eye','to','fov')},W=16,H=9); return E+z*(np.array(c['fwd'])+(2*px-1)*c['tx']*np.array(c['right'])+(1-2*py)*c['ty']*np.array(c['up']))
def calm(x,k=.50,a=.80,b=1.02,soft=2.4):
    """the lower edge of the picture grows quietly darker and softer (it is nearer than the focus): room for subtitles"""
    h,w=x.shape[:2]; y=(np.arange(h)+.5)/h; x=np.ascontiguousarray(x,np.float32); i=int(h*.84); g=cv2.GaussianBlur(x[i:],(0,0),soft*w/1920); f=smooth(.86,1.,y[i:])[:,None,None].astype(np.float32); x[i:]=x[i:]*(1-f)+g*f; return x*(1-k*smooth(a,b,y))[:,None,None].astype(np.float32)
class paddy(Land):
    """flooded rice at the foot of the mountain, early summer morning"""
    t0=10.; sun=(48,16.5); suncol='#ffe6b8'; sunk=8.; half=4; level=-.42
    air=dict(z0=1.4,soft=3.4,dens=.0112,big=6.,bigs=78.,mid=1.,mids=26.,haze=.00034,hz=80.,near=95.,far_=1500.,sunc=(1.9,1.4,.70),zen=(.12,.34,.80),hor=(.24,.50,.80),gnd=(.24,.42,.50),drift=(.5,.1,.02),g=.74,steps=84); grade=dict(exposure=.10,sat=1.1,bloom=.13)
    def sky(s,D):
        d=np.array(s.dir); f=np.array([.4719,.8817,0]); c=np.clip((D*d).sum(-1),0,1)[...,None]; z=np.clip(D[...,2:],0,1); up=1-np.exp(-z*10.); b=(1-up)*np.array([.47,.70,.93])+up*np.array([.07,.27,.86]); b=b+(c**5*.34+c**30*.7+c**260*2.)*np.array([1.10,.84,.50])
        q=D[...,:2]/np.maximum(D[...,2:],.035); m=smooth(-.10,.45,land.fbm(q[...,0]*.16+q[...,1]*.05,q[...,1]*.42-q[...,0]*.10,5,8))*np.clip(D[...,2]*12,0,1); b=b*(1-.6*m[...,None])+m[...,None]*.6*np.array([.98,.97,.93])*(1+c**8*.4)
        b=b+np.clip(-(D*f).sum(-1),0,1)[...,None]**1.5*np.array([1.05,.93,.74]); return np.where(D[...,2:]<0,np.array([.14,.20,.08]),b)      # the last: soft light from behind the camera, for the shaded side of the boat
    def plan(s,azv=68.,K=9,foot0=18.5,w0=4.9,seed=5,close=(110,360,75),amp=(6.5,2.4),up=1.5):
        """the valley runs away from us (direction azv), the hill climbs to its right: a along, b across. Edges, heights, rise of each field and of each wall. Painter's trick: fields rise to the back, so that they show although we stand low"""
        a=18*(480/18)**np.linspace(0,1,760); s.A,s.Bv=dirv(rad(azv)),dirv(rad(azv-90)); b=[foot0+amp[0]*n1(a/41,seed)+amp[1]*n1(a/17,seed+1)-close[2]*smooth(close[0],close[1],a)]; z=[-.10+0*a]; D=[]; J=[]
        for k in range(K):
            w=w0*(1+.03*k)*(1+.55*n1(a/36+k*.30,seed+5)+.22*n1(a/11+k*.5,seed+9)); b.append(b[-1]+np.maximum(w,1.7)); d=((.10,.34,.80)[k] if k<3 else 1.12+.05*k)*(1+(k>1)*.45*n1(a/24+k*.6,seed+20)); j=(.52+.02*k)*(1+(k>0)*.4*n1(a/19+k*.8,seed+30)); D.append(d); J.append(j); z.append(z[-1]+d+j+(k>0)*up*(n1(a/31+k*.16,seed+40)*min(1,k/3)-n1(a/31+k*.16-.16,seed+40)*min(1,(k-1)/3)))
        s.a,s.b,s.z,s.D,s.J,s.K=a,b,z,D,J,K
    def at(s,a,b,z): a,b,z=np.broadcast_arrays(np.asarray(a,float),b,z); return np.concatenate([E[:2]+a[...,None]*s.A+b[...,None]*s.Bv,z[...,None]],-1)
    def build(s):
        bpy.context.scene.cycles.max_bounces=3; s.g=joint(None,name='land'); q=rng('paddy'); s.plan(); a,b,z,D,J=s.a,s.b,s.z,s.D,s.J; near=lambda P,m=8.:s.seen(P[:,0],P[:,1],25,m)
        wet=watermat(bump=.05); wet3=watermat(rough=.045,scale=(.7,.7,.7),bump=.10,fine=1.); wet2=watermat('#5b7070',.07,(1.2,1.2,1.2),.05,2.0,.16); mud=flat('#3b4a1c',.8,.2,noise=.4,scale=.6); N=Net('silver'); X_,Y_=[N.node('SeparateXYZ',{0:N.node('TexCoord',out=3)},out=i) for i in(0,1)]; c=N.mixc(N.step(N.math('ADD',N.math('MULTIPLY',X_,.88),N.math('MULTIPLY',Y_,-.47)),-95.,60.),(.23,.39,.61,1),(.74,.72,.61,1)); r=N.noise(N.coord((.35,.35,.35)),1.,3.,.6); silver=shine(N,N.mixc(N.step(N.math('ADD',N.attr('f'),N.math('MULTIPLY_ADD',r,.5,-.25)),.50,.96),c,(.075,.12,.045,1))); N=Net('green'); r=N.noise(N.coord((.05,.05,.05)),1.,4.,.7); green=shine(N,N.mixc(N.step(N.math('ADD',N.attr('f'),N.math('MULTIPLY_ADD',r,.5,-.25)),.1,1.05),(.46,.56,.085,1),(.20,.30,.045,1))); bank=earthmat(); top=earthmat('#46412a','#5d7c2e','#2a3018',.8,.9); B=[]; rice=[]; grass=[]; seedl=[]
        mesh('pond',[(-60,-30,s.level),(60,-30,s.level),(60,30,s.level),(-60,30,s.level)],[(0,1,2,3)],wet,s.g)
        # ---- floor of the valley: fields one behind the other
        L=[47.,83.,118.,160.,225.,320.]; kinds=[None,1,0,1,0,1]; lv=[s.level,-.34,-.26,-.16,-.08,.0]; bb=np.linspace(-75,24,220); line=[l+1.6*n1(bb/11,50+i)+.7*n1(bb/4,60+i)-.10*(bb-5) for i,l in enumerate(L)]
        for i in range(len(L)):
            p=lambda o,h:s.at(line[i]+o,bb,h); z0,z1=lv[i],lv[min(i+1,len(L)-1)]; B.append(strip([p(-.55,z0-.25),p(-.22,z0+.20),p(.22,z0+.22),p(.55,z1-.25)])); m=5200 if i<2 else 1500; j=q.uniform(0,219,m); u=q.normal(-.08,.24,m); grass.append(np.c_[s.at(np.interp(j,range(220),line[i])+u,np.interp(j,range(220),bb),z0+.14-np.abs(u)*.5),np.full(m,L[i])])
            if i==len(L)-1: break
            mesh('floor',*strip([s.at(line[i]*(1-f)+line[i+1]*f,bb,z1) for f in(0,1)]),wet3 if kinds[i+1] else mud,s.g); sp=.34*(1+max(0,(L[i]-60)/70)); x,y=np.meshgrid(np.arange(0,L[i+1]-L[i]+4,sp),np.arange(-75,24,sp*.8)); x=x.ravel()+q.normal(0,.03,x.size)+L[i]-3; y=y.ravel()+q.normal(0,.03,y.size); lo,hi=np.interp(y,bb,line[i]),np.interp(y,bb,line[i+1]); ok=(x>lo+.7)&(x<hi-.6)&(y<np.interp(x,a,b[0])-.8); P=np.c_[s.at(x,y,z1),np.full(x.size,sp)][ok]; (seedl if kinds[i+1] else rice).append(P[q.random(len(P))<.04] if kinds[i+1] else P)
        # ---- steps on the hill
        for k in range(s.K):
            zp=s.level*np.ones_like(a) if k==0 else z[k-1]+D[k-1]; j=lambda m,i:m*n1(a/2.1+i*7.3,100+k*9+i); rise=z[k]-zp; at=lambda o,h:s.at(a,b[k]+o,h); B.append(strip([at(-.30-.30*rise+j(.12,0),zp-.35),at(-.12-.10*rise+j(.14,1),zp+rise*.55),at(j(.10,2),z[k]+.17+j(.05,3)),at(.36+j(.08,4),z[k]+.20+j(.05,5)),at(.56,z[k]+.02),at(.80,z[k]-.25)]))
            nx=b[k+1]-.30-.3*J[k]; t=lambda f:s.at(a,b[k]+.55+(nx-b[k]-.55)*f,z[k]+D[k]*f); V,F=strip([t(f) for f in np.linspace(0,1,7)]); cuts=[]; c=q.uniform(20,40)
            while c<300: cuts.append(c); c+=q.uniform(22,46) if c<58 else q.uniform(75,170)
            cuts=np.array(cuts); kd=(np.arange(len(cuts)+1)+k*(k+1)//2)%2==0; kd[(np.arange(len(kd))*7+k*5)%9==0]^=True; j=np.r_[0,cuts]>=56; kd[j]=[(k*2+i)%3!=0 for i in range(j.sum())]; w=np.tile(kd[np.searchsorted(cuts,(a[1:]+a[:-1])/2)],6); ma=np.tile((a[1:]+a[:-1])/2,6); [mesh('tread',V,F[i],m,s.g,attrs=dict(f=np.repeat(np.linspace(0,1,7),len(a)))) for i,m in (((w==1)&(ma<56),wet2),((w==1)&(ma>=56),silver),((w==0)&(ma<56),mud),((w==0)&(ma>=56),green)) if i.any()]
            for c in cuts: i=int(np.clip(np.searchsorted(a,c),3,756)); p=np.linspace(t(0)[i],t(1)[i],20); n=np.r_[s.A,0]; B.append(strip([p-n*.45-[0,0,.2],p-n*.16+[0,0,.16],p+n*.16+[0,0,.16],p+n*.45-[0,0,.2]])); grass.append(np.c_[p+n*q.normal(0,.12,20)[:,None]+[0,0,.10],np.full(20,c)])
            x=[];sp0=.34
            c=24.
            while c<290: x.append(c); c+=sp0*.85*(1+max(0,(c-55)/50))      # rice, planted along the step, coarser far away
            x=np.array(x); wx=x[(kd[np.searchsorted(cuts,x)]==1)]; wx=wx[q.random(len(wx))<.8]
            for f in (.12,.3,.5,.72): w=np.interp(wx,a,nx-b[k]-.8); seedl.append(np.c_[s.at(wx,np.interp(wx,a,b[k])+.75+w*(f+.03*n1(wx/5,k)),np.interp(wx,a,z[k])+np.interp(wx,a,D[k])*f),sp0*(1+np.maximum(0,(wx-55)/50))])
            x=x[kd[np.searchsorted(cuts,x)]==0]; sp=sp0*(1+np.maximum(0,(x-55)/50)); w=np.interp(x,a,nx-b[k]-.8)
            for i in range(26): f=(i+.5)*sp/np.maximum(w,.1); g=f<1; y=np.interp(x[g],a,b[k])+.75+w[g]*f[g]; rice.append(np.c_[s.at(x[g]+q.normal(0,.04,g.sum()),y,np.interp(x[g],a,z[k])+np.interp(x[g],a,D[k])*f[g]),sp[g]])
            m=6400//(1+k//4); i=18*(260/18)**q.random(m); u=q.random(m)*(1.1 if k else .8); r_=np.interp(i,a,rise); grass.append(np.c_[s.at(i,np.interp(i,a,b[k])+np.where(u<.4,(-.14-.16*r_)*(1-u*2.5),(u-.4)*.42),np.where(u<.4,np.interp(i,a,zp)+r_*u*2.4,np.interp(i,a,z[k])+.13)),i])
        k=s.K; mesh('top',*strip([s.at(a,b[k]+o,z[k]+h) for o,h in((-1.2,-.9),(-.3,.0),(3,.7),(9,1.2),(20,1.),(34,-1.))]),top,s.g); m=5200; i=30*(260/30)**q.random(m); o=q.uniform(-.6,1,m)**2*16-.2; grass.append(np.c_[s.at(i,np.interp(i,a,b[k])+o,np.interp(i,a,z[k])+np.interp(o,[-1.2,-.3,3,9,20],[-.9,0,.7,1.2,1.])),i*1.25])
        mesh('banks',*join([(v,(f,NOT)) for v,f in B]),bank,s.g)
        # ---- plants
        s.young=young=leafmat('#2f6330','#8db045','#b3cb48',.55,var=.24); f3=[(0,19.5,24,.0066,4),(19.5,29,14,.0085,3),(29,99,8,.0125,2)]; b_=rad(50.); r1,r2=dirv(b_),dirv(b_+np.pi/2)
        i,j=np.meshgrid(np.arange(0,480),np.arange(-150,190)); u=i.ravel()*.172-22+(j.ravel()%2)*.08; P=E[:2]+u[:,None]*r1+(j.ravel()*.30)[:,None]*r2; P+=(.30*land.fbm(P[:,0]*.16,P[:,1]*.16,2,3))[:,None]*r2+q.normal(0,.022,P.shape); d=P-E[:2]; x,y=d@s.A,d@s.Bv; keep=s.seen(P[:,0],P[:,1])&(x<np.interp(y,bb,line[0])-.75)&(y<np.interp(x,a,b[0])-.65)&(q.random(len(P))>.035); P=P[keep]; R=np.linalg.norm(P-E[:2],axis=1)
        n=len(P); s.rp=P; s.rt=q.uniform(0,6.2832,n); s.rk=q.uniform(.86,1.14,n)*(1+.10*land.fbm(P[:,0]*.35,P[:,1]*.35,2,9)); s.rf=q.uniform(0,6.2832,n); tone=.16*land.fbm(P[:,0]*.22,P[:,1]*.22,3,15)+q.normal(0,.06,n); s.rice=[]; s.tone=tone
        for u,v,m,w,g in f3: i=np.where((R>=u)&(R<v))[0]; s.rice.append((i,Herd(f'rice{int(u)}',[tuft(int(u)*10+c,m,.55,w,g) for c in range(7)],young,np.c_[P[i],np.full(len(i),s.level)],None,s.g,tone=tone[i])))
        T=np.concatenate(rice); T=T[near(T)]; R=np.linalg.norm(T[:,:2]-E[:2],axis=1); T=T[q.random(len(T))<np.where(R>70,.75,1.)]; sow('terrace',[tuft(70+i,9,.55,.012,2) for i in range(5)],young,T[:,:3],axes(q.uniform(0,6.28,len(T)),(T[:,3]/.34)**.66*q.uniform(.75,1.1,len(T))),s.g,tone=.16*land.fbm(T[:,0]*.09,T[:,1]*.09,2,4)+q.normal(0,.06,len(T))-.03)
        S=np.concatenate(seedl); S=S[near(S)]; sow('seedling',[tuft(80+i,5,.30,.010,2) for i in range(4)],young,S[:,:3],axes(q.uniform(0,6.28,len(S)),(S[:,3]/.34)**.8*q.uniform(.45,.8,len(S))),s.g,tone=q.normal(0,.06,len(S)))
        G=np.concatenate(grass); G=G[near(G)]; wild=leafmat('#34501f','#7d9c3a','#a9bf3f',.45,var=.35); sow('grass',[tuft(90+i,9,.36,.0085,3,(5,40),(10,80),.10) for i in range(6)],wild,G[:,:3],axes(q.uniform(0,6.28,len(G)),q.uniform(.45,1.0,len(G))*(1+np.maximum(0,(G[:,3]-70)/160))),s.g,tone=q.normal(0,.12,len(G)))
        print('tufts',n,len(T),len(S),len(G),flush=True)
        # ---- trees: one at the first step, a group in the mist, groves on the hill and at the end of the valley
        bark=flat('#54463a',.95,.1,noise=.4,scale=3.); lf=leafmat('#2c5a24','#5f8f34','#a8c440',.5,.4,.4,.3); lg=leafmat('#2c5a24','#5f8f34','#a8c440',.5,.4,.4,.3,'@tone'); up=lambda x,y:np.interp(x,a,z[0]) if y>14 else -.1
        for x,y,h,w,sd,ln in ((48.5,17.4,5.2,2.5,3,(-.7,.1)),(116,-14.,8.,3.9,5,(.3,0)),(122,-9.8,5.6,2.9,6,(-.2,.2)),(108,-16.5,5.0,2.6,7,(.2,0))):
            (V,F),(V2,F2,at)=broadtree(sd,h,w,lean=ln,size=.075 if x<60 else .13); o=s.at(x,y,up(x,y)); mesh('wood',V+o,F,bark,s.g); mesh('leaves',V2+o,F2,lf,s.g,False,at)
        M=[]
        for i in range(5): (V,F),(V2,F2,at)=broadtree(20+i,5.2,2.7,n=210,leaves=11,size=.26,stem=.13); M.append((np.concatenate([V,V2]),np.concatenate([F,F2+len(V)]),dict(h=np.r_[np.zeros(len(V)),at['h']],b=np.r_[np.full(len(V),-1.2),at['b']])))
        x=np.concatenate([62*(300/62)**q.random(80),q.uniform(180,330,110)]); y=np.concatenate([np.interp(x[:80],a,b[s.K])+q.uniform(3.,22,80),q.uniform(-95,2,110)]); zz=np.concatenate([np.interp(x[:80],a,z[s.K])-.4,np.zeros(110)-.6]); P=s.at(x,y,zz); ok=near(P,14); P=P[ok]; Herd('grove',M,lg,P,None,s.g,False,tone=q.normal(-.1,.08,len(P))).set(axes(q.uniform(0,6.28,len(P)),q.uniform(.6,1.35,len(P))))
        ranges(((70,1100,420,86,1,0),(330,1500,640,142,2,.1),(-160,1700,620,93,3,0),(480,1900,820,155,4,.1),(980,1900,900,186,6,.2),(1500,2300,900,205,7,.2),(330,640,300,40,2,0),(-60,760,330,34,3,0)),shine(Net('faraway')),s.g,s.day('#2c4c54',.5,.04)); [setattr(o,'visible_glossy',False) for o in s.g.children if o.name.startswith('mountain')]
        s.fill(.48); s.stand=Heron(s.g,s.at(50.5,-2.6,-.30),160,1.0); s.fly=Heron(None,(0,0,0),0,1.12,True)
    def over(s,p,sh,t): cam,q,x=s.open(p,t); x=s.fog(x,p['z'],cam,t,(330,620),20,17.,.90,(.46,.60,.72),(.86,.82,.70)); L,T=half_air(cam,{**A.MIST,**s.air,**q},p['z'],sh); return calm(x*T[...,None]+L)
    def act(s,t):
        o=s.off(t); s.g.location=(-o,0,0); X,Y=s.rp[:,0]-o,s.rp[:,1]; d=s.B.dip; L,H=parting(X,Y,(d.x-.35,d.y,.34)); w=gust(s.rp[:,0],Y,t); f=np.stack([.04+.34*w+.028*np.sin(7.9*t+s.rf),-.02-.15*w+.028*np.cos(7.1*t+s.rf*1.7)],1); L=L+f*(1-.7*np.clip(np.linalg.norm(L,axis=1),0,1))[:,None]; lit=s.tone+.52*(w-.45)+.10*np.linalg.norm(L,axis=1)      # leaning blades turn their pale side up: the wind is a wave of light
        for i,h in s.rice: h.set(axes(s.rt[i],s.rk[i],L[i],H[i]),tone=lit[i])
        P=lambda u:spot(.012+.090*u,flight(u),42+3.*u); u=t-8.; p,v=P(u),P(u+.05)-P(u-.05); h=s.fly; h.o.location=p+[0,0,.05*np.sin(2*np.pi*2.1*t+2.)]; h.o.rotation_euler=(rad(-6),-math.atan2(v[2],math.hypot(v[0],v[1]))*.8,math.atan2(v[1],v[0])); h.beat(2*np.pi*2.1*t)
def flight(u):
    """height of the flying heron in the picture (0 top .. 1): it stays under the words at the upper left"""
    old=lambda u:.268-.034*u-.007*np.sin(u*1.7); h=1e-3
    if u<=1.7: return old(u)
    from scipy.interpolate import PchipInterpolator,CubicHermiteSpline; K=np.array([1.7,2.15,2.75,3.45,4.2,5.2]); Y=np.array([old(1.7),.2115,.2330,.2520,.2610,.2640]); D=PchipInterpolator(K,Y).derivative()(K); D[0]=(old(1.7)-old(1.7-h))/h; return float(CubicHermiteSpline(K,Y,D)(min(u,5.2)))
# ================= red pines =================
# ================= my own tiles: drawn once, much faster than noise in the shader. They run on at every side =================
def soft(q,h,w,sy,sx=None):
    """soft noise on a tile, about -1..1"""
    sx=sx or sy; p=int(4*max(sy,sx))+1; p=min(p,h,w); a=cv2.GaussianBlur(np.pad(q.normal(size=(h,w)).astype(np.float32),p,mode='wrap'),(0,0),sigmaX=sx,sigmaY=sy)[p:-p,p:-p]; return a/(2.2*a.std()+1e-9)
def tile(name,a,data=False):
    """array 0..1 (display colours, or numbers with data=True) -> image for a shader"""
    h,w=a.shape[:2]; im=bpy.data.images.new(name,w,h,alpha=False,float_buffer=False); im.colorspace_settings.name='Non-Color' if data else 'sRGB'; b=np.ones((h,w,4),np.float32); b[...,:3]=np.clip(a if a.ndim==3 else a[...,None],0,1); im.pixels.foreach_set(b.ravel()); im.update(); im.pack(); return im
def litter_tile(n=1536,m=3.6,N=52000):
    """the floor of a pine wood, m metres wide: needles in pairs, laid one over the other, the deeper the darker. -> colour, height"""
    q=rng('litter tile'); k=n/m; C=np.zeros((n,n,3),np.float32); H=np.zeros((n,n),np.float32); C[:]=np.float32([.13,.075,.05])*(1+.25*soft(q,n,n,6.))[...,None]; z=np.linspace(0,1,N); P=np.float32([[.42,.24,.13],[.52,.30,.15],[.60,.37,.19],[.35,.19,.11],[.68,.47,.27],[.46,.25,.12]]); X=q.uniform(0,n,(N,2)); a=q.uniform(0,6.2832,N); l=k*q.uniform(.07,.13,N); c=P[q.integers(0,6,N)]*((.34+.74*z)*q.uniform(.8,1.15,N))[:,None]; h=.15+.75*z+.1*q.random(N); b=np.stack([a-q.uniform(.02,.09,N),a+q.uniform(.02,.09,N)],1); fat=np.where(q.random(N)<.12,2,1)
    for i in range(N):
        for j in (0,1):
            x,y=X[i]; dx,dy=math.cos(b[i,j])*l[i],math.sin(b[i,j])*l[i]
            for u in (0,n,-n):
                if max(x,x+dx)+u<-3 or min(x,x+dx)+u>n+3: continue
                for v in (0,n,-n):
                    if max(y,y+dy)+v<-3 or min(y,y+dy)+v>n+3: continue
                    p0,p1=(int((x+u)*16),int((y+v)*16)),(int((x+u+dx)*16),int((y+v+dy)*16)); cv2.line(C,p0,p1,c[i].tolist(),int(fat[i]),cv2.LINE_AA,4); cv2.line(H,p0,p1,float(h[i]),int(fat[i]),cv2.LINE_AA,4)
    return C,H
@functools.lru_cache(None)
def bark_tiles(W=640,H=1280,m=.002):
    """1.28 x 2.56 metres of red pine: dark plates of the foot, thin orange flakes of the top, heights (r plates, g flakes, b big soft noise)"""
    from scipy.spatial import cKDTree; q=rng('bark tile'); y,x=np.mgrid[0:H,0:W]; u=x*m+.016*soft(q,H,W,20.); w=y*m+.03*soft(q,H,W,26.); L=[]
    for a,b,j in ((.052,.150,.42),(.036,.066,.47),(.075,.12,.45)):
        nu,nv=round(W*m/a),round(H*m/b)//2*2; I,J=np.meshgrid(np.arange(nu),np.arange(nv)); C=np.stack([I+.5*(J%2)+.5+q.uniform(-j,j,I.shape),J+.5+q.uniform(-j,j,I.shape)],-1).reshape(-1,2)%[nu,nv]; d,i=cKDTree(C,boxsize=(nu,nv)).query(np.stack([u/(W*m)*nu,w/(H*m)*nv],-1).reshape(-1,2)%[nu,nv],k=2,workers=2); L.append(((d[:,1]-d[:,0]).reshape(H,W),q.random(len(C))[i[:,0]].reshape(H,W)))
    fibre=soft(q,H,W,12.,1.1); grain=soft(q,H,W,2.2,1.6); n=soft(q,H,W,60.,42.); blot=soft(q,H,W,17.,9.); mix=lambda f,a,b:np.float32(a)*(1-f[...,None])+np.float32(b)*f[...,None]; e,r=L[0]; f=smooth(.0,.26,e+.07*fibre+.05*blot); low=mix(f,[.125,.092,.078],mix(r,[.26,.195,.165],[.41,.325,.27])*(1+.20*fibre+.10*grain)[...,None]); hl=np.clip(np.minimum(e,.42)/.42*.8+.10*fibre+.1,0,1)
    e,r=L[1]; e2,r2=L[2]; f=smooth(-.04,.20,e+.10*blot+.04*grain); g=smooth(-.05,.16,e2+.09*blot); up=mix(np.clip(.35+.55*f+.10*g,0,1),[.56,.255,.13],mix(np.clip(r*.40+r2*.35+.30*blot+.12,0,1),[.68,.325,.165],[.86,.56,.34])*(1+.10*fibre+.07*grain)[...,None]); up=mix(1-.35*(1-g),[.42,.19,.10],up); hu=np.clip(np.minimum(e,.25)/.25*.45+np.minimum(e2,.2)/.2*.3+.12+.10*grain,0,1); return low,up,np.stack([hl,hu,np.clip(.5+.5*n,0,1)],-1)
def barkmat():
    """old red pine: dark plates below, thin orange-red scales above. h 0 foot .. 1 top, u,w: place on the bark in metres"""
    lo,up,hi=bark_tiles(); N=Net('bark'); U=N.node('CombineXYZ',{0:N.math('DIVIDE',N.attr('u'),1.28),1:N.math('DIVIDE',N.attr('w'),2.56),2:0.}); I=lambda n,a,d=False:N.node('TexImage',{'Vector':U},image=tile(n,a,d)); H=N.node('SeparateColor',{0:I('barkh',hi,True)}).node; hl,hu,n=H.outputs; f=N.step(N.math('ADD',N.attr('h'),N.math('MULTIPLY_ADD',n,.32,-.16)),.07,.30)
    N.set(Base_Color=N.mixc(f,I('barklow',lo),I('barkup',up)),Roughness=.88,Specular_IOR_Level=.12); N.bump(N.node('Mix',{0:f,2:hl,3:N.math('MULTIPLY',hu,.22)},data_type='FLOAT'),.9,.018); return N.m
def pine(seed,H=11.,r0=.18,pads=10,first=.50,bend=1.,n=230,m=13,nl=.19,nw=.0062,seg=22,lean=None):
    """an old red pine. -> wood (V,F,attrs h,u,w), needles (V,F,attrs h,b), coarse needles"""
    q=rng('pine',seed); a0=q.uniform(0,6.2832) if lean is None else lean; z=np.linspace(0,1,40); tv=np.zeros((40,2)); cur=dirv(a0)*.10*bend*q.uniform(.3,1.4); tv+=cur
    for h in np.sort(q.uniform(.12,.95,6)): new=-cur*.45+dirv(q.uniform(0,6.28))*bend*q.uniform(.06,.30)*(.45+.8*h); tv+=(new-cur)*smooth(h-.05,h+.05,z)[:,None]; cur=new      # elbows: every bend answers the last one
    off=np.concatenate([[[0,0]],np.cumsum((tv[1:]+tv[:-1])/2,0)*H/39]); C=np.c_[off,z*H]; k=len(C); s=np.linspace(0,1,k); at=lambda f:np.stack([np.interp(f,s,C[:,i]) for i in range(3)],-1)
    T=unit(np.gradient(C,axis=0)); X=unit([1.,0,0]-T*T[:,:1]); Y=np.cross(T,X); a=np.linspace(0,2*np.pi,seg+1); r=r0*(1-.74*s**1.15)*(1+.5*np.exp(-s*H/.4)); L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]); rough=1+.07*land.grad2(np.cos(a)[None]*1.3+9+L[:,None]*.5,np.sin(a)[None]*1.3+L[:,None]*1.1,seed); V=(C[:,None]+(r[:,None]*rough)[...,None]*(X[:,None]*np.cos(a)[None,:,None]+Y[:,None]*np.sin(a)[None,:,None])).reshape(-1,3); I=np.arange(k-1)[:,None]*(seg+1)+np.arange(seg)[None]; F=np.stack([I,I+1,I+seg+2,I+seg+1],-1).reshape(-1,4); at_=dict(h=np.repeat(s,seg+1),u=(a[None]*r[:,None]).ravel(),w=np.repeat(L,seg+1)+seed*3.)
    Pn,Ax,aims=[],[],[]
    for i in range(pads):
        f=1. if i==pads-1 else first+(1-first)*((i+.35)/pads)**.85; g=2.4*i+q.uniform(-.5,.5)+a0; R=0. if i==pads-1 else H*(.03+.165*(1-f)**.55)*q.uniform(.55,1.25); p=H*(.066+.075*(1-f)**.5)*q.uniform(.85,1.25); c=at(f)+np.r_[dirv(g)*R,H*(.012+.02*q.random())-R*.10]; nn=int(n*(p/(.11*H))**2); th=q.uniform(0,6.2832,nn); rr=np.sqrt(q.random(nn))*(1+.30*n1(th*1.4,seed*13+i)); lump=land.grad2(np.cos(th)*rr*2.2+i*5,np.sin(th)*rr*2.2,seed); d=np.c_[dirv(th)*[1,.9],0*th]
        Pn.append(c+d*(rr*p)[:,None]+np.c_[0*th,0*th,p*(.24*(1-rr**2)-.14*rr**2+.13*lump-.10*q.random(nn))]); Ax.append(unit(d*(rr*.9)[:,None]+[0,0,.75]+q.normal(0,.28,(nn,3)))); j=q.permutation(nn)[:max(6,nn//6)]; aims.append(Pn[-1][j]-[0,0,p*.10])
    Pn,Ax,aims=np.concatenate(Pn),np.concatenate(Ax),np.concatenate(aims); tr=at(np.linspace(first*.86,1,26)); B,pa=grow(tr,aims,H*.030,H*.24,H*.030,.04,70,seed); bv,bf,br,_=limbs(B,pa,.0105,2.2,5); bv,bf=bv[25*10:],bf[25*5:]-250; ba=np.tile(np.arange(5)*1.2566,2*(len(B)-26)); rb=np.repeat(br[26:],10)
    V=np.concatenate([V,bv]); F=np.concatenate([F,bf+len(at_['h'])]); at_=dict(h=np.r_[at_['h'],np.full(len(bv),.9)],u=np.r_[at_['u'],ba*rb],w=np.r_[at_['w'],np.linalg.norm(bv,axis=1)])
    N=len(Pn); al=rad(q.uniform(8,82,(N,m))); g=q.uniform(0,6.2832,(N,m)); e1=unit(np.cross(Ax,[.3,.2,.1])); e2=np.cross(Ax,e1); D=Ax[:,None]*np.cos(al)[...,None]+(e1[:,None]*np.cos(g)[...,None]+e2[:,None]*np.sin(g)[...,None])*np.sin(al)[...,None]; b=Pn[:,None]+Ax[:,None]*(q.random((N,m))*nl*.45)[...,None]; l=nl*q.uniform(.7,1.1,(N,m))[...,None]; W=unit(np.cross(D,q.normal(size=(N,m,3))))*nw; NV=np.stack([b-W,b+W,b+D*l-[0,0,nl*.06]],2).reshape(-1,3); K=NV.reshape(-1,3,3)[::5]; c=(K[:,0]+K[:,1])/2; w=(K[:,1]-K[:,0])*2.1; K=np.stack([c-w,c+w,c+(K[:,2]-c)*1.2],1).reshape(-1,3)
    return (V,F,at_),(NV,np.arange(len(NV)).reshape(-1,3),dict(h=np.tile([0.,.0,1.],N*m),b=np.repeat(np.clip(q.random(N)*.6+.2,0,1),m*3)+np.repeat(q.normal(0,.12,N*m),3))),(K,np.arange(len(K)).reshape(-1,3),dict(h=np.full(len(K),.4),b=np.full(len(K),.5)))      # the last: a fifth of the needles, five times as big, for shadows and scattered light
def fern(seed,n=8,L=.58,pairs=17):
    """a rosette of arching fronds, each with two rows of narrow leaflets: V,F,attrs"""
    q=rng('fern',seed); a=np.arange(n)*2.4+q.uniform(-.3,.3,n); l=L*q.uniform(.6,1.15,n); s=np.linspace(.13,.985,pairs); t0=rad(q.uniform(8,34,n)); t1=t0+rad(q.uniform(50,98,n)); V=[]; U=np.array([0,0,1.])
    for i in range(n):
        m=np.linspace(0,1,24); th=t0[i]+(t1[i]-t0[i])*m**1.4; R,Z=[np.concatenate([[0],np.cumsum(f(th[1:]))])*l[i]/23 for f in(np.sin,np.cos)]; d,o=np.r_[dirv(a[i]),0],np.r_[dirv(a[i]+np.pi/2),0]; at=lambda e:d*np.interp(e,m,R)[:,None]+U*np.interp(e,m,Z)[:,None]; C=at(s); T=np.interp(s,m,th); D=d*np.sin(T)[:,None]+U*np.cos(T)[:,None]; w=(l[i]*.235*np.sin(np.pi*s**.62)**.8+.006)[:,None]; h=l[i]/pairs*.40
        for g in (1,-1): u=unit(o*g+D*.38-U*.20+q.normal(0,.05,(pairs,3))); V.append(np.stack([C,C+u*w*.38-D*h,C+u*w-U*w*.10,C+u*w*.42+D*h],1))
        e=np.linspace(0,1,pairs+1); K=at(e); V.append(np.stack([K[:-1]-o*.0024,K[:-1]+o*.0024,K[1:]+o*.0018,K[1:]-o*.0018],1))
    V=np.concatenate(V); k=len(V); return V.reshape(-1,3),np.arange(k*4).reshape(-1,4),dict(h=np.tile(np.repeat(.30+.62*s,4),3*n),b=np.repeat(np.clip(np.repeat(q.random(n),3*pairs)*.7+q.random(k)*.3,0,1),4))
def shrub(seed,H=1.1,wide=.85,bloom=.55,n=250,leaves=12,size=.040):
    """royal azalea: a low lumpy bush. -> wood (V,F), green leaves and pale blossoms (V,F,attrs)"""
    q=rng('shrub',seed); d=unit(q.normal(size=(n,3))+[0,0,.35]); d[:,2]=np.abs(d[:,2]); k=1+.32*land.grad2(d[:,0]*1.7+seed*3.1,d[:,1]*1.7+d[:,2],seed)*1.5; aims=d*(q.random(n)**.28*k)[:,None]*[wide,wide*.9,H*.86]+[0,0,H*.13]; z=np.linspace(0,1,5); B,pa=grow(np.stack([.05*np.sin(z*3+seed),.04*z,z*H*.20],1),aims,H*.06,H*.9,H*.07,.05,60,seed); V,F,r,e=limbs(B,pa,.006,2.1,5); e=np.where(r<np.quantile(r,.8))[0]; W=(V,F); V,F,a=foliage(B[e],q,leaves,H*.085,size); k=np.repeat(q.random(len(e))*.6+.2,leaves)*.5+q.random(len(F))*.5<bloom*.5+.25*(bloom>0); return W,(V,F[~k],a),(V,F[k],a)
def carpet():
    """the ground of a pine wood: brown needles, a little moss"""
    C,H=litter_tile(); N=Net('carpet'); U=N.coord((1/3.6,)*3); c=N.node('TexImage',{'Vector':U},image=tile('litter',C)); h=N.node('TexImage',{'Vector':U},image=tile('litterh',H,True)); a=N.noise(N.coord((.55,)*3),1.,3.,.62); c=N.mixc(N.step(a,.38,.62,.55,0.),c,N.mixc(.5,c,lin('#2c170c'))); m=N.step(N.math('MULTIPLY_ADD',h,-.10,a),.55,.62,0,.85); c=N.mixc(m,c,N.mixc(h,lin('#27330f'),lin('#5d7426'))); N.set(Base_Color=c,Roughness=.95,Specular_IOR_Level=.08); N.bump(h,.9,.022); return N.m
def crowns(name,M,material,P,v,parent,tone,A):
    """needles in two versions: the fine ones for the camera alone, the coarse ones for shadows and scattered light (a third faster)"""
    for i in (1,2):
        h=Herd(name if i==1 else 'coarse'+name,[m[i] for m in M],material,P,v,parent,False,tone=tone).set(A); [setattr(h.o,'visible_'+k,(k=='camera')==(i==1)) for k in ('camera','diffuse','glossy','transmission','volume_scatter','shadow')]
def rock(seed,k=26):
    """a boulder: V,F"""
    a,b=np.meshgrid(np.linspace(0,2*np.pi,2*k+1)[:-1],np.linspace(.02,np.pi-.02,k)); D=np.stack([np.sin(b)*np.cos(a),np.sin(b)*np.sin(a),np.cos(b)],-1).reshape(-1,3); q=rng('rock',seed); r=np.ones(len(D))
    for _ in range(11): n=unit(q.normal(size=3)); r=np.minimum(r,q.uniform(.62,.95)/np.maximum(D@n,.05))      # flat breaks
    r=r+.05*land.fbm(D[:,0]*2.2+seed,D[:,1]*2.2+D[:,2]*1.7,4,seed); V=D*r[:,None]*[1.25,1.,.72]; I=np.arange(k-1)[:,None]*2*k; J=np.arange(2*k)[None]; return V,np.stack([I+J,I+(J+1)%(2*k),I+2*k+(J+1)%(2*k),I+2*k+J],-1).reshape(-1,4)
def lit(sh,P):
    """does the sun reach the places P? (with the shadow picture of kit.sundepth)"""
    q=P-np.array(sh['o']); n=sh['d'].shape[0]; a=(q@np.array(sh['r']))/sh['half']*.5+.5; b=.5-(q@np.array(sh['u']))/sh['half']*.5; z=q@np.array(sh['f']); i,j=[np.clip((v*n).astype(int),0,n-1) for v in(a,b)]; return np.where((a<0)|(a>=1)|(b<0)|(b>=1),1.,sh['d'][j,i]>z-.05)
class pines(Land):
    """a steep slope of old red pines above a deep valley, first sun through the crowns. The boat stays level and climbs with the slope"""
    t0=14.; sun=(48,23); suncol='#ffd6a0'; sunk=9.; half=4; shadow=34.; rise=.14
    air=dict(z0=4.,soft=7.,dens=.0140,big=4.,bigs=30.,mid=.75,mids=9.,haze=.0,near=26.,far_=46.,sunc=(9.,6.4,3.2),zen=(.12,.20,.26),hor=(.19,.27,.32),gnd=(.09,.14,.17),drift=(.35,.1,.02),g=.66,steps=90)
    deep=dict(z0=-66.,soft=6.,dens=.011,big=9.,bigs=300.,mid=1.,mids=85.,haze=.00017,hz=260.,near=100.,far_=2600.,sunc=(.48,.42,.29),zen=(.10,.28,.58),hor=(.18,.38,.62),gnd=(.15,.33,.49),drift=(1.2,.3,.05),g=.70,steps=90); grade=dict(exposure=.45,sat=1.07,bloom=.16)
    def sky(s,D):
        d=np.array(s.dir); f=np.array([.4719,.8817,0]); c=np.clip((D*d).sum(-1),0,1)[...,None]; z=np.clip(D[...,2:],0,1); up=1-np.exp(-z*6.); b=(1-up)*np.array([.50,.66,.80])+up*np.array([.13,.30,.66]); b=b+(c**5*.40+c**30*.8+c**260*2.)*np.array([1.12,.86,.52]); b=b+np.clip(-(D*f).sum(-1),0,1)[...,None]**1.5*np.array([.80,.74,.62]); return np.where(D[...,2:]<0,np.array([.16,.13,.09]),b)
    def edge(s,x): return 4.3+1.12*np.log1p(np.exp((x-3.6)*1.1))/1.1+1.3*n1(x*.31,45)*smooth(2,7,x)
    def ground(s,x,y,fine=True):
        """height of the slope: a plain climb along the way of the boat, steeper behind on the right, falling into the valley beyond the edge"""
        z=s.rise*x+np.where(y<-1.1,.20*(y+1.1),0); r=x*.5+y*.30-5.2; z=z+.34*np.log1p(np.exp(np.clip(r*.9,-30,30)))/.9; f=np.maximum(0,y-s.edge(x)); z=z-.95*(f-1.2*(1-np.exp(-f/1.2)))
        if fine: a=np.clip((np.abs(y)-1.)/2.,0,1)*.85+.15; z=z+a*(.22*land.fbm(x*.42,y*.42,3,41)+.07*land.fbm(x*1.9,y*1.9,3,42))+.75*smooth(3.,8.,y)*land.fbm(x*.17+3,y*.17,4,44)
        return z
    def cradle(s,xw,y,z):
        """the hull presses a furrow into the needles: z (space of the boat) -> z"""
        w=smooth(1.75,.80,np.abs(y))*smooth(3.55,2.95,xw)*smooth(-4.8,-2.9,xw); bow=.13*np.exp(-((xw-3.22)/.24)**2-(y/.62)**2)+.085*np.exp(-((np.abs(y)-1.02)/.20)**2)*smooth(3.1,1.9,xw)*smooth(-5.5,-2.7,xw); back=smooth(-2.5,-3.5,xw); return z*(1-w)+w*(-.015+.032*xw)+bow+back*(.055*np.exp(-((np.abs(y)-.86)/.17)**2)-.13*np.exp(-(np.abs(y)/.56)**4))
    def build(s):
        c=bpy.context.scene.cycles; c.max_bounces=3; c.use_fast_gi=True; c.fast_gi_method='REPLACE'; c.ao_bounces_render=1; s.g=joint(None,name='land'); q=rng('pines'); G=s.ground
        # ---- ground: a fine net where the hull passes, coarse elsewhere
        ax=lambda lo,a,b,hi,d,n:np.concatenate([a-(a-lo)*np.linspace(1,0,n,endpoint=False)**1.8,np.arange(a,b,d),b+(hi-b)*np.linspace(0,1,n)**1.8]); x=ax(-24,-8.4,7.6,62,.085,46); y=ax(-15,-2.1,2.1,52,.075,64); X,Y=np.meshgrid(x,y); s.gx,s.gy=X.ravel(),Y.ravel(); s.gz=G(s.gx,s.gy); I=np.arange(X.size).reshape(X.shape); F=np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4); s.near=np.where((np.abs(s.gy)<2.3)&(s.gx>-9)&(s.gx<8.2))[0]
        s.soil=mesh('soil',np.stack([s.gx,s.gy,s.gz],1),F,carpet(),s.g)
        # ---- trees: (place across the picture, distance, height, model) at the middle of the shot
        s.bark=barkmat(); s.need=leafmat('#1c3826','#4a6a32','#9cb03c',.45,.5,.3,.3,'@tone'); M=[pine(i+1,H,r) for i,(H,r) in enumerate(((11.5,.19),(12.5,.21),(10.5,.17),(12.,.20),(11.,.18),(13.,.22),(9.5,.15),(12.,.19)))]; c=A.camera(CAM['eye'],CAM['to'],CAM['fov'],16,9); fw,rt=np.array(c['fwd']),np.array(c['right']); T=[]
        for px,d,k,v in ((.655,25,1.,0),(.735,31,1.05,1),(.80,23.5,.95,3),(.875,28,1.1,5),(.945,24.5,1.,4),(.70,41,1.,2),(.775,45,1.1,7),(.845,40,.95,6),(.915,47,1.,0),(.985,39,1.05,1),(.755,58,1.1,3),(.88,60,1.,5),(1.06,30,1.,2),(1.12,42,1.05,7),(1.2,36,1.,4),(1.02,55,1.,6),(.055,22.5,1.,2),(.125,30,1.05,5),(-.05,34,1.,7),(1.3,48,1.,1),(1.16,60,1.,3),(1.4,40,1.,0),(.632,52,1.,4),(.668,63,1.1,6),(.692,72,1.05,1),(.726,68,1.1,2),(.748,80,1.1,7),(.80,66,1.1,0),(.835,74,1.1,4),(.93,64,1.1,6)): p=E+d*(fw+(2*px-1)*c['tx']*rt); T.append((p[0],p[1],k,v))
        for _ in range(46):      # below the edge: their crowns stand in the mist beside and behind the boat
            px,d=q.uniform(-.25,1.0),q.uniform(33,95); p=E+d*(fw+(2*px-1)*c['tx']*rt)
            if p[1]>s.edge(p[0])+3 and (abs(px-.40)>.11 or d>62) and all(math.hypot(p[0]-a,p[1]-b)>3.2 for a,b,_,_ in T): T.append((p[0],p[1],q.uniform(.85,1.2),q.integers(0,8)))
        T=np.array(T); z=G(T[:,0],T[:,1],False); z=np.where(T[:,1]>s.edge(T[:,0])+3,np.maximum(z,-7.5-.10*(T[:,1]-6)),z); P=np.c_[T[:,:2],z-.34]; n=len(P); K=axes(q.uniform(0,6.2832,n),T[:,2],q.normal(0,.035,(n,2))); v=T[:,3].astype(int); s.trees=P
        Herd('trunks',[m[0] for m in M],s.bark,P,v,s.g,False,True).set(K); crowns('needles',M,s.need,P,v,s.g,q.normal(0,.07,n),K)
        # ---- what grows on the ground
        def spread(n,lo,hi,near=10.): x,y=q.uniform(-16,62,n),q.uniform(-11,52,n); ok=s.seen(x,y,near,1.)&(y<s.edge(x)+9.)&(np.hypot(x-E[0],y-E[1])>lo)&(np.hypot(x-E[0],y-E[1])<hi); return x[ok],y[ok]
        fm=leafmat('#24491f','#5d8a2c','#a9cf3c',.5,.62,.12,.3); fd=leafmat('#24491f','#5d8a2c','#a9cf3c',.5,.9,.0,.3); gm=leafmat('#5a5a2a','#98a04a','#c2c25a',.45,.5,.2,.35); lm=leafmat('#5d3216','#a86a35','#c98a48',.25,.7,.15,.35); fe=[fern(i) for i in range(6)]; ff=[fern(20+i,7,.60,8) for i in range(5)]; gr=[tuft(120+i,26,.34,.0030,4,(4,38),(20,85),.05) for i in range(5)]; li=[tuft(140+i,10,.19,.0034,2,(60,84),(0,16),.10) for i in range(5)]; s.move=[]
        for nm,mo,ma,n,lo,hi,size,thr in (('fern',fe,fm,25000,9,90,(.7,1.25),-.02),('sedge',gr,gm,34000,9,44,(.5,1.1),-.12),('litter',li,lm,94000,9,33,(.6,1.3),-9)):
            x,y=spread(n,lo,hi); d=land.fbm(x*.30,y*.30,3,{'fern':51,'sedge':52,'litter':53}[nm])+(.42*np.exp(-((y-.6)/2.1)**2)-.20*smooth(-3.6,-5.5,y))*(nm=='fern'); ok=(d>thr)&(q.random(len(x))<np.clip((d-thr)*5+.25,0,1)); x,y=x[ok],y[ok]; k=q.uniform(*size,len(x)); a=q.uniform(0,6.2832,len(x)); tone=q.normal(0,.09,len(x)); near=(np.abs(y)<2.4)&(x<8.6); k=k*(1-.34*smooth(-3.,-2.,y)*smooth(-.7,-1.1,y)) if nm=='fern' else k      # low in front of the hull
            r=np.hypot(x-E[0],y-E[1]); g=(r>27)&~near&(nm=='fern'); sow(nm+'_far',ff,fd,np.c_[x,y,G(x,y)-.01][g],axes(a[g],k[g]),s.g,tone=tone[g]) if g.any() else 0; j=~near&~g; sow(nm,mo,ma,np.c_[x,y,G(x,y)-.01][j],axes(a[j],k[j]),s.g,tone=tone[j]); j=near; P=np.c_[x,y,G(x,y)-.01][j]; s.move.append((P,a[j],k[j],{'fern':.42,'sedge':.3,'litter':.1}[nm],q.uniform(0,6.28,j.sum()),Herd(nm+'_near',mo,ma,P,None,s.g,tone=tone[j])))
        R=[rock(i) for i in range(6)]; x,y=spread(120,11,48); ok=(np.abs(y)>2.4); x,y=x[ok],y[ok]; k=.16+.62*q.random(len(x))**2.2; k=np.where(y<-2.4,np.minimum(k,.34),k); st=earthmat('#6d6a60','#5a6e2c','#3a3a36',1.7,.10)
        for i in range(len(x)): V,F=R[i%6]; mesh('rock',V,F,st,s.g,True,loc=(x[i],y[i],G(x[i],y[i])+k[i]*.12),rot=(q.uniform(-14,14),q.uniform(-14,14),q.uniform(0,360)),scale=k[i])
        # ---- the broken edge: azaleas in bloom, green bushes, young pines (place across the picture, metres before the edge, size)
        def brow(px,back=0.):
            d=np.linspace(13,75,500); X,Y=[E[i]+d*(fw[i]+(2*px-1)*c['tx']*rt[i]) for i in(0,1)]; j=np.argmax((G(X,Y)-E[2])/d); j=np.argmin(np.abs(d-(d[j]-back))); return X[j],Y[j]
        B=[shrub(i,1.2+.25*(i%3),.8+.2*(i%2),(.72,.0,.55,.0)[i%4]) for i in range(6)]; gl=leafmat('#24451c','#5c8430','#a4c23e',.5,.5,.3,.35,'@tone'); pk=leafmat('#a34a6c','#dd86a6','#ffb0c6',.62,.6,.15,.3,'@tone'); wd=flat('#3d2c22',.9,.1); L_=[]
        for px,back,k,v in ((.575,.4,.55,1),(.602,.3,.8,0),(.622,1.6,.6,3),(.648,.2,.95,1),(.672,2.5,.75,2),(.690,.4,1.05,3),(.712,.2,.9,0),(.728,3.4,.8,4),(.752,.5,1.1,1),(.768,2.2,.9,2),(.792,1.,1.2,3),(.835,14.,.85,0),(.862,7.,1.,5),(.900,12.,.8,2),(.93,18.,.85,3),(.955,9.,1.,0),(.985,15.,.9,1),(1.03,17.,.9,2),(1.08,12.,1.,0),(1.15,15.,1.,3),(.028,.8,.8,3),(.105,.4,.6,0),(-.03,1.2,.9,2),(.19,.2,.45,1)): X,Y=brow(px,back); L_.append((X,Y,k,v))
        L_=np.array(L_); P=np.c_[L_[:,:2],G(L_[:,0],L_[:,1])-.06]; v=L_[:,3].astype(int); K=axes(q.uniform(0,6.28,len(P)),L_[:,2]); tn=q.normal(0,.08,len(P)); Herd('bush',[(*b[0],{}) for b in B],wd,P,v,s.g,False).set(K); Herd('bushleaf',[b[1] for b in B],gl,P,v,s.g,False,tone=tn).set(K); Herd('blossom',[b[2] if len(b[2][1]) else (b[2][0],b[1][1][:1],b[2][2]) for b in B],pk,P,v,s.g,False,tone=tn).set(K)
        Y_=[pine(60+i,2.6+.7*i,.045+.01*i,9,.10,1.,95,12,.17,.0060) for i in range(3)]; L_=[(*brow(px,back),k,v) for px,back,k,v in ((.635,.8,.8,0),(.700,1.2,1.,1),(.740,.6,.9,2),(.815,5.,1.,1),(.985,5.,.9,2),(1.1,6.,1.,1))]; L_=np.array(L_); P=np.c_[L_[:,:2],G(L_[:,0],L_[:,1])-.05]; v=L_[:,3].astype(int); K=axes(q.uniform(0,6.28,len(P)),L_[:,2],q.normal(0,.06,(len(P),2))); Herd('sapling',[m[0] for m in Y_],s.bark,P,v,s.g,False,True).set(K); crowns('saplingneedles',Y_,s.need,P,v,s.g,q.normal(.06,.05,len(P)),K)
        for i in range(12): X,Y=[(q.uniform(-6,16),q.uniform(-9,-3.2)),(q.uniform(4,18),q.uniform(3,9))][i%2]; a=q.uniform(0,6.28); u=np.linspace(-.5,.5,7)*q.uniform(.9,2.4); xx,yy=X+np.cos(a)*u+.05*np.sin(u*3+i),Y+np.sin(a)*u+.05*np.cos(u*4+i); tube('stick',np.stack([xx,yy,G(xx,yy)+.015],1),np.linspace(.022,.008,7)*q.uniform(.7,1.4),wd,s.g,seg=6)
        s.fill(.85,6.)
        # ---- the valley far below: the terraces of the paddy, tiny, and the mountains we have seen before, now lower
        s.far=joint(s.g,(0,0,-62),name='far'); N=Net('steps'); X,Y,Z=[N.node('SeparateXYZ',{0:N.node('TexCoord',out=3)},out=i) for i in range(3)]; z=N.math('DIVIDE',Z,3.1); f=N.math('FRACT',z); i=N.math('FLOOR',z); w=N.node('TexWhiteNoise',{'Vector':N.node('CombineXYZ',{0:N.math('MULTIPLY',i,1.31),1:N.math('FLOOR',N.math('ADD',N.math('DIVIDE',Y,88.),N.math('MULTIPLY',i,.377))),2:0.})}); top=N.math('ADD',Z,N.math('MULTIPLY',N.noise(N.coord((.022,.022,.022)),1.,3.),14.)); wet=N.math('MULTIPLY',N.math('MULTIPLY',N.step(w,.46,.461),N.step(f,.68,.58)),N.step(top,42.,37.))
        g=N.mixc(w,lin('#6fa033'),lin('#b3cf57')); g=N.mixc(N.step(f,.58,.70),g,lin('#1f3320')); g=N.mixc(N.step(top,37.,44.),g,lin('#22382a')); g=N.mixc(1.,g,(1.75,1.62,1.36,1),'MULTIPLY'); shine(N,N.mixc(wet,g,N.mixc(1.,N.mixc(N.step(Y,160.,-260.),(.26,.34,.40,1),(.98,.86,.62,1)),N.mixc(N.step(N.math('MULTIPLY_ADD',N.noise(N.coord((.03,.03,.0)),1.,3.,.6),.5,f),.45,.90),(1,1,1,1),(.42,.50,.42,1)),'MULTIPLY')))
        a0=lambda b:560+88*np.sin(b/50+.9)+40*np.sin(b/21+2)+110*land.fbm(b/170,b*0+3.3,2,61); fold=lambda a,b:(36+9*np.sin(b/140+1)+7*np.sin(b/61))*np.clip((a-a0(b)*(1+.10*np.clip((a-600)/500,0,1)))/400,0,1)**.9*(1-.9*smooth(900,1180,a))+2.6*land.fbm(a/60,b/60,3,62)*np.clip((a-a0(b))/60,0,1); mesh('terraces',*land.field(fold,380,1240,-560,560,320,420),N.m,s.far,loc=(E[0],E[1],0),rot=(0,0,63))
        air_=shine(Net('faraway')); hills=[(330,1200,560,52,22,.0),(760,1290,620,66,24,.0),(-20,1330,520,50,23,.0)]; ranges(hills,air_,s.far,s.day('#25402f',.5,.05)); mesh('floor',[(-900,150,0),(1800,150,0),(1800,1600,0),(-900,1600,0)],[(0,1,2,3)],shine(Net('floor'),(.10,.20,.08,1)),s.far)
        ranges(((70,1100,420,130,1,0),(330,1500,640,190,2,.1),(-160,1700,620,150,3,0),(480,1900,820,250,4,.1),(980,1900,900,300,6,.2),(1500,2300,900,330,7,.2)),air_,s.far,s.day('#2c4c54',.5,.04))
        # ---- close trunks (drawn by front), pollen, dust
        s.posts=((8.2,-.36,.10,2,.035),(6.0,1.47,.13,3,.03),(3.7,.52,.088,1,-.05)); m=9000; s.pol=np.c_[q.uniform(-14,30,m),q.uniform(-11,26,m),q.uniform(-2.5,9,m)]; s.pq=q.uniform(0,6.2832,(m,4)); s.pk=q.random(m)
        print('trees',n,'ferns, sedge, litter',[len(k[0]) for k in s.move],flush=True)
    def act(s,t):
        o=s.off(t); s.g.location=(-o,0,-s.rise*o); s.key.data.energy=6.5+2.4*float(n1(t*.8,7)); i=s.near; z=s.gz.copy(); z[i]=s.cradle(s.gx[i]-o,s.gy[i],s.gz[i]-s.rise*o)+s.rise*o; move(s.soil,np.stack([s.gx,s.gy,z],1)); d=s.B.dip
        for P,a,k,h,f,H in s.move:
            X,Y=P[:,0]-o,P[:,1]; L,F=parting(X,Y,(d.x-.35,d.y,.30),h,.05,.20); L=L*(1. if h>.2 else .3); L=L+np.stack([.03+.05*np.sin(2.1*t+f+P[:,0]*.7),.04*np.cos(1.8*t+f)],1)*(h>.2); H.M[:,3,2]=s.cradle(X,Y,P[:,2]-s.rise*o)+s.rise*o; xc=np.clip(X,-2.5,2.72); w=halfwidth(xc); hid=smooth(w*1.06,w*.90,np.abs(Y))*smooth(2.90,2.70,X)*smooth(-2.66,-2.45,X); side=smooth(w+.50,w+.12,np.abs(Y))*smooth(3.0,2.5,X)*smooth(-3.1,-2.6,X); H.set(axes(a,k*(1-.93*hid)*(1-.42*side),L,F if h>.2 else 1.))
    def over(s,p,sh,t):
        """valley mist, forest mist with shafts of light, pollen, dust, close trunks"""
        z=p['z']; cam,q,x=s.open(p,t); L,T=half_air(cam,{**A.MIST,**s.deep,**q},np.where(z<60,.01,z).astype(np.float32)); x=x*T[...,None]+L
        x=s.fog(x,z,cam,t,(960,1130),-27,15.,.94); x=s.fog(x,z,cam,t,(330,480),-49,9.,.55); L,T=half_air(cam,{**A.MIST,**s.air,**q},z,sh); x=x*T[...,None]+L; return calm(s.front(s.specks(x,z,sh,cam,t),t,cam))
    def project(s,P,cam): d=P-E; z=d@np.array(cam['fwd']); return ((d@np.array(cam['right'])/np.maximum(z,1e-3)/cam['tx']*.5+.5)*s.W,(.5-d@np.array(cam['up'])/np.maximum(z,1e-3)/cam['ty']*.5)*s.H,z)
    def born(s,t,n,life,key):
        """age of n grains that are born again and again, and six chances for each life"""
        i=np.arange(n); c=np.floor(t/life+(i*.618034)%1); f=lambda j:np.abs(np.modf(np.sin(i*12.9898+c*78.233+j*37.719+key*9.17)*43758.5453)[0]); return (t/life+(i*.618034)%1-c)*life,np.stack([f(j) for j in range(6)],1)
    def specks(s,x,z,sh,cam,t):
        """pollen that lights up where the sun gets through, needles and dust from the bow"""
        o=s.off(t); q=s.pq; P=s.pol+np.array([-o+.10*(t-s.t0),.03*(t-s.t0),-s.rise*o])+np.stack([.16*np.sin(.9*t+q[:,0]),.12*np.sin(.7*t+q[:,1]),.10*np.sin(1.1*t+q[:,2])],1); X,Y,D=s.project(P,cam); k=(D>5)&(X>-9)&(X<s.W+9)&(Y>-9)&(Y<s.H+9); k[k]&=lit(sh,P[k])>0
        for i in np.where(k)[0]:
            xi,yi=int(X[i]),int(Y[i])
            if not(0<=xi<s.W and 0<=yi<s.H) or z[yi,xi]<D[i]: continue
            r=s.W/1920*(.50+11./D[i]*(.4+.8*s.pk[i]**2)+9*abs(1/D[i]-1/19.3)); R=int(r*2.6)+1; y0,y1,x0,x1=max(0,yi-R),min(s.H,yi+R+1),max(0,xi-R),min(s.W,xi+R+1); yy,xx=np.mgrid[y0:y1,x0:x1]; g=np.exp(-((xx+.5-X[i])**2+(yy+.5-Y[i])**2)/(r*r)); x[y0:y1,x0:x1]+=(g*(.55+.5*np.sin(3*t+q[i,3]))*(.16+.50*s.pk[i]))[...,None].astype(np.float32)*np.float32([1.3,.95,.42])
        n=90; age,r=s.born(t,n,1.5,1); side=np.where(r[:,0]<.62,-1.,1.); p0=np.c_[2.95-2.2*r[:,1]**2,side*(.30+.42*np.sqrt(r[:,1])),.20+0*age]; P=p0+np.c_[-SPEED*age*.8+.25*age*(r[:,2]-.3),side*(.35+.4*r[:,3])*age**.8,.42*age**.7*(.5+r[:,4])-.10*age**2-s.rise*SPEED*age*.8]; X,Y,D=s.project(P,cam); L=lit(sh,P)
        for i in range(n):
            R=s.W/(2*cam['tx']*D[i])*(.07+.20*age[i]); al=.085*np.exp(-age[i]*1.6)*min(1,age[i]*8)*(.4+r[i,5]); h=int(R*2.2)+1; xi,yi=int(X[i]),int(Y[i]); y0,y1,x0,x1=max(0,yi-h),min(s.H,yi+h),max(0,xi-h),min(s.W,xi+h)
            if y1<=y0 or x1<=x0: continue
            yy,xx=np.mgrid[y0:y1,x0:x1]; g=(al*np.exp(-((xx-X[i])**2+(yy-Y[i])**2)/(R*R)))[...,None].astype(np.float32); g=g*(z[y0:y1,x0:x1]>D[i]-.5)[...,None]; x[y0:y1,x0:x1]=x[y0:y1,x0:x1]*(1-g)+g*np.float32([.60,.43,.27])*(.42+1.1*L[i])
        n=20; age,r=s.born(t,n,.8,2); side=np.where(r[:,0]<.7,-1.,1.); P=np.c_[3.02-1.1*r[:,1]**2-SPEED*age+.7*age*(r[:,2]-.2),side*(.34+.3*r[:,1])+side*(.3+.8*r[:,3])*age,.26+(1.0+1.1*r[:,4])*age-3.6*age**2]; a=r[:,5]*6.28+age*(9*r[:,1]-4); X,Y,D=s.project(P,cam); k=s.W/(2*cam['tx'])/D; lay=np.zeros((s.H,s.W),np.float32)
        for i in range(n):
            if P[i,2]>.12: h=.045*k[i]*np.array([math.cos(a[i]),math.sin(a[i])*.8]); cv2.line(lay,(int((X[i]-h[0])*16),int((Y[i]-h[1])*16)),(int((X[i]+h[0])*16),int((Y[i]+h[1])*16)),float(np.clip(1.15-age[i]*1.4,0,.9)),max(1,round(s.W/1000)),cv2.LINE_AA,4)
        return x*(1-lay[...,None]*.85)+lay[...,None]*.85*np.float32([.17,.085,.035])
    def front(s,x,t,cam):
        """trunks between us and the boat: dark, soft, with a thin rim of sun. (distance, place across the picture at t0, radius, seed, lean)"""
        for d,px,r,sd,ln in s.posts:
            v=SPEED*abs(np.array(cam['right'])[0])/(2*cam['tx']*d); d2=d-SPEED*(t-s.t0)*np.array(cam['fwd'])[0]; c=(px-.5)*d/d2+.5-v*(t-s.t0)*d/d2; k=s.W/(2*cam['tx']*d2); w=r*k
            if c*s.W<-w*1.6-40 or c*s.W>s.W*1.0+w*1.6+40: continue
            H,W=s.H,s.W; yy=(np.arange(H)+.5)/H; h=2.45-(yy-.374)*2*cam['ty']*d2+s.rise*SPEED*(t-s.t0); cx=c*W+k*(ln*(h-2.)+.05*np.sin(h*1.7+sd*2)+.02*np.sin(h*4.1+sd)); half=w*(1.06-.05*(h-1.2)+.05*n1(h*2.3,sd)+.03*n1(h*7.,sd+5)); x0,x1=int(max(0,cx.min()-w*1.3-50)),int(min(W,cx.max()+w*1.3+50))
            if x1<=x0: continue
            xx=np.arange(x0,x1)+.5; u=(xx[None]-cx[:,None])/half[:,None]; a=np.clip((1-np.abs(u))*half[:,None]+.5,0,1); ph=np.arcsin(np.clip(u,-1,1)); low,_,hi=bark_tiles(); M=((ph*r/.002+sd*211)%640).astype(np.float32),((h[:,None]/.002+0*u+sd*377)%1280).astype(np.float32); low,hi=[cv2.remap(np.float32(q),*M,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP) for q in(low,hi[...,0])]; rim=smooth(.84,1.,u+.10*(hi-.5))*(.60+.40*n1(h*1.3+sd,9))[:,None]*(.25+.9*hi); col=low*(.052+.050*np.maximum(0,u)[...,None]+.16*(np.maximum(0,-u-.35)**2)[...,None]*np.float32([.72,.95,1.25]))+rim[...,None]*np.float32([1.25,.56,.21]); a=a.astype(np.float32); C=np.concatenate([col.astype(np.float32)*a[...,None],a[...,None]],-1)
            f=W/1920*1.8*(19.3/d2-1); C=cv2.GaussianBlur(C,(0,0),max(.5,f)); m=max(1,int(SPEED*.88/FPS*.5*k)); C=cv2.blur(C,(m,1)) if m>1 else C; x[:,x0:x1]=x[:,x0:x1]*(1-C[...,3:])+C[...,:3]
        return x
def shot(w,out,scale=.5,ts=(0.,),half=None):
    import resource; cpu=lambda:sum(resource.getrusage(resource.RUSAGE_SELF)[:2]); c0=cpu(); X=globals()[w](scale,half); print(w,'built, cpu',round(cpu()-c0,1),flush=True); P=[]
    for t in ts: t0=time.time(); c0=cpu(); P.append(X.frame(t)); print(t,round(time.time()-t0,1),'s, cpu/4',round((cpu()-c0)/4,1),flush=True)
    cv2.imwrite(out,np.vstack(P)); return X
if __name__=='__main__': a=sys.argv; shot(a[1],a[2],float(a[3]) if len(a)>3 else .5,[float(q) for q in a[4:]] or [10.])
