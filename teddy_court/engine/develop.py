"""develop.py - from the raw light of the renderer to a picture: noise filter, exposure, film curve, bloom."""
import os,ctypes,numpy as np,cv2,time
HERE=os.path.dirname(os.path.abspath(__file__)); BUILD=os.path.dirname(HERE)+'/build'; os.makedirs(BUILD,exist_ok=True)
_L=None
def lib():
    global _L
    if _L is None:
        so=BUILD+'/libclean.so'; src=HERE+'/clean.cpp'
        if not os.path.exists(so) or os.path.getmtime(so)<os.path.getmtime(src): os.system(f'g++ -O3 -march=native -ffast-math -fopenmp -shared -fPIC {src} -o {so}.{os.getpid()} && mv {so}.{os.getpid()} {so}')
        _L=ctypes.CDLL(so)
    return _L
def load(p):
    """multilayer exr -> dict of float arrays. A tuple of files: exposures of the same picture with different lamps, their light is added"""
    if isinstance(p,tuple): L=[load(q) for q in p]; return dict(rgb=sum(q['rgb'] for q in L),**{c:sum(q[c] for q in L)/len(L) for c in ('alb','nor')})
    import OpenEXR
    with OpenEXR.File(p,separate_channels=True) as f: c={k:np.array(v.pixels,np.float32) for k,v in f.parts[0].channels.items()} if len(f.parts)==1 else {k:np.array(v.pixels,np.float32) for q in f.parts for k,v in q.channels.items()}
    g=lambda s,ax:np.stack([next(v for k,v in c.items() if k.endswith(s+'.'+a)) for a in ax],-1)
    return dict(rgb=g('Combined','RGB'),alb=g('Denoising Albedo','RGB'),nor=g('Denoising Normal','XYZ'))
FIRST=dict(k=.55,kf=.7,keep=.12,cut=0.)      # the filter of the first half of the photographs (needed to repair one of them)
def clean(a,b,R=5,P=1,k=.75,kf=1.2,keep=.06,cut=4.):
    """two half renders (dicts of load) -> one calm picture (linear light). keep: how much of the raw grain stays, cut: single rays so many times brighter than their neighbours are cut down"""
    H,W=a['rgb'].shape[:2]; F=lambda d:np.ascontiguousarray(np.concatenate([np.sqrt(np.clip(d['alb'],0,4)),d['nor']*.6],-1),np.float32); fa,fb=F(a),F(b); out=np.empty((H,W,3),np.float32); p=lambda x:np.ascontiguousarray(x,np.float32).ctypes.data_as(ctypes.POINTER(ctypes.c_float)); A,B=np.ascontiguousarray(a['rgb'],np.float32),np.ascontiguousarray(b['rgb'],np.float32); f=ctypes.c_float
    lib().clean_cut(p(A),p(B),p(fa),p(fb),fa.shape[-1],W,H,R,P,f(k),f(kf),f(keep),f(cut or 1e9),p(out)); return out
_C={}
def film(x,look='AgX - Medium High Contrast',exposure=0.):
    """linear light -> display picture 0..1 (AgX film curve)"""
    import PyOpenColorIO as o
    if look not in _C:
        import bpy; c=o.Config.CreateFromFile(bpy.utils.system_resource('DATAFILES',path='colormanagement')+'/config.ocio'); d=o.DisplayViewTransform(src='scene_linear',display='sRGB',view='AgX'); v=o.LegacyViewingPipeline(); v.setDisplayViewTransform(d); v.setLooksOverrideEnabled(True); v.setLooksOverride(look); _C[look]=v.getProcessor(c).getDefaultCPUProcessor()
    y=np.ascontiguousarray(x*(2.**exposure),np.float32).copy(); s=y.shape; y=y.reshape(-1,1,3); d=o.PackedImageDesc(y,y.shape[0],1,3); _C[look].apply(d); return np.clip(y.reshape(s),0,1)
