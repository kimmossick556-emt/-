"""gap.py - the heart of the film: a dark children's room, the door ajar, and in the bright strip the huge shadows of two parents who quarrel. Below them, on the floor, the bear.
    G=gap()                     builds room, lamps, bear, sock. The bear sits at (0,0,0) in the strip and faces the camera (-Y); door leaf and post stand at y=-.75; the wall with the shadows at y=1.90
    G.quarrel(t)                t in seconds of the shot `gap`: 0 .. 1.5 they quarrel, 1.58 the sock flies out of their hands and both freeze, 2.33 it lands on the bear's head, only then their arms and heads sink
    G.again(t)                  the same quarrel, but her hands are empty and the sock is already on the bear's head
    G.apart()                   the second state: back to back, far apart, motionless; the bear between them with the sock on his head
    G.camera(cam)               the picture: low, from the place where the child hides
    G.beside(cam)               the second, close camera next to the gap for shot `press`: the child's head stands at G.CHILD, one warm rim from the gap, the rest bluish dark
The shadows are real: jointed cut-outs, invisible for the camera, stand between a lamp and the wall. They are drawn in the coordinates of the wall and projected back to the lamp, so a pose looks exactly as it is written."""
from felt import *; import shapely, shapely.affinity as af
from shapely.geometry import Polygon,LineString,Point
WALL=1.90; LAMP=Vector((-.78,-.16,.62)); GAPW=.236      # half width of the opening at the door
CHILD=(.52,-1.02,.60)                                   # middle of the child's head in shot `press`
def _cap(a,b,r0,r1=None):
    """a limb: capsule from a to b with two radii"""
    r1=r0 if r1 is None else r1; return shapely.convex_hull(shapely.union(Point(a).buffer(r0,16),Point(b).buffer(r1,16)))
def _smooth(P,n=90): return Polygon(bez(np.array(P,float),n,closed=True)).buffer(0)
def _ring(g,n):
    """outline of a shape with exactly n points"""
    g=max(g.geoms,key=lambda a:a.area) if g.geom_type!='Polygon' else g; L=g.exterior; return np.array([L.interpolate(i/n,normalized=True).coords[0] for i in range(n)])
# ---- outlines, in heads (1 = height of the head), facing +x, origin = where the head sits on the neck
HE=[(-.28,.06),(-.44,.30),(-.49,.56),(-.42,.82),(-.27,.99),(-.20,.955),(-.09,1.05),(.02,1.0),(.13,1.055),(.20,.985),(.33,.985),(.375,.86),(.385,.72),(.415,.62),(.375,.545),(.445,.47),(.545,.392),(.455,.345),(.468,.302),(.425,.27),(.452,.235),(.41,.185),(.448,.115),(.37,.02),(.14,-.02),(-.06,-.06)]
SHE=[(-.20,.03),(-.33,.24),(-.405,.52),(-.34,.80),(-.14,.965),(.08,.965),(.25,.875),(.335,.74),(.352,.63),(.368,.565),(.330,.50),(.395,.445),(.488,.402),(.40,.345),(.418,.305),(.375,.272),(.402,.237),(.355,.19),(.388,.12),(.30,.03),(.10,.0),(-.05,-.04)]
def _head(who,jaw):
    """profile with a jaw that opens (0..1)"""
    P=np.array(HE if who=='he' else SHE); i0=19 if who=='he' else 15; m=P[i0].copy()
    if jaw>0:
        a=-.30*jaw; c,s=math.cos(a),math.sin(a); piv=np.array([-.05,.22]); low=np.arange(len(P))>i0; low[-1]=False; Q=(P-piv)@np.array([[c,s],[-s,c]])+piv; w=np.zeros(len(P)); w[i0+1:-1]=[1,1,1,1,.6,.0][:len(P)-2-i0]+[0]*max(0,len(P)-2-i0-6); P=P+(Q-P)*w[:,None]; P[i0]=m+[-.13*jaw,-.045*jaw]
    g=_smooth(P,220)
    if who=='she': g=g.union(Point(-.42,.17).buffer(.175,24)).union(Point(-.50,.23).buffer(.10,16))
    return g
def _hand(kind):
    """in heads; the wrist at the origin, the fingers toward +x"""
    palm=_cap((.10,0),(.26,0),.095,.115); F=dict(open=[(28,.25),(9,.30),(-9,.29),(-27,.23)],point=[(4,.36)],fist=[],down=[(6,.27),(-2,.30),(-10,.28),(-18,.22)])[kind]
    g=palm
    for a,l in F: b=math.radians(a); o=(.25,.075*math.sin(b)*3); g=g.union(_cap(o,(o[0]+l*math.cos(b),o[1]+l*math.sin(b)),.040,.032))
    g=g.union(_cap((.12,.05),(.27,.22) if kind in('open','point') else (.27,.11),.045,.036)); return g
def _sock2():
    """the sock in her hand: held at the cuff, the foot flaps. origin: the cuff, hanging toward -y"""
    return Polygon(bez(np.array([(-.13,.02),(.12,.03),(.13,-.30),(.17,-.52),(.36,-.62),(.44,-.72),(.36,-.83),(.10,-.84),(-.10,-.76),(-.15,-.50)]),90,closed=True)).buffer(0)
class Shade:
    """a jointed shadow. All lengths in metres on the wall. pose: dict x,z (feet), face (+1 looks to the right), hip lean spine neck head jaw armR=(shoulder,elbow,wrist,hand) armL=(...) legs=(a,b); angles in degrees, positive = forward/up"""
    def __init__(s,who,height,depth,material):
        s.who,s.H,s.y=who,height,depth; s.u=height/5.35; s.m={}; s.mat=material
    def put(s,name,g,n=80):
        """polygon in wall coordinates -> cut-out between lamp and wall"""
        P=_ring(g,n); q=(s.y-LAMP.y)/(WALL-LAMP.y); V=np.stack([LAMP.x+(P[:,0]-LAMP.x)*q,np.full(n,s.y),LAMP.z+(P[:,1]-LAMP.z)*q],1).astype(np.float32)
        if name not in s.m: o=mesh('shade_'+name,V,[tuple(range(n))],s.mat,smooth=False); o.visible_camera=False; o.visible_diffuse=o.visible_glossy=False; s.m[name]=o
        else: d=s.m[name].data; d.vertices.foreach_set('co',V.ravel()); d.update()
        s.m[name].hide_render=False
    def pose(s,x=0.,z=0.,face=1,lean=0.,spine=0.,neck=0.,head=0.,jaw=0.,armR=(0,10,0,'down'),armL=(0,10,0,'down'),legs=(4,-4),sock=None,up=0.,grab=None):
        """grab=(x,z,w): the fist of the right arm goes to the point (x,z) of the wall, w 0..1"""
        u=s.u; he=s.who=='he'; D={}
        def dirv(a): a=math.radians(a); return np.array([math.sin(a),math.cos(a)])      # 0 = up, positive = forward
        hip=np.array([0.,2.52*u+up*u]); 
        for k_,(a,off) in enumerate(((legs[0],.06),(legs[1],-.06))):
            h=hip+[off*u,0]; kn=h-dirv(-a*.9)*1.22*u*np.array([1,1]); ft=kn-dirv(-a*.25)*1.22*u; ft[1]=max(ft[1],.05*u); g=_cap(h,kn,.33*u if he else .30*u,.235*u if he else .20*u).union(_cap(kn,ft,.235*u if he else .20*u,.165*u if he else .13*u)).union(_cap(ft+[.03*u,-.02*u],ft+[.34*u,-.03*u],.105*u,.085*u)); D[f'leg{k_}']=g
        d1=dirv(lean); mid=hip+d1*.85*u; d2=dirv(lean+spine); neck0=mid+d2*.95*u; side=lambda d:np.array([d[1],-d[0]])
        s1,s2=side(d1),side(d2); w=(.40,.42,.46) if he else (.36,.31,.38); body=[hip+s1*w[0]*u-d1*.18*u,mid+s1*(w[1]+.02)*u,neck0-d2*.30*u+s2*w[2]*u,neck0+s2*.20*u,neck0-s2*.20*u,neck0-d2*.24*u-s2*(w[2]-.02)*u,mid-s1*(w[1]-.03)*u,hip-s1*w[0]*u-d1*.18*u]
        g=_smooth(body,120)
        if not he: g=g.union(_smooth([mid+s1*.33*u,hip+s1*.50*u-d1*.62*u,hip+s1*.10*u-d1*.70*u,hip-s1*.46*u-d1*.60*u,mid-s1*.31*u],90))      # the long cardigan
        D['body']=g; d3=dirv(lean+spine+neck); top=neck0+d3*.24*u; D['neck']=_cap(neck0-d2*.1*u,top+d3*.12*u,.17*u if he else .125*u); a=math.radians(-(lean+spine+neck+head)); D['head']=af.translate(af.rotate(af.scale(_head(s.who,round(jaw*4)/4),1.08*u,1.08*u,origin=(0,0)),math.degrees(a),origin=(0,0)),*(top+d3*.02*u))
        sh=neck0-d2*.24*u
        for nm,A,off in(('R',armR,.05),('L',armL,-.05)):
            S=sh+s2*off*u
            if nm=='R' and grab and grab[2]>0:
                d=np.array([(grab[0]-x)*face,grab[1]-z])-S; l=float(np.hypot(*d)); d=d*(1-.22*u/l); l=min(float(np.hypot(*d)),1.93*u); ad=math.degrees(math.atan2(d[0],d[1])); g0=ad+math.degrees(math.acos((1.02**2*u*u+l*l-.92**2*u*u)/(2*1.02*u*l))); e_=d/np.hypot(*d)*l-dirv(g0)*1.02*u; g1=math.degrees(math.atan2(e_[0],e_[1])); q=(180-g0+lean+spine,g0-g1,g1-ad); A=tuple(a_+(b_-a_)*grab[2] for a_,b_ in zip(A[:3],q))+(A[3],)
            a0=180-A[0]+lean+spine; el=S+dirv(a0)*1.02*u; a1=a0-A[1]; wr=el+dirv(a1)*.92*u; r=(.17,.13,.085) if he else (.15,.145,.13); up_=_cap(S,el,r[0]*u,r[1]*u); 
            if he: up_=up_.union(_cap(S,S+dirv(a0)*.62*u,.20*u,.20*u))      # the sleeve of his shirt
            D['up'+nm]=up_; D['fore'+nm]=_cap(el,wr,r[1]*u,r[2]*u); a2=a1-A[2]; D['hand'+nm]=af.translate(af.rotate(af.scale(_hand(A[3]),1.02*u,(1.02 if nm=='R' else -1.02)*u,origin=(0,0)),90-a2,origin=(0,0)),*wr)
            if nm=='R': s.fist=wr+dirv(a2)*.22*u
        for n_,g in D.items(): s.put(n_,af.translate(af.scale(g,face,1,origin=(0,0)),x,z))
        s.fist=np.array([x+face*s.fist[0],z+s.fist[1]]); return s
class Shine:
    """the sock on the wall: the one coloured thing in the quarrel. put(cuff, turn in degrees, stretch) in wall coordinates; None: gone"""
    U=.455
    def __init__(s,cut=None): s.o=None; s.cut=cut or _sock2()
    def put(s,at=None,rot=0.,long=1.,face=-1):
        if at is None: 
            if s.o: s.o.hide_render=True
            return
        P=_ring(af.translate(af.rotate(af.scale(s.cut,face*s.U/long**.5,s.U*long,origin=(0,0)),rot,origin=(0,0)),*at),90); V=np.stack([P[:,0],np.full(90,WALL-.004),P[:,1]],1).astype(np.float32)
        if s.o is None: s.o=mesh('shine',V,[tuple(range(90))],mat('wool','#e8a913',scale=9.,bump=.6,tone=.35),smooth=False); s.o.visible_shadow=False
        d=s.o.data; d.vertices.foreach_set('co',V.ravel()); d.update(); s.o.hide_render=False
NEAR=2.055      # the wall is this many times as far from the camera as the bear: as large as life there, this much larger here
def _print(Z):
    """outline of the real sock (its rough grid Z, lying flat), as the pattern for the flat one on the wall: cuff at the origin, hanging toward -y, toe +x"""
    A=Z[...,:2]; n,m=A.shape[:2]; g=shapely.union_all([Polygon([A[i,j],A[(i+1)%n,j],A[(i+1)%n,j+1],A[i,j+1]]).buffer(2e-4) for i in range(n) for j in range(m-1)]).buffer(.004).buffer(-.003); c=A[:,1].mean(0); return af.scale(af.translate(Polygon(g.exterior),-c[0],-c[1]),NEAR/Shine.U,NEAR/Shine.U,origin=(0,0))
def _wallpaper(w=3.4,h=3.3,cell=.0105):
    n,m=int(w/cell),int(h/cell); x=np.linspace(-w/2,w/2,n); z=np.linspace(0,h,m); X,Z=np.meshgrid(x,z,indexing='ij'); P=np.zeros_like(X); a,b=.150,.170
    for ox,oz in((0,0),(a/2,b/2)):      # small sprigs, staggered
        u=(X+ox+a/2)%a-a/2; v=(Z+oz+b/2)%b-b/2
        for cx,cz,rx,rz,t in((0,.022,.012,.017,0),(-.020,.004,.017,.008,.6),(.020,.004,.017,.008,-.6),(0,-.020,.0035,.026,0)): c,s=math.cos(t),math.sin(t); p,q=(u-cx)*c+(v-cz)*s,-(u-cx)*s+(v-cz)*c; P=np.maximum(P,np.clip(1.35-np.sqrt((p/rx)**2+(q/rz)**2),0,.5)*2)
    from court import grid
    return mesh('wall',np.stack([X,np.full_like(X,WALL),Z],-1).reshape(-1,3),grid(n,m),mat('cloth','#dcd5c8',scale=5.,bump=.12,tone=.10,color2='#b9afa3'),attrs=dict(paint=P.ravel()*.75))
class Gap: pass
SITS=dict(legL=(1,0,10),legR=(1,0,-8),armL=(2,-20,0),armR=(4,19,0),foreL=(-10,4,0),foreR=(-8,-4,0))      # how the bear sits on a floor: legs forward and a little apart, the soles toward us, the arms hang beside him
def _plank(name,a,b,material,e=.005,parent=None):
    """box with small bevels"""
    from scipy.spatial import ConvexHull
    P=[]; a,b=np.array(a,float),np.array(b,float)
    for i in range(8):
        s_=np.array([i&1,i>>1&1,i>>2&1]); c=a+(b-a)*s_; d=(1-2*s_)*e
        for k_ in range(3): q=c+d; q[k_]=c[k_]; P.append(q)
    P=np.array(P); H_=ConvexHull(P); F=[]
    for t,eq in zip(H_.simplices,H_.equations): u=np.cross(P[t[1]]-P[t[0]],P[t[2]]-P[t[0]]); F.append(tuple(int(i) for i in (t if u@eq[:3]>0 else t[::-1])))
    return mesh(name,P,F,material,parent,smooth=False)
def _boards(name,x0,x1,y0,y1,color,parent=None,w=.115,seed=0):
    q=rng('boards',seed); P=[]; x=x0
    while x<x1:
        y=y0-q.uniform(0,.7)
        while y<y1:
            l=q.uniform(.9,1.4); a,b=max(y,y0)+.0012,min(y+l,y1)-.0012
            if b>a: z=-q.uniform(0,.0012); e=.0016; V=np.array([(x+.0012,a,z-e),(x+w-.0012,a,z-e),(x+w-.0012,b,z-e),(x+.0012,b,z-e),(x+.0012+e,a+e,z),(x+w-.0012-e,a+e,z),(x+w-.0012-e,b-e,z),(x+.0012+e,b-e,z)]); P.append((V,[(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]))
            y+=l
        x+=w
    V,F=join(P); return mesh(name,V,F,mat('wood',color,scale=.8,bump=.10,tone=.55,mottle=.35),parent,smooth=False)
def gap(at=(0,0,0),fluffy=1.):
    """builds everything; at: place of the whole set (lamps and shadows need it at the origin, use it alone in its scene or hide it with G.show(False))"""
    from toys import bear; from props import sock; G=Gap(); G.o=set(bpy.data.objects); world('#0c1020',.10)
    _wallpaper(); mesh('skirting',[(-1.7,WALL-.022,0),(1.7,WALL-.022,0),(1.7,WALL-.022,.095),(1.7,WALL-.010,.108),(-1.7,WALL-.010,.108),(-1.7,WALL-.022,.095),(1.7,WALL,.108),(-1.7,WALL,.108)],[(0,1,2,5),(5,2,3,4),(4,3,6,7)],mat('wood','#e8e4dc',scale=.7,bump=.05,tone=.2),smooth=False)
    _boards('floor',-1.7,1.7,-.80,WALL,'#b9ab9c',seed=1); _boards('floor2',-1.4,1.4,-2.6,-.80,'#6e6761',seed=2); mesh('ground',[(-2,-3,-.02),(2,-3,-.02),(2,2,-.02),(-2,2,-.02)],[(0,1,2,3)],mat('wood','#2a2019'))
    dark=mat('wood','#575350',scale=.6,bump=.08,tone=.3); box=lambda n,x0,x1,y0,y1,z0,z1,m:_plank(n,(x0,y0,z0),(x1,y1,z1),m)
    G.leaf=box('leaf',-GAPW-.80,-GAPW,-.80,-.76,.006,2.35,dark); G.post=box('post',GAPW,GAPW+.085,-.83,-.70,0,2.5,dark); box('wall_dark',GAPW+.085,GAPW+1.2,-.80,-.74,0,2.6,mat('cloth','#39404f',scale=4.,bump=.1)); box('wall_dark2',-GAPW-1.8,-GAPW-.79,-.80,-.74,0,2.6,mat('cloth','#39404f',scale=4.,bump=.1)); mesh('sill',[(-GAPW,-.83,.001),(GAPW,-.83,.001),(GAPW,-.72,.001),(-GAPW,-.72,.001)],[(0,1,2,3)],dark)
    black=mat('cloth','#000000',bump=0.,sheen=0.,key='shade'); G.he=Shade('he',2.42,.62,black); G.she=Shade('she',2.26,.74,black); 
    G.lamp=lamp('SPOT',LAMP,(.10,WALL,1.15),205,'#e9eef2',.019,92,.55); G.key=lamp('SPOT',(-.66,-.60,.92),(0,.0,.30),58,'#eef2f6',.05,56,.5); G.floor=lamp('SPOT',(.22,1.45,2.35),(0,-1.0,0),190,'#e9eef2',.05,46,.4); G.night=lamp('AREA',(.5,-2.4,1.9),(0,-.8,.6),2.2,'#6f8ad8',1.2); [setattr(l,'visible_camera',False) for l in(G.lamp,G.key,G.floor,G.night)]
    G.B=B=bear(rot=(0,0,0),color='#a99684',light='#e0dbd1'); B.pose(armL=(0,-12,0),armR=(0,12,0)); G.hat=sock('hat',parent=B.j['head']); G.fly=sock('flat'); G.shine=Shine(_print(G.fly.Z)); G.on=None; q=G.fly.Z.reshape(-1,3); G.mid=Vector((q.min(0)+q.max(0))/2)
    c=bpy.data.collections.new('flying'); [c.objects.link(o) for o in G.fly.root.children_recursive]; G.own=lamp('AREA',(-.7,1.,2.),(0,1.9,1.5),9.5,'#fff3dc',.35); G.own.visible_camera=False; G.own.hide_render=True; G.own.light_linking.receiver_collection=G.own.light_linking.blocker_collection=c      # the flying sock has a lamp of its own that goes with it: it keeps the yellow it had on the wall
    c=bpy.data.collections.new('not_flying'); [c.objects.link(o) for o in G.fly.root.children_recursive]; [setattr(q.light_linking,'link_state','EXCLUDE') for q in c.collection_objects]; [setattr(l.light_linking,'receiver_collection',c) for l in(G.lamp,G.key,G.floor,G.night)]
    B.pose(**SITS); bpy.context.view_layer.update()
    def cap(on):
        if G.on!=on: G.hat.show(on); G.hat.tuck(B,on); G.on=on
    G.CHILD=CHILD
    from shoot import k,poses,on as step
    HEP=[(0.,dict(x=-.63,lean=5,spine=4,neck=8,head=0,jaw=.9,R0=40,R1=108,R2=10,L0=8,L1=40,L2=0)),(.17,dict(R0=44,R1=70,R2=-24,jaw=1.)),(.42,dict(lean=6,spine=4,neck=8,head=4,jaw=.5,R0=40,R1=122,R2=10)),(.67,dict(lean=-3,spine=-5,neck=0,head=-8,jaw=0,R0=14,R1=60,R2=0)),(1.0,dict(lean=-4,spine=-6,neck=-6,head=-12,jaw=0,R0=10,R1=46)),(1.25,dict(lean=1,spine=0,neck=8,head=2,jaw=1.,R0=48,R1=128,R2=0,L0=22,L1=124,L2=0)),(1.5,dict(lean=2,spine=1,jaw=.8,R0=34,R1=104,R2=-30,L0=16,L1=108,L2=-26)),(1.75,dict(lean=-5,spine=-5,neck=-4,head=2,jaw=0,R0=14,R1=96,L0=8,L1=92,R2=0,L2=0)),(2.33,dict(lean=0,spine=2,neck=12,head=14,R0=12,R1=30,L0=8,L1=26,L2=0)),(3.0,dict(neck=15,head=18,R0=6,R1=14,L0=3,L1=12))]
    SHP=[(0.,dict(x=.60,lean=-3,spine=-2,neck=0,head=-4,jaw=0,R0=32,R1=84,R2=0,L0=12,L1=36,L2=0,sock=8)),(.25,dict(lean=-5,spine=-4,neck=-4,head=-6,R0=36,R1=88,sock=-10)),(.42,dict(lean=4,spine=4,neck=8,head=0,jaw=1.,R0=44,R1=70,sock=-34)),(.58,dict(jaw=.4,R0=38,R1=86,sock=28)),(.75,dict(lean=6,spine=5,neck=10,head=3,jaw=1.,R0=46,R1=66,sock=-34,L0=34,L1=84)),(.92,dict(jaw=.3,R0=40,R1=84,sock=30)),(1.08,dict(jaw=1.,R0=48,R1=66,sock=-24)),(1.25,dict(lean=2,spine=0,neck=4,head=-4,jaw=0,R0=84,R1=76,R2=-10,sock=14,L0=16,L1=44)),(1.5,dict(lean=-3,spine=-4,neck=4,head=-6,jaw=.5,R0=124,R1=38,R2=-24,sock=-26,L0=10,L1=40)),(1.67,dict(lean=-5,spine=-5,R0=130,R1=40,sock=-36)),(1.75,dict(lean=4,spine=4,jaw=1.,R0=58,R1=42,sock=30)),(1.83,dict(lean=11,spine=10,neck=6,head=4,jaw=.8,R0=36,R1=8,R2=-10,sock=0)),(2.08,dict(lean=9,spine=8,neck=10,head=8,jaw=0,R0=22,R1=10)),(2.6,dict(lean=3,spine=4,neck=14,head=14,R0=8,R1=14,L0=8,L1=16)),(3.0,dict(neck=15,head=18,R0=4,R1=10,L0=4,L1=10))]
    def key(P,t):
        full=[dict(P[0][1])]
        for _,q in P[1:]: full.append({**full[-1],**q})
        return {n:k(t,*[(p[0],f[n]) for p,f in zip(P,full)],ease='io') for n in full[0]}
    def shades(a,b,face=(1,-1),kinds=('open','open','open'),grab=(None,None)):
        G.he.pose(x=a['x'],face=face[0],lean=a['lean'],spine=a['spine'],neck=a['neck'],head=a['head'],jaw=a['jaw'],armR=(a['R0'],a['R1'],a['R2'],kinds[0]),armL=(a['L0'],a['L1'],a['L2'],'down'),legs=(7,-7),grab=grab[0]); G.she.pose(x=b['x'],face=face[1],lean=b['lean'],spine=b['spine'],neck=b['neck'],head=b['head'],jaw=b['jaw'],armR=(b['R0'],b['R1'],b['R2'],kinds[1]),armL=(b['L0'],b['L1'],b['L2'],kinds[2]),legs=(6,-6),grab=grab[1])
    # the end of the quarrel: both have the sock, both pull, both let go. Nobody will ever know who has thrown it
    HEQ=[p for p in HEP if p[0]<.6]+[(.67,dict(lean=0,spine=-2,neck=0,head=-7,jaw=0,R0=14,R1=60,R2=0)),(1.0,dict(lean=0,spine=-3,neck=-3,head=-10,jaw=0,R0=10,R1=46))]+[(1.33,dict(lean=9,spine=6,neck=8,head=0,jaw=1.,R0=60,R1=70,R2=0,L0=8,L1=40,L2=0)),(1.42,dict(lean=1,spine=2,jaw=1.)),(1.5,dict(lean=-4,spine=-3,jaw=.9,L0=2,L1=30)),(2.33,dict(jaw=.9)),(2.5,dict(lean=-2,spine=-1,jaw=.25,neck=8,head=4,R0=8,R1=34,R2=0,L0=5,L1=20)),(2.58,dict(lean=0,spine=1,jaw=0,neck=11,head=12,R0=6,R1=10,L0=3,L1=8)),(2.67,dict(spine=2,neck=15,head=18))]
    SHQ=[p for p in SHP if p[0]<1.1]+[(1.33,dict(lean=-2,spine=-3,neck=2,head=-4,jaw=1.,R0=60,R1=70,R2=0,L0=16,L1=44)),(1.42,dict(lean=8,spine=6,jaw=1.)),(1.5,dict(lean=-4,spine=-4,jaw=.9,L0=6,L1=34)),(2.33,dict(jaw=.9)),(2.5,dict(lean=0,spine=0,jaw=.25,neck=8,head=4,R0=8,R1=34,R2=0,L0=6,L1=22)),(2.58,dict(lean=2,spine=3,jaw=0,neck=12,head=12,R0=6,R1=10,L0=3,L1=8)),(2.67,dict(lean=3,spine=4,neck=15,head=18))]
    HEQ[0]=(0.,{**HEQ[0][1],'x':-.61}); SHQ[0]=(0.,{**SHQ[0][1],'x':.55})      # her bun stays in the light
    def quarrel(t):
        t=round(t*12)/12; a,b=key(HEQ,t),key(SHQ,t); free=t>1.54; land=t>=2.33; w=k(t,(1.08,0.),(1.33,1.,'io'),(2.5,1.),(2.51,0.)); c=k(t,(1.33,.03),(1.42,-.09),(1.5,.04)); half=k(t,(1.17,.13),(1.33,.165),(1.5,.185),(1.51,.235),(2.33,.235),(2.42,.27),(2.5,.33)); z=k(t,(2.33,1.50),(2.42,1.22),(2.5,.95)); hand='down' if t>2.45 else 'open' if free else None
        shades(a,b,kinds=(hand or ('open' if .15<t<1.2 else 'fist' if .9<t else 'down'),hand or 'fist','down'),grab=((c-half,z,w),(c+half,z,w)))
        if free: G.shine.put(None)
        else: f=G.she.fist; G.shine.put(tuple(f),k(t,(1.08,24.),(1.33,-84.,'io'),(1.5,-84.)) if t>1.08 else -b['sock'],1.+.12*w)
        cap(land); G.fly.show(free and not land); G.own.hide_render=not free or land; [setattr(o,'visible_shadow',False) for o in [G.fly.root,*G.fly.root.children_recursive] if hasattr(o,'visible_shadow')]
        if free and not land:      # nobody has it any more. It starts as the flat one lay on the wall, rises a little, turns over once more and comes down cuff first. x, z: its middle as if on the wall; on its way it comes toward us without growing in the picture
            u=max(0.,(t-1.667)/.667); x,z=k(t,(1.58,.028),(2.33,.02,'lin')),k(t,(1.58,1.54),(1.667,1.57,'out'))-1.24*u*u; d=k(t,(1.58,1.),(1.667,.97),(2.33,1/NEAR,'lin')); e_=Vector((0,-1.80,.40)); G.fly.root.matrix_world=Matrix.Translation(e_+(Vector((x,WALL-.03,z))-e_)*d)@Matrix.Rotation(-math.radians(k(t,(1.58,-88.),(1.667,-96.),(2.33,-178.,'lin'))),4,'Y')@Matrix.Rotation(.38*math.sin(3.1*u),4,'Z')@Matrix(((-1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))@Matrix.Diagonal((NEAR*d,)*3+(1,))@Matrix.Translation(-G.mid)
            p=G.fly.root.matrix_world@G.mid; G.own.location=p+Vector((-.55,-.80,.62)); aim(G.own,p)
        nod=k(t,(0,-4.),(1.58,-4.),(1.83,-12.),(2.25,-12.),(2.42,20.,'out'),(2.67,6.,'over')); B.pose(head=(nod,0,k(t,(0,0.),(2.33,0.),(2.5,5.),(2.75,2.)))); bpy.context.view_layer.update(); return G
    def again(t):
        """they go on quarrelling with empty hands, the sock is already on the bear's head (t 0 .. 1.7)"""
        t=round(t*12)/12; a,b=key(HEP,t),key(SHP,t); shades(a,b,kinds=('open','open','down')); cap(True); G.shine.put(None); G.fly.show(False); B.pose(head=(7,0,2)); bpy.context.view_layer.update(); return G
    def apart():
        """back to back, far apart"""
        A=dict(x=-.35,lean=4,spine=8,neck=14,head=18,jaw=0,R0=10,R1=18,R2=0,L0=6,L1=12,L2=0); C=dict(x=.40,lean=3,spine=6,neck=12,head=16,jaw=0,R0=52,R1=108,R2=0,L0=44,L1=100,L2=0); shades(A,C,face=(-1,1),kinds=('down','down','down')); cap(True); G.shine.put(None); G.fly.show(False); B.pose(head=(7,0,2)); bpy.context.view_layer.update(); return G
    G.quarrel,G.apart,G.again=quarrel,apart,again
    def camera(cam,push=0.): cam.look((0,-1.80+.12*push,.40),(0,WALL,.512),35.5,4.5,(0,-.03,.2)); return cam
    def beside(cam,push=0.): x,y,z=CHILD; cam.look((x-.10,y-.95+.1*push,z+.02),(x-.080,y,z-.040),28,2.8,(x,y-.14,z)); return cam
    G.camera,G.beside=camera,beside; G.new=[o for o in bpy.data.objects if o not in G.o and o.parent is None]
    return G
