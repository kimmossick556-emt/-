"""scenes_gap.py - two pictures from the evening before: the shadows in the gap of the door, and the crime-scene photograph"""
from shoot import *; from felt import *
class gap(Shot):
    grade=dict(exposure=.25,bloom=.14); cut=dict(zoom=(1.,1.035,.5,.56),dust=.35)
    def build(s): from gap import gap as room; s.G=G=room(); G.camera(s.cam)
    def act(s,t): s.G.quarrel(t)
class photo(Shot):
    """two pictures of pure white, then a photograph: nothing moves"""
    cut=dict(flash=[(0.,.085,.32)],zoom=(1.03,1.03,.5,.45),vignette=.5)
    def build(s): from living import living,GRADE; s.grade=GRADE; s.V=living(); s.V.camera(s.cam)
