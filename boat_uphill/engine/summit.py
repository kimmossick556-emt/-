"""summit.py - the bare top of the mountain in fog: slabs of granite with cracks, dry grass in the wind, cairns and the summit stone (film 16-18 s, and on the screen in the room until 28.6 s).
    python summit.py OUT.jpg [scale] [t t t]     test pictures
The ground is one stiff piece that moves toward -X with SPEED, as in the other worlds."""
from worlds import *
import worlds_land as L_, far as F_
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter,map_coordinates,distance_transform_edt
fbm,ridged=land.fbm,land.ridged
class Slabs:
    """broken rock: every cell is one slab with its own height and tilt; the borders are cracks"""
    def __init__(s,box,size,seed,long_=1.7,angle=24.,rough=.22):
        q=rng('slabs',seed); x0,x1,y0,y1=box; a=math.radians(angle); s.c,s.s=math.cos(a),math.sin(a); s.k=np.array([1/long_,1.])/size; m=max(x1-x0,y1-y0)*.75/size+3; g=np.arange(-m,m+1); X,Y=np.meshgrid(g,g); s.o=np.array([(x0+x1)/2,(y0+y1)/2]); P=np.stack([X.ravel()+(Y.ravel()%2)*.5,Y.ravel()],1)+q.uniform(-.42,.42,(X.size,2)); s.P=P; s.t=cKDTree(P); n=len(P); s.h=q.normal(0,1,n); s.g=q.normal(0,1,(n,2)); s.tone=q.uniform(0,1,n); s.size,s.seed,s.rough=size,seed,rough
    def at(s,x,y):
        """-> number of the slab, distance to its border (metres), height 0-centred, tilt height"""
        X=x-s.o[0]; Y=y-s.o[1]; r=s.rough; X=X+r*s.size*fbm(x/s.size*.9,y/s.size*.9,4,s.seed); Y=Y+r*s.size*fbm(x/s.size*.9+31.7,y/s.size*.9-12.3,4,s.seed+1); U=np.stack([(X*s.c+Y*s.s)*s.k[0],(-X*s.s+Y*s.c)*s.k[1]],-1); d,i=s.t.query(U.reshape(-1,2),k=2); p,q=s.P[i[:,0]],s.P[i[:,1]]; b=(d[:,1]**2-d[:,0]**2)/(2*np.linalg.norm(q-p,axis=1)+1e-9)*s.size; w=U.reshape(-1,2)-p; sh=x.shape
        return i[:,0].reshape(sh),b.reshape(sh),s.h[i[:,0]].reshape(sh),((w*s.g[i[:,0]]).sum(1)*s.size).reshape(sh)
def granite():
    """grey granite, damp from the fog: grains, rust, lichen, moss in the cracks"""
    N=Net('granite2'); v=N.node('VectorMath',{0:N.node('NewGeometry'),1:N.node('CombineXYZ',{0:N.node('Value')})},operation='ADD'); N.t.nodes['Value'].name='shift'; crack,cav,tone,flat_=[N.attr(k) for k in('crack','cav','tone','up')]; big=N.noise(v,.55,5.,.62); mid=N.noise(v,3.1,6.,.66); fine=N.noise(v,55.,3.,.7); grain=N.noise(v,170.,2.,.6)
    c=N.mixc(N.step(N.math('MULTIPLY_ADD',tone,.35,N.math('MULTIPLY',mid,.75)),.28,.74),lin('#3b3d3a'),lin('#8f897c')); c=N.mixc(N.math('MULTIPLY',N.step(big,.50,.70),.55),c,lin('#7a6549')); c=N.mixc(1.,c,N.node('CombineColor',{i:N.math('MULTIPLY_ADD',grain,1.5,.25) for i in range(3)}),'MULTIPLY')
    li=N.node('TexVoronoi',{'Vector':N.node('VectorMath',{0:v,1:N.node('VectorMath',{0:N.node('TexNoise',{'Vector':v,'Scale':9.,'Detail':3.},out=1),3:.10},operation='SCALE')},operation='ADD'),'Scale':3.2,'Randomness':1.}); lm=N.math('MULTIPLY',N.step(N.math('ADD',li,N.math('MULTIPLY',fine,.12)),.30,.22),N.step(N.noise(v,.9,3.,.6),.47,.60)); c=N.mixc(N.math('MULTIPLY',lm,N.math('MULTIPLY',N.step(flat_,.35,.8),.86)),c,N.mixc(N.step(mid,.4,.6),lin('#c9cdb6'),lin('#aeb98e')))
    l2=N.node('TexVoronoi',{'Vector':v,'Scale':7.5,'Randomness':1.}); c=N.mixc(N.math('MULTIPLY',N.math('MULTIPLY',N.step(N.math('ADD',l2,N.math('MULTIPLY',fine,.2)),.30,.20),N.step(N.noise(v,1.3,3.,.6,.3),.52,.62)),.85),c,lin('#c08a34'))
    c=N.mixc(N.step(cav,.04,.55),c,N.mixc(.42,c,lin('#b9b2a2'))); c=N.mixc(N.math('MULTIPLY',N.step(N.math('MULTIPLY',cav,-1.),.10,.75),.72),c,lin('#23251f')); c=N.mixc(N.math('MULTIPLY',N.step(N.math('MULTIPLY_ADD',mid,.55,crack),.62,1.05),.92),c,N.mixc(N.step(fine,.35,.65),lin('#1c1d14'),lin('#3e432a')))
    wet=N.step(N.math('MULTIPLY_ADD',big,-.9,N.math('MULTIPLY_ADD',mid,.5,.75)),.35,.75); c=N.mixc(N.math('MULTIPLY',wet,.38),c,(.012,.013,.013)); N.set(Base_Color=c,Roughness=N.math('MULTIPLY_ADD',wet,-.16,N.math('MULTIPLY_ADD',fine,.20,.74)),Specular_IOR_Level=.22); N.bump(N.math('ADD',N.math('MULTIPLY',fine,.70),N.math('ADD',N.math('MULTIPLY',grain,.25),mid)),.85,.034); return N.m
def rock(name,seed,material,n=60,flat_=.62,cut=.40,fine=.014):
    """a loose stone: noise ball, cut flat, weathered"""
    q=rng('rock',seed); th=np.linspace(0,np.pi,n); ph=np.linspace(0,2*np.pi,2*n+1)[:-1]; T,P=np.meshgrid(th,ph,indexing='ij'); d=np.stack([np.sin(T)*np.cos(P),np.sin(T)*np.sin(P),np.cos(T)],-1).reshape(-1,3); f3=lambda k,s,o:(fbm(d[:,0]*k+s*3.1,d[:,1]*k+7.7,o,s)+fbm(d[:,1]*k+s*1.7,d[:,2]*k-4.1,o,s+3)+fbm(d[:,2]*k-s*2.3,d[:,0]*k+2.2,o,s+5))/1.9; V=d*(1+.42*f3(1.2,seed,3))[:,None]*np.array([1,q.uniform(.68,1),flat_*q.uniform(.8,1.1)]); m=2*n; I=np.arange(n-1)[:,None]*m; K=np.arange(m)[None]; F=np.stack([I+K,I+m+K,I+m+(K+1)%m,I+(K+1)%m],-1).reshape(-1,4)
    V,e=carve(V,F,cut,.95,seed,soft=.12); u=f3(7.,seed+20,4); w=f3(24.,seed+40,3); V=V*(1+fine*2.2*u+fine*w)[:,None]; N_=normals(V,tris(F)); return mesh(name,V,F,material,None,loc=(0,0,-500),attrs=dict(crack=np.zeros(len(V)),cav=np.clip(e*.22-.02+u*.55+w*.35,-1,1),tone=np.full(len(V),q.uniform(.45,1.)),up=np.clip(N_[:,2],0,1)))
class ridge(World):
    """the bare top in fog: the boat rows over the rock, past a cairn and the summit stone"""
    sun=(48,16); suncol='#e6ebf2'; sunk=.9; half=7; air=dict(z0=1.2,soft=8.,dens=.0125,big=7.,bigs=60.,mid=1.,mids=16.,haze=.0033,hz=90.,far_=900.,near=26.,sunc=(1.0,1.08,1.2),zen=(.36,.43,.52),hor=(.44,.50,.57),gnd=(.30,.35,.42),drift=(2.6,.5,.1),g=.6); grade=dict(exposure=.14,sat=1.02,bloom=.06)
    span=(16.,28.7)      # the part of the film that is to be taken (seconds): only that piece of the land is built finely
    def __init__(s,*a,**k): k['clear']=True; super().__init__(*a,**k)
    def sky(s,D):
        d=np.array(s.dir); c=np.clip((D*d).sum(-1),0,1); z=np.clip(D[...,2],0,1); b=np.stack([.44-.12*z,.505-.10*z,.585-.06*z],-1); f=np.array([.4719,.8817,0]); return b+(c**7*.24)[...,None]*np.array([.95,1.,1.05])+np.where(D[...,2:]<0,-.22,0)+np.clip(-(D*f).sum(-1),0,1)[...,None]**1.5*np.array([.16,.17,.18])
    def crest(s,X,Y):
        """the large shape: flat along the way of the boat, falling away on both sides, rising toward the bow"""
        y=np.abs(Y); off=smooth(1.1,6.5,y); a=(.030*np.clip(X-SPEED*20,-22,40)*np.where(Y>0,1.,.35)+.42*np.where(Y>0,1.,.10))*off; w=np.maximum(y-7,0); side=np.where(Y<0,.15,.34); return a-side*w-.014*w*w+.62*fbm(X*.17,Y*.17,4,4)*np.where(Y>0,1.,.35)*(.06+.94*off)-.17
    def rockat(s,X,Y,full=False):
        lane=smooth(.80,2.3,np.abs(Y)); k=np.where(Y>0,1.,.26); A_=.16+.84*lane; i,b,h,t=s.s1.at(X,Y); j,b2,h2,t2=s.s2.at(X,Y); zone=smooth(-.10,.25,fbm(X*.31,Y*.31,3,77)); z=s.crest(X,Y); z=z+A_*k*(.115*h+.16*t); z=z+(.35+.65*lane)*zone*(.030*h2+.10*t2); w=.16; z=z-.055*np.clip(1-b/w,0,1)**2-(.10+.05*lane)*np.exp(-(b/.030)**2)-zone*(.018*np.clip(1-b2/.07,0,1)**2+.045*np.exp(-(b2/.016)**2))
        q=fbm(X*.55+Y*.2,Y*.8,4,31)*4.2+.35*t; f=q-np.floor(q); z=z+.034*A_*(np.floor(q)+smooth(0,.10,f)-q*.35); z=z+.024*fbm(X*2.3,Y*2.3,3,51)+.015*fbm(X*7.,Y*7.,4,52)
        if not full: return z
        return z,np.maximum(np.exp(-(b/.045)**1.5),zone*.9*np.exp(-(b2/.028)**1.5)),s.s1.tone[i]
    def build(s):
        bpy.context.scene.cycles.max_bounces=3; q=rng('summit'); s.g=granite(); s.move=joint(name='move'); X0,X1=-15.,56.; s.xa,s.xb=SPEED*s.span[0]-8.5,SPEED*s.span[1]+15.; here=lambda x:(x>s.xa-1.)&(x<s.xb+1.); box=(X0-3,X1+3,-12.,34.); s.s1=Slabs(box,1.55,1); s.s2=Slabs(box,.42,2,1.4,-31.,.28)
        # the ground: as fine as the picture where it is near, coarser behind
        k=1/max(.5,min(1.,s.k)); dx=.0125*k; Y_=[-9.6]
        while Y_[-1]<13.: Y_.append(Y_[-1]+.024*k*(1+max(0,Y_[-1]+2)*.10+max(0,-6.-Y_[-1])*.3))
        xs=np.arange(s.xa,s.xb,dx); ys=np.array(Y_); X,Y=np.meshgrid(xs,ys); z,cr,tn=s.rockat(X,Y,True); sm=lambda a:gaussian_filter(z,(a/.024/k,a/dx)); cav=np.clip((z-sm(.05))/.012*.6+(z-sm(.22))/.05*.5,-1,1); gx=np.gradient(z,axis=1)/dx; gy=np.gradient(z,axis=0)/np.gradient(ys)[:,None]; up=1/np.sqrt(1+gx*gx+gy*gy); n,m=X.shape; I=np.arange(n*m).reshape(n,m); F=np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4); mesh('rock',np.stack([X,Y,z],-1).reshape(-1,3),F,s.g,s.move,attrs=dict(crack=cr.ravel(),cav=cav.ravel(),tone=tn.ravel(),up=up.ravel())); print('ground',n*m,flush=True)
        g=lambda x,y:s.rockat(np.asarray(x,float),np.asarray(y,float)); V,F=land.field(lambda X,Y:s.crest(X,Y)-.05,X0-20,X1+30,11.5,36.,300,90); mesh('behind',V,F,s.g,s.move,attrs=dict(crack=np.zeros(len(V)),cav=np.zeros(len(V)),tone=np.full(len(V),.5),up=np.ones(len(V))))
        base=[rock(f'st{i}',i,s.g) for i in range(8)]; flat_=[rock(f'fl{i}',20+i,s.g,40,.34,.5) for i in range(6)]; tiny=[rock(f'ti{i}',40+i,s.g,9,.6,.7,.0) for i in range(5)]; put=lambda o,x,y,r,sink=.25,z=None,tilt=16: instance(o,[((x,y,(float(g(x,y)) if z is None else z)+r*(.42-sink)),(q.uniform(-tilt,tilt),q.uniform(-tilt,tilt),q.uniform(0,360)),r)],s.move)
        S=[]      # loose stones: big ones behind the boat and along the crest, small ones everywhere, none in the way of the hull
        for i in range(430):
            x,y=q.uniform(X0,X1-8),q.normal(2.5,6.2); r=float(np.exp(q.normal(-1.55,.62)))
            if y<-9 or y>12.5: continue
            if abs(y)<1.25+r: r=min(r,.085)
            if y<-1.: r=min(r,.24)
            here(x) and S.append((x,y,min(r,.85)))
        for i,(x,y,r) in enumerate(S): put(base[i%8],x,y,r,.30)
        G=np.stack([q.uniform(X0,X1-8,6700),q.normal(-.8,3.4,6700)],1); G=G[(G[:,1]>-9)&(G[:,1]<9)&here(G[:,0])]; G=G[smooth(-.25,.30,fbm(G[:,0]*.7,G[:,1]*.7,3,91))*1.1>q.random(len(G))]; gz=g(G[:,0],G[:,1])      # gravel in patches
        for i in range(5): j=np.arange(i,len(G),5); instance(tiny[i],[((G[a,0],G[a,1],gz[a]+.004),(q.uniform(0,360),q.uniform(0,360),0),float(np.exp(q.normal(-3.55,.40)))) for a in j],s.move)
        def cairn(x,y,k,n=9):      # visitors laid stone on stone
            z=float(g(x,y))-.05*k
            for i in range(n):
                r=k*(.40*(1-i/n)**.9+.085); m=max(1,int(5*(1-i/n)**1.3)); h=r*.40
                for j in range(m): a=j/m*2*np.pi+i*1.3; d=r*.60*(m>1); instance(flat_[(i*3+j)%6],[((x+d*math.cos(a)+q.normal(0,.012*k),y+d*math.sin(a)+q.normal(0,.012*k),z+h*.5),(q.uniform(-5,5),q.uniform(-5,5),q.uniform(0,360)),r*(.78 if m>1 else 1.))],s.move)
                z+=h*.92
        [cairn(x+SPEED*17,y,k,n) for x,y,k,n in ((-3.9,5.2,1.05,9),(4.6,8.6,.66,8),(15.5,6.4,1.1,10),(-11.5,5.8,.75,7),(22.,9.,.8,8)) if here(x+SPEED*17)]
        s.stone(9.0+SPEED*16,4.6,base,q); s.grass(q)
        far_=rockmat('#2a3238','#59636a','#2b352f'); e=s.cam['eye']; az0=math.atan2(-e[1],-.1-e[0]); P=[]
        for f,R,w,h,sd,c in ((1.02,150,34.,8.6,11,.85),(.10,210,26.,4.2,12,.8),(.55,420,24.,5.2,13,.9)): a=az0-math.atan((2*f-1)*math.tan(math.radians(15))); r=math.radians; P.append((e[0]+R*math.cos(a),e[1]+R*math.sin(a),R*r(w),R*math.tan(r(h)),sd,c))
        peaks(P,far_,base=.9)
    def stone(s,x,y,base,q):
        """the summit stone: an upright block of granite, letters cut into it and painted red"""
        z=float(s.rockat(np.array([x]),np.array([y]))[0])-.12; S=sdf; j=joint(s.move,(x,y,z),(0,-2,-31)); b=S.intersect(S.blend(S.rounded_box((.50,.15,.98),.05,(0,0,.92)),S.ellipsoid((.46,.15,.36),(0,0,1.76)),k=.12),S.rounded_box((.62,.175,1.3),.04,(0,0,.95)),k=.03); d=meshing.mesh_sdf(b,cell=.0105); V,F=d.vertices,(d.quads,d.tris); V,e=carve(V,F,.17,.95,'summit',soft=.10); f=lambda k,o,sd:fbm(V[:,0]*k+V[:,1]*k,V[:,2]*k,o,sd); N_=normals(V,tris(F)); V=V+N_*(.010*f(4.,4,5)+.0035*f(21.,3,6))[:,None]
        from PIL import Image,ImageDraw,ImageFont; k=400; im=Image.new('L',(k*1,int(k*2.0))); D_=ImageDraw.Draw(im); ft=ImageFont.truetype(HERE+'/fonts/Pretendard-ExtraBold.otf',int(k*.80)); [D_.text((k/2,int(k*(.50+.92*i))),c,255,font=ft,anchor='mm') for i,c in enumerate('정상')]; M=gaussian_filter(np.asarray(im,np.float32)/255,2.); w,h,top=.80,1.60,1.80      # letters 80 cm wide
        u=(V[:,0]/w+.5)*k; v=(top-V[:,2])/h*2.0*k; ink=map_coordinates(M,[v,u],order=1,mode='constant')*(N_[:,1]<-.35); ink=smooth(.30,.70,ink); V[:,1]+=.026*ink; N_=normals(V,tris(F)); N=Net('summitstone'); base_=granite(); 
        s.sm=m=base_.copy(); t=m.node_tree; p=t.nodes['Principled BSDF']; mixn=t.nodes.new('ShaderNodeMix'); mixn.data_type='RGBA'; at=t.nodes.new('ShaderNodeAttribute'); at.attribute_name='ink'; old=p.inputs['Base Color'].links[0].from_socket; t.links.new(at.outputs[2],mixn.inputs[0]); t.links.new(old,mixn.inputs[6]); mixn.inputs[7].default_value=(*lin('#c42a1c'),1); t.links.new(mixn.outputs[2],p.inputs['Base Color'])
        mesh('summit',V,F,m,j,attrs=dict(crack=np.zeros(len(V)),cav=np.clip(e*1.1-.12,-1,1)*(1-ink),tone=np.full(len(V),.85),up=np.clip(N_[:,2],0,1)+.45*(1-ink),ink=ink))
        for i,(dx,dy,r) in enumerate(((-.58,.0,.40),(.58,.1,.44),(-.12,-.40,.27),(.35,-.36,.22),(.0,.35,.4))): instance(base[i],[((dx,dy,.10),(5,8,40*i),r)],j)
    def grass(s,q):
        """dry mountain grass in the cracks and behind the stones"""
        n=94000; P=np.stack([q.uniform(-14.,48.,n),q.uniform(-9.,11.,n)],1); z,cr,_=s.rockat(P[:,0],P[:,1],True); lo=gauss=smooth(.02,.34,fbm(P[:,0]*.45,P[:,1]*.45,4,61)); keep=q.random(n)<np.clip(.10*cr+.62*lo*(.25+.75*cr)+.34*smooth(.18,.5,lo-.35),0,1)*np.where(np.abs(P[:,1])<1.3,.25,1.)*np.where(P[:,1]<-1,.62,1.); keep&=(P[:,0]>s.xa-1)&(P[:,0]<s.xb+1); g_=q.uniform(0,1,(n,5)); P,z,g_=P[keep],z[keep],g_[keep]; s.gp=P; m=len(P); s.gt=6.2832*g_[:,0]; s.gk=(.55+.70*g_[:,1])*np.where(P[:,1]>1.5,1.15,.8)*(1+.25*fbm(P[:,0]*.5,P[:,1]*.5,2,63)); s.gf=6.28*g_[:,2]; s.gn=.30*(g_[:,3]-.5); mat=L_.leafmat('#4c4c24','#c2a463','#dcc07c',.42,.55,.25,.35); s.tufts=L_.Herd('dry',[L_.tuft(200+i,26,.40,.0056,4,(4,26),(18,78),.045) for i in range(7)],mat,np.c_[P,z-.012],None,s.move,tone=s.gn); print('grass',m,flush=True)
    def act(s,t):
        s.move.location=(-SPEED*t,0,0); [setattr(m.node_tree.nodes['shift'].outputs[0],'default_value',SPEED*t) for m in (s.g,s.sm)]; P=s.gp; X=P[:,0]-SPEED*t; Y=P[:,1]; d=s.B.dip; L,H=L_.parting(X,Y,(d.x-.2,d.y,.26)); w=L_.gust(P[:,0],Y,t,5,(5.2,-1.2),4.2); f=np.stack([.16+.52*w+.05*np.sin(11.3*t+s.gf),-.05-.13*w+.045*np.cos(9.7*t+s.gf*1.7)],1); L=L+f*(1-.7*np.clip(np.linalg.norm(L,axis=1),0,1))[:,None]; s.tufts.set(L_.axes(s.gt,s.gk,L,H),tone=s.gn+.22*(w-.45))
if __name__=='__main__':
    a=sys.argv; import resource; cpu=lambda:sum(resource.getrusage(resource.RUSAGE_SELF)[:2]); c0=cpu(); X=ridge(float(a[2]) if len(a)>2 else .5,int(os.environ['HALF']) if 'HALF' in os.environ else None); print('built, cpu',round(cpu()-c0,1),flush=True); P=[]
    for t in [float(q) for q in a[3:]] or [17.5]: c0=cpu(); P.append(X.frame(t)); print(t,'cpu',round(cpu()-c0,1),flush=True)
    cv2.imwrite(a[1],np.vstack(P),[1,94])
