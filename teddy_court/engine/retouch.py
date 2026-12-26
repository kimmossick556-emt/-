"""retouch.py - small flaws are painted out of finished photographs: made darker, covered with cloth from right beside them, or specks of light taken off a dark plain; nothing is invented. Every spot is applied once; the list is written into the folder of the shot.
   python retouch.py [SHOT ...]"""
import os,sys,json,numpy as np,cv2
from shoot import OUT,find,tone,stow,unstow,save
#   shot: [(first pose, last pose, x0, y0, x1, y1 in pixels of 1080x1920, factor for the light or 'cloth' or 'specks', softness of the edge)]
SPOTS=dict(
    stop=[(11,20,379,785,429,941,.03,3.)],      # inside the wig of the faceless judge: an ear and a hair-slide caught the light
    open=[(12,60,0,1640,1080,1920,'specks',4.)],      # single rays from the string of lamps on the dark floor boards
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
def paint(name):
    f=next(p for p in (f'{OUT}/{q}/{name}.json' for q in ('lo','quick')) if os.path.exists(p)); K=json.load(open(f))['keys']; d=f'{OUT}/hi/{name}'; log=d+'/retouched.json'; done=json.load(open(log)) if os.path.exists(log) else []; g=find(name).grade; todo={}
    for a,b,*spot in SPOTS.get(name,[]):
        for q in dict.fromkeys(K[a:b+1]):
            if [q,spot] not in done: todo.setdefault(q,[]).append(spot)
    for q,L in todo.items():
        x=unstow(f'{d}/{q}.exr')
        for spot in L:
            x0,y0,x1,y1,k,e=spot; m=np.zeros(x.shape[:2],np.float32); m[y0:y1,x0:x1]=1; m=cv2.GaussianBlur(m,(0,0),e)[...,None]
            if k=='cloth': c,dx,dy=cloth(x,x0,y0,x1,y1); x=x*(1-m)+np.roll(x,(-dy,-dx),(0,1))*m; print(f'   {q}: covered with cloth from {dx},{dy} (unlikeness {c:.3f})')
            elif k=='specks': z=cv2.morphologyEx(cv2.copyMakeBorder(x,20,20,20,20,cv2.BORDER_REFLECT),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(19,19)))[20:-20,20:-20]; x=x*(1-m)+np.minimum(x,cv2.GaussianBlur(z,(0,0),4.)*1.35+1e-4)*m
            else: x=x*(1+(k-1)*m)
            done.append([q,spot])
        stow(f'{d}/{q}.exr',x); save(f'{d}/{q}.jpg',tone(x.astype(np.float32),g),97)
    json.dump(done,open(log,'w')); print(name,len(todo),'pictures retouched')
if __name__=='__main__': [paint(n) for n in (sys.argv[1:] or SPOTS)]
