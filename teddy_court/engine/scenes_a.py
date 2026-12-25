"""scenes_a.py - episode 1: the accused"""
from stage import *
class tower(Shot):
    grade=dict(exposure=.55,bloom=.18); cut=dict(shake=[(0.,20,.35),(.31,16,.45)],dust=.7)
    def build(s):
        s.N=N=Night(.76,small=.52,slim=.84); N.C.hide('front'); s.B=N.bear; s.G=G=judge(N,'stand',up=-.10,head=girl_head); s.arm(0); G.settle(); N.behind(.82); N.hold(G,k=1.7,air=4.); G.head.face('M',lids=(1,1))
    def arm(s,h):
        """h: 0 the hammer lies on the table .. 1 it is raised"""
        G=s.G; G.pose(hips=(6,0,0),spine=(12,0,0),chest=(12,0,0),neck=(-2,0,0)); G.reach('L',(.40,-.38,.84),fingers=(.45,-1,-.05),palm=(-1,-.4,-.1),elbow=(1,.2,-.5),at='root'); G.sleeve('L',.55); G.reach('R',k(h,(0,(-.34,-.30,.50)),(1,(-.44,-.14,1.02))),fingers=(-.3,-1,.0+.6*h),palm=(-1,.2,-.1),elbow=(1,.2,-.4),at='root')
    def act(s,t):
        h=k(t,(0,0.),(.083,.0),(.20,.8,'out'),(.29,.8),(.31,0.,'in'),(.5,0.),(.75,.12,'out')); s.arm(on(h,8)); s.N.hold(s.G,k=1.7,air=4.)
        s.B.pose(head=(-24,0,0))
        z=k(t,(0,0.),(s.M['drop'],.06,'lin'),(s.M['drop']+.62,1.,'io')); s.cam.look(k(z,(0,(-.06,-2.0,.15)),(1,(-.02,-.74,.28)),ease='lin'),k(z,(0,(0,.35,.73)),(1,(0,.05,.135)),ease='lin'),k(z,(0,42.),(1,30.),ease='lin'),5.,k(z,(0,(0,0,.2)),(1,(0,-.03,.16)),ease='lin'))
class bear(Shot):
    grade=dict(exposure=.35,bloom=.14); cut=dict(zoom=(1.,1.04,.5,.4),dust=.5)
    def build(s): s.N=N=Night(1); N.front(); s.B=N.bear; s.cam.look((.06,1.35,.34),(0,0,.235),25,3.2,(0,.08,.3))
    def act(s,t): s.B.pose(head=poses(t,(0,dict(h=(-14,0,0))),(.40,dict(h=(-14,0,0))),(.62,dict(h=(20,0,4)),'over'),(1.25,dict(h=(20,0,4))),(1.50,dict(h=(-12,0,0)),'over'))['h'])
