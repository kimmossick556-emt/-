"""land.py - mountains, islands and slopes from noise (numpy only)."""
import numpy as np,math
def _h(x,y,s):
    n=(x.astype(np.int64)*374761393+y.astype(np.int64)*668265263+s*1274126177)&0xffffffff; n=((n^(n>>13))*1274126177)&0xffffffff; n^=n>>16; return n
def grad2(x,y,s=0):
    """soft noise -1..1 with its own seed"""
    X,Y=np.floor(x),np.floor(y); a,b=x-X,y-Y; u,v=[t*t*t*(t*(t*6-15)+10) for t in(a,b)]
    def g(i,j): w=_h(X+i,Y+j,s)*(2*np.pi/4294967296.); return np.cos(w)*(a-i)+np.sin(w)*(b-j)
    return ((g(0,0)*(1-u)+g(1,0)*u)*(1-v)+(g(0,1)*(1-u)+g(1,1)*u)*v)*1.45
def fbm(x,y,o=5,s=0,lac=2.03,gain=.5):
    r=0.;a=1.;t=0.
    for i in range(o): r=r+a*grad2(x,y,s+i*17); t+=a; a*=gain; x,y=x*lac*.8-y*lac*.6+3.1,x*lac*.6+y*lac*.8-1.7
    return r/t
def ridged(x,y,o=6,s=0,lac=2.05,gain=.5,sharp=1.):
    """crests like in high mountains 0..1"""
    r=0.;a=.5;w=1.;t=0.
    for i in range(o): n=(1-np.abs(grad2(x,y,s+i*23)))**2*sharp; n=n*w; w=np.clip(n*2.,0,1); r=r+a*n; t+=a; a*=gain; x,y=x*lac*.8-y*lac*.6+1.3,x*lac*.6+y*lac*.8+4.7
    return r/t
def field(f,x0,x1,y0,y1,nx,ny):
    """points and faces of a height field z=f(x,y)"""
    X,Y=np.meshgrid(np.linspace(x0,x1,nx),np.linspace(y0,y1,ny)); Z=f(X,Y); I=np.arange(nx*ny).reshape(ny,nx); F=np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4); return np.stack([X,Y,Z],-1).reshape(-1,3),F
