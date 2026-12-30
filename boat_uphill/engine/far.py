"""far.py - the bare ridge in fog and the two other views of the sea of clouds.
    python far.py ridge|far|above OUT.jpg [scale] [t t t]"""
from worlds import *
import worlds
def stone(name,size,seed,material,parent=None,loc=(0,0,0),rot=(0,0,0),flat_=.6,cut=.32):
    """a rock: a ball of noise cut flat by the chisel"""
    q=rng('stone',seed); n=26; th=np.linspace(0,np.pi,n); ph=np.linspace(0,2*np.pi,2*n+1)[:-1]; T,P=np.meshgrid(th,ph,indexing='ij'); d=np.stack([np.sin(T)*np.cos(P),np.sin(T)*np.sin(P),np.cos(T)],-1).reshape(-1,3); r=1+.35*land.fbm(d[:,0]*1.3+seed*3.1+d[:,2],d[:,1]*1.3-d[:,2]*.7,4,seed); V=d*r[:,None]*np.array([1,q.uniform(.7,1),flat_*q.uniform(.8,1.1)]); m=2*n; I=np.arange(n-1)[:,None]*m; K=np.arange(m)[None]; F=np.stack([I+K,I+m+K,I+m+(K+1)%m,I+(K+1)%m],-1).reshape(-1,4); V,e=carve(V,F,cut,.97,seed,soft=.10); return mesh(name,V*size,F,material,parent,loc=loc,rot=rot,attrs=dict(edge=e))
def granite(a='#8b8f92',b='#565c61',moss='#646a45'):
    N=Net('granite'); g=N.node('NewGeometry',out=1); u=N.node('SeparateXYZ',{0:g},out=2); v=N.coord((1,1,1)); n=N.noise(v,3.,6.,.65); s=N.noise(v,42.,2.,.7); c=N.mixc(N.step(n,.36,.66),lin(b),lin(a)); c=N.mixc(N.math('MULTIPLY',N.step(s,.56,.68),.35),c,(.30,.31,.32)); c=N.mixc(N.math('MULTIPLY',N.math('MULTIPLY',N.step(u,.45,.9),N.step(N.noise(v,2.1,5.,.7),.50,.62)),.8),c,lin(moss)); c=N.mixc(N.math('MULTIPLY',N.attr('edge'),.25),c,(.36,.37,.38)); N.set(Base_Color=c,Roughness=.88,Specular_IOR_Level=.25); N.bump(N.math('ADD',N.math('MULTIPLY',s,.35),n),.55,.03); return N.m
class ridge(World):
    """the bare top in fog: the boat rows over stones, past a cairn and the summit stone"""
    sun=(48,16); suncol='#dfe6f0'; sunk=.35; air=dict(z0=1.5,soft=9.,dens=.013,big=7.,bigs=60.,mid=1.,mids=16.,haze=.0035,hz=90.,far_=900.,near=26.,sunc=(1.0,1.08,1.2),zen=(.36,.43,.52),hor=(.44,.50,.57),gnd=(.30,.35,.42),drift=(2.6,.5,.1),g=.6); grade=dict(exposure=.10,sat=.95,bloom=.06)
    def sky(s,D):
        d=np.array(s.dir); c=np.clip((D*d).sum(-1),0,1); z=np.clip(D[...,2],0,1); b=np.stack([.44-.12*z,.505-.10*z,.585-.06*z],-1); return b+(c**7*.24)[...,None]*np.array([.95,1.,1.05])+np.where(D[...,2:]<0,-.22,0)
    def ground(s,X,Y):
        """height of the crest: a saddle along the way of the boat, steep on both sides, rising to the right (the bow)"""
        y=np.abs(Y); off=smooth(1.1,6.5,y); a=(.030*np.clip(X-SPEED*20,-22,40)*np.where(Y>0,1.,.35)+.45*np.where(Y>0,1.,.12))*off; w=np.maximum(y-7,0); side=np.where(Y<0,.15,.34); return a-side*w-.014*w*w+(.62*land.fbm(X*.17,Y*.17,5,4)*np.where(Y>0,1.,.45)+.12*land.fbm(X*.9,Y*.9,4,9))*(.10+.90*off)
    def build(s):
        s.g=granite(); s.move=joint(name='move'); q=rng('ridge'); L=26.; X0,X1=-34.,64.
        V,F=land.field(lambda X,Y:s.ground(X,Y),X0,X1,-15.,34.,700,350); V[:,2]-=.17; mesh('crest',V,F,s.g,s.move)
        P=[]      # stones: many small, some big; none in the way of the boat higher than its hull
        for i in range(620):
            x,y=q.uniform(X0,X1),q.normal(0,7.5)+3; r=float(np.exp(q.normal(-1.35,.62))); lane=abs(y)<1.15+r
            if lane: r=min(r,.15)
            if y<-1.: r=min(r,.27)
            if y<-13: continue
            P.append((x,y,r))
        base=[stone(f'st{k}',1.,k,s.g,s.move,(0,0,-500),cut=.42) for k in range(9)]
        for i,(x,y,r) in enumerate(P): z=float(s.ground(np.array(x),np.array(y)))-.17; instance(base[i%9],[((x,y,z+r*.12),(q.uniform(-18,18),q.uniform(-18,18),q.uniform(0,360)),r)],s.move)
        # a cairn: visitors laid stone on stone
        def cairn(x,y,k,n=9):
            z=float(s.ground(np.array(x),np.array(y)))-.16
            for i in range(n):
                r=k*(.42*(1-i/n)**.8+.075); m=max(1,int(5*(1-i/n)**1.2)); 
                for j in range(m): a=j/m*2*np.pi+i; d=r*.62*(m>1); instance(base[(i*3+j)%9],[((x+d*math.cos(a),y+d*math.sin(a),z+.02+.0),(q.uniform(-7,7),q.uniform(-7,7),q.uniform(0,360)),r*(.80 if m>1 else 1.))],s.move)
                z+=r*.62*.92
        cairn(-3.9+SPEED*17,5.2,1.0); cairn(4.6+SPEED*17,8.4,.62,8); cairn(15.5+SPEED*17,6.4,1.1,10); cairn(-11.5+SPEED*17,5.8,.7,7)
        # the summit stone
        x,y=9.0+SPEED*16,4.6; z=float(s.ground(np.array(x),np.array(y)))-.2; S=sdf; q2=joint(s.move,(x,y,z),(0,-2,-31)); b=S.intersect(S.blend(S.rounded_box((.50,.15,.98),.05,(0,0,.92)),S.ellipsoid((.45,.14,.34),(0,0,1.75)),k=.12),S.rounded_box((.62,.175,1.3),.04,(0,0,.95)),k=.03); solid('summit',b,s.g,.025,.16,parent=q2); s.letters(q2,'정상',(0,-.172,1.28),.78)
        for k,(dx,dy,r) in enumerate(((-.5,.0,.42),(.5,.1,.46),(.05,-.35,.36),(.0,.35,.4))): instance(base[k],[((dx,dy,.05),(5,8,40*k),r)],q2)
        far_=rockmat('#2a3238','#59636a','#2b352f'); e=s.cam['eye']; az0=math.atan2(-e[1],-.1-e[0])
        P=[]
        for f,R,w,h,sd,c in ((1.02,150,34.,8.6,11,.85),(.10,210,26.,4.2,12,.8),(.55,420,24.,5.2,13,.9)): a=az0-math.atan((2*f-1)*math.tan(math.radians(15))); r=math.radians; P.append((e[0]+R*math.cos(a),e[1]+R*math.sin(a),R*r(w),R*math.tan(r(h)),sd,c))
        peaks(P,far_,base=.9)
    def letters(s,parent,text,loc,size):
        """carved letters, painted red like on old stones: thin raised strokes from the outline of the font"""
        import subprocess; f=font(); c=bpy.data.curves.new('t','FONT'); c.body=text; c.font=f; c.size=size; c.extrude=.012; c.align_x='CENTER'; c.space_line=.95; c.body='\n'.join(text); o=link(bpy.data.objects.new('t',c),parent,loc,(90,0,0)); c.materials.append(flat('#6e1f18',.7,noise=.3,scale=30)); return o
    def act(s,t): s.move.location=(-SPEED*t,0,0)
class far(clouds):
    """the same boat, far away and tiny between dark summits"""
    cam=dict(eye=(-108.,-188.,17.),to=(8.,0.,10.4),fov=22.); hazed=1500.; half=8; shadow=0
    air={**clouds.air,**dict(z0=-.17,big=10.,bigs=300.,mid=2.6,mids=21.,fine=1.0,fines=3.4,calm=16.,calm2=150.,steps=300)}
    def place(s,f,R): e=s.cam['eye']; to=s.cam['to']; a=math.atan2(to[1]-e[1],to[0]-e[0])-math.atan((2*f-1)*math.tan(math.radians(s.cam['fov']/2))); return e[0]+R*math.cos(a),e[1]+R*math.sin(a)
    def build(s):
        r=math.radians; near=rockmat('#0c1113','#20282a','#070c09'); mid=rockmat('#182024','#353e40','#121a15'); z0=s.cam['eye'][2]
        for m,P in ((near,((-.035,150,15.,13.,21,.95),(1.045,190,16.,14.,22,.95))),(mid,((.86,520,9.5,3.7,23,.95),(.135,700,10.,3.2,24,.9),(.60,1500,9.,3.0,25,.95),(.98,1300,9.,4.2,26,.95),(.30,1900,8.,2.2,27,.9),(.44,2700,14.,1.7,28,.95),(.74,3000,14.,3.3,29,.95)))): peaks([(*s.place(f,R),R*r(w),R*math.tan(r(h))+z0,q,c) for f,R,w,h,q,c in P],m,step=380)
        s.birds()
    def birds(s):
        """seven wild geese in a V, close behind the boat and faster: they fly past above it, the eye finds the boat"""
        m=flat('#15181d',.9); s.flock=joint(name='flock'); s.wing=[]; s.goose=[]; k_=1.2
        for i in range(7):
            k=(i+1)//2; g=1 if i%2 else -1; b=joint(s.flock,((-k*3.3+.5*math.sin(i*7))*k_,g*k*2.4*k_,(g*k*.98+.16*math.sin(i*3))*k_),name='goose'); b.scale=(k_,)*3; mesh('body',*tube(None,bez([(-.50,0,.0),(-.28,0,.0),(.02,0,-.01),(.26,0,.02),(.50,0,.05),(.70,0,.06),(.80,0,.05)],30),np.interp(np.linspace(0,1,31),[0,.12,.35,.55,.70,.85,.93,1.],[.015,.075,.125,.10,.038,.032,.045,.008]),seg=8),m,b); s.goose.append(b)
            for h in (1,-1): s.wing.append((mesh('wing',s.wingat(0.,h),s.wingF(),m,b,smooth=False),h,i))
    def wingF(s): I=np.arange(14)[:,None]*4+np.arange(3)[None]; return np.stack([I,I+1,I+5,I+4],-1).reshape(-1,4)
    def wingat(s,p,g):
        """a long narrow wing in two pieces: the hand follows the arm a little later. p: place in the beat"""
        u=np.linspace(0,1,15); a=math.radians(12+38*math.sin(p)); b=math.radians(-14+40*math.sin(p-1.05)); an=a+b*smooth(.38,.55,u); d=np.concatenate([[0],np.diff(u)])*1.18; y=np.cumsum(np.cos(an)*d); z=np.cumsum(np.sin(an)*d); ch=np.interp(u,[0,.15,.45,.8,1],[.30,.27,.24,.15,.03]); x=.17+.07*np.sin(np.pi*np.minimum(u/.85,1))-.20*smooth(.45,1,u); c=np.linspace(0,1,4); X=x[:,None]-ch[:,None]*c[None]; return np.stack([X,g*(y[:,None]+.05)+0*X,z[:,None]+.05+.018*np.sin(c*np.pi)[None]],-1).reshape(-1,3)
    def act(s,t):
        x,y=s.place(.315,245); s.flock.location=(x+5.2*(t-33.),y-1.6*(t-33.),9.6+.30*(t-33.)); s.flock.rotation_euler=(0,0,math.radians(-17))
        for w,h,i in s.wing: move(w,s.wingat(2*math.pi*(t*1.9+i*.23),h))
        for i,b in enumerate(s.goose): b.rotation_euler=(math.radians(9),0,0)
        u=(t-33.)/4.; e=clouds_cam(s.cam,u); s.c.look(e,s.cam['to'],s.cam['fov'])
    def breath(s,t): return {**super().breath(t),**dict(shift=(SPEED*t+float(os.environ.get('OFFX',0)),float(os.environ.get('OFFY',0))),vee=.95,veet=.46,veel=46.,veew=1.25,wake=.7,wlen=40.,boat=(.05,0,.1,3.6,1.9,.95))}
def clouds_cam(c,u): e=c['eye']; return (e[0]+5.*u,e[1]+1.*u,e[2]+1.3*u)
class above(clouds):
    """straight from above: the boat rows up the picture and its waves open like a mountain"""
    H_=46.; cam=dict(eye=(-3.6,0.,46.),to=(-3.6,0.,0.),fov=39.); shadow=16.; sun=(80,12); hazed=9000.; half=8; grade=dict(exposure=-.12,bloom=.18,sat=1.30)
    air={**clouds.air,**dict(z0=.30,big=2.,bigs=120.,mid=1.0,mids=9.,fine=1.0,fines=2.0,calm=0.,calm2=0.,steps=260,lsteps=9)}
    def build(s):
        from boat import hull      # a dark board under the bottom of the boat: no light comes up between the planks
        u=np.linspace(.004,.996,60); x,wb,wt,zb,zt=hull()(u); V=np.concatenate([np.stack([x,g*(wb+.012),zb-.045],1) for g in (1,-1)]); i=np.arange(59); mesh('under',V,np.stack([i,i+1,i+61,i+60],1),flat('#0b0a09',1.,0.),s.B.b); [mesh('cap',[(x[k],-wt[k]*.93,zb[k]-.05),(x[k],wt[k]*.93,zb[k]-.05),(x[k]+o,wt[k]*.93,zt[k]-.12),(x[k]+o,-wt[k]*.93,zt[k]-.12)],[(0,1,2,3)],flat('#0b0a09',1.,0.),s.B.b,smooth=False) for k,o in ((0,-.10),(59,.08))]
    def act(s,t): u=(t-37.)/4.; s.c.look((-3.9+.6*u,0,s.H_-5.*u),(-3.9+.6*u,0,0),39.,roll=-90.)
    def breath(s,t): return {**super().breath(t),**dict(vee=1.5,veet=.78,veel=30.,veew=.70,wake=.8,wlen=22.,wwid=.55,boat=(.05,0,.1,2.8,.75,.40))}
def font(): return bpy.data.fonts.load(KFONT)
KFONT=HERE+'/fonts/Pretendard-ExtraBold.otf'
if __name__=='__main__': a=sys.argv; [setattr(worlds,k,globals()[k]) for k in ('ridge','far','above')]; shot(a[1],a[2],float(a[3]) if len(a)>3 else .5,[float(q) for q in a[4:]] or [0.])
