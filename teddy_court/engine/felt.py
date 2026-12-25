"""felt.py - a workshop for plush toys and felt dolls. Everything is made by code: shapes, fibres, threads, cloth, lamps.
Blender (as a Python module) is only the camera and the light: no model files, no pictures, no image generator.
Metres, z up, a figure looks toward -Y (toward the camera), its left hand is on +X."""
import os, sys, math, zlib, time
import numpy as np, cv2
import bpy
from mathutils import Vector, Matrix, Euler, Quaternion
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); REPO=os.path.dirname(ROOT)
CACHE=os.environ.get('TEDDY_CACHE',os.path.realpath(ROOT+'/build')); os.makedirs(CACHE+'/tex',exist_ok=True)
if REPO not in sys.path: sys.path.append(REPO)
from petforge import sdf, meshing

# ================= start and settings =================
def scene(W=1080,H=1920,spp=16,denoise=True,bounces=3,threads=0):
    """an empty stage with the renderer set up"""
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene
    import addon_utils; addon_utils.enable('cycles'); s.render.engine='CYCLES'; c=s.cycles; c.device='CPU'; c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.02; c.adaptive_min_samples=max(4,spp//2)
    c.use_denoising=denoise; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.denoising_prefilter='FAST'; c.denoising_quality='BALANCED'
    c.max_bounces=bounces; c.diffuse_bounces=min(2,bounces); c.glossy_bounces=min(2,bounces); c.transmission_bounces=3; c.volume_bounces=0; c.transparent_max_bounces=8; c.caustics_reflective=c.caustics_refractive=False; c.sample_clamp_indirect=4.; c.sample_clamp_direct=0.; c.use_fast_gi=False; c.blur_glossy=1.
    s.cycles_curves.shape='RIBBONS'; s.cycles_curves.subdivisions=2
    r=s.render; r.resolution_x,r.resolution_y=W,H; r.use_persistent_data=True; r.threads_mode='FIXED' if threads else 'AUTO'
    if threads: r.threads=threads
    r.image_settings.file_format='PNG'; r.image_settings.color_depth='16'; r.image_settings.compression=15; r.film_transparent=False; r.use_motion_blur=False
    s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'; s.view_settings.exposure=0
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; world((.02,.03,.07),.6); _M.clear(); _T.clear(); return s
def world(col,k):
    b=bpy.context.scene.world.node_tree.nodes['Background']; b.inputs[0].default_value=(*lin(col),1); b.inputs[1].default_value=k
def lin(h):
    if not isinstance(h,str): return tuple(float(x) for x in h[:3])
    h=h.lstrip('#'); return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in (int(h[i:i+2],16)/255 for i in (0,2,4)))
def mix(a,b,t): a,b=lin(a),lin(b); return tuple(x+(y-x)*t for x,y in zip(a,b))
def rng(*k): return np.random.default_rng(zlib.crc32(repr(k).encode()))

# ================= textures: tone, height, mottling in one tileable picture =================
N=1024
def _noise(r,s):
    a=r.standard_normal((N,N)).astype(np.float32); k=int(s*4)|1
    a=np.pad(a,k,mode='wrap'); a=cv2.GaussianBlur(a,(0,0),s)[k:-k,k:-k]; return (a-a.mean())/(a.std()+1e-9)
def _fibres(r,n,l0,l1,w,curl,v0=.3,direction=None):
    im=np.zeros((N,N),np.float32)
    for _ in range(n):
        L=r.uniform(l0,l1); m=max(6,int(L/7)); th=(r.uniform(0,6.283) if direction is None else direction+r.normal(0,.25))+np.cumsum(r.normal(0,curl,m)); p=r.uniform(0,N,2)+np.vstack([[0,0],np.cumsum(np.stack([np.cos(th),np.sin(th)],1)*L/m,0)]); v=float(r.uniform(v0,1))
        for ox in (-N,0,N):
            for oy in (-N,0,N):
                q=p+[ox,oy]
                if (q.max(0)<0).any() or (q.min(0)>N).any(): continue
                cv2.polylines(im,[np.round(q*16).astype(np.int32)],False,v,w,cv2.LINE_AA,4)
    return im
def _nm(a): a=a-np.percentile(a,.5); return np.clip(a/np.percentile(a,99.5),0,1)
def _tex_wool():
    r=np.random.default_rng(5); f=_fibres(r,5200,40,210,1,.22)+.9*_fibres(r,1500,60,260,2,.18); f=cv2.GaussianBlur(f,(0,0),.7); h=_nm(f+.35*_noise(r,2.2)+.35*_noise(r,7)); t=_nm(.6*f+.35*_noise(r,1.2)+.3*_noise(r,12)); return t,h,_nm(_noise(r,60)+.6*_noise(r,24))
def _tex_cloth():
    r=np.random.default_rng(6); y,x=np.mgrid[0:N,0:N].astype(np.float32); p=8.; a=np.sin(2*np.pi*x/p)*.5+.5; b=np.sin(2*np.pi*y/p)*.5+.5; c=((np.floor(x/p)+np.floor(y/p))%2); h=np.where(c>0,a*.6+.4*b*b,b*.6+.4*a*a)+.10*_noise(r,1.); t=.5+.10*_noise(r,1.)+.16*np.where(c>0,1,-1)+.10*np.repeat(r.standard_normal((N//8,1)),8,0)+.10*np.repeat(r.standard_normal((1,N//8)),8,1); return _nm(t.astype(np.float32)),_nm(h),_nm(_noise(r,50)+.5*_noise(r,20))
def _tex_knit():
    """rows of V stitches"""
    r=np.random.default_rng(7); y,x=np.mgrid[0:N,0:N].astype(np.float32); W,H=64.,48.; u=(x%W)/W; h=np.zeros((N,N),np.float32)
    for side in (0,1):
        cu=.25+.5*side; s=(u-cu)*(1 if side else -1);
        for k in (-1,0,1):
            v=((y/H)%1)+k; a=(v-.5)-s*1.7*1.15; d=np.sqrt((s/.235)**2+(a/.62)**2); h=np.maximum(h,np.sqrt(np.clip(1-d**2,0,1)))
    tw=np.sin((x*.55+y*.9)*2*np.pi/14)*.10*(h>.2); return _nm(.45+.35*h+.10*_noise(r,1.5)+tw),_nm(h+tw*.5+.04*_noise(r,1.5)),_nm(_noise(r,50)+.5*_noise(r,24))
def _tex_card():
    r=np.random.default_rng(8); y,x=np.mgrid[0:N,0:N].astype(np.float32); f=_fibres(r,3000,8,50,1,.1); h=.5+.22*np.sin(2*np.pi*x/32)+.05*_noise(r,1.2)+.12*f; return _nm(.5+.12*_noise(r,1.)+.25*f+.10*_noise(r,40)),_nm(h),_nm(_noise(r,80))
def _tex_wood():
    r=np.random.default_rng(9); a=r.standard_normal((N,N)).astype(np.float32); a=np.pad(a,((0,0),(300,300)),mode='wrap'); g=cv2.GaussianBlur(a,(0,0),sigmaX=70,sigmaY=1.3)[:,300:-300]; b=cv2.GaussianBlur(a,(0,0),sigmaX=95,sigmaY=5)[:,300:-300]; q=lambda v:(v-v.mean())/v.std(); t=.6*q(g)+.7*q(b); return _nm(t),_nm(.7*q(g)+.2*_noise(r,1.)),_nm(_noise(r,40))
_T={}
def tex(name):
    if name not in _T:
        p=f'{CACHE}/tex/{name}.png'
        if not os.path.exists(p): t,h,m=globals()['_tex_'+name](); cv2.imwrite(p+f'.{os.getpid()}.png',(np.stack([m,h,t],-1)*65535).astype(np.uint16)); os.replace(p+f'.{os.getpid()}.png',p)
        im=bpy.data.images.load(p); im.colorspace_settings.name='Non-Color'; _T[name]=im
    return _T[name]

# ================= materials =================
_M={}
def _principled(m,**k):
    b=m.node_tree.nodes['Principled BSDF']
    for a,v in k.items():
        i=b.inputs[a.replace('_',' ')]; i.default_value=(*lin(v),1.) if a.endswith('Color') or a.endswith('Tint') else v
    return b
def mat(kind,color,scale=None,bump=None,tone=None,mottle=None,rough=.95,sheen=.35,blush=None,blushc='#d8574a',trans=0.,sss=0.,key=None,color2=None,spec=.12):
    """kind: wool cloth knit card wood. scale = how many texture tiles per metre"""
    D=dict(wool=(5.,.55,.35,.22),cloth=(9.,.35,.22,.12),knit=(6.,.9,.5,.12),card=(4.,.25,.16,.14),wood=(1.1,.12,.75,.3))[kind]; scale=scale or D[0]; bump=D[1] if bump is None else bump; tone=D[2] if tone is None else tone; mottle=D[3] if mottle is None else mottle
    k=(kind,lin(color),scale,bump,tone,mottle,rough,sheen,blush,trans,sss,key,color2 and lin(color2),spec)
    if k in _M: return _M[k]
    m=bpy.data.materials.new(kind); m.use_nodes=True; T=m.node_tree; n=T.nodes; l=T.links; b=_principled(m,Roughness=rough,Sheen_Weight=sheen,Sheen_Roughness=.45,Specular_IOR_Level=spec); _principled(m,Sheen_Tint=mix(color,'#ffffff',.5))
    tc=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(scale,)*3; ti=n.new('ShaderNodeTexImage'); ti.image=tex(kind); ti.projection='BOX'; ti.projection_blend=.3; l.new(tc.outputs['Object'],mp.inputs[0]); l.new(mp.outputs[0],ti.inputs[0])
    sp=n.new('ShaderNodeSeparateColor'); l.new(ti.outputs[0],sp.inputs[0])      # R tone, G height, B mottling
    def math_(op,a,b_,c=None):
        q=n.new('ShaderNodeMath'); q.operation=op
        for i,v in enumerate((a,b_,c)):
            if v is None: continue
            if hasattr(v,'links') or hasattr(v,'node'): l.new(v,q.inputs[i])
            else: q.inputs[i].default_value=v
        return q.outputs[0]
    f=math_('MULTIPLY_ADD',sp.outputs[0],tone,1-tone*.5); f=math_('MULTIPLY_ADD',sp.outputs[2],mottle,math_('ADD',f,-mottle*.5))
    base=n.new('ShaderNodeRGB'); base.outputs[0].default_value=(*lin(color),1); col=base.outputs[0]
    if color2 is not None:      # a second colour painted on by the vertex attribute 'paint'
        at=n.new('ShaderNodeAttribute'); at.attribute_name='paint'; q=n.new('ShaderNodeMix'); q.data_type='RGBA'; l.new(at.outputs['Fac'],q.inputs['Factor']); l.new(col,q.inputs[6]); q.inputs[7].default_value=(*lin(color2),1); col=q.outputs[2]
    if blush:
        at=n.new('ShaderNodeAttribute'); at.attribute_name='blush'; q=n.new('ShaderNodeMix'); q.data_type='RGBA'; l.new(math_('MULTIPLY',at.outputs['Fac'],blush),q.inputs['Factor']); l.new(col,q.inputs[6]); q.inputs[7].default_value=(*lin(blushc),1); col=q.outputs[2]
    v=n.new('ShaderNodeVectorMath'); v.operation='SCALE'; l.new(col,v.inputs[0]); l.new(f,v.inputs['Scale']); l.new(v.outputs[0],b.inputs['Base Color'])
    if bump: q=n.new('ShaderNodeBump'); q.inputs['Strength'].default_value=min(1,bump); q.inputs['Distance'].default_value=.012*bump/scale*5; l.new(sp.outputs[1],q.inputs['Height']); l.new(q.outputs[0],b.inputs['Normal'])
    if sss: b.inputs['Subsurface Weight'].default_value=sss; b.inputs['Subsurface Radius'].default_value=(.012,.005,.003)
    if trans:      # thin cloth: light shines through
        t=n.new('ShaderNodeBsdfTranslucent'); l.new(v.outputs[0],t.inputs[0]); q=n.new('ShaderNodeMixShader'); q.inputs[0].default_value=trans; l.new(b.outputs[0],q.inputs[1]); l.new(t.outputs[0],q.inputs[2]); l.new(q.outputs[0],n['Material Output'].inputs[0])
    _M[k]=m; return m
def plastic(color,rough=.18,coat=.0,key=None,spec=.5):
    k=('plastic',lin(color),rough,coat,key,spec)
    if k not in _M: m=bpy.data.materials.new('plastic'); m.use_nodes=True; _principled(m,Base_Color=color,Roughness=rough,Coat_Weight=coat,Coat_Roughness=.05,Specular_IOR_Level=spec); _M[k]=m
    return _M[k]
def glass(color='#ffffff',rough=.0,ior=1.33):
    k=('glass',lin(color),rough,ior)
    if k not in _M: m=bpy.data.materials.new('glass'); m.use_nodes=True; _principled(m,Base_Color=color,Roughness=rough,Transmission_Weight=1.,IOR=ior); _M[k]=m
    return _M[k]
def glow(color,k_=1.,key=None):
    k=('glow',lin(color),k_,key)
    if k not in _M:
        m=bpy.data.materials.new('glow'); m.use_nodes=True; n=m.node_tree.nodes; n.clear(); e=n.new('ShaderNodeEmission'); e.inputs[0].default_value=(*lin(color),1); e.inputs[1].default_value=k_; o=n.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(e.outputs[0],o.inputs[0]); _M[k]=m
    return _M[k]
def fibre(color,vary=.35,trans=.25):
    """for hairs and fluff: a plain matt fibre, each one a little lighter or darker"""
    k=('fibre',lin(color),vary,trans)
    if k not in _M:
        m=bpy.data.materials.new('fibre'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; n.clear(); h=n.new('ShaderNodeHairInfo'); q=n.new('ShaderNodeMath'); q.operation='MULTIPLY_ADD'; l.new(h.outputs['Random'],q.inputs[0]); q.inputs[1].default_value=vary; q.inputs[2].default_value=1-vary*.5; v=n.new('ShaderNodeVectorMath'); v.operation='SCALE'; v.inputs[0].default_value=lin(color); l.new(q.outputs[0],v.inputs['Scale']); d=n.new('ShaderNodeBsdfDiffuse'); l.new(v.outputs[0],d.inputs[0]); o=n.new('ShaderNodeOutputMaterial'); s=d
        if trans: t=n.new('ShaderNodeBsdfTranslucent'); l.new(v.outputs[0],t.inputs[0]); s=n.new('ShaderNodeMixShader'); s.inputs[0].default_value=trans; l.new(d.outputs[0],s.inputs[1]); l.new(t.outputs[0],s.inputs[2])
        l.new(s.outputs[0],o.inputs[0]); _M[k]=m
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
    me=bpy.data.meshes.new(name); V=np.asarray(V,np.float32);
    if isinstance(F,np.ndarray): F=(F,)
    if isinstance(F,tuple) and isinstance(F[0],np.ndarray): F=[f for f in F if len(f)]; L=np.concatenate([f.ravel() for f in F]); c=np.concatenate([np.full(len(f),f.shape[1]) for f in F]); st=np.concatenate([[0],np.cumsum(c)[:-1]]); nn=len(c)
    else: L=np.concatenate([np.asarray(f) for f in F]); c=np.array([len(f) for f in F]); st=np.concatenate([[0],np.cumsum(c)[:-1]]); nn=len(F)
    me.vertices.add(len(V)); me.vertices.foreach_set('co',V.ravel()); me.loops.add(len(L)); me.loops.foreach_set('vertex_index',L.astype(np.int32)); me.polygons.add(nn); me.polygons.foreach_set('loop_start',st.astype(np.int32)); me.update(calc_edges=True)
    if smooth: me.polygons.foreach_set('use_smooth',np.ones(nn,bool))
    for a,v in (attrs or {}).items(): q=me.attributes.new(a,'FLOAT','POINT'); q.data.foreach_set('value',np.asarray(v,np.float32))
    if uv is not None: q=me.uv_layers.new(name='UVMap'); q.data.foreach_set('uv',np.asarray(uv,np.float32)[L].ravel())
    me.validate();
    if material is not None: me.materials.append(material)
    return link(bpy.data.objects.new(name,me),parent,loc,rot,scale)
def ball(name,r,material,parent=None,loc=(0,0,0),rot=(0,0,0),seg=40,power=1.):
    """ellipsoid; power<1 makes it boxier"""
    if not hasattr(r,'__len__'): r=(r,)*3
    n,m=seg,seg//2; th=np.linspace(0,np.pi,m+1)[1:-1]; ph=np.arange(n)*2*np.pi/n; f=lambda a:np.sign(a)*np.abs(a)**power; V=[(0,0,r[2])]+[(r[0]*f(np.sin(a)*np.cos(p)),r[1]*f(np.sin(a)*np.sin(p)),r[2]*f(np.cos(a))) for a in th for p in ph]+[(0,0,-r[2])]; F=[(0,1+i,1+(i+1)%n) for i in range(n)]
    for j in range(m-2):
        for i in range(n): a=1+j*n; F.append((a+i,a+n+i,a+n+(i+1)%n,a+(i+1)%n))
    a=1+(m-2)*n; F+=[(a+i,len(V)-1,a+(i+1)%n) for i in range(n)]; return mesh(name,V,F,material,parent,loc=loc,rot=rot)
def solid(name,node,material,cell=.004,parent=None,loc=(0,0,0),rot=(0,0,0),attrs=None):
    """mesh of a signed distance shape (petforge.sdf). attrs: {name: function(points)->0..1}"""
    d=meshing.mesh_sdf(node,cell=cell); V,F=d.vertices,(d.quads,d.tris); o=mesh(name,V,F,material,parent,attrs={k:f(V) for k,f in (attrs or {}).items()},loc=loc,rot=rot); return o
def tube(name,P,r,material,parent=None,seg=8,closed=False,cap=True,loc=(0,0,0),rot=(0,0,0),flat=None,up=None):
    """round tube along points; r: one radius or one per point; flat: squash across the up direction"""
    P=np.asarray(P,float); n=len(P); r=np.broadcast_to(np.asarray(r,float),(n,)); T=np.gradient(P,axis=0) if not closed else np.roll(P,-1,0)-np.roll(P,1,0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-12
    a=np.array(up,float) if up is not None else (np.array([0,0,1.]) if abs(T[0][2])<.9 else np.array([1.,0,0])); N_=a-T[0]*(a@T[0]); N_/=np.linalg.norm(N_); X=[N_]
    for i in range(1,n): v=X[-1]-T[i]*(X[-1]@T[i]); X.append(v/np.linalg.norm(v))
    X=np.array(X); Y=np.cross(T,X); a=np.arange(seg)*2*np.pi/seg; f=flat or 1.; V=(P[:,None]+r[:,None,None]*(X[:,None]*np.cos(a)[None,:,None]*f+Y[:,None]*np.sin(a)[None,:,None])).reshape(-1,3); F=[]
    for i in range(n if closed else n-1):
        j=(i+1)%n; F+=[(i*seg+k,i*seg+(k+1)%seg,j*seg+(k+1)%seg,j*seg+k) for k in range(seg)]
    if cap and not closed:
        V=np.vstack([V,P[0]-T[0]*r[0]*.6,P[-1]+T[-1]*r[-1]*.6]); m=len(V); F+=[(m-2,(k+1)%seg,k) for k in range(seg)]+[(m-1,(n-1)*seg+k,(n-1)*seg+(k+1)%seg) for k in range(seg)]
    if name is None: return V,F
    return mesh(name,V,F,material,parent,loc=loc,rot=rot)
def bez(P,n=24,tension=.5,closed=False):
    """smooth curve through points"""
    P=np.asarray(P,float); m=len(P); out=[]
    for i in range(m if closed else m-1):
        a,b=(i-1)%m if closed else max(i-1,0),(i+2)%m if closed else min(i+2,m-1); p,q=P[i],P[(i+1)%m]; t1,t2=(q-P[a])*tension,(P[b]-p)*tension; k=max(2,n//(m if closed else m-1))
        for t in np.linspace(0,1,k,endpoint=False): out.append((2*t**3-3*t*t+1)*p+(t**3-2*t*t+t)*t1+(3*t*t-2*t**3)*q+(t**3-t*t)*t2)
    if not closed: out.append(P[-1])
    return np.array(out)
def thread(name,P,r,material,parent=None,ply=2,twist=5.5,seg=6,n=None,loc=(0,0,0),rot=(0,0,0)):
    """twisted yarn along a line: plies wound around each other. twist: length of one turn in radii*pi"""
    P=np.asarray(P,float); L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]); n=n or max(8,int(L[-1]/(r*1.1))); s=np.linspace(0,L[-1],n); Q=np.stack([np.interp(s,L,P[:,k]) for k in range(3)],1); T=np.gradient(Q,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-12
    a=np.array([0,0,1.]) if abs(T[0][2])<.9 else np.array([1.,0,0]); v=a-T[0]*(a@T[0]); X=[v/np.linalg.norm(v)]
    for i in range(1,n): v=X[-1]-T[i]*(X[-1]@T[i]); X.append(v/np.linalg.norm(v))
    X=np.array(X); Y=np.cross(T,X); V=[];F=[];o=0
    for k in range(ply):
        w=s/(r*twist)*2+2*np.pi*k/ply; C=Q+(X*np.cos(w)[:,None]+Y*np.sin(w)[:,None])*r*.5; v,f=tube(None,C,r*.62,None,seg=seg); V.append(v); F+=[tuple(i+o for i in q) for q in f]; o+=len(v)
    V=np.vstack(V)
    if name is None: return V,F
    return mesh(name,V,F,material,parent,loc=loc,rot=rot)
def join(parts):
    """[(V,F)] -> one (V,F)"""
    V=[];F=[];o=0
    for v,f in parts: V.append(v); F+=[tuple(i+o for i in q) for q in f]; o+=len(v)
    return np.vstack(V),F
def surface(o):
    me=o.data; me.calc_loop_triangles(); V=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',V); V=V.reshape(-1,3); T=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',T); T=T.reshape(-1,3); Nn=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('normal',Nn); return V,T,Nn.reshape(-1,3)
def fluff(o,n,L,r,color,seed=0,spread=.5,curl=.8,flow=None,keep=None,pts=4,vary=.35,clump=0.,lift=1.,material=None):
    """short fibres standing on the surface of an object. n: how many, L: length, r: radius at the root, flow: direction (vector) they are combed to, keep: function(points)->bool"""
    V,T,Nn=surface(o); q=np.random.default_rng(seed); A=np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1); i=q.choice(len(T),n,p=A/A.sum()); u=q.random((n,2)); u=np.where(u.sum(1,keepdims=True)>1,1-u,u); w=np.stack([1-u.sum(1),u[:,0],u[:,1]],1); P=(V[T[i]]*w[:,:,None]).sum(1); M=(Nn[T[i]]*w[:,:,None]).sum(1); M/=np.linalg.norm(M,axis=1)[:,None]+1e-9
    if keep is not None: k=keep(P); P,M=P[k],M[k]; n=len(P)
    d=M*lift+q.normal(size=(n,3))*spread
    if flow is not None: d=d+(np.asarray(flow(P) if callable(flow) else flow,float))
    d/=np.linalg.norm(d,axis=1)[:,None]; b=q.normal(size=(n,3))*curl; b-=d*(b*d).sum(1)[:,None]*.6; l=L*q.uniform(.45,1.25,(n,1)); C=np.zeros((n,pts,3),np.float32)
    for k in range(pts): t=k/(pts-1); C[:,k]=P-M*L*.06+d*l*t+b*l*t*t*.55
    if clump>0:      # neighbouring fibres lean together
        m=max(1,n//14); c=q.choice(n,m,replace=False); from scipy.spatial import cKDTree; _,j=cKDTree(P[c]).query(P); G=C[c][j]
        for k in range(1,pts): t=(k/(pts-1))**1.3*clump; C[:,k]=C[:,k]*(1-t)+(G[:,k]+(P-P[c][j])*.35)*t
    c=bpy.data.hair_curves.new(o.name+'_f'); c.add_curves([pts]*n); c.position_data.foreach_set('vector',C.ravel()); a=c.attributes.get('radius') or c.attributes.new('radius','FLOAT','POINT'); a.data.foreach_set('value',np.tile(np.linspace(r,r*.35,pts),n).astype(np.float32)); c.materials.append(material or fibre(color,vary)); f=bpy.data.objects.new(o.name+'_f',c); link(f); f.parent=o; return f

# ================= light and camera =================
def aim(o,to): o.rotation_mode='XYZ'; o.rotation_euler=(Vector(to)-Vector(o.location)).to_track_quat('-Z','Y').to_euler(); return o
def lamp(kind,loc,to=(0,0,0),power=100.,color='#ffffff',size=.1,angle=30.,blend=.2,parent=None,sizey=None):
    """kind: SPOT AREA POINT SUN"""
    L=bpy.data.lights.new(kind.lower(),kind); L.energy=power; L.color=lin(color);
    if kind=='SPOT': L.spot_size=math.radians(angle); L.spot_blend=blend; L.shadow_soft_size=size
    elif kind=='AREA':
        L.size=size
        if sizey: L.shape='RECTANGLE'; L.size_y=sizey
    elif kind=='POINT': L.shadow_soft_size=size
    else: L.angle=math.radians(size)
    o=bpy.data.objects.new(kind.lower(),L); link(o,parent,loc); return aim(o,to)
class Cam:
    """look(eye, target, width angle in degrees). blur: f-number of the lens, focus: a point or None for the target"""
    def __init__(s): c=s.data=bpy.data.cameras.new('cam'); s.o=link(bpy.data.objects.new('cam',c)); bpy.context.scene.camera=s.o; c.sensor_fit='HORIZONTAL'; c.clip_start=.01; c.clip_end=100
    def look(s,eye,to,fov=24.,blur=2.8,focus=None,roll=0.):
        s.o.location=eye; d=Vector(to)-Vector(eye); q=d.to_track_quat('-Z','Y'); s.o.rotation_mode='QUATERNION'; s.o.rotation_quaternion=q@Quaternion((0,0,1),math.radians(roll)); s.data.angle=math.radians(fov); f=s.data.dof; f.use_dof=blur is not None
        if blur is not None: f.aperture_fstop=blur; f.focus_distance=abs((Vector(focus if focus is not None else to)-Vector(eye)).dot(d.normalized()))
        return s
def shoot(path): bpy.context.scene.render.filepath=path; bpy.ops.render.render(write_still=True); return path
def raw_setup(half=8):
    """store the light itself (two independent halves per picture) instead of a finished picture; develop.py turns it into film"""
    s=bpy.context.scene; c=s.cycles; c.samples=half; c.adaptive_min_samples=max(4,half//2); c.use_denoising=False; v=s.view_layers[0]; v.use_pass_combined=True; v.cycles.denoising_store_passes=True; i=s.render.image_settings
    if hasattr(i,'media_type'): i.media_type='MULTI_LAYER_IMAGE'
    i.file_format='OPEN_EXR_MULTILAYER'; i.color_depth='16'; i.exr_codec='DWAA' if False else 'ZIPS'
def raw(tmp,seed=0,box=None):
    """render two halves; box=(x0,x1,y0,y1) in 0..1 from the bottom left renders only that part. returns [exr a, exr b]"""
    s=bpy.context.scene; r=s.render; r.use_border=r.use_crop_to_border=box is not None
    if box is not None: r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=box
    o=[]
    for k in (0,1): s.cycles.seed=seed*2+k; r.filepath=f'{tmp}_{k}.exr'; bpy.ops.render.render(write_still=True); o.append(r.filepath)
    return o
