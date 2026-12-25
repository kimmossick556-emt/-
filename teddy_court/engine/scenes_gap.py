"""scenes_gap.py - two pictures from the evening before: the shadows in the gap of the door, and the crime-scene photograph"""
from shoot import *; from felt import *
class gap(Shot):
    grade=dict(exposure=.25,bloom=.14); cut=dict(zoom=(1.,1.035,.5,.56),dust=.35)
    def build(s): from gap import gap as room; s.G=G=room(); G.camera(s.cam)
    def act(s,t): s.G.quarrel(t)
class photo(Shot):
    """two pictures of pure white, then a photograph: nothing moves"""
    cut=dict(flash=[(0.,.085,.32)],zoom=(1.03,1.03,.5,.45),vignette=.5)
    from living import GRADE as grade
    def build(s): from living import living; s.V=living(); s.V.camera(s.cam)
class press(Shot):
    """in the dark next to the gap: a child, seen from behind, presses the ears of the rabbit over her own"""
    grade=dict(exposure=.55,bloom=.16); cut=dict(zoom=(1.,1.05,.5,.42),dust=.25,vignette=.3)
    def build(s):
        from gap import gap as room,CHILD; from rabbit import rabbit; from girl_body import girl; from heads_a import girl_head
        s.G=G=room(); G.again(.5); s.K=K=girl(girl_head,loc=(CHILD[0],CHILD[1],CHILD[2]-.98),rot=(0,0,180+26),coat=False,scarf=False); K.take('ears'); K.settle(); s.R=rabbit(parent=K.j['neck']); G.beside(s.cam)
        x,y,z=CHILD; s.strip=lamp('AREA',(x-.62,y+.02,z+.06),(x,y-.06,z),5.5,'#ffd9a4',.10); s.cold=lamp('AREA',(x+.75,y-.95,z+.75),(x,y+.1,z),7.,'#7d97e6',.5); [setattr(l,'visible_camera',False) for l in(s.strip,s.cold)]
    def hold(s,p):
        """p: how hard she presses, 0..1"""
        K=s.K; (_,y,z),(x,_,_)=K.skull; K.pose(spine=(8+3*p,0,0),chest=(6+4*p,0,0),neck=(13+3*p,0,0)); K.shift(armL=(-.004-.004*p,0,.030+.024*p),armR=(.004+.004*p,0,.030+.024*p))
        for m,a in((1,'L'),(-1,'R')): K.reach(a,(m*(x+.012-.007*p),y-.012,.066+.006*p),elbow=(1,-.45+.2*p,-.25+.55*p),fingers=(-.10-.12*p,.12,1),palm=(-1,0,.02),at='neck'); K.hand(a,'press')
    def act(s,t):
        i=int(round(t*12)); p=on(k(t,(0,.20),(.42,.05),(.75,.0),(.92,.62,'over'),(1.08,.50),(1.5,.45),(1.67,1.,'over'),(1.83,.92),(2.6,.90)),16); s.hold(p); c,r=s.K.skull
        sw=k(t,(0,0.),(.92,0.),(1.08,3.),(1.25,-2.),(1.42,0.),(1.67,0.),(1.83,4.),(2.0,-2.5),(2.17,1.),(2.33,0.)); s.R.cap(c,radii=r,up=7,yaw=-13,face_up=-7,swing=on(sw,2)); wide=k(t,(0,.82),(.83,.82),(.92,1.),(2.6,1.)); s.R.gaze(side=k(t,(0,-.75),(1.25,-.75),(1.42,.25,'snap'),(1.5,.25),(1.75,-.75,'snap')),up=k(t,(0,.1),(1.5,.1),(1.75,-.05)),lids=wide,brow=.9)
        if 26<=i<=27: s.R.blink((.6,1.)[i-26])
        s.G.again(min(1.66,(i//2)/6*.66)); s.strip.data.energy=5.5*(.62+.45*float(rng('strip',i//2).random()))
