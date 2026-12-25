"""scenes_a.py - episode 1: the accused"""
from stage import *
class tower(Shot):
    grade=dict(exposure=.35,bloom=.16); cut=dict(shake=[(0.,20,.35),(.31,16,.45)],dust=.7)
    def build(s): s.N=N=Night(1); N.C.hide('front'); s.B=N.bear
    def act(s,t):
        z=k(t,(0,0.),(s.M['drop'],.35,'lin'),(s.M['drop']+.62,1.,'io')); s.cam.look((-.12+.05*z,-1.62+.55*z,.16+.30*z),(0,.2*(1-z),1.05*(1-z)+.27*z),46-10*z,6.,(0,0,.3))
class bear(Shot):
    grade=dict(exposure=.35,bloom=.14); cut=dict(zoom=(1.,1.04,.5,.4),dust=.5)
    def build(s): s.N=N=Night(1); N.front(); s.B=N.bear; s.cam.look((.06,1.35,.34),(0,0,.235),25,3.2,(0,.08,.3))
    def act(s,t): s.B.pose(head=poses(t,(0,dict(h=(-14,0,0))),(.40,dict(h=(-14,0,0))),(.62,dict(h=(20,0,4)),'over'),(1.25,dict(h=(20,0,4))),(1.50,dict(h=(-12,0,0)),'over'))['h'])
