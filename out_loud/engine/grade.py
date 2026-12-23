"""scene-linear light -> finished picture: bloom, filmic curve with channel crosstalk (saturated lamps roll off to warm white
instead of clipping to neon), vignette, fine paper-like grain."""
import cv2, numpy as np
MI=np.array([[.59719,.35458,.04823],[.07600,.90834,.01566],[.02840,.13383,.83777]],np.float32)
MO=np.array([[1.60475,-.53108,-.07367],[-.10208,1.10813,-.00605],[-.00327,-.07276,1.07602]],np.float32)
def bloom(im,th=1.,amt=.3,tint=(1.05,.95,.82)):
    h=np.maximum(im-th,0); h=h/(1+h*.3); H,W=im.shape[:2]; u=W/480
    a=cv2.resize(h,(W//2,H//2),interpolation=cv2.INTER_AREA); b=cv2.resize(h,(W//8,H//8),interpolation=cv2.INTER_AREA)
    out=.28*cv2.resize(cv2.GaussianBlur(a,(0,0),u*.55),(W,H))+.36*cv2.resize(cv2.GaussianBlur(b,(0,0),u*.75),(W,H))+.36*cv2.resize(cv2.GaussianBlur(b,(0,0),u*2.6),(W,H))
    return im+out*amt*np.array(tint,np.float32)
def tone(x):
    x=np.maximum(x@MI.T,0); y=(x*(x+.0245786)-.000090537)/(x*(.983729*x+.4329510)+.238081); return np.clip(y@MO.T,0,1)
_g={}
def grade(im,exp=1.,sat=1.08,lift=(.012,.011,.020),vig=.20,grain=.013,seed=0,bl=.42,th=.85,warm=0.,contrast=1.):
    H,W=im.shape[:2]; x=bloom(im*exp,th,bl)
    if (H,W) not in _g: yy,xx=np.mgrid[0:H,0:W].astype(np.float32); _g[(H,W)]=np.clip(np.hypot((xx-W/2)/(W/2),(yy-H/2)/(H/2)*.8)-.25,0,None)**1.6
    x=x*(1-vig*_g[(H,W)])[...,None]*1.55
    if warm: x=x*np.array([1+.10*warm,1,1-.14*warm],np.float32)
    y=tone(x); y=np.where(y<=.0031308,12.92*y,1.055*np.power(np.maximum(y,1e-8),1/2.4)-.055)
    if contrast!=1: y=np.clip(.42+(y-.42)*contrast,0,1)
    l=y@np.array([.2126,.7152,.0722],np.float32); y=l[...,None]+(y-l[...,None])*sat; y=np.array(lift,np.float32)+y*(1-np.array(lift,np.float32))
    if grain: g=np.random.default_rng(seed).standard_normal((H,W)).astype(np.float32); g=cv2.GaussianBlur(g,(0,0),.75*W/1920+.15)*1.7; y=y+(g*grain*(1.1-l*.7))[...,None]
    return np.clip(y,0,1).astype(np.float32)
def save(p,y): cv2.imwrite(p,cv2.cvtColor((y*255+.5).astype(np.uint8),cv2.COLOR_RGB2BGR))
