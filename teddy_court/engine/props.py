"""props.py - the gallery and the prop box: duck, robot, octopus, whale; hammer, sock, evidence bag, torch, clothes-peg, backpack, books, blocks.
Everything looks toward -Y, stands on z=0 and is measured in metres."""
from props_kit import *

MUSTARD='#d9a11e'; SKY='#7fc4ea'      # reserved colours: father's socks, the backpack
# ================= the sock =================
def sock_mat(side='in',uv=False,stitch=.0045):
    """mustard knitting. side: 'in' = the inside (ripples), as on the inside-out sock; 'out' = the smooth side with V stitches (for the sock on the foot).
    uv False: the pattern is projected in object space and fits any solid(); True: for meshes with coordinates in tiles of 16 stitches x 20 rows. stitch: width of one stitch in metres"""
    return knitted(MUSTARD,face=side=='out',uv=uv,stitch=stitch)
_ROWS=np.array([[.045,.150,-.045,.150],[.044,.100,-.044,.100],[.043,.058,-.044,.050],[.0465,.046,-.0525,.014],[.052,.0395,-.0465,-.020],[.059,.036,-.022,-.0385],[.075,.033,.020,-.041],[.095,.031,.062,-.0405],[.115,.028,.100,-.0395],[.131,.022,.127,-.0345],[.1435,.011,.1435,-.022],[.1495,-.0035,.1495,-.0075]])
def _pattern(n=64,m=112):
    """cutting pattern of the sock, lying flat: rows from the cuff to the toe, each from the front edge (i=0) to the back edge (i=n/2) and round again"""
    from scipy.interpolate import PchipInterpolator as I
    A,B=_ROWS[:,:2],_ROWS[:,2:]; mid=(A+B)/2; s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(mid,axis=0),axis=1)+.35*np.linalg.norm(np.diff(B,axis=0),axis=1))])
    t=np.linspace(0,s[-1],m); a,b=I(s,A)(t),I(s,B)(t); f=np.arange(n)*2/n; f=np.where(f>1,2-f,f); X=a[None]*(1-f)[:,None,None]+b[None]*f[:,None,None]; return np.stack([X[...,0],np.zeros((n,m)),X[...,1]],-1)
def _at(P,i,j):
    """points of a closed grid P (n,m,3) at fractional places (i,j)"""
    from scipy.ndimage import map_coordinates as mc
    n=len(P); Q=np.concatenate([P[-3:],P,P[:3]]); c=np.stack([np.mod(np.asarray(i,float),n)+3,np.asarray(j,float)]); return np.stack([mc(Q[...,k],c,order=1,mode='nearest') for k in range(3)],1)
SEAM=mix(MUSTARD,'#6a3f08',.30)
def _dyed(vv,f):
    """1 where the sock is knitted from the darker yarn: heel and toe. vv: rows 0..1 from cuff to toe, f: 0 front edge .. 1 back edge"""
    return np.maximum(np.clip((f[:,None]-.42-np.abs((vv[None]-.545)/.125)*.58)*14,0,1)*(np.abs(vv[None]-.545)<.125),np.clip((vv[None]-.895+.02*np.cos(np.pi*f)[:,None])*60,0,1))
def _ribs(a,v,ribs=32,rib_rows=.13):
    """ribbing of the cuff: -1..1 around the angles a, fading out at the row rib_rows"""
    r=np.sin(a*ribs)[:,None]; return np.sign(r)*np.abs(r)**.6*np.clip((rib_rows-v)/.02,0,1)
def _yarns(O,Nn,parent,seed=0,loose=True,floor=None):
    """what one sees only on the inside of a sock, on the grid O (n,m,3) with normals Nn: the raised seam across the toes, the lines of the heel, loose ends of yarn"""
    n,M=len(O),O.shape[1]-1; at=lambda i,j,h=0.:_at(O,i,j)+_at(Nn,i,j)*h; yarn=mat('wool',SEAM,scale=30.,bump=.4,tone=.4); out=[]
    t=np.linspace(-.40,.40,40); i,j=t*n,(.893+.02*np.cos(2*np.pi*t))*M; out+=[thread('toe_seam',at(i,j,.0006),.0013,yarn,parent),stitches('toe_over',at(i,j,.0012),_at(Nn,i,j),.0007,mix(MUSTARD,'#ffffff',.10),parent,gap=.0033,across=.0062,lift=1.2,seed=seed)]
    for g in (-1,1): w=np.linspace(0,1,14); i=np.concatenate([g*(.5-.29*w),g*(.21+.29*w)])*n; j=np.concatenate([.545-.125*(1-w),.545+.125*w])*M; out.append(stitches('heel',at(i,j,.0004),_at(Nn,i,j),.0008,SEAM,parent,size=.0042,gap=.0008,lift=.9,seed=seed+g))
    if loose: q=np.random.default_rng(seed+5); I=np.array([-.40,.40,.21,-.21,.43,-.36,.30]); J=np.array([.875,.875,.545,.545,.43,.665,.893]); out.append(ends('ends',at(I*n,J*M,.0005),_at(Nn,I*n,J*M)*.8+q.normal(size=(7,3))*.5,.026,.00062,yarn,parent,seed=seed,floor=floor))
    return out
def _knit_tube(name,Z,parent,hem=9,thick=.0011,rib=.0010,seed=0,fuzz=5200,floor=None):
    """the finished sock from the rough cloth grid Z (n around, m along), inside out: finer grid, ribbed cuff with a real edge, heel, toe seam, loose threads, fuzz"""
    P=refine(Z,2,2); n,m=P.shape[:2]; Nn=grid_normals(P); flip=((P-P.mean(0,keepdims=True))*Nn).sum()<0; Nn=-Nn if flip else Nn
    a=np.arange(n)*2*np.pi/n; v=np.arange(m)/(m-1); r=_ribs(a,v); O=P+Nn*(thick+rib*r+.0006*np.exp(-((v-.13)/.012)**2))[...,None]
    inn=(P-Nn*(thick*1.1-.4*rib*np.sin(a*32)[:,None]*np.clip((.13-v)/.02,0,1))[...,None])[:,hem:0:-1]; rim=(O[:,:1]+inn[:,-1:])/2+(P[:,:1]-P[:,3:4])*.10; end=O[:,-1:].mean(0,keepdims=True)+0*O[:,:1]; G=np.concatenate([inn,rim,O,end],1); k=inn.shape[1]+1
    s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(G,axis=1),axis=-1).mean(0))]); U=np.stack(np.broadcast_arrays(np.arange(n+1)[:,None]*3./n,s[None]/.0585),-1); i0=np.arange(n+1)%n
    o=sheet(name,G,knitted(MUSTARD,face=False,uv=True,color2=mix(MUSTARD,'#7a4a08',.33)),parent,uv=U,closed=True,flip=flip,attrs=dict(paint=_dyed(np.concatenate([np.full(k,0.),v,[1.]]),np.minimum(i0,n-i0)*2./n))); _yarns(O,Nn,o,seed,floor=floor); fluff(o,fuzz,.0036,.00013,MUSTARD,seed+1,spread=.8,curl=1.1,pts=4,vary=.5); return o
def _sock_flat():
    R=_pattern(); n,m=R.shape[:2]; phi=np.arange(n)*2*np.pi/n; w=np.linalg.norm(R[0]-R[n//2],axis=-1); y=np.sin(phi)[:,None]*w[None]*.20; v=np.linspace(0,1,m); X,Zz=R[...,0],R[...,2]
    # thrown on the floor: the leg pushed together a little, the foot turned
    Zz=np.where(Zz>.05,.05+(Zz-.05)*.80,Zz)+0.; X=X+.010*np.sin(np.clip((Zz-.05)/.08,0,1)*np.pi*1.5); a=np.clip((v-.72)/.28,0,1)**1.5*.9; P=np.stack([X,Zz,y+.035],-1)
    c=P[:,int(.70*m)].mean(0); d=P-c; ca,sa=np.cos(a)[None],np.sin(a)[None]; P=np.stack([P[...,0],c[1]+d[...,1]*ca-d[...,2]*sa,c[2]+d[...,1]*sa+d[...,2]*ca],-1); return dict(P=press(P,warp_weft(R),planes=[((0,0,1),0,.7)],time_=.8,damp=1.5))
def _hat_head(o=.004,e=.006):
    """head and ears of bear() with the fur pressed flat"""
    ear=lambda s:sdf.ellipsoid((.032+e,.0165+e,.034+e),(0,0,.018)).rotated((0,s*32,0)).at((s*.064,.004,.118)); return sdf.blend(sdf.blend(sdf.ellipsoid((.090+o,.080+o,.078+o),(0,0,.062)),sdf.ellipsoid((.060+o,.040+o,.034+o),(0,-.040,.040)),k=.03),ear(-1),ear(1),k=.004)
def _hat_ring(n,front=.0735,wide=.047,twist=9.):
    """where the cuff grips the bear's head: low on the forehead, higher between the ears, a little crooked"""
    f=np.arange(n)*2*np.pi/n; ca,sa=np.cos(f),np.sin(f); x=wide*np.sign(ca)*np.abs(ca)**.9; y=-.001-np.where(sa>0,front,.068)*sa; a=math.radians(twist); x,y=x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a); return np.stack([x,y,.062+.082*np.sqrt(np.clip(1-(x/.094)**2-(y/.084)**2,.02,1))],1)
_HAT=dict(curve=[(0,-.004,.138),(-.006,-.010,.165),(.012,-.014,.196),(.062,-.018,.206),(.110,-.022,.160),(.130,-.022,.09),(.136,-.022,.0)],cut=.45,soft=2e-6,fat=.8,arc=.047,taut=.94,bend=1e-6,g=(1.5,.6,-9.81),T=1.2)
def _sock_hat(curve,cut,soft,fat,arc,taut,bend,g,T):
    R=_pattern(); n,m=R.shape[:2]; f=np.arange(n)*2*np.pi/n; ca,sa=np.cos(f),np.sin(f); ring=_hat_ring(n); L0=np.linalg.norm(ring-np.roll(ring,-1,0),axis=1).sum(); s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(R.mean(0),axis=0),axis=1))])
    W=np.linalg.norm(R[0]-R[n//2],axis=-1)*2; k=1+(L0*taut/W-1)*np.clip(1-s/arc,0,1); c=(R[0]+R[n//2])/2; R=c[None]+(R-c[None])*k[None,:,None]; rad=np.linalg.norm(R[0]-R[n//2],axis=-1)/np.pi      # the cuff is stretched
    C=bez(curve,160); L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]); a=np.clip((s-arc)/(s[-1]-arc),0,1)*min(L[-1],s[-1]-arc); C=np.stack([np.interp(a,L,C[:,k]) for k in range(3)],1); D=np.gradient(C,axis=0); D[a<=0]=[0,0,1.]; D/=np.linalg.norm(D,axis=1)[:,None]+1e-12
    u=np.stack([D[:,2],0*D[:,0],-D[:,0]],1); u/=np.linalg.norm(u,axis=1)[:,None]; w=np.cross(D,u); w/=np.linalg.norm(w,axis=1)[:,None]; w=-w if w[-1,1]>0 else w; P=C[None]+u[None]*(ca[:,None]*rad[None])[...,None]+w[None]*(sa[:,None]*rad[None])[...,None]*.85
    t=np.clip(s/(arc*1.05),0,1); t=(t*t*(3-2*t))[None,:,None]; Q=np.repeat(ring[:,None]*1.,m,1); P=Q*(1-t)+P*t; v=np.linspace(0,1,m); sf=np.where((s<arc)|(v>cut),-1.,soft*np.exp(np.clip((v-cut+.12)/.12,0,1)*3))
    return dict(P=press(P,warp_weft(R,bend=bend),fixed=np.arange(n*m).reshape(n,m)[:,:2],body=_hat_head(),cell=.003,time_=T,damp=2.,g=g,thick=.0036,wire=(C,rad*fat,sf)))
def _sock_bag():
    """the sock standing in a narrow bag, slumped a little: the leg up, the toe against the side"""
    R=_pattern(); n,m=R.shape[:2]; f=np.arange(n)*2*np.pi/n; w=np.linalg.norm(R[0]-R[n//2],axis=-1); y=np.sin(f)[:,None]*np.minimum(w*.22,.0096)[None]; X=np.clip(-.086+(R[...,0]+.0525)*.88,-.0885,.0885); Z_=R[...,2]+.057; y=y+.002*np.sin(X*70+Z_*50)
    return dict(P=press(np.stack([X,y,Z_],-1),warp_weft(R,bend=1e-6),planes=[((0,0,1),.012,.6),((1,0,0),-.091,.4),((-1,0,0),-.091,.4),((0,1,0),-.012,3.),((0,-1,0),-.012,3.)],time_=.3,damp=3.,g=(0,0,-3.)))
def _palm(g=.0015):
    """the father's flat hand with the forearm as a mitten, g thicker than it is: fingers to +X, thumb up (+Z), the tip of the middle finger at x=0, the wrist at x=-.141"""
    A=lambda f,t:(f-.141,0.,t); c=lambda a,b,r0,r1:sdf.round_cone(a,b,r0+g,r1+g); kt=(.0245,.0082,-.0082,-.0235); kf=(.068,.071,.068,.061); T=[(.016,.014),(.044,.034),(.064,.041),(.082,.0425)]
    fingers=[c(A(k-.01,t),A(k+l,t*1.02),.0102,.0095) for t,k,l in zip(kt,kf,(.052,.059,.054,.043))]; hand=[c(A(.012,t*.45),A(k-.004,t*.97),.0145,.0128) for t,k in zip(kt,kf)]+[c(A(-.02,0),A(.016,0),.0268,.0215),c(A(-.36,0),A(-.02,0),.0390,.0270)]
    return sdf.blend(sdf.blend(*fingers,k=.012),sdf.blend(*hand,k=.012),sdf.blend(*[c(A(*a),A(*b),r0,r1) for a,b,r0,r1 in zip(T,T[1:],(.0150,.0122,.0110),(.0122,.0110,.0105))],k=.006),k=.012)
def _outline_x(body,x,m):
    """bottom, top and half depth of a body at the places x, m further out"""
    from scipy.ndimage import gaussian_filter1d as gf
    g=np.linspace(-.08,.08,161); Y,Z_=np.meshgrid(g,g,indexing='ij'); out=[]
    for a in x: d=body(np.stack([np.full(Y.size,a),Y.ravel(),Z_.ravel()],1)).reshape(Y.shape)<0; out.append((Z_[d].min(),Z_[d].max(),Y[d].max()) if d.any() else (0,0,0))
    o=gf(np.array(out),2.,axis=0); return o[:,0]-m,o[:,1]+m,o[:,2]+m
def _sock_turn(front=.272,back=.352,wide=1.22,mu=.6,w=8,h=.010,end=.955):
    """The whole action as real cloth: the inside-out sock hangs from its open cuff (k=-1), a hand slides into it down to the toe (0), the cuff is folded over (.08) and pulled over the hand by two grips, above and below, while the fingertips hold the toe (.93); then the hand goes and the toe jumps out (1).
    front, back: lengths of the sock over instep and heel, wide: stretched like after a day on a foot, w: half width of a grip in threads, h: seconds per step of the hands, end: how far they pull"""
    R=_pattern(); n,m=R.shape[:2]; A,B=R[0],R[n//2]; fa,fb=(np.linalg.norm(np.diff(X,axis=0),axis=1) for X in (A,B)); me,di=(fa+fb)/2,(fb-fa)/2; me*=(front+back)/2/me.sum(); di*=(back-front)/2/di.sum(); a=np.arange(n)*2*np.pi/n; ca,sa=np.cos(a),np.sin(a); up=(np.arange(n)+1)%n; I=np.arange(n*m).reshape(n,m); ease=lambda q:q*q*(3-2*q)
    lv=(me-di)[None]+2*di[None]*(((1-ca)/2)**1.5)[:,None]; lu=np.broadcast_to(2*np.linalg.norm(A-B,axis=1)*wide/n,(n,m)); dg=np.sqrt(((lu[:,1:]+lu[:,:-1])/2)**2+((lv+lv[up])/2)**2); T=weave(lu,lv,dg,dg,shear=6e-6,bend=2e-6,round_=4e-6)
    # it is put on: rings round the hand, the heel as a bag below
    hand=_palm(); x=np.append(0,np.cumsum(me-di)); L=x[-1]; x=x-L+.0045; z0,z1,y=_outline_x(hand,np.minimum(x,-.004),.0065); cap=np.sqrt(np.clip(1-((x+.030)/.0345).clip(0,1)**2,0,1)); mid,hi,y=(z0+z1)/2,(z1-z0)/2*cap+.0004,y*cap+.0004
    P=np.stack([np.broadcast_to(x,(n,m)),(np.sign(sa)*np.abs(sa)**.85)[:,None]*y[None],mid[None]+(np.sign(ca)*np.abs(ca)**.85)[:,None]*hi[None]],-1); heel=np.exp(-((np.arange(m)-(np.arange(m-1)*di**2).sum()/(di**2).sum())/7.)**2); b=0.
    while np.linalg.norm(np.diff(P[n//2]-np.outer(heel*b,[0,0,1.]),axis=0),axis=1).sum()<lv[n//2].sum() and b<.08: b+=.001
    P[...,2]-=(np.clip(-ca,0,1)**1.6)[:,None]*heel[None]*b
    S=Press(P,T,body=hand,body_mu=mu,rub=.18,damp=3.,g=(0,0,-6.)); G=lambda:S.p.reshape(n,m,3); toe,ring=I[:,-7:].ravel(),I[:,0]; S.w[toe]=S.w[ring]=0; S.run(.25); out=[(0.,0.,G().copy())]; rest=S.p.copy(); keep=lambda k,x:out.append((k,x,G().copy()))
    # the hand goes in; calculated backwards: it is drawn out and the empty sock sinks down
    o=S.o.copy(); opt=S.opt; S.opt=(.08,*opt[1:]); S.w[toe]=1; S.g[2]=-9.
    for i in range(110):
        q=(i+1)/110; S.o=o-[.31*q,0,0]; S.run(h)
        if i%7==5: keep(-.86*q,-.31*q)
    for i in range(8): S.run(.045 if i<7 else .3); keep(-.86-.14*(i+1)/8,-.31-.05*(i+1)/8)
    S.o=o; S.opt=opt; S.w[toe]=0; S.g[2]=-6.; S.p[:]=rest
    # the cuff is folded over
    last=0.; k1,k2=.08,.93; p0=S.p[ring].copy(); r=unit((p0-[x[0],0,mid[0]])*[0,1,1])
    for i in range(40):
        q=(i+1)/40; e=min(1,q*1.6); S.p[ring]=p0+r*.0130*ease(e)+np.array([1.,0,0])*(.036*ease(q)-.004*np.sin(np.pi*e)); S.run(h)
        if i%6==5 or i==39: keep(k1*q,0.)
    # and pulled over the hand; the lower grip gives way to the bag of the heel
    from scipy.ndimage import maximum_filter1d as mx
    X=np.linspace(x[0],0.,60); z0,z1,_=_outline_x(hand,X,.0125); X=np.append(X,[.02,.09,.5]); top=mx(np.append(z1,[max(z1[-1],.046),.046,.046]),5); low=-mx(-np.append(z0,[min(z0[-1],-.046),-.046,-.046]),5); u=2*w+1; S.w[ring]=1; grip=np.concatenate([I[np.arange(-w,w+1)%n,0],I[(n//2+np.arange(-w,w+1))%n,0]]); S.w[grip]=0; p0=S.p[grip].copy(); g0=p0[:,0].mean(); d=p0-[g0,0,0]; t0,b0=p0[:u,2].mean(),p0[u:,2].mean(); zb=b0; last=k1
    for i in range(300):
        q=(i+1)/300; g=g0+(L*end-g0)*(.35*ease(q)+.65*q); e=min(1,(i+1)/12); Q=G(); un=Q[:,int(np.argmin(Q[n//2,:,0]))+3:].reshape(-1,3); un=un[np.abs(un[:,0]-g)<.026]; l=np.interp(g,X,low); l=min(l,un[:,2].min()-.011) if len(un) else l; zb=max(zb-.0022,min(zb+.0016,l*e+b0*(1-e)))
        S.p[grip]=np.stack([g+d[:,0],d[:,1]*(1-.4*q),np.concatenate([d[:u,2]-t0+np.interp(g,X,top)*e+t0*(1-e),d[u:,2]-b0+zb])],1); S.run(h); k=k1+(k2-k1)*q
        if k>=last+.0118: keep(k,0.); last=k
    # the hand lets go, the toe jumps out and stays round
    S.touch(None); E=S.p[toe].reshape(n,-1,3).copy(); rx=E[:,0,0].mean(); p0=S.p[grip].copy()
    for i in range(44):
        q=(i+1)/44; e=ease(min(1,q*2.2)); S.p[toe]=(E-[1.,0,0]*(2*(E[...,:1]-rx)*e+.008*e)).reshape(-1,3); S.p[grip]=p0-[.012*ease(q),0,0]; S.g[2]=-6.-4*q; S.run(h)
        if i%3==2 or i==43: keep(k2+(1-k2)*q,-.10*ease(min(1,q*1.4)))
    out.sort(key=lambda a:a[0]); return dict(P=np.round(np.array([a[2] for a in out])*6e4).astype(np.int16),k=np.array([a[0] for a in out]),hand=np.array([a[1] for a in out]))
def _turning(S,fuzz):
    """the sock of _sock_turn() as a thing that can act: right side and wrong side are two skins 3 mm apart that share the edge of the cuff"""
    d=baked('sock_turn',_sock_turn,1,_ROWS.tolist()); ks,hx=d['k'],d['hand']; Q=d['P']; n,m=Q.shape[1]*2,Q.shape[2]*2-1; a=np.arange(n)*2*np.pi/n; v=np.arange(m)/(m-1); r=_ribs(a,v)*.0010+.0006*np.exp(-((v-.13)/.012)**2); S.k=0.
    def grid(k):
        i=int(np.clip(np.searchsorted(ks,k)-1,0,len(ks)-2)); t=float(np.clip((k-ks[i])/(ks[i+1]-ks[i]),0,1)); S.Z=(Q[i]*(1-t)+Q[i+1]*t)/6e4; S.x=float(hx[i]*(1-t)+hx[i+1]*t); P=refine(S.Z,2,2); N_=grid_normals(P); R,W=P+N_*(.0010+r)[...,None],P-N_*(.0012-r*.6)[...,None]
        rim=(R[:,:1]+W[:,:1])/2+(P[:,:1]-P[:,3:4])*.10; close=lambda A:np.concatenate([rim,A,A[:,-1:].mean(0,keepdims=True)+0*A[:,:1]],1); return R,W,N_,close(R),close(W)
    R,W,N_,CR,CW=grid(0.); s=np.concatenate([[0,.0012],.0012+np.cumsum(np.linalg.norm(np.diff(P_:=(R+W)/2,axis=1),axis=-1).mean(0)),[0]]); s[-1]=s[-2]+.001; U=np.stack(np.broadcast_arrays(np.arange(n+1)[:,None]*3./n,s[None]/.0585),-1); i0=np.arange(n+1)%n; dye=dict(paint=_dyed(np.concatenate([[0.],v,[1.]]),np.minimum(i0,n-i0)*2./n)); dark=lambda c:mix(c,'#7a4a08',.33); fresh,dull=mix(MUSTARD,'#ffbe26',.28),mix(MUSTARD,'#7d6a45',.24)      # the right side has kept its colour, the inside is a little greyer
    A=S.add('right',sheet('right',CR,knitted(fresh,face=True,uv=True,color2=dark(fresh)),S.root,uv=U,closed=True,attrs=dye)); B=S.add('wrong',sheet('wrong',CW,knitted(dull,face=False,uv=True,color2=dark(dull)),S.root,uv=U,closed=True,flip=True,attrs=dye))
    _yarns(W,-N_,B); [fluff(o,int(5200*fuzz),.0036,.00013,c,i,spread=.8,curl=1.1,pts=4,vary=.5) for i,(o,c) in enumerate(((A,fresh),(B,dull)))]; skins=(Skin(R,N_,A.children),Skin(W,-N_,B.children))
    def turn(k):
        """-1 hangs empty from its open cuff .. 0 the hand is in it down to the toe .. .93 the right side has come out .. 1 the toe has jumped out"""
        S.k=k; R,W,N_,CR,CW=grid(k); wrap=lambda C:np.concatenate([C,C[:1]]); set_points(A,wrap(CR)); set_points(B,wrap(CW)); skins[0].move(R,N_); skins[1].move(W,-N_,dict(ends=.06+.94*np.clip((W[...,0]-W[:,:1,0])/.012-.5,0,1)) if k>0 else None); return S      # loose ends curl up when the other half of the sock lies over them
    def at(what='top'):
        """a place on the sock in the world: 'top','bottom','front','back' of the cuff (top and bottom are where it is pulled), 'cuff' its middle, 'toe' the tip, 'heel', 'fold' the middle of the fold, 'foldtop','foldbottom'"""
        Z=S.Z; n,m=Z.shape[:2]; j=Z[...,0].argmin(1) if 0<S.k<.97 else np.zeros(n,int); q=dict(top=(0,0),bottom=(n//2,0),back=(n//4,0),front=(3*n//4,0),heel=(n//2,round(.545*(m-1))),foldtop=(0,j[0]),foldbottom=(n//2,j[n//2]))
        bpy.context.view_layer.update(); return S.root.matrix_world@Vector(Z[q[what]] if what in q else Z[:,-1].mean(0) if what=='toe' else Z[:,0].mean(0) if what=='cuff' else Z[np.arange(n),j].mean(0))
    def hand():
        """where the hand that is in the sock has its wrist (matrix in the world, for a hand of the parents: fingers along the sock, thumb up)"""
        bpy.context.view_layer.update(); return S.root.matrix_world@Matrix(((0,0,-1,S.x-.141),(1,0,0,0),(0,-1,0,0),(0,0,0,1)))
    S.turn,S.at,S.hand=turn,at,hand; return S
def sock(kind='flat',parent=None,loc=(0,0,0),rot=(0,0,0),scale=1.,fuzz=1.):
    """father's mustard sock, knitted and turned inside out.
    kind 'flat': lying on its side on the floor (z=0), cuff toward +Y, toe toward +X, about 0.20 x 0.18;
    'hat': pulled halfway onto the top of the head of bear(), between the ears; the toe flops to the bear's left hand side (+X). Use parent=B.j['head'], then S.tuck(B) presses the fur under it (S.tuck(B,False) lets it rise again);
    'bag': standing upright as in the evidence bag, sole at z=0.014;
    'turn': the sock that is turned right side out by hands. It lies along X, 0.27 long; the fingertips of the father's hand end at the origin (toe), his arm comes from -X, thumb up (+Z). .turn(k): -1 it hangs empty from its open cuff, 0 his hand is in it, 0..08 the cuff is folded over, ...93 it is pulled over his hand toward +X, .93..1 his hand goes and the toe jumps out; then the sock reaches from the toe (0) to the cuff (+0.25). .at(place): 'top','bottom' (where her hands pull), 'cuff','toe','heel','fold' in the world; .hand(): matrix of his wrist in the world"""
    S=Prop('sock',parent,loc,rot,scale)
    if kind=='turn': return _turning(S,fuzz)
    make=dict(flat=(_sock_flat,()),hat=(lambda:_sock_hat(**_HAT),(repr(_HAT),)),bag=(_sock_bag,()))[kind]; Z=baked('sock_'+kind,make[0],3,_ROWS.tolist(),*make[1])['P']; S.add('sock',_knit_tube('sock',Z,S.root,fuzz=int(5200*fuzz),floor=.0008 if kind=='flat' else None)); S.Z=Z
    def tuck(B,on=True):
        """presses the bear's fur flat where the sock covers it, so that no hair comes through"""
        h=next(c for c in B.p['head'].children if c.type=='CURVES')
        if not hasattr(S,'fur'): S.fur=points_of(h).copy()
        P=S.fur.reshape(-1,4,3).copy(); c=P[:,0]; r=_hat_ring(64); r=r*[1.03,1.03,1]; k=shapely.contains_xy(shapely.Polygon(r[:,:2]),c[:,0],c[:,1])&(c[:,2]>.085)
        if on: P[k]=c[k][:,None]+(P[k]-c[k][:,None])*.12
        set_points(h,P); return S
    S.tuck=tuck; return S

# ================= clothes-peg, thread, evidence bag =================
def peg(parent=None,loc=(0,0,0),rot=(0,0,0),scale=1.,color='#b08a5e',open_=0.,seed=0):
    """a wooden clothes-peg, 0.072 long. The origin is the round notch of the jaws (put it on the middle of a bar with a diameter of up to 0.008), the jaws point down (-Z) and end at z=-0.016, the legs point up. It opens along Y. .open(0..1) presses the legs together"""
    G=Prop('peg',parent,loc,rot,scale); q=rng('peg',seed); tilt=[]
    for s in (-1,1):
        j=G.joint('half'+'AB'[s>0],loc=(0,s*.0062,.018)); prof=[(-.034,.0000),(-.034,.0022),(-.030,.0052),(-.012,.0070),(.004,.0074),(.012,.0070),(.036,.0082),(.038,.0070),(.038,.0050),(.012,.0012),(.004,.0004),(-.016,.0004),(-.0165,-.0000),(-.0185,.0026),(-.021,.0002)]
        from mapbox_earcut import triangulate_float64 as ear
        P=np.array([(y*s-s*.0062,z) for z,y in prof]); n=len(P); T=ear(P,np.array([n])).reshape(-1,3); V=[];F=[]
        for x in (-.0050,-.0044,.0044,.0050): k=.0006 if abs(x)>.0048 else 0; c=P.mean(0); V+=[(x,*(p-(p-c)/np.linalg.norm(p-c)*k)) for p in P]
        F=[tuple(t) for t in T]+[tuple(t[::-1]+3*n) for t in T]
        for a in range(3): F+=[(a*n+i,(a+1)*n+i,(a+1)*n+(i+1)%n,a*n+(i+1)%n) for i in range(n)]
        o=mesh('wood',V,F,mat('wood',mix(color,'#5c4630',q.uniform(0,.25)),scale=3.+q.uniform(0,1)),j,smooth=False); G.add('half'+'AB'[s>0],o)
    w=.0009; st=tin('#77746e'); a=np.linspace(0,2*np.pi*3.5,64); C=np.stack([np.linspace(-.0042,.0042,64),.0032*np.cos(a),.0002+.0032*np.sin(a)],1); G.add('spring',tube('spring',C,w*.6,st,G.root,seg=6,loc=(0,0,.0185)))
    for s in (-1,1): tube('arm',bez([(s*.0044,0,.0215),(s*.0058,s*.004,.0225),(s*.0060,s*.0085,.013),(s*.0056,s*.0086,.0080),(0,s*.0084,.0078),(-s*.0050,s*.0084,.0080)],24),w*.6,st,G.root,seg=6)
    def open_f(k):
        """0 = shut, 1 = wide open"""
        G.pose(halfA=(9*k,0,0),halfB=(-9*k,0,0)); return G
    G.open=open_f; return open_f(open_)
def _film_sheets(P,w=.100,h=.280,zip_=.030,n=61,m=85,steps=600):
    """two sheets of film that lie over the thing P in the bag like a tight skin. -> x, z of the grid and the bulge of front and back sheet (n,m)"""
    x=np.linspace(-w,w,n); z=np.linspace(0,-h,m); H=np.zeros((2,n,m)); i=np.clip(np.round((P[:,0]+w)/(2*w)*(n-1)).astype(int),0,n-1); j=np.clip(np.round(-P[:,2]/h*(m-1)).astype(int),0,m-1); out=[]; jz=int(zip_/h*(m-1)); in_=(np.abs(x)[:,None]<w*.985)*(z[None]>-h*.985)
    for k,s in enumerate((-1,1)): np.maximum.at(H[k],(i,j),s*P[:,1]+.0022)
    for a in H:
        a=np.maximum(a,cv2.dilate(a,np.ones((5,5)))*.97)*in_; u=a.copy()
        for _ in range(steps): v=u.copy(); v[1:-1,1:-1]=(u[2:,1:-1]+u[:-2,1:-1]+u[1:-1,2:]+u[1:-1,:-2])/4; v[[0,-1]]=0; v[:,-1]=0; v[:,:jz]=.0006; u=np.maximum(v,a)
        out.append(cv2.resize(u,(2*m-1,2*n-1),interpolation=cv2.INTER_CUBIC))
    return np.linspace(-w,w,2*n-1),np.linspace(0,-h,2*m-1),out
# folds that the film has kept: x0,z0,x1,z1,height. Those that lie across catch the lamp from above
_CREASES=[(-.098,-.098,.030,-.103,.0036),(.030,-.103,.098,-.094,.0030),(-.070,-.050,-.020,-.066,.0032),(-.090,-.070,-.050,-.082,.0026),(.012,-.052,.040,-.075,.0028),(.040,-.128,.092,-.140,.0032),(.022,-.150,.070,-.165,.0028),(.050,-.172,.096,-.186,.0026),(.000,-.040,.004,-.150,.0018),(-.060,-.036,-.030,-.043,.0026),(.020,-.118,.050,-.112,.0024),(.060,-.200,.094,-.212,.0024)]
def bag(parent=None,loc=(0,0,0),rot=(0,0,0),scale=1.,drop=.30,with_peg=True,figure=1,bend=1.16):
    """exhibit 1: a clear zip bag 0.20 x 0.28 with the inside-out sock, a paper tag with the hand-drawn figure 1, on a white thread that hangs from a clothes-peg.
    The origin is the bar in the notch of the peg; the bag's upper edge is drop + 0.016 below it. The bag shows its front to -Y. figure: only 1 is drawn. bend: how strongly whatever is behind the bag is distorted by the film (1 = not at all, 1.16 = normal, 1.3 = like water)
    joints: swing (+x: the bag swings to the back, +Y; +y: to its right, -X), spin (z: turns thread and bag), hang (x,y: the bag nods at the end of its thread, use it with a delay), tag (x,y,z: the paper tag)"""
    G=Prop('bag',parent,loc,rot,scale)
    if with_peg: G.peg=peg(G.root,rot=(0,0,62)); G.p['peg']=G.peg.root
    sw=G.joint('swing',loc=(0,0,-.012)); sp=G.joint('spin','swing'); hg=G.joint('hang','spin',(0,0,-drop-.004)); white=mat('wool','#efe9dc',scale=30.,bump=.3,tone=.25)
    t=np.linspace(0,1,30); G.add('thread',thread('thread',np.stack([.0006*np.sin(t*7),.0004*np.sin(t*9+1),.004-t*(drop+.0075)],1),.0011,white,sp,ply=3))
    # the sock and the film that lies over it
    S=sock('bag',hg,(0,0,-.280-.004)); G.sock=S; P=np.stack([S.Z[...,0],S.Z[...,1],S.Z[...,2]-.284],-1); P=refine(P,3,3).reshape(-1,3); x,z,HH=_film_sheets(P); X,Zz=np.meshgrid(x,z,indexing='ij'); cr=picture('p_crumple')
    def hang(X,Zz):
        """how the bag hangs: the shoulders droop from the eyelet, the sides are drawn in above the sock, the upper corners curl"""
        a=np.abs(X)/.1; return X*(1-.050*np.exp(-((Zz+.085)/.055)**2)),.012*a**2*np.exp(Zz/.05)+.004*np.sin(X*28+1)*np.exp(Zz/.10)+.0035*np.sin(Zz*30+X*9),Zz-.017*a**1.5*np.exp(Zz/.10)-.004
    edge=(1-(np.abs(X)/.1)**6)*np.clip(-Zz/.02,0,1)*np.clip((Zz+.28)/.012,0,1); r=np.hypot(X,Zz+.0105); th=np.arctan2(X,-(Zz+.0105)); hx,hy,hz=hang(X,Zz)
    for s,H,nm,ou in ((-1,HH[0],'front',.0),(1,HH[1],'back',.37)):
        free=np.where(H>.004,.6,1.); d=.0026*np.sin(th*11+ou*9+np.sin(th*5+ou)*1.2)*np.clip(r/.05,0,1)*np.exp(-(r/.125)**4)+.0014*np.sin(X*130+4*np.sin(Zz*22+ou*7)+ou*5)*np.exp(-((Zz+.13)/.06)**2)+(sample(cr,X*2.6+ou,Zz*2.6+ou*2)-.5)*.0100
        for x0,z0,x1,z1,A in _CREASES: L=math.hypot(x1-x0,z1-z0); a=((X-x0)*(x1-x0)+(Zz-z0)*(z1-z0))/L; b=((X-x0)*(z1-z0)-(Zz-z0)*(x1-x0))/L; wob=.0016*np.sin(a*210+ou*20+x0*90); d=d+1.7*A*np.clip(1-np.abs(b+wob)/.0060,0,1)**.85*np.clip(a/.008,0,1)*np.clip((L-a)/.008,0,1)*(.75+.35*np.sin(a*330+z0*400+ou*9))
        o=sheet(nm,np.stack([hx,s*np.maximum(H+d*edge*free,.0003)+hy,hz],-1),film(bend=bend),hg,uv=np.stack([X+.1+ou,Zz],-1),flip=s>0); G.add(nm,o)
    zipm=rubber('#dfe6df',rough=.35,sss=.3); e=lambda a,b,r:tube('weld',np.stack(hang(np.linspace(a[0],b[0],40),np.linspace(a[1],b[1],40)),1),r,zipm,hg,seg=8)
    for zz in (-.0235,-.0275): G.add('zip',e((-.099,zz),(.099,zz),.0009))
    for a,b in (((-.1,0),(-.1,-.28)),((.1,0),(.1,-.28)),((-.1,-.28),(.1,-.28)),((-.1,0),(.1,0))): e(a,b,.00045)
    # eyelet with the knot, tag
    turned('eyelet',round_profile([(.0030,-.0008),(.0052,-.0008),(.0052,.0008),(.0030,.0008),(.0030,-.0008)],.0005),tin('#a9a79f'),hg,seg=24,loc=(0,-.0005,-.0105),rot=(90,0,0)); K=[(0,.002,-.0055+.002),(.0016,-.0026,-.004),(.0004,-.0030,-.010),(0,.0026,-.0125),(-.0008,.0030,-.006),(-.002,-.0022,-.003),(.0012,-.0026,-.0012),(.0006,.0016,.0004),(-.0008,.0002,-.0024)]; thread('knot',bez(K,60),.0010,white,hg,ply=3); ends('tail',[(-.0008,-.001,-.002)],[(-1,-.6,.3)],.022,.0009,white,hg,seed=3,ply=3)
    tg=G.joint('tag','hang',(.066,-.006,-.030),(0,0,0)); G.add('tag',_tag(tg)); return G
def _tag(j):
    """a luggage tag of cream paper with a child's figure 1; hangs from the origin on a loop of thread"""
    w,h=.0245,.0760
    n,m=17,33; u=np.linspace(-1,1,n); v=np.linspace(0,1,m); U,V_=np.meshgrid(u,v,indexing='ij'); half=np.interp(v*h,[0,.012,h],[w-.010,w,w])[None]; X=U*half; Z_=-V_*h-.022; bendy=.0035*np.sin(V_*2.6+.4)+.0022*U*V_+.0016*(U*U)*V_; paper=mat('card','#e9dfc6',scale=26.,bump=.05,tone=.10); t=.0005
    rig=joint(j,(0,0,0),(0,0,4),'tagpaper'); G=sheet('paper',np.stack([X,bendy-t,Z_],-1),paper,rig); sheet('paperb',np.stack([X,bendy+t,Z_],-1),paper,rig,flip=True); E=[(X[i,0],Z_[i,0],bendy[i,0]) for i in range(n)]+[(X[-1,k],Z_[-1,k],bendy[-1,k]) for k in range(1,m)]+[(X[i,-1],Z_[i,-1],bendy[i,-1]) for i in range(n-2,-1,-1)]+[(X[0,k],Z_[0,k],bendy[0,k]) for k in range(m-2,0,-1)]; E=np.array(E); N_=len(E)
    mesh('rim',[(a,c-t,b) for a,b,c in E]+[(a,c+t,b) for a,b,c in E],[(i,(i+1)%N_,(i+1)%N_+N_,i+N_) for i in range(N_)],paper,rig); by=lambda x,z:float(np.interp(-(z+.022)/h,v,bendy[n//2]))-t
    turned('ring',round_profile([(.0022,0),(.0050,0),(.0048,.0006),(.0024,.0006)],.0003),mat('card','#b7a37c',scale=20.,bump=.1),rig,seg=20,loc=(0,by(0,-.030)-.0001,-.030),rot=(90,0,0)); turned('hole',[(0,.0008),(.0022,.0008)],plastic('#171412',.9),rig,seg=16,loc=(0,by(0,-.030)-.0001,-.030),rot=(90,0,0))
    white=mat('wool','#efe9dc',scale=30.,bump=.3,tone=.25); y0=by(0,-.030); thread('loop',bez([(.0,.006,.004),(-.004,.003,-.010),(-.0025,y0-.0016,-.024),(0,y0-.0022,-.0305),(.0025,y0-.0016,-.024),(.004,.002,-.010),(.0,.006,.004)],40),.0008,white,j)
    # a child's figure 1: pressed hard, drawn twice, not quite straight
    ink=mat('wool','#1d1a1c',scale=40.,bump=.5,tone=.6); strokes=[[(-.0095,-.0555),(-.0045,-.0500),(.0010,-.0430),(.0014,-.0600),(.0006,-.0745),(.0010,-.0880)],[(-.0088,-.0548),(-.0030,-.0482),(.0017,-.0425),(.0006,-.0585),(.0014,-.0735),(.0003,-.0872)],[(-.0075,-.0884),(.0004,-.0872),(.0092,-.0890)],[(-.0068,-.0874),(.0010,-.0882),(.0086,-.0878)]]; q=rng('ink')
    for s in strokes: c=bez([(x,by(x,z)-.0003,z) for x,z in s],40,tension=.35); r=.00155*(1+.18*np.sin(np.arange(len(c))*.9)+q.normal(0,.10,len(c))); tube('crayon',c,r,ink,rig,seg=8,flat=.35,up=(0,1,0))
    return rig

# ================= the gallery =================
GREEN='#4e6549'; CREAM='#e0d6bf'; WOOD='#a47a50'
def duck(parent=None,loc=(0,0,0),rot=(0,0,0),scale=1.,string=True):
    """a wooden pull-along duck, 0.22 high, 0.27 long, old paint in off-white and dull green.
    joints: neck (at the body), head (at the top of the neck), beak (x>0 opens it), tip (the whole duck, use .tip), wheelFL FR BL BR.
    look(turn,up,tilt); .tip(angle): the stiff duck tips over on its wheels, >0 to its left (+X), it rolls on its corners and never sinks into the floor; .faint(t,side): the whole faint for t=0..1 (sways, falls, knocks, lies still); .dead(side): lies on its side at once; .roll(d): drives d metres forward on slightly crooked wheels"""
    G=Toy('duck',parent,loc,rot,scale); tp=G.joint('tip'); q=rng('duck'); white=painted(CREAM,chip=.09,wear=.50,wood=WOOD,scale=6.); green=painted(GREEN,chip=.12,wear=.62,wood=WOOD,under='#cbbfa2',scale=6.5); bare=mat('wood',WOOD,scale=2.6); dark=mat('wool','#3a2a20',scale=18.)
    shape=sdf.blend(sdf.ellipsoid((.043,.080,.041),(0,.006,.075)),sdf.ellipsoid((.036,.042,.040),(0,-.046,.080)),sdf.ellipsoid((.021,.046,.0135)).rotated((38,0,0)).at((0,.084,.111)),k=.026); shape=sdf.intersect(shape,sdf.rounded_box((.1,.2,.1),0,(0,0,.138)),k=.005)
    b=G.add('body',solid('body',shape,white,.0026,tp)); ripple(b,.00045,.012,3); worn(b,1.1,extra=lambda P:.35*np.exp(-((P[:,2]-.045)/.010)**2)*(np.abs(P[:,0])>.03)+.5*np.clip((P[:,1]-.105)/.012,0,1))
    drop_=sdf.blend(sdf.ellipsoid((.2,.030,.0225),(0,-.004,.083)),sdf.ellipsoid((.2,.030,.0135)).rotated((9,0,0)).at((0,.030,.090)),k=.02); wing=sdf.subtract(sdf.intersect(shape.offset(.0042),drop_,k=.0016),sdf.rounded_box((.022,.2,.2),0),k=0)
    for z,y,a in ((.0885,.040,10),(.0785,.034,4)): wing=sdf.subtract(wing,sdf.rounded_box((.2,.024,.0008),0).rotated((a,0,0)).at((0,y,z)),k=.0012)
    w=G.add('wing',solid('wing',wing,green,.0019,tp)); worn(w,1.2,extra=lambda P:.25*np.clip((P[:,1]-.03)/.02,0,1))
    # neck and head
    nk=G.joint('neck','tip',(0,-.050,.117)); turned('washer',round_profile([(0,-.004),(.0215,-.004),(.0215,.0014),(0,.0014)],.001),dark,nk,seg=36)
    ns=sdf.blend(sdf.spline_tube([(0,0,.004),(0,-.003,.024),(0,-.009,.046)],[.0205,.0165,.0165]),sdf.ellipsoid((.0215,.0215,.006),(0,0,.005)),k=.008); o=G.add('neck',solid('neck',sdf.intersect(ns,sdf.rounded_box((.1,.1,.1),0,(0,0,.1014)),k=.002),green,.0021,nk)); worn(o); ring=turned('collar',round_profile([(.0150,-.0035),(.0180,-.0035),(.0188,.0),(.0180,.0035),(.0150,.0035)],.0015),white,nk,seg=40,loc=(0,-.0035,.0265),rot=(12,0,0)); worn(ring)
    hd=G.joint('head','neck',(0,-.009,.050)); hs=sdf.blend(sdf.ellipsoid((.0265,.034,.0275),(0,-.010,.017)),sdf.ellipsoid((.017,.018,.013),(0,-.034,.011)),k=.014); o=G.add('head',solid('head',hs,green,.0021,hd)); ripple(o,.0003,.01,5); worn(o,1.2,extra=lambda P:.45*np.exp(-((P[:,2]-.0445)/.004)**2))
    horn=painted('#8c6f55',chip=.16,wear=.6,wood='#b08c62',scale=8.,rot=(0,0,90)); up=sdf.blend(sdf.ellipsoid((.0175,.021,.0070)).rotated((-9,0,0)).at((0,-.060,.0088)),sdf.ellipsoid((.0130,.016,.0105),(0,-.046,.0108)),k=.008); worn(G.add('bill',solid('bill',sdf.subtract(up,sdf.rounded_box((.05,.05,.02),0,(0,-.06,-.0165)),k=.001),horn,.0014,hd)),1.2)
    bk=G.joint('beak','head',(0,-.040,.0022)); worn(G.add('jaw',solid('jaw',sdf.intersect(sdf.ellipsoid((.0148,.0275,.0075),(0,-.0115,.0015)),sdf.rounded_box((.05,.05,.02),0,(0,-.02,-.0212)),k=.001),horn,.0014,bk)),1.2)
    for s in (-1,1):
        p,n=on(hs,(s*.024,-.022,.0275),.0004); turned('eyering',round_profile([(0,0),(.0088,0),(.0084,.0012),(0,.0016)],.0006),white,hd,seg=26,loc=p,rot=lay(n)); e=G.joint('eye'+'RL'[s>0],'head',tuple(p+n*.0016),lay(n,'Y','-Y')); bead('eye',.0056,e,(0,0,0))
        p,n=on(up,(s*.0055,-.052,.0190),-.0004); ball('nostril',(.0012,.0026,.0010),dark,hd,p,seg=12)
    # wheels that do not run quite true
    R=.0265; G.w=[]; tyre=round_profile([(.0110,-.0052),(.0215,-.0062),(.0262,-.0045),(.0262,.0045),(.0215,.0062),(.0110,.0052)],.003,5); hub=round_profile([(0,-.0066),(.0085,-.0066),(.0112,-.0050),(.0112,.0050),(.0085,.0066),(0,.0066)],.0015)
    for y,f in ((-.050,'F'),(.050,'B')):
        tube('axle',[(-.050,y,R),(.050,y,R)],.0036,bare,tp,seg=14); worn(solid('block',sdf.rounded_box((.0235,.0095,.0105),.002,(0,y,R+.0045)),white,.0026,tp),1.2)
        for s in (-1,1):
            ph=q.uniform(0,360); ax=G.joint('wheel'+f+'RL'[s>0],'tip',(s*.0525,y,R)); hold=joint(ax,(0,0,0),(ph,0,0),'hold'); o=turned('wheel',tyre,green,hold,seg=52,axis='x'); worn(o,1.5,extra=lambda P:.55*np.clip((np.hypot(P[:,1],P[:,2])-.0245)/.0015,0,1)); worn(turned('hub',hub,white,hold,seg=36,axis='x'),1.3); turned('pin',round_profile([(0,-.0084),(.0040,-.0084),(.0040,.0084),(0,.0084)],.0012),bare,hold,seg=18,axis='x'); G.w.append((ax,ph))
    # the string lies on the floor
    if string:
        mt=tin('#6f6a62'); tube('eye',[(.0032*math.cos(a),-.0885-.0032+.0032*math.sin(a),.052) for a in np.linspace(0,2*np.pi,14,endpoint=False)],.0007,mt,tp,seg=6,closed=True); P=bez([(0,-.0935,.0515),(.003,-.104,.030),(.008,-.120,.0040),(.026,-.146,.0016),(.066,-.160,.0014),(.098,-.138,.0014),(.092,-.108,.0014),(.070,-.112,.0028),(.078,-.136,.0014),(.104,-.156,.0014),(.128,-.150,.0014)],120); o=G.add('string',thread('string',P,.00125,mat('wool','#cfc6b0',scale=30.,bump=.3,tone=.35),G.root,ply=3)); worn(ball('bobble',(.0082,.0082,.0076),green,G.root,(.134,-.147,.0076),seg=26),extra=lambda P:.3+0*P[:,0])
        V=points_of(o); from scipy.spatial import cKDTree; wt=np.clip(1-cKDTree(P).query(V)[1]/len(P)*2.6,0,1); wt=(wt*wt*(3-2*wt))[:,None]
    pts=G.points(); pts=pts if not string else pts[(pts[:,1]>-.16)&~((pts[:,2]<.02)&(pts[:,1]<-.10))]; roll2=rolling(pts[:,[0,2]])
    def tip(angle):
        """angle in degrees, 0 = on its wheels, about 90 = on its side; >0 to its left hand side"""
        dx,dz=roll2(angle); G.pose(tip=(0,angle,0)); G.shift(tip=(dx,0,dz))
        if string: a=Vector((0,-.0935,.0515)); set_points(o,V+wt*(np.array(Matrix.Rotation(math.radians(angle),3,'Y')@a-a)+[dx,0,dz]))
        return G
    # where it lies still: the centre of its weight has passed over the corner it rolls on
    A=np.arange(60,125,.5); G.lying=float(A[int(np.argmin([.078*math.cos(math.radians(a))+roll2(a)[1] for a in A]))])
    def faint(t,side=1):
        """t 0..1: 0-.16 a gasp: beak open, head up; .16-.42 stiff as a board it leans to the wrong side and stands there for a moment; .42-.74 it falls like a plank, two short knocks until .92; the wheels in the air go on turning; 1 = lies still"""
        t=max(0.,min(1.,t)); L=G.lying; f=lambda a,b:(lambda u:u*u*(3-2*u))(max(0.,min(1.,(t-a)/(b-a)))); g=f(0,.10)*1.25-.25*f(.10,.16); jump=lambda a,b,h:h*4*(t-a)*(b-t)/(b-a)**2 if a<t<b else 0.
        G.look(0,13*g,0); G.pose(beak=(15*g-7*f(.74,.80),0,0)); u=max(0.,min(1.,(t-.42)/.32)); w=max(0.,(t-.60)/.40)
        for ax,_ in G.w: ax.rotation_euler.x=(1-(1-w)**2)*5.5*(ax.matrix_basis.translation.x*side<0)
        return tip(side*(-7*f(.16,.36)*(1-f(.40,.52))+L*u**2.3-jump(.74,.86,9)-jump(.86,.93,2.5)))
    def roll(d):
        """drives d metres forward (-Y); the wheels turn and the body waddles a little because the axles are not quite in the middle"""
        a=d/R; h=[.0011*math.sin(a+math.radians(p)) for _,p in G.w]
        for ax,_ in G.w: ax.rotation_euler.x=a
        G.shift(tip=(0,-d,sum(h)/4)); G.pose(tip=(math.degrees((h[0]+h[1]-h[2]-h[3])/2/.10),math.degrees((h[0]+h[2]-h[1]-h[3])/2/.105),0)); return G
    G.tip,G.faint,G.roll=tip,faint,roll; G.fallen=G.dead=lambda side=1,**k:tip(side*G.lying); G.eyes=(0,-.075,.19); G.limits=(100,50)
    def look(turn=0.,up=0.,tilt=0.): G.pose(neck=(-up*.40,tilt*.5,turn*.72),head=(-up*.60,tilt*.5,turn*.28)); return G
    G.look=look; return G

PLUM='#573259'
def octopus(parent=None,loc=(0,0,0),rot=(0,0,0),scale=1.,fur=1.):
    """an octopus sewn from plum-coloured felt, 0.21 high, arms spread to about 0.36, slightly offended.
    joints: head (on the ring of arms), arm1..arm8 (at the body) and tip1..tip8 (half way); arm1 and arm2 are the front ones (its right, its left), then they go round over its left hand side, arm8 is on its right; x<0 lifts an arm, z swings it sideways. lidL lidR (x<0 opens, x>0 shuts), browL browR, eyeL eyeR, mouth.
    look(turn,up,tilt); .arms(f): f(k)->((x,y,z) of arm, (x,y,z) of tip) for k=1..8, added to the limp pose; .hand(k,h): puts arm k up, h=0..1, as in school; .cover(h,side): an arm over both eyes; .arm(k,P,h): bends an arm along any points; .dead(side): lifeless, the head sunk to one side"""
    G=Toy('octopus',parent,loc,rot,scale); q=rng('octopus'); lilac='#d3bcc4'; dark=mix(PLUM,'#140810',.45); skin=mat('wool',mix(PLUM,'#1a0c16',.18),scale=9.); two=mat('wool',mix(PLUM,'#1a0c16',.18),scale=9.,color2=lilac); pale=mat('wool',lilac,scale=12.); yarn='#94708a'; F=lambda o,n,L=.0034,c=mix(PLUM,'#ffffff',.06),seed=0,**k: fluff(o,int(n*fur),L,.00019,c,seed,spread=1.,curl=1.4,vary=.45,**k)
    ring=G.add('ring',solid('ring',sdf.blend(sdf.ellipsoid((.050,.050,.026),(0,0,.034)),sdf.ellipsoid((.040,.040,.028),(0,0,.050)),k=.02),skin,.0034,G.root)); F(ring,1100,seed=1)
    hd=G.joint('head',loc=(0,0,.052)); hs=sdf.blend(sdf.ellipsoid((.046,.045,.036),(0,-.001,.026)),sdf.ellipsoid((.0640,.066,.051),(.003,.019,.086)),sdf.ellipsoid((.042,.044,.030),(.012,.042,.113)),k=.040); h=G.add('head',solid('head',hs,skin,.0033,hd)); ripple(h,.0011,.030,8); F(h,6200,seed=2)
    # the seams between the pieces of felt, sewn by hand
    for i,a in enumerate((28,95,152,208,265,332)):
        a=math.radians(a); d=np.array([math.sin(a),-math.cos(a),0]); z=np.linspace(.134,.030 if 60<math.degrees(a)<300 else .072,26); c=np.stack([.007*np.clip((z-.06)/.08,0,1),.004+.030*np.clip((z-.04)/.09,0,1),z],1); r=np.sin(np.linspace(.12,1,26)*math.pi/2)[:,None]*.09; p,n=on(hs,c+d*r,.0006); stitches('seam',p,n,.00072,yarn,hd,size=.0050,gap=.0036,across=.0060,seed=i,jit=.25)
    p,n=on(hs,(.014,.044,.155),.0008); turned('knot',round_profile([(0,0),(.0085,0),(.0085,.0022),(0,.0030)],.001),pale,hd,seg=26,loc=p,rot=lay(n)); cross(p+n*.0030,.0042,.0009,PLUM,hd,n=n)
    # face
    for s in (-1,1):
        k='RL'[s>0]; p,n=on(hs,(s*.0235,-.05,.034),.0002); r=lay(n,'Z','-Y'); e=G.joint('eye'+k,'head',tuple(p),r); o=ball('white',(.0148,.0030,.0156),pale,e,seg=26); F(o,260,.0030,lilac,5+s); bead('pupil',.0077,e,(-s*.0012,-.0036,-.0012)); lid=G.joint('lid'+k,'eye'+k,(0,.0010,.0012),(0,-s*11,0))
        o=solid('lid',sdf.subtract(sdf.ellipsoid((.0168,.0125,.0172)),sdf.rounded_box((.03,.03,.03),0,(0,0,-.0275)),k=.0012),mat('wool',mix(PLUM,'#1a0c16',.30),scale=14.),.0014,lid); F(o,420,.0030,seed=9+s); G.add('lid'+k,o); b=G.joint('brow'+k,'eye'+k,(0,-.0048,.0225+.0035*(s>0)),(0,-s*(13 if s<0 else 4),0)); seam(bez([(-.0100,.0035,-.0010),(0,.0002,.0016),(.0100,.0035,-.0010)],20),.0013,'#231019',b,name='brow',ply=3)
    m=G.joint('mouth','head',(-.0012,-.0438,.0125)); c=[(-.0088,.0012,-.0030),(-.0045,-.0004,.0004),(.0005,-.0006,.0012),(.0055,.0002,-.0001),(.0098,.0022,-.0046)]; seam(bez(c,24),.0013,'#231019',m,name='mouth',ply=3)
    # eight limp arms, every one falls in its own way. Each hangs on a line (Rail), so that it can also be bent freely
    from scipy.spatial import cKDTree
    bends=[(.010,1),(-.014,-1),(.016,1),(-.010,1),(.006,-1),(.014,1),(-.016,-1),(.012,-1)]; G.line,rails={},{}
    for i,yaw in enumerate((-22.5,22.5,67.5,112.5,157.5,-157.5,-112.5,-67.5)):
        sc=1+q.uniform(-.08,.08); jn=f'arm{i+1}'; y=math.radians(yaw); j=G.joint(jn,loc=(.036*math.sin(y),-.036*math.cos(y),.034),rot=(q.uniform(-3,3),0,yaw+q.uniform(-6,6)))
        base=sdf.spline_tube([(0,.006,.002),(0,-.022*sc,-.004),(0,-.052*sc,-.0180)],[.0195,.0175,.0150]); o=G.add(jn,solid('arm',base,skin,.0030,j)); F(o,520,seed=20+i)
        t=G.joint(f'tip{i+1}',jn,(0,-.052*sc,-.0180),(0,0,q.uniform(-10,10))); w,s=bends[i]; C=np.array([(0,0,0),(w*.5,-.024*sc,-.0022),(w,-.048*sc,-.0040),(w*.6+s*.006,-.068*sc,.0010),(s*.013,-.078*sc,.0120),(s*.014,-.072*sc,.0235),(s*.010,-.062*sc,.0240)]); C[:,2]=np.maximum(C[:,2],-.0045)
        tb=sdf.spline_tube(C,[.0150,.0130,.0105,.0083,.0068,.0056,.0046],samples=30); mid,rad=tb.points,tb.radii; T=unit(np.gradient(mid,axis=0)); side=np.cross(T,[0,0,1.]); side[np.linalg.norm(side,axis=1)<.35]=[1,0,0]; side=unit(side); dn=np.cross(T,side); dn=dn if dn[0,2]<0 else -dn      # dn: where the suckers are
        near=cKDTree(mid); under=lambda P,near=near,dn=dn,mid=mid,rad=rad:(lambda k:(np.einsum('ij,ij->i',P-mid[k],dn[k])>.38*rad[k]).astype(float))(near.query(P)[1])
        tip=G.add(f'tip{i+1}',solid('tip',tb,two,.0021,t,attrs=dict(paint=under))); F(tip,560,seed=40+i,keep=lambda P:under(P)<.5); parts=[]
        for u in np.linspace(.42,.95,6):       # suckers: small knots of pale thread
            k=int(u*(len(mid)-1)); rr=rad[k]; parts+=[dot(mid[k]+dn[k]*rr*.90+side[k]*g*rr*.36,dn[k],rr*.22,rr*.17) for g in (-1,1)]
        knots=mesh('suckers',*join(parts),pale,tip); bpy.context.view_layer.update(); inv=G.root.matrix_world.inverted(); L=[np.array(inv@m.matrix_world) for m in (j,t)]; G.line[i+1]=L=along(np.vstack([x@M[:3,:3].T+M[:3,3] for x,M in zip((base.points[:-1],mid),L)]),120); rails[i+1]=Rail(G.root,[o,tip,knots,*o.children,*(c for c in tip.children if c.type=='CURVES')],L,(0,0,1))
    thick=np.interp(np.linspace(0,1,120),[0,.35,1],[.0185,.0150,.0050]); to_root=lambda P:(lambda M:np.atleast_2d(P)@M[:3,:3].T+M[:3,3])(np.array(hd.matrix_basis)); to_head=lambda P:(lambda M:(P-M[:3,3])@M[:3,:3])(np.array(hd.matrix_basis))
    def look(turn=0.,up=0.,tilt=0.): G.pose(head=(-up*.8,tilt,turn*.9)); return G
    def arms(f):
        for k in range(1,9): a,b=f(k); G.pose(**{f'arm{k}':a,f'tip{k}':b})
        return G
    def arm(k,P=None,h=1.,lag=.6,palm=0.):
        """bends arm k along the points P (coordinates of the toy, the first one at its root). h: 0 limp on the floor .. 1 there; lag: how late the tip follows; palm 1: it turns its suckers to the head. Without P the arm falls back"""
        R=G.line[k]
        if P is None: rails[k].bend(R); return G
        n=len(R); Q=along(bez(P,90),n); a,b=np.diff(R,axis=0),np.diff(Q,axis=0); f=lambda x:x*x*(3-2*x); w=f(np.clip(h*(1+lag)-lag*np.linspace(0,1,n-1),0,1))[:,None]+min(h,0); l=lambda x:np.linalg.norm(x,axis=1)[:,None]; C=np.vstack([[0,0,0],np.cumsum(unit(unit(a)*(1-w)+unit(b)*w)*(l(a)*(1-w)+l(b)*w),0)])+R[0]*(1-h)+Q[0]*h
        for _ in range(5):      # it lies on the head, not in it
            x=to_head(C); d=np.maximum(thick+.0006-hs(x),0)*(np.arange(n)>n*.22); C=C+(to_root(hs.normal(x))-to_root([0,0,0]))*d[:,None]; C[1:-1]=.5*C[1:-1]+.25*(C[2:]+C[:-2])
        C[:,2]=np.maximum(C[:,2],thick*.9); U=ways(C,(0,0,1))[2]; t=(f(np.clip(np.linspace(0,1,n)*4-.6,0,1))*min(max(h,0),1)*palm)[:,None]; rails[k].bend(C,unit(U*(1-t)+t*(to_root(hs.normal(to_head(C)))-to_root([0,0,0])))); return G
    def hand(k=3,h=1.): r=G.line[k][0]; d=unit(r*[1,1,0]); return arm(k,[r+d*x+np.array([0,0,z]) for x,z in ((0,0),(.030,.006),(.055,.036),(.064,.082),(.072,.112),(.090,.114))],h)
    def cover(h=1.,side=-1):
        """it cannot look: an arm comes up from the side and lies down over both eyes. h: 0..1 (a little less than 0 = getting ready); side -1: its right arm, 1: its left one"""
        k=3 if side>0 else 8; r=G.line[k][0]; e=[to_root(p+n*o)[0] for x,z,o in ((side*.0235,.0320,.0225),(0,.0345,.0190),(-side*.0235,.0305,.0225),(-side*.046,.0190,.0140)) for p,n in [on(hs,(x,-.05,z))]]; return arm(k,[r,r+[side*.024,-.012,.002],r*[1,0,0]+[side*.034,-.052,.050],*e],h,palm=1.)
    def dead(side=1): look(10*side,-26,24*side); [arm(k) for k in range(1,9)]; return arms(lambda k:((0,0,(k*37%11-5)*2.),(0,0,(k*53%13-6)*3.)))
    G.look,G.arms,G.arm,G.hand,G.cover,G.dead=look,arms,arm,hand,cover,dead; G.eyes=(0,-.04,.088); G.limits=(70,40); return G

KRAFT='#a98459'
def _cap(parent,loc,rot,r=.0140,color='#8f9289',inside=False,seed=0):
    """a crown cap, 21 flutes; the closed side looks along local +Z, or the open one if inside=True"""
    pr=round_profile([(0,.0040),(r*.80,.0040),(r*.90,.0033),(r*.96,.0010),(r*1.06,-.0016)],.0012,4); k=np.clip((.0036-pr[:,1])/.0050,0,1); a=np.arange(126)*2*np.pi/126; R=pr[:,0][None]*(1+.050*k[None]*np.cos(21*a)[:,None]); o=joint(parent,loc,rot,'cap'); P=np.stack([R*np.cos(a)[:,None],R*np.sin(a)[:,None],np.broadcast_to(pr[:,1],R.shape)],-1); flip=-1 if inside else 1
    m=painted(color,chip=.05,wear=.75,wood='#7c6a58',scale=16.,rough=.42,dirt=.35); b=sheet('cap',P*[1,flip,flip],m,o,closed=True); set_attr(b,'wear',np.concatenate([np.tile(np.clip((k-.55)*2.4,0,1),126),np.clip((k-.55)*2.4,0,1)])); q=b.modifiers.new('s','SOLIDIFY'); q.thickness=-.0005; q.offset=0
    if inside: turned('liner',round_profile([(0,-.0030),(r*.80,-.0030),(r*.84,-.0022)],.0006),rubber('#cfc9ba',rough=.7),o,seg=40)
    return o
def _button(parent,loc,rot,r=.0075,color='#e6dcc4',yarn='#4a3b30',seed=0):
    """a sewn-on button with four holes, facing local +Z"""
    o=joint(parent,loc,rot,'button'); m=rubber(color,rough=.42,sss=.1,scale=14.); worn(turned('button',round_profile([(0,-.0004),(r,-.0004),(r,.0018),(r*.80,.0025),(r*.72,.0013),(0,.0011)],.0007),m,o,seg=40)); h=r*.26; T=[]
    for x,y in ((-1,-1),(1,1),(-1,1),(1,-1)): turned('hole',[(0,.00125),(r*.115,.00125)],plastic('#120d0b',.9),o,seg=12,loc=(x*h,y*h,.0002))
    for a,b in (((-1,-1),(1,1)),((-1,1),(1,-1))): T.append(thread(None,bez([(a[0]*h,a[1]*h,.0006),(a[0]*h*.7,a[1]*h*.7,.0021),(b[0]*h*.7,b[1]*h*.7,.0023),(b[0]*h,b[1]*h,.0006)],14),r*.085,None,ply=2,seg=5))
    V,F=join(T); mesh('sewn',V,F,mat('wool',yarn,scale=30.,bump=.3),o); return o
def _tape(parent,a,b,n,w=.012,color='#d9cba6',seed=0,name='tape'):
    """a strip of paper tape from a to b on a surface with normal n, torn by hand"""
    a,b,n=(np.asarray(x,float) for x in (a,b,n)); n/=np.linalg.norm(n); d=b-a; L=np.linalg.norm(d); d/=L; s=np.cross(n,d); q=rng(name,seed); k,m=max(8,int(L/.0015)),9; u=np.linspace(0,1,k); v=np.linspace(-1,1,m); e0,e1=np.cumsum(q.normal(0,.0011,m)),np.cumsum(q.normal(0,.0011,m)); P=np.zeros((k,m,3)); w_=w/2*(1+.03*np.sin(u*9+seed))
    for i in range(k):
        for j in range(m): P[i,j]=a+d*(u[i]*L+(1-u[i])**6*e0[j]+u[i]**6*e1[j])+s*v[j]*w_[i]+n*(.0006+.0004*math.sin(u[i]*L*260+j*.8)*math.sin(j*1.3+seed)+.0009*(abs(v[j])>.99)*q.uniform(0,1))
    o=sheet(name,P,mat('card',color,scale=22.,bump=.18,tone=.22,mottle=.2),parent); return o
def _card(name,pts,t,parent,loc=(0,0,0),rot=(0,0,0),color=KRAFT,ridge=.0058):
    """a piece cut out of corrugated cardboard: outline pts in x,z, thickness t along y; the waves show at the cut edges"""
    from mapbox_earcut import triangulate_float64 as ear
    P=np.asarray(pts,float); n=len(P); T=ear(P,np.array([n])).reshape(-1,3); area=.5*np.sum(P[:,0]*np.roll(P[:,1],-1)-np.roll(P[:,0],-1)*P[:,1]); T=T if area>0 else T[:,::-1]; o=joint(parent,loc,rot,name); m=mat('card',color,scale=8.,bump=.35); liner=.00055
    for y0,y1 in ((-t/2,-t/2+liner),(t/2-liner,t/2)): V=np.concatenate([np.c_[P[:,0],np.full(n,y),P[:,1]] for y in (y0,y1)]); F=[tuple(f) for f in T]+[tuple(f[::-1]+n) for f in T]+[(i,i+n,(i+1)%n+n,(i+1)%n) if area>0 else (i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]; mesh('liner',V,F,m,o,smooth=False)
    import shapely; poly=shapely.Polygon(P).buffer(-.0003); V=[];F=[]; x0,_,x1,_=poly.bounds; xs=np.arange(x0,x1,ridge/10); prev=None      # the wave between the two sheets
    for x in xs:
        c=poly.intersection(shapely.LineString([(x,-1),(x,1)])); g=[l for l in getattr(c,'geoms',[c]) if l.geom_type=='LineString' and l.length>1e-5]; y=(t/2-liner*.9)*math.sin(2*math.pi*x/ridge); row=[]
        for l in g: (_,a),(_,b)=l.coords[0],l.coords[-1]; row.append((len(V),min(a,b),max(a,b))); V+=[(x,y,min(a,b)),(x,y,max(a,b))]
        if prev:
            for i,a,b in row:
                for k,c_,d in prev:
                    if a<d and c_<b: F.append((k,i,i+1,k+1)); break
        prev=row
    mesh('wave',V,F,mat('card',mix(color,'#2a1a0c',.18),scale=8.),o); return o
def _crumpled(name,C,r,parent,seed=0,seg=16,amp=.10):
    """a stick wrapped in kitchen foil: a tube with creased, flat facets"""
    C=np.asarray(C,float); L=np.linalg.norm(np.diff(C,axis=0),axis=1).sum(); n=max(6,int(L/.0032)); V,F=tube(None,bez(C,n),r,None,seg=seg); q=rng(name,seed); V=V+q.normal(0,r*amp,V.shape); return mesh(name,V,F,foil(scale=12.),parent,smooth=False)
def robot(parent=None,loc=(0,0,0),rot=(0,0,0),scale=1.):
    """a robot that a child has made from two small cardboard boxes, foil, bottle caps and buttons, 0.24 high plus an antenna of wire (0.31).
    joints: body (at the legs), head (at the neck), armL armR (at the shoulders, x<0 swings forward and up), claw L R (hands), antenna.
    look(turn,up,tilt); .dead(side): lies on its side on the floor, >0 its left; .fallen(x,y,z): thrown down any other way"""
    G=Toy('robot',parent,loc,rot,scale); q=rng('robot'); card=mat('card',KRAFT,scale=8.5,bump=.30,tone=.24); black=mat('wool','#191615',scale=40.,bump=.5,tone=.6); wire=tin('#8a8680',rough=.4)
    bd=G.joint('body',loc=(0,0,.050))
    def box(name,h,parent,c,seed):
        """a used little parcel box: edges soft, sides bulging, corners bumped"""
        o=solid(name,sdf.rounded_box(h,.0022,c),card,.0030,parent); V=points_of(o); u=(V-c)/h; r=rng(name,seed); K=r.normal(0,.0022,(2,2,2,3)); w=lambda a,s:(1+s*a)/2; D=sum(K[(x+1)//2,(y+1)//2,(z+1)//2][None]*(w(u[:,0],x)*w(u[:,1],y)*w(u[:,2],z))[:,None] for x in (-1,1) for y in (-1,1) for z in (-1,1))
        bulge=np.stack([np.sign(u[:,k])*np.clip(np.abs(u[:,k])*8-7,0,1)*.0016*np.prod(np.cos(np.delete(u,k,1)*1.45),axis=1) for k in range(3)],1); ripple(set_points(o,V+D+bulge),.0004,.014,seed); return G.add(name,o)
    # legs: two rolls, feet: caps
    for s in (-1,1):
        turned('roll',round_profile([(.0100,.004),(.0142,.004),(.0142,.053),(.0100,.053)],.0006),mat('card',mix(KRAFT,'#ffffff',.10),scale=14.,bump=.15),G.root,seg=36,loc=(s*.0255,.002,0)); _cap(G.root,(s*.0255,.002,.0030),(0,0,q.uniform(0,90)),.0172,('#7d8a78','#c9c0aa')[s>0],seed=s)
    H=np.array((.0530,.0345,.0550)); box('trunk',H,bd,np.array((0,0,.0550)),2); fy=-.0352
    # foil on the chest, stuck on crookedly, with dials and buttons
    n,m=22,17; X,Z=np.meshgrid(np.linspace(-.037,.037,n),np.linspace(-.026,.026,m),indexing='ij'); r=rng('foil'); X=X+r.normal(0,.0007,X.shape); Z=Z+r.normal(0,.0007,X.shape); a=math.radians(-5); P=np.stack([X*math.cos(a)-Z*math.sin(a),fy-.0011-np.abs(r.normal(0,.0006,X.shape)),.063+X*math.sin(a)+Z*math.cos(a)],-1); G.add('foil',sheet('foil',P,foil(scale=10.),bd)); G.p['foil'].data.polygons.foreach_set('use_smooth',np.zeros(len(G.p['foil'].data.polygons),bool))
    F=(90,0,0)
    for c,d,sd in (((-.043,fy-.0014,.093),(-.024,fy-.0014,.084),1),((.043,fy-.0014,.038),(.024,fy-.0014,.043),2),((.026,fy-.0014,.0845),(.044,fy-.0014,.0905),4)): _tape(bd,c,d,(0,-1,0),.011,seed=sd)
    _button(bd,(-.0195,fy-.0026,.0655),F,.0098,'#46593f',yarn='#e6dcc4'); _button(bd,(.0035,fy-.0026,.0690),(90,0,25),.0078,'#d9cdb2'); _button(bd,(.0045,fy-.0026,.0500),(90,0,-12),.0068,'#343842',yarn='#e6dcc4'); d=_cap(bd,(.0245,fy-.0010,.0590),F,.0112,'#c9c0aa',seed=5); tube('needle',[(-.0040,-.0028,.0044),(.0020,.0040,.0044)],.0007,black,d,seg=6)
    _tape(bd,(-.052,.004,.1118),(.052,.001,.1118),(0,0,1),.018,seed=7); _tape(bd,(.0534,-.012,.024),(.0534,.016,.047),(1,0,0),.013,seed=8)
    # neck and head
    turned('neckroll',round_profile([(.0130,.108),(.0168,.108),(.0168,.128),(.0130,.128)],.0005),mat('card',mix(KRAFT,'#ffffff',.10),scale=14.,bump=.15),bd,seg=36)
    hd=G.joint('head','body',(0,0,.1255)); h=np.array((.0450,.0335,.0340)); box('headbox',h,hd,np.array((0,-.002,.0345)),11); hy=-.0362
    for s,z,rr,col in ((-1,.0415,.0150,'#d8cfba'),(1,.0400,.0136,'#8b9382')): k='RL'[s>0]; e=G.joint('eye'+k,'head',(s*.0195,hy-.0052,z)); _cap(e,(0,0,0),(90,0,q.uniform(0,40)),rr,col,inside=True,seed=9+s); bead('pupil',.0052,e,(-s*.0010,-.0012,-.0006))
    for x,z0,z1 in ((-.0200,.0205,.0110),(-.0125,.0205,.0098),(-.0045,.0196,.0102),(.0040,.0203,.0095),(.0118,.0198,.0104),(.0195,.0207,.0108)): tube('tooth',bez([(x,hy-.0002,z0),(x+.0005,hy-.0004,(z0+z1)/2),(x-.0002,hy-.0002,z1)],8),.00085,black,hd,seg=6,flat=.4,up=(0,1,0))
    for P in ([(-.0215,.0212),(-.007,.0206),(.008,.0211),(.0215,.0208)],[(-.0208,.0100),(-.006,.0093),(.009,.0099),(.0212,.0101)],[(-.0212,.0214),(-.0206,.0098)],[(.0213,.0211),(.0209,.0097)]): tube('mouth',bez([(x,hy-.0004,z) for x,z in P],24),.00100,black,hd,seg=6,flat=.4,up=(0,1,0))
    _cap(hd,(-.0466,.0,.036),(0,-90,0),.0130,'#7d8a78',seed=20); _cap(hd,(.0466,.001,.0345),(0,90,0),.0130,'#c9c0aa',seed=21); _tape(hd,(-.047,.005,.0703),(.046,.002,.0703),(0,0,1),.016,seed=12); _tape(hd,(.0300,hy-.0002,.0600),(.0452,hy-.0002,.0680),(0,-1,0),.010,seed=13)
    # antenna: a spring of wire with a button on it
    an=G.joint('antenna','head',(.012,.004,.0690)); a=np.linspace(0,2*np.pi*4,70); C=[(0,0,-.002),(.0006,0,.008)]+[(.0052*math.cos(t)*(1-.4*t/a[-1]),.0052*math.sin(t)*(1-.4*t/a[-1]),.012+.020*t/a[-1]) for t in a]+[(.0008,0,.040),(-.0030,0,.056),(-.0045,.0005,.0640)]; tube('wire',C,.00085,wire,an,seg=7); q2=G.joint('knob','antenna',(-.0048,.0005,.0685)); o=ball('foilball',.0076,foil(scale=16.),q2,seg=18); V=points_of(o); set_points(o,V+rng('fb').normal(0,.0006,V.shape)); o.data.polygons.foreach_set('use_smooth',np.zeros(len(o.data.polygons),bool))
    # arms: foil sticks sewn on with buttons, claws of cardboard
    for s in (-1,1):
        k='RL'[s>0]; ar=G.joint('arm'+k,'body',(s*.0560,-.002,.0885),(0,-s*7,0)); _crumpled('armstick',[(s*.0085,0,.004),(s*.0090,0,-.024),(s*.0085,-.003,-.058)],.0084,ar,seed=s+2); _button(ar,(s*.0175,0,-.001),(0,s*90,0),.0088,('#d9cdb2','#46593f')[s>0],yarn=('#4a3b30','#e6dcc4')[s>0])
        cl=G.joint('claw'+k,'arm'+k,(s*.0085,-.0035,-.0600)); t=np.linspace(math.radians(-58),math.radians(238),24); out=[(.0165*math.cos(a),-.0120+.0155*math.sin(a)) for a in t]; inn=[(.0080*math.cos(a),-.0135+.0078*math.sin(a)) for a in t[::-1]]; _card('claw',out+inn,.0042,cl,rot=(0,0,-24*s))
    def look(turn=0.,up=0.,tilt=0.): G.pose(head=(-up,tilt,turn),antenna=(up*.12,-tilt*.35,0)); return G
    def dead(side=1):
        """tipped over sideways, the arms where they fell, the head askew"""
        look(14*side,-16,10*side); G.pose(armL=(-52 if side<0 else 18,0,0),armR=(-52 if side>0 else 18,0,0),clawL=(0,30,20),clawR=(0,-14,-25)); return G.fallen(12,side*62,0)
    G.look,G.dead=look,dead; G.eyes=(0,-.035,.215); G.limits=(80,30); return G

DEEP='#2e3a47'
def _pillow(name,C,W,T,material,parent,n=26,stitch=.0042):
    """a flat knitted piece, two layers sewn together at the edge: C centre line (m,3), W half widths in its plane, T half thickness"""
    C=np.asarray(C,float); m=len(C); D=np.gradient(C,axis=0); D/=np.linalg.norm(D,axis=1)[:,None]; s=np.stack([-D[:,1],D[:,0],0*D[:,0]],1); s/=np.linalg.norm(s,axis=1)[:,None]+1e-9; up=np.cross(D,s); up*=np.sign(up[:,2:3]+1e-9); a=np.arange(n)*2*np.pi/n; x=np.cos(a); z=np.sign(np.sin(a))*np.abs(np.sin(a))**.8; P=C[None]+s[None]*(x[:,None]*np.asarray(W)[None])[...,None]+up[None]*(z[:,None]*np.asarray(T)[None])[...,None]; L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))])/(20*stitch*.78); U=np.stack([(x[:,None]*np.asarray(W)[None])/(16*stitch)+.5+.31*(z[:,None]<0),np.broadcast_to(L,(n,m))],-1); return sheet(name,P,material,parent,uv=np.concatenate([U,U[:1]]),closed=True,flip=True)
def whale(parent=None,loc=(0,0,0),rot=(0,0,0),scale=1.,fur=1.):
    """a small whale knitted from dark grey-blue wool with a cream belly, 0.23 long, tail fin at 0.17, a little fountain of white yarn on its head.
    joints: body (the whole whale; use look() or lean(), which keep the belly on the floor), tail (x>0 lowers, x<0 lifts the fin), finL finR, spout, eyeL eyeR lidL lidR.
    look(turn,up,tilt): turns and tilts the whole body; .lean(x,y,z): the same as angles in degrees; .dead(side): rolled over on its side, >0 its left"""
    G=Toy('whale',parent,loc,rot,scale); from scipy.interpolate import PchipInterpolator as I; bd=G.joint('body'); st=.0042; blue=knitted(DEEP,uv=True,stitch=st); cream=knitted('#ddd2b9',uv=True,stitch=st)
    t0=[0,.04,.12,.25,.42,.58,.72,.85,.94,1]; m=150; t=np.linspace(0,1,m); f=lambda v:I(t0,v)(t); sq=lambda v:np.sqrt(np.maximum(I(t0,np.square(v))(t),0))
    y=f([-.112,-.108,-.094,-.066,-.024,.018,.054,.083,.099,.108]); zc=f([.049,.049,.050,.052,.053,.056,.066,.088,.110,.126]); a=sq([.0,.021,.040,.0545,.0600,.0545,.0400,.0245,.0165,.0130]); bt=sq([.0,.020,.0375,.0520,.0570,.0510,.0370,.0225,.0145,.0110]); bb=sq([.0,.020,.0365,.0470,.0505,.0480,.0370,.0225,.0145,.0110]); tb=np.radians(f([88,92,98,104,110,120,140,172,180,180]))      # edge between back and belly, from the top
    C=np.stack([0*y,y,zc],1); D=np.gradient(C,axis=0); D/=np.linalg.norm(D,axis=1)[:,None]; U=np.stack([0*y,-D[:,2],D[:,1]],1); L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1)+.55*np.abs(np.diff(bt)))])/(20*st*.78)
    def ring(th,out=0.):
        """points of the body at angles th (k,m) from the back over its left side"""
        sn,cs=np.sin(th),np.cos(th); r=np.where(cs>0,bt[None],bb[None]); p=.92; X=np.sign(sn)*np.abs(sn)**p*(a[None]+out); Z_=np.sign(cs)*np.abs(cs)**p*(r+out); return C[None]+X[...,None]*np.array([1.,0,0])+Z_[...,None]*U[None]
    def panel(name,t1,t2,k,mt):
        w=np.linspace(0,1,k)[:,None]; th=t1[None]*(1-w)+t2[None]*w; P=ring(th); d=np.minimum(np.linalg.norm(P-P[:1],axis=-1),np.linalg.norm(P-P[-1:],axis=-1)); P=ring(th,-.0022*np.exp(-d/.0028)); seg=np.linalg.norm(np.diff(P,axis=0),axis=-1); s=np.concatenate([np.zeros((1,m)),np.cumsum(seg,0)]); s=s-s[k//2:k//2+1]; return sheet(name,P,mt,bd,uv=np.stack([s/(16*st)+.5,np.broadcast_to(L,s.shape)],-1),flip=True)
    b=G.add('back',panel('back',-tb,tb,97,blue)); v=G.add('belly',panel('belly',tb,2*np.pi-tb,65,cream)); F=lambda o,n,c,s:fluff(o,int(n*fur),.0040,.00015,c,s,spread=.9,curl=1.3,vary=.5); F(b,4200,mix(DEEP,'#ffffff',.12),1); F(v,1500,'#e6dcc6',2)
    for s in (-1,1): k=slice(3,int(.80*m)); P=ring(s*tb[None],-.0012)[0][k]; Nn=ring(s*tb[None],.004)[0][k]-P; Nn/=np.linalg.norm(Nn,axis=1)[:,None]; stitches('seam',P,Nn,.0008,'#c9bda2',bd,gap=.0056,across=.0068,seed=s,jit=.22)
    # eyes low on the sides, with a short brow; the mouth is a longer dark stitch along the seam
    at=lambda u,deg,out=0.:(lambda i:(lambda p,p2:(p,(p2-p)/np.linalg.norm(p2-p)))(ring(np.full((1,m),math.radians(deg)),out)[0][i],ring(np.full((1,m),math.radians(deg)),out+.004)[0][i]))(int(u*(m-1)))
    for s in (-1,1):
        k='RL'[s>0]; p,n=at(.215,s*80,-.0004); e=G.joint('eye'+k,'body',tuple(p),lay(n,'Z','-Y')); turned('patch',round_profile([(0,0),(.0092,0),(.0088,.0010),(0,.0014)],.0006),mat('wool','#cfc6b2',scale=20.),e,seg=26,rot=(90,0,0)); bead('eye',.0062,e,(0,-.0024,0)); lid=G.joint('lid'+k,'eye'+k,(0,.0004,.0004),(0,-s*8,0)); G.add('lid'+k,solid('lid',sdf.subtract(sdf.ellipsoid((.0104,.0092,.0104)),sdf.rounded_box((.02,.02,.02),0,(0,0,-.0172)),k=.0008),mat('wool',mix(DEEP,'#000000',.15),scale=20.),.0010,lid))
        i=[int(u*(m-1)) for u in np.linspace(.035,.20,12)]; P=ring(s*(tb[None]-.10*np.exp(-((t[None]-.20)/.05)**2)),.0008)[0][i]; seam(bez(P,40),.0012,'#1c222b',bd,name='mouth',ply=3)
        # fins
        p,n=at(.42,s*106,-.004); fj=G.joint('fin'+k,'body',tuple(p),(0,s*27,s*-32)); c=np.stack([s*np.linspace(0,.066,22),.010*np.linspace(0,1,22)**2,0*np.linspace(0,1,22)],1); u=np.linspace(0,1,22); o=G.add('fin'+k,_pillow('fin',c,.0215*np.sqrt(np.clip(1-((u-.42)/.60)**2,0,1))*(1-.25*u)+.0005,.0062*np.sqrt(np.clip(1-u**3,0,1))+.0004,blue,fj)); F(o,420,mix(DEEP,'#ffffff',.12),6+s)
    tl=G.joint('tail','body',(0,.106,.124),(0,0,0))
    for s in (-1,1): u=np.linspace(0,1,28); c=np.stack([s*(.002+.066*u),-.002+.016*u+.030*u**2.2,0*u],1); wd=np.interp(u,[0,.06,.2,.4,.6,.8,.93,1],[.0100,.0150,.0205,.0215,.0180,.0115,.0055,.0006]); rig=joint(tl,(0,0,.0),(40,-s*20,0),'fluke'); o=G.add('fluke'+'RL'[s>0],_pillow('fluke',c,wd,.0062*np.sqrt(np.clip(1-u**2.4,0,1))+.0004,blue,rig)); F(o,420,mix(DEEP,'#ffffff',.12),9+s)
    p,n=at(.30,0,-.002); sp=G.joint('spout','body',tuple(p),(-6,0,0)); q=rng('spout'); w=mat('wool','#ebe5d6',scale=30.,bump=.4,tone=.3)
    for i,(dx,dy,hh,r) in enumerate(((.020,.004,.036,.016),(-.021,.002,.034,.017),(.010,-.014,.030,.012),(-.008,.015,.031,.013),(.004,.001,.040,.006))): c=bez([(dx*.05,dy*.05,-.002),(dx*.12,dy*.12,hh*.55),(dx*.55,dy*.55,hh),(dx,dy,hh*.80),(dx*1.25,dy*1.25,hh*.42)],30); thread('jet',c,.0016,w,sp,ply=3)
    turned('spoutring',round_profile([(.0025,-.001),(.0062,-.001),(.0060,.0012),(.0028,.0012)],.0006),mat('wool',mix(DEEP,'#000000',.2),scale=20.),sp,seg=22)
    H=hull(G.points()); G.H=H
    def lean(x=0.,y=0.,z=0.):
        """x<0 the nose goes up, y>0 it leans to its left side, z>0 it turns to its left; the lowest point always stays on the floor and it rolls on its round belly"""
        R=np.array(Euler([math.radians(v) for v in (x,y,z)],'XYZ').to_matrix()); P=H@R.T; Rz=np.array(Matrix.Rotation(math.radians(z),3,'Z')); d=Rz@np.array([math.radians(y)*.050,-math.radians(x)*.050,0]); G.pose(body=(x,y,z)); G.shift(body=(d[0],d[1],-P[:,2].min())); return G
    def look(turn=0.,up=0.,tilt=0.): lean(-up,tilt,turn); G.pose(tail=(up*.35,0,-turn*.10)); return G
    def dead(side=1): look(); G.pose(tail=(24,0,0),finL=(0,14,0),finR=(0,-14,0)); return G.fallen(0,side*75,0)
    G.look,G.lean,G.dead=look,lean,dead; G.eyes=(0,-.08,.06); G.limits=(60,32); return look()

# ================= the judge's hammer =================
def hammer(parent=None,loc=(0,0,0),rot=(0,0,0),scale=1.):
    """a squeaky toy hammer, 0.26 long: two cream accordion heads of soft matt rubber on a dull green handle, mended with cloth tape.
    The origin is the middle of the grip; the handle points up (+Z), the heads look to -Y (side -1, the striking one) and +Y (side +1). To strike forward turn the root about x: +90 lays it down with side -1 on the table.
    .squash(side,v): v=0..1 presses that accordion together (the face plate comes nearer to the handle, the folds bulge); .reach(side): present distance of the face from the axis of the handle (0.068 at rest, about 0.034 squashed); .face(side): the middle of the face in the world. HEAD height above the origin: 0.168"""
    H=Prop('hammer',parent,loc,rot,scale); cream=rubber('#e6d9ba',rough=.60,sss=.18,dust=.42,scale=8.); green=rubber(GREEN,rough=.50,sss=.05,dust=.35,scale=9.); zc=.168
    h=round_profile([(0,-.0560),(.0105,-.0560),(.0140,-.0520),(.0140,-.0440),(.0108,-.0385),(.0126,-.0300),(.0112,-.0205),(.0128,-.0110),(.0113,-.0010),(.0127,.0090),(.0108,.0180),(.0136,.0245),(.0136,.0285),(.0096,.0330),(.0084,.0700),(.0088,.1150),(.0118,.1330),(.0132,.1440)],.004,5); o=turned('handle',h,green,H.root,seg=44); worn(o,.6,smooth=2,extra=lambda P:.30*np.exp(-(P[:,2]/.03)**2)); H.add('handle',o)
    for s in (-1,1): tube('mould',[(0,s*np.interp(z,h[1:,1],h[1:,0])-s*.0001,z) for z in np.linspace(-.054,.143,60)],.00042,green,H.root,seg=6)
    hub=round_profile([(.0200,-.0165),(.0290,-.0165),(.0302,-.0150),(.0302,-.0115),(.0278,-.0095),(.0278,.0095),(.0302,.0115),(.0302,.0150),(.0290,.0165),(.0200,.0165)],.0012); o=turned('hub',hub,green,H.root,seg=56,axis='y',loc=(0,0,zc)); worn(o,.8); H.add('hub',o)
    # cloth tape round the cracked neck of the handle
    k,m=150,7; a=np.linspace(0,2*np.pi*3.3,k); v=np.linspace(-1,1,m); r=.0090+.00045*np.floor(a/(2*np.pi)+1)*.55; P=np.stack([(r[:,None]+.0002*np.sin(a*7)[:,None])*np.cos(a)[:,None]+0*v,(r[:,None]+.0002*np.sin(a*7)[:,None])*np.sin(a)[:,None]+0*v,(.088+.0052*a/(2*np.pi)*1.15)[:,None]+v[None]*.0085+.0004*np.sin(a*5+1)[:,None]*v[None]],-1); H.add('tape',sheet('tape',P,mat('cloth','#cdbf9f',scale=16.,bump=.5),H.root))
    n=4; seg=60; k=15; y0,Lb,ro=.0158,.0440,.0360; w=math.hypot(Lb/n/2,.0098); a=np.arange(seg)*2*np.pi/seg; tri=lambda x:np.arcsin(.96*np.sin(x))/math.asin(.96); wob=1+.006*np.sin(2*a+.5)
    def profile(v):
        """radius and distance from the handle of the pressed accordion"""
        c=1-.76*v; p=Lb*c/n; dr=math.sqrt(max(w*w-(p/2)**2,1e-9)); u=np.linspace(0,n,n*k+1); f=tri(2*np.pi*u-np.pi/2)*.5+.5; r=ro-.0098+dr*f+.0030*v*np.sin(np.pi*u/n)*(.4+.6*f); y=y0+u*p; e=y[-1]; R=r[-1]
        cap=np.array([(R+.0004,e+.0004),(.0305,e+.0010),(.0335,e+.0022),(.0345,e+.0044),(.0335,e+.0070),(.0300,e+.0086),(.0180,e+.0094),(.0036,e+.0097),(.0030,e+.0090),(.0028,e+.0060),(0,e+.0060)]); return np.concatenate([[.0190],r,cap[:,0]]),np.concatenate([[y0],y,cap[:,1]]),np.concatenate([[1.],(1-f)**1.6*.95+.04,[.75,.45,.1,.02,.12,.10,.08,.35,.9,1,1]])
    H.v={}
    def grid(v,s): r,y,g=profile(v); return np.stack([np.cos(a)[:,None]*r*wob[:,None],np.broadcast_to(s*y,(seg,len(y))),np.sin(a)[:,None]*r*wob[:,None]],-1),g,float(y[-4])
    for s in (-1,1):
        P,g,d=grid(0.,s); o=mesh('accordion',P.reshape(-1,3),grid_faces(seg,P.shape[1],True,flip=s>0),cream,H.root,loc=(0,0,zc),attrs=dict(wear=np.tile(g,seg))); H.add('head'+'AB'[s>0],o); H.v[s]=d
    def squash(side=-1,v=0.):
        """side -1: the front head (-Y), +1: the back one; v 0..1"""
        P,g,d=grid(max(0.,min(1.,v)),side); o=H.p['head'+'AB'[side>0]]; set_points(o,P); H.v[side]=d; return H
    H.squash=squash; H.reach=lambda side=-1:H.v[side]
    def face(side=-1): bpy.context.view_layer.update(); return H.root.matrix_world@Vector((0,side*H.v[side],zc))
    H.face=face; H.zc=zc; return H

# ================= the torch =================
@once
def _lens_on(color,k):
    """light of the lamp seen from the front: bright in the middle (vertex attribute 'paint'), rings of the reflector around it"""
    q=Nodes('lens'); q.n.remove(q.b); e=q.node('Emission'); e.inputs[0].default_value=(*lin(color),1); q.put(q.math('MULTIPLY',q.attr('paint'),k),e.inputs[1]); return q.out(e.outputs[0])
def torch(parent=None,loc=(0,0,0),rot=(0,0,0),scale=1.,on=True,power=None,angle=26.,color='#ffe0b4',with_peg=True):
    """an ordinary household torch, dark grey and worn, 0.165 long, hanging lens down by its cord from a wooden clothes-peg.
    The origin is the bar in the notch of the peg; the lens is 0.215 below. joints: swing (x>0 swings the lens toward +Y, y>0 toward -X), roll (z, turns the torch round its own axis).
    .on(True|False): glowing lens; .aim(point): lets the torch point at a point of the world (overwrites swing); .lens(): (position, direction) of the light in the world; power: if given (watts), a SPOT lamp of that angle hangs in the lens as .lamp and goes on and off with it; with_peg False: without peg and cord, as it lies in a hand or rolls over the floor (its widest radius is 0.0276, its middle 0.13 below the origin)"""
    G=Prop('torch',parent,loc,rot,scale); G.peg=peg(G.root,rot=(0,0,8),seed=4) if with_peg else None; sw=G.joint('swing'); rl=G.joint('roll','swing',(0,0,-.048)); grey=painted('#34373b',chip=.001,wear=.30,wood='#807f7b',scale=13.,rough=.5,dirt=.40); black=rubber('#1c1c1d',rough=.55,dust=.3); steel=tin('#96958f',rough=.38); cord=mat('wool','#c9bfa6',scale=30.,bump=.3,tone=.35)
    if with_peg: thread('cord',bez([(.0016,.0002,-.0118),(.0055,0,-.024),(.0062,0,-.038),(.0030,0,-.0500),(-.0030,0,-.0500),(-.0060,0,-.037),(-.0050,0,-.024),(-.0014,0,-.0118)],50),.0014,cord,sw,ply=3); ends('fray',[(.0008,.001,-.0165),(-.0008,-.001,-.0165)],[(.4,-.6,-.6),(-.5,-.5,-.7)],.012,.0011,cord,sw,seed=5,ply=3)
    tube('ring',[(.0056*math.cos(t),0,-.0066+.0056*math.sin(t)+.0066) for t in np.linspace(0,2*np.pi,26,endpoint=False)],.00085,steel,rl,seg=8,closed=True,loc=(0,0,-.0060))
    pr=[(0,-.0085),(.0060,-.0088),(.0125,-.0105),(.0150,-.0135),(.0150,-.0250),(.0140,-.0262),(.0140,-.0275),(.0150,-.0287)]
    for i in range(9): z=-.031-i*.0062; pr+=[(.0150,z),(.0150,z-.0042),(.0143,z-.0047),(.0143,z-.0057)]
    pr+=[(.0150,-.0890),(.0150,-.1060),(.0165,-.1090),(.0205,-.1200),(.0252,-.1300),(.0262,-.1330),(.0262,-.1500),(.0250,-.1512)]; b=turned('barrel',round_profile(pr[::-1],.0009,3),grey,rl,seg=64); V=points_of(b); an=np.arctan2(V[:,1],V[:,0]); z=V[:,2]; k=1-.045*np.clip(np.cos(an*12)*3-1.2,0,1)*np.exp(-((z+.1415)/.0075)**4); set_points(b,V*np.stack([k,k,k*0+1],1)); worn(b,.9,smooth=1); G.add('barrel',b)
    bz=turned('bezel',round_profile([(.0222,-.1600),(.0262,-.1600),(.0276,-.1585),(.0276,-.1525),(.0262,-.1508),(.0235,-.1508)],.0010),black,rl,seg=64); worn(bz,.8); G.add('bezel',bz)
    o=solid('switchbed',sdf.rounded_box((.0042,.0026,.0150),.0022,(0,-.0150,-.0940)),black,.0012,rl); o=solid('slider',sdf.rounded_box((.0030,.0022,.0045),.0014,(0,-.0180,-.0980)),rubber('#cfc7b2',rough=.5),.0009,rl); G.add('slider',o)
    tp=np.linspace(0,2*np.pi*1.25,70); v=np.linspace(-1,1,7); R=(.01535+.00035*tp/(2*np.pi))[:,None]; G.add('tape',sheet('tape',np.stack([R*np.cos(tp)[:,None]+0*v,R*np.sin(tp)[:,None]+0*v,(-.0800-.0008*np.sin(tp))[:,None]+.0062*v[None]],-1),mat('cloth','#b9ab8c',scale=16.,bump=.5),rl))
    # inside: reflector, bulb, glass; the glowing disc takes their place when the light is on
    turned('reflector',[(.0235,-.1535),(.0225,-.1520),(.0170,-.1440),(.0100,-.1385),(.0040,-.1365),(0,-.1360)],tin('#c9c8c0',rough=.25,dark=.15),rl,seg=48); G.add('bulb',ball('bulb',(.0034,.0034,.0050),plastic('#d8cfb8',.15),rl,(0,0,-.1410),seg=20))
    n=np.linspace(0,1,24); prof=np.stack([.0238*n,np.full(24,-.1555)-.0012*(1-n**2)],1); g=1.0*np.exp(-(n/.20)**2)*3.2+.55*np.exp(-(n/.62)**2)+.22+.10*np.cos(n*30)*np.exp(-n); disc=turned('lens_on',prof,_lens_on(color,14.),rl,seg=48,attrs=dict(paint=np.tile(np.append(g[:-1],g[-1]*.7),48))); G.add('lens_on',disc)
    G.lamp=None
    if power: G.lamp=lamp('SPOT',(0,0,-.1640),(0,0,-1),power,color,.018,angle,.3,parent=rl); G.lamp.rotation_euler=(0,0,0)
    def on_(v=True):
        G.p['lens_on'].hide_render=not v; G.p['slider'].location.z=0. if v else .0075
        if G.lamp: G.lamp.hide_render=not v
        return G
    def lens(): bpy.context.view_layer.update(); M=rl.matrix_world; a,b=M@Vector((0,0,-.160)),M@Vector((0,0,-.260)); return a,(b-a).normalized()
    def aim_(point): bpy.context.view_layer.update(); d=(sw.parent.matrix_world.inverted()@Vector(point)).normalized(); G.pose(swing=(math.degrees(math.atan2(d.y,-d.z)),math.degrees(math.asin(-d.x)),0)); return G
    G.on,G.lens,G.aim=on_,lens,aim_; return on_(on)

# ================= the backpack =================
def _band(name,C,up,w,t,material,parent,edge=None,pad=.6,seed=0):
    """a padded strap: flat band along the points C, its flat side looks along up; w width, t thickness. edge: colour of the stitches along both borders"""
    C=np.asarray(C,float); n=len(C); up=np.broadcast_to(np.asarray(up,float),C.shape); D=np.gradient(C,axis=0); D/=np.linalg.norm(D,axis=1)[:,None]; s=np.cross(D,up); s/=np.linalg.norm(s,axis=1)[:,None]+1e-9; u=np.cross(s,D); a=np.arange(20)*2*np.pi/20; w=np.broadcast_to(np.asarray(w,float),(n,)); f=lambda v,p:np.sign(v)*np.abs(v)**p; x=f(np.cos(a),.55); z=f(np.sin(a),pad); P=C[None]+s[None]*(x[:,None]*w[None]/2)[...,None]+u[None]*(z[:,None]*t/2)[...,None]; q=rng(name,seed); L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]); P+=u[None]*(.0007*np.sin(L*330+q.uniform(0,6))[None]*np.abs(x[:,None])**3)[...,None]
    o=mesh(name,np.concatenate([P.reshape(-1,3),C[:1],C[-1:]]),[tuple(f) for f in grid_faces(20,n,True,flip=True)]+[(20*n,((i+1)%20)*n,i*n) for i in range(20)]+[(20*n+1,i*n+n-1,((i+1)%20)*n+n-1) for i in range(20)],material,parent)
    if edge:
        for g in (-1,1): stitches('edge',C+s*g*(w[:,None]*.5-.0040)+u*t*.46,u,.0005,edge,o,size=.0036,gap=.0024,seed=seed+g)
    return o
def _zip(P,Nn,parent,width=.013,cloth='#5f93b8',seed=0,teeth='#d9d5c8'):
    """a zip along the points P on a surface with normals Nn: cloth tape and two rows of teeth"""
    P=np.asarray(P,float); Nn=np.asarray(Nn,float); D=np.gradient(P,axis=0); D/=np.linalg.norm(D,axis=1)[:,None]; s=np.cross(D,Nn); s/=np.linalg.norm(s,axis=1)[:,None]; v=np.linspace(-1,1,5); sheet('ziptape',P[:,None]+s[:,None]*v[None,:,None]*width/2+Nn[:,None]*(.0006-.0004*np.abs(v))[None,:,None],mat('cloth',cloth,scale=16.,bump=.4),parent); L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]); at=lambda x,A:np.stack([np.interp(x,L,A[:,k]) for k in range(3)],1); x=np.arange(.0012,L[-1]-.001,.00135); p,d,n,b=(at(x,A) for A in (P,D,Nn,s)); g=np.where(np.arange(len(x))%2,1,-1)[:,None]; c=p+b*g*.0010+n*.0011; box=np.array([(i,j,k) for i in (-1,1) for j in (-1,1) for k in (-1,1)],float); V=c[:,None]+d[:,None]*box[None,:,:1]*.00048+b[:,None]*box[None,:,1:2]*.0016+n[:,None]*box[None,:,2:]*.0007; F=np.array([(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); return mesh('teeth',V.reshape(-1,3),(F[None]+8*np.arange(len(x))[:,None,None]).reshape(-1,4),rubber(teeth,rough=.45),parent,smooth=False)
def _toothbrush(parent,loc,rot,scale=1.2):
    """a child's toothbrush, white and pale green, 0.125 long (times scale), bristles look to -Y, head up"""
    T=joint(parent,loc,rot,'toothbrush'); T.scale=(scale,)*3; white=rubber('#efe9db',rough=.42,sss=.12); pale=rubber('#9fc09a',rough=.45,sss=.10); solid('handle',sdf.spline_tube([(0,.0005,0),(0,.0015,.030),(0,-.0005,.056),(0,.0005,.080)],[.0060,.0054,.0042,.0036]),pale,.0011,T); solid('head',sdf.blend(sdf.rounded_box((.0062,.0022,.0135),.0020,(0,.0006,.0940)),sdf.round_cone((0,.0005,.068),(0,.0005,.084),.0043,.0040),k=.005),white,.0011,T); solid('grip',sdf.blend(sdf.ellipsoid((.0042,.0022,.0150),(0,-.0046,.0150)),sdf.ellipsoid((.0042,.0022,.0100),(0,-.0038,.0370)),k=.004),white,.0010,T); q=rng('brush'); parts=[[],[]]
    for i in range(4):       # four rows of tufts, trimmed in a wave
        for j in range(11): x,z=(i-1.5)*.0029,.0826+j*.00235; e=.0098+.0010*math.cos(j*1.05)+(.0012 if j>8 else 0); parts[int(j<2 or j>7)].append(tube(None,[(x,-.0008,z),(x,-.0050,z),(x*1.10+q.normal(0,.0004),-e,z+q.normal(0,.0004))],[.0010,.0011,.0013],None,seg=6))
    for p,c in zip(parts,('#f6f1e6','#8fb58b')): V,F=join(p); mesh('bristles',V,F,mat('wool',c,scale=60.,bump=.5,tone=.30),T,smooth=False)
    return T
def _strap(B,side,C,up,share,blue,trim,yarn):
    """one shoulder strap along the line C with its flat side toward up: padded cloth (the first share of it), webbing and slider; it can be bent afterwards"""
    k=int(share*len(C)); o=B.add('strap'+side,_band('strap',C[:k],up[:k],np.interp(np.arange(k),[0,16,k-13,k],[.026,.034,.034,.026]),.0100,blue,B.root,edge=yarn,seed=ord(side))); _band('webbing',C[k-5:],up[k-5:],.0165,.0030,trim,o); _buckle(o,C[k+4],up[k+4],C[k+5]-C[k+3]); return Rail(B.root,[o,*(c for c in o.children_recursive if c.type=='MESH')],C,up)
def backpack(kind='standing',parent=None,loc=(0,0,0),rot=(0,0,0),scale=1.,chest=(.13,.10),coat=.022,shoulder=.085,straps=True,body=None):
    """a small child's backpack of thick sky-blue cloth with a zip, a front pocket with a felt cloud, two straps and a toothbrush that sticks out at the top; 0.21 wide, 0.26 high (0.31 with the brush), 0.12 deep.
    kind 'standing': on the floor (z=0), pocket toward -Y, the straps lie loosely behind and beside it. .pull('L'|'R',point): a hand holds that strap in its middle at a point of the world, the rest of it hangs down (each half is about 0.17 long; if the hand goes farther away the backpack has to follow); .pull(side): it falls back; .strap(side): where the middle of the strap is now.
    kind 'worn': the origin is the place between the shoulder blades on the outside of the coat of a child that looks to -Y; the pack hangs behind it (+Y, pocket toward +Y) and the straps .p['strapL'], .p['strapR'] go over the shoulders, down the chest and under the arms back to the pack. chest: half width and half depth of the chest, coat: thickness of the coat over it, shoulder: height of the top of the shoulders above the origin; body: or a list of meshes (the coat ...) on which the straps are laid; straps=False: without them, if the wearer has straps of her own.
    joints: pack (x,y,z: the pack swings on its straps), brush (x,y)"""
    B=Prop('backpack',parent,loc,rot,scale); w_=kind=='worn'; pk=B.joint('pack',loc=(0,.006,.060) if w_ else (0,0,0),rot=(0,0,180) if w_ else (0,0,0)); it=joint(pk,(0,-.0480,-.2150) if w_ else (0,0,0),(0,0,0),'pack_in')
    blue=mat('cloth',SKY,scale=5.2,bump=.55,tone=.20,mottle=.22); deep=mix(SKY,'#1d3448',.45); trim=mat('cloth',deep,scale=7.,bump=.4); pip=mat('wool',mix(SKY,'#1d3448',.30),scale=24.,bump=.5); yarn=mix(SKY,'#ffffff',.55)
    main=sdf.blend(sdf.rounded_box((.1010,.0445,.0800),.0360,(0,0,.0830)),sdf.ellipsoid((.1000,.0460,.0980),(0,.001,.1580)),k=.020); slit=sdf.ellipsoid((.0310,.0095,.0300),(.018,.004,.2520)); shape=sdf.subtract(main,slit,k=.0040); top=lambda x,y,z=.40:on(main,main.raycast([(x,y,z)],[(0,0,-1)])[0][0])
    o=B.add('body',solid('body',shape,blue,.0036,it))
    # the outline seams with piping; the cloth puckers beside them
    def loop(y,n=150,s=main): a=np.linspace(0,2*np.pi,n,endpoint=False); d=np.stack([np.sin(a),0*a,np.cos(a)],1); return s.raycast(np.tile([0,y,.120],(n,1)),d)[0]
    loops=[loop(-.0270),loop(.0300)]; from scipy.spatial import cKDTree
    def pucker(o,Ls,amp=.0012,wave=.0105,wide=.011,folds=.0016):
        V,T,Nn=surface(o); d=0
        for i,Lp in enumerate(Ls): r,k=cKDTree(Lp).query(V); s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(Lp,axis=0),axis=1))])[k]; e=np.exp(-(r/wide)**2); d=d+amp*np.sin(s*2*np.pi/wave+1.5*np.sin(s*37+i))*e*(1-np.exp(-(r/.003)**2))-.0016*np.exp(-(r/.0032)**2)
        g=np.random.default_rng(3); f=sum(np.sin(V@(g.normal(size=3)*np.array([60,60,34]))+g.uniform(0,6)) for _ in range(5))/2.2; set_points(o,V+Nn*(d+folds*f)[:,None])
    pucker(o,loops)
    for Lp in loops: p,n=on(main,Lp,.0004); tube('piping',p,.0021,pip,it,seg=8,closed=True)
    # zip over the top, open a little where the toothbrush comes out
    a=np.linspace(math.radians(-104),math.radians(104),150); r=main.raycast(np.tile([0,.004,.130],(150,1)),np.stack([np.sin(a),0*a,np.cos(a)],1))[0]; p,n=on(main,r,.0007); x0,x1=-.013,.049; shut=[np.flatnonzero(p[:,0]<x0),np.flatnonzero(p[:,0]>x1)]
    for k in shut: _zip(p[k],n[k],it,cloth=deep)
    for g in (-1,1): u=np.linspace(0,1,40); xs=x0+(x1-x0)*u; ys=.004+g*.0102*np.sin(np.pi*u)**.7; r=main.raycast(np.stack([xs,ys,np.full(40,.4)],1),np.tile([0,0,-1.],(40,1)))[0]; e,m=on(main,r,.0005); _zip(e,m,it,width=.0060,cloth=deep)
    dark=mat('cloth','#26323d',scale=12.); ball('inside',(.0300,.0090,.0040),dark,it,(.018,.004,.2290),seg=24); e,m=top(x0-.002,.004); j=joint(it,tuple(e+m*.0022),lay(m,'X'),'slider'); steel=tin('#a5a39b'); solid('slide',sdf.rounded_box((.0052,.0036,.0014),.0012),steel,.0009,j); tube('pullring',[(-.0058+.0030*math.cos(t),.0030*math.sin(t),.0010) for t in np.linspace(0,2*np.pi,16,endpoint=False)],.0006,steel,j,seg=6,closed=True); thread('pull',bez([(-.0086,0,.0010),(-.0130,-.0050,.0002),(-.0150,-.0150,-.0030),(-.0140,-.0260,-.0090)],24),.0013,mat('wool','#ece4d0',scale=30.,bump=.4),j,ply=3)
    br=B.joint('brush',loc=(0,0,0)); br.parent=it; br.location=(.012,.004,.1880); B.rest['brush']=((.012,.004,.1880),(4,15,-68)); br.rotation_euler=[math.radians(v) for v in (4,15,-68)]; B.add('toothbrush',_toothbrush(br,(0,0,0),(0,0,0)))
    # front pocket with its own zip and a felt cloud
    ps=sdf.blend(sdf.rounded_box((.0720,.0190,.0480),.0170,(0,-.0440,.0720)),sdf.ellipsoid((.0600,.0140,.0400),(0,-.0560,.0650)),k=.03); po=B.add('pocket',solid('pocket',ps,blue,.0032,it)); lp=loop(-.0500,130,sdf.SDF.at(ps,(0,0,.048))); lp=lp-[0,0,.048]; pucker(po,[lp],.0011,.0095,.010,.0012); p,n=on(ps,lp,.0004); tube('piping',p,.0019,pip,it,seg=8,closed=True)
    x=np.linspace(-.0580,.0580,60); r=ps.raycast(np.stack([x,np.full(60,-.0470),np.full(60,.20)],1),np.tile([0,0,-1.],(60,1)))[0]; p,n=on(ps,r,.0006); _zip(p,n,it,width=.0110,cloth=deep); j=joint(it,tuple(p[7]+n[7]*.002),lay(n[7],'X'),'slider2'); solid('slide',sdf.rounded_box((.0048,.0032,.0013),.0011),steel,.0009,j); thread('pull',bez([(-.004,-.002,.001),(-.006,-.010,.000),(-.004,-.020,-.006),(-.001,-.030,-.012)],20),.0012,mat('wool','#ece4d0',scale=30.,bump=.4),j,ply=3)
    cl=[(-.0230,-.0085),(-.0275,-.0010),(-.0215,.0065),(-.0120,.0070),(-.0055,.0150),(.0060,.0155),(.0120,.0085),(.0210,.0085),(.0265,.0010),(.0225,-.0085),(.0080,-.0105),(-.0080,-.0103)]; cl=bez(cl,120,closed=True); _applique(cl,ps,(0,-.09,.0640),(0,1,0),'#eee7d6',it,seed=3,yarn=mix(SKY,'#1d3448',.5))
    # handle at the top, straps
    h0,_=top(-.022,.036); h1,_=top(.022,.036); u=np.linspace(0,1,24); C=h0[None]*(1-u)[:,None]+h1[None]*u[:,None]; C=C+np.stack([0*u-.006*np.sin(2*np.pi*u),.004*np.sin(np.pi*u),.026*np.sin(np.pi*u)**.7-.004],1); _band('handle',C,np.stack([(u-.5)*2.2,0*u,.35+np.sin(np.pi*u)],1),.0130,.0040,trim,it)
    B.rail={}
    if not straps: return B
    if w_:      # tight round the chest: over the shoulder, down the front, under the arm and back
        a,b=chest[0]+coat,chest[1]+coat; torso=sdf.rounded_box((a,b,.24),b*.93,(0,-b,shoulder-.24)); near=nearest_on(body,B.root) if body else lambda P:(torso(P),torso.normal(P))
        for s,k in ((-1,'R'),(1,'L')): C=along([(s*.050,.016,.030),(s*.054,-.004,shoulder-.030),(s*.062,-b*.5,shoulder+.020),(s*.068,-b,shoulder+.022),(s*.074,-b*1.6,shoulder+.004),(s*.078,-b*2.06,shoulder-.070),(s*.080,-b*2.10,shoulder-.135),(s*a*.86,-b*1.80,shoulder-.195),(s*(a+.012),-b*1.05,shoulder-.232),(s*a*.86,-b*.30,shoulder-.246),(s*.086,.014,shoulder-.240)],140); C=tight(C,near,.0055); B.rail[k]=_strap(B,k,C,unit(near(C)[1]),.60,blue,trim,yarn)
        return B
    for s,k in ((-1,'R'),(1,'L')): C=bez([(s*.034,.034,.2250),(s*.046,.062,.2160),(s*.070,.086,.1650),(s*(.098 if s>0 else .084),.092,.0950),(s*(.128 if s>0 else .092),.078,.0380),(s*(.136 if s>0 else .098),.052,.0100),(s*.106,.034,.0090),(s*.086,.030,.0200)],110); up=np.stack([.35*s+0*C[:,0],1+0*C[:,0],np.interp(np.arange(len(C)),[0,30,70,109],[.7,.2,.1,.9])],1); B.rail[k]=_strap(B,k,C,up,.68,blue,trim,yarn)
    def strap(side='L',point=None):
        """the middle of a strap in the world"""
        bpy.context.view_layer.update(); return B.root.matrix_world@Vector(B.held.get(side,B.rail[side].C[168]))
    def pull(side='L',point=None,floor=0.):
        r=B.rail[side]; B.held.pop(side,None)
        if point is None: r.bend(r.C); return B
        bpy.context.view_layer.update(); M=np.array(B.root.matrix_world); I=np.linalg.inv(M); n=48; i=int(.42*n); R,U=along(r.C,n,r.up); S=ways(R,U)[1]; h=np.asarray(point,float); w=R@M[:3,:3].T+M[:3,3]; near=lambda Q:(lambda p:(main(p),main.normal(p)@M[:3,:3].T))((Q-M[:3,3])@M[:3,:3])
        Q=hang(w,length(w),(i,h),floor,near,.0055,.93); Q=Q@I[:3,:3].T+I[:3,3]; h=Q[i]; far=np.linalg.norm(h-R[i]); x=unit(np.cross(Q[0]-h,Q[-1]-h)); x=x*np.sign(x@S[i]+1e-9); f=np.clip(1.15-np.abs(np.arange(n)-i)/(n*.40),0,1)[:,None]; W=unit(S*(1-f)+x*f); V=np.cross(W,ways(Q,(0,0,1))[0]); k=min(1.,far/.05); k=k*k*(3-2*k); r.bend(R*(1-k)+Q*k,unit(U*(1-k)+unit(V)*k)); B.held[side]=tuple(h); return B
    B.held={}; B.pull,B.strap=pull,strap; return B
def _buckle(parent,p,up,d):
    """a plastic slider that holds the end of the strap"""
    d=np.asarray(d,float); d/=np.linalg.norm(d); u=np.asarray(up,float); u=u-d*(u@d); u/=np.linalg.norm(u); s=np.cross(d,u); M=Matrix(np.stack([s,d,u],1).tolist()).to_euler(); j=joint(parent,tuple(p),tuple(math.degrees(a) for a in M),'buckle'); m=rubber('#dcd6c6',rough=.45,sss=.1); solid('frame',sdf.subtract(sdf.subtract(sdf.rounded_box((.0125,.0085,.0024),.0018),sdf.rounded_box((.0088,.0020,.01),.0008,(0,.0038,0))),sdf.rounded_box((.0088,.0020,.01),.0008,(0,-.0038,0))),m,.0011,j); return j
def _applique(P2,shape,c,axis,color,parent,seed=0,yarn='#6b5a4a',t=.0016,fuzz=1.):
    """a flat piece of felt (closed outline P2 in the picture plane x,z) laid on a surface and sewn round the edge. c: where its middle is shot from, axis: direction of the shot"""
    from mapbox_earcut import triangulate_float64 as ear; import shapely
    P2=np.asarray(P2,float); poly=shapely.Polygon(P2); x0,z0,x1,z1=poly.bounds; g=.0018; X,Z_=np.meshgrid(np.arange(x0,x1,g),np.arange(z0,z1,g)); q=np.stack([X.ravel(),Z_.ravel()],1); q=q[shapely.contains_xy(poly.buffer(-g*.7),q[:,0],q[:,1])]; from scipy.spatial import Delaunay; A=np.concatenate([P2,q]); T=Delaunay(A).simplices; m=A[T].mean(1); T=T[shapely.contains_xy(poly,m[:,0],m[:,1])]; ar=np.cross(np.c_[A[T[:,1]]-A[T[:,0]],0*T[:,0]],np.c_[A[T[:,2]]-A[T[:,0]],0*T[:,0]])[:,2]; T=np.where((ar>0)[:,None],T,T[:,::-1])
    if shape is None: pr=lambda B,h:(np.stack([c[0]+B[:,0],np.full(len(B),c[1]-h),c[2]+B[:,1]],1),np.tile([0,-1.,0],(len(B),1)))
    else: pr=lambda B,h:on(shape,shape.raycast(np.stack([c[0]+B[:,0],np.full(len(B),c[1]),c[2]+B[:,1]],1),np.tile(axis,(len(B),1)).astype(float))[0],h)
    d=shapely.distance(shapely.points(A),poly.exterior); h=.0004+t*np.clip(d/.0016,0,1)**.5; V,Nn=pr(A,h); n=len(P2); W,_=pr(P2,-.0008); o=mesh('felt',np.concatenate([V,W]),[tuple(f) for f in T]+[(i,len(A)+i,len(A)+(i+1)%n,(i+1)%n) for i in range(n)][::1],mat('wool',color,scale=14.),parent); fluff(o,int(1200*fuzz*poly.area/.0009),.0026,.00014,color,seed,spread=1.,curl=1.2); e=np.concatenate([P2,P2[:1]]); inn=shapely.Polygon(P2).buffer(-.0014).exterior; e=np.array([inn.interpolate(s,normalized=True).coords[0] for s in np.linspace(0,1,120)]); p,n_=pr(e,t*1.0); stitches('sewn',p,n_,.00055,yarn,parent,gap=.0044,across=.0046,seed=seed); return o

# ================= dressing =================
_BOOKS=[('#4b5f58','moon'),('#7a5a63','house'),('#39455c','boat'),('#8a7258','tree'),('#6a6f7c','fish')]; _OUT=dict(moon=[(.006,.030),(-.012,.027),(-.024,.012),(-.026,-.006),(-.016,-.022),(.002,-.029),(.018,-.024),(.004,-.018),(-.006,-.004),(-.004,.014)],house=[(-.024,-.026),(.024,-.026),(.024,.004),(.029,.004),(0,.030),(-.029,.004),(-.024,.004)],boat=[(-.030,-.010),(-.020,-.024),(.018,-.024),(.030,-.010),(.003,-.010),(.003,-.004),(.022,-.004),(.001,.030),(-.003,.030),(-.003,-.010)],tree=[(-.005,-.030),(.005,-.030),(.005,-.014),(.024,-.012),(.012,.002),(.019,.004),(.008,.016),(.012,.018),(0,.032),(-.012,.018),(-.008,.016),(-.019,.004),(-.012,.002),(-.024,-.012),(-.005,-.014)],fish=[(-.030,.004),(-.014,.016),(.006,.015),(.018,.004),(.030,.014),(.028,.000),(.030,-.014),(.018,-.003),(.006,-.013),(-.014,-.012)],star=[(math.cos(math.radians(90+36*i))*(.027 if i%2==0 else .0118),math.sin(math.radians(90+36*i))*(.027 if i%2==0 else .0118)) for i in range(10)],circle=[(.021*math.cos(a),.021*math.sin(a)) for a in np.linspace(0,2*np.pi,26,endpoint=False)],triangle=[(-.024,-.018),(.024,-.018),(0,.024)])
_ROUND=('moon','fish','circle')
def _outline(motif,k=1.): P=np.array(_OUT[motif])*k; return bez(P,110,closed=True) if motif in _ROUND else np.concatenate([np.linspace(a,b,8,endpoint=False) for a,b in zip(P,np.roll(P,-1,0))])
def book(look=0,parent=None,loc=(0,0,0),rot=(0,0,0),scale=1.,size=(.150,.190,.017),open_=False):
    """a picture book without letters, lying on its back on the floor (z=0): cover up, top toward +Y, spine toward -X. look 0..4: moon, house, boat, tree, fish in five quiet colours; size: width, height, thickness; open_: lies open with a picture on every page. Put rot=(90,0,0) to stand it up"""
    w,h,t=size; color,motif=_BOOKS[look%5]; B=Prop('book',parent,loc,rot,scale); q=rng('book',look); cl=mat('cloth',color,scale=9.,bump=.4,tone=.2); paper=mat('card','#e6dcc4',scale=9.,bump=.04,tone=.10); leaf=mat('card','#d9cdb0',scale=(30.),bump=.25,tone=.35); c=.0022; ink=mix(color,'#000000',.35); pic='#e2d6ba'
    if not open_:
        for z in (c/2,t-c/2): board('cover',w,h,c,cl,B.root,(0,0,z))
        solid('spine',sdf.intersect(sdf.ellipsoid((.0065,h/2+.02,t*.62),(-w/2+.002,0,t/2)),sdf.rounded_box((.02,h/2,t/2),.001,(-w/2-.0065+.0065,0,t/2)),k=.001),cl,.0024,B.root); 
        board('pages',w-.007,h-.008,t-2*c,leaf,B.root,(-.0015,0,t/2),corner=.0008,edge=.0003)
        for y in (-h*.33,h*.33): tube('band',[(-w/2-.0048+.0016,y,.0006),(-w/2-.0052,y,t*.25),(-w/2-.0058,y,t*.5),(-w/2-.0052,y,t*.75),(-w/2-.0032,y,t-.0006)],.0009,mat('wool',mix(color,'#ffffff',.35),scale=24.),B.root,seg=6)
        j=joint(B.root,(0,0,t),(-90,0,0)); k=min(w/.150,h/.190)*1.35; _applique(_outline(motif,k),None,(0.004,0,.010*k),(0,1,0),pic,j,seed=look,t=.0010,yarn=ink); f=np.array([(-1,-1),(1,-1),(1,1),(-1,1),(-1,-1)])*[w*.40,h*.43]; f=np.concatenate([np.linspace(a,b,30) for a,b in zip(f,f[1:])]); stitches('frame',np.stack([f[:,0]+.004,0*f[:,0]-.0003,f[:,1]],1),(0,-1,0),.0006,pic,j,size=.0045,gap=.0028,seed=look)
    else:
        for s in (-1,1):
            board('cover',w,h,c,cl,B.root,(s*w/2,0,c/2)); u=np.linspace(0,1,34); v=np.linspace(-1,1,20); arch=t*.62*np.sin(np.pi*np.clip(u*1.02,0,1))**.55*(1-.45*u)+.0008; X=s*(u*(w-.004)); P=np.stack(np.broadcast_arrays(X[:,None],(v*(h/2-.004))[None],(c+arch)[:,None]+.0009*np.sin(v*3+1)[None]*u[:,None]),-1); sheet('page',P,paper,B.root,flip=s<0); bot=P.copy(); bot[...,2]=c
            for e in (0,-1): sheet('edge',np.stack([P[:,e],bot[:,e]],1),leaf,B.root,flip=(e==0)==(s>0))
            sheet('edge',np.stack([P[-1],bot[-1]],1),leaf,B.root,flip=s>0); m=[motif,('star','moon','tree','circle','boat')[look%5]][s>0]; O=_outline(m,1.25); xs=s*w*.54+O[:,0]; zs=np.interp(np.abs(xs),u*(w-.004),c+arch); import shapely; from scipy.spatial import Delaunay; g=np.stack(np.meshgrid(np.arange(-.045,.045,.003),np.arange(-.045,.045,.003)),-1).reshape(-1,2); pg=shapely.Polygon(O); g=g[shapely.contains_xy(pg.buffer(-.002),g[:,0],g[:,1])]; A=np.concatenate([O,g]); T=Delaunay(A).simplices; mm=A[T].mean(1); T=T[shapely.contains_xy(pg,mm[:,0],mm[:,1])]; ar=np.cross(np.c_[A[T[:,1]]-A[T[:,0]],0*T[:,0]],np.c_[A[T[:,2]]-A[T[:,0]],0*T[:,0]])[:,2]; T=np.where((ar>0)[:,None],T,T[:,::-1]); xa=s*w*.54+A[:,0]; mesh('print',np.stack([xa,A[:,1],np.interp(np.abs(xa),u*(w-.004),c+arch)+.0011],1),[tuple(f) for f in T],mat('wool',mix(color,'#e6dcc4',.15 if s<0 else .35),scale=9.,bump=.2),B.root)
    return B
def block(look=0,parent=None,loc=(0,0,0),rot=(0,0,0),scale=1.,size=.045):
    """a wooden building block, a cube of 0.045 with chipped paint and a simple shape on every side (no letters). look: 0.. gives different colours and shapes; stands on z=0"""
    B=Prop('block',parent,loc,rot,scale); h=size/2; cols=('#4e6549','#d8cdb3','#55465f','#6d5a49','#46525f','#8f7a78'); c=cols[look%6]; d=cols[1] if look%6!=1 else cols[(look//6*2)%5 and 4 or 0]; o=solid('cube',sdf.rounded_box((h,h,h),size*.055,(0,0,h)),painted(c,chip=.07,wear=.55,wood=WOOD,scale=9.,key=look),size/22,B.root); worn(o,1.3); B.add('cube',o); m=painted(d,chip=.13,wear=.3,wood=WOOD,scale=9.,key=look); names=['star','circle','triangle','moon','house','tree']; import shapely; from scipy.spatial import Delaunay
    for k,r in enumerate(((0,0,0),(0,0,90),(0,0,180),(0,0,270),(-90,0,0))):
        O=_outline(names[(look+k)%6],size/.045*.52); pg=shapely.Polygon(O); T=Delaunay(O).simplices; mm=O[T].mean(1); T=T[shapely.contains_xy(pg,mm[:,0],mm[:,1])]; ar=np.cross(np.c_[O[T[:,1]]-O[T[:,0]],0*T[:,0]],np.c_[O[T[:,2]]-O[T[:,0]],0*T[:,0]])[:,2]; T=np.where((ar>0)[:,None],T,T[:,::-1]); j=joint(B.root,(0,0,h),r); set_attr(mesh('shape',np.stack([O[:,0],np.full(len(O),-h-.00035),O[:,1]],1),[tuple(f) for f in T],m,j,smooth=False),'wear',np.full(len(O),.35))
    return B
