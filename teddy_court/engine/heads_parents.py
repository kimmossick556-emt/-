"""heads_parents.py - the heads of father and mother, from the same workshop as the girl's head (heads_a.py): the same needle-felted skin, bead eyes, lids, lips, down and yarn, only other measures.
    F=father(father_head); F.head.face('U',mood=.2); F.head.glasses(tilt=9,slip=.4)      M=mother(mother_head); M.head.face('E',lids=(.1,.1),smirk=.6)
They have the child's nose and the distance of her eyes; what makes them grown-up is the longer face, the bridge of the nose, the chin, the folds and the shade under the eyes."""
from heads_a import *
import heads_a, importlib.util
from scipy.interpolate import CubicSpline

# ================= the workshop of the girl with other measures =================
def _workshop(name,wide=1.,high=1.,**measures):
    """a second copy of heads_a.py with other measures (metres, see the first lines there): all its functions then make a grown-up face. wide, high: size of the mouth compared with the child's"""
    q=importlib.util.spec_from_file_location(name,heads_a.__file__); m=importlib.util.module_from_spec(q); q.loader.exec_module(m); m.CROOKED=0.
    def lips(mouth='M',open=1.,mood=0.):
        L,out,jaw=heads_a.lips(mouth,open,mood); x=L[:,0]/np.abs(L[:,0]).max(); c=m.CROOKED; L=L*[wide,high]; L[:,1]+=.0030*abs(c)*(np.clip(x*np.sign(c),0,1)**1.7-.18); return L,out*1.15,jaw*1.25
    wool=m.painted; m.painted=lambda *a,hint=None,**k:wool(*a,hint=hint or m.SKIN,**k)      # hint: the colour in the preview
    m.lips=lips; vars(m).update(measures); return m
FA=_workshop('heads_father',1.22,1.06,EZ=.1520,ER=.0101,MZ=.0830,MR=.0360,NZ=.1140,SKIN='#dcad8a',BLUSH='#c9705c',LIP='#a35a50',HAIR='#151316')
MA=_workshop('heads_mother',1.14,1.06,EZ=.1450,ER=.0102,MZ=.0820,MR=.0340,NZ=.1110,SKIN='#e7be9f',BLUSH='#d0705f',LIP='#a8564f',HAIR='#33211a')
_l=lambda c:np.array(lin(c))

class Skull(sdf.SDF):
    """a grown-up head: soft pieces (core) with the child's button nose at the end of a longer bridge, bags under the eyes, a fold from the nose to the corners of the mouth, and the unevenness of a thing made by hand"""
    def __init__(s,A,core,tip=(.0100,.0094,.0086),bridge=(.0050,.0076),out=.0065,bag=.0014,fold=.0011,seed=11):
        s.A,s.base,s.bag,s.fold,s.seed=A,core,bag,fold,seed; y=lambda z:s._face(z); n=A.NZ
        s.nose=sdf.blend(sdf.round_cone((0,y(A.EZ+.002)+bridge[0]*.35,A.EZ+.002),(0,y(n)-out*.55,n+.005),*bridge),sdf.ellipsoid(tip,(.0006,y(n)-out,n)),k=.008)
        Q=np.array([(.0150,n+.001),(.0205,n-.0055),(.0250,n-.0140),(.0275,A.MZ+.0100),(.0285,A.MZ+.0010)]); t=np.linspace(0,4,17); s.line=np.stack([np.interp(t,range(5),Q[:,k]) for k in (0,1)],1)
    deep=.0018      # how much the brow stands out over the eye, compared with the child
    def _face(s,z):
        a,b=-.17,0.
        for _ in range(20): m=(a+b)/2; a,b=(m,b) if s.base.distance(np.array([[0,m,z]]))[0]>0 else (a,m)
        return a
    def bounds(s): return np.array([-.15,-.15,-.01]),np.array([.15,.15,.33])
    def crease(s,x,z):
        """the fold from the nose to the corner of the mouth: 1 = in the fold, below 0 = the cheek beside it"""
        x=np.abs(x); m=np.min(np.hypot(x[:,None]-s.line[:,0],z[:,None]-s.line[:,1]),1); return np.exp(-(m/.0050)**2)-.5*np.exp(-((m-.0085)/.0060)**2)*(x>np.interp(z,s.line[::-1,1],s.line[::-1,0]))
    def distance(s,p):
        A=s.A; x,z=p[:,0],p[:,2]; d=sdf.smin_mix(s.base.distance(p),s.nose.distance(p),.012)[0]-.0009*waves(p,.060,s.seed)-.0004*waves(p,.021,s.seed+1); i=np.flatnonzero(p[:,1]<-.02)
        if len(i):
            x,z=x[i],z[i]; g=np.zeros(len(i))
            for k in (-1,1): r=np.hypot(x-k*A.EX,z-A.EZ)+1e-9; low=step(.10,.80,(A.EZ-z)/r); g-=(.0010+s.deep*step(-.2,.7,(z-A.EZ)/r))*np.exp(-((r-.0180)/.0085)**2)+s.bag*low*np.exp(-((r-.0182)/.0046)**2)-s.bag*.45*low*np.exp(-((r-.0262)/.0045)**2)
            g+=s.fold*s.crease(x,z)+.0007*np.exp(-((z-A.MZ+.0165)/.0040)**2-(x/.016)**2); d[i]+=g      # the last one: the hollow between lower lip and chin
        return d
def _pair(r,c,k=1.): e=sdf.ellipsoid; return e(r,c),e(tuple(a*k for a in r),(-c[0],c[1],c[2]))

class Adult:
    """what father and mother have in common; mixed with the class of the girl from their own workshop"""
    calm=dict(lids=(.12,.12),brow=((0.,0.),(0.,0.)),mood=0.)      # the face at rest: this is added to what face() gets
    def __init__(s,name,parent,loc,rot,fuzz,neck):
        Puppet.__init__(s,name,parent,loc,rot); s.neck=parent is None if neck is None else neck; s.f=s.skull(); s.fuzz=[]; s._front(); s._skin(fuzz); s._edgehair(fuzz); s._beard(fuzz); s._inside(); s._eyes(fuzz); s._tears(); s._ears(fuzz); s._hair(fuzz); s._extra(); s.face()
    down=.50      # part of the child's down
    def _skin(s,fuzz):
        """the skin of the girl with less down: none under the hair, where it would only cost time, and little where a man shaves"""
        F=s.A.Fuzz; s.A.Fuzz=lambda name,V,T,col,n,L,r,parent,seed=0,dens=1.,**k:F(name.replace('girl',s.name),V,T,col,n,L,r,parent,seed,dens*(1-s._scalp(V))*(1-.6*s._chin(V)),**k)
        try: super()._skin(fuzz*s.down)
        finally: s.A.Fuzz=F
    def _chin(s,P): return np.zeros(len(P))
    def _beard(s,fuzz): pass
    def _extra(s): pass
    def _to_skin(s,C,R,h=0.):
        """where the rays from C in the directions R leave the head, h metres above the skin"""
        f=lambda t:s.f.distance(C+R*t[:,None])-h; a,b=np.full(len(R),.03),np.full(len(R),.20); u,v=f(a),f(b); m=a
        for _ in range(7): m=np.clip((a*v-b*u)/(v-u),.03,.20); w=f(m); i=w<0; a,u,b,v=np.where(i,m,a),np.where(i,w,u*.5),np.where(i,b,m),np.where(i,v*.5,w)      # regula falsi
        return C+R*m[:,None]
    def _up(s,P,e=.0006): f=s.f.distance; d=np.eye(3)*e; return unit(np.stack([f(P+d[k])-f(P-d[k]) for k in range(3)],1))
    def _scalp(s,P):
        """0 = skin, 1 = under the hair; s.line: angle (0 = front, 90 = left) and height of the hairline"""
        a=np.degrees(np.arctan2(P[:,0],-P[:,1]+.006)); return step(-.004,.005,P[:,2]-s.under-np.interp(a,*s.line)+.004*waves(P,.013,33))
    under=0.      # how far behind the hairline the dark wool begins
    # ---- the eyes: a little narrower than the child's, the opening longer than high
    def _edge(s,mu,close,slant,sx,low):
        E=s.A.ER; R=E+.0025; w=E*1.10; x=R*np.sin(mu); q=np.clip(1-np.abs(x/w)**2.3,0,1)**.62; top=-52+15*np.clip(close,0,1) if low else 30-68*close; z=-.0008+(R*math.sin(math.radians(top))+.0008)*q-(0 if low else slant*sx*.0034*x/w*q**.5); return np.degrees(np.arcsin(np.clip(z/(R*np.cos(mu)),-1,1)))
    def _lid(s,e,close,slant=0.,flat=None,off=(0.,0.),low=False):
        V,F=super()._lid(e,close,slant,s.A.EF if flat is None else flat,off,low)
        if not low: e['tip']=V.reshape(-1,s.A.NL,3)[17]
        return V,F
    def _lash(s,e,close,slant=0.,flat=None,off=(0.,0.)):      # rides on the edge of the upper lid, so that a closed eye keeps its dark line
        return thread(None,e['tip'][3:-3]+[0,.0002,-.0006-.0004*np.clip(close,0,1)],.00072+.00024*np.clip(close,0,1),None,ply=2,seg=5,n=40)
    brow_=dict(half=.0145,r=.0013,arch=.0024,high=.0265,ply=2)
    def _brow(s,sx,up,ang):
        b=s.brow_; t=np.linspace(-1,1,15); x=t*b['half']; z=b['arch']*(1-t*t)*(1+.35*up)-.0006*t; a=math.radians(-20*ang-3); X,Z=x*math.cos(a)-z*math.sin(a),x*math.sin(a)+z*math.cos(a); h=.0010-.0026*np.abs(t)**8; return thread(None,s._on(sx*(s.A.EX+.0010+X),s.A.EZ+b['high']+.0070*up+Z,h),b['r'],None,ply=b['ply'],seg=6,n=56)
    # ---- mouth and ears
    def _shape(s,mouth='M',open=1.,mood=0.,blush=.5):
        V,C=super()._shape(mouth,open,mood,blush); k=max(0,mood)+{'E':.25,'I':.35}.get(mouth,0)*min(1,open)
        if k>0: i=np.flatnonzero((V[:,1]<-.05)&(np.abs(V[:,2]-.10)<.05)); V[i,1]+=.0015*k*s.f.crease(V[i,0],V[i,2])      # whoever smiles gets deeper folds beside the mouth
        return V,C
    def _inside(s):
        """a full row of felt teeth and the tongue"""
        A=s.A; s.joint('teeth'); s.joint('tongue'); w=mat('wool','#ece2d0',scale=22.,bump=.3,tone=.16)
        for i,(x,rx,rz,dz) in enumerate(((.0038,.0037,.0050,0.),(.0107,.0031,.0044,.0004),(.0167,.0029,.0042,.0004),(.0222,.0026,.0036,.0010))):
            for g in (-1,1): X=g*x+.0004; s.add(f'tooth{g*(i+1)}',ball('tooth',(rx,.0018,rz),w,s.j['teeth'],(X,s._y(X,A.MZ)+.0064+X*X*9,A.MZ+rz+dz),(0,0,math.degrees(X*14)),seg=18,power=.55))
        s.add('tongue',solid('tongue',sdf.blend(sdf.ellipsoid((.0075,.0130,.0052),(.0052,.014,0)),sdf.ellipsoid((.0075,.0130,.0052),(-.0052,.014,0)),k=.004),mat('wool','#8c5552',scale=16.,bump=.5),.0016,s.j['tongue'],(0,s._y(0,A.MZ),A.MZ)))
    ear_=dict(y=.012,z=.1360,size=1.22,out=(20,25))
    def _ears(s,fuzz):
        b=s.ear_; A=s.A; e=sdf.ellipsoid; n=sdf.blend(sdf.subtract(sdf.blend(e((.0058,.0148,.0185),(0,0,.002)),e((.0052,.0085,.0090),(0,-.0045,-.0155)),k=.008),e((.0062,.0088,.0125),(.0062,-.0015,.0020)),k=.004),e((.0036,.0042,.0050),(.0012,-.0120,-.0020)),k=.004); d=meshing.mesh_sdf(n,cell=.0019); s.ear={}
        for k,g,o_ in (('L',1,b['out'][0]),('R',-1,b['out'][1])):
            c=s._to_skin(np.array([0,b['y'],b['z']]),np.array([[g*1.,0,0]]))[0]+[g*.0035,0,0]; V=d.vertices*[g,1,1]*b['size']*[1,.98,1.06]; T=d.tris if g>0 else d.tris[:,::-1]; j=s.joint('ear'+k,'root',tuple(c),(-9,0,-g*o_)); s.ear[k]=c; P=V+c
            C=blendc(s._tone(P,.0,False),_l(A.BLUSH),np.clip(.22+.20*waves(P,.02,5)+.25*step(.004,-.002,d.vertices[:,0]),0,.55)); o=s.add('ear'+k,mesh('ear',V,(T,),A.painted(),j)); paint(o,C); s.add('earfuzz'+k,A.Fuzz('earfuzz',V,T,C,int(800*fuzz),.0032,.00007,j,51+g,lift=.8,spread=.6).o)
        if not s.neck: return      # the body has its own
        n=sdf.round_cone((0,.010,.045),(0,.008,-.030),.046,.043); d=meshing.mesh_sdf(n,cell=.005); V,T=d.vertices,d.tris; C=s._tone(V+[0,0,-.03],0.,False); o=s.add('neck',mesh('neck',V,(T,),A.painted(),s.root)); paint(o,C); s.add('neckfuzz',A.Fuzz('neckfuzz',V,T,C,int(900*fuzz),.0040,.00007,s.root,61,dens=(V[:,2]<.03)*1.,lift=.7,spread=.7).o)
    # ---- yarn
    def _yarn(s,P,r,col,fuzz,n,ends,weight=None):
        s.strand,s.strand_r=P,r; s.add('hair',s.A.yarns(s.name+'_hair',P,r,col,s.root)); s.strays=s.A.Strays(s.name+'_strays',P,r,col*1.1,int(n*fuzz),.0070,.00010,s.root,78,ends=ends,weight=weight); s.add('strays',s.strays.o); s._h=dict(dx=0.,dy=0.)
    combed=staticmethod(lambda P:np.array([0,-.2,-1.]))      # where the hair at the hairline points
    def _edgehair(s,fuzz,n=900):
        """fine short hair along the hairline, so that the yarn does not begin like a cap"""
        V=s.V0; a=np.degrees(np.arctan2(V[:,0],-V[:,1]+.006)); d=(V[:,2]-np.interp(a,*s.line))*np.where(np.abs(np.abs(a)-86)<16,3.,1.); f=s.A.Fuzz(s.name+'_edgehair',V,s.T,np.tile(_l(s.A.HAIR),(len(V),1)),int(n*fuzz),.0125,.00011,s.root,9,np.exp(-((d-.0005)/.0042)**2)*(np.arange(len(V))>s.nin+NB),lift=.25,spread=.16,curl=.35,flow=s.combed,pts=5,clump=.1,vary=.6); f.paint=lambda col:None; s.fuzz.append(f)
    def _shades(s,q,n,light): k=q.random((n,1)); return _l(s.A.HAIR)*(1-k)+_l(light)*k
    def _hang(s):
        P=s.strand; h=s._h; w=s.loose[:,None]*np.linspace(0,1,P.shape[1])[None]**1.5; dx,dy=h['dx'],h['dy']; P=P+np.stack([w*dx,w*dy,w*(dx*dx+dy*dy)/.16],-1); need=np.minimum(np.linspace(0,8,P.shape[1]),1)[None]*(s.strand_r[:,None]+.0004); i=np.flatnonzero(s.loose>0)
        if len(i): Q=P[i]; d=s.f.distance(Q.reshape(-1,3)).reshape(Q.shape[:2]); P[i]=Q+unit(Q-[0,.004,.15])*np.maximum(0,need[i]-d)[...,None]
        return P
    def _bare(s): pass
    def hair(s,wild=0.,flat=None): return s      # only the girl's hair changes; here so that all heads can be called alike
    # ---- acting
    def face(s,mouth='M',open=1.,mood=0.,lids=(0.,0.),brow=(0.,0.),gaze=(0.,0.),tear=0.,blush=.35,smirk=0.):
        """the whole expression at once, as with the girl; whatever is left out goes back to the face at rest, which is a little tired by itself.
        mouth: 'M' closed, 'A' (ㅏ), 'E' (ㅐ ㅔ ㅚ), 'I' (ㅣ ㅡ), 'O' (ㅗ ㅓ), 'U' (ㅜ); open: 0 lips closed in the width of that vowel, 1 normal, 1.2 loud;
        mood: -1 corners down .. 0 .. 1 a very small smile; smirk: -1..1, one corner of the mouth goes up alone, + = the left one;
        lids: (left eye, right eye), -.3 wide open, 0 at rest, .5 half closed, 1 closed; brow: (raise, angle), each -1..1; angle 1 = inner ends up (worried), -1 = inner ends down (strict); or ((raise, angle) left, (raise, angle) right);
        gaze: (side, up), each -1..1, side 1 = to the own left; tear: as with the girl; blush: 0 pale .. .35 normal .. 1 ashamed. returns the head"""
        now=dict(mouth=mouth,open=open,mood=mood,lids=lids,brow=brow,gaze=gaze,tear=tear,blush=blush,smirk=smirk); c=s.calm; s.A.CROOKED=smirk+c.get('smirk',0.); l=[v+b*(1-v)**2 if v>0 else b*(1+max(v,-.3)/.3)+v for v,b in zip(lids,c['lids'])]; br=brow if hasattr(brow[0],'__len__') else (brow,brow)
        super().face(mouth,open,min(1,mood+c['mood']),l,tuple((u+a,v+b) for (u,v),(a,b) in zip(br,c['brow'])),gaze,tear,blush); s._now=now
        for k,o in (('teeth','tooth1'),('tongue','tongue')):
            if s.p[o].hide_render: s.shift(**{k:(0,.030,0)})      # really away: the show() of a body brings all parts back
        return s

# ================= the father =================
class Father(Adult,FA.Girl):
    """see father_head()"""
    A=FA; calm=dict(lids=(.17,.15),brow=((.05,.30),(.10,.34)),mood=-.05); brow_=dict(half=.0160,r=.0017,arch=.0020,high=.0270,ply=3); ear_=dict(y=.012,z=.1370,size=1.24,out=(22,28))
    line=([-180,-150,-130,-112,-98,-88,-80,-72,-62,-48,-34,-20,0,20,34,48,62,72,80,88,98,112,130,150,180],[.060,.066,.086,.118,.150,.150,.126,.150,.196,.222,.247,.249,.241,.249,.247,.222,.196,.150,.126,.150,.150,.118,.086,.066,.060])
    def skull(s):
        e=sdf.ellipsoid; B=sdf.blend; a=B(e((.1165,.1185,.110),(0,.006,.198)),e((.104,.098,.088),(0,-.010,.126)),k=.050); a=B(a,e((.081,.080,.046),(0,-.024,.066)),k=.046); a=B(a,*_pair((.034,.044,.034),(.052,-.016,.064),1.03),k=.034); a=B(a,*_pair((.038,.040,.030),(.060,-.050,.114),1.02),k=.038); a=B(a,e((.064,.016,.012),(0,-.0965,.1775)),k=.024); a=B(a,e((.034,.023,.026),(.0008,-.0800,.0365)),k=.040); a=B(a,e((.058,.054,.044),(0,.014,.056)),k=.030); return Skull(s.A,a,(.0110,.0102,.0094),(.0054,.0084),.0104,.0012,.0007,11)
    def _chin(s,P):
        """0..1: where the beard would grow"""
        x,y,z=np.abs(P[:,0]),P[:,1],P[:,2]; A=s.A; j=step(.106,.066,z+.25*np.maximum(0,.050-x))*step(.045,.010,y)*step(-.002,.012,z); u=np.exp(-(((x-.004)/.021)**4))*step(A.MZ+.003,A.MZ+.008,z)*step(A.NZ-.007,A.NZ-.014,z)*(y<-.05); side=step(.074,.088,x)*step(.140,.120,z)*step(.02,-.005,y)*step(-.045,-.025,y); lips_=1-np.exp(-((x/.026)**4+((z-A.MZ)/.0065)**4)); return np.clip(np.maximum(np.maximum(j,u),.35*side)*lips_,0,1)
    def _tone(s,P,blush=.5,hair=True):
        A=s.A; C=np.tile(_l(A.SKIN),(len(P),1))*(1+.05*waves(P,.030,21))[:,None]; b=sum(bump(P,(k*.062,-.080,.1130),(.024,.05,.018)) for k in (-1,1)); b=np.clip(b*(1+.35*waves(P,.012,22)),0,1)*blush*.75; b=b+(.20+.45*blush)*bump(P,(0,s._y(0,A.NZ)-.006,A.NZ),.0125)+.10*blush*bump(P,(0,-.105,.036),.016); C=blendc(C,_l(A.BLUSH),np.clip(b,0,.8))
        C=blendc(C,_l('#7b6a62'),.32*s._chin(P)*np.clip(.9+.2*waves(P,.017,23),0,1.1)); t=sum(bump(P,(k*(A.EX-.002),-.100,A.EZ-.0170),(.0165,.03,.0075)) for k in (-1,1)); C=blendc(C,_l('#96645f'),.46*np.clip(t,0,1)); return blendc(C,_l(A.HAIR),s._scalp(P)) if hair else C
    def _beard(s,fuzz):
        V=s.V0; T=s.T; f=s.A.Fuzz('father_stubble',V,T,np.tile(_l('#241d1b'),(len(V),1)),int(6400*fuzz),.0024,.00012,s.root,5,s._chin(V)*(np.arange(len(V))>s.nin+NB),lift=1.,spread=.50,curl=.3,flow=lambda P:np.array([0,-.1,-.7]),pts=3,clump=0,vary=.5); f.paint=lambda col:None; s.fuzz.append(f)
    def _hair(s,fuzz,n=2150):
        """short yarn hair, slept on: it turns out of a whorl, falls over the forehead to his left, and stands up where the pillow was"""
        q=np.random.default_rng(31); C=np.array([0,.008,.185]); i=np.arange(n)+.5; ct=1-2*i/n; ph=i*2.399963; R=np.stack([np.sqrt(1-ct*ct)*np.cos(ph),np.sqrt(1-ct*ct)*np.sin(ph),ct],1); R=unit(R+q.normal(0,.016,R.shape)); P=s._to_skin(C,R,-.0010); k=(s._scalp(P)>.62)&np.all([np.linalg.norm((P-c)/[.03,.017,.024],axis=1)>1 for c in s.ear.values()],0); P,R=P[k],R[k]; n=len(P); az=np.degrees(np.arctan2(R[:,0],-R[:,1]))
        w=unit(np.array([-.20,.45,.87])); nc=95; cc=unit(q.normal(size=(nc,3))+[0,.2,.5]); cl=np.argmax(R@cc.T,1); cj=q.normal(size=(nc,4)); L=np.interp(R[:,2],[-.75,-.3,.15,.6,1],[.024,.030,.040,.056,.060])*q.uniform(.80,1.15,n); ear=np.exp(-((np.abs(az)-92)/24)**4); L=np.where(ear>.4,np.minimum(L,np.maximum(.010,(P[:,2]-.166)*1.05)),L); K=15; dl=L/(K-1); r=.00182*q.uniform(.86,1.14,n); H=.0045+.0050*q.random(n)+.0022*np.clip(cj[cl,1],-1.2,2); X=[P]
        for k in range(1,K):
            u=k/(K-1); p=X[-1]; N=s._up(p); d=s.f.distance(p); t=unit(R*(R@w)[:,None]-w); b=math.radians(24); t=t*math.cos(b)+np.cross(R,t)*math.sin(b); front=step(.05,.55,-R[:,1])*step(.10,.45,R[:,2]); t=t+front[:,None]*np.array([.62,-.25,0])+(1-front)[:,None]*np.array([0,.10,-.35])*step(.75,.2,R[:,2])[:,None]; g=np.radians(cj[cl,0]*17+q.normal(0,3.,n)*(k==1)); t=unit(t-N*(t*N).sum(1,keepdims=True)); t=t*np.cos(g)[:,None]+np.cross(N,t)*np.sin(g)[:,None]; t[:,2]-=.35*u*u
            want=r+.0004+H*np.sin(min(1,u*1.25)*np.pi/2)*(1-.35*u*u); X.append(p+dl[:,None]*unit(unit(t-N*(t*N).sum(1,keepdims=True))+N*np.clip((want-d)/dl,-.7,.95)[:,None]))
        P=np.stack(X,1)
        for a,po,size,D,arch,k_,long in ((160,27,21,(.45,.25,1.),(.75,.25,-.85),1.,1.22),(-120,50,14,(-.85,.25,.70),(-.25,.10,-.30),.95,1.05),(28,22,10,(.5,-.35,.95),(.75,-.35,-.6),.85,1.),(104,62,9,(.75,.45,.10),(.1,.1,.35),.6,.9)):      # tufts: where on the skull (angle, distance from the top), how big, where they point, how they bend, how long
            c=unit(np.array([math.sin(math.radians(po))*math.sin(math.radians(a)),-math.sin(math.radians(po))*math.cos(math.radians(a)),math.cos(math.radians(po))])); g=k_*np.exp(-(np.degrees(np.arccos(np.clip(R@c,-1,1)))/size)**6)*q.uniform(.75,1,n)*(q.random(n)>.30); T=np.diff(P,axis=1); l=np.linalg.norm(T,axis=2,keepdims=True); u=np.linspace(0,1,K-1)[None,:,None]; to=unit(np.array(D))+np.array(arch)*u*u*1.2-(R-c*(R@c)[:,None])[:,None]*(1-u)*1.5+q.normal(0,.13,(n,1,3)); w_=g[:,None,None]*step(-.05,.22,u); T=unit(unit(T)*(1-w_)+unit(to)*w_)*l*(1+(long-1)*g[:,None,None]); P=np.concatenate([P[:,:1],P[:,:1]+np.cumsum(T,1)],1)
        P=P+(np.sin(np.linspace(0,1,K)[None]*q.uniform(3,8,(n,1))+q.uniform(0,6.28,(n,1)))[...,None]*q.normal(0,.0010,(n,1,3)))*np.linspace(0,1,K)[None,:,None]; need=np.minimum(np.linspace(0,4,K),1)[None]*(r[:,None]+.0004)
        for _ in range(2): d=s.f.distance(P.reshape(-1,3)).reshape(n,K); P=P+unit(P-[0,.004,.15])*np.maximum(0,need-d)[...,None]
        s.loose=np.zeros(n); s._yarn(P,r,s._shades(q,n,'#26232a'),fuzz,3400,3)
    # ---- the glasses
    def _extra(s):
        A=s.A; m=_wire(); g=s.joint('glasses','root',(0,s._y(0,A.EZ-.004)-.0045,A.EZ-.004)); O=np.array(s.rest['glasses'][0]); R=.0272; X=A.EX+.0004; Z=A.EZ-.0035; a=np.linspace(0,2*np.pi,57)[:-1]; s.arm={}
        Y=min(min(float(np.min(s._y(k*X+(R+.001)*np.cos(a),Z+(R+.001)*np.sin(a)))) for k in (-1,1))-.0035,float(s._y(A.EX,A.EZ))-.0125)      # as near to the face as the cheeks and the lids allow
        for k,f in (('L',1),('R',-1)):
            c=np.array([f*X,Y,Z])-O; M=sdf.euler_matrix((-5,0,f*7)); s.add('hoop'+k,tube('hoop',c+np.stack([R*np.cos(a),0*a,R*np.sin(a)],1)@M.T,.00105,m,g,seg=8,closed=True))
            r=np.linspace(0,1,9)[1:]; n=28; V=np.array([(0,-1,0)]+[(q*math.cos(w),q*q-1,q*math.sin(w)) for q in r for w in a[::2]]); F=[(0,1+i,1+(i+1)%n) for i in range(n)]+[(1+j*n+i,1+(j+1)*n+i,1+(j+1)*n+(i+1)%n,1+j*n+(i+1)%n) for j in range(7) for i in range(n)]; o=s.add('lens'+k,mesh('lens',c+V*[R*.985,.0035,R*.985]@M.T,F,_clear(),g)); o.visible_shadow=False; comb_=o.data.attributes.new('nrm','FLOAT_VECTOR','POINT'); comb_.data.foreach_set('vector',(unit(V*[1.4,0,1.4]-[0,1,0])@M.T).astype(np.float32).ravel())      # it mirrors like a small ball: a lamp leaves a dot, not a window
            h=c+np.array([f*(R+.0010),0,.0050])@M.T; j=s.joint('arm'+k,'glasses',tuple(h)); s.add('hinge'+k,tube('hinge',[(0,.0006,-.0024),(0,.0006,.0024)],.0015,m,j,seg=8)); E=s.ear[k]+[f*.0030,-.004,.0235]; e=E-O-h; s.arm[k]=(h,e); P=bez([h+O,h+O+e*.35,h+O+e*.75,E,E+[-f*.0010,.0130,-.0040],E+[-f*.0030,.0200,-.0160]],40)
            for _ in range(4): P[1:,0]+=f*np.maximum(0,.0040-s.f.distance(P[1:]))*1.3; P[1:-1]=(P[:-2]+2*P[1:-1]+P[2:])/4      # round the temples, not through them
            s.add('arm'+k,tube('arm',P-O-h,.00100,m,j,seg=7))
        b=Y-O[1]; z=Z-O[2]; x=X-R; s.add('bridge',tube('bridge',bez([(-x,b,z+.0058),(-x*.60,b+.0010,z+.0100),(0,float(s._y(0,A.EZ+.0080))-O[1]-.0014,z+.0116),(x*.60,b+.0010,z+.0100),(x,b,z+.0058)],36),.00100,m,g,seg=8))
        s.glasses()
    def glasses(s,tilt=0.,slip=0.):
        """how the glasses sit: tilt in degrees (+ = the left lens hangs lower), useful up to 14; slip 0..1: slid down the nose. The arms stay near the ears; on the higher side the arm has left its ear a little"""
        z=s.A.EZ+.0080; s.shift(glasses=(.0012*tilt/10,float(s._y(0,z-.0230*slip)-s._y(0,z))-.0010*slip-.00016*abs(tilt),-.0230*slip)); s.pose(glasses=(5*slip,tilt,tilt*.18)); g=s.j['glasses']; M=np.array(Euler(g.rotation_euler).to_matrix()); d=np.array(g.location)-np.array(s.rest['glasses'][0])
        for k,(h,e) in s.arm.items(): up=.0008*max(0.,-tilt if k=='L' else tilt); v=M.T@(h+e+[0,0,up]-M@h-d); s.j['arm'+k].rotation_euler=Vector(e).rotation_difference(Vector(v)).to_euler('XYZ')
        return s
def _wire():
    k=('spectacle wire',)
    if k not in felt._M: m=bpy.data.materials.new('wire'); m.use_nodes=True; felt._principled(m,Base_Color='#a9a298',Metallic=1.,Roughness=.30); felt._M[k]=m
    return felt._M[k]
def _clear():
    """spectacle glass: one looks through it, only the lamps leave a small reflex"""
    k=('spectacle glass',)
    if k not in felt._M:
        m=bpy.data.materials.new('spectacle glass'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; n.clear(); o=n.new('ShaderNodeOutputMaterial'); a=n.new('ShaderNodeBsdfTransparent'); a.inputs[0].default_value=(.965,.975,.965,1); b=n.new('ShaderNodeBsdfGlossy'); b.inputs['Roughness'].default_value=.11; w=n.new('ShaderNodeAttribute'); w.attribute_name='nrm'; v=n.new('ShaderNodeVectorTransform'); v.vector_type='NORMAL'; v.convert_from='OBJECT'; v.convert_to='WORLD'; l.new(w.outputs['Vector'],v.inputs[0]); l.new(v.outputs[0],b.inputs['Normal']); q=n.new('ShaderNodeMixShader'); q.inputs[0].default_value=.055; l.new(a.outputs[0],q.inputs[1]); l.new(b.outputs[0],q.inputs[2]); l.new(q.outputs[0],o.inputs[0]); n.new('ShaderNodeBsdfRefraction'); felt._M[k]=m      # the last node is not connected: it tells quick.py that this is clear
    return felt._M[k]

# ================= the mother =================
class Mother(Adult,MA.Girl):
    """see mother_head()"""
    A=MA; calm=dict(lids=(.17,.15),brow=((.05,.06),(.16,.02)),mood=.02,smirk=.10); brow_=dict(half=.0150,r=.00112,arch=.0032,high=.0275,ply=2); ear_=dict(y=.014,z=.1300,size=1.10,out=(16,16)); under=.009; combed=staticmethod(lambda P:np.stack([-4*P[:,0]*(P[:,1]>0),1.3*step(.06,-.02,P[:,1]),.9+0*P[:,1]],1))
    line=([-180,-150,-125,-108,-95,-84,-74,-60,-45,-28,-8,14,30,45,60,74,84,95,108,125,150,180],[.064,.070,.088,.108,.136,.146,.158,.188,.207,.219,.226,.228,.221,.207,.188,.158,.146,.136,.108,.088,.070,.064])
    def skull(s):
        e=sdf.ellipsoid; B=sdf.blend; a=B(e((.1110,.1125,.104),(0,.006,.184)),e((.100,.092,.078),(0,-.010,.120)),k=.045); a=B(a,e((.0760,.070,.0430),(0,-.029,.0675)),k=.046); a=B(a,*_pair((.040,.042,.032),(.0600,-.0480,.1040),1.02),k=.036); a=B(a,e((.026,.021,.023),(.0006,-.0770,.0400)),k=.042); a=B(a,e((.049,.046,.040),(0,.013,.060)),k=.030); return Skull(s.A,a,(.0098,.0092,.0085),(.0044,.0068),.0082,.0007,.0004,17)
    def _tone(s,P,blush=.5,hair=True):
        A=s.A; C=np.tile(_l(A.SKIN),(len(P),1))*(1+.05*waves(P,.030,24))[:,None]; b=sum(bump(P,(k*.062,-.078,.1060),(.025,.05,.019)) for k in (-1,1)); b=np.clip(b*(1+.35*waves(P,.012,22)),0,1)*blush*.9; b=b+(.12+.45*blush)*bump(P,(0,s._y(0,A.NZ)-.005,A.NZ),.0110)+.12*blush*bump(P,(0,-.105,.036),.016); C=blendc(C,_l(A.BLUSH),np.clip(b,0,.8))
        t=sum(bump(P,(k*(A.EX-.002),-.100,A.EZ-.0165),(.0165,.03,.0072)) for k in (-1,1)); C=blendc(C,_l('#97666a'),.42*np.clip(t,0,1)); return blendc(C,_l(A.HAIR),s._scalp(P)) if hair else C
    def _hair(s,fuzz):
        """long yarn hair, combed up from all sides and wound into a bun on the crown, so that one sees it from the front too; after a long day strands have come loose at both temples"""
        q=np.random.default_rng(43); C=np.array([0,.008,.165]); sph=lambda a,p:np.stack([np.sin(np.radians(p))*np.sin(np.radians(a)),-np.sin(np.radians(p))*np.cos(np.radians(a)),np.cos(np.radians(p))],-1); az0=14.; Rb=unit(np.array([.05,.20,.96])); big=1.50; line=lambda a:np.interp(a,*s.line)
        def edge(a,back):      # directions of the hairline at the angles a, back metres behind it
            z=line(a)+.001+back; p=np.full(len(a),60.); 
            for _ in range(8): X=s._to_skin(C,sph(a,p)); p=np.clip(p+(X[:,2]-z)/.11*57.3*.8,2,150)
            return sph(a,p)
        S=[];kind=[];back=[]
        for g in (1,-1):
            n=118; a=az0*.5+(g*76-az0*.5)*q.random(n); S.append(edge(a,q.uniform(.004,.030,n))); kind+=[(g,0)]*n; back.append(0*a)
            n=112; a=az0+(g*83-az0)*q.random(n)**.9; S.append(edge(a,q.uniform(0,.013,n))); kind+=[(g,1)]*n; back.append(0*a)
            n=84; a=g*q.uniform(96,178,n); S.append(edge(a,.040*q.random(n)**1.3*step(180,150,np.abs(a)))); kind+=[(g,2)]*n; back.append(0*a)
        R0=np.concatenate(S); kind=np.array(kind); g,kd=kind[:,0].astype(float),kind[:,1]; n=len(R0); K=40; u=np.linspace(0,1,17)[None,:,None]; nc=60; ca=np.degrees(np.arctan2(R0[:,0],-R0[:,1])); cl=(np.round((ca+180)/360*nc).astype(int)+nc*(kd==0)*1)%(2*nc); cj=q.normal(size=(2*nc,3)); high=np.clip(R0[:,2],0,1)
        bk=np.concatenate(back)[:,None]; Rc=unit(R0+Rb*.95+np.stack([R0[:,0]*.38,0*g,0*g],1))+cj[cl]*.050; end=unit(Rb+q.normal(0,.10,(n,3))); W=(1-u)**2*R0[:,None]+2*u*(1-u)*Rc[:,None]*1.05+u*u*end[:,None]; W=unit(W)
        r=.00195*q.uniform(.86,1.12,n); lay=np.where(kd==0,.0112,np.where(kd==1,.0050,.0008))+.0028*q.random(n)+.0012*np.clip(cj[cl,1],-1,2); h=r[:,None]+.0004+lay[:,None]*np.sin(np.pi*np.minimum(1,u[...,0]*1.6)/2)+.0105*(q.random((n,1))*u[...,0]**2.2); X=s._to_skin(C,W.reshape(-1,3)); N=s._up(X); P=(X+N*h.ravel()[:,None]).reshape(n,17,3); P[:,0]-=N.reshape(n,17,3)[:,0]*.004; P=CubicSpline(u.ravel(),P,axis=1)(np.linspace(0,1,K)); u=np.linspace(0,1,K)[None,:,None]
        for k,c in s.ear.items(): e=(P-c-[0,-.002,.004])/np.array([.017,.019,.023]); d=np.linalg.norm(e,axis=2,keepdims=True); m=(d<1); P=P+m*(1/np.maximum(d,.3)-1)*(P-c-[0,-.002,.004])*np.array([1.,.15,.15])
        f=q.uniform(0,6.283,(n,1)); P=P+np.sin(u[...,0]*13+f)[...,None]*q.normal(0,.0007,(n,1,3))
        # the bun: a rope of yarn wound twice round itself
        B=s._to_skin(C,Rb[None])[0]+Rb*.0235*big; ax=unit(Rb+[0,-.30,.10]); e1=unit(np.cross([0,0,1.],ax)); e2=np.cross(ax,e1); m=26; M=100; t=np.linspace(0,1,M); th=2*np.pi*2.15*t+2.4; rho=.0070+.0255*t**.75; out_=.0165*(1-t)**1.2-.004*t; Q=B+((e1*np.cos(th)[:,None]+e2*np.sin(th)[:,None])*rho[:,None]+ax*out_[:,None])*big; T,X_,Y_=frames(Q[None]); T,X_,Y_=T[0],X_[0],Y_[0]; b=np.arange(m)*2.399963; rr=.0134*big*np.sqrt((np.arange(m)+.5)/m); rr[m//3:]=.0130*big; w=b[:,None]+t[None]*2*np.pi*3.1; k_=(.72+.28*np.sin(np.pi*np.clip(t*1.05,0,1))**.5)[None]; U=Q[None]+(X_[None]*np.cos(w)[...,None]+Y_[None]*np.sin(w)[...,None])*(rr[:,None]*k_)[...,None]
        lock=lambda P,*d:[[s._beside(a+u*x,z+u*w,h_+u*.0008) for u,(a,z,h_) in zip(np.linspace(0,1,len(P)),P)] for x,w in d]
        lo=lock(((44,.212,.003),(58,.198,.016),(68,.170,.019),(73,.138,.015),(71,.104,.013),(62,.066,.024)),(0,0),(1.2,.003),(2.4,.007),(-1.5,.010),(3.6,.013),(-3,.020),(6,.024))+lock(((-42,.213,.003),(-57,.199,.016),(-67,.172,.018),(-73,.142,.014),(-73,.112,.013),(-80,.080,.024)),(0,0),(-1.2,.003),(2.4,.006),(-2.4,.010),(1.2,.012),(4.5,.020))+lock(((14,.231,.002),(21,.231,.013),(32,.214,.017),(41,.192,.013),(46,.172,.009)),(0,0),(-4,.012))      # beside the face, and one that has fallen over the forehead
        free=len(lo); lo+=[[s._beside(a,z,h_) for a,z,h_ in c] for c in (((161,.086,.003),(169,.052,.009),(171,.020,.007)),((-157,.082,.003),(-150,.062,.011),(-140,.053,.019)),((150,.092,.003),(143,.072,.008),(146,.052,.013)))]
        lo+=[[B+e1*x+e2*z+ax*y_,B+e1*x*1.5+e2*z*1.5+ax*(y_+.006),B+e1*x*2.1+e2*(z*1.9+dz)+ax*(y_+.004)] for x,z,y_,dz in np.array(((.020,.018,.004,.004),(-.024,.012,.002,-.006),(-.010,.026,.004,.002),(.028,-.006,.002,-.012),(-.016,-.024,.002,-.024),(.006,-.029,.004,-.004)))*big]
        def even(c): c=bez(c,60); l=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]); return np.stack([np.interp(np.linspace(0,l[-1],K),l,c[:,k]) for k in range(3)],1)
        Lo=np.array([even(np.array(c)) for c in lo]); Lo=Lo+np.sin(np.linspace(0,1,K)[None]*q.uniform(7,12,(len(Lo),1))+q.uniform(0,6,(len(Lo),1)))[...,None]*q.normal(0,.0016,(len(Lo),1,3))*np.linspace(0,1,K)[None,:,None]
        z=np.linspace(0,1,K)*(M-1); U=np.stack([np.stack([np.interp(np.linspace(0,1,K*2)*(M-1),np.arange(M),U[i,:,k]) for k in range(3)],1) for i in range(m)]); col=lambda n,l='#4a3226':s._shades(q,n,l); s.add('bun',s.A.yarns('mother_bun',U,np.full(m,.0020*big),col(m),s.root)); s.add('bunstrays',s.A.Strays('mother_bunstrays',U,np.full(m,.0020*big),col(m)*1.1,int(900*fuzz),.0070,.00010,s.root,79,ends=4).o)
        m=len(Lo); s.loose=np.concatenate([np.zeros(n),np.ones(free+3),np.full(m-free-3,.15)]); s._yarn(np.concatenate([P,Lo]),np.concatenate([r,np.full(m,.00190)]),col(n+m),fuzz,4000,3,weight=np.concatenate([np.ones(n),np.full(m,1.5)]))
    def _beside(s,a,z,h=0.):
        d=np.array([math.sin(math.radians(a)),-math.cos(math.radians(a)),0]); lo,hi=.02,.20; o=np.array([0,.006,z])
        for _ in range(18): m=(lo+hi)/2; lo,hi=(m,hi) if s.f.distance((o+d*m)[None])[0]<h else (lo,m)
        return o+d*lo

def father_head(parent=None,loc=(0,0,0),rot=(0,0,0),fuzz=1.,neck=None):
    """the head of the father, late thirties, tired, kind, a little helpless: long face, strong jaw with a hint of stubble, short black yarn hair that has been slept on, thin round wire glasses. returns a Puppet with .root (joint at the top of the neck), looks toward -Y; .26 wide, .31 high. Use: father(father_head), then F.head.
    turn it with the neck of the body (F.pose(neck=...), F.look(...)) or .pose(root=(x,y,z)). fuzz: part of the fibres (.05 for quick tests); neck: a short neck of its own (default: only without a body).
    acting: .face(...), .say(open,wide,...) as with the girl, .glasses(tilt,slip)"""
    return Father('father',parent,loc,rot,fuzz,neck)
def mother_head(parent=None,loc=(0,0,0),rot=(0,0,0),fuzz=1.,neck=None):
    """the head of the mother, late thirties, calm, exhausted, ironic: oval face, dark brown yarn hair in a bun on the crown (seen from the front too) with loose strands at both temples, fine brows, a shade under the eyes. returns a Puppet as father_head() does; .30 high. Use: mother(mother_head), then M.head.
    acting: .face(...) (smirk: one corner of the mouth), .say(open,wide,...), .sway(dx,dy) moves the loose strands"""
    return Mother('mother',parent,loc,rot,fuzz,neck)
