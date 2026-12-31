"""film.py - puts the film together: clips, swaps, node canvas, captions, subtitles, end card.
    film.py still OUT.jpg t [t ...]        single pictures (contact sheet if several)
    film.py make OUT.mp4 [scale] [crf] [first last]     the film with build/../audio/mix.wav
Pictures come from build/lin (full size, linear light); what is not photographed yet is shown from the small pictures or as a grey card."""
import os,sys,json,math,subprocess,functools,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
import develop as D, timeline as TL, smear, retouch, small
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); BUILD=ROOT+'/build'; FPS=TL.FPS; W,H=1920,1080; FD=HERE+'/fonts/'; BRAND=os.environ.get('NEWTAKE_BRAND',BUILD+'/brand'); GSF=BRAND+'/gsf/static/GoogleSansFlex_72pt-SemiBold.ttf'
VIOLET=(108,76,255); STROKE=2.
CLIMB=9.      # degrees, end card
STRICT=bool(os.environ.get('STRICT'))      # the finished film: nothing may be missing
sm=lambda a,b,x:(lambda u:u*u*(3-2*u))(min(1.,max(0.,(x-a)/(b-a)))); lerp=lambda a,b,u:a+(b-a)*u
def ease(u): u=min(1.,max(0.,u)); return u*u*u*(u*(6*u-15)+10)
# ================= grades: linear light -> picture. The night shoot keeps the light, so this can be changed at any time =================
GR=dict(R7=dict(exposure=.12,sat=.84,tint=(.98,1.,1.12)),C1=dict(exposure=.12,sat=.98,bloom=.06),C8=dict(exposure=.02,sat=.72,bloom=.04),C2=None,C3=None,C4=None,C5=dict(exposure=-.50,bloom=.24,sat=1.30),C6=dict(exposure=-.50,bloom=.24,sat=1.30),C7=dict(exposure=-.12,bloom=.18,sat=1.30),C9=dict(exposure=-.50,bloom=.24,sat=1.30))
WORLD={s[0]:s[4] for s in TL.SHOTS}; SRC=dict(C8=('C1',48.),C9=('C5',24.))      # the same film clip as before: shot, seconds to take off
def _exr(p):
    import OpenEXR
    with OpenEXR.File(p) as f: return np.asarray(f.parts[0].channels['RGB'].pixels,np.float32)
def grade(n):
    g=GR.get(n)
    if g is None:
        import shoot; g=GR[n]=dict(shoot.maker(WORLD[n]).grade)
    return g
LOOSE=(((792,818,844),(117,45,-27),(983,994,1004),27,30,63,98),((792,818,844,870),(150,82,18,-48),(964,971,976,982),27,33,63,98),((792,818,844,870,888),(297,232,167,102,57),(919,927,941,953,961),30,38,63,98),
       ((792,818,844,870,888),(1862,1830,1795,1758,1732),(863,872,881,889,895),25,31,122,128),((824,836,858,869,888),(1741,1723,1687,1670,1640),(889,894,902,909,916),24,18,122,128))      # C6, loose flakes: film frames, x, y, half width, half height, rock darker than, cloud brighter than
def crumbs(im,f):
    """C6: a few loose flakes of cloud before the dark rock looked like popcorn: they are followed through the whole clip and the rock is painted over them"""
    e=lambda r:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)); im=im.copy()
    for F,X,Y,rx,ry,dark,light in LOOSE:
        g=14 if dark<100 else 9
        x=float(np.interp(f,F,X)); y=float(np.interp(f,F,Y)); go=float(np.clip((f-F[0])/6.,0,1)) if F[0]>792 else 1.
        x0,x1,y0,y1=max(0,int(x)-90),min(im.shape[1],int(x)+90),int(y)-90,min(im.shape[0],int(y)+90)
        if x1-x0<20 or x<-rx or go<=0: continue
        c=im[y0:y1,x0:x1].astype(np.float32); l=cv2.GaussianBlur(c,(0,0),1.).max(-1); q=cv2.copyMakeBorder((l>light).astype(np.uint8),0,0,40,40,cv2.BORDER_REPLICATE); body=cv2.morphologyEx(q,cv2.MORPH_OPEN,e(13))[:,40:-40].astype(np.float32)
        yy,xx=np.mgrid[y0:y1,x0:x1].astype(np.float32); d=np.hypot((xx-x)/rx,(yy-y)/ry); w=np.clip((1.-d)/.22,0,1); w=w*w*(3-2*w)*(1-cv2.GaussianBlur(cv2.dilate(body,e(3)),(0,0),1.8))*go
        r=(l<dark).astype(np.float32); s=np.maximum(cv2.GaussianBlur(r,(0,0),g),1e-5); q=cv2.GaussianBlur(c*r[...,None],(0,0),g)/s[...,None]
        if dark>100: u=np.clip((l-q.max(-1)-1.5)/6.,0,1); w=w*np.clip(cv2.GaussianBlur(cv2.dilate(u,e(2)),(0,0),1.2),0,1)
        im[y0:y1,x0:x1]=np.clip(c+(np.minimum(q,c)-c)*w[...,None]+.5,0,255).astype(np.uint8)
    return im
def sink(im,f,d=4.6,X=(690,905),Y=(722,820)):
    """C6: the small boat far away lay on the clouds like a sticker: a little cloud in front of its keel, moving by"""
    c=im[Y[0]:Y[1],X[0]:X[1]].astype(np.float32); m=cv2.morphologyEx(((c[...,2]-c[...,0]>62)&(c[...,0]<140)).astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,3),np.uint8)); n,lab,st,_=cv2.connectedComponentsWithStats(m,connectivity=8)
    if n<2: return im
    m=lab==1+int(np.argmax(st[1:,4])); ok=m.sum(0)>5
    if ok.sum()<60: return im
    xs=np.arange(X[0],X[1]).astype(np.float32); lo=(m.shape[0]-1-np.argmax(m[::-1],0)+Y[0]).astype(np.float32); x0,x1=xs[ok][0],xs[ok][-1]; e=cv2.GaussianBlur(np.interp(xs,xs[ok],lo[ok]).astype(np.float32)[None],(0,0),3.)[0]
    u=xs+.42*(f-792); dep=d+1.15*(np.sin(u*.115)+.7*np.sin(u*.233+1.3)+.5*np.sin(u*.41+.4)); side=np.clip((xs-x0+5)/6.,0,1)*np.clip((x1+9-xs)/7.,0,1); y=np.arange(Y[0],Y[1]).astype(np.float32)[:,None]
    a=np.clip((y-(e-dep)[None])/(dep+1.)[None],0,1); a=(a*a*(3-2*a)*np.clip((e[None]+3.5-y)/2.,0,1)*side[None])[...,None]; B=cv2.GaussianBlur(c,(0,0),1.); k=np.clip(np.round(e+7).astype(int)-Y[0],0,c.shape[0]-6); cl=cv2.GaussianBlur(np.stack([B[k+i,np.arange(c.shape[1])] for i in range(5)]).mean(0)[None],(0,0),4.)
    im=im.copy(); im[Y[0]:Y[1],X[0]:X[1]]=np.clip(c*(1-a)+cl*a+.5,0,255).astype(np.uint8); return im
STONE=((384,400,416,431,484,532,580,628,672,688),(1669,1607,1544,1483,1264,1046,812,562,313,219))      # film frame, left edge of the letters on the summit stone in the full size picture
def paint(im,f,o=(0.,0.),k=1.):
    """the two letters on the summit stone in fresh red: they must be read on a small screen, the last sentence plays on them. o, k: place and size of the clip inside the picture im"""
    x=float(np.interp(f,*STONE)); x0,x1,y0,y1=[int(round(q)) for q in (o[0]+k*(x-18),o[0]+k*(x+118),o[1]+k*472,o[1]+k*float(np.interp(f,(384,431,484,600,672,688),(688,690,706,714,728,732))))]; x0,x1=max(0,x0),min(im.shape[1],x1); s=lambda a,b,v:(lambda u:u*u*(3-2*u))(np.clip((v-a)/(b-a),0,1))
    if x1-x0<8: return im
    c=im[y0:y1,x0:x1].astype(np.float32); b=cv2.GaussianBlur(c,(0,0),max(.45,.8*k)); m=s(13,38,b[...,2]-b[...,1])*(1-s(14,26,np.abs(b[...,1]-b[...,0]))); r=max(1,int(round(3*k))); e=np.clip(cv2.GaussianBlur(cv2.dilate(m,np.ones((2*r+1,)*2,np.uint8)),(0,0),1.6*k)-m,0,1)[...,None]; m=m[...,None]; im=im.copy(); im[y0:y1,x0:x1]=np.clip(c*(1-.30*e)*(1-m)+c*np.array([.60,.74,1.66],np.float32)*m,0,255).astype(np.uint8); return im
def gap(im):
    """C1: two planks in the corner of the bow do not quite meet, and the bright sea blinks through: the shadow of the corner closes the gap"""
    x0,x1,y0,y1=1370,1402,704,738; a=im[y0:y1,x0:x1].astype(np.float32); b=a[...,0]; t=np.percentile(b,92); core=(b>t+34).astype(np.uint8)      # wood has little blue, the light of the sea has much
    if not core.any(): return im
    m=(np.clip((b-t-3)/9,0,1)*cv2.dilate(core,np.ones((3,5),np.uint8)))[...,None]; q=np.minimum(np.roll(a,5,0),np.roll(a,7,0)); im=im.copy(); im[y0:y1,x0:x1]=np.clip(a*(1-m)+q*m+.5,0,255).astype(np.uint8); return im
@functools.lru_cache(maxsize=6)
def clip(n,f):
    """picture of a clip shot at film frame f, 8 bit BGR full size"""
    s,off=SRC.get(n,(n,0.)); q=f-round(off*FPS); 
    for a,b in ((n,f),(s,q)):
        p=f'{BUILD}/lin/{a}/{b:05d}.exr'
        if os.path.exists(p):
            if STRICT and a in smear.SHUTTER and not os.path.exists(smear.path(a,b)): raise SystemExit(f'missing distances {a} {b}')
            x=smear.smear(_exr(p),a,b)
            if a=='C7':
                q_=f'{BUILD}/deck/{b:05d}.npz'
                if os.path.exists(q_): x=retouch.deck(x,b,q_)
                elif STRICT: raise SystemExit(f'missing inside of the boat {b}')
            im=D.tone(x,**grade(n)); return retouch.cliffs(sink(crumbs(im,b),b),b) if n=='C6' else paint(im,b) if n=='C4' else small.heron(im,b) if a=='C2' else small.pine(im,b) if a=='C3' else small.bow(im,b) if a=='C5' else golden(im) if n=='C7' else gap(im) if a=='C1' else im
    if STRICT: raise SystemExit(f'missing picture {n} {f}')
    h=_have(f'{BUILD}/lin/{s}','.exr'); k=min(h,key=lambda x:(abs(x-q),x)) if h else -99
    if abs(k-q)<=8: return clip(n,k+round(off*FPS))      # not photographed yet: the nearest picture there is
    d=f'{BUILD}/clip/{WORLD[n]}'; have=sorted(int(x[:-4]) for x in os.listdir(d) if x.endswith('.jpg') and x[0].isdigit()) if os.path.isdir(d) else []
    if have: k=min(have,key=lambda x:(abs(x-q),x)) ; return cv2.resize(cv2.imread(f'{d}/{k:05d}.jpg'),(W,H),interpolation=cv2.INTER_CUBIC)
    im=np.full((H,W,3),70,np.uint8); cv2.putText(im,f'{n} {WORLD[n]} {f}',(700,540),0,2,(200,200,200),3); return im
@functools.lru_cache(maxsize=9)
def roomgrade(n): p=f'{BUILD}/lin/{n}/grade.json'; return {**(json.load(open(p)) if os.path.exists(p) else {}),**(GR.get(n) or {})}
def _have(d,ext): return sorted(int(x[:-4]) for x in os.listdir(d) if x.endswith(ext) and x[:-4].isdigit()) if os.path.isdir(d) else []
def behind(x,gain=1.8,wall=.90):
    """R4: more light on the twelve people (they row, that is the joke), a little less on the wall they look at"""
    y,X=np.mgrid[0:H,0:W].astype(np.float32); f=lambda a,b,v:(lambda u:u*u*(3-2*u))(np.clip((v-a)/(b-a),0,1)); l=cv2.GaussianBlur(x@np.array([.2126,.7152,.0722],np.float32),(0,0),2.2); w=f(484,496,X)*f(1436,1424,X)*f(241,253,y)*f(783,771,y); k=f(560,700,y)*(1-w*f(.040,.085,l)); return x*((1+(gain-1)*k)*(1-(1-wall)*w*(1-k)))[...,None]
def blue(x,s=.66):
    """R6: in the orange light of the clouds the blue suit had become brown and the officer's cap grey, as if they had changed their clothes. On blue things (bluer than green and red when the light is taken away) that light is about half as orange; faces, wall and the beam of the projector stay"""
    f=lambda a,b,v:(lambda u:u*u*(3-2*u))(np.clip((v-a)/(b-a),0,1)); Y=np.array([.2126,.7152,.0722],np.float32); L=np.array([1.373,.733,.336],np.float32); N=(L@Y)/L      # L: the white shirt of the client in this light
    y=np.mgrid[0:H,0:W][0].astype(np.float32); c=cv2.GaussianBlur(x,(0,0),1.6); n=c*N; r,g,b=n[...,0],n[...,1],n[...,2]; w=f(1.,1.28,b/np.maximum(g,1e-4))*f(1.10,1.55,b/np.maximum(r,1e-4))*(1-f(.74,1.,c[...,2]/np.maximum(c[...,0],1e-4)))*f(0,.055,n@Y-.042-.075*(1-f(480,640,y)))*f(335,365,y); q=x*N**s; q*=(x@Y/np.maximum(q@Y,1e-6))[...,None]; w=w[...,None]; return x*(1-w)+q*w
def speck(im):
    """R6: a bit of the light strip at the foot of the wall peeps out between two people, a white dash: away with it"""
    c=im[844:850,530:556]; m=(c.min(-1)>75)&(c[...,2].astype(int)-c[...,0]<42); c[m]=im[840,540]; return im
@functools.lru_cache(maxsize=4)
def room(n,f):
    d,e=f'{BUILD}/lin/{n}',f'{BUILD}/room/{n}'; p=f'{d}/{f:05d}.exr'
    if os.path.exists(p): return retouch.room(paint(D.tone(behind(_exr(p)),**roomgrade(n)),f,(490.,247.),.4900) if n=='R4' else speck(D.tone(blue(_exr(p)),**roomgrade(n))) if n=='R6' else D.tone(_exr(p),**roomgrade(n)),n,f)
    if STRICT: raise SystemExit(f'missing picture {n} {f}')
    for q,k in ((d,'.exr'),(e,'.jpg')):      # not photographed yet: the nearest picture there is
        h=_have(q,k)
        if h: f=min(h,key=lambda x:(abs(x-f),x)); return room(n,f) if k=='.exr' else cv2.resize(cv2.imread(f'{q}/{f:05d}.jpg'),(W,H),interpolation=cv2.INTER_CUBIC)
    im=np.full((H,W,3),30,np.uint8); cv2.putText(im,f'{n} {f}',(800,540),0,2,(120,120,120),3); return im
GOLD=np.stack([np.interp(np.arange(256),*q) for q in (((0,90,159,164,168,172,183,230,255),(0,90,170,180,186,192,205,236,250)),((0,60,102,118,136,149,162,184,225,255),(0,88,124,139,168,187,201,219,240,252)),((0,60,75,99,111,140,160,178,202,235,255),(0,108,124,139,150,188,211,226,241,251,255)))],1).astype(np.float32)
def golden(im):
    """C7: the clouds seen from above were cold and violet between two pictures in golden light: the same evening sun on them. Boat and boatman stay as they are"""
    w=cv2.GaussianBlur(im[...,0],(0,0),1.).astype(np.float32); w=np.clip((w-92)/50.,0,1); w=(w*w*(3-2*w))[...,None]; return np.clip(im*(1-w)+np.stack([GOLD[im[...,i],i] for i in range(3)],-1)*w+.5,0,255).astype(np.uint8)
def moved(im,k,c,deg=0.):
    """the picture seen k times closer and turned, the point c stays where it is"""
    a=math.radians(deg); co,si=k*math.cos(a),k*math.sin(a); return cv2.warpAffine(im,np.float32([[co,si,c[0]-co*c[0]-si*c[1]],[-si,co,c[1]+si*c[0]-co*c[1]]]),(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def crane(im,n,t):
    """World Camera: the far view draws slowly nearer to the boat, the view from above rises and turns"""
    if n=='C6': return moved(im,math.exp(math.log(1.18)*(t-33.)/4.),(806.,752.))
    e=1-(1-(t-37.)/4.)**1.7; return moved(im,1.25-.25*e,(960.,330.),-5.*(1-e))
# ================= the swap: a new world runs outward from the dip of the oar, the boat stays =================
DIP=(312,892)      # where the blade meets the water when it dips (full size picture)
@functools.lru_cache(maxsize=2)
def _far(cx,cy):
    y,x=np.mgrid[0:H,0:W].astype(np.float32); dx,dy=x-cx,(y-cy)*1.55; r=np.hypot(dx,dy); a=np.arctan2(dy,dx); n=np.zeros_like(r)
    for k,(m,g) in enumerate(((3,.5),(5,.32),(9,.2),(17,.12),(31,.07))): n+=g*np.sin(a*m+k*1.7+r*.0016*(k+1))
    return r*(1+.055*n)
WAVE=TL.WAVE
from scipy.interpolate import PchipInterpolator
WAY=PchipInterpolator((0,.16,.30,.50,.70,.86,1.),(0,190,430,840,1270,1790,2420)); OVER=.965      # fast, slow over the boat, fast; after OVER nothing is left of the old world
def swap(a,b,u,c=DIP):
    """u 0..1: from picture a to picture b. Same boat in both: only the light on it changes"""
    if u<=0: return a
    if u>=1: return b
    r=_far(*c); R=float(WAY(u)); w=70+130*u; m=np.clip((R-r)/w+.5,0,1); m=(m*m*(3-2*m))[...,None]; e=np.exp(-((r-R)/(w*.62))**2)[...,None]*(1-u)**.5; x=a.astype(np.float32)*(1-m)+b.astype(np.float32)*m; return np.clip(x+e*(255-x)*.42,0,255).astype(np.uint8)
@functools.lru_cache(maxsize=48)
def boat(i): p=f'{BUILD}/solo/{i%48:02d}.png'; return cv2.imread(p,-1) if os.path.exists(p) else None
def under(i): return float(np.interp(i%48,[0,8,16,24,32,40,48],[906,892,880,881,899,896,906]))      # where the oar goes under water, line of the full size picture
@functools.lru_cache(maxsize=400)
def _line(i,w,h,th,mist=False):
    """the outline of the boat as coverage 0..1 (size w x h, line th pixels). It fades out along the oar where the oar goes under; mist: also under the hull, which lies in the clouds"""
    b=boat(i)
    if b is None: return None
    A_=b[...,3].copy(); x_,y_=(np.arange(w)+.5)*W/w,(np.arange(h)+.5)*H/h; s_=lambda a,b,v:(lambda u:u*u*(3-2*u))(np.clip((v-a)/(b-a),0,1)); soft=1-s_(462,425,x_)[None]*s_(under(i)-46,under(i)+4,y_)[:,None]
    if mist: soft=soft*(1-.72*s_(425,470,x_)[None]*s_(828,874,y_)[:,None])
    k=2; a=cv2.resize(A_,(w*k,h*k),interpolation=cv2.INTER_AREA if w*k<W else cv2.INTER_CUBIC); a=cv2.GaussianBlur(a,(0,0),1.2*k); r=int(max(3,5*k*w/W)); q=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)); m=cv2.dilate((a>90).astype(np.uint8)*255,q); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,q); C,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); o=np.zeros((h*k,w*k),np.uint8); cv2.drawContours(o,[c for c in C if len(c)>60*k],-1,255,max(1,int(th*k)),cv2.LINE_AA); return (cv2.resize(o,(w,h),interpolation=cv2.INTER_AREA)/255.*soft).astype(np.float32)
def outline(im,f,k,th=3.2,col=VIOLET,glow=.5,mist=False):
    """a thin violet line round the boat: this stays"""
    if k<=0: return im
    h,w=im.shape[:2]; l=_line(f%48,w,h,th,mist)
    if l is None: return im
    g=np.maximum(l,glow*cv2.GaussianBlur(l,(0,0),max(2,w/240))*2.2); g=np.clip(g*k,0,1)[...,None]; return (im*(1-g)+np.array(col[::-1],np.float32)*g).astype(np.uint8)
# ================= letters =================
@functools.lru_cache(maxsize=64)
def font(p,s): return ImageFont.truetype(p if os.path.isabs(p) else FD+p+'.otf',s)
def text(im,xy,s,f,col=(255,255,255),a=1.,anchor='ls',shadow=0.,track=0.):
    """letters on a BGR picture. shadow 0..1: soft dark ground so that they read on everything"""
    if a<=0: return im
    h,w=im.shape[:2]; F=font(*f); m=Image.new('L',(w,h)); d=ImageDraw.Draw(m)
    if track:
        L=sum(F.getlength(c)+track for c in s)-track; x=xy[0]-(L/2 if anchor[0]=='m' else 0)
        for c in s: d.text((x,xy[1]),c,255,font=F,anchor='l'+anchor[1]); x+=F.getlength(c)+track
    else: d.text(xy,s,255,font=F,anchor=anchor)
    x0,y0,x1,y1=m.getbbox() or (0,0,1,1); p=60; x0,y0,x1,y1=max(0,x0-p),max(0,y0-p),min(w,x1+p),min(h,y1+p); q=np.asarray(m,np.float32)[y0:y1,x0:x1]/255; r=im[y0:y1,x0:x1].astype(np.float32)
    if shadow: k=np.maximum(cv2.GaussianBlur(q,(0,0),f[1]*.05)*1.5,cv2.GaussianBlur(q,(0,0),f[1]*.22)*1.35); r=r*(1-np.clip(k*shadow,0,.92)*a)[...,None]
    q=(q*a)[...,None]; im[y0:y1,x0:x1]=np.clip(r*(1-q)+np.array(col[::-1],np.float32)*q,0,255).astype(np.uint8); return im
def square(im,x,y,s,a=1.,col=VIOLET): p=im[y:y+s,x:x+s].astype(np.float32); im[y:y+s,x:x+s]=(p*(1-a)+np.array(col[::-1],np.float32)*a).astype(np.uint8); return im
def lines():
    p=ROOT+'/audio/lines.json'
    if os.path.exists(p): return [(q['who'],q['start'],q['end'],q['text'],q.get('parts')) for q in json.load(open(p))]
    return [(w,t,t+.45+.115*len(s.replace(' ','')),s,None) for w,t,s,_ in TL.LINES]
CUTS=[q[1] for q in TL.SHOTS[1:]]
def spans():
    """what is read when: (who, from, to, words, [(piece, when)] or None, grows). A subtitle never hangs over a cut that comes after its last word, and never comes before the cut that belongs to it"""
    L=lines(); R=[]
    for i,(who,a,b,s,parts) in enumerate(L):
        if who=='voice' and i==len(L)-1: continue
        nx=L[i+1][1] if i+1<len(L) else 1e9; e=min(max(b+.45,a+1.1),nx-.04) if who!='voice' else TL.PROOF[1]
        if i==2: e=b+.07      # she has said it: now the instruction on the card is read
        for c in CUTS:
            if b-.06<=c<e: e=c
            if a<c<a+.12: a=c
        R.append((who,a,e,s,parts,bool(parts) and ''.join(q for q,_ in parts).replace(' ','')==s.replace(' ','') and i!=3))
    return R
RED=(238,70,52)
def word(im,x,y,s,f,a,sh,v):
    """a piece of a subtitle; in the last sentence the word for summit has the red of the summit stone"""
    if not (v and s.startswith('정상')): text(im,(x,y),s,f,a=a,shadow=sh); return
    text(im,(x,y),s[:2],f,RED,a); text(im,(int(round(x+font(*f).getlength(s[:2]))),y),s[2:],f,a=a)
def subtitle(im,t):
    for who,a,e,s,parts,grow in spans():
        if not a-1e-6<=t<e-1e-6: continue
        cut=any(abs(a-c)<1e-6 for c in CUTS); off=any(abs(e-c)<1e-6 for c in CUTS); v=who=='voice'; f=('Pretendard-Bold',62) if not v else ('Pretendard-ExtraBold',88); y=1000 if not v else 908; k=min(1.,1. if cut else (t-a+.05)/.09,1. if off else (e-t)/.10); sh=.85 if v else .82 if TL.shot(t)[0] in ('C1','C8','R5') else .62      # bright water and white fur behind the letters need more shade
        if parts and grow:      # the line keeps its place, the words come when they are said: no joke is read before it is spoken
            F=font(*f); L=F.getlength(s); x=W/2-L/2; q=''
            for w,z in parts: u=1. if z==parts[0][1] else (t-z+.05)/.09; u>0 and word(im,int(round(x+F.getlength(q+w[:len(w)-len(w.lstrip())]))),y,w.strip(),f,max(0,min(k,u,1)),sh,v); q+=w
        else: text(im,(W//2,y),[q for q,z in parts if z-.04<=t or z==parts[0][1]][-1] if parts else s,f,a=max(0,k),anchor='ms',shadow=sh)
    a,b,s=TL.PROOF
    if a<=t<b: text(im,(W//2,1002),s,('Pretendard-SemiBold',56),a=min(1,(t-a+.03)/.20),anchor='ms',shadow=.8)
    return im
def caption(im,t):
    """the name of the function, always at the same place; it stands still while the picture changes behind it"""
    for a,b,en,ko in TL.CAPTIONS:
        if not a<=t<b: continue
        one=en=='World Camera'; a+=.46*one; k=max(0.,min(1,(t-a+.02)/.18,(b-t)/.18 if b not in CUTS else 1.)); x,y=104+int((1-ease((t-a+.02)/.35))*-26)*(t<50),112
        if one: corner(im,min(1,(t-a+.48)/.50,(b-t)/.18)*(.40 if t<37 else .60),1.18,1 if t<37 else 2); one_picture(im,t,min(1.,(b-t)/.18))
        elif ko: corner(im,k*.44)
        square(im,x,y-31,17,k); x+=36
        for i,s in enumerate(en.split(' + ')):
            g=s.isascii(); f=(GSF if g and os.path.exists(GSF) else 'Pretendard-Bold',58 if g else 54)
            if i: text(im,(x+17,y-3),'+',('Pretendard-Medium',46),(168,160,226),k,shadow=.62); x+=17*2+int(font('Pretendard-Medium',46).getlength('+'))
            text(im,(x,y),s,f,(255,255,255),k,shadow=.62); x+=int(font(*f).getlength(s))
        ko and text(im,(104+int((1-ease((t-a+.02)/.35))*-26)*(t<50)+37,y+69),ko,('Pretendard-Bold',51),(255,255,255),k,shadow=.62)
    return im
def tag(im,t):
    """at every exchange the outline says whose work it is: the name hangs on the bow, as on a selected thing in a drawing program"""
    for a in (12.,16.,28.,48.):
        u=t-a
        if not 0<=u<1.30: continue
        k=min(1,(u+.045)/.12)*(1-(sm(.66,.88,u) if a==16. else sm(1.02,1.28,u))); f=(GSF if os.path.exists(GSF) else 'Pretendard-Bold',35); w=int(font(*f).getlength('Newtake Switch'))+34; h=54; c=np.full((h,w,3),VIOLET[::-1],np.uint8); text(c,(17,39),'Newtake Switch',f); paste(im,c,1475-w,612+(1-ease((u+.045)/.20))*8,11,k)
    return im
WC=(33.125,33.667); ONE=(141,212,304,171)      # World Camera: the picture from the side stands still for a moment, then it shrinks into its place, and behind it is the new view
def order(im,t,k):
    """which view it is to be: the word is written first, then comes the key, then the picture"""
    x,y,w,h=ONE; a=36.46; i=int((t-a)/.125+1e-6) if t>=a else 9; s='멀리서' if t<a else '위에서'[:i]; f=('Pretendard-Bold',39); c=np.full((58,146,3),VIOLET[::-1],np.uint8); s and text(c,(21,42),s,f)
    if a<=t<37.-1e-6: u=23+int(font(*f).getlength(s))+(2 if s else 0); c[12:47,u:u+3]=255
    paste(im,c,x-5,y+h+13,11,k)
def one_picture(im,t,k=1.):
    """the one image that the other views come from"""
    x,y,w,h=ONE
    if t>=WC[1]:
        p,e=single(); z=1-sm(37.10,37.62,t) if t>=37. else 0.
        if z>0:      # a new view again: its frame lights up
            m=np.zeros((h+160,w+160),np.float32); m[80-5:80+h+5,80-5:80+w+5]=1; m=np.maximum(cv2.GaussianBlur(m,(0,0),22)*1.25,cv2.GaussianBlur(m,(0,0),7))*z*k; m=np.clip(m,0,1)[...,None]; q=im[y-80:y+h+80,x-80:x+w+80]; im[y-80:y+h+80,x-80:x+w+80]=np.clip(q*(1-m)+np.array(VIOLET[::-1],np.float32)*1.0*m,0,255).astype(np.uint8); g=int(round(5+5*z)); e=np.full((h+2*g,w+2*g,3),VIOLET[::-1],np.uint8); paste(im,e,x-g,y-g,14+g,k)
        else: paste(im,e,x-5,y-5,19,k)
        paste(im,p,x,y,14,k); order(im,t,k*min(1.,(t-WC[1]+.02)/.17)); return im
    P=clip('C5',743); A=np.zeros((H,W,3),np.float32); M=np.zeros((H,W,1),np.float32); N=1 if t<WC[0]-.3/FPS else 37
    for q in (np.linspace(-.25,.25,N)/FPS if N>1 else (0.,)):
        u=ease((t+q-WC[0])/(WC[1]-WC[0])); X0,Y0,X1,Y1=lerp(0,120,u),lerp(0,70,u),lerp(W,1773,u),lerp(H,1000,u); ww=math.exp(lerp(math.log(W),math.log(w),u)); v=(W-ww)/(W-w); hh=ww*lerp(H/W,h/w,v); xx,yy=x*v,y*v; s=ww/(X1-X0); b=lerp(9.,5.,u); rr=lerp(0,14,sm(0,.35,u))
        S=2 if s<.42 else 1; src=_half(S); m=np.float32([[s*S,0,xx-s*X0],[0,hh/(Y1-Y0)*S,yy-hh/(Y1-Y0)*Y0]]); pic=cv2.warpAffine(src,m,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(np.float32); inn=_card(xx,yy,ww,hh,rr); out=_card(xx-b,yy-b,ww+2*b,hh+2*b,rr+b) if u>0 else inn; A+=pic*inn+np.array(VIOLET[::-1],np.float32)*np.clip(out-inn,0,1); M+=out
    im[:]=np.clip(im*(1-M/N)+A/N+.5,0,255).astype(np.uint8); return im
@functools.lru_cache(maxsize=2)
def _half(k): p=clip('C5',743); return p if k==1 else cv2.resize(p,(W//k,H//k),interpolation=cv2.INTER_AREA)
def _card(x,y,w,h,r):
    """coverage of a rectangle with round corners at any place, also between two pixels"""
    X=np.abs(np.arange(W)+.5-(x+w/2))[None]-(w/2-r); Y=np.abs(np.arange(H)+.5-(y+h/2))[:,None]-(h/2-r); return np.clip(r-(np.hypot(np.maximum(X,0),np.maximum(Y,0))+np.minimum(np.maximum(X,Y),0))+.5,0,1).astype(np.float32)[...,None]
@functools.lru_cache(maxsize=2)
def _corner(z): y,x=np.mgrid[0:H,0:W].astype(np.float32); u=np.clip((np.hypot(x/(930.*z),y/(350.*z))-.30)/.70,0,1); return (1-u*u*(3-2*u))[...,None]
def corner(im,k,z=1.,air=0): h,w=int(350*z)+2,int(930*z)+2; im[:h,:w]=(im[:h,:w]*(1-k*_corner(z)[:h,:w]*np.float32(((.66,1.,1.14),(.88,1.,1.04),(.74,1.,1.04))[air]))).astype(np.uint8)      # a soft shade behind the name of the function: white letters on a bright sky; a little blue, as shadows out of doors are
@functools.lru_cache(maxsize=1)
def single(): p=clip('C5',743); w,h=304,171; q=cv2.resize(p[70:70+930,120:120+1653],(w,h),interpolation=cv2.INTER_AREA); return q,np.full((h+10,w+10,3),VIOLET[::-1],np.uint8)
# ================= node canvas =================
BG=(11,11,14); V_=(96,318,470,264); P_=(664,210,500,566); R_=(1262,372,560,315)      # x y w h of: the clip, the white card, the result
def rounded(w,h,r,k=3):
    m=Image.new('L',(w*k,h*k)); ImageDraw.Draw(m).rounded_rectangle((0,0,w*k-1,h*k-1),r*k,fill=255); return np.asarray(m.resize((w,h),Image.LANCZOS),np.float32)/255
rounded=functools.lru_cache(maxsize=64)(rounded)
def paste(im,p,x,y,r=0,a=1.):
    """a picture with round corners at any (also half) place"""
    x,y=int(round(x)),int(round(y)); h,w=p.shape[:2]; m=(rounded(w,h,r) if r else np.ones((h,w),np.float32))*a; x0,y0,x1,y1=max(0,x),max(0,y),min(im.shape[1],x+w),min(im.shape[0],y+h)
    if x1<=x0 or y1<=y0: return im
    q=m[y0-y:y1-y,x0-x:x1-x,None]; im[y0:y1,x0:x1]=(im[y0:y1,x0:x1]*(1-q)+p[y0-y:y1-y,x0-x:x1-x]*q).astype(np.uint8); return im
def curve(a,b,n=60): u=np.linspace(0,1,n)[:,None]; c=(b[0]-a[0])*.5; p0,p1,p2,p3=[np.array(q,float) for q in (a,(a[0]+c,a[1]),(b[0]-c,b[1]),b)]; return (1-u)**3*p0+3*(1-u)**2*u*p1+3*(1-u)*u*u*p2+u**3*p3
PROMPT='배는 그대로 두고, 바다만 논으로.'
def typed(t,a=6.25,b=7.10):
    n=len(PROMPT); q=np.random.default_rng(4); g=q.uniform(.6,1.5,n); g[[2,5,9,12]]*=1.7; c=np.cumsum(g)/g.sum(); return int((c<=(t-a)/(b-a)).sum()) if t<b else n
def board(t):
    """the canvas at time t, full size, without the camera"""
    im=np.full((H,W,3),BG[::-1],np.uint8); 
    for y in range(24,H,48): im[y:y+2,24::48]=(38,34,34); im[y:y+2,25::48]=(38,34,34)
    f=int(round(t*FPS)); sea=clip('C1',f%96); go=t>=8.-1e-6
    def wire(a,b,k,hot):
        c=curve(a,b); cv2.polylines(im,[np.int32(np.round(c*16))],False,(92,88,88),3,cv2.LINE_AA,4)
        if hot is not None and 0<=hot<=1.15: i0,i1=int(max(0,hot-.30)*59),int(min(1,hot)*59); 
        if hot is not None and 0<=hot<=1.15 and i1>i0: cv2.polylines(im,[np.int32(np.round(c[i0:i1+1]*16))],False,VIOLET[::-1],6,cv2.LINE_AA,4)
        for p in (a,b): cv2.circle(im,tuple(int(q*16) for q in p),7*16,(225,225,225),-1,cv2.LINE_AA,4)
    x,y,w,h=V_; a=(x+w,y+h//2); px,py,pw,ph=P_; rx,ry,rw,rh=R_; wire(a,(px,py+186),0,sm(6.55,7.35,t)*1.3 if t>6.55 else None); wire((px+pw,py+ph-52),(rx,ry+rh//2),0,(t-7.96)/.20 if t>7.96 else None)
    v=cv2.resize(sea,(w,h),interpolation=cv2.INTER_AREA); k=sm(6.45,6.95,t); v=outline(v,f,k*(.75+.25*math.sin((t-6.4)*9)),2.4); paste(im,v,x,y,18); text(im,(x+2,y-20),'영상',('Pretendard-SemiBold',36),(210,210,214))
    c=np.full((ph,pw,3),(250,248,248),np.uint8); iw=pw-52; text(c,(28,62),'Newtake Switch',(GSF if os.path.exists(GSF) else 'Pretendard-Bold',44),(18,18,20)); th=outline(cv2.resize(sea,(960,540),interpolation=cv2.INTER_AREA),f,k,4.2); th=cv2.resize(th[196:196+int(790*184/iw)+1,14:804],(iw,184),interpolation=cv2.INTER_AREA); paste(c,th,26,88,12)      # the card shows the boat closer: this stays
    n=typed(t); s=PROMPT[:n]; y0=88+184+18; bx=np.full((152,iw,3),(240,236,236),np.uint8); paste(c,bx,26,y0,12); R=['']; pf=('Pretendard-SemiBold',47)
    for ch in s: R[-1]+=ch; R=R+[''] if ch==',' else R
    R=[r.lstrip() for r in R]
    for i,r in enumerate(R[:2]):
        j=(r+'논').index('논'); L=font(*pf).getlength; text(c,(46,y0+62+i*62),r[:j],pf,(22,22,26)); r[j:] and text(c,(int(round(46+L(r[:j]))),y0+62+i*62),r[j:j+3],pf,VIOLET); r[j+3:] and text(c,(int(round(46+L(r[:j+3]))),y0+62+i*62),r[j+3:],pf,(22,22,26))      # what is new has the colour of the house
    if t<7.62 and (t<7.15 or int(t*3.2)%2==0): i=min(1,len(R)-1); cx=int(49+font(*pf).getlength(R[i])); cv2.rectangle(c,(cx,y0+22+i*62),(cx+3,y0+70+i*62),VIOLET[::-1],-1)
    dn=max(0,1-abs(t-8.02)/.10) if t>7.9 else 0; hot=sm(7.60,7.72,t); bw,bh=iw,72; z=1-.06*dn; b_=np.full((int(bh*z),int(bw*z),3),tuple(int(round(lerp(q,v,hot))) for q,v in zip((28,24,24),VIOLET[::-1])),np.uint8); text(b_,(b_.shape[1]//2,b_.shape[0]//2+14),'생성',('Pretendard-SemiBold',38),(255,255,255),anchor='ms'); paste(c,b_,26+(bw-b_.shape[1])//2,ph-26-bh+(bh-b_.shape[0])//2,14); paste(im,c,px,py,24)
    new=swap(clip('C1',f%96),clip('C2',f),(t-8.)/WAVE[8.]) if go else (sea*.35+np.array(BG[::-1])*.65).astype(np.uint8); q=cv2.resize(new,(rw,rh),interpolation=cv2.INTER_AREA); paste(im,q,rx,ry,18); text(im,(rx+2,ry-20),'결과',('Pretendard-SemiBold',36),(210,210,214)); return im,new
DIVE=(8.15,.76)      # start and length of the dive into the result: first the green reaches the boatman, sharp, then the camera goes
def cam_in(t):
    k0=1.035; k1=W/R_[2]; k=math.exp(lerp(math.log(k0),math.log(k1),ease((t-DIVE[0])/DIVE[1]))); u=(k-k0)/(k1-k0)*k1/k; return k,lerp(985,R_[0]+R_[2]/2,u),lerp(540,R_[1]+R_[3]/2,u)
def cam_out(t):
    k1=W/FW; k=math.exp(lerp(math.log(k1),0.,ease((t-BACK[0])/(BACK[1]-BACK[0])))); u=(1/k-1/k1)/(1-1/k1); k*=1+.014*sm(BACK[1]-.3,56.2,t); return k,lerp(FX(4),W/2,u),lerp(FY(4),H/2,u)
def swept(draw,cam,t,wide,n=25):
    """the quick zooms with an open shutter (half a picture long), as a real camera has it. wide: which end of the shutter sees more (-1 its start, 1 its end)"""
    h=.25/FPS; tb=t+wide*h; kb,xb,yb=cam(tb); k,x,y=cam(t-wide*h); far=max(abs((k/kb-1)*W/2)+abs(k*(xb-x)),abs((k/kb-1)*H/2)+abs(k*(yb-y)))
    if far<1.2: return draw(t)
    b=draw(tb).astype(np.float32); a=np.zeros_like(b)
    for q in np.linspace(-h,h,n): k,x,y=cam(t+q); z=k/kb; a+=cv2.warpAffine(b,np.float32([[z,0,W/2*(1-z)+k*(xb-x)],[0,z,H/2*(1-z)+k*(yb-y)]]),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    return np.clip(a/n+.5,0,255).astype(np.uint8)
def canvas(t):
    im,new=board(t); z=ease((t-DIVE[0])/DIVE[1]); d=(t-6)/2; rx,ry,rw,rh=R_
    if t<DIVE[0]: k=1.0+.035*sm(0,1,d); cx,cy=lerp(925,985,sm(0,1,d)),540; M=np.float32([[k,0,W/2-k*cx],[0,k,H/2-k*cy]]); return cv2.warpAffine(im,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    k,cx,cy=cam_in(t); M=np.float32([[k,0,W/2-k*cx],[0,k,H/2-k*cy]]); o=cv2.warpAffine(im,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=BG[::-1])
    w,h=int(round(rw*k)),int(round(rh*k)); paste(o,cv2.resize(new,(w,h),interpolation=cv2.INTER_AREA),W/2+(rx-cx)*k,H/2+(ry-cy)*k,int(18*k*(1-z)**.5) if z<.995 else 0); return o
# ================= the last canvas: one boat, five worlds, the way up =================
FIVE=(('C1',0),('C2',192),('C3',288),('ridge',480),('C5',672)); FW,FH=340,191; FX=lambda i:W/2+(i-2)*(FW+27.); FY=lambda i:430.-(i-2)*120.      # the picture of every world that belongs to 52.0 s (the blade dips in all of them at once); size and middle of the windows
BACK=(52.46,53.30); CLIMB_=(53.333,54.0); DARK=.36      # the camera draws back from the clouds; the five windows wait in the dark; the light climbs from boat to boat and is at the top when the word for summit is said
def world(i,f):
    n,k=FIVE[i]; q=f-1248+k
    if n=='C3' and f>=1285:      # the forest begins its two seconds again (same stroke), so that the near trunk does not stand before the boatman
        u=min(1.,(f-1284)/8); return clip(n,q-48) if u>=1 else cv2.addWeighted(clip(n,q),1-u,clip(n,max(281,q-48)),u,0)
    if n!='ridge': return clip(n,q)
    d=f'{BUILD}/clip/ridge'; h=_have(d,'.jpg'); j=q if q in h else min(h,key=lambda x:abs(x-q))
    if STRICT and j!=q: raise SystemExit(f'missing picture ridge {q}')
    return paint(cv2.imread(f'{d}/{j:05d}.jpg'),j,k=.5)
def five(t):
    f=int(round(t*FPS)); z=ease((t-BACK[0])/(BACK[1]-BACK[0])); k1=W/FW; k,cx,cy=cam_out(t); S=lambda x,y:(W/2+k*(x-cx),H/2+k*(y-cy)); im=np.full((H,W,3),BG[::-1],np.uint8)
    g=48.*k
    if g<200:
        xs,ys=[np.arange(int(np.floor((0-o)/g)),int(np.ceil((m-o)/g))+1)*g+o for o,m in ((S(24,0)[0]%g,W),(S(0,24)[1]%g,H))]
        for y in ys:
            for x in xs: cv2.circle(im,(int(x*16),int(y*16)),int(1.0*16*min(k,2)),(38,34,34),-1,cv2.LINE_AA,4)
    lit=lambda i:sm(0,.12,t-lerp(*CLIMB_,i/4)+.05); ks=lambda i:(FX(i)+FW/2,FY(i)); flash=lambda i:lit(i)*(1-sm(.02,.42,t-lerp(*CLIMB_,i/4)))
    for i in range(4):      # from window to window, always upward
        a,b=S(*ks(i)),S(FX(i+1)-FW/2,FY(i+1)); c=curve(a,b); cv2.polylines(im,[np.int32(np.round(c*16))],False,(92,88,88),max(2,int(round(3*k))),cv2.LINE_AA,4); e=np.clip((t-lerp(*CLIMB_,i/4))/((CLIMB_[1]-CLIMB_[0])/4),0,1); n=int(e*59)
        if n>0: cv2.polylines(im,[np.int32(np.round(c[:n+1]*16))],False,VIOLET[::-1],max(4,int(round(8*k))),cv2.LINE_AA,4)
        for p in (a,b): cv2.circle(im,(int(p[0]*16),int(p[1]*16)),int(6*k*16),(225,225,225),-1,cv2.LINE_AA,4)
    for i in range(5):
        x0,y0=S(FX(i)-FW/2,FY(i)-FH/2); w,h=FW*k,FH*k
        if x0>W or y0>H or x0+w<0 or y0+h<0: continue
        p=world(i,f); iw,ih=int(round(w)),int(round(h)); q=cv2.resize(p,(iw,ih),interpolation=cv2.INTER_AREA if iw<p.shape[1] else cv2.INTER_CUBIC); z_=(sm(.35,.92,z) if i==4 else 1.)*(1-lit(i)); q=np.clip(q*(1-(1-DARK)*z_+.11*flash(i)),0,255).astype(np.uint8); q=outline(q,f,lit(i)*(1-.35*sm(.35,1.,t-lerp(*CLIMB_,i/4))),max(2.2,2.3*k),glow=.30,mist=i==4); r=int(14*k*min(1,(k1-k)/1.2)); m=(rounded(iw,ih,r) if r>0 else np.ones((ih,iw),np.float32)); M=np.float32([[w/iw,0,x0],[0,h/ih,y0]])      # laid at its true place, also between two pixels: the slow end of the move does not tremble
        X0,Y0,X1,Y1=max(0,int(x0)-1),max(0,int(y0)-1),min(W,int(x0+w)+2),min(H,int(y0+h)+2); M[0,2]-=X0; M[1,2]-=Y0; qq=cv2.warpAffine(q,M,(X1-X0,Y1-Y0),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); mm=cv2.warpAffine(m,M,(X1-X0,Y1-Y0),flags=cv2.INTER_LINEAR,borderValue=0)[...,None]; im[Y0:Y1,X0:X1]=np.clip(im[Y0:Y1,X0:X1]*(1-mm)+qq*mm+.5,0,255).astype(np.uint8)
        if i<4 and k<1.9:      # what was said about it
            remark(im,TL.REMARKS[i],x0,y0,k,lit(i),sm(54.18,54.50,t))
    return im
CARD=os.environ.get('CARD','card')
def remark(im,s,x0,y0,k,a,calm=0.):
    """calm: white card with dark letters -> dark card with light letters, when the sentence below is read"""
    if a<=0: return
    F=font('Pretendard-SemiBold',29)
    if CARD=='text': text(im,(int(round(x0+4)),int(round(y0-15*k))),s,('Pretendard-SemiBold',29),(222,222,228),a); return
    w,h=int(F.getlength(s))+30,48; mix=lambda p,q:tuple(int(round(lerp(v,z,calm))) for v,z in zip(p,q)); c=np.full((h,w,3),mix((246,240,240),(74,50,54)),np.uint8); text(c,(15,34),s,('Pretendard-SemiBold',29),mix((22,22,26),(238,236,246))); paste(im,c,x0,y0-h-11*k,12,a)
# ================= end card =================
@functools.lru_cache(maxsize=1)
def logo():
    p=BRAND+'/zip/Newtake/Logo.png'
    if not os.path.exists(p): return None
    a=cv2.imread(p,-1); m=((a[...,3].astype(np.float32)/255)*(a[...,:3].mean(-1)/255)); m=np.where(m>.5,m,0) if False else m; y,x=np.where(a[...,3]>250); b=m[y.min():y.max()+1,x.min():x.max()+1]; w=900; return cv2.resize(b,(w,int(w*b.shape[0]/b.shape[1])),interpolation=cv2.INTER_AREA)
INVITE=(1159,806)
def end(t):
    u=t-TL.SHOTS[-1][1]; im=np.zeros((H,W,3),np.uint8); m=logo()
    if m is not None: h,w=m.shape; x,y=(W-w)//2,322; X=np.arange(w)[None]; r=np.clip((ease(u/.55)*1.25*w-X)/(w*.25),0,1); q=(m*r)[...,None]; im[y:y+h,x:x+w]=(255*q).astype(np.uint8)
    else: text(im,(W//2,440),'Newtake',('Pretendard-ExtraBold',150),anchor='ms',a=min(1,u/.4))
    ko,li,f0,f1=('뉴테이크','전문가급 영상제작을 위한 올인원 AI 크리에이티브 플랫폼',('Pretendard-ExtraBold',47),('Pretendard-SemiBold',47)); l0,l1=font(*f0).getlength(ko),font(*f1).getlength(li); x=int(round(W/2-(l0+34+l1)/2)); text(im,(x,612),ko,f0,a=sm(.56,.74,u)); text(im,(int(round(x+l0+34)),612),li,f1,(226,226,232),a=sm(.78,1.16,u)); text(im,INVITE,'살짝만 더, 바꿔 보세요.',('Pretendard-Bold',47),a=sm(1.50,1.85,u)); b=boat(int(round(t*FPS)))      # his name with the voice, and the wish of all twelve, now for the one who watches
    if b is not None:      # the small boat still rows uphill; the line it leaves is the slope
        a=sm(.55,1.1,u); s=.235; q=b[430:1010,150:1560].astype(np.float32); q[...,:3]=255*np.clip(q[...,:3]/255*1.12,0,1)**.62*(q[...,3:]/255); q=np.clip(cv2.resize(q,None,fx=s,fy=s,interpolation=cv2.INTER_AREA),0,255); h,w=q.shape[:2]
        way=lambda v:max(0.,v)*46+(1-math.cos(2*math.pi*(max(0.,v)+.45)/STROKE))*5.; th=math.radians(CLIMB); X=W/2-174+way(u-.55); Y=808-(X-W/2)*math.tan(th); co,si=math.cos(th-.078),math.sin(th-.078); kx,ky=190.,109.5      # kx,ky: the place under the hull in the little picture
        x0=W/2-526; x1=X+118; y=lambda x:808-(x-W/2)*math.tan(th)
        m=np.zeros((H,W),np.uint8); cv2.line(m,(int(x0*16),int(y(x0)*16)),(int(x1*16),int(y(x1)*16)),255,3,cv2.LINE_AA,4); fade=np.clip((np.arange(W)-x0)/260.,0,1)[None]*np.clip((x1-np.arange(W))/60.,0,1)[None]; g=(m/255.*fade*a)[...,None]; im=(im*(1-g)+np.array(VIOLET[::-1],np.float32)*g).astype(np.uint8)
        M=np.float32([[co,si,X-co*kx-si*ky],[-si,co,Y+si*kx-co*ky]]); r=cv2.warpAffine(q,M,(W,H),flags=cv2.INTER_LINEAR,borderValue=(0,0,0,0))*a; im=np.clip(im*(1-r[...,3:]/255.)+r[...,:3],0,255).astype(np.uint8)
    text(im,(W//2,985),'이 영상은 생성형 AI 기반으로 만들어졌습니다',('Pretendard-Medium',42),(232,232,236),sm(.15,.4,u),anchor='ms'); return im
# ================= one picture of the film =================
def grain(im,f,k=2.1):
    g=np.random.default_rng(f).normal(0,k,(H//2,W//2)).astype(np.float32); g=cv2.resize(g,(W,H),interpolation=cv2.INTER_LINEAR)*1.35; l=im.mean(-1)/255.; return np.clip(im.astype(np.float32)+(g*(.35+1.3*np.clip(l*(1.25-l),0,1)))[...,None]+.0,0,255).astype(np.uint8)
def picture(f):
    t=f/FPS; n,a,b,kind,w=TL.shot(t); i=[s[0] for s in TL.SHOTS].index(n); u=t-a
    if n=='N1' or (n=='C2' and u<.92): im=swept(canvas,cam_in,t,-1) if DIVE[0]+.01<t<sum(DIVE)+.01 else canvas(t)
    elif n=='C9' and t>BACK[0]: im=swept(five,cam_out,t,1) if t<BACK[1]+.02 else five(t)
    elif kind=='clip':
        im=clip(n,f); im=crane(im,n,t) if n in('C6','C7') else im; old={'C3':'C2','C4':'C3','C5':'C4','C8':'C5','C9':'C8'}.get(n)
        L=WAVE.get(a,1.)
        if old and u<L: im=swap(clip_at(old,f),im,u/L) if u/L<OVER else im; im=outline(im,f,(1-sm(.80*L,L,u))*min(1,(u+.05)/.05),3.4,mist=n in('C5','C9'))
    elif kind=='room': im=room(n,f)
    else: im=end(t)
    im=im.copy()
    if kind!='end': im=grain(im,f)
    if n=='C9': im=ground(im,.42*sm(52.34,52.50,t)*(1-sm(52.72,52.98,t)))
    if n=='R6': im=ground(im,.40,800.,190.)
    if n=='N1': text(im,(W-104,110),NOTE,('Pretendard-Medium',32),(255,255,255),.70*(1-sm(7.86,8.0,t)),anchor='rs')
    if n=='C9': text(im,(141,160),NOTE,('Pretendard-Medium',32),(255,255,255),.70*sm(53.24,53.5,t))
    im=caption(tag(im,t),t); return subtitle(im,t)
NOTE='연출된 화면으로, 실제와 다를 수 있습니다.'
def ground(im,k,a=600.,d=330.):
    """a soft shade from below, so that a sentence reads on bright clouds and on bright clothes"""
    if k<=0: return im
    g=np.clip((np.arange(H)-a)/d,0,1); return (im*(1-k*(g*g*(3-2*g)))[:,None,None]).astype(np.uint8)
def clip_at(n,f):
    """the clip n carried on after its end (for the first moments of the next one)"""
    if n=='C5' and f>=48*FPS: f-=round(20*FPS)      # clouds before the grey sea comes back
    return clip(n,f)
def make(out,scale=1.,crf=14,first=0,last=None,preset='slow',audio=True):
    last=round(TL.TOTAL*FPS)-1 if last is None else last; w,h=int(W*scale)//2*2,int(H*scale)//2*2; mix=ROOT+'/audio/mix.wav'; A=['-ss',f'{first/FPS:.5f}','-t',f'{(last-first+1)/FPS:.5f}','-i',mix] if audio and os.path.exists(mix) else []
    c=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r',str(FPS),'-i','-',*A,'-c:v','libx264','-preset',preset,'-crf',str(crf),'-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709:out_range=tv',*(['-c:a','aac','-b:a','320k'] if A else []),'-movflags','+faststart','-map_metadata','-1',out]; p=subprocess.Popen(c,stdin=subprocess.PIPE)
    for f in range(first,last+1): im=picture(f); p.stdin.write((cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA) if scale!=1 else im).tobytes())
    p.stdin.close(); return p.wait()
if __name__=='__main__':
    a=sys.argv
    if a[1]=='still':
        P=[picture(int(round(float(t)*FPS))) for t in a[3:]]
        if len(P)>1: k=2 if len(P)<5 else 3; P=[cv2.resize(p,(W//k,H//k),interpolation=cv2.INTER_AREA) for p in P]; P+=[np.zeros_like(P[0])]*(-len(P)%k); P=[np.vstack([np.hstack(P[i:i+k]) for i in range(0,len(P),k)])]
        cv2.imwrite(a[2],P[0],[1,92])
    elif a[1]=='make': make(a[2],float(a[3]) if len(a)>3 else 1.,int(a[4]) if len(a)>4 else 14,*[int(q) for q in a[5:7]])
