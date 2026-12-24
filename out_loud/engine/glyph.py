"""Letters as seen by someone who cannot read yet: the strokes of the real syllable are all there, only their places are wrong.
t=0 scattered strokes, t=1 the real letter; in between the strokes slide, turn and flip into place. The same sign always
scatters the same way. Digits, punctuation and pictures are always readable."""
import numpy as np, cv2, functools, os, zlib, math
from PIL import Image, ImageDraw, ImageFont
HERE=os.path.dirname(os.path.abspath(__file__)); PAD=.24
PLAIN=set('0123456789 .,!?·~"\'()%:-/♨')
@functools.lru_cache(128)
def font(name,size): return ImageFont.truetype(f'{HERE}/fonts/{name}.ttf',size)
@functools.lru_cache(2048)
def mask(name,ch,S=256):
    f=font(name,int(S*(1-2*PAD)*1.12)); im=Image.new('L',(S,S)); d=ImageDraw.Draw(im); d.text(((S-f.getlength(ch))/2,S/2),ch,font=f,fill=255,anchor='lm'); return np.asarray(im,np.float32)/255
LEAST=set()      # syllables that are cut where the pen left least ink, not in the middle (set by a shot before it writes)
@functools.lru_cache(2048)
def strokes(name,ch,S=256):
    """[(soft mask, cx, cy)] - the separate pieces of a syllable"""
    m=mask(name,ch,S); n,l,st,ce=cv2.connectedComponentsWithStats((m>.35).astype(np.uint8),connectivity=8); P=[]
    for i in range(1,n):
        if st[i,4]<S*S*.0008: continue
        r=cv2.dilate((l==i).astype(np.uint8),np.ones((5,5),np.uint8)); o=((l>0)&(l!=i)).astype(np.uint8); P.append((m*r*(1-o),float(ce[i][0]),float(ce[i][1]),int(st[i,4])))
    while len(P)<3:   # too few pieces to scatter: cut the biggest across its longer side
        P.sort(key=lambda p:-p[3]); a,cx,cy,_=P.pop(0); ys,xs=np.nonzero(a>.4); 
        if len(xs)<40: P.append((a,cx,cy,1)); break
        yy,xx=np.mgrid[0:S,0:S]; side=(xx<np.median(xs)) if np.ptp(xs)>np.ptp(ys) else (yy<np.median(ys))
        if ch in LEAST: k,ax=min((float(a.sum(i)[j]),(i,j)) for i,v in ((0,xs),(1,ys)) for j in range(int(np.quantile(v,.25)),int(np.quantile(v,.75))+1)); side=(yy<ax[1]) if ax[0] else (xx<ax[1])
        for q in (side,~side):
            b=a*q; y,x=np.nonzero(b>.4)
            if len(x): P.append((b.astype(np.float32),float(x.mean()),float(y.mean()),len(x)))
    return P
def _aff(cx,cy,ang,fx,tx,ty,k=1.):
    a=math.radians(ang); c,s=math.cos(a)*k,math.sin(a)*k; A=np.array([[c*fx,s],[-s*fx,c]],np.float64); return np.hstack([A,np.array([[tx],[ty]])-A@np.array([[cx],[cy]])]).astype(np.float32)
@functools.lru_cache(2048)
def scatter(name,ch,seed):
    """where each stroke sits when the letter cannot be read: [(angle, flip, x, y)] in units of the cell"""
    S=96; P=strokes(name,ch,256); q=S/256; small=[(cv2.resize(p[0],(S,S),interpolation=cv2.INTER_AREA),p[1]*q,p[2]*q) for p in P]; rng=np.random.default_rng(zlib.crc32(f'{ch}|{seed}'.encode())); base=cv2.resize(mask(name,ch,256),(S,S),interpolation=cv2.INTER_AREA); ink=base.sum(); ys,xs=np.nonzero(base>.3); lo=np.array([xs.min(),ys.min()]);hi=np.array([xs.max(),ys.max()]); best=None
    for k in range(90):
        order=rng.permutation(len(P)); T=[]; acc=np.zeros((S,S),np.float32)
        for i,(m,cx,cy) in enumerate(small):
            j=order[i]; ang=float(rng.choice([90,-90,180,0 if rng.random()<.15 else 90,-90])+rng.normal(0,7)); fl=-1. if rng.random()<.5 else 1.; tx=small[j][1]*.8+S*.5*.2+rng.normal(0,S*.06); ty=small[j][2]*.8+S*.5*.2+rng.normal(0,S*.06); T.append((ang,fl,tx/S,ty/S)); acc+=cv2.warpAffine(m,_aff(cx,cy,ang,fl,tx,ty),(S,S),flags=cv2.INTER_LINEAR)
        over=np.clip(acc-1,0,None).sum()/ink; near=(cv2.dilate(acc,np.ones((3,3)))>.3).sum(); lost=max(0,1-acc.sum()/ink); y,x=np.nonzero(acc>.3); box=abs(np.array([x.min(),y.min()])-lo).sum()+abs(np.array([x.max(),y.max()])-hi).sum() if len(x) else 99; same=np.minimum(acc,base).sum()/ink
        e=over*6+lost*6+box/S*1.6+max(0,same-.45)*4
        if best is None or e<best[0]: best=(e,T)
    return best[1]
def ease(t): t=min(max(t,0),1); return t*t*(3-2*t)
def back(t,s=1.4): t=min(max(t,0),1)-1; return t*t*((s+1)*t+s)+1
def cell(name,ch,t,seed,n):
    """ink of one syllable in an n x n cell"""
    S=256 if n<=340 else (512 if n<=700 else 1024); k=n/S
    if t>=1 or ch in PLAIN: m=mask(name,ch,S); return cv2.resize(m,(n,n),interpolation=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC)
    P=_fine(name,ch) if S==256 else _big(name,ch,S); T=scatter(name,ch,seed); out=np.zeros((n,n),np.float32); m_=len(P)
    for i,(p,cx,cy,_) in enumerate(P):
        a,f,tx,ty=T[i]; w=.45; u=back((t-(1-w)*i/max(1,m_-1))/w,1.1) if t>0 else 0.; fx=f+(1-f)*min(max(u,0),1); x=tx*S+(cx-tx*S)*u; y=ty*S+(cy-ty*S)*u-math.sin(math.pi*min(max(u,0),1))*S*.05; ang=a*(1-u)
        if abs(fx)<.22: fx=.22 if fx>=0 else -.22
        A=_aff(cx,cy,ang,fx,x,y); A=np.vstack([A,[0,0,1]]); K=np.array([[k,0,(k-1)/2],[0,k,(k-1)/2],[0,0,1]]); src=p if k>=1 else cv2.GaussianBlur(p,(0,0),max(.01,.38/k-.3)) if k<.8 else p
        out=np.maximum(out,cv2.warpAffine(src,(K@A)[:2].astype(np.float32),(n,n),flags=cv2.INTER_LINEAR))
    return out
def _crumbs(m,own,n):
    """a cut through a syllable can leave a crumb of a stroke on the wrong side: it goes to the piece it hangs on"""
    ink=m>.35; A=ink.sum()
    for i in range(n):
        k,l,st,_=cv2.connectedComponentsWithStats((ink&(own==i)).astype(np.uint8),connectivity=8)
        for j in range(1,k):
            if st[j,4]>.035*A or (k==2 and st[j,4]>.012*A): continue
            c=(l==j).astype(np.uint8); d=cv2.dilate(c,np.ones((5,5),np.uint8))>0; o=own[d&ink&(own!=i)]
            if len(o): own=own.copy(); own[(cv2.dilate(c,np.ones((9,9),np.uint8))>0)&(own==i)&~(ink&(l!=j))]=np.bincount(o).argmax()
    return own
@functools.lru_cache(2048)
def _fine(name,ch):
    """the pieces for drawing: a soft edge belongs to the nearest piece only (otherwise a hair of the neighbour goes along). Their places come from strokes(), so that every sign stays as it was"""
    P=strokes(name,ch,256); m=mask(name,ch,256); own=_crumbs(m,np.stack([cv2.GaussianBlur((p[0]>.35).astype(np.float32),(0,0),1.6) for p in P]).argmax(0),len(P)); return [(m*(own==i),*p[1:]) for i,p in enumerate(P)]
@functools.lru_cache(256)
def _big(name,ch,S):
    """the same pieces, in the same order, at a higher resolution"""
    m=mask(name,ch,S); q=S//256; out=[]
    lab=np.stack([cv2.resize(cv2.GaussianBlur(p[0],(0,0),1.2),(S,S),interpolation=cv2.INTER_LINEAR) for p in strokes(name,ch,256)]); own=_crumbs(m,lab.argmax(0),len(lab))
    for i,p in enumerate(strokes(name,ch,256)): out.append((m*(own==i),p[1]*q,p[2]*q,p[3]))
    return out
def layout(text,name,size,track=0.,vertical=False,line=1.3,x=0,y=0,align='c'):
    """-> [(ch,cx,cy,size)] centred at x,y (pixels). A newline breaks lines (columns if vertical)."""
    out=[]; f=font(name,200); L=text.split('\n')
    for li,row in enumerate(L):
        if vertical:
            H=len(row)*size*(1+track)
            for i,c in enumerate(row): out.append((c,x+((len(L)-1)/2-li)*size*line,y-H/2+(i+.5)*size*(1+track),size))
        else:
            w=[f.getlength(c)/200*size+track*size for c in row]; W=sum(w); px=x-W/2 if align=='c' else x
            for c,a in zip(row,w): out.append((c,px+a/2,y+(li-(len(L)-1)/2 if align=='c' else li)*size*line,size)); px+=a
    return out
class Items(list): fontname='jua-400'
@functools.lru_cache(4096)
def _still(name,ch,on,seed,n): return cell(name,ch,1. if on else 0.,seed,n)
def draw(wh,items,t=1.,seed=0,**_):
    """ink coverage 0..1. t: one number, or one per item"""
    W,H=wh; can=np.zeros((H,W),np.float32); name=items.fontname
    for i,(ch,cx,cy,sz) in enumerate(items):
        ti=float(t[i] if hasattr(t,'__len__') else t)
        if ch==' ': continue
        n=max(6,int(round(sz/(1-2*PAD)))); s=_still(name,ch,ti>=1,seed*97+i,n) if ti<=0 or ti>=1 else cell(name,ch,ti,seed*97+i,n)
        x0=int(round(cx-n/2)); y0=int(round(cy-n/2)); X0,Y0=max(x0,0),max(y0,0); X1,Y1=min(x0+n,W),min(y0+n,H)
        if X1>X0 and Y1>Y0: can[Y0:Y1,X0:X1]=np.maximum(can[Y0:Y1,X0:X1],s[Y0-y0:Y1-y0,X0-x0:X1-x0])
    return np.clip(can,0,1)
def text(wh,s,name,size,t=1.,phase=0.,seed=0,crawl=0.,**k):
    it=Items(layout(s,name,size,x=wh[0]/2 if 'x' not in k else k.pop('x'),y=wh[1]/2 if 'y' not in k else k.pop('y'),**k)); it.fontname=name; return draw(wh,it,t,seed)
if __name__=='__main__':
    import sys
    rows=[]
    for s,f in (('행복약국','jua-400'),('두부 1500','yeon-sung-400'),('미용실','do-hyeon-400'),('머리 조심','song-myung-400'),('여탕 남탕','black-han-sans-400'),('김영희','nanum-pen-script-400')): rows.append(np.hstack([text((620,190),s,f,120,t,seed=3) for t in (0,.35,.6,.85,1)]))
    cv2.imwrite(sys.argv[1],((1-np.vstack(rows)*.9)*245).astype(np.uint8))
