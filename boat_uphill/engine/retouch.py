"""retouch.py - small faults of the photographed pictures, painted over as a retoucher does it: my own code, no picture generator. Places on the director's head follow her (tracks.json: measured in the pictures and in the 3D figure)."""
import os,json,functools,numpy as np,cv2
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
H,W=1080,1920; T=json.load(open(os.path.dirname(os.path.abspath(__file__))+'/tracks.json'))
s_=lambda a,b,v:(lambda u:u*u*(3-2*u))(np.clip((v-a)/(b-a),0,1)); lum=lambda c:c@np.float32([.114,.587,.299])
def poly(P,M=None,soft=1.5,box=None):
    """a polygon as a soft mask; M: affine, from the reference picture into this one. -> mask, (x0,x1,y0,y1)"""
    P=np.float32(P); P=P@np.float32([[M[0],M[3]],[M[1],M[4]]])+np.float32([M[2],M[5]]) if M is not None else P; g=int(soft*3)+3; x0,y0=np.floor(P.min(0)).astype(int)-g; x1,y1=np.ceil(P.max(0)).astype(int)+g; x0,y0,x1,y1=max(0,x0),max(0,y0),min(W,x1),min(H,y1); m=np.zeros((max(1,y1-y0),max(1,x1-x0)),np.uint8); cv2.fillPoly(m,[np.int32(np.round((P-[x0,y0])*16))],255,cv2.LINE_AA,4); return cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),soft) if soft else m.astype(np.float32)/255,(x0,x1,y0,y1)
def film_(c,hole):
    """a soap film over the hole: every pixel is the middle of its neighbours, the edge keeps its colours"""
    h,w=hole.shape; hole=hole.copy(); hole[[0,-1]]=0; hole[:,[0,-1]]=0; n=int(hole.sum())
    if not n: return c
    k=-np.ones((h,w),int); k[hole]=np.arange(n); y,x=np.nonzero(hole); I=[np.arange(n)]; J=[np.arange(n)]; V=[np.full(n,4.)]; b=np.zeros((n,3))
    for dy,dx in ((0,1),(0,-1),(1,0),(-1,0)): q=k[y+dy,x+dx]; g=q>=0; I.append(np.nonzero(g)[0]); J.append(q[g]); V.append(np.full(g.sum(),-1.)); b[~g]+=c[y[~g]+dy,x[~g]+dx]
    A=coo_matrix((np.concatenate(V),(np.concatenate(I),np.concatenate(J))),shape=(n,n)).tocsc(); o=c.astype(np.float32).copy(); o[hole]=np.stack([spsolve(A,b[:,i]) for i in range(3)],1); return o
def heal(im,P,M=None,edge=1.6,k=1.):
    """the place gets the colours of what is around it"""
    m,(x0,x1,y0,y1)=poly(P,M,edge); g=6; X0,X1,Y0,Y1=max(0,x0-g),min(W,x1+g),max(0,y0-g),min(H,y1+g)
    if X1-X0<4 or Y1-Y0<4: return im
    c=im[Y0:Y1,X0:X1].astype(np.float32); a=np.zeros(c.shape[:2],np.float32); a[y0-Y0:y1-Y0,x0-X0:x1-X0]=m; o=film_(cv2.GaussianBlur(c,(0,0),.8),a>.03); a=np.clip(a*1.35,0,1)[...,None]*k; im[Y0:Y1,X0:X1]=np.clip(c*(1-a)+o*a+.5,0,255).astype(np.uint8); return im
def even(im,P,edge=5.,fine=3.2,most=70.):
    """a dark smudge is made as light as what is around it; the brush strokes of the skin stay"""
    m,(x0,x1,y0,y1)=poly(P,None,edge); g=6; X0,X1,Y0,Y1=max(0,x0-g),min(W,x1+g),max(0,y0-g),min(H,y1+g); c=im[Y0:Y1,X0:X1].astype(np.float32); a=np.zeros(c.shape[:2],np.float32); a[y0-Y0:y1-Y0,x0-X0:x1-X0]=m; low=cv2.GaussianBlur(c,(0,0),fine); d=np.clip(film_(cv2.GaussianBlur(c,(0,0),2.),a>.03)-low,0,most); hi=c-low; im[Y0:Y1,X0:X1]=np.clip(low+d*a[...,None]+hi*(1-.35*a[...,None])+.5,0,255).astype(np.uint8); return im
def oval(x,y,rx,ry,n=28): u=np.linspace(0,2*np.pi,n,endpoint=False); return np.stack([x+rx*np.cos(u),y+ry*np.sin(u)],1)
def specks(im,x0,x1,d=11):
    """single bright dots in what is out of focus"""
    c=im[:,x0:x1]; m=cv2.medianBlur(c,5); b=(c.astype(np.int16)-m).max(-1)>d; b=cv2.dilate(b.astype(np.uint8),np.ones((3,3),np.uint8))>0; c[b]=cv2.GaussianBlur(m,(0,0),1.)[b]; return im
# ================= the director from the side: R5 (24.2-28 s), R7 (31-33 s) =================
HOOD=dict(R5=((1530,150),(1590,185),(1650,285),(1697,338),(1688,400),(1712,440),(1735,520),(1752,600),(1763,690),(1763,800),(1757,862),(1738,905),(1722,960),(1706,1010),(1696,1085),(1600,1085),(1640,1000),(1670,900),(1640,720),(1625,600),(1622,540),(1650,480),(1640,400),(1660,340),(1600,290),(1560,230)),
          R7=((1500,150),(1540,175),(1610,270),(1660,328),(1652,392),(1675,430),(1700,510),(1722,590),(1732,690),(1730,800),(1724,850),(1702,905),(1686,960),(1674,1010),(1664,1085),(1575,1085),(1600,1000),(1640,900),(1608,720),(1592,600),(1590,540),(1615,480),(1605,400),(1625,340),(1565,290),(1520,230)))
SEAM=dict(R5=((1076,945),(1100,946),(1114,944),(1121,939),(1129,937),(1137,943),(1142,952),(1137,960),(1118,960),(1100,957),(1078,955)),R7=((1022,917),(1050,919),(1062,918),(1070,911),(1077,909),(1086,917),(1092,926),(1086,933),(1066,933),(1048,930),(1024,928)))
SHARD=dict(R5=((1159,886),(1178,890),(1200,902),(1196,930),(1170,945),(1152,938),(1160,918),(1168,910),(1162,900)),R7=((1105,852),(1140,860),(1174,876),(1176,900),(1150,922),(1128,942),(1112,958),(1096,952),(1088,930),(1092,920),(1104,906),(1112,885)))
def side(im,s,f):
    """a smudge on the cheek, a cold hard strip on the back of the hood, splinters and a hole at the end of the scarf"""
    im=im.copy(); x,y=T[s+' cheek'][str(f)]; even(im,oval(x+1,y+2,39,31) if s=='R5' else oval(x+1,y+1,37,33))
    M=T[s+' scarf'][str(f)]; m,(x0,x1,y0,y1)=poly(SHARD[s],M,1.2)
    if x1-x0>8 and y1-y0>8:
        c=im[y0:y1,x0:x1].astype(np.float32); B,G,R=c[...,0],c[...,1],c[...,2]; o=s_(.56,.70,(R-B)/np.maximum(R,1))*s_(52,84,R)*m; o=np.clip(cv2.GaussianBlur(cv2.dilate(o,np.ones((3,3),np.uint8)),(0,0),.9)*1.25,0,1); d=((c.max(-1)<78)&(o<.05)).astype(np.float32); w=cv2.GaussianBlur(d,(0,0),9)+1e-4; q=(cv2.GaussianBlur(c*d[...,None],(0,0),9)+1e-4*np.float32([16,24,38]))/w[...,None]; o=o[...,None]; im[y0:y1,x0:x1]=np.clip(c*(1-o)+q*.92*o+.5,0,255).astype(np.uint8)
    heal(im,SEAM[s],M,1.4); im=strip(im,s,f); return specks(specks(im,0,560 if s=='R7' else 440),1700,1920)
def strip(im,s,f):
    """the cold hard strip on the back of the hood"""
    M=T[s+' hood'][str(f)]; m,(x0,x1,y0,y1)=poly(HOOD[s],M,2.5); c=im[y0:y1,x0:x1].astype(np.float32); cold=s_(1.5,9.,c[...,0]-(.55*c[...,2]+.45*c[...,1]))*m; cold=cv2.GaussianBlur(cv2.dilate(cold,np.ones((3,3),np.uint8)),(0,0),1.5)*np.clip(m*1.2,0,1); l=lum(c)[...,None]; q=l*.40*(np.float32([.80,1.02,.86]) if s=='R5' else np.float32([.58,.92,1.12])); k=cold[...,None]*.96; c=c*(1-k)+q*k; b=cv2.GaussianBlur(c,(0,0),4.2); k=np.clip(cv2.GaussianBlur(cv2.dilate(cold,np.ones((7,7),np.uint8)),(0,0),4.),0,1)[...,None]; im[y0:y1,x0:x1]=np.clip(c*(1-k)+b*k+.5,0,255).astype(np.uint8); return im
def collar(im,f):
    """R4: under the back seam of the guard's jacket a white corner of the shirt came through: cloth over it"""
    x,y=T['R4 nape'][str(f)]; x0,x1,y0,y1=int(x)-40,int(x)+40,int(y)-30,int(y)+30; c=im[y0:y1,x0:x1]; q=c.astype(np.int16); yy,xx=np.mgrid[y0:y1,x0:x1]; near=np.hypot((xx-x)/25.,(yy-y)/15.)<1; skin=(q[...,2]-q[...,0]>22)&(q[...,2]>66); navy=(q[...,0]-q[...,2]>18)&(q.max(-1)<135); k=np.ones((3,3),np.uint8); h=(q.min(-1)>62)&(q[...,0]>=q[...,2])&near
    if not h.any(): return im
    h=(cv2.dilate(h.astype(np.uint8),k,iterations=2)>0)&~(cv2.erode(skin.astype(np.uint8),k)>0); w=(navy&~h).astype(np.float32); b=cv2.GaussianBlur(w,(0,0),6)+1e-4; o=cv2.GaussianBlur(c.astype(np.float32)*w[...,None],(0,0),6)/b[...,None]; a=np.clip(cv2.GaussianBlur(h.astype(np.float32),(0,0),.7)*1.3,0,1)[...,None]; im=im.copy(); im[y0:y1,x0:x1]=np.clip(o*a+c*(1-a)+.5,0,255).astype(np.uint8); return im
def rim(im,f):
    """R1: black slits and stripes between the splinters at the rim of the client's shirt are closed with what is beside them"""
    x,y=T['R1 rim'][str(f)]; x0,x1,y0,y1=int(x)-84,int(x)+74,int(y)-66,int(y)+24; c=im[y0:y1,x0:x1].astype(np.float32); yy,xx=np.mgrid[y0:y1,x0:x1]; near=np.clip((1-np.hypot((xx-x+5)/62.,(yy-y+25)/23.))*5,0,1).astype(np.float32); e=lambda n:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(n,n)); top=c.max(-1)
    black=((top<74)&(c[...,2]-c[...,0]<24)).astype(np.uint8); black&=1-cv2.morphologyEx(black,cv2.MORPH_OPEN,e(13)); big=cv2.morphologyEx(c,cv2.MORPH_CLOSE,e(17)); a=cv2.GaussianBlur(cv2.dilate(black,e(5)).astype(np.float32),(0,0),1.)*near; l=cv2.morphologyEx(lum(c),cv2.MORPH_CLOSE,e(5))-lum(c); a=np.maximum(a,s_(16,40,l)*near*(lum(big)>120)*(lum(c)<92))[...,None]
    if a.max()<.02: return im
    im=im.copy(); im[y0:y1,x0:x1]=np.clip(c*(1-a)+cv2.GaussianBlur(big,(0,0),1.5)*a+.5,0,255).astype(np.uint8); return im
def room(im,n,f):
    if n=='R1': im=rim(im,f)
    if n=='R4': return collar(im,f)
    if n in('R5','R7'): return side(im,n,f)
    if n in('R3','R6'): return heal(im.copy(),oval(999.3,109.,6.5,6.5),edge=1.)      # a stray dot of light beside the lamp of the projector
    if n=='R1' and f in(80,81): im=im.copy(); heal(im,oval(649,338.6,15.5,6.4),edge=.9); heal(im,oval(772,338.,15.5,6.6),edge=.9); return im      # the lids were too short: a piece of the eye was seen above them
    return im
def deck(x,f,p):
    """C7, linear light: the inside of the boat, taken once more without clouds (deck.py), is laid over the picture. p: the kept piece"""
    q=np.load(p); x0,x1,y0,y1=q['box']; m=q['m'][...,None].astype(np.float32)/255; x=x.copy(); x[y0:y1,x0:x1]=x[y0:y1,x0:x1]*(1-m)+q['rgb'].astype(np.float32)*m; return x
def needles(im,x0=1000,x1=1530,y0=640,y1=905):
    """C3: needles thrown up by the bow looked like orange pen strokes on the hull: taken away there, the ones on the ground stay"""
    c=im[y0:y1,x0:x1]; f=cv2.GaussianBlur(c.astype(np.float32),(0,0),.6); o=f[...,2]-f[...,0]; k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11)); low=cv2.morphologyEx(o,cv2.MORPH_OPEN,k); b=cv2.medianBlur(c,23).astype(np.float32); hull=(b[...,2]-b[...,0]<64)&(lum(b)>50)&(lum(b)<150)&(b[...,1]-b[...,2]<4); m=((o-low>19)&hull&(f[...,2]-f[...,1]>17)).astype(np.uint8); n,l,s,_=cv2.connectedComponentsWithStats(m,connectivity=8); keep=np.zeros(n,bool); keep[1:]=s[1:,4]>=9; m=cv2.dilate(keep[l].astype(np.uint8),np.ones((5,5),np.uint8))
    if m.any(): im=im.copy(); im[y0:y1,x0:x1]=cv2.inpaint(c,m,4,cv2.INPAINT_TELEA)
    return im
@functools.lru_cache(maxsize=2)
def _veins(seed):
    """structure for a big rock seen from far: broad soft light and dark, and long steep folds. about -1..1, wider than the picture"""
    r=np.random.default_rng(seed); h,w=H+200,1100; n=lambda sx,sy,a:(lambda q:q/(q.std()+1e-6)*a)(cv2.GaussianBlur(r.normal(size=(h//4,w//4)).astype(np.float32),(0,0),sigmaX=sx/4,sigmaY=sy/4)); q=n(105,140,.62)+n(40,105,.36)+n(15,30,.16); q=cv2.resize(q,(w,h),interpolation=cv2.INTER_CUBIC); M=np.float32([[1,.22 if seed==1 else -.30,0],[0,1,0]]); return cv2.warpAffine(q,M,(w,h),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
def cliffs(im,f):
    """C6: the two near walls were flat dark boards. Air rises from the clouds in front of them, their surface gets folds, the thin bright crack goes away"""
    c=im.astype(np.float32); v=cv2.GaussianBlur(c,(0,0),1.).max(-1); u=(f-792)/95.; b=cv2.GaussianBlur(c,(0,0),1.); Y=np.arange(H); left=np.interp(Y,(0,165,330,540,720,790,945,1010),(184,204,248,302,348,434,514,560))-50*u+14; right=np.interp(Y,(0,60,170,430,540,640,780,890,930),(1690,1650,1632,1545,1515,1500,1440,1392,1370))-14*u-14; X=np.arange(W)[None]; m=(((v<104)|(lum(b)<142)&(b[...,2]-b[...,0]>36)&(Y[:,None]>640)|(lum(b)<112)&(b[...,2]-b[...,0]>30)&(Y[:,None]<170)&(X>1500))&((X<left[:,None])|(X>right[:,None]))).astype(np.uint8); e=lambda r:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)); q=cv2.morphologyEx(cv2.copyMakeBorder(m,40,40,40,40,cv2.BORDER_REPLICATE),cv2.MORPH_CLOSE,e(5)); q=np.minimum(q,cv2.dilate(cv2.morphologyEx(q,cv2.MORPH_OPEN,e(19)),e(50)))[40:-40,40:-40]; q[:,620:1300]=0; up=s_(585,490,Y.astype(np.float32))[:,None]; soft_=cv2.GaussianBlur(cv2.dilate(q,e(11)).astype(np.float32),(0,0),4.5)*(1-up)+cv2.GaussianBlur(q.astype(np.float32),(0,0),1.1)*up; core=cv2.GaussianBlur(cv2.erode(q,e(5)).astype(np.float32),(0,0),5.)
    y=np.arange(H,dtype=np.float32)[:,None]; o=c.copy()
    for X0,X1,seed,foot,dx in ((0,640,1,965+55*u,-50*u),(1280,W,2,882+30*u,-14*u)):
        r=c[:,X0:X1]; k=soft_[:,X0:X1]; n=_veins(seed); h_,w_=r.shape[:2]; n=cv2.warpAffine(n,np.float32([[1,0,dx-120],[0,1,-60]]),(w_,h_),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        med=cv2.medianBlur(im[:,X0:X1],21).astype(np.float32); deep=cv2.GaussianBlur(cv2.erode(q[:,X0:X1],e(12)).astype(np.float32),(0,0),4.)[...,None]; r=r-np.maximum(r-med-2,0)*.85*deep      # the crack and its splinters
        d=np.clip((foot-y)/900.,0,1); low=np.exp(-np.maximum(foot-y,0)/150.); a=(.075+.10*(1-d)+.24*low)*(1+.30*np.clip(n,-1.2,1.2)*(1-.5*low)); air=np.float32([168,178,214])*(1-low)[...,None]+np.float32([186,205,240])*low[...,None]; p=r*(1+.12*np.clip(n,-1.5,1.5)*core[:,X0:X1])[...,None]; p=p*(1-a[...,None])+air*a[...,None]
        o[:,X0:X1]=o[:,X0:X1]*(1-k[...,None])+p*k[...,None]
    return np.clip(o+.5,0,255).astype(np.uint8)
