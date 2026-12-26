"""turn.py - one sock, four hands: a hand-knitted sock that is turned right side out by two people.
Picture coordinates: x to the right, z up, the camera looks along +y; the origin lies in the middle of the sock.
    S=Turning(parent); S.at(3.2)      # everything as it stands 3.2 seconds after the beginning of the shot
Hands are sculpted poses (replacement parts, as in stop motion); the sock is a cloth that really is pulled over the hand."""
from felt import *
import parents_body as PB
from parents_body import DAD,MOM,OAT,MUSTARD,Soft,Sew,Ride,fabric,_dark,_soft,_loops,_knit,_keep
from scipy.optimize import least_squares
import functools, felt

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
GRIPS=dict(pinch=([(.1230,.0175,.0030),(.1250,.0005,.0030),(.0760,-.0130,.0400),(.0640,-.0270,.0370)],[(.014,.016,.006),(.0440,.0385,.0165),(.0770,.0370,.0300),(.1080,.0220,.0277)]),
           beak=([(.1235,.0165,.0030),(.1255,.0000,.0025),(.1195,-.0150,.0040),(.1040,-.0265,.0080)],[(.014,.016,.006),(.0440,.0370,.0165),(.0775,.0335,.0295),(.1085,.0195,.0277)]),
           stroke=([(.1230,.0175,.0030),(.1250,.0005,.0030),(.0760,-.0130,.0400),(.0640,-.0270,.0370)],[(.014,.016,.006),(.0452,.0350,.0175),(.0810,.0225,.0305),(.1130,.0010,.0280)]),
           open=([(.1230,.0190,-.0040),(.1260,.0010,-.0050),(.1180,-.0170,-.0020),(.0990,-.0330,.0050)],[(.014,.016,.006),(.0440,.0420,.0150),(.0770,.0500,.0290),(.1070,.0440,.0400)]))      # hers on the cuff; his in the toe, fingers close together; ready to take something
PINCH=np.array([.1140,.0130,.0150])      # the middle of the cloth between thumb and fingers
@functools.lru_cache(None)
def cones(kind):
    """all bones of a hand with their thickness: fingers (4 x 3), palm, thumb"""
    tips,th=GRIPS[kind]; F=[_finger(i,*_bend(i,np.array(p))) for i,p in enumerate(tips)]; tr=(.0160,.0134,.0118,.0104); T=[(np.array(a),np.array(b),r0,r1) for a,b,r0,r1 in zip(th,th[1:],tr,tr[1:])]; A=lambda *p:np.array(p)
    P=[(A(.012,t*.45,.001),A(f-.004,t*.97,.001),.0145,.0126) for t,f in zip(KT,KF)]+[(A(-.004,s*.006,0),A(.018,s*.006,0),.0222,.0192) for s in (1,-1)]+[(A(.012,.016,.006),A(.043,.031,.0125),.0168,.0142),(A(.014,-.017,.004),A(.050,-.0240,.0025),.0152,.0136)]+[(A(f-.010,t,.0030),A(f-.004,t,.0030),.0116,.0110) for t,f in zip(KT,KF)]
    return F,P,T
def between(a,b,u):
    """the bones on the way from one sculpt to another"""
    A,B=cones(a),cones(b); m=lambda p,q:tuple(x*(1-u)+y*u for x,y in zip(p,q)); return [[m(p,q) for p,q in zip(f,g)] for f,g in zip(A[0],B[0])],[m(p,q) for p,q in zip(A[1],B[1])],[m(p,q) for p,q in zip(A[2],B[2])]
def hand_shape(kind,arm=.36,wr=.0275,bend=(0.,0.)):
    """the felt hand as a signed distance shape in f,t,n; kind: a sculpt or (sculpt, sculpt, how far between them); arm: length of the forearm that belongs to it (0 = none), bend: wrist, toward the palm and toward the thumb (degrees)"""
    F,P,T=cones(kind) if isinstance(kind,str) else between(*kind); c=lambda q:sdf.round_cone(*q); tip,b=T[-1][1],T[-1][0]; pad=sdf.sphere(T[-1][3]*1.00,tuple(tip*.88+b*.12+[0,0,-.0012])); th=sdf.blend(*[c(q) for q in T],pad,k=.0045); body=sdf.blend(sdf.blend(*[c(q) for q in P],k=.010),th,k=.010)
    if arm: u,v=np.radians(bend); w=np.array([math.cos(u)*math.cos(v),math.sin(v),math.sin(u)]); o=np.array([-.002,0,0]); l=[0,.03,.07,.12,.18,.25,.36]; g=np.interp(l,[0,.04,.10,.18,.26,.36],np.array([.80,.80,.92,1.10,1.28,1.40])*wr); A=[(o-w*p+[0,s*.0068,0],o-w*q+[0,s*.0068,0],r0,r1) for p,q,r0,r1 in zip(l,l[1:],g,g[1:]) if p<arm for s in (1,-1)]; body=sdf.blend(body,sdf.blend(*[sdf.blend(*[c(q) for q in A[s::2]],k=.0004) for s in (0,1)],k=.010),k=.014)
    G=[]
    for i,f in enumerate(F): a,b,r0,r1=f[-1]; e=(b-a)/np.linalg.norm(b-a); m=np.array([-e[2]*0,0,0]); G.append(sdf.blend(*[c(q) for q in f],k=.0032))
    return sdf.blend(sdf.blend(*G,k=.0010),body,k=.0075)
def local(P,side):
    """f,t,n -> x,y,z of the hand joint (fingers hang along -z, thumb in front, palm toward the body)"""
    P=np.asarray(P,float); return np.stack([-P[...,2] if side=='L' else P[...,2],-P[...,1],-P[...,0]],-1)

# ================= the sock as a cloth =================
NC=64; THICK=.0050      # columns round the sock; how thick the knitting is
def pattern(kr=.86,kl=.80,fine=2):
    """the sock as it was knitted, lying on its side: rings R (row, column, 3) from the cuff to the toe. Column 0 = instep (+x), NC/4 = far side, NC/2 = heel and sole, 3NC/4 = side of the camera. The toe is closed flat, front to back. Also the rows at which the heel begins and ends"""
    n=15; z=np.linspace(.135,.018,n); leg=[((-.0425),a,.0435,a,.0425) for a in z]; g=np.linspace(0,1,9)[1:-1]; f=lambda q:np.interp(g,np.linspace(0,1,len(q)),q)
    turn_=list(zip(f([-.0425,-.0440,-.0480,-.0540,-.0620]),f([.018,.008,.001,-.005,-.011]),f([.0435,.0510,.0570,.0510,.0290]),f([.018,-.012,-.040,-.0620,-.0695]),f([.0425,.0415,.0405,.0400,.0395]))); m=20; y=np.linspace(0,1,m); q=lambda *v:np.interp(y,[0,.15,.35,.55,.72,.86,.95,1.],v)
    foot=list(zip(np.interp(y,[0,1],[-.062,-.196]),q(-.0100,-.0110,-.0115,-.0115,-.0115,-.0145,-.0220,-.0300),np.interp(y,[0,.12,1],[.029,-.004,-.196]),q(-.0695,-.0760,-.0825,-.0850,-.0850,-.0820,-.0745,-.0665),q(.0400,.0400,.0400,.0400,.0395,.0350,.0250,.0002)))
    A=np.array(leg+turn_+foot); i=np.arange(len(A)); from scipy.interpolate import PchipInterpolator; A=PchipInterpolator(i,A)(np.linspace(0,i[-1],(len(A)-1)*fine+1)); a=np.arange(NC)/NC*2*np.pi; R=[]
    for y0,z0,y1,z1,w in A: c=np.array([-(y0+y1)/2,(z0+z1)/2]); v=np.array([-y0,z0])-c; c=c*kl; v=v*kr*(1. if w>.001 else .92); R.append(np.c_[c[0]+v[0]*np.cos(a),w*kr*np.sin(a),c[1]+v[1]*np.cos(a)])
    return np.array(R),(n-1)*fine,(n+len(turn_))*fine
def threads(R,heel=1.,stretch=(.35,.9),push=(.25,.35),shear=.10,bend=.16):
    """pairs of points with the length of the yarn between them, and how strongly they are pulled and pushed. heel 1 = as knitted, 0 = a straight tube"""
    M,N=R.shape[:2]; I=np.arange(M*N).reshape(M,N); r=lambda a,k:np.roll(a,-k,1); D=lambda a,b:np.linalg.norm(a-b,axis=-1); E=[]; add=lambda a,b,l,s,c:E.append((a.ravel(),b.ravel(),l.ravel(),np.full(a.size,float(s)),np.full(a.size,float(c))))
    lu=np.maximum(D(R,r(R,1)),.0004); lv=D(R[1:],R[:-1]); dg=[D(R[:-1],r(R,1)[1:]),D(R[1:],r(R,1)[:-1])]
    if heel<1: lv=lv.mean(1,keepdims=True)*(1-heel)+lv*heel; lu=lu.mean(1,keepdims=True)*(1-heel)+lu*heel; dg=[np.hypot((lu[:-1]+lu[1:])/2,(lv+r(lv,1))/2)]*2
    add(I,r(I,1),lu,stretch[0],push[0]); add(I[:-1],I[1:],lv,stretch[1],push[1]); add(I[:-1],r(I,1)[1:],dg[0],shear,shear); add(I[1:],r(I,1)[:-1],dg[1],shear,shear)
    for k,g in ((2,1.),(4,.5)):
        c=sum(r(lu,q) for q in range(k)); add(I,r(I,k),c*(.97 if k==2 else .90),0,bend*g); d=sum(lv[q:len(lv)-k+1+q] for q in range(k)); add(I[:-k],I[k:],d*(.97 if k==2 else .90),0,bend*g)
    a,b,l,s,c=(np.concatenate(q) for q in zip(*E)); return np.stack([a,b],1).astype(np.int32),l,s,c
_CPP=r"""
#include <cmath>
#include <vector>
#include <algorithm>
typedef double D;
// position based cloth with many small steps. A,B (S+1, nb, 3): bones of the hands at every step, Q (S, np, 3): where the held points are
extern "C" D cloth(int n,D*x,D*p,const D*w,int ne,const int*E,const D*L,const D*KT,const D*KC,const D*rest,int S,int nb,const D*A,const D*B,const D*ra,const D*rb,const D*mu,int np,const int*pin,const D*Q,const D*g,D damp,D thick,D rub,int iters,D most,int M,int N,const D*axis,int own0,int own1,int*worst){
  std::vector<int> pr; std::vector<float> X(n),Y(n),Z(n); std::vector<int> hit(n); const int H=1<<15; std::vector<int> head(H),nxt(n),q(3*n); const D reach=thick*1.45; std::vector<D> lay(n,0.);
  for(int s=0;s<S;s++){
    for(int i=0;i<n;i++) if(w[i]>0) for(int a=0;a<3;a++){ D v=std::min(most,std::max(-most,(x[3*i+a]-p[3*i+a])*damp)); p[3*i+a]=x[3*i+a]; x[3*i+a]+=v+g[a]; }
    for(int k=0;k<np;k++) for(int a=0;a<3;a++){ p[3*pin[k]+a]=x[3*pin[k]+a]; x[3*pin[k]+a]=Q[3*(s*np+k)+a]; }
    if(s%6==0){ // who is near whom
      pr.clear(); std::fill(head.begin(),head.end(),-1); D lo[3]={1e9,1e9,1e9}; for(int i=0;i<n;i++) for(int a=0;a<3;a++) lo[a]=std::min(lo[a],x[3*i+a]);
      auto key=[&](int a,int b,int c){ return ((unsigned)a*73856093u^(unsigned)b*19349663u^(unsigned)c*83492791u)&(H-1); };
      for(int i=0;i<n;i++){ for(int a=0;a<3;a++) q[3*i+a]=(int)((x[3*i+a]-lo[a])/reach)+1; int h=key(q[3*i],q[3*i+1],q[3*i+2]); nxt[i]=head[h]; head[h]=i; }
      for(int i=0;i<n;i++) for(int a=-1;a<2;a++) for(int b=-1;b<2;b++) for(int c=-1;c<2;c++){ int u=q[3*i]+a,v=q[3*i+1]+b,t=q[3*i+2]+c; for(int j=head[key(u,v,t)];j>=0;j=nxt[j]) if(j>i&&q[3*j]==u&&q[3*j+1]==v&&q[3*j+2]==t){ D e=0,r=0; for(int o=0;o<3;o++){ D d=x[3*i+o]-x[3*j+o]; e+=d*d; d=rest[3*i+o]-rest[3*j+o]; r+=d*d; } if(e<reach*reach&&r>thick*thick*1.56){ pr.push_back(i); pr.push_back(j); } } }
    }
    if(s%6==0) for(int j=0;j<N;j++){ int f=0; D lo=1e9; for(int i=0;i<M-7;i++){ const D*y=x+3*(i*N+j); D h=y[0]*axis[0]+y[1]*axis[1]+y[2]*axis[2]; if(h<lo){ lo=h; f=i; } } D under=std::min(1.,std::max(0.,(M-8-f)/6.)); for(int i=0;i<M;i++) lay[i*N+j]=thick*under*std::min(1.,std::max(0.,(f-i)/3.)); }      // rows between cuff and fold lie on top of the others
    for(int it=0;it<iters;it++){ bool fw=(s+it)%2==0;
      for(int e_=0;e_<ne;e_++){ int e=fw?e_:ne-1-e_,i=E[2*e],j=E[2*e+1]; D W=w[i]+w[j]; if(W==0) continue; D d0=x[3*j]-x[3*i],d1=x[3*j+1]-x[3*i+1],d2=x[3*j+2]-x[3*i+2],l=std::sqrt(d0*d0+d1*d1+d2*d2)+1e-12,c=l-L[e],f=c>0?KT[e]:KC[e]; if(f==0) continue; if(c>.35*L[e]) f=std::max(f,.6); f*=c/(l*W); D a=f*w[i],b=f*w[j]; x[3*i]+=d0*a; x[3*i+1]+=d1*a; x[3*i+2]+=d2*a; x[3*j]-=d0*b; x[3*j+1]-=d1*b; x[3*j+2]-=d2*b; } }
    for(size_t e=0;e<pr.size();e+=2){ int i=pr[e],j=pr[e+1]; D W=w[i]+w[j]; if(W==0) continue; D d[3],l2=0; for(int a=0;a<3;a++){ d[a]=x[3*j+a]-x[3*i+a]; l2+=d[a]*d[a]; } if(l2>=thick*thick) continue; D l=std::sqrt(l2)+1e-12,f=(l-thick)/(l*W)*.6; for(int a=0;a<3;a++){ x[3*i+a]+=d[a]*f*w[i]; x[3*j+a]-=d[a]*f*w[j]; D r=((x[3*j+a]-p[3*j+a])-(x[3*i+a]-p[3*i+a]))*rub/W; x[3*i+a]+=r*w[i]; x[3*j+a]-=r*w[j]; } }
    for(int i=0;i<n;i++){ X[i]=x[3*i]; Y[i]=x[3*i+1]; Z[i]=x[3*i+2]; }
    for(int b=0;b<nb;b++){ const D*a0=A+3*((s+1)*nb+b),*b0=B+3*((s+1)*nb+b),*a1=A+3*(s*nb+b),*b1=B+3*(s*nb+b); D u[3]={b0[0]-a0[0],b0[1]-a0[1],b0[2]-a0[2]},l2=u[0]*u[0]+u[1]*u[1]+u[2]*u[2]+1e-12; float R=std::max(ra[b],rb[b])+.5*std::sqrt(l2)+.002+thick,c0=a0[0]+.5*u[0],c1=a0[1]+.5*u[1],c2=a0[2]+.5*u[2]; R*=R; int m=0;
      for(int i=0;i<n;i++){ float d0=X[i]-c0,d1=Y[i]-c1,d2=Z[i]-c2; hit[m]=i; m+=d0*d0+d1*d1+d2*d2<R; }
      for(int h_=0;h_<m;h_++){ int i=hit[h_]; if(w[i]==0) continue; D y[3],e[3],t=0,d2=0; for(int a=0;a<3;a++){ y[a]=x[3*i+a]-a0[a]; t+=y[a]*u[a]; } t=std::min(1.,std::max(0.,t/l2)); D r=ra[b]+(rb[b]-ra[b])*t+(b>=own0&&b<own1?lay[i]:0.); for(int a=0;a<3;a++){ e[a]=y[a]-u[a]*t; d2+=e[a]*e[a]; } if(d2>=r*r) continue; D d=std::sqrt(d2)+1e-12,h=std::min(r-d,.004),z[3],q_=0,zz=0; for(int a=0;a<3;a++){ e[a]/=d; x[3*i+a]+=e[a]*h; z[a]=x[3*i+a]-p[3*i+a]-((a0[a]-a1[a])*(1-t)+(b0[a]-b1[a])*t); q_+=z[a]*e[a]; } for(int a=0;a<3;a++){ z[a]-=q_*e[a]; zz+=z[a]*z[a]; } D f=std::min(1.,mu[b]*h/(std::sqrt(zz)+1e-12)); for(int a=0;a<3;a++) x[3*i+a]-=z[a]*f; } }
    for(int k=0;k<np;k++) for(int a=0;a<3;a++) x[3*pin[k]+a]=Q[3*(s*np+k)+a];
  }
  D far=0; for(int i=0;i<n;i++){ D d=0; for(int a=0;a<3;a++) d+=std::fabs(x[3*i+a]-p[3*i+a]); if(d>far){ far=d; *worst=i; } } return far;
}"""
def _solver():
    """threads, hands, weight, cloth against cloth (compiled once, kept in the build folder)"""
    import ctypes; so=f'{CACHE}/libturn_{zlib.crc32(_CPP.encode()):08x}.so'
    if not os.path.exists(so): src=f'{so[:-3]}.{os.getpid()}'; open(src+'.cpp','w').write(_CPP); os.system(f'g++ -O3 -march=native -ffast-math -shared -fPIC {src}.cpp -o {src}.so && mv {src}.so {so}; rm -f {src}.cpp')
    f=ctypes.CDLL(so).cloth; c=ctypes; f.restype=c.c_double; d=lambda a:a.ctypes.data_as(c.POINTER(c.c_double)); i=lambda a:np.ascontiguousarray(a,np.int32).ctypes.data_as(c.POINTER(c.c_int)); D=lambda a:d(np.ascontiguousarray(a,np.float64)); r=c.c_double
    def run(x,p,w,E,L,KT,KC,rest,A,B,ra,rb,mu,pin,Q,g,damp,thick,rub,iters,axis,own,M,N,most=.0025):
        z=c.c_int(0); far=f(len(x),d(x),d(p),D(w),len(L),i(E),D(L),D(KT),D(KC),D(rest),len(A)-1,len(ra),D(A),D(B),D(ra),D(rb),D(mu),len(pin),i(pin),D(Q),D(g),r(damp),r(thick),r(rub),iters,r(most),M,N,D(axis),own[0],own[1],c.byref(z)); return far,z.value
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
POP=6.55
def hands(t):
    """the hands at the time t: name -> (columns f,t,n, place of the wrist, size, sculpts and how far between them). mL,mR mother's, dL,dR father's left and right hand"""
    H={}; up=lambda *k:way(t,*k)
    # hers: half distance, height, tilt (the heel side is longer), middle, depth, how closed. She draws the bag off, comes back, takes the cuff; she pulls while she speaks: over the wrist, over the fingers
    D,z,h,x,y,u=up((.08,(.052,.222,0,0,.002,1)),(.20,(.053,.215,0,0,.002,1)),(.62,(.050,.640,0,0,.002,1),'in'),(.80,(.130,.420,0,0,.002,0)),(1.25,(.061,-.022,.004,0,.002,.2),'out'),(1.42,(.046,-.028,.004,0,.002,1.)),(1.60,(.046,-.026,.004,0,.002,1.)),
                 (2.50,(.046,-.026,.004,0,.002,1)),(2.62,(.047,-.031,.004,0,.002,1)),(2.98,(.060,.040,.006,0,-.014,1),'io'),(3.20,(.064,.080,.008,0,-.014,1),'lin'),(3.60,(.055,.166,.010,0,-.014,1),'out'),(3.92,(.050,.176,.010,0,-.014,1)),(4.62,(.050,.176,.010,0,-.014,1)),(4.95,(.051,.170,.012,0,-.014,1)),(5.40,(.050,.174,.012,0,-.014,1)),(6.38,(.049,.166,.018,0,-.014,1)),(6.50,(.049,.168,.018,0,-.014,1)),
                 (6.58,(.040,.190,.014,-.008,-.010,1),'lin'),(6.75,(.038,.180,.012,-.008,-.008,1)),(7.08,(.040,.200,.013,-.008,-.008,1)))      # the jerk; then all four lift it up a little
    for s,q in ((1,'mL'),(-1,'mR')): R=frame(q[1],(-s*.55,-.12,-.83),(-s*.05,-1.,.10)); c=np.array([x+s*D,y,z-s*h]); H[q]=(R,c-R@PINCH*KM,KM,('open','pinch',u) if q=='mR' or t<7.1 else ('pinch','stroke',way(t,(7.08,0.),(7.5,1.))[()]))      # at the end her thumb smooths the ribs
    # his right hand stands there with the sock on, the toe between its fingers; holds still while she pulls; then it is his turn: a first tug, the heel is stuck, a long pull, the toe
    x,z,f,u=up((4.62,(0.,.150,-.06,1.)),(4.98,(.002,.090,-.05,1.)),(5.40,(.002,.086,-.05,1.)),(5.85,(.004,.016,-.02,1.),'in'),(6.38,(.012,-.080,-.05,1.),'lin'),(6.50,(.014,-.092,-.06,1.),'lin'),
               (6.58,(.074,-.078,-1.0,1.),'lin'),(6.67,(.094,-.090,-1.0,1.),'lin'),(6.83,(.098,-.088,-1.0,1.)),(7.08,(.100,-.074,-1.0,1.)))
    R=frame('R',(f,0,1.),(0,-1.,0)); H['dR']=(R,np.array([x,-.012,z])-R@PINCH*KD,KD,('open','beak',u))
    # his left hand comes from below and takes the heel
    x,z,f,u=up((5.20,(-.190,-.260,.70,0)),(5.80,(-.074,.026,.62,0),'out'),(6.05,(-.060,.040,.60,1)),(6.50,(-.060,.038,.60,1)),(6.58,(-.090,.030,.95,1),'lin'),(6.75,(-.097,.034,1.0,1)),(7.08,(-.093,.048,1.0,1)))
    R=frame('L',(f,0,1.),(.10,-1.,0)); H['dL']=(R,np.array([x,-.010,z])-R@PINCH*KD,KD,('open','pinch',u)); return H
def bones(H,soft=.0033,inside=False):
    """the hands as thick lines for the cloth: from, to, radius, radius, friction. inside: his right hand is in the sock, the cloth keeps clear of all its tips"""
    A=[];B=[];ra=[];rb=[];mu=[]; own=(0,0)
    for q,(R,o,k,g) in H.items():
        n0=len(A)
        F,P,T=between(*g); w=np.array([-1.,0,0]); L=[(c,[0,0,-.0031 if j<2 or q=='dR' else .0016][u],[0,-.0008,-.0012][u]) for j,f in enumerate(F) for u,c in enumerate(f)]+[(c,.0010,0) for c in P]+[(c,[.0006,.0004,-.0025][u],[0,.0006,.0016][u]) for u,c in enumerate(T)]+[((np.array([-.002,0,0]),w*.10,.0275,.0290),.0010,0),((w*.10,w*.25,.0290,.041),.001,0)]
        for (a,b,r0,r1),e,v in L: e=max(e,.0004) if inside and q=='dR' else e; v=np.array([0,0,v]); A.append(R@((np.asarray(a)+v)*k)+o); B.append(R@((np.asarray(b)+v)*k)+o); ra.append(r0*k+soft+e); rb.append(r1*k+soft+e); mu.append(.14 if q[0]=='d' else .2)
        if q=='dR': own=(n0,len(A))
    return np.array(A),np.array(B),np.array(ra),np.array(rb),np.array(mu),own
def held(t,H,R,cuff=True,heel=False):
    """the points of the cloth that lie between thumb and fingers: numbers and places. The corners of the cuff lie double, so do the toe and (heel=True) the heel. cuff=False: she has not taken it yet"""
    M,N=R.shape[:2]; S=np.r_[0,np.cumsum(np.linalg.norm(np.diff(R,axis=0),axis=2).mean(1))]; du=np.linalg.norm(R[0]-np.roll(R[0],-1,0),axis=1).mean(); I=[];X=[]
    for q,jc,s in (('mL',0,1),('mR',N//2,-1)) if cuff else ():
        A,o,k,_=H[q]; c=A@PINCH*k+o; n=A[:,2]; up=np.array([0,0,1.]); up=up-n*(up@n); up/=np.linalg.norm(up); out=np.cross(up,n)*s; out=out if out[0]*s>0 else -out
        for i in range(8):
            for d in range(-7,8):
                v=.012-S[i]; h=.011-abs(d)*du
                if v*v+h*h<.0125**2: I.append(i*N+(jc+d)%N); X.append(c+up*v+out*h+n*(THICK/2*np.sign(d)*(-s) if d else 0))      # columns before the instep and behind the heel belong to the side of the camera
    if heel:
        A,o,k,_=H['dL']; c=A@PINCH*k+o; n=A[:,2]; out=-A[:,0]; dn=np.cross(out,n); dn=dn*np.sign(-dn[2]); dh=np.linalg.norm(R[38,N//2]-R[38,N//2+1]); Sh=np.r_[0,np.cumsum(np.linalg.norm(np.diff(R[:,N//2],axis=0),axis=1))]
        for i in range(33,44):
            for d in range(-5,6):
                v=Sh[i]-Sh[38]; h=.011-abs(d)*dh
                if v*v+h*h<.0120**2: I.append(i*N+(N//2+d)%N); X.append(c+dn*v+out*h-n*(THICK/2*np.sign(d) if d else 0)*-1)
    A,o,k,_=H['dR']; f,tt,n=A.T; c=A@(PINCH+[way(t,(6.2,0.),(6.5,.005),(6.58,.002,'lin'))[()],0,0])*k+o; Sm=S[-1]
    for i in range(M-5,M):
        for j in range(N): a=2*np.pi*j/N; wide=np.linalg.norm(R[i,0]-R[i,N//2])/2; X.append(c+f*(Sm-S[i]-(.010 if t<POP else .034))+tt*np.cos(a)*wide+n*(-THICK/2*np.sign(round(np.sin(a),6))*min(1.,abs(np.sin(a))*3))); I.append(i*N+j)
    return np.array(I),np.array(X)
def begin(R):
    """the sock drawn over his hand, still inside out, the cuff turned back by three centimetres"""
    M,N=R.shape[:2]; S=np.r_[0,np.cumsum(np.linalg.norm(np.diff(R,axis=0),axis=2).mean(1))]; a=np.arange(N)/N*2*np.pi; H=hands(T0); A,o,k,_=H['dR']; tip=A@np.array([.137,0,0])*k+o; f=A[:,0]; band=.030; X=[]; cap=.016
    wx=np.linalg.norm(R[:,0]-R[:,N//2],axis=1)/2; wy=np.linalg.norm(R[:,N//4]-R[:,3*N//4],axis=1)/2; lf=S[-1]-band
    for i in range(M):
        q=S[-1]-S[i]; inner=q<=lf; down=q if inner else lf-(q-lf); c=tip+f*(cap-down); g=0 if inner else .0075*min(1,(q-lf)/.006); h=down-cap      # h: how far below the finger tips
        need=np.interp(h,[-.02,0,.015,.05,.085,.105,.135,.17,.3],[.012,.032,.042,.050,.059,.054,.038,.037,.042]); deep=np.interp(h,[-.02,0,.02,.05,.085,.105,.135,.17,.3],[.006,.026,.036,.038,.038,.036,.033,.033,.038]); fore=np.interp(h,[-.02,.0,.02,.06,.10,.135,.17],[.012,.014,.016,.016,.010,0,0]); bump=.006*np.exp(-((S[i]-.140)/.015)**2)*np.clip(-np.cos(a),0,1)**1.5
        X.append(c+np.outer(np.cos(a)*(max(wx[i],need)+g+bump),[1.,0,0])+np.outer(np.sin(a)*(max(wy[i],deep)+g),[0,1.,0])+A[:,2]*fore)
    return np.array(X)
def simulate(steps=150,parts='ab',settle=1800,say=print):
    """the whole handling as poses on twos: {pose i: (row, column, 3)}, pose i = i/12 s. Nothing here knows how a sock looks; it follows from yarn, hands and weight.
    a: up to the pop, b: after the pop, the finished sock (a replacement part with a real heel)"""
    R,_,_=pattern(); M,N=R.shape[:2]; rest=np.ascontiguousarray(R.reshape(-1,3)); run=_solver(); out={}; i1=int(POP*FPS)
    def go(E,ts,x,p,start=None,u=(0,1),damp=.93,iters=2,cuff=True,heel=False,leave=(),bulk=1.,rim=False):
        """start: the held points move from here to their places while u goes from u[0] to u[1]"""
        Hs=[{q:h for q,h in hands(t).items() if q not in leave} for t in ts]; B=[bones(h,inside=t<POP) for h,t in zip(Hs,ts)]; held_=[held(t,h,R,cuff,heel) for t,h in zip(ts,Hs)]; I=held_[0][0]; Q=np.stack([h[1] for h in held_[1:]])
        if start is not None: v=np.clip(np.linspace(*u,len(Q)),0,1)[:,None,None]; v=v*v*(3-2*v); Q=start[I][None]*(1-v)+Q*v
        if rim: J=np.setdiff1d(np.arange(2*N),I); I=np.r_[I,J]; Q=np.concatenate([Q,np.repeat(start[J][None],len(Q),0)],1)      # the edge of the cuff stays where she has turned it back
        w=np.ones(len(x)); w[I]=0; return run(x,p,w,*E,rest,np.stack([b[0] for b in B]),np.stack([b[1] for b in B]),B[0][2],B[0][3],B[0][4],I.astype(np.int64),np.ascontiguousarray(Q),np.array([0,.00003,-.00011]),damp,THICK,.05,iters,Hs[-1]['dR'][0][:,0],B[0][5] if bulk else (0,0),M,N)
    def tell(i,x,p,far,z,E): E,L=E[:2]; n=len(rest)*2-N; l=np.linalg.norm(x[E[:n,1]]-x[E[:n,0]],axis=1)/L[:n]; v=np.linalg.norm(x-p,axis=1)*1000; say(f'{i/FPS:.2f} s: moving {np.median(v):.3f} {np.percentile(v,95):.3f} {far*1000:.3f} mm at {divmod(z,N)}, yarn {np.percentile(l,2):.2f} .. {np.percentile(l,98):.2f}, longest {l.max():.2f} at {divmod(int(E[int(l.argmax()),0]),N)}')
    if 'a' in parts:
        E=threads(R,.30); hers=('mL','mR','dL'); x=begin(R).reshape(-1,3).copy(); p=x.copy(); far,z=go(E,[T0]*(settle+1),x,p,x.copy(),(0,1.35),cuff=False,leave=hers,rim=True); tell(0,x,p,far,z,E); out[0]=x.copy(); alone=x.copy(); j=15      # his hand alone; at j her fingers arrive
        for i in range(j,j+3): far,z=go(E,np.linspace(i/FPS,(i+1)/FPS,steps*2+1),x,p,alone,((i-j)/3,(i-j+1)/3),leave=('dL',)); out[i+1]=x.copy()
        far,z=go(E,[T0]*(settle//2+1),x,p,leave=('dL',)); i0=30; out[j+4]=x.copy(); tell(j+4,x,p,far,z,E)      # she holds it, he waits, up to pose i0
        for i in range(i0,i1): far,z=go(E,np.linspace(i/FPS,(i+1)/FPS,steps+1),x,p); out[i+1]=x.copy(); i%12==0 and tell(i+1,x,p,far,z,E)
    if 'b' in parts:
        E=threads(R); t=(i1+1)/FPS; q=np.radians(-20); m=hands(t); c=(m['mL'][0]@PINCH*KM+m['mL'][1]+m['mR'][0]@PINCH*KM+m['mR'][1])/2; X=rest-[0,0,rest[:N,2].mean()]; x=np.stack([X[:,0]*math.cos(q)-X[:,2]*math.sin(q),X[:,1],X[:,0]*math.sin(q)+X[:,2]*math.cos(q)],1)+c+[0,0,.012]; x=np.ascontiguousarray(x); p=x.copy()
        far,z=go(E,[t]*(settle+1),x,p,x.copy(),(0,1.35),bulk=0,heel=True); tell(i1+1,x,p,far,z,E); out[i1+1]=x.copy()
        for i in range(i1+1,86): far,z=go(E,np.linspace(i/FPS,(i+1)/FPS,steps+1),x,p,bulk=0,heel=True); out[i+1]=x.copy(); i%6==0 and tell(i+1,x,p,far,z,E)
        y=x.reshape(M,N,3); say('heel',y[28:46,32].round(3).tolist())
    return {k:v.reshape(M,N,3).astype(np.float32) for k,v in sorted(out.items())}

# ================= what one sees =================
from scipy.spatial import cKDTree
RIGHT=mix(MUSTARD,'#ffc832',.42); WRONG=mix(MUSTARD,'#72552f',.60); DYE=.46      # the right side has kept its colour, the wrong side is dull and felted; heel and toe are knitted from a darker yarn
DOT='#fff0cc'      # the pattern: cream dots, knitted in, that only the right side shows; the loose pale threads of the wrong side are the back of it
class Rig:
    """the least that parents_body.Soft needs to know of a body: one joint"""
    def __init__(s,parent=None,name='turn'): s.root=joint(parent,name=name); s.soft=[]; s.fibres=0; s.name=name
    def fk(s,_): return dict(a=np.eye(4))
def two_tone(right,wrong,vary=.24,trans=.14,dot=None):
    """yarn that is seen from both sides: the point attribute 'side' tells which (0 the wrong side, 1 the right side). dot: colour of the stitches whose attribute 'dot' is 1, on the right side only"""
    k=('twotone',lin(right),lin(wrong),vary,trans,lin(dot) if dot else 0)
    if k not in felt._M:
        m=bpy.data.materials.new('twotone'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; n.clear(); a=n.new('ShaderNodeAttribute'); a.attribute_name='side'; x=n.new('ShaderNodeMix'); x.data_type='RGBA'; l.new(a.outputs['Fac'],x.inputs['Factor']); x.inputs[6].default_value=(*lin(wrong),1); x.inputs[7].default_value=(*lin(right),1)
        if dot: b=n.new('ShaderNodeAttribute'); b.attribute_name='dot'; z=n.new('ShaderNodeMix'); z.data_type='RGBA'; l.new(b.outputs['Fac'],z.inputs['Factor']); z.inputs[6].default_value=(*lin(right),1); z.inputs[7].default_value=(*lin(dot),1); l.new(z.outputs[2],x.inputs[7])
        h=n.new('ShaderNodeHairInfo'); q=n.new('ShaderNodeMath'); q.operation='MULTIPLY_ADD'; l.new(h.outputs['Random'],q.inputs[0]); q.inputs[1].default_value=vary; q.inputs[2].default_value=1-vary*.5; v=n.new('ShaderNodeVectorMath'); v.operation='SCALE'; l.new(x.outputs[2],v.inputs[0]); l.new(q.outputs[0],v.inputs['Scale'])
        d=n.new('ShaderNodeBsdfDiffuse'); t=n.new('ShaderNodeBsdfTranslucent'); s=n.new('ShaderNodeMixShader'); s.inputs[0].default_value=trans; o=n.new('ShaderNodeOutputMaterial'); l.new(v.outputs[0],d.inputs[0]); l.new(v.outputs[0],t.inputs[0]); l.new(d.outputs[0],s.inputs[1]); l.new(t.outputs[0],s.inputs[2]); l.new(s.outputs[0],o.inputs[0]); felt._M[k]=m
    return felt._M[k]
class Knit:
    """the sock itself: every stitch is a loop of real yarn, so the V of the right side and the ripples of the wrong side are the two sides of the same thread. lay(X): the poses of simulate()"""
    H=.0041; YR=.00128; NST=52; CUFF=.034; PHASE=.25; LEG=((0,12),(1,18)); FOOT=((0,4),(1,10),(2,16),(3,22))      # the rows of dots: (shifted or not, between which rows of stitches their middle lies)
    def __init__(s,parent=None,fuzz=1.):
        s.P=P=Rig(parent,'sock'); R,h0,h1=pattern(); M,N=R.shape[:2]; s.MN=M,N; S=Sew(); ids=S.points(R); gu=np.linalg.norm(R[0]-np.roll(R[0],-1,0),axis=1).mean(); gv=np.r_[0,np.cumsum(np.linalg.norm(np.diff(R,axis=0),axis=2).mean(1))]; S.grid('sock',np.c_[ids,ids[:,:1]],np.arange(N+1)*gu,-gv[:,None],flip=False); X,F,U,_=S.done()
        c=s.c=Soft(P,'sock',X,F,U,{'a':1.}); c.patch=S.patch
        if (c.N[ids[10]]*(R[10]-R[10].mean(0))).sum()<0: S=Sew(); S.points(R); S.grid('sock',np.c_[ids,ids[:,:1]],np.arange(N+1)*gu,-gv[:,None],flip=True); X,F,U,_=S.done(); P.soft.clear(); c=s.c=Soft(P,'sock',X,F,U,{'a':1.}); c.patch=S.patch
        c.skin(fabric('wool',mix(MUSTARD,'#4a2c05',.66),scale=12.),.0026); s.knit(R,h0,h1); s.extras(R,h0,h1,fuzz)
    def yarn(s,runs,right,wrong,r,name,ply=3):
        """like Soft.yarn, but the yarn knows on which side of the cloth it runs"""
        c=s.c; dot=len(runs[0])>3; o=c.yarn([q[:3] for q in runs],r,two_tone(right,wrong,dot=DOT if dot else None),ply=ply,turn=6.2,name=name,piece='sock')
        if dot: a=o.data.attributes.new('dot','FLOAT','POINT'); a.data.foreach_set('value',np.tile(np.concatenate([q[3] for q in runs]),ply).astype(np.float32))
        h=np.concatenate([np.broadcast_to(np.asarray(q[2],float),(len(q[0]),)) for q in runs]); a=o.data.attributes.new('side','FLOAT','POINT'); a.data.foreach_set('value',np.tile(np.clip(.5+h/.0012,0,1),ply).astype(np.float32)); return o
    def knit(s,R,h0,h1):
        c=s.c; M,N=s.MN; H,yr,Nst=s.H,s.YR,s.NST; n=M; L=np.linalg.norm(np.diff(R[:,np.r_[0:N,0]],axis=0),axis=2); m=10; T=np.arange(Nst*m+1)/m; col=T/Nst*N; J=np.arange(N+1); u=np.arange(len(T)); A,B=[],[]
        def row(i,w=None,sp_=None,rib=0.):
            t=T if w is None else w; x,y,z=_loops(t,.21,.84); i=np.broadcast_to(i,t.shape); co=t/Nst*N; sp_=np.interp(co,J,L[min(int(i.mean()),n-2)]) if sp_ is None else sp_; g=np.where(np.floor(t)%4<2,1,-1)*rib; return np.clip(i+y*H/np.maximum(sp_,.0008)*(1+.10*np.sin(t*2.3+i)),0,n-1.001),(co+x*N/Nst)%N,-yr*.92*z*(1-rib+rib*g)+g*yr*.80      # g: two stitches right, two stitches wrong
        mid=lambda p:[round((a+.5*p+s.PHASE)*Nst/7)%Nst for a in range(7)]
        def dots(q,w):
            """which stitches of row w (counted from the ribs, or from the heel) are cream. Dots of 4 x 4 stitches without their corners, seven round the sock, every other row of dots shifted by half; none in the ribs, the heel, the toe"""
            g=np.floor(T+1e-6)%Nst; y=np.zeros(len(T))
            for p,v in q:
                if abs(w-v)<2:
                    for z in mid(p): y=np.maximum(y,np.abs((g+.5-z+Nst/2)%Nst-Nst/2)<(2 if abs(w-v)<1 else 1))
            return y
        way=np.r_[0,np.cumsum(L.mean(1))]; at=lambda l:np.interp(l,way,np.arange(n)); l0,l1,l2,l3=.0022,way[h0]-H*.5,way[h1]+H*.5,way[-1]-.0024; f0=len(np.arange(l0,s.CUFF,H))
        for l in np.linspace(l0,l1,int(round((l1-l0)/H))+1): A.append((*row(at(l),rib=float(l<s.CUFF)),dots(s.LEG,len(A)+.5)))
        nl=len(A)
        for l in np.linspace(l2,l3,int(round((l3-l2)/H))+1): A.append((*row(at(l)),dots(s.FOOT,len(A)-nl+.5))) if l<l3-.040 else B.append(row(at(l)))
        s.where=[(at(np.linspace(l0,l1,round((l1-l0)/H)+1)[v-1:v+1].mean() if q is s.LEG else l2+(v-.5)*H),z/Nst*N) for q in (s.LEG,s.FOOT) for p,v in q for z in mid(p)]      # row and column of the middle of every dot
        ia,ib=h0,h1; cum=np.vstack([np.zeros(N+1),np.cumsum(L[ia:ib],0)]); ci=np.stack([np.interp(col,J,g) for g in cum]); tot=ci[-1]      # the turned heel: rows that meet along a slanting line
        def place(want): g=np.clip((ci<=want).sum(0)-1,0,len(cum)-2); return ia+g+np.clip((want-ci[g,u])/(ci[g+1,u]-ci[g,u]+1e-9),0,1),(ci[g+1,u]-ci[g,u])
        for b in range(60):
            D=(b+.6)*H; ok=D<tot/2-.1*H
            if not ok.any(): break
            for want in (D,tot-D):
                pos,sp_=place(want); e=np.flatnonzero(np.diff(np.r_[False,ok,False].astype(int)))
                for a0,a1 in zip(e[::2],e[1::2]):
                    if a1-a0>m: k_=np.linspace(a0,a1-1,len(T)); (B if b>2 else A).append((*row(np.interp(k_,u,pos),np.interp(k_,u,T),np.interp(k_,u,sp_)),*([] if b>2 else [np.zeros(len(T))])))      # every row has the same number of points: then quick.py draws it
        d='#6b3f06'; s.yarn(A,RIGHT,WRONG,yr,'knit'); s.yarn(B,mix(RIGHT,d,DYE*.9),mix(WRONG,d,DYE),yr,'knit2'); s.heel=place(tot/2)[0],tot,col; s.stitches=sum(len(r[0]) for r in A+B)//m
    def extras(s,R,h0,h1,fuzz):
        """the wrong side has a thick seam across the toe and loose ends; both sides have a halo of fine wool, the wrong side more of it"""
        c=s.c; M,N=s.MN; q=np.random.default_rng(12); e=np.linspace(-N/2+.4,N/2-.4,90); s.yarn([(np.full(90,M-1.4),e%N,np.full(90,-.0024))],MUSTARD,mix(WRONG,'#6a3f08',.35),.0017,'ridge'); O=[]
        for j in np.linspace(-N/2+1,N/2-1,40)+q.normal(0,.25,40): t=np.linspace(-1,1,6); O.append((np.clip(M-2.0+t*1.0,0,M-1.001),(j+t*.7)%N,-.0036-.0008*np.cos(t*1.5)))
        pos,tot,col=s.heel
        for w in np.flatnonzero(tot>5*s.H)[::12]:
            for g in (-1,1): t=np.linspace(-1,1,5); O.append((pos[w]+t*.55*q.uniform(.8,1.2),(col[w]+g*t*.62)%N,-.0030-.0008*(1-t*t)))
        s.yarn(O,mix(RIGHT,'#fff0c8',.1),mix(WRONG,'#fff0c8',.22),.0010,'seam',ply=2)
        C=np.array([(lambda a,b:(R[int(a),int(b)%N]*(1-a%1)+R[int(a)+1,int(b)%N]*(a%1)))(i,j) for i,j in s.where]); near=lambda P:cKDTree(C).query(P)[0]<.0088; c.fuzz(int(1500*fuzz),.0030,.00009,mix(DOT,'#ffffff',.1),18,h=.0022,lift=.75,curl=1.2,spread=1.,vary=.2,trans=.2,keep=near,name='halodots')
        for nm,g,k,co,L,sp_ in (('halo',1,11000,mix(RIGHT,'#fff0c0',.10),.0030,1.),('halo2',-1,16000,mix(WRONG,'#fff0c0',.16),.0046,1.1)): c.fuzz(int(k*fuzz),L,.00009,co,7+g,h=g*.0022,lift=.75*g,spread=sp_,curl=1.2,vary=.3,trans=.2,name=nm,keep=(lambda P:~near(P)) if g>0 else None)
        # ends of yarn that were never sewn in: they disappear inside while the sock is turned
        s.end=np.array([[8.,N*.86],[17.,N*.66],[30.,N*.80],[46.,N*.70],[60.,N*.83],[69.,N*.70]]); f,st=c.on_grid('sock',s.end[:,0],s.end[:,1]); s.er=Ride(c,f,st); s.el=np.array([.030,.046,.026,.040,.052,.034]); s.eq=q.normal(size=(6,3)); s.show=np.ones(6); k=22
        class Hang:
            @staticmethod
            def at(c):
                O,T,B_,Nn=s.er.frame(c); t=np.linspace(0,1,k); out=-Nn*.05+T*.8*np.sign(s.eq[:,:1])+B_*.25; D=out[:,None]*((1-t)**3*1.1+.01)[None,:,None]+(np.array([0,0,-1.])+s.eq*np.array([.28,.10,.2]))[:,None]*(t*1.4+.03)[None,:,None]; D/=np.linalg.norm(D,axis=2)[...,None]; P=O[:,None]-Nn[:,None]*.0032+np.cumsum(D,1)*(s.el*s.show/k)[:,None,None]; x=np.cross(D,[.31,.2,.93]); x/=np.linalg.norm(x,axis=2)[...,None]; y=np.cross(D,x); w=t*s.el[:,None]/.0080*2*np.pi+s.eq[:,:1]; am=.0013*np.minimum(1,t*4)*s.show[:,None]; P=P+x*(am*np.cos(w))[...,None]+y*(am*np.sin(w))[...,None]; return PB._ply(P.reshape(-1,3),[k]*6,np.tile([.31,.2,.93],(6*k,1)),.0011*float(1),3,6.5)
        c.hairs(Hang,.0011*.54,k,fibre(mix(WRONG,DOT,.65),.2,.15),'ends')
    def lay(s,X,shift=(0,0,0),done=False):
        """X: rows x columns x 3. A loose end is drawn in while the edge of the cuff comes over it; done: the right side is outside, all ends are inside"""
        a=slice(int(s.MN[1]*.62),int(s.MN[1]*.88)); z=X[s.end[:,0].astype(int)][:,a,2].mean(1); s.show=np.clip((z-X[0,a,2].mean()-.008)/.035,0.,1.)*(0. if done else 1.)*(s.end[:,0]>12); c=s.c; c.x=np.asarray(X,float).reshape(-1,3)+shift; c.fine(); c.redress()

def frames(kind): return cones(kind) if isinstance(kind,str) else between(*kind)
class Hand:
    """one hand with its arm: a set of sculpts of stuffed felt that replace each other. side: L R, who: DAD or MOM, sleeve: an oatmeal cardigan instead of a bare forearm, ring: a thin wedding ring"""
    def __init__(s,side,who,parent=None,sleeve=False,ring=False,nap=1.): s.side=side; s.who=who; s.j=joint(parent,name='hand'+side); s.set={}; s.ring=ring; s.nap=nap; s.sleeve=sleeve; s.arm=.20 if sleeve else .36; s.name=('m' if sleeve else 'd')+side; sleeve and s.knit()
    def at(s,P): return local(P,s.side)
    def sculpt(s,kind):
        if kind in s.set: return s.set[kind]
        j=joint(s.j,name='sculpt'); d=s.who; sk=d['skin']; m=mat('wool',_dark(sk),scale=8.,bump=.4); N=hand_shape(kind,arm=s.arm); r=PB._keep('turnhand',(repr(kind),s.arm,N(np.random.default_rng(1).uniform(-.05,.13,(300,3))).round(8)),lambda:(lambda d:dict(v=d.vertices,f=d.tris))(meshing.mesh_sdf(N,cell=.0017))); W=s.at(r['v']); F=r['f']; v=np.einsum('ij,ij->i',W[F[:,0]],np.cross(W[F[:,1]],W[F[:,2]])).sum(); F=np.ascontiguousarray(F if v>0 else F[:,::-1]); o=mesh('hand',W,(F,),m,j); K=frames(kind); A=[]
        nails=[(f[-1],None) for f in K[0]]+[(K[2][-1],np.array([0,0,1.]))]; nm=mat('wool',mix(sk,'#fff0e2',.18),scale=20.,bump=.2,mottle=.1,rough=.55,sheen=.15)
        for (a,b,r0,r1),up in nails:
            e=(b-a)/np.linalg.norm(b-a); up=np.array([e[2],0,-e[0]]) if up is None else up; up=up-e*(up@e); up/=np.linalg.norm(up); w=np.cross(e,up); th=len(A)==4; c=b-e*r1*(.30 if th else .22)+up*r1*(.95 if th else .92); n=22; t=np.arange(n)/n*2*np.pi; V=[]
            for q,h in ((1.,-.16),(1.02,.02),(.93,.12),(.6,.17),(.0005,.18)): x=q*np.sign(np.cos(t))*np.abs(np.cos(t))**.8*.92; y=q*np.sign(np.sin(t))*np.abs(np.sin(t))**.8*.66; V.append(c+np.outer(x*r1,e)+np.outer(y*r1,w)+np.outer((h-.58*y*y-.10*x*x-.42*np.clip(x-.25,0,1)**2)*r1,up))
            V=np.vstack(V); i=np.arange(4*n).reshape(4,n); G=np.stack([i,np.roll(i,-1,1),np.roll(i,-1,1)+n,i+n],-1).reshape(-1,4); W_=s.at(V); q=W_[G]; G=G if ((np.cross(q[:,1]-q[:,0],q[:,3]-q[:,0]))*(q.mean(1)-s.at(c-up*r1))).sum()>0 else G[:,::-1]; mesh('nail',W_,(np.ascontiguousarray(G),),nm,j); A.append((s.at(c),r1*.72))
        if s.ring:
            from props_kit import tin
            a,b,r0,r1=K[0][2][0]; e=(b-a)/np.linalg.norm(b-a); c=a+(b-a)*.80; x=np.cross(e,[0,0,1.]); x/=np.linalg.norm(x); y=np.cross(e,x); t=np.arange(60)/60*2*np.pi; tube('ring',s.at(c+(np.outer(np.cos(t),x)+np.outer(np.sin(t),y))*(r0+r1)/2*1.03),.00115,tin('#c9c6c0',rough=.28,dark=.2),j,seg=10,closed=True)
        keep=lambda P:np.min([np.linalg.norm(P-c,axis=1)-r for c,r in A],axis=0)>0
        for n,L,co,sd in ((9000,.0030,sk,3),(5200,.0024,mix(sk,d['blush'],.35),4)): PB._soft(fluff(o,int(n*s.nap),L,.00012,co,sd,spread=.8,curl=1.,lift=.5,flow=(0,0,.35),vary=.28,clump=.2,keep=keep))
        s.set[kind]=j; return j
    def pose(s,R,o,k,g,shift=(0,0,0)):
        u=round(float(g[2])*4)/4; kind=g[0] if u<=0 else g[1] if u>=1 else (g[0],g[1],u); J=s.sculpt(kind)
        for j in s.set.values(): [setattr(q,'hide_render',j is not J) for q in j.children_recursive]
        f,t,n=R.T; M=np.eye(4); M[:3,0]=(-n if s.side=='L' else n)*k; M[:3,1]=-t*k; M[:3,2]=-f*k; M[:3,3]=np.asarray(o)+shift; M=Matrix(M.tolist()); s.j.matrix_world=s.j.parent.matrix_world@M if s.j.parent else M
    def knit(s):
        """the sleeve of her cardigan, a little pushed together above the ribbed cuff"""
        P=Rig(s.j,'sleeve'); N,n,nc=44,34,6; z=np.linspace(.36,.052,n+1); a=np.arange(N)/N*2*np.pi; q=np.clip((z-.095)/.05,0,1); q=q*q*(3-2*q); rx=.0300+q*.0150+np.clip(z-.15,0,1)*.03; ry=.0345+q*.0125+np.clip(z-.15,0,1)*.03; X=[]; sd=1. if s.side=='L' else -1.
        for zi,x,y,w in zip(z,rx,ry,q): b=w*(.0036*np.sin((zi+.010*np.cos(a-1.*sd))*2*np.pi/.033+1.6*np.sin(a+.6))+.0022*np.sin(zi*2*np.pi/.021+2*np.cos(a*1.+2.)))*np.exp(-max(0,zi-.12)/.10); X.append(np.c_[(x+b)*np.cos(a),(y+b)*np.sin(a),zi+0*a-.004*w*np.cos(a-.5)])
        S=Sew(); ids=S.points(np.array(X)); full=np.c_[ids,ids[:,:1]]; g=.250; uu=np.broadcast_to(np.arange(N+1)*g/N,full.shape); vv=np.broadcast_to((z-.36)[:,None]*1.04,full.shape); m=n-nc; cr=X[5]; o=np.cross(cr[1]-cr[0],np.array(X[6][0])-cr[0]); fl=(o@(cr[0]-cr.mean(0)))<0
        S.grid('sleeve',full[:m+1],uu[:m+1],vv[:m+1],flip=fl); S.grid('cuff',full[m:],uu[m:],vv[m:],flip=fl); A,F,U,_=S.done(); c=Soft(P,'sleeve',A,F,U,{'a':1.}); c.patch=S.patch
        if (c.N[ids[10]]*(np.array(X[10])-np.mean(X[10],0))).sum()<0: raise SystemExit('sleeve inside out')
        c.skin(fabric('wool',mix(OAT,'#4a3a26',.50),scale=9.),.005); _knit(c,('sleeve',),OAT); _knit(c,('cuff',),OAT,rib=('cuff',),name='ribs'); c.fuzz(7000,.0055,.00012,mix(OAT,'#ffffff',.22),83,spread=1.,curl=1.2,lift=.7,vary=.2,h=.003); s.cloth=c
class Bag:
    """the evidence bag, upside down over the sock on his hand: two sheets of film, open below, with the zip and the paper tag"""
    W,TOP,H=.098,.230,.318
    def __init__(s,X,parent=None):
        from props_kit import film,sheet,picture,sample,rubber; from props import _tag
        s.j=joint(parent,(0,0,s.TOP),name='bag'); n,m=97,141; x=np.linspace(-s.W,s.W,n); z=np.linspace(0,-s.H,m); cr=picture('p_crumple'); P=X.reshape(-1,3); xx,zz=np.meshgrid(x,z,indexing='ij'); i=np.clip(np.round((P[:,0]+s.W)/(2*s.W)*(n-1)).astype(int),0,n-1); k=np.clip(np.round((s.TOP-P[:,2])/s.H*(m-1)).astype(int),0,m-1); e=(1-(np.abs(xx)/s.W)**4)*np.clip(-zz/.012,0,1)**.5; s.edge=[]
        for sg,nm,ou in ((-1,'front',0.),(1,'back',.37)):
            h=np.zeros((n,m)); np.maximum.at(h,(i,k),sg*P[:,1]+.010); h=cv2.dilate(h,np.ones((9,9))); h=np.maximum.accumulate(h,1); h=np.maximum(h,.004); h=np.maximum(cv2.GaussianBlur(h,(0,0),5.),h*.92); d=(sample(cr,xx*2.6+ou,zz*2.6+ou*2)-.5)*.011+.0028*np.sin(xx*95+3*np.sin(zz*24+ou*7)+ou*5)*np.exp(-((zz+.24)/.05)**2)
            for x0,z0,x1,z1,A in ((-.09,-.050,.02,-.062,.0036),(.0,-.030,.07,-.075,.0030),(-.08,-.13,-.01,-.120,.0030),(.03,-.150,.09,-.170,.0034),(-.05,-.20,.03,-.215,.0028),(.045,-.02,.05,-.12,.0022)): L=math.hypot(x1-x0,z1-z0); a=((xx-x0)*(x1-x0)+(zz-z0)*(z1-z0))/L; b=((xx-x0)*(z1-z0)-(zz-z0)*(x1-x0))/L; d=d+A*1.5*np.clip(1-np.abs(b)/.006,0,1)**.85*np.clip(a/.01,0,1)*np.clip((L-a)/.01,0,1)
            Q=np.stack([xx*(1-.02*np.exp(zz/.05)),sg*np.maximum(h*e+d*np.clip(e,0,1)*.8,.0004),zz],-1); sheet(nm,Q,film(bend=1.10),s.j,uv=np.stack([xx+.1+ou,zz],-1),flip=sg>0); s.edge.append(Q)
        zm=rubber('#dfe6df',rough=.35,sss=.3)
        for Q in s.edge: [tube('zip',Q[::2,m-1-g],.0010,zm,s.j,seg=8) for g in (4,7)]
        Q=s.edge[0]; [tube('weld',L,.0005,zm,s.j,seg=6) for L in (Q[0],Q[-1],Q[:,0])]; i=int(.80*n); s.tag=_tag(joint(s.j,tuple(Q[i,m-12]+[0,-.004,.006]),(0,0,6),name='tag')); s.all=s.j.children_recursive
    def at(s,z,sway=0.,tag=0.):
        s.j.location=(0,0,s.TOP+z); s.j.rotation_euler=(0,math.radians(sway),0); s.tag.rotation_euler=(math.radians(4-.6*abs(tag)),math.radians(tag),math.radians(4)); [setattr(o,'hide_render',z>.36) for o in s.all]
def poses_():
    """the whole handling, from the build folder or computed (two minutes)"""
    k=zlib.crc32(open(__file__).read().split('# ================= what one sees')[0].encode()); f=f'{CACHE}/turn_{k:08x}.npz'
    if not os.path.exists(f):
        print('the sock is being turned, that takes two minutes',flush=True); P=simulate(); np.savez(f'{f}.{os.getpid()}.npz',i=np.array(sorted(P)),x=np.stack([P[q] for q in sorted(P)])); os.replace(f'{f}.{os.getpid()}.npz',f)
    with np.load(f) as z: return dict(zip(z['i'].tolist(),z['x']))
COVER={34:'mR',72:'dL'}; PART={35:'mR',36:'mR'}      # poses in which tips of ring and little finger came through the knitting, and whose: the cloth goes over them, or behind them
def cover(X,h,fingers=(2,3),off=.0052):
    """the cloth lies over the tips of these fingers: whatever of its front layer is not `off` in front of them comes forward (-y), softly, with its surroundings"""
    R,o,k,g=h; F=frames(g[1] if g[2]>=.875 else g[0] if g[2]<.125 else (g[0],g[1],round(float(g[2])*4)/4))[0]; D=np.zeros(X.shape[:2])
    for f in fingers:
        for a,b,r0,r1 in F[f][1:]:
            a,b=(R@(np.asarray(v)*k)+o for v in (a,b)); d=(b-a)[[0,2]]; u=np.clip(((X[...,[0,2]]-a[[0,2]])@d)/(d@d+1e-12),0,1); c=a+u[...,None]*(b-a); l=np.linalg.norm((X-c)[...,[0,2]],axis=2); q=(r0+(r1-r0)*u)*k+off; to=c[...,1]-np.sqrt(np.maximum(q*q-l*l,0)); D=np.maximum(D,np.where((l<q)&(X[...,1]<c[...,1]+.25*q),X[...,1]-to,0))
    G=D
    for _ in range(3): G=np.maximum(D,cv2.GaussianBlur(np.pad(G,((0,0),(8,8)),'wrap').astype(np.float32),(0,0),1.3)[:,8:-8])
    return X-G[...,None]*[0,1.,0]
def part(X,h,fingers=(2,3),off=.0014):
    """the opposite: these fingers lie on the cloth. Whatever of it is not `off` behind them gives way (+y), like cloth under a pressing finger"""
    R,o,k,g=h; F=frames(g[1] if g[2]>=.875 else g[0] if g[2]<.125 else (g[0],g[1],round(float(g[2])*4)/4))[0]; D=np.zeros(X.shape[:2])
    for f in fingers:
        for a,b,r0,r1 in F[f]:
            a,b=(R@(np.asarray(v)*k)+o for v in (a,b)); d=(b-a)[[0,2]]; u=np.clip(((X[...,[0,2]]-a[[0,2]])@d)/(d@d+1e-12),0,1); c=a+u[...,None]*(b-a); l=np.linalg.norm((X-c)[...,[0,2]],axis=2); q=(r0+(r1-r0)*u)*k+off; to=c[...,1]+np.sqrt(np.maximum(q*q-l*l,0)); D=np.maximum(D,np.where((l<q)&(X[...,1]<to),to-X[...,1],0))
    G=D
    for _ in range(3): G=np.maximum(D,cv2.GaussianBlur(np.pad(G,((0,0),(12,12)),'wrap').astype(np.float32),(0,0),1.)[:,12:-12])
    return X+np.where(D>0,D,np.minimum(G,.0022))[...,None]*[0,1.,0]      # beside the fingers only a little: his hand is just behind the cloth
class Turning:
    """four hands and a sock; at(t): everything as it stands t seconds after the beginning"""
    STILL=((47,55),(60,63),(86,99)); POPS=79      # poses in which nothing moves; the pose after the pop
    def __init__(s,parent=None,rings=True,fuzz=1.,bag=True):
        s.P=poses_(); s.ks=sorted(s.P); s.K=Knit(parent,fuzz); s.H=dict(mL=Hand('L',MOM,parent,True,rings,fuzz),mR=Hand('R',MOM,parent,True,False,fuzz),dL=Hand('L',DAD,parent,False,rings,fuzz),dR=Hand('R',DAD,parent,False,False,fuzz)); s.B=Bag(s.P[0],parent) if bag else None; s.root=parent
    def at(s,t):
        i=int(round(t*FPS)); i=next((a for a,b in s.STILL if a<=i<=b),i); q=max(k for k in s.ks if k<=i); X=s.P[q]; t0=i/FPS
        if i==s.POPS: X=(s.P[i-1]+X)/2; t=(i-.5)/FPS      # one picture between: the toe is on its way out
        lift=float(way(t,(.20,0.),(.33,-.004),(.50,.010),(.62,-.006),(.83,-.013),(1.0,.004),(1.17,0.)))      # the film drags the sock along a little; then he settles into the toe
        H=hands(t); X=cover(X,H[COVER[i]]) if i in COVER else part(X,H[PART[i]]) if i in PART else X; s.K.lay(X,(0,0,lift),i/FPS>POP)
        for n,h in H.items(): s.H[n].pose(*h,shift=(0,0,lift) if n=='dR' else (0,0,0))
        if s.B is None: return
        b=float(way(t,(.08,0.),(.20,-.007),(.62,.418,'in'),(.7,.6,'lin'))); s.B.at(b,2.5*math.sin(t*9)*min(1,b*20) if 0<b<.5 else 0.,float(way(t,(.1,0.),(.33,-9.),(.5,10.),(.6,0.))))
