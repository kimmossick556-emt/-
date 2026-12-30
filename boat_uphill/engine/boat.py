"""boat.py - the old wooden ferry boat, its boatman and the one stroke of the oar that never changes. Bow = +X, the water line is z=0, one stroke = 2 seconds = 48 pictures."""
from figure import *
STROKE=2.
def _strip(P,Q,n,th,bev=.006):
    """a plank between two edge lines P and Q (m points each), thickness th along the normals n, edges slightly rounded"""
    P,Q,n=[np.asarray(x,float) for x in (P,Q,n)]; w=(Q-P); L=np.linalg.norm(w,axis=1)[:,None]; w=w/(L+1e-9); b=np.minimum(bev,L*.3); R=[P+w*b,Q-w*b,Q-n*b,Q-n*(th-b),Q-w*b-n*th,P+w*b-n*th,P-n*(th-b),P-n*b]; V=np.stack(R,1).reshape(-1,3); m=len(P); I=np.arange(m-1)[:,None]*8; K=np.arange(8)[None]; F=np.stack([I+K,I+8+K,I+8+(K+1)%8,I+(K+1)%8],-1).reshape(-1,4); e=np.array([[0,7,6,5],[0,5,4,1],[1,4,3,2]]); return V,(np.concatenate([F,e,(e+(m-1)*8)[:,::-1]]),np.zeros((0,3),int))
def hull():
    """shape of the boat: for u 0 (stern) .. 1 (bow): x, half width at the bottom and at the rim, height of bottom and rim"""
    def f(u):
        u=np.asarray(u,float); x=-2.55+5.35*u; a=np.clip(1-((u-.42)/.62)**2,0,1); wb=.20+.29*a**.8; wt=.30+.40*a**.62; zb=-.13+.30*np.clip((u-.72)/.28,0,1)**2.0+.10*np.clip((.14-u)/.14,0,1)**1.6; zt=.36+.40*np.clip((u-.45)/.55,0,1)**2.1+.16*np.clip((.35-u)/.35,0,1)**1.8; return x,wb,wt,zb,zt
    return f
class Boat:
    def __init__(s,parent=None):
        s.root=joint(parent,name='boat'); s.b=joint(s.root,name='boatbody'); f=hull(); r=rng('boat'); u=np.linspace(0,1,64); x,wb,wt,zb,zt=f(u); old=[wood(c,axis='x',tone=.62,fine=.34,rough=.68,scale=.8,bump=.8,dirt=.55,key=i) for i,c in enumerate(('#7b6148','#6d5541','#83684d','#75604b'))]
        def side(g,v): y=g*(wb+(wt-wb)*v**.8); z=zb+(zt-zb)*v; return np.stack([x+v*(.10*np.clip((u-.9)/.1,0,1)-.12*np.clip((.1-u)/.1,0,1)),y,z],1)
        for g in (1,-1):
            E=[side(g,v) for v in (0,.345,.68,1.)]
            for i in range(3):
                P,Q=E[i],E[i+1]; t=np.gradient(P,axis=0); n=np.cross(t,Q-P)*(-g); n/=np.linalg.norm(n,axis=1)[:,None]+1e-9; o=n*(.010*i+.006*r.random()); P2=P+o-(Q-P)*.03; mesh(f'strake{g}{i}',*_strip(P2,Q+o,n,.034),old[(i+(g>0))%4],s.b)
            R=E[3]; mesh(f'rail{g}',*tube(None,R+np.array([0,g*.012,.012]),.034,seg=8,flat=.8),old[2],s.b)
            for k in range(9):      # ribs inside
                q=int(6+k*6.2); a=np.array([E[j][q] for j in range(4)]); a[:,1]-=g*.045; mesh('rib',*tube(None,bez(a,12),.022,seg=6),old[1],s.b)
            for i in range(3):      # nail heads
                for k in range(3,62,4): c=E[i][k]*.45+E[i+1][k]*.55; mesh('nail',*tube(None,[c+np.array([0,g*(.012*i+.014),0]),c+np.array([0,g*(.012*i+.004),0])],.009,seg=7),flat('#2a2420',.6),s.b)
        for i in range(4):      # bottom
            a,b=-1+i*.5,-.5+i*.5; P=np.stack([x,wb*a,zb],1); Q=np.stack([x,wb*b*.985,zb],1); mesh('floor',*_strip(P,Q,np.tile([0,0,-1.],(64,1)),.03),old[i],s.b)
        zi=np.maximum(zb+.05,.055); wi=wb+(wt-wb)*np.clip((zi-zb)/(zt-zb),0,1)**.8-.02
        for i in range(5):      # the dry floor inside
            a,b=-1+i*.4,-1+i*.4+.385; mesh('inner',*_strip(np.stack([x,wi*a,zi],1)[5:-3],np.stack([x,wi*b,zi],1)[5:-3],np.tile([0,0,1.],(56,1)),.02),wood('#7d6850',axis='x',tone=.4,fine=.24,rough=.75,scale=1.1,bump=.5,dirt=.5,key=i),s.b)
        for end in (0,-1):      # flat bow and stern plates, built from cross planks
            X,B,T,Z0,Z1=x[end],wb[end],wt[end],zb[end],zt[end]; m=3; lean=(.10 if end else -.12); g=1 if end else -1; X-=g*.035
            for j in range(m):
                v0,v1=j/m,(j+.965)/m; q=lambda v,y:(X+lean*v+g*.012*j,y*((B+(T-B)*v**.8)+.018),Z0+(Z1-Z0)*v+(.03 if v>.9 else 0)); yy=np.linspace(-1,1,9); mesh('plate',*_strip([q(v0,y) for y in yy],[q(v1,y) for y in yy],np.tile([-g,0,0.],(9,1)),.04),old[j],s.b)
        for X,e in ((-1.28,.10),(.55,.05),(1.95,.09)):      # cross beams that stick out a little
            i=np.argmin(abs(x-X)); w=wt[i]+e; z=zt[i]-.015; mesh('beam',*_strip([(X-.045,-w,z+.03),(X-.045,w,z+.03)],[(X+.045,-w,z+.03),(X+.045,w,z+.03)],np.tile([0,0,1.],(2,1)),.055),old[3],s.b)
        for i in range(5):      # the little deck he stands on
            X=-2.42+i*.215; j=np.argmin(abs(x-X)); w=(wb[j]+(wt[j]-wb[j])*.55)*.97; mesh('deck',*_strip([(X,-w,.235),(X,w,.235)],[(X+.205,-w,.235),(X+.205,w,.235)],np.tile([0,0,1.],(2,1)),.026),wood('#8a7156',axis='y',tone=.4,fine=.24,rough=.7,dirt=.35,key=i),s.b)
        s.pivot=Vector((-2.60,.05,.60)); mesh('pin',*tube(None,[(-2.60,.05,.40),(-2.60,.05,.70)],.024,seg=10),flat('#3a322b',.5),s.b); s.things(); s.oar(); s.man()
    def things(s):
        """a coil of rope, a basket, a rolled mat: what lies in such a boat"""
        a=np.linspace(0,2*np.pi*4.3,150); P=np.stack([.15*np.cos(a)*(1-a*.006)+1.62,.15*np.sin(a)*(1-a*.006)-.02,.03+a*.0105],1); mesh('rope',*tube(None,P,.019,seg=7),flat('#a08a66',.95,.1,noise=.3,scale=60),s.b)
        st=wood('#a5834f',axis='z',tone=.3,fine=.3,rough=.9,scale=6,key='basket')
        for i in range(9): z=.02+i*.032; r_=.155+.045*math.sin(i/8*2.2); t=np.linspace(0,2*np.pi,49)[:-1]; mesh('hoop',*tube(None,np.stack([-.32+r_*np.cos(t),.03+r_*np.sin(t),np.full(48,z)+.006*np.sin(t*12+i*np.pi)],1),.017,seg=6,closed=True),st,s.b)
        lathe('inside',[(.02,.02),(.15,.03),(.18,.27),(.17,.27)],flat('#2b2218',.95),s.b,loc=(-.32,.03,0)); mesh('mat',*tube(None,bez([(.35,-.20,.10),(.75,-.21,.105),(1.15,-.20,.10)],14),.062,seg=16),wood('#b79a62',axis='x',tone=.25,fine=.4,rough=.95,scale=7,key='mat'),s.b)
    def oar(s):
        """a long oar with a slight bend, its blade behind the boat"""
        s.o=joint(s.b,tuple(s.pivot),name='oar'); w=wood('#8f7450',axis='x',tone=.35,fine=.25,rough=.55,scale=1.4,key='oar'); s.o1=1.42; s.o2=2.75      # length before and behind the pin
        P=[(s.o1,0,.0),(.9,0,.012),(.0,0,.02),(-.8,0,-.005),(-1.45,0,-.045)]; mesh('shaft',*tube(None,bez(P,40),np.interp(np.linspace(0,1,41),[0,.15,.5,1],[.021,.025,.036,.034]),seg=12),w,s.o)
        a=np.linspace(0,1,30); c=np.stack([-1.05-a*(s.o2-1.05),0*a,-.02-.075*a],1); hw=np.interp(a,[0,.25,.6,.93,1],[.036,.060,.086,.088,.060]); th=np.interp(a,[0,.4,1],[.034,.024,.012]); m=14; t=np.arange(m)*2*np.pi/m; V=np.stack([np.repeat(c[:,0:1],m,1),hw[:,None]*np.cos(t),c[:,2:3]+th[:,None]*np.sin(t)],-1).reshape(-1,3); I=np.arange(29)[:,None]*m; K=np.arange(m)[None]; mesh('blade',V,(np.stack([I+K,I+(K+1)%m,I+m+(K+1)%m,I+m+K],-1).reshape(-1,4),np.array([[(29)*m,(29)*m+i,(29)*m+i+1] for i in range(1,m-1)])),w,s.o)
        t=np.linspace(0,2*np.pi*3.2,60); mesh('lash',*tube(None,np.stack([.02+t*.0045,.043*np.cos(t),.018+.043*np.sin(t)],1),.009,seg=6),flat('#8d7a5b',.95),s.o)
    def man(s):
        """the boatman: straw hat, white jacket, dark vest, wide trousers tied at the calf"""
        m=s.m=Figure('man',s.b,(-1.62,.33,.245),(0,0,0),hip=.79); white,vest,trs=[wood('#9c744c',c,wear=w,tone=.3,rough=.7,scale=1.3,key='m'+c) for c,w in (('#e9e2d2',.5),('#39475a',.75),('#c9bda4',.5))]; skin=wood('#a8754c',tone=.22,fine=.1,rough=.5,scale=1.4,key='skin'); S=sdf
        chest=S.blend(S.ellipsoid((.200,.142,.235),(0,.004,.27)),S.ellipsoid((.175,.140,.17),(0,.0,.10)),S.capsule((-.150,.004,.425),(.150,.004,.425),.070),k=.09); m.put('chest',chest,white); skirt=S.blend(S.round_cone((0,0,.12),(0,0,-.05),.150,.185),k=0.); m.put('hips',S.intersect(S.round_cone((0,.004,.16),(0,.010,-.16),.150,.196),S.rounded_box((.3,.3,.150),.0,(0,0,-.005)),k=.012),white)
        v=S.intersect(S.Offset(chest,.015),S.rounded_box((.3,.3,.215),.0,(0,0,.245)),k=.012); v=S.subtract(v,S.rounded_box((.040,.2,.30),.01,(0,-.2,.24)),k=.012)
        for g in (1,-1): v=S.subtract(v,S.sphere(.088,(g*.215,.0,.405)),k=.02)
        m.put('chest',v,vest); m.put('hips',S.ellipsoid((.168,.140,.13),(0,.01,-.03)),trs)
        m.put('up',S.round_cone((0,0,0),(0,0,-.262),.074,.066),white); m.put('fore',S.intersect(S.round_cone((0,0,.0),(0,.006,-.17),.064,.078),S.rounded_box((.2,.2,.135),0.,(0,0,-.03)),k=.006),white); m.put('fore',S.round_cone((0,0,-.10),(0,0,-.245),.043,.032),skin,.008,.03); 0
        m.put('hand',S.blend(S.rounded_box((.040,.030,.044),.020,(0,0,-.045)),S.capsule((.030,-.016,-.030),(.022,-.036,-.066),.013),k=.015),skin,.006,.022)
        m.put('thigh',S.round_cone((0,0,0),(0,0,-.37),.104,.098),trs); m.put('shin',S.round_cone((0,0,.0),(0,0,-.20),.097,.070),trs); m.put('shin',S.torus(.058,.014,(0,0,-.225)),vest,.008,.03); m.put('shin',S.round_cone((0,0,-.20),(0,0,-.36),.052,.036),skin,.008,.03); m.put('foot',S.blend(S.ellipsoid((.047,.115,.036),(0,-.052,-.022)),S.sphere(.042,(0,.012,-.012)),k=.03),wood('#a78a58',tone=.3,rough=.9,key='shoe'),.008,.03)
        m.put('neck',S.capsule((0,0,-.03),(0,0,.06),.048),skin,.008,.03); m.put('head',S.blend(S.ellipsoid((.088,.102,.118),(0,-.012,.105)),S.ellipsoid((.060,.055,.05),(0,-.055,.045)),S.capsule((0,-.108,.105),(0,-.122,.078),.014),k=.03),skin,.007,.028); m.put('head',S.ellipsoid((.096,.098,.075),(0,.016,.150)),wood('#3b3129','#4a4540',wear=.4,key='hair'),.008,.03)
        beard=S.blend(S.round_cone((0,-.086,.052),(0,-.110,-.060),.044,.016),S.capsule((-.040,-.076,.062),(.040,-.076,.062),.022),k=.02); m.put('head',beard,wood('#a8875f','#e4ded2',wear=.35,tone=.5,scale=2.2,key='beard'),.006,.024)
        for g in (1,-1): m.put('head',S.ellipsoid((.012,.022,.030),(g*.088,.0,.105)),skin,.006,.02); m.put('head',S.capsule((g*.018,-.103,.140),(g*.052,-.090,.136),.0085),wood('#a8875f','#e4ded2',wear=.2,key='brow'),.005,None); m.put('head',S.ellipsoid((.0095,.006,.0065),(g*.033,-.1045,.117)),flat('#1b1512',.35),.004,None)
        m.put('chest',S.blend(S.capsule((-.005,-.142,.27),(-.045,-.156,.10),.013),S.capsule((-.005,-.142,.27),(.030,-.158,.13),.013),S.sphere(.022,(-.005,-.146,.275)),k=.01),vest,.007,None)
        # hat: a wide cone of straw, laid ring by ring
        h=joint(m.head,(0,-.002,.190),(9,0,0),'hat'); s.hat=h; straw=Net('straw'); uv=straw.node('UVMap'); q=straw.noise(straw.node('Mapping',{0:uv,3:(90,5,1)}),1.,3.,.6); w=straw.noise(straw.node('Mapping',{0:uv,3:(6,3,1)}),1.,3.,.6); c=straw.mixc(q,lin('#8a6a35'),lin('#e0c284')); c=straw.mixc(straw.step(w,.35,.75,0,.55),c,lin('#a78447')); straw.set(Base_Color=c,Roughness=.85,Specular_IOR_Level=.15); straw.bump(q,.6,.004)
        n=17; R=np.linspace(.335,.006,n); prof=lambda r:.205*(1-(r/.335))**1.12-.012*np.sin(np.clip(r/.335,0,1)*np.pi)
        for i in range(n-1):
            r0,r1=R[i],R[i+1]*.985; a=np.linspace(0,2*np.pi,73); lip=.0055; P=[(r0,prof(r0)-lip*.4),(r0,prof(r0)+lip),(r1,prof(r1)+lip*.5),(r1,prof(r1)-lip*.6)]; V=np.array([(r*np.cos(t),r*np.sin(t),z) for r,z in P for t in a]); U=np.array([(t/(2*np.pi),i/n+j*.02) for j in range(4) for t in a]); K=np.arange(72)[None]; I=np.arange(4)[:,None]; F=np.stack([I*73+K,I*73+K+1,((I+1)%4)*73+K+1,((I+1)%4)*73+K],-1).reshape(-1,4); mesh('ring',V,(F,),straw.m,h,uv=U)
        s.white,s.vest,s.trs,s.skin=white,vest,trs,skin
    def stroke(s,t,calm=1.):
        """time in seconds. He stands on the far side of the oar and faces it, half turned to the bow: pushes the handle away (toward us) and draws it back; the boat gives way a little. t=0: the blade dips"""
        p=2*math.pi*t/STROKE; c,sn=math.cos(p),math.sin(p); s.b.location=(.034*math.sin(p+.9),.022*math.sin(p-1.2),.012*math.sin(2*p)*calm); s.b.rotation_euler=(math.radians(1.6*math.sin(p-.5)),math.radians(-.55*math.sin(p+.4)),math.radians(-1.5*math.sin(p-.8)))
        H=Vector((-1.30+.055*c,-.10-.35*sn,1.235-.055*sn+.03*math.cos(2*p))); d=(H-s.pivot).normalized(); s.o.rotation_mode='QUATERNION'; e=Vector((0,0,1)); yy=e.cross(d).normalized(); z=d.cross(yy); s.o.rotation_quaternion=Matrix((d,yy,z)).transposed().to_quaternion()@Quaternion((1,0,0),math.radians(-44*c))
        g1=s.pivot+d*(s.o1-.06); g2=s.pivot+d*(s.o1-.36); m=s.m; yaw=30; a=math.radians(yaw); m.root.rotation_euler=(0,0,a); push=.5+.5*sn       # push: 0 drawn back .. 1 pushed out
        w=m.root.location; loc=Vector((-.015+.05*push,.10-.21*push,-.045-.030*math.cos(2*p)*.6-.03*push)); q=Matrix.Rotation(-a,3,'Z')@loc; m.trunk((q.x,q.y,q.z),hips=(3+13*push,2-4*push,-4+6*push),chest=(1+17*push,3-6*push,-7+12*push),neck=(-2-6*push,0,3-4*push),head=(5-9*push,2-4*push,8-6*push))
        bpy.context.view_layer.update(); I=m.chest.matrix_world.inverted()@s.b.matrix_world; R=I.to_3x3(); m.arm('L',I@g1,(.75,.15,-.75),hand=R@Vector((.35,-.75,-.45))); m.arm('R',I@g2,(-.75,.15,-.75),hand=R@Vector((.15,-.8,-.45)))
        m.leg('L',(.165,-.235,.060),pole=(.35,-1,.1),toe=16); m.leg('R',(-.135,.135,.060),pole=(-.45,-1,.1),toe=26); s.tip=s.pivot-d*s.o2; s.dip=s.pivot-d*(s.pivot.z/max(.05,d.z)); return s
