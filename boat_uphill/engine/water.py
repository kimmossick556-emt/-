"""water.py - a sea by code: waves from a wind spectrum (Tessendorf), rings and wake of the boat, a net of points that is as fine as the picture."""
import numpy as np,math
from scipy.ndimage import gaussian_filter
class Sea:
    def __init__(s,size=46.,n=512,wind=4.2,angle=200.,amp=.012,chop=.85,seed=3,small=.10):
        q=np.random.default_rng(seed); s.n,s.size,s.chop=n,size,chop; k=np.fft.fftfreq(n,1/n)*2*np.pi/size; s.kx,s.ky=np.meshgrid(k,k); K=np.hypot(s.kx,s.ky); K[0,0]=1; L=wind*wind/9.81; a=math.radians(angle); c=(s.kx*math.cos(a)+s.ky*math.sin(a))/K; P=np.exp(-1/(K*L)**2)/K**4*(.25+.75*c*c)*np.exp(-(K*small)**2); P[0,0]=0; s.h0=(q.normal(size=(n,n))+1j*q.normal(size=(n,n)))*np.sqrt(P/2); s.w=np.sqrt(9.81*K*(1+(K*.02)**2)); s.K=K; h=np.fft.ifft2(s.h0).real; s.h0*=amp/h.std()
    def at(s,t):
        """height and sideways shift at time t, as pictures (y,x) that can be laid side by side"""
        e=np.exp(1j*s.w*t); H=s.h0*e+np.conj(np.roll(np.flip(s.h0),(1,1),(0,1)))*np.conj(e); f=lambda X:np.fft.ifft2(X).real; s.h=f(H); s.dx=f(-1j*s.kx/s.K*H)*-s.chop; s.dy=f(-1j*s.ky/s.K*H)*-s.chop; s.mip=[(s.h,s.dx,s.dy)]
        for g in (1.6,4.,10.,26.): s.mip.append(tuple(gaussian_filter(x,g,mode='wrap') for x in (s.h,s.dx,s.dy)))
        return s
    def look(s,x,y,foot):
        """height, dx, dy at the places x,y; foot: size of a picture point there in metres (what is finer is left out)"""
        n=s.n; u,v=x/s.size*n,y/s.size*n; i,j=np.floor(u).astype(int),np.floor(v).astype(int); a,b=u-i,v-j; i0,i1,j0,j1=i%n,(i+1)%n,j%n,(j+1)%n; c=np.clip(np.log(np.maximum(foot/(s.size/n)*1.1,1e-3))/math.log(2.5),0,3.999); m=c.astype(int); f=c-m; out=[]
        for q in range(3):
            A=np.stack([M[q] for M in s.mip]); g=lambda l:(A[l,j0,i0]*(1-a)+A[l,j0,i1]*a)*(1-b)+(A[l,j1,i0]*(1-a)+A[l,j1,i1]*a)*b; out.append(g(m)*(1-f)+g(m+1)*f)
        return out
def net(cam,W,H,z=0.,step=2.,margin=.12,near=1.5,far=1500.,front=1.35):
    """a net on the plane z that has one point every `step` picture points. cam: dict of air.camera. returns x, y, size of a picture point, faces"""
    e,f,r,u=[np.array(cam[k],float) for k in('eye','fwd','right','up')]; xs=np.linspace(-1-margin*2,1+margin*2,int(W*(1+margin*2)/step)); hz=(-f[2]/u[2])/cam['ty'] if abs(u[2])>1e-6 else 1.; top=hz-1e-4; ys=np.linspace(-front,1.,max(8,int(H*(1+front)/2/step))); a=(ys+front)/(1+front); ys=-front+(top+front)*(1-(1-a)**1.0); X,Y=np.meshgrid(xs*cam['tx'],ys*cam['ty']); D=f+X[...,None]*r+Y[...,None]*u; t=(z-e[2])/np.minimum(D[...,2],-1e-6); t=np.clip(t,near,far); P=e+D*t[...,None]; foot=t*2*cam['tx']/W*step; h,w=X.shape; I=np.arange(h*w).reshape(h,w); F=np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4); return P[...,0],P[...,1],foot,F
def rings(x,y,src,t,c=.62,k=9.,life=5.,wide=.42):
    """ring waves: src = [(time, x, y, strength)] in the space of the picture at time t (already carried back by the movement)"""
    h=np.zeros_like(x)
    for t0,px,py,a in src:
        d=t-t0
        if d<=0 or d>life: continue
        r=np.hypot(x-px,y-py); R=c*d+.08; w=wide*(.5+.35*d); m=np.abs(r-R)<w*2.4
        if m.any(): q=(r[m]-R)/w; h[m]+=a*np.exp(-q*q*1.6)*np.cos((r[m]-R)*k)*math.exp(-d*.75)*min(1,d*6)/math.sqrt(1+R*1.5)
    return h
