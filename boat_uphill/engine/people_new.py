"""people.py - the twelve in the screening room, carved from lindenwood with a knife and a gouge, then painted.
    p=Person('client',parent,loc,rot); p.act(t,...)        a person looks toward -Y; loc = the place of the chair on the floor (middle of the seat)
    act(t, sway, look, tilt, nod, lean, cup) and, if wanted: blink 0..1 (None: by itself), brow -1 worried .. +1 raised, calm 0..1 (breath),
        press 0..1 (director: right forefinger on the orange key), hood 0..1 (director: half up .. up), hand 0..1 (friend: hand before the mouth; None: comes with the lean), point 0..1 (rider: free hand shows upward)
    python people.py OUT.jpg [scale] [kinds]     test sheet"""
from figure import *; import kit
S=sdf
KINDS=['client','perm','beanie','elder','director','friend','rider','guard','mop','granny','student','office']
READY=['client','director']
SEAT=.45      # height of the folding chairs
SIZE=dict(client=1.,perm=.95,beanie=1.,elder=.97,director=.90,friend=1.10,rider=1.01,guard=1.03,mop=.94,granny=.86,student=.93,office=.99)
# ================= shapes =================
class Fn(S.SDF):
    """a shape from a function of the points; lo, hi: the box it lies in"""
    def __init__(s,f,lo=(-2,)*3,hi=(2,)*3): s.f,s.lo,s.hi=f,np.array(lo,float),np.array(hi,float)
    def distance(s,p): return s.f(p)
    def bounds(s): return s.lo,s.hi
def half(p,n):
    """all that lies behind the plane through p (n points out of it)"""
    p=np.array(p,float); n=np.array(n,float); n/=np.linalg.norm(n); return Fn(lambda q:(q-p)@n)
def prism(P,ax='y',both=False):
    """a flat outline, seen from the front (ax y: points x,z), the side (x: y,z) or above (z: x,y), endless in depth"""
    P=np.array(P,float); i=dict(x=[1,2],y=[0,2],z=[0,1])[ax]
    def f(p):
        q=p[:,i]; q=np.stack([np.abs(q[:,0]),q[:,1]],1) if both else q; d=np.full(len(q),1e9); s=np.ones(len(q))
        for a,b in zip(P,np.roll(P,-1,0)): e=b-a; w=q-a; v=w-np.clip(w@e/(e@e),0,1)[:,None]*e; d=np.minimum(d,(v*v).sum(1)); A,B,C=q[:,1]>=a[1],q[:,1]<b[1],e[0]*w[:,1]>e[1]*w[:,0]; s=np.where((A&B&C)|~(A|B|C),-s,s)
        return s*np.sqrt(d)
    return Fn(f)
def panel(base,P,lift,both=False,side='front',k=.005,ax='y',deep=.03):
    """a piece of cloth on a body: outline P as seen from the front (or back), `lift` metres proud of the body"""
    P=np.array(P,float); g=-1 if side=='front' else 1; n=S.intersect(S.intersect(S.Offset(base,lift),prism(P,ax,both),k=k),S.subtract(half((0,g*.01,0),(0,-g,0)),S.Offset(base,-deep)),k=0); lo,hi=[np.array(q) for q in base.bounds()]; m=lift+.006
    if ax=='y': x=np.abs(P[:,0]).max() if both else None; lo=np.array([-x if both else max(lo[0]-m,P[:,0].min()),lo[1]-m,max(lo[2]-m,P[:,1].min())]); hi=np.array([x if both else min(hi[0]+m,P[:,0].max()),hi[1]+m,min(hi[2]+m,P[:,1].max())])
    else: lo,hi=lo-m,hi+m
    return Fn(n.distance,lo-.002,hi+.002)
def groove(node,u,amp):
    """gouge marks: u(points) counts the strands, a sharp valley at every whole number"""
    lo,hi=node.bounds(); return Fn(lambda p:node.distance(p)+amp*(1-np.abs(np.sin(np.pi*u(p)))),lo,hi)
def strands(node,c,axis,n,amp,seed=0,twist=0.,fade=.035,wob=.0):
    """n strands that run out from an axis through c: hair from the crown, ribs of a cap. twist: turn per metre"""
    c=np.array(c,float); a=np.array(axis,float); a/=np.linalg.norm(a); u=np.cross(a,(0,0,1) if abs(a[2])<.9 else (1,0,0)); u/=np.linalg.norm(u); v=np.cross(a,u); w=np.concatenate([[0],np.cumsum(.55+.9*rng('strand',seed).random(n))]); w/=w[-1]; lo,hi=node.bounds()
    def f(p): q=p-c; x,y,z=q@u,q@v,q@a; h=np.hypot(x,y); g=np.interp(((np.arctan2(y,x)+twist*z+wob*np.sin(z*60))/(2*np.pi))%1.,w,np.arange(n+1)); return node.distance(p)+amp*np.clip(h/fade,0,1)*(1-np.abs(np.sin(np.pi*g)))
    return Fn(f,lo,hi)
def folds(node,L,amp=.007,w=.010):
    """folds of cloth, clear cuts across a sleeve or a leg: L = [(point, direction)]: a groove along the plane through the point, deepest there"""
    L=[(np.array(p,float),np.array(n,float)/np.linalg.norm(n)) for p,n in L]; lo,hi=node.bounds()
    def f(p):
        d=node.distance(p)
        for q,n in L: v=p-q; h=v@n; r=np.linalg.norm(v-h[:,None]*n,axis=1); d=d+amp*np.clip(1-np.abs(h)/w,0,1)*np.clip(1.25-r/.075,0,1)
        return d
    return Fn(f,lo,hi)
def cone(a,b,r1,r2): return S.round_cone(a,b,r1,r2)
def two_sided(n,k=.02): return S.SymmetricX(n,k)
# ================= pieces =================
_G={}      # points and triangles of the finished pieces, for the inlays
def ridge(V,T,a=.20,b=.46):
    """sharp outer edges of a piece 0..1: there the paint is rubbed off first"""
    N=normals(V,T); i=np.concatenate([T[:,0],T[:,1],T[:,2]]); j=np.concatenate([T[:,1],T[:,2],T[:,0]]); d=V[j]-V[i]; c=-(N[i]*d).sum(1)/(np.linalg.norm(d,axis=1)+1e-12); n=np.bincount(i,minlength=len(V))+1e-9; h=np.bincount(i,c,len(V))/n; h=.5*h+.5*np.bincount(i,h[j],len(V))/n; h=np.clip((h-a)/(b-a),0,1); return h*h*(3-2*h)
def part(name,node,material,cell=.007,cut=.055,k=.96,parent=None,seed=None,worn=.9,loc=(0,0,0),rot=(0,0,0),raw=None,flip=False):
    """a carved and painted piece (like kit.solid, but the paint also goes off at the outer edges)"""
    if raw is None: d=meshing.mesh_sdf(node,cell=cell); raw=(d.vertices,d.tris)
    V,T=raw
    if flip: V,T=V*np.array([-1,1,1]),T[:,::-1]
    e=np.zeros(len(V))
    if cut: V,e=carve(V,T,cut,k,seed if seed is not None else name)
    if worn: e=np.maximum(e,worn*ridge(V,T))
    o=mesh(name,V,T,material,parent,attrs={'edge':e},loc=loc,rot=rot); _G[o.name]=(V,T); return o
def on(node,x,z,back=False):
    """where the line of sight from the front (back) meets a body, and which way the surface looks there"""
    x,z=np.broadcast_arrays(np.atleast_1d(np.asarray(x,float)),np.atleast_1d(np.asarray(z,float))); g=1. if back else -1.; o=np.stack([x,np.full(len(x),g*.6),z],1); p,_=node.raycast(o,np.tile((0,-g,0.),(len(x),1)),2.,64,2e-5); return p,node.normal(p,1e-3)
def line(name,node,P,r,material,parent,lift=0.,n=20,back=False,seg=6):
    """a thin inlaid line over a body, P = [(x,z)] seen from the front"""
    Q=bez([(x,0,z) for x,z in P],n); p,N=on(node,Q[:,0],Q[:,2],back); return mesh(name,*tube(None,p+N*lift,r,seg=seg),material,parent)
def studs(name,L,material,parent,seg=14):
    """buttons, pearls, dots: L = [(point, normal, radius, height)] turned discs that sit in the surface"""
    A=[]
    for p,n,r,h in L: n=np.array(n,float); n/=np.linalg.norm(n); u=np.cross(n,(0,0,1) if abs(n[2])<.9 else (1,0,0)); u/=np.linalg.norm(u); V,F=lathe(None,[(.0004,-h),(r*.96,-h),(r,h*.35),(r*.86,h),(r*.5,h*.86),(.0004,h*.8)],seg=seg); A.append((np.asarray(p)+V@np.stack([u,np.cross(n,u),n]),F))
    return mesh(name,*join(A),material,parent)
def dots(o,r,gap,material,parent,seed=0,where=None,h=.0016,seg=10):
    """small inlaid discs all over a finished piece"""
    V,T=_G[o.name]; N=normals(V,T); q=rng('dots',seed); L=[]; C=np.zeros((0,3))
    for i in q.permutation(len(V)):
        if (where is None or where(V[i])) and (not len(C) or np.linalg.norm(C-V[i],axis=1).min()>gap): C=np.vstack([C,V[i]]); L.append((V[i],N[i],r*(.8+.4*q.random()),h))
    return studs(o.name+'dots',L,material,parent,seg)
# ================= paint =================
def paint(c,wear=.55,wood_='#a67f55',**k): return wood(wood_,c,wear=wear,**{**dict(tone=.26,fine=.12,rough=.66,scale=1.25,key='paint'),**k})
def more(m):
    """opens a finished material again"""
    N=Net.__new__(Net); N.m=m; N.t=m.node_tree; N.n=N.t.nodes; N.b=N.n['Principled BSDF']; N.out=N.n['Material Output']; return N
def skin(c=SKIN,blush=.30,nose=.0,key='skin'):
    """bare oiled lindenwood with a little red rubbed into cheeks and nose (places in the space of the head)"""
    k=('skin',c,blush,nose,key)
    if k in kit._M: return kit._M[k]
    N=more(wood(c,tone=.17,fine=.08,rough=.50,scale=1.4,bump=.18,key=k)); b=N.b.inputs['Base Color'].links[0].from_socket; v=N.node('VectorMath',{0:N.n.new('ShaderNodeTexCoord').outputs['Object']},operation='ABSOLUTE')
    for p,r,a in (((.054,.083,.066),.034,blush),((.0,.120,.084),.026,nose),((.092,.0,.100),.045,blush*.6)):
        if a: b=N.mixc(N.math('MULTIPLY',N.step(N.node('VectorMath',{0:v,1:p},out='Value',operation='DISTANCE'),r,r*.25),a),b,lin('#b34a35'))
    N.t.links.new(b,N.b.inputs['Base Color']); kit._M[k]=N.m; return N.m
def shine(color,k_=.10,rough=.02,clear=False,key=None):
    """a glossy skin over a dark body (visor) or over nothing (the lens of glasses): it mirrors the screen but throws no shadow"""
    k=('shine',color,k_,rough,clear,key)
    if k in kit._M: return kit._M[k]
    N=Net('shine'); f=N.math('ADD',N.math('MULTIPLY',N.node('LayerWeight',{0:.32}),.9),k_,clamp=True); a=N.node('BsdfTransparent',{0:lin(color)}) if clear else N.node('BsdfDiffuse',{0:lin(color)}); m=N.node('MixShader',{0:f,1:a,2:N.node('BsdfGlossy',{0:(1.,1.,1.),1:rough})}); N.t.links.new(m,N.out.inputs[0]); kit._M[k]=N.m; return N.m
EYE=lambda:flat('#130e0b',.05,.8,key='eye'); DOT=lambda:flat('#f6f1e6',.4,key='eyedot')
# ================= the puppet =================
LIMB=('up','fore','hand','thigh','shin','foot')
class Person:
    def __init__(s,kind,parent=None,loc=(0,0,0),rot=(0,0,0),sitting=True):
        s.kind,s.sitting=kind,sitting; k=s.k=SIZE[kind]; s.f=Figure(kind,parent,loc,rot,k=k,**dict(client=dict(),director=dict(wide=.92),friend=dict(wide=.88,arms=(.285,.265))).get(kind,{})); s.lids=[]; s.brows=[]; s.hs=1.12; s.more=lambda *a:None
        s.q=dict(y=.05,hips=4.,chest=4.,neck=2.,head=-12.,feet=(.12,-.44),toe=8.,heel=0.,rest=(.0,.27),knee=(.1,-.3,1.),breath=3.4+1.3*rng(kind,'b').random(),ph=rng(kind,'p').random()); s.on={}      # on: what a hand holds: name -> function that gives (point, matrix)
        getattr(s,'_'+kind,s._plain)(); s.eyes=joint(s.f.head,(0,-.10,.115),name=kind+'eyes'); s.act(0.)
    def j(s,where): f=s.f; return getattr(f,where) if hasattr(f,where) else f.p[where]
    def put(s,where,node,material,cell=.007,cut=.055,k=.96,**kw):
        """a carved piece on a joint; a limb without L/R: both sides"""
        if where in LIMB: d=meshing.mesh_sdf(node,cell=cell); return [part(f'{s.kind}_{where}{c}',None,material,cell,cut,k,s.f.p[where+c],raw=(d.vertices,d.tris),flip=c=='R',**kw) for c in 'LR']
        return part(f'{s.kind}_{where}',node,material,cell,cut,k,s.j(where),**kw)
    def line(s,where,node,P,r,material,**k): return line(f'{s.kind}_line',node,P,r,material,s.j(where),**k)
    def buttons(s,where,node,P,r,h,material,back=False): X=np.array(P,float); p,n=on(node,X[:,0],X[:,1],back); return studs(f'{s.kind}_buttons',[(a,b,r,h) for a,b in zip(p,n)],material,s.j(where))
    # ----- head -----
    def face(s,mat,size=1.13,skull=(.087,.100,.112),jaw=(.066,.060,.056),jz=.044,cheek=.0,nose=(.0085,.0145,.036,.020),ear=(.011,.021,.030,14),eye=(.034,.116,.0100,.0120),brow=('#4a3b30',.017,.056,.146,.0064,.0042),mouth=(.047,.020,.0025),lip='#5c3626',neck=.046,socket=1.):
        """a simple head: egg, jaw, nose, ears, inlaid glossy eyes, brows on joints, a closed line for the mouth. returns the shape for hair and hats"""
        f=s.f; f.head.scale=(size,)*3; K=S.blend(S.ellipsoid(skull,(0,-.008,.112)),S.ellipsoid(jaw,(0,-.106+jaw[1],jz)),k=.05); s.skull=S.ellipsoid(skull,(0,-.008,.112))
        if cheek: K=S.blend(K,S.ellipsoid((.024,.018,.020),(.044,-.080,.066)).symmetric_x(),k=.03*cheek)
        y=on(K,0,.118)[0][0,1]; r1,r2,L,out=nose; K=S.blend(K,S.blend(cone((0,y+.005,.122),(0,y-out+r2*.5,.120-L),r1,r2),S.sphere(r2*.62,(r2*.78,y-.002,.118-L)).symmetric_x(),k=.010),k=.012); ex,ez,rx,rz=eye; y=on(K,ex,ez)[0][0,1]
        if socket: K=S.subtract(K,S.ellipsoid((.024,.013*socket,.0135),(ex+.001,y-.006,ez+.003)).symmetric_x(),k=.013)
        f.put('head',K,mat,.0036,.032,parent=None) if False else part(f'{s.kind}_head',K,mat,.0036,.032,.96,f.head)
        if ear: a,b,c,g=ear; e=S.subtract(S.ellipsoid((a,b,c)),S.ellipsoid((a*.8,b*.55,c*.62),(a*.95,-b*.12,.002)),k=.004).rotated((0,0,-g)).at((skull[0]+a*.35,.004,.102)); part(f'{s.kind}_ear',e,mat,.0032,.020,.9,f.head); part(f'{s.kind}_ear',S.MirrorX(e),mat,.0032,.020,.9,f.head)
        s.face_=K
        for g in (1,-1):
            p,n=on(K,g*ex,ez); e=joint(f.head,p[0]+(0,.0025,0),name='eye'); part('eye',S.ellipsoid((rx,.0062,rz)),EYE(),.0022,None,parent=e,worn=0); studs('dot',[((.0032,-.0058,.0045),(.15,-1,.25),.0021,.0012)],DOT(),e,8); s.lids.append(e)
        if brow:
            c,x0,x1,z,r1,r2=brow; m=paint(c,.35,key='brow') if isinstance(c,str) else c
            for g in (1,-1): p,n=on(K,[g*x0,g*.5*(x0+x1),g*x1],[z-.001,z+.0035,z-.003]); o=p.mean(0); b=joint(f.head,o,name='brow'); s.brows.append((b,g,Vector(o))); part('brow',S.spline_tube(p-o+n*.0015,[r1,(r1+r2)*.54,r2],8),m,.003,None,parent=b)
        if mouth: z,w,c=mouth; X=np.linspace(-w,w,13); p,n=on(K,X,z+c*(X/w)**2*2-c); mesh('mouth',*tube(None,p,np.interp(np.abs(X)/w,[0,.75,1],[.0019,.0017,.0009]),seg=6),flat(lip,.7),f.head)
        if neck: part(f'{s.kind}_neck',S.capsule((0,0,-.05),(0,0,.07),neck),mat,.006,.03,.96,f.neck)
        return K
    # ----- hands -----
    def fist(s,mat,c='LR',curl=(16,20,14),grip=None,thumb='side',fat=1.,index=None,skip=(),spread=3.,size=None):
        """a hand: wrist at 0, fingers along -Z, palm toward +Y, thumb of the left one toward -X. grip: radius of what it holds; index: own bend of the forefinger; skip: fingers left out"""
        P=[S.rounded_box((.0375,.0135,.040),.0125,(0,0,-.054)),cone((0,0,.012),(0,0,-.03),.025*fat,.026*fat)]; t=(.42,.32,.26); Q=[]
        for i,(x,L) in enumerate(zip((-.0285,-.0095,.0095,.0275),(.060,.067,.063,.050))):
            if i in skip: continue
            b=curl if i or index is None else index
            if grip is not None and (i or index is None): th=[math.degrees(L*q/(grip+.0105*fat)) for q in t]; b=(th[0]*.62,(th[0]+th[1])/2,(th[1]+th[2])/2)
            p=np.array((x,.0,-.088)); a=0.; r=.0105*fat
            for q,g in zip(t,b): a+=math.radians(g); w=math.radians(spread*(i-1.5)); e=p+L*q*np.array((math.sin(w),math.sin(a),-math.cos(a)*math.cos(w))); P.append(cone(p,e,r,r*.94)); p=e; r*=.94
        T=dict(side=[(-.026,.004,-.028),(-.050,.012,-.054),(-.054,.016,-.082)],grip=[(-.026,.008,-.030),(-.043,.030,-.046),(-.034,.054 if grip is None else .018+grip*1.2,-.064)],over=[(-.026,.008,-.034),(-.038,.034,-.058),(-.012,.042 if grip is None else .022+grip*1.6,-.082)],tuck=[(-.026,.006,-.030),(-.036,.018,-.058),(-.030,.024,-.084)])[thumb]; P+=[cone(T[0],T[1],.0135*fat,.0120*fat),cone(T[1],T[2],.0120*fat,.0105*fat)]
        n=S.blend(*P,k=.0062); d=meshing.mesh_sdf(n,cell=.0036); out=[]
        for g in c: s.f.p['hand'+g].scale=(size or s.hs,)*3; out.append(part(f'{s.kind}_hand{g}',None,mat,.0036,.022,.9,s.f.p['hand'+g],raw=(d.vertices,d.tris),flip=g=='R'))
        return out
    def shoes(s,c,sole='#d8cdb8',high=0.):
        f=S.blend(S.ellipsoid((.042,.104,.042),(0,-.058,-.030)),S.ellipsoid((.040,.058,.052),(0,.004,-.016)),k=.03)
        if high: f=S.blend(f,cone((0,.004,0),(0,.002,high),.046,.050),k=.02)
        cutz=half((0,0,-.062),(0,0,-1)); s.put('foot',S.intersect(f,cutz,k=.004),c if not isinstance(c,str) else paint(c),.006,.040); s.put('foot',S.intersect(S.intersect(S.Offset(f,.006),half((0,0,-.075),(0,0,-1)),k=.004),half((0,0,-.056),(0,0,1)),k=.004),paint(sole,.4),.0055,.05)
    def legs(s,c,r=(.090,.070,.064,.052),hem=-.335):
        a,b,d,e=r; m=paint(c) if isinstance(c,str) else c; s.put('thigh',folds(cone((0,0,0),(0,0,-.375),a,b),[((-.03,.03,-.31),(.25,.2,1)),((.03,.03,-.34),(-.2,.3,1))]),m); s.put('shin',folds(S.intersect(cone((0,0,0),(0,0,-.345),d,e),half((0,0,hem),(0,0,-1)),k=.006),[((0,.04,-.045),(.1,-.3,1)),((.01,-.05,-.29),(.2,.15,1))]),m); s.rt=(a,b)
    # ----- moving -----
    def frame(s,c,q,d,n):
        """hand c to a point (space of the root): fingers along d, palm toward n"""
        o=s.f.p['hand'+c]; z=-(s.I3@Vector(d)).normalized(); y=s.I3@Vector(n); y=(y-z*y.dot(z)).normalized(); x=y.cross(z); o.location=q; o.rotation_mode='QUATERNION'; o.rotation_quaternion=Matrix((x,y,z)).transposed().to_quaternion(); return o
    def arm(s,c,q,d,n,pole=None):
        """the wrist to q, fingers along d, palm toward n, all in the space of the root; the elbow goes toward pole (space of the chest)"""
        f=s.f; g=1 if c=='L' else -1; pole=Vector(pole or (g*.7,.3,-.7)); Q=s.I@Vector(q); e,w=two(f.sh[c],Q,*f.A,pole); span(f.p['up'+c],f.sh[c],e,-pole); span(f.p['fore'+c],e,w,-pole); s.frame(c,w,d,n); return w
    def hold(s,c,C,axis,d,grip,pole=None):
        """closes hand c round a bar: C a point of the bar, axis: where the thumb points, d: where the back of the fingers points first"""
        X=Vector(axis).normalized()*(-1 if c=='L' else 1); z=-Vector(d); z=(z-X*z.dot(X)).normalized(); y=z.cross(X); k=s.f.p['hand'+c].scale.x; M=Matrix((X,y,z)).transposed(); return s.arm(c,Vector(C)-M@Vector((0,(grip+.0105),-.080))*k,-z,y,pole)
    def knee(s,c,inn=None,at=None,turn=-14.):
        """a hand laid on its own thigh. inn: shifted inward, at: how far down the thigh (0 hip .. .38 knee)"""
        g=1 if c=='L' else -1; i,a=s.q['rest']; inn=i if inn is None else inn; a=at or a; T=s.f.p['thigh'+c].matrix_basis; r=np.interp(a,[0,.375],s.rt)+.0135*s.f.p['hand'+c].scale.x+.002; w=math.radians(turn)*g; R=T.to_3x3(); return s.arm(c,T@Vector((-g*inn,-r-.006,-a)),R@Vector((math.sin(w),-.10,-math.cos(w))),R@Vector((0,1,0)))
    def act(s,t=0.,sway=0.,look=(0.,0.),tilt=0.,nod=0.,lean=(0.,0.),cup=0.,blink=None,brow=None,calm=1.,**k):
        """sway -1..1: goes along with the oar, forward and back; look: head (round: + = to its own left, up: +) in degrees; tilt: head to the side; nod 0..1; lean: trunk (forward, to its left) in degrees; cup 0: hands rest, 1: right hand at the mouth"""
        f,q=s.f,s.q; h=s.h=(SEAT+.09)/s.k-f.hipz if s.sitting else q.get('stand',-.012); b=calm*math.sin(2*math.pi*(t/q['breath']+q['ph'])); b2=calm*math.sin(2*math.pi*(t/q['breath']*.37+q['ph']*3)); L,U=look; hx,hz=q.get('side',(0,0,0))[:2]
        f.trunk((hx,q['y'],h),hips=(q['hips']+lean[0]*.4+5*sway,hz+lean[1]*.4,.06*L),chest=(q['chest']+lean[0]*.6+8*sway-.35*b,-hz*1.2+lean[1]*.6,.16*L),neck=(q['neck']-.3*U+.2*b,tilt*.4-.10*lean[1],.28*L+.4*b2),head=(q['head']-.7*U+12*nod-6*sway,tilt*.6-.12*lean[1]+.4*b2,.50*L)); s.feet(sway)
        H=f.hips.matrix_basis; s.C=H@f.chest.matrix_basis; s.I=s.C.inverted(); s.I3=s.I.to_3x3(); s.N=s.C@f.neck.matrix_basis; s.K=s.N@f.head.matrix_basis; s.hands(dict(t=t,sway=sway,look=look,lean=lean,cup=cup,**k)); s.mimic(t,blink,brow if brow is not None else q.get('brow',0.)); return s
    def feet(s,sway):
        f,q=s.f,s.q
        for c,g in (('L',1),('R',-1)): x,y=q['feet'] if c=='L' or 'feetR' not in q else q['feetR']; f.leg(c,(g*x,y,.075+q['heel']*.09),pole=(g*q['knee'][0],q['knee'][1],q['knee'][2]),toe=q['toe']); f.p['foot'+c].rotation_euler.x=math.radians(40*q['heel'])
    def hands(s,a): s.knee('L'); s.knee('R')
    def mimic(s,t,blink,brow):
        if blink is None: q=rng(s.kind,'blink'); T=4.6; i=math.floor(t/T); u=t-i*T-(.6+3.2*rng(s.kind,'bl',i).random()); blink=max(0.,1-abs(u/.085-1)) if 0<u<.17 else 0.
        for e in s.lids: e.scale=(1+.10*blink,1,1-.86*blink); e.location.z=e.location.z
        for b,g,o in s.brows: b.location=o+Vector((0,-.001*max(0,brow),.0095*max(0,brow)-.0015*max(0,-brow))); b.rotation_euler=(0,math.radians(g*(13*max(0,-brow)+3*max(0,brow))),0)
    # ================= the twelve =================
    def _plain(s):
        """not carved yet"""
        f=s.f; c=paint(tuple(rng(s.kind).uniform(.05,.4,3))); s.put('chest',S.blend(S.ellipsoid((.200,.142,.235),(0,.004,.27)),S.ellipsoid((.175,.140,.17),(0,.0,.10)),S.capsule((-.150,.004,.425),(.150,.004,.425),.070),k=.09),c); s.put('hips',S.ellipsoid((.175,.145,.13),(0,.01,0)),c); s.face(skin()); s.put('up',cone((0,0,0),(0,0,-.262),.070,.058),c); s.put('fore',cone((0,0,0),(0,0,-.235),.057,.042),c); s.fist(skin()); s.legs(c); s.shoes('#8a6a4a')
    def suit(s,B,jacket,shirt,tie,V,lapel,lift=.013):
        """jacket with lapels, shirt and tie over the trunk B"""
        fr=half((0,-.02,0),(0,1,0)); s.put('chest',S.subtract(S.Offset(B,lift),S.intersect(prism(V),fr),k=.004),jacket,.0065,.060); s.put('chest',panel(B,[(x*1.25,z-.012) for x,z in V],.0),shirt,.006,.05); s.put('chest',panel(B,lapel,lift+.010,both=True),jacket,.0050,.045)
        K=cone((0,.006,.42),(0,.0,.525),.086,.055); s.K0=K
    def _client(s):
        """fifty, polite, grey suit, the paper cup"""
        f=s.f; suit,shirt,tie,hair,grey,sk=paint('#73869c'),paint('#e6e1d4',.35),paint('#a84a3a'),paint('#4a3d35',.30,rough=.5),paint('#a19b92',.3),skin(blush=.32,nose=.12)
        B=S.blend(S.ellipsoid((.186,.130,.22),(0,.008,.27)),S.ellipsoid((.172,.142,.17),(0,-.004,.09)),two_sided(cone((.045,.012,.425),(.162,.008,.402),.064,.060)),k=.08)
        s.suit(B,suit,shirt,tie,[(-.052,.57),(.052,.57),(.045,.44),(.003,.188),(-.045,.44)],[(.043,.452),(.064,.480),(.099,.410),(.083,.394),(.120,.372),(.074,.268),(.004,.172),(.001,.185),(.036,.40)])
        s.put('chest',S.subtract(S.subtract(cone((0,.018,.42),(0,.012,.505),.102,.072),cone((0,.014,.42),(0,.004,.60),.086,.050),k=.004),S.intersect(prism([(-.16,.60),(.16,.60),(.030,.41),(-.030,.41)]),half((0,.0,0),(0,1,0))),k=.006),suit,.005,.045)      # collar of the jacket
        K=cone((0,.004,.42),(0,.0,.520),.084,.054); s.put('chest',S.intersect(S.subtract(K,cone((0,.004,.44),(0,-.002,.60),.062,.047),k=.002),half((0,0,.508),(0,.35,1)),k=.003),shirt,.0045,.04); s.put('chest',panel(K,[(.005,.462),(.024,.503),(.060,.505),(.056,.452),(.028,.424)],.007,both=True),shirt,.0040,.03)
        s.put('chest',panel(B,[(-.011,.442),(.011,.442),(.032,.250),(.004,.165),(-.004,.165),(-.032,.250)],.010),tie,.0045,.045); s.put('chest',panel(K,[(-.017,.472),(.017,.472),(.011,.432),(-.011,.432)],.016,k=.008),tie,.0038,.03)
        J=S.Offset(B,.013); dk=paint('#4d5b6c',.3); s.buttons('chest',J,[(.006,.140),(.008,.055)],.0105,.004,dk); s.line('chest',J,[(.006,.168),(.012,.10),(.018,.03),(.034,-.03)],.0022,dk); s.line('chest',J,[(.076,.302),(.102,.308),(.130,.312)],.0052,suit,lift=.001); s.put('chest',panel(J,[(.084,.306),(.094,.334),(.106,.318),(.118,.338),(.124,.311)],.006),shirt,.0036,.02)
        for g in (1,-1): s.put('chest',panel(J,sorted([(g*.082,.052),(g*.082,.022),(g*.148,.028),(g*.148,.058)],key=lambda p:0) if g>0 else [(g*.148,.058),(g*.148,.028),(g*.082,.022),(g*.082,.052)],.006),suit,.0045,.04)
        s.put('hips',S.blend(S.ellipsoid((.185,.155,.115),(0,.0,.015)),S.ellipsoid((.165,.13,.07),(0,-.05,.0)),k=.05),suit); s.put('up',folds(cone((0,.0,-.004),(0,0,-.262),.071,.058),[((.0,.05,-.19),(.2,.4,1)),((.02,.05,-.225),(-.2,.5,1)),((-.045,0,-.06),(1,0,.5))]),suit); s.put('fore',folds(S.intersect(cone((0,0,0),(0,0,-.225),.058,.047),half((0,0,-.205),(0,0,-1)),k=.004),[((0,-.045,-.03),(.1,.5,1)),((.02,-.04,-.07),(-.2,.3,1))]),suit); s.put('fore',S.intersect(cone((0,0,-.15),(0,0,-.26),.041,.040),half((0,0,-.220),(0,0,-1)),k=.003),shirt,.0055,.04)
        K=s.face(sk,1.13,nose=(.0088,.0152,.040,.021),ear=(.012,.023,.033,18),brow=('#5b4c40',.016,.057,.147,.0068,.0046),mouth=(.047,.021,.002))
        H=S.blend(S.ellipsoid((.0965,.108,.115),(0,-.002,.117)),S.ellipsoid((.070,.060,.034),(-.018,-.040,.200)),k=.03); y=[-.13,-.080,-.060,-.046,-.034,-.018,.03,.075,.12]; z=[.176,.170,.150,.118,.082,.126,.108,.055,.030]; R=Fn(lambda p:(np.interp(p[:,1],y,z)-p[:,2]+.05*np.maximum(0,-p[:,0])*(p[:,1]<-.06))*.75)
        top=strands(S.intersect(H,S.intersect(R,Fn(lambda p:(.150-.25*np.abs(p[:,1]+.01)*(p[:,1]>0)-p[:,2])*.9)),k=.006),(.046,.030,.20),(.25,.15,1),40,.0042,1,twist=-9.); part('client_hair',top,hair,.0034,.05,.5,f.head)
        side=strands(S.intersect(S.Offset(H,-.0030),S.intersect(R,Fn(lambda p:(p[:,2]-.158)*.9)),k=.005),(0,.03,.24),(0,0,1),46,.0036,2); part('client_hairside',side,grey,.0034,.05,.4,f.head)
        s.fist(sk,'L'); s.fist(sk,'R',grip=.0375,thumb='grip'); s.legs('#66788d'); s.shoes('#6e4a33','#4a3a30')
        c=s.cup=joint(f.root,name='cup'); w=paint('#eeeadf',.2,tone=.10,rough=.5); lathe('cup',[(.0005,.0),(.0285,.0),(.0292,.003),(.0400,.094),(.0428,.0955),(.0432,.0985),(.0418,.101),(.0392,.0985),(.0365,.080),(.0005,.079)],w,c,40); lathe('coffee',[(.0005,.0835),(.0372,.0835)],flat('#2a1a10',.08,.6),c,32)
        a=np.linspace(0,2*np.pi,193)[:-1]; rr=lambda z,d:np.stack([(.0292+.1187*(z-.003)+d+.0007*np.abs(np.sin(a*30)))*np.cos(a),(.0292+.1187*(z-.003)+d+.0007*np.abs(np.sin(a*30)))*np.sin(a),np.full(192,z)],1); V=np.concatenate([rr(z,d) for z,d in ((.022,.0),(.022,.0022),(.066,.0022),(.066,.0))]); I=np.arange(3)[:,None]*192; Kk=np.arange(192)[None]; mesh('sleeve',V,np.stack([I+Kk,I+(Kk+1)%192,I+192+(Kk+1)%192,I+192+Kk],-1).reshape(-1,4),paint('#b88d5e',.2),c)
        s.q.update(brow=.15,feet=(.125,-.43)); s.hands=s.h_client
    def h_client(s,a):
        s.knee('L'); u=a['cup']; u=u*u*(3-2*u); T=s.f.p['thighR'].matrix_basis; q0=T@Vector((.012,-s.rt[1]-.012,-.300)); q1=s.K@Vector((.004,-.1475,-.030)); up0=Vector((.03,.10,1)); up1=(s.K.to_3x3()@Vector((.02,.36,1))); q=q0.lerp(q1,u)+Vector((-.02,-.085,.02))*math.sin(math.pi*u); up=up0.lerp(up1.normalized(),u).normalized()      # the bottom of the cup and its axis
        y=Vector((0,1,0)); y=(y-up*y.dot(up)).normalized(); s.cup.location=q; s.cup.rotation_mode='QUATERNION'; s.cup.rotation_quaternion=Matrix((y.cross(up),y,up)).transposed().to_quaternion(); d=Vector((.30,-1.,.0)).lerp(Vector((.45,-.85,.30)),u); s.hold('R',q+up*.047,up,d,.0365,pole=Vector((-.75,.25,-.6)).lerp(Vector((-.62,.12,-.8)),u))
    def _director(s):
        """thirty, small, a parka that is too big, scarf up to the nose, round glasses, laptop on her knees"""
        f=s.f; park,lin_,scarf,hair,sk=paint('#55755a'),paint('#d9c8a4',.25,rough=.85),paint('#c5603f',.45),paint('#3d312b',.18,rough=.42,spec=.5),skin('#c3966f',blush=.45,nose=.55); s.hs=1.04; cream=paint('#d9cba8',.3)
        B=S.blend(S.ellipsoid((.196,.158,.225),(0,.014,.255)),S.ellipsoid((.214,.182,.19),(0,.004,.06)),two_sided(cone((.05,.014,.42),(.152,.012,.392),.072,.068)),k=.09); lo,hi=B.bounds(); C=Fn(lambda p:B.distance(p)+.012*np.exp(-((p[:,2]-.150+.012*np.cos(p[:,0]*22))/.010)**2),lo,hi)      # drawstring at the waist
        s.put('chest',C,park,.0070,.062); s.put('chest',panel(C,[(-.024,.455),(.024,.455),(.024,-.10),(-.024,-.10)],.011),park,.0055,.05); s.buttons('chest',S.Offset(C,.011),[(0,.335),(0,.245),(0,.100),(0,.015)],.0095,.0042,cream)
        s.put('chest',panel(C,[(.066,.105),(.172,.105),(.168,-.03),(.070,-.03)],.007,both=True),park,.0055,.05); s.put('chest',panel(C,[(.062,.128),(.176,.128),(.172,.078),(.118,.066),(.066,.078)],.014,both=True),park,.0050,.045); s.buttons('chest',S.Offset(C,.014),[(.119,.084),(-.119,.084)],.0075,.004,cream)
        s.put('hips',S.blend(S.ellipsoid((.218,.186,.12),(0,.004,.02)),S.ellipsoid((.200,.165,.070),(0,-.085,.030)),k=.06),park,.0075,.062); s.put('up',folds(cone((0,.0,-.004),(0,0,-.262),.082,.074),[((0,.06,-.18),(.2,.4,1)),((.02,.06,-.225),(-.2,.5,1)),((-.05,0,-.05),(1,0,.6))],.009),park); s.put('fore',folds(S.intersect(cone((0,0,0),(0,0,-.215),.074,.064),half((0,0,-.200),(0,0,-1)),k=.008),[((0,-.06,-.04),(.1,.5,1)),((.02,-.05,-.10),(-.2,.3,1)),((-.02,-.05,-.155),(.2,.2,1))],.008),park); s.put('fore',groove(S.intersect(cone((0,0,-.17),(0,0,-.25),.045,.043),half((0,0,-.224),(0,0,-1)),k=.004),lambda p:np.arctan2(p[:,1],p[:,0])*16/np.pi,.003),lin_,.0045,None)
        # hood: a deep shell that turns on a joint, fur round the rim
        h=s.hood=joint(f.chest,(0,.0,.50),name='hood'); O=S.blend(S.ellipsoid((.182,.170,.205),(0,.045,.145)),S.ellipsoid((.166,.135,.060),(0,.020,-.030)),k=.06); I=S.ellipsoid((.152,.142,.182),(0,.022,.160)); p0=np.array((0,-.112,-.012)); n=np.array((0,-.74,.67)); n/=np.linalg.norm(n)
        part('director_hood',S.intersect(S.subtract(O,I,k=.01),half(p0,n),k=.008),park,.0070,.062,.96,h); M=S.ellipsoid((.170,.158,.196),(0,.034,.150)); e1=np.array((1.,0,0)); e2=np.cross(n,e1); a=np.linspace(0,2*np.pi,49)[:-1]; c0=p0+e2*(-.155 if e2[2]<0 else .155); D=np.cos(a)[:,None]*e1+np.sin(a)[:,None]*e2; P,_=M.raycast(np.tile(c0,(48,1)),D,1.); P+=n*.004; F=S.spline_tube(np.vstack([P,P[:2]]),.0235,48); q=rng('fur'); W=q.normal(size=(5,3))*95
        part('director_fur',Fn(lambda p:F.distance(p)+.0055*sum(np.abs(np.sin(p@w+i)) for i,w in enumerate(W))/2.2-.004,*F.bounds()),lin_,.0046,None,parent=h)
        # scarf
        u=lambda p:(p[:,2]+.010*np.sin(np.arctan2(p[:,1],p[:,0])*2.+.6)+.10*p[:,0])/.0125; R1=S.torus(.092,.040).scaled((1.06,1.0,1.05)).rotated((7,-5,0)).at((0,.004,.462)); s.put('chest',groove(R1,u,.0045),scarf,.0048,.045,.6); R2=S.torus(.078,.0315).scaled((1.03,1.10,1.12)).rotated((-3,4,0)).at((0,-.018,.040)); part('director_scarf',groove(R2,u,.0045),scarf,.0036,.04,.6,f.head)
        E=S.blend(S.Offset(C,.0),S.ellipsoid((.10,.13,.10),(0,.0,.41)),k=.05); s.put('chest',S.blend(panel(E,[(.030,.460),(.092,.440),(.100,.225),(.040,.215)],.020,k=.012),S.ellipsoid((.034,.030,.030),(.062,-.118,.432)),k=.012),scarf,.0050,.045); s.put('chest',S.subtract(panel(E,[(.041,.219),(.099,.229),(.101,.185),(.043,.175)],.017,k=.004),Fn(lambda p:.0042-np.abs((p[:,0]*1.0+.002)%.0145-.00725)),k=.002),cream,.0030,None)
        K=s.face(sk,1.17,skull=(.086,.098,.108),jaw=(.064,.058,.056),jz=.046,cheek=1.,nose=(.0072,.0118,.030,.0165),ear=None,eye=(.0345,.112,.0108,.0135),brow=('#43362f',.020,.053,.146,.0046,.0034),mouth=None,neck=.040)
        # bob: strands from the crown, straight edge at the jaw, fringe over the brows
        H=S.blend(S.ellipsoid((.106,.113,.116),(0,.003,.120)),S.ellipsoid((.110,.100,.070),(0,.014,.062)),k=.05); face=prism([(-.071,-.10),(.071,-.10),(.074,.07),(.068,.126),(.045,.149),(-.045,.149),(-.068,.126),(-.074,.07)]); w=S.intersect(face,half((0,-.040,0),(0,1,0)),k=.012); H=S.subtract(S.intersect(H,half((0,0,.018),(0,.10,-1)),k=.004),w,k=.007); H=S.subtract(H,S.ellipsoid((.086,.098,.100),(0,-.004,.072)),k=.004); part('director_hair',strands(H,(.012,.030,.20),(.05,.10,1),46,.0044,3,twist=2.),hair,.0034,.06,.4,f.head)
        s.glasses(K,'#33261f',.0305,.0375,.114,.0036)
        s.legs('#7c90a4'); s.shoes('#b98a50',high=.05); s.laptop(sk); s.q.update(y=.04,feet=(.085,-.315),heel=.75,toe=2.,knee=(.02,-.3,1.),chest=7.,head=-10.,neck=3.); s.hands=s.h_director
    def glasses(s,K,c,r,x,z,wire,square=0.,lens=.07,wrap=9.,out=.0185):
        """glasses with bulging lenses that mirror the screen"""
        f=s.f; m=paint(c,.25,rough=.35,spec=.6) if isinstance(c,str) else c; y=on(K,x,z)[0][0,1]-out; a=np.linspace(0,2*np.pi,41)[:-1]; G=joint(f.head,(0,0,0),name='glasses')
        for g in (1,-1):
            j=joint(G,(g*x,y,z),(0,0,g*wrap),name='rim'); co,si=np.cos(a),np.sin(a); e=2./(2+square*5); X=np.sign(co)*np.abs(co)**e; Z=np.sign(si)*np.abs(si)**e*(1-.22*square); mesh('rim',*tube(None,np.stack([r*X,0*a,r*Z],1),wire,seg=8,closed=True),m,j); n=9; t=np.linspace(0,1,n); Rs=r*1.75; V=np.array([(r*q*X[i],-(math.sqrt(Rs*Rs-(r*q)**2)-math.sqrt(Rs*Rs-r*r)),r*q*Z[i]) for q in t for i in range(40)]); I=np.arange(n-1)[:,None]*40; k=np.arange(40)[None]; mesh('lens',V,np.stack([I+k,I+40+k,I+40+(k+1)%40,I+(k+1)%40],-1).reshape(-1,4),shine('#f4f8f6',lens,.015,True),j)
            mesh('temple',*tube(None,bez([(g*(x+r*.98),y+.004,z+.010),(g*(s.skull.radii[0]+.004),y+.045,z+.008),(g*(s.skull.radii[0]+.005),.004,z+.004),(g*(s.skull.radii[0]-.004),.030,z-.018)],16),wire*.8,seg=6),m,G)
        p=(x-r*.95); mesh('bridge',*tube(None,bez([(-p,y-.001,z+.006),(0,y-.004,z+.012),(p,y-.001,z+.006)],10),wire*.9,seg=6),m,G); return G
    def laptop(s,sk):
        """thin and dark, no name on it; its light falls on her. The orange key changes the world"""
        L=s.lap=joint(s.f.root,name='laptop'); b=paint('#4a4d52',.35,rough=.45,spec=.5); W,D_=.160,.108; part('base',S.rounded_box((W,D_,.0070),.0055),b,.0045,None,parent=L); K=[]; r=S.rounded_box((.0078,.0076,.0030),.0022); q=meshing.mesh_sdf(r,cell=.0018); n=len(q.vertices)
        for j in range(5):
            for i in range(14):
                x=-(i-6.5)*.0208
                if (j,i) in ((3,12),(3,13),(4,4),(4,5),(4,6),(4,7),(4,8)): continue
                K.append((q.vertices+(x,-.066+j*.0208,.0082),(np.zeros((0,4),int),q.tris)))
        mesh('keys',*join(K),paint('#cfc8b8',.2),L); bar=S.rounded_box((.050,.0076,.0030),.0022,(0,.0172,.0082)); part('space',bar,paint('#cfc8b8',.2),.0022,None,parent=L); s.key=joint(L,(-.1248-.0010,-.0036,.0082),name='key'); part('key',S.rounded_box((.0182,.0078,.0034),.0024),paint('#d8743c',.4),.0020,None,parent=s.key); part('pad',S.rounded_box((.045,.026,.0040),.0022,(0,.064,.0040)),paint('#5d6066',.2),.0022,None,parent=L)
        l=joint(L,(0,-D_+.004,.004),(-20,0,0),name='lid'); part('lid',S.rounded_box((W,.0045,.100),.0040,(0,0,.102)),b,.0045,None,parent=l); g=joint(l,(0,.0052,.102)); F=lambda x0,x1,z0,z1,e,m:mesh('sc',[(x0,e,z0),(x0,e,z1),(x1,e,z1),(x1,e,z0)],[(0,1,2,3)],m,g,smooth=False); F(-W+.008,W-.008,-.090,.090,.0,glow('#2c3a48',.9)); c=glow('#cfe0ea',1.6); o=glow('#e59a55',1.8)      # a little node canvas
        for x,z,w,h,m in ((.105,.040,.030,.020,c),(.105,-.034,.030,.020,c),(.020,.004,.034,.024,c),(-.082,.004,.046,.036,o)): F(x-w,x+w,z-h,z+h,.0006,m)
        for a,b_ in (((.075,.040),(.054,.010)),((.075,-.034),(.054,-.002)),((-.014,.004),(-.036,.004))): mesh('wire',*tube(None,[(a[0],.0008,a[1]),(b_[0],.0008,b_[1])],.0011,seg=5),c,g)
        s.fist(sk,'L',curl=(24,26,18),thumb='tuck'); s.fist(sk,'R',curl=(34,38,26),thumb='tuck',skip=(0,)); j=s.finger=joint(s.f.p['handR'],(.0285,0,-.086),name='finger'); P=[]; p=np.zeros(3); a=0.; r=.0105
        for q_,g_ in zip((.027,.020,.017),(10,26,16)): a+=math.radians(g_); e=p+q_*np.array((0,math.sin(a),-math.cos(a))); P.append(cone(p,e,r,r*.93)); p=e; r*=.93
        part('forefinger',S.blend(*P,k=.004),sk,.0030,.018,.9,j); s.tipf=Vector(p)
    def h_director(s,a):
        p=a.get('press',0.); p=p*p*(3-2*p); TL,TR=[s.f.p['thigh'+c].matrix_basis for c in 'LR']; z=max((T@Vector((0,-np.interp(d,[0,.375],s.rt)-.004,-d))).z for T in (TL,TR) for d in (.16,.33)); s.lap.location=(0,-.262,z+.010); s.lap.rotation_euler=(math.radians(-3),0,0); M=s.lap.matrix_basis; s.key.location.z=.0082-.0026*max(0,(p-.55)/.45)
        s.arm('L',M@Vector((.092,.090,.052)),Vector((-.22,-1,-.36)),(0,-.3,-1),pole=(.75,.25,-.6)); s.arm('R',M@Vector((-.118,.098,.054)),Vector((-.02,-1,-.30)),(0,-.3,-1),pole=(-.75,.25,-.6)); s.finger.rotation_euler.x=math.radians(-13+24*p); s.hood.rotation_euler.x=math.radians(37*a.get('hood',0.))
# ================= test sheet =================
def stage(scale=.5,half_=3,W=1920,H=1080,screen='#9fb8d6',power=1.,room=.02):
    """a dark room lit by the screen: a lamp as big as the screen at (0,-4.6,1.85), and a bright picture there that only mirrors see"""
    scene(W,H,half_,scale=scale); world('#26313f',room); c=Cam(); l=lamp('AREA',(0,-4.6,1.85),(0,0,1.45),620*power,screen,4.4,sizey=2.475); l.visible_glossy=False; N=Net('pic'); t=N.coord((1,1,1),'UV'); y=N.node('SeparateXYZ',{0:t},out=1); g=N.mixc(N.step(y,.30,.62),lin('#5c6f86'),lin('#e4eef8')); N.t.links.new(N.node('Emission',{0:g,1:8.*power}),N.out.inputs[0]); q=mesh('screen',[(-2.2,-4.65,.61),(2.2,-4.65,.61),(2.2,-4.65,3.09),(-2.2,-4.65,3.09)],[(0,1,2,3)],N.m,uv=[(0,0),(1,0),(1,1),(0,1)],smooth=False); q.visible_camera=q.visible_diffuse=q.visible_shadow=False; return c
def stool(x,y=0.): m=flat('#2d2a28',.6); part('stool',S.rounded_box((.21,.20,.016),.012,(0,0,.434)),m,.012,None,loc=(x,y,0)); part('back',S.rounded_box((.20,.012,.10),.010,(0,.225,.76)),m,.012,None,loc=(x,y,0))
