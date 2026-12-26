"""scenes_f.py - the defence: enter, foot, mother, order2, free2. The parents come in and with them the first warm light of the film.
The gap between the two of them tells the story: `mother` a cold strip of doorway between them, `order2` the sock hangs in it, `free2` no gap at all."""
from stage import *; import os
from flow import flow
def hidden(*L): [setattr(o,'visible_camera',False) for o in L]; return L if len(L)>1 else L[0]
def livingroom(k_=1.,lampshade=(-.62,-1.95,0.)):
    """what is behind the open blankets: a warm room, one floor lamp, all of it out of focus. returns the joint; .lamps the lights"""
    j=joint(None,lampshade,name='floorlamp'); w=mat('wood','#5a4028',scale=3.); lathe('foot',[(0,.0005),(0,.13),(.012,.13),(.02,.02),(.024,.0005)],w,j,seg=40); tube('pole',[(0,0,.01),(0,0,1.12)],.011,w,j,seg=14); n=glow('#ffb35c',2.6*k_,'shade'); lathe('shade',[(1.02,.175),(1.30,.115)],n,j,seg=48)
    x,y,_=lampshade; j_=hidden(lamp('POINT',(x,y,1.38),(0,0,0),16.*k_,'#ffb66e',.10),lamp('AREA',(x+.1,y+.35,1.05),(.2,-2.4,.8),9.*k_,'#ffb66e',.4)); return j_
SUNK=dict(legL=(4,0,6),legR=(-2,0,-9),armL=(-6,-10,0),armR=(-14,16,0),foreL=(-24,14,0),foreR=(-14,-10,0),head=(26,9,5),lidL=(-38,14,0),lidR=(-38,-14,0))      # only a toy: he sits where she has put him
DEBUG=bool(os.environ.get('DEBUG_F'))
def low(G,at=(-.065,-.325,.62)):
    """the judge with exhibit 1 in her right fist, arm down, before it is held out in `order2`; the left one stays at the strap"""
    G.reach('R',at,elbow=(1,.3,-.4),fingers=(0,-1,.05),palm=(0,0,-1),at='root'); G.hand('R','hold'); G.sleeve('R',.75); return G
def steps(v,n=12.):
    """numbers of a face in small steps, so that a slow drift does not make a new picture of every pose"""
    return tuple(steps(a,n) for a in v) if isinstance(v,(tuple,list)) else on(v,n)
def apart(L,P):
    """the lamp L does not reach the person P: who only stands there in the background stays dim"""
    c=bpy.data.collections.new('apart')
    for o in P.root.children_recursive:
        if o.type in('MESH','CURVES'): c.objects.link(o); c.collection_objects[-1].light_linking.link_state='EXCLUDE'
    L.light_linking.receiver_collection=c
THROAT=(.30,.0052)      # how far the skin bulges on its way to the collar, how far it stays inside the cloth
def throat(F,rows=30,n=30):
    """father's neck fills the neck hole of his shirt. The stuffed neck of the model is narrower than the collar, and the collar hangs forward when he bends: one saw a black hole under his chin. Here the skin of the neck runs on until it touches the collar all round, wherever the cloth has come to lie, and goes on inside it. Same points, same wool; call it once after father(...)"""
    b,c=(next(o for o in F.soft if o.name==q) for q in ('bust','shirt')); F.soft.remove(b); F.soft.append(b); I=c.patch['collar']['ids'][:,:-1]; W=c.X[I[0]]; m=W.mean(0); a=np.unwrap(np.arctan2(W[:,0]-m[0],-(W[:,1]-m[1]))); N=len(a); j=np.interp(np.arange(n)/n*2*np.pi,np.r_[a-2*np.pi,a,a+2*np.pi],np.arange(-N,2*N)); i0=np.floor(j).astype(int); f=(j-i0)[None,:,None]; up=8; unit=lambda v:v/np.linalg.norm(v,axis=-1,keepdims=True)
    def follow(M,B,down,fl):
        X=b.carried(M).reshape(rows,n,3); C=c.x[I]; C=C[:,i0%N]*(1-f)+C[:,(i0+1)%N]*f; q=unit(C.mean((0,1))-C); T=C[3]+q[3]*THROAT[1]; A=X[up]; d=unit(X[up]-X[up-3]); u=np.linspace(0,1,15)[1:,None,None]; H=A+d*np.clip(((T-A)*d).sum(1,keepdims=True)*THROAT[0],.004,.06)
        L=(1-u)**2*A+2*u*(1-u)*H+u**2*T; v=np.linspace(0,1,rows-up-1-14+1)[1:,None,None]; E=C[0]+(C[0]-C[3])*.5+q[0]*.018; X[up+1:]=np.concatenate([L,T+(E-T)*v+q[3][None]*(getattr(F,'deep',0.)*np.clip(v*5,0,1))])
        if getattr(F,'calm',0):      # on all fours with the head up the throat hung there like a second chin: one calm surface from the chin to the collar
            for _ in range(F.calm): X[up-3:up+14]=(X[up-4:up+13]+X[up-2:up+15]+np.roll(X[up-3:up+14],1,1)+np.roll(X[up-3:up+14],-1,1))/4
        b.x=X.reshape(-1,3); b.fine(); b.redress()
    b.follow=follow; F._key=None; return F
def tidy(F):
    """the two ends of the drawstring of his trousers stay inside: when he kneels they hung between his thighs like loose threads; and below the collar the skin stays further inside, it came through the ribbing as a spot"""
    F.deep=.012; L=[o for o in F.root.children_recursive if 'string' in o.name]; old=F.show
    def show(on=True): r=old(on); [setattr(o,'hide_render',True) for o in L]; return r      # show() of the puppet switches everything on again
    F.show=show; [setattr(o,'hide_render',True) for o in L]
class Home(Shot):
    """common stage: the little tent with open blankets, warm light from the living room, father and mother facing the girl (+Y); the camera stands where she (or her empty judge's seat) is"""
    grade=dict(exposure=.35,bloom=.16); cut=dict(vignette=.3); SLIT=(.75,.50); mum=True; k_room=1.; LAMP=(.0,-1.95,0.)
    def build(s):
        from parents_body import father,mother; from heads_parents import father_head,mother_head
        s.W=T=Tent(slit=s.SLIT); T.warm(1.); T.C.hide('tower','table','back','rack',solid=True); s.room=livingroom(s.k_room,s.LAMP); T.stool.scale=(0,0,0)
        import props; s.F=F=throat(father(father_head)); F.root.rotation_euler=(0,0,math.pi); F.head.glasses(6,.35); s.peg=props.peg(parent=F.head.root,loc=(-.050,-.030,.322),rot=(-14,-30,24),scale=1.25)      # the clothes-peg of the tent, caught in his hair when he crawled in: he wears it to the end and nobody tells him
        if s.mum: s.D=M=mother(mother_head); M.root.rotation_euler=(0,0,math.pi)
    def pair(s,k_=1.):
        """light for the two of them side by side: one warm key from his side, hardly any fill, a thin edge from the lamp behind, the last of the cold night on her cheek"""
        s.W._w[1].data.energy*=.45; s.key,s.edge,s.cold=hidden(lamp('AREA',(.58,.55,1.14),(.0,-.38,.86),9.*k_,'#ffe3c4',.34),lamp('AREA',(.0,-1.30,1.55),(.0,-.42,1.0),7.*k_,'#ffbd7c',.3),lamp('AREA',(-1.0,.30,.85),(-.15,-.38,.88),2.2*k_,'#a9bdff',.4))
    def talk(s,P,line,t,**k_):
        """mouth and face of father or mother"""
        o,w=lips(line,t-s.cue[line]) if line else (0.,0.); P.head.say(on(o,5),on(w,3),**{a:steps(v) for a,v in k_.items()})
class enter(Home):
    """the picture of `lawyer` once more: the bear on the right, on the left the empty place. Low down a big hand pushes the blanket aside, a wedge of warm light runs over the quilts; then his head comes through, no higher than the bear, a clothes-peg in the hair.
    He looks up at her (she stands behind the camera), is asked who he is, lifts the block out of the way and kneels in exactly its place: a man far too big for it. The label drops beside him once more, with a name on it"""
    grade=dict(exposure=.45,bloom=.18); k_room=1.2; LAMP=(-.60,-1.75,0.); HER=(.0,1.05,.70); HER2=(.0,1.20,.80); PLACE=(.255,-.03); KNEEL=(.215,-.12); IN=(.035,-.52); HEAD=-3.; RISE={41:.74}      # RISE: share of the way up, set by hand for single steps (half way the trouser legs were empty)
    cut=dict(vignette=.3,dust=.5,labels=[dict(name='e4',t0=0.,t1=1.66,x=.5,y=.115,w=.62,rot=-2,big=True),dict(name='seat',t0=3.82,t1=6.2,x=.355,y=.46,w=.56,rot=-1.5,fall=.07,into=('seat2',.30,.5,.58,.90))])
    def build(s):
        import props; super().build(); T=s.W; F,M=s.F,s.D; T.lay(*T.REST,k=.4); T.stool.scale=(1,1,1); T.saucer.location=(0,0,-9); T.C.hide('crate',solid=True); s.block=Vector((*s.PLACE,0)); tidy(F); F.calm=120
        s.B=b=bear(loc=(-.185,.10,0),rot=(0,0,-10),**FUR); b.pose(**SUNK)
        M.root.location=(-.20,-1.24,0); M.root.rotation_euler=(0,0,math.pi-.25)
        s.back=hidden(lamp('AREA',(-.22,-2.55,1.50),(0,-.5,.25),120.,'#ffb869',.16)); s.key=hidden(lamp('AREA',(.52,.80,.85),(.05,-.35,.40),7.,'#ffe3c4',.45)); s.km=hidden(lamp('SPOT',(.10,.30,1.15),(-.235,-1.24,.84),26.,'#ffdcb0',.05,13,.7))
    def act(s,t):
        F,M,T=s.F,s.D,s.W; o=k(t,(0,0.),(.08,.0),(.21,.13,'out'),(.33,.13),(.54,.54,'out'),(.67,.52),(.92,.78,'out')); q=k(t,(0,0.),(.67,0.),(1.0,.35),(1.92,1.)); o,q=on(o,24),on(q,12); v=on(k(t,(3.17,0.),(3.58,1.,'io')),12); T.warm(1.,slit=(.012+.72*o+.10*q-.46*v,.004+.10*o+.42*q)); T._w[0].data.energy*=.12+.75*q; T._w[1].data.energy*=.1+.6*q; T._soft.data.energy=2.2*(.35+.4*q); s.key.data.energy=7.*k(t,(0,.12),(.17,.6),(1.2,1.)); s.km.data.energy=20.*k(t,(3.3,0.),(3.7,1.))
        # the way in, d metres on all fours, chest near the ground
        d=on(k(t,(0,.04),(.33,.04),(.58,.22),(.92,.60,'out'),(1.33,.60),(1.95,.92,'io')),48); a=math.radians(180+s.HEAD); r=s.RISE.get(round(t*12),k(t,(0,0.),(3.25,0.),(3.58,1.,'io'))); X=Vector((s.IN[0]+.0*d,s.IN[1]-.92+d,0)).lerp(Vector((*s.KNEEL,0)),r); F.root.location=X; F.root.rotation_euler=(0,0,a+(math.radians(186)-a)*r)
        F.crawl(d,stride=.40,trunk=(97,-4,-6),low=k(t,(0,.15),(.54,.15),(.92,.085),(1.33,.085),(1.95,.05))); h=t<.70
        if h:      # his right hand comes first: it lands flat on the quilt, big beside the toys, and wipes the blanket aside with the forearm
            y=k(t,(0,-1.0),(.08,-.92),(.21,-.63,'out')); F.reach('R',F.here((k(t,(0,.02),(.33,.02),(.54,.165,'out')),y,.040+k(t,(0,.07),(.12,.07),(.21,0.,'in')))),kind='floor',yaw=k(t,(.33,8.),(.54,-24.,'out')))
        if r>0: C=F.now(); F.kneel(sit=k(t,(3.25,.0),(3.62,1.06,'out'),(3.75,1.)),lean=k(t,(3.25,34.),(3.62,14.),(3.8,17.))); N=F.now(); F.pose(**{**pose_mix(C,N,r),**({q_:v_ for q_,v_ in N.items() if q_[:-1] in('arm','fore','hand')} if t>3.45 else {})}); [F.hand(q_,'floor' if t>3.45 else 'relaxed') for q_ in 'LR']      # the hands are on his thighs first
        # the block: he takes it from above, lifts it so that everybody sees it, and puts it aside
        b=k(t,(0,0.),(3.04,0.),(3.33,1.,'io')); T.stool.location=s.block+Vector((.115*b,.02*b,.075*math.sin(math.pi*b))); q=k(t,(2.83,0.),(3.0,1.,'io'),(3.36,1.),(3.5,0.))
        if q>0: P=Vector(F.fk()['handR'][:3,3]); F.grasp('R',F.here(T.stool.location+Vector((.004,.012,.094))),fingers=(0,-1,-.62),thumb=(1,0,0),kind='relaxed'); m=F.fk()['handR']; F.reach('R',tuple(P.lerp(Vector(m[:3,3]),q)+Vector((0,0,.06*math.sin(math.pi*q)))),kind='relaxed'); F.aim('handR',m[:3,:3])      # palm on top, the fingers over the front edge
        up=s.HER; low=tuple(T.stool.location+Vector((0,0,.05))); look=k(t,(0,(.05,-.50,.0)),(.67,(.05,-.50,.0)),(.92,up,'over'),(2.58,up),(2.72,(-.25,.15,.20)),(2.80,(-.25,.15,.20)),(2.92,low),(3.36,low),(3.62,s.HER2),(4.45,s.HER2),(4.58,(.17,.62,.62)),(4.92,(.17,.62,.62)),(5.06,s.HER2)); F.look(F.here(look),roll=k(t,(0,0.),(.83,0.),(1.0,6.),(2.58,6.),(2.72,0.)))
        dn=1. if 4.49<t<4.99 else 0.; shut=1. if .57<t<.90 or .99<t<1.10 or 2.41<t<2.51 or 3.40<t<3.52 or 5.06<t<5.18 else 0.; s.talk(F,'f2',t,lids=(shut,)*2,brow=(k(t,(0,0.),(.95,.0),(1.0,.7,'out'),(2.0,.4),(2.25,.4),(2.33,.9,'out'),(2.7,.2),(3.6,.3)),k(t,(0,.1),(3.4,.1),(3.7,.5))),gaze=(0.,-.85*dn)); F.head.glasses(k(t,(0,13.),(3.4,13.),(3.62,9.)),k(t,(0,.55),(3.4,.55),(3.62,.75)))
        M.root.location.x=-.62+.385*k(t,(3.3,0.),(3.58,0.),(3.83,1.)); M.kneel(sit=.80); M.look(M.here((-.05,.9,.80)),roll=-7); M.head.face('M',brow=(.2,.4),lids=(-.22,-.22)); M.show(t>3.3)
        z=on(k(t,(3.12,0.),(3.52,.92,'io'),(3.75,1.)),24); s.cam.look(k(z,(0,(.13,1.16,.36)),(1,(.12,1.35,.57)),ease='lin'),k(z,(0,(.055,0,.245)),(1,(.075,-.1,.545)),ease='lin'),29,None)
class foot(Home):
    """exhibit two rises by itself behind the lawyer. Neither of them finds that funny. In the pause after `양말은…` one look at the judge: she has lifted the bag up beside her cheek and compares. Only her eyes move, up to the foot, down to the bag, and the strict brows let go. The mouth stays shut: the next word is his. (In the last picture of `enter` he knelt upright: so the first three pictures still see him go down on his hands.) At `벗었습니다` the foot sinks, he pushes himself up from the floor: in the next picture he kneels"""
    GIRL=(3.29,3.97); cut=dict(vignette=.3,labels=[dict(name='ev2',t0=1.92,t1=9.,off=3.29,x=.26,y=.135,w=.40,rot=-3)])
    LAMP=(.95,-1.95,0.); k_room=.5
    def build(s): s.S=S=Sets(); s.home(); S.keep('him'); s.child(); S.keep('her'); S.use('him')
    def home(s): super().build(); tidy(s.F); s.F.calm=120; T=s.W; s.key=hidden(lamp('AREA',(.62,.62,1.05),(.0,-.3,.6),10.5,'#ffe3c4',.4)); s.kf=hidden(lamp('SPOT',(-.25,1.1,1.55),(.0,-1.05,.80),7.,'#ffe0b8',.05,22,.8)); s.F.root.location=(0,-.40,0); s.D.root.location=(-.475,-1.32,0); s.D.root.rotation_euler=(0,0,math.pi-.2); apart(s.key,s.D); apart(s.kf,s.D); T.saucer.location=(0,0,-9); T.lay(*T.REST,k=.06); s.B=b=bear(loc=(-.300,.05,0),rot=(0,0,-10),**FUR); b.pose(**SUNK)      # the torch is weak now that the light of the living room falls in; at the right border the accused looks on
    def child(s):
        import props; from scenes_h import proof; s.g=g=proof(); g.BANDS=dict(over=(.186,.128),chest=(.155,.105)); g.cam=s.cam; g.build(); G=g.G; low(G,(-.065,-.345,.725)); G.settle(); low(G,(-.195,-.245,.955)); G.settle(); g.p=G.state(); g.W.lay(*g.W.REST,k=.08);      # the bag beside her cheek: the sock is seen whole
        s.b=props.bag(drop=.035,with_peg=False); G.set(g.p); bpy.context.view_layer.update(); s.b.root.location=G.j['gripR'].matrix_world.translation; s.b.pose(spin=(0,0,14))
    def judge(s,t):
        g=s.g; G=g.G; e=g.eyes(); g.nod(1.); o=on(k(t,(3.29,0.),(3.72,0.),(3.80,1.,'out')),6); up=3.41<t<3.66; dn=t>3.66; G.head.say(0.,0.,brow=(-.1+.55*up+.45*o,-.55+.35*up+.45*o),lids=(.14-.36*up+.06*dn,)*2,gaze=((0,0),(.15,1.7),(-.35,-1.2))[1*up+2*dn]); s.b.pose(swing=(k(t,(3.29,9.),(3.36,9.,'hold'),(3.44,-6.,'hold'),(3.52,3.,'hold'),(3.6,0.,'hold')),0,0),spin=(0,0,14)); s.cam.look((.02,-1.10,e.z-.05),(-.088,0,e.z-.205),28.5,2.8,tuple(e)); G.head.eyelight((.02,-1.10,e.z-.05))
    def leg(s,u,nod=0.,toe=0.,yaw=25.,point=56.):
        """u 0: the knee on the ground .. 1: the shin stands upright behind him. yaw 0: the sole looks at us, 70: from the side; point: how far the toes reach up"""
        F=s.F; F.foot_up(u,turn_=yaw,point=point,high=0,nod=nod,toe=toe); a=F.angles(); h=a.get('thighL',(0,0,0)); F.pose(thighL=(h[0]+66*u,h[1],h[2]),shinL=(a['shinL'][0]+(96.-a['shinL'][0])*u,*a['shinL'][1:]))
    def act(s,t):      # comes up like a periscope, looks round, finds her
        h=s.GIRL[0]<t<s.GIRL[1]; s.S.use('her' if h else 'him')
        if h: return s.judge(t)
        F=s.F; e=on(k(t,(0,.85),(.25,0.,'out'),(5.46,0.),(5.95,1.,'lin')),12); F.root.location.x=0.; F.crawl(0,trunk=(96,14,0)); X=[Vector(F.fk()['hand'+q][:3,3]) for q in 'LR']; F.root.location.x=.075*e; F.crawl(0,trunk=(96-30*e,14-6*e,0)); u=k(t,(0,0.),(.35,0.),(.67,.50,'lin'),(1.17,.84,'out'),(1.33,.84),(1.58,1.),(6.,1.))*(1-.70*e); y=k(t,(0,72.),(1.42,72.),(1.67,16.,'io'),(1.75,25.)); pt=k(t,(0,34.),(1.42,34.),(1.67,62.,'io'),(1.75,56.),(5.17,56.),(5.42,26.,'io')); toe=k(t,(0,(0.,0.,0.)),(2.08,(0.,0.,0.)),(2.17,(-42.,26.,-14.)),(2.33,(-42.,26.,-14.)),(2.42,(12.,0.,6.)),(2.5,(0.,0.,0.)),(4.42,(0.,0.,0.)),(4.54,(38.,0.,26.)),(4.79,(38.,0.,26.)),(4.92,(0.,0.,0.))); b=k(t,(0,0.),(5.17,0.),(5.42,1.,'io')); s.leg(u,nod=16*b+toe[2],toe=toe[:2],yaw=y,point=pt)
        if e>0: [F.reach(q,(v.x+.075*e*(1 if abs(F.root.rotation_euler.z)>1 else -1),v.y),kind='floor',yaw=6) for q,v in zip('LR',X)]      # the hands stay where they are
        F.look(F.here((0,2.0,1.0-.55*b))); down=k(t,(0,0.),(3.35,0.),(3.5,-.7),(3.9,-.7),(4.0,0.)); s.talk(F,'f3',t,lids=(k(t,(0,0.),(2.58,0.),(2.67,1.),(2.75,0.)),)*2,gaze=(0,down),brow=(k(t,(0,.0),(2.6,0.),(2.8,.25),(4.9,.1)),.25)); F.head.glasses(9,.55)
        s.cam.look((.0,2.2,1.08),(0,-.40,.40),14.2,5.6,(0,-.02,.6))
APART=(.66,-1.95,0.),(.95,.85)      # place of the lamp and opening of the blankets in `mother` and `order2`
class mother(Home):
    """the words we turned inside out together. She has come down beside him. He looks at her, she does not look at him. The lamp stands behind his outer shoulder, between the two of them it is dark: for the first time one sees the distance"""
    LAMP,SLIT=APART; cut=dict(vignette=.3,push=(1.5,4.3,1.08,.60,.36))
    def build(s): super().build(); tidy(s.F); s.F.root.location=(.205,-.42,0); s.D.root.location=(-.205,-.40,0); s.pair()
    def act(s,t):      # `둘이 같이` she says past him, then she stands by it before the child
        F,M=s.F,s.D; F.kneel(sit=.85); M.kneel(sit=k(t,(0,.12),(.33,.72,'io'),(.5,.70)),lean=k(t,(0,10.),(.4,3.),(.6,5.))); a=k(t,(0,0.),(1.33,0.),(1.67,1.,'io'),(3.75,1.),(4.1,.0)); F.look(F.here(k(a,(0,(.05,.6,.80)),(1,(-.2,-.3,.93))))); M.look(M.here(k(t,(0,(-.05,.6,.70)),(.45,(-.05,.6,.70)),(.62,(-.05,.6,.80)),(1.17,(-.05,.6,.80)),(1.42,(-.34,.45,.72)),(2.67,(-.34,.45,.72)),(2.92,(0,.8,.93)),(4.0,(0,.8,.93)),(4.25,(-.05,.6,.72)))));  s.talk(M,'m1',t,gaze=(0,k(t,(0,-.5),(2.67,-.4),(2.75,.0),(3.95,0.),(4.05,-.6))),brow=(k(t,(2.6,0.),(2.9,.3)),k(t,(0,0.),(1.2,.0),(1.4,.4))),lids=(k(t,(0,.1),(2.5,.1),(2.58,1.),(2.67,.1)),)*2); s.talk(F,None,t,brow=(.2*a,.5*a),gaze=(k(t,(0,0.),(1.2,0.),(1.25,.9),(1.67,.2),(3.67,.2),(4.1,0.)),-.2),lids=(k(t,(0,0.),(2.58,0.),(2.67,1.),(2.75,0.)),)*2); F.head.glasses(9,.5)
        s.cam.look((.0,.80,.93),(.0,-.40,.80),33,3.,(0,-.36,.9))
@flow(cuts=(2.17,))
class order2(Home):
    """(a) the bag at the end of a straight arm (b) the two of them, the sock hangs between them: they look at it, then at each other"""
    LAMP,SLIT=APART; CUT=2.17; SIDE=(-.415,-.01,-.02,100)      # where she stands for (b): beside the picture, only the arm reaches in
    def build(s):
        import props; from girl_body import girl; from scenes_h import straps,fists,tuck; super().build(); tidy(s.F); s.F.root.location=(.21,-.42,0); s.D.root.location=(-.205,-.40,0); s.pair(); s.kg=hidden(lamp('AREA',(-.75,-.95,1.2),(0,0,.85),2.5,'#ffd2a0',.4))
        s.G=G=girl(lambda p:girl_head(p,flat=True),loc=(0,0,SAUCER)); G.satchel(props.backpack('worn')); straps(G,over=(.200,.128),chest=(.190,.105)); bpy.context.view_layer.update(); tuck(G); G.around(('floor',0.)); G.take('give'); fists(G,'L'); s.out(1.); G.settle(); s.p1=G.state(); G.reach('R',(-.05,-.51,.735),elbow=(.6,.1,-1),fingers=(0,-1,.4),palm=(0,-.3,-1),at='root'); s.p2=G.state(); s.out(0.); s.p0=G.state(); s.b=props.bag(drop=.035,with_peg=False)
    def out(s,h): G=s.G; G.reach('R',k(h,(0,(-.065,-.325,.62)),(1,(-.07,-.40,.86))),elbow=(1,.3,-.4),fingers=(0,-1,.05),palm=(0,0,-1),at='root'); G.hand('R','hold'); G.sleeve('R',.75)
    def act(s,t):
        G,F,M,T=s.G,s.F,s.D,s.W; a=t<s.CUT-.01; F.show(not a); M.show(not a); [setattr(l,'hide_render',a) for l in(s.key,s.edge,s.cold)]; s.kg.hide_render=not a; (T.C.hide if a else T.C.show)('front'); (T.C.show if a else T.C.hide)('tower','table','back','rack')
        if a:
            s.b.root.scale=(1,)*3; G.root.location=(0,0,SAUCER); G.root.rotation_euler=(0,0,0); h=k(t,(0,0.),(.17,0.),(.46,1.,'io')); G.tween(s.p0,s.p1,on(h,8)); bpy.context.view_layer.update(); s.b.root.location=G.j['gripR'].matrix_world.translation; sw=k(t,(0,0.),(.25,9.),(.46,-16.),(.71,9.),(.96,-4.),(1.2,0.)); s.b.pose(swing=(on(sw,1),0,0),hang=(on(-.5*sw,1),0,0),spin=(0,0,k(t,(0,14.),(.9,-4.),(1.3,0.)))); o,w=lips('g7',t-s.cue['g7']); G.head.say(on(o,5),on(w,3),brow=(-.15,-.65),lids=(.1,.1),gaze=(k(t,(0,0.),(1.42,0.),(1.5,.6),(1.75,.6),(1.83,-.6),(2.2,-.6)),0)); s.cam.look((.04,-1.30,.80),(-.015,0,.745),34.5,3.,(0,-.1,.9))
        else:
            G.set(s.p2); G.root.location=s.SIDE[:3]; G.root.rotation_euler=(0,0,math.radians(s.SIDE[3])); bpy.context.view_layer.update(); s.b.root.location=G.j['gripR'].matrix_world.translation; s.b.pose(swing=(0,0,0),hang=(0,0,0),spin=(0,0,180)); u=k(t,(2.2,0.),(2.83,0.),(3.1,1.,'io')); v=k(t,(2.2,0.),(2.92,0.),(3.2,1.,'io')); bg=(0,-.1,.65)
            F.kneel(sit=.85); M.kneel(sit=.70); F.look(F.here(k(u,(0,bg),(1,(-.2,-.3,.92))))); M.look(M.here(k(v,(0,bg),(1,(.2,-.3,.95))))); F.head.face('M'); M.head.face('M'); s.b.root.scale=(.70,)*3; s.cam.look((.0,.80,.93),(.0,-.40,.62),34,3.,(0,-.36,.9))
class free2(Home):
    """not guilty. The camera of `mother`, the same two people, and no distance: the shoulders lean on each other, temple touches temple, the lamp behind draws one common edge round both. The same word, he with his lips a trace earlier, she with her eyes"""
    LAMP=(.0,-1.95,0.); SLIT=APART[1]
    def build(s): super().build(); tidy(s.F); s.F.root.location=(.152,-.45,0); s.D.root.location=(-.150,-.40,0); s.pair(); s.edge.data.energy*=4.5; s.cold.data.energy*=.6
    def act(s,t):
        F,M=s.F,s.D; n=k(t,(0,0.),(.5,0.),(.67,1.,'io'),(.95,1.),(1.2,0.)); F.kneel(sit=.92); M.kneel(sit=.74); [P.pose(spine=(2,g*5,0),chest=(2,g*4,0)) for P,g in ((F,1),(M,-1))]; e=(0,.60,.92); F.look(F.here((0,.60,.92-.05*n)),roll=-9); M.look(M.here(e),roll=9); y=k(t,(0,0.),(.25,0.),(.38,1.,'out'),(1.8,1.))
        s.talk(F,'f6',t,lids=(k(t,(0,.05),(1.3,.05),(1.38,1.),(1.5,.05)),)*2,brow=(.1,.35)); s.talk(M,'m3',t,lids=(.22-.24*y,)*2,brow=(-.1+.35*y,.25),mood=k(t,(0,0.),(1.0,0.),(1.25,.55))); F.head.glasses(8,.35); s.cam.look((.0,.80,.93),(.0,-.40,.80),33,3.,(0,-.36,.9))
