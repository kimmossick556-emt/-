"""clip.py - the boat film as it runs on the screen of the screening room.
    picture(world,t) -> RGB picture 960x540 (0..255, float) at film time t       light(world,t) -> linear light of it: 2 rows x 3 columns x rgb (what lights the faces)
    pictures: build/clip/<world>/<film frame %05d>.jpg (made by shoot.py). Not there yet: the nearest one that is (if possible with the same place of the oar), else a stand-in."""
import os,time,functools,numpy as np,cv2
HERE=os.path.dirname(os.path.abspath(__file__)); CLIP=os.path.dirname(HERE)+'/build/clip'; FPS=24; W,H=960,540
TEST='/tmp/claude-0/s/359595995481/scratchpad/boat/'; STAND=dict(sea=['sea.jpg'],clouds=['cl2.jpg','cl.jpg'],ridge=['ri.jpg'])      # stand-ins for tests
_F={}
def have(world):
    """film frames that exist (looked up again after 20 seconds)"""
    q=_F.get(world)
    if q is None or time.time()-q[0]>20: d=f'{CLIP}/{world}'; q=_F[world]=(time.time(),np.array(sorted(int(f[:5]) for f in os.listdir(d) if f[:5].isdigit() and f[5:]=='.jpg') if os.path.isdir(d) else [],int))
    return q[1]
def frame(world,t):
    """which film frame is shown for time t; None: stand-in"""
    n=int(round(t*FPS)); F=have(world)
    if not len(F): return None
    d=np.abs(F-n); i=int(np.argmin(d))
    if d[i]==0: return int(F[i])
    s=np.where((F-n)%48==0,d,10**6); j=int(np.argmin(s)); return int(F[j] if s[j]<10**6 else F[i])
def painted():
    """a ridge in fog with a little boat, only paint (for tests without pictures)"""
    y,x=np.mgrid[0:H,0:W].astype(np.float32); y/=H; x/=W; import land; im=np.stack([.60+.12*(1-y),.65+.12*(1-y),.70+.12*(1-y)],-1)
    for i,(b,h,k) in enumerate(((.42,.22,.72),(.50,.20,.56),(.62,.16,.38))): r=b-h*land.ridged(x[0]*2.2+i*5,x[0]*0+i,5,i+3); m=(1/(1+np.exp((r[None]-y)*220)))[...,None]; f=np.clip((y-r[None])/.25,0,1)[...,None]; im=im*(1-m)+m*(np.array([.86,.94,1.02])*k*(1-f)+im*f)
    g=np.clip((y-(.70+.02*land.fbm(x*9,x*0,4,2)))*30,0,1)[...,None]; im=im*(1-g)+g*(np.array([.25,.28,.31])*(1+.5*land.fbm(x*30,y*60,4,5))[...,None]); im=(np.clip(im,0,1)*255).astype(np.uint8).copy(); P=lambda q:np.array([[int(a*W),int(b*H)] for a,b in q],np.int32)
    cv2.fillPoly(im,[P([(.24,.71),(.30,.835),(.62,.80),(.77,.65),(.60,.735),(.40,.745)])],(66,50,40),16); cv2.line(im,(int(.10*W),int(.85*H)),(int(.40*W),int(.62*H)),(120,96,66),4,16); cv2.fillPoly(im,[P([(.345,.72),(.35,.56),(.385,.53),(.405,.60),(.395,.72)])],(196,190,176),16); cv2.fillPoly(im,[P([(.355,.52),(.385,.485),(.42,.555)])],(190,158,96),16); return im
def smooth_sky(im):
    """8 bit picture -> float, without the steps in soft skies (where nothing but a slow slope is, the slope is drawn again; everything else stays)"""
    x=im.astype(np.float32); k=np.ones((11,11),np.uint8); r=(cv2.dilate(im,k).astype(np.int16)-cv2.erode(im,k)).max(-1); w=cv2.GaussianBlur((r<=5).astype(np.float32),(0,0),2.5)[...,None]; w=np.clip(w*1.6-.6,0,1); q=x
    for _ in range(2): q=cv2.bilateralFilter(q,0,2.6,6.)
    h,W_=im.shape[:2]; g=cv2.resize(q,(W_//4,h//4),interpolation=cv2.INTER_AREA)
    for _ in range(3): g=cv2.bilateralFilter(g,0,2.4,8.)
    g=cv2.resize(g,(W_,h),interpolation=cv2.INTER_CUBIC); near=np.clip(1.6-np.abs(g-q).max(-1,keepdims=True)/2.2,0,1); q=q*(1-near)+g*near      # wide steps: the same again in a quarter of the size
    return x*(1-w)+q*w
@functools.lru_cache(24)
def _load(world,n):
    if n is not None:
        im=cv2.imread(f'{CLIP}/{world}/{n:05d}.jpg')
        if im is not None: return smooth_sky(cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA) if im.shape[:2]!=(H,W) else im)[...,::-1].copy()
    for f in STAND.get(world,[]):
        im=cv2.imread(TEST+f)
        if im is not None: return cv2.resize(im[:im.shape[1]*9//16],(W,H),interpolation=cv2.INTER_AREA)[...,::-1].copy()
    return painted()
def picture(world,t): return _load(world,frame(world,t))
def linear(im): x=np.asarray(im,np.float32)/255.; return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4).astype(np.float32)
@functools.lru_cache(4096)
def _light(world,n): return cv2.resize(linear(_load(world,n)),(3,2),interpolation=cv2.INTER_AREA)
def light(world,t): return _light(world,frame(world,t))
if __name__=='__main__':
    for w in ('sea','ridge','clouds'): print(w,len(have(w)),'pictures',np.round(light(w,20.),2).tolist())
