"""toys.py - the plush cast. Every toy is a set of rigid stuffed parts on joints, like a stop-motion puppet."""
from felt import *

class Puppet:
    """named joints + named parts. pose(head=(x,y,z), ...) sets angles in degrees"""
    def __init__(s,name,parent=None,loc=(0,0,0),rot=(0,0,0),scale=1.):
        s.name=name; s.root=joint(parent,loc,rot,name); s.root.scale=(scale,)*3; s.j=dict(root=s.root); s.p={}; s.rest={}
    def joint(s,k,parent='root',loc=(0,0,0),rot=(0,0,0)): s.j[k]=joint(s.j[parent],loc,rot,s.name+'_'+k); s.rest[k]=(tuple(loc),tuple(rot)); return s.j[k]
    def add(s,k,o): s.p[k]=o; return o
    def pose(s,**k):
        for a,v in k.items():
            o=s.j[a]; r=s.rest.get(a,((0,0,0),(0,0,0)))[1]; o.rotation_euler=[math.radians(x+y) for x,y in zip(v,r)]
        return s
    def shift(s,**k):
        for a,v in k.items(): o=s.j[a]; r=s.rest[a][0]; o.location=[x+y for x,y in zip(v,r)]
        return s
    def show(s,on=True):
        def go(o):
            o.hide_render=not on
            for c in o.children: go(c)
        go(s.root); return s

def bead(name,r,parent,loc,color='#0b0807',rough=.06): return ball(name,(r,r*.72,r),plastic(color,rough,.6),parent,loc,seg=28)
def seam(P,r,color,parent,name='seam',**k): return thread(name,P,r,mat('wool',color,scale=30.,bump=.3,tone=.3),parent,**k)
def cross(c,s,r,color,parent,rot=0.,n=(0,-1,0)):
    """a little X stitch lying on a surface with normal n"""
    n=np.asarray(n,float); n/=np.linalg.norm(n); u=np.cross([0,0,1.],n); u/=np.linalg.norm(u)+1e-9; v=np.cross(n,u); a=math.radians(rot); u,v=u*math.cos(a)+v*math.sin(a),v*math.cos(a)-u*math.sin(a); c=np.asarray(c,float)
    for k in (-1,1): p=[c-(u+v*k)*s,c-(u+v*k)*s*.5+n*r*1.2,c+n*r*1.8,c+(u+v*k)*s*.5+n*r*1.2,c+(u+v*k)*s]; thread('x',bez(p,12),r,mat('wool',color,scale=30.,bump=.3,tone=.3),parent)

def bear(parent=None,loc=(0,0,0),rot=(0,0,0),scale=1.,fur=1.,color='#c98d58',light='#f0d9b0',smile=False):
    """the accused: an old teddy bear with a sewn-up mouth"""
    B=Puppet('bear',parent,loc,rot,scale); C=color; dark=mix(color,'#1a0c05',.35); skin=mat('wool',dark,scale=8.); lite=mat('wool',light,scale=10.); F=lambda o,n,L,c=C,seed=0,**k: fluff(o,int(n*fur),L,.00030,c,seed,spread=.55,curl=.9,clump=.35,**k)
    hips=B.joint('hips'); 
    body=B.add('body',solid('body',sdf.blend(sdf.ellipsoid((.076,.068,.078),(0,0,.078)),sdf.ellipsoid((.056,.052,.060),(0,0,.142)),k=.03),skin,.004,hips)); F(body,15000,.0125,flow=(0,0,-.9),seed=1)
    B.joint('neck','hips',(0,0,.186)); head=B.joint('head','neck')
    h=B.add('head',solid('head',sdf.blend(sdf.ellipsoid((.090,.080,.078),(0,0,.062)),sdf.ellipsoid((.060,.040,.034),(0,-.040,.040)),k=.03),skin,.004,head))
    keep=lambda P:~((P[:,1]<-.060)&((P[:,0]/.043)**2+((P[:,2]-.040)/.034)**2<1)); F(h,17000,.0125,flow=lambda P:np.stack([P[:,0]*4,P[:,1]*0+.15,(P[:,2]-.06)*2-.35],1),keep=keep,seed=2)
    m=B.add('muzzle',ball('muzzle',(.043,.034,.033),lite,head,(0,-.066,.040),seg=36)); F(m,7000,.0055,light,3)
    B.add('nose',solid('nose',sdf.blend(sdf.ellipsoid((.0165,.008,.0085),(0,0,.002)),sdf.ellipsoid((.008,.007,.009),(0,0,-.005)),k=.006),mat('wool','#23120c',scale=26.,bump=.9),.0016,head,(0,-.0985,.055)))
    y=lambda x,z:-.066-.0345*math.sqrt(max(0,1-(x/.0435)**2-((z-.040)/.0335)**2))-.0022
    mouth=B.joint('mouth','head'); T='#2a140d'; seam([(0,y(0,z),z) for z in np.linspace(.047,.029,8)],.0011,T,mouth)
    up=(lambda x:.010*(abs(x)/.024)**1.7) if smile else (lambda x:0.); L=[(x,y(x,.029+up(x)),.029+up(x)) for x in np.linspace(-.026,.026,17)]; seam(bez(L,40),.0013,T,mouth)
    for x in (-.021,-.0105,0,.0105,.021): z=.029+up(x); cross((x,y(x,z)-.0002,z),.0036,.0008,T,mouth,rot=8*math.sin(x*400),n=(x*9,-1,-.15))
    for s in (-1,1):
        e=B.joint('eye'+'RL'[s>0],'head',(s*.036,-.0755,.079)); bead('eye',.0105,e,(0,0,0)); lid=B.joint('lid'+'RL'[s>0],'eye'+'RL'[s>0]); o=solid('lid',sdf.subtract(sdf.ellipsoid((.0135,.0115,.0135)),sdf.rounded_box((.03,.03,.03),0,(0,0,-.03)),k=.001),skin,.0011,lid,(0,.0005,0)); fluff(o,500,.004,.00022,C,9,spread=.5,flow=(0,0,-.5)); B.add('lid'+'RL'[s>0],o)
        a=B.joint('ear'+'RL'[s>0],'head',(s*.064,.004,.118),(0,s*32,0)); o=solid('ear',sdf.subtract(sdf.ellipsoid((.032,.0165,.034),(0,0,.018)),sdf.ellipsoid((.022,.012,.024),(0,-.018,.018)),k=.006),skin,.0026,a); F(o,3600,.0095,seed=5+s,keep=lambda P:~((P[:,1]<-.004)&((P[:,0]/.021)**2+((P[:,2]-.018)/.022)**2<1))); F(ball('earin',(.021,.004,.022),lite,a,(0,-.0075,.019),seg=20),900,.005,light,8)
        a=B.joint('arm'+'RL'[s>0],'hips',(s*.060,-.004,.158),(0,0,0)); u=solid('uparm',sdf.round_cone((0,0,0),(s*.012,0,-.052),.026,.025),skin,.0032,a); F(u,4200,.0115,flow=(0,0,-.9),seed=12+s)
        f=B.joint('fore'+'RL'[s>0],'arm'+'RL'[s>0],(s*.012,0,-.052)); u=solid('forearm',sdf.round_cone((0,0,0),(0,0,-.050),.025,.030),skin,.0032,f); F(u,5200,.0115,flow=(0,0,-.9),seed=14+s); o=ball('paw',(.019,.006,.021),lite,f,(0,-.026,-.056),seg=20); F(o,700,.004,light,16)
        l=B.joint('leg'+'RL'[s>0],'hips',(s*.046,-.030,.036),(0,0,s*14)); u=solid('leg',sdf.blend(sdf.round_cone((0,0,0),(0,-.080,-.002),.036,.031),sdf.ellipsoid((.032,.019,.038),(0,-.094,.008)),k=.012),skin,.0034,l); F(u,6500,.0115,flow=(0,-.5,-.5),seed=18+s,keep=lambda P:~((P[:,1]<-.106)&((P[:,0]/.024)**2+((P[:,2]-.008)/.029)**2<1))); o=ball('sole',(.0245,.006,.0295),lite,l,(0,-.1095,.008),seg=24); F(o,900,.004,light,20)
    # the old wound: a patch of cloth sewn on the belly
    P=[(x,-math.sqrt(max(0,1-(x/.079)**2-((z-.078)/.081)**2))*.071-.0035,z) for x,z in ((.012,.055),(.050,.060),(.046,.098),(.010,.094))]; c=np.mean(P,0)
    n=9; G=[]; 
    for i in range(n):
        for j in range(n):
            u,v=i/(n-1),j/(n-1); a=np.array(P[0])*(1-u)*(1-v)+np.array(P[1])*u*(1-v)+np.array(P[2])*u*v+np.array(P[3])*(1-u)*v; x,z=a[0],a[2]; G.append((x,-math.sqrt(max(0,1-(x/.079)**2-((z-.078)/.081)**2))*.071-.0085,z))
    o=mesh('patch',G,[(i*n+j,(i+1)*n+j,(i+1)*n+j+1,i*n+j+1) for i in range(n-1) for j in range(n-1)],mat('cloth','#4d6f8f',scale=14.),hips); q=o.modifiers.new('s','SOLIDIFY'); q.thickness=.0022
    for a,b in zip(P,P[1:]+P[:1]):
        for t in (.12,.37,.63,.88): p=np.array(a)*(1-t)+np.array(b)*t; d=(p-c); d/=np.linalg.norm(d); seam([p-d*.004+[0,-.0065,0],p+[0,-.0085,0],p+d*.0035+[0,-.0045,0]],.0008,'#e9dcc0',hips)
    return B
