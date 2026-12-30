"""kit.py - the workshop of the boat film. Everything is made by code: shapes, chisel marks, paint, lamps.
Blender (as a Python module) is only the camera and the light: no model files, no pictures, no image generator.
Metres in real size, z up. A figure looks toward -Y, its left hand is on +X."""
import os,sys,math,zlib,time,fcntl,contextlib
import numpy as np,cv2,bpy
from mathutils import Vector,Matrix,Euler,Quaternion
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); REPO=os.path.dirname(ROOT); BUILD=ROOT+'/build'; os.makedirs(BUILD,exist_ok=True)
if REPO not in sys.path: sys.path.append(REPO)
from petforge import sdf,meshing
FPS=24
_M={}
# ================= start and settings =================
def scene(W=1920,H=1080,half=8,bounces=4,threads=0,clear=False,scale=1.):
    """an empty stage with the renderer set up. half: rays per pixel in each of the two half pictures; clear: nothing = transparent; scale .5 = small test picture"""
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene
    import addon_utils; addon_utils.enable('cycles'); s.render.engine='CYCLES'; c=s.cycles; c.device='CPU'; c.samples=half; c.use_adaptive_sampling=False; c.use_denoising=False
    c.max_bounces=bounces; c.diffuse_bounces=min(3,bounces); c.glossy_bounces=min(3,bounces); c.transmission_bounces=4; c.volume_bounces=0; c.transparent_max_bounces=12; c.caustics_reflective=c.caustics_refractive=False; c.sample_clamp_indirect=4.; c.sample_clamp_direct=0.; c.blur_glossy=1.
    s.cycles_curves.shape='RIBBONS'; s.cycles_curves.subdivisions=2; r=s.render; r.resolution_x,r.resolution_y=int(W*scale),int(H*scale); r.fps=FPS; r.use_persistent_data=True; r.threads_mode='FIXED' if threads else 'AUTO'
    if threads: r.threads=threads
    r.film_transparent=clear; r.use_motion_blur=False; v=s.view_layers[0]; v.use_pass_combined=True; v.use_pass_z=True; v.cycles.denoising_store_passes=True; i=r.image_settings
    if hasattr(i,'media_type'): i.media_type='MULTI_LAYER_IMAGE'
    i.file_format='OPEN_EXR_MULTILAYER'; i.color_depth='16'; i.exr_codec='ZIPS'
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; world((.05,.06,.08),1.); _M.clear(); return s
def world(col,k):
    b=bpy.context.scene.world.node_tree.nodes['Background']; b.inputs[0].default_value=(*lin(col),1); b.inputs[1].default_value=k
def sky(im,k=1.,rot=0.):
    """light from all around: im = float picture (h, 2h, 3), linear, equirectangular: middle of the picture = +X, to the right = clockwise, upper edge = zenith"""
    n=bpy.context.scene.world.node_tree.nodes; l=bpy.context.scene.world.node_tree.links; h,w=im.shape[:2]; i=bpy.data.images.new('sky',w,h,float_buffer=True,alpha=False); a=np.ones((h,w,4),np.float32); a[...,:3]=im[::-1]; i.colorspace_settings.name='Linear Rec.709'; i.pixels.foreach_set(a.ravel()); i.update(); i.pack()
    t=n.new('ShaderNodeTexEnvironment'); t.image=i; m=n.new('ShaderNodeMapping'); m.inputs['Rotation'].default_value=(0,0,math.radians(rot)); c=n.new('ShaderNodeTexCoord'); l.new(c.outputs['Generated'],m.inputs[0]); l.new(m.outputs[0],t.inputs[0]); l.new(t.outputs[0],n['Background'].inputs[0]); n['Background'].inputs[1].default_value=k; return i
def lin(h):
    if not isinstance(h,str): return tuple(float(x) for x in h[:3])
    h=h.lstrip('#'); return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in (int(h[i:i+2],16)/255 for i in (0,2,4)))
def mix(a,b,t): a,b=lin(a),lin(b); return tuple(x+(y-x)*t for x,y in zip(a,b))
def rng(*k): return np.random.default_rng(zlib.crc32(repr(k).encode()))
# ================= materials =================
class Net:
    """short hand for shader nodes"""
    def __init__(s,name): s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.n=s.t.nodes; s.b=s.n['Principled BSDF']; s.out=s.n['Material Output']
    def put(s,v,i):
        if hasattr(v,'node'): s.t.links.new(v,i)
        elif v is not None: i.default_value=(*v,1.) if hasattr(v,'__len__') and len(v)==3 and hasattr(i.default_value,'__len__') and len(i.default_value)==4 else v
    def node(s,kind,ins=None,out=0,**k):
        q=s.n.new('ShaderNode'+kind); [setattr(q,a,v) for a,v in k.items()]; [s.put(v,q.inputs[i]) for i,v in (ins or {}).items()]; return q.outputs[out]
    def math(s,op,a,b=None,c=None,clamp=False): return s.node('Math',{0:a,1:b,2:c},operation=op,use_clamp=clamp)
    def mixc(s,f,a,b,mode='MIX'): return s.node('Mix',{0:f,6:a,7:b},out=2,data_type='RGBA',blend_type=mode)
    def attr(s,name): return s.node('Attribute',out=2,attribute_name=name)
    def coord(s,scale=(1,1,1),kind='Object',rot=(0,0,0)): return s.node('Mapping',{0:s.n.new('ShaderNodeTexCoord').outputs[kind],2:[math.radians(a) for a in rot],3:scale})
    def noise(s,v,scale=1.,detail=2.,rough=.5,dist=0.): return s.node('TexNoise',{'Vector':v,'Scale':scale,'Detail':detail,'Roughness':rough,'Distortion':dist})
    def step(s,x,a,b,lo=0.,hi=1.): return s.node('MapRange',{0:x,1:a,2:b,3:lo,4:hi},interpolation_type='SMOOTHSTEP')
    def set(s,**k): [s.put(lin(v) if isinstance(v,str) else v,s.b.inputs[a.replace('_',' ')]) for a,v in k.items()]; return s
    def bump(s,h,strength=.3,dist=.01): s.put(s.node('Bump',{'Height':h,'Strength':strength,'Distance':dist}),s.b.inputs['Normal']); return s
def wood(color='#a9784e',paint=None,wear=.55,tone=.34,fine=.16,rough=.62,axis='z',scale=1.,bump=.25,spec=.35,coat=0.,dirt=0.,key=None):
    """carved wood. paint: a colour laid over the wood, rubbed off at the ridges of the chisel marks (attribute 'edge' made by carve). axis: along the grain. scale: >1 finer grain"""
    k=('wood',lin(color),None if paint is None else lin(paint),wear,tone,fine,rough,axis,scale,bump,spec,coat,dirt,key)
    if k in _M: return _M[k]
    N=Net('wood'); a={'x':(.35,7.,7.),'y':(7.,.35,7.),'z':(7.,7.,.35)}[axis]; v=N.coord([q*scale for q in a]); g=N.noise(v,1.6,4.,.62,.9); f=N.noise(N.coord([q*scale*(9. if q>1 else 2.4) for q in a]),2.2,2.,.6)
    t=N.math('MULTIPLY_ADD',g,2*tone,1-tone); t=N.math('MULTIPLY',t,N.math('MULTIPLY_ADD',f,2*fine,1-fine)); base=N.mixc(1.,lin(color),N.node('CombineColor',{0:t,1:t,2:t}),'MULTIPLY')
    if paint is not None:
        r=N.noise(N.coord((scale*14,)*3),1.,3.,.6); m=N.math('MULTIPLY',N.step(N.math('ADD',N.attr('edge'),N.math('MULTIPLY_ADD',r,.9,-.45)),.62,.98),wear); t2=N.math('MULTIPLY_ADD',g,.5*tone,1-.25*tone); pc=N.mixc(1.,lin(paint),N.node('CombineColor',{0:t2,1:t2,2:t2}),'MULTIPLY'); base=N.mixc(m,pc,base)
    if dirt: d=N.noise(N.coord((scale*2.2,)*3),1.,5.,.65); base=N.mixc(N.math('MULTIPLY',N.step(d,.42,.72),dirt),base,tuple(q*.28 for q in lin(color)))
    N.set(Base_Color=base,Roughness=N.math('MULTIPLY_ADD',f,.16,rough-.08),Specular_IOR_Level=spec,Coat_Weight=coat,Coat_Roughness=.25)
    if bump: N.bump(N.math('MULTIPLY_ADD',g,.5,f),bump,.004/scale)
    _M[k]=N.m; return N.m
def flat(color,rough=.8,spec=.2,sheen=0.,noise=0.,scale=8.,key=None,metal=0.):
    """an even surface, noise: light and dark patches"""
    k=('flat',lin(color),rough,spec,sheen,noise,scale,key,metal)
    if k in _M: return _M[k]
    N=Net('flat'); c=lin(color)
    if noise: n=N.noise(N.coord((scale,)*3),1.,4.,.6); t=N.math('MULTIPLY_ADD',n,2*noise,1-noise); c=N.mixc(1.,c,N.node('CombineColor',{0:t,1:t,2:t}),'MULTIPLY')
    N.set(Base_Color=c,Roughness=rough,Specular_IOR_Level=spec,Sheen_Weight=sheen,Metallic=metal); _M[k]=N.m; return N.m
def glow(color,k_=1.,key=None):
    k=('glow',lin(color),k_,key)
    if k not in _M: N=Net('glow'); N.t.links.new(N.node('Emission',{0:lin(color),1:k_}),N.out.inputs[0]); _M[k]=N.m
    return _M[k]
# ================= objects =================
def link(o,parent=None,loc=(0,0,0),rot=(0,0,0),scale=(1,1,1)):
    bpy.context.scene.collection.objects.link(o); o.rotation_mode='XYZ'; o.location=loc; o.rotation_euler=[math.radians(a) for a in rot]; o.scale=scale if hasattr(scale,'__len__') else (scale,)*3
    if parent is not None: o.parent=parent
    return o
def joint(parent=None,loc=(0,0,0),rot=(0,0,0),name='j'): o=bpy.data.objects.new(name,None); o.empty_display_size=.01; return link(o,parent,loc,rot)
def turn(o,x=None,y=None,z=None):
    e=o.rotation_euler
    if x is not None: e.x=math.radians(x)
    if y is not None: e.y=math.radians(y)
    if z is not None: e.z=math.radians(z)
    return o
def mesh(name,V,F,material=None,parent=None,smooth=True,attrs=None,loc=(0,0,0),rot=(0,0,0),scale=(1,1,1),uv=None):
    me=bpy.data.meshes.new(name); V=np.asarray(V,np.float32)
    if isinstance(F,np.ndarray): F=(F,)
    if isinstance(F,tuple) and isinstance(F[0],np.ndarray): F=[f for f in F if len(f)]; L=np.concatenate([f.ravel() for f in F]); c=np.concatenate([np.full(len(f),f.shape[1]) for f in F]); st=np.concatenate([[0],np.cumsum(c)[:-1]]); nn=len(c)
    else: L=np.concatenate([np.asarray(f) for f in F]); c=np.array([len(f) for f in F]); st=np.concatenate([[0],np.cumsum(c)[:-1]]); nn=len(F)
    me.vertices.add(len(V)); me.vertices.foreach_set('co',V.ravel()); me.loops.add(len(L)); me.loops.foreach_set('vertex_index',L.astype(np.int32)); me.polygons.add(nn); me.polygons.foreach_set('loop_start',st.astype(np.int32)); me.update(calc_edges=True)
    if smooth: me.polygons.foreach_set('use_smooth',np.ones(nn,bool))
    for a,v in (attrs or {}).items(): q=me.attributes.new(a,'FLOAT','POINT'); q.data.foreach_set('value',np.asarray(v,np.float32))
    if uv is not None: q=me.uv_layers.new(name='UVMap'); q.data.foreach_set('uv',np.asarray(uv,np.float32)[L].ravel())
    me.validate()
    if material is not None: me.materials.append(material)
    return link(bpy.data.objects.new(name,me),parent,loc,rot,scale)
def move(o,V):
    """new places for the points of a mesh"""
    o.data.vertices.foreach_set('co',np.asarray(V,np.float32).ravel()); o.data.update()
def normals(V,T):
    n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); N=np.zeros_like(V); [np.add.at(N,T[:,i],n) for i in range(3)]; return N/(np.linalg.norm(N,axis=1)[:,None]+1e-12)
def tris(F):
    if not isinstance(F,tuple): F=(np.asarray(F),)
    return np.concatenate([f if f.shape[1]==3 else np.concatenate([f[:,[0,1,2]],f[:,[0,2,3]]]) for f in F if len(f)])
def carve(V,F,cell,k=.96,seed=0,soft=.13,amount=None):
    """chisel marks: the surface becomes many flat cuts of about the size `cell`. returns points and `edge` (1 on the ridges between two cuts). amount: function(points)->0..1 where it is cut"""
    from scipy.spatial import cKDTree
    V=np.asarray(V,float); T=tris(F); N=normals(V,T); q=rng('carve',seed); left=q.permutation(len(V)); C=[]; t=cKDTree(V); dead=np.zeros(len(V),bool); r=cell*.62
    for i in left:
        if dead[i]: continue
        C.append(i); dead[t.query_ball_point(V[i],r*(.75+.6*q.random()))]=True
    C=np.array(C); M=np.array([N[j].mean(0) for j in t.query_ball_point(V[C],cell*.34)]); M/=np.linalg.norm(M,axis=1)[:,None]+1e-12; M+=q.normal(size=M.shape)*.075; M/=np.linalg.norm(M,axis=1)[:,None]; P0=V[C]-N[C]*cell*.02
    d,i=cKDTree(P0+M*0).query(V,k=2); w=np.clip((d[:,1]-d[:,0])/(cell*soft),0,1); w=w*w*(3-2*w); f=lambda j:(((V-P0[i[:,j]])*M[i[:,j]]).sum(1)[:,None])*M[i[:,j]]; ok=(M[i[:,0]]*N).sum(1)>.35; K=np.where(ok,k,k*.2)*(1. if amount is None else amount(V))
    return V-(f(0)*(.5+.5*w)[:,None]+f(1)*(.5-.5*w)[:,None])*K[:,None],np.clip((1-w)*np.linalg.norm(M[i[:,0]]-M[i[:,1]],axis=1)*2.6,0,1)
def solid(name,node,material,cell=.012,cut=None,k=.96,parent=None,loc=(0,0,0),rot=(0,0,0),seed=None,amount=None):
    """a carved piece: mesh of a signed distance shape (petforge.sdf). cell: fineness of the mesh, cut: size of the chisel marks"""
    d=meshing.mesh_sdf(node,cell=cell); V,F=d.vertices,(d.quads,d.tris); a={}
    if cut: V,e=carve(V,F,cut,k,seed if seed is not None else name,amount=amount); a['edge']=e
    return mesh(name,V,F,material,parent,attrs=a,loc=loc,rot=rot)
def tube(name,P,r,material=None,parent=None,seg=10,closed=False,cap=True,loc=(0,0,0),rot=(0,0,0),flat=None,up=None):
    """round tube along points; r: one radius or one per point; flat: squash across the up direction"""
    P=np.asarray(P,float); n=len(P); r=np.broadcast_to(np.asarray(r,float),(n,)); T=np.gradient(P,axis=0) if not closed else np.roll(P,-1,0)-np.roll(P,1,0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-12
    a=np.array(up,float) if up is not None else (np.array([0,0,1.]) if abs(T[0][2])<.9 else np.array([1.,0,0])); N_=a-T[0]*(a@T[0]); N_/=np.linalg.norm(N_); X=[N_]
    for i in range(1,n): v=X[-1]-T[i]*(X[-1]@T[i]); X.append(v/np.linalg.norm(v))
    X=np.array(X); Y=np.cross(T,X); a=np.arange(seg)*2*np.pi/seg; f=flat or 1.; V=(P[:,None]+r[:,None,None]*(X[:,None]*np.cos(a)[None,:,None]*f+Y[:,None]*np.sin(a)[None,:,None])).reshape(-1,3); m=n if closed else n-1; I=np.arange(m)[:,None]*seg; J=((np.arange(m)+1)%n)[:,None]*seg; K=np.arange(seg)[None]; K1=(K+1)%seg; Q=np.stack([I+K,I+K1,J+K1,J+K],-1).reshape(-1,4); T3=np.zeros((0,3),int)
    if cap and not closed: V=np.vstack([V,P[0]-T[0]*r[0]*.5,P[-1]+T[-1]*r[-1]*.5]); m=len(V); k=np.arange(seg); T3=np.concatenate([np.stack([np.full(seg,m-2),(k+1)%seg,k],1),np.stack([np.full(seg,m-1),(n-1)*seg+k,(n-1)*seg+(k+1)%seg],1)])
    if name is None: return V,(Q,T3)
    return mesh(name,V,(Q,T3),material,parent,loc=loc,rot=rot)
def bez(P,n=24,tension=.5,closed=False):
    """smooth curve through points"""
    P=np.asarray(P,float); m=len(P); out=[]
    for i in range(m if closed else m-1):
        a,b=(i-1)%m if closed else max(i-1,0),(i+2)%m if closed else min(i+2,m-1); p,q=P[i],P[(i+1)%m]; t1,t2=(q-P[a])*tension,(P[b]-p)*tension; k=max(2,n//(m if closed else m-1))
        for t in np.linspace(0,1,k,endpoint=False): out.append((2*t**3-3*t*t+1)*p+(t**3-2*t*t+t)*t1+(3*t*t-2*t**3)*q+(t**3-t*t)*t2)
    if not closed: out.append(P[-1])
    return np.array(out)
def join(parts):
    """[(V,(quads,tris))] -> one"""
    V=[];Q=[];T=[];o=0
    for v,(q,t) in parts: V.append(v); Q.append(np.asarray(q).reshape(-1,4)+o); T.append(np.asarray(t).reshape(-1,3)+o); o+=len(v)
    return np.vstack(V),(np.concatenate(Q),np.concatenate(T))
def lathe(name,P,material=None,parent=None,seg=64,**k):
    """turned piece: P = [(radius,height)] from bottom to top"""
    P=np.asarray(P,float); n=len(P); a=np.arange(seg)*2*np.pi/seg; V=np.stack([P[:,0:1]*np.cos(a),P[:,0:1]*np.sin(a),np.broadcast_to(P[:,1:2],(n,seg))],-1).reshape(-1,3); I=np.arange(n-1)[:,None]*seg; K=np.arange(seg)[None]; Q=np.stack([I+K,I+(K+1)%seg,I+seg+(K+1)%seg,I+seg+K],-1).reshape(-1,4)
    if name is None: return V,(Q,np.zeros((0,3),int))
    return mesh(name,V,(Q,),material,parent,**k)
def instance(o,places,parent=None,name='inst'):
    """many copies of one object (cheap): places = [(loc,(rx,ry,rz) degrees,scale)]"""
    out=[]
    for l,r,s in places: q=bpy.data.objects.new(name,o.data); link(q,parent,l,r,s); out.append(q)
    return out
# ================= light and camera =================
def aim(o,to): o.rotation_mode='XYZ'; o.rotation_euler=(Vector(to)-Vector(o.location)).to_track_quat('-Z','Y').to_euler(); return o
def lamp(kind,loc,to=(0,0,0),power=100.,color='#ffffff',size=.1,angle=30.,blend=.2,parent=None,sizey=None):
    """kind: SPOT AREA POINT SUN (size of the sun in degrees)"""
    L=bpy.data.lights.new(kind.lower(),kind); L.energy=power; L.color=lin(color)
    if kind=='SPOT': L.spot_size=math.radians(angle); L.spot_blend=blend; L.shadow_soft_size=size
    elif kind=='AREA':
        L.size=size
        if sizey: L.shape='RECTANGLE'; L.size_y=sizey
    elif kind=='POINT': L.shadow_soft_size=size
    else: L.angle=math.radians(size)
    o=bpy.data.objects.new(kind.lower(),L); link(o,parent,loc); return aim(o,to)
class Cam:
    """look(eye, target, width angle in degrees). blur: f-number of the lens (None: everything sharp), focus: a point or None for the target"""
    def __init__(s): c=s.data=bpy.data.cameras.new('cam'); s.o=link(bpy.data.objects.new('cam',c)); bpy.context.scene.camera=s.o; c.sensor_fit='HORIZONTAL'; c.clip_start=.02; c.clip_end=20000
    def look(s,eye,to,fov=34.,blur=None,focus=None,roll=0.):
        s.eye,s.to,s.fov,s.roll=eye,to,fov,roll; s.o.location=eye; d=Vector(to)-Vector(eye); q=d.to_track_quat('-Z','Y'); s.o.rotation_mode='QUATERNION'; s.o.rotation_quaternion=q@Quaternion((0,0,1),math.radians(roll)); s.data.angle=math.radians(fov); f=s.data.dof; f.use_dof=blur is not None
        if blur is not None: f.aperture_fstop=blur; f.focus_distance=abs((Vector(focus if focus is not None else to)-Vector(eye)).dot(d.normalized()))
        return s
    def air(s,W,H):
        """the same camera for air.py"""
        import air; return air.camera(s.eye,s.to,s.fov,W,H,s.roll)
SLOTS=2      # how many pictures may be rendered at the same time on this machine
@contextlib.contextmanager
def slot():
    if os.environ.get('OWNSLOT'): yield; return      # the long night shoot has its own place
    fs=[open(f'{BUILD}/slot{i}','w') for i in range(SLOTS)]
    while True:
        for f in fs:
            try: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB); break
            except OSError: continue
        else: time.sleep(.2); continue
        break
    try: yield
    finally: [f.close() for f in fs]
def photo(seed=1,box=None,wait=True,**k):
    """takes the picture: two independent halves, cleaned by my own filter. -> dict rgb (linear), a (alpha), z (depth in metres). box=(x0,x1,y0,y1) 0..1 from the bottom left: only that part"""
    import develop as D; s=bpy.context.scene; r=s.render; r.use_border=r.use_crop_to_border=box is not None; o=[]; tmp=f'{BUILD}/p{os.getpid()}'
    if box is not None: r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=box
    with (slot() if wait else contextlib.nullcontext()):
        for h in (0,1): s.cycles.seed=seed*2+h; r.filepath=f'{tmp}_{h}.exr'; bpy.ops.render.render(write_still=True); o.append(D.load(r.filepath)); os.remove(r.filepath)
    return dict(rgb=D.clean(*o,**k),a=(o[0]['a']+o[1]['a'])/2,z=np.minimum(o[0]['z'],o[1]['z']))
def sundepth(d,centre=(0,0,0),half=12.,n=1024,hide=()):
    """what the sun sees (parallel rays from direction d): depth picture for the shadows in the air. -> dict for air.march(shadow=...)"""
    import develop as D; s=bpy.context.scene; r=s.render; keep=(s.camera,r.resolution_x,r.resolution_y,s.cycles.samples,r.use_border,r.film_transparent); f=-Vector(d).normalized(); c=bpy.data.cameras.new('sun'); c.type='ORTHO'; c.ortho_scale=2*half; c.clip_end=2000; o=link(bpy.data.objects.new('sun',c)); e=Vector(centre)-f*300; o.location=e; o.rotation_mode='QUATERNION'; q=f.to_track_quat('-Z','Y'); o.rotation_quaternion=q
    s.camera=o; r.resolution_x=r.resolution_y=n; s.cycles.samples=1; r.use_border=False; h=[x for x in hide if not x.hide_render]
    for x in h: x.hide_render=True
    r.filepath=f'{BUILD}/sun{os.getpid()}.exr'
    with slot(): bpy.ops.render.render(write_still=True)
    z=D.load(r.filepath)['z']; os.remove(r.filepath); [setattr(x,'hide_render',False) for x in h]; s.camera,r.resolution_x,r.resolution_y,s.cycles.samples,r.use_border,r.film_transparent=keep; bpy.data.objects.remove(o); return dict(d=z,o=tuple(e),r=tuple(q@Vector((1,0,0))),u=tuple(q@Vector((0,1,0))),f=tuple(f),half=half)
