"""scenes_rabbit.py - the witness: ears, climb, cloth, both, words. The rabbit sits on the edge of the toy crate and faces the tower (+Y); the camera stands on the tower's side and looks toward the closed tent, where it is dark."""
from stage import *
SEAT=(.40,.02,.18)
EARS=('ear','earfuzz','rim','stitches','mend','darn')
class Witness(Shot):
    """common stage. s.R the rabbit, s.p(x,y,z): place seen from the rabbit (x to his left, y = in front of him, z above the seat) -> world"""
    grade=dict(exposure=.35,bloom=.16); TURN=172.; TALL,CHIN=1.5,1.9; box=True; cut=dict(vignette=.35)
    def p(s,x,y,z): a=math.radians(s.TURN); c,q=math.cos(a),math.sin(a); return (SEAT[0]+x*c+y*q,SEAT[1]+x*q-y*c,SEAT[2]+z)
    def build(s):
        from rabbit import rabbit; s.N=N=Night(grow=1,bear_=False,place=False,fluff=.4); C=N.C; N.front(rim=0); N.saucer.location=(0,0,-9); C.hide('gallery','chairs',solid=True)
        if s.box: C.crate.location=(*s.p(0,-.105,0)[:2],.09); C.crate.rotation_euler=(0,0,math.radians(s.TURN-3))
        else: C.hide('crate','floor','front','left','right',solid=True)
        s.R=R=rabbit(loc=SEAT,rot=(0,0,s.TURN)); R.tall=s.TALL; N.beam(at=s.p(0,.1,.05),hand=s.p(-.35,.75,1.45),r=.26,k=.0,air=0.)
        q=lambda n:n.rstrip('LR'); s.earso=[o for n,o in R.p.items() if q(n) in EARS]; s.bodyo=[o for n,o in R.p.items() if q(n) not in EARS]; s.crateo=[o for o in C.crate.children_recursive]
    def lamp(s,kind,at,to,e,color,size,angle=60,blend=.5,on=None,block=None):
        """a lamp in the space of the rabbit; on: objects that it lights (None = everything), block: objects that may stand in its way"""
        o=lamp(kind,s.p(*at),s.p(*to),e,color,size,angle,blend) if kind=='SPOT' else lamp(kind,s.p(*at),s.p(*to),e,color,size); o.visible_camera=False
        for nm,g in(('receiver_collection',on),('blocker_collection',block)):
            if g is not None: c=bpy.data.collections.new(nm); [c.objects.link(x) for x in g]; setattr(o.light_linking,nm,c)
        return o
    def key(s,k=1.35):
        """white light from the judge's torch on face and chest, cold thin rims"""
        me=s.earso+s.bodyo+s.crateo; s.main=s.lamp('SPOT',(-.36,.62,1.05),(0,.03,.17),26.*k,WHITE,.03,30,.7,on=me); s.fillo=s.lamp('AREA',(.45,.70,.30),(0,.03,.18),.55*k,'#b9c6f0',.4,on=me); s.r1=s.lamp('AREA',(.40,-.34,.42),(0,.02,.16),3.2*k,'#a9bdff',.10,on=me); s.r2=s.lamp('AREA',(-.42,-.30,.34),(0,.02,.16),2.2*k,'#a9bdff',.10,on=me); s.chin(k)
    def chin(s,k=1.):
        """a small soft lamp from below the lens. It hangs on his head, so that the muzzle stays lit wherever he turns, and does not reach the inside of the mouth: an open mouth is a dark hole in a lit face"""
        R=s.R; s.under=o=lamp('SPOT',(0,-.34,-.13),(0,-.045,.030),1.,'#fff1e2',.03,11.,1.); o.parent=R.j['head']; o.visible_camera=False; n=lambda q:q.rstrip('LR'); c=bpy.data.collections.new('muzzle'); [c.objects.link(x) for m,x in R.p.items() if n(m) in('head','nose','nose_silk','y_line','lip_up','lip_low','seam_head')]; o.light_linking.receiver_collection=c; b=bpy.data.collections.new('muzzle_b'); b.objects.link(R.p['head']); o.light_linking.blocker_collection=b; s.under_e=s.CHIN*k; o.data.energy=s.under_e
    def do(s,bow=0.,up=0.,side=0.,tilt=0.,eye=(0.,0.),lids=.72,brow=.6,say=None,open_=0.,wide=0.,sway=(0.,0.),shiver=0.,i=0,ear=0.,hang=True,rest=0.,let=0.,nod=9.,apart=.027):
        """one pose: bow 0..1 body bent forward, up/side/tilt of the head in degrees (absolute), eyes, mouth (say=(line,seconds)), ears fall by themselves; ear 0..1 lifts his left ear into the light.
        rest 0..1: the right paw goes from the lap to the thigh, let 0..1: the left paw on its way from the lap to the ear (nothing is held yet), nod: most degrees that a syllable may lift the head,
        apart: distance of the ears from his middle, a number or a function of the height above the seat"""
        R=s.R; bow=on(bow,40); eye=tuple(on(e,10) for e in eye); lids=on(lids,24)      # slow ways in small steps: fewer different pictures
        R.sit(edge=True,lean=5+13*bow); R.pose(legL=(-3-13*bow,0,2+9*bow),legR=(-3-13*bow,0,-2-9*bow)); o=0.; go=lambda a,b,x,up:tuple(p+(q-p)*x+(up*4*x*(1-x) if j==2 else 0) for j,(p,q) in enumerate(zip(a,b)))
        if rest: R.reach('R',go((-.009,-.064,.038),(-.045,-.064,.047),rest,.016),palm=go((.5,.3,-1),(-.1,0,-1),rest,0),elbow=(1.,.3,-.7))
        if let and ear<=0: R.reach('L',go(go((.007,-.066,.052),(.036,-.030,.100),let,0),go((.036,-.030,.100),(.064,-.020,.142),let,0),let,0),palm=go((-.5,.1,-1),(-.25,-1,0),let,0),elbow=(.95,.22,-.85)); R.pose(thumbL=(max(48*let,R.b.get('thumbL',(0,0,0))[0]),0,0))
        if say: o,w=lips(*say); open_=on(min(1.,1.1*o**.65),5); wide=on(w,3); up=up+min(3.6*open_,nod)      # the head lifts with every syllable
        R.look(up=up,side=side,tilt=tilt); R.gaze(eye[0],eye[1],lids=lids,brow=brow)
        R.mouth(open_,wide)
        if shiver: R.tremble(i,shiver)
        if ear>0: R.lift(on(ear,24),sway=sway,apart=apart)
        elif hang: R.hang(sway=sway,apart=apart)
class ears(Witness):
    """two very long ears in the black; the camera climbs along them to the face"""
    box=False; cut=dict(dust=.4,vignette=.35,push=(2.0,4.75,1.10,.5,.36),labels=[dict(name='e2',t0=0.,t1=1.85,x=.5,y=.115,w=.62,rot=-2,big=True),dict(name='rabbit',t0=1.88,t1=4.75,x=.76,y=.13,w=.38)])
    def build(s):
        super().build(); s.do(1.,up=-54); bpy.context.view_layer.update(); s.key(.0)
        s.back=[s.lamp('AREA',(.16,-.42,.08),(.03,.08,.02),1.,'#dfe8ff',.10,on=s.earso,block=s.earso),s.lamp('AREA',(-.20,-.40,.12),(-.03,.08,.02),1.,'#dfe8ff',.10,on=s.earso,block=s.earso)]
    def act(s,t):
        i=q=int(round(t*12)); v=t-s.cue['r1']; t=k(t,(0,0.),(1.,2.,'lin'),(4.75,5.75,'lin')); u=k(t,(0,0.),(.2,.02),(2.6,1.,'io'),(5.75,1.))
        b=k(t,(0,1.),(2.1,1.),(2.75,.42,'io'),(5.75,.42)); up=k(t,(0,-54.),(2.1,-54.),(2.75,-9.,'over'),(4.3,-9.),(4.5,-7.),(5.1,-12.),(5.45,-17.)); lids=k(t,(0,.0),(2.9,.0),(3.05,.86,'out'),(3.25,.72),(5.1,.72),(5.4,.42)); sw=k(t,(0,0.),(2.1,0.),(2.5,-.18),(2.83,.10),(3.1,-.04),(3.3,0.)); sh=k(t,(0,.0),(3.3,.0),(4.4,.0),(4.5,.45),(5.2,.25),(5.6,0.))
        s.do(b,up=on(up,2),eye=(0,k(t,(0,-.6),(3.3,-.3),(4.3,.25),(5.1,.1),(5.45,-.7))),lids=lids,brow=.8,say=('r1',v),sway=(0,on(sw,30)),shiver=sh,i=i//2)
        # sharp on the glowing ears first, then on the face
        s.cam.look(s.p(-.01,.62,-.06+.19*u),s.p(0,.06,-.02+.205*u),20,5.6,s.p(0,{14:.150,15:.135,16:.122,17:.100}.get(q,.160 if q<14 else .08),-.03+.2*u)); f=k(t,(0,.0),(1.5,.0),(2.7,1.)); s.back[0].data.energy,s.back[1].data.energy=1.7-1.35*f,1.2-.95*f; s.main.data.energy=26*f; s.fillo.data.energy=.55*f; s.under.data.energy=s.CHIN*1.35*f; s.r1.data.energy=3.2*f; s.r2.data.energy=2.2*f
class climb(Witness):
    """no ... the judge's ears. Before he says her name he looks higher and higher, step by step; the camera comes closer and leaves more and more darkness above him"""
    cut=dict(vignette=.35,dolly=[(0.,1.,.5,.12),(3.8,1.17,.5,.12)])
    def build(s): super().build(); s.key()
    def act(s,t):
        i=int(round(t*12)); v=t-s.cue['r2']; side=k(t,(0,0.),(.5,0.),(.67,-15.),(.92,13.),(1.08,0.,'out')); up=k(t,(0,-17.),(.33,-17.),(.5,-11.,'out'),(1.0,-11.),(1.42,-13.),(1.58,-4.,'over'),(1.84,-4.),(2.0,15.,'over'),(3.2,15.),(3.4,20.),(3.9,19.)); eu=k(t,(0,-.6),(.45,-.6),(.6,-.1),(1.0,-.1),(1.1,.95,'snap'),(4.25,.95)); lids=k(t,(0,.55),(.45,.55),(.55,.72),(1.0,.72),(1.12,.95),(3.3,.95),(4.25,.95))
        s.do(k(t,(0,.42),(1.42,.42),(2.0,.12)),up=on(up,2),side=on(side,1),tilt=0,eye=(0,eu),lids=lids,brow=.9,say=('r2',v),sway=(on(k(t,(0,0.),(.5,0.),(.75,.16),(1.0,-.14),(1.2,.05),(1.35,0.)),25),on(k(t,(0,0.),(1.42,0.),(1.6,-.10),(1.8,.04),(2.0,-.10),(2.25,.05),(2.45,0.)),25)),shiver=k(t,(0,0.),(2.4,0.),(3.3,.3),(4.25,.35)),i=i//2,
            apart=(lambda z:np.interp(z,[.030,.105],[.0625,.027])) if 7<=i<=15 else .027)      # while he shakes his head the ends of the ears stay outside the knees
        if i in(27,28): s.R.blink((.7,1.)[i-27])
        u=k(t,(0,0.),(.9,0.),(2.1,1.,'io'),(4.25,1.15)); s.cam.look(s.p(-.02,.70,.20-.14*u),s.p(0,.0,.158+.022*u),20.5,5.6,s.p(0,.090-.030*u,.19))
class cloth(Witness):
    """his ears are only cloth: the light shines through"""
    CAM=(-.06,.55,.17)
    def build(s): super().build(); s.key(.66); s.do(ear=1.,up=-6,side=0); bpy.context.view_layer.update(); s.B=s.R.backlight(s.p(*s.CAM),color='#ffeedd')
    def act(s,t):
        i=int(round(t*12)); v=t-s.cue['r3']; t=k(t,(0,0.),(.7,.7,'lin'),(2.,2.2,'lin'),(3.59,4.05,'lin'),(4.74,5.20,'lin')); e=k(t,(0,0.),(2.2,0.),(2.95,1.,'io'),(5.2,1.)); up=k(t,(0,-18.),(.33,-8.),(1.3,-7.),(2.1,-13.),(2.6,-8.),(4.05,-8.),(4.3,-3.,'over'),(5.2,-4.)); side=k(t,(0,0.),(2.2,0.),(2.6,13.),(4.05,13.),(4.3,-2.,'over'),(5.2,-2.)); tilt=k(t,(0,0.),(2.2,0.),(2.75,-5.),(4.05,-5.),(4.3,3.),(5.2,3.))
        eye=(k(t,(0,0.),(2.0,0.),(2.15,.9,'snap'),(3.95,.9),(4.1,-.15,'snap')),k(t,(0,-.6),(.35,-.6),(.5,-.2),(2.0,-.4),(2.2,-.1),(3.95,-.1),(4.1,.12)))
        s.do(.15,up=on(up,2),side=on(side,1),tilt=tilt,eye=eye,lids=k(t,(0,.5),(.35,.5),(.5,.70),(1.9,.6),(2.2,.78),(5.2,.74)),brow=.8,say=('r3',v),sway=(0,0),ear=e,let={23:.3,24:.58}.get(i,0.),rest=k(i,(22,0.),(25,1.)),
            apart=(lambda z:np.interp(z,[.180,.200,.236,.250],[.027,.060,.060,.027])) if i==27 else .027)      # in this one pose the ear would cut through the eye
        if i in(43,44): s.R.blink((.6,1.)[i-43])
        s.cam.look(s.p(*s.CAM),s.p(.062,.0,.180),24.5,6.5,s.p(.05,.072,.19))
class both(Witness):
    """both of them said the same words. Her face stays up and speaks to the end; the prosecutor listens with his mouth shut, the accusing arm sinks word by word. Only at the last word his jaw falls, in three steps, and stays open"""
    STEP=[(0.,0.),(.42,.0),(.50,.20),(.75,.16),(1.33,.16),(1.42,.42),(1.67,.38),(1.75,.38),(1.83,.62),(2.08,.58),(2.42,.58),(2.50,.85),(2.67,1.04),(2.83,1.)]; JAW=[(0.,0.),(2.37,0.),(2.42,.35),(2.54,.35),(2.58,.72),(2.71,.72),(2.75,1.)]; DX,DY=-.215,.02
    def build(s):
        from dino import dino; super().build(); s.key(1.5); s.D=dino(loc=s.p(s.DX,s.DY,-.18),rot=(0,0,s.TURN+26)); d=[o for o in s.D.root.children_recursive if o.type!='EMPTY']; h=(s.DX,s.DY,.17); s.dl=[s.lamp('SPOT',(-.55,.75,.75),h,24.,WHITE,.03,26,.7,on=d),s.lamp('AREA',(.05,.75,.10),h,.5,'#dfe6ff',.3,on=d),s.lamp('AREA',(-.70,-.35,.45),h,5.,'#a9bdff',.12,on=d),s.lamp('AREA',(.10,-.45,.45),h,3.,'#a9bdff',.12,on=d)]; s.act(0)
    def act(s,t):
        i=int(round(t*12)); v=t-s.cue['r4']; a,j=k(t,*s.STEP,ease='lin'),k(t,*s.JAW,ease='lin'); e=k(t,(0,1.),(.15,1.),(.94,.0,'io')); d=k(t,(2.67,0.),(2.92,1.,'lin')); up=k(t,(0,-6.),(.4,-9.),(1.25,-9.),(1.42,-6.),(2.2,-6.),(2.33,-3.),(2.67,-4.),(2.92,-13.,'lin'))      # d: when everything is said, she sinks into herself
        s.do(k(t,(0,.15),(.92,.26))+.24*d,up=on(up,2),side=k(t,(0,4.),(.67,0.)),eye=(0,on(k(t,(0,0.),(.45,-.25))-.5*d,8)),lids=on(k(t,(0,.7),(.5,.62))-.26*d,12),brow=.9,say=('r4',v),ear=e if e>.03 else 0.,let={11:.6,12:.22}.get(i,0.),rest={11:.55,12:.12}.get(i,float(i<11)))
        if i in(14,15): s.R.blink((.6,1.)[i-14])
        D=s.D; D.pose(spine=(7-6*a,0,0),neck=(2+5*a,0,0),head=(-6+9*a,0,4*a),jaw=(3+27*j,0,0),armL=(0,0,0),foreL=(0,0,0),thumbL=(0,0,0)); D.point('L',s.p(.02,.15,.18) if i<6 else s.p(.02,.06,.17),amount=max(.02,1-a)); D.face(lids=.26-.26*a,low=.3*(1-a),frown=.9-1.7*a,lift=.35*a); D.look(s.p(-.01,.05,.20)); s.cam.look(s.p(-.02,1.02,.10),s.p(-.097,.0,.090),24,3.2,s.p(s.DX,s.DY+.1,.18))
class words(Witness):
    """the sentence. Then the gap once more: two shadows back to back, and two seconds of nothing"""
    cut=dict(vignette=.35)
    def build(s):
        from gap import gap; s.S=S=Sets(); s.G=gap(); s.G.apart(); S.keep('gap'); super().build(); s.key(); S.keep('court'); S.use('court')
    def act(s,t):
        i=int(round(t*12)); v=t-s.cue['r5']
        if t<s.M['cut']-.01:
            s.S.use('court'); s.do(k(t,(0,.30),(2.4,.36)),up=on(k(t,(0,-12.),(.4,-3.),(1.6,-3.),(2.4,-9.)),2),eye=(0,-.1),lids=k(t,(0,.5),(.17,.5),(.33,.0,'out'),(2.4,.0)),brow=1.,say=('r5',v),shiver=k(t,(0,0.),(.4,.15),(2.4,.22)),i=i//2,nod=1.8 if i<12 else 9.); s.cam.look(s.p(-.03,.47,.150),s.p(0,.0,.185),20.5,6.5,s.p(0,.085,.19))      # sharp at the eyes, not in the middle of the head
        else: s.S.use('gap'); s.G.camera(s.cam)
