"""scenes_h.py - her face: any, silence, object, proof, andme, tang. The girl stands on the saucer of the accused and faces the opening of the tent (-Y)."""
from stage import *
def hidden(*L): [setattr(o,'visible_camera',False) for o in L]; return L if len(L)>1 else L[0]
class Her(Shot):
    """common stage: the little tent, the girl on the saucer in coat and scarf, the torch on the floor lights her from low on her right side"""
    grade=dict(exposure=.45,bloom=.12); cut=dict(vignette=.35); UPTO=(.03,.0,.80); POSE='together'; k=1.
    def build(s,slit=(0.,0.),warm=0.):
        from girl_body import girl; s.W=T=Tent(slit=slit); T.warm(warm); T.C.hide('front')
        s.G=G=girl(lambda p:girl_head(p,flat=True),loc=(0,0,SAUCER)); G.around(('floor',0.)); G.take(s.POSE); G.settle(); T.lay(T.REST[0],s.UPTO,k=s.k); bpy.context.view_layer.update(); s.h=G.head.root.matrix_world.translation.copy(); print('head',[round(v,3) for v in s.h])
    def eyes(s): return s.h+Vector((0,-.10,.124))
    def talk(s,line,t,**k): o,w=lips(line,t-s.cue[line]) if line else (0.,0.); s.G.head.say(on(o,5),on(w,3),**k)
class any(Her):
    """any objections? she looks from one toy to the other"""
    def act(s,t):
        s.talk('g5',t); e=s.eyes(); s.cam.look((.05,-1.05,e.z-.06),(0,0,e.z-.055),24,2.4,tuple(e))
class silence(Her):
    POSE='kneel'
    def build(s):
        super().build(); from dino import dino; from rabbit import rabbit
        s.D=dino(loc=(-.13,-.30,0),rot=(0,0,150)); s.B=bear(loc=(-.24,-.10,.085),rot=(0,0,10),**FUR); s.B.pose(**SIT); s.R=rabbit(loc=(.52,.22,.18),rot=(0,0,-20)); s.R.limp('sit',edge=True)
    def act(s,t):
        e=s.eyes()
        if t<3.15: s.cam.look((-.12,-1.25,.30),(-.03,0,.36),27,3.,tuple(e))
        elif t<4.10: s.cam.look((.45,-.55,.36),(.52,.22,.33),24,3.,(.52,.1,.33))
        else: s.cam.look((-.26,-.85,.20),(-.24,-.1,.23),22,3.,(-.24,-.2,.25))
class object(Her):
    def act(s,t): s.W.C.show('front'); s.cam.look((.30,1.0,1.05),(.05,-.4,.80),32,3.,(.05,0,.9))
class proof(Her):
    def build(s): super().build((.6,.2),1.); s.p0=s.G.state(); s.G.take('wipe'); s.p1=s.G.state()
    def act(s,t):
        s.G.tween(s.p1,s.p0,0. if t<.5 else 1.); s.talk('g6',t,brow=(0,-.5)); e=s.eyes(); s.cam.look((.12,-1.05,e.z-.04),(0,0,e.z-.07),27,2.4,tuple(e))
class andme(Her):
    def build(s): super().build((.6,.2),1.)
    def act(s,t): s.G.pose(neck=k(t,(0,(16,0,8)),(.7,(16,0,8)),(1.,(-3,0,5)))); s.talk('g9',t,gaze=(.3,-.8 if t<.7 else .3)); e=s.eyes(); s.cam.look((.22,-.85,e.z+.12),(0,0,e.z-.03),24,2.,tuple(e))
class tang(Her):
    def build(s): super().build((.6,.2),1.)
    def act(s,t): s.talk('g8',t,mood=-.7,tear=.8,lids=(1.,1.) if t>2.2 else (.1,.1),brow=(.2,.6)); e=s.eyes(); s.cam.look((.0,-.80,e.z-.03),(0,0,e.z-.03),19,2.,tuple(e))
