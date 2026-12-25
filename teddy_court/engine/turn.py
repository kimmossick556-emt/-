"""turn.py - one sock, four hands: a hand-knitted sock that is turned right side out by two people.
Picture coordinates: x to the right, z up, the camera looks along +y; the origin lies in the middle of the sock.
    S=Turning(parent); S.at(3.2)      # everything as it stands 3.2 seconds after the beginning of the shot
Hands are sculpted poses (replacement parts, as in stop motion); the sock is a cloth that really is pulled over the hand."""
from felt import *
import parents_body as PB
from parents_body import DAD,MOM,OAT,MUSTARD,Soft,Sew,Ride,fabric,_dark,_soft,_loops,_knit,_keep
from scipy.optimize import least_squares
import functools

# ================= hands: f = along the fingers, t = toward the thumb, n = out of the palm =================
KT=np.array([.0250,.0083,-.0083,-.0240]); KF=np.array([.068,.071,.068,.061]); LEN=np.array([.062,.070,.065,.051]); RAD=np.array([.0099,.0101,.0097,.0087])
def _finger(i,sp,a1,a2):
    """three segments of finger i (0 index .. 3 little): (from, to, radius, radius)"""
    p=np.array([KF[i]-.010,KT[i],0.]); a=0.; c=[]; r=RAD[i]
    for g,(l,b) in enumerate(zip((.44,.30,.26),(a1,a2,.62*a2))): a+=b; e=np.array([math.cos(a)*math.cos(sp),math.cos(a)*math.sin(sp),math.sin(a)]); q=p+e*(LEN[i]*l+(.010 if g==0 else 0)); c.append((p,q,r*(1.03-.035*g),r*(.985-.035*g))); p=q
    return c
def _bend(i,to):
    """angles with which the tip of finger i comes to the point to"""
    return least_squares(lambda x:np.r_[(_finger(i,*x)[-1][1]-to)*1000,x[0]*.4,(x[1]-.1)*.2],[0.,.1,.3],bounds=([-.5,-.6,.02],[.5,1.6,1.9])).x
#            tips of the fingers, the four points of the thumb
GRIPS=dict(pinch=([(.1230,.0175,.0030),(.1255,.0000,.0030),(.1180,-.0175,.0060),(.1010,-.0330,.0120)],[(.014,.016,.006),(.0440,.0385,.0165),(.0770,.0370,.0300),(.1080,.0220,.0277)]),
           beak=([(.1235,.0165,.0030),(.1255,.0000,.0025),(.1195,-.0150,.0040),(.1040,-.0265,.0080)],[(.014,.016,.006),(.0440,.0370,.0165),(.0775,.0335,.0295),(.1085,.0195,.0277)]))      # hers on the cuff; his in the toe, fingers close together
PINCH=np.array([.1140,.0130,.0150])      # the middle of the cloth between thumb and fingers
@functools.lru_cache(None)
def cones(kind):
    """all bones of a hand with their thickness: fingers (4 x 3), palm, thumb"""
    tips,th=GRIPS[kind]; F=[_finger(i,*_bend(i,np.array(p))) for i,p in enumerate(tips)]; tr=(.0160,.0134,.0118,.0104); T=[(np.array(a),np.array(b),r0,r1) for a,b,r0,r1 in zip(th,th[1:],tr,tr[1:])]; A=lambda *p:np.array(p)
    P=[(A(.012,t*.45,.001),A(f-.004,t*.97,.001),.0145,.0126) for t,f in zip(KT,KF)]+[(A(-.004,s*.006,0),A(.018,s*.006,0),.0222,.0192) for s in (1,-1)]+[(A(.012,.016,.006),A(.043,.031,.0125),.0168,.0142),(A(.014,-.017,.004),A(.050,-.0240,.0025),.0152,.0136)]+[(A(f-.010,t,.0030),A(f-.004,t,.0030),.0116,.0110) for t,f in zip(KT,KF)]
    return F,P,T
def hand_shape(kind,arm=.25,wr=.0275,thick=.041,bend=(0.,0.)):
    """the felt hand as a signed distance shape in f,t,n; arm: length of the forearm that belongs to it (0 = none), bend: wrist, toward the palm and toward the thumb (degrees)"""
    F,P,T=cones(kind); c=lambda q:sdf.round_cone(*q); tip,b=T[-1][1],T[-1][0]; pad=sdf.sphere(T[-1][3]*1.00,tuple(tip*.88+b*.12+[0,0,-.0012])); th=sdf.blend(*[c(q) for q in T],pad,k=.0045); body=sdf.blend(sdf.blend(*[c(q) for q in P],k=.010),th,k=.010)
    if arm: u,v=np.radians(bend); w=np.array([math.cos(u)*math.cos(v),math.sin(v),math.sin(u)]); o=np.array([-.002,0,0]); A=[(o+[0,s*.0068,0],o-w*arm*.42+[0,s*.0090,0],wr*.79,wr*.98) for s in (1,-1)]+[(o-w*arm*.36,o-w*arm,wr*1.02,thick)]; body=sdf.blend(body,sdf.blend(*[c(q) for q in A],k=.016),k=.014)
    G=[]
    for i,f in enumerate(F): a,b,r0,r1=f[-1]; e=(b-a)/np.linalg.norm(b-a); m=np.array([-e[2]*0,0,0]); G.append(sdf.blend(*[c(q) for q in f],k=.0032))
    return sdf.blend(sdf.blend(*G,k=.0010),body,k=.0075)
def local(P,side):
    """f,t,n -> x,y,z of the hand joint (fingers hang along -z, thumb in front, palm toward the body)"""
    P=np.asarray(P,float); return np.stack([-P[...,2] if side=='L' else P[...,2],-P[...,1],-P[...,0]],-1)

# ================= the sock as a cloth =================
NC=64; THICK=.0050      # columns round the sock; how thick the knitting is
def pattern(kr=.80,kl=.90,fine=2):
    """the sock as it was knitted, lying on its side: rings R (row, column, 3) from the cuff to the toe. Column 0 = instep (+x), NC/4 = far side, NC/2 = heel and sole, 3NC/4 = side of the camera. The toe is closed flat, front to back. Also the rows at which the heel begins and ends"""
    n=15; z=np.linspace(.135,.018,n); leg=[((-.0425),a,.0435,a,.0425) for a in z]; g=np.linspace(0,1,9)[1:-1]; f=lambda q:np.interp(g,np.linspace(0,1,len(q)),q)
    turn_=list(zip(f([-.0425,-.0440,-.0480,-.0540,-.0620]),f([.018,.008,.001,-.005,-.011]),f([.0435,.0510,.0570,.0510,.0290]),f([.018,-.012,-.040,-.0620,-.0695]),f([.0425,.0415,.0405,.0400,.0395]))); m=20; y=np.linspace(0,1,m); q=lambda *v:np.interp(y,[0,.15,.35,.55,.72,.86,.95,1.],v)
    foot=list(zip(np.interp(y,[0,1],[-.062,-.196]),q(-.0125,-.0165,-.0190,-.0190,-.0190,-.0225,-.0300,-.0370),np.interp(y,[0,.12,1],[.029,-.004,-.196]),q(-.0695,-.0725,-.0760,-.0775,-.0770,-.0735,-.0660,-.0580),q(.0385,.0365,.0350,.0345,.0335,.0290,.0200,.0002)))
    A=np.array(leg+turn_+foot); i=np.arange(len(A)); from scipy.interpolate import PchipInterpolator; A=PchipInterpolator(i,A)(np.linspace(0,i[-1],(len(A)-1)*fine+1)); a=np.arange(NC)/NC*2*np.pi; R=[]
    for y0,z0,y1,z1,w in A: c=np.array([-(y0+y1)/2,(z0+z1)/2]); v=np.array([-y0,z0])-c; c=c*kl; v=v*kr*(1. if w>.001 else .92); R.append(np.c_[c[0]+v[0]*np.cos(a),w*kr*np.sin(a),c[1]+v[1]*np.cos(a)])
    return np.array(R),(n-1)*fine,(n+len(turn_))*fine
def threads(R,stretch=(.35,.9),push=(.25,.35),shear=.10,bend=.16):
    """pairs of points with the length of the yarn between them, and how strongly they are pulled and pushed"""
    M,N=R.shape[:2]; I=np.arange(M*N).reshape(M,N); r=lambda a,k:np.roll(a,-k,1); D=lambda a,b:np.linalg.norm(a-b,axis=-1); E=[]; add=lambda a,b,l,s,c:E.append((a.ravel(),b.ravel(),l.ravel(),np.full(a.size,float(s)),np.full(a.size,float(c))))
    lu=np.maximum(D(R,r(R,1)),.0004); lv=D(R[1:],R[:-1]); add(I,r(I,1),lu,stretch[0],push[0]); add(I[:-1],I[1:],lv,stretch[1],push[1]); add(I[:-1],r(I,1)[1:],D(R[:-1],r(R,1)[1:]),shear,shear); add(I[1:],r(I,1)[:-1],D(R[1:],r(R,1)[:-1]),shear,shear)
    for k,g in ((2,1.),(4,.5)):
        c=sum(r(lu,q) for q in range(k)); add(I,r(I,k),c*(.97 if k==2 else .90),0,bend*g); d=sum(lv[q:len(lv)-k+1+q] for q in range(k)); add(I[:-k],I[k:],d*(.97 if k==2 else .90),0,bend*g)
    a,b,l,s,c=(np.concatenate(q) for q in zip(*E)); return np.stack([a,b],1).astype(np.int32),l,s,c
_CPP=r"""
#include <cmath>
#include <vector>
#include <algorithm>
typedef double D;
// position based cloth with many small steps. A,B (S+1, nb, 3): bones of the hands at every step, Q (S, np, 3): where the held points are
extern "C" D cloth(int n,D*x,D*p,const D*w,int ne,const int*E,const D*L,const D*KT,const D*KC,const D*rest,int S,int nb,const D*A,const D*B,const D*ra,const D*rb,const D*mu,int np,const int*pin,const D*Q,const D*g,D damp,D thick,D rub,int iters,D most){
  std::vector<int> pr; std::vector<float> X(n),Y(n),Z(n); std::vector<int> hit(n); const int H=1<<15; std::vector<int> head(H),nxt(n),q(3*n); const D reach=thick*1.45;
  for(int s=0;s<S;s++){
    for(int i=0;i<n;i++) if(w[i]>0) for(int a=0;a<3;a++){ D v=std::min(most,std::max(-most,(x[3*i+a]-p[3*i+a])*damp)); p[3*i+a]=x[3*i+a]; x[3*i+a]+=v+g[a]; }
    for(int k=0;k<np;k++) for(int a=0;a<3;a++){ p[3*pin[k]+a]=x[3*pin[k]+a]; x[3*pin[k]+a]=Q[3*(s*np+k)+a]; }
    if(s%6==0){ // who is near whom
      pr.clear(); std::fill(head.begin(),head.end(),-1); D lo[3]={1e9,1e9,1e9}; for(int i=0;i<n;i++) for(int a=0;a<3;a++) lo[a]=std::min(lo[a],x[3*i+a]);
      auto key=[&](int a,int b,int c){ return ((unsigned)a*73856093u^(unsigned)b*19349663u^(unsigned)c*83492791u)&(H-1); };
      for(int i=0;i<n;i++){ for(int a=0;a<3;a++) q[3*i+a]=(int)((x[3*i+a]-lo[a])/reach)+1; int h=key(q[3*i],q[3*i+1],q[3*i+2]); nxt[i]=head[h]; head[h]=i; }
      for(int i=0;i<n;i++) for(int a=-1;a<2;a++) for(int b=-1;b<2;b++) for(int c=-1;c<2;c++){ int u=q[3*i]+a,v=q[3*i+1]+b,t=q[3*i+2]+c; for(int j=head[key(u,v,t)];j>=0;j=nxt[j]) if(j>i&&q[3*j]==u&&q[3*j+1]==v&&q[3*j+2]==t){ D e=0,r=0; for(int o=0;o<3;o++){ D d=x[3*i+o]-x[3*j+o]; e+=d*d; d=rest[3*i+o]-rest[3*j+o]; r+=d*d; } if(e<reach*reach&&r>thick*thick*1.56){ pr.push_back(i); pr.push_back(j); } } }
    }
    for(int it=0;it<iters;it++){ bool fw=(s+it)%2==0;
      for(int e_=0;e_<ne;e_++){ int e=fw?e_:ne-1-e_,i=E[2*e],j=E[2*e+1]; D W=w[i]+w[j]; if(W==0) continue; D d0=x[3*j]-x[3*i],d1=x[3*j+1]-x[3*i+1],d2=x[3*j+2]-x[3*i+2],l=std::sqrt(d0*d0+d1*d1+d2*d2)+1e-12,c=l-L[e],f=c>0?KT[e]:KC[e]; if(f==0) continue; if(c>.35*L[e]) f=std::max(f,.6); f*=c/(l*W); D a=f*w[i],b=f*w[j]; x[3*i]+=d0*a; x[3*i+1]+=d1*a; x[3*i+2]+=d2*a; x[3*j]-=d0*b; x[3*j+1]-=d1*b; x[3*j+2]-=d2*b; } }
    for(size_t e=0;e<pr.size();e+=2){ int i=pr[e],j=pr[e+1]; D W=w[i]+w[j]; if(W==0) continue; D d[3],l2=0; for(int a=0;a<3;a++){ d[a]=x[3*j+a]-x[3*i+a]; l2+=d[a]*d[a]; } if(l2>=thick*thick) continue; D l=std::sqrt(l2)+1e-12,f=(l-thick)/(l*W)*.6; for(int a=0;a<3;a++){ x[3*i+a]+=d[a]*f*w[i]; x[3*j+a]-=d[a]*f*w[j]; D r=((x[3*j+a]-p[3*j+a])-(x[3*i+a]-p[3*i+a]))*rub/W; x[3*i+a]+=r*w[i]; x[3*j+a]-=r*w[j]; } }
    for(int i=0;i<n;i++){ X[i]=x[3*i]; Y[i]=x[3*i+1]; Z[i]=x[3*i+2]; }
    for(int b=0;b<nb;b++){ const D*a0=A+3*((s+1)*nb+b),*b0=B+3*((s+1)*nb+b),*a1=A+3*(s*nb+b),*b1=B+3*(s*nb+b); D u[3]={b0[0]-a0[0],b0[1]-a0[1],b0[2]-a0[2]},l2=u[0]*u[0]+u[1]*u[1]+u[2]*u[2]+1e-12; float R=std::max(ra[b],rb[b])+.5*std::sqrt(l2)+.002,c0=a0[0]+.5*u[0],c1=a0[1]+.5*u[1],c2=a0[2]+.5*u[2]; R*=R; int m=0;
      for(int i=0;i<n;i++){ float d0=X[i]-c0,d1=Y[i]-c1,d2=Z[i]-c2; hit[m]=i; m+=d0*d0+d1*d1+d2*d2<R; }
      for(int h_=0;h_<m;h_++){ int i=hit[h_]; if(w[i]==0) continue; D y[3],e[3],t=0,d2=0; for(int a=0;a<3;a++){ y[a]=x[3*i+a]-a0[a]; t+=y[a]*u[a]; } t=std::min(1.,std::max(0.,t/l2)); D r=ra[b]+(rb[b]-ra[b])*t; for(int a=0;a<3;a++){ e[a]=y[a]-u[a]*t; d2+=e[a]*e[a]; } if(d2>=r*r) continue; D d=std::sqrt(d2)+1e-12,h=std::min(r-d,.002),z[3],q_=0,zz=0; for(int a=0;a<3;a++){ e[a]/=d; x[3*i+a]+=e[a]*h; z[a]=x[3*i+a]-p[3*i+a]-((a0[a]-a1[a])*(1-t)+(b0[a]-b1[a])*t); q_+=z[a]*e[a]; } for(int a=0;a<3;a++){ z[a]-=q_*e[a]; zz+=z[a]*z[a]; } D f=std::min(1.,mu[b]*h/(std::sqrt(zz)+1e-12)); for(int a=0;a<3;a++) x[3*i+a]-=z[a]*f; } }
    for(int k=0;k<np;k++) for(int a=0;a<3;a++) x[3*pin[k]+a]=Q[3*(s*np+k)+a];
  }
  D far=0; for(int i=0;i<n;i++){ D d=0; for(int a=0;a<3;a++) d+=std::fabs(x[3*i+a]-p[3*i+a]); far=std::max(far,d); } return far;
}"""
def _solver():
    """threads, hands, weight, cloth against cloth (compiled once, kept in the build folder)"""
    import ctypes; so=f'{CACHE}/libturn_{zlib.crc32(_CPP.encode()):08x}.so'
    if not os.path.exists(so): src=f'{so[:-3]}.{os.getpid()}'; open(src+'.cpp','w').write(_CPP); os.system(f'g++ -O3 -march=native -ffast-math -shared -fPIC {src}.cpp -o {src}.so && mv {src}.so {so}; rm -f {src}.cpp')
    f=ctypes.CDLL(so).cloth; c=ctypes; f.restype=c.c_double; d=lambda a:a.ctypes.data_as(c.POINTER(c.c_double)); i=lambda a:np.ascontiguousarray(a,np.int32).ctypes.data_as(c.POINTER(c.c_int)); D=lambda a:d(np.ascontiguousarray(a,np.float64)); r=c.c_double
    def run(x,p,w,E,L,KT,KC,rest,A,B,ra,rb,mu,pin,Q,g,damp,thick,rub,iters,most=.0025): return f(len(x),d(x),d(p),D(w),len(L),i(E),D(L),D(KT),D(KC),D(rest),len(A)-1,len(ra),D(A),D(B),D(ra),D(rb),D(mu),len(pin),i(pin),D(Q),D(g),r(damp),r(thick),r(rub),iters,r(most))
    return run

# ================= who does what when (seconds of the shot) =================
FPS=12; T0=1.75; KD=1.05; KM=.95      # T0: the moment in which the sock sits on his hand; sizes of father's and mother's hands
def ease(u,kind='io'):
    u=float(np.clip(u,0,1)); return {'lin':u,'io':u*u*(3-2*u),'in':u*u,'out':1-(1-u)**2,'snap':1-(1-u)**4}[kind]
def way(t,*keys):
    """numbers (or lists of numbers) between keys (time, value, how to get there)"""
    if t<=keys[0][0]: return np.array(keys[0][1],float)
    for a,b in zip(keys,keys[1:]):
        if t<=b[0]: q=ease((t-a[0])/(b[0]-a[0]),b[2] if len(b)>2 else 'io'); return np.array(a[1],float)*(1-q)+np.array(b[1],float)*q
    return np.array(keys[-1][1],float)
def frame(side,f,n):
    """a hand in space: columns f,t,n"""
    f=np.array(f,float); f/=np.linalg.norm(f); n=np.array(n,float); n=n-f*(n@f); n/=np.linalg.norm(n); return np.stack([f,np.cross(n,f) if side=='L' else np.cross(f,n),n],1)
def hands(t):
    """the hands at the time t: name -> (columns f,t,n, place of the wrist, size). mL,mR mother's, dL,dR father's left and right hand"""
    H={}; up=lambda *k:way(t,*k)
    D,z=up((2.50,(.046,-.022)),(2.62,(.047,-.027)),(2.98,(.062,.045),'io'),(3.20,(.066,.085),'lin'),(3.58,(.055,.168),'out'),(3.90,(.050,.176)),(4.62,(.050,.176)),(4.95,(.051,.170)),(5.40,(.050,.174)),(6.35,(.049,.168)),(6.55,(.050,.180),'snap'),(6.85,(.048,.172)))
    for s,q in ((1,'mL'),(-1,'mR')): R=frame(q[1],(-s*.55,-.12,-.83),(-s*.05,-1.,.10)); c=np.array([s*D,.002,z]); H[q]=(R,c-R@PINCH*KM,KM)
    x,z,f=(lambda a:(a[0],a[1],a[2]))(up((4.62,(0.,.168,-.06)),(4.98,(.002,.105,-.05)),(5.40,(.002,.100,-.05)),(5.85,(.004,.030,-.02),'in'),(6.38,(.010,-.050,-.05),'lin'),(6.55,(.014,-.098,-.08),'snap'),(6.85,(.022,-.094,-.16))))
    R=frame('R',(f,0,1.),(0,-1.,0)); H['dR']=(R,np.array([x,-.012,z])-R@PINCH*KD,KD); return H
KIND=dict(mL='pinch',mR='pinch',dR='beak',dL='beak')
def bones(H,soft=.0033):
    """the hands as thick lines for the cloth: from, to, radius, radius, friction"""
    A=[];B=[];ra=[];rb=[];mu=[]
    for q,(R,o,k) in H.items():
        F,P,T=cones(KIND[q]); w=np.array([-1.,0,0]); L=[(c,[0,-.0005,-.0024][u]) for f in F for u,c in enumerate(f)]+[(c,.0010) for c in P]+[(c,[.0006,0,-.0024][u]) for u,c in enumerate(T)]+[((np.array([-.002,0,0]),w*.10,.0275,.0290),.0010),((w*.10,w*.25,.0290,.041),.001)]
        for (a,b,r0,r1),e in L: A.append(R@(np.asarray(a)*k)+o); B.append(R@(np.asarray(b)*k)+o); ra.append(r0*k+soft+e); rb.append(r1*k+soft+e); mu.append(.35 if q[0]=='d' else .2)
    return np.array(A),np.array(B),np.array(ra),np.array(rb),np.array(mu)
def held(t,H,R):
    """the points of the cloth that lie between thumb and fingers: numbers and places. The corners of the cuff lie double, so does the toe"""
    M,N=R.shape[:2]; S=np.r_[0,np.cumsum(np.linalg.norm(np.diff(R,axis=0),axis=2).mean(1))]; du=np.linalg.norm(R[0]-np.roll(R[0],-1,0),axis=1).mean(); I=[];X=[]
    for q,jc,s in (('mL',0,1),('mR',N//2,-1)):
        A,o,k=H[q]; c=A@PINCH*k+o; n=A[:,2]; up=np.array([0,0,1.]); up=up-n*(up@n); up/=np.linalg.norm(up); out=np.cross(up,n)*s; out=out if out[0]*s>0 else -out
        for i in range(8):
            for d in range(-7,8):
                v=.012-S[i]; h=.011-abs(d)*du
                if v*v+h*h<.0125**2: I.append(i*N+(jc+d)%N); X.append(c+up*v+out*h+n*(THICK/2*np.sign(d)*(-s) if d else 0))      # columns before the instep and behind the heel belong to the side of the camera
    A,o,k=H['dR']; f,tt,n=A.T; c=A@PINCH*k+o; Sm=S[-1]
    for i in range(M-5,M):
        for j in range(N): a=2*np.pi*j/N; wide=np.linalg.norm(R[i,0]-R[i,N//2])/2; X.append(c+f*(Sm-S[i]-.010)+tt*np.cos(a)*wide+n*(-THICK/2*np.sign(round(np.sin(a),6))*min(1.,abs(np.sin(a))*3))); I.append(i*N+j)
    return np.array(I),np.array(X)
def begin(R):
    """the sock drawn over his hand, still inside out, the cuff turned back by three centimetres"""
    M,N=R.shape[:2]; S=np.r_[0,np.cumsum(np.linalg.norm(np.diff(R,axis=0),axis=2).mean(1))]; a=np.arange(N)/N*2*np.pi; H=hands(T0); A,o,k=H['dR']; tip=A@np.array([.137,0,0])*k+o; f=A[:,0]; band=.030; X=[]; cap=.016
    wx=np.linalg.norm(R[:,0]-R[:,N//2],axis=1)/2; wy=np.linalg.norm(R[:,N//4]-R[:,3*N//4],axis=1)/2; lf=S[-1]-band
    for i in range(M):
        q=S[-1]-S[i]; inner=q<=lf; down=q if inner else lf-(q-lf); c=tip+f*(cap-down); g=0 if inner else .0075*min(1,(q-lf)/.006); h=down-cap      # h: how far below the finger tips
        need=np.interp(h,[-.02,0,.015,.05,.085,.105,.135,.17,.3],[.012,.032,.042,.050,.059,.054,.038,.037,.042]); deep=np.interp(h,[-.02,0,.02,.05,.085,.105,.135,.17,.3],[.006,.026,.036,.038,.038,.036,.033,.033,.038]); fore=np.interp(h,[-.02,.0,.02,.06,.10,.135,.17],[.012,.014,.016,.016,.010,0,0]); bump=.030*np.exp(-((S[i]-.165)/.022)**2)*np.clip(-np.cos(a),0,1)**1.5
        X.append(c+np.outer(np.cos(a)*(max(wx[i],need)+g+bump),[1.,0,0])+np.outer(np.sin(a)*(max(wy[i],deep)+g),[0,1.,0])+A[:,2]*fore)
    return np.array(X)
def simulate(steps=150,upto=7.6,settle=1800,say=print):
    """the whole handling as poses on twos: array (pose, row, column, 3), pose i = i/12 s. Nothing here knows how a sock looks; it follows from yarn, hands and weight"""
    R,_,_=pattern(); M,N=R.shape[:2]; E,L,KT,KC=threads(R); x=begin(R).reshape(-1,3).copy(); p=x.copy(); rest=np.ascontiguousarray(R.reshape(-1,3)); run=_solver(); g=np.array([0,.00003,-.00011]); out={}
    def go(ts,x,p,pinned=None,damp=.93,iters=2):
        Hs=[hands(t) for t in ts]; B=[bones(h) for h in Hs]; A_=np.stack([b[0] for b in B]); B_=np.stack([b[1] for b in B]); held_=[held(t,h,R) for t,h in zip(ts,Hs)]; I=held_[0][0]; Q=np.stack([h[1] for h in held_[1:]])
        if pinned is not None: Q=pinned(Q,I)
        w=np.ones(len(x)); w[I]=0; return run(x,p,w,E,L,KT,KC,rest,A_,B_,B[0][2],B[0][3],B[0][4],I.astype(np.int64),np.ascontiguousarray(Q),g,damp,THICK,.05,iters)
    x0=x.copy()
    def tuck(Q,I): u=np.linspace(0,1,len(Q))[:,None,None]; u=np.clip(u*1.35,0,1); u=u*u*(3-2*u); return x0[I][None]*(1-u)+Q*u
    far=go([T0]*(settle+1),x,p,tuck); say(f'settled, still moving {far*1000:.3f} mm'); i0=int(round(T0*FPS)); out[i0]=x.copy()
    for i in range(i0,int(math.ceil(upto*FPS-1e-6))-1):
        ts=np.linspace(i/FPS,(i+1)/FPS,steps+1); far=go(ts,x,p); out[i+1]=x.copy()
        if i%12==0: l=np.linalg.norm(x[E[:len(rest)*2-N,1]]-x[E[:len(rest)*2-N,0]],axis=1)/L[:len(rest)*2-N]; say(f'{(i+1)/FPS:.2f} s: moving {far*1000:.3f} mm, yarn {np.percentile(l,2):.2f} .. {np.percentile(l,98):.2f}, longest {l.max():.2f}')
    return {k:v.reshape(M,N,3).astype(np.float32) for k,v in out.items()}
