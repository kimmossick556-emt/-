"""scenes_f.py - the defence: enter, foot, mother, order2, free2. The parents come in and with them the first warm light of the film.
The gap between the two of them tells the story: `mother` a cold strip of doorway between them, `order2` the sock hangs in it, `free2` no gap at all."""
from stage import *; import os
def hidden(*L): [setattr(o,'visible_camera',False) for o in L]; return L if len(L)>1 else L[0]
def livingroom(k_=1.,lampshade=(-.62,-1.95,0.)):
    """what is behind the open blankets: a warm room, one floor lamp, all of it out of focus. returns the joint; .lamps the lights"""
    j=joint(None,lampshade,name='floorlamp'); w=mat('wood','#5a4028',scale=3.); lathe('foot',[(0,.0005),(0,.13),(.012,.13),(.02,.02),(.024,.0005)],w,j,seg=40); tube('pole',[(0,0,.01),(0,0,1.12)],.011,w,j,seg=14); n=glow('#ffb35c',2.6*k_,'shade'); lathe('shade',[(1.02,.175),(1.30,.115)],n,j,seg=48)
    x,y,_=lampshade; j_=hidden(lamp('POINT',(x,y,1.38),(0,0,0),16.*k_,'#ffb66e',.10),lamp('AREA',(x+.1,y+.35,1.05),(.2,-2.4,.8),9.*k_,'#ffb66e',.4)); return j_
SUNK=dict(legL=(4,0,6),legR=(-2,0,-9),armL=(-6,-10,0),armR=(-14,16,0),foreL=(-24,14,0),foreR=(-14,-10,0),head=(26,9,5),lidL=(-38,14,0),lidR=(-38,-14,0))      # only a toy: he sits where she has put him
DEBUG=bool(os.environ.get('DEBUG_F'))
def steps(v,n=12.):
    """numbers of a face in small steps, so that a slow drift does not make a new picture of every pose"""
    return tuple(steps(a,n) for a in v) if isinstance(v,(tuple,list)) else on(v,n)
class Home(Shot):
    """common stage: the little tent with open blankets, warm light from the living room, father and mother facing the girl (+Y); the camera stands where she (or her empty judge's seat) is"""
    grade=dict(exposure=.35,bloom=.16); cut=dict(vignette=.3); SLIT=(.75,.50); mum=True; k_room=1.; LAMP=(.0,-1.95,0.)
    def build(s):
        from parents_body import father,mother; from heads_parents import father_head,mother_head
        s.W=T=Tent(slit=s.SLIT); T.warm(1.); T.C.hide('tower','table','back','rack',solid=True); s.room=livingroom(s.k_room,s.LAMP); T.stool.scale=(0,0,0)
        s.F=F=father(father_head); F.root.rotation_euler=(0,0,math.pi); F.head.glasses(6,.35)
        if s.mum: s.D=M=mother(mother_head); M.root.rotation_euler=(0,0,math.pi)
    def pair(s,k_=1.):
        """light for the two of them side by side: one warm key from his side, hardly any fill, a thin edge from the lamp behind, the last of the cold night on her cheek"""
        s.W._w[1].data.energy*=.45; s.key,s.edge,s.cold=hidden(lamp('AREA',(.58,.55,1.14),(.0,-.38,.86),9.*k_,'#ffe3c4',.34),lamp('AREA',(.0,-1.30,1.55),(.0,-.42,1.0),7.*k_,'#ffbd7c',.3),lamp('AREA',(-1.0,.30,.85),(-.15,-.38,.88),2.2*k_,'#a9bdff',.4))
    def talk(s,P,line,t,**k_):
        """mouth and face of father or mother"""
        o,w=lips(line,t-s.cue[line]) if line else (0.,0.); P.head.say(on(o,5),on(w,3),**{a:steps(v) for a,v in k_.items()})
class enter(Home):
    """seen from the floor, over the bear's shoulder, as in the first picture of the film. The blankets part like a curtain, a giant stands black in the light. He crawls in, is asked who he is, finds the empty place and takes it: a lawyer.
    She stands behind the camera: he looks up to her. (The block stands .1 nearer to the opening than usual, so that he has room before the lens)"""
    grade=dict(exposure=.45,bloom=.2); HEAD=-8.; A=(.0,-.92); STOP=.40; k_room=1.8; LAMP=(-.02,-1.80,0.); cut=dict(vignette=.3,dust=.55,labels=[dict(name='e4',t0=.15,t1=1.45,x=.20,y=.12,w=.22,rot=-4)]); HER=(.0,1.05,.86); PLACE=(.17,-.13)
    def build(s):
        super().build(); T=s.W; T.stool.scale=(1,1,1); T.saucer.location=(0,0,-9); T.C.hide('crate',solid=True)
        s.B=b=bear(loc=(-.185,.10,0),rot=(0,0,-10),**FUR); b.pose(**SUNK); s.D.root.location=(-.30,-1.10,0); s.D.root.rotation_euler=(0,0,math.pi-.2); s.block=Vector((*s.PLACE,0))
        s.key=hidden(lamp('AREA',(.62,.62,1.10),(.1,-.3,.7),8.,'#ffe3c4',.5))
    def act(s,t):
        F,M,T=s.F,s.D,s.W; o=k(t,(0,.0),(.083,0.),(.42,1.15,'out'),(.62,.95),(.8,1.)); T.warm(1.,slit=(.05+.80*o,.03+.62*o)); f=k(t,(0,0.),(.9,.06),(1.9,1.)); T._w[0].data.energy*=1.35*min(1.,.04+o); T._w[1].data.energy*=f; s.key.data.energy=8.*f; T._soft.data.energy=2.2*(.12+.88*f)
        # the way in: d metres on all fours
        d=on(k(t,(0,0.),(1.08,0.),(1.95,s.STOP,'lin')),48); a=math.radians(180+s.HEAD); u=k(t,(0,1.),(.80,1.),(1.10,0.,'io')); r=k(t,(0,0.),(3.17,0.),(3.50,1.,'io'))
        X=Vector((s.A[0]+math.sin(a)*d,s.A[1]-math.cos(a)*d,0)).lerp(Vector((s.PLACE[0]-.01,s.PLACE[1]-.13,0)),r); F.root.location=X; F.root.rotation_euler=(0,0,a+(math.radians(184)-a)*r)
        if u>0:      # upright on his knees, both arms hold the curtain open
            F.crawl(0); C=F.now(); F.kneel(sit=0,y=.2,lean=6); F.pose(armL=(-10,-30-62*o,0),armR=(-10,30+62*o,0),foreL=(-18,0,0),foreR=(-18,0,0)); K=F.now(); F.pose(**pose_mix(C,K,u)); [F.hand(q,'flat' if u>.5 else 'floor') for q in 'LR']
        elif r<=0: F.crawl(d,stride=.40)
        else: F.crawl(d,stride=.40); C=F.now(); F.kneel(sit=k(t,(3.17,.0),(3.60,1.,'over')),lean=6); F.pose(**pose_mix(C,F.now(),r)); [F.hand(q,'floor' if t>3.45 else 'relaxed') for q in 'LR']
        b=k(t,(0,0.),(3.10,0.),(3.33,1.,'out')); T.stool.location=s.block+Vector((.21*b,.05*b,0)); q=k(t,(2.85,0.),(3.05,1.,'io'),(3.33,1.),(3.5,0.))
        if q>0 and r<.6: P=F.fk()['handR'][:3,3]; to=Vector(F.here(T.stool.location+Vector((-.075,-.03,.085)))); F.reach('R',tuple(Vector(P).lerp(to,q)),kind='relaxed')
        her=s.HER; low=tuple(T.stool.location+Vector((0,0,.05))); look=k(t,(0,(0,.4,.95)),(.8,(0,.4,.95)),(1.1,(0,.4,.75)),(1.7,(0,.4,.75)),(1.95,her),(2.72,her),(2.88,low),(3.25,low),(3.5,her),(5.25,her))
        F.look(F.here(look)); s.talk(F,'f2',t,brow=(k(t,(0,0.),(2.2,0.),(2.35,.8,'out'),(2.8,.7),(3.4,0.)),0)); F.head.glasses(k(t,(0,4.),(1.1,5.),(1.2,11.),(4.6,11.),(4.75,8.)),k(t,(0,.1),(1.1,.1),(1.2,.5),(4.6,.5),(4.7,.95,'out')))
        M.root.location.x=-.62+k(t,(1.1,0.),(1.6,.29,'io'),(3.2,.29),(3.6,.22)); M.kneel(sit=.2); M.look(M.here(her)); M.head.face('M')
        w=on(k(t,(0,0.),(.95,0.),(1.85,1.,'io')),24); z=on(k(t,(3.17,0.),(3.75,1.,'io')),24); s.cam.look(k(z,(0,(.02,.80,.30)),(1,(.06,.74,.66)),ease='lin'),k(z,(0,k(w,(0,(.02,-.5,.60)),(1,(.02,-.5,.62)),ease='lin')),(1,(.085,-.30,.70)),ease='lin'),41+7*w-7*z,None)      # the camera shrinks back before him and follows him down
class foot(Home):
    """exhibit two rises by itself behind the lawyer. Neither of them finds that funny"""
    mum=False; LAMP=(.95,-1.95,0.); k_room=.5
    def build(s): super().build(); T=s.W; s.key=hidden(lamp('AREA',(.62,.62,1.05),(.0,-.3,.6),7.,'#ffe3c4',.4)); s.kf=hidden(lamp('SPOT',(-.25,1.1,1.55),(.0,-1.05,.80),7.,'#ffe0b8',.05,22,.8)); s.F.root.location=(0,-.40,0); T.saucer.location=(0,0,-9)
    def leg(s,u,nod=0.,toe=0.,yaw=25.,point=56.):
        """u 0: the knee on the ground .. 1: the shin stands upright behind him. yaw 0: the sole looks at us, 70: from the side; point: how far the toes reach up"""
        F=s.F; F.foot_up(u,turn_=yaw,point=point,high=0,nod=nod,toe=toe); a=F.angles(); h=a.get('thighL',(0,0,0)); F.pose(thighL=(h[0]+66*u,h[1],h[2]),shinL=(a['shinL'][0]+(96.-a['shinL'][0])*u,*a['shinL'][1:]))
    def act(s,t):      # comes up like a periscope, looks round, finds her
        F=s.F; F.crawl(0,trunk=(96,14,0)); u=k(t,(0,0.),(.35,0.),(.67,.50,'lin'),(1.17,.84,'out'),(1.33,.84),(1.58,1.),(6.,1.)); y=k(t,(0,72.),(1.42,72.),(1.67,16.,'io'),(1.75,25.)); pt=k(t,(0,34.),(1.42,34.),(1.67,62.,'io'),(1.75,56.),(5.17,56.),(5.42,26.,'io')); toe=k(t,(0,(0.,0.,0.)),(2.08,(0.,0.,0.)),(2.17,(-42.,26.,-14.)),(2.33,(-42.,26.,-14.)),(2.42,(12.,0.,6.)),(2.5,(0.,0.,0.)),(3.42,(0.,0.,0.)),(3.58,(38.,0.,26.)),(3.75,(38.,0.,26.)),(3.92,(0.,0.,0.))); b=k(t,(0,0.),(5.17,0.),(5.42,1.,'io')); s.leg(u,nod=16*b+toe[2],toe=toe[:2],yaw=y,point=pt)
        F.look(F.here((0,2.0,1.0-.55*b))); down=k(t,(0,0.),(3.35,0.),(3.5,-.7),(3.9,-.7),(4.0,0.)); s.talk(F,'f3',t,lids=(k(t,(0,0.),(2.58,0.),(2.67,1.),(2.75,0.)),)*2,gaze=(0,down),brow=(k(t,(0,.0),(2.6,0.),(2.8,.25),(4.9,.1)),.25)); F.head.glasses(9,.55)
        s.cam.look((.0,2.2,1.08),(0,-.40,.40),14.2,5.6,(0,-.02,.6))
class mother(Home):
    """the words we turned inside out together. She has come down beside him. He looks at her, she does not look at him"""
    def build(s): super().build(); s.F.root.location=(.205,-.42,0); s.D.root.location=(-.205,-.40,0); s.pair()
    def act(s,t):      # `둘이 같이` she says past him, then she stands by it before the child
        F,M=s.F,s.D; F.kneel(sit=.85); M.kneel(sit=k(t,(0,.12),(.33,.72,'io'),(.5,.70)),lean=k(t,(0,10.),(.4,3.),(.6,5.))); a=k(t,(0,0.),(1.33,0.),(1.67,1.,'io'),(3.75,1.),(4.1,.0)); F.look(F.here(k(a,(0,(.05,.6,.80)),(1,(-.2,-.3,.93))))); M.look(M.here(k(t,(0,(-.05,.6,.70)),(.45,(-.05,.6,.70)),(.62,(-.05,.6,.80)),(1.17,(-.05,.6,.80)),(1.42,(-.42,.25,.72)),(2.67,(-.42,.25,.72)),(2.92,(0,.8,.93)),(4.0,(0,.8,.93)),(4.25,(-.05,.6,.72)))));  s.talk(M,'m1',t,gaze=(0,k(t,(0,-.5),(2.67,-.4),(2.75,.0),(3.95,0.),(4.05,-.6))),brow=(k(t,(2.6,0.),(2.9,.3)),k(t,(0,0.),(1.2,.0),(1.4,.4))),lids=(k(t,(0,.1),(2.5,.1),(2.58,1.),(2.67,.1)),)*2); s.talk(F,None,t,brow=(.2*a,.5*a),gaze=(k(t,(0,0.),(1.2,0.),(1.25,.9),(1.67,.2),(3.67,.2),(4.1,0.)),-.2),lids=(k(t,(0,0.),(2.58,0.),(2.67,1.),(2.75,0.)),)*2); F.head.glasses(9,.5)
        s.cam.look((.0,.80,.93),(.0,-.40,.80),33,3.,(0,-.36,.9))
class order2(Home):
    """(a) the bag at the end of a straight arm (b) the two of them, the sock hangs between them: they look at it, then at each other"""
    CUT=2.17; SIDE=(-.415,-.01,-.02,100)      # where she stands for (b): beside the picture, only the arm reaches in
    def build(s):
        import props; from girl_body import girl; super().build(); s.F.root.location=(.21,-.42,0); s.D.root.location=(-.205,-.40,0); s.pair(); s.kg=hidden(lamp('AREA',(-.75,-.95,1.2),(0,0,.85),2.5,'#ffd2a0',.4))
        s.G=G=girl(lambda p:girl_head(p,flat=True),loc=(0,0,SAUCER)); G.satchel(props.backpack('worn')); G.around(('floor',0.)); G.take('give'); s.out(1.); G.settle(); s.p1=G.state(); G.reach('R',(-.05,-.51,.88),elbow=(.6,.1,-1),fingers=(0,-1,.4),palm=(0,-.3,-1),at='root'); s.p2=G.state(); s.out(0.); s.p0=G.state(); s.b=props.bag(drop=.035,with_peg=False)
    def out(s,h): G=s.G; G.reach('R',k(h,(0,(-.09,-.27,.62)),(1,(-.07,-.40,.86))),elbow=(1,.3,-.4),fingers=(0,-1,.05),palm=(0,0,-1),at='root'); G.hand('R','hold'); G.sleeve('R',.75)
    def act(s,t):
        G,F,M,T=s.G,s.F,s.D,s.W; a=t<s.CUT-.01; F.show(not a); M.show(not a); [setattr(l,'hide_render',a) for l in(s.key,s.edge,s.cold)]; s.kg.hide_render=not a; (T.C.hide if a else T.C.show)('front'); (T.C.show if a else T.C.hide)('tower','table','back','rack')
        if a:
            s.b.root.scale=(1,)*3; G.root.location=(0,0,SAUCER); G.root.rotation_euler=(0,0,0); h=k(t,(0,0.),(.17,0.),(.46,1.,'io')); G.tween(s.p0,s.p1,on(h,8)); bpy.context.view_layer.update(); s.b.root.location=G.j['gripR'].matrix_world.translation; sw=k(t,(0,0.),(.25,9.),(.46,-16.),(.71,9.),(.96,-4.),(1.2,0.)); s.b.pose(swing=(on(sw,1),0,0),hang=(on(-.5*sw,1),0,0),spin=(0,0,k(t,(0,14.),(.9,-4.),(1.3,0.)))); o,w=lips('g7',t-s.cue['g7']); G.head.say(on(o,5),on(w,3),brow=(-.15,-.65),lids=(.1,.1),gaze=(k(t,(0,0.),(1.42,0.),(1.5,.6),(1.75,.6),(1.83,-.6),(2.2,-.6)),0)); s.cam.look((.04,-1.30,.80),(-.015,0,.745),34.5,3.,(0,-.1,.9))
        else:
            G.set(s.p2); G.root.location=s.SIDE[:3]; G.root.rotation_euler=(0,0,math.radians(s.SIDE[3])); bpy.context.view_layer.update(); s.b.root.location=G.j['gripR'].matrix_world.translation; s.b.pose(swing=(0,0,0),hang=(0,0,0),spin=(0,0,180)); u=k(t,(2.2,0.),(2.83,0.),(3.1,1.,'io')); v=k(t,(2.2,0.),(2.92,0.),(3.2,1.,'io')); bg=(0,-.1,.82)
            F.kneel(sit=.85); M.kneel(sit=.70); F.look(F.here(k(u,(0,bg),(1,(-.2,-.3,.92))))); M.look(M.here(k(v,(0,bg),(1,(.2,-.3,.95))))); F.head.face('M'); M.head.face('M'); s.b.root.scale=(.74,)*3; s.cam.look((.0,.80,.93),(.0,-.40,.665),34,3.,(0,-.36,.9))
class free2(Home):
    """not guilty. The same moment, he with his lips a trace earlier, she with her eyes"""
    def build(s): super().build(); s.F.root.location=(.130,-.42,0); s.D.root.location=(-.128,-.40,0); s.pair()
    def act(s,t):
        F,M=s.F,s.D; n=k(t,(0,0.),(.5,0.),(.67,1.,'io'),(.95,1.),(1.2,0.)); F.kneel(sit=.92); M.kneel(sit=.74); e=(0,.45,.92); F.look(F.here((0,.45,.92-.05*n)),roll=-4); M.look(M.here(e),roll=4); y=k(t,(0,0.),(.25,0.),(.38,1.,'out'),(1.8,1.))
        s.talk(F,'f6',t,lids=(k(t,(0,.05),(1.3,.05),(1.38,1.),(1.5,.05)),)*2,brow=(.1,.35)); s.talk(M,'m3',t,lids=(.22-.24*y,)*2,brow=(-.1+.35*y,.25),mood=k(t,(0,0.),(1.0,0.),(1.25,.55))); F.head.glasses(8,.35); s.cam.look((.0,.55,.93),(.0,-.40,.865),27,2.,(0,-.3,.9))
