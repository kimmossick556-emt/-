"""living.py - the crime-scene photograph: living-room floor at night, hard flash on the camera, the bear with the sock on his head, chalk outline, marker 1. One single still picture; also the poster of the film.
    V=living()          builds floor, sofa, table leg, chalk, marker, bear (V.B) with sock (V.hat); the bear sits at (0,0,0), faces -Y and looks up into the lens
    V.camera(cam)       the photograph (tilted); the flash V.flash hangs next to the lens
    grade=V.GRADE       development: almost without colour except for the mustard sock"""
from felt import *; import shapely, shapely.affinity as af
from shapely.geometry import Point,Polygon
from gap import _boards,_plank,_cap
GRADE=dict(exposure=0.,bloom=.10,sat=.9,only=(43,8,.10))
def bear_outline(k_=1.):
    """a teddy bear lying on its back with arms and legs spread, seen from above (metres), head toward +y"""
    g=shapely.union_all([Point(0,.155).buffer(.098),Point(-.082,.232).buffer(.041),Point(.082,.232).buffer(.041),af.scale(Point(0,-.045).buffer(.100),1.,1.28),_cap((-.06,.035),(-.205,.105),.046,.040),_cap((.06,.035),(.215,.075),.046,.040),_cap((-.055,-.135),(-.115,-.300),.054,.050),_cap((.055,-.135),(.125,-.290),.054,.050)]); return af.scale(g.buffer(.012).buffer(-.004),k_,k_,origin=(0,0))
def chalk(g,parent=None,seed=3,width=.0085,n=26000,z=.0016,color='#f3f0e6'):
    """a line of chalk dust along the outline of a shape: denser and thinner by turns, drawn in several strokes"""
    q=rng('chalk',seed); L=g.exterior; u=np.sort(q.random(n)); P=np.array([L.interpolate(a,normalized=True).coords[0] for a in np.linspace(0,1,900)]); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-9; s=np.linspace(0,1,900); X=np.stack([np.interp(u,s,P[:,i]) for i in(0,1)],1); t=np.stack([np.interp(u,s,T[:,i]) for i in(0,1)],1); no=np.stack([-t[:,1],t[:,0]],1)
    w=width*(.62+.38*np.sin(u*41+1)*np.sin(u*17)); wob=.0035*np.sin(u*23)+.002*np.sin(u*61+2); off=np.clip(q.normal(0,.36,n),-1,1)*w+wob; keep=q.random(n)<.55+.45*np.sin(u*300+3*np.sin(u*40))**2; gap_=np.zeros(n,bool)
    for c in(.17,.46,.71): gap_|=np.abs(u-c)<.0045
    keep&=~gap_; C=X+no*off[:,None]; C=C[keep]; m=len(C); r=q.uniform(.0005,.0015,m); a0=q.uniform(0,6.28,m); V=np.zeros((m*4,3)); 
    for k_ in range(4): a=a0+k_*np.pi/2+q.normal(0,.25,m); V[k_::4]=np.stack([C[:,0]+r*np.cos(a),C[:,1]+r*np.sin(a)*.8,np.full(m,z)+q.uniform(0,.0006,m)],1)
    F=np.arange(m*4).reshape(-1,4); return mesh('chalk',V,F,mat('wool',color,scale=12.,bump=.0,tone=.2),parent,smooth=False)
def marker(parent=None,loc=(0,0,0),rot=(0,0,0),figure='1',h=.115,w=.082):
    """folded card with a sewn figure, like the numbers of the police"""
    j=joint(parent,loc,rot,'marker'); t=.0016; a=math.radians(17); card=mat('card','#efe9da',scale=6.,bump=.18)
    for s_ in(-1,1): p=joint(j,(0,0,h*math.cos(a)),(math.degrees(a)*s_,0,0),'side'); _plank('card',(-w/2,-t/2,-h),(w/2,t/2,0),card,.0007,p); 
    p=joint(j,(0,0,h*math.cos(a)),(-math.degrees(a),0,0),'front'); G=shapely.union_all([Polygon([(-.0075,-.030),(.0075,-.030),(.0075,.030),(-.0045,.030),(-.0200,.0165),(-.0140,.0085),(-.0075,.0135)]),Polygon([(-.0205,-.0335),(.0205,-.0335),(.0205,-.0235),(-.0205,-.0235)])]).buffer(.0012)
    P=np.array(G.exterior.coords[:-1]); n=len(P); y0,y1=-.0012,-.0034; V=np.vstack([np.stack([P[:,0],np.full(n,y1),P[:,1]-h*.52],1),np.stack([P[:,0],np.full(n,y0),P[:,1]-h*.52],1)]); o=mesh('figure',V,[tuple(range(n))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)],mat('wool','#1b1a1c',scale=14.,bump=.4),p,smooth=False); return j
class Living: pass
def living(sofa='#77806f'):
    from toys import bear; from props import sock; from court import strands,dashes; V=Living(); V.GRADE=GRADE; world('#0a0d14',.05)
    _boards('floor',-1.6,1.6,-1.4,2.2,'#c09a6c',seed=4,w=.105); mesh('ground',[(-3,-3,-.02),(3,-3,-.02),(3,3,-.02),(-3,3,-.02)],[(0,1,2,3)],mat('wood','#2a2019'))
    # sofa: base, two seat cushions, piping, wooden feet
    S=joint(None,(0.05,.36,0),(0,0,-3),'sofa'); cl=mat('cloth',sofa,scale=7.,bump=.45,tone=.30,mottle=.25); wob=lambda P:1
    solid('base',sdf.rounded_box((1.15,.40,.105),.035).at((0,.42,.205)),cl,.016,S)
    for x0,sd in((-.56,1),(.57,2)): o=solid('cushion',sdf.rounded_box((.545,.41,.085),.060).at((x0,.40,.385)),cl,.014,S); q=rng('sofa',sd); a=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',a); a=a.reshape(-1,3); a[:,2]+=.016*np.cos((a[:,0]-x0)*2.7)*np.clip((a[:,2]-.33)*12,0,1)-.004*np.sin(a[:,0]*23+sd)*np.clip((a[:,2]-.33)*12,0,1); a[:,1]-=.010*np.cos((a[:,0]-x0)*2.7); o.data.vertices.foreach_set('co',a.ravel()); o.data.update()
    pip=mat('cloth','#5c6457',scale=14.,bump=.4)
    for x0 in(-.56,.57): tube('piping',bez([(x0-.52,.02,.445),(x0-.2,.004,.462),(x0+.2,.004,.462),(x0+.52,.02,.445)],40),.0065,pip,S)
    tube('piping',[(x,.0165,.112) for x in np.linspace(-1.12,1.12,60)],.0065,pip,S)
    for x in(-.98,0.,1.0): tube('foot',[(x,.09,.105),(x,.085,0)],[.026,.018],mat('wood','#5a3f2a',scale=2.),S,seg=20)
    tube('leg',[(.345,-.20,.60),(.322,-.235,0)],[.024,.017],mat('wood','#80603f',scale=2.),None,seg=24)      # a leg of the low table, near the camera
    V.outline=af.translate(af.rotate(bear_outline(1.16),-9,origin=(0,0)),.006,.03); chalk(V.outline); V.marker=marker(None,(-.196,-.118,0),(0,0,-17))
    V.B=B=bear(); sit=dict(legL=(-84,12,0),legR=(-84,-12,0),armL=(-12,-10,0),armR=(-12,10,0)); B.pose(**{k_:v for k_,v in sit.items() if k_ in B.j}); bpy.context.view_layer.update(); V.hat=sock('hat',parent=B.j['head']); V.hat.tuck(B); B.pose(head=(-31,0,-2))
    V.flash=lamp('SPOT',(0,0,0),(0,0,0),1.,'#f7faff',.012,70,.6)
    def camera(cam,k_=1.):
        eye=Vector((.05,-1.02,.86)); to=Vector((-.004,.035,.158)); cam.look(eye,to,24.5,9.,(0,-.05,.15),roll=5.5); V.flash.location=eye+Vector((-.060,.0,.075)); aim(V.flash,to); V.flash.data.energy=52*k_; return cam
    V.camera=camera; return V
