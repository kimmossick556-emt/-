"""scenes_e.py - the curtain falls: everything becomes small and real: open, free, plate, leave"""
from stage import *
from scenes_d import child,under,hidden
SUNK=dict(legL=(4,0,6),legR=(-2,0,-9),armL=(-6,-10,0),armR=(-14,16,0),foreL=(-24,14,0),foreR=(-14,-10,0),head=(26,9,5),lidL=(-38,14,0),lidR=(-38,-14,0))      # only a toy: he sits where he was put, the head has sunk
BESIDE=(-.225,.045,.0,-14)      # where she puts him after the verdict: next to the saucer, looking the same way as she (x,y,z,turn)
def dolls(T,gallery_=True):
    """the court as it is: toys that somebody has leaned here and there. returns dict(dino,rabbit,duck,octopus,whale,robot,bear)"""
    from dino import dino; from rabbit import rabbit; import props; Q={}
    Q['bear']=b=bear(rot=(0,0,176),**FUR); b.pose(**SUNK); b.root.location=(0,0,SAUCER)
    Q['dino']=d=dino(loc=(-.49,.12,0),rot=(0,0,75)); d.pose(jaw=(9,0,0),spine=(3,0,0)); d.face(lids=.35,frown=.2)
    Q['rabbit']=r=rabbit(loc=(.52,.235,.18),rot=(0,0,-34)); r.limp('sit',edge=True)
    if gallery_:
        Q['duck']=q=props.duck(loc=(-.60,-.20,.039),rot=(0,0,60)); q.dead(1)
        Q['octopus']=q=props.octopus(loc=(-.845,-.245,.112),rot=(0,0,72)); q.dead(-1)
        Q['whale']=q=props.whale(loc=(.85,-.215,.112),rot=(0,0,-60)); q.dead(1)
        Q['robot']=q=props.robot(loc=(.66,-.20,.026),rot=(0,0,-52)); q.dead(-1)
    return Q
def small(T,arm=True):
    """the girl where the judge sat: on the heap behind the folding table; the hand still up"""
    from girl_body import girl; C=T.C; bpy.context.view_layer.update(); z=C.seat.matrix_world.translation.z; d=C.desk.matrix_world.translation
    G=girl(lambda p:girl_head(p,flat=True),parent=C.seat,loc=(0,0,-.395)); G.around(('floor',0.),('box',(-.40,.70,z-.30),(.40,1.33,z-.004),.05),('table',(d.x-.30,d.y-.19,d.z-.02),(d.x+.30,d.y+.19,d.z),.012)); G.take('me'); G.reach('R',(-.196,-.075,.985),elbow=(1,-.5,.1),fingers=(-.06,-.05,1),palm=(0,-1,0),at='root'); G.reach('L',(.085,-.235,.646),fingers=(-.6,-1,-.06),palm=(0,0,-1),elbow=(1,.3,-.4),at='root'); G.hand('L','relaxed'); G.settle(); return G
class open(Shot):
    """she lets go of the torch. It rolls and shows what the court is made of"""
    grade=dict(exposure=.55,bloom=.16); cut=dict(vignette=.3)
    def build(s):
        s.S=S=Sets(); world('#0a1022',.02); s.G=G=child(); G.settle(); s.p0=G.state(); G.take('me'); G.reach('R',(-.196,-.075,.985),elbow=(1,-.5,.1),fingers=(-.06,-.05,1),palm=(0,-1,0),at='root'); G.hand('L','hold'); s.p1=G.state(); G.set(s.p0); G.hand('R','relaxed'); s.lm=under(G); G.set(s.p1); G.hand('R','flat'); s.e0=[l.data.energy for l in s.lm]; bpy.context.view_layer.update(); s.m0=G.torch.root.matrix_world.copy(); s.a0=[l.matrix_world.copy() for l in s.lm[:2]]; S.keep('hand')
        s.t=T=Tent(); T.C.hide('front'); s.Q=dolls(T); s.K=K=small(T); s.up=K.state(); K.head.face('M',lids=(.05,.05)); S.keep('tent'); S.use('hand')
    STOPS=((13,.95),(17,1.),(21,1.),(25,1.))      # first pose of every glimpse
    def act(s,t):
        i=int(round(t*12)); S=s.S; G=s.G
        if i<13:
            S.use('hand'); G.set(s.p1); G.hand('R','flat'); G.hand('L','hold' if i<5 else 'relaxed'); G.head.face('M',lids=(0,0)); h=G.head.root.matrix_world.translation; s.cam.look((0,h.y-1.25,h.z+.06),(0,h.y,h.z+.015),25.5,4.,(0,h.y-.10,h.z+.1))
            f={5:.12,6:.55,7:1.}.get(i,0. if i<5 else 1.); P=Vector((0,-.05,.64)); R=Matrix.Translation(Vector((0,-.05*f,-.03*f)))@Matrix.Translation(P)@Matrix.Rotation(math.radians(80*f),4,'X')@Matrix.Translation(-P); G.torch.root.matrix_world=R@s.m0
            for l,m in zip(s.lm,s.a0): l.matrix_world=R@m
            on_=[1,1,1,1,1,1,.8,.35][i] if i<8 else 0.
            for l,e in zip(s.lm,s.e0): l.data.energy=e*on_*(1 if i<7 else .5); l.hide_render=on_<=0
            S_=on_>0; G.root.hide_render=False; world('#0a1022',.02 if S_ else 0.); G.torch.on(S_); return
        S.use('tent'); T=s.t; K=s.K
        if i<31: s.glimpse(i); return
        u=t-31/12; q=k(u,(0,1.),(.25,-.62,'io'),(.5,.34,'io'),(.67,-.12),(.83,0.)); T.fill(1.); p,to=T.REST; T.lay((p[0]+.05*q,p[1]+.02*q,p[2]),(to[0]+.30*q,to[1],to[2]+.03*q),roll=40*q)
        f=k(t,(3.40,0.),(3.92,1.,'in'),(4.0,.985),(4.08,1.)); s.Q['dino'].fall(f,to=1,loc=(-.49,.12,0),turn=75); s.cam.look((.10,-2.35,.50),(0,.3,.60),35,8.,(0,.4,.6))
    def glimpse(s,i):
        T=s.t; T.fill(.10); n=max(j for j,(a,_) in enumerate(s.STOPS) if a<=i); u=(i-s.STOPS[n][0])/3.; r=lambda a,b:tuple(x+(y-x)*u for x,y in zip(a,b)); k_=(.55,1.,1.,.4)[min(3,int(u*3+.1))] if n<3 else 1.
        if n==0: T.lay(r((-.28,.30,.78),(-.22,.26,.60)),r((-.05,.68,.62),(.16,.68,.40)),k_*.6); s.cam.look((.0,-.15,.56),(.0,.68,.50),27,4.,(0,.67,.5))
        elif n==1: T.lay(r((.30,.12,.03),(.42,.06,.03)),r((.60,.62,.10),(.85,.62,.42)),k_); s.cam.look((.36,-.30,.14),(.74,.62,.33),30,4.,(.72,.5,.3))
        elif n==2: T.lay(r((-.10,.0,.03),(-.12,-.05,.03)),r((-.95,.75,.85),(-.95,.25,1.0)),k_*1.4); s.cam.look((-.20,-.35,.42),(-.95,.45,.93),30,5.,(-.95,.45,.93))
        else: u=(i-25)/5; T.lay(r((.10,-.42,.03),(.0,-.44,.03)),r((.75,-.10,.18),(.45,.25,.22)),1.); s.cam.look((.12,-.75,.20),(.62,.05,.22),32,4.,(.62,.0,.2))
class free(Shot):
    """not guilty. She puts him down like somebody who has been wronged"""
    grade=dict(exposure=.55,bloom=.14); cut=dict(vignette=.3)
    SIT_=(.03,.36)
    def build(s):
        from girl_body import girl,soft; s.t=T=Tent(); T.C.hide('front'); s.Q=Q=dolls(T,False); Q['dino'].fall(1.,to=1,loc=(-.49,.12,0),turn=75); s.B=B=Q['bear']; s.G=G=girl(lambda p:girl_head(p,flat=True),loc=(*s.SIT_,-.395)); G.around(('floor',0.)); G.take('sit'); G.settle(); s.sit=G.state(); s.hands0=((.13,.10,.10),(-.09,.10,.10))
    def act(s,t):
        i=int(round(t*12)); G,B=s.G,s.B; up=k(t,(0,0.),(.55,0.),(1.0,1.,'io'),(1.75,1.),(2.33,0.,'io')); go=k(t,(1.7,0.),(2.25,1.,'io')); X=(BESIDE[0]*go,.0+BESIDE[1]*go+.03*up,SAUCER*(1-go)+.17*up); B.root.location=X; B.root.rotation_euler[2]=math.radians(176+(BESIDE[3]+360-176)*go) ; B.pose(**{**SUNK,'head':(26-10*up,9,5)})
        n=k(t,(0,17.),(.6,20.),(1.0,8.),(1.7,8.),(2.3,22.),(3.6,20.)); G.set(s.sit); G.pose(spine=(10+4*(1-up),0,0),chest=(6,0,-6*go),neck=(n,0,-10*go))
        far=k(t,(0,.05),(.5,.0),(2.42,0.),(2.8,.09,'io')); w=k(t,(0,1.),(2.6,1.),(3.0,0.))
        if w>0: G.clasp(B,half=.075,high=.10,far=far)
        o,m=lips('g2',t-s.cue['g2']); G.head.say(o,m,lids=(.35,.35),mood=-.15,gaze=(-.3*go,-.5)); s.cam.look((.10,-1.45,.36),(-.02,.2,.36),25,4.,(0,.2,.4))
class plate(Shot):
    """the empty place is taken"""
    grade=dict(exposure=.55,bloom=.14); cut=dict(vignette=.3)
    def build(s):
        from girl_body import girl; s.t=T=Tent(); T.C.hide('front'); s.B=b=bear(rot=(0,0,BESIDE[3]),**FUR); b.pose(**SUNK); b.root.location=BESIDE[:3]; s.G=G=girl(lambda p:girl_head(p,flat=True),loc=(0,.24,0)); G.around(('floor',0.)); G.take('stand'); G.settle(); s.p=G.state()
    def act(s,t):
        G=s.G; G.set(s.p); G.root.location=(0,.05,.0)
        s.cam.look((.12,-.85,.09),(-.01,.0,.10),24,3.2,(0,-.05,.05))
class leave(Shot):
    """(a) her backpack out of the dark (b) outside: they hear everything"""
    grade=dict(exposure=.6,bloom=.16); cut=dict(vignette=.3)
    def build(s):
        from girl_body import girl; import props; from parents_body import father,mother; s.S=S=Sets(); s.t=T=Tent(); s.G=G=girl(lambda p:girl_head(p,flat=True),loc=(0,.0,SAUCER)); G.around(('floor',0.)); G.take('stand'); G.settle(); s.p=G.state(); s.P=props.backpack('standing',loc=(.45,.1,0),rot=(0,0,-30)); S.keep('tent')
        s.F=F=father(); s.M_=M=mother(); F.root.location=(.36,-1.42,0); F.root.rotation_euler=(0,0,math.radians(180-6)); M.root.location=(-.40,-1.34,0); M.root.rotation_euler=(0,0,math.radians(180+8)); S.keep('out')
    def act(s,t):
        G=s.G; T=s.t; S=s.S
        if t<s.M['cut']-.01: S.use('tent'); s.cam.look((.15,-1.2,.20),(.12,.0,.20),30,4.,(0,0,.1)); T.C.hide('front')
        else: S.use('tent'); [setattr(o,'hide_render',h) for o,h in S.o['out']]; T.C.show('front'); T.C.hide('torch',solid=True); T.C.slit(.05,0.); T.outside(); s.cam.look((.0,-2.75,.10),(0,-.8,.52),40,None)
