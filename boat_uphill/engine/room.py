"""room.py - the small dark screening room and its five shots. Light comes from the screen only: six soft lamps with the colours of the boat film that is running there (clip.py).
    python room.py R1|R3|R4|R5|R6 OUT.jpg [scale] [t t t]      test pictures, t = film time in seconds
A shot: look(t) linear picture, already exposed (develop.tone with its normal settings finishes it), frame(t) finished picture, key(t): equal keys = equal picture. The people move 12 times a second; finished pictures of them are kept in build/room."""
from kit import *; import kit, develop as D, clip, timeline as TL, hashlib, zipfile
os.environ.setdefault('OMP_WAIT_POLICY','passive')      # the threads of the noise filter sleep instead of spinning while they wait: same picture, on a busy machine 10 s less for every photo
import people as PP
if os.environ.get('PEOPLE'): import importlib; NEW=importlib.import_module(os.environ['PEOPLE'])      # figures that are still being carved (tests)
else: NEW=PP
def Person(kind,*a,**k): return (NEW if kind in getattr(NEW,'READY',NEW.KINDS) else PP).Person(kind,*a,**k)
SX,SY,SZ=4.4,2.475,1.85; RX,RY,RZ=3.4,9.6,3.1; DOOR=(-2.35,-1.45,2.06); BEAM=(0.,8.72,2.56)      # screen: width, height, middle; room; door x0 x1 height; lens of the projector
SEATS=dict(mop=(-1.12,3.30),granny=(-.555,3.44),client=(.02,3.34),friend=(.68,3.58),director=(1.27,3.30),perm=(-1.10,4.60),beanie=(-.24,4.50),elder=(.40,4.45),student=(1.36,4.55),rider=(-.57,5.78),guard=(.10,5.90),office=(.78,5.75))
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
def chair():
    """thin steel tubes, wooden seat and back: three meshes that all chairs share"""
    st=flat('#7d8186',.32,.5,metal=1.,key='steel'); wd=wood('#8b5c36',axis='x',tone=.3,fine=.2,rough=.42,scale=1.6,coat=.25,key='seat'); T=[]
    for g in (1,-1): T+=[tube(None,bez([(g*.205,-.235,.0),(g*.205,.135,.47),(g*.203,.215,.66),(g*.196,.262,.855)],14),.0115,seg=8),tube(None,[(g*.180,.265,0),(g*.180,-.150,.432)],.0105,seg=8)]
    T+=[tube(None,[(-.205,-.165,.088),(.205,-.165,.088)],.009,seg=7),tube(None,[(-.18,.21,.056),(.18,.21,.056)],.009,seg=7),tube(None,bez([(-.196,.262,.850),(-.17,.268,.872),(0,.272,.876),(.17,.268,.872),(.196,.262,.850)],16),.0115,seg=8)]; V,F=join(T); o=[mesh('frame',V,F,st)]
    o.append(slab('seat',rrect(.196,.185,.055),.436,.452,wd)); u=np.linspace(-1,1,15); P=np.stack([.200*u,.240-.030*(u*u-1)*-1.,.668+.012*u*u],1); Q=np.stack([.192*u,.262-.030*(u*u-1)*-1.,.822-.010*u*u],1); th=.011; n=np.array([0,-.99,.14]); R=[P,Q,Q-n*th,P-n*th]; V=np.stack(R,1).reshape(-1,3); I=np.arange(14)[:,None]*4; K=np.arange(4)[None]; o.append(mesh('back',V,(np.stack([I+K,I+4+K,I+4+(K+1)%4,I+(K+1)%4],-1).reshape(-1,4),np.array([[0,3,2,1],[56,57,58,59]])),wd,smooth=False))
    for q in o: q.hide_render=True; q.location=(0,0,-50)
    return o
def slatwood():
    """cheap for the renderer: one noise along the grain, a tone of its own for every slat"""
    if 'slat' in kit._M: return kit._M['slat']
    N=Net('slat'); n=N.noise(N.coord((9.,9.,.7)),1.,2.,.6); t=N.math('MULTIPLY_ADD',n,1.0,.45); N.set(Base_Color=N.mixc(1.,lin('#6a4f3a'),N.node('CombineColor',{0:t,1:t,2:t}),'MULTIPLY'),Roughness=.5,Specular_IOR_Level=.3); kit._M['slat']=N.m; return N.m
# ================= the room =================
def build(steps=True,door=0.,y0=-7.):
    """walls, ceiling, floor, everything that stands at the walls. returns things that move"""
    wall=flat('#121316',.95,.15,key='wall'); black=flat('#050506',1.,.0,key='ceil'); N=Net('carpet'); n=N.noise(N.coord((60,)*3),1.,3.,.7); N.set(Base_Color=N.mixc(n,lin('#0c0d10'),lin('#25272d')),Roughness=1.,Specular_IOR_Level=.08); carpet=N.m; sl=slatwood(); dark=wood('#2b221c',axis='x',tone=.3,rough=.6,key='rail'); x0,x1,dz=DOOR; o={}
    boxes('floor',[((-RX,y0,-.2),(RX,RY+3,0))],carpet); boxes('ceiling',[((-RX,y0,RZ),(RX,RY+.1,RZ+.2))],black)
    if steps: boxes('steps',[((-RX,3.98,0),(RX,7.4,STEP)),((-RX,5.16,STEP),(RX,7.4,2*STEP))],carpet); boxes('edge',[((-RX,3.97,STEP-.012),(RX,4.0,STEP+.003)),((-RX,5.15,2*STEP-.012),(RX,5.18,2*STEP+.003))],flat('#3b3d42',.5,.4))
    boxes('walls',[((g*RX,y0,0),(g*(RX+.2),RY+.2,RZ)) for g in (1,-1)]+[((-RX,RY,0),(x0,RY+.12,RZ)),((x1,RY,0),(RX,RY+.12,RZ)),((x0,RY,dz),(x1,RY+.12,RZ))],wall)
    B=[]; q=rng('slats')
    for y in np.arange(.12,RY-.03,.105): B+=[((g*(RX-.034),y,.13),(g*RX,y+.050,2.93)) for g in (1,-1)]
    for x in np.arange(-RX+.06,RX-.05,.105):
        if x+.05<x0-.09 or x>x1+.09: B.append(((x,RY-.034,.13),(x+.050,RY,2.93)))
        else: B.append(((x,RY-.034,dz+.42),(x+.050,RY,2.93)))
    boxes('slats',B,sl,bev=.005); boxes('rails',[((g*(RX-.05),0,0),(g*RX,RY,.13)) for g in (1,-1)]+[((-RX,RY-.05,0),(x0-.09,RY,.13)),((x1+.09,RY-.05,0),(RX,RY,.13))]+[((g*(RX-.05),0,2.93),(g*RX,RY,3.0)) for g in (1,-1)]+[((-RX,RY-.05,2.93),(RX,RY,3.0))],dark)
    fr=flat('#23262a',.5,.4,key='doorframe'); boxes('doorframe',[((x0-.07,RY-.045,0),(x0,RY+.13,dz+.07)),((x1,RY-.045,0),(x1+.07,RY+.13,dz+.07)),((x0-.07,RY-.045,dz),(x1+.07,RY+.13,dz+.07))],fr); boxes('gap',[((x0+.02,RY+.10,.0),(x1-.012,RY+.105,.012)),((x1-.0055,RY+.10,.0),(x1+.004,RY+.105,dz-.02))],glow('#ffd9a4',2.2,key='gap')); h=o['door']=joint(None,(x0+.005,RY+.075,0),(0,0,door),'door'); boxes('leaf',[((0,-.022,.012),(x1-x0-.01,.022,dz-.008))],flat('#39443f',.45,.4,noise=.12,scale=2.,key='leaf'),h); boxes('leafpanel',[((.10,-.028,.25),(.79,-.02,.95)),((.10,-.028,1.08),(.79,-.02,1.90))],flat('#323c38',.45,.4,key='leaf2'),h); mesh('handle',*tube(None,bez([(.80,-.02,1.02),(.80,-.075,1.02),(.79,-.085,1.02),(.68,-.085,1.02)],14),.010,seg=8),flat('#b9bcc0',.25,.5,metal=1.),h)
    # the corridor behind the door
    boxes('corridor',[((-5.,RY+1.75,0),(1.,RY+1.8,2.7)),((-5.,RY+.13,2.6),(1.,RY+1.8,2.7))],flat('#b9b0a2',.9,.2,key='corr')); boxes('dado',[((-5.,RY+1.735,0),(1.,RY+1.76,1.05))],flat('#6f8178',.7,.3,key='dado')); boxes('corrfloor',[((-5.,RY+.12,-.01),(1.,RY+1.8,.004))],flat('#77736c',.35,.5,key='cf'))
    # the way out: a green light without words, a white door drawn on it
    boxes('exitbox',[((-2.06,RY-.085,2.20),(-1.74,RY-.03,2.335))],flat('#15181a',.5)); g=joint(None,(0,0,0),name='exit'); boxes('exit',[((-2.048,RY-.092,2.212),(-1.752,RY-.084,2.323))],glow('#17a565',.20,key='ex'),g); boxes('exitdoor',[((-1.925,RY-.096,2.222),(-1.878,RY-.091,2.313))],glow('#d8ffe9',.30,key='ex2'),g); o['green']=lamp('AREA',(-1.9,RY-.13,2.27),(-1.9,RY-1.2,1.9),.22,'#2fe08a',.30,sizey=.11)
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
def sconces(P,power=.42):
    """small brass lamps at the walls, dimmed down: a warm fan of light above and below. P: (x,y,turn), turn 0 = at the back wall"""
    br=flat('#a07a45',.35,.5,metal=.9,key='brass'); a=np.linspace(0,2*np.pi,25)[:-1]; c=np.stack([np.cos(a),np.sin(a)],1); V=np.concatenate([np.c_[c*.040,0*a+z] for z in (-.085,.085)]+[np.c_[c*.037,0*a+z] for z in (-.085,.085)]); i=np.arange(24); k=(i+1)%24; F=np.concatenate([np.stack([i,k,24+k,24+i],1),np.stack([48+k,48+i,72+i,72+k],1),np.stack([i,48+i,48+k,k],1),np.stack([24+k,72+k,72+i,24+i],1)])
    for x,y,t in P: j=joint(None,(x,y,1.98),(0,0,t),'sconce'); mesh('shade',V+np.array([0,-.085,0]),F,br,j).visible_glossy=False; mesh('arm',*tube(None,[(0,-.05,0),(0,.0,0)],.010,seg=8),br,j); q=lamp('POINT',(0,-.085,0),(0,0,-1),power,'#ffbe7c',.022,parent=j); q.visible_glossy=False
def screenwall():
    """the wall that carries the screen: a hole where the picture is, a black border, two loudspeakers"""
    x,z0,z1=SX/2,SZ-SY/2,SZ+SY/2; wall=flat('#121316',.95,.15,key='wall'); boxes('front',[((-RX,-.2,0),(-x,0,RZ)),((x,-.2,0),(RX,0,RZ)),((-x,-.2,0),(x,0,z0)),((-x,-.2,z1),(x,0,RZ))],wall); b=.055; boxes('border',[((-x-b,-.02,z0-b),(-x,.022,z1)),((x,-.02,z0-b),(x+b,.022,z1)),((-x,-.02,z0-b),(x,.022,z0))],flat('#060607',.9,.1,key='bord'))
    sl=slatwood(); boxes('fslats',[((g*X,0,.13),(g*(X+.05),.034,2.93)) for g in (1,-1) for X in np.arange(x+.17,RX-.05,.105)],sl,bev=.005); boxes('frail',[((-RX,0,0),(RX,.05,.13))],wood('#2b221c',axis='x',tone=.3,rough=.6,key='rail'))
    bx=wood('#5a4231',axis='z',tone=.35,rough=.45,coat=.2,key='speaker'); cone=flat('#101113',.7,.3,key='cone'); ring=flat('#5c6066',.3,.5,metal=.8,key='ring')
    for g in (1,-1):
        X=g*2.80; boxes('speaker',[((X-.15,.10,.42),(X+.15,.40,1.36))],bx,bev=.012); boxes('stand',[((X-.03,.22,.03),(X+.03,.28,.42)),((X-.14,.12,.0),(X+.14,.38,.03))],flat('#1a1b1d',.5))
        for z,r in ((.70,.115),(.98,.115),(1.22,.045)): lathe('cone',[(.001,.012),(r*.30,.010),(r*.34,.002),(r*.9,.026),(r,.034)],cone,loc=(X,.402,z),rot=(-90,0,0)); a=np.linspace(0,2*np.pi,33)[:-1]; mesh('ring',*tube(None,np.stack([X+r*1.04*np.cos(a),0*a+.405,z+r*1.04*np.sin(a)],1),.006,seg=6,closed=True),ring)
# ================= the light of the screen =================
class Screen:
    """2 x 3 soft lamps in the place of the screen, and the picture itself, seen only by what mirrors (eyes, glasses, visor). back: how far behind the wall both stand (then the light reaches the rows behind better)"""
    def __init__(s,power=1.,back=0.,contrast=1.6,sat=1.6,tint=(1,1,1),up=0.,side=0.):
        s.power,s.contrast,s.sat,s.tint,s.side=power,contrast,sat,np.array(tint,float),side; k=(3.5+back)/3.5; s.k=k; s.o=[]
        for r in (0,1):
            for c in (0,1,2): x,z=(1-c)*SX/3*k,SZ+(.5-r)*SY/2*k+up; q=lamp('AREA',(x,.03-back,z),(x*.6,4.5,1.2),1.,'#ffffff',SX/3*k,sizey=SY/2*k); q.visible_camera=q.visible_glossy=False; s.o.append(q)
        w,h=SX/2*k,SY/2*k; z=SZ+up; y=.02-back; s.im=bpy.data.images.new('screen',960,540,float_buffer=True,alpha=False); s.im.colorspace_settings.name='Linear Rec.709'; N=Net('mirror'); s.e=N.node('Emission',{0:N.node('TexImage',image=s.im,extension='CLIP'),1:1.}).node; N.t.links.new(s.e.outputs[0],N.out.inputs[0]); N.m.cycles.emission_sampling='NONE'
        q=s.plane=mesh('mirror',[(w,y,z-h),(-w,y,z-h),(-w,y,z+h),(w,y,z+h)],[(0,1,2,3)],N.m,smooth=False,uv=[(0,0),(1,0),(1,1),(0,1)]); q.visible_camera=q.visible_diffuse=q.visible_shadow=q.visible_transmission=False
    def show(s,x,k=1.):
        """x: linear picture (540,960,3) for the mirrors"""
        a=np.ones((540,960,4),np.float32); a[...,:3]=x[::-1]; s.im.pixels.foreach_set(a.ravel()); s.im.update(); s.e.inputs[1].default_value=k*s.power
    def set(s,L):
        """L: 2 x 3 x rgb from clip.light"""
        w=np.array([.2126,.7152,.0722]); s.L=L=np.asarray(L,float); lum=L@w; m=lum.mean(); s.mean=L.mean((0,1)); E=L*((lum/m)**(s.contrast-1))[...,None]; l=(E@w)[...,None]; E=np.maximum(l+(E-l)*s.sat,l*.05)*s.tint; E=E*np.array([1+s.side,1.,1-s.side])[None,:,None]; E*=lum.sum()/max(1e-6,(E@w).sum())      # side: more light from one side (+ = from +X)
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
_DUST=_GOBO=None
def beam(cam,W,H,z,im,k=1.,aim=0.,q=8,steps=44):
    """the light on its way from the projector to the screen, seen in the dust. cam: camera, z: depth picture, im: the picture on the screen (it colours the rays). aim: the beam is bent up or down (metres at the screen)"""
    global _DUST,_GOBO
    if _GOBO is None: r=rng('gobo').normal(size=(2,54,96)); g=[cv2.GaussianBlur(r[i],(0,0),q) for i,q in ((0,.8),(1,2.6))]; _GOBO=np.clip(1+.30*g[0]/g[0].std()+.34*g[1]/g[1].std(),.15,2.6).astype(np.float32)      # rays
    if _DUST is None: r=rng('dust').normal(size=(32,32,32)).astype(np.float32); from scipy.ndimage import gaussian_filter as gf; r=gf(r,1.3,mode='wrap')+.6*gf(r,.6,mode='wrap')*.35; _DUST=np.clip(1+r/r.std()*.30,.2,2.)
    from scipy.ndimage import map_coordinates as mc; w,h=W//q,H//q; x=((np.arange(w)+.5)/w*2-1)*cam['tx']+cam.get('sx',0); y=(1-(np.arange(h)+.5)/h*2)*cam['ty']+cam.get('sy',0); X,Y=np.meshgrid(x,y); R=np.array(cam['fwd'])+X[...,None]*np.array(cam['right'])+Y[...,None]*np.array(cam['up']); far=np.minimum(cv2.resize(z,(w,h),interpolation=cv2.INTER_AREA) if z is not None else 30.,14.); e=np.array(cam['eye']); P0=np.array(BEAM); n=np.linalg.norm(R,axis=-1)
    j=rng('beam').random((h,w)); small=cv2.GaussianBlur(cv2.resize(clip.linear(im),(96,54),interpolation=cv2.INTER_AREA),(0,0),1.6); out=np.zeros((h,w,3),np.float32); ds=far/steps
    for i in range(steps):
        d=(i+j)*ds; p=e+R*d[...,None]; v=p-P0; f=-v[...,1]; ok=(f>.04)&(p[...,1]>0.); f=np.maximum(f,.04); u=(SX/2-(P0[0]+v[...,0]*P0[1]/f))/SX; t=(SZ+aim+SY/2-(P0[2]+v[...,2]*P0[1]/f))/SY; m=ok*np.clip(np.minimum(u,1-u)*14+.5,0,1)*np.clip(np.minimum(t,1-t)*10+.5,0,1)
        r2=(v**2).sum(-1); c=-(v*R).sum(-1)/(np.sqrt(r2)*n); g=.55; ph=(1-g*g)/(1+g*g-2*g*c)**1.5*.45+.25; col=np.stack([mc(small[...,a],[t*53,u*95],order=1,mode='nearest') for a in range(3)],-1)*mc(_GOBO,[t*53,u*95],order=1,mode='nearest')[...,None]; du=mc(_DUST,[p[...,0]*5+8,p[...,1]*4,p[...,2]*5],order=1,mode='wrap'); out+=(col*(m*ph*du/(r2+.10)*ds*n)[...,None]).astype(np.float32)
    return cv2.resize(cv2.GaussianBlur(out,(0,0),.9),(W,H),interpolation=cv2.INTER_CUBIC).clip(0)*k*.055
def flare(cam,W,H,z,col,k=1.,b=0.):
    """the lens of the projector looks at us: a hot disc (b: radius of its blur in pixels), a halo, a thin line"""
    p=np.array(BEAM)-np.array(cam['eye']); d=p@np.array(cam['fwd'])
    if d<.1: return 0.
    X=((p@np.array(cam['right'])/d-cam.get('sx',0))/cam['tx']*.5+.5)*W; Y=(.5-(p@np.array(cam['up'])/d-cam.get('sy',0))/cam['ty']*.5)*H; r=.045/d/cam['tx']*.5*W; R=r+b; yy,xx=np.mgrid[0:H,0:W].astype(np.float32); dx,dy=xx+.5-X,yy+.5-Y; q=np.sqrt(dx*dx+dy*dy); free=cv2.GaussianBlur((z>d-1.2).astype(np.float32),(0,0),.6+b*.35); disc=np.clip((R-q)/max(1.,.12*R)+.5,0,1); j,i=int(np.clip(Y,0,H-1)),int(np.clip(X,0,W-1)); m=int(R)+2; f=float(free[max(0,j-m):j+m,max(0,i-m):i+m].mean()); u=W/1920
    halo=.10/(1+(q/(R+9*u))**2)+.012/(1+(q/(95*u+R))**2)**1.5; line=.22*np.exp(-(dy/(1.3*u+.3))**2)*np.exp(-np.abs(dx)/(46*u))+.14*np.exp(-(dx/(1.3*u+.3))**2)*np.exp(-np.abs(dy)/(24*u)) if b<2 else 0.
    return ((disc*free*min(1.,(.4+r/R)*1.)+(halo+line)*f)*k)[...,None]*(np.asarray(col)/max(1e-6,np.max(col))).astype(np.float32)
# ================= a shot =================
REST=dict(sway=0.,look=(0.,0.),tilt=0.,nod=0.,lean=(0.,0.),cup=0.,turn=0.)
def family(o): return [o]+[q for c in o.children for q in family(c)]
FLAT=bool(os.environ.get('FLAT'))      # quick tests: everything in one picture instead of layers
class Room:
    """The picture is made of layers, far to near: the empty room (stands still: rendered once, very clean), then the rows of people. A layer is rendered only where its people are and only when they have moved."""
    name='R'; world='sea'; half=6; quiet=2; who=ALL; blur=None; grade=dict(); ev=1.5; vignette=.25; hole=False; steps=True; empty=[]; light=dict(power=1.,back=2.,contrast=1.7); rim=1.; dust=1.; haze=(0.,8.,3.); dodge={}; window={}; holds={}; star=0.; aim=0.; dim=.42; sconce=[(-1.12,RY-.034,0),(1.12,RY-.034,0)]; bounces=3; ref=None; rows=None
    cam=dict(eye=(0,-3.,1.75),to=(0,9.6,1.35),fov=29.2)
    def __init__(s,scale=1.,half=None,threads=0):
        s.k=scale; s.half=half or s.half; scene(half=s.half,bounces=s.bounces,threads=threads,scale=scale,clear=True); r=bpy.context.scene.render; s.W,s.H=r.resolution_x,r.resolution_y; c=bpy.context.scene.cycles; c.sample_clamp_direct,c.sample_clamp_indirect=1.5,.5; world('#1a2436',.012); s.c=Cam(); s.c.look(**s.cam,**({} if s.blur is None else s.blur)); s.o=build(s.steps,0.,-.01 if s.hole else -7.)
        if s.hole: screenwall()
        sconces(s.sconce,s.dim); s.S=Screen(**s.light); s.t0,s.t1=next((a[1],a[2]) for a in TL.SHOTS if a[0]==s.name); s.S.set(s.lit(s.ref if s.ref is not None else (s.t0+s.t1)/2)); s.gain0=s.S.mean.copy(); s.S.show(clip.linear(clip.picture(s.world,s.ref if s.ref is not None else (s.t0+s.t1)/2)))
        if s.rim: s.rimlamp()
        room=set(bpy.context.scene.objects); s.P={}; s.G={}
        s.base={}
        for n in s.who: x,y=s.seat(n); s.P[n]=s.person(n,x,y); s.G[n]=[]; s.base[n]=s.P[n].f.root.location.z
        for (x,y,a),n in [((*s.seat(n),s.chairturn(n)),n) for n in s.who if s.sits(n)]+[(e,f'e{i}') for i,e in enumerate(s.empty)]: s.G.setdefault(n,[]).extend(s.chair(x,y,a))
        for n in s.who: s.G[n]+=[o for o in family(s.P[n].f.root) if o.type=='MESH']
        s.stage(); s.room=[o for o in bpy.context.scene.objects if o.type in('MESH','CURVES') and o is not s.S.plane and not any(o in g for g in s.G.values())]; e=[f'e{i}' for i in range(len(s.empty))]; y=lambda n:s.empty[int(n[1:])][1] if n[0]=='e' and n[1:].isdigit() else s.seat(n)[1]
        fw=np.array(s.camera()['fwd']); far=lambda x,y,*_:float((np.array([x,y,1.])-np.array(s.c.eye))@fw); L=[(n,[n],far(*s.seat(n))) for n in s.who]+[(f'chairs{i}',q,max(far(*s.empty[int(n[1:])]) for n in q)+.02) for i in range(3) for q in [[n for n in e if row(y(n))==i]] if q]
        for n,q in (s.rows or {}).items(): L=[l for l in L if l[0] not in q and l[0]!=n]+[(n,[m for m in q if m in s.G],float(np.mean([far(*s.seat(m)) for m in q])))]      # several in one layer
        s.rows=[(n,q) for n,q,_ in sorted(L,key=lambda l:-l[2])]; s.dir=s.shelf(sign(s)); s._mem={}
    def shelf(s,h):
        """the folder of the kept layers. Other clip pictures = a slightly other light: as long as it is nearly the same the first light stays (and nothing has to be taken again)"""
        L=s.S.L
        for i in range(99):
            d=f'{BUILD}/room/{s.name}_{s.W}_{s.half}_{h}{i}'; f=d+'/light.npy'; os.makedirs(d,exist_ok=True)
            if not os.path.exists(f):
                q=f'{d}/light{os.getpid()}.npy'; np.save(q,L)
                try: os.link(q,f)
                except FileExistsError: pass
                os.remove(q)
            K=np.load(f)
            if np.abs(K/K.mean()-L/L.mean()).max()<.15 and .8<K.mean()/L.mean()<1.25: s.S.set(K); s.gain0=s.S.mean.copy(); return d
    def seat(s,n): return SEATS[n]
    def sits(s,n): return True
    def chairturn(s,n): return float(rng('chair',n).uniform(-4,4))
    def chair(s,x,y,a):
        if not hasattr(s,'_ch'): s._ch=chair()
        return [link(bpy.data.objects.new(q.name,q.data),None,(x,y,s.floor(y)),(0,0,a)) for q in s._ch]
    def floor(s,y): return row(y)*STEP if s.steps else 0.
    def person(s,n,x,y): return Person(n,None,(x,y,s.floor(y)))
    def stage(s): ...
    def laptop(s,p=1.): l=next(o for o in family(s.P['director'].lap) if o.name.startswith('lid')); q=lamp('AREA',(0,.03,.10),(0,1.,.30),.5*p,'#bfd6ff',.26,parent=l,sizey=.15); q.visible_camera=q.visible_glossy=False; return q      # the cool light of her laptop
    def rimlamp(s): q=s.r=lamp('AREA',(BEAM[0],BEAM[1]-.35,BEAM[2]+.12),(0,3.6,1.1),7.*s.rim,'#dfe8ff',.9,sizey=.25); q.visible_camera=False      # the glow around the projector: a thin line of light on hair and shoulders
    def lit(s,t): return clip.light(s.world,t)
    # --- acting
    def tick(s,t): return math.floor(round(t*FPS)/2+1e-6)*2/FPS      # 12 poses a second
    def pose(s,t): return {n:{} for n in s.who}
    def act(s,pose):
        for n,a in pose.items():
            a={**REST,**dict(a)}
            if n in s.P: tr=a.pop('turn'); sk=a.pop('sink',0.); a.pop('walk',0); p=s.P[n]; p.act(0.,**{**dict(calm=0.,blink=0.),**a}); p.f.root.rotation_euler.z=math.radians(tr); p.f.root.location.z=s.base[n]-.035*sk
        s.props(pose); bpy.context.view_layer.update()
    def props(s,pose): ...
    def small(s,pose):
        """rounded, hashable"""
        f=lambda k,v:tuple(rough(x,.2) for x in v) if isinstance(v,(tuple,list)) else rough(v,.02 if k in('sway','cup','nod') else .2) if isinstance(v,(int,float)) else v
        return tuple((n,tuple(sorted((k,f(k,v)) for k,v in a.items()))) for n,a in sorted(pose.items()))
    def plan(s,t):
        """the layers for time t: [(name, who, key)], far to near"""
        p=dict(s.small(s.pose(t if s.quick(t) else s.tick(t))))
        if FLAT: return (('flat',tuple(s.G),('flat',tuple(p.items()))),)
        return tuple((n,g,(n,p.get('room',()))) if n=='room' else (n,g,(n,tuple((q,p.get(q,())) for q in g))) for n,g in [('room',())]+s.rows)
    def quick(s,t): return False      # True: 24 poses a second here
    def gain(s,t):
        """the light lives with the film on the screen"""
        g=s.lit(t).mean((0,1))/s.gain0; m=float(g.mean()); return tuple(rough(1+.8*(float(v)-1),.004) for v in np.clip(g,m*.93,m*1.07).clip(.8,1.25))
    def still(s,t): return s.tick(t)      # the film in the dust of the beam: 12 a second is enough (R4, R5: 24)
    def key(s,t): return tuple(k for _,_,k in s.plan(t)),s.gain(s.still(t)),clip.frame(s.world,s.still(t))      # equal keys = equal picture
    # --- pictures
    def box(s,O):
        """where these objects are in the picture (pixels), with the width of their blur"""
        P=np.array([o.matrix_world@Vector(c) for o in O for c in o.bound_box],float); c=s.camera(); d=P-np.array(c['eye']); z=np.maximum(d@np.array(c['fwd']),.05); x=(d@np.array(c['right'])/z/c['tx']*.5+.5)*s.W; y=(.5-d@np.array(c['up'])/z/c['ty']*.5)*s.H; f=s.c.data.dof; b=0.
        if f.use_dof: F=s.c.data.lens/1000; b=F/f.aperture_fstop*np.abs(z-f.focus_distance)/z*F/(f.focus_distance-F)/(s.c.data.sensor_width/1000)*s.W*.5
        m=3+10*s.k; return max(0,int((x-b).min()-m)),min(s.W,int((x+b).max()+m)),max(0,int((y-b).min()-m)),min(s.H,int((y+b).max()+m))
    def bokeh(s,p):
        """radius of the blur (pixels) at a point"""
        f=s.c.data.dof; z=(np.array(p)-np.array(s.c.eye))@np.array(s.camera()['fwd']); F=s.c.data.lens/1000; return F/f.aperture_fstop*abs(z-f.focus_distance)/z*F/(f.focus_distance-F)/(s.c.data.sensor_width/1000)*s.W*.5 if f.use_dof else 0.
    def path(s,name,who,key): return f"{s.dir}/{name}_{hashlib.md5(repr(key).encode()).hexdigest()[:14]}.npz"
    def mine(s,p):
        """False: another living process was already busy with this layer, now it is there"""
        l=p+'.pid'
        while True:
            try: f=os.open(l,os.O_CREAT|os.O_EXCL|os.O_WRONLY); os.write(f,str(os.getpid()).encode()); os.close(f); return True
            except FileExistsError: pass
            try: q=int(open(l).read() or 0); live=q!=os.getpid() and (not q or os.path.exists(f'/proc/{q}')) and time.time()-os.path.getmtime(l)<1800      # left over from a stopped process: ignored
            except (OSError,ValueError): live=True
            if not live:
                try: os.remove(l)
                except OSError: pass
                continue
            time.sleep(1.)
            if os.path.exists(p): return False
    def take(s,name,who,key,t,eyes=None,area=None):
        """renders one layer, or reads it if it is there already -> rgb, a, z, box. eyes: only the eyes of this person (0.: all eyes open); area: only this part (pixels)"""
        p=s.path(name,who,key)
        if p in s._mem: return s._mem[p]
        if eyes is None and name not in('room','flat','door') and any(dict(k[1]).get('blink',0.)>0 for k in key[1]):
            K=[(n,tuple((q,0. if q=='blink' else v) for q,v in k)) for n,k in key[1]]; B=s.take(name,who,(name,tuple(K)),t,0.); r=dict(B,rgb=B['rgb'].copy(),a=B['a'].copy(),z=B['z'].copy())
            for n,k in key[1]:
                if dict(k).get('blink',0.)>0: q=s.take(f'{name}-eyes',who,(f'{name}-eyes',n,key[1]),t,n); x0,x1,y0,y1=q['box']; X0,_,Y0,_=r['box']; w=np.zeros(q['a'].shape,np.float32); m=max(2,min(w.shape)//8); w[m:-m,m:-m]=1; w=cv2.GaussianBlur(w,(0,0),m*.4); [r.__setitem__(c,r[c]) or r[c].__setitem__((slice(y0-Y0,y1-Y0),slice(x0-X0,x1-X0)),r[c][y0-Y0:y1-Y0,x0-X0:x1-X0]*(1-(w[...,None] if c=='rgb' else w))+q[c]*(w[...,None] if c=='rgb' else w)) for c in ('rgb','a')]
            s._mem[p]=r; return r
        try: z=np.load(p); r=dict(rgb=z['rgb'].astype(np.float32),a=z['a'].astype(np.float32)/255,z=z['z'].astype(np.float32),box=tuple(int(q) for q in z['box']),**({'m':z['m'].astype(np.float32)} if 'm' in z else {}))
        except (OSError,ValueError,KeyError,EOFError,zipfile.BadZipFile):
            if not s.mine(p): return s.take(name,who,key,t,eyes,area)
            P={n:dict(a) for n,a in s.small(s.pose(t if s.quick(t) else s.tick(t)))}; [a.update(blink=0.) for a in P.values()] if eyes==0. else None; s.act(P); see=set((s.room if name in('room','flat','door') else [])+[o for n in who for o in s.G[n]]); [setattr(o,'visible_camera',o in see) for o in s.room+[o for g in s.G.values() for o in g]]; x0,x1,y0,y1=b=area if area else (0,s.W,0,s.H) if name in('room','flat') else s.box(see if not eyes else [o for l in s.P[eyes].lids for o in family(l) if o.type=='MESH']); f=1 if eyes or s.k<.3 else s.coarse(name); e=.01; c=bpy.context.scene.cycles; c.samples=s.half*(s.quiet*(s.fine(name) if f>1 else 1) if name in('room','door') else s.fine(name)); bpy.context.scene.update_tag(); t0,c0=time.time(),time.process_time(); x0,y0=x0//f*f,y0//f*f; x1,y1=min(s.W,-(-x1//f)*f),min(s.H,-(-y1//f)*f); b=(x0,x1,y0,y1); r=bpy.context.scene.render; r.resolution_x,r.resolution_y=s.W//f,s.H//f; e*=f
            H=[o for o in s.room if o.name.split('.')[0] in s.holds.get(name,())]; [(setattr(o,'is_holdout',True),setattr(o,'visible_camera',True)) for o in H]      # parts of the room that may hide this person
            q=photo(seed=5,wait=s.wait,box=None if name in('room','flat') and f==1 else ((x0+e)/s.W,(x1+e)/s.W,1-(y1-e)/s.H,1-(y0-e)/s.H),**s.filter(name)); r.resolution_x,r.resolution_y=s.W,s.H; [setattr(o,'is_holdout',False) for o in H]
            if f>1: q={k:cv2.resize(v,(x1-x0,y1-y0),interpolation=cv2.INTER_LINEAR) for k,v in q.items()}
            h,w=q['a'].shape; assert abs(h-(y1-y0))<2 and abs(w-(x1-x0))<2,(q['a'].shape,b); b=(x0,x0+w,y0,y0+h); r=dict(rgb=q['rgb'],a=s.soft(name,np.clip(q['a'],0,1)),z=np.minimum(q['z'],60.),box=b); X=dict(m=s.map(b).astype(np.float16)) if name in s.mirrors or s.mirrors and name=='flat' else {}; r.update({k:v.astype(np.float32) for k,v in X.items()}); q=f'{p}.{os.getpid()}.npz'; K=dict(rgb=r['rgb'].astype(np.float16),a=(r['a']*255+.5).astype(np.uint8),z=r['z'].astype(np.float16)); np.savez(q,**X,**K,box=np.array(b)); os.replace(q,p); r.update(rgb=K['rgb'].astype(np.float32),a=K['a'].astype(np.float32)/255,z=K['z'].astype(np.float32)); os.remove(p+'.pid'); print('  layer',name,b,round(time.time()-t0,1),'s, processor',round(time.process_time()-c0,1),'s',flush=True)
        s._mem[p]=r
        while len(s._mem)>3 and sum(v.nbytes for r in s._mem.values() for v in r.values() if hasattr(v,'nbytes'))>7e8: s._mem.pop(next(iter(s._mem)))      # not more than 700 MB
        return r
    def map(s,box): ...      # R5: where in the picture the film is mirrored
    def mirror(s,q,m,t,box): return q
    shine=1.; EYE=1.; mirrors=(); wait=True
    def fine(s,name): return 1      # more rays for this layer
    def coarse(s,name): return 1      # 2: strongly blurred, half size is enough
    def filter(s,name): return {}
    def soft(s,name,a): return a
    def camera(s): return s.c.air(s.W,s.H)
    def behind(s,t): return None      # what is seen through the hole in the wall
    _k=None
    def look(s,t):
        k=s.key(t)
        if k==s._k: return s._x.copy()      # the same picture as just before
        g=np.array(s.gain(s.still(t)),np.float32); L=s.plan(t); r=s.take(*L[0],t); x=r['rgb']*g*s.dodge.get('room',1.); x=s.mirror(x,r['m'],t,r['box']) if 'm' in r else x; Z=r['z'].copy(); S=s.behind(t)
        if S is not None: x=x+(1-r['a'])[...,None]*S
        if s.haze[0]: x=s.mist(x,Z)
        for l in L[1:]:
            r=s.take(*l,t); x0,x1,y0,y1=r['box']; a=r['a'][...,None]; a=1-(1-a)*(1-(1-s.EYE)*r['m'][...,2:3]) if 'm' in r else a; q=r['rgb']*g*s.dodge.get(l[0],1.)*s.face(l[0],r['box']); q=s.mirror(q,r['m'],t,r['box']) if 'm' in r else q; v=x[y0:y1,x0:x1]; x[y0:y1,x0:x1]=v*(1-a)+(s.mist(q,r['z'],a) if s.haze[0] else q); w=Z[y0:y1,x0:x1]; w[r['a']>.5]=r['z'][r['a']>.5]
        if s.dust: x=x+beam(s.camera(),s.W,s.H,Z,clip.picture(s.world,s.still(t)),s.dust,s.aim)
        if s.star: x=x+flare(s.camera(),s.W,s.H,Z,s.S.mean*g,s.star/2.**s.ev,s.bokeh(BEAM))
        x=s.after(x*2.**s.ev,t,Z)
        if s.vignette: yy,xx=np.mgrid[0:s.H,0:s.W].astype(np.float32); x=x*(1-s.vignette*np.clip((((xx+.5)/s.W-.5)**2+(((yy+.5)/s.H-.5)*.8)**2)*4,0,1)[...,None])
        s._k,s._x=k,x.astype(np.float32); return s._x.copy()
    def mist(s,x,z,a=1.): k,l,z0=s.haze; h=(1-np.exp(-np.maximum(np.minimum(z,14.)-z0,0)/l))[...,None]; return x*(1-.3*h)+a*h*k*s.S.mean.astype(np.float32)
    def after(s,x,t,Z): return x
    def face(s,n,b):
        """window={layer:(x,y,radius,more)}: a little more light around a face (0..1 of the picture), as a colourist does it"""
        if n not in s.window: return 1.
        x,y,r,k=s.window[n]; return (1+k*np.exp(-((((np.arange(b[0],b[1])+.5)/s.W-x)/r)**2)[None,:]-((((np.arange(b[2],b[3])+.5)/s.H-y)*s.H/s.W/r)**2)[:,None]))[...,None].astype(np.float32)
    def frame(s,t): return D.tone(s.look(t),**s.grade)
LATER=('rows','star','aim','ev','grade','dust','haze','dodge','window','vignette','shine','screen','quiet','name','world','ref','mirrors','LOOK','EYE','WIDE','CENTRE')      # changes nothing in the kept layers
def sign(X):
    """changes when the figures, the set, the camera or the lamps change (then the kept pictures are not used)"""
    if os.environ.get('SIGN'): return os.environ['SIGN']
    import inspect; h=hashlib.md5()
    for f in sorted({'people.py','figure.py','kit.py',os.path.basename(NEW.__file__)}): h.update(open(f'{HERE}/{f}','rb').read())
    src=open(f'{HERE}/room.py').read(); h.update(src[src.index('# ================= shapes'):src.index('def unfilm(')].encode()); g=lambda k:next((c.__dict__[k] for c in type(X).__mro__ if k in c.__dict__),None)
    for k in ('stage','person','chair','chairturn','seat','sits','floor','rimlamp','act','props','map','fine','coarse','filter'): h.update(inspect.getsource(g(k)).encode())
    for k in sorted({k for c in type(X).__mro__[:-1] for k,v in c.__dict__.items() if not callable(v) and k[0]!='_' and k not in LATER}): h.update(repr((k,g(k))).encode())
    return h.hexdigest()[:8]
def toward(a,b): return math.degrees(math.atan2(b[0]-a[0],-(b[1]-a[1])))      # how far a person on seat a turns the head to look at b (+ = to its own left)
BLINK=.17
def blinks(t,*T): return max([0.]+[max(0.,1-abs((t-b)/(BLINK/2)-1)) for b in T if 0<=t-b<=BLINK])
OAR=dict(client=(1.,.0),perm=(1.15,.04),beanie=(1.,.10),elder=(.80,.17),director=(.85,.05),friend=(1.05,.0),rider=(1.1,.06),guard=(1.1,-.03),mop=(1.2,.0),granny=(.85,.12),student=(.95,.03),office=(1.,.0))      # how far and how late everybody rows
def row_(n,t,k=1.): a,d=OAR[n]; p=math.pi*(t-d); return a*k*math.sin(p),a*k*math.cos(p)      # along with Boat.stroke: +1 = pushed out, forward
class R1(Room):
    """3-6 s, light of the grey sea: the client searches for the word"""
    name='R1'; world='sea'; who=['client','perm','beanie','elder']; ev=2.85; steps=True; dim=9.; sconce=[(-1.25,RY-.034,0),(.16,RY-.034,0)]; rim=2.; star=1.2; aim=-.95; dust=.5; dodge=dict(perm=1.2,beanie=1.2,elder=1.25); window=dict(client=(.355,.325,.115,.42))
    cam=dict(eye=(.42,.42,.86),to=(.145,3.36,1.152),fov=25.); blur=dict(blur=1.25,focus=(-.03,3.22,1.25)); light=dict(power=1.,back=.6,contrast=2.0,sat=1.5,tint=(.88,1.,1.15),side=.55)
    AT=dict(client=(-.03,3.34),perm=(-.66,4.62),beanie=(.50,4.72),elder=(.93,5.80)); empty=[(-1.30,4.6,3),(1.16,4.58,-4),(-.30,5.85,2),(.36,5.95,-3),(-.92,5.8,5),(-1.55,5.85,0),(1.55,5.9,4)]
    def seat(s,n): return s.AT[n]
    def pose(s,t):
        E=lambda *k:ease(t,*k); c=dict(cup=E((3.,1.),(4.02,1.),(4.24,.86),(5.28,.88),(5.52,1.)),look=(E((3.,0),(3.14,0),(3.40,17),(3.74,15),(3.98,-11),(4.20,-9),(4.50,1),(5.08,2),(5.36,21),(6.,19)),E((3.,4),(3.14,4),(3.40,-2),(3.76,0),(3.98,10),(4.20,8),(4.50,1),(5.08,3),(5.36,-3),(6.,-1))),tilt=E((3.,0),(3.74,1),(4.02,9),(4.22,8),(4.54,-2),(5.10,0),(5.42,5),(6.,4)),lean=(E((3.,0),(4.20,0),(4.60,4),(5.08,2),(5.36,5),(5.70,4)),E((3.,0),(3.74,0),(4.02,2),(4.54,-1),(5.36,2))),nod=.45*bump(t,4.50,.40)+.32*bump(t,5.02,.42),brow=E((3.,.2),(3.62,.2),(3.90,1.),(4.20,.9),(4.52,-.6),(5.12,-.5),(5.42,.6),(6.,.4)),blink=blinks(t,3.24,4.30,5.20,5.80))
        l=lambda n:toward(s.AT[n],s.AT['client']); p=dict(look=(E((3.7,0),(4.02,l('perm')*.9),(5.0,l('perm')*.8),(5.4,4)),E((3.,4),(3.7,4),(4.0,-2),(5.4,3))),nod=.55*bump(t,5.12,.34)+.45*bump(t,5.48,.34),tilt=E((3.,2),(3.9,5),(5.4,3)),blink=blinks(t,3.9,5.64)); b=dict(look=(E((4.2,0),(4.5,l('beanie')*1.3),(6.,l('beanie')*1.2)),E((3.,3),(4.2,3),(4.5,-3))),tilt=E((3.,0),(4.3,0),(4.7,-6)),blink=blinks(t,4.2)); e=dict(look=(E((3.,3),(5.2,3),(5.7,-12)),4),nod=.3*bump(t,5.4,.6),blink=blinks(t,3.5,5.2)); return dict(client=c,perm=p,beanie=b,elder=e)
    def fine(s,name): return dict(client=1,room=8).get(name,2)
    def coarse(s,name): return dict(client=1,room=4).get(name,2)      # the wall is so blurred: small picture, many rays
    def stage(s): [setattr(o,'hide_render',True) for o in bpy.context.scene.objects if o.name.startswith(('exit','shade','arm','led'))]; s.o['green'].hide_render=True      # it would sit on her hair like a hat; the brass is out of focus, only its light counts
_rider=NEW.Person.h_rider
def _shows(s,a):
    """the rider holds the bag up before the vest (show 0..1): a delivery, understood at once also on a telephone"""
    _rider(s,a); k=a.get('show',0.)
    if s.sitting or k<=0: return
    t=a['t']; w=math.sin(2*math.pi*t/2.9); b=s.bag; C=(s.C@Vector((-.165,-.285,.150))).lerp(s.C@Vector((-.150,-.300,.490)),k)+Vector((0,.002*w,.003*w)); b.location=C; b.rotation_euler=(math.radians(2.0*math.sin(2*math.pi*t/1.45+.4)),math.radians(2.6*w),math.radians(4)); s.hold('R',C,(-1,.18,.0),(0,.10,1),.0100,0,(-.85,.05,-.55))
NEW.Person.h_rider=_shows
class R3(Room):
    """18-20.2 s, cold light of the ridge: the door opens, the rider has an idea"""
    name='R3'; world='ridge'; who=['client','perm','beanie','elder','director','friend','guard','granny','rider']; cam=dict(eye=(0,-3.,1.75),to=(0,9.6,1.12),fov=30.4); light=dict(power=1.,back=2.5,contrast=1.8,sat=2.2,tint=(.92,1.,1.12),side=-.6); ev=3.2; haze=(.006,8.,6.); dodge=dict(guard=1.5,perm=1.2,beanie=1.2,elder=1.2,rider=2.2,room=.7); dust=.25; sconce=[]; rim=4.; star=5.; empty=[(-1.12,3.30,4),(1.38,4.55,-3),(-.57,5.78,2),(.78,5.75,-4)]
    def seat(s,n): return dict(rider=(-1.90,9.42),perm=(-1.77,4.60)).get(n) or SEATS[n]      # she leaves the view to the door free
    def sits(s,n): return n!='rider'
    def chairturn(s,n): return super().chairturn(n)
    def person(s,n,x,y): return Person(n,None,(x,y,0. if n=='rider' else s.floor(y)),sitting=n!='rider')
    def stage(s): s.laptop(.45); s.hall=lamp('AREA',(-1.9,RY+1.0,1.45),(-1.75,4.0,.9),48.,'#ffd7a6',.85,sizey=1.9); s.hall.visible_camera=False; s.top=lamp('AREA',(-1.9,RY+1.0,2.5),(-1.9,RY+1.0,0),24.,'#ffe2ba',1.2,sizey=.8); s.top.visible_camera=False
    def pose(s,t):
        E=lambda *k:ease(t,*k); D_=(-1.9,9.4); out={}
        out['room']=dict(door=86*ease(t,(18.0,0.),(18.42,1.05),(18.66,.97),(18.9,1.)))
        out['rider']=dict(look=(E((18.3,6),(18.7,3)),E((18.,0),(18.32,2),(18.62,15),(19.7,15),(19.95,8))),point=E((18.72,0),(19.02,1),(19.62,1),(19.92,.0)),tilt=E((18.6,0),(18.95,7),(19.6,5),(19.9,0)),lean=(E((18.,4),(18.5,0)),0),walk=E((18.0,0),(18.54,1)),nod=.35*bump(t,19.34,.34),show=1.)
        for n,(a,b,turn,m) in dict(perm=(18.52,19.26,-24,1.),client=(18.60,19.34,-20,1.),guard=(18.64,19.20,-34,1.),beanie=(18.78,19.42,-22,.9),friend=(18.70,19.30,-14,.9),granny=(18.86,19.50,-20,.9)).items():
            w=snap(t,a,.30,.07)*(1-snap(t,b,.34,.04)); g=-1 if n=='perm' else 1; out[n]=dict(look=(-86*m*w*g,4+3*w),turn=turn*w*g,lean=(-2*w,-5*w*g),brow=.7*w,blink=blinks(t,a+.02,b+.04))
        N=dict(client=(19.64,.9,2),perm=(19.58,1.,2),guard=(19.54,.8,2),beanie=(19.74,.9,1),granny=(19.82,.9,1),elder=(19.60,.8,2))
        for n,(a,k,m) in N.items(): out.setdefault(n,dict(look=(0,5))); q=sum(bump(t,a+i*.30,.30) for i in range(m)); out[n]['nod']=k*q; l=out[n].get('lean',(0,0)); out[n]['lean']=(l[0]+4*k*q,l[1])
        out['elder'].update(blink=blinks(t,18.9)); w=snap(t,19.42,.3,.06); f=out['friend']; f['look']=(f['look'][0]+w*46,f['look'][1]-6*w); f['brow']=max(f['brow'],0)-.9*w; out['director']=dict(look=(-2,3),blink=blinks(t,19.2)); return out
    holds=dict(rider=('walls','leaf','leafpanel','handle','doorframe','slats','steps','edge','floor')); _door=None
    def plan(s,t):
        """everybody's layer also knows the door: closed, open, or on its way (then the light of the corridor grows on them)"""
        L=super().plan(t)
        if FLAT: return L
        d=dict(L[0][2][1])['door']; e=0. if d<=0 else 86. if math.sin(math.radians(d))>.985 else d; return tuple(l if l[0]=='room' else (l[0],l[1],(l[0],l[2][1]+(('room',(('door',d if l[0]=='rider' else e),)),))) for l in L)
    def take(s,name,who,key,t,eyes=None,area=None):
        """while the door swings: the light of the open door fades in, only the door itself and the rider are photographed"""
        up=super().take
        if name in('flat','door') or name.startswith('rider'): return up(name,who,key,t,eyes,area)
        d=dict(key[1] if name=='room' else key[-1][-1][1])['door']
        if name!='room':
            if d in(0.,86.) or eyes is not None:
                s._door=86. if d else 0.
                try: return up(name,who,key,t,eyes,area)
                finally: s._door=None
            A,B=(s.take(name,who,(name,key[1][:-1]+(('room',(('door',a),)),)),t) for a in (0.,86.)); w=math.sin(math.radians(d)); return dict(B,rgb=A['rgb']*(1-w)+B['rgb']*w)
        if d in(0.,86.): return up(name,who,key,t)
        A,B=(up('room',[],('room',(('door',a),)),q) for a,q in ((0.,18.),(86.,20.))); w=min(1.,math.sin(math.radians(d))); r=dict(A,rgb=A['rgb']*(1-w)+B['rgb']*w,z=A['z'].copy()); P=np.array([(x,y,z) for x in (DOOR[0]-.12,DOOR[1]+.12) for y in (RY-.05,RY+.12) for z in (-.02,DOOR[2]+.12)]); c=s.camera(); q=P-np.array(c['eye']); z=q@np.array(c['fwd']); x=(q@np.array(c['right'])/z/c['tx']*.5+.5)*s.W; y=(.5-q@np.array(c['up'])/z/c['ty']*.5)*s.H
        b=(int(x.min()),int(x.max()),int(y.min()),min(s.H,int(y.max()))); q=up('door',[],('door',key[1]),t,None,b); x0,x1,y0,y1=q['box']; m=max(2,int(8*s.k)); f=np.zeros(q['a'].shape,np.float32); f[m:-m,m:-m]=1; f=cv2.GaussianBlur(f,(0,0),m*.4)[...,None]; r['rgb'][y0:y1,x0:x1]=r['rgb'][y0:y1,x0:x1]*(1-f)+q['rgb']*f; r['z'][y0:y1,x0:x1]=q['z']; return r
    def props(s,pose):
        a=dict(pose.get('room',())).get('door',0.) if s._door is None else s._door; s.o['door'].rotation_euler.z=math.radians(a); w=dict(pose.get('rider',())).get('walk',1.); x,y=s.seat('rider'); s.P['rider'].f.root.location=(x+.10*(1-w),y+.75*(1-w),0.)
class R4(Room):
    """20.2-24.2 s: twelve people row along. A loop of 48 pictures; the friend's whisper is a layer of its own"""
    name='R4'; world='ridge'; hole=True; steps=False; cam=dict(eye=(0,9.35,1.72),to=(0,0,1.72),fov=50.4); light=dict(power=1.,back=0.,contrast=1.5,sat=2.); ev=2.6; rim=.9; vignette=.2; dust=.35; sconce=[(g*(RX-.034),1.32,-90*g) for g in (1,-1)]; dodge=dict(office=.72,rider=.78,guard=.95,director=1.35,friend=1.2,client=1.2,granny=1.15,student=1.25,elder=1.1,beanie=1.08)
    AT=dict(mop=(-1.31,3.30),granny=(-.72,3.44),client=(-.17,3.34),friend=(.72,3.58),director=(1.36,3.30),perm=(-1.28,4.60),beanie=(-.36,4.50),elder=(.58,4.47),student=(1.40,4.55),rider=(-1.25,5.78),guard=(.13,5.92),office=(1.25,5.75))      # seen from behind nobody hides another; free view of the two who whisper
    AHEAD=dict(mop=.023,client=.024,perm=.016,beanie=.040,rider=.049,guard=.050)      # who leans back so far sits a little further forward on the chair, else the back goes through the wood
    def seat(s,n): return s.AT[n]
    def person(s,n,x,y):
        p=super().person(n,x,y-R4.AHEAD.get(n,0.))
        if n=='mop':      # the mop goes along like an oar, also to the side
            def hands(a): w=a['sway']; m=p.pole; ax=Vector((-.138-.030*w+math.tan(math.radians(a['lean'][1])),.145-.105*w,1.)).normalized(); O=Vector((.045,-.430,.012)); m.location=O; m.rotation_mode='QUATERNION'; m.rotation_quaternion=ax.to_track_quat('Z','Y'); hz=p.h+p.f.hipz; P=lambda z:O+ax*((hz+z-.012)/ax.z); p.hold('R',P(.425),ax,Vector((.80,-.60,0)),.0150,18,(-.85,.1,-.7)); p.hold('L',P(.245),ax,Vector((-1,-.55,0)),.0150,16,(1.,-.85,-.35))
            p.hands=hands
        return p
    def pose(s,t):
        """the boatman pushes toward the bow = to the right of the picture; the whole room goes with him"""
        T=round(t*FPS)%48/FPS+22.; out={}
        for n in s.who: a,b=row_(n,T); out[n]=dict(sway=a,lean=((9 if a>0 or n!='guard' else 6.3)*a,-8.5*a+1.5*b),look=(0,3-3*a),tilt=-1.5*a)
        w=ease(t,(21.20,0),(21.58,1))      # the voice: 21.62-22.22, 22.62-23.42, 23.62-24.5 (goes on in R5)
        if w>0: out['friend']=s.whisper(t,w)
        return out
    @staticmethod
    def whisper(t,w=1.): a,b=row_('friend',t); k=1-.8*w; g=ease(t,(23.42,0),(23.66,1),(24.0,1),(24.24,0)); return dict(sway=a*k,lean=(9*a*k+4*w,(-8.5*a+1.5*b)*k+26*w),look=((50-34*g)*w,(3-3*a)*k+(-5+9*g)*w),tilt=-1.5*a*k+7*w,nod=.14*w*sum(bump(t,q,.26) for q in (21.68,21.98,22.68,23.72,24.1)),brow=-.6*w)      # friend: leans to her ear, one look at the screen: "up the mountain"
    def still(s,t): return t
    def where(s): c=s.camera(); f=lambda x,z:((-x/s.cam['eye'][1]/c['tx']*.5+.5)*s.W,(.5-(z-s.cam['eye'][2])/s.cam['eye'][1]/c['ty']*.5)*s.H); return (*f(SX/2,SZ+SY/2),*f(-SX/2,SZ-SY/2))      # the screen in the picture
    def behind(s,t):
        """the film on the screen, straight on the wall"""
        x0,y0,x1,y1=s.where(); im=clip.picture(s.world,t); w=x1-x0
        if w<900: k=max(1,int(960/w)); im=cv2.GaussianBlur(im,(0,0),.42*960/w); 
        M=np.array([[w/960,0,x0-.5+w/1920],[0,(y1-y0)/540,y0-.5+(y1-y0)/1080]],np.float32); a=cv2.warpAffine(unfilm(im,{})*s.screen/2.**s.ev,M,(s.W,s.H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); return a
    screen=.92
    def after(s,x,t,Z):
        """the bright screen glows in the dark"""
        q=cv2.resize(x,(s.W//8,s.H//8),interpolation=cv2.INTER_AREA); q=cv2.resize(cv2.GaussianBlur(q,(0,0),s.W/8*.012)*.035+cv2.GaussianBlur(q,(0,0),s.W/8*.05)*.05,(s.W,s.H),interpolation=cv2.INTER_CUBIC).clip(0); x0,y0,x1,y1=(int(v) for v in s.where()); m=np.zeros((s.H,s.W),np.float32); m[y0:y1,x0:x1]=1; return x+q*(1-.75*cv2.GaussianBlur(m,(0,0),3*s.k+.3))[...,None]
class R5(Room):
    """24.2-28 s: her face from the side, the film runs in her glasses, 24 pictures a second: the lenses are photographed once per pose as a map of directions, the film is laid in afterwards"""
    name='R5'; world='ridge'; ev=3.92; dust=0.; vignette=.3; rim=.8; light=dict(power=1.,back=0.,contrast=2.2,sat=2.2,tint=(.94,1.,1.10)); THETA,DIST,UP=54.,1.24,-.14; fov=20.; AIM=(-.150,-.055); sconce=[(-RX+.034,8.55,90)]; f=2.4; mirrors=('director',); shine=.95; WIDE=84.; EYE=.05; CENTRE=(.50,.64); dim=9.; dodge=dict(friend=.66,crowd=.75,director=1.); window=dict(director=(.41,.63,.13,.42))
    rows=dict(crowd=['client','perm','beanie','elder','rider','guard','office','granny','mop','student'])
    def __init__(s,*a,**k): s.cam=dict(eye=(3,0,1.3),to=(1.27,3.2,1.2),fov=s.fov); s.blur=dict(blur=s.f,focus=(1.27,3.2,1.2)); super().__init__(*a,**k)
    def still(s,t): return t
    def lens(s):
        """both lenses (the near one first): middle, the direction they mirror, the two axes of the mirrored picture"""
        o=[]
        for g in s.glass: M=g.matrix_world; c=M@Vector((0,-.012,0)); n=(M.to_3x3()@Vector((0,-1,0))).normalized(); v=(s.c.eye-c).normalized(); m=(n*2*n.dot(v)-v).normalized(); a=m.cross(Vector((0,0,1))).normalized(); o.append((c,m,a,a.cross(m)))
        return o
    def stage(s):
        """the camera is placed from her glasses"""
        s.laptop(); s.act(s.pose(24.6)); X=s.P['director'].f.head.matrix_world.translation.x; s.glass=sorted([o for o in family(s.P['director'].f.root) if o.name.startswith('lens')],key=lambda o:-o.matrix_world.translation.x); M=s.glass[0].matrix_world; c=M@Vector((0,-.012,0)); a=math.radians(s.THETA); v=Vector((math.sin(a),-math.cos(a),s.UP)).normalized(); e=c+v*s.DIST; r=Vector((math.cos(a),math.sin(a),0)); T=math.tan(math.radians(s.fov)/2)*s.DIST; to=c-r*(s.AIM[0]*2*T)-Vector((0,0,s.AIM[1]*2*T*s.H/s.W)); s.c.look(tuple(e),tuple(to),s.fov,s.f,tuple(c)); s.c.eye=Vector(e)      # AIM: where the glasses are in the picture, away from the middle
        N=Net('clear'); N.t.links.new(N.node('BsdfTransparent',{0:(.93,.95,.96)}),N.out.inputs[0]); s.clear=N.m; [g.data.materials.__setitem__(0,N.m) for g in s.glass]; _,m,a,b=s.lens()[0]; s.ref_=[(math.atan2(L[1].dot(a),L[1].dot(m)),math.asin(L[1].dot(b))) for L in s.lens()]; s.ax=(m.copy(),a.copy(),b.copy())
        N=Net('map'); R=N.n.new('ShaderNodeTexCoord').outputs['Reflection']; d=lambda w:N.math('MULTIPLY_ADD',N.node('VectorMath',{0:R,1:tuple(w)},out='Value',operation='DOT_PRODUCT'),.5,.5); e=N.node('Emission',{0:N.node('CombineColor',{0:d(a),1:d(b),2:1.}),1:1.}); N.t.links.new(e,N.out.inputs[0]); s.mapm=N.m
    def map(s,box):
        """(h,w,5): two angles of the mirrored direction x coverage, coverage, how far the head has turned the picture"""
        sc=bpy.context.scene; L=[o for o in sc.objects if o.type=='LIGHT' and not o.hide_render]; G=[(n.inputs[1],n.inputs[1].default_value) for m in bpy.data.materials if m is not s.mapm and m.node_tree for n in m.node_tree.nodes if n.type=='EMISSION']; w=sc.world.node_tree.nodes['Background'].inputs[1]; w0=w.default_value; w.default_value=0.; [setattr(o,'hide_render',True) for o in L]; [setattr(i,'default_value',0.) for i,_ in G]; [g.data.materials.__setitem__(0,s.mapm) for g in s.glass]; c=sc.cycles; k=c.samples; c.samples=32
        X0,X1,Y0,Y1=box; b=s.box(s.glass); x0,x1,y0,y1=max(X0,b[0]),min(X1,b[1]),max(Y0,b[2]),min(Y1,b[3]); r=sc.render; r.use_border=r.use_crop_to_border=True; e=.01; r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=(x0+e)/s.W,(x1+e)/s.W,1-(y1-e)/s.H,1-(y0-e)/s.H; r.filepath=f'{BUILD}/m{os.getpid()}.exr'
        with (kit.slot() if s.wait else contextlib.nullcontext()): bpy.ops.render.render(write_still=True)
        q=D.load(r.filepath)['rgb']; os.remove(r.filepath); c.samples=k; w.default_value=w0; [setattr(o,'hide_render',False) for o in L]; [setattr(i,'default_value',v) for i,v in G]; [g.data.materials.__setitem__(0,s.clear) for g in s.glass]
        C=s.camera(); px=[((np.array(l[0])-np.array(C['eye']))@np.array(C['right'])/((np.array(l[0])-np.array(C['eye']))@np.array(C['fwd']))/C['tx']*.5+.5)*s.W-x0 for l in s.lens()]; m,a,b=s.ax; B=np.clip(q[...,2],0,1); P,Q=(np.clip(q[...,i]/np.maximum(B,1e-3)*2-1,-1,1) for i in (0,1)); al=np.arctan2(P,np.sqrt(np.maximum(1e-4,1-P*P-Q*Q))); be=np.arcsin(Q); w=B*B+1e-6; g=lambda v:cv2.GaussianBlur((v*w).astype(np.float32),(0,0),1.+1.2*s.k)/cv2.GaussianBlur(w.astype(np.float32),(0,0),1.+1.2*s.k); al,be=(np.where(B>.985,v,g(v)) for v in (al,be)); out=np.zeros(q.shape[:2]+(3,),np.float32); far=np.arange(q.shape[1])<(px[0]+px[1])/2
        for i,l in enumerate(s.lens()): now=(math.atan2(l[1].dot(a),l[1].dot(m)),math.asin(l[1].dot(b))); k=(far if i else ~far)[None]*np.ones((q.shape[0],1)); d=.35; out[...,0]+=k*(al-now[0]+d*(now[0]-s.ref_[i][0])); out[...,1]+=k*(be-now[1]+d*(now[1]-s.ref_[i][1]))
        out[...,2]=B; m=np.zeros((Y1-Y0,X1-X0,3),np.float32); m[y0-Y0:y0-Y0+out.shape[0],x0-X0:x0-X0+out.shape[1]]=out; return m
    def mirror(s,q,m,t,box):
        """the film of this moment, laid into the glasses"""
        W=math.radians(s.WIDE); B=m[...,2]; im=clip.picture(s.world,t); u=s.CENTRE[0]+m[...,0]/(2*W); v=s.CENTRE[1]-m[...,1]/(2*W)*960/540; e=np.abs(np.diff(u,axis=1)); b=(B[:,1:]>.95)&(e<.1)&(e>1e-6); k=float(np.median(e[b]))*960 if b.any() else 1.; im=cv2.GaussianBlur(im,(0,0),max(.3,.40*k)) if k>1 else im; x=unfilm(im,s.grade)*s.shine; x=x*np.clip((x@np.array([.2126,.7152,.0722],np.float32)/.42)[...,None],.05,1.6)**.30/2.**s.ev      # a little more contrast: it is so small
        r=cv2.remap(x,(u*960-.5).astype(np.float32),(v*540-.5).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101); f=lambda z,a,b:np.clip((z-a)/(b-a),0,1)**2*(3-2*np.clip((z-a)/(b-a),0,1)); k=(1-.75*f(np.abs(u-.5),.47,.62))*(1-.55*f(-v,-.02,.5))*(1-.85*f(v,.98,1.35)); return q*(1-(1-s.EYE)*B)[...,None]+r*(k*B)[...,None]
    def pose(s,t):
        E=lambda *k:ease(t,*k); out={n:dict(look=(0,4)) for n in s.who}; T=round(t*FPS)%48/FPS+26.
        for n in s.who: a=.5*round(2*math.sin(math.pi*T))/2*(n not in('friend','director')); out[n].update(sway=a,lean=(4*a,-5*a))
        w=1-ease(t,(24.52,0),(24.98,1)); h=snap(t,26.0,.25,.09); z=1-ease(t,(27.05,0),(27.5,1)); f=out['friend']; f.update(look=(toward(SEATS['friend'],SEATS['director'])*1.02*h*(.25+.75*z),4-9*h*z),lean=(3*h*z,5*h*z),brow=E((25.98,-.5),(26.14,1),(26.95,.8),(27.5,.2)),blink=blinks(t,25.0,26.50,27.06),hand=0.)
        if w>0: q=R4.whisper(t,1.); q['lean']=(3.,8.); f.update(look=tuple(w*a+(1-w)*b for a,b in zip(q['look'],f['look'])),lean=tuple(w*a+(1-w)*b for a,b in zip(q['lean'],f['lean'])),tilt=w*q['tilt'],nod=w*q['nod'],hand=None)
        out['director'].update(look=(-3,E((24.2,2),(24.92,2),(25.34,5),(26.6,4.6),(26.86,2),(27.3,3))),tilt=E((24.2,0),(24.96,0),(25.40,6),(26.62,6),(26.92,1.),(27.3,1.4)),nod=.34*bump(t,26.80,.40)+.16*bump(t,27.80,.36),brow=0.,lean=(E((26.7,0),(27.1,2.4),(27.74,2.4),(27.92,3.6)),0),press=E((27.78,0),(27.90,1)),blink=blinks(t,24.62,26.36)); return out
    def fine(s,name): return 1 if name=='director' else 2
    def coarse(s,name): return 1 if name=='director' else 2
class R7(R5):
    """31-33 s: she wanted to go further, and now the clouds run in her glasses. She lifts her face to them, the friend forgets to whisper"""
    name='R7'; world='clouds'; ev=3.75; light=dict(power=1.,back=0.,contrast=2.0,sat=1.7,tint=(1.12,1.0,.76))
    def pose(s,t):
        t=min(33.,max(31.,t)); E=lambda *k:ease(t,*k); T=round(t*FPS)%48/FPS+30.; out={}
        for n in s.who: a=.17*round(2*math.sin(math.pi*T))/2*(n not in('friend','director')); out[n]=dict(look=(0,6),sway=a,lean=(2*a,0.),brow=.35)
        out['friend'].update(look=(-3,E((31.0,3),(31.7,8))),tilt=-2,lean=(E((31.0,2),(32.4,-1)),0),brow=.9,blink=blinks(t,32.62),hand=0.)
        out['director'].update(look=(-3,E((31.0,1.),(31.25,1.),(32.35,8.5),(33.,9.))),tilt=E((31.0,1.),(32.5,3.)),lean=(E((31.1,0),(32.7,3.)),0),nod=0.,brow=0.,press=0.,blink=blinks(t,31.56)); return out
class R6(Room):
    """41-48 s, gold: nobody moves. Then the client has another thought, and ten heads turn"""
    name='R6'; world='clouds'; ref=43.; light=dict(power=1.,back=2.5,contrast=1.8,sat=1.8,tint=(1.12,1.0,.72),side=-.65); cam=dict(eye=(0,-3.,1.75),to=(0,9.6,1.12),fov=30.4); ev=3.6; haze=(.006,8.,6.); dodge=dict(rider=1.6,guard=1.65,office=1.6,perm=1.3,beanie=1.2,elder=1.25,student=1.35,mop=.92,room=.45); window=dict(client=(.503,.59,.05,.38),director=(.878,.63,.05,.25)); dust=.32; sconce=[]; rim=4.; star=5.
    LOOK=dict(client=(0,6,0),perm=(2,7,4),beanie=(-1,7,-3),elder=(1,9,2),director=(-3,5,0),friend=(-2,6,-2),rider=(3,6,3),guard=(0,5,0),mop=(3,7,-3),granny=(2,9,4),student=(-3,8,3),office=(-2,6,-2))      # what the wonder looks like: round, up, tilt
    def seat(s,n): return (1.07,5.80) if n=='office' else SEATS[n]      # the friend's head must not hide him
    def quick(s,t): return 45.99<=t<46.42
    def stage(s): s.laptop(.45)
    def pose(s,t):
        E=lambda *k:ease(t,*k); out={}; T=round(t*FPS)%48/FPS+44.; c0=SEATS['client']; still=ease(t,(45.5,1.),(46.,0.)); h=snap(t,46.0-1/48,.25,.055)
        for n in s.who:
            a=.17*OAR[n][0]*round(3*math.sin(math.pi*(T-2*OAR[n][1])))/3*(still if n!='director' else 1.); y,u,k=s.LOOK[n]; q=dict(sway=a,lean=(2.2*a,0.),look=(y,u),tilt=k,brow=.35)
            if n not in('client','director'):
                x=toward(s.seat(n),c0); x+=(16 if x>0 else -16)*(abs(x)<25); d=-9 if row(SEATS[n][1]) else -3; q.update(look=(y+(x*.94-y)*h,u+(d-u)*h),tilt=k*(1-h)+(4 if x>0 else -4)*h,lean=(2.2*a+3*h,(.10*x if abs(x)<60 else .05*x)*h),brow=.35+.45*h)
            out[n]=q
        B=dict(perm=(42.1,45.2),beanie=(41.7,44.6),elder=(43.3,),friend=(42.7,45.0,47.1),guard=(44.1,),mop=(41.4,43.9),granny=(42.4,44.9),student=(43.7,46.9),office=(41.9,44.3),director=(42.9,45.6,47.62),client=(41.8,43.3,44.6,46.16,46.92,47.5))
        for n,v in B.items(): out[n]['blink']=blinks(t,*v)
        c=out['client']; g=toward(c0,SEATS['director']); w=E((46.24,0),(46.85,1)); c.update(cup=E((42.45,0),(42.98,1),(45.7,1),(45.95,.94),(46.5,1)),look=(E((43.,0),(43.26,-6),(43.60,-4),(43.88,g*.45),(44.22,g*.42),(44.50,2),(45.1,0),(45.5,3),(46.10,1),(46.36,-5),(46.62,4),(47.0,0)),E((42.4,6),(42.92,3),(43.26,-4),(43.88,-2),(44.22,0),(44.50,6),(45.1,5),(45.56,1),(46.10,4),(46.36,3),(46.85,-8))),tilt=E((43.05,0),(43.4,5),(43.9,7),(44.5,3),(45.6,1)),brow=E((42.9,.35),(43.3,-.5),(43.9,-.8),(44.4,-.5),(45.2,-.3),(45.8,.5),(46.05,.5),(46.26,1.),(46.8,-.9)),nod=.35*bump(t,44.40,.4)+.25*bump(t,45.16,.4)); c['lean']=(c['lean'][0]+E((43.0,0),(43.5,4),(44.9,2),(45.6,0))+9*w,c['lean'][1]); c['sink']=w
        d=out['director']; d['press']=E((47.84,0),(47.95,1)); d['nod']=.16*bump(t,47.22,.34); return out
def shoot(n,part=(0,1),threads=0,half=8,scale=1.,frames=None):
    """all film frames of a shot. full size: build/lin/<shot>/<frame>.exr (linear, already exposed); smaller: build/room/<shot>/<frame>.jpg. part=(i,n): several processes share the work"""
    import shoot as SH; X=globals()[n](scale,None if half==8 else half,threads); F=list(frames or TL.frames(n)); o=f'{SH.LIN}/{n}' if scale==1 else f'{BUILD}/room/{n}'; os.makedirs(o,exist_ok=True); name=lambda f:f'{o}/{f:05d}.'+('exr' if scale==1 else 'jpg'); K={}; [K.setdefault(X.key(f/FPS),[]).append(f) for f in F]; Q={}; [Q.setdefault(l[2],(l,f/FPS)) for f in F for l in X.plan(f/FPS)]
    print(n,len(F),'pictures,',len(K),'different,',len(Q),'layers',flush=True); t0=time.time()
    for i,(l,t) in enumerate(Q.values()):
        if i%part[1]==part[0]: X.take(*l,t)
    for i,(k,G) in enumerate(K.items()):
        if i%part[1]!=part[0] or all(os.path.exists(name(f)) for f in G): continue
        t=G[0]/FPS
        x=X.look(t)
        for f in G:
            if scale==1: SH.save(name(f),x)
            else: cv2.imwrite(name(f),D.tone(x,**X.grade),[1,95])
    print(n,'done',round((time.time()-t0)/len(F),1),'s per picture',flush=True); return X
def test(n,out,scale=.4,ts=(None,),half=None):
    t0=time.time(); X=globals()[n](scale,half or int(os.environ.get('HALF',0)) or None); print(n,'built',round(time.time()-t0,1),flush=True); P=[]
    for t in ts: t=(X.t0+X.t1)/2 if t is None else t; t0=time.time(); P.append(X.frame(t)); print(t,round(time.time()-t0,1),'s',flush=True)
    cv2.imwrite(out,np.vstack(P),[1,93]); return X
if __name__=='__main__': a=sys.argv; test(a[1],a[2],float(a[3]) if len(a)>3 else .4,[float(q) for q in a[4:]] or (None,))
