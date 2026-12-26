"""scenes_h.py - her face: any, silence, object, proof, andme, tang. The girl stands on the saucer of the accused, her backpack on her back, and faces the opening of the tent (-Y)."""
import re
from stage import *
from scenes_e import her,hidden,SUNK,BESIDE,RABBIT
from flow import flow
STRAP=((.150,-.185,.655),(1,.2,-1.),(-1,-.1,.5),(0,1,.15))      # her fists close round the straps in front of the shoulders: wrist, elbow, fingers, palm (seen from the root)
def straps(G,over=.186,chest=.155,wide=.024,low=-.105,half=.056,top=.098,color='#7fc4ea',clean=True):
    """the sky-blue backpack seen from the front: two bands, sewn on to the coat, come over her shoulders beside the scarf and run down her chest. Call it once, after G.satchel(...) and before settle(): straps(G).
    Where a fist lies at the place of STRAP (see fists), the band runs taut from the shoulder into the fist and a short end hangs out below; this happens by itself in every pose. over, chest: distance from the middle on the shoulder and on the chest, or (left, right): a strap that no fist holds lies nearer to the neck and disappears under the scarf. clean: while the fist holds the band, the piece sewn on below it is not there (otherwise its edges come through)"""
    from girl_body import SIDES,put,fabric,bez,unit,step
    k='coat' if 'coat' in G.g and G.g['coat']['on'] else 'top'; g=G.g[k]; S,C=g['S'],g['C']; X=C.X
    if [x for x in S.things[-3:] if x[1].name.startswith('strap')]: [bpy.data.objects.remove(S.things.pop()[1]) for _ in range(3)]      # those of satchel() disappear under the scarf
    zp=put(G.MB['pack'],(0,0,0))[2]; B=C.grid['back']; nB=B.shape[1]-1; q=np.linspace(-1,1,7); cloth=fabric('cloth',color,7.,bump=.6,tone=.35,sheen=.35); row=lambda P,z,c:float(np.interp(z,X[P[:,int(c)],2],np.arange(len(P)))); out=[]
    two=lambda v:v if isinstance(v,tuple) else (v,v); over,chest=two(over),two(chest); OC=list(zip(over,chest))
    for m,a in SIDES:
        over,chest=OC[0 if m>0 else 1]; F=C.grid['front'+a]; R=len(F)-1; b=B if m>0 else B[:,::-1]
        def col(P,r,x): i=P[int(round(r)),:P.shape[1] if P is F else nB//2+1]; return float(np.interp(-x,-np.abs(X[i,0]),np.arange(len(i))))
        r0,lo=row(b,zp+top,8),row(F,zp+low,2); t=np.linspace(0,1,9); rb=r0+(R-r0)*t; cb=np.array([col(b,r,half+(over-half)*float(step(-.2,1.1,u))) for r,u in zip(rb,t)]); t=np.linspace(0,1,24); rf=R+(lo-R)*t; cf=np.array([col(F,r,over+(chest-over)*float(step(0,.45,u))) for r,u in zip(rf,t)])*(1-step(.72,1.02,t)); rl=row(b,zp-.050,16); un=np.array([(lo+(rl-lo)*u,col(b,rl,.090)*u) for u in np.linspace(0,1,14)]); I=[];W=[]
        sm=lambda r,c,n:bez(np.stack([r,c,0*r],1)[np.linspace(0,len(r)-1,n).astype(int)],len(r))[:,:2]; back=lambda L:np.stack([L[:,0],L[:,1] if m>0 else nB-L[:,1]],1)
        for n,L in (('back',back(sm(rb,cb,6))),('front'+a,sm(rf,cf,8)),('back',back(un))):
            P=C.grid[n]; T=np.gradient(L,axis=0); ri,ci=np.clip(L[:,0].astype(int),0,len(P)-2),np.clip(L[:,1].astype(int),0,P.shape[1]-2); hr=np.linalg.norm(X[P[ri+1,ci]]-X[P[ri,ci]],axis=1); hc=np.linalg.norm(X[P[ri,ci+1]]-X[P[ri,ci]],axis=1)+1e-6; t=unit(np.stack([T[:,0]*hr,T[:,1]*hc],1)); sd=m if n=='back' else -1; w_=q[None]*wide/2; i,w=S.spots(n,L[:,:1]-t[:,1:]*w_/hr[:,None]*sd,L[:,1:]+t[:,:1]*w_/hc[:,None]*sd); I.append(i); W.append(w)
        I,W=np.concatenate(I),np.concatenate(W); out.append(S.cover('strap',I,W,cloth,np.where(np.abs(q)==1,-.0008,.0078-.0018*q**2)[None]*np.ones((len(I),1)),flip=m<0)); z=9 if clean else len(I)//3*3
        if clean: o=out[-1]; [o.vertex_groups.new(name=q_).add(list(range(a_*7,b_*7)),1.,'REPLACE') for q_,a_,b_ in (('held',7,30),('free',19,38))]; M=o.modifiers.new('held','MASK'); M.vertex_group='held'; M.invert_vertex_group=True
        for j in (1,5): S._sew((mix(color,'#ffffff',.35),.0008,5),I[:z,j].reshape(-1,3,4),W[:z,j].reshape(-1,3,4),np.tile(np.array([.0056,.0078,.0056]),(z//3,1)),1)
    S.finish(); G.last=None
    # the taut piece between shoulder and fist: 40 rows, 8 points round
    n=40; r=np.arange(8)*np.pi/4; i=np.arange(n*8).reshape(n,8); Q=np.stack([i[:-1],np.roll(i[:-1],-1,1),np.roll(i[1:],-1,1),i[1:]],-1).reshape(-1,4); H=[(m,a,o,mesh('strap',np.zeros((n*8,3)),[*Q.tolist(),i[0,::-1].tolist(),i[-1].tolist()],cloth,G.root)) for (m,a),o in zip(SIDES,out)]
    # between coat and bag: both ends of a strap leave the cloth and run into the back of the bag, wherever it swings
    B_=[(m,o,k_,mesh('strap',np.zeros((n*8,3)),[*Q.tolist(),i[0,::-1].tolist(),i[-1].tolist()],cloth,G.root)) for (m,a),o in zip(SIDES,out) for k_ in (0,1)]; IN=((.058,.022,.052),(.078,.024,-.034))      # where they are sewn on inside the bag (joint pack): top, bottom
    def bridge(I):
        J=np.array(G.j['pack'].matrix_world)
        for m,o,k_,h in B_:
            p=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',p); M=I@np.array(o.matrix_world); p=put(M,p.reshape(-1,7,3)); p=p[::-1] if k_ else p; a_=put(I,put(J,np.array(IN[k_])*[m,1,1])); c=p[:,1:6].mean(1); d=unit(c[0]-c[3]); L=bez(np.array([c[3],c[0],c[0]+d*.012,a_*.55+(c[0]+d*.012)*.45,a_]),n); T=unit(np.gradient(L,axis=0)); s_=unit(p[0,6]-p[0,0]); s_=unit(s_-T*(T@s_)[:,None]); f=np.cross(T,s_); v=L[:,None]+s_[:,None]*(np.cos(r)*wide*.44)[None,:,None]+f[:,None]*(np.sin(r)*.0034)[None,:,None]; h.data.vertices.foreach_set('co',np.asarray(v,np.float32).ravel()); h.data.update()
    def ring(m,L,w):
        x=np.linspace(0,1,n); u=np.linspace(0,1,len(L)); w=np.interp(x,np.linspace(0,1,len(w)),w)*wide/2; L=np.stack([np.interp(x,u,L[:,c]) for c in range(3)],1); T=unit(np.gradient(L,axis=0)); f=unit(np.array([[.25*m,-.8,.6]])-T*(T@np.array([.25*m,-.8,.6]))[:,None]); s_=np.cross(T,f); return L[:,None]+s_[:,None]*(np.cos(r)[None,:,None]*w[:,None,None])+f[:,None]*(np.sin(r)[None,:,None]*.0034)
    def taut(*_):
        bpy.context.view_layer.update(); I=np.array(G.root.matrix_world.inverted()); bridge(I)
        for m,a,o,h in H:
            g=put(I,np.array(G.j['grip'+a].matrix_world.translation)); p=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',p); p=p.reshape(-1,7,3); e=put(I,p[[9,12],3]@np.array(o.matrix_world)[:3,:3].T+np.array(o.matrix_world)[:3,3]); near=abs(g[0]*m-.15)<.075 and -.32<g[1]<-.10 and e[0,2]-.24<g[2]<e[0,2]-.03
            if near and not clean: L=bez(np.array([e[0]+[0,-.002,.003],e[1]+[0,-.012,.006],e[1]*.45+g*.55+[m*.004,-.020,.006],g+[0,-.004,.012],g+[0,-.002,-.014],g+[m*.004,-.006,-.050],g+[m*.008,.004,-.092]]),120); x=np.linspace(0,len(L)-1,n); L=np.stack([np.interp(x,np.arange(len(L)),L[:,c]) for c in range(3)],1)
            if near and clean: c=put(I@np.array(o.matrix_world),p[[4,6,8,10,12],1:6].mean(1)); L=bez(np.array([c[0],c[1]+[0,0,.004],c[2]+[m*.002,-.003,.010],c[3]+[m*.002,-.012,.011],c[4]*.45+g*.55+[m*.004,-.020,.006],g+[0,-.004,.012],g+[0,-.002,-.014],g+[m*.004,-.006,-.050],g+[m*.008,.004,-.092]]),180); v=ring(m,L,np.interp(np.linspace(0,1,len(L)),[0,.42,.56,.66,.76,1],[1.02,1.02,.55,.55,.85,.85]))
            elif near: v=ring(m,L,np.interp(np.linspace(0,1,n),[0,.45,.60,.70,.78,1],[1,1,.55,.55,.8,.8]))
            else: v=np.repeat(np.repeat(e[:1]-[0,-.02,.02],n,0)[:,None],8,1)
            h.data.vertices.foreach_set('co',np.asarray(v,np.float32).ravel()); h.data.update()
            if clean: o.modifiers['held'].vertex_group='held' if near else 'free'; o.modifiers['held'].show_render=o.modifiers['held'].show_viewport=bool(near or g[2]>e[0,2]-.02)      # and with the fist above the shoulder: the piece that is crumpled under the raised arm. A hanging arm leaves the strap as it is
    bpy.app.handlers.render_pre.append(taut); return out
def fists(G,sides='LR',dz=0.):
    """hands at the straps of the backpack, like a child on the way to school"""
    p,e,f,q=STRAP; [G.hand(a,'hold').sleeve(a,.8).reach(a,((1 if a=='L' else -1)*p[0],p[1],p[2]+dz),elbow=e,fingers=f,palm=q,at='root') for a in sides]; return G
def nape(G):
    """for pictures from behind: her mother's scarf also lies over the back of her head, down over the collar of the coat (by itself it covers only crown and cheeks, and from behind one sees black hair like a hole). Rides on the neck"""
    n,m=150,120; v=np.linspace(0,1,n)[:,None]; a=np.radians(np.linspace(-112,112,m))[None]; z=np.interp(v,[0,.14,.30,.48,.62,.74,.84,.93,1],[.302,.290,.248,.170,.100,.045,.006,-.030,-.052]); r=np.interp(v,[0,.14,.30,.48,.62,.74,.84,.93,1],[.012,.075,.128,.151,.153,.153,.153,.155,.155])
    for _ in range(12): z[1:-1]=(z[:-2]+2*z[1:-1]+z[2:])/4; r[1:-1]=(r[:-2]+2*r[1:-1]+r[2:])/4
    sag=np.clip((v-.45)/.35,0,1)**2; q=v*26+.5*np.cos(a*1.3)*sag; r=r+.0042*np.abs(np.sin(np.pi*q))+sag*(.0040*np.sin(5*a+9*v)+.0030*np.sin(9*a-14*v+1)); z=z-.030*sag+.062*(1-np.cos(a))*sag; a=a*(1+.10*sag)
    V=np.stack([r*1.02*np.sin(a),.010+r*.98*np.cos(a),np.broadcast_to(z,r.shape)],-1).reshape(-1,3); i=np.arange(n*m).reshape(n,m); Q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4); U=np.stack(np.broadcast_arrays(a*.15,-v*.42),-1).reshape(-1,2)
    return mesh('nape',V,Q,G.g['scarf']['S'].o.data.materials[0],G.j['neck'],uv=U)
def tuck(G):
    """under the scarf the hair at the temples lies flatter: otherwise it comes through the knitting as two black holes beside her right cheek"""
    for o in G.head.root.children_recursive:
        if o.type=='MESH' and 'hair' in o.name:
            I=np.array(G.j['neck'].matrix_world.inverted()@o.matrix_world); v=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',v); v=v.reshape(-1,3); q=v@I[:3,:3].T+I[:3,3]; w=np.clip((np.abs(q[:,0])-.092)/.028,0,1)*np.clip((.20-q[:,2])/.05,0,1)*np.clip((.05-q[:,1])/.04,0,1); q[:,0]*=1-.115*w; q[:,1]+=.010*w; J=np.linalg.inv(I); o.data.vertices.foreach_set('co',(q@J[:3,:3].T+J[:3,3]).astype(np.float32).ravel()); o.data.update()
def lashes(G,brow=.9,mood=-.85):
    """two dark threads on the edges of the closed lids, so that shut eyes are read as eyes on a phone. returns them, hidden; show them while the lids are closed (.9)"""
    from heads_a import ER,EF; O=[]
    for e in G.head.eye.values(): c=.9; mu=np.radians(np.linspace(-66,66,24)); E=np.radians(G.head._edge(mu,c,.55*brow+.25*max(0,-mood),e['sx'],False)); r=ER+.0040; k=np.cos(mu); o=tube('lash',np.stack([r*np.sin(mu),-(ER*EF-.0058*c**1.5+.0040)*k*np.cos(E)-.0006,r*k*np.sin(E)],1),.00125,mat('wool','#1a100e',scale=30.),e['j'],seg=6); o.visible_shadow=False; o.hide_render=True; O.append(o)
    return O
def edge(s):
    """from `andme` on: the torch on the floor draws a cold edge from below on chin and scarf. The last thing of the court; its lamps are s.cold"""
    e=s.eyes(); s.cold=[hidden(lamp('SPOT',(-.27,-.36,.50),(e.x-.035,e.y+.05,e.z-.13),13.,'#6fa4ff',.02,44,.8)),s.W.C.L['torch'][0],s.W.C.L['torch2'][0]]
def clear(s,l,k=.62,size=.26):
    """the lamp l on the skin of her face: the part k of it comes past scarf, coat, straps and hands, the rest still throws their shadow, but a softer one; everything else keeps the lamp as it is. (Lit from below, the scarf laid its shadow on her jaw like a beard)"""
    H=s.G.head; p={o:n for n,o in H.p.items()}; O=[o for o in H.root.children_recursive if o.type in('MESH','CURVES')]; skin=[o for o in O if not re.match('hair|stray|neck|bead|drop|rim|shade',p.get(o,o.name)) and 'hair' not in o.name]; rest=[o for o in s.G.root.children_recursive if o.type in('MESH','CURVES') and o not in O]
    def some(name,things,out): c=bpy.data.collections.new(name); [c.objects.link(o) for o in things]; out and [setattr(q.light_linking,'link_state','EXCLUDE') for q in c.collection_objects]; return c
    on,off,no=some('skin',skin,False),some('not skin',skin,True),some('no shadow',rest,True); l.light_linking.receiver_collection=off
    for v,free in ((k,True),(1-k,False)):
        q=l.copy(); q.data=l.data.copy(); q.data.energy=l.data.energy*v; q.data.shadow_soft_size=l.data.shadow_soft_size if free else size; bpy.context.scene.collection.objects.link(q); q.light_linking.receiver_collection=on; q.light_linking.blocker_collection=no if free else None
    s.skin=skin; return s
def wave(F,k=1.):
    """the open hand of the father, five fingers spread, for a shadow: hangs on his right wrist in place of the flat one (which holds its fingers together: as a shadow it is a paddle). Call show() after every F.show()"""
    A=lambda f,t:(0.,-t*k,-f*k); C=lambda a,b,r0,r1:sdf.round_cone(a,b,r0*k,r1*k); N=[C(A(.0,0.),A(.030,.002),.021,.027),C(A(.030,-.012),A(.058,-.018),.018,.0125),C(A(.030,.012),A(.060,.020),.018,.0125),C(A(.035,0.),A(.062,0.),.018,.013)]
    for t,f,L,g in ((.0245,.060,.066,17.),(.0085,.066,.074,4.),(-.0085,.064,.069,-9.),(-.0245,.055,.056,-24.)): g=math.radians(g); N.append(C(A(f,t),A(f+L*math.cos(g),t+L*math.sin(g)),.0098,.0082))
    N+=[C(A(.014,.012),A(.040,.042),.0150,.0118),C(A(.040,.042),A(.072,.066),.0115,.0095)]; o=solid('wave',sdf.blend(*N,k=.005*k),mat('wool','#c98f6c',scale=8.),.0022,F.j['handR'])
    def show(on): o.hide_render=not on; [setattr(q,'hide_render',True) for q in (F.p['handR_flat'],*F.p['handR_flat'].children_recursive)]
    return show
def aside(G):
    """the left end of her scarf can be laid over her left forearm, out of the way of what stands before her. returns set(u): 0 it hangs as the cloth wants .. 1 aside"""
    S=G.g['scarf']['S']; C=S.C; g=C.grid['scarf']; ids=np.unique(np.r_[g[len(g)//2+1:].ravel(),C.loose['fringeB'].ravel()]); old=S.update; now=[0.]
    def update(L,tag='1'):
        x=C.x; y=x.copy(); w=np.clip((.42-y[ids,2])/.26,0,1); w=w*w*(3-2*w)*now[0]; y[ids]+=w[:,None]*[.112,-.035,.012]; C.x=y; old(L,f'{tag}/{now[0]:.2f}'); C.x=x
    def put_(u):
        if u!=now[0]: now[0]=u; G.last=None
    S.update=update; return put_
class Her(Shot):
    """common stage: the little tent, the girl on the saucer in coat, scarf and backpack; the torch on the floor lights her from low on her right side. From `proof` on warm light falls in from the open blankets before her"""
    grade=dict(exposure=.90,bloom=.14); cut=dict(vignette=.32); UPTO=(.03,.0,.84); POSE='together'; WARM=0.; TURN=0.; LASH=(.9,-.85); BANDS={}; CLEAN=True      # CLEAN: see straps(); LASH: brow and mood of the closed eyes
    def build(s):
        s.W=T=Tent(slit=(.75,.50) if s.WARM else (0.,0.)); T.warm(s.WARM); T.C.hide('front'); s.G=G=her(s.POSE,(0,0,SAUCER),rot=(0,0,s.TURN),pack=True); straps(G,color='#3f9fe6' if s.WARM else '#7fc4ea',clean=s.CLEAN,**s.BANDS); bpy.context.view_layer.update(); tuck(G); s.lash=lashes(G,*s.LASH); s.ready(G); G.settle(); s.p=G.state(); T.lay(T.REST[0],s.UPTO); bpy.context.view_layer.update(); s.h=G.head.root.matrix_world.translation.copy(); s.n0=math.degrees(G.j['neck'].rotation_euler[0]); s.lights()
    def ready(s,G): fists(G)
    def lights(s):
        h=tuple(s.eyes()); s.l=hidden(lamp('SPOT',(-.36,-.75,.46),h,15.,'#eaf0ff',.10,36,.9),lamp('AREA',(.75,.35,1.15),(0,-.02,.85),4.2,'#8fa8ff',.25)); s.W.fill(1.1)
    word=None      # (open, wide) set by hand instead of lips()
    def eyes(s): return s.h+Vector((0,-.10,.124))
    def talk(s,line,t,**k):
        shut=min(k.get('lids',(0,0)))>=.9; k['lids']=tuple(min(.9,v) for v in k.get('lids',(0,0))); k['gaze']=(0,.05) if shut else k.get('gaze',(0,0)); [setattr(o,'hide_render',not shut) for o in s.lash]; o,w=(s.word or lips(line,t-s.cue[line])) if line else (0.,0.); s.G.head.say(on(o,5) if not s.word else o,on(w,3),**k)
    def nod(s,x=0.,z=0.,y=0.): s.G.set(s.p); s.G.pose(neck=(s.n0+on(x,1),on(y,1),on(z,1)))
@flow
class any(Her):
    """any objections? very calm. She looks from one toy to the other: the dinosaur on her right, the rabbit on her left, the bear at her feet. She stands half turned, so that one sees what she carries on her back"""
    TURN=13.
    def lights(s): super().lights(); clear(s,s.l[0])
    def act(s,t):
        z=k(t,(0,-19.),(.50,-19.),(.75,0.,'io'),(1.17,0.),(1.42,17.,'io'),(2.45,17.)); g=k(t,(0,-.6),(.42,-.6),(.5,.3),(.75,0.),(1.08,0.),(1.17,.7),(1.42,.45),(1.92,.45),(2.0,-.5),(2.45,-.5)); y=k(t,(0,-.45),(.42,-.45),(.5,0.),(1.08,0.),(1.17,-.4),(2.0,-.75),(2.45,-.75)); b=1. if 1.99<t<2.09 or .41<t<.51 else 0.
        s.nod(4 if y<-.1 else 1.,z-s.TURN); s.talk('g5',t,gaze=(on(g,10),on(y,10)),lids=(max(b,.12),)*2,brow=(0,.12)); e=s.eyes(); s.cam.look((.0,-1.14,e.z-.20),(-.035,0,e.z-.050),26.5,2.6,tuple(e)); s.G.head.eyelight((.0,-1.14,e.z-.20))
@flow
class silence(Her):
    """nobody answers. (a) her hands stand the dinosaur on his feet again, hold him and shake him softly, twice: say something. They let go; he nods loosely and tips over. Her face is not in the picture: nobody has seen her cry (b) the rabbit (c) the bear. The longest five seconds of the film"""
    CLEAN=False; POSE='crouch'; cut=dict(vignette=.32,zoom=(1.,1.09,.46,.42)); CUT1,CUT2=3.13,4.08; D0=(-.030,-.282,0); LEAN=12.
    def ready(s,G): G.reach('R',(-.165,-.190,.262),elbow=(1,.3,-.2),fingers=(.35,-1,-.35),palm=(.2,.1,-1),at='root'); G.reach('L',(.165,-.190,.262),elbow=(1,.3,-.2),fingers=(.35,-1,-.35),palm=(.2,.1,-1),at='root'); G.sleeve('R',.8).sleeve('L',.8)
    def build(s):
        from dino import dino; from rabbit import rabbit; s.D=dino(); s.D.pose(jaw=(9,0,0),spine=(3,0,0)); s.D.face(lids=.35,frown=.2); s.D._hull=s.D.hull(); bpy.context.view_layer.update(); s.s0=s.D.j['spine'].matrix_world.inverted()@s.D.root.matrix_world; s.arms={q:s.D.deg(q) for q in ('armL','armR')}; super().build(); s.aside=aside(s.G)
        s.R=r=rabbit(loc=RABBIT,rot=(0,0,-34)); r.limp('sit',edge=True); s.B=b=bear(rot=(0,0,BESIDE[3]),**FUR); b.pose(**SUNK); b.root.location=BESIDE[:3]
        s.a=hidden(lamp('SPOT',(-.34,-.74,.50),(-.03,-.27,.16),13.,'#e6edff',.07,48,.85),lamp('AREA',(.62,.10,.62),(0,-.24,.15),9.,'#8fa8ff',.18),lamp('AREA',(.50,-.76,.42),(.07,-.29,.16),2.4,'#dfe6ff',.16)); c=bpy.data.collections.new('hands'); [c.objects.link(q) for a in 'LR' for o in (s.G.p['hand'+a+'_relaxed'],) for q in (o,*o.children_recursive)]; s.a[2].light_linking.receiver_collection=c; s.b=hidden(lamp('SPOT',(-.20,-.62,.60),(.50,.20,.34),34.,'#e6edff',.05,24,.9)); s.c=hidden(lamp('SPOT',(-.75,-.75,.42),(-.285,.10,.16),11.,'#e6edff',.05,20,.9),lamp('AREA',(.15,-.55,.35),(-.285,.10,.16),.35,'#dfe8ff',.06))
    def lights(s): pass
    def act(s,t):
        a=t<s.CUT1; b=not a and t<s.CUT2; [setattr(l,'hide_render',not a) for l in s.a]; s.b.hide_render=not b; [setattr(l,'hide_render',a or b) for l in s.c]; s.W.fill(.7); s.D.show(a); s.G.show(a)
        if a:
            G,D=s.G,s.D; u=k(t,(0,1.),(.33,1.),(.92,-.03,'io'),(1.0,.02),(1.08,0.)); f=k(t,(0,0.),(2.17,0.),(2.33,.05,'in'),(2.83,1.,'in'),(2.92,.985),(3.0,1.)); G.set(s.p); s.aside(on(k(t,(.08,0.),(.42,1.),(2.58,1.),(2.92,0.)),6))      # otherwise the end of her scarf hangs through his belly
            nd=k(t,(1.92,0.),(2.0,9.,'lin'),(2.08,21.,'lin'),(2.17,14.,'lin'),(2.25,7.,'lin'),(2.33,10.,'lin'))      # she lets go: the head nods once, loosely, like dead matter
            i=int(t*12+.01); a=next((g*(1.,-1.)[i-n] for n,g in ((13,1.),(19,1.35)) if 0<=i-n<2),0.); h=next((g*(-.7,1.2,-.6,.25)[i-n] for n,g in ((13,1.),(19,1.35)) if 0<=i-n<4),0.)      # two small shakes, two poses each; head and arms come after, like cloth
            D.pose(spine=(3+3*abs(a),5*a,8*a),neck=(nd*.4,5*h,4*h),head=(nd*.6+5*abs(h),11*h,.35*nd+8*h),**{q:tuple(np.add(s.arms[q],(26*h*g,0,0))) for q,g in (('armL',1),('armR',-1))})
            D.fall(max(0.,u),to=1,loc=s.D0,turn=s.LEAN) if f<=0 else D.fall(f,to=-1,loc=s.D0,turn=s.LEAN); bpy.context.view_layer.update(); m=D.root.matrix_world; mS=D.j['spine'].matrix_world
            # both hands take him at the sides of his head; they let go carefully and stay near, in case he falls; when he falls they come too late, and then they sink
            r=k(t,(0,0.),(.25,1.,'io'),(1.92,1.),(2.17,.62,'io'),(2.25,.55),(2.33,.55),(2.58,.80,'out'),(2.83,.45),(3.1,.25,'io'))
            for q,sd in (('L',1),('R',-1)): near=(mS@s.s0 if f<=0 else m)@Vector((sd*.090,-.052,.160)); free=Vector((sd*.165,-.190,.262)); p=free.lerp(near if f<=0 or r<.7 else Vector((near.x*.4+sd*.05,near.y,.19)),on(r,24)) if f<=.5 else free.lerp(Vector((sd*.09-.05,-.30,.19)),on(r,24)); G.hand(q,'relaxed').reach(q,tuple(p),elbow=(1,.5,.1),fingers=(-.50,-1,-.05),palm=(-.95,.3,-.15))
            s.cam.look((.05,-1.256,.388),(-.020,-.280,.125),23.5,3.2,(0,-.30,.16))
        elif b: s.cam.look((.10,-.50,.34),(.462,.170,.292),26,3.2,(.44,.12,.34))
        else: s.cam.look((-.235,-.60,.095),(-.283,.10,.150),21.,3.2,(-.285,.03,.18))
@flow
class object(Her):
    """the turning point. From behind: a small girl with a backpack before the closed tent, one black line from roof to floor. Then a voice that is not hers: her shoulders jump, nothing else. A switch is heard; on one single frame the blankets glow,
    and on them stands, huge above the child, the shadow of a man with messy hair, one hand raised as in school. She turns her head: a cheek, lashes, a nose with a warm edge.
    (For this picture the tent is a quarter bigger, and she stands nearer to the opening. The man is real: he kneels outside between the lamp of the living room and the blankets)"""
    grade=dict(exposure=.65,bloom=.16); cut=dict(vignette=.36,zoom=(1.,1.03,.60,.40)); TURN=26.; AT=(-.34,-.20,SAUCER); LAMP=Vector((-.16,-3.4,.35)); PALM=(.100,-1.66,1.035)      # PALM: his right wrist beside his ear, the forearm upright, the elbow low
    def build(s):
        from parents_body import father; from heads_parents import father_head; super().build(); G,T=s.G,s.W; nape(G); G.root.location=s.AT; T.C.show('front'); T.C.hide('tower','table','back','rack',solid=True); T.C.tent.j.scale=(1.25,)*3; T.C.slit(.014,.006); T.fill(.42)
        s.F=F=father(father_head,loc=(-.205,-1.66,0),rot=(0,0,180)); F.kneel(sit=0.,lean=2,raise_='R'); F.reach('R',F.here(s.PALM),bow=(-.62,-.70,-.75)); F.aim('handR',[[0,-1,0],[-1,0,0],[0,0,-1]]); s.open_=wave(F,1.42); s.sun=hidden(lamp('AREA',tuple(s.LAMP),(-.1,-1.,1.1),400.,'#ffb869',.014)); s.room=mesh('room',[(-1.6,-3.5,-.1),(1.6,-3.5,-.1),(1.6,-3.5,3.),(-1.6,-3.5,3.)],[(0,1,2,3)],glow('#c9772a',.55,'room')); s.room.visible_diffuse=s.room.visible_shadow=False
        s.r=hidden(lamp('SPOT',(1.05,1.25,1.15),(-.32,-.15,.80),20.,'#dfe8ff',.10,48,.9),lamp('AREA',(.75,.35,1.35),(-.3,-.1,.9),3.2,'#8fa8ff',.25)); s.hot=hidden(lamp('AREA',(.22,-.74,1.02),(-.30,-.22,.97),4.5,'#ffc98f',.16))
    def lights(s): pass
    def act(s,t):
        G,F=s.G,s.F; on_=t>=s.M['click']-.01; F.show(on_); s.open_(on_); s.sun.hide_render=s.hot.hide_render=s.room.hide_render=not on_
        j=k(t,(0,0.),(.62,0.),(.67,1.,'hold'),(.75,1.),(.83,.55),(.92,.55),(1.0,.35),(1.17,.35),(1.33,.2)); i=int(t*12+.01)-29; w,c=(0.,0.) if i<0 else ((.38,0.),(.80,.55),(1.05,1.06))[i] if i<3 else (1.,1.)      # the start: up in one pose, down slowly. The turn: the head begins, the shoulders follow, she stands (and settles by a hair)
        G.set(s.p); G.root.location=s.AT[:2]+(s.AT[2]+(.012 if .66<t<.74 else 0.),); G.shift(armL=(.004*j,0,.024*j),armR=(-.004*j,0,.024*j),padL=(0,0,.020*j),padR=(0,0,.020*j)); G.j['pack'].location=G.j['pack'].location+Vector((0,0,(0,.030,.012)[1 if .66<t<.74 else 2 if .74<t<.83 else 0]))
        G.pose(neck=(15-18*max(w,.3*(j>0))-6*w,0,-10+64*w),chest=(0,0,10*c),spine=(0,0,4*c)); s.talk(None,t,tear=1.,lids=(.12,.12),brow=(.4,.5),gaze=(-.25*w,.35*w-.3*(1-w))); s.cam.look((.60,2.2,1.20),(-.115,-.35,1.02),24.6,3.2,(-.30,-.15,1.))
@flow(cuts=(.40,))
class proof(Her):
    """she is the judge again: wipes her nose with the sleeve that is too long, then strict"""
    WARM=.55; grade=dict(exposure=.25,bloom=.14)
    def lights(s): s.l=hidden(lamp('AREA',(.27,-1.15,1.02),(0,0,.85),4.,'#ffcf98',.30),lamp('AREA',(-.75,.35,1.15),(0,-.02,.85),3.,'#8fa8ff',.25)); s.W.fill(.35); s.wipe()
    def wipe(s): G=s.G; [setattr(o,'hide_render',True) for n_,o in G.head.p.items() if n_.startswith('ear')]; G.take('wipe'); G.sleeve('R',0.); fists(G,'L'); s.q=G.state(); G.set(s.p); fists(G)
    def act(s,t):
        G=s.G; e=s.eyes(); w=t<.40
        if w: G.set(s.q); G.hand('R','relaxed').sleeve('R',0.); x=(0,-9,-2,7,0)[min(4,int(t*12+.01))]; G.pose(neck=(12,0,-8+x)); G.head.face('M',lids=(1.,1.),brow=(-.2,-.2),mood=-.2)
        else: r=k(t,(.40,0.),(.60,1.,'out')); G.tween(s.q,s.p,on(r,12)); G.hand('R','hold' if r>.6 else 'relaxed').sleeve('R',.8*r); G.pose(neck=(s.n0+8-9*r,0,0)); s.talk('g6',t,lids=(.14,.14),brow=(-.1,-.55*r))
        s.cam.look((.10,-1.10,e.z-.04),(0,0,e.z-.05),25.5,2.6,tuple(e)); G.head.eyelight((.10,-1.10,e.z-.04))
@flow
class andme(Her):
    """and I? She looks at the sock, then up at them. No judge any more"""
    WARM=.55; grade=dict(exposure=.12,bloom=.14); wipe=lambda s:None
    def lights(s):
        """as in `proof`, with the cold edge; it passes close to her fist: hand and strap are left out of it, they shone brighter than her face"""
        import re; proof.lights(s); edge(s); c=bpy.data.collections.new('fist'); [c.objects.link(o) for o in s.G.root.children_recursive if o.type!='EMPTY' and re.search('hand|strap|fist',o.name)]; s.cold[0].light_linking.receiver_collection=c; [setattr(o.light_linking,'link_state','EXCLUDE') for o in c.collection_objects]
    def act(s,t):
        u=k(t,(0,0.),(.67,0.),(1.0,1.,'io')); v=k(t,(0,0.),(1.67,0.),(1.92,1.,'io')); b=1. if .74<t<.84 or 2.57<t<2.68 else 0.; s.nod(15-15*u+2*v,-6*(1-u)+7*u-12*v); s.talk('g9',t,gaze=(on(.15*(1-u)+.35*u*(1-v)-.35*v,10),on(-.85*(1-u)+.30*u,10)),lids=(max(b,.22-.14*u),)*2,brow=(on(.15+.35*u,6),on(.45+.25*u,6)),mood=on(-.15-.25*v,8),tear=on(.10+.12*v,20)); e=s.eyes(); s.cam.look((.10,-.98,e.z+.05),(0,0,e.z-.045),24,2.2,tuple(e)); s.G.head.eyelight((.10,-.98,e.z+.05))
class tang(Her):
    """she wants to stay a judge. Chin, one tear, a hammer made of breath: she says it with her whole mouth, and her head strikes once. Then the mouth lets go together with the lids; the torch clicks off: only the cold edge from below goes out, the warm light stays half a second on her closed eyes. The court is switched off, not the home"""
    WARM=.55; LASH=(.42,.30); CLEAN=False; lights=lambda s:(proof.lights(s),edge(s)); wipe=lambda s:None; grade=dict(exposure=.12,bloom=.18); cut=dict(vignette=.32,labels=[dict(name='e5',t0=3.25,t1=9.,x=.5,y=.42,w=.74,rot=-2,big=True)])
    def act(s,t):
        e=s.eyes(); off=t>=s.M['black']-.01; click=t>=s.M['click']-.01
        if off and not hasattr(s,'_lit'): s._lit=[(o,o.hide_render) for o in bpy.data.objects if o.type=='LIGHT']
        if hasattr(s,'_lit'): [setattr(o,'hide_render',True if off else h) for o,h in s._lit]
        [setattr(o,'hide_render',click) for o in s.cold]
        if hasattr(s.W.torch,'on'): s.W.torch.on(not click)
        world('#0a1022',0. if off else .02); q=k(t,(0,0.),(.5,.35),(1.0,.55),(1.67,.85),(2.4,1.)); c=(0,.16,-.06,.12)[int(t*12+.01)%4]*k(t,(0,0.),(.4,1.),(1.75,1.),(1.95,0.)); u=k(t,(0,0.),(2.25,0.),(2.58,1.)); s.nod(2+k(t,(1.67,0.),(1.75,-1.,'lin'),(1.83,-3.,'lin'),(1.92,-3.,'lin'),(2.0,4.,'lin'),(2.08,5.,'lin'),(2.17,3.,'lin'),(2.25,1.,'lin'),(2.33,0.,'lin'))+6*u,0.,2.)      # one stroke of a hammer: up, down, rest
        i=int(t*12+.01); s.word=[(.62,-.3),(1.09,.1),(.90,.1),(.36,-.3)][i-23] if 23<=i<27 else (0.,0.)      # `tang`: round, wide open, open, closing; shut from 2.25
        shut=1. if u>.7 else u; s.talk('g8',t,mood=on((-.45-.4*q+c)*(1-u)+.30*u,16),tear=k(t,(0,.25),(.67,.60),(1.08,.70),(1.92,1.)),lids=(max(shut,.10+.08*q),)*2,brow=(on(.15+.15*q*(1-u),8),on((.45+.45*q)*(1-u)+.42*u,8)),gaze=(0,.05),blush=.75); s.cam.look((.03,-.92,e.z-.02),(0,0,e.z-.045),21.5,2.4,tuple(e)); s.G.head.eyelight((.03,-.92,e.z-.02),0. if off else 1.3)
