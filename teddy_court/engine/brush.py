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
def night(x,box,k,s=8.,lo=.009,hi=.024):
    """what is nearly black becomes black (times k); everything brighter in the box stays"""
    m=soft(x.shape,*box,s); q=np.minimum(G(x.max(-1),6.),4*G(x.max(-1),1.5)); w=1-np.clip((q-lo)/(hi-lo),0,1); return x*(1-(1-k)*m*w)[...,None]
def heal(x,box,dx,dy,s=3.,ring=9,far=.50,only=None,v=0.,least=.004):
    """cloth from (dx,dy) further is laid over the box and takes on the light of the place where it now lies: the difference along the rim is carried on into the middle. Parts of the rim that are another material (difference above `far`, or darker than `least`) do not count. only='dark' (darker than v), 'blue', 'cream': not the whole box, just what looks like that"""
    P=ring+int(4*s)+4; X0,Y0,X1,Y1,p=area(x,box,P); q=np.roll(x,(-dy,-dx),(0,1))[Y0:Y1,X0:X1]; I=np.zeros(p.shape[:2],np.uint8); I[max(0,box[1]-Y0):box[3]-Y0,max(0,box[0]-X0):box[2]-X0]=1
    if only:
        g=np.stack([G(p[...,c],1. if only!='blue' else 2.5) for c in range(3)],-1); w=g.max(-1)<v if only=='dark' else g[...,2]>v*g[...,0] if only=='blue' else (g[...,0]>1.12*g[...,2])&(g.mean(-1)>v); I=cv2.dilate(cv2.morphologyEx((w&((g.max(-1)>least)|(only=='dark'))).astype(np.uint8)*I,cv2.MORPH_OPEN,El(3)),El(9))
        if only=='blue': I=I*(g.max(-1)>least).astype(np.uint8)
        if not I.any(): return x
    l=lambda v:np.log(np.stack([G(v[...,c],3. if not only else 1.) for c in range(3)],-1)+2e-3); D=l(p)-l(q); o=((cv2.dilate(I,np.ones((2*ring+1,)*2,np.uint8))>0)&(I==0)&(np.abs(D).max(-1)<far)&(p.max(-1)>least)).astype(np.float32); a=b=0.
    for sg,w in ((5.,1.),(15.,.05),(60.,.001)): a=a+w*np.stack([G(D[...,c]*o,sg) for c in range(3)],-1); b=b+w*G(o,sg)
    f=(q+2e-3)*np.exp(a/np.maximum(b,1e-7)[...,None])-2e-3; m=G(I.astype(np.float32),s if not only else 1.2)[...,None]; x=x.copy(); x[Y0:Y1,X0:X1]=p*(1-m)+np.maximum(f,0)*m; return x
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
