"""scenes_g.py - turn: the three of them together, and one sock. While the sentence is turned right side out, so is the sock"""
from stage import *
from scenes_f import Home,hidden,steps
from turn import Turning
from flow import flow
from scenes_h import straps
def tuck(H):
    """the loose locks at the mother's temples and forehead are tucked away behind her ears: seen from behind, one of them lay across her cheek like a scar"""
    i=np.flatnonzero(H.loose==1); H.strand[i]=np.array([0,.02,.15])+(H.strand[i]-H.strand[i].mean((0,1)))*.05; return H.sway(0,0)
def under(G,thick=.0085):
    """the hair of the girl stays under the scarf as it lies now: single yarns came through the knitting and looked like black holes. thick: how far below the middle of the cloth"""
    from scipy.spatial import cKDTree; H=G.head; I=np.array(H.root.matrix_world.inverted()); c=np.array([0,.006,.150]); S=[]
    for o in G.root.children_recursive:
        if o.type=='MESH' and o.name.startswith('scarf') and not o.hide_render: a=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',a); M=I@np.array(o.matrix_world); S.append(a.reshape(-1,3)@M[:3,:3].T+M[:3,3])
    S=np.vstack(S)-c; l=np.linalg.norm(S,axis=1); j=l<.24; S,l=S[j],l[j]; P=H.bare-c; q=np.linalg.norm(P,axis=2); d,n=cKDTree(S/l[:,None]).query((P/q[...,None]).reshape(-1,3),k=12,distance_upper_bound=.045); low=np.where(np.isfinite(d),np.append(l,9.)[n],9.).min(1).reshape(q.shape)-thick
    H.strand=c+P*np.minimum(1.,np.maximum(low,.06)/q)[...,None]; H._comb()
@flow(cuts=(2.45,4.05,5.05,6.50))
class turn(Home):
    """(a) between the dark shoulders of her parents the girl gives the evidence out of her hand: for half a second all three hold it. (b) his hand in the sock, her hands at the cuff: `because of you`
    (c) her face: `still` (d) `we are together` (e) the sock is a sock: four arms from four corners, behind it a pair of eyes, her whole face under the hood. Only now it shows what it is: outside there are cream dots"""
    grade=dict(exposure=.25,bloom=.14); cut=dict(vignette=.3); CUTS=(2.45,4.05,5.05,6.50); FALLEN=([(0,0,.0005),(.004,-.002,.017),(.016,-.007,.019),(.027,-.011,.006)],[(0,0,.0005),(.004,-.004,.006),(.010,-.0085,-.004),(.017,-.0095,-.016),(.031,-.0095,-.024)]);      # the string after she has let go: one picture in the air, then it lies over the edge of the bag
    PLACE=(0,-.42,.60); LAMP=(1.5,-2.6,0.); OVER=False      # OVER: the straps of her bag lie beside the scarf as in `andme`; the pictures of (e) were taken again with it (the piece at her right shoulder), all others before
    def build(s):
        import props; from girl_body import girl; super().build(); T=s.W; T.saucer.location=(0,0,0); tuck(s.D.head)
        s.G=G=girl(lambda p:girl_head(p,flat=True),loc=(0,0,SAUCER)); old=set(G.root.children_recursive); G.satchel(props.backpack('worn')); bag=G.p['satchel'].root; s.straps=[] if s.OVER else [o for o in G.root.children_recursive if o not in old and o is not bag and o not in bag.children_recursive]; s.OVER and straps(G,color='#3f9fe6'); G.around(('floor',0.)); G.take('give'); s.arm(1.); G.settle(); s.p1=G.state(); s.ears=[o for k_,o in G.head.p.items() if k_.startswith('ear')]; bpy.context.view_layer.update(); s.grip=Vector(G.j['gripR'].matrix_world.translation)
        s.arm(.92,'relaxed'); s.p2=G.state(); s.arm(.70,'relaxed'); s.p3=G.state(); G.take('together'); s.p4=G.state(); s.b=props.bag(drop=.035,with_peg=False); s.hair=G.head.bare=G.head.strand; bpy.app.handlers.render_pre.append(lambda *_:s.a and under(G)); s.cord=[s.b.p['thread']]+[thread('fallen',bez(P,40),.0011,mat('wool','#efe9dc',scale=30.,bump=.3,tone=.25),s.b.j['hang'],ply=3) for P in s.FALLEN]
        s.t=joint(None,s.PLACE,name='turning'); bpy.context.view_layer.update(); s.S=Turning(s.t,bag=False)
        G.set(s.p4); bpy.context.view_layer.update(); s.e=G.head.root.matrix_world.translation+Vector((0,-.10,.124)); print('eyes',tuple(round(v,3) for v in s.e))
        e=tuple(s.e); P=Vector(s.PLACE); at=lambda *q:tuple(P+Vector(q))
        s.la=hidden(lamp('SPOT',(-.02,-1.02,1.62),(-.01,-.12,.80),36.,'#ffd9ab',.12,44,.8),lamp('AREA',(.62,.20,1.30),(.30,-.55,.95),8.,'#9fb6ff',.25),lamp('AREA',(-.66,.20,1.20),(-.30,-.54,.95),8.,'#9fb6ff',.25))
        s.lb=hidden(lamp('SPOT',at(-.52,-1.0,.62),at(0,-.02,.07),76.,'#ffe0b8',.08,27,1.),lamp('AREA',at(.7,-1.0,.05),at(0,0,.03),2.4,'#ffc89a',.6))
        s.le=hidden(lamp('SPOT',(.62,-.02,.92),at(0,-.02,.05),16.,'#e6e8ff',.10,34,.7),lamp('SPOT',(-.62,-.02,.80),at(0,-.02,.03),9.,'#cfdcff',.10,34,.7))      # cold edges for the hands and the sock only: they pass in front of the child
        s.lc=hidden(lamp('AREA',(.46,-.98,1.10),(0,0,.86),3.4,'#ffcf98',.28),lamp('AREA',(-.75,.35,1.15),(0,-.02,.85),3.,'#8fa8ff',.25))
    def arm(s,h,kind='hold'): G=s.G; G.reach('R',k(h,(0,(-.09,-.27,.62)),(1,(-.030,-.40,.90))),elbow=(1,.3,-.4),fingers=(0,-1,.05),palm=(0,0,-1),at='root'); G.hand('R',kind); G.sleeve('R',.75)
    def act(s,t):
        G,F,M,S,T=s.G,s.F,s.D,s.S,s.W; part='abcde'[sum(t>=x-.01 for x in s.CUTS)]; a,hands=part=='a',part in 'bde'; s.a=a; F.show(a); M.show(a); G.show(True); [setattr(o,'hide_render',a) for o in s.ears]; [setattr(o,'hide_render',part=='e') for o in s.straps]      # under the scarf nobody misses her ears; in (e) the hands cover all of the strap but one corner, that looked like a splinter
        for o in s.b.root.children_recursive: o.hide_render=not a
        for i,o in enumerate(s.cord): o.hide_render=not a or i!=(t>1.12)+(t>1.21)
        if not a and G.head.strand is not s.hair: G.head.strand=s.hair; G.head._comb()
        for o in s.t.children_recursive: o.hide_render=not hands
        for L,v in ((s.la,a),(s.lb,hands),(s.lc,part in 'bcde'),(s.le,hands)): [setattr(l,'hide_render',not v) for l in L]
        s.lc[0].data.energy={'c':3.4,'e':1.5}.get(part,.35); s.lc[1].data.energy={'c':3.,'e':2.}.get(part,.8)      # behind the hands the child is only a dark warm shape
        T.C.hide('front'); (T.C.show if part in 'ac' else T.C.hide)('tower','table'); T.warm({'a':.20,'b':.12,'c':.40,'d':.12,'e':.35}[part]); T.lay(*T.REST,k=.10 if part=='e' else 1.); T.fill({'a':.60,'b':.15,'c':.25,'d':.15,'e':.25}[part])
        getattr(s,'part_'+part)(t)
    def part_a(s,t):
        G,F,M=s.G,s.F,s.D; back=on(k(t,(0,0.),(1.33,0.),(1.92,1.,'io')),6); F.root.location=(.325+.085*back,-.58,0); M.root.location=(-.315-.010*back,-.56,0); F.root.rotation_euler=(0,0,math.pi+.22); M.root.rotation_euler=(0,0,math.pi-.22); F.kneel(sit=.85,lean=8); F.reach('L',(0,-.20,.40),bow=(-.3,-1.,.2),kind='relaxed'); M.kneel(sit=.70,lean=8)
        G.tween(s.p1,s.p2,on(k(t,(0,0.),(1.05,0.),(1.25,1.,'io')),6)) if t<1.6 else G.tween(s.p2,s.p3,on(k(t,(1.6,0.),(2.2,1.,'io')),6))
        bpy.context.view_layer.update(); b0=s.grip; d=k(t,(0,0.),(1.05,0.),(1.17,.022,'io'),(1.42,.026),(2.0,.30,'io')); b=b0+Vector((.05*max(0,d-.03)/.27,-.04*min(1,d/.03)-.13*max(0,d-.03)/.27,-d)); s.b.root.location=b; s.b.pose(swing=(on(k(t,(0,0.),(.42,0.),(.5,5.),(.67,-3.),(.83,0.)),1),0,0),hang=(0,0,0),spin=(0,0,0))
        h=k(t,(0,0.),(.17,0.),(.42,1.,'out')); w=(1-h); q=lambda g:F.here if g>0 else M.here
        for P,sd,g in ((F,'R',1),(M,'L',-1)): P.grasp(sd,P.here(b+Vector((g*(.098+.09*w-.018*back*(g<0)),-.012-.03*w,-.100-.12*w))),fingers=(g*.88,-.42,.20),thumb=(0,.1,1),kind='pinch' if h>.9 else 'relaxed',bow=(-g*.7,.1,-.7))      # the outer hands: they come out of the dark from left and right and take the bag at its edges
        to=(b.x,b.y+.1,max(b.z-.15,.50)); F.look(F.here(to)); M.look(M.here(to)); F.head.face('M'); M.head.face('M'); F.head.glasses(6,.35)
        g=k(t,(0,(0.,-.35,0.)),(1.10,(0.,-.35,0.)),(1.25,(0.,-.75,0.)),(1.58,(0.,-.85,0.)),(1.67,(-.7,-.35,-9.)),(1.92,(-.7,-.35,-9.)),(2.0,(.7,-.35,9.)),(2.25,(.7,-.35,9.)),(2.34,(0.,-.9,0.)))      # after the bag; to her mother, to her father; down to their hands
        G.pose(neck=(-2.+4*(t>1.2),0,-3+on(g[2],1))); G.head.face('M',gaze=(on(g[0],8),on(g[1],8)),lids=(.12-.1*min(0,g[1]+.4),)*2,brow=(-.05,.30*(t>1.2)-.35*(t<=1.2)))
        s.cam.look((0,-2.1,1.10),(0,-.05,.762),19.4,2.8,(0,-.1,.95))
    def close(s,t,mid,fov,roll,d=1.15,x=0.,up=.028): P=Vector(s.PLACE); s.S.at(t); s.cam.look(tuple(P+Vector((x,-d,mid))),tuple(P+Vector((x,0,mid))),fov,4.,tuple(P+Vector((0,-.045,mid))),roll=roll); s.lift(up)
    def lift(s,up): bpy.context.view_layer.update(); c=bpy.context.scene.camera; c.location-=c.matrix_world.to_3x3()@Vector((0,up,0))      # the picture moves up, so that the writing has its place below
    def part_b(s,t): s.G.set(s.p4); s.close(t,.075,11.,-60.)
    def part_d(s,t): s.G.set(s.p4); s.close(t,.050,12.5,-60.)
    def part_e(s,t):
        G=s.G; G.set(s.p4); v=k(t,(6.5,0.),(6.92,0.),(7.17,1.,'io')); b=1. if 6.90<t<7.0 else 0.; G.head.face('M',gaze=(on(.30*v,8),on(-.22-.52*v,8)),lids=(max(b,-.10+.26*v),)*2,brow=(on(.45-.30*v,6),on(.25+.10*v,6))); P=Vector(s.PLACE); s.S.at(t); s.cam.look((0,-1.57,1.05),(0,-.42,.70),26.,4.,tuple(P+Vector((0,-.045,.04)))); s.lift(.012)      # with the parents' own eyes: down over their four hands to her
    def part_c(s,t):
        G=s.G; G.set(s.p4); u=k(t,(4.05,0.),(4.67,0.),(4.83,1.,'out')); n=float(u>.5); b=1. if 4.30<t<4.43 else 0.; e=s.e; G.pose(neck=(9-9*n,0,5*n)); G.head.face('M',gaze=(on(.62*u,10),on(-.85+1.10*u,10)),lids=(max(b,.24-.18*u),)*2,brow=(on(.10+.30*u,6),on(.45+.10*u,6))); c=(-.34,-.84,e.z-.055); s.cam.look(c,(.012,-.02,e.z-.048),22.5,2.2,(e.x-.03,e.y,e.z)); G.head.eyelight(c)
