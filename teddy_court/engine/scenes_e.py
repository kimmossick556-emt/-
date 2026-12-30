"""scenes_e.py - the curtain falls: everything becomes small and real: open, free, plate, leave"""
from stage import *
from scenes_d import child,under,hidden
from flow import flow
SUNK=dict(legL=(4,0,6),legR=(-2,0,-9),armL=(-6,-10,0),armR=(-14,16,0),foreL=(-24,14,0),foreR=(-14,-10,0),head=(26,9,5),lidL=(-38,14,0),lidR=(-38,-14,0))      # only a toy: he sits where he was put, the head has sunk
RABBIT=(.470,.159,.18)      # so near to the front edge of his crate that both shins hang before the boards
BESIDE=(-.285,.135,.0,-8)      # where she puts him after the verdict: next to the saucer, looking the same way as she (x,y,z,turn)
def dolls(T,gallery_=True):
    """the court as it is: toys that somebody has leaned here and there. returns dict(dino,rabbit,duck,octopus,whale,robot,bear)"""
    from dino import dino; from rabbit import rabbit; import props; Q={}
    Q['bear']=b=bear(rot=(0,0,176),**FUR); b.pose(**SUNK); b.root.location=(0,0,SAUCER)
    Q['dino']=d=dino(loc=(-.49,.12,0),rot=(0,0,75)); d.pose(jaw=(9,0,0),spine=(3,0,0)); d.face(lids=.35,frown=.2)
    Q['rabbit']=r=rabbit(loc=RABBIT,rot=(0,0,-34)); r.limp('sit',edge=True)
    if gallery_:
        Q['duck']=q=props.duck(loc=(-.60,-.20,.039),rot=(0,0,60)); q.dead(1)
        Q['octopus']=q=props.octopus(loc=(-.845,-.245,.112),rot=(0,0,72)); q.dead(-1)
        Q['whale']=q=props.whale(loc=(.85,-.215,.112),rot=(0,0,-60)); q.dead(1)
        Q['robot']=q=props.robot(loc=(.66,-.20,.026),rot=(0,0,-52)); q.dead(-1)
    return Q
def close(G,pose='sit',path=None,k=.10):
    """when she sits or crouches, her father's coat is wrapped round her like a dressing gown: its two fronts cross over her knees and hide legs and feet. Call it before take() and settle(); her feet are then really gone, nothing pink can come out.
    path: where the edges run, (y,z) seen from the root, from the waist over the knees down to the floor; k: how firmly"""
    from girl_body import step; import zlib; P,F=G._pins,G._file; C=G.g['coat']['C']; X=C.X; I=[]; D=[]; K=[]
    q=np.array(path or dict(sit=((-.075,.545),(-.12,.510),(-.20,.495),(-.255,.470),(-.272,.425),(-.276,.400)),crouch=((-.10,.36),(-.16,.31),(-.205,.25),(-.21,.12),(-.21,.01)))[pose],float); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]
    for m,a in ((1,'L'),(-1,'R')):
        g=C.grid['front'+a]; Z=X[g[:,-1],2]; r=np.nonzero(Z<.50)[0]; d=.50-Z[r]
        for c in range(14): I.append(g[r,g.shape[1]-1-c]); D.append(np.column_stack([m*(.012*c-.030-.30*d),np.interp(d,l,q[:,0])-(.012 if m<0 else 0),np.interp(d,l,q[:,1])])); K.append(k*(1-c/14)*step(0,.06,d))
    I,D,K=np.concatenate(I),np.vstack(D),np.concatenate(K); tag=f'_close{zlib.crc32(D.tobytes()+K.tobytes()):08x}'
    def pins(name,M,z):
        i,t=P(name,M,z)
        if name!='coat': return i,t
        W=M['root']; return np.r_[i,I],np.vstack([t,np.column_stack([K,D@W[:3,:3].T+W[:3,3],np.zeros((len(I),3))])])
    [G._see(G.p['foot'+a+t],False) for a in 'LR' for t in ('','_half','_claw')]; G.toes=lambda side,v:G; G._pins=pins; G._file=lambda kind,*a:F(kind+tag,*a); return G
def fold(G,out=.55):
    """legs folded under her, shins below the thighs: crossed legs would push a knee out at the side of the closed coat"""
    for m,a in ((1,'L'),(-1,'R')): G.tread(a,(.045*m,-.015,.424),knee=(out,-1,0),toes=(.2,1,0),sole=(0,0,1),at='root')
    return G
def ontop(G):
    """the scarf lies on the table: for the scarf the board has no underside, so its ends cannot be caught below it. Call it after around()"""
    S,F=G.shapes,G._file
    def shapes(M,gap=.003,head=False,t=1.,who=None):
        T=S(M,gap,head,t,who); i=np.nonzero(T[:,0]==5)[0]
        if who=='scarf' and len(i): T[i,6]-=.15; T=np.delete(T,i-1,0)
        return T
    G.shapes=shapes; G._file=lambda kind,*a:F(kind+'_top',*a); return G
def small(T,arm=True):
    """the girl where the judge sat: on the heap behind the folding table; the hand still up"""
    from girl_body import girl; C=T.C; bpy.context.view_layer.update(); z=C.seat.matrix_world.translation.z; d=C.desk.matrix_world.translation
    G=girl(lambda p:girl_head(p,flat=True),parent=C.seat,loc=(0,0,-.395)); G.around(('floor',0.),('box',(-.40,.70,z-.30),(.40,1.33,z-.004),.05),('table',(d.x-.30,d.y-.19,d.z-.02),(d.x+.30,d.y+.19,d.z),.012)); ontop(close(G)); G.take('me'); fold(G); G.reach('R',(-.196,-.075,.985),elbow=(1,-.5,.1),fingers=(-.06,-.05,1),palm=(0,-1,0),at='root'); G.reach('L',(.085,-.235,.646),fingers=(-.6,-1,-.06),palm=(0,0,-1),elbow=(1,.3,-.4),at='root'); G.hand('L','relaxed'); G.settle(); return G
def her(pose='together',loc=(0,0,0),pack=False,**k):
    """the girl as she is from now on: coat, scarf, bare feet; pack: her sky-blue backpack on her back. Put her in her place, then G.settle()"""
    from girl_body import girl; import props; G=girl(lambda p:girl_head(p,flat=True),loc=loc,**k); G.around(('floor',0.))
    if pack: G.satchel(props.backpack('worn'))
    if pose in ('sit','crouch'): close(G,pose,NEAR if pose=='sit' else None)
    G.take(pose)
    if pose=='sit': fold(G,.35)
    return G
NEAR=((-.075,.545),(-.12,.505),(-.17,.485),(-.200,.462),(-.212,.425),(-.214,.400))
def calm(on=True,k=.35):
    """no single glowing specks on dark cloth: light that comes over bear, wood or lens is cut at k instead of 4"""
    bpy.context.scene.cycles.sample_clamp_indirect=k if on else 4.
@flow
class open(Shot):
    """she lets go of the torch. It lands on the quilts before her and points up: on the blankets behind her stands the giant judge of the first picture. It rolls toward us, and in seven poses the giant shrinks to a child, the court to a tent of blankets.
    Where it comes to rest its light finds the dinosaur; at 3.35 he tips over in it, stiff"""
    grade=dict(exposure=.75,bloom=.16); cut=dict(vignette=.3,zoom=(1.,1.05,.36,.58),shake=[(1.05,5,.16)],lift=(2.45,9.,1.1,1.6,.45),labels=[dict(name='e3',t0=.66,t1=2.62,x=.5,y=.42,w=.70,rot=-2,big=True,go=(1.08,1.33,.115))])      # lift: the tent is to be seen as a tent, on a telephone too
    def build(s):
        s.S=S=Sets(); world('#0a1022',.02); s.G=G=child(); G.settle(); s.p0=G.state(); G.take('me'); G.reach('R',(-.196,-.075,.985),elbow=(1,-.5,.1),fingers=(-.06,-.05,1),palm=(0,-1,0),at='root'); G.hand('L','hold'); s.p1=G.state(); G.set(s.p0); G.hand('R','relaxed'); s.lm=under(G); G.set(s.p1); G.hand('R','flat'); s.e0=[l.data.energy for l in s.lm]; bpy.context.view_layer.update(); s.m0=G.torch.root.matrix_world.copy(); s.a0=[l.matrix_world.copy() for l in s.lm[:2]]; S.keep('hand')
        s.t=T=Tent(); T.C.hide('front'); T.C.L['moon'][1]=6.; s.Q=dolls(T); s.K=K=small(T); K.reach('R',s.WAVE,elbow=(1,-.3,-.6),fingers=(.12,-.05,1),palm=(0,-1,0),at='root'); s.up=K.state(); K.reach('R',(-.115,-.235,.646),fingers=(-.5,-1,-.06),palm=(0,0,-1),elbow=(1,.3,-.4),at='root'); K.hand('R','relaxed'); s.dn=K.state(); K.set(s.up); K.head.face('M',lids=(.05,.05)); bpy.context.view_layer.update(); h=K.head.root.matrix_world.translation+Vector((0,0,.06)); s.kl=hidden(lamp('SPOT',(-.35,-.70,.80),tuple(h),30.,'#e6edff',.12,18,.9),lamp('AREA',(.55,.55,1.45),tuple(h),5.,'#8fa8ff',.25)); s.ke=[l.data.energy for l in s.kl]; b=T.C.part['back'][0]; b=b if b.type=='MESH' else next(q for q in b.children_recursive if q.type=='MESH'); s.cloth=(b,b.data.materials[0],bpy.data.objects['roofL'].data.materials[0]); s.wall=bpy.data.objects['wall_n']; s.solid=[q for n in ('bear','duck','octopus','whale','robot','dino','rabbit') for q in s.Q[n].root.children_recursive if q.type in ('MESH','CURVES')]; S.keep('tent'); S.use('hand')
    def act(s,t):
        i=int(round(t*12)); S=s.S; G=s.G; calm(i>=13)
        if i<13:
            S.use('hand'); G.set(s.p1); G.hand('R','flat'); G.hand('L','hold' if i<5 else 'relaxed'); G.head.face('M',lids=(0,0)); h=G.head.root.matrix_world.translation; s.cam.look((0,h.y-1.25,h.z+.06),(0,h.y,h.z+.015),27.,4.,(0,h.y-.10,h.z+.1))
            f={5:.12,6:.55,7:1.}.get(i,0. if i<5 else 1.); lens,tail=(Vector(v) for v in s.TABLE[i>6]); P=Vector((0,-.05,.64)); R=Matrix.Translation(Vector((0,-.05*f,-.03*f)))@Matrix.Translation(P)@Matrix.Rotation(math.radians(80*f),4,'X')@Matrix.Translation(-P); G.torch.root.matrix_world=R@s.m0 if i<6 else Matrix.Translation(lens+(tail-lens).normalized()*.155)@(tail-lens).to_track_quat('Z','Y').to_matrix().to_4x4()      # it has slipped out of her hand and lies on the table, whole; it rolls a little
            for l,m in zip(s.lm,s.a0): l.matrix_world=R@m
            on_=[1,1,1,1,1,1,.8,.35][i] if i<8 else 0.
            for l,e in zip(s.lm,s.e0): l.data.energy=e*on_*(1 if i<7 else .5); l.hide_render=on_<=0
            S_=on_>0; G.root.hide_render=False; world('#0a1022',.02 if S_ else 0.); G.torch.on(S_); return
        S.use('tent'); T=s.t; K=s.K; C=T.C
        # u: 0 the torch lies before her .. 1 it lies where it stays; big: how much bigger than life the tent still is
        u=k(i,(20,0.),(22,.16,'lin'),(26,.80,'lin'),(28,1.,'out')); big=1+.62*k(i,(20,1.),(22,.80,'lin'),(26,.10,'lin'),(27,0.,'lin')); C.tent.j.scale=C.rack.scale=(big,)*3
        L0,L1=map(Vector,s.LIES); e=L1-L0; far,rise=e.xy.length,e.z/e.xy.length; P=[(v,q or tuple(L0.xy),a if q else math.degrees(math.atan2(e.y,e.x))) for v,q,a in s.ROLL]; x,y=k(u,*[(v,q) for v,q,_ in P],ease='lin'); a=math.radians(k(u,*[(v,a) for v,_,a in P],ease='lin')); y-=k(i,(27,0.),(29,.030,'out'),(31,0.)); p=Vector((x,y,L0.z))
        lit=i>=24; T.lay(p,p+far*Vector((math.cos(a),math.sin(a),rise*min(1.,max(0.,(u-.8)/.2)))) if u<1 else L1,{13:1.02,24:.35,25:.5,26:.8,27:1.3}.get(i,1.7),roll=-620*u)      # where one sees it. From 24 on its own beam sweeps over the floor; the wall behind her is dark
        o=C.L['torch'][0]
        if not lit: o.location=Vector((0,-.04,.70)).lerp(Vector((.02,.24,.05)).lerp(Vector((-.07,.10,.03)),u/.35),u); aim(o,(0,1.12,1.52)); o.data.spot_size=math.radians(122-60*u); C.L['torch'][1]=k(u,(0,62.),(.45,13.),ease='lin')*(.55 if i==13 else 1.)      # what it does until then: from low before her
        s.wall.hide_render=i<25; s.cloth[0].data.materials[0]=s.cloth[2 if i<24 else 1]      # as long as the giant stands there, the back blanket is pale: on dark blue with stars nobody sees a shadow. It becomes itself when the light has left it (and the wall of the room no longer looks through the magnified tent)
        for n in ('tower','table','crate'): [setattr(q,'visible_shadow',lit) for o_ in C.part[n] for q in (o_,*o_.children_recursive)]
        [setattr(q,'visible_shadow',lit) for q in s.solid]; C._update(); T.fill(.12+.95*k(i,(22,0.),(24,.45,'lin'),(28,1.)))
        for l,e in zip(s.kl,s.ke): l.data.energy=e*k(i,(22,0.),(24,.35,'lin'),(28,1.)); l.hide_render=i<=22
        d=k(t,(2.58,0.),(3.08,1.,'io')); K.tween(s.up,s.dn,round(d*6)/6); K.hand('R','flat' if d<.4 else 'relaxed'); z=on(k(t,(4.08,0.),(4.25,1.,'over')),2); K.pose(neck=(8*d+6*z,0,-26*z)); K.head.face('M',lids=(.05+.1*z,.05+.1*z),gaze=(-.5*z,-.5*d))
        f=k(t,(3.33,0.),(3.92,1.,'in'),(4.0,.985),(4.08,1.)); s.Q['dino'].fall(f,to=1,loc=(-.49,.12,0),turn=62); s.cam.look((.0,-2.35,.50),(0,.3,.64),34,8.,(0,.4,.6))
    TABLE=(((-.075,-.352,.6410),(.045,-.268,.6295)),((-.098,-.362,.6410),(.030,-.290,.6295)))      # lens and tail of the torch on the table, steps 6 and 7
    ROLL=((0,(-.03,.335),95),(.32,(-.25,.25),135),(.48,(-.350,.0),180),(.64,(-.30,-.16),195),(.80,(-.17,-.30),165),(1.,None,None))      # u, place of the lens, where it points (degrees, 90 = to the tower): it rolls round the saucer on her right side, never through him
    WAVE=(-.274,-.080,.932)      # her raised hand stands a little further out than in `hand`, so that it stands free beside the hood in the shadow too
    LIES=((.0,-.45,.0278),(-.42,.22,.27))      # where the torch comes to rest: the dinosaur stands in its light
@flow
class free(Shot):
    """not guilty. She sits the accused beside the empty plate, lifts his chin so that he hears it; when she lets go, the head sinks: he nods"""
    grade=dict(exposure=.60,bloom=.14); cut=dict(vignette=.3)
    def elbow(s,far):
        """after clasp(): the same grip for her left hand, but with the elbow lifted outwards: the cuff of the coat lies on the scarf instead of coming through it"""
        from girl_body import unit,put,world_of; G=s.G; W=G.frames(G.state()); I=np.linalg.inv(W['root']); p=put(I,np.array(world_of(s.B.root))[:3,3]); u=unit((p-put(I,W['chest'][:3,3]))*[1,1,0]); v=np.array([-u[1],u[0],0]); G.sleeve('L',.9).reach('L',p+v*(.075+.012+far)+np.array([0,0,.10])-u*.040,elbow=(1,0,.3),fingers=u-v*.10+[0,0,-.10],palm=-v,at='root')
    def under(s,x):
        """on the way through the air her right hand carries him from below, as one carries a small child: palm up under his seat, the fingers come out in front. x: 0 the grip of clasp() .. 1 under him"""
        if x<=0: return
        from girl_body import put,world_of,unit; G=s.G; q=G.state(); I=np.linalg.inv(G.frames(q)['root']); M=np.array(world_of(s.B.root)); f=-M[:3,1]; p=put(I,M[:3,3]); G.hand('R','relaxed').sleeve('R',.95).reach('R',p-f*.030+np.array([.055,.030,-.020]),elbow=(1,.3,-.8),fingers=np.array([1,-.55,.02])*[1,1,1],palm=(0,0,1),at='root')
        if x<1: from girl_body import between; G.set(between(q,G.state(),x))
    def build(s):
        s.t=T=Tent(); T.C.hide('front'); T.fill(1.2); s.Q=Q=dolls(T,False); Q['dino'].fall(1.,to=1,loc=(-.62,.30,0),turn=75); s.B=Q['bear']; s.G=G=her('sit',(.03,.40,-.395)); G.around(('floor',0.),('box',(-.30,-.30,-.10),(.30,.156,.09),.01)); G.settle(); s.sit=G.state()
        s.l=hidden(lamp('SPOT',(.02,-.74,.92),(.0,.28,.52),12.,'#e6edff',.10,20,.9),lamp('AREA',(.62,.30,.85),(0,.3,.5),2.6,'#8fa8ff',.2)); G.head.eyelight((.06,-1.40,.40))
        c=bpy.data.collections.new('no_shadow'); [c.objects.link(o) for o in s.B.root.children_recursive if o.type in ('MESH','CURVES')]; [setattr(o.light_linking,'link_state','EXCLUDE') for o in c.collection_objects]; s.clear=c      # as long as he is before her: the bear does not throw his shadow on her mouth and chin (it looked like a beard)
    def act(s,t):
        G,B=s.G,s.B; calm()
        for l in (s.l[0],s.t.C.L['torch'][0]): l.light_linking.blocker_collection=s.clear if t<1.80 else None      # later his own lids must shade his eyes again
        up=k(t,(0,0.),(.55,0.),(1.0,1.,'io'),(1.70,1.),(2.33,0.,'io')); go=k(t,(.55,0.),(1.08,.74,'io'),(1.70,.74),(2.17,1.,'io')); hop=.10*math.sin(math.pi*go); B.root.location=(BESIDE[0]*go,BESIDE[1]*go+.02*up,SAUCER*(1-go)+.13*up+hop*.3); B.root.rotation_euler[2]=math.radians(176+(BESIDE[3]+360-176)*go)
        c=k(t,(0,0.),(2.95,0.),(3.33,1.,'io'),(4.85,1.),(4.92,.55),(5.0,0.,'in')); d=k(t,(0,0.),(2.67,0.),(2.95,1.,'io'),(4.85,1.),(5.17,.0,'io')); B.pose(**{**SUNK,'head':(26-10*up-27*c+(4 if t>5.05 else 0),9-7*c,5-4*c)})
        n=k(t,(0,17.),(.6,20.),(1.0,8.),(1.7,8.),(2.3,20.),(3.0,20.),(3.4,16.),(4.33,16.),(4.58,22.,'io'),(4.85,17.)); G.set(s.sit); G.pose(spine=(10+4*(1-up)+5*d,0,-5*d),chest=(6+3*d,0,-8*go),neck=(n-6*d,0,-14*go-6*d))
        far=k(t,(0,.05),(.5,.0),(2.33,0.),(2.6,.07,'io')); w=t<2.55
        if w: G.clasp(B,half=.075,high=.10,far=far); s.elbow(far); s.under(k(t,(0,0.),(.55,0.),(.83,1.),(1.80,1.),(2.20,0.)))
        elif t<2.80:      # her left hand goes back to her lap in two poses
            from girl_body import between; q=G.state(); G.clasp(B,half=.075,high=.10,far=.07,sides='L'); s.elbow(.07); G.set(between(G.state(),q,k(t,(2.5,0.),(2.75,1.))))
        if not w and d>0:
            bpy.context.view_layer.update(); h=B.j['head'].matrix_world; rest=Vector((-.10,.14,.16)); q=rest.lerp(h@Vector((.092,.034,-.014)),d); G.hand('R','relaxed').sleeve('R',.8).reach('R',tuple(q),elbow=(1,.4,-.8),fingers=(.42,-1,.12),palm=(.75,.15,.75))      # her palm lies against his cheek and lifts his face
        o,m=lips('g2',t-s.cue['g2']); g=-.6*go; G.head.say(on(o,5),on(m,3),lids=(.22,.22),mood=-.10,brow=(0,-.25),gaze=(g,-.45)); s.cam.look((.04,-1.40,.40),(-.068,.2,.375),23.8,4.,(0,.15,.4))
def gather(G,k=.30):
    """her father's coat is far too long for her: she holds its two front corners up in her fists, as one lifts a skirt, so that her bare feet come out. Call it before pose and settle()"""
    P,F=G._pins,G._file; X=G.g['coat']['C'].X; low=[np.nonzero((X[:,2]<.035)&(X[:,1]<.05)&(X[:,0]*m>0)&(np.abs(X[:,0])<.235))[0] for m in (1,-1)]
    side=np.nonzero((X[:,2]<.075)&(X[:,1]<np.where(X[:,0]<0,.30,.175))&(np.abs(X[:,0])>=np.where(X[:,0]<0,.12,.20))&(X[:,1]>-.09))[0]; m_=np.sign(X[side,0])[:,None]*[1,0,0]      # the hem beside the lifted corner would sag to the ground and show its lining beside her left foot like a boot: it hangs further back and higher
    def pins(name,M,q):
        i,D=P(name,M,q)
        if name!='coat': return i,D
        I=[i,side]; W=M['root']; T=(X[side]*[.75,.6,.9]+[0,.115,.085]+.02*m_)@W[:3,:3].T+W[:3,3]; E=[D,np.column_stack([np.full(len(side),.06),T,np.zeros((len(side),3))])]
        for m,a,j in ((1,'L',low[0]),(-1,'R',low[1])):
            c=(M['hand'+a]@np.array([-.022*m,0,-.0405,1.]))[:3]; o=(X[j]-[m*.12,X[j,1].min(),-.01])*[.22,.22,.6]; I.append(j); E.append(np.column_stack([np.full(len(j),k),c+o,np.zeros((len(j),3))]))
        return np.concatenate(I),np.vstack(E)
    G._pins=pins; G._file=lambda kind,*a:F(kind+'_lift4',*a); return G
def bunch(G):
    """what she holds: the gathered edge of the coat goes through both fists and looks out above them as a ruffle; the lower end joins the lifted corner"""
    m_=G.g['coat']['S'].o.data.materials[0]; a=np.arange(60)*2*np.pi/60; Q=[(-.026,.001,0.),(-.029,.007,.05),(-.038,.0165,.22),(-.0405,.0190,.24),(-.037,.0195,.20),(-.030,.0155,.12),(-.022,.0122,.05),(-.010,.0112,.02),(.010,.0112,.02),(.022,.0125,.05),(.032,.0165,.14),(.046,.0215,.20),(.060,.0230,.22)]; q=np.array(Q); t=np.linspace(0,len(q)-1,44); y,r,f=(np.interp(t,np.arange(len(q)),q[:,i]) for i in range(3))
    for m,sd in ((1,'L'),(-1,'R')):
        w=1+f[:,None]*(np.cos(4*a+.9*m)+.55*np.cos(7*a+1.7+20*y[:,None]))/1.3; X=r[:,None]*w*np.cos(a); Z=r[:,None]*w*np.sin(a)-.010*np.clip((-.022-y)/.018,0,1)[:,None]**2; Y=y[:,None]+.0035*np.clip((-y-.03)/.01,0,1)[:,None]*np.cos(4*a+.9*m); n,c=X.shape; i=np.arange(n-1)[:,None]*c+np.arange(c)[None]; j=np.arange(n-1)[:,None]*c+(np.arange(c)[None]+1)%c
        o=mesh('bunch',np.stack([X,Y,Z],-1).reshape(-1,3),(np.stack([i,j,j+c,i+c],-1).reshape(-1,4),),m_,G.j['grip'+sd]); fluff(o,900,.0040,.00014,'#2f2f35',5,spread=.6,curl=.8,lift=.5)
@flow
class plate(Shot):
    """the empty place is taken. She lifts the hem of the coat, two bare feet step on the plate"""
    grade=dict(exposure=.60,bloom=.14); cut=dict(vignette=.3)
    def build(s):
        from girl_body import soft; s.t=T=Tent(); T.C.hide('front'); T.fill(1.2); s.B=b=bear(rot=(0,0,BESIDE[3]),**FUR); b.pose(**SUNK); b.root.location=BESIDE[:3]; s.G=G=gather(her('stand',(0,.20,0))); bpy.context.view_layer.update(); G.around(('floor',0.),*soft(b)); G.pose(spine=(12,0,0),chest=(10,0,0),neck=(22,0,0))
        for a in 'LR': G.hand(a,'hold').sleeve(a,.85).reach(a,((1 if a=='L' else -1)*.135,-.165,.425),elbow=(1,.5,-.2),fingers=(-.2,-.5,-1),palm=(-1,.2,0),at='root')
        bunch(G); G.settle(); s.p=G.state(); s.l=hidden(lamp('SPOT',(-.60,-.80,.50),(.0,.0,.10),15.,'#e6edff',.05,26,.9),lamp('AREA',(.55,.10,.45),(0,0,.1),2.6,'#8fa8ff',.12))
    def act(s,t):
        calm(); G=s.G; a=k(t,(0,0.),(.30,0.),(.75,1.,'io')); b=k(t,(0,0.),(.95,0.),(1.45,1.,'io')); y=.20-.11*a-.09*b; G.set(s.p); z=SAUCER*(.5*a+.5*b); G.root.location=(-.02*a+.02*b,y,z)
        f=lambda q,x:(x*(.06 if q<1 else .058),.20-.20*q,.048+SAUCER*(1. if q>.6 else q/.6)+.075*math.sin(math.pi*q)); G.tread('R',f(a,-1.),toes=(0,-1,-.75*math.sin(math.pi*a) if a<.9 else 0),sole=None); G.tread('L',f(b,1.),toes=(0,-1,-.75*math.sin(math.pi*b) if b<.9 else 0),sole=None)
        c=k(t,(0,0.),(1.75,0.),(1.92,1.),(2.25,1.),(2.42,.4)); G.toes('R',on(max(c,.5*(0<a<1)),2)); G.toes('L',on(max(c,.5*(0<b<1)),2))
        s.cam.look((.08,-.94,.17),(-.045,.0,.160),28.5,3.2,(0,-.05,.05))
def turned_hand(fingers,back):
    """how a left hand has to be turned (in the coordinates of the body): fingers = where they point, back = where the back of the hand looks"""
    f=np.asarray(fingers,float); f/=np.linalg.norm(f); n=-np.asarray(back,float); n=n-f*(n@f); n/=np.linalg.norm(n); return np.stack([-n,-np.cross(n,f),-f],1)
@flow
class leave(Shot):
    """(a) her backpack comes out of the dark (b) outside, from the hips down: slipper, slipper, a mustard sock, a bare foot in the light that falls out under the blankets. The toes in the sock curl; her foot takes one step toward the tent; when the sentence is over his hand comes over to hers, opens and stops a finger's width before it: they do not touch (the first thing they hold together is the bag, in `turn`)"""
    grade=dict(exposure=.60,bloom=.16); cut=dict(vignette=.3,lift=[(0.,1.41,2.,3.,.9,.01),(1.41,9.,.30,.55,.7)],push=(3.70,4.75,1.25,.5,.08))
    def build(s):
        import props; from parents_body import father,mother; from heads_parents import father_head,mother_head; s.S=S=Sets(); s.t=T=Tent(); s.G=G=her('stand',(.14,.06,SAUCER)); G.pose(spine=(15,0,-6),chest=(14,0,-6),neck=(10,0,-8)); s.P=P=props.backpack('standing',loc=(.58,-.17,0),rot=(0,0,-24)); G.settle(); s.p=G.state(); s.l=hidden(lamp('SPOT',(-.02,-.77,.55),(.36,-.18,.17),22.,'#e6edff',.05,22,.9),lamp('AREA',(.95,.25,.70),(.4,-.1,.2),9.,'#8fa8ff',.14)); S.keep('tent')
        s.F=F=father(father_head,loc=(.315,-1.36,0),rot=(0,0,180)); s.M_=M=mother(mother_head,loc=(-.315,-1.36,0),rot=(0,0,180)); s.hm=M.j['hips'].location[2]; s.zm=M.fk()['footR'][2,3]; s.w0=Vector(F.fk()['handL'][:3,3]); s.kf=hidden(lamp('SPOT',(-.50,-2.62,.36),(.13,-1.36,.03),66.,'#dfe8ff',.05,42,.8),lamp('SPOT',(-.45,-2.60,1.05),(.0,-1.40,.72),62.,'#dfe8ff',.05,16,.9)); S.keep('out')
    OPEN=(.132,-.020,-.002)      # where his wrist stops, seen from her wrist
    ASIDE=(.12,.0)     # outside: how far the child stands aside behind the blankets, so that no red scarf hangs in the gap below his hand
    def pack(s,t):
        """she takes the backpack: the pose of part (a) at the time t"""
        G=s.G; T=s.t; r=k(t,(0,0.),(.08,0.),(.40,1.,'io')); u=k(t,(0,0.),(.45,0.),(1.05,1.,'io'),(1.33,1.06)); G.set(s.p); G.pose(spine=(15-5*u,0,-6+9*u),chest=(14-5*u,0,-6+9*u)); P=s.P; P.root.location=(.58-.21*u,-.17-.02*u,.0); P.root.rotation_euler=(0,math.radians(-9*math.sin(math.pi*min(1,u))),math.radians(-24+14*u))
        h=Vector((.27,-.20,.52)).lerp(Vector((.435-.17*u,-.185,.405+.02*u)),r); G.hand('L','relaxed' if r<.8 else 'hold').sleeve('L',.75).reach('L',tuple(h),elbow=(1,.4,.2),fingers=(.25,-.35,-1),palm=(-.6,.6,0)); bpy.context.view_layer.update(); P.pull('L',tuple(G.j['gripL'].matrix_world.translation)) if r>.95 else P.pull('L')
    def act(s,t):
        G=s.G; T=s.t; S=s.S
        if t<s.M['cut']-.01:
            S.use('tent'); [setattr(o,'hide_render',True) for o,_ in S.o['out']]; s.P.show(True); [setattr(l,'hide_render',False) for l in s.l]; T.C.hide('front'); T.C.slit(0.,0.); [setattr(T.C.tent.o[o].location,'z',0.) for o in ('frontL','frontR')]; T.outside(0.); T.fill(1.); s.G.root.location=(.14,.06,SAUCER); s.pack(t)
            s.cam.look((.35,-1.22,.32),(.335,-.17,.225),25,4.,(.33,-.2,.2))
        else:
            S.use('tent'); [setattr(o,'hide_render',h) for o,h in S.o['out']]; [setattr(l,'hide_render',True) for l in s.l]; s.P.show(False); C=T.C; C.show('front'); C.hide('torch',solid=True); C.slit(.05,0.); [setattr(C.tent.o[o].location,'z',.055) for o in ('frontL','frontR')]; T.outside(1.5); s.G.root.location=(.14+s.ASIDE[0],.06+s.ASIDE[1],SAUCER); s.pack(s.M['cut']-1/12); s.P.show(False); F,M=s.F,s.M_      # light falls out under the blankets
            # `집을`: the toes in the sock curl. `나가겠습니다`: her foot goes toward the tent, she stops. After the last syllable his hand comes over, opens, and stays open before hers
            a=k(t,(0,0.),(3.25,0.),(3.50,1.,'io')); b=k(t,(0,0.),(4.08,0.),(4.42,1.,'io')); c=k(t,(0,0.),(2.72,0.),(2.75,-.5,'hold'),(2.83,.6,'hold'),(2.92,1.,'hold')); M.j['hips'].location=(0,-.055*a,s.hm-.006*a); lift=.045*math.sin(math.pi*a); M.step('R',(-.062-.02*a,-.17*a,s.zm+lift),yaw=6,pitch=10*math.sin(math.pi*a)); M.step('L',(.066,0.,s.zm+.022*a),yaw=10,pitch=20*a); M.pose(armR=(-3-7*a,13,0),foreR=(-10,0,0),armL=(-2+5*a,-4,0),foreL=(-10,0,0)); M.hand('R','relaxed')
            F.step('L',(.080,.0),yaw=40); F.step('R',(-.085,.03),yaw=16); F.pose(toesL=(30*c,0,0)); bpy.context.view_layer.update(); H=M.root.matrix_world@Vector(M.fk()['handR'][:3,3])
            F.pose(handL=(0,0,0))
            w=Vector(F.here(H+Vector(s.OPEN))); F.reach('L',tuple(s.w0.lerp(w,b)),kind='flat' if b>.6 else 'relaxed'); q=k(b,(0,0.),(.45,.25),(1,1.))
            if b>0: F.aim('handL',turned_hand(Vector((.05,0,-1)).lerp(Vector((.45,0,-.89)),q),Vector((-1,0,0)).lerp(Vector((-.60,.80,0)),q)))      # the hand opens and turns to hers
            s.cam.look((.0,-3.75,.40),(0,-1.2,.285),21.,11.,(0,-1.36,.3))
