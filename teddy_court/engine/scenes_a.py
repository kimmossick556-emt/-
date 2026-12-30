"""scenes_a.py - episode 1: the accused"""
from stage import *; import toys
def fit(eye,top,bottom,ytop,ybot,side=0.):
    """camera at eye, turned up so that the point top (y,z) lies at the height ytop of the picture and the point bottom at ybot (fractions from above). -> target, width angle"""
    from scipy.optimize import brentq; q=lambda p:math.atan2(p[1]-eye[2],p[0]-eye[1]); a,b=q(top),q(bottom); f=lambda c:math.tan(a-c)*(ybot-.5)+math.tan(b-c)*(.5-ytop); c=brentq(f,b+.01,a-.01); F=(.5-ytop)/math.tan(a-c)
    return (side,eye[1]+math.cos(c),eye[2]+math.sin(c)),math.degrees(2*math.atan(.5*1080/1920/F))
class tower(Shot):
    """bang: a teddy bear blinks into a hard white light. bang: far above him a judge as big as a house. Then the giant leans down over the edge of the table, toward him"""
    grade=dict(exposure=.55,bloom=.18); cut=dict(shake=[(0.,20,.30),(.50,18,.45)],dust=.7,lift=(.42,2.85,.36,.62,.80),dolly=[(.42,1.,.5,.64),(2.25,1.13,.5,.64),(2.75,1.,.5,.64)],labels=[dict(name='bear',t0=-3.,t1=9.,off=.50,x=.5,y=.105,w=.54,rot=-1.5)]); SMALL,GROW,NEAR,BIG=.70,.41,1.50,1.60
    BOW=-25.      # how the neck bends when the giant leans down: the face stays turned to the bear, the wig frames it
    LEAN={11:-.05,12:.24,13:.56,14:.86,15:1.05,16:1.05}      # pose -> how far the giant has leaned down (from .92; the overshoot is held for two poses, from 1.42 it stands)
    DUCK={19:(-.03,-6,4),20:(.22,22,38),21:(.22,22,38),22:(.15,10,30),23:(0.,-26,8),24:(-.03,-36,0)}      # "곰돌이": squashed, head, ears back; then he looks up
    def build(s):
        q=s.SMALL; w=.76; s.S=S=Sets(); s.N=N=Night(s.GROW,small=q,slim=w); C=N.C; C.hide('front'); m=s.BIG
        C.seat.scale=(m/w,m,m); C.seat.location.y=1.17; C.table.scale=(1.45/w,m*.92,m); C.table.location.y=.915; bpy.context.view_layer.update()      # judge and table are built larger than the rest: shoulders wider than the tower
        s.B=N.bear; s.G=G=judge(N,'stand',up=-.10,head=girl_head); G.busy=True; s.arm(0.); s.wrist=G.frames(G.state())['handL'][:3,3]+[-.014,.035,.048]; s.dress(); s.arm(1.); s.wear(1.,0.); N.behind(.82*m); N.hold(G,k=1.7,air=4.); black=mat('wool','#07080c',scale=20.); [o.data.materials.__setitem__(j,black) for o in G.head.root.children_recursive if o.type in('MESH','CURVES') for j in range(len(o.data.materials))]; s.torch=(lambda a,d:tuple(a+d*.035))(*G.torch.lens()); G.head.face('M',lids=(1,1)); c=bpy.data.collections.new('lets light pass'); c.objects.link(G.lining); c.collection_objects[0].light_linking.link_state='EXCLUDE'; [setattr(C.L[n][0].light_linking,'blocker_collection',c) for n in ('spot','spill')]; bpy.context.view_layer.update()      # the dark lining of the wig sweeps past the torch: the bear must not go dark
        h=max(v.z for o in (G.g['scarf']['S'].o,) for v in (o.matrix_world@p.co for p in o.data.vertices)); y=G.head.root.matrix_world.translation.y; e=(-.05,-s.NEAR,.13); to,fov=fit(e,(y,h),(0,0),.135,.715); s.K=((e,(-.03,-1.42*q,.54*q)),(to,(0,.096*q,.26*q)),(fov,30.)); print('camera',e,[round(v,3) for v in to],'width angle',round(fov,1),'head at',round(h,2)); s.z=C.pile.location.z; s.wl=[lamp('AREA',a,(0,.62,2.05),1.,'#a9bdff',.10) for a in((-.75,.05,1.75),(.55,.05,1.75))]; c=bpy.data.collections.new('wig2'); [c.objects.link(o) for o in G.wool]      # they draw the hanging wool of the wig when the giant leans down
        for o in s.wl: o.visible_camera=False; o.light_linking.receiver_collection=c
        S.keep('wide')
        world('#0a1022',.02); s.F=F=toys.bear(rot=(0,0,180),**FUR); F.pose(**STAND); s.f=[lamp('SPOT',(.20,.80,1.32),(0,.05,.375),92.,'#f8f8ff',.010,12.5,.45),lamp('AREA',(.13,1.10,.60),(0,.09,.33),3.,'#ffffff',.09),lamp('AREA',(-.42,-.34,.52),(0,0,.27),7.,'#a9bdff',.12),lamp('AREA',(.42,-.34,.44),(0,0,.27),5.,'#a9bdff',.12),lamp('AREA',(.05,.55,.02),(0,.05,.24),.22,'#dfe6ff',.2)]; [setattr(o,'visible_camera',False) for o in s.f]; c=bpy.data.collections.new('beads'); [c.objects.link(o) for q in 'LR' for o in F.j['eye'+q].children if o.type=='MESH']; s.f[1].light_linking.receiver_collection=c; S.keep('face')      # the second lamp is only the spark in his eyes
    def dress(s):
        """The giant is 1.6 times as large as life, but cloth only knows life size: laid on the giant herself, the scarf was too narrow and sank into the head. So the clothes are laid at life size and grow with her afterwards (vertices in the space of her root).
        They follow the leaning in small steps: each pose starts from the folds of the one before"""
        G=s.G; on=[k for k,g in G.g.items() if g['on']]; s.fold={}; world_=G.solids
        def plain(): q=G.state(); U=q['up'].reshape(4,4).copy(); U[:3,:3]/=np.linalg.norm(U[:3,:3],axis=0); q1={**q,'up':U.ravel()}; return q1,G.frames(q1)['root'],G.frames(q)['root']
        s.arm(0.); q0,R1,R=plain(); A=R1@np.linalg.inv(R); f=lambda P:tuple(A[:3,:3]@np.asarray(P,float)+A[:3,3]); G.solids=[(k,f(a),f(b),r) for k,*d in world_ if k in('box','table') for a,b,r in [d]]; G.home=q0; G.ice={}; G.base=None; G._dress(); n=G.base[2]
        for h,x in ((0.,0.),(1.,0.),(0.,-.05),*((0.,v) for v in (.24,.56,.86,1.05,1.))):
            if (h,x)==(0.,-.05): s.arm(0.); q0=plain()[0]; G._load(n0,on)      # the leaning starts from the quiet pose again
            s.arm(h); x and s.lean(x); q,R1,_=plain(); n=G._file('giant',G._numbers(q),n)
            if not G._load(n,on): G._go(q0,q,24,14,90); G._save(n,on)
            if (h,x)==(0.,0.): n0=n
            q0=q; I=np.linalg.inv(R1); s.fold[h,x]=(os.path.basename(n),{k:G.g[k]['C'].x@I[:3,:3].T+I[:3,3] for k in on})
        G.solids=world_
    def wear(s,h,x):
        """puts on the folds that belong to the pose arm(h), lean(x)"""
        n,f=s.fold[h,x]
        for k,v in f.items(): s.G.g[k]['C'].x=v; s.G.g[k]['S'].update(np.eye(4),n)
    def lean(s,x):
        """0 upright .. 1 head and shoulders hang over the edge of the table. Both hands stay where they are: the left shoulder gives way so far that the torch does not move"""
        G=s.G; m=lambda a,b:a+(b-a)*x; G.shift(hips=(0,-.08*x,-.33*x)); G.pose(hips=(m(6,28),0,0),spine=(m(12,27),0,0),chest=(m(12,23),0,0),neck=(m(-2,s.BOW),0,0)); a0=np.array([.018+.06*x,-.006,.012]); a=a0.copy()
        for _ in range(4): G.shift(armL=tuple(a)); G.reach('L',(.40,-.38,.84),fingers=(.45,-1,-.05),palm=(-1,-.4,-.1),elbow=(1,.2,-.5),at='root'); M=G.frames(G.state()); a=a+np.linalg.inv(M['chest'][:3,:3])@(s.wrist-M['handL'][:3,3])*min(1.,abs(x)*4)
        G.shift(armR=(-.018-.06*x,-.006+.03*x,.012),padL=tuple(a0+[.008,0,.004]+.75*(a-a0)),padR=(-.026-.06*x,-.006,.016)); G.reach('R',(-.12,-.25,.385),fingers=(.05,-.30,-1.),palm=(-1,-.6,.1),elbow=(1,m(.2,.5),m(.3,.8)),at='root'); G.aim('R',tuple(s.N.C.desk.matrix_world.translation+Vector((-.42,-.20,.075))),thumb=True)
    def arm(s,h):
        """h: 0 the hammer lies on the table .. 1 it is raised"""
        s.G.shift(hips=(0,0,0))
        G=s.G; G.pose(hips=(6,0,0),spine=(12,0,0),chest=(12,0,0),neck=(-2,0,0)); G.reach('L',(.40,-.38,.84),fingers=(.45,-1,-.05),palm=(-1,-.4,-.1),elbow=(1,.2,-.5),at='root'); G.sleeve('L',.55); G.pair(pad=(0,-4,0)); G.shift(armL=(.018,-.006,.012),armR=(-.018,-.006,.012),padL=(.026,-.006,.016),padR=(-.026,-.006,.016))
        if h>.5: G.reach('R',(-.40,-.14,1.00),fingers=(-.1,-1,.10),palm=(-1,0,.40),elbow=(1,.2,-.3),at='root')
        else: G.reach('R',(-.12,-.25,.385),fingers=(.05,-.30,-1.),palm=(-1,-.6,.1),elbow=(1,.2,.3),at='root'); G.aim('R',tuple(s.N.C.desk.matrix_world.translation+Vector((-.42,-.20,.075))),thumb=True)
    def act(s,t):
        i=int(round(t*12)); F=s.F
        if i<5:      # a jolt, then blinded: both eyes shut
            s.S.use('face'); up,h,ear,L,R=[(.012,(-15,0,0),(-24,0),(-92,0,0),(-92,0,0)),(-.004,(-9,0,2),(-12,10),(-88,0,0),(-88,0,0)),(-.006,(2,3,5),(4,16),(30,-16,0),(30,16,0)),(-.006,(3,3,6),(6,16),(34,-18,0),(34,18,0))][min(i,3)]
            F.root.location=(0,0,STANDZ+up); F.pose(head=h,earL=(ear[1],ear[0],0),earR=(ear[1],-ear[0],0),lidL=L,lidR=R); [setattr(F.j['eye'+q],'scale',(1.16 if i<2 else 1.,)*3) for q in 'LR']; s.cam.look((.03,1.42,.345),(0,0,.318),9.6,5.6,(0,.09,.31)); return
        s.S.use('wide'); q=s.SMALL; x=s.LEAN.get(i,float(i>16)); s.arm(float(i==5)); x and s.lean(x); s.wear(float(i==5),x); s.N.C.pile.location.z=s.z-.022*(i==6); s.N.beam(hand=s.torch,k=1.7,air=4.); d,hd,e=s.DUCK.get(i,(0.,-24 if i!=6 and i<19 else -8 if i==6 else -31,0.)); [setattr(o.data,'energy',v*max(0.,x)) for o,v in zip(s.wl,(2.6,1.4))]; s.B.root.location=(0,0,STANDZ+SAUCER-.05*d+(.026 if i==6 else 0.)); s.B.root.scale=(1+.35*d,1+.35*d,1-d); s.B.pose(head=(hd,0,0),earL=(0,-e,0),earR=(0,e,0))      # the blow: the heap gives way, the bear hops
        z=k(t,(0,0.),(s.M['drop'],0.),(s.M['drop']+.62,1.,'io')); e,to,f=s.K; g=lambda a:k(z,(0,a[0]),(1,a[1]),ease='lin'); s.cam.look(g(e),g(to),g(f),5.,k(z,(0,(0,0,.2*q)),(1,(0,-.058*q,.31*q)),ease='lin'))
class bear(Shot):
    """he looks down at his short legs. Then he stands up properly: two centimetres"""
    grade=dict(exposure=.35,bloom=.14); cut=dict(zoom=(1.,1.04,.5,.4),dust=.5,labels=[dict(name='charge',t0=.08,t1=3.2,x=.27,y=.17,w=.42)])
    def build(s): s.N=N=Night(1); N.front(); N.ears(); s.B=N.bear; s.cam.look((.06,1.35,.34),(0,0,.235),25,3.2,(0,.08,.3))
    def act(s,t):
        B=s.B; i=int(round(t*12)); up=on(k(t,(0,0.),(1.08,0.),(1.25,-.25),(1.42,1.05,'out'),(1.50,1.),(2.17,1.),(2.25,-.35,'in'),(2.33,-.35),(2.42,0.)),20); w={18:1.,19:-1.}.get(i,0.) if up>.9 else 0.; q=max(0.,-up); u=max(0.,up)
        h=poses(t,(0,dict(h=(-14,0,0))),(.40,dict(h=(-14,0,0))),(.62,dict(h=(20,0,4)),'over'),(1.17,dict(h=(20,0,4))),(1.42,dict(h=(-17,0,0)),'over'),(2.17,dict(h=(-17,0,0))),(2.25,dict(h=(-6,0,0))),(2.50,dict(h=(-12,0,0)),'over'))['h']
        B.root.location=(.0015*w,0,STANDZ+SAUCER+.030*u-.016*q); B.root.scale=(1+.05*q,1+.05*q,1-.07*q); B.shift(legL=(0,0,-.024*u),legR=(0,0,-.024*u)); B.pose(head=h,hips=(0,1.6*w,0),legL=(89+20*u,0,0),legR=(89+20*u,0,0),armL=(0,-6-20*u-4*w,0),armR=(0,6+20*u-4*w,0)); s.N.feet()      # on tiptoe: the heels are up, the front edge of the soles stays on the plate
class lawyer(Shot):
    """and my lawyer? The place beside him is empty, and now it even has a label"""
    grade=dict(exposure=.35,bloom=.14); cut=dict(dust=.5,labels=[dict(name='seat',t0=1.00,t1=2.40,x=.262,y=.497,w=.46,rot=-1.5)])      # over the little block: this is the seat
    def build(s): s.N=N=Night(1); N.front(); s.B=N.bear; N.beam(at=(.065,.015,.10),r=.255,hand=(.24,.92,1.62)); N.ears(); s.l=lamp('SPOT',(.62,.62,.50),(.285,-.015,.05),5.5,WHITE,.03,17,.8); s.l.visible_camera=False; s.cam.look((.17,1.20,.37),(.120,0,.168),27.5,3.2,(.02,.07,.32))
    def act(s,t):
        i=int(round(t*12)); q=poses(t,(0,dict(h=(-12,0,0),b=(0,0,0))),(.25,dict(h=(-12,0,0))),(.42,dict(h=(5,-4,-46),b=(0,0,-7)),'over'),(1.50,dict(h=(5,-4,-46),b=(0,0,-7))),(1.67,dict(h=(-13,5,3),b=(0,0,0)),'over'))
        s.B.root.location=(0,0,STANDZ+SAUCER); s.B.pose(head=q['h'],hips=q['b'],legL=(89,0,0),legR=(89,0,0)); s.N.feet()
class order(Shot):
    """the gallery whispers: four toys put their heads together, one after the other. TANG: from the judge's seat steeply down into the depth. The hammer is a toy: its bellows are flat, then they breathe in again"""
    grade=dict(exposure=.45,bloom=.18); cut=dict(shake=[(.88,22,.45)],dust=.6,labels=[dict(name='e1',t0=2.18,t1=9.,x=.5,y=.410,w=.50,rot=-2,big=True),dict(name='title',t0=1.55,t1=3.20,x=.5,y=.214,w=.80)]); ROLL=80.      # the ribbon and its thread come down behind the letters of the title
    WHISPER=(('robot',(0,0,0),(-34,-8,-12),.08),('duck',(-40,6,0),(24,14,8),.25),('whale',(30,6,0),(6,16,-7),.42),('octopus',(26,0,6),(-6,-16,-15),.58))      # (turn, up, tilt)
    def build(s):
        s.S=S=Sets(); s.N=N=Night(1); s.G=G=judge(N,'gavel',head=girl_head); G.settle(); s.p0=G.state(); d=N.C.desk.matrix_world.translation; s.d=d.copy(); s.hit(0.); bpy.context.view_layer.update(); N.hold(G,k=1.5,air=2.4); s.B=N.bear; s.B.pose(head=(-30,0,0)); H=[o for o in G.hammer.root.children_recursive if o.type!='EMPTY']; c=bpy.data.collections.new('hammer'); [c.objects.link(o) for o in H]
        s.hl=[lamp('AREA',(d.x+.10,d.y-.26,d.z+.10),(d.x-.12,d.y-.13,d.z+.05),.6,'#a9bdff',.10),lamp('AREA',(d.x-.05,d.y+.30,d.z+.62),(d.x-.12,d.y-.10,d.z+.05),.6,'#dfe6ff',.20)]
        for o in s.hl: o.visible_camera=False; o.light_linking.receiver_collection=c
        S.keep('deep')
        import props; from court import floor; world('#0a1022',.05); floor(); s.Q=Q=dict(octopus=props.octopus(loc=(.112,.13,.080),rot=(0,0,-16)),robot=props.robot(loc=(-.030,.15,.02),rot=(0,0,6)),duck=props.duck(loc=(-.100,-.06,.0),rot=(0,0,40)),whale=props.whale(loc=(.070,-.15,.0),rot=(0,0,-30)))
        s.rl=[lamp('AREA',(-.75,.42,.62),(0,.03,.15),12.,'#a9bdff',.16),lamp('AREA',(.72,.46,.50),(.05,0,.15),10.,'#a9bdff',.16),lamp('SPOT',(.25,-1.0,.85),(0,.02,.12),33.,'#dfe6ff',.05,26,.8)]; [setattr(o,'visible_camera',False) for o in s.rl]; S.keep('gallery'); S.use('gallery')
    def hit(s,h,v=0.):
        """h: how high the hammer has jumped (0 it lies on the table), v: how flat its bellows are"""
        G,d=s.G,s.d; G.reach('L',(.17,-.60,.70),elbow=(1,.2,-.3),fingers=(.05,-.83,.55),palm=(-1,0,0),at='root'); G.sleeve('L',.6); G.reach('R',(d.x-.215,d.y+.035,d.z+.045+.05*h),elbow=(1,.4,.1),fingers=(-.6,-.6,-.5),palm=(-.6,.6,-.4)); G.aim('R',(d.x-.105,d.y-.13,d.z+.050+.10*h),thumb=True); G.hammer.root.rotation_euler=(Matrix.Rotation(math.radians(90),3,'X')@Matrix.Rotation(math.radians(s.ROLL),3,'Z')).to_euler(); [G.hammer.squash(q,v) for q in(-1,1)]
    def act(s,t):
        i=int(round(t*12))
        if t<s.M['tang']-.01:
            s.S.use('gallery'); Q=s.Q; g=lambda a,b,t0:k(t,(0,a),(t0,a),(t0+.17,b,'over'))      # a: how he sits, b: how he puts his head to his neighbour, t0: when
            [Q[n].look(*g(a,b,t0)) for n,a,b,t0 in s.WHISPER]; i==5 and Q['whale'].look(18,11,-4); s.cam.look((.02,-.92,.13),(.004,.02,.114),22.5,3.2,(0,-.05,.2))
        else:
            s.S.use('deep'); s.hit({13:.6,14:.25}.get(i,0.),{11:1.,12:1.,13:.25,14:0.,15:.18}.get(i,0.)); s.cam.look((.0,.70,3.22),(0,-.02,.10),50,None)
class nose(Shot):
    """nose to nose. The dinosaur bends down over him"""
    grade=dict(exposure=.35,bloom=.14); cut=dict(zoom=(1.,1.05,.45,.5),vignette=.35)
    def build(s):
        from dino import dino; s.N=N=Night(1); N.front(); s.B=N.bear; N.C.hide('gallery','chairs','left','right','crate',solid=True); N.stool.scale=(0,0,0); s.D=dino(loc=(-.02,.268,.0),rot=(0,0,6)); N.beam(at=(0,.10,.26),r=.24,hand=(-.55,.75,1.55),k=.8,air=0.); s.r=lamp('AREA',(-.75,.05,.62),(0,.10,.34),6.,'#a9bdff',.14); s.f=lamp('AREA',(.95,-.35,.30),(0,.08,.30),1.1,'#dfe6ff',.3); [setattr(o,'visible_camera',False) for o in(s.r,s.f)]
        s.cam.look((1.02,.09,.335),(0,.085,.338),17.5,4.,(0,.10,.32))
    def act(s,t):
        v=t-s.cue['p4']; o,w=lips('p4',v); a=k(t,(0,.0),(.12,.0),(.35,1.,'over'),(1.,1.)); p=k(t,(0,0.),(.83,0.),(1.0,1.,'over'),(1.85,.85)); D=s.D
        D.pose(spine=(1+7*a+3*p,0,0),neck=(-2+2*a+1*p,0,0),head=(7-6*a-2*p,0,7),jaw=(on(17*o,4),0,0)); D.face(lids=k(t,(0,.30),(.2,.30),(.38,.52)),low=k(t,(0,0.),(.2,0.),(.38,.4)),frown=.95,tilt=8); D.look(tuple(s.B.j['head'].matrix_world.translation+Vector((0,.06,.07))))
        s.B.pose(head=(-13-7*p-2*a,0,-17),neck=(-3*p,0,0),hips=(-1.5*p,0,0)); s.B.pose(lidL=(-38-10*a,14,0),lidR=(-38-10*a,-14,0))
class stitch(Shot):
    """...it is sewn shut. A paw touches the thread, then nothing moves. The torch leaves him, and on the curtain behind him something with two horns grows: the next witness"""
    grade=dict(exposure=.35,bloom=.14); cut=dict(vignette=.35); CUT=2.75
    def build(s):
        s.N=N=Night(1); N.front(); s.B=N.bear; N.C.hide('gallery','chairs','left','right','crate',solid=True); s.L=lamp('SPOT',(.30,.95,1.42),(.0,-.80,.70),150.,WHITE,.004,46,.10); s.L.visible_camera=False
        m=mat('wool','#222222',scale=20.); s.g=joint(name='ghost')      # the shadow puppet: it hangs just before the curtain, no camera sees it
        def blob(P): n=len(P); o=mesh('ghost',[(x,0,z) for x,z in P],[tuple(range(n))],m,s.g); o.visible_camera=False; return o
        a=np.linspace(0,2*np.pi,49)[:-1]; ear=lambda g:[(g*(.070+.10*u+.06*u*u+w*(.030+.034*np.sin(np.pi*u**.9))*(1-u**9)**.5),.10+.62*u) for w,U in ((-1,1-np.linspace(1,0,30)**2),(1,1-np.linspace(0,1,30)**2)) for u in U]
        s.o=[blob([(.150*np.cos(t),.165*np.sin(t)) for t in a]),blob([(.30*np.cos(t),-.42+.34*np.sin(t)) for t in a]),blob(ear(1)),blob(ear(-1))]
    def act(s,t):
        B=s.B; i=int(round(t*12)); wide=t>s.CUT-.01; s.L.hide_render=not wide; [setattr(o,'hide_render',not wide) for o in s.o]
        if wide:
            u=t-s.CUT; e=k(u,(0,.18),(.42,1.,'out'),(.95,1.04)); r=k(u,(0,0.),(.25,0.),(.50,1.,'io')); s.g.location=(.02,-.64,.02+.60*on(e,24)); s.g.rotation_euler=(0,math.radians(on(3-5*e,2)),0)
            B.pose(head=(-13-10*r,0,-3+44*r),hips=(0,0,10*r),armR=(0,6,0),foreR=(0,0,0),armL=(0,-6,0),foreL=(0,0,0)); s.N.beam(at=(0,.03,.26),r=.21,hand=(.30,.95,1.35),k=.16,air=0.); s.cam.look((.05,1.62,.27),(.0,0,.375),28,4.,(0,-.02,.3)); return
        s.N.beam(at=(0,.03,.26),r=.21,hand=(.30,.95,1.35),k=.8,air=0.); h=k(t,(0,-6.),(.35,-6.),(.55,3.),(.95,3.),(1.5,-3.),(3.7,-3.)); n=2.2*max(0.,loud('b2',t-s.cue['b2'])); B.pose(head=(on(h+n,2),0,k(t,(0,0.),(.5,-3.),(1.6,-2.))))
        x=k(t,(0,0.),(.45,0.),(.80,1.,'io'),(1.62,1.),(2.15,0.,'io'))
        B.pose(armR=(0,6,0),foreR=(0,0,0))
        if x>0: B.pose(**paw(B,'R',(-.006+k(t,(0,0.),(.95,0.),(1.25,.012),(1.5,.0)),-.113,.036),k=on(x,8)))
        u=k(t,(0,0.),(2.75,1.,'io')); s.cam.look((.03-.03*u,.80-.42*u,.345-.045*u),(0,0,.292+.020*u),21-6.5*u,3.6,(0,.10,.31))
class me(Shot):
    """it was me! He jumps up and throws both arms into the air"""
    grade=dict(exposure=.35,bloom=.14); cut=dict(shake=[(.60,5,.2)],dust=.6)
    def build(s): s.N=N=Night(1); N.front(); s.B=N.bear; N.beam(at=(0,.015,.20),r=.23,hand=(.24,.92,1.62)); N.ears(); s.cam.look((.05,1.30,.22),(0,0,.275),23.5,3.2,(0,.08,.3))
    def act(s,t):
        i=int(round(t*12)); B=s.B; z=k(t,(0,0.),(.25,0.),(.42,.062,'out'),(.59,0.,'in'),(1.40,0.),(1.52,.022,'out'),(1.64,0.,'in')); q=k(t,(0,0.),(.08,0.),(.25,1.),(.33,-.6),(.42,0.),(.58,0.),(.67,.8),(.84,0.),(1.4,0.),(1.64,.0),(1.7,.35),(1.84,0.)); a=k(t,(0,0.),(.17,-.08),(.25,-.10),(.42,1.,'over'),(2.65,1.)); w=rng('arms',i//1).normal(0,1,4)*k(t,(0,0.),(1.,0.),(1.3,1.),(2.65,2.6)); n=3.*max(0.,loud('b3',t-s.cue['b3']))
        B.root.location=(0,0,STANDZ+SAUCER+z-.014*q); B.root.scale=(1+.05*q,1+.05*q,1-.09*q); B.pose(head=(-13-5*a-n,0,0),armL=(on(-168*a,2),-6+40*a+w[0],0),armR=(on(-168*a,2),6-40*a+w[1],0),foreL=(-4*a+w[2],-14*a,0),foreR=(-4*a+w[3],14*a,0),legL=(89+4*(z>0),0,0),legR=(89+4*(z>0),0,0)); s.N.feet(up=max(0.,z))
class stop(Shot):
    """far up, the judge. For the first time the huge shoulders draw together"""
    grade=dict(exposure=.55,bloom=.18); cut=dict(zoom=(1.,1.06,.5,.38),dust=.6)
    def build(s):
        s.N=N=Night(.76,small=.52,slim=.84); N.C.hide('front'); s.G=G=judge(N,'stand',up=-.10,head=girl_head); s.arm(0.); G.settle(); N.behind(.82); N.hold(G,k=1.7,air=4.); G.head.face('M',lids=(1,1)); s.cam.look((.04,-1.55,.32),(.02,.85,2.60),18.5,None)
        faceless(G)      # the same judge as in the first shot
    def arm(s,x):
        """x: 0 the giant .. 1 a small somebody with shoulders at the ears"""
        G=s.G; m=lambda a,b:tuple(p+(q-p)*x for p,q in zip(a,b)); G.pose(hips=(6,0,0),spine=(12+6*x,0,0),chest=(12+9*x,0,0),neck=(-2+20*x,0,0)); G.pair(pad=(0,-7+11*x,0)); G.shift(armL=m((.050,-.012,.030),(-.010,-.010,.054)),armR=m((-.050,-.006,.030),(.010,-.010,.054)),padL=m((.052,-.012,.036),(-.030,-.004,.052)),padR=m((-.052,-.012,.036),(.030,-.004,.052)))
        G.reach('L',m((.42,-.36,.86),(.27,-.34,.80)),fingers=m((.45,-1,-.05),(.1,-1,-.25)),palm=(-1,-.4,-.1),elbow=m((1,.2,-.1),(.6,.3,-1)),at='root'); G.sleeve('L',.55-.25*x); G.reach('R',m((-.40,-.24,.62),(-.13,-.24,.66)),fingers=m((-.3,-1,.0),(.5,-1,.2)),palm=(-1,.2,-.1),elbow=m((1,.2,.1),(.7,.3,-1)),at='root')
    def act(s,t):
        x=k(t,(0,0.),(.25,0.),(.42,-.08),(.67,.72,'out'),(1.0,1.,'io'),(1.75,1.)); s.arm(on(x,20)); i=int(round(t*12)); q=rng('beam',i).normal(0,1,2)*k(t,(0,0.),(.4,0.),(.67,.016),(1.75,.008)); s.N.hold(s.G,k=1.7,air=4.,at=(q[0],q[1],.09))
