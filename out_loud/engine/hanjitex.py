"""tileable hanji: cloudy pulp, long mulberry fibres, fine tooth. Saved as (tone, normal x, normal z)."""
import numpy as np, cv2
from scipy.ndimage import gaussian_filter
from concurrent.futures import ThreadPoolExecutor
N=2048
def build(cache):
    def one(k):
        rng=np.random.default_rng(100+k); B=lambda a,s:gaussian_filter(a,s,mode='wrap')
        def noise(s): a=B(rng.standard_normal((N,N)).astype(np.float32),s); return (a-a.mean())/(a.std()+1e-9)
        def fibres(n,l0,l1,w,cv):
            im=np.zeros((N,N),np.float32)
            for _ in range(n):
                L=rng.uniform(l0,l1); m=max(8,int(L/10)); th=rng.uniform(0,6.28)+np.cumsum(rng.normal(0,cv)+rng.normal(0,cv*1.2,m)); p=rng.uniform(0,N,2)+np.vstack([[0,0],np.cumsum(np.stack([np.cos(th),np.sin(th)],1)*L/m,0)]); v=float(rng.uniform(.25,1))
                for ox in (-N,0,N):
                    for oy in (-N,0,N):
                        q=p+[ox,oy]
                        if (q.max(0)<0).any() or (q.min(0)>N).any(): continue
                        cv2.polylines(im,[np.round(q*16).astype(np.int32)],False,v,w,cv2.LINE_AA,4)
            return im
        f1=B(fibres(420,140,700,2,.09),.9); f2=B(fibres(1300,40,220,1,.15),.6); cl=.6*noise(70)+.4*noise(20); gr=.55*noise(1.1)+.45*noise(3.)
        a=.5+.085*f1-.04*f2+.040*cl+.016*gr; a+=.5-a.mean(); h=.16*f1+.10*f2+.045*gr+.03*noise(9); gx=(np.roll(h,-1,1)-np.roll(h,1,1))*3.2; gy=(np.roll(h,-1,0)-np.roll(h,1,0))*3.2
        np.save(f'{cache}/grain{k}.npy',(np.clip(np.stack([a,.5-gx*.5,.5-gy*.5],-1),0,1)*65535).astype(np.uint16))
    with ThreadPoolExecutor(3) as ex: list(ex.map(one,range(3)))
