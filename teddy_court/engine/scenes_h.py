"""scenes_h.py - her face: any, silence, object, proof, andme, tang. The girl stands on the saucer of the accused, her backpack on her back, and faces the opening of the tent (-Y)."""
from stage import *
from scenes_e import her,hidden,SUNK,BESIDE
STRAP=((.112,-.128,.565),(1,.55,-1.),(-1,-.10,.45),(0,1,.15))      # her fists close round the straps in front of the shoulders: wrist, elbow, fingers, palm (seen from the root)
def straps(G,sides='LR',dz=0.):
    """hands at the straps of the backpack, like a child on the way to school"""
    p,e,f,q=STRAP; [G.hand(a,'hold').sleeve(a,.8).reach(a,((1 if a=='L' else -1)*p[0],p[1],p[2]+dz),elbow=e,fingers=f,palm=q,at='root') for a in sides]; return G
class Her(Shot):
    """common stage: the little tent, the girl on the saucer in coat, scarf and backpack; the torch on the floor lights her from low on her right side. From `proof` on warm light falls in from the open blankets before her"""
    grade=dict(exposure=.55,bloom=.14); cut=dict(vignette=.32); UPTO=(.03,.0,.84); POSE='together'; WARM=0.
    def build(s):
        s.W=T=Tent(); T.warm(s.WARM); T.C.hide('front'); s.G=G=her(s.POSE,(0,0,SAUCER),pack=True); s.ready(G); G.settle(); s.p=G.state(); T.lay(T.REST[0],s.UPTO); bpy.context.view_layer.update(); s.h=G.head.root.matrix_world.translation.copy(); s.n0=math.degrees(G.j['neck'].rotation_euler[0]); s.lights()
    def ready(s,G): straps(G)
    def lights(s): s.l=hidden(lamp('AREA',(.75,.35,1.15),(0,-.02,.85),3.2,'#8fa8ff',.25)); s.W.fill(1.1)
    def eyes(s): return s.h+Vector((0,-.10,.124))
    def talk(s,line,t,**k): o,w=lips(line,t-s.cue[line]) if line else (0.,0.); s.G.head.say(on(o,5),on(w,3),**k)
    def nod(s,x=0.,z=0.,y=0.): s.G.set(s.p); s.G.pose(neck=(s.n0+on(x,1),on(y,1),on(z,1)))
class any(Her):
    """any objections? very calm. She looks from one toy to the other: the dinosaur on her right, the rabbit on her left, the bear at her feet"""
    def act(s,t):
        z=k(t,(0,-19.),(.50,-19.),(.75,0.,'io'),(1.17,0.),(1.42,17.,'io'),(2.45,17.)); g=k(t,(0,-.6),(.42,-.6),(.5,.3),(.75,0.),(1.08,0.),(1.17,.7),(1.42,.45),(1.92,.45),(2.0,-.5),(2.45,-.5)); y=k(t,(0,-.45),(.42,-.45),(.5,0.),(1.08,0.),(1.17,-.4),(2.0,-.75),(2.45,-.75)); b=1. if 1.99<t<2.09 or .41<t<.51 else 0.
        s.nod(4 if y<-.1 else 1.,z); s.talk('g5',t,gaze=(on(g,10),on(y,10)),lids=(max(b,.12),)*2,brow=(0,.12)); e=s.eyes(); s.cam.look((.04,-1.10,e.z-.20),(0,0,e.z-.045),25,2.6,tuple(e)); s.G.head.eyelight((.04,-1.10,e.z-.20))
class silence(Her):
    """nobody answers. (a) she stands the dinosaur on his feet again and waits for him; he tips over (b) the rabbit (c) the bear. The longest five seconds of the film"""
    POSE='crouch'; CUT1,CUT2=3.13,4.08; D0=(-.055,-.325,0); TURN=8.
    def ready(s,G): G.reach('R',(-.150,-.150,.300),elbow=(1,.3,-.2),fingers=(.35,-1,-.4),palm=(-.2,.1,-1),at='root'); G.reach('L',(.120,-.17,.33),elbow=(1,.3,-.2),fingers=(-.3,-1,-.3),palm=(0,0,-1),at='root'); G.sleeve('R',.8).sleeve('L',.8)
    def build(s):
        from dino import dino; from rabbit import rabbit; s.D=dino(); s.D.pose(jaw=(9,0,0),spine=(3,0,0)); s.D.face(lids=.35,frown=.2); super().build()
        s.R=r=rabbit(loc=(.52,.235,.18),rot=(0,0,-34)); r.limp('sit',edge=True); s.B=b=bear(rot=(0,0,BESIDE[3]),**FUR); b.pose(**SUNK); b.root.location=BESIDE[:3]; s.a=hidden(lamp('SPOT',(-.60,-1.15,.62),(0,-.10,.38),17.,'#e6edff',.10,30,.9)); s.b=hidden(lamp('SPOT',(-.10,-.75,.55),(.52,.20,.34),13.,'#e6edff',.08,22,.9)); s.c=hidden(lamp('SPOT',(-.75,-.75,.42),(-.285,.10,.16),7.,'#e6edff',.05,20,.9),lamp('AREA',(.15,-.55,.35),(-.285,.10,.16),.35,'#dfe8ff',.06))
    def act(s,t):
        a=t<s.CUT1; b=not a and t<s.CUT2; s.a.hide_render=not a; s.b.hide_render=not b; [setattr(l,'hide_render',a or b) for l in s.c]; s.W.fill(.8)
        if a:
            G,D=s.G,s.D; u=k(t,(0,1.),(.33,1.),(.92,-.03,'io'),(1.0,.02),(1.08,0.)); f=k(t,(0,0.),(2.17,0.),(2.33,.05,'in'),(2.83,1.,'in'),(2.92,.985),(3.0,1.)); G.set(s.p)
            if f<=0: D.fall(max(0.,u),to=1,loc=s.D0,turn=s.TURN)
            else: D.fall(f,to=-1,loc=s.D0,turn=s.TURN)
            bpy.context.view_layer.update(); m=D.root.matrix_world; at=m@Vector((.062,.012,.205)); r=k(t,(0,0.),(.0,0.),(.25,1.,'io'),(1.08,1.),(1.42,0.,'io')); free=Vector((.150,-.215,.30)); q=free.lerp(at,on(r,24)); L=k(t,(0,0.),(1.42,0.),(2.2,0.)); G.hand('L','relaxed').reach('L',tuple(q),elbow=(1,.5,.1),fingers=(-.75,-.75,-.35),palm=(-.8,.1,-.45))
            d=D.root.matrix_world@Vector((0,-.03,.20)); lk=k(t,(0,0.),(1.25,0.),(1.42,1.),(2.42,1.),(2.75,0.,'io')); fall=k(t,(2.25,0.),(2.83,1.)); s.G.pose(neck=(s.n0+on(8-6*lk,1),0,on(4*(1-lk)-10*fall,1)+3)); bl=1. if 1.74<t<1.84 else 0.
            G.head.face('M',lids=(max(bl,.05),)*2,brow=(.35*lk,.25),gaze=(k(t,(0,.2),(.9,0.),(2.33,0.),(2.75,-.45)),k(t,(0,-.8),(.9,-.55),(2.33,-.5),(2.75,-.95)))); s.cam.look((.07,-1.52,.26),(.0,-.10,.345),25.5,3.2,(0,-.25,.35)); G.head.eyelight((.07,-1.52,.26))
        elif b: s.cam.look((.30,-.62,.33),(.525,.20,.315),24,3.2,(.51,.13,.36))
        else: s.cam.look((-.235,-.60,.095),(-.283,.10,.150),19.5,3.2,(-.285,.03,.18))
class object(Her):
    """over her shoulder: the closed tent, black. Then a voice that is not hers, and four big fingers in the slit; with them the first thread of warm light"""
    grade=dict(exposure=.65,bloom=.18)
    def build(s):
        from parents_body import father; from heads_parents import father_head; super().build(); T=s.W; T.C.show('front'); T.C.hide('tower','table','back','rack',solid=True); s.F=F=father(father_head,loc=(.02,-1.10,0),rot=(0,0,180)); F.kneel(sit=.1,lean=6); s.w=hidden(lamp('AREA',(.05,-1.75,1.0),(0,-.8,.8),1.,'#ffb869',.35))
        s.r=hidden(lamp('SPOT',(-.75,.10,.12),(0,.02,.80),16.,'#e6edff',.05,40,.9),lamp('AREA',(.85,-.45,1.15),(0,0,.8),3.4,'#8fa8ff',.25))
    def act(s,t):
        F,T=s.F,s.W; o=k(t,(0,0.),(2.42,0.),(2.75,1.,'out'),(3.2,1.25)); T.C.slit(.012+.030*o,.004+.055*o); s.w.data.energy=26.*o; s.w.hide_render=o<=0; F.show(o>0); w=k(t,(2.42,0.),(2.58,1.,'out')); up=k(t,(0,0.),(2.33,0.),(2.58,1.,'out')); s.nod(17-15*up)
        if o>0: F.grasp('R',F.here((.006,-.812+.05*(1-w),.90)),fingers=(.95,.35,0),thumb=(0,0,1),kind='hold')
        s.cam.look((.37,.98,1.02),(.035,-.80,.80),33,3.2,(.03,-.4,.9))
class proof(Her):
    """she is the judge again: wipes her nose with the sleeve that is too long, then strict"""
    WARM=1.
    def lights(s): s.l=hidden(lamp('AREA',(.55,-1.10,1.25),(0,0,.85),5.,'#ffcf98',.4),lamp('AREA',(-.75,.35,1.15),(0,-.02,.85),2.4,'#8fa8ff',.25)); s.W.fill(.35); s.wipe()
    def wipe(s): G=s.G; G.take('wipe'); G.sleeve('R',0.); straps(G,'L'); s.q=G.state(); G.set(s.p); straps(G)
    def act(s,t):
        G=s.G; e=s.eyes(); w=t<.40
        if w: G.set(s.q); G.hand('R','relaxed').sleeve('R',0.); x=(0,-9,-2,7,0)[min(4,int(t*12+.01))]; G.pose(neck=(12,0,-8+x)); G.head.face('M',lids=(.75,.75),brow=(-.2,-.2),mood=-.2)
        else: r=k(t,(.40,0.),(.60,1.,'out')); G.tween(s.q,s.p,on(r,12)); G.hand('R','hold' if r>.6 else 'relaxed').sleeve('R',.8*r); G.pose(neck=(s.n0+8-9*r,0,0)); s.talk('g6',t,lids=(.14,.14),brow=(-.1,-.55*r))
        s.cam.look((.10,-1.10,e.z-.04),(0,0,e.z-.05),25.5,2.6,tuple(e)); G.head.eyelight((.10,-1.10,e.z-.04))
class andme(Her):
    """and I? She looks at the sock, then up at them. No judge any more"""
    WARM=1.; lights=lambda s:proof.lights(s); wipe=lambda s:None
    def act(s,t):
        u=k(t,(0,0.),(.67,0.),(1.0,1.,'io')); v=k(t,(0,0.),(1.67,0.),(1.92,1.,'io')); b=1. if .74<t<.84 or 2.57<t<2.68 else 0.; s.nod(15-15*u+2*v,-6*(1-u)+7*u-12*v); s.talk('g9',t,gaze=(on(.15*(1-u)+.35*u*(1-v)-.35*v,10),on(-.85*(1-u)+.30*u,10)),lids=(max(b,.22-.14*u),)*2,brow=(on(.15+.35*u,6),on(.45+.25*u,6)),mood=on(-.15-.25*v,8),tear=on(.10+.12*v,20)); e=s.eyes(); s.cam.look((.10,-.98,e.z+.05),(0,0,e.z-.045),24,2.2,tuple(e)); s.G.head.eyelight((.10,-.98,e.z+.05))
class tang(Her):
    """she wants to stay a judge. Chin, one tear, a hammer made of breath; then the torch clicks off"""
    WARM=1.; lights=lambda s:proof.lights(s); wipe=lambda s:None; OFF=2.75; grade=dict(exposure=.55,bloom=.18)
    def act(s,t):
        e=s.eyes(); off=t>=s.OFF-.01
        if off and not hasattr(s,'_lit'): s._lit=[(o,o.hide_render) for o in bpy.data.objects if o.type=='LIGHT']
        if hasattr(s,'_lit'): [setattr(o,'hide_render',True if off else h) for o,h in s._lit]
        if hasattr(s.W.torch,'on'): s.W.torch.on(not off)
        world('#0a1022',0. if off else .02); q=k(t,(0,0.),(.5,.35),(1.0,.55),(1.67,.85),(2.4,1.)); c=(0,.16,-.06,.12)[int(t*12+.01)%4]*k(t,(0,0.),(.4,1.),(1.75,1.),(1.95,0.)); shut=k(t,(0,0.),(2.42,0.),(2.58,1.)); s.nod(2+6*shut,0.,2.); s.talk('g8',t,mood=on(-.45-.4*q+c,16),tear=k(t,(0,.25),(.67,.60),(1.08,.70),(1.92,1.)),lids=(max(shut,.10+.08*q),)*2,brow=(on(.15+.15*q,8),on(.45+.45*q,8)),gaze=(0,.05),blush=.75); s.cam.look((.03,-.92,e.z-.02),(0,0,e.z-.045),21.5,2.4,tuple(e)); s.G.head.eyelight((.03,-.92,e.z-.02),1.3)
