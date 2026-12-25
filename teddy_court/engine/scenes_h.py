"""scenes_h.py - her face: any, silence, object, proof, andme, tang. The girl stands on the saucer of the accused, her backpack on her back, and faces the opening of the tent (-Y)."""
from stage import *
from scenes_e import her,hidden,SUNK,BESIDE
STRAP=((.118,-.150,.618),(1,.40,-1.),(-1,-.15,.55),(0,1,.15))      # her fists close round the straps in front of the shoulders: wrist, elbow, fingers, palm (seen from the root)
def straps(G,sides='LR',dz=0.):
    """hands at the straps of the backpack, like a child on the way to school"""
    p,e,f,q=STRAP; [G.hand(a,'hold').sleeve(a,.8).reach(a,((1 if a=='L' else -1)*p[0],p[1],p[2]+dz),elbow=e,fingers=f,palm=q,at='root') for a in sides]; return G
class Her(Shot):
    """common stage: the little tent, the girl on the saucer in coat, scarf and backpack; the torch on the floor lights her from low on her right side. From `proof` on warm light falls in from the open blankets before her"""
    grade=dict(exposure=.90,bloom=.14); cut=dict(vignette=.32); UPTO=(.03,.0,.84); POSE='together'; WARM=0.; TURN=0.
    def build(s):
        s.W=T=Tent(slit=(.75,.50) if s.WARM else (0.,0.)); T.warm(s.WARM); T.C.hide('front'); s.G=G=her(s.POSE,(0,0,SAUCER),rot=(0,0,s.TURN),pack=True); s.ready(G); G.settle(); s.p=G.state(); T.lay(T.REST[0],s.UPTO); bpy.context.view_layer.update(); s.h=G.head.root.matrix_world.translation.copy(); s.n0=math.degrees(G.j['neck'].rotation_euler[0]); s.lights()
    def ready(s,G): straps(G)
    def lights(s):
        h=tuple(s.eyes()); s.l=hidden(lamp('SPOT',(-.36,-.75,.46),h,15.,'#eaf0ff',.10,36,.9),lamp('AREA',(.75,.35,1.15),(0,-.02,.85),4.2,'#8fa8ff',.25)); s.W.fill(1.1)
    def eyes(s): return s.h+Vector((0,-.10,.124))
    def talk(s,line,t,**k): o,w=lips(line,t-s.cue[line]) if line else (0.,0.); s.G.head.say(on(o,5),on(w,3),**k)
    def nod(s,x=0.,z=0.,y=0.): s.G.set(s.p); s.G.pose(neck=(s.n0+on(x,1),on(y,1),on(z,1)))
class any(Her):
    """any objections? very calm. She looks from one toy to the other: the dinosaur on her right, the rabbit on her left, the bear at her feet. She stands half turned, so that one sees what she carries on her back"""
    TURN=13.
    def act(s,t):
        z=k(t,(0,-19.),(.50,-19.),(.75,0.,'io'),(1.17,0.),(1.42,17.,'io'),(2.45,17.)); g=k(t,(0,-.6),(.42,-.6),(.5,.3),(.75,0.),(1.08,0.),(1.17,.7),(1.42,.45),(1.92,.45),(2.0,-.5),(2.45,-.5)); y=k(t,(0,-.45),(.42,-.45),(.5,0.),(1.08,0.),(1.17,-.4),(2.0,-.75),(2.45,-.75)); b=1. if 1.99<t<2.09 or .41<t<.51 else 0.
        s.nod(4 if y<-.1 else 1.,z-s.TURN); s.talk('g5',t,gaze=(on(g,10),on(y,10)),lids=(max(b,.12),)*2,brow=(0,.12)); e=s.eyes(); s.cam.look((.0,-1.14,e.z-.20),(-.035,0,e.z-.050),26.5,2.6,tuple(e)); s.G.head.eyelight((.0,-1.14,e.z-.20))
class silence(Her):
    """nobody answers. (a) her hands stand the dinosaur on his feet again and wait for him; he tips over. Her face is not in the picture: nobody has seen her cry (b) the rabbit (c) the bear. The longest five seconds of the film"""
    POSE='crouch'; CUT1,CUT2=3.13,4.08; D0=(-.030,-.330,0); LEAN=12.
    def ready(s,G): G.reach('R',(-.165,-.190,.262),elbow=(1,.3,-.2),fingers=(.35,-1,-.35),palm=(.2,.1,-1),at='root'); G.reach('L',(.165,-.190,.262),elbow=(1,.3,-.2),fingers=(.35,-1,-.35),palm=(.2,.1,-1),at='root'); G.sleeve('R',.8).sleeve('L',.8)
    def build(s):
        from dino import dino; from rabbit import rabbit; s.D=dino(); s.D.pose(jaw=(9,0,0),spine=(3,0,0)); s.D.face(lids=.35,frown=.2); super().build()
        s.R=r=rabbit(loc=(.52,.235,.18),rot=(0,0,-34)); r.limp('sit',edge=True); s.B=b=bear(rot=(0,0,BESIDE[3]),**FUR); b.pose(**SUNK); b.root.location=BESIDE[:3]
        s.a=hidden(lamp('SPOT',(-.34,-.77,.50),(-.03,-.33,.16),13.,'#e6edff',.07,48,.85),lamp('AREA',(.62,.10,.62),(0,-.30,.15),9.,'#8fa8ff',.18)); s.b=hidden(lamp('SPOT',(-.20,-.62,.60),(.50,.20,.34),34.,'#e6edff',.05,24,.9)); s.c=hidden(lamp('SPOT',(-.75,-.75,.42),(-.285,.10,.16),11.,'#e6edff',.05,20,.9),lamp('AREA',(.15,-.55,.35),(-.285,.10,.16),.35,'#dfe8ff',.06))
    def lights(s): pass
    def act(s,t):
        a=t<s.CUT1; b=not a and t<s.CUT2; [setattr(l,'hide_render',not a) for l in s.a]; s.b.hide_render=not b; [setattr(l,'hide_render',a or b) for l in s.c]; s.W.fill(.7); s.D.show(a); s.G.show(a)
        if a:
            G,D=s.G,s.D; u=k(t,(0,1.),(.33,1.),(.92,-.03,'io'),(1.0,.02),(1.08,0.)); f=k(t,(0,0.),(2.17,0.),(2.33,.05,'in'),(2.83,1.,'in'),(2.92,.985),(3.0,1.)); G.set(s.p)
            D.fall(max(0.,u),to=1,loc=s.D0,turn=s.LEAN) if f<=0 else D.fall(f,to=-1,loc=s.D0,turn=s.LEAN); bpy.context.view_layer.update(); m=D.root.matrix_world
            # both hands take him at the sides of his head; they let go carefully and stay near, in case he falls; when he falls they come too late, and then they sink
            r=k(t,(0,0.),(.25,1.,'io'),(1.08,1.),(1.33,.62,'io'),(1.58,.55),(2.33,.55),(2.58,.80,'out'),(2.83,.45),(3.1,.25,'io'))
            for q,sd in (('L',1),('R',-1)): near=m@Vector((sd*.078,.020,.185)); free=Vector((sd*.165,-.190,.262)); p=free.lerp(near if f<=0 or r<.7 else Vector((near.x*.4+sd*.05,near.y,.20)),on(r,24)) if f<=.5 else free.lerp(Vector((sd*.09-.05,-.33,.20)),on(r,24)); G.hand(q,'relaxed').reach(q,tuple(p),elbow=(1,.5,.1),fingers=(-.45,-1,-.35),palm=(-.9,.1,-.35))
            s.cam.look((.05,-1.30,.40),(-.020,-.325,.140),23.5,3.2,(0,-.36,.16))
        elif b: s.cam.look((.12,-.46,.34),(.490,.205,.300),25.5,3.2,(.46,.16,.34))
        else: s.cam.look((-.235,-.60,.095),(-.283,.10,.150),19.5,3.2,(-.285,.03,.18))
class object(Her):
    """from behind: a small girl with a backpack before a closed black tent. Then a voice that is not hers, and four big fingers in the slit; with them the first thread of warm light"""
    grade=dict(exposure=.95,bloom=.18)
    def build(s):
        from parents_body import father; from heads_parents import father_head; super().build(); T=s.W; T.C.show('front'); T.C.hide('tower','table','back','rack',solid=True); s.F=F=father(father_head,loc=(.24,-1.12,.20),rot=(0,0,180)); F.kneel(sit=0.,lean=3,y=.02); s.w=hidden(lamp('AREA',(-.22,-4.40,.42),(0,-.8,.95),1.,'#ffb869',.16)); s.room=mesh('room',[(-1.6,-3.3,-.1),(1.6,-3.3,-.1),(1.6,-3.3,2.6),(-1.6,-3.3,2.6)],[(0,1,2,3)],glow('#c9772a',.55,'room')); s.room.visible_diffuse=s.room.visible_shadow=False
        s.r=hidden(lamp('SPOT',(-.95,1.20,.95),(0,.08,.76),50.,'#dfe8ff',.10,48,.9),lamp('AREA',(.75,-.35,1.25),(0,0,.8),6.,'#8fa8ff',.25),lamp('AREA',(-.55,-.50,.95),(0,0,.80),3.,'#c9d8ff',.12),lamp('SPOT',(-.42,.10,1.18),(0,-.81,1.285),13.,'#eef3ff',.04,13,.6))
    def lights(s): pass
    def act(s,t):
        F,T=s.F,s.W; o=k(t,(0,0.),(2.42,0.),(2.75,1.,'out'),(3.2,1.25)); T.C.slit(.012+.020*o,.004+.095*o); s.w.data.energy=270.*o; s.w.hide_render=o<=0; s.room.hide_render=s.r[3].hide_render=o<=0; F.show(o>0); w=k(t,(2.42,0.),(2.58,1.,'out')); up=k(t,(0,0.),(2.33,0.),(2.58,1.,'out')); s.nod(17-15*up)
        if o>0: F.look(F.here((0,.2,.95))); F.grasp('L',F.here((-.004,-.812-.05*(1-w),1.285)),fingers=(.95,.35,0),thumb=(0,0,1),kind='hold')
        s.cam.look((.10,2.30,1.02),(.0,-.10,.675),24.5,3.2,(.0,-.2,.9))
class proof(Her):
    """she is the judge again: wipes her nose with the sleeve that is too long, then strict"""
    WARM=.55; grade=dict(exposure=.25,bloom=.14)
    def lights(s): s.l=hidden(lamp('AREA',(.27,-1.15,1.02),(0,0,.85),4.,'#ffcf98',.30),lamp('AREA',(-.75,.35,1.15),(0,-.02,.85),3.,'#8fa8ff',.25)); s.W.fill(.35); s.wipe()
    def wipe(s): G=s.G; G.take('wipe'); G.sleeve('R',0.); straps(G,'L'); s.q=G.state(); G.set(s.p); straps(G)
    def act(s,t):
        G=s.G; e=s.eyes(); w=t<.40
        if w: G.set(s.q); G.hand('R','relaxed').sleeve('R',0.); x=(0,-9,-2,7,0)[min(4,int(t*12+.01))]; G.pose(neck=(12,0,-8+x)); G.head.face('M',lids=(.75,.75),brow=(-.2,-.2),mood=-.2)
        else: r=k(t,(.40,0.),(.60,1.,'out')); G.tween(s.q,s.p,on(r,12)); G.hand('R','hold' if r>.6 else 'relaxed').sleeve('R',.8*r); G.pose(neck=(s.n0+8-9*r,0,0)); s.talk('g6',t,lids=(.14,.14),brow=(-.1,-.55*r))
        s.cam.look((.10,-1.10,e.z-.04),(0,0,e.z-.05),25.5,2.6,tuple(e)); G.head.eyelight((.10,-1.10,e.z-.04))
class andme(Her):
    """and I? She looks at the sock, then up at them. No judge any more"""
    WARM=.55; grade=dict(exposure=.25,bloom=.14); lights=lambda s:proof.lights(s); wipe=lambda s:None
    def act(s,t):
        u=k(t,(0,0.),(.67,0.),(1.0,1.,'io')); v=k(t,(0,0.),(1.67,0.),(1.92,1.,'io')); b=1. if .74<t<.84 or 2.57<t<2.68 else 0.; s.nod(15-15*u+2*v,-6*(1-u)+7*u-12*v); s.talk('g9',t,gaze=(on(.15*(1-u)+.35*u*(1-v)-.35*v,10),on(-.85*(1-u)+.30*u,10)),lids=(max(b,.22-.14*u),)*2,brow=(on(.15+.35*u,6),on(.45+.25*u,6)),mood=on(-.15-.25*v,8),tear=on(.10+.12*v,20)); e=s.eyes(); s.cam.look((.10,-.98,e.z+.05),(0,0,e.z-.045),24,2.2,tuple(e)); s.G.head.eyelight((.10,-.98,e.z+.05))
class tang(Her):
    """she wants to stay a judge. Chin, one tear, a hammer made of breath; then the torch clicks off"""
    WARM=.55; lights=lambda s:proof.lights(s); wipe=lambda s:None; OFF=2.75; grade=dict(exposure=.25,bloom=.18)
    def act(s,t):
        e=s.eyes(); off=t>=s.OFF-.01
        if off and not hasattr(s,'_lit'): s._lit=[(o,o.hide_render) for o in bpy.data.objects if o.type=='LIGHT']
        if hasattr(s,'_lit'): [setattr(o,'hide_render',True if off else h) for o,h in s._lit]
        if hasattr(s.W.torch,'on'): s.W.torch.on(not off)
        world('#0a1022',0. if off else .02); q=k(t,(0,0.),(.5,.35),(1.0,.55),(1.67,.85),(2.4,1.)); c=(0,.16,-.06,.12)[int(t*12+.01)%4]*k(t,(0,0.),(.4,1.),(1.75,1.),(1.95,0.)); shut=k(t,(0,0.),(2.42,0.),(2.58,1.)); s.nod(2+6*shut,0.,2.); s.talk('g8',t,mood=on(-.45-.4*q+c,16),tear=k(t,(0,.25),(.67,.60),(1.08,.70),(1.92,1.)),lids=(max(shut,.10+.08*q),)*2,brow=(on(.15+.15*q,8),on(.45+.45*q,8)),gaze=(0,.05),blush=.75); s.cam.look((.03,-.92,e.z-.02),(0,0,e.z-.045),21.5,2.4,tuple(e)); s.G.head.eyelight((.03,-.92,e.z-.02),1.3)
