"""dino.py - THE PROSECUTOR: an old-fashioned toy tyrannosaurus of bottle-green corduroy with an adult's necktie, 0.45 m tall.
    from look import *; from dino import *
    stage('court'); D=dino(loc=(-.45,.15,0),rot=(0,0,40))
    D.pose(spine=(4,6,14),head=(-3,0,26),jaw=(16,0,0)); D.point('L',(0,0,.25)); D.face(lids=.25,frown=.9); D.look((0,0,.33))
    snap('/tmp/x.png',[view((.2,-1.4,.35),(-.45,.1,.25),24)])
He looks toward -y, his own left is +x, the origin lies on the floor between his feet. All angles are degrees and are added to the
rest pose (attention). +x nods, leans forward, opens the jaw, closes the lids; -x lifts an arm forward; +z turns him to his own left.
The tie is the only soft part: pose() and place() lay it anew every time (no memory: the same pose always gives the same tie)."""
from toys import *
import felt
from scipy.interpolate import CubicSpline
import numba

GREEN='#2a5f49'; WORN='#a6b79c'; SPIKE='#23543f'; CREAM='#ead9b4'; WHITE='#f3eee0'; DARK='#22110f'; YARN='#10261b'; NAVY='#1c2a56'; PALE='#d3dbea'; PITCH=.0038

# ================= corduroy =================
class _G:
    """short writing for shader nodes"""
    def __init__(s,m): s.n=m.node_tree.nodes; s.l=m.node_tree.links
    def put(s,i,v):
        if hasattr(v,'is_output') or hasattr(v,'links'): s.l.new(v,i)
        else: i.default_value=v
    def m(s,op,*a,clamp=False):
        q=s.n.new('ShaderNodeMath'); q.operation=op; q.use_clamp=clamp
        for i,v in enumerate(a): s.put(q.inputs[i],v)
        return q.outputs[0]
    def attr(s,k): q=s.n.new('ShaderNodeAttribute'); q.attribute_name=k; return q.outputs['Fac']
    def rgb(s,c): q=s.n.new('ShaderNodeRGB'); q.outputs[0].default_value=(*lin(c),1); return q.outputs[0]
    def mix(s,f,a,b):
        q=s.n.new('ShaderNodeMix'); q.data_type='RGBA'; s.put(q.inputs['Factor'],f)
        for i,c in ((6,a),(7,b)): s.put(q.inputs[i],c if hasattr(c,'links') else (*lin(c),1))
        return q.outputs[2]
    def times(s,c,f): q=s.n.new('ShaderNodeVectorMath'); q.operation='SCALE'; s.l.new(c,q.inputs[0]); s.put(q.inputs['Scale'],f); return q.outputs[0]
    def tex(s,name,scale):
        c=s.n.new('ShaderNodeTexCoord'); p=s.n.new('ShaderNodeMapping'); p.inputs['Scale'].default_value=(scale,)*3; t=s.n.new('ShaderNodeTexImage'); t.image=felt.tex(name); t.projection='BOX'; t.projection_blend=.3; s.l.new(c.outputs['Object'],p.inputs[0]); s.l.new(p.outputs[0],t.inputs[0]); q=s.n.new('ShaderNodeSeparateColor'); s.l.new(t.outputs[0],q.inputs[0]); return q.outputs
def cord(color=GREEN,worn=WORN,pitch=PITCH):
    """corduroy. The ribs are the level lines of the vertex attribute 'rib' (metres from the seam, measured over the surface); where 'wear' is 1 the pile is rubbed off"""
    k=('cord',lin(color),lin(worn),pitch)
    if k in felt._M: return felt._M[k]
    m=bpy.data.materials.new('cord'); m.use_nodes=True; b=felt._principled(m,Roughness=.95,Sheen_Weight=.45,Sheen_Roughness=.4,Specular_IOR_Level=.10); felt._principled(m,Sheen_Tint=mix(color,'#ffffff',.45)); g=_G(m)
    x=g.m('MULTIPLY',g.m('PINGPONG',g.m('DIVIDE',g.attr('rib'),pitch),.5),2.); h=g.m('SUBTRACT',1.,g.m('POWER',g.m('SUBTRACT',1.,x),2.4)); t=g.tex('wool',13.)
    w=g.m('MULTIPLY_ADD',g.m('SUBTRACT',t[2],.5),.9,g.attr('wear')); w=g.m('MULTIPLY',g.m('MINIMUM',w,1.,clamp=True),g.m('GREATER_THAN',g.attr('wear'),.02))
    c=g.mix(h,mix(color,'#050a07',.80),color); c=g.mix(g.m('MULTIPLY',w,g.m('MULTIPLY_ADD',h,.75,.25)),c,worn); f=g.m('MULTIPLY_ADD',t[0],.45,.775); f=g.m('MULTIPLY',f,g.m('MULTIPLY_ADD',t[2],.22,.89)); g.l.new(g.times(c,f),b.inputs['Base Color'])
    q=g.n.new('ShaderNodeBump'); q.inputs['Strength'].default_value=1.; q.inputs['Distance'].default_value=.0011; g.put(q.inputs['Height'],g.m('ADD',g.m('MULTIPLY',h,g.m('MULTIPLY_ADD',w,-.5,1.)),g.m('MULTIPLY',t[1],.22))); g.l.new(q.outputs[0],b.inputs['Normal']); m.diffuse_color=(*lin(color),1); felt._M[k]=m; return m
def pilemat(color,worn):
    """fibres of the pile; the attribute 'wear' of a fibre mixes in the worn colour"""
    k=('pile',lin(color),lin(worn))
    if k in felt._M: return felt._M[k]
    m=bpy.data.materials.new('pile'); m.use_nodes=True; g=_G(m); g.n.clear(); h=g.n.new('ShaderNodeHairInfo'); c=g.times(g.mix(g.attr('wear'),color,worn),g.m('MULTIPLY_ADD',h.outputs['Random'],.36,.86)); d=g.n.new('ShaderNodeBsdfDiffuse'); t=g.n.new('ShaderNodeBsdfTranslucent'); s=g.n.new('ShaderNodeMixShader'); o=g.n.new('ShaderNodeOutputMaterial'); s.inputs[0].default_value=.22; g.l.new(c,d.inputs[0]); g.l.new(c,t.inputs[0]); g.l.new(d.outputs[0],s.inputs[1]); g.l.new(t.outputs[0],s.inputs[2]); g.l.new(s.outputs[0],o.inputs[0]); felt._M[k]=m; return m
def wales(V,T,side,cell):
    """distance over the surface from the seam, a line in the plane x=0 (side: function(points) -> True where the seam runs), by the heat method. Its level lines are the ribs: evenly spaced, like real cloth that is laid down from the seam"""
    from scipy.sparse import coo_matrix,diags; from scipy.sparse.linalg import splu
    n=len(V); P=V[T]; E=[P[:,(k+2)%3]-P[:,(k+1)%3] for k in range(3)]; X=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); A2=np.linalg.norm(X,axis=1)+1e-14; X/=A2[:,None]; cot=[np.clip(-(E[(k+1)%3]*E[(k+2)%3]).sum(1)/A2,-20,20) for k in range(3)]      # E[k]: the edge opposite to corner k
    i,j=(np.concatenate([T[:,(k+q)%3] for k in range(3)]) for q in (1,2)); w=np.concatenate(cot)*.5; W=coo_matrix((np.r_[w,w],(np.r_[i,j],np.r_[j,i])),(n,n)).tocsc(); K=(diags(np.asarray(W.sum(1)).ravel())-W).tocsc(); M=np.bincount(T.ravel(),np.repeat(A2/6,3),n); b=(abs(V[:,0])<cell*1.3)&side(V); f=np.flatnonzero(~b); b=np.flatnonzero(b)
    def solve(A,rhs,ub): A=A.tocsc(); u=np.zeros(n); u[b]=ub; u[f]=splu(A[f][:,f].tocsc(),permc_spec='MMD_AT_PLUS_A',diag_pivot_thresh=0.,options=dict(SymmetricMode=True)).solve(rhs[f]-A[f][:,b]@u[b]); return u
    x=solve(diags(M)+K*(cell*cell*4),np.zeros(n),1.); G=sum(x[T[:,k]][:,None]*np.cross(X,E[k]) for k in range(3)); G/=-(np.linalg.norm(G,axis=1)[:,None]+1e-30)
    D=sum(np.bincount(T[:,k],.5*(cot[(k+2)%3]*(E[(k+2)%3]*G).sum(1)-cot[(k+1)%3]*(E[(k+1)%3]*G).sum(1)),n) for k in range(3)); return solve(K,-D,abs(V[b,0]))
def lump(P,wave,seed):
    """smooth random field, about -1..1"""
    r=np.random.default_rng(seed); K=r.normal(size=(9,3)); K*=2*np.pi/wave*r.uniform(.6,1.4,(9,1))/np.linalg.norm(K,axis=1)[:,None]; return np.sin(P@K.T+r.uniform(0,6.28,9)).sum(1)/3.2
def shape(node,cell,side,stretch=(1,1,1)):
    """mesh of a distance shape that is mirror-symmetric in x, with the distance from its seam: (points, triangles, normals, rib). stretch: measure on a stretched copy, so that the ribs prefer to run in that direction"""
    d=meshing.reproject(meshing.mesh_sdf(node,cell=cell),node,relax=2,iterations=2); V,T=d.vertices,d.tris.astype(np.int64); return V,T,d.normals,wales(V*stretch,T,lambda P:side(P/stretch),cell)
def pile(o,V,T,N,u,w,n,L=.0031,r=.00020,flow=(0,0,-1),keep=None,seed=0,lift=.36,color=GREEN,worn=WORN,pitch=PITCH):
    """the velvety fibres of corduroy: they stand in rows on the ribs and are brushed along them toward flow"""
    q=np.random.default_rng(seed); P=V[T]; X=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); A2=np.linalg.norm(X,axis=1)+1e-14; X/=A2[:,None]; g=sum(u[T[:,k]][:,None]*np.cross(X,P[:,(k+2)%3]-P[:,(k+1)%3]) for k in range(3))/A2[:,None]; g/=np.maximum((g*g).sum(1),.25)[:,None]
    i=q.choice(len(T),n,p=A2/A2.sum()); a=q.random((n,2)); a=np.where(a.sum(1,keepdims=True)>1,1-a,a); a=np.stack([1-a.sum(1),a[:,0],a[:,1]],1); p=(P[i]*a[:,:,None]).sum(1); m=(N[T[i]]*a[:,:,None]).sum(1); U=(u[T[i]]*a).sum(1); wr=(w[T[i]]*a).sum(1); g=g[i]; k=q.random(n)>wr*.6
    if keep is not None: k&=keep(p)
    p,m,U,wr,g=p[k],m[k],U[k],wr[k],g[k]; n=len(p); m/=np.linalg.norm(m,axis=1)[:,None]; off=np.clip(q.normal(0,.19,n),-.42,.42); p=p+g*((np.floor(U/pitch)+.5+off)*pitch-U)[:,None]; t=np.cross(m,g); t/=np.linalg.norm(t,axis=1)[:,None]+1e-9; f=np.broadcast_to(np.asarray(flow(p) if callable(flow) else flow,float),(n,3)); t*=np.where((t*f).sum(1)<0,-1.,1.)[:,None]
    d=t*.8+m*(lift*q.uniform(.5,1.5,n))[:,None]+g*(off*1.1)[:,None]+q.normal(size=(n,3))*.16; d/=np.linalg.norm(d,axis=1)[:,None]; b=q.normal(size=(n,3))*.35+t*.35-m*.15; l=(L*q.uniform(.55,1.2,n)*(1-.35*wr))[:,None]; C=np.stack([p-m*.0004]+[p+d*l*s+b*l*s*s*.5 for s in (.4,.75,1.)],1).astype(np.float32)
    c=bpy.data.hair_curves.new(o.name+'_p'); c.add_curves([4]*n); c.position_data.foreach_set('vector',C.ravel()); a=c.attributes.get('radius') or c.attributes.new('radius','FLOAT','POINT'); a.data.foreach_set('value',np.tile(np.float32([1,.95,.7,.3])*r,n)); a=c.attributes.new('wear','FLOAT','CURVE'); a.data.foreach_set('value',np.clip(wr+q.normal(0,.12,n)*(wr>.02),0,1).astype(np.float32)); c.materials.append(pilemat(color,worn)); f=bpy.data.objects.new(o.name+'_p',c); link(f); f.parent=o; return f
def sew(name,S,parent,n=0,wear=None,flip=False,seed=0,lumps=.0009,color=GREEN,loc=(0,0,0),rot=(0,0,0),**k):
    """a stuffed corduroy part from shape(); wear: function(points)->0..1, flip: the mirrored twin, n: fibres"""
    V,T,N,u=S; f=(-1,1,1) if flip else (1,1,1); V=V*f; N=N*f; T=T[:,::-1] if flip else T; w=np.clip(wear(V),0,1) if wear else np.zeros(len(V)); V=V+N*(lump(V,.055,seed)*lumps)[:,None]; o=mesh(name,V,T,cord(color),parent,attrs=dict(rib=u,wear=w),loc=loc,rot=rot)
    if n: pile(o,V,T,N,u,w,n,seed=seed,color=color,**k)
    return o

# ================= felt pieces, stitches =================
felt_=lambda c,scale=14.,**k:mat('wool',c,scale=scale,**k)
def yarn(name,lines,r,color,parent,**k):
    """many short threads in one object"""
    return mesh(name,*join([thread(None,p,r,None,**k) for p in lines]),mat('wool',color,scale=30.,bump=.3,tone=.3),parent)
def corner(P,n=54,soft=1.6):
    """an outline (corner points, 2d) resampled and softened, as if cut from felt with scissors"""
    P=np.asarray(P,float); Q=np.vstack([P,P[:1]]); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]; s=np.linspace(0,L[-1],n,endpoint=False); O=np.stack([np.interp(s,L,Q[:,k]) for k in (0,1)],1); w=np.exp(-.5*(np.arange(-6,7)/soft)**2); w/=w.sum(); return sum(np.roll(O,i,0)*a for i,a in zip(range(-6,7),w))
def flat(P,t,puff=.3):
    """a flat felt piece: 2d outline (u,v) -> (V,F) in the plane x=0 (u along y, v along z), t thick, a little puffed"""
    n=len(P); c=P.mean(0); D=P-c; l=np.linalg.norm(D,axis=1)[:,None]; R=[(P,0.)]+[(c+D*(1-np.minimum(a*t/l,.8)),s*h*t) for s in (1,-1) for a,h in ((.16,.36),(.6,.5))]; V=[np.c_[np.full(n,x),p] for p,x in R]+[[(s*t*(.5+puff*.5),*c)] for s in (1,-1)]; V=np.vstack(V); i=np.arange(n); j=(i+1)%n; F=[]
    for s,(a,b,d) in ((1,(1,2,5*n)),(-1,(3,4,5*n+1))):
        for p,q in ((0,a),(a,b)): f=np.stack([p*n+i,p*n+j,q*n+j,q*n+i],1); F+=[tuple(x) for x in (f if s>0 else f[:,::-1]).tolist()]
        f=np.stack([b*n+i,b*n+j,np.full(n,d)],1); F+=[tuple(x) for x in (f if s>0 else f[:,::-1]).tolist()]
    A=(P[:,0]*np.roll(P[:,1],-1)-P[:,1]*np.roll(P[:,0],-1)).sum(); return V,(F if A>0 else [f[::-1] for f in F])
def put(VF,o,t,n):
    """place a flat piece: origin o, its u axis along t, its v axis along n"""
    V,F=VF; t=np.asarray(t,float); t=t/np.linalg.norm(t); n=np.asarray(n,float); n=n-t*(n@t); n/=np.linalg.norm(n); return V@np.stack([np.cross(t,n),t,n])+np.asarray(o,float),F
class Fn(sdf.SDF):
    """a distance shape from a plain function"""
    def __init__(s,f,lo,hi): s.f=f; s.lo=np.array(lo,float); s.hi=np.array(hi,float)
    def distance(s,p): return s.f(p)
    def bounds(s): return s.lo,s.hi
def hit(node,o,d): return node.raycast(np.atleast_2d(np.asarray(o,float)),np.atleast_2d(np.asarray(d,float)),max_distance=.5)[0]

# ================= shapes (metres, each in the space of its joint) =================
E_,R_=sdf.ellipsoid,sdf.round_cone; BIG=((-.3,)*3,(.3,)*3)
def taper(node,a,y0): return Fn(lambda p:node.distance(np.c_[p[:,0]*(1+a*np.clip(y0-p[:,1],0,.2)),p[:,1:]]),*node.bounds())      # narrower toward the front
LIP=CubicSpline([-.155,-.125,-.095,-.062,-.034,-.010],[.0440,.0412,.0380,.0376,.0420,.0500]); lip=lambda y:LIP(np.clip(y,-.155,-.010))      # the line of the mouth, seen from the side
HINGE=np.array([0,-.002,.042]); BACK=-.013      # the hinge of the jaw; the corner of the mouth
two=lambda r,c:[E_(r,(s*c[0],*c[1:])) for s in (-1,1)]
SKULL=sdf.blend(E_((.062,.060,.062),(0,.010,.069)),taper(sdf.rounded_box((.0375,.064,.036),.025,(0,-.078,.055)),.9,-.035),E_((.019,.050,.013),(0,-.080,.088)),E_((.021,.015,.011),(0,-.127,.086)),*two((.0245,.034,.0135),(.0365,-.020,.1215)),k=.024)
HEAD=sdf.blend(sdf.subtract(SKULL,Fn(lambda p:np.maximum(p[:,2]-lip(p[:,1]),p[:,1]-BACK),(-.2,-.2,-.2),(.2,BACK,.06)),k=.004),*two((.0150,.031,.031),(.0465,-.001,.0365)),k=.016)      # the jowls hang over the hinge: the jaw turns behind them, so nothing gapes
JAW_=sdf.blend(sdf.rounded_box((.0292,.0470,.0225),.0208,(0,-.0860,-.0125)),E_((.0338,.060,.0235),(0,-.050,-.016)),E_((.0420,.030,.028),(0,0,-.007)),k=.02)
JAW=sdf.intersect(JAW_,Fn(lambda p:p[:,2]-np.where(p[:,1]+HINGE[1]<BACK+.004,lip(p[:,1]+HINGE[1])-HINGE[2]-.0008,.02),*BIG),k=.004)
TRUNK=sdf.blend(E_((.080,.078,.070),(0,-.016,.004)),E_((.060,.054,.058),(0,-.012,.094)),k=.05)
PELVIS=E_((.070,.062,.058),(0,.002,-.004)); NECK=R_((0,0,-.02),(0,-.006,.044),.049,.044)
LEG=sdf.intersect(sdf.blend(E_((.040,.054,.058),(0,-.002,-.004)),R_((0,.006,-.045),(0,.002,-.076),.034,.029),E_((.031,.060,.023),(0,-.030,-.081)),E_((.035,.028,.019),(0,-.068,-.084)),k=.016),Fn(lambda p:-.102-p[:,2],*BIG),k=.005)
TAIL=[(.085,.048,.036),(.082,.036,.0235),(.090,.0235,.0085)]
# ================= the necktie: the only soft part =================
def stripes(color=NAVY,pale=PALE,period=.0185,width=.0022,flip=1.):
    """woven silk-and-wool with thin diagonal stripes; needs uv coordinates in metres (across, along)"""
    k=('stripes',lin(color),lin(pale),period,width,flip)
    if k in felt._M: return felt._M[k]
    m=bpy.data.materials.new('stripes'); m.use_nodes=True; b=felt._principled(m,Roughness=.62,Sheen_Weight=.35,Sheen_Roughness=.35,Specular_IOR_Level=.22); g=_G(m); u=g.n.new('ShaderNodeUVMap'); u.uv_map='UVMap'; x=g.n.new('ShaderNodeSeparateXYZ'); g.l.new(u.outputs[0],x.inputs[0]); d=g.m('DIVIDE',g.m('MULTIPLY',g.m('MULTIPLY_ADD',x.outputs[0],flip,x.outputs[1]),.7071),period); d=g.m('MULTIPLY',g.m('PINGPONG',d,.5),period)      # metres from the middle of the next stripe
    f=g.m('MULTIPLY_ADD',g.m('SUBTRACT',d,width*.5),-1/.0004,.5,clamp=True); q=g.n.new('ShaderNodeMapping'); q.inputs['Scale'].default_value=(24,24,24); g.l.new(u.outputs[0],q.inputs[0]); t=g.n.new('ShaderNodeTexImage'); t.image=felt.tex('cloth'); g.l.new(q.outputs[0],t.inputs[0]); e=g.n.new('ShaderNodeSeparateColor'); g.l.new(t.outputs[0],e.inputs[0]); c=g.times(g.mix(f,color,pale),g.m('MULTIPLY_ADD',e.outputs[0],.5,.75)); g.l.new(c,b.inputs['Base Color']); p=g.n.new('ShaderNodeBump'); p.inputs['Strength'].default_value=.5; p.inputs['Distance'].default_value=.0003; g.l.new(e.outputs[1],p.inputs['Height']); g.l.new(p.outputs[0],b.inputs['Normal']); m.diffuse_color=(*lin(color),1); felt._M[k]=m; return m
TIE=dict(L=.50,rows=72,cols=11,t=.0026,w0=.030,w1=.072)      # length below the knot, mesh, thickness, width at the knot and at the end
_F=[]
def _fields():
    """what the tie can touch: trunk, left foot, right foot with claws (the feet go on below the floor, so that nothing is pushed under the sole)"""
    if not _F:
        claws=sdf.blend(*[R_((x,-.084+abs(x)*.25,-.088),(x*1.16,-.106+abs(x)*.34,-.0955),.0068,.0034) for x in (-.021,0,.021)],k=.001); high=lambda p,z:np.c_[p[:,:2],np.maximum(p[:,2],z)]
        f=field(lambda p:np.minimum(LEG.distance(high(p,-.084)),claws.distance(high(p,np.interp(-p[:,1],(.084,.106),(-.088,-.0955))))),(-.052,-.125,-.125),(.052,.066,.066)); _F.extend([field(TRUNK.distance,(-.095,-.108,-.080),(.095,.076,.166)),f,f])
    return tuple(_F)
def field(f,lo,hi,h=.003):
    """a distance function sampled on a grid, for the cloth: (values, corner, 1/step)"""
    A=[np.arange(l,u+h,h) for l,u in zip(lo,hi)]; G=np.stack(np.meshgrid(*A,indexing='ij'),-1); return f(G.reshape(-1,3)).reshape(G.shape[:3]).astype(np.float64),np.array(lo,float),1/h
@numba.njit(cache=True,fastmath=True)
def _push(p,F,M,clear):
    """moves the point p out of three bodies; True where it touched one"""
    hit=False
    for b in range(3):
        G,lo,k=F[b]; m=M[b]; x=(m[0,0]*p[0]+m[0,1]*p[1]+m[0,2]*p[2]+m[0,3]-lo[0])*k; y=(m[1,0]*p[0]+m[1,1]*p[1]+m[1,2]*p[2]+m[1,3]-lo[1])*k; z=(m[2,0]*p[0]+m[2,1]*p[1]+m[2,2]*p[2]+m[2,3]-lo[2])*k
        if x<0 or y<0 or z<0 or x>=G.shape[0]-1 or y>=G.shape[1]-1 or z>=G.shape[2]-1: continue
        i,j,l=int(x),int(y),int(z); x-=i; y-=j; z-=l; a,b0,c,d0,e,f,g,h=G[i,j,l],G[i+1,j,l],G[i,j+1,l],G[i+1,j+1,l],G[i,j,l+1],G[i+1,j,l+1],G[i,j+1,l+1],G[i+1,j+1,l+1]
        p0,p1,q0,q1=a+(b0-a)*x,c+(d0-c)*x,e+(f-e)*x,g+(h-g)*x; r0,r1=p0+(p1-p0)*y,q0+(q1-q0)*y; d=r0+(r1-r0)*z-clear[b]
        if d>=0: continue
        nx=((b0-a)*(1-y)+(d0-c)*y)*(1-z)+((f-e)*(1-y)+(h-g)*y)*z; ny=(p1-p0)*(1-z)+(q1-q0)*z; nz=r1-r0; w=math.sqrt(nx*nx+ny*ny+nz*nz)
        if w>1e-9:
            for v in range(3): p[v]-=(m[0,v]*nx+m[1,v]*ny+m[2,v]*nz)*d/w
            hit=True
    return hit
def _walk(p,d,N,n,ds,F,M,clear,up,h0,half,Rb,sw,lay,side,yaw,meander):
    """the middle line of the tie: from the knot down, over the body, along the floor"""
    C=np.empty((n,3)); D=np.empty((n,3)); Q=np.empty((n,3)); p=p.copy(); _push(p,F,M,clear+.0006); C[0]=p; N=N-d*(N@d); D[0]=d; Q[0]=N; land=None; w=1-math.exp(-ds/.018); G=-sw@up; norm=lambda v:v/(math.sqrt(v@v)+1e-12)
    for i in range(1,n):
        a=i*ds; k=min(max((a-.03)/.06,0.),2.); j=min(int(k),1); g=G[j]*(1-(k-j))+G[j+1]*(k-j); x=np.cross(N,d); g=g-x*((x@g)*.62); d=norm(d*(1-w)+g*w); h=p@up+h0-half      # a band bends easily over its face, hardly over its edge
        if h<Rb and d@up<.2:
            land=a if land is None else land; b=math.acos(max(-1.,min(1.,1-max(h,0.)/Rb))); f=yaw+meander*math.sin((a-land)*2*math.pi/.30+.4); d=math.cos(b)*(lay*math.cos(f)+side*math.sin(f))-math.sin(b)*up
        for _ in range(2): q=p+d*ds; _push(q,F,M,clear); d=norm(q-p)
        p=p+d*ds; e=p@up+h0-half
        if e<0: p=p-up*e
        o=D[i-1]; N=N-(o+d)*((N@d)/(1.02+o@d)); l=max(0.,1-h/.02)*.25; N=N*(1-l)+up*l; N=norm(N-d*(N@d)); C[i]=p; D[i]=d; Q[i]=N      # the front side is carried along without twist, on the floor it turns up
    return C,D,Q
@numba.njit(cache=True,fastmath=True)
def _cloth(X,I,J,L,K,pin,F,M,clear,up,h0,half,steps,sweeps,g,mu):
    """lets the grid of points X settle: springs I-J of length L and stiffness K, weight g per step, bodies and floor with friction mu; the first pin points stay"""
    n=len(X); Y=X.copy()
    for s in range(steps):
        Y[:]=X; w=g*max(0.,1-s/(steps*.7))
        for i in range(pin,n):
            for v in range(3): X[i,v]-=up[v]*w
        for r in range(sweeps):
            for e in range(len(I)):
                i,j=I[e],J[e]; x,y,z=X[j,0]-X[i,0],X[j,1]-X[i,1],X[j,2]-X[i,2]; l=math.sqrt(x*x+y*y+z*z)+1e-12; a=0. if i<pin else 1.; b=0. if j<pin else 1.
                if a+b==0 or (K[e]<.9 and l>=L[e]): continue      # weak springs only keep apart: they give the cloth its stiffness
                f=K[e]*(l-L[e])/l/(a+b); X[i,0]+=a*f*x; X[i,1]+=a*f*y; X[i,2]+=a*f*z; X[j,0]-=b*f*x; X[j,1]-=b*f*y; X[j,2]-=b*f*z
            for i in range(pin,n):
                p=X[i]; q=_push(p,F,M,clear); e=p[0]*up[0]+p[1]*up[1]+p[2]*up[2]+h0-half
                if e<0:
                    q=True
                    for v in range(3): p[v]-=up[v]*e
                if q and r==sweeps-1:
                    for v in range(3): p[v]-=(p[v]-Y[i,v])*mu
    return X
def _mat(o): return Matrix.LocRotScale(o.location,o.rotation_euler,o.scale)
class Dino(Puppet):
    """what dino() returns: a Puppet (j joints, p parts, rest, pose, shift, show) plus place, gaze, look, face, point, fall, drape.
    attributes: floor = height of the floor in the world (the tie lies on it), meander = how much the end of the tie winds (degrees)"""
    floor=0.; meander=7.; ready=False; _hull=None; SOFT={'hips','spine','neck','legL','legR','tie1','tie2','tie3'}      # joints that move the tie
    def _rel(s,k):
        """joint k -> space of the root"""
        o=s.j[k]; M=Matrix.Identity(4)
        while o is not None and o!=s.root: M=_mat(o)@M; o=o.parent
        return np.array(M,float)
    def _world(s):
        o=s.root; M=Matrix.Identity(4)
        while o is not None: M=_mat(o)@M; o=o.parent
        return np.array(M,float)
    def pose(s,**k):
        """pose(head=(x,y,z), jaw=(20,0,0), ...): sets joints, in degrees from the rest pose; joints that are not named stay as they are"""
        super().pose(**k); s._hull=None; return s.drape() if s.ready and s.SOFT&set(k) else s
    def shift(s,**k):
        """like Puppet.shift, in metres; the pupils glide over the eyeball: shift(pupilL=(.005,0,-.002)) looks to +x and down"""
        for a in ('pupilL','pupilR'):
            if a in k: x,_,z=k.pop(a); s.j[a].rotation_euler=(-z/s.R,0,x/s.R)
        super().shift(**k); return s.drape() if s.ready and s.SOFT&set(k) else s
    def place(s,loc=None,rot=None):
        """moves the whole toy (metres; rot=(x,y,z) in degrees) and lets the tie follow"""
        if loc is not None: s.root.location=loc
        if rot is not None: s.root.rotation_euler=[math.radians(a) for a in rot]
        return s.drape()
    def gaze(s,x=0.,z=0.):
        """both pupils, in metres on the eyeball: x>0 to his left (+x), z>0 up; useful: x -.007...007, z -.005...005"""
        return s.shift(pupilL=(x,0,z),pupilR=(x,0,z))
    def look(s,p,amount=1.):
        """both pupils toward a point of the world, as far as they can turn (inward only a little: the snout would hide them)"""
        for k,q in (('L',1),('R',-1)): v=np.linalg.inv(s._world()@s._rel('eye'+k))@np.array([*p,1.]); h=q*math.atan2(v[0],-v[1])*amount; e=math.atan2(v[2],math.hypot(v[0],v[1]))*amount; s.j['pupil'+k].rotation_euler=(-min(max(e,-.26),.26),0,q*min(max(h,-.13),.42))
        return s
    def face(s,lids=.35,low=0.,frown=.5,lift=0.,liftL=None,liftR=None,tilt=0.):
        """lids 0 wide open ... .5 half ... 1 closed; low 0..1 the lower lids come up; frown -1 (worried) .. 1 (angry); lift -1..1 brows up, liftL/liftR for one of them; tilt: slant of the lid edges in degrees, inner corner down"""
        for k,q in (('L',1),('R',-1)): u={'L':liftL,'R':liftR}[k]; u=lift if u is None else u; s.j['lid'+k].rotation_euler=(math.radians(-44+100*lids),math.radians(-q*tilt),0); s.j['low'+k].rotation_euler=(math.radians(52-50*low),0,0); Puppet.pose(s,**{'brow'+k:(0,-q*18*frown,0)}); Puppet.shift(s,**{'brow'+k:(0,-.0015*max(u,0),.0085*u-.002*max(frown,0))})
        return s
    def point(s,side,p,amount=1.,curl=1.):
        """aims the arm 'L' or 'R' straight at a point of the world. amount 0 rest ... 1 stretched; curl folds the second claw away, so that one finger points"""
        a='arm'+side; v=np.linalg.inv(s._world()@s._rel('spine'))@np.array([*p,1.]); v=v[:3]-np.array(s.rest[a][0]); v/=np.linalg.norm(v); e=math.degrees(math.asin(v[2])); h=math.degrees(math.atan2(v[0],-v[1])); r=np.array(s.rest[a][1]); return s.pose(**{a:tuple((np.array((-(90+e),0,h))-r)*amount),'fore'+side:(-s.rest['fore'+side][1][0]*amount,0,0),'thumb'+side:(118*curl*amount,0,0)})
    def deg(s,k):
        """the angles of a joint as they are, rest pose included"""
        return [math.degrees(a) for a in s.j[k].rotation_euler]
    def hull(s,arms=True):
        """points of all stuffed parts in the space of the root"""
        P=[]
        for o in s.root.children_recursive:
            if o.type!='MESH' or o.name.startswith(('tie','stitches','lash','lip')): continue
            M=Matrix.Identity(4); q=o; skip=False
            while q!=s.root: skip|=('_arm' in q.name and not arms); M=_mat(q)@M; q=q.parent
            if not skip: V=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',V); P.append(V.reshape(-1,3)[::3]@np.array(M)[:3,:3].T+np.array(M)[:3,3])
        return np.vstack(P)
    def fall(s,t,to=1,loc=(0,0,0),turn=0.):
        """tips over stiffly in the pose he has, to his left (to=1) or right (to=-1): t=0 stands at loc, t=1 lies on his side. He rolls over the edge of the foot, never slides and never sinks into the floor. turn: heading in degrees. t is the share of the angle: give it the speed of a fall yourself, t=u*u*u"""
        if s._hull is None: s._hull=s.hull()
        from scipy.spatial import ConvexHull
        P=s._hull[:,[0,2]]*(to,1); H=P[ConvexHull(P).vertices]; i=np.argmax(H[:,0]-H[:,1]*3); H=np.roll(H,-i,0); H=H if H[1,1]>H[0,1] else np.roll(H[::-1],1,0); d=np.roll(H,-1,0)-H; A=np.degrees(np.arctan2(d[:,1],d[:,0])); A[0]=max(A[0],0.); com=np.array([0,.185]); end=next(k for k in range(len(H)) if A[k]>40 and 0<=(com-H[k])@d[k]<=d[k]@d[k]); f=A[end]*min(max(t,0.),1.); k=int(np.searchsorted(A[:end+1],f-1e-6)); x=H[0,0]+np.linalg.norm(d[:k],axis=1).sum(); c,q=math.cos(math.radians(f)),math.sin(math.radians(f)); px,pz=H[k]; ox,oz=x-(px*c+pz*q),px*q-pz*c      # the root, seen in the plane of the fall
        w=math.radians(turn); sc=s.root.scale[0]; s.root.rotation_mode='XYZ'; s.root.location=(loc[0]+to*ox*sc*math.cos(w),loc[1]+to*ox*sc*math.sin(w),loc[2]+oz*sc); s.root.rotation_euler=(0,math.radians(to*f),w); return s.drape()
    def drape(s):
        """lets the tie fall: from the knot over the belly down to the floor, where the rest of it lies. Called by pose() and shift(); call it yourself after moving the root by hand"""
        W=s._world(); sc=np.linalg.norm(W[:3,0]); up=W[:3,:3].T@(0,0,1.)/sc; h0=(W[2,3]-s.floor)/sc; t=TIE['t']; half=t*.5; K=s._rel('neck'); ds=.005; n=int(TIE['L']/ds)+1; m,c=TIE['rows'],TIE['cols']; F=s.fields; clear=np.array([.0046,.0014,.0014])+half
        M=np.stack([np.linalg.inv(x)[:3] for x in (s._rel('spine'),s._rel('legL')@np.array(Matrix.Translation((.008,0,0))),s._rel('legR')@np.array(Matrix.Translation((-.008,0,0))))])
        rot=[Euler([math.radians(a) for a in s.deg(f'tie{i}')]).to_matrix() for i in (1,2,3)]; sw=np.array([rot[0],rot[0]@rot[1],rot[0]@rot[1]@rot[2]],float); yaw=sum(s.deg(f'tie{i}')[2] for i in (1,2,3))
        flatw=lambda v:(v-up*(v@up))/np.linalg.norm(v-up*(v@up)+1e-9); k=min(max((.92-up[2])/.55,0),1); k=k*k*(3-2*k); lay=flatw(np.array([0,-1.,-.6*k])); unit=lambda v:v/np.linalg.norm(v)
        C,D_,Ns=_walk(K[:3,:3]@TIE['at']+K[:3,3],unit(K[:3,:3]@np.array([0,-.12,-1.])),K[:3,:3]@np.array([0,-1.,.12]),n,ds,F,M,clear,up,h0,half,.017,sw,lay,np.cross(up,lay),math.radians(yaw),math.radians(s.meander))
        S=TIE['S']; u=TIE['u']; A=np.arange(n)*ds; I=lambda X:np.stack([np.interp(S,A,X[:,k]) for k in range(3)],-1); Pc,Nn,Td=I(C),I(Ns),I(D_); X=np.cross(Nn,Td); X/=np.linalg.norm(X,axis=-1)[...,None]; G=(Pc+X*(u*TIE['w']*.5)[...,None]).reshape(-1,3)
        G=_cloth(G,*TIE['springs'],2*c,F,M,clear,up,h0,half,70,3,.0004,.5).reshape(m,c,3)
        a,b=np.gradient(G,axis=0),np.gradient(G,axis=1); Nn=np.cross(a,b); Nn/=np.linalg.norm(Nn,axis=-1)[...,None]+1e-12; near=np.exp(-S/.035); G=G+Nn*(-.05*u**2*TIE['w']*(1+3*near)-.0055*near*np.exp(-(u/.30)**2)+.0010*np.sin(S*62+u*1.4)*(S>.05))[...,None]; G=G.reshape(-1,3); e=G@up+h0-half; G-=np.minimum(e,0)[:,None]*up; Nn=Nn.reshape(-1,3); r=(half*np.sqrt(np.clip(1-np.abs(np.tile(u,m))**6,0,1)))[:,None]; V=np.vstack([G+Nn*r,G-Nn*r])
        me=s.p['tie'].data; me.vertices.foreach_set('co',V.astype(np.float32).ravel()); me.update(); s.path=C; return s

def dino(parent=None,loc=(0,0,0),rot=(0,0,0),scale=1.,fur=1.):
    """the prosecutor, standing at attention. parent, loc, rot (degrees), scale: where he stands; fur: share of the pile fibres (1 = 57,000; .1 for quick looks). returns a Dino
    joints: hips > spine > neck > head > (skull) > jaw, eyeL/R > pupilL/R, lidL/R, lowL/R (lower lids); browL/R; hips > legL/R, tail1 > tail2 > tail3; spine > armL/R > foreL/R > indexL/R, thumbL/R (claws); neck > tie1 > tie2 > tie3
    parts (D.p, for hide_render): head jaw trunk neck pelvis belly stitches patch armL.. foreL.. legL.. tail1.. eyeL.. lidL.. browL.. teethU teethD band knot tie"""
    B=Dino('dino',parent,loc,rot,scale); ink=felt_('#0d0b0c',26.,bump=.6); cream=felt_(CREAM,19.,bump=.36,tone=.62,mottle=.14); white=felt_(WHITE,24.,bump=.40,tone=.40); maw=felt_(DARK,16.); fin=felt_(SPIKE,14.); q=np.random.default_rng(3); F=lambda n:int(n*fur); V3=lambda *a:np.array(a,float); unit=lambda v:np.asarray(v,float)/np.linalg.norm(v)
    B.joint('hips',loc=(0,.006,.106)); B.joint('spine','hips',(0,0,.010)); B.joint('neck','spine',(0,-.006,.130)); B.joint('head','neck',(0,-.006,.044)); head=B.joint('skull','head'); head.scale=(1.08,)*3; jaw=B.joint('jaw','skull',HINGE)
    hips,spine,neck=B.j['hips'],B.j['spine'],B.j['neck']; back=lambda P:P[:,1]>-.01
    # ---- body
    B.add('pelvis',sew('pelvis',shape(PELVIS,.0042,back),hips,F(1000),seed=1)); B.add('trunk',sew('trunk',shape(TRUNK,.0038,back,(1,1,3)),spine,F(8000),seed=2,keep=lambda P:~((P[:,1]<-.03)&((P[:,0]/.050)**2+((P[:,2]-.040)/.096)**2<1)))); B.add('neck',sew('neck',shape(NECK,.0042,back,(1,1,3)),neck,F(1900),seed=3))
    # ---- the belly: cream felt, sewn on with a blanket stitch
    def belly(a,r=1.):
        a=np.asarray(a,float); x=.0545*np.sin(a)*(1-.20*np.cos(a))*r; z=.040+.0985*np.cos(a)*r; p=TRUNK.raycast(np.stack([x,np.full_like(x,-.2),z],-1),np.broadcast_to((0.,1.,0.),(len(x),3)))[0]; return p,TRUNK.normal(p)
    n,rs=108,np.r_[np.linspace(.08,.93,12),.975,1.,1.]; a=np.arange(n)*2*np.pi/n; ns=54; off=np.r_[np.full(12,.0024),.0021,.0012,-.0015]; V=[]
    for r,t in zip(rs,off): p,m=belly(a,r*(1-(r>.9)*.014*np.abs(np.cos(a*ns/2))**8)); V.append(p+m*t)
    V=np.vstack(V+[belly([0.],0.)[0]+[[0,-.0024,0]]]); i=np.arange(n); j=(i+1)%n; T=np.vstack([np.stack([k*n+i,k*n+j,(k+1)*n+j,(k+1)*n+i],1) for k in range(len(rs)-1)]); T3=np.stack([np.full(n,len(V)-1),j,i],1); o=B.add('belly',mesh('belly',V,(T[:,::-1],T3[:,::-1]),cream,spine))
    c=(np.arange(ns)+.5)*2*np.pi/ns+q.normal(0,.008,ns); lo,m0=belly(c,1.006); hi,m1=belly(c+q.normal(0,.012,ns),1-.098*q.uniform(.85,1.2,ns)); lines=[bez([lo[k]+m0[k]*.0002,(lo[k]*.8+hi[k]*.2)+m0[k]*.0036,(lo[k]*.3+hi[k]*.7)+m1[k]*.0036,hi[k]+m1[k]*.0012],10) for k in range(ns)]; e=[]
    for k in range(ns): p,m=belly(np.array([(c[k]+(c[(k+1)%ns]+(2*np.pi if k==ns-1 else 0)))/2]),1.016); e+=[lo[k]+m0[k]*.0020,p[0]+m[0]*.0018]
    e=bez(np.array(e+e[:1]),ns*6); B.add('stitches',yarn('stitches',lines+[e],.00105,YARN,spine))
    # the mended spot: a patch on the seat, which he hides from the court
    m=9; g=np.linspace(-1,1,m); ang=math.radians(-9); pu,pv=np.meshgrid(g*.0190,g*.0170,indexing='ij'); X=-.047+pu*math.cos(ang)-pv*math.sin(ang); Z=.030+pu*math.sin(ang)+pv*math.cos(ang); P=TRUNK.raycast(np.stack([X.ravel()*0,X.ravel()*0,Z.ravel()],1),np.stack([X.ravel(),np.full(m*m,.055),X.ravel()*0],1))[0]; Nn=TRUNK.normal(P); e=np.maximum(abs(pu)/.0190,abs(pv)/.0170).ravel(); o=B.add('patch',mesh('patch',P+Nn*np.where(e>.99,.0008,.0030)[:,None],[(i*m+j,i*m+j+1,(i+1)*m+j+1,(i+1)*m+j) for i in range(m-1) for j in range(m-1)],mat('cloth','#8d7b68',scale=15.),spine)); G=P.reshape(m,m,3); Mn=Nn.reshape(m,m,3); ln=[]
    for (i0,j0,di,dj) in ((0,0,1,0),(0,m-1,1,0),(0,0,0,1),(m-1,0,0,1)):
        for k in range(1,m-1,2): i,j=i0+di*k,j0+dj*k; c=G[i,j]; d=c-G[(m-1)//2 if dj else i,(m-1)//2 if di else j]; d/=np.linalg.norm(d); ln.append(bez([c-d*.0050+Mn[i,j]*.0032,c-d*.0010+Mn[i,j]*.0046,c+d*.0034+Mn[i,j]*.0016],8))
    yarn('patch_stitches',ln,.0008,'#e4d6b4',spine)
    # ---- head
    nose=lambda P:np.clip(1.15-np.linalg.norm((P-(0,-.137,.084))/(.040,.030,.026),axis=1),0,1)
    B.add('head',sew('head',shape(HEAD,.0034,lambda P:(P[:,2]>.075)|(P[:,1]<-.118)),head,F(17000),seed=4,flow=(0,1,-.25),wear=nose,keep=lambda P:~((P[:,1]<BACK-.002)&(P[:,2]<lip(P[:,1])+.0015)))); B.add('jaw',sew('jaw',shape(JAW,.0034,lambda P:P[:,2]<-.012),jaw,F(6500),seed=5,flow=(0,1,0)))
    def rim(node,zf,y0):      # outline of the mouth from the left corner around the front to the right corner
        y1=hit(node,(0,-.07,zf(-.14)),(0,-1,0))[0][1]+.0002; y=y0+(y1-y0)*np.sin(np.linspace(0,np.pi/2,26)); x=hit(node,np.stack([y*0,y,zf(y)],1),np.broadcast_to((1.,0,0),(26,3)))[:,0]; x[-1]=0; O=np.stack([x,y,zf(y)],1); return O,np.vstack([O,O[-2::-1]*(-1,1,1)])
    def plate(O,inset,dz,sag): u=np.linspace(-1,1,11); g=np.sin(np.linspace(0,np.pi/2,len(O)))**3; V=np.stack([np.outer(np.maximum(O[:,0]-inset,0),u),np.repeat((O[:,1]+inset*g)[:,None],11,1),O[:,2][:,None]+dz+sag*(1-u**2)[None]*np.sqrt(np.clip(O[:,0]/.03,0,1))[:,None]],-1).reshape(-1,3); return V,np.array([(i*11+j,i*11+j+1,(i+1)*11+j+1,(i+1)*11+j) for i in range(len(O)-1) for j in range(10)])
    H=HINGE; up,U=rim(SKULL,lambda y:lip(y)+.001,BACK); lo_,W=rim(JAW_,lambda y:lip(y+H[1])-H[2]-.002,-.026)
    mesh('palate',*plate(up,.0028,-.0034,0),maw,head); mesh('mawfloor',*plate(lo_,.0028,.0034,0),maw,jaw); ball('throat',(.046,.018,.027),maw,head,(0,BACK-.002,.038),seg=28); ball('tongue',(.019,.043,.0048),felt_('#7a3f3e',18.),jaw,(0,-.054,.0014),seg=30)
    yarn('lip',[U*(1,1,1)+(0,0,-.0006)],.0012,YARN,head); yarn('lip',[W+(0,0,.0010)],.0012,YARN,jaw)
    def teeth(node,C,down,pos,h,w,out,joint):
        s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; s-=s[-1]/2; T=np.gradient(C,axis=0); parts=[]
        for k,x in enumerate(pos):
            p=np.array([np.interp(x,s,C[:,i]) for i in range(3)]); t=np.array([np.interp(x,s,T[:,i]) for i in range(3)]); t[2]=0; t/=np.linalg.norm(t); n=np.cross(t,(0,0,1.)); n*=np.sign(n@(p-(0,-.05,p[2])))
            f=1-.38*(abs(x)/abs(pos).max())**1.5; hh=h*f*q.uniform(.92,1.08); ww=w*(.55+.45*f)*q.uniform(.94,1.06); d=(0,0,-1. if down else 1.)+n*out; ins=.0030+max(0.,max(node.distance(np.array([p-n*.0030+t*(a*ww/2)-d*b for a in (-1,0,1) for b in (.0020,.0042)])))+.0025); parts.append(put(flat(corner([(-ww/2,-.0042),(ww/2,-.0042),(ww/2,0),(q.normal(0,.0007)+.0006,hh),(q.normal(0,.0007)-.0006,hh),(-ww/2,0)],60,.8),.0024,.1),p-n*ins,t,d))
        V,Fc=join(parts); a=lip(V[:,1]+(0 if down else H[1]))-(0 if down else H[2]); i=np.flatnonzero((V[:,2]>a+.0004) if down else (V[:,2]<a-.0012)); X=HEAD if down else JAW
        for _ in range(3): V[i]-=X.normal(V[i])*np.maximum(X.distance(V[i])+.0018,0)[:,None]      # no root looks out of the lip
        return mesh('teeth',V,Fc,white,joint)
    k=np.arange(5)+.5; B.add('teethU',teeth(SKULL,U,True,np.r_[-k[::-1],k]*.0186,.0212,.0140,.20,head)); k=np.arange(-5,6); B.add('teethD',teeth(JAW_,W,False,k*.0172,.0190,.0128,.06,jaw))
    for s in (-1,1):
        p=hit(SKULL,(s*.0130,-.3,.0860),(0,1,0))[0]; m=SKULL.normal(p[None])[0]; o=ball('nostril',(.0046,.0016,.0030),ink,head,p+m*.0003,seg=16); o.rotation_euler=Vector(m).to_track_quat('-Y','Z').to_euler()
    # ---- eyes, lids, brows
    R=B.R=.0235; lidc=felt_(mix(GREEN,'#0a1710',.25),18.); brow=felt_('#1c2a22',18.)
    for s in (-1,1):
        k='RL'[s>0]; yaw=24; m=unit((s*math.sin(math.radians(yaw)),-math.cos(math.radians(yaw)),.10)); p=hit(SKULL,(s*.0400,-.3,.1010),(0,1,0))[0]; e=B.joint('eye'+k,'skull',p-m*(R-.0098),(-6,0,s*yaw)); B.add('eye'+k,ball('eye',R,white,e,seg=44))
        t=B.joint('pupil'+k,'eye'+k); al=np.r_[np.linspace(0,.335,6),.345]; rr=np.r_[np.full(5,R+.0012),R+.0008,R-.0006]; n=26; ph=np.arange(n)*2*np.pi/n; V=[(0,-R-.0012,0)]+[(r*np.sin(x)*np.cos(f),-r*np.cos(x),r*np.sin(x)*np.sin(f)) for x,r in zip(al[1:],rr[1:]) for f in ph]; T=[(0,1+i,1+(i+1)%n) for i in range(n)]+[(1+j*n+i,1+(j+1)*n+i,1+(j+1)*n+(i+1)%n,1+j*n+(i+1)%n) for j in range(5) for i in range(n)]; mesh('pupil',V,T,ink,t); yarn('light',[[(-.0036,-R-.0011,.0032),(-.0029,-R-.0019,.0038),(-.0018,-R-.0011,.0044)]],.00055,WHITE,t)
        for nm,sg,Rl in (('lid',1,R+.0030),('low',-1,R+.0024)):
            l=B.joint(nm+k,'eye'+k); o=solid(nm,sdf.subtract(E_((Rl,)*3),sdf.rounded_box((.04,.04,.04),0,(0,0,-.04*sg)),k=.0012),lidc,.0021,l); B.add(nm+k,o); a=np.radians(np.linspace(-84,84,34)); yarn('lash',[np.stack([np.sin(a),-np.cos(a),a*0],1)*(Rl-.0002)],.0010,'#0b1510',l)
        az=np.radians((13,24,36,49,61)); zz=np.array((.1165,.1208,.1228,.1212,.1160)); dr=np.stack([s*np.sin(az),-np.cos(az),az*0],1); p=SKULL.raycast(np.stack([az*0,az*0+.004,zz],1),dr)[0]+dr*.0012; b=B.joint('brow'+k,'skull',p[2],(0,0,s*36)); c,d=math.cos(math.radians(36)),s*math.sin(math.radians(36)); L=(p-p[2])@np.array([[c,-d,0],[d,c,0],[0,0,1]]); o=solid('brow',sdf.spline_tube(L,(.0064,.0070,.0068,.0058,.0036),16),brow,.0022,b); B.add('brow'+k,o); fluff(o,F(1300),.0062,.00021,'#2a3a30',40+s,spread=.45,curl=.7,flow=lambda P,s=s:np.stack([P[:,0]*0+s*.9,P[:,1]*0-.2,P[:,0]*0+.30],1),clump=.4)      # wraps around the ridge
    # ---- legs, tail
    knee=lambda P:np.clip(1.1-np.linalg.norm((P-(0,-.050,-.034))/(.026,.022,.026),axis=1),0,1)+np.clip(1.1-np.linalg.norm((P-(0,-.088,-.076))/(.032,.018,.014),axis=1),0,1)*.8
    S=shape(LEG,.0036,lambda P:P[:,1]<-.004); claw=lambda P,r,up=(0,0,1):tube(None,bez(P,9),np.interp(np.linspace(0,1,9),np.linspace(0,1,len(r)),r),None,seg=10,flat=.72,up=up)
    for s in (-1,1):
        k='RL'[s>0]; l=B.joint('leg'+k,'hips',(s*.050,0,-.004)); B.add('leg'+k,sew('leg'+k,S,l,F(6000),flip=s<0,seed=8+s,loc=(s*.008,0,0),wear=knee)); mesh('toes',*join([claw([(s*.008+x,-.084+abs(x)*.25,-.088),(s*.008+x*1.12,-.098+abs(x)*.3,-.088),(s*.008+x*1.2,-.110+abs(x)*.35,-.0975)],np.linspace(1,.32,9)**.8*.0072) for x in (-.021,0,.021)]),cream,l); ball('sole',(.025,.052,.0016),cream,l,(s*.008,-.034,-.1016),seg=24)
        a=B.joint('arm'+k,'spine',(s*.060,-.034,.108),(-30,s*-30,0)); B.add('arm'+k,sew('arm'+k,shape(R_((0,0,.004),(0,-.002,-.024),.0175,.0145),.0026,lambda P:P[:,1]<.0),a,F(900),seed=20+s,lumps=.0004)); f=B.joint('fore'+k,'arm'+k,(0,-.002,-.024),(-38,0,0)); B.add('fore'+k,sew('fore'+k,shape(R_((0,0,0),(0,-.003,-.022),.0145,.0120),.0026,lambda P:P[:,1]<.0),f,F(800),seed=22+s,lumps=.0004))
        for nm,x,l in (('index',s*.0042,1.),('thumb',-s*.0064,.82)): c=B.joint(nm+k,'fore'+k,(x,-.003,-.027),(0,0 if nm=='index' else s*11,0)); mesh('claw',*claw([(0,.0,.006),(0,-.0010,-.008*l),(0,.0036*l,-.0225*l)],np.linspace(1,.36,9)**.8*.0066*l**.5,(0,1,0)),cream,c)
    def button(node,joint,o,d,r,x=0.):      # limbs hang on a strong thread with a wooden button, as in old toys
        p=hit(node,o,d)[0]; m=unit(node.normal(p[None])[0]*(1,.5,.5)); f=np.arange(26)*2*np.pi/26; pr=((r*.55,.0019),(r*.74,.0020),(r*.90,.0030),(r,.0022),(r*.98,-.0030)); V=np.vstack([np.c_[np.cos(f)*a,np.sin(f)*a,f*0+h] for a,h in pr]+[[(0,0,.0019)]]); i=np.arange(26); g=(i+1)%26; T=[(130,a,b) for a,b in zip(i,g)]+[(k*26+a,(k+1)*26+a,(k+1)*26+b,k*26+b) for k in range(4) for a,b in zip(i,g)]; Q=np.array(Vector(m).to_track_quat('Z','Y').to_matrix()); at=p+m*.0022+(x,0,0)
        mesh('button',V@Q.T+at,T,mat('wood','#6a4c36',scale=24.),joint); yarn('button_thread',[bez([(-.0024,y,.0004),(-.0021,y,.0029),(0,y*1.2,.0036),(.0021,y,.0029),(.0024,y,.0004)],12)@Q.T+at for y in (-.0012,.0012)],.00075,'#e4d6b4',joint)
    for s in (-1,1): k='RL'[s>0]; button(R_((0,0,.004),(0,-.002,-.024),.0175,.0145),B.j['arm'+k],(s*.1,-.001,.002),(-s,0,0),.0072); button(LEG,B.j['leg'+k],(s*.1,.004,.006),(-s,0,0),.0098,s*.008)
    a='hips'
    for i,(L,r0,r1) in enumerate(TAIL):
        t=B.joint(f'tail{i+1}',a,(0,.040,-.004) if i==0 else (0,TAIL[i-1][0],0),((-28,2,17)[i],0,(10,14,18)[i])); tip=(lambda P,L=L:np.clip((P[:,1]-L*.35)/(L*.6),0,1)) if i==2 else None; B.add(f'tail{i+1}',sew(f'tail{i+1}',shape(R_((0,0,0),(0,L,0),r0,r1),.0034 if i<2 else .0026,lambda P:P[:,2]>-.001),t,F((4300,3000,2000)[i]),seed=12+i,flow=(0,1,0),wear=tip)); a=f'tail{i+1}'
    # ---- the spikes, sewn into the seam of the back
    def spikes(node,rays,parent,sewn=False):
        parts=[]; seams=[]
        for (o,d,h) in rays: p=hit(node,o,d)[0]; m=node.normal(p[None])[0]; m[0]=0; m=unit(m); t=np.array([0,m[2],-m[1]]); w=h*q.uniform(1.0,1.12); h=h*q.uniform(.95,1.06); seams+=[bez([p+t*(x*w)+m*.0045+(s_*.0016,0,0),p+t*(x*w)+m*.0012+(s_*.0030,0,0),p+t*(x*w)+m*.0006+(s_*.0050,0,0)],7) for x in (-.33,.02,.36) for s_ in (-1,1)]; parts.append(put(flat(corner([(-w/2,-.004),(w/2,-.004),(w/2,0),(w*.22,h),(-w/2,0)],48,1.3),.0036),p,-t if t[2]>0 else t,m))
        if sewn: yarn('spike_stitches',seams,.00055,'#b9b392',parent)
        return mesh('spikes',*join(parts),fin,parent)
    ang=lambda a:(0,math.sin(math.radians(a)),math.cos(math.radians(a))); spikes(SKULL,[((0,.010,.068),ang(a),h) for a,h in ((8,.015),(36,.019),(66,.022))],head); spikes(NECK,[((0,-.004,.020),(0,1,0),.024)],neck); spikes(TRUNK,[((0,-.01,z),(0,1,0),h) for z,h in ((.118,.026),(.087,.028),(.055,.029),(.022,.028))],spine,True)
    for i,ys in enumerate(((.030,.058,.084),(.030,.056),(.004,.026,.045))): L,r0,r1=TAIL[i]; spikes(R_((0,0,0),(0,L,0),r0,r1),[((0,y,0),(0,0,1),h) for y,h in zip(ys,((.024,.022,.020),(.017,.015),(.0125,.0105,.0085))[i])],B.j[f'tail{i+1}'],i==0)
    # ---- the tie: a band around the neck, the knot, the long blade
    tie=stripes(); n=84; a=np.arange(n)*2*np.pi/n; hh=np.linspace(-.5,.5,7); z0=.0245-.0085*np.cos(a); o=np.stack([a*0,np.full(n,-.003),z0],1); dr=np.stack([np.sin(a),-np.cos(a),a*0],1); V=[];U=[]; p0=NECK.raycast(o,dr)[0]; L=np.r_[0,np.cumsum(np.linalg.norm(np.roll(p0,-1,0)-p0,axis=1))[:-1]]
    for h in hh: e=o+(0,0,h*.026); p=NECK.raycast(e,dr)[0]; m=NECK.normal(p); V.append(p+m*(.0008+.0030*(1-abs(2*h)**5))); U.append(np.c_[np.full(n,h*.026),L])
    i=np.arange(n); j=(i+1)%n; B.add('band',mesh('band',np.vstack(V),np.vstack([np.stack([k*n+i,k*n+j,(k+1)*n+j,(k+1)*n+i],1) for k in range(6)]),tie,neck,uv=np.vstack(U))); c=np.array([0,-.0585,.0085])
    kn=lambda p:np.c_[p[:,0]*(1+(.019-p[:,2])*17.)+.0016*np.sin(p[:,2]*90),p[:,1]-7.*np.clip(p[:,0],-.03,.03)**2+.0022*np.exp(-((p[:,0]+.0085+p[:,2]*.42)/.0016)**2)*(p[:,1]<0),p[:,2]+5.*np.clip(p[:,0],-.03,.03)**2]; box=sdf.rounded_box((.0250,.0115,.0195),.0088); d=meshing.mesh_sdf(Fn(lambda p:box.distance(kn(p))*.8,(-.03,-.02,-.024),(.03,.022,.022)),cell=.0015); V=d.vertices; B.add('knot',mesh('knot',V,d.tris,tie,neck,uv=np.c_[V[:,0]*.95,V[:,2]+.004],loc=c,rot=(6,0,2)))
    TIE['at']=c+(0,.0005,-.0165); m,c=TIE['rows'],TIE['cols']; u=np.linspace(-1,1,c); v=np.linspace(0,1,m)**.92; S=v[:,None]*(TIE['L']-np.abs(u)*TIE['w1']*.5); w=TIE['w0']+(TIE['w1']-TIE['w0'])*(S/TIE['L'])**.9; uv=np.stack([u*w*.5,S],-1).reshape(-1,2); ix=np.arange(m*c).reshape(m,c); pr=lambda a,b,k:(ix[a].ravel(),ix[b].ravel(),k); _=slice(None); a,z=slice(None,-1),slice(1,None); aa,zz=slice(None,-2),slice(2,None); sp=[pr((a,_),(z,_),1.),pr((_,a),(_,z),1.),pr((a,a),(z,z),.95),pr((a,z),(z,a),.95),pr((aa,_),(zz,_),.35),pr((_,aa),(_,zz),.6)]; I_,J_=(np.concatenate([x[k] for x in sp]) for k in (0,1)); TIE.update(S=S,u=u,w=w,springs=(I_,J_,np.linalg.norm(uv[I_]-uv[J_],axis=1),np.concatenate([np.full(len(x[0]),x[2]) for x in sp]))); B.fields=_fields(); q0=np.stack([ix[:-1,:-1],ix[1:,:-1],ix[1:,1:],ix[:-1,1:]],-1).reshape(-1,4); N_=m*c; ring=np.r_[ix[:,0],ix[-1,1:],ix[::-1,-1][1:],ix[0,::-1][1:-1]]; r2=np.roll(ring,-1); F_=np.vstack([q0,q0[:,::-1]+N_,np.stack([ring,ring+N_,r2+N_,r2],1)]); B.add('tie',mesh('tie',np.zeros((2*N_,3))+np.arange(2*N_)[:,None]*1e-6,F_,tie,B.root,uv=np.vstack([uv,uv])))
    B.joint('tie1','neck',TIE['at']); B.joint('tie2','tie1',(0,0,-.075)); B.joint('tie3','tie2',(0,0,-.075)); B.ready=True; B.drape()
    return B
