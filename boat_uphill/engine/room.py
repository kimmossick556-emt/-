"""room.py - the small dark screening room and its five shots. Light comes from the screen only: six soft lamps with the colours of the boat film that is running there (clip.py).
    python room.py R1|R3|R4|R5|R6 OUT.jpg [scale] [t t t]      test pictures, t = film time in seconds
A shot: look(t) linear picture, frame(t) finished picture, key(t): equal keys = equal picture. The people move 12 times a second; finished pictures of them are kept in build/room."""
from kit import *; import develop as D, clip, timeline as TL, hashlib, zipfile
from people import Person
import people as PP
SX,SY,SZ=4.4,2.475,1.85; RX,RY,RZ=3.4,9.6,3.1; DOOR=(-2.35,-1.45,2.06); BEAM=(0.,8.72,2.74)      # screen: width, height, middle; room; door x0 x1 height; lens of the projector
SEATS=dict(mop=(-1.25,3.30),granny=(-.64,3.44),client=(-.03,3.34),friend=(.68,3.58),director=(1.30,3.30),perm=(-1.16,4.60),beanie=(-.26,4.50),elder=(.40,4.45),student=(1.38,4.55),rider=(-.57,5.78),guard=(.10,5.90),office=(.78,5.75))
ALL=list(SEATS); STEP=.13      # the two rows behind stand on low steps (not in R4)
row=lambda y:0 if y<4. else 1 if y<5.15 else 2
# ================= time =================
def ease(t,*K):
    """key frames (time,value),... with soft starts and stops"""
    if t<=K[0][0]: return K[0][1]
    for (a,p),(b,q) in zip(K,K[1:]):
        if t<b: x=(t-a)/(b-a); return p+(q-p)*x*x*(3-2*x)
    return K[-1][1]
def snap(t,t0,d=.25,over=.10):
    """0 -> 1 from t0 on, quick, a little too far and back"""
    x=(t-t0)/d
    if x<=0: return 0.
    if x<1: return (1+over)*(1-(1-x)**2.6)
    return 1+over*max(0.,1-(x-1)/1.3)**2*(1. if x<2.3 else 0.)
def bump(t,t0,d): x=(t-t0)/d; return math.sin(math.pi*x)**2 if 0<x<1 else 0.
def rough(v,q): return round(round(v/q)*q,4)+0.
# ================= shapes =================
def boxes(name,B,material,parent=None,bev=0.,**k):
    """many boxes ((x0,y0,z0),(x1,y1,z1)) in one mesh; bev: cut edges along z"""
    V=[];F=[]
    for a,b in B:
        a,b=np.minimum(a,b),np.maximum(a,b); o=len(V); e=min(bev,(b[0]-a[0])*.3,(b[1]-a[1])*.3)
        P=[(a[0]+e,a[1]),(b[0]-e,a[1]),(b[0],a[1]+e),(b[0],b[1]-e),(b[0]-e,b[1]),(a[0]+e,b[1]),(a[0],b[1]-e),(a[0],a[1]+e)] if e>0 else [(a[0],a[1]),(b[0],a[1]),(b[0],b[1]),(a[0],b[1])]; n=len(P); V+=[(*p,a[2]) for p in P]+[(*p,b[2]) for p in P]; F+=[tuple(o+i for i in range(n))[::-1],tuple(o+n+i for i in range(n))]+[(o+i,o+(i+1)%n,o+n+(i+1)%n,o+n+i) for i in range(n)]
    return mesh(name,V,F,material,parent,smooth=False,**k)
def slab(name,P,z0,z1,material,parent=None,bev=.004,**k):
    """a flat piece: outline P (counter clockwise), edges a little cut"""
    P=np.asarray(P,float); n=len(P); c=P.mean(0); Q=P-(P-c)/np.linalg.norm(P-c,axis=1)[:,None]*bev; L=[(Q,z0),(P,z0+bev),(P,z1-bev),(Q,z1)]; V=np.concatenate([np.c_[p,np.full(n,z)] for p,z in L]); F=[tuple(range(n))[::-1],tuple(3*n+i for i in range(n))]+[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(3) for i in range(n)]; return mesh(name,V,F,material,parent,smooth=False,**k)
def rrect(w,h,r,n=5,c=(0,0)): a=np.linspace(0,np.pi/2,n); return np.concatenate([np.c_[c[0]+sx*(w-r)+r*np.cos(a+k*np.pi/2),c[1]+sy*(h-r)+r*np.sin(a+k*np.pi/2)] for k,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1)))])
def chair(where,z=0.,key=0):
    """thin steel tubes, wooden seat and back. where=[(x,y,turn)]: all chairs share the same meshes"""
    st=flat('#7d8186',.32,.5,metal=1.,key='steel'); wd=wood('#8b5c36',axis='x',tone=.3,fine=.2,rough=.42,scale=1.6,coat=.25,key='seat'); T=[]
    for g in (1,-1): T+=[tube(None,bez([(g*.205,-.235,.0),(g*.205,.135,.47),(g*.203,.215,.66),(g*.196,.262,.855)],14),.0115,seg=8),tube(None,[(g*.180,.265,0),(g*.180,-.150,.432)],.0105,seg=8)]
    T+=[tube(None,[(-.205,-.165,.088),(.205,-.165,.088)],.009,seg=7),tube(None,[(-.18,.21,.056),(.18,.21,.056)],.009,seg=7),tube(None,bez([(-.196,.262,.850),(-.17,.268,.872),(0,.272,.876),(.17,.268,.872),(.196,.262,.850)],16),.0115,seg=8)]; V,F=join(T); o=[mesh('frame',V,F,st)]
    o.append(slab('seat',rrect(.196,.185,.055),.436,.452,wd)); u=np.linspace(-1,1,15); P=np.stack([.200*u,.240-.030*(u*u-1)*-1.,.668+.012*u*u],1); Q=np.stack([.192*u,.262-.030*(u*u-1)*-1.,.822-.010*u*u],1); th=.011; n=np.array([0,-.99,.14]); R=[P,Q,Q-n*th,P-n*th]; V=np.stack(R,1).reshape(-1,3); I=np.arange(14)[:,None]*4; K=np.arange(4)[None]; o.append(mesh('back',V,(np.stack([I+K,I+4+K,I+4+(K+1)%4,I+(K+1)%4],-1).reshape(-1,4),np.array([[0,3,2,1],[56,57,58,59]])),wd,smooth=False))
    for q in o:
        q.hide_render=True; q.location=(0,0,-50)
        for x,y,zz,a in where: c=bpy.data.objects.new(q.name,q.data); link(c,None,(x,y,zz),(0,0,a))
# ================= the room =================
def build(front=False,steps=True,door=0.):
    """walls, ceiling, floor, everything that stands at the walls. returns things that move"""
    wall=flat('#121316',.95,.15,key='wall'); black=flat('#0b0b0c',.9,.15,key='ceil'); N=Net('carpet'); n=N.noise(N.coord((60,)*3),1.,3.,.7); N.set(Base_Color=N.mixc(n,lin('#0c0d10'),lin('#25272d')),Roughness=1.,Specular_IOR_Level=.08); carpet=N.m; sl=wood('#4b3829',axis='z',tone=.42,fine=.25,rough=.52,scale=1.2,bump=.2,key='slat'); dark=wood('#2b221c',axis='x',tone=.3,rough=.6,key='rail'); x0,x1,dz=DOOR; o={}
    boxes('floor',[((-RX,-7,-.2),(RX,RY+3,0))],carpet); boxes('ceiling',[((-RX,-7,RZ),(RX,RY+.1,RZ+.2))],black)
    if steps: boxes('steps',[((-RX,3.98,0),(RX,7.4,STEP)),((-RX,5.16,STEP),(RX,7.4,2*STEP))],carpet); boxes('edge',[((-RX,3.97,STEP-.012),(RX,4.0,STEP+.003)),((-RX,5.15,2*STEP-.012),(RX,5.18,2*STEP+.003))],flat('#3b3d42',.5,.4))
    boxes('walls',[((g*RX,-7,0),(g*(RX+.2),RY+.2,RZ)) for g in (1,-1)]+[((-RX,RY,0),(x0,RY+.12,RZ)),((x1,RY,0),(RX,RY+.12,RZ)),((x0,RY,dz),(x1,RY+.12,RZ))],wall)
    B=[]; q=rng('slats')
    for y in np.arange(.12,RY-.03,.105): B+=[((g*(RX-.034),y,.13),(g*RX,y+.050,2.93)) for g in (1,-1)]
    for x in np.arange(-RX+.06,RX-.05,.105):
        if x+.05<x0-.09 or x>x1+.09: B.append(((x,RY-.034,.13),(x+.050,RY,2.93)))
        else: B.append(((x,RY-.034,dz+.42),(x+.050,RY,2.93)))
    boxes('slats',B,sl,bev=.005); boxes('rails',[((g*(RX-.05),0,0),(g*RX,RY,.13)) for g in (1,-1)]+[((-RX,RY-.05,0),(x0-.09,RY,.13)),((x1+.09,RY-.05,0),(RX,RY,.13))]+[((g*(RX-.05),0,2.93),(g*RX,RY,3.0)) for g in (1,-1)]+[((-RX,RY-.05,2.93),(RX,RY,3.0))],dark)
    fr=flat('#23262a',.5,.4,key='doorframe'); boxes('doorframe',[((x0-.07,RY-.045,0),(x0,RY+.13,dz+.07)),((x1,RY-.045,0),(x1+.07,RY+.13,dz+.07)),((x0-.07,RY-.045,dz),(x1+.07,RY+.13,dz+.07))],fr); h=o['door']=joint(None,(x0+.005,RY+.075,0),(0,0,door),'door'); boxes('leaf',[((0,-.022,.012),(x1-x0-.01,.022,dz-.008))],flat('#39443f',.45,.4,noise=.12,scale=2.,key='leaf'),h); boxes('leafpanel',[((.10,-.028,.25),(.79,-.02,.95)),((.10,-.028,1.08),(.79,-.02,1.90))],flat('#323c38',.45,.4,key='leaf2'),h); mesh('handle',*tube(None,bez([(.80,-.02,1.02),(.80,-.075,1.02),(.79,-.085,1.02),(.68,-.085,1.02)],14),.010,seg=8),flat('#b9bcc0',.25,.5,metal=1.),h)
    # the corridor behind the door
    boxes('corridor',[((-5.,RY+1.75,0),(1.,RY+1.8,2.7)),((-5.,RY+.13,2.6),(1.,RY+1.8,2.7))],flat('#b9b0a2',.9,.2,key='corr')); boxes('dado',[((-5.,RY+1.735,0),(1.,RY+1.76,1.05))],flat('#6f8178',.7,.3,key='dado')); boxes('corrfloor',[((-5.,RY+.12,-.01),(1.,RY+1.8,.004))],flat('#77736c',.35,.5,key='cf'))
    # the way out: a green light without words, a white door drawn on it
    boxes('exitbox',[((-2.10,RY-.085,2.19),(-1.70,RY-.03,2.355))],flat('#15181a',.5)); g=joint(None,(0,0,0),name='exit'); boxes('exit',[((-2.085,RY-.092,2.205),(-1.715,RY-.084,2.34))],glow('#12b866',.42,key='ex'),g); boxes('exitdoor',[((-1.89,RY-.096,2.218),(-1.83,RY-.091,2.327))],glow('#dfffee',.55,key='ex2'),g); o['green']=lamp('AREA',(-1.9,RY-.13,2.27),(-1.9,RY-1.2,1.9),.35,'#2fe08a',.34,sizey=.12)
    furniture(o); return o
def furniture(o):
    x,y=2.62,RY-.26; S=sdf; w=flat('#aeb4b8',.38,.45,key='disp'); boxes('dispenser',[((x-.155,y-.16,.02),(x+.155,y+.16,.98))],w,bev=.03); boxes('niche',[((x-.11,y-.166,.60),(x+.11,y-.158,.84))],flat('#1c1f22',.5)); boxes('taps',[((x-.07,y-.20,.79),(x-.03,y-.16,.83)),((x+.03,y-.20,.79),(x+.07,y-.16,.83))],flat('#8a2f2a',.4)); lathe('bottle',[(.001,1.0),(.05,1.0),(.055,1.03),(.125,1.07),(.138,1.10),(.138,1.18),(.130,1.195),(.138,1.21),(.138,1.32),(.12,1.36),(.02,1.375),(.001,1.375)],flat('#5f93b8',.12,.7,key='bottle'),loc=(x,y,0))
    boxes('hooks',[((.95,RY-.062,1.70),(2.15,RY-.034,1.80))],wood('#7a5638',axis='x',tone=.35,rough=.5,key='hook')); me=flat('#9a9da0',.3,.5,metal=1.,key='steel2'); [mesh('hook',*tube(None,bez([(1.07+i*.24,RY-.05,1.755),(1.07+i*.24,RY-.115,1.745),(1.07+i*.24,RY-.13,1.79)],8),.008,seg=7),me) for i in range(5)]
    for i,(x,c,l) in enumerate(((1.31,'#6e5236',.92),(1.79,'#2f3b4c',.78))): b=S.blend(S.ellipsoid((.19,.06,.10),(0,0,-.10)),S.round_cone((0,0,-.18),(0,.0,-l),.10,.13),S.round_cone((-.13,0,-.12),(-.20,0,-.66),.062,.052),S.round_cone((.13,0,-.12),(.20,0,-.66),.062,.052),k=.05); q=solid(f'coat{i}',b,wood('#8a6546',c,wear=.5,key=f'coat{i}'),.018,.09,loc=(x,RY-.125,1.75)); q.scale=(1,.62,1)
    mesh('umbrella',*tube(None,[(2.03,RY-.12,1.70),(2.03,RY-.12,1.62),(2.035,RY-.12,1.30),(2.04,RY-.12,.92),(2.04,RY-.12,.80)],[.006,.018,.034,.012,.004],seg=9),flat('#7c2b2b',.6,.3)); mesh('crook',*tube(None,bez([(2.03,RY-.12,1.68),(2.03,RY-.12,1.79),(2.055,RY-.12,1.825),(2.08,RY-.12,1.79)],14),.009,seg=7),wood('#6b4426',key='crook'))
    st=flat('#7d8186',.32,.5,metal=1.,key='steel'); wd=wood('#8b5c36',axis='x',tone=.3,fine=.2,rough=.42,scale=1.6,coat=.25,key='seat')      # folded chairs at the wall
    for i in range(5): j=joint(None,(-2.92+.012*(i%2),RY-.16-.055*i,.0),(-9-1.2*i,0,(-1.5,1,-.5,2,0)[i]),'folded'); V,F=join([tube(None,bez([(-.205,0,0),(-.205,0,.9),(-.17,0,.96),(.17,0,.96),(.205,0,.9),(.205,0,0)],24),.0115,seg=7),tube(None,[(-.18,.03,.03),(-.18,.03,.62),(.18,.03,.62),(.18,.03,.03)],.0105,seg=7)]); mesh('fold',V,F,st,j); slab('foldseat',rrect(.19,.19,.05,c=(0,.56)),-.02,-.004,wd,j,rot=(90,0,0)); slab('foldback',rrect(.19,.075,.03,c=(0,.84)),-.012,.0,wd,j,rot=(90,0,0))
    x,y,z=BEAM; b=joint(None,(x,y+.20,z),name='projector'); bx=flat('#1d1f23',.42,.45,key='proj'); solid('case',S.rounded_box((.20,.17,.068),.018),bx,.012,parent=b); mesh('lensring',*tube(None,[(0,-.165,0),(0,-.205,0)],.050,seg=24),flat('#33363b',.3,.5,metal=.6),b); mesh('mount',*tube(None,[(0,0,.06),(0,0,.40)],.022,seg=10),bx,b); mesh('plate',*tube(None,[(0,0,RZ-z-.012),(0,0,RZ-z+.0)],.09,seg=20),bx,b); mesh('led',*tube(None,[(.13,-.171,.03),(.13,-.176,.03)],.005,seg=8),glow('#59b7ff',2.),b)
    o['proj']=b
def screenwall():
    """the wall that carries the screen: a hole where the picture is, a black border, two loudspeakers"""
    x,z0,z1=SX/2,SZ-SY/2,SZ+SY/2; wall=flat('#121316',.95,.15,key='wall'); boxes('front',[((-RX,-.2,0),(-x,0,RZ)),((x,-.2,0),(RX,0,RZ)),((-x,-.2,0),(x,0,z0)),((-x,-.2,z1),(x,0,RZ))],wall); b=.055; boxes('border',[((-x-b,-.02,z0-b),(-x,.022,z1)),((x,-.02,z0-b),(x+b,.022,z1)),((-x,-.02,z0-b),(x,.022,z0))],flat('#060607',.9,.1,key='bord'))
    sl=wood('#4b3829',axis='z',tone=.42,fine=.25,rough=.52,scale=1.2,bump=.2,key='slat'); boxes('fslats',[((g*X,0,.13),(g*(X+.05),.034,2.93)) for g in (1,-1) for X in np.arange(x+.17,RX-.05,.105)],sl,bev=.005); boxes('frail',[((-RX,0,0),(RX,.05,.13))],wood('#2b221c',axis='x',tone=.3,rough=.6,key='rail'))
    bx=wood('#5a4231',axis='z',tone=.35,rough=.45,coat=.2,key='speaker'); cone=flat('#101113',.7,.3,key='cone'); ring=flat('#5c6066',.3,.5,metal=.8,key='ring')
    for g in (1,-1):
        X=g*2.80; boxes('speaker',[((X-.15,.10,.42),(X+.15,.40,1.36))],bx,bev=.012); boxes('stand',[((X-.03,.22,.03),(X+.03,.28,.42)),((X-.14,.12,.0),(X+.14,.38,.03))],flat('#1a1b1d',.5))
        for z,r in ((.70,.115),(.98,.115),(1.22,.045)): lathe('cone',[(.001,.012),(r*.30,.010),(r*.34,.002),(r*.9,.026),(r,.034)],cone,loc=(X,.402,z),rot=(-90,0,0)); a=np.linspace(0,2*np.pi,33)[:-1]; mesh('ring',*tube(None,np.stack([X+r*1.04*np.cos(a),0*a+.405,z+r*1.04*np.sin(a)],1),.006,seg=6,closed=True),ring)
# ================= the light of the screen =================
class Screen:
    """2 x 3 soft lamps in the place of the screen; back: how far behind it they stand (then the light reaches the rows behind better)"""
    def __init__(s,power=1.,back=0.,contrast=1.6,tint=(1,1,1),up=0.):
        s.power,s.contrast,s.tint=power,contrast,np.array(tint,float); k=(3.5+back)/3.5; s.k=k; s.o=[]
        for r in (0,1):
            for c in (0,1,2): x,z=(1-c)*SX/3*k,SZ+(.5-r)*SY/2*k+up; q=lamp('AREA',(x,.03-back,z),(x*.6,4.5,1.2),1.,'#ffffff',SX/3*k,sizey=SY/2*k); q.visible_camera=False; s.o.append(q)
    def set(s,L):
        """L: 2 x 3 x rgb from clip.light"""
        L=np.asarray(L,float); lum=L@np.array([.2126,.7152,.0722]); m=lum.mean(); s.mean=L.mean((0,1)); E=L*((lum/m)**(s.contrast-1))[...,None]*s.tint; E*=lum.sum()/max(1e-6,(E@np.array([.2126,.7152,.0722])).sum())
        for q,e in zip(s.o,E.reshape(-1,3)): m=float(e.max())+1e-6; q.data.color=[float(v)/m for v in e]; q.data.energy=m*s.power*math.pi*SX*SY/6*s.k*s.k
def unfilm(im,grade):
    """8 bit picture -> linear light that comes out of develop.tone (without bloom) as the same picture again"""
    g={**D.GRADE,**grade}; k=repr((g['look'],g['exposure'],g['sat'],g['tint'],g['warm'],g['gamma'],g['lift'])); global _U
    if k not in _U:
        n=25; a=np.linspace(0,1,n)**1.; T=np.stack(np.meshgrid(a,a,a,indexing='ij'),-1).reshape(1,-1,3).astype(np.float32); T=np.clip(T,.004,.945); x=clip.linear(T*255)*2.**-g['exposure']; h={**g,'bloom':0.,'vignette':0.}
        for i in range(60): y=D.tone(x,**h)[...,::-1].astype(np.float32)/255.; x=np.clip(x*np.clip((T+.004)/(y+.004),.55,1.8)**1.15,1e-5,60.)
        _U[k]=cv2.GaussianBlur(x.reshape(n,n*n,3),(1,1),0).reshape(n,n,n,3)
    from scipy.ndimage import map_coordinates as mc; L=np.log(_U[k]+1e-5); q=im.reshape(-1,3).T.astype(np.float32)/255.*(L.shape[0]-1); return np.exp(np.stack([mc(L[...,c],q,order=1,mode='nearest') for c in range(3)],-1)).reshape(im.shape).astype(np.float32)
_U={}
_DUST=None
def beam(cam,W,H,z,im,k=1.,q=8,steps=44):
    """the light on its way from the projector to the screen, seen in the dust. cam: camera, z: depth picture, im: the picture on the screen (it colours the rays)"""
    global _DUST
    if _DUST is None: r=rng('dust').normal(size=(32,32,32)).astype(np.float32); from scipy.ndimage import gaussian_filter as gf; r=gf(r,1.3,mode='wrap')+.6*gf(r,.6,mode='wrap')*.35; _DUST=np.clip(1+r/r.std()*.30,.2,2.)
    from scipy.ndimage import map_coordinates as mc; w,h=W//q,H//q; x=((np.arange(w)+.5)/w*2-1)*cam['tx']+cam.get('sx',0); y=(1-(np.arange(h)+.5)/h*2)*cam['ty']+cam.get('sy',0); X,Y=np.meshgrid(x,y); R=np.array(cam['fwd'])+X[...,None]*np.array(cam['right'])+Y[...,None]*np.array(cam['up']); far=np.minimum(cv2.resize(z,(w,h),interpolation=cv2.INTER_AREA) if z is not None else 30.,14.); e=np.array(cam['eye']); P0=np.array(BEAM); n=np.linalg.norm(R,axis=-1)
    j=rng('beam').random((h,w)); small=cv2.GaussianBlur(cv2.resize(clip.linear(im),(96,54),interpolation=cv2.INTER_AREA),(0,0),1.6); out=np.zeros((h,w,3),np.float32); ds=far/steps
    for i in range(steps):
        d=(i+j)*ds; p=e+R*d[...,None]; v=p-P0; f=-v[...,1]; ok=(f>.04)&(p[...,1]>0.); f=np.maximum(f,.04); u=(SX/2-(P0[0]+v[...,0]*P0[1]/f))/SX; t=(SZ+SY/2-(P0[2]+v[...,2]*P0[1]/f))/SY; m=ok*np.clip(np.minimum(u,1-u)*14+.5,0,1)*np.clip(np.minimum(t,1-t)*10+.5,0,1)
        r2=(v**2).sum(-1); c=-(v*R).sum(-1)/(np.sqrt(r2)*n); g=.55; ph=(1-g*g)/(1+g*g-2*g*c)**1.5*.45+.25; col=np.stack([mc(small[...,a],[t*53,u*95],order=1,mode='nearest') for a in range(3)],-1); du=mc(_DUST,[p[...,0]*5+8,p[...,1]*4,p[...,2]*5],order=1,mode='wrap'); out+=(col*(m*ph*du/(r2+.10)*ds*n)[...,None]).astype(np.float32)
    return cv2.resize(cv2.GaussianBlur(out,(0,0),.9),(W,H),interpolation=cv2.INTER_CUBIC).clip(0)*k*.055
# ================= a shot =================
REST=dict(sway=0.,look=(0.,0.),tilt=0.,nod=0.,lean=(0.,0.),cup=0.,turn=0.)
class Room:
    name='R'; world='sea'; half=12; who=ALL; blur=None; grade=dict(exposure=1.,bloom=.10,sat=1.,vignette=.25); clear=False; front=False; steps=True; empty=[]; door=0.; light=dict(power=1.,back=2.,contrast=1.7); rim=1.; dust=1.; haze=(.0,8.); bounces=3; ref=None
    cam=dict(eye=(0,-3.,1.75),to=(0,9.6,1.35),fov=29.2)
    def __init__(s,scale=1.,half=None,threads=0):
        s.k=scale; s.half=half or s.half; scene(half=s.half,bounces=s.bounces,threads=threads,scale=scale,clear=s.clear); r=bpy.context.scene.render; s.W,s.H=r.resolution_x,r.resolution_y; world('#1a2436',.012); s.c=Cam(); s.c.look(**s.cam,**({} if s.blur is None else s.blur)); s.o=build(s.front,s.steps,s.door)
        if s.front: screenwall()
        s.S=Screen(**s.light); s.t0,s.t1=next((a[1],a[2]) for a in TL.SHOTS if a[0]==s.name); s.S.set(s.lit(s.ref if s.ref is not None else (s.t0+s.t1)/2)); s.gain0=s.S.mean.copy()
        if s.rim: s.rimlamp()
        s.P={}
        for n in s.who: x,y=s.seat(n); s.P[n]=s.person(n,x,y)
        chair([(*s.seat(n),s.floor(s.seat(n)[1]),s.chairturn(n)) for n in s.who if s.sits(n)]+[(x,y,s.floor(y),a) for x,y,a in s.empty]); s.last=None; s.stage(); s.dir=f'{BUILD}/room/{s.name}_{s.W}_{s.half}_{sign()}'; os.makedirs(s.dir,exist_ok=True); s._mem={}
    def seat(s,n): return SEATS[n]
    def sits(s,n): return True
    def chairturn(s,n): return float(rng('chair',n).uniform(-4,4))
    def floor(s,y): return row(y)*STEP if s.steps else 0.
    def person(s,n,x,y): return Person(n,None,(x,y,s.floor(y)))
    def stage(s): ...
    def rimlamp(s): q=s.r=lamp('AREA',(BEAM[0],BEAM[1]-.35,BEAM[2]+.12),(0,3.6,1.1),7.*s.rim,'#dfe8ff',.9,sizey=.25); q.visible_camera=False      # the glow around the projector: a thin line of light on hair and shoulders
    def lit(s,t): return clip.light(s.world,t)
    # --- acting
    def tick(s,t): return math.floor(round(t*FPS)/2+1e-6)*2/FPS      # 12 poses a second
    def pose(s,t): return {n:{} for n in s.who}
    def act(s,pose):
        for n,a in pose.items():
            a={**REST,**dict(a)}
            if n in s.P: tr=a.pop('turn'); p=s.P[n]; p.act(0.,**a); p.f.root.rotation_euler.z=math.radians(tr)
        s.props(pose); bpy.context.view_layer.update()
    def props(s,pose): ...
    def small(s,pose):
        """rounded, hashable"""
        f=lambda k,v:tuple(rough(x,.2) for x in v) if isinstance(v,(tuple,list)) else rough(v,.02 if k in('sway','cup','nod') else .2) if isinstance(v,(int,float)) else v
        return tuple((n,tuple(sorted((k,f(k,v)) for k,v in a.items()))) for n,a in sorted(pose.items()))
    def plan(s,t):
        """what is rendered for time t: a full picture (pose) and small pieces laid over it: [(box in pixels, pose)]"""
        return s.small(s.pose(s.tick(t))),()
    def gain(s,t):
        """the light lives with the film on the screen"""
        g=s.lit(t).mean((0,1))/s.gain0; m=float(g.mean()); return tuple(rough(1+.8*(float(v)-1),.004) for v in np.clip(g,m*.93,m*1.07).clip(.8,1.25))
    def key(s,t): return s.plan(t),s.gain(t)
    # --- pictures
    def take(s,key,box=None):
        """renders one pose, or reads it if it is there already"""
        p=f"{s.dir}/{hashlib.md5(repr((key,box)).encode()).hexdigest()[:16]}.npz"
        if p in s._mem: return s._mem[p]
        try: z=np.load(p); r=dict(rgb=z['rgb'].astype(np.float32),a=z['a'].astype(np.float32)/255,z=z['z'].astype(np.float32))
        except (OSError,ValueError,KeyError,EOFError,zipfile.BadZipFile):
            s.act({n:dict(a) for n,a in key}); b=None
            if box: x0,x1,y0,y1=box; e=1e-3; b=((x0+e)/s.W,(x1+e)/s.W,1-(y1-e)/s.H,1-(y0-e)/s.H)
            r=photo(seed=5,box=b); r=dict(rgb=r['rgb'],a=np.clip(r['a'],0,1),z=cv2.resize(np.minimum(r['z'],60.),None,fx=.25,fy=.25,interpolation=cv2.INTER_NEAREST)); q=f'{p}.{os.getpid()}.npz'; np.savez(q,rgb=r['rgb'].astype(np.float16),a=(r['a']*255+.5).astype(np.uint8),z=r['z'].astype(np.float16)); os.replace(q,p)
        s._mem[p]=r
        while len(s._mem)>6: s._mem.pop(next(iter(s._mem)))
        return r
    def plate(s,t):
        k,L=s.plan(t); p=s.take(k); r=dict(p)
        for box,kk in L:
            q=s.take(kk,box); x0,x1,y0,y1=box; m=np.ones((y1-y0,x1-x0),np.float32); f=max(2,int(14*s.k)); w=np.linspace(0,1,f+2)[1:-1].astype(np.float32); m[:,:f]*=w; m[:,-f:]*=w[::-1]; m[:f]*=w[:,None]; m[-f:]*=w[::-1,None]
            if y1>=s.H: m[-f:]/=np.maximum(w[::-1,None],1e-3)
            for n in ('rgb','a'): v=r[n].copy(); M=m[...,None] if n=='rgb' else m; v[y0:y1,x0:x1]=v[y0:y1,x0:x1]*(1-M)+q[n]*M; r[n]=v
        return r
    def camera(s): return s.c.air(s.W,s.H)
    def look(s,t):
        r=s.plate(t); x=r['rgb']*np.array(s.gain(t),np.float32); Z=r['z']
        if s.haze[0]: h=(1-np.exp(-np.maximum(cv2.resize(Z,(s.W,s.H),interpolation=cv2.INTER_LINEAR)-s.haze[2] if len(s.haze)>2 else Z,0)/s.haze[1]))[...,None]; x=x*(1-h*.35)+h*s.haze[0]*s.S.mean.astype(np.float32)
        if s.dust: x=x+beam(s.camera(),s.W,s.H,Z,clip.picture(s.world,t),s.dust)
        return s.after(x,t,r).astype(np.float32)
    def after(s,x,t,r): return x
    def frame(s,t): return D.tone(s.look(t),**s.grade)
def sign():
    """changes when the figures or the set change (then old pictures are not used)"""
    h=hashlib.md5()
    for f in ('people.py','figure.py','kit.py','room.py'): h.update(open(f'{HERE}/{f}','rb').read())
    return h.hexdigest()[:8]
class R3(Room): name='R3'; world='ridge'
class R6(Room): name='R6'; world='clouds'
class R1(Room): name='R1'; world='sea'
class R4(Room): name='R4'; world='ridge'
class R5(Room): name='R5'; world='ridge'
def test(n,out,scale=.4,ts=(None,),half=None):
    t0=time.time(); X=globals()[n](scale,half); print(n,'built',round(time.time()-t0,1),flush=True); P=[]
    for t in ts: t=(X.t0+X.t1)/2 if t is None else t; t0=time.time(); P.append(X.frame(t)); print(t,round(time.time()-t0,1),'s',flush=True)
    cv2.imwrite(out,np.vstack(P),[1,93]); return X
if __name__=='__main__': a=sys.argv; test(a[1],a[2],float(a[3]) if len(a)>3 else .4,[float(q) for q in a[4:]] or (None,))
