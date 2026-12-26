"""stage.py - what all shots of the trial share: the court with the white beam, the toy saucer, the empty block, the bear on his place, the judge on the tower.
    from stage import *
    N=Night(grow=1)            the court in her head (tower 2.4 m); Night(grow=0): the real little tent
    N=Night(grow=1,small=.55)  the same for wide pictures: bear, saucer and block are only .55 as big, so the tower looks four times as high
    N.C                        the set of court.py (hide, show, slit, light ...)
    N.beam(...)                the judge's torch: a round beam; N.front(): for cameras that look at the face of the accused; N.rim(...)
    N.bear                     the accused on his saucer, facing the tower
    G=judge(N,'stand')         the girl as a judge on top of the tower, torch in her left hand, hammer in her right
    T=Tent()                   the truth: the real little tent at night, the torch on the floor; T.warm(k): the blankets open"""
from shoot import *; from court import court,lathe; import court as _court; from toys import *; from heads_a import girl_head
WHITE='#fff4e6'; FUR=dict(color='#bb8a5e',light='#ecdcc0')      # the bear: a slightly greyer brown than in the workshop
STAND=dict(legL=(82,0,0),legR=(82,0,0),armL=(0,-6,0),armR=(0,6,0),foreL=(0,0,0),foreR=(0,0,0),lidL=(-38,14,0),lidR=(-38,-14,0)); STANDZ=.085
SIT=dict(legL=(0,0,0),legR=(0,0,0),armL=(-22,-14,0),armR=(-22,14,0),foreL=(-62,30,0),foreR=(-62,-30,0),head=(8,0,-4),lidL=(-38,14,0),lidR=(-38,-14,0))
SAUCER=.0165      # height of the ground of the saucer: whatever stands on it stands this high
def saucer(parent=None,loc=(0,0,0)):
    """a small old enamel toy saucer, cream with a dark green rim"""
    j=joint(parent,loc,name='saucer'); cream=plastic('#e6dcc2',.28,.4,'saucer'); rim=plastic('#2f4a3e',.3,.3,'saucerrim')
    P=[(.0005,.0),(.0005,.072),(.004,.080),(.010,.100),(.0195,.138),(.0235,.1515),(.0255,.1535),(.0262,.1520),(.0240,.1490),(.0165,.1180),(.0145,.098),(.0140,.078),(.0135,.0005)]
    n=72; a=np.arange(n)*2*np.pi/n; V=[(r*math.cos(t),r*math.sin(t),z) for z,r in P for t in a]; F=[(i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k) for i in range(len(P)-1) for k in range(n)]; o=mesh('saucer',V,F,cream,j)
    t=np.linspace(0,2*np.pi,97)[:-1]; tube('rim',np.stack([.1522*np.cos(t),.1522*np.sin(t),np.full(96,.0252)],1),.0023,rim,j,seg=10,closed=True); tube('ring',np.stack([.0885*np.cos(t),.0885*np.sin(t),np.full(96,.0143)],1),.0007,rim,j,seg=6,closed=True); return j
def stool(parent=None,loc=(.285,-.015,0),rot=11):
    """the empty wooden block: the place of the lawyer. Nobody says so"""
    j=joint(parent,loc,(0,0,rot),'stool'); s=.052; solid('stool',sdf.rounded_box((s,s,.044),.006,(0,0,.044)),mat('wood','#a98a63',scale=3.,tone=.45),.0035,j); return j
def paw(B,side,target,k=1.,joint_='head',start=None,tip=.074):
    """the bear reaches with his paw: 'L' or 'R', target: point in the space of joint_ (default his head) for the end of the paw, k 0..1 from the pose `start` (dict of arm and fore, default: arms hanging). returns the angles as a dict for pose(); call it after the head has been posed"""
    from scipy.optimize import minimize
    bpy.context.view_layer.update(); H=B.j['hips'].matrix_world.inverted()@B.j[joint_].matrix_world; T=np.array(H@Vector(target)); g=1 if side=='L' else -1; S=np.array([g*.060,-.004,.158]); E=np.array([g*.012,0,-.052]); q0=start or {'arm':(0,-6*g,0),'fore':(0,0,0)}
    def rot(a): x,y,z=np.radians(a); cx,sx,cy,sy,cz,sz=math.cos(x),math.sin(x),math.cos(y),math.sin(y),math.cos(z),math.sin(z); return np.array([[cy*cz,sx*sy*cz-cx*sz,cx*sy*cz+sx*sz],[cy*sz,sx*sy*sz+cx*cz,cx*sy*sz-sx*cz],[-sy,sx*cy,cx*cy]])
    def f(a): A=rot(a[:3]); P=S+A@(E+rot(a[3:])@np.array([0,0,-tip])); return ((P-T)**2).sum()*4e4+(np.array(a)**2*np.array([.2,.6,1.,.2,.6,1.])).sum()*1e-5
    key=(side,tuple(np.round(T,4)),tip); C=paw.__dict__.setdefault('known',{})
    if key not in C: C[key]=min((minimize(f,x0,method='Nelder-Mead',options=dict(maxiter=1500,xatol=.05,fatol=1e-4)) for x0 in([-70,-20*g,0,-60,20*g,0],[-110,10*g,20*g,-40,40*g,0])),key=lambda r:r.fun).x
    a=C[key]; m=lambda p,q:tuple(u+(v-u)*k for u,v in zip(p,q)); return {'arm'+side:m(q0['arm'],a[:3]),'fore'+side:m(q0['fore'],a[3:])}
class Night:
    def __init__(s,grow=1,bear_=True,fluff=1.,small=1.,place=True,slim=1.):
        """grow: height of the tower, 0 real .. 1 imagined; bear_: put the accused on his saucer; small: size of the accused, his saucer and the block; slim: width of the tower (.82 makes the judge look bigger)"""
        s.C=C=court(fluff=fluff); s.g=grow; s.small=small; C.grow(grow); C.pile.scale=(slim,1,1); C.light(noir=1.); C.hide('torch',solid=True)
        if grow>.5: C.hide('roof','rack')      # nobody may see yet that this is a tent
        for k_,c in dict(spot=WHITE,spill='#f3f1ee',fill='#b9c6e8',foot='#c9cfe0',torch='#f6f3ee',torch2='#e9ecf4').items(): C.L[k_][0].data.color=lin(c)      # nothing in her court is warm
        C.beam.data.materials[0].node_tree.nodes['e'].inputs[0].default_value=(*lin('#fff2e0'),1)
        s.place=joint(name='accused'); s.place.scale=(small,)*3; s.saucer=saucer(s.place); s.stool=stool(s.place) if place else None; s.bear=None
        if bear_: s.bear=bear(parent=s.place,rot=(0,0,180),**FUR); s.bear.pose(**STAND); s.bear.root.location=(0,0,STANDZ+SAUCER)
        s.beam()
    @property
    def hand(s):
        """where the judge holds the torch (outstretched, in front of the tower)"""
        return (.17,.47,.80+1.6*s.g+.46)
    def beam(s,at=None,r=None,hand=None,k=1.,air=2.6,haze=1.,free=.34):
        """the judge's torch: a round beam of radius r at the point `at` (default: around the chest of the bear) from the hand of the judge (or any point); k strength of the light, air: how much one sees the beam, haze: the blue cloud behind the judge. free: the lamp itself hangs this far down the beam, so that fist and sleeve do not swallow the light"""
        C=s.C; C._aimed=(tuple(hand or s.hand),tuple(at or (0,.015*s.small,.17*s.small)),r or .205*s.small); C._t=None; C.air=(air,haze); C._spot(*C._aimed); a,b=Vector(C._aimed[0]),Vector(C._aimed[1]); q=C._aimed[2]; L=(b-a).length; d=L-min(free,L*.3)
        for n,f,e in(('spot',1.,59.),('spill',3.1,1.5)): o=C.L[n][0]; o.location=b+(a-b)*(d/L); o.data.spot_size=2*math.atan(q*f/d); C.L[n][1]=e*d*d
        C.w['noir']=k; C._update(); return s
    def ears(s,wide=1.9,soft=.55):
        """the ears of the accused have their own lamp: same hand, colour and strength as the beam, but wide and soft, and it touches nothing else, while the beam no longer touches them. So they never leave the light when he looks up or jumps. Call it after beam()"""
        m=s.C.L['spot'][0]; L=m.data; E=[o for q in 'LR' for o in s.bear.j['ear'+q].children_recursive if o.type!='EMPTY']; o=lamp('SPOT',tuple(m.location),(0,0,0),L.energy,WHITE,L.shadow_soft_size,1.,soft); o.rotation_euler=m.rotation_euler; o.data.color=L.color; o.data.spot_size=2*math.atan(math.tan(L.spot_size/2)*wide); o.visible_camera=False; s.earlamp=o
        c=bpy.data.collections.new('ears'); [c.objects.link(q) for q in E]; o.light_linking.receiver_collection=c; n=bpy.data.collections.new('not the ears')
        for q in E: n.objects.link(q); n.collection_objects[-1].light_linking.link_state='EXCLUDE'
        m.light_linking.receiver_collection=n; return s
    def feet(s,up=0.):
        """puts the accused down so that both soles touch the saucer: lowers him until the lowest wool of his feet is pressed .0015 into the plate. Call it after pose(); up: height of a jump; returns the height of his root"""
        B=s.bear; r=B.root; bpy.context.view_layer.update(); I=s.saucer.matrix_world.inverted(); q=[]
        for k in 'LR':
            for o in B.j['leg'+k].children_recursive:
                if o.type=='MESH': M=np.array(I@o.matrix_world); V=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',V); V=V.reshape(-1,3)@M[:3,:3].T+M[:3,3]; q.append((V[:,2]-np.interp(np.hypot(V[:,0],V[:,1]),(0,.078,.098,.118,.149),(.0135,.0140,.0145,.0165,.0240))).min())
        r.location.z+=up-min(q)-.0015; return r.location.z
    def hold(s,G,**k):
        """the beam starts in the torch that the judge G holds"""
        a,d=G.torch.lens(); return s.beam(hand=tuple(a+d*.035),**k)
    def front(s,hand=(.24,.92,1.62),rim=1.,side=1):
        """for cameras on the tower's side that look at the face of the accused (toward -Y, the closed slit of the tent behind him): the tower is taken away, the torch comes down a little so that it lights his face"""
        s.C.hide('tower','table','back','rack',solid=True); s.beam(hand=hand); s.rim(rim,side); return s
    def behind(s,h=.75,k=1.):
        """light behind the judge, so that head and shoulders stand black before it. h: height of her shoulders above the quilts"""
        C=s.C; z=C.seat.matrix_world.translation.z; L=C.L; L['halo'][0].location=(0,1.36,z+h*.55); aim(L['halo'][0],(0,1.52,z+h*1.15)); L['halo'][1]=24.*k
        for n,x in(('rimL',-.62),('rimR',.62)): L[n][0].location=(x,1.42,z+h+.55); aim(L[n][0],(0,1.06,z+h*.95)); L[n][1]=5.*k
        L['rimT'][0].location=(0,1.40,z+h+.80); aim(L['rimT'][0],(0,1.06,z+h+.1)); L['rimT'][1]=3.5*k; C.haze.location=(0,1.36,z+h); C._update(); return s
    def rim(s,k=1.,side=1):
        """a thin cold light from behind for whoever stands at the origin and is seen from the front (camera toward -Y)"""
        if not hasattr(s,'_rim'): s._rim=lamp('AREA',(side*.55,-.62,.62),(0,0,.22),1.,'#9fb6ff',.22)
        s._rim.data.energy=13.*k; s._rim.hide_render=k<=0; return s
class Tent:
    """The truth: a tent of blankets at night, a heap of quilts, a folding table, toys (shots `open` .. `tang`). Cold torch on the floor, blue night; warm(k) opens the world outside.
    T.C the set, T.torch the torch on the floor, T.saucer, T.stool. Places: the girl kneels at (0,.33) facing -Y or stands on the saucer facing -Y (behind her the empty seat of the judge); the opening is at y=-.80;
    the father comes to the block at (.285,-.015), her left"""
    REST=((-.46,-.30,.0278),(.05,.14,.22))      # where the torch lies and what it points at
    def __init__(s,torch_=True,fluff=1.,slit=(0.,0.)):
        s.C=C=court(fluff=fluff); s.g=0; C.grow(0); C.light(noir=0.,night=1.); C.noir(0.,beam=0.,haze=0.); C.hide('torch',solid=True); C.slit(*slit)
        for k_,c in dict(torch='#eef2ff',torch2='#dfe6ff',moon='#7f9bff').items(): C.L[k_][0].data.color=lin(c)
        s._soft=lamp('AREA',(.25,-.70,1.30),(0,.35,.35),2.2,'#aebfe8',.9); s._soft.visible_camera=False; C.L['moon'][1]=13.; s.saucer=saucer(); s.stool=stool(); s.torch=None
        if torch_: from props import torch; s.torch=T=torch(color='#f2f5ff'); [setattr(o,'hide_render',True) for o in [T.peg.root,*T.peg.root.children_recursive]]; [setattr(o,'hide_render',True) for o in T.root.children_recursive if o.name.startswith(('cord','fray'))]
        s.lay(*s.REST); s.warm(0.)
    def lay(s,p,to,k=1.,roll=0.):
        """the torch lies (or flies) at p = middle of its lens and shines toward the point `to`; k: strength; roll: degrees round its axis"""
        C=s.C; p,to=Vector(p),Vector(to); d=(to-p).normalized()
        if s.torch: q=(-d).to_track_quat('Z','Y').to_euler(); r=s.torch.root; r.rotation_euler=q; r.location=p-d*.215; s.torch.pose(roll=(0,0,roll))
        o=C.L['torch'][0]; o.location=p+d*.012; aim(o,tuple(to)); o.data.spot_size=math.radians(62); o.data.spot_blend=.55; C.L['torch'][1]=30.*k; o=C.L['torch2'][0]; o.location=p+d*.05+Vector((0,0,.02)); C.L['torch2'][1]=.5*k; C._update(); return s
    def fill(s,k=1.):
        """soft cold light in the whole tent, so that it can be read; 1 = normal, 0 = only the torch"""
        s._soft.data.energy=2.2*k; s._soft.hide_render=k<=0; return s
    def outside(s,k=1.):
        """for pictures from outside (camera at y<-1): the tent glows coldly from the torch inside, a line of light falls through the slit onto the boards, a weak night light from the left draws whoever stands in front of it"""
        s._soft.hide_render=True
        if not hasattr(s,'_out'): s._out=[lamp('AREA',(.05,-.12,.40),(0,-1.0,.55),1.,'#c9d8ff',.55),lamp('SPOT',(.02,.10,.62),(.0,-1.9,0),1.,'#e6eeff',.03,40,.5),lamp('AREA',(-1.5,-2.0,1.3),(.1,-1.2,.1),1.,'#7f9bff',.7)]
        for o,e in zip(s._out,(16.,70.,3.2)): o.data.energy=e*k; o.hide_render=k<=0; o.visible_camera=False
        return s
    def warm(s,k=0.,slit=None):
        """0: closed, night. 1: the blankets are parted, warm light from the living room falls in and softly fills the tent"""
        C=s.C
        if slit: C.slit(*slit)
        if not hasattr(s,'_w'): s._w=[lamp('AREA',(.10,-1.55,1.25),(0,.1,.45),1.,'#ffc98f',.75),lamp('AREA',(-.35,.60,1.25),(.10,-.40,.45),1.,'#ffd9b0',.55)]
        for o,e in zip(s._w,(46.,5.)): o.data.energy=e*k; o.hide_render=k<=0; o.visible_camera=False
        C.L['moon'][1]=13.*(1-.45*k); C._update(); return s
def gallery(C,small=1.):
    """duck, octopus (his right side of the court, x<0), whale and robot (x>0) on their seats, looking at the accused. returns dict(duck,octopus,whale,robot)"""
    import props; P=C.places; f=lambda k_,dz=0.: dict(loc=(P[k_][0],P[k_][1],P[k_][2]+dz),rot=(0,0,P[k_][3]),scale=small); return dict(duck=props.duck(**f('left1')),octopus=props.octopus(**f('left2')),whale=props.whale(**f('right2')),robot=props.robot(**f('right1')))
def hold_hammer(G,side='R'):
    """the toy hammer in her fist; handle across the palm, the head sticks out on the side of the thumb"""
    from props import hammer; G.hand(side,'hold'); G.hammer=hammer(parent=G.j['grip'+side],rot=(90,0,0)); return G.hammer
def hold_torch(G,side='L',down=True,power=None):
    """the torch in her fist (without peg and cord). down True: it shines out on the side of the little finger (arm stretched out, light falls down); False: on the side of the thumb (under her own chin)"""
    from props import torch; G.hand(side,'hold'); q=-1 if down else 1; T=torch(parent=G.j['grip'+side],loc=(0,.110*q,0),rot=(-90*q,0,0),color='#fff6ec',power=power); [setattr(o,'hide_render',True) for r in(T.peg.root,) for o in [r,*r.children_recursive]]
    for o in T.root.children_recursive:
        if o.name.startswith(('cord','fray')): o.hide_render=True
    G.torch=T; return T
def judge(N,pose='lean',head=None,torch_=True,hammer_=True,up=0.,**k):
    """the girl on top of the tower (or on the real heap), behind the table, the torch in her stretched left hand, the hammer in the right one. Afterwards: G.reach(...), N.hold(G) lets the beam start in the torch"""
    from girl_body import girl; C=N.C; bpy.context.view_layer.update(); G=girl(head,parent=C.seat,loc=(0,k.pop('y',0.),(0. if pose in('stand','together') else -.395)+up),**k); z=(C.seat.matrix_world.translation.z); d=C.desk.matrix_world.translation
    G.around(('floor',0.),('box',(-.40,.70,z-.30),(.40,1.33,z-.004),.05),('table',(d.x-.30,d.y-.19,d.z-.02),(d.x+.30,d.y+.19,d.z),.012)); G.take(pose)
    if hammer_: hold_hammer(G)
    if torch_: hold_torch(G)
    wig(G); return G
def wig(G,color='#c9cfdd',k=1.):
    """in the court that she imagines, her mother's scarf is the wig of a judge: the same cloth with the same folds, but pale wool. A dark lining closes the gaps between cheek and cloth (against the light they looked like headphones), two small cold lamps draw the curls out of the black and touch nothing else"""
    from girl_body import fabric; S=G.g['scarf']['S']; knit=fabric('girl_knit',color,1/.112,bump=1.,tone=.55,mottle=.25,sheen=.4,rough=.95); wool=mat('wool',color,scale=24.,bump=.5,tone=.5); fz=fibre(color,.3,.2); O=[]
    def put_(o,m):
        if hasattr(o,'data') and hasattr(o.data,'materials'):
            O.append(o)
            for i in range(len(o.data.materials)): o.data.materials[i]=m
    put_(S.o,knit); [put_(x,wool) for t in S.things for x in t if isinstance(x,bpy.types.Object)]; [put_(x,fz) for t in S.fuzzes for x in (t if isinstance(t,(tuple,list)) else (t,)) if isinstance(x,bpy.types.Object)]
    (_,cy,cz),(rx,ry,rz)=G.skull; G.lining=solid('lining',sdf.ellipsoid((rx+.048,.040,rz+.046),(0,cy+.045,cz-.040)),mat('wool','#0b0c12',scale=20.),.006,G.j['neck']); G.wool=O
    G.wl=[]
    for x in (-1,1):
        o=lamp('AREA',(x*.62,-.10,.98),(x*.06,-.05,.62),6.5*k,'#a9bdff',.10,parent=G.root); o.visible_camera=False; c=bpy.data.collections.new('wig'); [c.objects.link(q) for q in O]; o.light_linking.receiver_collection=c; G.wl.append(o)
    return G
def faceless(G,k=1.):
    """seen from the floor of the court the judge has no face: a pale wig round a black nothing. Call it after judge(), for cameras below; k: light on the wig"""
    black=mat('wool','#07080c',scale=20.); [o.data.materials.__setitem__(j,black) for o in G.head.root.children_recursive if o.type in('MESH','CURVES') for j in range(len(o.data.materials))]
    for q,o in zip((-1,1),G.wl): o.data.energy=3.6*k; o.location=(q*.40,-.62,1.02); o.rotation_euler=(Vector((q*.05,-.06,.80))-o.location).to_track_quat('-Z','Y').to_euler()
    return G
