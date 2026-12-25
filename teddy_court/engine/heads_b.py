"""heads_b.py - the girl, design B: a hand-sewn cloth doll. A stuffed head of brushed cotton jersey, sculpted with needle and
thread; bead eyes under sewn lids, thread brows, a mouth that really opens in the cloth, black yarn hair cut by herself.
    H=girl_head(); H.face('A',open=.8,mood=-.3,lids=(.3,.3),brow=(.2,.6)); H.pose(head=(10,0,0))"""
from felt import *
import felt
from toys import Puppet
from scipy.ndimage import map_coordinates, spline_filter
from scipy.spatial import cKDTree
from mathutils.bvhtree import BVHTree

C0=np.array([0,0,.145])                     # centre of the head above the neck joint
SKIN='#edc1a3'; DEEP='#b9785c'; ROSE='#b8584c'; TIRED='#94707c'; THREAD='#4a2320'; HAIR='#100e10'
unit=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
gauss=lambda d2:np.exp(-d2)

# ================= brushed jersey: a picture of 40 x 50 fine loops, 50 mm wide =================
TILE=.050
def _soft(r,S,s):
    """tileable soft noise with grain size s pixels"""
    f=np.fft.rfft2(r.standard_normal((S,S))); k=2*np.pi**2*s*s; a=np.fft.fftfreq(S)[:,None]**2+np.fft.rfftfreq(S)[None]**2; q=np.fft.irfft2(f*np.exp(-k*a),(S,S)); return ((q-q.mean())/q.std()).astype(np.float32)
def _jersey():
    S=2048; r=np.random.default_rng(21); nx,ny=40,50; y,x=np.mgrid[0:S,0:S].astype(np.float32)/S; w1,w2=_soft(r,S,70),_soft(r,S,70); u=x*nx+.13*w1+.035*_soft(r,S,16); v=y*ny+.13*w2+.05*_soft(r,S,16)
    iu,iv=np.floor(u).astype(int),np.floor(v).astype(int); own=[a.astype(np.float32) for a in (r.normal(1,.07,(ny,nx)),r.normal(0,.022,(ny,nx)),r.normal(0,1,(ny,nx)),r.uniform(0,6.28,(ny,nx)))]; h=np.zeros((S,S),np.float32); g=np.zeros((S,S),np.float32); c=np.zeros((S,S),np.float32); uf,vf=u-iu,v-iv
    for k in (-1,0,1):
        fat,lean,tone,ph=[q[(iv-k)%ny,iu%nx] for q in own]
        for side in (0,1):
            f=1 if side else -1; s=(uf-.5)*f-.245-lean; a=vf+k-.5-s*1.55; d=(s/(.262*fat))**2+(a/.70)**2; e=np.sqrt(np.clip(1-d,0,1)); m=e>h; h=np.where(m,e,h); g=np.where(m,np.sin(2*np.pi*(s*7.5+a*2.2)+ph+.8*w1)*.5+.5,g); c=np.where(m,tone,c)
    lint=np.zeros((S,S),np.float32)          # the brushed nap: fine loose fibres lying on the loops
    for i in range(11000):
        L=r.uniform(24,110); m=max(5,int(L/9)); th=r.uniform(0,6.283)+np.cumsum(r.normal(0,.30,m)); p=r.uniform(0,S,2)+np.cumsum(np.stack([np.cos(th),np.sin(th)],1)*L/m,0); b=float(r.uniform(.25,1))
        for ox in (-S,0,S):
            for oy in (-S,0,S):
                z=p+[ox,oy]
                if (z.max(0)<0).any() or (z.min(0)>S).any(): continue
                cv2.polylines(lint,[np.round(z*16).astype(np.int32)],False,b,1,cv2.LINE_AA,4)
    lint=cv2.GaussianBlur(lint,(0,0),.7); grain=_soft(r,S,1.1); n=lambda a:np.clip((a-np.percentile(a,.3))/(np.percentile(a,99.7)-np.percentile(a,.3)),0,1)
    return n(.55*np.maximum(h,.30)+.12*g*(h>.1)+.26*lint+.04*grain+.035*c),n(np.maximum(h,.12)+.16*g*h+.40*lint+.05*grain),n(_soft(r,S,120)+.6*_soft(r,S,40))
def _image(name,make):
    if name not in felt._T:
        p=f'{CACHE}/tex/{name}.png'
        if not os.path.exists(p): t,h,m=make(); q=p+f'.{os.getpid()}.png'; cv2.imwrite(q,(np.stack([m,h,t],-1)*65535).astype(np.uint16)); os.replace(q,p)
        im=bpy.data.images.load(p); im.colorspace_settings.name='Non-Color'; felt._T[name]=im
    return felt._T[name]

class Nodes:
    """a few short words for shader graphs"""
    def __init__(s,name): s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.b=s.t.nodes['Principled BSDF']
    def put(s,v,i): s.t.links.new(v,i) if hasattr(v,'node') else setattr(i,'default_value',v)
    def new(s,kind,out=0,*a,**k):
        n=s.t.nodes.new('ShaderNode'+kind)
        for q,v in k.items(): setattr(n,q,v)
        for i,v in enumerate(a):
            if v is not None: s.put(v,n.inputs[i])
        return n.outputs[out]
    def math(s,op,*a): return s.new('Math',0,*a,operation=op)
    def attr(s,a): return s.new('Attribute',2,attribute_name=a)
    def mix(s,f,a,b): n=s.t.nodes.new('ShaderNodeMix'); n.data_type='RGBA'; s.put(f,n.inputs[0]); s.put(a,n.inputs[6]); s.put(b,n.inputs[7]); return n.outputs[2]
    def rgb(s,c): return (*lin(c),1.)
    def scale(s,c,f): n=s.t.nodes.new('ShaderNodeVectorMath'); n.operation='SCALE'; s.put(c if hasattr(c,'node') else c[:3],n.inputs[0]); s.put(f,n.inputs['Scale']); return n.outputs[0]
    def value(s,v): n=s.t.nodes.new('ShaderNodeValue'); n.outputs[0].default_value=v; return n.outputs[0]
    def set(s,**k):
        for a,v in k.items(): s.put(v,s.b.inputs[a.replace('_',' ')])

def _skin(name='skin_b'):
    """jersey with chalk on it. knobs: blush, and how far each tear has run (below -.5 dry, -.5..0 wet rim, 0..1 on the cheek)"""
    g=Nodes(name); im=_image('jersey',_jersey); t=g.t.nodes.new('ShaderNodeTexImage'); t.image=im; g.t.links.new(g.new('TexCoord',2),t.inputs[0]); s=g.t.nodes.new('ShaderNodeSeparateColor'); g.t.links.new(t.outputs[0],s.inputs[0]); tone,high,mott=s.outputs
    blush,wl,wr=g.value(.5),g.value(-1.),g.value(-1.)
    c=g.mix(g.math('MULTIPLY',g.attr('lips'),.62),g.rgb(SKIN),g.rgb(ROSE)); rub=g.math('MULTIPLY_ADD',high,.55,.62)      # chalk stays on the top of the loops
    c=g.mix(g.math('MULTIPLY',g.math('MULTIPLY',g.attr('blush'),blush),rub),c,g.rgb('#d0594b')); c=g.mix(g.attr('tired'),c,g.rgb(TIRED)); c=g.mix(g.attr('deep'),c,g.rgb(DEEP))
    T=g.attr('trail'); w=g.math('MULTIPLY',g.math('MAXIMUM',g.math('LESS_THAN',T,wl),g.math('MULTIPLY',g.math('GREATER_THAN',T,5.),g.math('LESS_THAN',T,g.math('ADD',wr,10.)))),g.attr('track')); f=g.math('MULTIPLY_ADD',tone,.17,.90); f=g.math('MULTIPLY_ADD',mott,.10,g.math('SUBTRACT',f,.05)); f=g.math('MULTIPLY',f,g.math('MULTIPLY_ADD',w,-.38,1.))
    g.set(Base_Color=g.scale(c,f),Roughness=g.math('MULTIPLY_ADD',w,-.55,.92),Specular_IOR_Level=.16,Sheen_Weight=.30,Sheen_Roughness=.5,Sheen_Tint=(*mix(SKIN,'#ffffff',.6),1))
    b=g.t.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.60; b.inputs['Distance'].default_value=.0005; g.t.links.new(high,b.inputs['Height']); g.t.links.new(b.outputs[0],g.b.inputs['Normal'])
    return g.m,blush,(wl,wr)

def _water(name,top,low,rim,gloss,rough,milk):
    """clear water without the noise of real refraction: see-through, darker at the top and the rim, light gathered at its lower end (top, low, rim: brightness), a reflection (gloss, rough) and a little scattered light (milk)"""
    g=Nodes(name); n=g.t.nodes; l=g.t.links; n.remove(g.b); z=n.new('ShaderNodeSeparateXYZ'); l.new(g.new('TexCoord',1),z.inputs[0]); h=n.new('ShaderNodeMapRange'); h.interpolation_type='SMOOTHSTEP'; l.new(z.outputs[2],h.inputs[0])
    for i,v in enumerate((-.75,.55,low,top)): h.inputs[i+1].default_value=v
    e=g.math('MULTIPLY_ADD',g.math('POWER',g.new('LayerWeight',1,.30),2.2),rim-1.,1.); t=n.new('ShaderNodeBsdfTransparent'); l.new(g.scale((1.,.985,.97),g.math('MULTIPLY',h.outputs[0],e)),t.inputs[0]); y=n.new('ShaderNodeBsdfGlossy'); y.inputs['Roughness'].default_value=rough; f=n.new('ShaderNodeFresnel'); f.inputs['IOR'].default_value=1.45; m=n.new('ShaderNodeMixShader'); l.new(g.math('MULTIPLY_ADD',f.outputs[0],.9,gloss),m.inputs[0]); d=n.new('ShaderNodeBsdfTranslucent'); d2=n.new('ShaderNodeBsdfDiffuse'); u=n.new('ShaderNodeAddShader'); l.new(d.outputs[0],u.inputs[0]); l.new(d2.outputs[0],u.inputs[1]); q=n.new('ShaderNodeMixShader'); q.inputs[0].default_value=milk; l.new(t.outputs[0],q.inputs[1]); l.new(u.outputs[0],q.inputs[2]); l.new(q.outputs[0],m.inputs[1]); l.new(y.outputs[0],m.inputs[2]); l.new(m.outputs[0],n['Material Output'].inputs[0]); return g.m

# ================= threads and nap that can follow a moving cloth =================
class Cord:
    """many short twisted threads in one object. P: (threads, points, 3) centre lines; move(P) lays them anew"""
    def __init__(s,name,P,r,material,parent,ply=2,seg=6,twist=5.5):
        m,n=P.shape[:2]; s.r=np.broadcast_to(np.asarray(r,float),(m,)); s.ply,s.seg,s.twist=ply,seg,twist; i=np.arange(n-1)[:,None]*seg; j=np.arange(seg); k=(j+1)%seg; f=np.stack([i+j,i+k,i+seg+k,i+seg+j],-1).reshape(-1,4); F=(f[None]+(np.arange(m*ply)*n*seg)[:,None,None]).reshape(-1,4); s.o=mesh(name,s.lay(P),F,material,parent)
    def lay(s,P):
        T=unit(np.gradient(P,axis=1)); a=np.where(np.abs(T[:,:1,2:])<.9,[[[0,0,1.]]],[[[1.,0,0]]])[:,0]; X=[unit(a-T[:,0]*(a*T[:,0]).sum(-1,keepdims=True))]
        for i in range(1,P.shape[1]): v=X[-1]-T[:,i]*(X[-1]*T[:,i]).sum(-1,keepdims=True); X.append(unit(v))
        X=np.stack(X,1); Y=np.cross(T,X); l=np.linalg.norm(np.diff(P,axis=1),axis=-1); L=np.concatenate([l[:,:1]*0,np.cumsum(l,1)],1); r=s.r[:,None]; e=np.clip(.22+np.minimum(L,L[:,-1:]-L)/(1.1*r),0,1); w=(L/(r*s.twist)*2)[:,None]+2*np.pi*np.arange(s.ply)[None,:,None]/s.ply; X,Y=X[:,None],Y[:,None]; C=P[:,None]+(X*np.cos(w)[...,None]+Y*np.sin(w)[...,None])*(r*.5*e)[:,None,:,None]; b=np.arange(s.seg)*2*np.pi/s.seg
        return (C[...,None,:]+(X[...,None,:]*np.cos(b)[:,None]+Y[...,None,:]*np.sin(b)[:,None])*(r*.62*e)[:,None,:,None,None]).reshape(-1,3)
    def move(s,P): d=s.o.data; d.vertices.foreach_set('co',s.lay(P).astype(np.float32).ravel()); d.update()
class Nap:
    """short soft fibres rooted in the faces of a mesh. follow() carries those marked by live(points) along when the mesh has changed"""
    def __init__(s,o,n,L,r,material,seed=0,spread=.6,curl=.9,flow=None,keep=None,live=None,pts=4):
        s.src=o; V,T,N_=surface(o); q=np.random.default_rng(seed); A=np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1); c=V[T].mean(1)
        if keep is not None: A=A*np.clip(keep(c),0,1)
        i=q.choice(len(T),n,p=A/A.sum()); u=q.random((n,2)); u=np.where(u.sum(1,keepdims=True)>1,1-u,u); s.t=T[i]; s.w=np.stack([1-u.sum(1),u[:,0],u[:,1]],1)[:,:,None]; P=(V[s.t]*s.w).sum(1); M=unit((N_[s.t]*s.w).sum(1)); d=M+q.normal(size=(n,3))*spread
        if flow is not None: d=d+(flow(P) if callable(flow) else np.asarray(flow,float))
        d=unit(d); b=q.normal(size=(n,3))*curl; b-=d*(b*d).sum(1)[:,None]*.6; l=(L(P)[:,None] if callable(L) else L)*q.uniform(.4,1.25,(n,1)); t=np.linspace(0,1,pts)[None,:,None]; C=P[:,None]-M[:,None]*r+d[:,None]*l[:,None]*t+b[:,None]*l[:,None]*t*t*.55
        s.C=C.astype(np.float32); c=bpy.data.hair_curves.new(o.name+'_nap'); c.add_curves([pts]*n); c.position_data.foreach_set('vector',s.C.ravel()); a=c.attributes.get('radius') or c.attributes.new('radius','FLOAT','POINT'); a.data.foreach_set('value',np.tile(np.linspace(r,r*.35,pts),n).astype(np.float32)); c.materials.append(material); s.o=link(bpy.data.objects.new(o.name+'_nap',c)); s.o.parent=o; s.n=n; s.o.visible_shadow=s.o.visible_diffuse=False      # down is lit but takes no light away: its shadows would look like dirt
        s.k=np.flatnonzero(live(P)) if live is not None else np.arange(0); s.R=None
        if len(s.k): B,F=s._frame(V,N_); s.R=np.einsum('nij,npj->npi',F,s.C[s.k]-B[:,None])
    def _frame(s,V,N_): t=s.t[s.k]; w=s.w[s.k]; B=(V[t]*w).sum(1); M=unit((N_[t]*w).sum(1)); e=V[t[:,1]]-V[t[:,0]]; e=unit(e-M*(e*M).sum(1,keepdims=True)); return B,np.stack([M,e,np.cross(M,e)],1)
    def follow(s):
        if not len(s.k): return
        me=s.src.data; V=np.empty(len(me.vertices)*3,np.float32); N_=V.copy(); me.vertices.foreach_get('co',V); me.vertices.foreach_get('normal',N_); B,F=s._frame(V.reshape(-1,3),N_.reshape(-1,3)); s.C[s.k]=np.einsum('nij,npi->npj',F,s.R)+B[:,None]; s.o.data.position_data.foreach_set('vector',s.C.ravel()); s.o.data.update_tag()

# ================= the stuffed head: a net of rings around the mouth =================
EYE=np.array([.0455,.1225]); BEAD=.0120; NOSE=.0995; MZ=.0690; SLIT=.0168; FOLD=.0021; LT=.00072; RC=.128
def _form():
    """the shape of the stuffing, still without needlework: a round skull, full cheeks, a small chin"""
    e=sdf.ellipsoid; two=lambda r,c,k,b:sdf.blend(b,e(r,c),e(r,(-c[0],c[1],c[2])),k=k)
    b=sdf.blend(e((.130,.120,.122),(0,.006,.163)),e((.113,.100,.090),(0,-.015,.094)),k=.05); b=sdf.blend(b,e((.078,.060,.052),(0,-.058,.193)),k=.06)
    b=two((.044,.034,.036),(.058,-.063,.073),.035,b); b=sdf.blend(b,e((.036,.026,.018),(0,-.081,.029)),k=.035)
    return sdf.blend(b,e((.0086,.0095,.0082),(0,-.1212,NOSE)),e((.0062,.0076,.0150),(0,-.1146,NOSE+.0125)),k=.013)
class Skin:
    """the cloth of the head. rest state once, then shape(...) moves the net around the mouth"""
    def __init__(s):
        f=s.f=_form(); a=math.atan2(C0[2]-MZ,.114); s.dm=np.array([0,-math.cos(a),-math.sin(a)]); s.up=np.array([0,-math.sin(a),math.cos(a)])
        n=300; nu=np.arange(n)*2*np.pi/n; fine=np.array([.003,.007,.012])            # the net is finer where the seam runs
        nu=np.unique(np.round(np.concatenate([nu,*[c+k*fine for c in (np.pi/2,1.5*np.pi) for k in (-1,1)]]),6)); s.nu=nu; s.nv=len(nu)
        ph=np.radians([-90,-60,-30,0,18,36,54,72,90]); s.ph=ph; be=[FOLD*(1-math.cos(p)) for p in ph[3:]]; d=.00045
        while be[-1]<.030: be.append(be[-1]+d); d=min(d*1.06,.0011)
        while be[-1]<.105: be.append(be[-1]+.0011)
        d=.0012
        while be[-1]<.386: be.append(be[-1]+d); d*=1.07
        be=np.array([0,0,0]+be); s.be=be; s.ni=len(be); mu=np.arcsinh(be/SLIT)[:,None]; E=np.stack([SLIT*np.cosh(mu)*np.cos(nu),SLIT*np.sinh(mu)*np.sin(nu)],-1); s.E=E
        P=s._cast(E.reshape(-1,2)); N_=f.normal(P); s.P0=P.reshape(*E.shape[:2],3); s.N0=N_.reshape(s.P0.shape); g=np.arange(-.086,.0865,.001); s.g=g; G=np.stack(np.meshgrid(g,g,indexing='ij'),-1).reshape(-1,2); T=s._cast(G); M=f.normal(T); s.T=[spline_filter(q.reshape(len(g),len(g)),3) for q in (*T.T,*M.T)]
        s.dist=np.hypot(np.maximum(np.abs(E[...,0])-SLIT,0),E[...,1]); s.dyn=int(np.searchsorted(be,.066)); s.D0=s._needle(s.P0)
        q=np.random.default_rng(9); x,y=E[:s.dyn,:,0],-E[:s.dyn,:,1]; s.pit=np.zeros(x.shape)          # a crumpled chin: irregular little pits, as if threads pulled from inside
        for i in range(5):
            for j in range(-4,5):
                a=(j+.5*(i%2))*.0058+q.normal(0,.0012); b=.0185+.0033*i+q.normal(0,.0007); k=gauss((a/.0165)**2+((b-.0245)/.0068)**2); s.pit-=k*q.uniform(.5,1.)*gauss(((x-a)/q.uniform(.0021,.0030))**2+((y-b)/q.uniform(.0014,.0019))**2)
        s.pit+=.35*gauss((x/.0180)**2+((y-.0245)/.0085)**2); s.V=s.shape()
    def _cast(s,Q):
        r=np.hypot(Q[:,0],Q[:,1]); t=r/RC; k=np.where(r>1e-9,np.sin(t)/np.maximum(r,1e-9),1/RC); d=np.cos(t)[:,None]*s.dm+(k*Q[:,0])[:,None]*np.array([1.,0,0])+(k*Q[:,1])[:,None]*s.up; R=np.full(len(Q),.150)
        for _ in range(12): R-=s.f.distance(C0+d*R[:,None])
        return C0+d*R[:,None]
    def _table(s,Q):
        c=(np.clip(Q,s.g[0],s.g[-1])-s.g[0])/.001; q=[map_coordinates(t,c.reshape(-1,2).T,order=3,prefilter=False).reshape(Q.shape[:-1]) for t in s.T]; return np.stack(q[:3],-1),unit(np.stack(q[3:],-1))
    def _needle(s,P):
        """everything done with needle and thread: how far each point is pulled in (-) or stands out (+)"""
        x,y,z=P[...,0],P[...,1],P[...,2]; front=ss(.02,-.03,y); d=np.zeros(x.shape); X=np.abs(x); ex,ez=X-EYE[0],z-EYE[1]; g=lambda a,x_,rx,z_,rz:a*gauss((x_/rx)**2+(z_/rz)**2)*front
        d-=.0026*gauss((x/.062)**4+((ez-.0055)/.017)**2)*front                                      # the level of the eyes lies a little deeper
        d+=g(-.0052,ex,.0150,ez-.0008,.0122)+g(-.0016,ex+.0165,.005,ez+.0030,.005)                  # eye sockets, their inner corners
        d+=g(.0031,ex,.0143,ez+.0123,.0041)+g(-.0013,ex-.001,.0140,ez+.0222,.0032)+g(.0008,ex-.001,.0140,ez+.0277,.0035)      # lower lids, tired little bags
        d+=g(-.0012,X-.0092,.0032,z-NOSE+.0030,.0034)+g(-.0008,X-.0125,.0045,z-NOSE-.0055,.007)+g(-.0010,X-.0041,.0018,z-NOSE+.0074,.0014)      # pinched nose, two shy stitches for the nostrils
        r=np.random.default_rng(4); w=np.zeros(x.shape)
        for lo,hi,am,m in ((28,55,.00030,9),(80,150,.00007,22)):
            for _ in range(m): k=r.normal(size=3); k*=r.uniform(lo,hi)/np.linalg.norm(k); w+=am*np.sin(P@k+r.uniform(0,6.28))
        d+=w                                                                                        # wool stuffing is never quite even
        rn=np.hypot(x,y-.010); a=np.arctan2(x,-(y-.010)); c=ss(.066,.036,rn)*ss(.06,.02,z); d+=.0013*c*np.sin(a*19+1.5*np.sin(a*3))-.0025*ss(.040,.030,rn)*ss(.06,.02,z)      # gathers at the neck
        line=gauss((x/.0011)**2)*ss(.4,-.2,y/.122); t=np.arctan2(z-.145,-y)*.13; d-=line*(.0009+.00022*np.sin(t*2*np.pi/.0042))*np.where(np.abs(z-NOSE)<.012,.5,1.)       # the seam over the middle
        d+=.00030*gauss(((X-.0032)/.0018)**2)*np.sin(t*2*np.pi/.0042+np.where(x>0,0,2.))*ss(.3,-.2,y/.122)
        return d
    def shape(s,w=SLIT,hu=0.,hl=0.,eu=1.,el=1.,push=0.,mood=0.,jaw=0.,cry=0.,pull=0.,pin=1.,drop=0.):
        """w: half width of the opening, hu/hl: how far the lips move up and down, eu/el: 1 round .. 1.5 pointed corners, push: lips forward, mood: corners,
        jaw: chin down, cry: chin crumples, pull: cheeks lifted, pin: how deep the corners are pulled in, drop: how far the corners sink with the lower lip. metres, except mood, jaw, cry, pin, drop, eu, el"""
        n=s.dyn; nu=s.nu; co,si=np.cos(nu),np.sin(nu); E=s.E[:n]; D=s.dist[:n]; ax,ay=np.abs(E[...,0]),E[...,1]; up=ss(-.35,.35,si); a=np.abs(si); X=np.abs(co); M0=s.N0[:n]
        cor=((.0060 if mood<0 else .0044)*mood*min(1.,max(.45,w/.0145))-.0011)*(X**2.1-.30)-.0005*np.exp(-(w*co/.0045)**2)+.0005*co*(co<0)             # the line of the mouth; she is not quite even
        K=np.stack([w*co,cor-drop*hl+np.where(si>0,(hu+drop*hl)*a**eu,-(1-drop)*hl*a**el)],-1); dK=K-np.stack([SLIT*co,0*co],-1)
        Lv=.050+(.024-.050)*up; fv=.5+.5*np.cos(np.pi*np.clip(D/Lv,0,1)); fh=.5+.5*np.cos(np.pi*np.clip(D/.036,0,1)); P,M=s._table(E+np.stack([dK[:,0]*fh,dK[:,1]*fv],-1))
        rf=FOLD*(a**.85*.9+.1); e=np.clip(D/rf,0,1); d=s.D0[:n]-rf*(1-np.sqrt(np.clip(1-(1-e)**2,0,1))); d+=.0021*np.exp(-((D-.0046)/.0044)**2)*(1.-.15*up)*ss(0,.0052,np.abs(ay))          # soft padded lips
        cx=np.hypot(ax-SLIT,ay); d-=pin*.0021*np.exp(-(cx/.0044)**2)*(1+.5*abs(mood)); d+=pin*.0009*np.exp(-((cx-.0085)/.0035)**2)*(ax>SLIT)     # corners pulled in by a stitch
        d+=push*np.exp(-(D/.0155)**2)-push*.25*np.exp(-((D-.034)/.012)**2)*(1-.5*up); d+=jaw*.0050*np.exp(-((-ay-.044)/.020)**2-(ax/.045)**2); d+=pull*np.exp(-((ax-.047)/.016)**2-((ay-.020)/.014)**2)
        x=E[...,0]; d+=cry*(.0016*np.exp(-((-ay-.0075)/.005)**2-(x/.016)**2)-.0016*np.exp(-((-ay-.0165)/.0040)**2-(x/.018)**2)+.0030*s.pit)
        out=P+M*d[...,None]; ed=unit(np.gradient(out[3],axis=0)); inn=np.cross(M[3],ed); inn*=np.sign(((out[3].mean(0)-out[3])*inn).sum(-1).mean())          # the turned-in edge: behind the fold the cloth goes back into the head
        for i in range(3): out[i]=out[3]-inn*(rf*(1-math.cos(s.ph[i])))[:,None]*1.2-M[3]*(rf*math.sin(-s.ph[i])+.0006*(3-i))[:,None]
        V=s.P0+s.N0*s.D0[...,None]; V[:n]=out; s.M=M; return V
    def faces(s):
        i=np.arange(s.ni-1)[:,None]*s.nv; j=np.arange(s.nv); k=(j+1)%s.nv; F=np.stack([i+j,i+k,i+s.nv+k,i+s.nv+j],-1).reshape(-1,4)[:,::-1]; last=(s.ni-1)*s.nv; return F,np.stack([last+j,last+k,np.full(s.nv,s.ni*s.nv)],-1)[:,::-1]
    def uv(s,P,side):
        """jersey laid on the head in two halves (seam in the middle), loops running down"""
        d=P-C0; a=np.arctan2(d[:,0],-d[:,1]); a=np.where(side>0,np.where(a<-.5,a+2*np.pi,a),np.where(a>.5,a-2*np.pi,a)); h=np.arctan2(d[:,2],np.hypot(d[:,0],d[:,1]))*.135; u=a*.122; t=.055*side; return np.stack([(u*math.cos(.055)+h*t)/TILE,(h*math.cos(.055)-u*t)/TILE],-1)

# ================= yarn hair: laid on the head strand by strand, pushed apart, then cut =================
YARN=.0023
def _groom(f,seed=11,n=600):
    """centre lines of all strands: list of (k,3) arrays. f: distance function of the head"""
    r=np.random.default_rng(seed); K=unit(np.array([-.10,.34,.93])); i=np.arange(4000)+.5; z=1-2*i/4000; a=np.pi*(1+5**.5)*i; u=unit(np.stack([np.cos(a)*np.sqrt(1-z*z),np.sin(a)*np.sqrt(1-z*z),z],1)+r.normal(size=(4000,3))*.03)
    psi=np.degrees(np.arctan2(u[:,0],-u[:,1])); lam=np.degrees(np.arcsin(u[:,2])); line=np.interp(np.abs(psi),[0,30,52,66,80,95,110,140,180],[37,35,28,13,2,-6,-23,-39,-43]); k=lam>line; u,psi=u[k],psi[k]; w=1.+2.2*ss(.70,.97,u@K)+1.3*(np.abs(psi)<50)-.55*((psi>45)&(psi<112))+1.1*((np.abs(psi)>125)&(u@K<.05)); u=u[r.choice(len(u),n,replace=False,p=w/w.sum())]; m=len(u)
    # how high a strand lies: every row of roots it passes lifts it a little
    c0=u@K; R=np.full(m,.15)
    for _ in range(14): R-=f(C0+u*R[:,None])
    h=.005; dens=m/.128*2*YARN*.135*.80; ph=r.uniform(0,6.28,(m,4)); am=r.lognormal(-.25,.5,m)*.16*np.where(r.random(m)<.14,2.4,1.); lam_=r.uniform(.045,.10,(m,2)); lift=r.normal(0,.0006,m)
    g=lambda q:unit(np.stack([f(q+e)-f(q-e) for e in np.eye(3)*2e-4],-1)); wild=r.random(m)<.09; top=c0>.965; b=r.uniform(0,2*np.pi,m); e1=unit(np.cross(K,[1.,0,0])); e2=np.cross(K,e1); go=np.cos(b)[:,None]*e1+np.sin(b)[:,None]*e2; q=np.where(top[:,None],unit(K-go*r.uniform(.06,.17,m)[:,None]),u); R=np.full(m,.15)
    for _ in range(14): R-=f(C0+q*R[:,None])
    p=C0+q*(R+YARN)[:,None]; P=[p]; c0=np.where(top,1.02,c0); curl=np.where(wild,r.normal(0,.55,m),r.normal(0,.10,m))
    for k in range(1,90):
        q=p-C0; v=unit(q); c=v@K; d=unit(v*c[:,None]-K); d=np.where(top[:,None],unit(d*ss(.035,.075,k*h)+unit(go-v*(go*v).sum(1,keepdims=True))*(1-ss(.035,.075,k*h))),d); hang=ss(.172,.118,p[:,2])[:,None]; d=unit(d*(1-hang)+np.array([0,0,-1.])*hang); N_=g(p); side=np.cross(d,N_); s_=k*h
        # her left side is combed behind the ear
        ps=np.degrees(np.arctan2(q[:,0],-q[:,1])); w=ss(.240,.180,p[:,2])*((ps>42)&(ps<114)); goal=np.interp(ps,[42,114],[111,123]); t=unit(np.cross(np.array([0,0,1.]),q)); d=unit(d+t*(np.clip((goal-ps)/15,0,2.2)*w)[:,None])
        lat=am*(np.sin(2*np.pi*s_/lam_[:,0]+ph[:,0])+.6*np.sin(2*np.pi*s_/lam_[:,1]*.6+ph[:,1])); out=.10*am*np.sin(2*np.pi*s_/lam_[:,1]+ph[:,2]); rad=unit(q*np.array([1,1,0.])); low=ss(.105,.02,p[:,2]); d=unit(d+side*lat[:,None]+N_*out[:,None]-rad*(low*(.20-curl))[:,None]); p=p+d*h
        c=np.clip(unit(p-C0)@K,-1,1); off=YARN+np.clip(dens*(c0-c)/np.sqrt(1-c*c+1e-3),0,2.6)*2*YARN*.85+lift+.0055*wild*ss(0,.06,s_); e=off-f(p); e=np.where(hang[:,0]>.35,np.maximum(e,0),e); p=p+g(p)*e[:,None]; P.append(p)
    X=np.stack(P,1); L=X.shape[1]; T0=X.copy()
    for it in range(34):          # strands push each other apart, stay outside the head, keep their length
        t=r.random(); Y=X[:,:-1]*(1-t)+X[:,1:]*t; live=(Y[...,2]>-.01); idx=np.flatnonzero(live.ravel()); y=Y.reshape(-1,3)[idx]; q=cKDTree(y).query_pairs(2*YARN*.96,output_type='ndarray'); a,b=idx[q[:,0]],idx[q[:,1]]; sa,sb=a//(L-1),b//(L-1); k=sa!=sb; a,b=a[k],b[k]; D=Y.reshape(-1,3)[a]-Y.reshape(-1,3)[b]; l=np.linalg.norm(D,axis=1)+1e-9; D*=((2*YARN*.96-l)/l*.32)[:,None]; M=np.zeros((Y.shape[0]*Y.shape[1],3)); C=np.full(len(M),1e-9)
        for v,j in ((D,a),(-D,b)):
            for c in range(3): M[:,c]+=np.bincount(j,v[:,c],len(M))
            C+=np.bincount(j,minlength=len(M))
        M=(M/np.maximum(C,1)[:,None]).reshape(Y.shape); X[:,:-1]+=M*(1-t); X[:,1:]+=M*t; X[:,1:-1]+=.16*((X[:,2:]+X[:,:-2])/2-X[:,1:-1]); X+=.03*(T0-X)
        if it%3==2: e=f(X.reshape(-1,3)).reshape(X.shape[:2]); k=e<YARN*.95; X[k]+=g(X[k])*(YARN*.95-e[k])[:,None]
        X[:,0]=T0[:,0]
        for _ in range(2):
            D=X[:,1:]-X[:,:-1]; l=np.linalg.norm(D,axis=-1,keepdims=True); D*=(l-h)/l*.5; X[:,:-1]+=D; X[:,1:]-=D; X[:,0]=T0[:,0]
    # the scissors: her mother cut the bob, she cut the fringe herself, snip by snip
    O=[]; snips=[(-.090,.166,.10),(-.062,.176,-.12),(-.034,.171,.22),(-.010,.181,-.05),(.012,.192,-.30),(.031,.179,.18),(.056,.185,-.10),(.080,.173,-.2)]
    for q in X:
        ps=np.degrees(np.arctan2(q[:,0],-(q[:,1]))); k=np.argmax(q[:,2]<.205) if (q[:,2]<.205).any() else L-1; fr=abs(ps[k])<49 and q[0,2]>.19 and q[k,1]<0
        if fr: j=max(range(len(snips)),key=lambda i:-abs(snips[i][0]+.012-q[k,0])); x0,zz,sl=snips[j]; cut=zz+sl*(q[k,0]-x0-.012)+r.normal(0,.0011)
        else: a=math.radians(ps[min(k+20,L-1)]); cut=.026+.005*math.cos(a)+.0024*math.sin(5*a+1)+.0018*math.sin(11*a)+r.normal(0,.0028)+(r.uniform(-.012,.014) if r.random()<.10 else 0)
        i=np.flatnonzero(q[:,2]<cut); i=i[i>1]; e=i[0] if len(i) else L-1; w=(q[e-1,2]-cut)/(q[e-1,2]-q[e,2]+1e-9); O.append(np.vstack([q[:e],q[e-1]+(q[e]-q[e-1])*np.clip(w,.05,1)]))
    return O
def _loose(f,seed=8,n=11):
    """single thin plies that have come loose and stand off: they catch the light from behind"""
    r=np.random.default_rng(seed); O=[]
    for i in range(n):
        a=r.uniform(-np.pi,np.pi); e=r.uniform(.55,1.35) if i<n*.6 else r.uniform(-.1,.5); a=a if e>.8 else np.sign(a)*(1.95+abs(a)*.35)      # low down only behind the ears: across the cheek they would look like scratches
        u=np.array([math.cos(e)*math.sin(a),-math.cos(e)*math.cos(a),math.sin(e)]); R=.15
        for _ in range(12): R-=f((C0+u*R)[None])[0]
        t=unit(np.cross(u,r.normal(size=3))+np.array([0,0,-.5*(e<.5)])); L=r.uniform(.045,.095); s_=np.linspace(0,1,16)[:,None]; H=r.uniform(.005,.014); O.append(C0+u*(R+.008)+u*H*np.sin(np.pi*np.minimum(1,s_*r.uniform(.75,1.05)))+t*L*s_+np.array([0,0,-1.])*r.uniform(.006,.022)*s_**2.2+np.cross(u,t)*.004*np.sin(s_*r.uniform(3,8)+i))
    return O
class Yarn:
    """strands (list of lines) as twisted yarn made of curves: every ply is one long thick hair. A: centre lines at rest, bend(A) lays them along others"""
    def __init__(s,name,S,r,material,parent,ply=3,twist=3.4,step=.0021,seed=2):
        q=np.random.default_rng(seed); P=[]; n=[]; s.step,s.twist,s.ply=step,twist,ply
        for l in S:
            L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(l,axis=0),axis=1))]); m=max(5,int(L[-1]/step)); t=np.linspace(0,L[-1],m); c=np.stack([np.interp(t,L,l[:,k]) for k in range(3)],1); c[1:-1]=(c[:-2]+2*c[1:-1]+c[2:])/4; P.append(c); n.append(m)
        N_=max(n); m=len(S); s.A=np.stack([np.vstack([c,np.repeat(c[-1:],N_-len(c),0)]) for c in P]); s.ok=np.arange(N_)[None]<np.array(n)[:,None]; s.rr=r*q.uniform(.86,1.12,m)[:,None]; s.ph=q.uniform(0,6.28,m)[:,None]; C,R=s.lay(s.A); c=bpy.data.hair_curves.new(name); c.add_curves(n*ply); c.position_data.foreach_set('vector',C); a=c.attributes.get('radius') or c.attributes.new('radius','FLOAT','POINT'); a.data.foreach_set('value',R); c.materials.append(material); s.o=link(bpy.data.objects.new(name,c),parent)
    def lay(s,A):
        ok=s.ok; T=np.gradient(A,axis=1); T=unit(np.where(ok[...,None],T,0)+1e-12); a=np.where(np.abs(T[:,:1,2:])<.9,[[[0,0,1.]]],[[[1.,0,0]]])[:,0]; X=[unit(a-T[:,0]*(a*T[:,0]).sum(-1,keepdims=True))]
        for i in range(1,A.shape[1]): X.append(unit(X[-1]-T[:,i]*(X[-1]*T[:,i]).sum(-1,keepdims=True)+1e-12))
        X=np.stack(X,1); Y=np.cross(T,X); rr=s.rr; w=np.arange(A.shape[1])[None]*s.step/(rr*s.twist)*2+s.ph; C=[]; R=[]
        for k in range(s.ply): b=w+2*np.pi*k/s.ply; C.append((A+(X*np.cos(b)[...,None]+Y*np.sin(b)[...,None])*(rr*.56)[...,None])[ok]); R.append((rr*.60*(1+.10*np.sin(b*3.1+s.ph*5)))[ok])
        return np.vstack(C).astype(np.float32).ravel(),np.concatenate(R).astype(np.float32)
    def bend(s,A): s.o.data.position_data.foreach_set('vector',s.lay(A)[0]); s.o.data.update_tag()
def _fuzz(name,S,n,L,r,material,parent,seed=6,out=YARN*.8):
    """the loose fibres of the yarn"""
    q=np.random.default_rng(seed); A=np.vstack([l[:-1] for l in S]); D=np.vstack([np.diff(l,axis=0) for l in S]); w=np.linalg.norm(D,axis=1); i=q.choice(len(A),n,p=w/w.sum()); T=unit(D[i]); v=q.normal(size=(n,3)); v=unit(v-T*(v*T).sum(1,keepdims=True)); P=A[i]+D[i]*q.random((n,1))+v*out; d=unit(v*q.uniform(.3,1.1,(n,1))+T*q.normal(0,.9,(n,1))+q.normal(size=(n,3))*.25); b=q.normal(size=(n,3))*.5; l=L*q.uniform(.35,1.3,(n,1)); t=np.linspace(0,1,4)[None,:,None]; C=P[:,None]+d[:,None]*l[:,None]*t+b[:,None]*l[:,None]*t*t*.5
    c=bpy.data.hair_curves.new(name); c.add_curves([4]*n); c.position_data.foreach_set('vector',C.astype(np.float32).ravel()); a=c.attributes.get('radius') or c.attributes.new('radius','FLOAT','POINT'); a.data.foreach_set('value',np.tile(np.linspace(r,r*.4,4),n).astype(np.float32)); c.materials.append(material); return link(bpy.data.objects.new(name,c),parent),C
def _wool_black(name='yarn_b',color=HAIR,rough=.74,spec=.19,sheen=.40):
    """matt black wool; fine lighter and darker fibres run slanting round every ply"""
    g=Nodes(name); n=g.t.nodes; l=g.t.links; h=n.new('ShaderNodeHairInfo').outputs; ge=n.new('ShaderNodeNewGeometry').outputs; v=lambda op,a,b,o:(lambda q:(setattr(q,'operation',op),l.new(a,q.inputs[0]),l.new(b,q.inputs[1]),q.outputs[o])[-1])(n.new('ShaderNodeVectorMath'))
    side=v('DOT_PRODUCT',ge['Normal'],v('CROSS_PRODUCT',h['Tangent Normal'],ge['Tangent'],0),1); s_=g.math('MULTIPLY',h['Intercept'],h['Length']); t=g.math('ADD',g.math('MULTIPLY_ADD',side,8.5,g.math('MULTIPLY',s_,1500.)),g.math('MULTIPLY',h['Random'],40.)); f=g.math('ADD',g.math('SINE',t),g.math('MULTIPLY',g.math('SINE',g.math('MULTIPLY_ADD',side,19.,g.math('MULTIPLY',s_,2310.))),.6)); f=g.math('MULTIPLY_ADD',f,.36,1.)
    g.set(Base_Color=g.scale(g.rgb(color),g.math('MULTIPLY',f,g.math('MULTIPLY_ADD',h['Random'],.8,.6))),Roughness=rough,Specular_IOR_Level=g.math('MULTIPLY',f,spec),Sheen_Weight=g.math('MULTIPLY',f,sheen),Sheen_Roughness=.35,Sheen_Tint=(*lin('#5d5864'),1)); return g.m

# ================= the head as a puppet =================
#           half width, up, down, corners round..pointed (up, down), push, jaw, pinned corners, corners sink, teeth down
MOUTHS=dict(M=(.0168,.0000,.0000,1.00,1.00,.0000,0.0,1.0,.00,0.),
            A=(.0150,.0048,.0190,0.80,0.90,.0010,1.0,.70,.30,1.),
            E=(.0184,.0044,.0094,0.80,0.85,.0005,.45,.95,.24,1.),
            I=(.0204,.0035,.0043,0.75,0.80,.0000,.15,1.1,.15,1.),
            O=(.0100,.0076,.0112,0.95,0.95,.0055,.50,.35,.20,0.),
            U=(.0060,.0042,.0055,0.95,0.95,.0090,.20,.25,.10,0.))
#      where on the head, how wide, from which length on it starts .. is complete, where it wants to go
TUFTS=[((.30,-.80,.55),.09,.02,.05,(.75,-.70,.60)),((-.50,-.60,.62),.05,.03,.07,(-.75,-.45,.50)),((-.10,.40,.92),.022,.004,.03,(-.85,.10,.95)),((.25,.30,.92),.018,.01,.04,(.80,.35,.55)),((-.95,-.05,.0),.16,.07,.12,(-1.4,-.15,.45)),((.62,.75,-.1),.16,.08,.13,(1.1,.75,.35)),((-.45,.88,.0),.10,.07,.12,(-.7,1.2,.45))]
class Girl(Puppet):
    """see girl_head"""
    def __init__(s,parent=None,loc=(0,0,0),rot=(0,0,0),fuzz=1.):
        super().__init__('girl_b',parent,loc,rot); s.many=lambda n:max(40,int(n*fuzz)); s._on={}; s.h=s.joint('head'); s._cloth(); s._neck(); s._mouth(); s._eyes(); s._brows(); s._mole(); s._tears(); s.ear=s._ear(); s._hair(); s.face()
    def on(s,x,z,lift=0.):
        """point on the skin (rest shape) in front of (x,z), lifted by so many metres; and its normal"""
        p,n,_,_=s.bvh.ray_cast(Vector((x,-.3,z)),Vector((0,1,0))); n=np.array(n); n=n if n[1]<0 else -n; return np.array(p)+n*lift,n
    # ---- cloth
    def _cloth(s):
        k=s.skin=Skin(); m,s._blush,s._wet=_skin(); s.mskin=m; F,cap=k.faces(); pole=k.P0[-1].mean(0)[None]; rest=np.vstack([k.P0.reshape(-1,3),pole]); V=np.vstack([k.V.reshape(-1,3),pole]); s.path=s._path(); o=s.add('skin',mesh('skin',V,(F,cap),m,s.h,attrs=s._marks(rest)))
        fr=F[V[F].mean(1)[:,1]<.01]; s.bvh=BVHTree.FromPolygons(V.tolist(),fr.tolist()); L=np.empty(len(o.data.loops),np.int32); o.data.loops.foreach_get('vertex_index',L); nx=np.append(k.nu[1:],k.nu[0]+2*np.pi); side=np.where(np.cos((k.nu+nx)/2)>0,1.,-1.); q=o.data.uv_layers.new(name='UVMap'); q.data.foreach_set('uv',k.uv(rest[L],np.concatenate([np.repeat(np.tile(side,k.ni-1),4),np.repeat(side,3)])).astype(np.float32).ravel())
        s.mnap=fibre(mix(SKIN,'#ffffff',.12),.25,.35); bare=lambda P:ss(.235,.205,P[:,2])*ss(.07,.03,P[:,1])*(1-.93*gauss(((np.abs(P[:,0])-EYE[0])/.0138)**4+((P[:,2]-EYE[1])/.0128)**4)*(P[:,1]<0))*(1-.97*gauss((P[:,0]/.0196)**6+((P[:,2]-MZ)/.0045)**4)*(P[:,1]<0))*(1+1.6*gauss((np.linalg.norm(P-k.P0[0].mean(0),axis=1)/.045)**4))
        s.nap=Nap(o,s.many(30000),.0021,.000075,s.mnap,1,spread=.75,curl=1.1,flow=(0,0,-.35),keep=bare,live=lambda P:np.linalg.norm(P-k.P0[0].mean(0),axis=1)<.074)
    def _path(s):
        """the way a tear takes down the cheek"""
        return bez([(.0415,.1114),(.0422,.104),(.0460,.092),(.0488,.078),(.0472,.063),(.0440,.048)],64)
    def _marks(s,P):
        x,y,z=P.T; X=np.abs(x); f=ss(.0,-.05,y); g=lambda cx,cz,rx,rz:gauss(((X-cx)/rx)**2+((z-cz)/rz)**2)*f
        lip=np.append(np.exp(-(s.skin.dist/.0050)**2).ravel(),0); blush=np.clip(.95*g(.066,.084,.024,.018)+.36*g(0,NOSE-.001,.012,.010)+.12*g(0,.028,.03,.012),0,1); tired=.30*g(EYE[0],EYE[1]-.0195,.0150,.0050)+.14*g(EYE[0]-.0135,EYE[1]-.0085,.006,.008); deep=.34*g(EYE[0],EYE[1],.017,.014)+.18*gauss((x/.0012)**2)*f+.35*ss(.05,.03,np.hypot(x,y-.01))*ss(.06,.02,z)
        d,i=cKDTree(s.path).query(np.stack([X,z],1)); tr,tk=i/(len(s.path)-1.),ss(.0034,.0014,d)*f; rim=gauss(((X-EYE[0])/.0133)**4+((z-EYE[1]+.0126+((X-EYE[0])/.0133)**2*-.0043)/.0033)**2)*f; k=rim>tk; tr=np.where(k,-.5,tr); tk=np.where(k,rim,tk); return dict(lips=lip,blush=blush,tired=np.clip(tired,0,1),deep=np.clip(deep,0,1),trail=np.where(y<0,tr+np.where(x<0,10,0),99.),track=tk)
    def _neck(s):
        """a short stuffed neck, gathered and tied with a thread; it reaches down into the collar"""
        t=np.linspace(0,1,15); z=.024-.052*t; a=np.arange(96)*2*np.pi/96; r=.0305+.0045*(1-t)**3+.0025*t**2-.0030*np.exp(-((z+.004)/.0022)**2); g=.0009*np.sin(19*a[None]+.8*np.sin(3*a[None]))*np.exp(-((z[:,None]+.004)/.012)**2); R=r[:,None]+g; V=np.stack([R*np.sin(a),.010-R*.96*np.cos(a),z[:,None]+0*a],-1).reshape(-1,3); i=np.arange(14)[:,None]*96; j=np.arange(96); k=(j+1)%96
        s.add('neck',mesh('neck',V,np.stack([i+j,i+k,i+96+k,i+96+j],-1).reshape(-1,4)[:,::-1],s.mskin,s.h,attrs=dict(deep=.30*np.exp(-((V[:,2]+.004)/.004)**2)+.12,trail=np.full(len(V),99.)),uv=np.stack([np.tile(a*.031/TILE,15),V[:,2]/TILE],-1))); b=np.linspace(0,2*np.pi*1.94,120); Cord('tie',np.stack([.0288*np.sin(b),.010-.0277*np.cos(b),-.0050+.0013*b/6.3+.0003*np.sin(5*b)],-1)[None],.00085,mat('wool',mix(SKIN,DEEP,.55),scale=30.,bump=.3,tone=.3),s.h,twist=2.6)
    # ---- mouth
    def _mouth(s):
        k=s.skin; c=k.P0[0].mean(0); n=k.N0[0].mean(0); s.joint('mouth','head',tuple(c),(math.degrees(math.atan2(-n[2],-n[1])),0,0)); m=s.j['mouth']; dark=mat('wool','#451619',scale=14.,sheen=.15); v=np.linspace(0,1,11)[:,None]; u=np.linspace(0,2*np.pi,33)[:-1]; a=v*np.pi/2; r=np.cos(a)**.6
        B=np.stack([0.0245*r*np.cos(u),.0062+.027*np.sin(a)+0*u,.0225*r*np.sin(u)-.006],-1).reshape(-1,3); i=np.arange(10)[:,None]*32; j=np.arange(32); w=(j+1)%32; s.joint('bag','mouth'); s.add('bag',mesh('bag',B,np.stack([i+j,i+w,i+32+w,i+32+j],-1).reshape(-1,4),dark,s.j['bag']))
        s.joint('teeth','mouth'); white=mat('wool','#efe2c8',scale=22.,bump=.5,tone=.2); y=lambda x:.0036+x*x*11          # one front tooth is missing: she is seven
        T=[sdf.rounded_box((w/2,.0023,h/2),.0022,(x,y(x),.0062-h/2)).rotated((0,t,0)) for x,w,h,t in ((-.0037,.0064,.0086,3),(.0097,.0052,.0078,-4),(-.0099,.0053,.0079,2),(-.0152,.0046,.0070,-2),(.0149,.0046,.0070,2))]; s.add('teeth',solid('teeth',sdf.blend(*T,k=.0003),white,.0008,s.j['teeth'])); s.add('gum',solid('gum',sdf.spline_tube([(x,y(x)+.0010,.0088+.6*abs(x)) for x in np.linspace(-.020,.020,7)],.0038),mat('wool','#a45a55',scale=20.),.0014,s.j['teeth']))
        s.joint('tongue','mouth'); t=s.add('tongue',solid('tongue',sdf.subtract(sdf.ellipsoid((.0138,.0160,.0066),(0,.0215,-.001)),sdf.capsule((0,.004,.0085),(0,.030,.0085),.0034),k=.005),mat('wool','#b0625c',scale=18.,bump=.5),.0012,s.j['tongue'])); fluff(t,s.many(900),.0016,.00010,'#b96c65',3,spread=.7)
        s.mthread=mat('wool',THREAD,scale=30.,bump=.3,tone=.3); s.lips=Cord('lips',s._lipline(k.V),LT,s.mthread,s.h,twist=1.9)
    def _lipline(s,V):
        """back stitches along both lips: nine above, nine below"""
        k=s.skin; O=[]; M=k.M[6]
        for lo,hi,ring in ((.06,np.pi-.06,6),(np.pi+.06,2*np.pi-.06,5)):
            i=np.flatnonzero((k.nu>=lo)&(k.nu<=hi)); P=V[ring][i]; n=M[i]; L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]); m=9; t=np.linspace(0,1,13)
            for q in range(m): a=(q+(t*.94+.03))/m*L[-1]; p=np.stack([np.interp(a,L,P[:,c]) for c in range(3)],1); nn=np.stack([np.interp(a,L,n[:,c]) for c in range(3)],1); O.append(p+nn*(LT*(-.9+1.9*np.sin(np.pi*t)**.4))[:,None])
        return np.array(O)
    # ---- eyes
    def _eyes(s):
        s.rim={}; s.lid={}; s.lnap={}; dark=mat('wool','#1c100d',scale=30.,bump=.3,tone=.3)
        for k,d in (('L',1),('R',-1)):
            p,_=s.skin.f.raycast((d*EYE[0],-.25,EYE[1]),(0,1,0)); n=s.skin.f.normal(p)[0]; z=math.degrees(math.atan2(n[0],-n[1]))*.75; e=s.joint('eye'+k,'head',tuple(p[0]-n*.0054),(0,0,z)); s.add('bead'+k,ball('bead',(BEAD,BEAD*.86,BEAD),plastic('#060505',.12,.0,spec=.34),e,seg=36)); V,F,uv=s._lid(d,0,0,0); s.lid[k]=s.add('lid'+k,mesh('lid',V,F,s.mskin,e,attrs=dict(deep=np.full(len(V),.10),tired=np.full(len(V),.22),trail=np.full(len(V),99.)),uv=uv)); s.rim[k]=Cord('rim',s._rim(d,0,0)[None],.00078,dark,e)
            m=7; a=np.radians(np.linspace(-50,50,m)); q=np.array(e.matrix_basis); S=[]          # the lid is sewn on with small stitches
            for t in a:
                w=s._shell(np.array([t]),np.array([math.radians(63)]))[0]; g=q[:3,:3]@w+q[:3,3]; g2,nn=s.on(g[0]+d*.0+.0006*math.sin(9*t),g[2]+.0030); g1=g+nn*.0002; c=np.linspace(0,1,7)[:,None]; S.append(g1*(1-c)+g2*c+nn*(.0011*np.sin(np.pi*c)-.0004))
            Cord('hem',np.array(S),.00038,mat('wool',mix(SKIN,DEEP,.38),scale=30.,bump=.3,tone=.3),s.h)
            s.lnap[k]=Nap(s.lid[k],s.many(420),.0017,.00008,s.mnap,5,spread=.6,live=lambda P:P[:,0]<9)
    def _shell(s,az,el,R=1.): a=BEAD*1.125*R; return np.stack([a*1.13*np.sin(az),-a*.93*np.cos(az)*np.cos(el),a*np.cos(az)*np.sin(el)],-1)
    def _edge(s,c,gy): return math.radians(52-93*c+13*gy*(1-c))
    def _lid(s,d,c,gy,tilt):
        """the upper lid: a visor of cloth around the bead. c: 0 open .. 1 closed"""
        e=s._edge(c,gy); az=np.radians(np.linspace(-90,90,31)); t=np.concatenate([[.09,.0,-.030],np.linspace(0,1,13)**1.15]); el=e+(math.radians(128)-e)*np.clip(t,-1,1); R=np.concatenate([[.885,.885,.94],[.985],np.ones(12)]); A,E=np.meshgrid(az,el); V=s._shell(A,E)*np.repeat(R[:,None],31,1)[...,None]; b=math.radians(-tilt*d); q=np.array([[math.cos(b),0,math.sin(b)],[0,1,0],[-math.sin(b),0,math.cos(b)]]); V=(V@q.T).reshape(-1,3)
        i=np.arange(len(t)-1)[:,None]*31; j=np.arange(30); F=np.stack([i+j,i+j+1,i+32+j,i+31+j],-1).reshape(-1,4); uv=np.stack([A*BEAD*1.2/TILE+.3*d,E*BEAD*1.12/TILE],-1).reshape(-1,2); s._q=q; return V,F,uv
    def _rim(s,d,c,gy,tilt=0.):
        e=s._edge(c,gy); az=np.radians(np.linspace(-80,83,36)*d); V=s._shell(az,np.full(36,e-.03),1.015); b=math.radians(-tilt*d); q=np.array([[math.cos(b),0,math.sin(b)],[0,1,0],[-math.sin(b),0,math.cos(b)]]); return V@q.T
    # ---- brows
    def _brows(s):
        s.brow={}
        for k,d in (('L',1),('R',-1)): s.brow[k]=Cord('brow',s._brow(d,0,0),.00100,mat('wool','#17110f',scale=30.,bump=.3,tone=.3),s.h,twist=2.6)
    def _brow(s,d,up,ang):
        """eleven slanting stitches, thick near the nose, thin outside"""
        r=np.random.default_rng(31+d); O=[]; m=11; x0,z0=EYE[0]-.0010,EYE[1]+.0248+.0070*up; a=-math.radians(24*ang+2.5); t=np.linspace(0,1,7)
        for i in range(m):
            u=-1+2*i/(m-1); lx=u*.0152; lz=.0014*(1-u*u)-.0006*u+.0018*max(0,ang)*max(0,-u)**2; j=r.normal(0,1,4); sl=math.radians(30-26*(u+1)/2+4*j[0]); h=.0040*(1+.10*j[1]); c=np.array([lx+j[2]*.0003,lz+j[3]*.0003+.0006*(-1)**i*(1-u)/2]); v=np.array([math.cos(sl),math.sin(sl)*(1-1.6*max(0,u))])*h; q=c+v*(2*t[:,None]-1); X=x0+q[:,0]*math.cos(a)-q[:,1]*math.sin(a); Z=z0+q[:,0]*math.sin(a)+q[:,1]*math.cos(a)
            O.append([s.on(d*x,z,.00100*(-.5+1.6*math.sin(math.pi*w)**.5))[0] for x,z,w in zip(X,Z,t)])
        return np.array(O)
    def _mole(s):
        """a tiny knot of brown thread under her right eye"""
        c,n=s.on(-.0575,.1005,.0004); u=unit(np.cross([0,0,1.],n)); v=np.cross(n,u); t=np.linspace(0,1,34)[:,None]; a=t*2*np.pi*2.6; s.add('mole',Cord('mole',(c+(u*np.cos(a)+v*np.sin(a))*(.00085-.00055*t)+n*(.0003+.0010*t))[None],.00055,mat('wool','#4b2a1f',scale=30.,bump=.3,tone=.3),s.h,twist=3.).o)
    # ---- tears
    def _tears(s):
        g,edge=_water('drop_b',.84,1.75,.74,.05,.09,.05),_water('wet_b',1.05,1.35,1.,.16,.14,.13); s.tear={}
        for k,d in (('L',1),('R',-1)):
            e=s.j['eye'+k]; q=np.array(e.matrix_basis); W=[]
            for a in np.linspace(-62,62,17):
                p=None
                for el in range(-20,-88,-2):
                    w=s._shell(np.array([math.radians(a)]),np.array([math.radians(el)]),.93)[0]; b=q[:3,:3]@w+q[:3,3]; c,n=s.on(b[0],b[2])
                    if c[1]<b[1]+.0002: p=c+n*.0005+np.array([0,-.0002,.0005]); break
                W.append(p if p is not None else b)
            W=np.array(W); s.tear['w'+k]=W; r=np.sin(np.linspace(0,np.pi,17))**.5; s.tear['r'+k]=r; s.add('wet'+k,tube('wet',W,r*.0008+1e-5,edge,s.h,seg=10))
            ball_=ball('drop',1.,g,s.joint('drop'+k,'head'),seg=28); c=np.empty(len(ball_.data.vertices)*3,np.float32); ball_.data.vertices.foreach_get('co',c); c=c.reshape(-1,3); c[:,:2]*=(1-.34*np.clip(c[:,2:],0,1)-.10*c[:,2:]); c[:,1]*=.66; c[:,2]*=1.12; ball_.data.vertices.foreach_set('co',c.ravel()); ball_.data.update(); s.add('drop'+k,ball_)
    def _weep(s,k,d,t):
        o=s.p['wet'+k]; s._see('wet'+k,t>.01); w=min(1,t/.35); V,_=tube(None,s.tear['w'+k],s.tear['r'+k]*(.0005+.0011*w)+1e-5,None,seg=10); o.data.vertices.foreach_set('co',V.astype(np.float32).ravel()); o.data.update()
        g=ss(.25,.62,t); run=max(0.,(t-.62)/.38); s._see('drop'+k,g>0); j=s.j['drop'+k]; i=run*(len(s.path)-1); a=int(min(i,len(s.path)-2)); q=s.path[a]+(s.path[a+1]-s.path[a])*(i-a); r=.0053*g*(1-.14*run); c,n=s.on(d*q[0],q[1]-.0008*g,r*.30); j.location=c; j.scale=(r,)*3; j.rotation_euler=(math.atan2(n[2],-n[1]),0,math.atan2(n[0],-n[1])); return run
    # ---- ear and hair
    def _ear(s):
        """her left ear is free, the hair is combed behind it: this is the ear that has heard everything"""
        e=sdf.ellipsoid; p=s.skin.f.raycast((.25,-.012,.119),(-1,0,0))[0][0]; j=s.joint('earL','head',tuple(p),(4,-10,-36)); n=sdf.subtract(sdf.blend(e((.0062,.0138,.0180),(0,.0120,.0040)),e((.0056,.0084,.0095),(-.0005,.0078,-.0125)),k=.012),sdf.blend(e((.0060,.0080,.0110),(.0066,.0125,.0060)),e((.0050,.0050,.0070),(.0064,.0085,-.0040)),k=.006),k=.004)
        hol=lambda P:gauss(((P[:,1]-.0118)/.0085)**2+((P[:,2]-.003)/.0125)**2)*(P[:,0]>-.001); o=s.add('earL',solid('ear',n,s.mskin,.0013,j,attrs=dict(blush=lambda P:.55*(1-hol(P))*ss(0,.012,P[:,1]),deep=lambda P:.55*hol(P),trail=lambda P:P[:,0]*0+99))); me=o.data; V=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',V); V=V.reshape(-1,3); L=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',L); me.uv_layers.new(name='UVMap').data.foreach_set('uv',(V[L][:,1:]/TILE).astype(np.float32).ravel()); s.add('earnap',Nap(o,s.many(1100),.0022,.000085,s.mnap,7,spread=.7).o)
        q=np.array(j.matrix_basis); c=q[:3,:3]@np.array([0,.0115,.0015])+q[:3,3]; return e((.0135,.0135,.0200),tuple(c))
    def _hair(s):
        import inspect; f=sdf.blend(s.skin.f,s.ear).distance; key=zlib.crc32((inspect.getsource(_groom)+inspect.getsource(_form)+inspect.getsource(Girl._ear)+repr(YARN)).encode()); p=f'{CACHE}/girl_b_{key:08x}.npz'      # combing takes a second or two: keep the result
        if os.path.exists(p): q=np.load(p); S=np.split(q['P'],q['n'])
        else: S=_groom(f); t=p+f'.{os.getpid()}.npz'; np.savez(t,P=np.vstack(S),n=np.cumsum([len(l) for l in S])[:-1]); os.replace(t,p)
        black=_wool_black(); s.f=f; s.yarn=Yarn('hair',S,YARN,black,s.h); s.add('hair',s.yarn.o); s.add('loose',Yarn('loose',_loose(f),YARN*.42,black,s.h,ply=2).o); o,s._fz=_fuzz('fuzz',S,s.many(16000),.0070,.00012,fibre('#1c1817',.7,.25),s.h); s.add('fuzz',o); o.visible_shadow=o.visible_diffuse=False; s._h=dict(dx=0.,dy=0.,wild=0.,flat=False); s._fk=cKDTree(s.yarn.A.reshape(-1,3)[s.yarn.ok.ravel()]).query(s._fz[:,0])[1]
        k=s.skin; P=k.P0+k.N0*(k.D0+.0006)[...,None]; d=unit(k.P0-C0); psi=np.degrees(np.arctan2(d[...,0],-d[...,1])); lam=np.degrees(np.arcsin(d[...,2])); up=lam>np.interp(np.abs(psi),[0,30,52,66,80,95,110,140,180],[35,34,28,15,5,-5,-24,-44,-48]); F,_=k.faces(); F=F[up.ravel()[F].all(1)]; u,j=np.unique(F,return_inverse=True); s.add('cap',mesh('cap',P.reshape(-1,3)[u],j.reshape(F.shape),mat('wool',HAIR,scale=16.,sheen=.03,spec=.04),s.h))
        # an invisible shell: how much room the head needs with its hair (for collars, scarves, hands). s.room: the same as an ellipsoid (centre, radii)
        A=np.vstack(S); u=unit(A-C0); r=np.linalg.norm(A-C0,axis=1)+YARN; n=120; th=np.linspace(0,np.pi,61); ph=np.arange(n)*2*np.pi/n; D=np.stack([np.sin(th)[:,None]*np.sin(ph),-np.sin(th)[:,None]*np.cos(ph),np.cos(th)[:,None]+0*ph],-1).reshape(-1,3); _,i=cKDTree(u).query(D,24); near=(u[i]*D[:,None]).sum(-1)>.99; R=np.full(len(D),.12)
        for _ in range(14): R=R-f(C0+D*R[:,None])
        R=np.maximum(R,np.sort(np.where(near,r[i],0),1)[:,-6]); V=C0+D*R[:,None]; i=np.arange(60)[:,None]*n; j=np.arange(n); w=(j+1)%n; o=s.add('hull',mesh('hull',V,np.stack([i+j,i+n+j,i+n+w,i+w],-1).reshape(-1,4),mat('wool',HAIR),s.h)); V=V[V[:,2]>.11]; a,b=np.percentile(V[:,1],[1,99]); s.room=(np.array([0,(a+b)/2,.145]),np.array([np.percentile(np.abs(V[:,0]),98),(b-a)/2,V[:,2].max()-.145]))
        for a in ('camera','diffuse','glossy','transmission','shadow','volume_scatter'): setattr(o,'visible_'+a,False)
    def sway(s,dx=0.,dy=0.):
        """the hanging hair lags behind or swings: dx, dy = how far the tips move (metres, useful up to .025), in the axes of the head"""
        s._h.update(dx=dx,dy=dy); return s._comb()
    def hair(s,wild=0.,flat=None):
        """wild  0 combed .. 1 on end, as in the morning; flat  True: pressed down and without loose wisps (for the scarf), False: free again"""
        s._h['wild']=wild
        if flat is not None: s._h['flat']=bool(flat); s._see('loose',not flat); s._see('fuzz',not flat)
        return s._comb()
    def _comb(s):
        dx,dy,wild,flat=(s._h[k] for k in ('dx','dy','wild','flat')); A=s.yarn.A; P=A
        if wild>0:      # tufts: where they grow, how wide, from which length on, where they want to go
            D=np.diff(A,axis=1); l=np.linalg.norm(D,axis=-1); L=np.cumsum(l,1); L1=L[:,-1:]; u=unit(A-C0); r=np.random.default_rng(12); m=len(A); q=r.normal(size=(m,3))*.28; amp=r.uniform(.55,1.15,m)[:,None]; d=unit(D); T=np.zeros_like(D)
            for c,w,a,b,v in TUFTS: i=np.minimum((L<a).sum(1),A.shape[1]-1); k=gauss(((1-(u[np.arange(m),i]*unit(np.array(c))).sum(1))/w)**2)[:,None]*ss(a,b,L)*amp; T+=k[...,None]*(np.array(v)+q[:,None])
            T*=(1-.62*ss(.035,.10,L))[...,None]; T[...,2]-=1.1*np.linalg.norm(T,axis=-1)*ss(.02,.09,L); P=np.concatenate([A[:,:1],A[:,:1]+np.cumsum(unit(d+1.5*wild*T)*l[...,None],1)],1)
        w=ss(.175,.015,P[...,2])**1.25; Q=P+np.stack([w*dx,w*dy,w*w*(dx*dx+dy*dy)/.16],-1)
        if flat: c,R=s.room; Q=c+(Q-c)*(1-ss(.08,.12,Q[...,2])*(1-np.minimum(1,1/np.linalg.norm((Q-c)/(R-.0015),axis=-1))))[...,None]
        q=Q.reshape(-1,3); k=np.flatnonzero(s.yarn.ok.ravel()&((w>.02).ravel() if not(wild or flat) else True)); e=s.f(q[k]); i=e<YARN; k,e=k[i],e[i]
        if (dx or dy or wild or flat) and len(k): g=unit((q[k]-C0)*np.array([1,1,.25])); q[k]+=g*(YARN-e)[:,None]*1.15
        Q=q.reshape(P.shape); s.yarn.bend(Q); B=s._fz; M=(Q-A).reshape(-1,3)[s.yarn.ok.ravel()][s._fk]; s.p['fuzz'].data.position_data.foreach_set('vector',(B+M[:,None]).astype(np.float32).ravel()); s.p['fuzz'].data.update_tag(); return s
    # ---- acting
    def face(s,mouth='M',open=1.,mood=0.,lids=(0.,0.),brow=(0.,0.),gaze=(0.,0.),tear=0.,blush=.5,chin=0.):
        """the whole expression in one call; every call starts from nothing, so the same numbers always give the same face.
        mouth  M closed, or the vowel A, E, I, O, U        open   0 .. 1 (1.2) how far that mouth opens
        mood   -1 close to tears .. 0 serious .. 1 a very small smile, works with every mouth
        lids   (her left, her right): -.3 wide .. 0 open .. .3 tired .. .5 sad .. 1 closed
        brow   (raise -1..1, angle -1..1; + = inner ends up, worried), or a pair of these for (her left, her right)
        gaze   (to her left -1..1, up -1..1); the upper lids go along
        tear   0 dry, .1-.3 wet rim, .3-.6 a drop grows on the lower lid, .62-1 it runs down the cheek and leaves a wet trail. One number: only her left eye runs over, the right one stays wet; or a pair
        blush  0 .. 1 chalk on the cheeks                  chin   0 .. 1 the chin crumples, without the mouth (mood below 0 does it too)"""
        w,hu,hl,eu,el,push,jaw,pin,drop,tee=MOUTHS[mouth]; o=max(0.,open); k=.45+.55*min(1,o); mo=max(-1.,min(1.,mood)); V=s.skin.shape(SLIT+(w-SLIT)*k+(.0014*mo if mo>0 else -.0006*mo),hu*o,hl*o,eu,el,push*k,mo,jaw*o,min(1.,.8*max(0,-mo)+chin),max(0,mo)*.0022,pin,drop); s._set(s.p['skin'],np.append(V.reshape(-1,3),s.skin.P0[-1].mean(0)[None],0)); s.nap.follow(); s.lips.move(s._lipline(V)); s._blush.node.outputs[0].default_value=blush
        s.shift(bag=(0,0,-.0035*jaw*o),teeth=(0,0,0 if o>.01 else .003),tongue=(0,0,-.0080-.0095*jaw*o)); s.pose(tongue=(-6-10*jaw*o,0,0))
        s._see('teeth',tee); s._see('gum',tee)
        gx,gy=gaze; ty=tear if hasattr(tear,'__len__') else (tear,min(tear,.55)*.8); by=brow if hasattr(brow[0],'__len__') else (brow,brow)
        for q,e,c,t,b,wet in zip('LR',(1,-1),lids,ty,by,s._wet):
            c=max(-.3,min(1.,c)); tilt=5+9*b[1]-3*mo; s.shift(**{'eye'+q:(gx*.0032,abs(gx)*.0006,gy*.0024)}); s._set(s.lid[q],s._lid(e,c,gy,tilt)[0]); s.lnap[q].follow(); s.rim[q].move(s._rim(e,c,gy,tilt)[None]); s.brow[q].move(s._brow(e,*b)); r=s._weep(q,e,t); wet.node.outputs[0].default_value=r if r>0 else -.5+.45*min(1.,t/.3) if t>.02 else -1.
        return s
    def _see(s,k,on): s._on[k]=bool(on); s.p[k].hide_render=not on or s.root.hide_render
    def show(s,on=True):
        """hide the head (False) or bring back exactly what belongs to the present face (True)"""
        super().show(on); [s._see(k,v) for k,v in s._on.items()]; return s
    def _set(s,o,V): o.data.vertices.foreach_set('co',V.astype(np.float32).ravel()); o.data.update()
def girl_head(parent=None,loc=(0,0,0),rot=(0,0,0),fuzz=1.):
    """the head of the girl, design B: a cloth doll. Returns a Girl (a Puppet).
    parent  joint or object that carries the head (or None); loc, rot  where the top of the neck is (metres, degrees); she looks toward -Y
    fuzz    0 .. 1: share of the fine fibres, less for wide shots
    .root the joint at the top of the neck. .pose(head=(x,y,z)): +x nods down, +y tilts the top toward her left, +z turns the face toward her left
    .face(...) the expression, .sway(dx,dy) the hair lags behind, .hair(wild,flat) hair in the morning or under a scarf"""
    return Girl(parent,loc,rot,fuzz)
