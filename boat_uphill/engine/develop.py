"""develop.py - from the raw light of the renderer to a picture: my own noise filter (clean.cpp, no neural network), film curve, bloom, grain."""
import os,ctypes,numpy as np,cv2
HERE=os.path.dirname(os.path.abspath(__file__)); BUILD=os.path.dirname(HERE)+'/build'; os.makedirs(BUILD,exist_ok=True)
_L=None
def lib():
    global _L
    if _L is None:
        so,src=BUILD+'/libclean.so',HERE+'/clean.cpp'
        if not os.path.exists(so) or os.path.getmtime(so)<os.path.getmtime(src): os.system(f'g++ -O3 -march=native -ffast-math -fopenmp -shared -fPIC {src} -o {so}.{os.getpid()} && mv {so}.{os.getpid()} {so}')
        _L=ctypes.CDLL(so)
    return _L
def load(p):
    """multilayer exr -> rgb, a (alpha), alb, nor, z (metres along the view; nothing there = 1e9)"""
    import OpenEXR
    with OpenEXR.File(p,separate_channels=True) as f: c={k:np.array(v.pixels,np.float32) for q in f.parts for k,v in q.channels.items()}
    g=lambda s,ax:np.stack([next(v for k,v in c.items() if k.endswith(s+'.'+a)) for a in ax],-1)
    z=next((v for k,v in c.items() if 'Depth' in k and 'Denois' not in k),None); return dict(rgb=g('Combined','RGB'),a=next(v for k,v in c.items() if k.endswith('Combined.A')),alb=g('Denoising Albedo','RGB'),nor=g('Denoising Normal','XYZ'),z=z if z is not None else np.full(c[next(iter(c))].shape,1e9,np.float32))
def clean(a,b,R=5,P=1,k=.75,kf=1.2,keep=.05,cut=4.):
    """two half renders -> one calm picture (linear light)"""
    H,W=a['rgb'].shape[:2]; F=lambda d:np.ascontiguousarray(np.concatenate([np.sqrt(np.clip(d['alb'],0,4)),d['nor']*.6],-1),np.float32); fa,fb=F(a),F(b); out=np.empty((H,W,3),np.float32); p=lambda x:np.ascontiguousarray(x,np.float32).ctypes.data_as(ctypes.POINTER(ctypes.c_float)); A,B=np.ascontiguousarray(a['rgb'],np.float32),np.ascontiguousarray(b['rgb'],np.float32); f=ctypes.c_float
    lib().clean_cut(p(A),p(B),p(fa),p(fb),fa.shape[-1],W,H,R,P,f(k),f(kf),f(keep),f(cut or 1e9),p(out)); return out
_C={}
def film(x,look='AgX - Medium High Contrast',exposure=0.):
    """linear light -> display picture 0..1 (AgX film curve)"""
    import PyOpenColorIO as o
    if look not in _C:
        import bpy; c=o.Config.CreateFromFile(bpy.utils.system_resource('DATAFILES',path='colormanagement')+'/config.ocio'); d=o.DisplayViewTransform(src='scene_linear',display='sRGB',view='AgX'); v=o.LegacyViewingPipeline(); v.setDisplayViewTransform(d); v.setLooksOverrideEnabled(True); v.setLooksOverride(look); _C[look]=v.getProcessor(c).getDefaultCPUProcessor()
    y=np.ascontiguousarray(x*(2.**exposure),np.float32).copy(); s=y.shape; y=y.reshape(-1,1,3); d=o.PackedImageDesc(y,y.shape[0],1,3); _C[look].apply(d); return np.clip(y.reshape(s),0,1)
GRADE=dict(exposure=0.,bloom=.10,warm=0.,sat=1.,look='AgX - Medium High Contrast',tint=(1,1,1),lift=0.,gamma=1.,vignette=0.)
_dots=None
def tone(x,**g):
    """linear light -> 8 bit picture (BGR) with bloom and grade"""
    g={**GRADE,**g}; h,w=x.shape[:2]; x=np.asarray(x,np.float32)
    if g['bloom']:
        q=max(1,w//480); lo=cv2.resize(np.minimum(x*2.**g['exposure'],30.),(w//q,h//q),interpolation=cv2.INTER_AREA); hi=np.maximum(lo-.75,0); b=.5*cv2.GaussianBlur(hi,(0,0),3.)+.3*cv2.GaussianBlur(hi,(0,0),11.)+.2*cv2.GaussianBlur(hi,(0,0),36.); x=x+g['bloom']*2.**-g['exposure']*cv2.resize(b,(w,h),interpolation=cv2.INTER_LINEAR)
    x=x*np.array(g['tint'],np.float32)*np.array([1+g['warm'],1,1-g['warm']],np.float32)
    if g['vignette']:
        yy,xx=np.mgrid[0:h,0:w].astype(np.float32); r=((xx/w-.5)**2+((yy/h-.5)*.8)**2)*4; x=x*(1-g['vignette']*np.clip(r,0,1)[...,None])
    y=film(x,look=g['look'],exposure=g['exposure'])
    if g['sat']!=1: l=(y@np.array([.2126,.7152,.0722],np.float32))[...,None]; y=np.clip(l+(y-l)*g['sat'],0,1)
    if g['gamma']!=1: y=y**(1/g['gamma'])
    if g['lift']: y=g['lift']+(1-g['lift'])*y
    if h<9: return (y[...,::-1]*255+.5).astype(np.uint8)      # tables of colours, no picture
    global _dots      # fine dots of one step in brightness, so that soft skies do not fall into stripes when they become 8 bit
    if _dots is None or _dots.shape[0]<h or _dots.shape[1]<w: r=np.random.default_rng(7); _dots=(r.random((max(h,1080),max(w,1920),3),np.float32)-r.random((max(h,1080),max(w,1920),3),np.float32))*.9
    return np.clip(y[...,::-1]*255+.5+_dots[:h,:w],0,255).astype(np.uint8)
