"""scenes_m.py - the morning after: morning, the last laugh and the last picture"""
from stage import *
from scenes_d import hidden
from labels import care_label,nametag; from court import smooth; from girl_body import set_points; from props_kit import turned,round_profile
SENTENCE=('이 영상은','생성형 AI','기반으로','만들어졌습니다')      # four short rows: the letters become a quarter bigger than in three
CUT=dict(top=41/12,mother=68/12,girl=90/12,squeak=106/12,label=119/12)      # the cuts inside the shot
def mug(parent=None,loc=(0,0,0),rot=(0,0,0)):
    """a big coffee cup, cream enamel with a dark green rim like the saucer. The origin is the middle of its body, the handle points to -X"""
    j=joint(parent,loc,rot,'mug'); cream=plastic('#ece4d0',.28,.4,'mug'); rim=plastic('#2f4a3e',.3,.3,'mugrim'); r=.0390; turned('mug',round_profile([(0,-.045),(.031,-.045),(.0365,-.042),(r,-.035),(r+.001,.040),(r+.0012,.0455),(r,.0465),(r-.0022,.0455),(r-.003,.030),(r-.003,-.036),(.030,-.040),(0,-.040)],.002),cream,j,seg=72)
    a=np.linspace(0,2*np.pi,73)[:-1]; tube('mugrim',np.stack([(r+.0002)*np.cos(a),(r+.0002)*np.sin(a),np.full(72,.0462)],1),.0019,rim,j,seg=8,closed=True); t=np.linspace(-1.35,1.35,24); tube('handle',np.stack([-r-.022*np.cos(t)+.006,0*t,.026*np.sin(t)],1),.0052,cream,j,seg=10)
    ball('coffee',(r-.0035,r-.0035,.0008),plastic('#3a2114',.12,.5,'coffee'),j,(0,0,.036)); return j
def empty_pack(loc=(0,0,0),rot=(0,0,0),hook=(0,.02,.34)):
    """the sky-blue backpack, unpacked: flat, and the front hangs down like a lower lip, so that one sees that nothing is in it any more. It hangs by its left strap at the point `hook` of the world"""
    import props; B=props.backpack('standing',loc=loc,rot=rot); it=B.p['body'].parent; bpy.context.view_layer.update(); W=it.matrix_world.inverted()
    for o in it.children_recursive:
        if o.type!='MESH': continue
        n=o.name.split('.')[0]; big=len(o.data.vertices); M=np.array(W@o.matrix_world); I=np.linalg.inv(M); V=np.empty(big*3,np.float32); o.data.vertices.foreach_get('co',V); V=V.reshape(-1,3)@M[:3,:3].T+M[:3,3]
        if n in('bristles','grip','slide','pull','pullring','ziptape','teeth','inside','head') or n=='handle' and big>2000: o.hide_render=True; continue
        f=smooth(.012,-.012,V[:,1]); u=smooth(.150,.255,V[:,2]); V[:,2]-=.062*f*u; V[:,1]=V[:,1]*(.62-.10*u)-.030*f*u; set_points(o,(V@I[:3,:3].T+I[:3,3]).astype(np.float32))
    ball('inside',(.078,.0045,.036),mat('cloth','#1c2730',scale=12.),it,(0,-.0105,.204),seg=40); bpy.context.view_layer.update(); B.pull('L',hook); return B
class morning(Shot):
    """the same court in the sun: the bear is the judge, the father is the accused"""
    grade=dict(exposure=.2,bloom=.10); cut=dict(vignette=.18,black=12.42,labels=[dict(name='e5',t0=-.45,t1=1.85,x=.5,y=.42,w=.74,rot=-2,big=True,go=(0.,.25,.10)),dict(name='mom',t0=5.75,t1=7.5,x=.215,y=.165,w=.35)])
    LAP=-.42      # for the last two pictures he lies so much nearer to us: his head is in her lap
    TILT,HATZ,HATS=42.,-.075,1.5      # the sock on his head: how far it has slid onto the forehead, how deep it sits, how big it is
    def build(s):
        import props; from girl_body import girl; from parents_body import father,mother; from heads_parents import father_head,mother_head
        s.S=S=Sets(); s.C=C=court(); C.grow(0); C.light(noir=0.,morning=1.); C.hide('torch',solid=True); C.slit(.92,.42); bpy.context.view_layer.update()
        s.top=C.desk.matrix_world.translation.copy(); s.seat=C.seat.matrix_world.translation.copy(); d=s.top; z=s.seat.z
        s.B=B=bear(loc=(0,d.y-.03,d.z),**FUR); B.pose(**SIT)
        s.G=G=girl(girl_head,loc=(0,s.seat.y,z-.395),coat=False,scarf=False); s.solid=(('floor',0.),('box',(-.40,.70,z-.30),(.40,1.33,z-.004),.05),('table',(d.x-.30,d.y-.19,d.z-.02),(d.x+.30,d.y+.19,d.z),.012)); G.around(*s.solid); G.head.hair(wild=1.); s.H=props.hammer(); s.girl(0.); G.settle()
        s.F=F=father(father_head,loc=(0,-.24,0)); s.K=props.sock('hat',parent=F.head.root); s.hat(); s.lie()
        s.flap=joint(F.head.root,(.0,-.200,.292),name='flap'); s.tag=care_label(SENTENCE,parent=s.flap,h=15.,color='#120d0a'); s.tag.scale=(1.18,)*3; s.tag.location=(0,-.004,-s.tag['h']*.59+.004); b=next(o for o in s.tag.children_recursive if o.name.startswith('letters')).data.materials[0].node_tree.nodes['Principled BSDF'].inputs; b['Sheen Weight'].default_value=0.; b['Specular IOR Level'].default_value=.12; s.flap_(None)
        s.dad=nametag('피고인 아빠'); s.dad.location=(-.222,.165,.95); s.dad.rotation_euler=(math.radians(-90),0,math.radians(2)); s.dad.scale=(1.42,)*3
        c=C.chairs[1]; c.rotation_euler=(0,0,0); c.location=(.705,.60,0); s.pack=empty_pack(loc=(.452,.380,.50),rot=(10,-7,-8),hook=(.498,.405,.915))      # the chair beside the heap with its back to it: there hangs the backpack, in the sun. She stays
        s.M_=M=mother(mother_head,loc=(.0,-1.34,0),rot=(0,0,180)); s.cup=mug(); s.mum()
        s.lamps=[(n,hidden(lamp(*a)),a[3]) for n,*a in ((('top',),'SPOT',(-.60,-.27,1.70),(-.222,.17,.95),4.5,'#fff0d6',.03,20,.5),(('top',),'SPOT',(-.25,-.25,1.40),(.02,.32,.10),110.,'#fff0d6',.010,25,.05),(('wide',),'SPOT',(-.42,-.50,1.40),(.02,.92,1.27),46.,'#fff0d6',.02,21,.4),(('label',),'AREA',(-.35,.05-.42,.75),(0,.02,.35),2.6,'#fff4e4',.12),
            (('mother',),'AREA',(.35,.10,.55),(0,-1.3,1.2),9.,'#ffe9cf',.5),(('mother',),'AREA',(-.75,-2.2,2.0),(0,-1.3,1.35),46.,'#fff0d6',.3),(('mother',),'AREA',(.9,-3.0,.5),(.1,-5.,1.4),130.,'#ffe6bd',.8),
            (('girl',),'AREA',(-.50,-.38,1.60),(.02,.92,1.36),11.,'#fff0d6',.16),(('girl',),'AREA',(.45,-.1,1.15),(0,.95,1.36),3.4,'#d5e0fa',.4))]
        S.keep('tent'); S.use('tent')
    # ---- the people
    HEAD=30.
    def lie(s,up=0.,head=12.,roll=0.,y=0.):
        """the father flat on his back. up: 0..1 one arm is lifted by five centimetres; head: he tries to raise it"""
        F=s.F; F.root.location=(0,-.24+y,0); F.lie(head=head,arms=18,apart=10,turn_=(24,34)); F.pose(neck=(head,0,roll),armL=(5-9*up,-18,0),foreL=(-6-10*up,0,30))
    def hat(s,flat=0.,tilt=None,z=None,size=None):
        """the sock on the father's head; flat 0..1: hit by the hammer"""
        a=math.radians(s.TILT if tilt is None else tilt); z=s.HATZ if z is None else z; q=size or s.HATS; r=s.K.root; r.rotation_euler=(a,0,math.radians(-6)); r.location=Vector((0,.006,.198))+Matrix.Rotation(a,3,'X')@Vector((0,0,z)); r.scale=(q*(1+.10*flat),q*(1+.05*flat),q*(1-.45*flat)); r.location+=Matrix.Rotation(a,3,'X')@Vector((0,0,.105*q*.45*flat))      # the cuff stays where it is
    def flap_(s,up,near=False):
        """the woven label at the cuff of the sock. None: it is still folded away inside; otherwise the angle by which it is still turned up, 0 = it hangs over his forehead; near: for the last picture it hangs a little higher and stands square to the lens, so that one sees his eyes below it"""
        [setattr(o,'hide_render',up is None) for o in s.tag.children_recursive]; s.flap.location=(0,-.200,.322) if near else (0,-.186,.284); s.flap.rotation_euler=(math.radians((-10 if near else -4)-(up or 0.)),0,0)
    def strike(s,a,at=(.012,-.162,.270),side=0.,off=0.):
        """she kneels behind him, his head in her lap, and faces us. a: degrees that the hammer is still raised, 0 = it lies on the sock; at: middle of its head then, in the space of his head"""
        G=s.G; s.B.pose(**SIT,hips=(0,0,0)); s.B.root.location=(0,s.top.y-.03,s.top.z); s.place(('floor',0.)); G.take('kneel'); r=G.root; r.location=(-.01,s.LAP+.80,0); r.rotation_euler=(0,0,0); G.pose(spine=(10,0,0),chest=(8,0,0),neck=(-15,0,0)); q=math.radians(a-s.HEAD); c,z=math.cos(q),math.sin(q); bpy.context.view_layer.update(); D_=Vector((0,-c,z)); C0=s.F.head.root.matrix_world@Vector(at); h=.10*math.sin(math.radians(a)); W=C0-D_*.168+Vector((-side,.3*h+off,h+off)); T=W.copy(); G.hand('R','hold')
        for _ in range(3): d=T-r.location; G.reach('R',tuple(d),fingers=(0,-z,-c),palm=(-1,0,0),elbow=(1,.4,-.3),at='root'); bpy.context.view_layer.update(); T+=W-G.j['gripR'].matrix_world.translation
        s.H.root.matrix_world=G.j['gripR'].matrix_world@Matrix.Rotation(math.radians(90),4,'X')
    def place(s,*things):
        """what her clothes must not go through. around() starts all folds at the place where she is at that moment: so first always back to the same place, otherwise a pose would depend on the picture before"""
        r=s.G.root; r.location=(0,s.seat.y,s.seat.z-.395); r.rotation_euler=(0,0,0); bpy.context.view_layer.update() if list(things)!=s.G.solids else None; s.G.around(*things)
    def girl(s,x,nod=0.,hammer=0.,away=False):
        """x -1: only her hair can be seen, 0: eyes and hair (from below) .. 1: her chin on the head of the bear. nod: she makes the bear speak; hammer: 0 on the table, .3 in her fist outside the picture .. 1 raised beside her head; away: it lies on the table so far to the side that the near picture does not show it"""
        G,B=s.G,s.B; s.place(*s.solid); G.take('sit'); G.root.location=(0,s.seat.y,s.seat.z-.395); G.root.rotation_euler=(0,0,0); m=((1,'L'),(-1,'R')); G.shift(hips=(0,.020-.045*x,.160+(.010 if x>0 else .085)*x)); G.pose(hips=(2,0,0),spine=(5+2*x,0,0),chest=(6,0,0),neck=(6+4*x,0,0)); [G.tread(a,(.062*g,.205,.428),knee=(.1,-1,-.6),toes=(-.1,1,-.05),sole=(0,.05,1),at='root') for g,a in m]
        B.pose(head=(8+9*nod,0,-4),hips=(5*nod,0,0)); B.root.location=(0,s.top.y-.03,s.top.z+.010*max(0,nod)); bpy.context.view_layer.update(); G.clasp(B,half=.085,high=.10,sides='LR' if hammer<=0 else 'L')
        if hammer<=0: s.H.root.matrix_world=Matrix.Translation((-.42 if away else -.17,s.top.y-.02,s.top.z+.0385))@Matrix.Rotation(math.radians(12),4,'Z')@Matrix.Rotation(math.radians(90),4,'X')
        else:      # the fist goes out to the side and comes back into the picture with the hammer; D: the way the handle points, P: the way the palm looks
            u=(hammer-.3)/.7; W=Vector((-.300,-.140,.70)).lerp(Vector((-.200,-.215,.89)),u); D_=Vector((-.62,-.42,.66)).lerp(Vector((.03,.32,.94)),u).normalized(); P=Vector((1,.2,-.1)); f=P.cross(D_); G.hand('R','hold'); G.reach('R',tuple(W),fingers=(-f.x,f.y,f.z),palm=(-1,.2,-.1),elbow=(1,.1,-.5),at='root'); bpy.context.view_layer.update(); s.H.root.matrix_world=G.j['gripR'].matrix_world@Matrix.Rotation(math.radians(90),4,'X')
    def mum(s,sip=0.,roll=0.):
        """the mother in the opening, bent forward a little, the cup in her right hand; sip 0..1"""
        M=s.M_; M.rest_pose(); M.pose(hips=(10,0,0),spine=(8,0,0),chest=(6,0,0)); up=sip; M.grasp('R',(-.055+.008*up,-.33+.02*up,1.07+.112*up),fingers=(.75,-.65,.05),thumb=(0,.1,1),kind='hold',bow=(-.5,.1,-1)); M.pose(armL=(-6,-10,0),foreL=(-22,0,20)); M.look((0,-1.5,.35),amount=.9,roll=roll)
        bpy.context.view_layer.update(); s.cup.matrix_world=M.j['gripR'].matrix_world@Matrix.Rotation(math.radians(90),4,'X')@Matrix.Translation((.045,0,0))
    def light(s,now):
        """the sun is one lamp for the whole room; for the near pictures a gaffer helps with a warm patch, as on every film set"""
        L=s.C.L; L['sun'][0].data.energy=L['sun'][1]*dict(squeak=.70,label=.72).get(now,1.)
        L['ray'][0].data.energy=L['ray'][1]*(now!='girl')      # it would cut the shadow of the bear's ears into her face
        for n,o,e in s.lamps: o.data.energy=e; o.hide_render=now not in n
    def act(s,t):
        t=min(t,12.42); C=s.C; D=s.M['drop']; s.flap_(None); now=[n for n in ('wide','top','mother','girl','squeak','label') if t>=CUT.get(n,0)-.01][-1]; F,G,M=s.F,s.G,s.M_; look=s.cam.look
        M.show(now=='mother'); [setattr(o,'hide_render',now!='top') for o in s.dad.children_recursive]; [setattr(q,'hide_render',now!='mother') for q in [s.cup,*s.cup.children_recursive]]
        (C.hide if now=='top' else C.show)('roof','rack'); C.tent.j.scale=C.rack.scale=(1.1,1,1.26) if now=='girl' else (1,1,1); s.H.squash(-1,0.); s.light(now)      # after C.show, which sets all lamps of the court again
        if now in('wide','top','mother','girl'): s.hat()
        if now in('mother','girl'): s.lie(); F.head.face('M',lids=(.3,.3))      # whoever is not in the picture has a fixed pose too: the same time must always give the same stage
        if now=='mother': s.girl(0.)
        if now!='girl': G.head.face('M')
        if now=='wide':      # the bear speaks because she nods him. The feet in the foreground hear their name; the head tries, and falls back
            n=k(t,(0,-.2),(.75,-.2),(.92,-.9),(1.08,1.),(1.25,.2),(1.33,-.4),(1.50,1.1),(1.75,.1),(2.0,-.8),(2.25,1.2),(2.5,.1)); s.girl(0.,nod=on(n,4)); G.head.face('M',lids=(.05,.05) if not 1.9<=t<2.05 else (1,1),gaze=(0,-.7),brow=(.2,-.5))
            s.lie(head=k(t,(0,12.),(2.92,12.),(3.17,40.,'out'),(3.25,38.),(3.34,11.,'in'))); c=k(t,(0,0.),(1.58,0.),(1.75,1.,'over'),(1.92,1.),(2.08,0.)); F.pose(**{f'toe{i}R':(on(34*c,.2),0,0) for i in range(1,6)}); F.head.face('M',lids=(.45,.45) if t<2.9 else (.1,.25),brow=(.5,.5),gaze=(0,.8))
            z=k(t,(0,0.),(D,0.),(D+.62,1.,'io')); look(k(z,(0,(-.06,-2.0,.15)),(1,(0,-2.40,.80)),ease='lin'),k(z,(0,(0,.35,.345)),(1,(0,.1,.02)),ease='lin'),k(z,(0,37.5),(1,39.),ease='lin'),5.6,k(z,(0,(0,.6,.8)),(1,(0,-.2,.16)),ease='lin'))
        elif now=='top':      # seen from above he stands: the picture has done for him what he could not
            v=t-s.cue['f7']; o,w=lips('f7',v); s.girl(0.); s.lie(up=k(t,(3.4,0.),(5.18,0.),(5.36,1.7,'out'),(5.42,1.7),(5.50,0.,'in'))); F.head.say(on(o,5),on(w,3),lids=(1,1) if 4.25<=t<4.4 or 5.50<=t else (.12,.22),gaze=(0,1.) if t<4.4 or t>5.2 else (0,.2),brow=(.7,.6) if t>4.4 else (.2,.4)); look((0,-.21,2.05),(0,-.16,0),38.5,5.6,(0,.45,.2))
        elif now=='mother':      # the prosecutor of the morning
            o,w=lips('m5',t-s.cue['m5']); p=k(t,(5.6,0.),(6.38,0.),(6.55,1.,'io'),(6.72,1.),(6.90,0.,'io')); b=k(t,(5.6,0.),(6.85,0.),(7.05,1.,'over')); s.mum(sip=on(p,6),roll=on(6*b,1)); M.head.say(on(o,5) if p<.3 else 0.,on(w,3),lids=(.2,.2) if p<.5 else (.7,.7),brow=((.2+.6*b,0),(.2,0)),smirk=.7*b,gaze=(0,-.5)); look((.05,.15,.66),(.055,-1.25,1.20),23.5,4.,(0,-1.25,1.25))
        elif now=='girl':      # she comes out from behind the judge: the first small smile; her hand is already looking for something at the side
            x=k(t,(7.5,-1.25),(7.67,-1.25),(8.0,1.,'over')); q=k(t,(8.0,0.),(8.17,0.),(8.45,1.)); h=[v for a_,v in ((0.,0.),(8.32,.1),(8.40,.3),(8.49,.62),(8.57,1.07),(8.66,1.)) if t>a_][-1]; s.girl(on(x,12),nod=on(.35*max(0,x),6),hammer=h,away=True); G.head.face('M',mood=on(q,4),lids=(1,1) if 8.08<=t<8.2 else (.12-.05*q,.12-.05*q),brow=(.4*q,0),gaze=(.05,-.75),blush=.5+.2*q); look((.05,-.42,1.40),(.0,1.0,1.325),20.6,3.2,(0,.90,1.42))
        elif now=='squeak':      # his head in her lap. The blow; everything squeezed for half a second; then the sock springs back, the label with it, and one eye opens
            a=k(t,(8.83,50.),(8.92,58.),(9.0,58.),(9.085,24.),(9.16,0.),(9.40,0.),(9.50,34.,'out'),(9.58,30.)); v=k(t,(9.08,0.),(9.16,1.),(9.40,1.),(9.50,0.,'over')); sh=9.15<=t<9.57; s.lie(head=s.HEAD,y=s.LAP); s.hat(flat=v,z=s.HATZ+k(t,(9.40,0.),(9.50,.075),(9.58,.06))); s.strike(a,side=k(t,(8.83,.12),(9.0,.14),(9.16,0.),(9.40,0.),(9.50,.13,'out'),(9.58,.15))); s.H.squash(-1,v)
            if t>=9.41: s.flap_(k(t,(9.41,110.),(9.50,40.),(9.58,-3.),(9.67,6.),(9.75,0.)))
            F.head.face('M',lids=(1,1) if sh else (-.15,-.15) if t<9.15 else (1,-.2),gaze=(0,1.),brow=(-.8,-.6) if sh else (.6,.3) if t<9.15 else ((-.6,-.4),(.8,.2)),mood=-.4*v)
            if t<9.15: G.head.face('M',mood=.8,lids=(-.1,-.1),brow=(.5,0),gaze=(0,-.8),blush=.7)
            elif t<9.40: G.head.face('M',mood=.3,lids=(1,1),brow=(-.2,0),blush=.7)
            else: G.head.face('E',open=.7 if t<9.49 else 1.5,mood=1.,lids=(.2,.2) if t<9.49 else (-.05,-.05),brow=(.6,.1),gaze=(0,-.6),blush=.8); G.head.j['teeth'].location.z-=.0016      # the grin; a tooth is missing
            look((0,s.LAP-.56,.74),(0,s.LAP+.50,.405),26,4.,(0,s.LAP+.35,.35))
        else:      # the sentence. Nothing moves any more but his eyes; then the hammer, and the film begins again
            s.lie(head=s.HEAD,y=s.LAP); s.hat(z=s.HATZ+.06); a=0 if t<12.24 else 1 if t<12.32 else 2; s.strike((0.,30.,0.)[a],at=(.0,-.255,.235),off=0. if a else .22); s.H.squash(-1,float(a==2)); s.flap_(0.,True); G.head.face('M')
            g=[q for q in ((0.,0.),(10.75,-1.),(11.0,-.4),(11.2,.2),(11.4,.8),(11.75,-1.),(11.95,0.)) if q[0]<=t+.01][-1][1]; F.head.face(*(('M',1.) if t<11.95 or a==2 else ('E',.45)),lids=((1,-.2) if t<10.2 else (-.2,-.2),(-.3,-.3),(1,1))[a],gaze=(g,1.),brow=((-.6,-.4),(.8,.2)) if t<10.2 else ((.5,.2),(.9,.5),(-.8,-.6))[a])      # he reads: along the line, back to the next one; he opens his mouth to ask
            if a<2: [F.head.shift(**{'bead'+q:(F.head.j['bead'+q].location.x-F.head.rest['bead'+q][0][0]+v+.0016*g,)+tuple(F.head.j['bead'+q].location[i_]-F.head.rest['bead'+q][0][i_]+z_ for i_,z_ in((1,0.),(2,.0018)))}) for q,v in(('L',-.0016),('R',.0016))]      # it hangs so near that he squints
            bpy.context.view_layer.update(); m=s.tag.matrix_world; c=m@Vector((0,0,0)); R=m.to_3x3().normalized(); n,e=R@Vector((0,-1,0)),R@Vector((0,0,1)); w=s.tag['w']*m.to_scale().x/.93; d=w/2/math.tan(math.radians(9)); c=c-e*(.5-.325)*w*16/9; look(tuple(c+n*d),tuple(c),18,16.,tuple(c)); o=s.cam.o; o.rotation_quaternion=Matrix((R@Vector((1,0,0)),e,n)).transposed().to_quaternion()      # square to the label
