"""scenes_g.py - turn: four hands, one sock. While the sentence is turned right side out, so is the sock"""
from stage import *
from turn import Turning
def hidden(*L): [setattr(o,'visible_camera',False) for o in L]; return L if len(L)>1 else L[0]
class turn(Shot):
    """...because of you / ...we are still together. The dull wrong side with its loose ends goes in, the bright right side comes out"""
    grade=dict(exposure=.0,bloom=.12); cut=dict(zoom=(1.,1.05,.58,.62),ease=True,vignette=.3)
    def build(s):
        world('#1a120c',.03); s.S=Turning()
        s.key=hidden(lamp('SPOT',(-.78,-.72,.70),(0,-.02,.085),92.,'#ffe0b8',.08,29,1.)); s.rim=hidden(lamp('AREA',(.55,.52,.48),(0,0,.05),15.,'#e6e8ff',.18),lamp('AREA',(-.62,.50,.28),(0,0,.02),6.,'#cfdcff',.2)); s.fill=hidden(lamp('AREA',(.8,-.9,.0),(0,0,.03),.8,'#ffc89a',.6))      # the lamp of the living room from the left; the edges are still drawn by the night
        s.cam.look((.006,-1.15,.053),(.006,0,.007),15.2,4.,(0,-.045,.04))
    def act(s,t):
        s.S.at(t); a=k(t,(2.62,0.),(3.60,.5),(5.40,.5),(6.67,1.)); s.key.data.energy=80+34*a      # while the sock is turned the night leaves the edges and the lamp gains strength; in the holds nothing changes
        for l,e in zip(s.rim,(17.,8.)): l.data.energy=e*(1-.55*a)
