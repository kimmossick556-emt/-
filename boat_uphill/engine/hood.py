"""hood.py - the back of the director's hood in R5 (24.2-28 s) and R7 (31-33 s), painted anew. A cold lamp behind her had drawn a hard grey strip and black facets there.
Where the hood ends, where the fur lies in front of it and how soft the lens draws both edges was measured once in the 3D figure for each of the 23 poses she takes (hood.npz), so nothing here depends on colours. The brightness of the cloth is one map that sits on the hood and moves with it: the carved form in soft light, short brush dabs like felt, and the good green cloth of the photograph where there was some."""
import os,functools,numpy as np,cv2
H,W=1080,1920; FIRST=dict(R5=581,R7=744); BX,BY,STEP=1080,140,32; SX,SY=1160,140      # corner and step of the coarse warp, corner of the cloth map
s_=lambda a,b,v:(lambda u:u*u*(3-2*u))(np.clip((v-a)/(b-a),0,1)); lum=lambda c:c@np.float32([.114,.587,.299]); G=lambda a,q:cv2.GaussianBlur(a,(0,0),q)
# colour of the cloth: brightness -> blue/green, red/green; colour of the soft light on the outline
TINT=dict(R5=((0,2,4,6.5,10,14,18,22.5,27.5,32,40,60),(.24,.28,.38,.43,.47,.51,.56,.61,.63,.65,.70,.80),(.62,.60,.54,.50,.50,.52,.56,.60,.62,.63,.70,.85)),
          R7=((0,2,4,6.5,10,14,18,22.5,27.5,32,40,60),(.28,.33,.37,.40,.42,.43,.43,.44,.46,.49,.55,.62),(.96,.98,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.02)))
RIM=dict(R5=(.82,1.,.84),R7=(.46,.96,1.06))
FUR=dict(R5=((10,15,25,37,52,70,90,115,145,175),(.52,.59,.76,.82,.85,.87,.88,.90,.93,.95),(1.4,1.33,1.15,1.08,1.04,1.03,1.01,1.01,1.,1.)),R7=((10,15,25,37,52,70,90,115,145,175),(.20,.25,.38,.47,.54,.59,.62,.68,.77,.86),(2.9,2.88,1.91,1.70,1.58,1.51,1.47,1.38,1.28,1.18)))
def ramp(l,t): b,r=np.interp(l,t[0],t[1]),np.interp(l,t[0],t[2]); g=l/(.114*b+.587+.299*r); return np.stack([g*b,g,g*r],-1).astype(np.float32)
@functools.lru_cache(None)
def data():
    """hood.npz, unpacked"""
    z=np.load(os.path.dirname(os.path.abspath(__file__))+'/hood.npz'); d={k:z[k] for k in z.files}; a=np.cumsum(d['cloth_R5'],1,dtype=np.uint8); b=a+np.cumsum(d['cloth_R7'],1,dtype=np.uint8); d['cloth']=dict(R5=a.astype(np.float32)/100+1.6,R7=b.astype(np.float32)/100+1.6); d['edge']=np.cumsum(d['edge'].astype(np.int32),2).astype(np.float32)/8; return d
def pose(s,f): q=data()['pose_'+s]; return int(q[min(max(int(f)-FIRST[s],0),len(q)-1)])
def disc(r): n=int(np.ceil(r))+1; y,x=np.mgrid[-n:n+1,-n:n+1]; k=np.clip(r+.5-np.hypot(x,y),0,1).astype(np.float32); return k/k.sum()
def lens(a,r,R=(.4,2.,4.,6.,8.5)):
    """out of focus: every row with its own radius r"""
    r=np.clip(r,R[0],R[-1]); o=np.zeros_like(a)
    for i,k in enumerate(R):
        t=np.interp(r,R,np.eye(len(R))[i])
        if t.max()>0: o+=cv2.filter2D(a,-1,disc(k),borderType=cv2.BORDER_REPLICATE)*np.float32(t)[(slice(None),)+(None,)*(a.ndim-1)]
    return o
def spread(c,m,Q):
    """the colours where m is 1, carried on into the rest: finely beside the join, broadly further away"""
    a=np.dstack([c*m[...,None],m]); o=0
    for q in Q[::-1]: b=G(a,q); n=b[...,3:]; k=np.minimum(n/.3,1) if q!=Q[-1] else 1.; o=o*(1-k)+b[...,:3]/np.maximum(n,1e-5)*k
    return np.where(m[...,None]>0,c,o)
@functools.lru_cache(maxsize=3)
def layers(s,p):
    """what belongs to a pose and not to a single picture: place, cover of the fur, cover of the hood, colour of the cloth"""
    d=data(); xh,xf=d['edge'][p]; top=int(np.nonzero(xh<=xf)[0][-1])+1; y0,y1=top-20,H; x0,x1=int(xf[top:].min())-16,int(xh[top:].max())+38; yy,xx=np.mgrid[y0:y1,x0:x1].astype(np.float32); y=yy[:,0]; rh,rf=[np.interp(y-150,np.arange(30)*32,q/16.) for q in d['blur'][p]]
    front=np.clip(xf[y0:y1,None]-xx+.5,0,1); body=np.clip(xh[y0:y1,None]-xx+.5,0,1); far=lambda m:cv2.distanceTransform((m>.5).astype(np.uint8),cv2.DIST_L2,5); df,do=far(1-front),far(body)
    w=cv2.warpAffine(d['warp'][p].astype(np.float32)/16,np.float32([[1/STEP,0,(x0-BX)/STEP],[0,1/STEP,(y0-BY)/STEP]]),(x1-x0,y1-y0),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
    l=np.exp(cv2.remap(d['cloth'][s],(xx+w[...,0]-SX-.5)/2,(yy+w[...,1]-SY-.5)/2,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE))
    l=l*(1-.42*np.exp(-df/8)-.42*np.exp(-(df/34)**1.25))      # the fur throws a soft shadow on the cloth
    e=(13*s_(1000,420,yy)+4)*(np.exp(-(do/4.5)**2)+.6*np.exp(-do/11.))      # a little light runs along the outline
    a=max(int(xh[top:].min())-x0-34,0); ah=np.ones_like(l); q=lens(np.dstack([body,l*body,e*body])[:,a:],rh); ah[:,a:]=q[...,0]; q=q/np.maximum(q[...,:1],1e-3); t=s_(22,12,do[:,a:]); l[:,a:]+=(q[...,1]-l[:,a:])*t; e[:,a:]+=(q[...,2]-e[:,a:])*t
    c=ramp(l,TINT[s])+e[...,None]*np.float32(RIM[s])/lum(np.float32(RIM[s])); r=np.random.default_rng(7); c=c+G(r.normal(size=c.shape[:2]).astype(np.float32),.6)[...,None]*1.6      # the grain of the photograph
    b=int(xf[top:].max())-x0+16; front[:,:b]=lens(front[:,:b],rf); free=((far(1-body)>rh[:,None]+2.5)&(front<.01)).astype(np.float32); return (slice(y0,y1),slice(x0,x1)),front,ah,free,c,top,a,b
def warm(im,s,p,top):
    """the same cold lamp had left lavender spots on the back edge of the fur, beside the tip of the hood: they get the colour of the fur, its light stays"""
    e=data()['edge'][p][1]; y0,y1=top-110,top+165; x0,x1=int(e[y0:y1].min())-46,int(e[y0:y1].max())+14; c=im[y0:y1,x0:x1].astype(np.float32); y,x=np.mgrid[y0:y1,x0:x1].astype(np.float32); q=e[y0:y1,None]-x; l=lum(c); n=ramp(l*.94,FUR[s]); b=G(c,1.2); cold=(b[...,0]+1)/(b[...,1]+1)-np.interp(lum(b),FUR[s][0],FUR[s][1])
    w=s_(.06,.30,cold)*s_(44,24,q)*s_(-13,-5,q)*s_(top-108,top-70,y)*s_(top+163,top+135,y)*s_(4,12,lum(b))*.85; im[y0:y1,x0:x1]=np.clip(c+(n-c)*w[...,None]+.5,0,255).astype(np.uint8)
RING=np.ones((7,7),np.uint8); RING[1:-1,1:-1]=0; BOX=np.ones((3,3),np.uint8)
def middle(c,w,r):
    """the middle value of the (2r+1) x (2r+1) pixels around every pixel where w is true"""
    y,x=np.nonzero(w); d=np.arange(-r,r+1); h,b=c.shape[:2]; return np.median(c[np.clip(y[:,None,None]+d[:,None],0,h-1),np.clip(x[:,None,None]+d,0,b-1)].reshape(len(y),-1,3),1)
def spots(c,k):
    """single bright dots of one to four pixels get the middle value of what is around them; k: 1 dark, blurred places, 2 fur"""
    i=c.astype(np.int16); q=cv2.medianBlur(c,5); over=(i-q).max(-1); top=(i-cv2.dilate(c,RING)).max(-1); hit=(k==1)&((over>10)&(top>6)|(over>5)&(top>3)&(q.max(-1)<26))|(k==2)&(over>13)&(top>7)
    if hit.any(): g=(cv2.dilate(hit.astype(np.uint8),BOX)>0)&(k>0); c[g]=middle(c,g,3)
def strip(im,s,f):
    """new cloth from the fur to the outline of the hood"""
    im=im.copy(); p=pose(s,f); at,front,ah,free,cloth,top,a,b=layers(s,p); warm(im,s,p,top); q=im[at][:,a:].copy(); spots(q,free[:,a:]); im[at][:,a:]=q; c=im[at].astype(np.float32); bg=c.copy(); old=c.copy()
    q=c[:,a:]; bg[:,a:]=np.where(free[:,a:,None]>0,q,spread(q,free[:,a:],(1.5,3.,6.))+np.roll(np.clip(q-G(q,2.),-4,4),-18,1))      # what is behind her, carried on under the soft outline with its own grain
    old[:,:b]=spread(c[:,:b],(front[:,:b]<.02).astype(np.float32),(1.2,3.)); new=cloth*ah[...,None]+bg*(1-ah[...,None]); im[at]=np.clip(c+(new-old)*(1-front[...,None])+.5,0,255).astype(np.uint8); return im
@functools.lru_cache(maxsize=3)
def places(p):
    """where dots are looked for: 1 what is out of focus behind her, 2 the fur; hair, glasses, face and scarf are left out"""
    d=data(); m=np.ones((H,W),np.uint8); cut=lambda k:d[k][d[k+'_n'][p]:d[k+'_n'][p+1]].astype(np.int32); a=np.zeros_like(m); cv2.fillPoly(a,[cut('figure')],1); m[cv2.dilate(a,np.ones((17,17),np.uint8))>0]=0; xh,xf=d['edge'][p]; top=int(np.nonzero(xh<=xf)[0][-1])+1; x=np.arange(W)[None]; m[top:][x>xh[top:,None]+3]=1; cv2.fillPoly(m,[cut('fur')],2); m[top:][np.abs(x-xf[top:,None]+4)<15]=2; return m
def dots(im,s,f):
    """single bright dots on the wall, the blurred people and the fur, and on the white fur of R5 orange specks"""
    im=im.copy(); m=places(pose(s,f)); spots(im,m)
    if s=='R5':
        y,x=np.nonzero(m==2); b=slice(y.min(),y.max()+1),slice(x.min(),x.max()+1); c,k=im[b],m[b]==2; r=cv2.subtract(c[...,2],c[...,0]); o=k&(cv2.subtract(r,cv2.medianBlur(r,21))>12)
        if o.any(): a=cv2.GaussianBlur(cv2.dilate(o.astype(np.uint8),BOX).astype(np.float32),(0,0),.8); w=k&(a>.02); a=a[w][:,None]; c=c.copy(); c[w]=np.clip(c[w]*(1-a)+middle(c,w,7)*a+.5,0,255); im[b]=c
    return im
