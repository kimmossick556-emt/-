"""smear.py - what glides past gets the blur of an open shutter, like in a real camera. The boat stands still in the picture and stays sharp.
    smear.py boat                                the distances of the boat alone, 48 pictures of one stroke  ->  build/solo/z<00..47>.npz
    smear.py SHOT [first=] [last=] [step=]       distances of pictures that were photographed without them  ->  build/depth/<shot>/<film frame>.npz
film.py then smears the light: every point of the world travels by a known amount."""
import os,sys,math,ctypes,functools,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); BUILD=os.path.dirname(HERE)+'/build'; FPS=24; RISE=dict(C3=.14); SHUTTER=dict(C2=.5,C3=.5,C4=.5); _L=None      # SHUTTER: which part of the time between two pictures the shutter is open
def lib():
    global _L
    if _L is None:
        so,src=BUILD+'/libsmear.so',HERE+'/smear.cpp'
        if not os.path.exists(so) or os.path.getmtime(so)<os.path.getmtime(src): os.system(f'g++ -O3 -march=native -ffast-math -fopenmp -shared -fPIC {src} -o {so}.{os.getpid()} && mv {so}.{os.getpid()} {so}')
        _L=ctypes.CDLL(so)
    return _L
def path(shot,f): return f'{BUILD}/depth/{shot}/{f:05d}.npz'
def way(iz,still,rise=0.,speed=.9,eye=(-9.2,-17.0,2.45),to=(-.10,0,1.72),fov=30.):
    """points per picture that every point of the world travels (x to the right, y down)"""
    H,W=iz.shape; f=np.subtract(to,eye); f=f/np.linalg.norm(f); r=np.cross(f,(0,0,1.)); r/=np.linalg.norm(r); u=np.cross(r,f); v=np.array([-speed,0,-rise*speed])/FPS; F=W/2/math.tan(math.radians(fov/2)); a,b,c=v@r,v@u,v@f
    x=(np.arange(W)+.5-W/2)[None].astype(np.float32); y=(H/2-np.arange(H)-.5)[:,None].astype(np.float32); m=np.where(still,0,iz).astype(np.float32); return ((F*a-x*c)*m).astype(np.float32),(-(F*b-y*c)*m).astype(np.float32)
def keep(shot,f,z):
    """keeps the distances z (metres) of a picture"""
    os.makedirs(f'{BUILD}/depth/{shot}',exist_ok=True); iz=np.clip(np.where(z>9e4,0,1/np.maximum(z,1.)),0,1); q=path(shot,f)[:-4]+f'.{os.getpid()}.npz'; np.savez_compressed(q,iz=(iz*65535+.5).astype(np.uint16)); os.replace(q,path(shot,f))
@functools.lru_cache(maxsize=50)
def boat(i): return np.load(f'{BUILD}/solo/z{i%48:02d}.npz')['iz']
def smear(x,shot,f):
    """x: linear light of the picture f -> the same with an open shutter (unchanged if its distances are not known)"""
    if shot not in SHUTTER or not os.path.exists(path(shot,f)): return x
    iz=np.load(path(shot,f))['iz'].astype(np.float32)/65535.; b=boat(f).astype(np.float32)/65535.; still=(b>0)&(np.abs(1/np.maximum(b,1e-3)-1/np.maximum(iz,1e-3))<.20); vx,vy=way(iz,still,RISE.get(shot,0.)); k=SHUTTER[shot]/2; hx,hy=vx*k,vy*k; l=np.hypot(hx,hy); g=np.minimum(1,40./np.maximum(l,1e-6)); p=lambda q:q.ctypes.data_as(ctypes.POINTER(ctypes.c_float)); A=lambda q:np.ascontiguousarray(q,np.float32)
    H,W=iz.shape; o=np.empty((H,W,3),np.float32); x,hx,hy,iz=A(x),A(hx*g),A(hy*g),A(iz); lib().smear(p(x),p(hx),p(hy),p(iz),W,H,int(max(8,min(40,math.ceil(l.max())))),p(o)); return o
def _ready():
    import bpy; s=bpy.context.scene; c=s.cycles; c.samples=1; c.max_bounces=0; c.pixel_filter_type='BOX'; c.filter_width=.01; s.render.film_transparent=True; return s
def _shot(s):
    import bpy,develop as D; s.render.filepath=f'{BUILD}/d{os.getpid()}.exr'; bpy.ops.render.render(write_still=True); z=D.load(s.render.filepath)['z']; os.remove(s.render.filepath); return z
def depth(shot,F):
    """distances of pictures that were photographed without them"""
    import kit,shoot,timeline as TL,time; F=[f for f in F if not os.path.exists(path(shot,f)) and os.path.exists(f'{BUILD}/lin/{shot}/{f:05d}.exr')]
    if not F: return
    w=shoot.maker({s[0]:s[4] for s in TL.SHOTS}[shot])
    if hasattr(w,'span'): w.span=(min(F)/FPS,max(F)/FPS)
    w=w(1.,1); s=_ready(); print(shot,len(F),'distances',flush=True)
    for f in F: q=time.time(); w.B.stroke(f/FPS); w.act(f/FPS); keep(shot,f,_shot(s)); print(shot,f,round(time.time()-q,1),flush=True)
def boats():
    """the distances of the boat alone, one stroke"""
    import solo; w=solo.solo(1.,1,clear=True); s=_ready()
    for i in range(48): w.B.stroke(i/FPS); z=_shot(s); np.savez_compressed(f'{BUILD}/solo/z{i:02d}.npz',iz=(np.where(z>9e4,0,1/np.maximum(z,1.))*65535+.5).astype(np.uint16))
if __name__=='__main__':
    import timeline as TL; a=sys.argv[1:]
    if a[0]=='boat': boats(); sys.exit()
    o=dict(q.split('=') for q in a[1:]); G=TL.frames(a[0]); depth(a[0],range(int(o.get('first',G[0])),int(o.get('last',G[-1]))+1,int(o.get('step',1))))
