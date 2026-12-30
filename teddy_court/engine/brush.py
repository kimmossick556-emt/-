"""brush.py - the brushes of retouch.py: every one takes a finished photograph x (linear light, float32) and gives back the photograph with one small flaw painted out. Nothing is invented: colours come from right beside the spot, points of light sit where the lamp of the scene is mirrored (beads.py)"""
import math,numpy as np,cv2
G=lambda v,s:cv2.GaussianBlur(v,(0,0),s) if s>0 else v
El=lambda d:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(d)|1,)*2)
def soft(shape,x0,y0,x1,y1,s): m=np.zeros(shape[:2],np.float32); m[max(0,y0):y1,max(0,x0):x1]=1; return G(m,s)
def oval(shape,cx,cy,a,b,turn=0.,edge=1.2):
    """1 inside an ellipse with half axes a, b (turn in degrees), soft edge of about `edge` pixels"""
    yy,xx=np.mgrid[0:shape[0],0:shape[1]].astype(np.float32); t=np.radians(turn); u=(xx-cx)*np.cos(t)+(yy-cy)*np.sin(t); v=-(xx-cx)*np.sin(t)+(yy-cy)*np.cos(t); r=np.sqrt((u/a)**2+(v/b)**2); return np.clip((1-r)*min(a,b)/edge+.5,0,1).astype(np.float32)
def area(x,box,far): X0,Y0,X1,Y1=max(0,box[0]-far),max(0,box[1]-far),min(x.shape[1],box[2]+far),min(x.shape[0],box[3]+far); return X0,Y0,X1,Y1,x[Y0:Y1,X0:X1]
def dim(x,box,k,s):
    """the box gets k times its light, soft edge"""
    return x*(1+(k-1)*soft(x.shape,*box,s))[...,None]
def crown(x,file):
    """her own hair, photographed by itself, lies over the picture (the roof of the tent had cut the head to a point). file: the hair, its cover (0..1) and its place"""
    q=np.load(file); X0,Y0,X1,Y1=q['box']; c=q['a'][...,None]; x=x.copy(); x[Y0:Y1,X0:X1]=x[Y0:Y1,X0:X1]*(1-c)+q['rgb']; return x
def crescent(x,cx,cy,a,b,turn,k):
    """a soft dark line, e.g. of a closed eye"""
    return x*(1-(1-k)*oval(x.shape,cx,cy,a,b,turn,b*.9))[...,None]
def torch(x,box,X,Y,z):
    """the shining lens inside the box goes out; it shines again where the beam of light begins (X,Y, size z)"""
    x0,y0,x1,y1=box; w=(x[y0:y1,x0:x1].min(-1)>1.2).astype(np.uint8); n,l,S,c=cv2.connectedComponentsWithStats(w)
    if n<2: raise SystemExit('torch: no lens in the box')
    i=1+int(np.argmax(S[1:,4])); lx,ly=x0+c[i][0],y0+c[i][1]; q=np.random.default_rng(2); m=oval(x.shape,lx,ly,30*z,25*z,-18,11.)[...,None]; dark=np.array([.0022,.0021,.0020],np.float32)*(1+.35*q.normal(size=x.shape[:2]).astype(np.float32))[...,None]
    x=x*(1-m)+np.minimum(x,dark)*m; k=oval(x.shape,X,Y,14.5*z,9.*z,-18,1.6)[...,None]; return x*(1-k)+np.array([5.4,4.95,4.55],np.float32)*k
def strands(x,cx,cy,r):
    """brown hairs in front of a black glass eye (circle) are taken out; its points of light and the window in it stay"""
    X0,Y0,X1,Y1,p=area(x,(int(cx-r),int(cy-r),int(cx+r),int(cy+r)),12); yy,xx=np.mgrid[Y0:Y1,X0:X1].astype(np.float32); R=np.hypot(xx-cx,yy-cy)
    w=((p[...,0]>1.35*p[...,2]+.002)&(p[...,0]>.008)&(R<r)).astype(np.uint8); w=cv2.dilate(w,El(5)); ok=((w==0)&(R<r)&(p.max(-1)<.10)).astype(np.float32); f=G(p*ok[...,None],5.)/np.maximum(G(ok,5.),1e-3)[...,None]
    m=(G(w.astype(np.float32),.8)*np.clip((.90*r-R)/4.,0,1))[...,None]; x=x.copy(); x[Y0:Y1,X0:X1]=p*(1-m)+np.minimum(p,f)*m; return x
def lashes(x,P,dots=(),lights=()):
    """the same for an eye that is half closed (outline P of the glass): hairs at the edge of the lid stay. dots: (x,y,radius) of second points of light that go out, lights: of points of light that hairs had cut into"""
    X,Y=zip(*P); X0,Y0,X1,Y1,p=area(x,(int(min(X)),int(min(Y)),int(max(X)),int(max(Y))),14); I=np.zeros(p.shape[:2],np.uint8); cv2.fillPoly(I,[np.round(np.array(P)-[X0,Y0]).astype(np.int32)],1); yy,xx=np.mgrid[Y0:Y1,X0:X1].astype(np.float32)
    w=((p[...,0]>1.2*p[...,2]+.0012)&(p[...,0]>.004)&(p[...,2]<.25)).astype(np.uint8)*I; w=cv2.dilate(w,El(5))*I
    d=np.zeros_like(w)
    for cx,cy,r in dots: d|=(np.hypot(xx-cx,yy-cy)<r).astype(np.uint8)
    w|=d
    ok=((w==0)&(I>0)&(p.max(-1)<.05)).astype(np.float32); u=v=0.
    for sg,k in ((4.,1.),(14.,.01)): u=u+k*np.stack([G(p[...,c]*ok,sg) for c in range(3)],-1); v=v+k*G(ok,sg)
    m=(G(w.astype(np.float32),.8)*np.maximum(G(I.astype(np.float32),1.5),G(d.astype(np.float32),.6)*1.2).clip(0,1))[...,None]; q=p*(1-m)+np.minimum(p,u/np.maximum(v,1e-6)[...,None])*m
    for cx,cy,r in lights: e=np.clip((r-np.hypot(xx-cx,yy-cy))/1.4+.5,0,1)[...,None]; i=p.min(-1)[e[...,0]>.9]; c=p[e[...,0]>.9][i>=np.percentile(i,60)].mean(0); q=q*(1-e)+c*e
    x=x.copy(); x[Y0:Y1,X0:X1]=q; return x
def night(x,box,k,s=8.,lo=.009,hi=.024):
    """what is nearly black becomes black (times k); everything brighter in the box stays"""
    m=soft(x.shape,*box,s); q=np.minimum(G(x.max(-1),6.),4*G(x.max(-1),1.5)); w=1-np.clip((q-lo)/(hi-lo),0,1); return x*(1-(1-k)*m*w)[...,None]
def heal(x,box,dx,dy,s=3.,ring=9,far=.50,only=None,v=0.,least=.004,poly=None):
    """cloth from (dx,dy) further is laid over the box and takes on the light of the place where it now lies: the difference along the rim is carried on into the middle. Parts of the rim that are another material (difference above `far`, or darker than `least`) do not count. only='dark' (darker than v), 'blue', 'cream': not the whole box, just what looks like that. poly: only inside this outline"""
    P=ring+int(4*s)+4; X0,Y0,X1,Y1,p=area(x,box,P); q=np.roll(x,(-dy,-dx),(0,1))[Y0:Y1,X0:X1]; I=np.zeros(p.shape[:2],np.uint8); I[max(0,box[1]-Y0):box[3]-Y0,max(0,box[0]-X0):box[2]-X0]=1
    if poly is not None: M=np.zeros_like(I); cv2.fillPoly(M,[np.array(poly,np.int32)-[X0,Y0]],1); I=I*M
    if only:
        g=np.stack([G(p[...,c],1. if only!='blue' else 2.5) for c in range(3)],-1); w=g.max(-1)<v if only=='dark' else g[...,2]>v*g[...,0] if only=='blue' else (g[...,0]>1.12*g[...,2])&(g.mean(-1)>v); I=cv2.dilate(cv2.morphologyEx((w&((g.max(-1)>least)|(only=='dark'))).astype(np.uint8)*I,cv2.MORPH_OPEN,El(3)),El(9))
        if only=='blue': I=I*(g.max(-1)>least).astype(np.uint8)
        if not I.any(): return x
    l=lambda v:np.log(np.stack([G(v[...,c],3. if not only else 1.) for c in range(3)],-1)+2e-3); D=l(p)-l(q); o=((cv2.dilate(I,np.ones((2*ring+1,)*2,np.uint8))>0)&(I==0)&(np.abs(D).max(-1)<far)&(p.max(-1)>least)).astype(np.float32); a=b=0.
    for sg,w in ((5.,1.),(15.,.05),(60.,.001)): a=a+w*np.stack([G(D[...,c]*o,sg) for c in range(3)],-1); b=b+w*G(o,sg)
    f=(q+2e-3)*np.exp(a/np.maximum(b,1e-7)[...,None])-2e-3; m=G(I.astype(np.float32),s if not only else 1.2)[...,None]; x=x.copy(); x[Y0:Y1,X0:X1]=p*(1-m)+np.maximum(f,0)*m; return x
def mote(x,box,v,dx,dy=0,grow=2,s=.8):
    """a small dark thing on the border of two materials goes: only the largest dark spot (darker than v) inside the box, grown by `grow` pixels, takes what lies (dx,dy) further; skin (much more red than green) stays skin"""
    X0,Y0,X1,Y1,p=area(x,box,10); I=np.zeros(p.shape[:2],bool); I[box[1]-Y0:box[3]-Y0,box[0]-X0:box[2]-X0]=True; g=np.stack([G(p[...,c],.7) for c in range(3)],-1); w=((g.max(-1)<v)&I).astype(np.uint8); n,l,S,_=cv2.connectedComponentsWithStats(cv2.dilate(w,El(3)))
    if n<2: return x
    m=cv2.dilate((l==1+int(np.argmax(S[1:,4]))).astype(np.uint8),El(2*grow+1)); m=G((m*(cv2.morphologyEx((g[...,0]>1.95*g[...,1]).astype(np.uint8),cv2.MORPH_OPEN,El(5))==0)).astype(np.float32),s)[...,None]; x=x.copy(); q=np.roll(x,(-dy,-dx),(0,1))[Y0:Y1,X0:X1]; x[Y0:Y1,X0:X1]=p*(1-m)+q*m; return x
def damp(x,box,v,to,k=.02,tint=(.87,.86,1.),s=3.):
    """something pale that shines through a gap in the box shines no more: what is lighter than v takes on the light `to` and the colour `tint` of the shaded cloth around it and keeps k of its own; coloured things (red wool, blue cloth) stay"""
    g=np.stack([G(x[...,c],.6) for c in range(3)],-1); l=g.max(-1); w=(np.clip((g.min(-1)/np.maximum(l,1e-5)-.34)/.12,0,1)*np.clip(l/v-1,0,1)*soft(x.shape,*box,s))[...,None]; n=np.random.default_rng(5).normal(size=l.shape).astype(np.float32); return x*(1-w)+w*((to*(1+.16*G(n,.7)*2)+l*k))[...,None]*np.float32(tint)
def claw(x,box,y=None):
    """a cream-coloured claw that pierced the blue tie goes: blue cloth from around it (white stripes do not count) closes the gap; if y is given, the whole claw is taken from there, the photograph beside this one"""
    X0,Y0,X1,Y1,p=area(x,box,30); I=np.zeros(p.shape[:2],np.uint8); I[box[1]-Y0:box[3]-Y0,box[0]-X0:box[2]-X0]=1; cream=lambda q:(lambda g:((g[...,0]>1.10*g[...,2])&(g.mean(-1)>.03)).astype(np.uint8)*I)(np.stack([G(q[...,c],1.) for c in range(3)],-1))
    w=cv2.dilate(cream(p),El(11)); o=((w==0)&(p[...,2]>1.25*p[...,0])).astype(np.float32); a=b=0.
    for sg,k in ((4.,1.),(12.,.02)): a=a+k*G(p*o[...,None],sg); b=b+k*G(o,sg)
    f=a/np.maximum(b,1e-6)[...,None]*(1+.14*np.random.default_rng(3).normal(size=I.shape+(1,)).astype(np.float32)); w=G(w.astype(np.float32),1.2)[...,None]; p=p*(1-w)+f*w
    if y is not None: q=y[Y0:Y1,X0:X1]; w=G(cv2.dilate(cv2.morphologyEx(cream(q),cv2.MORPH_OPEN,El(7)),El(5)).astype(np.float32),1.)[...,None]; p=p*(1-w)+q*w
    x=x.copy(); x[Y0:Y1,X0:X1]=p; return x
def cover(x,box,dx,dy,s=2.5):
    """cloth from (dx,dy) further is laid over the box, soft edge"""
    m=soft(x.shape,*box,s)[...,None]; return x*(1-m)+np.roll(x,(-dy,-dx),(0,1))*m
def spark(x,cx,cy,r=2.3,v=4.,tint=(1.,.96,.90)):
    """a small clean point of light"""
    X0,Y0,X1,Y1,p=area(x,(int(cx),int(cy),int(cx)+1,int(cy)+1),int(6*r+4)); yy,xx=np.mgrid[Y0:Y1,X0:X1].astype(np.float32); e=np.clip((r-np.hypot(xx-cx,yy-cy))/1.3+.5,0,1); x=x.copy(); x[Y0:Y1,X0:X1]=p+(e*e*(3-2*e)*v)[...,None]*np.array(tint,np.float32); return x
def press(x,box,k=11,over=1.6,s=3.,least=0.):
    """bright specks on a plain in the box go down to what lies around them (opening with a disc of k pixels)"""
    X0,Y0,X1,Y1,p=area(x,box,40); z=cv2.morphologyEx(cv2.copyMakeBorder(p,20,20,20,20,cv2.BORDER_REFLECT),cv2.MORPH_OPEN,El(k))[20:-20,20:-20]; z=G(z,k*.35)*over+least; m=soft(p.shape,box[0]-X0,box[1]-Y0,box[2]-X0,box[3]-Y0,s)[...,None]; x=x.copy(); x[Y0:Y1,X0:X1]=p*(1-m)+np.minimum(p,z)*m; return x
def fleck(x,box,v=.10,grow=5,s=2.):
    """only the bright specks themselves (darkest channel above v) inside the box take on the colour of what is directly around them; hairs and cloth stay as they are"""
    X0,Y0,X1,Y1,p=area(x,box,30); I=np.zeros(p.shape[:2],np.float32); I[box[1]-Y0:box[3]-Y0,box[0]-X0:box[2]-X0]=1; w=((p.min(-1)>v)&(I>0)).astype(np.uint8)
    if not w.any(): return x
    w=cv2.dilate(w,El(grow)); o=(w==0).astype(np.float32); f=G(p*o[...,None],s)/np.maximum(G(o,s),1e-4)[...,None]; b=G(p*o[...,None],s*3)/np.maximum(G(o,s*3),1e-4)[...,None]; k=np.clip(G(o,s)*8,0,1)[...,None]; f=f*k+b*(1-k); w=G(w.astype(np.float32),.8)[...,None]; x=x.copy(); x[Y0:Y1,X0:X1]=p*(1-w)+np.minimum(p,f)*w; return x
def grey(x,box,tint=(.96,1.,1.03),s=1.):
    """the blue in the box loses its colour, its light stays"""
    m=soft(x.shape,*box,2.); w=np.clip((x[...,2]/np.maximum(x[...,0],1e-4)-1.15)/.35,0,1)*np.clip((x[...,2]-.012)/.012,0,1); w=G(cv2.morphologyEx(w.astype(np.float32),cv2.MORPH_CLOSE,El(5)),s)*m; l=(x*np.array([.25,.5,.25],np.float32)).sum(-1,keepdims=True)*np.array(tint,np.float32); return x*(1-w[...,None])+l*w[...,None]
def brown(x,box,k,s=20.):
    """a brown glow behind somebody gets k times its light; skin, teeth and cloth of another colour stay"""
    b=np.stack([G(x[...,c],2.5) for c in range(3)],-1); w=np.clip((b[...,0]/np.maximum(b[...,1],1e-4)-1.25)/.30,0,1)*(1-np.clip((b.max(-1)-.26)/.12,0,1)); w=cv2.morphologyEx(w.astype(np.float32),cv2.MORPH_OPEN,El(7)); return x*(1-(1-k)*G(w,2.)*soft(x.shape,*box,s))[...,None]
def disc(x,span,holes,level=.10,wide=11.):
    """the round light on a face got bites from two unlit eyes: the circle is measured at its rim (columns `span`), drawn on through the bites and filled with skin from (dx,dy) further. holes: (x0,y0,x1,y1,dx,dy)"""
    l=G(x.max(-1),1.5); xs=np.arange(span[0],span[1],4); ys=np.array([span[2]+int(np.argmax(l[span[2]:span[3],c]>level)) for c in xs],float); A=np.stack([2.*xs,2.*ys,np.ones(len(xs))],1); u,v,w=np.linalg.lstsq(A,xs**2.+ys**2.,rcond=None)[0]; R=math.sqrt(w+u*u+v*v)
    yy,xx=np.mgrid[0:x.shape[0],0:x.shape[1]].astype(np.float32); m=np.clip((R-np.hypot(xx-u,yy-v))/wide+.62,0,1); m=(m*m*(3-2*m)).astype(np.float32)[...,None]
    for *h,dx,dy in holes: k=soft(x.shape,*h,4.)[...,None]; q=np.roll(x,(-dy,-dx),(0,1)); x=x*(1-k)+(q*m+np.minimum(x,.004)*(1-m))*k
    return x
def loan(x,box,y,s=2.):
    """the box is taken from the photograph y of another pose of the same shot, in which nothing else has moved there"""
    m=soft(x.shape,*box,s)[...,None]; return x*(1-m)+y*m
def lend(x,poly,y,top,keep,wide=13,s=1.3):
    """what a stray piece of cloth hides inside the polygon is taken from the photograph y of another pose, in which it can be seen; rows above `top`, which are hidden there as well, are mirrored at `top`. The grey cloth around the point `keep` stays in front (threads narrower than `wide` do not belong to it)"""
    m=np.zeros(x.shape[:2],np.uint8); cv2.fillPoly(m,[np.array(poly,np.int32)],1); kx,ky=(int(v) for v in keep); g=np.stack([G(x[...,c],1.) for c in range(3)],-1); l=g.max(-1); b=((l>.35*np.median(l[ky-8:ky+9,kx-8:kx+9]))&(g[...,0]<1.35*g[...,2])).astype(np.uint8)
    b=cv2.morphologyEx(b,cv2.MORPH_OPEN,El(wide)); K=cv2.connectedComponents(b)[1]; m=m*(1-cv2.dilate((K==K[ky,kx]).astype(np.uint8),El(3))) if K[ky,kx] else m; q=y.copy(); r=np.arange(0,int(top)); q[r]=y[np.minimum((top+(top-r)*.8).astype(int),y.shape[0]-1)]; m=G(m.astype(np.float32),s)[...,None]; return x*(1-m)+q*m
def shade(x,box,k,s=2.):
    """something light blue in the box gets k times its light"""
    w=np.clip((x[...,2]/np.maximum(x[...,0],1e-4)-1.2)/.25,0,1)*np.clip((x[...,2]-.015)/.02,0,1); w=G(cv2.dilate(cv2.morphologyEx(w.astype(np.float32),cv2.MORPH_CLOSE,El(5)),El(3)),.8)*soft(x.shape,*box,s); return x*(1-(1-k)*w)[...,None]
def melt(x,box,s=38.,far=130,warm=(1.,.33,.105),cold=(.50,.59,1.)):
    """the hard edge of the cold light on her cheek and jaw becomes a soft one. On skin the light is taken apart into a warm and a cold part; around the edge the cold part is spread over the skin, the warm part and the grain stay as they are, and so do eyes, brows and mouth"""
    X0,Y0,X1,Y1,p=area(x,box,0); y=np.stack([G(p[...,c],2.5) for c in range(3)],-1); R=np.maximum(y[...,0],1e-4); g,b=y[...,1]/R,y[...,2]/R; S=((y[...,0]>.10)&(g>.23)&(g<.58)&(b>.06)&(b<.70)).astype(np.uint8); S=cv2.morphologyEx(S,cv2.MORPH_OPEN,El(9)); n,L,T,_=cv2.connectedComponentsWithStats(S)
    if n<2: return x
    S=(L==1+int(np.argmax(T[1:,4]))).astype(np.uint8)
    q=np.maximum(G(p[...,2],1.2)-warm[2]*G(p[...,0],1.2),0)/(1-warm[2]*cold[0]); w=S.astype(np.float32); f=G(q*w,4.)/np.maximum(G(w,4.),.05); F=cv2.morphologyEx(cv2.copyMakeBorder(S,90,90,90,90,cv2.BORDER_CONSTANT),cv2.MORPH_CLOSE,El(121))[90:-90,90:-90]; D=cv2.distanceTransform(F,cv2.DIST_L2,5)
    e=np.hypot(cv2.Sobel(f,cv2.CV_32F,1,0,scale=.125),cv2.Sobel(f,cv2.CV_32F,0,1,scale=.125)); lo=cv2.erode(np.where(S>0,f,9.).astype(np.float32),El(37)); n,L=cv2.connectedComponents(((f<.05)&(S>0)).astype(np.uint8)); Z=np.isin(L,[i for i in np.unique(L[(D>0)&(D<14)]) if i]).astype(np.uint8); E=(e>.0028)&(lo<.035)&(cv2.dilate(Z,El(31))>0)&(D>9)&(D<far)&(cv2.erode(S,El(9))>0); E=cv2.morphologyEx(E.astype(np.uint8),cv2.MORPH_OPEN,El(3)); n,L,T,_=cv2.connectedComponentsWithStats(E,connectivity=8); E=np.isin(L,[i for i in range(1,n) if T[i,4]>160])
    if not E.any(): return x
    d=cv2.distanceTransform((~E).astype(np.uint8),cv2.DIST_L2,5); m=np.clip(1-d/(2.7*s),0,1); H=((y[...,0]<.45*G(p[...,0],25.))&(D>26)).astype(np.uint8); H=cv2.dilate(cv2.morphologyEx(H,cv2.MORPH_CLOSE,El(51)),El(15)); gm=G(g*w,25.)/np.maximum(G(w,25.),.05); lip=cv2.morphologyEx(((g<.88*gm)&(D>45)&(d>50)).astype(np.uint8),cv2.MORPH_OPEN,El(3)); H=np.maximum(H,cv2.dilate(lip,El(15))).astype(np.float32); m=G((m*m*(3-2*m)).astype(np.float32),6.)*G(w,1.5)*(1-G(H,5.)); f1=G(q*w,s)/np.maximum(G(w,s),.02); x=x.copy(); x[Y0:Y1,X0:X1]=np.maximum(p+((f1-q)*m)[...,None]*np.array(cold,np.float32),p*.25); return x
def unlit(x,box,k=.10,warm=(1.,.675,.405),cold=(.80,.88,1.),s=9.,least=.006):
    """the cold light of the torch goes out on a cloth in the box: the light is taken apart into that of the lamp (its colour on this cloth: warm) and that of the torch (cold), k of the second is left; folds, threads and grain stay, and so does everything that is redder than the cloth"""
    X0,Y0,X1,Y1,p=area(x,box,int(3*s)); q=np.maximum(G(p,1.2)@np.linalg.pinv(np.array([warm,cold]).T)[1].astype(np.float32)-least,0)*soft(p.shape,box[0]-X0,box[1]-Y0,box[2]-X0,box[3]-Y0,s); x=x.copy(); x[Y0:Y1,X0:X1]=np.maximum(p-(1-k)*q[...,None]*np.array(cold,np.float32),p*.2); return x
def spike(x,poly,dx,dy,s=1.6):
    """a dark thorn of hair on the skin goes: skin from (dx,dy) further, in the light of the place, inside the outline"""
    P=np.array(poly,np.int32); return heal(x,(*P.min(0).tolist(),*P.max(0).tolist()),dx,dy,s,9,.6,None,0.,.05,poly)
def wane(x,box,a,b,k,what='skin',s=3.):
    """light goes out on something in the box: 'skin' (from the point a, where all of it stays, to the point b, where k of it is left) or something 'pale' (bluish white; everywhere k of its light)"""
    X0,Y0,X1,Y1,p=area(x,box,20); y=np.stack([G(p[...,c],1.5) for c in range(3)],-1); r=y[...,2]/np.maximum(y[...,0],1e-4); l=y.max(-1); w=(r<.62)&(l>.10) if what=='skin' else (r>.42)&(l>.13); w=G(cv2.dilate(cv2.morphologyEx(cv2.morphologyEx(w.astype(np.uint8),cv2.MORPH_OPEN,El(5)),cv2.MORPH_CLOSE,El(9)),El(7)).astype(np.float32),1.5)
    if a: yy,xx=np.mgrid[Y0:Y1,X0:X1].astype(np.float32); d=np.array(b,float)-a; t=np.clip(((xx-a[0])*d[0]+(yy-a[1])*d[1])/(d@d),0,1); w=w*(t*t*(3-2*t))
    w=w*soft(p.shape,box[0]-X0,box[1]-Y0,box[2]-X0,box[3]-Y0,s); x=x.copy(); x[Y0:Y1,X0:X1]=p*(1-(1-k)*w)[...,None]; return x
def pupil(x,at,y,of,k=.75,edge=3.):
    """the shine of the plastic lay on a black pupil like a cataract: k of it is taken from the photograph y, in which the plastic is clear there. at, of: middle and half axes of the pupil here and there"""
    X0,Y0,X1,Y1,p=area(x,(int(at[0]-at[2]),int(at[1]-at[3]),int(at[0]+at[2]),int(at[1]+at[3])),12); yy,xx=np.mgrid[Y0:Y1,X0:X1].astype(np.float32); u,v=(xx-at[0])/at[2],(yy-at[1])/at[3]; q=cv2.remap(y,(of[0]+u*of[2]).astype(np.float32),(of[1]+v*of[3]).astype(np.float32),cv2.INTER_CUBIC)
    m=np.clip((1-np.hypot(u,v))*min(at[2:4])/edge+.5,0,1); m=(k*m*m*(3-2*m)).astype(np.float32)[...,None]; x=x.copy(); x[Y0:Y1,X0:X1]=p*(1-m)+np.minimum(p,q)*m; return x
def fade(x,y0,y1,k=0.):
    """what hangs in the dark goes over into the dark from row y0 to row y1"""
    t=np.clip((np.arange(x.shape[0],dtype=np.float32)-y0)/(y1-y0),0,1); return x*(1-(1-k)*t*t*(3-2*t))[:,None,None]
def gloom(x,poly,k=.05,s=2.5,hue=1.10,tol=.21):
    """bits of grey cloth that catch light in the dark inside the outline go back into the dark (k times their light); anything of another colour stays"""
    m=np.zeros(x.shape[:2],np.uint8); cv2.fillPoly(m,[np.array(poly,np.int32)],1); m=G(m.astype(np.float32),s); r,b=G(x[...,0],2.5),G(x[...,2],2.5); w=np.clip((tol-np.abs(b/np.maximum(r,1e-4)-hue))/.08,0,1)*np.clip((r-.0008)/.001,0,1); w=G(cv2.dilate(cv2.morphologyEx(w.astype(np.float32),cv2.MORPH_OPEN,El(5)),El(9)),2.); return x*(1-(1-k)*m*w)[...,None]
def patch(x,poly,dx,dy,s=1.2):
    """the inside of the outline is taken from (dx,dy) further in the same picture as it is there"""
    m=np.zeros(x.shape[:2],np.uint8); cv2.fillPoly(m,[np.array(poly,np.int32)],1); m=G(m.astype(np.float32),s)[...,None]; return x*(1-m)+np.roll(x,(-dy,-dx),(0,1))*m
def crumbs(x,poly,ratio=1.10,grow=7,s=6.):
    """orange hairs that came through grey cloth inside the outline: only they go; the cloth around them closes the gaps, with its own grain"""
    m=np.zeros(x.shape[:2],np.uint8); P=np.array(poly,np.int32); cv2.fillPoly(m,[P],1); X0,Y0,X1,Y1,p=area(x,(*P.min(0).tolist(),*P.max(0).tolist()),40); I=m[Y0:Y1,X0:X1]; y=np.stack([G(p[...,c],1.2) for c in range(3)],-1); w=((y[...,0]>ratio*y[...,2])&(y[...,0]>.004)).astype(np.uint8); o=1-cv2.dilate(w,El(grow)); w=cv2.dilate(cv2.morphologyEx(w*I,cv2.MORPH_OPEN,El(2)),El(grow))
    o=o.astype(np.float32); a=b=0.
    for g,k in ((s,1.),(3*s,.02),(8*s,.0005)): a=a+k*G(p*o[...,None],g); b=b+k*G(o,g)
    f=a/np.maximum(b,1e-7)[...,None]*(1+.13*np.random.default_rng(5).normal(size=I.shape+(1,)).astype(np.float32)); w=G(w.astype(np.float32),1.5)[...,None]*G(I.astype(np.float32),1.)[...,None]; x=x.copy(); x[Y0:Y1,X0:X1]=p*(1-w)+f*w; return x
def stain(x,box,dx,dy):
    """a small orange spot on her cheek, at the edge of the scarf: found by its colour inside the box; skin from (dx,dy) further closes it, the red wool stays"""
    X0,Y0,X1,Y1=box; p=np.stack([G(x[Y0:Y1,X0:X1,c],1.5) for c in range(3)],-1); r=np.maximum(p[...,0],1e-4); g,b=p[...,1]/r,p[...,2]/r; s=(r>.3)&(g>.26); w=(r>.4)&(b<.58*np.median(b[s]))&(b>.045)&(g>.15)&(g<.86*np.median(g[s])); n,L,S,_=cv2.connectedComponentsWithStats(cv2.morphologyEx(w.astype(np.uint8),cv2.MORPH_OPEN,El(7)))
    if n<2: return x
    wool=cv2.morphologyEx(cv2.copyMakeBorder((g<.13).astype(np.uint8),20,20,20,20,cv2.BORDER_REPLICATE),cv2.MORPH_CLOSE,El(13))[20:-20,20:-20]; w=cv2.dilate((L==1+int(np.argmax(S[1:,4]))).astype(np.uint8),El(11))*(1-wool); P=max(cv2.findContours(w,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=cv2.contourArea)[:,0]+[X0,Y0]; return heal(x,(*P.min(0).tolist(),*P.max(0).tolist()),dx,dy,1.6,12,.45,None,0.,.05,P.tolist())
def knob(x,cx,cy,r=34):
    """a brown button of a toy that came through her hand (centre, radius of the search): found by its colour, closed with the skin around it; the green paw in front stays"""
    X0,Y0,X1,Y1,p=area(x,(cx-r,cy-r,cx+r,cy+r),30); g=np.stack([G(p[...,c],1.) for c in range(3)],-1); R=np.maximum(g[...,0],1e-4); a,b=g[...,1]/R,g[...,2]/R; yy,xx=np.mgrid[Y0:Y1,X0:X1].astype(np.float32); d=np.hypot(xx-cx,yy-cy)
    w=((R>.02)&(R<.42)&(a>.42)&(a<.76)&(b<.53)&(d<r)).astype(np.uint8); w=cv2.morphologyEx(w,cv2.MORPH_CLOSE,El(9)); n,L,S,_=cv2.connectedComponentsWithStats(cv2.morphologyEx(w,cv2.MORPH_OPEN,El(3)))
    if n<2: return x
    i=max(range(1,n),key=lambda i:S[i,4]*np.exp(-d[L==i].min()/6.)); w=np.zeros_like(w); cv2.drawContours(w,cv2.findContours((L==i).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],-1,1,-1)
    w=cv2.dilate(w,El(9))*(1-cv2.dilate(((a>.95)&(R<.3)).astype(np.uint8),El(3))); o=((w==0)&(R>.28)&(a>.60)&(a<.78)&(b>.50)).astype(np.float32); u=v=0.
    for sg,k in ((4.,1.),(12.,.02),(30.,.0005)): u=u+k*np.stack([G(p[...,c]*o,sg) for c in range(3)],-1); v=v+k*G(o,sg)
    f=u/np.maximum(v,1e-7)[...,None]*(1+.10*G(np.random.default_rng(5).normal(size=w.shape).astype(np.float32),.7))[...,None]; m=G(w.astype(np.float32),1.1)[...,None]; x=x.copy(); x[Y0:Y1,X0:X1]=p*(1-m)+f*m; return x
def skin(x,poly):
    """her hand inside the outline: 1 where there is skin, holes closed"""
    m=np.zeros(x.shape[:2],np.uint8); cv2.fillPoly(m,[np.array(poly,np.int32)],1); g=np.stack([G(x[...,c],1.2) for c in range(3)],-1); r=np.maximum(g[...,0],1e-4); w=((r>.055)&(g[...,1]>.42*r)&(g[...,1]<.86*r)&(g[...,2]>.28*r)&(g[...,2]<.82*r)).astype(np.uint8)*m; w=cv2.morphologyEx(cv2.morphologyEx(w,cv2.MORPH_CLOSE,El(9)),cv2.MORPH_OPEN,El(7)); n,L,S,_=cv2.connectedComponentsWithStats(w); return (L==1+int(np.argmax(S[1:,4]))).astype(np.uint8) if n>1 else w
def graft(x,there,y,dx,dy,turn,also=(),s=1.1):
    """the hand of the photograph y (inside the outline `there`), moved by (dx,dy) and turned, lies over the hand of the picture, through which a paw had come. What it leaves open of the old hand (its hull inside the box around the new one, and the outlines `also`) takes on the dark cloth around it"""
    a=skin(y,there); c=np.array(there,float).mean(0); M=cv2.getRotationMatrix2D((float(c[0]),float(c[1])),turn,1.); M[:,2]+=(dx,dy); w=lambda v,k=cv2.INTER_CUBIC:cv2.warpAffine(v,M,(x.shape[1],x.shape[0]),flags=k); A=(w(a.astype(np.float32),cv2.INTER_LINEAR)>.5).astype(np.uint8)
    X0,Y0,X1,Y1=(lambda b:(b[0]-10,b[1]-22,b[0]+b[2]+26,b[1]+b[3]+14))(cv2.boundingRect(A)); g=np.stack([G(x[...,k],1.2) for k in range(3)],-1); r=np.maximum(g[...,0],1e-4); b=np.zeros_like(A); b[Y0:Y1,X0:X1]=1
    f=((r>.05)&(g[...,1]>.42*r)&(g[...,1]<.86*r)&(g[...,2]>.28*r)&(g[...,2]<.80*r)).astype(np.uint8)*b; f=cv2.morphologyEx(f,cv2.MORPH_OPEN,El(5)); n,L,S,_=cv2.connectedComponentsWithStats(f); H=np.isin(L,[k for k in range(1,n) if S[k,4]>250]).astype(np.uint8); H=cv2.morphologyEx(cv2.copyMakeBorder(H,60,60,60,60,cv2.BORDER_CONSTANT),cv2.MORPH_CLOSE,El(45))[60:-60,60:-60]; cv2.drawContours(H,cv2.findContours(H,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],-1,1,-1)
    for q in also: cv2.fillPoly(H,[np.array(q,np.int32)],1)
    H=cv2.dilate(H,El(9)); free=((H==0)&~((g[...,0]>.012)&(g[...,1]<.35*g[...,0]))).astype(np.float32); u=v=0.
    for k,z in ((4.,1.),(14.,.01),(45.,.0002)): u=u+z*G(x*free[...,None],k); v=v+z*G(free,k)
    d=u/np.maximum(v,1e-7)[...,None]*(1+.16*G(np.random.default_rng(3).normal(size=H.shape).astype(np.float32),.7))[...,None]; h=G(H.astype(np.float32),s*1.4)[...,None]; m=G(cv2.erode(A,El(3)).astype(np.float32),s)[...,None]; x=x*(1-h)+d*h; return np.maximum(x*(1-m)+w(y)*m,0)
def darn(x,cx,cy,a,b,period=6.5,k=.34,turn=4.,seed=2):
    """a mended place looked like a smooth grey disc: it gets its threads back, over and under each other, as in the other pictures (centre, half axes, width of a thread)"""
    yy,xx=np.mgrid[0:x.shape[0],0:x.shape[1]].astype(np.float32); t=math.radians(turn); R=np.random.default_rng(seed); n=lambda q:(lambda v:v/v.std())(G(R.normal(size=x.shape[:2]).astype(np.float32),q)); X0,Y0,X1,Y1=int(cx-a-12),int(cy-b-12),int(cx+a+12),int(cy+b+12); z=np.s_[Y0:Y1,X0:X1]
    u=((xx-cx)*math.cos(t)+(yy-cy)*math.sin(t)+.9*n(9.))[z]; v=(-(xx-cx)*math.sin(t)+(yy-cy)*math.cos(t)+.9*n(9.))[z]; p=np.pi/period; h,w=np.cos(p*v)**2,np.cos(p*u)**2; o=(np.cos(p*u*.5+.8)*np.cos(p*v*.5+.8)>0); c=np.where(o,h*(.55+.45*w),w*(.55+.45*h)); c=G(c.astype(np.float32),.9); c=(c-c.mean())*(1+.25*n(3.)[z])
    m=np.clip((1-((np.abs(u/a))**3.2+(np.abs(v/b))**3.2)**(1/3.2))*min(a,b)/3.5+.5,0,1); x=x.copy(); x[z]=x[z]*(1+k*c*m*2.)[...,None]; return x
def slide(x,poly,shift,back=0.):
    """a long ear leapt outwards in one picture: it is cut out along poly and lies again up to dx pixels further in (shift: (y,dx) from top to bottom); behind its old place there is only the dark"""
    m=np.zeros(x.shape[:2],np.uint8); cv2.fillPoly(m,[np.array(poly,np.int32)],1); m=G(m.astype(np.float32),.8); Y,D=zip(*shift); d=np.interp(np.arange(x.shape[0]),Y,D).astype(np.float32); d=G(d[:,None],14.)[:,0]; yy,xx=np.mgrid[0:x.shape[0],0:x.shape[1]].astype(np.float32); u=xx-d[:,None]; w=lambda v,k:cv2.remap(v.astype(np.float32),u,yy,k,borderMode=cv2.BORDER_CONSTANT)
    e=w(m,cv2.INTER_LINEAR)[...,None]; b=x*(1-m[...,None])+back*m[...,None]; return np.maximum(b*(1-e)+w(x,cv2.INTER_CUBIC)*e,0)
def cap(x,box,v):
    """a mirror point of the lamp, a hundred times brighter than all around it, shines no brighter than v: its halo goes"""
    X0,Y0,X1,Y1=box; p=x[Y0:Y1,X0:X1]; m=p.max(-1,keepdims=True); x=x.copy(); x[Y0:Y1,X0:X1]=np.where(m>v,p*v/np.maximum(m,1e-6),p); return x
def dust(x,box,k=4.,least=.012,deep=.02):
    """single bright pixels in what is nearly black take on the light of their neighbours"""
    X0,Y0,X1,Y1=box; p=x[Y0:Y1,X0:X1].astype(np.float32); m=np.stack([cv2.medianBlur(p[...,c],5) for c in range(3)],-1); l,n=p.max(-1),m.max(-1); w=(l>k*n+least)&(n<deep); x=x.copy(); x[Y0:Y1,X0:X1]=np.where(w[...,None],m,p); return x
def weave(x,poly,lo=1.7,hi=5.,k=.35,most=.16,s=10.):
    """rings like a fingerprint: the weave of the cloth and the raster of the picture beat against each other. Inside the outline the faint detail between two blurs (lo, hi pixels) keeps k of its strength; seams, hairs and outlines are stronger than `most` and stay"""
    P=np.array(poly,np.int32); X0,Y0,X1,Y1,p=area(x,(*P.min(0).tolist(),*P.max(0).tolist()),40); I=np.zeros(x.shape[:2],np.uint8); cv2.fillPoly(I,[P],1); I=G(I[Y0:Y1,X0:X1].astype(np.float32),s); l=np.log(p.astype(np.float32)+2e-3); a,b=(np.stack([G(l[...,c],q) for c in range(3)],-1) for q in (lo,hi)); d=a-b; w=np.clip((most-G(np.abs(d).max(-1),1.2))/(most*.4),0,1)*I*(1-k); x=x.copy(); x[Y0:Y1,X0:X1]=np.maximum(np.exp(l-d*w[...,None])-2e-3,0); return x
def raster(x,box=None,lo=.010,hi=.030):
    """every second row (or column) is a little darker than its neighbours, and when the picture is made smaller the weave turns into rings: where that is so, neighbouring rows (columns) are mixed 1:2:1; everywhere else nothing changes. lo, hi: strength of the stripes (in the logarithm of the light) at which the mixing begins and is complete"""
    X0,Y0,X1,Y1=box or (0,0,x.shape[1],x.shape[0]); x=x.astype(np.float32).copy(); p=x[Y0:Y1,X0:X1]
    for ax in (0,1):
        l=np.log(p.max(-1)+3e-3); s=np.where(np.arange(l.shape[ax])%2==0,1.,-1.).astype(np.float32); s=s[:,None] if ax==0 else s[None]; a=G(np.abs(G((l-G(l,2.))*s,3.)),4.); w=np.clip((a-lo)/(hi-lo),0,1)[...,None]; k=np.float32([1,2,1])/4; p=p*(1-w)+cv2.filter2D(p,-1,k[:,None] if ax==0 else k[None],borderType=cv2.BORDER_REFLECT)*w
    x[Y0:Y1,X0:X1]=p; return x
def dusk(x,poly,k,s):
    """the inside of the outline gets k times its light, soft edge"""
    m=np.zeros(x.shape[:2],np.uint8); cv2.fillPoly(m,[np.array(poly,np.int32)],1); return x*(1+(k-1)*G(m.astype(np.float32),s))[...,None]
def crease(x,poly,s=5.,grain=.10):
    """a jagged line between two pieces of the same cloth becomes a soft fold"""
    P=np.array(poly,np.int32); X0,Y0,X1,Y1,p=area(x,(*P.min(0).tolist(),*P.max(0).tolist()),40); I=np.zeros(x.shape[:2],np.uint8); cv2.fillPoly(I,[P],1); m=G(I[Y0:Y1,X0:X1].astype(np.float32),s*.5)[...,None]; g=np.stack([G(p[...,c],s) for c in range(3)],-1); q=G(p,1.)-0; f=g*(1+grain*G(np.random.default_rng(7).normal(size=p.shape[:2]).astype(np.float32),.8))[...,None]; x=x.copy(); x[Y0:Y1,X0:X1]=p*(1-m)+f*m; return x
def eyes(x,box,least=8,dark=.05):
    """her two eyes inside the box: dark, entirely surrounded by skin, the two highest ones (the open mouth lies lower). For each: left border, width, and the upper and lower border at a third of the width"""
    X0,Y0,X1,Y1,p=area(x,box,0); y=np.stack([G(p[...,c],.8) for c in range(3)],-1); l=y.max(-1); D=(l<dark).astype(np.uint8); O=cv2.morphologyEx(D,cv2.MORPH_OPEN,El(least-1)); n,L,S,_=cv2.connectedComponentsWithStats(O); skin=((y[...,0]>.09)&(y[...,0]>1.12*y[...,2])&(y[...,1]>.33*y[...,0])); out=[]
    for i in range(1,n):
        X,Y,w,h,A=S[i]
        if not(12<=w<=90 and least<=h<=80 and A>.4*w*least): continue
        q=(L==i).astype(np.uint8); ring=(cv2.dilate(q,El(25))>0)&(cv2.dilate(q,El(15))==0)
        if skin[ring].mean()<.80: continue
        q=cv2.dilate(q,El(5))&D; xs=np.where(q.any(0))[0]; a,b=int(xs.min()),int(xs.max()); t=a+(b-a)*.36; c=np.where(q[:,int(round(t))])[0]; out.append((Y,X0+a,b-a,X0+t,Y0+int(c.min()),Y0+int(c.max())))
    return sorted(out)[:2]
def lively(x,box,r=1.7,v=1.3,deep=.55,least=8,far=26.,tint=(1.,.97,.92)):
    """under half-closed lids the lamp was mirrored nowhere and her eyes were dead: a small point of light in each, at the same place of the eye in every picture. Eyes that have one already stay as they are"""
    for _,a,w,X,t,b in eyes(x,box,least):
        q=x[t:b+1,int(a):int(a+w)+1].min(-1)
        if q.size and q[1:-1,3:-3].max(initial=0)>.35: continue
        k=min(1.,(b-t)/14.); x=spark(x,X,t+(b-t)*deep,r*(.72+.28*k),v*(.55+.45*k),tint)
    return x
# ---- the bear's glass eyes in a close-up: the outline of the dark glass is measured in the sharp pictures, in units of the radius of the bead, so that it moves with him and stays calm from picture to picture
N,L=221,1.35
def pull(x,b): g=np.linspace(-L,L,N,dtype=np.float32); u,v=np.meshgrid(g,g); return cv2.remap(x,u*b['r']+b['x'],v*b['r']+b['y'],cv2.INTER_AREA if b['r']>N/2/L else cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def dark(x,b,level=.030):
    """(outline 0/1, colour of the bare glass) of one eye, brought to the same size and place"""
    q=pull(x,b); s=(N-1)/2/L; g=np.linspace(-L,L,N); R=np.hypot(*np.meshgrid(g,g)); l=np.log(q+3e-3); z=cv2.morphologyEx(l,cv2.MORPH_OPEN,El(s*.30)); y=G(z.max(-1),s*.05); D=((y<np.log(level))&(R<1.02)).astype(np.uint8)
    D=cv2.morphologyEx(cv2.morphologyEx(D,cv2.MORPH_OPEN,El(s*.35)),cv2.MORPH_CLOSE,El(s*.45)); n,K,S,_=cv2.connectedComponentsWithStats(D); return None if n<2 else ((K==1+int(np.argmax(S[1:,4]))).astype(np.float32),np.clip(np.exp(G(z,s*.09))-3e-3,1e-4,None))
def mean(P):
    """several (outline, colour) -> one calm outline and one colour"""
    s=(N-1)/2/L; m=np.mean([p[0] for p in P],0); c=np.sum([p[1]*p[0][...,None] for p in P],0)/np.maximum(np.sum([p[0] for p in P],0),1e-3)[...,None]; k=m>.5; base=np.median(c[k],0); c=np.where(k[...,None],np.minimum(c,base*2.2),base); return G((G(m,s*.10)>.5).astype(np.float32),s*.02),G(c.astype(np.float32),s*.12)
def glass(x,b,M,seed,light=6.,size=.105,wipe=.10,deep=1.9):
    """the eye b without the hairs that grew through the glass, one clean point of light where the torch is mirrored in it"""
    r,cx,cy,coc=b['r'],b['x'],b['y'],b['blur']; h,w=x.shape[:2]; q=int(r*1.3+coc+4); X0,Y0,X1,Y1=max(0,int(cx)-q),max(0,int(cy)-q),min(w,int(cx)+q),min(h,int(cy)+q)
    if X1-X0<4 or Y1-Y0<4: return x
    yy,xx=np.mgrid[Y0-60:Y1+60,X0-60:X1+60].astype(np.float32); s=(N-1)/2/L; u,v=((xx-cx)/r*s+(N-1)/2),((yy-cy)/r*s+(N-1)/2); m=cv2.remap(M[0],u,v,cv2.INTER_LINEAR,borderValue=0); c=cv2.remap(M[1],u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    m=G(m,max(.9,coc*.30)); t=np.array(b['spot'][:2],float); I=cv2.distanceTransform((M[0]>.5).astype(np.uint8),cv2.DIST_L2,5)/s*r; need=min(r*size*deep,I.max()*.9)
    for _ in range(100):
        a,o=(int(np.clip(round(p),0,N-1)) for p in ((t[1]-cy)/r*s+(N-1)/2,(t[0]-cx)/r*s+(N-1)/2))
        if I[a,o]>=need: break
        d=np.array([cx,cy])-t; t=t+d/(np.linalg.norm(d)+1e-6)*r*.01
    rg=r*size; rr=math.hypot(rg,coc*.5); e=np.clip((rr-np.hypot(xx-t[0],yy-t[1]))/max(1.4,coc*.45)+.5,0,1); e=e*e*(3-2*e); a=(rg/rr)**2; c=c*(1+.22*np.random.default_rng(seed).normal(size=m.shape+(1,)).astype(np.float32)); k=(slice(60,60+Y1-Y0),slice(60,60+X1-X0)); z=x[Y0:Y1,X0:X1]
    w=((z.min(-1)>wipe)&(np.hypot(xx-cx,yy-cy)[k]<r*1.04)).astype(np.uint8)
    if w.any(): w=cv2.dilate(w,El(max(5,coc*.35))); o=(w==0).astype(np.float32); sg=max(3.,r*.10); f=G(z*o[...,None],sg)/np.maximum(G(o,sg),1e-3)[...,None]; w=G(w.astype(np.float32),max(.8,coc*.08))[...,None]; x=x.copy(); x[Y0:Y1,X0:X1]=z*(1-w)+np.minimum(z,f)*w
    m,c,e=m[k][...,None],c[k],e[k][...,None]; x=x.copy(); p=x[Y0:Y1,X0:X1]; x[Y0:Y1,X0:X1]=p*(1-m)+np.minimum(np.maximum(p,0),c)*m+e*light*a*np.array([1.,.96,.90],np.float32); return x
def bare(x,b,M,seed):
    """like glass(), but only the brown hairs in front of the glass go; whatever is mirrored in it stays as it was photographed"""
    r,cx,cy,coc=b['r'],b['x'],b['y'],b['blur']; h,w=x.shape[:2]; q=int(r*1.3+coc+4); X0,Y0,X1,Y1=max(0,int(cx)-q),max(0,int(cy)-q),min(w,int(cx)+q),min(h,int(cy)+q)
    if X1-X0<4 or Y1-Y0<4: return x
    yy,xx=np.mgrid[Y0:Y1,X0:X1].astype(np.float32); s=(N-1)/2/L; u,v=((xx-cx)/r*s+(N-1)/2),((yy-cy)/r*s+(N-1)/2); m=G(cv2.remap(M[0],u,v,cv2.INTER_LINEAR,borderValue=0),.8); c=cv2.remap(M[1],u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)*(1+.22*np.random.default_rng(seed).normal(size=m.shape+(1,)).astype(np.float32))
    p=x[Y0:Y1,X0:X1]; g=np.stack([G(p[...,k],.7) for k in range(3)],-1); a=G(cv2.dilate(np.clip((g[...,0]/np.maximum(g[...,2],1e-4)-1.15)/.30,0,1).astype(np.float32),El(3)),.6)*m; x=x.copy(); x[Y0:Y1,X0:X1]=p*(1-a[...,None])+np.minimum(np.maximum(p,0),c)*a[...,None]; return x
def calm(x,poly,t=.06,top=.16,s=10.,edge=12.):
    """a patch of light that is brighter than the face it stands beside: what lies above t inside the outline is pressed together below `top`; folds, threads and grain stay (the measure is the light spread over s pixels)"""
    m=np.zeros(x.shape[:2],np.float32); cv2.fillPoly(m,[np.array(poly,np.int32)],1.); m=G(m,edge); y=G(x.mean(-1),s); z=np.where(y>t,t+(top-t)*(1-np.exp(-(y-t)/(top-t))),y); return x*(1+(z/np.maximum(y,1e-5)-1)*m)[...,None]
def rim(x,edges,A=(1.42,1.08,.72),h=14.,s=1.4,ends=9.):
    """a band of stray light lies on a cloth, sharp above and fading out below: along every edge (list of points from left to right) the light that was added (A times the light of the cloth, fading over h pixels) is taken away again; pattern and folds stay. ends: the correction fades in and out over that many pixels at the ends of an edge"""
    m=np.zeros(x.shape[:2],np.float32); Y=np.arange(x.shape[0],dtype=np.float32)[:,None]
    for e in edges:
        X=np.array([p[0] for p in e],np.float32); c=np.arange(int(X[0]),int(X[-1])+1); r=np.interp(c,X,[p[1] for p in e]).astype(np.float32)[None]; d=Y-r; w=np.minimum(np.clip((c-X[0])/ends,0,1) if X[0]>1 else 1.,np.clip((X[-1]-c)/ends,0,1))[None]; m[:,c]=np.maximum(m[:,c],np.where(d>=0,np.exp(-np.maximum(d,0)/h),np.clip(1+d/2.5,0,1))*w)
    m=G(m.astype(np.float32),s)[...,None]; return x/(1+np.array(A,np.float32)*m)
def dye(x,poly,k,v=.12,s=1.):
    """the pale ribbon inside the outline takes on another colour: k times its red, green and blue; what is darker than v (the cloth beside it) stays"""
    m=np.zeros(x.shape[:2],np.uint8); cv2.fillPoly(m,[np.array(poly,np.int32)],1); l=G(x.mean(-1),.8); w=(G(m.astype(np.float32),s)*np.clip((l/v-.8)/.4,0,1))[...,None]; return x*(1-w)+x*np.float32(k)*w
def hole(x,box,v=.02,least=400,s=.9):
    """an open mouth is dark all the way to its edge: whatever cuts into the largest dark place of the box goes (the dark place becomes convex); a shut mouth has none and stays as it is"""
    X0,Y0,X1,Y1=box; p=x[Y0:Y1,X0:X1]; n,l,S,_=cv2.connectedComponentsWithStats((G(p.max(-1),1.)<v).astype(np.uint8)); 
    if n<2: return x
    i=1+int(np.argmax(S[1:,4]))
    if S[i,4]<least: return x
    c=max(cv2.findContours((l==i).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=len); m=np.zeros(p.shape[:2],np.uint8); cv2.fillPoly(m,[cv2.convexHull(c)],1); d=np.median(p[l==i],0); w=G(cv2.erode(m,El(3)).astype(np.float32),s)[...,None]; x=x.copy(); x[Y0:Y1,X0:X1]=p*(1-w)+np.minimum(p,d*1.3)*w; return x
