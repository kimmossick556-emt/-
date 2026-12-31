"""small.py - three small repairs in the outdoor clips of the boatman. film.clip calls them with the toned picture (8 bit BGR) and the number of the photograph; each returns a new picture.
    heron  C2 (192-311)                             the white heron that flies through the sky behind the words is gone; the one that stands in the water stays
    bow    C5 (672-792; C9 shows the same pictures)  the tiny white dash of light between two planks is wood again
    pine   C3 (281-399)                             the falling needles that looked like pen strokes are gone, and so are the fern leaves that came through the floor of the bow
What lies behind the heron, the needles and the leaves was found once in the photographs themselves, in linear light, and is kept in small.npz.
    small.py                 finds it again for all pictures: after another grade or another shutter
    small.py C2 280 303      ... for these pictures only: after new photographs"""
import os,sys,functools,zipfile,numpy as np,cv2
import develop as D
HERE=os.path.dirname(os.path.abspath(__file__)); FILE=HERE+'/small.npz'; W,H=1920,1080
@functools.lru_cache(maxsize=1)
def kept():
    """small.npz -> {shot: {number: (rows, columns, colours)}}"""
    z=np.load(FILE); out={}
    for s in sorted({k[:2] for k in z.files}):
        a,n=np.cumsum(z[s+'_start']),z[s+'_long'].astype(int); e=np.cumsum(n); k=np.arange(e[-1])+np.repeat(a-e+n,n); y,x=np.divmod(k,W)      # runs of neighbouring points
        c=np.cumsum(z[s+'_colour'],1,dtype=np.uint8); c[1]+=c[0]; c[2]+=c[1]>>1; p=np.r_[0,e[np.cumsum(z[s+'_runs'])-1]]; out[s]={int(f):(y[i:j],x[i:j],c[(2,0,1),i:j].T) for f,i,j in zip(z[s+'_frames'],p,p[1:])}
    return out
def put(im,shot,f):
    """the kept colours in their places, with the fine dots that develop.tone gives every picture"""
    o=im.copy(); q=kept().get(shot,{}).get(int(f))
    if q is None: return o
    if D._dots is None: D.tone(np.zeros((H,W,3),np.float32))
    y,x,c=q; u,v=max(0,y.min()-8),max(0,x.min()-8); a=im[u:y.max()+9,v:x.max()+9].astype(np.float32); a[y-u,x-v]=c; b=cv2.GaussianBlur(a,(0,0),2.2); a=np.where(np.abs(b-a)<.8,b,a)      # whole steps of colour: no stripes in soft skies
    o[y,x]=np.clip(a[y-u,x-v]+.5+D._dots[y,x],0,255).astype(np.uint8); return o
def heron(im,f):
    """C2: the flying heron is gone, with legs and wing tips; behind it the sky, hills, trees and terraces of pictures in which it is elsewhere"""
    return put(im,'C2',f)
def pine(im,f):
    """C3: no needles in front of the boat, no fern leaves inside the bow"""
    return put(im,'C3',f)
def bow(im,f):
    """C5: what is much brighter than the line it lies on, 9-15 points away on both sides along the rim, is the dash of light. The wood beside it is carried on along the rim, with the grain of the planks above"""
    x0,x1,y0,y1=1330,1440,686,760; a=im[y0:y1,x0:x1].astype(np.float32); l=a@np.float32([.114,.587,.299]); g=cv2.GaussianBlur(l,(0,0),1.2); gx,gy=cv2.Sobel(g,cv2.CV_32F,1,0),cv2.Sobel(g,cv2.CV_32F,0,1)
    w=np.zeros_like(l); w[20:56,20:74]=1; w[cv2.dilate((a[...,0]>95).astype(np.uint8),np.ones((9,9),np.uint8))>0]=0; t=.5*np.arctan2(2*(gx*gy*w).sum(),((gx*gx-gy*gy)*w).sum())      # direction of the rim
    y,x=np.mgrid[-17:18,-17:18]; u,v=x*np.sin(t)-y*np.cos(t),x*np.cos(t)+y*np.sin(t); thin=np.exp(-v*v/.5); draw=lambda e,k:cv2.filter2D(e,-1,(k/k.sum()).astype(np.float32),borderType=cv2.BORDER_REPLICATE)      # u along the rim, v across
    over=l-np.maximum(*[draw(l,thin*((s*u>9)&(s*u<15))) for s in (-1,1)]); m=np.zeros_like(l); m[22:51,36:72]=np.clip((over[22:51,36:72]-9)/8,0,1); o=im.copy()
    if not m.any(): return o
    n3=np.ones((3,3),np.uint8); m=np.minimum(1,1.35*cv2.GaussianBlur(cv2.dilate(m,n3),(0,0),.7)); w=np.repeat(1-cv2.dilate(m,n3)[...,None],3,2); k=thin*np.exp(-u*u/50); b=draw(a*w,k)/np.maximum(draw(w,k),1e-4)+np.roll(a-cv2.GaussianBlur(a,(0,0),1.2),9,0)
    m=m[...,None]; o[y0:y1,x0:x1]=np.clip(a*(1-m)+b*m+.5,0,255).astype(np.uint8); return o
# ================= how small.npz is made =================
disc=lambda n:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(n,n))
def light(shot,f): import film; return film._exr(f'{film.BUILD}/lin/{shot}/{f:05d}.exr').copy()
def there(shot,f): import film,smear; return os.path.exists(f'{film.BUILD}/lin/{shot}/{f:05d}.exr') and os.path.exists(smear.path(shot,f))
def toned(x,shot,f,iz=None):
    """light x -> the picture of film.clip before any repair, without the fine dots. iz: 1/distance, if it is not the kept one"""
    import film,smear,tempfile; path,dots=smear.path,D._dots
    with tempfile.TemporaryDirectory() as t:
        try:
            if iz is not None: np.savez(t+'/z.npz',iz=(iz*65535+.5).astype(np.uint16)); smear.path=lambda *a:t+'/z.npz'
            D._dots=np.zeros((H,W,3),np.float32); return D.tone(smear.smear(np.maximum(x,0),shot,f),**film.grade(shot))
        finally: smear.path,D._dots=path,dots
@functools.lru_cache(maxsize=1)
def eye(): import air,worlds_land as L; return L,air.camera(**{k:L.CAM[k] for k in ('eye','to','fov')},W=W,H=H)
# ---- C2: the heron
@functools.lru_cache(maxsize=300)
def outline(f,old=False):
    """1 where the flying heron covers picture f (from its figure and flight in worlds_land). old: the higher flight of the first photographs"""
    from kit import bez,tube; from types import SimpleNamespace as N; L,c=eye(); t=f/24; u=t-8; fly=(lambda u:.268-.034*u-.007*np.sin(u*1.7)) if old else L.flight; P=lambda u:L.spot(.012+.090*u,fly(u),42+3.*u); v=P(u+.05)-P(u-.05); q=2*np.pi*2.1*t; p=P(u)+[0,0,.05*np.sin(q+2.)]
    a,b,g=np.radians(-6),-np.arctan2(v[2],np.hypot(v[0],v[1]))*.8,np.arctan2(v[1],v[0]); ca,sa,cb,sb,cg,sg=[k(e) for e in (a,b,g) for k in (np.cos,np.sin)]; R=np.array([[cg,-sg,0],[sg,cg,0],[0,0,1]])@np.array([[cb,0,sb],[0,1,0],[-sb,0,cb]])@np.array([[1,0,0],[0,ca,-sa],[0,sa,ca]])
    B=[]; i=np.arange(16)[:,None]*6+np.arange(5)[None]; F=np.stack([i,i+1,i+7,i+6],-1).reshape(-1,4)
    for K,r,n,s in (([(-.40,0,-.02),(-.18,0,.0),(.06,0,.015),(.22,0,.03)],[.010,.075,.085,.05],26,8),([(.18,0,.02),(.30,0,-.05),(.36,0,.02),(.32,0,.09),(.42,0,.10)],[.055,.036,.032,.026],26,8),([(.42,0,.10),(.52,0,.085),(.60,0,.07)],[.014,.002],26,8),*[([(-.30,y,-.02),(-.52,y,-.035),(-.78,y,-.03)],[.009]*2,14,5) for y in (.025,-.025)]):
        k=bez(K,n); B.append(tube(None,k,np.interp(np.linspace(0,1,len(k)),np.linspace(0,1,len(r)),r),seg=s))      # body, neck, beak, legs
    m=np.zeros((H,W),np.uint8); X=L.pines.project
    for V,faces in B+[(L.Heron.wing(N(u=np.linspace(0,1,17),c=np.linspace(0,1,6)),q,s),(F,)) for s in (1,-1)]:
        x,y,_=X(N(W=W,H=H),p+1.12*np.asarray(V,float)@R.T,c); e=np.int32(np.round((np.stack([x,y],-1)-.5)*16))
        for k in faces:
            for j in k: cv2.fillConvexPoly(m,e[j],255,cv2.LINE_AA,4)
    return (m>2).astype(np.uint8)
@functools.lru_cache(maxsize=60)
def view(q,old):
    """light, 1/distance and places without the heron of picture q, rows 100-419, left half. old: photographs with the first flight, if they are still there"""
    import film,smear; p=f'{film.BUILD}/lin/C2_oldbird/{q:05d}'
    if not (os.path.exists(p+'.exr') if old else there('C2',q)): return None
    s=slice(100,420),slice(0,1000); return (film._exr(p+'.exr') if old else light('C2',q))[s].copy(),np.load(p+'.npz' if old else smear.path('C2',q))['iz'][s].astype(np.float32)/65535,1-cv2.dilate(outline(q,old),disc(5))[s]
@functools.lru_cache(maxsize=130)
def seen(q,old,f,box):
    """the part box of moment f as picture q knows it: light, 1/distance, free of the heron, seen by nobody. The land is one rigid piece that glides, so every point is looked up where it stood"""
    L,c=eye(); x,iz,free=view(q,old); x0,x1,y0,y1=box; X,Y=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5); n=q-f; a,b,d=[np.dot([-L.SPEED*n/24,0,0],c[k]) for k in ('right','up','fwd')]; kx,ky=(X/W*2-1)*c['tx'],(1-Y/H*2)*c['ty']
    to=lambda i:((((kx+a*i)/(1+d*i)/c['tx']+1)/2*W-.5).astype(np.float32),((1-(ky+b*i)/(1+d*i)/c['ty'])/2*H-.5-100).astype(np.float32)); R=cv2.BORDER_REPLICATE; at=lambda e,i,how=cv2.INTER_NEAREST:cv2.remap(e,*to(i),how,borderMode=R); look=lambda j:(lambda k:k/np.maximum(1-d*k,1e-3))(at(iz,j))
    o=lambda *n:np.ones(n,np.uint8); K=o(3,2*int(abs(n)*1.6)+5); cut=lambda e:e[y0-100:y1-100,x0:x1]; i=np.full(X.shape,-1.,np.float32)
    for j in (cut(cv2.dilate(iz,K)),cut(iz),cut(cv2.erode(iz,K))):      # the distance decides the place and the place the distance: a few rounds, the nearest answer that holds
        for _ in range(8): j=look(j)
        i=np.where((np.abs(look(j)-j)<.02*np.maximum(j,1e-3)+1e-5)&(j>i),j,i)
    step=.7/(134*max(abs(n),1)); near=cv2.dilate(i,o(3,3)); rim=(near>np.maximum(i,0)+step)&((i>=0)|(near>.004)); i=np.where(rim,near,i); lost=i<0; deep=cv2.erode(np.where(lost,9,i).astype(np.float32),o(9,9)); i=np.where(lost,np.where(deep<9,deep,cut(iz)),i).astype(np.float32)      # points beside something nearer go with it; what nobody saw belongs to the far side
    l=np.clip(at(x,i,cv2.INTER_CUBIC),at(cv2.erode(x,o(3,3)),i),at(cv2.dilate(x,o(3,3)),i)); free=at(free,i)*(to(i)[0]>-1.5); mixed=(at((cv2.dilate(iz,o(5,5))>iz+step).astype(np.uint8),i)>0)&~rim&(n!=0)
    good,back=(free>0)&~mixed&~lost&(i<.004),i<cv2.erode(i,o(9,9))+step
    for k in (back,~back):      # half leaf, half sky: clean colour from beside, from the same distance
        g=(good&k).astype(np.float32)
        for r in (6.,1.6): w=cv2.GaussianBlur(g,(0,0),r); m=(mixed|lost)&(i<.004)&k&(w>.02); l=np.where(m[...,None],cv2.GaussianBlur(l*g[...,None],(0,0),r)/np.maximum(w,1e-3)[...,None],l)
    return l,i,free.astype(np.uint8),lost
def behind(f,hole):
    """light and 1/distance of the places hole at moment f, from the nearest pictures in which the heron is elsewhere -> (x0,x1,y0,y1), light, 1/distance, how many points nobody saw"""
    yy,xx=np.nonzero(hole); x0,x1,y0,y1=box=tuple(int(q) for q in (max(0,xx.min()-2),min(W,xx.max()+3),yy.min()-2,yy.max()+3)); h=hole[y0:y1,x0:x1]
    C=sorted([(abs(q-f),0,q,True) for q in range(240,300,8)]+[(abs(q-f),1,q,False) for q in range(192,304) if q!=f]); rest=np.ones(h.shape,np.float32); l=np.zeros(h.shape+(3,),np.float32); d=np.zeros(h.shape,np.float32)
    for size,least in ((17,250),(9,60),(5,12),(1,1)):      # first big pieces, small corners last
        for n,_,q,old in C:
            r=(rest>.05)&h
            if not r.any(): break
            if n>30 or view(q,old) is None or (cv2.erode(view(q,old)[2],disc(size))[y0-100:y1-100,x0:x1]*r).sum()<least: continue
            c,i,free,lost=seen(q,old,f,box); a=cv2.erode(cv2.copyMakeBorder(free,9,9,9,9,cv2.BORDER_REPLICATE),disc(size))[9:-9,9:-9]*(~lost if size>1 else 1)
            if (a*r).sum()<min(least,r.sum()): continue
            a=np.ones(h.shape,np.float32) if a[h].all() else cv2.GaussianBlur(a.astype(np.float32),(0,0),.8)*a; d=np.where((a*rest>.5)|(d==0)&(a>0),i,d); l+=c*(rest*a)[...,None]; rest=rest*(1-a)
    seen.cache_clear(); return box,l/np.maximum(1-rest,1e-3)[...,None],d,int(((rest>.05)&h).sum())
def sky(f):
    """C2 without the flying heron: light and 1/distance"""
    import smear; x,iz=light('C2',f),np.load(smear.path('C2',f))['iz'].astype(np.float32)/65535; hole=cv2.dilate(outline(f),disc(5))>0; (x0,x1,y0,y1),l,d,left=behind(f,hole); h=hole[y0:y1,x0:x1]; x[y0:y1,x0:x1][h]=l[h]; iz[y0:y1,x0:x1][h]=d[h]; return x,iz,left
# ---- C3: the needles and the fern leaves
def bare(f,leaves=True):
    """light of C3 without the needles. worlds_land.pines.specks draws them over the finished light, front draws the close trunks over them: both are drawn again here and taken away. leaves: without the ferns inside the bow, too"""
    from types import SimpleNamespace as N; L,c=eye(); P_=L.pines; s=N(W=W,H=H,t0=P_.t0,rise=P_.rise,posts=((8.2,-.36,.10,2,.035),(6.0,1.47,.13,3,.03),(3.7,.52,.088,1,-.05))); x=light('C3',f); t=f/24; age,r=P_.born(s,t,20,.8,2); side=np.where(r[:,0]<.7,-1.,1.)
    P=np.c_[3.02-1.1*r[:,1]**2-L.SPEED*age+.7*age*(r[:,2]-.2),side*(.34+.3*r[:,1])+side*(.3+.8*r[:,3])*age,.26+(1.0+1.1*r[:,4])*age-3.6*age**2]; a=r[:,5]*6.28+age*(9*r[:,1]-4); X,Y,Z=P_.project(s,P,c); m=np.zeros((H,W),np.float32); h=.045*W/(2*c['tx'])/Z*np.array([np.cos(a),np.sin(a)*.8])
    for i in np.flatnonzero(P[:,2]>.12): cv2.line(m,*[(int((X[i]+k*h[0,i])*16),int((Y[i]+k*h[1,i])*16)) for k in (-1,1)],float(np.clip(1.15-age[i]*1.4,0,.9)),2,cv2.LINE_AA,4)
    m*=.85; k=m>0; T,O=[P_.front(s,np.full((H,W,3),q,np.float32),t,c) for q in (0,1)]; q=m[k][:,None]; x[k]=np.maximum((x[k]-q*(T[k]+(O-T)[k]*np.float32([.17,.085,.035])))/(1-q),0)
    if leaves and 375<=f<=382:      # the boat lies exactly as one stroke (48 pictures) earlier, without leaves: that wood, in the brightness of now
        s=slice(690,745),slice(1340,1420); a,b=x[s]+1e-4,bare(f-48,False)[s]+1e-4; r=np.log(a/b); e=cv2.GaussianBlur(r[...,1]-.5*(r[...,0]+r[...,2]),(0,0),.7); e[:385-f]=0; e[:,:10]=0; n,j=cv2.connectedComponents((e>.06).astype(np.uint8)); m=np.isin(j,[i for i in range(1,n) if e[j==i].max()>.1]).astype(np.uint8)
        d=cv2.distanceTransform(1-m,cv2.DIST_L2,5); w=np.clip((7.5-d)/4,0,1)[...,None]; w=w*w*(3-2*w); k=(d>4).astype(np.float32)[...,None]; blur=lambda q:cv2.GaussianBlur(q,(0,0),5.).reshape(k.shape[:2]+(-1,)); x[s]=a*(1-w)+b*np.exp(blur(np.clip(r,-.5,.5)*k)/np.maximum(blur(k),1e-3))*w-1e-4
    if leaves:      # and the gap between two planks at the foot of the inner corner (the one of bow): no greener and no lighter than the wood above it
        a=x[712:732,1374:1400]; l=a@np.float32([.2126,.7152,.0722]); r,g,b=np.moveaxis(a+1e-5,-1,0); e=np.log(g/np.sqrt(r*b)); k=(e<.1)&(l<.06)
        if k.any(): c=np.median(a[k],0); w=np.clip((e-.1)/.08,0,1); a[:]=a*(1-w[...,None])+c*(w*np.minimum(1,l/np.median(l[k])))[...,None]
    return x
def make(shot,frames):
    """finds the points of these pictures that change, and their colours; the other pictures keep theirs. Changes of one step and faint spots of one or two points are left out"""
    got=dict(kept().get(shot,{})) if os.path.exists(FILE) else {}
    for f in frames:
        if not there(shot,f): print(shot,f,'is not photographed yet',flush=True); continue
        a=toned(light(shot,f),shot,f); x,iz,left=sky(f) if shot=='C2' else (bare(f),None,0); b=toned(x,shot,f,iz); d=np.abs(a.astype(int)-b).max(-1)
        _,j,q,_=cv2.connectedComponentsWithStats(cv2.morphologyEx((d>1).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))); k=q[:,4]>=3; k[j[d>3]]=True; k[0]=False; y,x=np.nonzero(k[j]); got.pop(f,None); print(shot,f,'points',len(y),'not found',left,flush=True)
        if len(y): got[f]=y,x,b[y,x]
    save(shot,got)
def save(shot,got):
    """{number: (rows, columns, colours)} -> small.npz: runs of neighbouring points, and the steps from colour to colour"""
    z=dict(np.load(FILE)) if os.path.exists(FILE) else {}; F=sorted(got); A,N,M=[],[],[]
    for f in F: k=got[f][0]*W+got[f][1]; i=np.flatnonzero(np.r_[True,np.diff(k)>1]); A.append(k[i]); N.append(len(i)); M.append(np.diff(np.r_[i,len(k)]))
    b,g,r=np.concatenate([got[f][2] for f in F]).astype(int).T; long=np.concatenate(M); z.update({shot+'_frames':np.array(F,np.uint16),shot+'_runs':np.array(N,np.uint16),shot+'_start':np.diff(np.concatenate(A),prepend=0).astype(np.int32),shot+'_long':long.astype(np.min_scalar_type(long.max())),shot+'_colour':np.diff([g,r-g,b-r//2],axis=1,prepend=0).astype(np.uint8)})
    with zipfile.ZipFile(FILE+'.part','w',zipfile.ZIP_LZMA) as o:      # an ordinary .npz, only packed tighter
        for k,v in z.items():
            with o.open(k+'.npy','w') as n: np.lib.format.write_array(n,np.ascontiguousarray(v))
    os.replace(FILE+'.part',FILE); kept.cache_clear(); print(FILE,os.path.getsize(FILE),'bytes')
if __name__=='__main__':
    cv2.setNumThreads(2); a=sys.argv[1:]; n=[int(q) for q in a if q.isdigit()]
    for s in [q for q in a if not q.isdigit()] or ['C2','C3']: r=dict(C2=(192,303),C3=(288,399))[s] if not n else (n[0],n[-1]); make(s,range(r[0],r[1]+1))
