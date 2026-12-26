"""retouch.py - small flaws are painted out of finished photographs: made darker or softer, covered with cloth from right beside them, or specks and discs of light taken off a plain; nothing is invented. Every spot is applied once; the list is written into the folder of the shot.
   python retouch.py [SHOT ...]"""
import os,sys,json,numpy as np,cv2
from shoot import OUT,find,tone,stow,unstow,save
#   shot: [(first pose, last pose, x0, y0, x1, y1 in pixels of 1080x1920, factor for the light or 'cloth', 'specks', 'dots', 'glint', 'glow', 'horn', softness of the edge (dots: how much brighter than the cloth; glow: radius and light; horn: where the cloth is taken from))]
SPOTS=dict(
    stop=[(11,20,379,785,429,941,.03,3.),(0,5,790,837,800,847,'glow',(4.5,16.))],      # inside the wig of the faceless judge: an ear and a hair-slide caught the light; the lens of the torch, seen from the side, is as bright as a moment later
    open=[(12,60,0,1640,1080,1920,'specks',4.)],      # single rays from the string of lamps on the dark floor boards
    dino=[(16,16,238,1144,258,1167,'cloth',1.5),(15,43,15,1030,330,1230,'dots',.20),(15,43,15,1030,330,1230,'dots',.12)],      # glints of the lamp on hairs of the tower far behind him
    case=[(40,40,722,1560,776,1636,'horn',(-46,-4)),(42,46,514,630,540,664,'cloth',2.)],      # a claw came through the sleeping bag; a tooth behind the cheek looked like a crumb
    stitch=[(27,32,880,0,1040,240,'glint',5.)],      # the glint in his eye, far out of focus, was broken into specks by the fur
    object=[(0,7,738,1079,800,1101,'cloth',2.),(8,8,738,1067,800,1090,'cloth',2.)],      # a hair came through the scarf at the back of the head
)
def cloth(x,x0,y0,x1,y1,far=70):
    """the piece of the same size nearby whose surroundings resemble those of the spot most"""
    r=8; l=np.log1p(30*x); a=l[y0-r:y1+r,x0-r:x1+r]; ring=np.ones(a.shape[:2],bool); ring[r:-r,r:-r]=False; best=None
    for dy in range(-far,far+1):
        for dx in range(-24,25,2):
            if abs(dy)<y1-y0+2 and abs(dx)<x1-x0+2: continue
            b=l[y0+dy-r:y1+dy+r,x0+dx-r:x1+dx+r]
            if b.shape!=a.shape: continue
            c=float(np.abs(a-b)[ring].mean())+2e-4*(abs(dx)+abs(dy))
            if best is None or c<best[0]: best=(c,dx,dy)
    return best
def dots(x,x0,y0,x1,y1,least=.20,most=330):
    """small discs of light (glints far out of focus) on a plain cloth: each takes on the colour of the cloth around it and the grain of the cloth right beside it. Anything larger than a disc, or standing against green wool, is left alone"""
    r=44; X0,Y0,X1,Y1=max(0,x0-r),max(0,y0-r),min(x.shape[1],x1+r),min(x.shape[0],y1+r); a=np.log(x[Y0:Y1,X0:X1]+1e-4).astype(np.float32); G=lambda v,q:cv2.GaussianBlur(v,(0,0),q)
    def med(v): lo,hi=float(v.min()),float(v.max())+1e-6; return lo+G(cv2.medianBlur(((v-lo)/(hi-lo)*255).astype(np.uint8),41).astype(np.float32),3)/255*(hi-lo)
    s=np.stack([G(a[...,c],1.6) for c in range(3)],-1); b=np.stack([med(s[...,c]) for c in range(3)],-1); d=(s-b).mean(2); n,L,S,_=cv2.connectedComponentsWithStats((d>least).astype(np.uint8)); m=np.zeros(d.shape,np.uint8); k=0
    for i in range(1,n):
        X,Y,w,h,A=S[i]; cx,cy=X0+X+w/2,Y0+Y+h/2
        if not(x0<=cx<=x1 and y0<=cy<=y1) or A>most or A<8 or max(w,h)>34: continue
        q=(L==i).astype(np.uint8); ring=(cv2.dilate(q,np.ones((13,13),np.uint8))>0)&(L==0); c=np.exp(a[ring].mean(0))
        if ring.sum()<20 or c[1]>1.12*c[2] or d[ring].std()>.5: continue
        m|=q; k+=1
    if not k: return x,0
    M=cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7))); f=np.zeros_like(a); w=np.zeros(d.shape,np.float32)      # grain: from the nearest free place
    for dx,dy in sorted(((i,j) for i in range(-40,41,4) for j in range(-28,29,4) if abs(i)+abs(j)>10),key=lambda v:v[0]**2+v[1]**2):
        o=(np.roll(M,(dy,dx),(0,1))==0)&(w==0)&(np.abs(np.roll(d,(dy,dx),(0,1)))<.18); f[o]=np.roll(a-s,(dy,dx),(0,1))[o]; w[o]=1
        if w[M>0].all(): break
    e=G(M.astype(np.float32),1.2)[...,None]; x=x.copy(); x[Y0:Y1,X0:X1]=np.exp(a*(1-e)+(b+f)*e)-1e-4; return x,k
def paint(name):
    f=next(p for p in (f'{OUT}/{q}/{name}.json' for q in ('lo','quick')) if os.path.exists(p)); K=json.load(open(f))['keys']; d=f'{OUT}/hi/{name}'; log=d+'/retouched.json'; done=json.load(open(log)) if os.path.exists(log) else []; g=find(name).grade; todo={}
    for a,b,*spot in SPOTS.get(name,[]):
        for q in dict.fromkeys(K[a:b+1]):
            if [q,spot] not in done: todo.setdefault(q,[]).append(spot)
    for q,L in todo.items():
        x=unstow(f'{d}/{q}.exr')
        for spot in L:
            x0,y0,x1,y1,k,e=spot; m=np.zeros(x.shape[:2],np.float32); m[y0:y1,x0:x1]=1; m=cv2.GaussianBlur(m,(0,0),e if type(e) is float else 1.)[...,None]
            if k=='cloth': c,dx,dy=cloth(x,x0,y0,x1,y1); x=x*(1-m)+np.roll(x,(-dy,-dx),(0,1))*m; print(f'   {q}: covered with cloth from {dx},{dy} (unlikeness {c:.3f})')
            elif k=='dots': x,c=dots(x,x0,y0,x1,y1,e); print(f'   {q}: {c} small discs of light covered')
            elif k=='glint': z=cv2.GaussianBlur(x,(0,0),e); w=((x.min(-1)>.10)&(m[...,0]>.5)).astype(np.uint8); w=cv2.morphologyEx(w,cv2.MORPH_CLOSE,np.ones((15,15),np.uint8)); w=cv2.GaussianBlur(cv2.dilate(w,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(4*e)|1,)*2)).astype(np.float32),(0,0),e*.6)[...,None]; x=x*(1-w)+z*w
            elif k=='glow': r,v=e; yy,xx=np.mgrid[0:x.shape[0],0:x.shape[1]]; x=x+(v*np.exp(-((xx-(x0+x1)/2)**2+(yy-(y0+y1)/2)**2)/(2*r*r)))[...,None].astype(np.float32)*np.array([1,.93,.84],np.float32)
            elif k=='horn': w=((x[...,0]>1.12*x[...,2])&(x[...,0]>1.02*x[...,1])&(x.mean(-1)>.03)&(m[...,0]>.5)).astype(np.uint8); w=cv2.GaussianBlur(cv2.dilate(w,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11))).astype(np.float32),(0,0),1.5)[...,None]; dx,dy=e; x=x*(1-w)+np.roll(x,(-dy,-dx),(0,1))*w
            elif k=='specks': z=cv2.morphologyEx(cv2.copyMakeBorder(x,20,20,20,20,cv2.BORDER_REFLECT),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(19,19)))[20:-20,20:-20]; x=x*(1-m)+np.minimum(x,cv2.GaussianBlur(z,(0,0),4.)*1.35+1e-4)*m
            else: x=x*(1+(k-1)*m)
            done.append([q,spot])
        stow(f'{d}/{q}.exr',x); save(f'{d}/{q}.jpg',tone(x.astype(np.float32),g),97)
    json.dump(done,open(log,'w')); print(name,len(todo),'pictures retouched')
if __name__=='__main__': [paint(n) for n in (sys.argv[1:] or SPOTS)]
