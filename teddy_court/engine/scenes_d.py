"""scenes_d.py - the dinosaur's hour and what comes of it: dino, bag, whose, case, whom, hand"""
from stage import *
from flow import flow
from court import floor
from dino import dino as saur
def hidden(*L): [setattr(o,'visible_camera',False) for o in L]; return L if len(L)>1 else L[0]
def swing(D,a):
    """the tie swings: a in degrees sideways, the end more than the knot"""
    D.pose(tie1=(0,.35*a,0),tie2=(0,.45*a,0),tie3=(0,.5*a,0))
class dino(Shot):
    """the charge! A monstrous shadow grows up the tower. Its owner is a small toy with a tie that is too long and an arm that is too short"""
    grade=dict(exposure=.45,bloom=.16); cut=dict(shake=[(1.40,8,.25)],dust=.6,labels=[dict(name='dino',t0=1.42,t1=3.6,x=.27,y=.17,w=.40)])
    def build(s):
        s.N=N=Night(1,bear_=False,place=False,slim=1.32); C=N.C; C.hide('gallery','chairs','front','crate','left','right','table',solid=True); N.saucer.location=(0,0,-9); s.D=saur(loc=(.0,.10,0),rot=(0,0,90),scale=.6); N.beam(k=.07,air=0.,at=(0,0,-3)); s.l=hidden(lamp('SPOT',(0,-.3,.03),(0,.6,1.),60.,WHITE,.003,120,.3)); h=(0,.1,.18); s.f=hidden(lamp('SPOT',(.30,-.50,.66),h,4.6,WHITE,.02,26,.7),lamp('AREA',(-.36,.36,.42),h,3.,'#a9bdff',.09),lamp('AREA',(.36,.34,.34),h,2.2,'#a9bdff',.09)); s.fe=[l.data.energy for l in s.f]; s.parts=[o for o in s.D.root.children_recursive if o.type!='EMPTY']
    def act(s,t):
        D=s.D; u=t-s.cue['p1']; o,w=lips('p1',u); g=k(t,(0,0.),(1.02,1.,'io'),(3.6,1.)); i=int(round(t*12)); roar=k(t,(0,.55),(.20,.85),(.42,.35),(.90,1.,'over'),(1.33,1.),(1.42,0.,'in'))
        q=poses(t,(0,dict(r=(0,0,90),s=(6,0,0),n=(4,0,0),h=(-2,0,0))),(.40,dict(s=(9,0,0),n=(8,0,0),h=(6,0,0))),(.95,dict(r=(0,0,90),s=(2,0,0),n=(-4,0,0),h=(-10,0,0)),'over'),(1.33,dict(r=(0,0,90))),(1.45,dict(r=(0,0,70),s=(2,0,0),n=(4,0,-10),h=(6,0,-14)),'over'),(1.70,dict(r=(0,0,56),s=(-3,0,-4),n=(-6,0,-12),h=(-8,-5,-18)),'over'),(2.24,dict(r=(0,0,56),h=(-10,-6,-16))),(2.42,dict(r=(0,0,66),s=(-9,0,6),n=(-6,0,0),h=(-6,0,-6))),(2.58,dict(r=(0,0,76),s=(19,0,0),n=(-2,0,0),h=(-22,0,0)),'over'),(3.05,dict(s=(19,0,0),h=(-22,0,0))),(3.22,dict(s=(25,0,0),n=(0,0,0),h=(-26,0,0))),(3.6,dict()))
        up=t<1.21; [setattr(o,'visible_camera',not up) for o in s.parts]      # the shadow is thrown by himself, out of sight, high up in front of the wall of quilts
        D.floor=1.02 if up else 0.; D.place(loc=(0,-.05,1.02) if up else (0,.10,0),rot=q['r']); D.pose(spine=q['s'],neck=q['n'],head=q['h'],jaw=(on(k(t,(1.45,15.),(2.45,15.),(2.55,30.))*o if t>1.40 else 46*roar,3),0,0),armL=(0,0,0),armR=(0,0,0),foreL=(0,0,0),foreR=(0,0,0),thumbL=(0,0,0),thumbR=(0,0,0)); swing(D,on(k(t,(0,0.),(1.33,0.),(1.45,14.,'out'),(1.62,-7.),(1.8,0.),(2.42,-6.),(2.58,20.,'out'),(2.8,-9.),(3.0,4.),(3.15,0.)),1))
        c=k(t,(0,0.),(1.54,0.),(1.75,1.,'over'),(1.92,.45),(2.09,1.),(2.28,1.),(2.42,0.)); p=k(t,(0,0.),(2.42,0.),(2.57,1.,'over'),(3.6,1.))
        if t<1.42: D.point('L',(.8,.1,.75),amount=.9*roar,curl=0.); D.point('R',(.8,.1,.45),amount=.9*roar,curl=0.)
        if c>0: M=D.root.matrix_world.translation; D.point('R',tuple(Vector(D.j['tie1'].matrix_world.translation)+Vector((.012,-.02,-.03-.02*c))),amount=c,curl=0.)
        if p>0: D.point('R',(1.2,-.02,.19),amount=p)
        D.face(lids=k(t,(0,.05),(1.33,.05),(1.45,1.,'snap'),(1.58,.42),(2.42,.45),(2.55,.12,'out'),(3.6,.2)),low=k(t,(0,0.),(1.4,0.),(1.6,.35),(2.4,.35),(2.55,0.)),frown=k(t,(0,.9),(1.4,.9),(1.6,.1),(2.4,.3),(2.55,.8)),liftR=k(t,(0,0.),(1.5,0.),(1.7,.9),(2.4,.7),(2.6,0.)),liftL=k(t,(0,0.),(1.7,-.2),(2.6,0.)),tilt=4); D.look((.0,-1.5,.35) if 1.42<=t<2.36 else (1.4,.05,.25))
        z=k(t,(0,0.),(1.08,0.),(1.33,1.,'io'),(3.6,1.)); d=.52-.36*g; s.l.location=(.03,-.05-d,1.02+.150) if up else (.02,-.23,.03); aim(s.l,(0,.6,1.25) if up else (0,.6,.8)); s.l.data.energy=34.+12*g if up else 7.
        for l,e in zip(s.f,s.fe): l.data.energy=e*(.06+.94*z)
        s.cam.look(k(z,(0,(-.02,-1.35,.12)),(1,(.027,-.49,.155)),ease='lin'),k(z,(0,(.02,.6,1.23)),(1,(.027,.1,.157)),ease='lin'),k(z,(0,27.),(1,27.),ease='lin'),4.,k(z,(0,(0,.6,1.0)),(1,(0,.04,.21)),ease='lin'))
def shutters(D):
    """wooden lids over the beads of the duck, with a painted line; scale 0: open, 1: shut"""
    from props_kit import painted; from props import GREEN; O=[]
    for q in 'RL':
        j=joint(D.j['eye'+q],(0,.0006,0),name='shut'+q); ball('lid',(.0078,.0062,.0078),painted('#c9bd9c',chip=.02,wear=.15,wood='#a47a50',scale=6.5),j,seg=30); a=np.radians(np.linspace(-72,72,24)); seam(np.stack([.0079*np.sin(a),-.0062*np.cos(a),-.0024-.0010*np.cos(a)],1),.0015,'#0d120d',j); O.append(j)
    return O
class bag(Shot):
    """exhibit one: a sock, inside out. The gallery cannot look"""
    grade=dict(exposure=.35,bloom=.18); cut=dict(vignette=.35,dust=.5,labels=[dict(name='e1',t0=-.57,t1=1.90,x=.5,y=.115,w=.62,rot=-2,big=True)])
    def build(s):
        import props; s.S=S=Sets(); world('#0a1022',.03); s.D=saur(loc=(0,.30,0),rot=(0,0,0)); s.B=props.bag(loc=(0,0,1.),drop=.45,clear=True,tag=(-.076,-.009,-.010)); s.B.peg.root.scale=(0,0,0); h=(0,.12,.38)
        s.la=hidden(lamp('SPOT',(-.35,-.75,1.05),(0,0,.40),24.,WHITE,.02,20,.8),lamp('SPOT',(.55,.10,.75),(0,.03,.40),14.,'#dfe8ff',.05,34,.9),lamp('SPOT',(-.55,.45,.75),(0,.12,.42),16.,'#a9bdff',.05,34,.9),lamp('AREA',(.12,-.55,.12),(0,.1,.38),.6,'#b9c6f0',.3)); film_=hidden(*[lamp('AREA',(x,-.80,.42),(0,0,.36),e,'#e6ecff',.05,sizey=.55) for x,e in((-.42,2.2),(.40,3.4))]); c=bpy.data.collections.new('film'); [c.objects.link(s.B.p[q]) for q in('front','back')]; [setattr(o.light_linking,'receiver_collection',c) for o in film_]; S.keep('bag')      # the last two: long soft reflections in the film, they touch nothing else
        world('#0a1022',.05); s.Q=Q=dict(duck=props.duck(loc=(-.085,.005,0),rot=(0,0,-12)),octopus=props.octopus(loc=(-.150,.27,.0),rot=(0,0,12)),robot=props.robot(loc=(.085,.30,.0),rot=(0,0,-8))); s.shut=shutters(Q['duck']); floor(); s.g=hidden(lamp('AREA',(-.75,.42,.62),(0,.03,.12),5.,'#a9bdff',.16),lamp('AREA',(.72,.46,.50),(.05,0,.12),4.,'#a9bdff',.16),lamp('SPOT',(-.25,-.80,.95),(0,.03,.12),24.,WHITE,.03,24,.8),lamp('SPOT',(.16,-.80,.26),(.095,-.03,.045),13.,WHITE,.03,13,.8),lamp('SPOT',(.30,-.60,.75),(-.150,.25,.09),13.,'#dfe6ff',.03,14,.8)); S.keep('gallery'); S.use('bag')
    def act(s,t):
        i=int(round(t*12)); S=s.S; u=t-s.cue['p2']; o,w=lips('p2',u); f=s.M['faint']
        if t<f-.01:
            S.use('bag'); D,B=s.D,s.B; y=k(t,(0,.62),(.75,-.02,'out'),(.95,.012),(1.12,0.),(3.05,0.)); sp=k(t,(0,-95.),(.9,-20.,'out'),(1.6,8.),(2.4,-5.),(3.05,3.)); sw=k(t,(0,0.),(.75,0.),(.9,5.),(1.1,-3.),(1.3,1.5),(1.5,0.)); B.root.location=(.0,.0,1.0+y-.055); B.pose(spin=(0,0,on(sp,1)),swing=(on(sw,2),0,0),hang=(on(-.6*sw,2),0,0),tag=(0,0,on(k(t,(0,20.),(.9,-14.),(1.2,8.),(1.5,0.)),1)))
            i_=min(i,8); r=(2.4,2.4,2.4,1.,.62,.32,.10,-.03,0.)[i_]; c=k(t,(0,0.),(1.60,0.),(1.95,1.,'io'),(3.05,1.)); e=k(t,(0,0.),(2.68,0.),(2.75,.55),(2.83,1.08),(2.92,1.),(3.05,1.))      # r: he rises behind the bag, c: he brings his eye close, e: "양말": he looks round the corner of the bag
            m=lambda a,b,d:a+(b-a)*c*(1-e)+(d-a)*e; D.floor=min(0.,-.34*r); D.place(loc=(m(.045,.030,.062),m(.285,.250,.262),.030-.34*r+.012*e),rot=(0,0,0)); D.pose(spine=(6*c*(1-e),0,0),neck=(4-2*c*(1-e),m(0,0,4),m(0,-2,-4)),head=(m(4,-1,2),m(0,6,10),m(0,-7,-22)),jaw=(on(k(t,(0,14.),(2.7,12.),(2.8,26.))*o,3),0,0)); B.pose(swing=(on(sw,2),2.6*e,0))
            D.face(lids=on(k(t,(0,.3),(1.6,.3),(1.95,.50),(2.68,.50),(2.75,.1),(2.83,-.14,'out'),(3.05,-.12)),24),low=k(t,(0,.1),(1.6,.1),(1.95,.4),(2.68,.4),(2.8,0.)),frown=k(t,(0,.5),(1.95,.8),(2.7,.8),(2.8,-.2)),lift=k(t,(0,0.),(2.7,-.1),(2.8,1.,'out')),liftL=k(t,(0,0.),(1.6,0.),(1.95,-.35),(2.7,-.35),(2.8,1.,'out')),tilt=5); D.j['browL'].location.z+=.020*e; D.j['browL'].location.y-=.016*e; D.look((.03,.0,.36) if e<.5 else (.02,-.5,.25)); z=1+.25*c+.75*e; D.j['eyeL'].scale=(z,z,z)
            s.cam.look((.0,-.86,.330),(.0,0,.330),19.8,10.,(0,.055,.37))      # the sock and the face behind it, both sharp
        else:
            S.use('gallery'); v=t-f; Q=s.Q; Q['duck'].faint(k(v,(0,.10),(.08,.22),(.45,.86,'lin'),(.70,1.,'lin')),side=1); Q['duck'].root.location.x=-.085-.050*k(v,(0,0.),(.28,0.),(.37,1.,'lin'),(.70,1.)); Q['duck'].root.location.z=-.007*k(v,(0,0.),(.28,0.),(.42,1.,'lin'),(.70,1.)); v>.25 and Q['duck'].look(turn=k(v,(.25,0.),(.42,-70.,'over'),(.70,-66.)),up=0,tilt=k(v,(.25,0.),(.36,8.),(.45,38.,'over'))); [setattr(o,'scale',(float(v>.25),)*3) for o in s.shut]; Q['octopus'].look(turn=6,up=k(v,(0,0.),(.10,0.),(.25,9.)),tilt=0); Q['octopus'].cover(k(v,(0,0.),(.08,-.05),(.33,1.,'over'),(.70,1.)),side=1); Q['robot'].look(turn=k(v,(0,0.),(.25,0.),(.36,16.,'over')),up=k(v,(0,0.),(.25,0.),(.36,-14.)),tilt=0); s.cam.look((.03,-.92,.20),(.0,.02,.105),24,8.,(0,-.075,.1))      # sharp where the duck's head comes to lie
class whose(Shot):
    """by the ears? noir: bars of light on his face, the lids sink, he looks at us"""
    grade=dict(exposure=.35,bloom=.16); cut=dict(vignette=.4,push=(.20,1.30,1.20,.74,.50))
    def build(s):
        world('#0a1022',.02); s.D=D=saur(rot=(0,0,16)); D.pose(neck=(-4,0,-8),head=(-2,0,-10))
        h=Vector((0,-.06,.40)); a=h+Vector((-.20,-.72,.42)); d=(h-a).normalized(); e=d.cross(Vector((.20,0,1))).normalized(); f=e.cross(d); s.key=hidden(lamp('SPOT',tuple(a),tuple(h),44.,WHITE,.004,34,.2)); m=plastic('#050505',.9)
        for i in range(-7,8): c=a+d*.42+f*(.0185*i+.0135); hidden(mesh('slat',[tuple(c+e*u*.3+f*v*.0050) for u,v in((-1,-1),(1,-1),(1,1),(-1,1))],[(0,1,2,3)],m,smooth=False))      # slats between lamp and face
        s.r=hidden(lamp('AREA',(.40,.42,.66),tuple(h),5.5,'#a9bdff',.12),lamp('AREA',(-.50,.36,.40),tuple(h),2.6,'#a9bdff',.12)); s.f=hidden(lamp('AREA',(.5,-.9,.3),tuple(h),.35,'#b9c6f0',.4))
        s.cam.look((.04,-.86,.285),(.012,0,.392),15.5,4.,(0,-.13,.40))
    def act(s,t):
        D=s.D; v=t-s.cue['p6']; o,w=lips('p6',v); a=k(t,(0,0.),(.17,0.),(.42,1.,'io'),(1.3,1.)); b=k(t,(0,0.),(.60,0.),(.72,1.,'over'),(1.3,1.))
        D.pose(neck=(-4-2*a,0,-8),head=(-2+5*a,9*a+5*b,-10-2*a),jaw=(on(15*o,4),0,0)); D.face(lids=on(.24+.27*a,24),low=.25*a,frown=.35-.2*b,liftR=.75*b,liftL=-.2*b,tilt=5); D.look((.04,-.86,.285),amount=a)
class case(Shot):
    """THAT CHILD! a prosecutor in his great hour. Behind him the gallery looks round for it"""
    grade=dict(exposure=.35,bloom=.16); cut=dict(shake=[(1.50,9,.3)],dust=.6,zoom=(1.,1.05,.5,.45))
    def build(s):
        import props; s.N=N=Night(1,bear_=False,place=False); N.front(); C=N.C; C.hide('gallery','chairs','crate',solid=True); N.saucer.location=(0,0,-9)
        s.D=D=saur(loc=(.0,.10,0),rot=(0,0,180)); y=-.42; s.Q=dict(octopus=props.octopus(loc=(.335,y-.02,.07),rot=(0,0,170)),duck=props.duck(loc=(-.27,y+.08,.02),rot=(0,0,205)),robot=props.robot(loc=(-.20,y-.12,.05),rot=(0,0,184)),whale=props.whale(loc=(.215,y+.13,.0),rot=(0,0,165)))
        N.beam(at=(0,.10,.24),r=.27,hand=(.36,.86,1.62),k=.9,air=0.); s.g=hidden(lamp('AREA',(-.75,-.75,.75),(0,y,.12),5.,'#a9bdff',.2),lamp('AREA',(.75,-.70,.62),(0,y,.12),5.,'#a9bdff',.2),lamp('AREA',(.2,.55,.75),(0,y,.12),1.1,'#dfe6ff',.3)); s.cam.look((.04,.80,.085),(.0,0,.278),35,2.8,(0,.20,.36))
    def act(s,t):
        i=int(round(t*12)); D=s.D; u=t-s.cue['p9']; o,w=lips('p9',u); eye=(.04,.80,.085)
        q=poses(t,(0,dict(r=(0,0,38),s=(3,0,6),n=(4,0,10),h=(8,0,14))),(.33,dict(r=(0,0,38))),(1.10,dict(r=(0,0,30),s=(-3,0,4),n=(-2,0,4),h=(-2,-5,8))),(1.36,dict(r=(0,0,24),s=(-9,0,-6),n=(-8,0,0),h=(-10,0,0))),(1.52,dict(r=(0,0,-4),s=(15,0,8),n=(2,0,0),h=(-14,0,0)),'over'),(2.30,dict(s=(13,0,8),h=(-13,0,0))),(2.50,dict(r=(0,0,2),s=(-5,0,0),n=(-2,0,-10),h=(-4,0,-20))),(2.80,dict(n=(-2,0,8),h=(-4,0,18))),(2.98,dict(s=(6,5,4),n=(4,3,0),h=(6,3,0))),(3.12,dict(s=(-7,-9,-6),n=(-4,-8,0),h=(-8,-9,8)),'over'),(3.85,dict()))
        D.place(rot=(0,0,180+q['r'][2])); D.pose(spine=q['s'],neck=q['n'],head=q['h'],jaw=(on(k(t,(0,20.),(1.4,20.),(1.5,33.),(2.35,33.),(2.42,24.))*o,3),0,0)); swing(D,on(k(t,(0,0.),(1.36,-6.),(1.52,34.,'out'),(1.75,-24.),(2.0,14.),(2.25,-7.),(2.5,0.),(2.98,0.),(3.12,20.,'out'),(3.35,-13.),(3.6,6.),(3.85,0.)),1))
        p=k(t,(0,0.),(1.33,0.),(1.50,1.,'over'),(2.36,1.),(2.55,0.),(3.85,0.)); r=k(t,(0,0.),(2.98,0.),(3.12,1.,'over'),(3.85,1.)); D.pose(armL=(0,0,0),armR=(0,0,0),foreL=(0,0,0),foreR=(0,0,0),thumbL=(0,0,0),thumbR=(0,0,0))
        if p>0: D.point('R',(.10,.80,.22),amount=p); D.point('L',(-.45,.60,.26),amount=.8*p)
        if r>0: D.point('L',(-.72,.26,1.25),amount=r,curl=0.)
        D.face(lids=k(t,(0,.45),(1.1,.42),(1.36,.5),(1.50,.06,'out'),(2.36,.1),(2.55,.32),(3.0,.32),(3.12,.08,'out')),low=k(t,(0,.35),(1.3,.35),(1.5,0.)),frown=k(t,(0,.5),(1.36,.8),(1.5,.9),(2.36,.9),(2.55,.4)),liftL=k(t,(0,0.),(.6,.7),(1.36,-.3),(1.5,.4),(2.4,.2),(2.6,.8)),liftR=k(t,(0,0.),(1.36,-.3),(1.5,.4),(2.4,.2),(3.12,.8)),tilt=5); D.look(eye if t<2.45 else (-.5+1.*k(t,(2.5,0.),(2.8,1.)),.9,.3) if t<2.98 else (0,1.2,.6))
        Q=s.Q; f=lambda t0,*a:k(t,*[(t0+x if x>0 else 0,v,'over') for x,v in a])      # one after the other they look round for the child
        Q['duck'].look(turn=f(1.62,(0,0.),(.0,0.),(.17,60.),(.66,60.),(.84,-55.),(1.5,-55.)),up=5,tilt=0); Q['octopus'].look(turn=f(1.80,(0,0.),(.0,0.),(.2,-42.),(.75,-42.),(.95,46.)),up=0,tilt=f(1.80,(0,0.),(.0,0.),(.2,-8.),(.75,-8.),(.95,8.))); Q['robot'].look(turn=f(1.70,(0,0.),(.0,0.),(.25,-70.),(.6,-70.),(.85,75.),(1.35,75.),(1.6,0.)),up=0,tilt=0); Q['whale'].look(turn=f(1.92,(0,0.),(.0,0.),(.25,24.),(.8,24.),(1.05,-24.)),up=0,tilt=0)
def child(pose='chin',**k):
    """the judge as she really is: a girl of seven with her father's coat, her mother's scarf over her head and a torch under her chin. The origin is .395 under her seat"""
    from girl_body import girl; G=girl(lambda p:girl_head(p,flat=True),**k); G.take(pose); hold_torch(G,down=False); j=joint(name='bench'); solid('bench',sdf.rounded_box((.34,.19,.013),.006,(0,-.215,.6)),mat('wood','#4a3626',scale=2.,tone=.4),.006,j); solid('bench',sdf.rounded_box((.325,.010,.235),.005,(0,-.385,.355)),mat('wood','#4a3626',scale=2.,tone=.4),.005,j); G.around(('table',(-.34,-.405,.587),(.34,-.025,.613),.012)); [setattr(G.head.p[q],'hide_render',True) for q in('neck','neckfuzz')]; return G      # the neck of the body is enough: under her chin the second one looked like a tube in a tube
class whom(Shot):
    """for whom do you take the blame? (a) the long look (b) the light leaves the bear and climbs the tower (c) a small mouth"""
    grade=dict(exposure=.45,bloom=.18); cut=dict(vignette=.35,dust=.5,push=(3.15,4.35,1.08,.5,.41),dusk=(3.14,.29,.41,.435,.18,.37,(1.18,1.22,1.34)))
    def build(s):
        s.S=S=Sets(); world('#0a1022',.02); s.D=saur(loc=(-.45,.15,0),rot=(0,0,66)); s.b0=bear(rot=(0,0,180),**FUR); s.b0.pose(**{**STAND,**s.UP}); s.b0.root.location=(0,0,STANDZ+SAUCER); h=Vector((-.42,.13,.38))
        s.l0=hidden(lamp('AREA',(-.13,.02,.10),tuple(h),1.5,'#fff4e6',.14),lamp('SPOT',(.16,.30,1.0),tuple(h+Vector((0,0,.03))),46.,WHITE,.03,30,.6),lamp('AREA',(-.95,.30,.72),tuple(h),7.,'#a9bdff',.14),lamp('SPOT',(-.25,.80,1.2),(.03,0,.30),34.,WHITE,.03,20,.4)); S.keep('look')
        s.N=N=Night(.76,small=.52,slim=.84); N.C.hide('front'); bpy.context.view_layer.update(); N.bear.pose(**s.UP); s.B=N.bear; s.p=tuple(N.bear.root.location); s.d=saur(loc=(-.234,.078,0),rot=(0,0,66),scale=.52); s.d.pose(spine=(3,0,0),neck=(2,0,0),head=(5,-8,0),jaw=(0,0,0)); s.d.face(lids=.27,low=.3,frown=-.9,lift=.4,tilt=-8); s.dl=hidden(lamp('SPOT',(.12,-.55,.75),(-.234,.078,.17),1.,WHITE,.03,24,.7),lamp('AREA',(-.75,.35,.50),(-.234,.078,.2),1.,'#a9bdff',.10)); s.top=N.C.seat.matrix_world.translation.z; s.J=J=judge(N,'stand',up=-.10,head=girl_head); J.pose(hips=(6,0,0),spine=(12,0,0),chest=(12,0,0),neck=(-2,0,0)); J.reach('L',(.36,-.40,.80),fingers=(.2,-1,-.05),palm=(-1,-.4,-.1),elbow=(1,.2,-.5),at='root'); J.sleeve('L',.55); J.reach('R',(-.30,-.30,.52),fingers=(-.3,-1,.0),palm=(-1,.2,-.1),elbow=(1,.2,-.4),at='root'); J.settle(); J.head.face('M',lids=(1,1)); faceless(J); N.behind(.82); S.keep('tower')
        world('#0a1022',.02); s.G=G=child(); G.settle(); [setattr(o,'hide_render',True) for o in [*G.torch.root.children_recursive,G.head.p['neck'],G.head.p['neckfuzz']]]; s.sc=G.g['scarf']['S'].all(); bpy.context.view_layer.update(); m=s.m=G.head.root.matrix_world@Vector((0,-.10,MOUTH)); s.disc=hidden(lamp('SPOT',tuple(m+Vector((.03,-1.0,-.05))),tuple(m+Vector((0,0,s.DOWN))),13.,WHITE,.003,2*math.degrees(math.atan(s.DISC/1.0)),.05)); S.keep('mouth'); S.use('look')
    DISC,DOWN,SX,SY=.076,-.011,.63,-.060      # the disc of light on the mouth; the scarf is drawn closer round the face for this one picture
    UP=dict(armL=(-168,34,0),armR=(-168,-34,0),foreL=(-4,-14,0),foreR=(-4,14,0))
    def act(s,t):
        i=int(round(t*12)); S=s.S
        if t<s.M['leave']-.01:
            S.use('look'); D=s.D; o,w=lips('p7',t-s.cue['p7']); a=k(t,(0,0.),(.08,0.),(.42,1.,'io'),(1.3,1.)); D.pose(spine=(-4+7*a,0,0),neck=(-3+5*a,0,0),head=(-7+12*a,-8*a,0),jaw=(on(7*o,3),0,0)); D.face(lids=on(.10+.17*a,24),low=.30*a,frown=.7-1.6*a,lift=.25+.15*a,tilt=5-13*a); D.look((0,-.03,.33)); r=k(t,(0,1.),(.17,1.),(.75,0.,'io')); D.pose(armL=(0,0,0),foreL=(0,0,0),thumbL=(0,0,0))
            if r>0: D.point('L',(-.10,.60,1.25),amount=r,curl=0.)
            s.b0.pose(head=(-16,0,18)); s.cam.look((.235,-.325,.315),(-.45,.15,.352),20,2.8,(-.36,.12,.40))
        elif t<s.M['mouth']-.01:
            S.use('tower'); N=s.N; u=t-1.30; y=s.top; q=k(t,(1.30,0.),(1.42,0.),(1.95,1.,'io')); c=k(t,(1.95,0.),(2.25,.10,'in'),(2.83,.93,'lin'),(3.0,1.,'out')); p=(0,.015*.52+.50*q,.17*.52*(1-q)) if c<=0 else (0,.60+.10*c,(y+.10)*c)
            H=N.hand; f=k(t,(1.42,0.),(2.2,1.)); hand=(H[0]*(1-f)-.18*f,H[1]*(1-f)-.95*f,H[2]*(1-f)+(p[2]+1.45-1.05*c)*f); N.beam(at=p,r=.205*.52*(1+.9*q),hand=hand,k=1.7,air=4.*max(0.,1-3*(t-1.38)) if t>1.38 else 4.)
            for o,v in zip(s.dl,(12.,4.)): o.data.energy=v*(1-.93*on(k(t,(1.42,0.),(2.08,1.)),12))      # the prosecutor: the light leaves him behind while his voice climbs with it
            j=k(t,(2.02,0.),(2.10,.4),(2.18,1.,'out'),(2.30,0.,'in')); a=k(t,(2.02,0.),(2.10,0.),(2.30,1.,'lin')); s.B.root.location=(s.p[0],s.p[1]+.10*a,s.p[2]+.035*j-.0165*a); s.B.pose(head=(-10-12*q,0,0),**s.UP)
            s.cam.look((-.05*(1-c),-1.12-.25*c,.17+.75*y*c),(0,.10+.5*c,.33+(y+.10)*c),36-4*c,5.,(0,.6*q,.2+y*c))
        else:
            S.use('mouth'); mouth(s,'p7',t-s.cue['p7'],s.G); [(setattr(o.scale,'x',s.SX),setattr(o.location,'y',s.SY)) for o in s.sc]; m=s.m; s.disc.data.spot_size=2*math.atan(s.DISC); s.cam.look(tuple(m+Vector((.0,-1.05,-.02))),tuple(m+Vector((0,0,s.DOWN-.030))),2*math.degrees(math.atan(s.DISC/.6/1.05)),6.,tuple(m))
MOUTH=.068
def under(G,k=1.):
    """the light of the torch under her chin, a cold rim from behind that draws the huge shoulders, black all around"""
    bpy.context.view_layer.update(); a,d=G.torch.lens(); h=G.head.root.matrix_world.translation; a,d=Vector(a),Vector(d); p=lambda x,y,z:tuple(h+Vector((x,y,z)))
    return hidden(lamp('SPOT',tuple(a+d*.02),p(0,-.05,.16),.80*k,WHITE,.03,110,.9),lamp('POINT',tuple(a+d*.03+Vector((0,-.05,.0))),(0,0,0),.55*k,WHITE,.04),lamp('AREA',p(.62,.50,.42),p(.05,0,-.02),26.*k,'#a9bdff',.16),lamp('AREA',p(-.62,.50,.42),p(-.05,0,-.02),26.*k,'#a9bdff',.16),lamp('AREA',p(.1,-1.3,-.25),p(0,0,-.1),2.4*k,'#e6ebff',.5),lamp('SPOT',p(-.42,-1.05,.05),p(-.21,-.03,.22),7.*k,WHITE,.04,15,.7))
def mouth(s,line,u,G,**k):
    o,w=lips(line,u); G.head.say(on(o,5),on(w,3),**k)
@flow
class hand(Shot):
    """the judge is a child. Her hand goes up as in school"""
    grade=dict(exposure=.45,bloom=.18); cut=dict(vignette=.35)
    def build(s): world('#0a1022',.02); s.G=G=child(); G.settle(); s.p0=G.state(); G.take('me'); G.reach('R',(-.196,-.075,.985),elbow=(1,-.5,.1),fingers=(-.06,-.05,1),palm=(0,-1,0),at='root'); G.hand('L','hold'); s.p1=G.state(); G.set(s.p0); G.hand('R','relaxed'); s.lm=under(G); s.h0=G.head.root.matrix_world.translation.copy(); s.n0=math.degrees(G.j['neck'].rotation_euler[0])
    def act(s,t):
        G=s.G; a=k(t,(0,0.),(1.0,0.),(1.75,1.,'io'),(3.7,1.)); G.tween(s.p0,s.p1,on(a,16)); G.hand('R','relaxed' if a<.5 else 'flat'); d=k(t,(0,0.),(.42,0.),(.58,1.,'io'),(.92,1.),(1.17,0.,'io')); w=k(t,(0,0.),(.42,.25),(.67,1.),(3.7,1.)); b=1. if .34<t<.46 or 2.42<t<2.54 else 0.; G.pose(neck=(s.n0+5*d-3*k(t,(0,0.),(1.0,0.),(1.6,1.,'io')),0,0)); mouth(s,'g1',t-s.cue['g1'],G,gaze=(-.10*d,-.75*d),brow=(.15*w,.55*w),lids=(max(b,.10*d),)*2,mood=-.25*w); h=s.h0; s.cam.look((0,h.y-1.25,h.z+.06),(0,h.y,h.z+.015),27.,4.,(0,h.y-.10,h.z+.1))
