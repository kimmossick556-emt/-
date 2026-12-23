"""linear EXR -> graded sRGB: bloom in linear light, filmic curve, grain, vignette."""
import os; os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'
import cv2, numpy as np
def load(p):
    import OpenEXR
    c=OpenEXR.File(p).channels(); k=next(n for n in c if n in('RGB','RGBA') or n.endswith('.RGB') or n.endswith('.RGBA')) if not 'R' in c else None
    return (np.stack([c[x].pixels for x in 'RGB'],-1) if k is None else c[k].pixels[...,:3]).astype(np.float32)
def bloom(im,th=.9,amt=.10):
    h=np.maximum(im-th,0); h=h/(1+h*.25); out=np.zeros_like(im); H,W=im.shape[:2]
    s=cv2.resize(h,(W//4,H//4),interpolation=cv2.INTER_AREA)
    for sig,w in ((W/480/1,.5),(W/480*3,.3),(W/480*9,.2)): out+=w*cv2.resize(cv2.GaussianBlur(s,(0,0),sig),(W,H))
    return im+out*amt*np.array([1.15,.95,.75],np.float32)
def tone(x,exp=1.):
    x=np.maximum(x*exp,0); a,b,c,d,e=2.51,.03,2.43,.59,.14; y=x*.62; return np.clip((y*(a*y+b))/(y*(c*y+d)+e),0,1)
def grade(im,exp=1.,sat=1.06,lift=(.010,.010,.018),vig=.22,grain=.016,seed=0,bl=.55,th=.8):
    H,W=im.shape[:2]; x=bloom(im,th,bl); yy,xx=np.mgrid[0:H,0:W].astype(np.float32); r=np.hypot((xx-W/2)/(W/2),(yy-H/2)/(H/2)*.8); x=x*(1-vig*np.clip(r-.25,0,None)**1.6)[...,None]
    y=tone(x,exp); y=np.where(y<=.0031308,12.92*y,1.055*np.power(np.maximum(y,1e-8),1/2.4)-.055); l=y@np.array([.2126,.7152,.0722],np.float32); y=l[...,None]+(y-l[...,None])*sat
    y=np.array(lift,np.float32)+y*(1-np.array(lift,np.float32))
    if grain:
        rng=np.random.default_rng(seed); g=rng.standard_normal((H,W)).astype(np.float32); g=cv2.GaussianBlur(g,(0,0),.7)*1.6; y=y+(g*grain*(1.1-l*.7))[...,None]
    return np.clip(y,0,1)
def save(p,y): cv2.imwrite(p,cv2.cvtColor((y*255+.5).astype(np.uint8),cv2.COLOR_RGB2BGR))
if __name__=='__main__':
    import sys
    for a in sys.argv[1:]: save(a.replace('.exr','.png'),grade(load(a)))
