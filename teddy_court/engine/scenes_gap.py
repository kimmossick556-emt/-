"""scenes_gap.py - two pictures from the evening before: the shadows in the gap of the door, and the crime-scene photograph"""
from shoot import *; from felt import *
class gap(Shot):
    grade=dict(exposure=.25,bloom=.14,only=(43,12,.75)); cut=dict(zoom=(1.,1.035,.5,.56),dust=.35)
    def build(s): from gap import gap as room; s.G=G=room(); G.camera(s.cam)
    def act(s,t): s.G.quarrel(t)
class photo(Shot):
    """two pictures of pure white, then a photograph: nothing moves"""
    cut=dict(flash=[(0.,.085,.32)],zoom=(1.03,1.03,.5,.45),vignette=.5)
    from living import GRADE as grade
    def build(s): from living import living; s.V=living(); s.V.camera(s.cam)
def fall(G,n=230,seed=5):
    """for a picture from behind: a longer fall of the same black wool under her bob, down over the collar. No skin is seen between hair and pyjama, and what the bob leaves free of cheeks and ears is as dark as the hair: otherwise the hair ends like a fringe and the lit skin below it becomes a face. Rides on the neck"""
    from heads_a import yarns,HAIR,paint; q=np.random.default_rng(seed); K=26; H=G.head; u=np.linspace(0,1,K)[None]; a=np.linspace(-118,118,n)+q.normal(0,1.6,n); end=-.050+.016*(np.abs(a)/118)**2+q.normal(0,.0035,n); z=.150+(end[:,None]-.150)*u; r=np.interp(z,[-.06,-.03,0,.03,.06,.10,.15],[.067,.064,.068,.086,.103,.112,.114])+q.uniform(-.004,.002,n)[:,None]; lock=np.round(a/13)*13; p=np.radians(a[:,None]+(lock-a)[:,None]*.45*u**2+1.6*np.sin(u*7+q.uniform(0,6.28,n)[:,None])*u)
    P=np.stack([r*1.03*np.sin(p),.008+r*np.cos(p),z],-1); m=q.random((n,1)); c=np.array(lin(HAIR))*(1-m)+np.array(lin('#211e23'))*m; o=yarns('fall',P,.0021*q.uniform(.86,1.1,n),c,H.root)
    for x in (H.skin,*[x for x in H.root.children_recursive if x.type=='MESH' and x.name.startswith('ear')]): paint(x,np.tile(np.array(lin(HAIR)),(len(x.data.vertices),1)))
    for f in H.fuzz: (f.o if hasattr(f,'o') else f).hide_render=True
    return o
class press(Shot):
    """in the dark next to the gap, seen from behind: a child with the rabbit as a cap. Both long ears are pulled down over hers, a small hand on each: headphones against the shouting"""
    grade=dict(exposure=.30,bloom=.16); cut=dict(zoom=(1.,1.05,.5,.42),dust=.25,vignette=.3); UP,FACE,EAR,HB=72,-20,.08,.065; tree=False
    def build(s):
        from gap import gap as room,CHILD; from rabbit import rabbit; from girl_body import girl; from heads_a import girl_head
        s.G=G=room(); G.again(.5); s.K=K=girl(girl_head,loc=(CHILD[0],CHILD[1],CHILD[2]-.98),rot=(0,0,180),coat=False,scarf=False); K.take('ears'); K.settle(); s.wool=[fall(K),K.head.p['hair']]; nk=mat('wool','#141317',scale=30.,bump=.4); [o.data.materials.__setitem__(i,nk) for o in K.root.children_recursive if o.name.startswith('neck') and hasattr(o.data,'materials') for i in range(len(o.data.materials))]; s.R=rabbit(parent=K.j['neck']); neck={s.R.j['neck'],*s.R.j['neck'].children_recursive}; [setattr(o,'hide_render',True) for o in s.R.j['hips'].children_recursive if o not in neck and o.type!='EMPTY']      # he lies on her head, his body is in front of it
        x,y,z=CHILD; s.at=lambda f:s.cam.look((x,y-1.25,z+.05),(x,y,z-.012),21.5,5.6,(x,f,z)); s.at(y-.06); W='#e9eef2'
        s.strip=[lamp('AREA',(x-.62,y+.16,z+.10),(x,y-.02,z),9.,W,.10),lamp('AREA',(x-.22,y+.17,z+.44),(x+.02,y-.02,z+.06),4.,W,.10)]; s.cold=lamp('AREA',(x+.30,y-1.1,z+.55),(x,y,z+.07),4.5,'#8ea4e8',.4); [setattr(l,'visible_camera',False) for l in(*s.strip,s.cold)]; c=bpy.data.collections.new('child'); [c.objects.link(o) for o in K.root.children_recursive if o.type!='EMPTY']; s.strip[1].light_linking.receiver_collection=c; s.e=[l.data.energy for l in s.strip]; s.sheen=lamp('AREA',(x+.34,y-.42,z+.52),(x+.02,y-.06,z+.03),7.,'#9db2f2',.12); s.sheen.visible_camera=False; c=bpy.data.collections.new('wool'); [c.objects.link(o) for o in s.wool]; s.sheen.light_linking.receiver_collection=c      # a cold gleam on the black wool: a round head, not a hole
    def hold(s,p):
        """p: how hard she presses, 0..1"""
        K=s.K; (_,y,z),(x,_,_)=K.skull; K.pose(spine=(6+3*p,0,0),chest=(4+4*p,0,0),neck=(-7+6*p,0,0)); K.shift(armL=(-.006-.004*p,0,.046+.030*p),armR=(.006+.004*p,0,.046+.030*p))
        for m,a in((1,'L'),(-1,'R')): K.reach(a,(m*(x+.010-.007*p),y+s.HB,.066+.006*p),elbow=(1,-.45+.2*p,-.25+.55*p),fingers=(-.10-.12*p,.12,1),palm=(-1,0,.02),at='neck'); K.hand(a,'press')
    def act(s,t):
        i=int(round(t*12)); p=on(k(t,(0,.0),(.83,.0),(.92,.62,'over'),(1.08,.50),(1.5,.50),(1.67,1.,'over'),(1.83,.92),(2.6,.92)),16); s.hold(p); c,r=s.K.skull
        sw=k(t,(0,0.),(.92,0.),(1.08,3.),(1.25,-2.),(1.42,0.),(1.67,0.),(1.83,4.),(2.0,-2.5),(2.17,1.),(2.33,0.)); s.R.cap(c,radii=r,up=s.UP,face_up=s.FACE,ear_at=(.142,s.EAR,-.020),swing=on(sw,2)); wide=k(t,(0,.78),(.83,.78),(.92,1.),(2.6,1.)); s.R.gaze(side=k(t,(0,0.),(1.17,0.),(1.33,.8,'snap'),(1.58,.8),(1.67,0.,'snap')),up=k(t,(0,.1),(1.5,.1),(1.75,-.05)),lids=wide,brow=.9); bpy.context.view_layer.update(); s.at(round(s.R.j['head'].matrix_world.translation.y-.055,3))      # the focus goes along with his face
        if 26<=i<=27: s.R.blink((.6,1.)[i-26])
        s.G.again(min(1.66,(i//2)/6*.66)); [setattr(l.data,'energy',e*(.62+.45*float(rng('strip',i//2).random()))) for l,e in zip(s.strip,s.e)]
