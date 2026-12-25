"""scenes_m.py - the morning after: morning, the last laugh and the last picture"""
from stage import *
from scenes_d import hidden
from labels import care_label
SENTENCE=('이 영상은','생성형 AI','기반으로','만들어졌습니다')      # four short rows: the letters become a quarter bigger than in three
CUT=dict(top=41/12,mother=68/12,girl=90/12,squeak=106/12,label=113/12)      # the cuts inside the shot
def mug(parent=None,loc=(0,0,0),rot=(0,0,0)):
    """a big coffee cup, cream enamel with a dark green rim like the saucer. The origin is the middle of its body, the handle points to -X"""
    j=joint(parent,loc,rot,'mug'); cream=plastic('#ece4d0',.28,.4,'mug'); rim=plastic('#2f4a3e',.3,.3,'mugrim'); r=.0390; lathe('mug',[(-.045,.0005),(-.045,.031),(-.042,.0365),(-.035,r),(.040,r+.001),(.0455,r+.0012),(.0465,r),(.0455,r-.0022),(.030,r-.003),(.030,.0005)],cream,j,seg=60)
    a=np.linspace(0,2*np.pi,73)[:-1]; tube('mugrim',np.stack([(r+.0002)*np.cos(a),(r+.0002)*np.sin(a),np.full(72,.0462)],1),.0019,rim,j,seg=8,closed=True); t=np.linspace(-1.35,1.35,24); tube('handle',np.stack([-r-.022*np.cos(t)+.006,0*t,.026*np.sin(t)],1),.0052,cream,j,seg=10)
    ball('coffee',(r-.0035,r-.0035,.0008),plastic('#3a2114',.12,.5,'coffee'),j,(0,0,.036)); return j
class morning(Shot):
    """the same court in the sun: the bear is the judge, the father is the accused"""
    grade=dict(exposure=.2,bloom=.10); cut=dict(vignette=.18,labels=[dict(name='dad',t0=3.50,t1=5.60,x=.22,y=.15,w=.36)])
    TILT,HATZ,HATS=42.,-.075,1.5      # the sock on his head: how far it has slid onto the forehead, how deep it sits, how big it is
    def build(s):
        import props; from girl_body import girl; from parents_body import father,mother; from heads_parents import father_head,mother_head
        s.S=S=Sets(); s.C=C=court(); C.grow(0); C.light(noir=0.,morning=1.); C.hide('torch',solid=True); C.slit(.62,.30); bpy.context.view_layer.update()
        s.top=C.desk.matrix_world.translation.copy(); s.seat=C.seat.matrix_world.translation.copy(); d=s.top; z=s.seat.z
        s.B=B=bear(loc=(0,d.y-.03,d.z),**FUR); B.pose(**SIT)
        s.G=G=girl(girl_head,loc=(0,s.seat.y,z-.395),coat=False,scarf=False); G.around(('floor',0.),('box',(-.40,.70,z-.30),(.40,1.33,z-.004),.05),('table',(d.x-.30,d.y-.19,d.z-.02),(d.x+.30,d.y+.19,d.z),.012)); G.head.hair(wild=1.); s.H=props.hammer(); s.girl(0.); G.settle()
        s.F=F=father(father_head,loc=(0,-.24,0)); s.K=props.sock('hat',parent=F.head.root); s.hat(); s.lie()
        s.tag=care_label(SENTENCE,parent=s.K.root,h=15.,color='#120d0a'); s.tag.scale=(.185,)*3; b=next(o for o in s.tag.children_recursive if o.name.startswith('letters')).data.materials[0].node_tree.nodes['Principled BSDF'].inputs; b['Sheen Weight'].default_value=0.; b['Specular IOR Level'].default_value=.12; s.tag.location=(.002,-.0755,.1155); s.tag.rotation_euler=(math.radians(-34),0,math.radians(3))
        s.M_=M=mother(mother_head,loc=(.0,-1.34,0),rot=(0,0,180)); s.cup=mug(); s.mum()
        s.lamps=[(n,hidden(lamp(*a)),a[3]) for n,*a in ((('top',),'SPOT',(-.25,-.25,1.40),(.02,.32,.10),110.,'#fff0d6',.010,25,.05),(('wide',),'SPOT',(-.42,-.50,1.40),(.02,.92,1.27),46.,'#fff0d6',.02,21,.4),(('label',),'AREA',(-.35,.05,.75),(0,.44,.28),2.6,'#fff4e4',.12),
            (('mother',),'AREA',(.35,.10,.55),(0,-1.3,1.2),9.,'#ffe9cf',.5),(('mother',),'AREA',(-.75,-2.2,2.0),(0,-1.3,1.35),46.,'#fff0d6',.3),(('mother',),'AREA',(.9,-3.0,.5),(.1,-5.,1.4),130.,'#ffe6bd',.8),
            (('girl',),'SPOT',(-.75,-.75,1.95),(.02,.92,1.36),120.,'#fff0d6',.02,16,.25),(('girl',),'AREA',(.45,-.1,1.15),(0,.95,1.36),2.2,'#d5e0fa',.4))]
        S.keep('tent'); S.use('tent')
    # ---- the people
    def lie(s,up=0.,head=12.,roll=0.):
        """the father flat on his back. up: 0..1 one arm is lifted by five centimetres; head: he tries to raise it"""
        F=s.F; F.lie(head=head,arms=18,apart=10,turn_=(24,34)); F.pose(neck=(head,0,roll),armL=(5-9*up,-18,0),foreL=(-6-10*up,0,30))
    def hat(s,flat=0.,tilt=None,z=None,size=None):
        """the sock on the father's head; flat 0..1: hit by the hammer"""
        a=math.radians(s.TILT if tilt is None else tilt); z=s.HATZ if z is None else z; q=size or s.HATS; r=s.K.root; r.rotation_euler=(a,0,math.radians(-6)); r.location=Vector((0,.006,.198))+Matrix.Rotation(a,3,'X')@Vector((0,0,z)); r.scale=(q*(1+.10*flat),q*(1+.05*flat),q*(1-.45*flat)); r.location+=Matrix.Rotation(a,3,'X')@Vector((0,0,.105*q*.45*flat))      # the cuff stays where it is
    def strike(s,a,at=(.015,.525,.335)):
        """she kneels beside him, only her arm is in the picture. a: degrees that the hammer is still raised, 0 = it lies on the sock; at: middle of its head then"""
        G=s.G; G.take('kneel'); r=G.root; r.location=(-.36,.64,.15); r.rotation_euler=(0,0,math.radians(90)); q=math.radians(a); c,z=math.cos(q),math.sin(q); W=Vector(at)+Vector((-.168-.02*z,0,.11*z)); T=W.copy(); G.hand('R','hold')
        for _ in range(3): d=T-r.location; G.reach('R',(d.y,-d.x,d.z),fingers=(0,-z,-c),palm=(-1,0,0),elbow=(.7,1,.5),at='root'); bpy.context.view_layer.update(); T+=W-G.j['gripR'].matrix_world.translation
        s.H.root.matrix_world=G.j['gripR'].matrix_world@Matrix.Rotation(math.radians(90),4,'X')
    def girl(s,x,nod=0.,hammer=0.):
        """x -1: only her hair can be seen, 0: eyes and hair (from below) .. 1: her chin on the head of the bear. nod: she makes the bear speak; hammer: 0 on the table .. 1 raised beside her head"""
        G,B=s.G,s.B; G.take('sit'); G.root.location=(0,s.seat.y,s.seat.z-.395); G.root.rotation_euler=(0,0,0); m=((1,'L'),(-1,'R')); G.shift(hips=(0,.020-.045*x,.160+(.010 if x>0 else .085)*x)); G.pose(hips=(2,0,0),spine=(5+2*x,0,0),chest=(6,0,0),neck=(6+4*x,0,0)); [G.tread(a,(.062*g,.205,.428),knee=(.1,-1,-.6),toes=(-.1,1,-.05),sole=(0,.05,1),at='root') for g,a in m]
        B.pose(head=(8+9*nod,0,-4),hips=(5*nod,0,0)); B.root.location=(0,s.top.y-.03,s.top.z+.010*max(0,nod)); bpy.context.view_layer.update(); G.clasp(B,half=.085,high=.10,sides='LR' if hammer<=0 else 'L')
        if hammer<=0: s.H.root.matrix_world=Matrix.Translation((-.17,s.top.y-.02,s.top.z+.0385))@Matrix.Rotation(math.radians(12),4,'Z')@Matrix.Rotation(math.radians(90),4,'X')
        else: G.hand('R','hold'); G.reach('R',(-.200,-.215,.60+.29*hammer),fingers=(-.2,-.9,.3),palm=(-1,.2,-.1),elbow=(1,.1,-.5),at='root'); bpy.context.view_layer.update(); s.H.root.matrix_world=G.j['gripR'].matrix_world@Matrix.Rotation(math.radians(90),4,'X')
    def mum(s,sip=0.,roll=0.):
        """the mother in the opening, bent forward a little, the cup in her right hand; sip 0..1"""
        M=s.M_; M.rest_pose(); M.pose(hips=(10,0,0),spine=(8,0,0),chest=(6,0,0)); up=sip; M.grasp('R',(-.055+.008*up,-.33+.02*up,1.07+.112*up),fingers=(.75,-.65,.05),thumb=(0,.1,1),kind='hold',bow=(-.5,.1,-1)); M.pose(armL=(-6,-10,0),foreL=(-22,0,20)); M.look((0,-1.5,.35),amount=.9,roll=roll)
        bpy.context.view_layer.update(); s.cup.matrix_world=M.j['gripR'].matrix_world@Matrix.Rotation(math.radians(90),4,'X')@Matrix.Translation((.045,0,0))
    def light(s,now):
        """the sun is one lamp for the whole room; for the near pictures a gaffer helps with a warm patch, as on every film set"""
        L=s.C.L; L['sun'][0].data.energy=L['sun'][1]*dict(squeak=.70,label=.72).get(now,1.)
        for n,o,e in s.lamps: o.data.energy=e; o.hide_render=now not in n
    def act(s,t):
        C=s.C; D=s.M['drop']; now=[n for n in ('wide','top','mother','girl','squeak','label') if t>=CUT.get(n,0)-.01][-1]; F,G,M=s.F,s.G,s.M_; look=s.cam.look
        M.show(now=='mother'); [setattr(q,'hide_render',now!='mother') for q in [s.cup,*s.cup.children_recursive]]
        (C.hide if now=='top' else C.show)('roof','rack'); C.tent.j.scale=C.rack.scale=(1.1,1,1.26) if now=='girl' else (1,1,1); s.H.squash(-1,0.); s.light(now)      # after C.show, which sets all lamps of the court again
        if now in('wide','top','mother','girl'): s.hat()
        if now in('mother','girl'): s.lie(); F.head.face('M',lids=(.3,.3))      # whoever is not in the picture has a fixed pose too: the same time must always give the same stage
        if now=='mother': s.girl(0.)
        if now!='girl': G.head.face('M')
        if now=='wide':      # the bear speaks because she nods him. The feet in the foreground hear their name; the head tries, and falls back
            n=k(t,(0,-.2),(.75,-.2),(.92,-.9),(1.08,1.),(1.25,.2),(1.33,-.4),(1.50,1.1),(1.75,.1),(2.0,-.8),(2.25,1.2),(2.5,.1)); s.girl(0.,nod=on(n,6)); G.head.face('M',lids=(.05,.05) if not 1.9<=t<2.05 else (1,1),gaze=(0,-.7),brow=(.2,-.5))
            s.lie(head=k(t,(0,12.),(2.92,12.),(3.17,40.,'out'),(3.25,38.),(3.34,11.,'in'))); c=k(t,(0,0.),(1.58,0.),(1.75,1.,'over'),(1.92,1.),(2.08,0.)); F.pose(**{f'toe{i}R':(on(34*c,.2),0,0) for i in range(1,6)}); F.head.face('M',lids=(.45,.45) if t<2.9 else (.1,.25),brow=(.5,.5),gaze=(0,.8))
            z=k(t,(0,0.),(D,0.),(D+.62,1.,'io')); look(k(z,(0,(-.06,-2.0,.15)),(1,(0,-2.08,.72)),ease='lin'),k(z,(0,(0,.35,.73)),(1,(0,.1,.11)),ease='lin'),k(z,(0,42.),(1,38.),ease='lin'),5.6,k(z,(0,(0,.6,.8)),(1,(0,-.2,.16)),ease='lin'))
        elif now=='top':      # seen from above he stands: the picture has done for him what he could not
            v=t-s.cue['f7']; o,w=lips('f7',v); s.girl(0.); s.lie(up=k(t,(3.4,0.),(5.18,0.),(5.36,1.7,'out'),(5.42,1.7),(5.50,0.,'in'))); F.head.say(on(o,5),on(w,3),lids=(1,1) if 4.25<=t<4.4 or 5.50<=t else (.12,.22),gaze=(0,1.) if t<4.4 or t>5.2 else (0,.2),brow=(.7,.6) if t>4.4 else (.2,.4)); look((0,-.21,2.05),(0,-.16,0),38.5,5.6,(0,.45,.2))
        elif now=='mother':      # the prosecutor of the morning
            o,w=lips('m5',t-s.cue['m5']); p=k(t,(5.6,0.),(6.38,0.),(6.55,1.,'io'),(6.72,1.),(6.90,0.,'io')); b=k(t,(5.6,0.),(6.85,0.),(7.05,1.,'over')); s.mum(sip=on(p,6),roll=on(6*b,1)); M.head.say(on(o,5) if p<.3 else 0.,on(w,3),lids=(.2,.2) if p<.5 else (.7,.7),brow=((.2+.6*b,0),(.2,0)),smirk=.7*b,gaze=(0,-.5)); look((.05,.15,.66),(.02,-1.25,1.21),20.5,4.,(0,-1.25,1.25))
        elif now=='girl':      # she comes out from behind the judge: the first small smile
            x=k(t,(7.5,-1.25),(7.67,-1.25),(8.0,1.,'over')); q=k(t,(8.0,0.),(8.25,0.),(8.55,1.)); h=k(t,(8.0,0.),(8.50,0.),(8.75,1.,'over')); s.girl(on(x,12),nod=on(.35*max(0,x),6),hammer=on(h,8)); G.head.face('M',mood=on(q,4),lids=(1,1) if 8.08<=t<8.2 else (.12-.05*q,.12-.05*q),brow=(.4*q,0),gaze=(.05,-.75),blush=.5+.2*q); look((.05,-.42,1.40),(.0,1.0,1.375),17.5,3.2,(0,.90,1.42))
        elif now=='squeak':
            a=k(t,(8.83,52.),(8.92,60.),(9.0,46.),(9.085,14.),(9.16,0.),(9.26,0.),(9.34,9.),(9.42,14.)); v=k(t,(9.08,0.),(9.16,1.),(9.25,.8),(9.34,.1),(9.42,0.)); s.lie(); s.hat(flat=v); s.strike(a); s.H.squash(-1,v); sh=v>.3
            F.head.face('M',lids=(1,1) if sh else (-.15,-.15),gaze=(-.2,1.),brow=(-.6,-.3) if sh else (.6,.3),mood=-.2*v); look((-.02,-.20,.58),(-.02,.56,.22),25,4.,(0,.45,.22))
        else:      # the sentence. Nothing moves any more
            s.hat(); s.lie(); s.strike(75.); F.head.face('M',lids=(.35,.35),gaze=(0,1.)); bpy.context.view_layer.update(); m=s.tag.matrix_world; c=m@Vector((0,0,0)); R=m.to_3x3().normalized(); n,u=R@Vector((0,-1,0)),R@Vector((0,0,1)); d=s.tag['w']*m.to_scale().x/.93/2/math.tan(math.radians(9)); s.cam.look(tuple(c+n*d-u*.0012),tuple(c-u*.0012),18,22.,tuple(c))
            o=s.cam.o; Q=Matrix((R@Vector((1,0,0)),u,n)).transposed(); o.rotation_quaternion=Q.to_quaternion()@Quaternion((0,0,1),math.radians(1.5))      # square to the label, a breath of a tilt
